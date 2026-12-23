// SPDX-License-Identifier: GPL-2.0+
#include <elf.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "pack.h"

#define ALIGN 8
#define TEXT 256
#define ANY_FIELD "-"

static char error[TEXT];

static const char *fail(const char *format, ...)
{
	va_list args;

	va_start(args, format);
	vsnprintf(error, sizeof(error), format, args);
	va_end(args);
	return error;
}

static uint64_t align(uint64_t n)
{
	return (n + ALIGN - 1) & ~(uint64_t)(ALIGN - 1);
}

static int overlaps(uint64_t start, uint64_t end, uint64_t other_start, uint64_t other_end)
{
	return start < other_end && other_start < end;
}

static uint64_t field(const char *text)
{
	return strcmp(text, ANY_FIELD) ? strtoull(text, 0, 0) : ANY;
}

/* rockchip.conf: soc, midr, gic, cbar and cluster cores a row; # starts a comment */
const char *find_soc(const char *conf, const char *soc, struct key *key)
{
	char *copy = strdup(conf), *rest, *line;
	char name[TEXT], midr[TEXT], gic[TEXT], cbar[TEXT], cores[TEXT];

	for (line = strtok_r(copy, "\n", &rest); line; line = strtok_r(0, "\n", &rest)) {
		line[strcspn(line, "#")] = 0;
		if (sscanf(line, "%255s %255s %255s %255s %255s", name, midr, gic, cbar,
			   cores) == 5 && !strcmp(name, soc)) {
			*key = (struct key){ strtoull(midr, 0, 0) & MIDR_CORE_MASK, field(gic),
					     field(cbar), field(cores) };
			free(copy);
			return 0;
		}
	}
	free(copy);
	return fail("%s is not in the SoC config", soc);
}

/* Each loaded segment of a little-endian ELF64, as binman puts BL31 in a FIT */
const char *add_bl31(struct input *input, const uint8_t *elf, size_t size)
{
	Elf64_Ehdr header;
	Elf64_Phdr program;
	uint32_t i;

	if (size < sizeof(header))
		return fail("not a little-endian ELF64");
	memcpy(&header, elf, sizeof(header));
	if (memcmp(header.e_ident, ELFMAG, SELFMAG) || header.e_ident[EI_CLASS] != ELFCLASS64 ||
	    header.e_ident[EI_DATA] != ELFDATA2LSB)
		return fail("not a little-endian ELF64");
	if (header.e_phentsize != sizeof(program) ||
	    header.e_phoff + (uint64_t)header.e_phnum * sizeof(program) > size)
		return fail("its program headers run past the file");
	input->bl31_entry = header.e_entry;
	for (i = 0; i < header.e_phnum; i++) {
		memcpy(&program, elf + header.e_phoff + i * sizeof(program), sizeof(program));
		if (program.p_type != PT_LOAD || !program.p_filesz)
			continue;
		if (program.p_offset + program.p_filesz > size)
			return fail("a segment runs past the file");
		if (input->segments == MAX_SEGMENTS - 1)
			return fail("more than %d segments", MAX_SEGMENTS - 1);
		input->segment[input->segments++] =
			(struct blob){ program.p_paddr, elf + program.p_offset, program.p_filesz };
	}
	return 0;
}

/* U-Boot finds its tree right after its own image, as mainline's SPL appends it */
const char *add_u_boot(struct input *input, const uint8_t *nodtb, size_t nodtb_size,
		       const uint8_t *dtb, size_t dtb_size, uint64_t text_base)
{
	uint64_t tree = align(nodtb_size);
	uint8_t *data;

	if (input->segments == MAX_SEGMENTS)
		return fail("more than %d segments", MAX_SEGMENTS);
	data = calloc(1, tree + dtb_size);
	memcpy(data, nodtb, nodtb_size);
	memcpy(data + tree, dtb, dtb_size);
	input->bl33_entry = text_base;
	input->fdt = text_base + tree;
	input->segment[input->segments++] = (struct blob){ text_base, data, tree + dtb_size };
	return 0;
}

static const char *check(const struct input *input, uint64_t base, uint64_t image_size)
{
	const uint64_t reserved[][2] = { { base, base + image_size }, { ATAGS_START, ATAGS_END } };
	uint32_t i, j;

	for (i = 0; i < input->segments; i++) {
		const struct blob *a = &input->segment[i];

		for (j = 0; j < sizeof(reserved) / sizeof(reserved[0]); j++)
			if (overlaps(a->load, a->load + a->size, reserved[j][0], reserved[j][1]))
				return fail("%#llx-%#llx overlaps %#llx-%#llx",
					    (unsigned long long)a->load,
					    (unsigned long long)(a->load + a->size),
					    (unsigned long long)reserved[j][0],
					    (unsigned long long)reserved[j][1]);
		for (j = i + 1; j < input->segments; j++) {
			const struct blob *b = &input->segment[j];

			if (overlaps(a->load, a->load + a->size, b->load, b->load + b->size))
				return fail("%#llx-%#llx overlaps %#llx-%#llx",
					    (unsigned long long)a->load,
					    (unsigned long long)(a->load + a->size),
					    (unsigned long long)b->load,
					    (unsigned long long)(b->load + b->size));
		}
	}
	return 0;
}

const char *pack(const uint8_t *router, size_t router_size, uint64_t base, uint64_t table_offset,
		 const struct input *inputs, uint32_t count, uint8_t **image, size_t *image_size)
{
	uint64_t segments = 0, data_size = 0, offset, at;
	struct segment *segment;
	struct table *table;
	const char *wrong;
	uint8_t *out;
	uint32_t i, j, first = 0;

	if (table_offset % ALIGN)
		return fail("the table offset %#llx is not %d-aligned",
			    (unsigned long long)table_offset, ALIGN);
	if (router_size > table_offset)
		return fail("the router is %zu B, its table starts at %llu", router_size,
			    (unsigned long long)table_offset);
	for (i = 0; i < count; i++) {
		for (j = 0; j < i; j++)
			if (keys_overlap(&inputs[j].key, &inputs[i].key))
				return fail("one chip would match two routes");
		for (j = 0; j < inputs[i].segments; j++)
			data_size += align(inputs[i].segment[j].size);
		segments += inputs[i].segments;
	}
	offset = align(sizeof(*table) + count * sizeof(struct route) +
		       segments * sizeof(struct segment));
	*image_size = table_offset + offset + data_size;
	for (i = 0; i < count; i++)
		if ((wrong = check(&inputs[i], base, *image_size)))
			return wrong;

	out = calloc(1, *image_size);
	memcpy(out, router, router_size);
	table = (struct table *)(out + table_offset);
	table->magic = TABLE_MAGIC;
	table->routes = count;
	segment = (struct segment *)&table->route[count];
	at = offset;
	for (i = 0; i < count; i++) {
		const struct input *input = &inputs[i];

		table->route[i] = (struct route){
			.key = input->key,
			.segments = input->segments,
			.bl31_entry = input->bl31_entry,
			.bl33_entry = input->bl33_entry,
			.fdt = input->fdt,
			.first = first,
		};
		for (j = 0; j < input->segments; j++) {
			const struct blob *blob = &input->segment[j];

			*segment++ = (struct segment){ blob->load, at, blob->size };
			memcpy((uint8_t *)table + at, blob->data, blob->size);
			at += align(blob->size);
		}
		first += input->segments;
	}
	*image = out;
	return 0;
}
