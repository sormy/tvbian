/* SPDX-License-Identifier: GPL-2.0+ */
/* The routes the packer writes after the router: offsets count from the table's start */
#ifndef TABLE_H
#define TABLE_H

#include <stdint.h>

#define TABLE_MAGIC 0x52425654 /* "TVBR" */
#define MIDR_CORE_MASK 0xff00fff0 /* the implementer and part, not the variant or revision */
#define ANY UINT64_MAX /* a field of a route's key it does not compare */

/* What the router reads of the chip it runs on; a register its core lacks reads 0 */
struct key {
	uint64_t midr;
	uint64_t gic;
	uint64_t cbar;
	uint64_t cluster_cores;
};

struct segment {
	uint64_t load;
	uint32_t offset;
	uint32_t size;
};

struct route {
	struct key key;
	uint64_t bl31_entry;
	uint64_t bl33_entry;
	uint64_t fdt;
	uint32_t first;
	uint32_t segments;
};

struct table {
	uint32_t magic;
	uint32_t routes;
	struct route route[];
};

int keys_overlap(const struct key *a, const struct key *b);
const struct route *find_route(const struct table *table, const struct key *chip);
const struct segment *table_segments(const struct table *table);

#endif
