// SPDX-License-Identifier: GPL-2.0-or-later
/* dtcx2_stock_facts on a synthetic disk: super's vendor partition, ext4, and its refusals. */

#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

#include "check.h"
#include "dtcx2.h"

#define DISK_SIZE (2u << 20)
#define SECTOR 512u
#define GPT_ENTRIES_LBA 2u
#define GPT_ENTRY_SIZE 128u
#define SUPER_AT (1u << 20)
#define LP_METADATA (SUPER_AT + 0x3000u)
#define LP_HEADER_SIZE 128u
#define LP_PARTITION_SIZE 52u
#define LP_EXTENT_SIZE 24u
/* the vendor partition's two extents, the second stored first on the disk */
#define VENDOR_HEAD_SECTORS 8u
#define VENDOR_TAIL_SECTORS 16u
#define VENDOR_TAIL_AT (SUPER_AT + 0x10000u)
#define VENDOR_HEAD_AT (SUPER_AT + 0x20000u)

/* ext4 of 1 KiB blocks, one group */
#define BLOCK 1024u
#define INODE_SIZE 256u
#define INODES_PER_GROUP 16u
#define INODE_TABLE_BLOCK 3u
#define ROOT 2u
#define ETC 11u
#define FIRMWARE 12u
#define NV 13u
#define ROOT_BLOCK 7u
#define ETC_BLOCK 8u
#define FIRMWARE_BLOCK 9u
#define NV_BLOCK 10u
#define NV_SIZE 220u
#define ANTENNA_FLAG 0x20u
#define ANTENNA_FLAG2 0x24u
#define MODE_DIRECTORY 0x41edu
#define MODE_REGULAR 0x81a4u
#define FLAG_EXTENTS 0x80000u

static unsigned char *disk;
static unsigned char volume[(VENDOR_HEAD_SECTORS + VENDOR_TAIL_SECTORS) * SECTOR];

static int read_disk(void *context, uint64_t offset, void *buf, size_t size)
{
	(void)context;
	if (offset > DISK_SIZE || size > DISK_SIZE - offset)
		return 1;
	memcpy(buf, disk + offset, size);
	return 0;
}

static const struct dtcx2_disk DISK = { read_disk, NULL, NULL };

static void put16(unsigned char *at, uint16_t value)
{
	at[0] = value;
	at[1] = value >> 8;
}

static void put32(unsigned char *at, uint32_t value)
{
	put16(at, value);
	put16(at + 2, value >> 16);
}

static void put64(unsigned char *at, uint64_t value)
{
	put32(at, value);
	put32(at + 4, value >> 32);
}

static void gpt(const char *name)
{
	unsigned char *entry = disk + GPT_ENTRIES_LBA * SECTOR;

	memcpy(disk + SECTOR, "EFI PART", 8);
	put64(disk + SECTOR + 72, GPT_ENTRIES_LBA);
	put32(disk + SECTOR + 80, 1);
	put32(disk + SECTOR + 84, GPT_ENTRY_SIZE);
	put64(entry + 32, SUPER_AT / SECTOR);
	for (size_t i = 0; name[i]; i++)
		entry[56 + 2 * i] = name[i];
}

static void liblp(void)
{
	unsigned char *header = disk + LP_METADATA, *tables = header + LP_HEADER_SIZE;
	unsigned char *partition = tables, *extents = tables + LP_PARTITION_SIZE;

	put32(header, 0x414c5030);
	put32(header + 8, LP_HEADER_SIZE);
	put32(header + 80 + 4, 1);
	put32(header + 80 + 8, LP_PARTITION_SIZE);
	put32(header + 92, LP_PARTITION_SIZE);
	put32(header + 92 + 4, 2);
	put32(header + 92 + 8, LP_EXTENT_SIZE);
	memcpy(partition, "vendor", 6);
	put32(partition + 44, 2);
	put64(extents, VENDOR_HEAD_SECTORS);
	put64(extents + 12, (VENDOR_HEAD_AT - SUPER_AT) / SECTOR);
	put64(extents + LP_EXTENT_SIZE, VENDOR_TAIL_SECTORS);
	put64(extents + LP_EXTENT_SIZE + 12, (VENDOR_TAIL_AT - SUPER_AT) / SECTOR);
}

static unsigned char *inode(uint32_t number)
{
	return volume + INODE_TABLE_BLOCK * BLOCK + (number - 1) * INODE_SIZE;
}

/* One extent of depth 0, or depth deep, mapping block 0 of the file to block. */
static void file(uint32_t number, uint16_t mode, uint32_t size, uint32_t block, uint16_t depth)
{
	unsigned char *at = inode(number), *head = at + 40;

	put16(at, mode);
	put32(at + 4, size);
	put32(at + 32, FLAG_EXTENTS);
	put16(head, 0xf30a);
	put16(head + 2, 1);
	put16(head + 4, 4);
	put16(head + 6, depth);
	put16(head + 12 + 4, 1);
	put32(head + 12 + 8, block);
}

static void entry(unsigned char *dir, uint32_t *at, uint32_t number, const char *name, bool last)
{
	uint16_t record = last ? BLOCK - *at : (8 + strlen(name) + 3) & ~3u;

	put32(dir + *at, number);
	put16(dir + *at + 4, record);
	dir[*at + 6] = strlen(name);
	memcpy(dir + *at + 8, name, strlen(name));
	*at += record;
}

static void directory(uint32_t number, uint32_t block, uint32_t parent, uint32_t child,
		      const char *name)
{
	unsigned char *dir = volume + block * BLOCK;
	uint32_t at = 0;

	file(number, MODE_DIRECTORY, BLOCK, block, 0);
	entry(dir, &at, number, ".", false);
	entry(dir, &at, parent, "..", false);
	entry(dir, &at, 0, "deleted", false);
	entry(dir, &at, child, name, true);
}

static void ext4(uint8_t flag, uint8_t flag2, uint32_t nv_size, uint16_t nv_depth)
{
	unsigned char *sb = volume + BLOCK;

	memset(volume, 0, sizeof(volume));
	put32(sb + 20, 1);
	put32(sb + 40, INODES_PER_GROUP);
	put16(sb + 56, 0xef53);
	put16(sb + 88, INODE_SIZE);
	put32(volume + 2 * BLOCK + 8, INODE_TABLE_BLOCK);
	directory(ROOT, ROOT_BLOCK, ROOT, ETC, "etc");
	directory(ETC, ETC_BLOCK, ROOT, FIRMWARE, "firmware");
	directory(FIRMWARE, FIRMWARE_BLOCK, ETC, NV, "SWT6621S_NV_SDIO.bin");
	file(NV, MODE_REGULAR, nv_size, NV_BLOCK, nv_depth);
	volume[NV_BLOCK * BLOCK + ANTENNA_FLAG] = flag;
	volume[NV_BLOCK * BLOCK + ANTENNA_FLAG2] = flag2;
	memcpy(disk + VENDOR_HEAD_AT, volume, VENDOR_HEAD_SECTORS * SECTOR);
	memcpy(disk + VENDOR_TAIL_AT, volume + VENDOR_HEAD_SECTORS * SECTOR,
	       VENDOR_TAIL_SECTORS * SECTOR);
}

static const char *fact(void)
{
	const char *facts[4];

	return dtcx2_stock_facts(&DISK, facts, 4) == 1 ? facts[0] : NULL;
}

static void box(const char *partition, uint8_t flag, uint8_t flag2, uint32_t nv_size,
		uint16_t nv_depth)
{
	memset(disk, 0, DISK_SIZE);
	gpt(partition);
	liblp();
	ext4(flag, flag2, nv_size, nv_depth);
}

int main(void)
{
	disk = malloc(DISK_SIZE);

	box("super", 1, 1, NV_SIZE, 0);
	CHECK_TEXT(fact(), "swt6621s.bt_antenna=alone");
	box("super", 0, 0, NV_SIZE, 0);
	CHECK_TEXT(fact(), "swt6621s.bt_antenna=shared");

	box("super", 1, 0, NV_SIZE, 0);
	CHECK(!fact());
	box("super", 2, 2, NV_SIZE, 0);
	CHECK(!fact());
	box("super", 1, 1, NV_SIZE + 1, 0);
	CHECK(!fact());
	box("super", 1, 1, NV_SIZE, 1);
	CHECK(!fact());
	box("userdata", 1, 1, NV_SIZE, 0);
	CHECK(!fact());

	free(disk);
	DONE();
}
