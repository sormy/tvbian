// SPDX-License-Identifier: GPL-2.0+
/* The packer, and the router's lookup reading what it packed */
#include <elf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../pack.h"
#include "../table.h"

#define BASE 0x0a000000
#define TABLE_OFFSET 0x1000
#define MIDR_A53 0x4100d030
#define MIDR_A55 0x4100d050
#define MIDR_A35 0x4100d040
#define CBAR_RK3528 0xfed00000
#define CBAR_OTHER 0xff810000
#define SOCS 5
#define TEXT_BASE 0x800000
#define BL31_ENTRY 0x40000
#define BL31_SRAM 0xfe48d000
#define BL31_SIZE 100
#define SRAM_SIZE 16
#define NODTB_SIZE 13
#define TREE (TEXT_BASE + 16)
#define ROUTER_SIZE 40
/* CONF, the SoC config, comes from the Makefile */

static int checks, failures;
static uint8_t bl31[4096], bl31_code[BL31_SIZE], bl31_sram[SRAM_SIZE], nodtb[NODTB_SIZE];
static const uint8_t dtb[] = { 0xd0, 0x0d, 0xfe, 0xed };
static size_t bl31_size;

#define CHECK(condition) \
	do { \
		checks++; \
		if (!(condition)) { \
			failures++; \
			fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #condition); \
		} \
	} while (0)
#define REFUSES(expression, words) \
	do { \
		const char *wrong = (expression); \
		CHECK(wrong && strstr(wrong, (words))); \
	} while (0)

/* a little-endian ELF64 with BL31's two segments: DRAM, then SRAM */
static void make_bl31(void)
{
	const struct blob segments[] = { { BL31_ENTRY, bl31_code, BL31_SIZE },
					 { BL31_SRAM, bl31_sram, SRAM_SIZE } };
	const int count = sizeof(segments) / sizeof(segments[0]);
	Elf64_Ehdr header = { .e_entry = BL31_ENTRY, .e_phoff = sizeof(header),
			      .e_phentsize = sizeof(Elf64_Phdr), .e_phnum = count };
	size_t at = sizeof(header) + count * sizeof(Elf64_Phdr);
	int i;

	memset(bl31_code, 0xaa, BL31_SIZE);
	memset(bl31_sram, 0xbb, SRAM_SIZE);
	memset(nodtb, 0x11, NODTB_SIZE);
	memcpy(header.e_ident, ELFMAG, SELFMAG);
	header.e_ident[EI_CLASS] = ELFCLASS64;
	header.e_ident[EI_DATA] = ELFDATA2LSB;
	memcpy(bl31, &header, sizeof(header));
	for (i = 0; i < count; i++) {
		Elf64_Phdr program = { .p_type = PT_LOAD, .p_offset = at,
				       .p_vaddr = segments[i].load, .p_paddr = segments[i].load,
				       .p_filesz = segments[i].size, .p_memsz = segments[i].size };

		memcpy(bl31 + sizeof(header) + i * sizeof(program), &program, sizeof(program));
		memcpy(bl31 + at, segments[i].data, segments[i].size);
		at += segments[i].size;
	}
	bl31_size = at;
}

static const struct key RK3528 = { MIDR_A53, 0, CBAR_RK3528, ANY };
static const char *const socs[SOCS] = { "rk3528", "rk3399", "rk3328", "rk3568", "rk3588" };

static struct input route_for(struct key key, uint64_t text_base)
{
	struct input input = { .key = key };

	CHECK(!add_bl31(&input, bl31, bl31_size));
	CHECK(!add_u_boot(&input, nodtb, NODTB_SIZE, dtb, sizeof(dtb), text_base));
	return input;
}

static const struct table *packed(const struct input *inputs, uint32_t count, uint8_t **image)
{
	static const uint8_t router[ROUTER_SIZE] = { 0x14 };
	size_t size;

	CHECK(!pack(router, ROUTER_SIZE, BASE, TABLE_OFFSET, inputs, count, image, &size));
	return (const struct table *)(*image + TABLE_OFFSET);
}

static void test_one_route(void)
{
	struct input input = route_for(RK3528, TEXT_BASE);
	const struct table *table;
	const struct segment *segment;
	const uint8_t *data;
	uint8_t *image;

	table = packed(&input, 1, &image);
	segment = table_segments(table);
	CHECK(image[0] == 0x14);
	CHECK(table->magic == TABLE_MAGIC && table->routes == 1);
	CHECK(!memcmp(&table->route[0].key, &RK3528, sizeof(RK3528)));
	CHECK(table->route[0].bl31_entry == BL31_ENTRY);
	CHECK(table->route[0].bl33_entry == TEXT_BASE && table->route[0].fdt == TREE);
	CHECK(table->route[0].segments == 3 && table->route[0].first == 0);
	CHECK(segment[0].load == BL31_ENTRY && segment[0].size == BL31_SIZE);
	CHECK(segment[1].load == BL31_SRAM && segment[1].size == SRAM_SIZE);
	CHECK(segment[2].load == TEXT_BASE && segment[2].size == TREE - TEXT_BASE + sizeof(dtb));
	CHECK(segment[0].offset % 8 == 0);
	CHECK(!memcmp((const uint8_t *)table + segment[0].offset, bl31_code, BL31_SIZE));
	data = (const uint8_t *)table + segment[2].offset;
	CHECK(!memcmp(data, nodtb, NODTB_SIZE) && !data[NODTB_SIZE]);
	CHECK(!memcmp(data + (TREE - TEXT_BASE), dtb, sizeof(dtb)));
	free(image);
}

static void test_refusals(void)
{
	struct input two[] = { route_for(RK3528, TEXT_BASE), route_for(RK3528, TEXT_BASE) };
	struct input wild[] = { route_for(RK3528, TEXT_BASE),
				route_for((struct key){ MIDR_A53, 0, ANY, ANY }, TEXT_BASE) };
	struct input on_bl31 = route_for(RK3528, BL31_ENTRY);
	struct input on_atags = route_for(RK3528, ATAGS_START);
	struct input on_router = route_for(RK3528, BASE + TABLE_OFFSET);
	struct input empty = { 0 };
	uint8_t router[TABLE_OFFSET + 1] = { 0 }, zeros[sizeof(Elf64_Ehdr)] = { 0 }, *image;
	size_t size;

	REFUSES(pack(router, sizeof(router), BASE, TABLE_OFFSET, two, 1, &image, &size),
		"its table starts");
	REFUSES(pack(router, 1, BASE, TABLE_OFFSET + 1, two, 1, &image, &size), "not 8-aligned");
	REFUSES(pack(router, 1, BASE, TABLE_OFFSET, two, 2, &image, &size), "match two routes");
	REFUSES(pack(router, 1, BASE, TABLE_OFFSET, wild, 2, &image, &size), "match two routes");
	REFUSES(pack(router, 1, BASE, TABLE_OFFSET, &on_bl31, 1, &image, &size), "overlaps");
	REFUSES(pack(router, 1, BASE, TABLE_OFFSET, &on_atags, 1, &image, &size), "overlaps");
	REFUSES(pack(router, 1, BASE, TABLE_OFFSET, &on_router, 1, &image, &size), "overlaps");
	REFUSES(add_bl31(&empty, zeros, sizeof(zeros)), "ELF64");
	REFUSES(add_bl31(&empty, bl31, sizeof(Elf64_Ehdr)), "run past the file");
}

static void read_conf(char *conf, size_t size)
{
	FILE *file = fopen(CONF, "r");

	CHECK(file && fread(conf, 1, size - 1, file) > 0);
	if (file)
		fclose(file);
}

static void test_config(void)
{
	char conf[4096] = { 0 };
	struct key key;

	read_conf(conf, sizeof(conf));
	CHECK(!find_soc(conf, "rk3528", &key));
	CHECK(!memcmp(&key, &RK3528, sizeof(key)));
	CHECK(!find_soc("rk3568 0x412fd050 1 - 4  # a box\n", "rk3568", &key));
	CHECK(key.midr == MIDR_A55 && key.gic == 1 && key.cbar == ANY && key.cluster_cores == 4);
	REFUSES(find_soc("rk3568 0x412fd050 1 -\n", "rk3568", &key), "not in the SoC config");
	REFUSES(find_soc("# rk3399 0x1 1 - -\nrk3528 0x1 0 0x2 -\n", "rk3399", &key),
		"rk3399 is not in the SoC config");
}

/* every SoC of rockchip.conf packed together, then the chip each would read */
static void test_lookup(void)
{
	static const struct {
		struct key chip;
		int soc;
	} chips[] = {
		{ { MIDR_A53, 0, CBAR_RK3528, 0 }, 0 },
		{ { MIDR_A53, 1, 0xfee00000, 0 }, 1 },
		{ { MIDR_A53, 0, 0xff800000, 0 }, 2 },
		{ { MIDR_A55, 1, 0, 4 }, 3 },
		{ { MIDR_A55, 1, 0, 8 }, 4 },
		{ { MIDR_A53, 0, 0xfe900000, 0 }, -1 },
		{ { MIDR_A53, 0, CBAR_OTHER, 0 }, -1 },
		{ { MIDR_A55, 1, 0, 6 }, -1 },
		{ { MIDR_A55, 0, 0, 4 }, -1 },
		{ { MIDR_A35, 0, 0, 0 }, -1 },
	};
	char conf[4096] = { 0 };
	struct input inputs[SOCS];
	const struct route *route;
	struct table *table;
	uint8_t *image;
	size_t i;

	read_conf(conf, sizeof(conf));
	for (i = 0; i < SOCS; i++) {
		CHECK(!find_soc(conf, socs[i], &inputs[i].key));
		inputs[i] = route_for(inputs[i].key, TEXT_BASE);
	}
	table = (struct table *)packed(inputs, SOCS, &image);
	for (i = 0; i < sizeof(chips) / sizeof(chips[0]); i++) {
		route = find_route(table, &chips[i].chip);
		CHECK(chips[i].soc < 0 ? !route : route == &table->route[chips[i].soc]);
	}
	table->magic = 0;
	CHECK(!find_route(table, &chips[0].chip));
	free(image);
}

int main(void)
{
	make_bl31();
	test_one_route();
	test_refusals();
	test_config();
	test_lookup();
	printf("%d checks, %d failed\n", checks, failures);
	return failures != 0;
}
