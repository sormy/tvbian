// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * A file in a stock Android's vendor partition, holding ext4: a logical partition of the GPT's
 * super, as Android's liblp lays it out, or the Amlogic MPT's own. Only what Android writes is
 * read: linear extents, extent-mapped inodes of depth 0; anything else is no stock.
 */

#include <stdlib.h>
#include <string.h>

#include "disk.h"
#include "vendor.h"

static const char SUPER_PARTITION[] = "super";
static const char VENDOR_PARTITION[] = "vendor";

/* liblp: the primary metadata after the reserved bytes and the two geometry copies */
#define LP_METADATA_AT 0x3000
#define LP_MAGIC 0x414c5030
#define LP_HEADER_SIZE 8
#define LP_HEADER_MIN 128
#define LP_HEADER_MAX 256
#define LP_PARTITIONS 80
#define LP_EXTENTS 92
#define LP_TABLE_ENTRIES 4
#define LP_TABLE_ENTRY_SIZE 8
#define LP_MAX_PARTITIONS 64
#define LP_NAME_SIZE 36
#define LP_PARTITION_SIZE 52
#define LP_PARTITION_FIRST_EXTENT 40
#define LP_PARTITION_EXTENTS 44
#define LP_EXTENT_SIZE 24
#define LP_EXTENT_TYPE 8
#define LP_EXTENT_DATA 12
#define LP_TARGET_LINEAR 0
#define MAX_EXTENTS 8

#define EXT4_SUPERBLOCK_AT 1024
#define EXT4_SUPERBLOCK_SIZE 256
#define EXT4_FIRST_DATA_BLOCK 20
#define EXT4_LOG_BLOCK_SIZE 24
#define EXT4_INODES_PER_GROUP 40
#define EXT4_MAGIC_AT 56
#define EXT4_MAGIC 0xef53
#define EXT4_INODE_SIZE 88
#define EXT4_INCOMPAT 96
#define EXT4_DESC_SIZE 254
#define EXT4_INCOMPAT_64BIT 0x80
#define EXT4_DESC_MIN 32
#define EXT4_DESC_64BIT_MIN 64
#define EXT4_DESC_INODE_TABLE 8
#define EXT4_DESC_INODE_TABLE_HI 40
#define EXT4_MIN_BLOCK 1024
#define EXT4_MAX_LOG_BLOCK 6
#define EXT4_ROOT_INODE 2

#define INODE_MODE 0
#define INODE_SIZE_LO 4
#define INODE_FLAGS 32
#define INODE_BLOCK 40
#define INODE_SIZE_HI 108
#define INODE_READ 128
#define INODE_TYPE 0xf000
#define INODE_REGULAR 0x8000
#define INODE_DIRECTORY 0x4000
#define INODE_EXTENTS 0x80000

#define EXTENT_MAGIC 0xf30a
#define EXTENT_ENTRIES 2
#define EXTENT_DEPTH 6
#define EXTENT_HEADER 12
#define EXTENT_SIZE 12
#define EXTENTS_IN_INODE 4
#define EXTENT_LENGTH 4
#define EXTENT_START_HI 6
#define EXTENT_START 8
/* a longer extent is allocated but unwritten */
#define EXTENT_MAX_WRITTEN 32768

#define DIRENT_LENGTH 4
#define DIRENT_NAME_LENGTH 6
#define DIRENT_NAME 8

/* A logical partition: its linear extents on the disk, in order. */
struct volume {
	const struct dtx_disk *disk;
	size_t count;
	uint64_t at[MAX_EXTENTS], length[MAX_EXTENTS];
};

struct ext4 {
	struct volume volume;
	uint32_t block_size, inodes_per_group, inode_size, desc_size;
	uint64_t descs;
};

static int volume_read(const struct volume *v, uint64_t offset, void *buf, size_t size)
{
	unsigned char *to = buf;

	for (size_t i = 0; i < v->count && size; i++) {
		if (offset >= v->length[i]) {
			offset -= v->length[i];
			continue;
		}
		size_t part = v->length[i] - offset < size ? v->length[i] - offset : size;
		int err = read_at(v->disk, v->at[i] + offset, to, part);

		if (err)
			return err;
		to += part;
		size -= part;
		offset = 0;
	}
	return size ? DTX_NO_STOCK : DTX_OK;
}

/* A liblp table's entry i: its descriptor at `table` in the header. */
static int lp_entry(const struct dtx_disk *disk, uint64_t tables, const unsigned char *header,
		    size_t table, uint32_t i, unsigned char *entry, size_t size)
{
	uint32_t entry_size = le32(header + table + LP_TABLE_ENTRY_SIZE);

	if (entry_size < size)
		return DTX_NO_STOCK;
	return read_at(disk, tables + le32(header + table) + (uint64_t)i * entry_size, entry, size);
}

static int lp_extents(const struct dtx_disk *disk, uint64_t super, uint64_t tables,
		      const unsigned char *header, const unsigned char *partition,
		      struct volume *v)
{
	uint32_t first = le32(partition + LP_PARTITION_FIRST_EXTENT);
	uint32_t count = le32(partition + LP_PARTITION_EXTENTS);
	unsigned char extent[LP_EXTENT_SIZE];

	if (!count || count > MAX_EXTENTS ||
	    first + count > le32(header + LP_EXTENTS + LP_TABLE_ENTRIES))
		return DTX_NO_STOCK;
	for (uint32_t i = 0; i < count; i++) {
		int err = lp_entry(disk, tables, header, LP_EXTENTS, first + i, extent,
				   sizeof(extent));

		if (err)
			return err;
		if (le32(extent + LP_EXTENT_TYPE) != LP_TARGET_LINEAR)
			return DTX_NO_STOCK;
		v->at[i] = super + le64(extent + LP_EXTENT_DATA) * SECTOR;
		v->length[i] = le64(extent) * SECTOR;
	}
	v->count = count;
	return DTX_OK;
}

/* The MPT's vendor partition, one extent. */
static int mpt_volume(const struct dtx_disk *disk, struct volume *v)
{
	int err = mpt_partition(disk, VENDOR_PARTITION, &v->at[0], &v->length[0]);

	if (err || !v->length[0])
		return err ? err : DTX_NO_STOCK;
	v->disk = disk;
	v->count = 1;
	return DTX_OK;
}

/* The vendor partition's extents, from super's liblp metadata, or else the MPT's. */
static int vendor_volume(const struct dtx_disk *disk, struct volume *v)
{
	unsigned char header[LP_HEADER_MAX], partition[LP_PARTITION_SIZE];
	uint64_t super, tables;
	uint32_t count;
	int err = gpt_partition(disk, SUPER_PARTITION, &super);

	if (err || !super)
		return err ? err : mpt_volume(disk, v);
	err = read_at(disk, super + LP_METADATA_AT, header, sizeof(header));
	if (err)
		return err;
	if (le32(header) != LP_MAGIC || le32(header + LP_HEADER_SIZE) > sizeof(header) ||
	    le32(header + LP_HEADER_SIZE) < LP_HEADER_MIN)
		return DTX_NO_STOCK;
	tables = super + LP_METADATA_AT + le32(header + LP_HEADER_SIZE);
	count = le32(header + LP_PARTITIONS + LP_TABLE_ENTRIES);
	for (uint32_t i = 0; i < count && i < LP_MAX_PARTITIONS; i++) {
		err = lp_entry(disk, tables, header, LP_PARTITIONS, i, partition,
			       sizeof(partition));
		if (err)
			return err;
		if (!strncmp((const char *)partition, VENDOR_PARTITION, LP_NAME_SIZE)) {
			v->disk = disk;
			return lp_extents(disk, super, tables, header, partition, v);
		}
	}
	return DTX_NO_STOCK;
}

static int ext4_open(struct ext4 *fs)
{
	unsigned char sb[EXT4_SUPERBLOCK_SIZE];
	int err = volume_read(&fs->volume, EXT4_SUPERBLOCK_AT, sb, sizeof(sb));
	uint32_t log_block = le32(sb + EXT4_LOG_BLOCK_SIZE);

	if (err)
		return err;
	if (le16(sb + EXT4_MAGIC_AT) != EXT4_MAGIC || log_block > EXT4_MAX_LOG_BLOCK)
		return DTX_NO_STOCK;
	fs->block_size = EXT4_MIN_BLOCK << log_block;
	fs->inodes_per_group = le32(sb + EXT4_INODES_PER_GROUP);
	fs->inode_size = le16(sb + EXT4_INODE_SIZE);
	fs->desc_size = le32(sb + EXT4_INCOMPAT) & EXT4_INCOMPAT_64BIT ?
				le16(sb + EXT4_DESC_SIZE) : EXT4_DESC_MIN;
	fs->descs = (uint64_t)(le32(sb + EXT4_FIRST_DATA_BLOCK) + 1) * fs->block_size;
	if (!fs->inodes_per_group || fs->inode_size < INODE_READ || fs->desc_size < EXT4_DESC_MIN)
		return DTX_NO_STOCK;
	return DTX_OK;
}

static int ext4_inode(const struct ext4 *fs, uint32_t number, unsigned char *inode)
{
	unsigned char desc[EXT4_DESC_64BIT_MIN];
	uint32_t group = (number - 1) / fs->inodes_per_group;
	uint32_t index = (number - 1) % fs->inodes_per_group;
	size_t desc_read = fs->desc_size < sizeof(desc) ? fs->desc_size : sizeof(desc);
	uint64_t table;
	int err;

	if (!number)
		return DTX_NO_STOCK;
	memset(desc, 0, sizeof(desc));
	err = volume_read(&fs->volume, fs->descs + (uint64_t)group * fs->desc_size, desc,
			  desc_read);
	if (err)
		return err;
	table = le32(desc + EXT4_DESC_INODE_TABLE) |
		(desc_read >= EXT4_DESC_64BIT_MIN ?
			 (uint64_t)le32(desc + EXT4_DESC_INODE_TABLE_HI) << 32 : 0);
	return volume_read(&fs->volume, table * fs->block_size + (uint64_t)index * fs->inode_size,
			   inode, INODE_READ);
}

static uint64_t inode_size(const unsigned char *inode)
{
	return le32(inode + INODE_SIZE_LO) | (uint64_t)le32(inode + INODE_SIZE_HI) << 32;
}

/* The disk block holding the file's block index, or 0 where no written extent of depth 0 does. */
static uint64_t file_block(const unsigned char *inode, uint32_t index)
{
	const unsigned char *head = inode + INODE_BLOCK;
	uint16_t entries = le16(head + EXTENT_ENTRIES);

	if (!(le32(inode + INODE_FLAGS) & INODE_EXTENTS) || le16(head) != EXTENT_MAGIC ||
	    le16(head + EXTENT_DEPTH) || entries > EXTENTS_IN_INODE)
		return 0;
	for (uint16_t i = 0; i < entries; i++) {
		const unsigned char *extent = head + EXTENT_HEADER + i * EXTENT_SIZE;
		uint32_t first = le32(extent);
		uint16_t length = le16(extent + EXTENT_LENGTH);

		if (length <= EXTENT_MAX_WRITTEN && index >= first && index - first < length)
			return ((uint64_t)le16(extent + EXTENT_START_HI) << 32 |
				le32(extent + EXTENT_START)) +
			       index - first;
	}
	return 0;
}

/* The file's first length bytes into out. */
static int read_file(const struct ext4 *fs, const unsigned char *inode, unsigned char *out,
		     uint64_t length)
{
	for (uint32_t index = 0; (uint64_t)index * fs->block_size < length; index++) {
		uint64_t block = file_block(inode, index), done = (uint64_t)index * fs->block_size;
		uint64_t part = length - done < fs->block_size ? length - done : fs->block_size;
		int err;

		if (!block)
			return DTX_NO_STOCK;
		err = volume_read(&fs->volume, block * fs->block_size, out + done, part);
		if (err)
			return err;
	}
	return DTX_OK;
}

/* The inode number of the directory's entry named name[0..length), or 0. */
static uint32_t dir_entry(const unsigned char *block, uint32_t block_size, const char *name,
			  size_t length)
{
	for (uint32_t at = 0; at + DIRENT_NAME <= block_size;) {
		uint16_t record = le16(block + at + DIRENT_LENGTH);
		uint32_t number = le32(block + at);

		if (record < DIRENT_NAME || record > block_size - at)
			return 0;
		if (number && block[at + DIRENT_NAME_LENGTH] == length &&
		    !memcmp(block + at + DIRENT_NAME, name, length))
			return number;
		at += record;
	}
	return 0;
}

static int lookup(const struct ext4 *fs, const unsigned char *dir, const char *name,
		  size_t length, uint32_t *number)
{
	uint64_t size = inode_size(dir);
	unsigned char *block = malloc(fs->block_size);
	int err = block ? DTX_OK : DTX_NO_MEMORY;

	*number = 0;
	if ((le16(dir + INODE_MODE) & INODE_TYPE) != INODE_DIRECTORY)
		err = DTX_NO_STOCK;
	for (uint32_t index = 0; !err && !*number && (uint64_t)index * fs->block_size < size;
	     index++) {
		uint64_t at = file_block(dir, index);

		err = at ? volume_read(&fs->volume, at * fs->block_size, block, fs->block_size) :
			   DTX_NO_STOCK;
		if (!err)
			*number = dir_entry(block, fs->block_size, name, length);
	}
	free(block);
	return err ? err : *number ? DTX_OK : DTX_NO_STOCK;
}

int vendor_file(const struct dtx_disk *disk, const char *path, void *out, size_t size,
		size_t *length)
{
	struct ext4 fs = { 0 };
	unsigned char inode[INODE_READ];
	uint32_t number = EXT4_ROOT_INODE;
	int err = vendor_volume(disk, &fs.volume);

	if (!err)
		err = ext4_open(&fs);
	if (!err)
		err = ext4_inode(&fs, number, inode);
	while (!err && *path) {
		size_t name = strcspn(path, "/");

		if (name) {
			err = lookup(&fs, inode, path, name, &number);
			if (!err)
				err = ext4_inode(&fs, number, inode);
		}
		path += name + (path[name] == '/');
	}
	if (err)
		return err;
	if ((le16(inode + INODE_MODE) & INODE_TYPE) != INODE_REGULAR || inode_size(inode) > size)
		return DTX_NO_STOCK;
	*length = inode_size(inode);
	return read_file(&fs, inode, out, *length);
}
