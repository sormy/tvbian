// SPDX-License-Identifier: GPL-2.0+
#include "table.h"

static int fields_overlap(uint64_t a, uint64_t b)
{
	return a == b || a == ANY || b == ANY;
}

/* some chip would match both */
int keys_overlap(const struct key *a, const struct key *b)
{
	return fields_overlap(a->midr, b->midr) && fields_overlap(a->gic, b->gic) &&
	       fields_overlap(a->cbar, b->cbar) &&
	       fields_overlap(a->cluster_cores, b->cluster_cores);
}

const struct route *find_route(const struct table *table, const struct key *chip)
{
	uint32_t i;

	if (table->magic != TABLE_MAGIC)
		return 0;
	for (i = 0; i < table->routes; i++)
		if (keys_overlap(&table->route[i].key, chip))
			return &table->route[i];
	return 0;
}

const struct segment *table_segments(const struct table *table)
{
	return (const struct segment *)&table->route[table->routes];
}
