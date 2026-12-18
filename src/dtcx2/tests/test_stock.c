// SPDX-License-Identifier: GPL-2.0-or-later
/* dtcx2_stock on synthetic disks: each vendor's layout, its fallbacks and refusals. */

#include <libfdt.h>
#include <stdint.h>
#include <stdlib.h>
#include <zlib.h>

#include "check.h"
#include "dtcx2.h"

#define DISK_SIZE (48u << 20)
#define TREE_ROOM 4096
#define OUT_SIZE 65536
#define SECTOR 512u
#define SUNXI_PACKAGE (24576 * SECTOR)
#define SUNXI_BACKUP (32800 * SECTOR)
#define BOOT_LBA 2048u
#define PAGE 2048u
#define RESERVED (36u << 20)
#define AMLOGIC_TREE (RESERVED + (4u << 20))

static unsigned char *disk;
/* libfdt reads a tree only at an 8-byte boundary */
static _Alignas(8) unsigned char tree[TREE_ROOM];
static _Alignas(8) unsigned char out[OUT_SIZE];

static int read_disk(void *context, uint64_t offset, void *buf, size_t size)
{
	(void)context;
	if (offset > DISK_SIZE || size > DISK_SIZE - offset)
		return 1;
	memcpy(buf, disk + offset, size);
	return 0;
}

static long gunzip(const void *in, size_t in_size, void *to, size_t to_size)
{
	z_stream stream = { .next_in = (Bytef *)in, .avail_in = in_size, .next_out = to,
			    .avail_out = to_size };
	long length = -1;

	if (inflateInit2(&stream, 15 + 16) != Z_OK)
		return -1;
	if (inflate(&stream, Z_FINISH) == Z_STREAM_END)
		length = stream.total_out;
	inflateEnd(&stream);
	return length;
}

static const struct dtcx2_disk DISK = { read_disk, gunzip, NULL };

static void put32(unsigned char *at, uint32_t value)
{
	for (int i = 0; i < 4; i++)
		at[i] = value >> (8 * i);
}

static void put64(unsigned char *at, uint64_t value)
{
	put32(at, value);
	put32(at + 4, value >> 32);
}

static void make_tree(const char *model)
{
	CHECK(!fdt_create_empty_tree(tree, sizeof(tree)));
	CHECK(!fdt_setprop_string(tree, 0, "model", model));
	CHECK(!fdt_pack(tree));
}

static int stock(const char *soc, const char *ram, size_t size)
{
	memset(out, 0, sizeof(out));
	return dtcx2_stock(&DISK, soc, ram, out, size);
}

static const char *model(void)
{
	return fdt_getprop(out, 0, "model", NULL);
}

static void blank(void)
{
	memset(disk, 0, DISK_SIZE);
}

static void sunxi_package(uint32_t at, const char *item_name)
{
	const uint32_t data = 0x800;

	memcpy(disk + at, "sunxi-package", 14);
	put32(disk + at + 0x20, 2);
	memcpy(disk + at + 0x40, "u-boot", 7);
	memcpy(disk + at + 0x40 + 0x170, item_name, strlen(item_name) + 1);
	put32(disk + at + 0x40 + 0x170 + 0x40, data);
	put32(disk + at + 0x40 + 0x170 + 0x44, TREE_ROOM);
	memcpy(disk + at + data, tree, fdt_totalsize(tree));
}

static void test_sunxi(void)
{
	blank();
	make_tree("package");
	sunxi_package(SUNXI_PACKAGE, "dtb");
	CHECK(stock(NULL, NULL, OUT_SIZE) == DTCX2_OK);
	CHECK_TEXT(model(), "package");

	blank();
	make_tree("backup");
	sunxi_package(SUNXI_PACKAGE, "dtbo");
	sunxi_package(SUNXI_BACKUP, "dtb");
	CHECK(stock(NULL, NULL, OUT_SIZE) == DTCX2_OK);
	CHECK_TEXT(model(), "backup");

	CHECK(stock(NULL, NULL, fdt_totalsize(tree) - 1) == DTCX2_NO_ROOM);
}

static void test_sunxi_config(void)
{
	const uint32_t data = 0x800, code = 0x104;
	unsigned char *package = disk + SUNXI_PACKAGE;

	blank();
	make_tree("sys_config");
	memcpy(package, "sunxi-package", 14);
	put32(package + 0x20, 1);
	memcpy(package + 0x40, "u-boot", 7);
	put32(package + 0x40 + 0x40, data);
	put32(package + 0x40 + 0x44, code + TREE_ROOM);
	memset(package + data, 0xea, code);
	memcpy(package + data + code, tree, fdt_totalsize(tree));
	memset(out, 0, sizeof(out));
	CHECK(dtcx2_stock_config(&DISK, out, OUT_SIZE) == DTCX2_OK);
	CHECK_TEXT(model(), "sys_config");
	CHECK(dtcx2_stock_config(&DISK, out, code + TREE_ROOM - 1) == DTCX2_NO_ROOM);

	blank();
	make_tree("kernel");
	sunxi_package(SUNXI_PACKAGE, "dtb");
	CHECK(dtcx2_stock_config(&DISK, out, OUT_SIZE) == DTCX2_NO_STOCK);
}

static void gpt_boot(uint32_t version)
{
	const char name[] = "boot";
	unsigned char *entry = disk + 2 * SECTOR + 128;
	unsigned char *boot = disk + BOOT_LBA * SECTOR;
	unsigned char *second = boot + 3 * PAGE, *resource_entry = second + SECTOR;

	memcpy(disk + SECTOR, "EFI PART", 8);
	put64(disk + SECTOR + 72, 2);
	put32(disk + SECTOR + 80, 2);
	put32(disk + SECTOR + 84, 128);
	memcpy(disk + 2 * SECTOR + 56, "u\0b\0o\0o\0t\0", 10);
	put64(entry + 32, BOOT_LBA);
	for (size_t i = 0; i < sizeof(name) - 1; i++)
		entry[56 + 2 * i] = name[i];
	memcpy(boot, "ANDROID!", 8);
	put32(boot + 8, PAGE + 1);
	put32(boot + 16, 0);
	put32(boot + 36, PAGE);
	put32(boot + 40, version);
	memcpy(second, "RSCE", 4);
	second[9] = 1;
	second[10] = 1;
	put32(second + 12, 1);
	memcpy(resource_entry, "ENTR", 4);
	memcpy(resource_entry + 4, "rk-kernel.dtb", 14);
	put32(resource_entry + 260, 2);
	put32(resource_entry + 264, fdt_totalsize(tree));
	memcpy(second + 2 * SECTOR, tree, fdt_totalsize(tree));
}

static void test_rockchip(void)
{
	blank();
	make_tree("resource");
	gpt_boot(2);
	CHECK(stock(NULL, NULL, OUT_SIZE) == DTCX2_OK);
	CHECK_TEXT(model(), "resource");

	blank();
	gpt_boot(3);
	CHECK(stock(NULL, NULL, OUT_SIZE) == DTCX2_NO_STOCK);
}

/* One AML_ v2 container of two entries, each this tree. */
static size_t multi_dtb(unsigned char *at, const char *second_soc)
{
	const char *socs[] = { "gxlx2", second_soc }, *platforms[] = { "p291", "p271" };
	const uint32_t first = 0x200;

	memcpy(at, "AML_", 4);
	put32(at + 4, 2);
	put32(at + 8, 2);
	for (int i = 0; i < 2; i++) {
		unsigned char *entry = at + 12 + i * 56;
		const char *names[] = { socs[i], platforms[i], "2g" };

		for (int n = 0; n < 3; n++) {
			unsigned char field[16];

			memset(field, ' ', sizeof(field));
			memcpy(field, names[n], strlen(names[n]));
			for (int b = 0; b < 16; b++)
				entry[16 * n + b] = field[(b & ~3) + 3 - (b & 3)];
		}
		put32(entry + 48, first + i * TREE_ROOM);
		put32(entry + 52, TREE_ROOM);
		memcpy(at + first + i * TREE_ROOM, tree, fdt_totalsize(tree));
	}
	return 0x200 + 2 * TREE_ROOM;
}

static void reserved(void)
{
	blank();
	memcpy(disk + RESERVED, "MPT", 4);
}

static void test_amlogic(void)
{
	unsigned char multi[0x200 + 2 * TREE_ROOM];
	size_t length;
	uLongf packed;
	z_stream stream = { 0 };

	make_tree("multi");
	reserved();
	multi_dtb(disk + AMLOGIC_TREE, "gxl");
	CHECK(stock("gxlx2", "2g", OUT_SIZE) == DTCX2_OK);
	CHECK_TEXT(model(), "multi");
	CHECK(stock("gxlx2", "1g", OUT_SIZE) == DTCX2_NO_ENTRY);
	CHECK(stock(NULL, NULL, OUT_SIZE) == DTCX2_NO_ENTRY);

	reserved();
	multi_dtb(disk + AMLOGIC_TREE, "gxlx2");
	CHECK(stock("gxlx2", "2g", OUT_SIZE) == DTCX2_NO_ENTRY);

	reserved();
	length = multi_dtb(multi, "gxl");
	CHECK(deflateInit2(&stream, Z_BEST_COMPRESSION, Z_DEFLATED, 15 + 16, 8,
			   Z_DEFAULT_STRATEGY) == Z_OK);
	stream.next_in = multi;
	stream.avail_in = length;
	stream.next_out = disk + AMLOGIC_TREE + (256 << 10);
	stream.avail_out = 256 << 10;
	CHECK(deflate(&stream, Z_FINISH) == Z_STREAM_END);
	packed = stream.total_out;
	deflateEnd(&stream);
	CHECK(packed > 0);
	CHECK(stock("gxlx2", "2g", OUT_SIZE) == DTCX2_OK);
	CHECK_TEXT(model(), "multi");
}

static void test_nothing(void)
{
	blank();
	CHECK(stock("gxlx2", "2g", OUT_SIZE) == DTCX2_NO_STOCK);
}

int main(void)
{
	disk = malloc(DISK_SIZE);
	if (!disk)
		return 1;
	test_sunxi();
	test_sunxi_config();
	test_rockchip();
	test_amlogic();
	test_nothing();
	free(disk);
	DONE();
}
