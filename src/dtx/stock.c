// SPDX-License-Identifier: GPL-2.0-or-later
/* The stock kernel tree, where each vendor's eMMC keeps it, and sys_config's where kept apart. */

#include <libfdt.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

#include "disk.h"
#include "dtx.h"
#include "vendor.h"

/* Allwinner: the boot package its boot0 loads, and the copy it falls back to */
static const uint64_t SUNXI_PACKAGES[] = { 24576 * SECTOR, 32800 * SECTOR };
static const char SUNXI_MAGIC[] = "sunxi-package";
#define SUNXI_COUNT 0x20
#define SUNXI_ITEMS 0x40
#define SUNXI_ITEM_SIZE 0x170
#define SUNXI_ITEM_DATA 0x40
#define SUNXI_MAX_ITEMS 16
static const char SUNXI_TREE[] = "dtb";
static const char SUNXI_UBOOT[] = "u-boot";
#define TREE_ALIGN 4

/* Rockchip: the GPT's boot partition, an Android boot image whose second stage is a resource */
static const char BOOT_PARTITION[] = "boot";
static const char ANDROID_MAGIC[] = "ANDROID!";
#define ANDROID_KERNEL_SIZE 8
#define ANDROID_RAMDISK_SIZE 16
#define ANDROID_PAGE_SIZE 36
#define ANDROID_VERSION 40
#define ANDROID_HEADER 44
/* the last version with a second stage */
#define ANDROID_SECOND_VERSION 2
static const char RESOURCE_MAGIC[] = "RSCE";
#define RESOURCE_TABLE 9
#define RESOURCE_ENTRY_BLOCKS 10
#define RESOURCE_COUNT 12
#define RESOURCE_MAX_ENTRIES 64
static const char RESOURCE_ENTRY_MAGIC[] = "ENTR";
#define RESOURCE_ENTRY_NAME 4
#define RESOURCE_ENTRY_DATA 260
#define RESOURCE_ENTRY_HEADER 268
static const char RESOURCE_TREE[] = "rk-kernel.dtb";

/* Amlogic: the reserved partition, opening with the MPT, its tree 4 MiB in and the copy after it */
static const uint64_t AMLOGIC_TREES[] = { 4ULL << 20, (4ULL << 20) + (256 << 10) };
#define AMLOGIC_TREE_SIZE (256 << 10)
#define MULTI_MAX (2 << 20)
static const unsigned char GZIP_MAGIC[] = { 0x1f, 0x8b };
static const char MULTI_MAGIC[] = "AML_";
#define MULTI_VERSION 4
#define MULTI_COUNT 8
#define MULTI_ENTRIES 12
#define MULTI_ENTRY_SIZE 56
#define MULTI_NAME_SIZE 16
#define MULTI_ENTRY_DATA 48
#define MULTI_MAX_ENTRIES 64
/* the version whose entries are soc, platform and variant */
#define MULTI_SUPPORTED 2
/* stock Android names the platform stock U-Boot picks by */
static const char BUILD_PROP[] = "/build.prop";
static const char PLATFORM_KEY[] = "ro.board.platform=";
#define BUILD_PROP_MAX (64 << 10)

/* A tree at `at`, inside a container's limit bytes, copied into out and checked there: a tree
   inside a container need not sit where libfdt can read it. */
static int copy_tree(const unsigned char *at, size_t limit, void *out, size_t size)
{
	if (limit < sizeof(struct fdt_header) || fdt_magic(at) != FDT_MAGIC ||
	    fdt_totalsize(at) > limit)
		return DTX_NO_STOCK;
	if (fdt_totalsize(at) > size)
		return DTX_NO_ROOM;
	memcpy(out, at, fdt_totalsize(at));
	return fdt_check_header(out) ? DTX_NO_STOCK : DTX_OK;
}

/* A tree held in a container's limit bytes at `at`, into out. */
static int tree_at(const struct dtx_disk *disk, uint64_t at, uint32_t limit, void *out,
		   size_t size)
{
	struct fdt_header header;
	int err = read_at(disk, at, &header, sizeof(header));

	if (err)
		return err;
	if (fdt_magic(&header) != FDT_MAGIC || fdt_totalsize(&header) > limit)
		return DTX_NO_STOCK;
	if (fdt_totalsize(&header) > size)
		return DTX_NO_ROOM;
	err = read_at(disk, at, out, fdt_totalsize(&header));
	if (err)
		return err;
	return fdt_check_header(out) ? DTX_NO_STOCK : DTX_OK;
}

/* A tree packed somewhere inside an item, as a 5.4 U-Boot carries sys_config's. */
static int packed_tree(const struct dtx_disk *disk, uint64_t at, uint32_t limit, void *out,
		       size_t size)
{
	unsigned char *item = out;
	_Alignas(8) struct fdt_header header; /* libfdt checks a tree 8-byte aligned */
	int err;

	if (limit > size)
		return DTX_NO_ROOM;
	err = read_at(disk, at, item, limit);
	if (err)
		return err;
	for (uint32_t i = 0; i + sizeof(header) <= limit; i += TREE_ALIGN) {
		memcpy(&header, item + i, sizeof(header));
		if (fdt_magic(&header) == FDT_MAGIC && fdt_totalsize(&header) <= limit - i &&
		    !fdt_check_header(&header)) {
			memmove(out, item + i, fdt_totalsize(&header));
			return DTX_OK;
		}
	}
	return DTX_NO_STOCK;
}

typedef int (*item_reader)(const struct dtx_disk *disk, uint64_t at, uint32_t limit, void *out,
			   size_t size);

/* The boot package's item of that name, read by read. */
static int sunxi_package(const struct dtx_disk *disk, uint64_t at, const char *name,
			 item_reader read, void *out, size_t size)
{
	unsigned char head[SUNXI_ITEMS], item[SUNXI_ITEM_DATA + 8];
	int err = read_at(disk, at, head, sizeof(head));
	uint32_t count = le32(head + SUNXI_COUNT);

	if (err)
		return err;
	if (memcmp(head, SUNXI_MAGIC, sizeof(SUNXI_MAGIC)) || count > SUNXI_MAX_ITEMS)
		return DTX_NO_STOCK;
	for (uint32_t i = 0; i < count; i++) {
		err = read_at(disk, at + SUNXI_ITEMS + i * SUNXI_ITEM_SIZE, item, sizeof(item));
		if (err)
			return err;
		if (!strncmp((const char *)item, name, SUNXI_ITEM_DATA))
			return read(disk, at + le32(item + SUNXI_ITEM_DATA),
				    le32(item + SUNXI_ITEM_DATA + 4), out, size);
	}
	return DTX_NO_STOCK;
}

static int sunxi_item(const struct dtx_disk *disk, const char *name, item_reader read,
		      void *out, size_t size)
{
	int err = DTX_NO_STOCK;

	for (size_t i = 0; i < sizeof(SUNXI_PACKAGES) / sizeof(*SUNXI_PACKAGES); i++) {
		err = sunxi_package(disk, SUNXI_PACKAGES[i], name, read, out, size);
		if (err != DTX_NO_STOCK)
			return err;
	}
	return err;
}

static int sunxi(const struct dtx_disk *disk, void *out, size_t size)
{
	return sunxi_item(disk, SUNXI_TREE, tree_at, out, size);
}

static uint64_t pages(uint32_t bytes, uint32_t page)
{
	return (bytes + page - 1) / page;
}

/* The byte where the boot image's second stage starts, or 0. */
static int android_second(const struct dtx_disk *disk, uint64_t at, uint64_t *second)
{
	unsigned char header[ANDROID_HEADER];
	int err = read_at(disk, at, header, sizeof(header));
	uint32_t page = le32(header + ANDROID_PAGE_SIZE);

	*second = 0;
	if (err)
		return err;
	if (memcmp(header, ANDROID_MAGIC, strlen(ANDROID_MAGIC)) || !page ||
	    le32(header + ANDROID_VERSION) > ANDROID_SECOND_VERSION)
		return DTX_OK;
	*second = at + page * (1 + pages(le32(header + ANDROID_KERNEL_SIZE), page) +
			       pages(le32(header + ANDROID_RAMDISK_SIZE), page));
	return DTX_OK;
}

static int resource(const struct dtx_disk *disk, uint64_t at, void *out, size_t size)
{
	unsigned char header[RESOURCE_COUNT + 4], entry[RESOURCE_ENTRY_HEADER];
	int err = read_at(disk, at, header, sizeof(header));
	uint32_t count = le32(header + RESOURCE_COUNT);

	if (err)
		return err;
	if (memcmp(header, RESOURCE_MAGIC, strlen(RESOURCE_MAGIC)) || count > RESOURCE_MAX_ENTRIES)
		return DTX_NO_STOCK;
	for (uint32_t i = 0; i < count; i++) {
		uint64_t block = header[RESOURCE_TABLE] + (uint64_t)i * header[RESOURCE_ENTRY_BLOCKS];

		err = read_at(disk, at + block * SECTOR, entry, sizeof(entry));
		if (err)
			return err;
		if (!memcmp(entry, RESOURCE_ENTRY_MAGIC, strlen(RESOURCE_ENTRY_MAGIC)) &&
		    !memcmp(entry + RESOURCE_ENTRY_NAME, RESOURCE_TREE, sizeof(RESOURCE_TREE)))
			return tree_at(disk, at + le32(entry + RESOURCE_ENTRY_DATA) * SECTOR,
				       le32(entry + RESOURCE_ENTRY_DATA + 4), out, size);
	}
	return DTX_NO_STOCK;
}

static int rockchip(const struct dtx_disk *disk, void *out, size_t size)
{
	uint64_t boot, second;
	int err = gpt_partition(disk, BOOT_PARTITION, &boot);

	if (err || !boot)
		return err ? err : DTX_NO_STOCK;
	err = android_second(disk, boot, &second);
	if (err || !second)
		return err ? err : DTX_NO_STOCK;
	return resource(disk, second, out, size);
}

/* A multi-DTB name: 16 bytes in words stored backwards, padded with spaces or NULs. */
static void multi_name(const unsigned char *field, char *name)
{
	size_t length = 0;

	for (int i = 0; i < MULTI_NAME_SIZE; i++)
		name[i] = field[(i & ~3) + 3 - (i & 3)];
	for (int i = 0; i < MULTI_NAME_SIZE; i++)
		if (name[i] && name[i] != ' ')
			length = i + 1;
	name[length] = '\0';
}

/* What picks a multi-DTB entry, as stock U-Boot does: SoC, platform and RAM. */
struct pick {
	const char *soc, *ram;
	char platform[MULTI_NAME_SIZE + 1];
};

/* The entries matching pick, the platform too where with_platform; the last one in *found. */
static uint32_t multi_matches(const unsigned char *multi, uint32_t count, const struct pick *pick,
			      bool with_platform, const unsigned char **found)
{
	uint32_t matches = 0;

	for (uint32_t i = 0; i < count; i++) {
		const unsigned char *entry = multi + MULTI_ENTRIES + i * MULTI_ENTRY_SIZE;
		char soc[MULTI_NAME_SIZE + 1], platform[MULTI_NAME_SIZE + 1];
		char variant[MULTI_NAME_SIZE + 1];

		multi_name(entry, soc);
		multi_name(entry + MULTI_NAME_SIZE, platform);
		multi_name(entry + 2 * MULTI_NAME_SIZE, variant);
		if (!strcmp(soc, pick->soc) && !strcmp(variant, pick->ram) &&
		    (!with_platform || !strcmp(platform, pick->platform))) {
			matches++;
			*found = entry;
		}
	}
	return matches;
}

static int multi_entry(const unsigned char *multi, size_t length, const struct pick *pick,
		       void *out, size_t size)
{
	uint32_t count = le32(multi + MULTI_COUNT), matches = 0, offset, limit;
	const unsigned char *entry = NULL;

	if (le32(multi + MULTI_VERSION) != MULTI_SUPPORTED || count > MULTI_MAX_ENTRIES ||
	    MULTI_ENTRIES + count * MULTI_ENTRY_SIZE > length)
		return DTX_NO_STOCK;
	if (!pick->soc || !pick->ram)
		return DTX_NO_ENTRY;
	if (*pick->platform)
		matches = multi_matches(multi, count, pick, true, &entry);
	if (!matches)
		matches = multi_matches(multi, count, pick, false, &entry);
	if (matches != 1)
		return DTX_NO_ENTRY;
	offset = le32(entry + MULTI_ENTRY_DATA);
	limit = le32(entry + MULTI_ENTRY_DATA + 4);
	if (offset > length || limit > length - offset)
		return DTX_NO_STOCK;
	return copy_tree(multi + offset, limit, out, size);
}

/* One copy of the tree: gzip or not, one tree or a multi-DTB. */
static int amlogic_copy(const unsigned char *stored, unsigned char *multi, const struct pick *pick,
			const struct dtx_disk *disk, void *out, size_t size)
{
	const unsigned char *tree = stored;
	long length = AMLOGIC_TREE_SIZE;

	if (!memcmp(stored, GZIP_MAGIC, sizeof(GZIP_MAGIC))) {
		length = disk->gunzip(stored, AMLOGIC_TREE_SIZE, multi, MULTI_MAX);
		if (length < (long)sizeof(struct fdt_header))
			return DTX_NO_STOCK;
		tree = multi;
	}
	if (!memcmp(tree, MULTI_MAGIC, strlen(MULTI_MAGIC)))
		return multi_entry(tree, length, pick, out, size);
	return copy_tree(tree, length, out, size);
}

/* The platform stock Android's build.prop names, or "" where it names none that fits. */
static void stock_platform(const struct dtx_disk *disk, char *platform)
{
	char *prop = malloc(BUILD_PROP_MAX + 1);
	size_t length, keep;
	const char *at;

	*platform = '\0';
	if (!prop || vendor_file(disk, BUILD_PROP, prop, BUILD_PROP_MAX, &length)) {
		free(prop);
		return;
	}
	prop[length] = '\0';
	at = prop;
	while (at && strncmp(at, PLATFORM_KEY, strlen(PLATFORM_KEY))) {
		at = strchr(at, '\n');
		if (at)
			at++;
	}
	if (at) {
		at += strlen(PLATFORM_KEY);
		keep = strcspn(at, "\r\n");
		if (keep <= MULTI_NAME_SIZE) {
			memcpy(platform, at, keep);
			platform[keep] = '\0';
		}
	}
	free(prop);
}

static int amlogic(const struct dtx_disk *disk, const char *soc, const char *ram, void *out,
		   size_t size)
{
	unsigned char magic[sizeof(MPT_MAGIC)], *stored, *multi;
	struct pick pick = { .soc = soc, .ram = ram };
	int err = read_at(disk, MPT_AT, magic, sizeof(magic));

	if (err)
		return err;
	if (memcmp(magic, MPT_MAGIC, sizeof(MPT_MAGIC)))
		return DTX_NO_STOCK;
	stock_platform(disk, pick.platform);
	stored = malloc(AMLOGIC_TREE_SIZE);
	multi = malloc(MULTI_MAX);
	err = stored && multi ? DTX_NO_STOCK : DTX_NO_MEMORY;
	for (size_t i = 0; err == DTX_NO_STOCK && i < sizeof(AMLOGIC_TREES) / sizeof(*AMLOGIC_TREES);
	     i++) {
		err = read_at(disk, MPT_AT + AMLOGIC_TREES[i], stored, AMLOGIC_TREE_SIZE);
		if (!err)
			err = amlogic_copy(stored, multi, &pick, disk, out, size);
	}
	free(stored);
	free(multi);
	return err;
}

int dtx_stock(const struct dtx_disk *disk, const char *soc, const char *ram, void *out,
		size_t size)
{
	int (*const simple[])(const struct dtx_disk *, void *, size_t) = { sunxi, rockchip };
	int err;

	if (size < sizeof(struct fdt_header))
		return DTX_NO_ROOM;
	for (size_t i = 0; i < sizeof(simple) / sizeof(*simple); i++) {
		err = simple[i](disk, out, size);
		if (err != DTX_NO_STOCK)
			return err;
	}
	return amlogic(disk, soc, ram, out, size);
}

int dtx_stock_config(const struct dtx_disk *disk, void *out, size_t size)
{
	return sunxi_item(disk, SUNXI_UBOOT, packed_tree, out, size);
}
