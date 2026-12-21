/* SPDX-License-Identifier: GPL-2.0+ */
/* Packs each SoC's BL31 and U-Boot behind the router, as the table in table.h */
#ifndef PACK_H
#define PACK_H

#include <stddef.h>
#include <stdint.h>

#define MAX_SEGMENTS 8
#define ATAGS_START 0x1fe000 /* what the box's own loader left for BL31 and U-Boot */
#define ATAGS_END 0x200000

struct blob {
	uint64_t load;
	const uint8_t *data;
	uint32_t size;
};

struct input {
	uint64_t midr;
	uint64_t cbar;
	uint64_t bl31_entry;
	uint64_t bl33_entry;
	uint64_t fdt;
	uint32_t segments;
	struct blob segment[MAX_SEGMENTS];
};

/* Each returns 0, or what is wrong */
const char *find_soc(const char *conf, const char *soc, uint64_t *midr, uint64_t *cbar);
const char *add_bl31(struct input *input, const uint8_t *elf, size_t size);
const char *add_u_boot(struct input *input, const uint8_t *nodtb, size_t nodtb_size,
		       const uint8_t *dtb, size_t dtb_size, uint64_t text_base);
const char *pack(const uint8_t *router, size_t router_size, uint64_t base, uint64_t table_offset,
		 const struct input *inputs, uint32_t count, uint8_t **image, size_t *image_size);

#endif
