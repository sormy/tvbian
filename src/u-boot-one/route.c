// SPDX-License-Identifier: GPL-2.0+
#include "table.h"

const struct route *find_route(const struct table *table, uint64_t midr, uint64_t cbar)
{
	uint32_t i;

	if (table->magic != TABLE_MAGIC)
		return 0;
	for (i = 0; i < table->routes; i++)
		if (table->route[i].midr == (midr & MIDR_CORE_MASK) && table->route[i].cbar == cbar)
			return &table->route[i];
	return 0;
}

const struct segment *table_segments(const struct table *table)
{
	return (const struct segment *)&table->route[table->routes];
}
