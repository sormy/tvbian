/* SPDX-License-Identifier: GPL-2.0+ */
/* The routes the packer writes after the router: offsets count from the table's start */
#ifndef TABLE_H
#define TABLE_H

#include <stdint.h>

#define TABLE_MAGIC 0x52425654 /* "TVBR" */
#define MIDR_CORE_MASK 0xff00fff0 /* the implementer and part, not the variant or revision */

struct segment {
	uint64_t load;
	uint32_t offset;
	uint32_t size;
};

struct route {
	uint32_t midr;
	uint32_t segments;
	uint64_t cbar;
	uint64_t bl31_entry;
	uint64_t bl33_entry;
	uint64_t fdt;
	uint32_t first;
	uint32_t reserved;
};

struct table {
	uint32_t magic;
	uint32_t routes;
	struct route route[];
};

const struct route *find_route(const struct table *table, uint64_t midr, uint64_t cbar);
const struct segment *table_segments(const struct table *table);

#endif
