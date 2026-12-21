// SPDX-License-Identifier: GPL-2.0+
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "pack.h"

#define USAGE \
	"usage: pack <router.bin> <base> <table-offset> <rockchip.conf> <out> " \
	"<soc>,<bl31.elf>,<u-boot-nodtb.bin>,<u-boot.dtb>,<text-base>..."
#define FIRST_ROUTE 6
#define ROUTE_FIELDS 5

static void __attribute__((noreturn)) die(const char *what)
{
	fprintf(stderr, "pack: %s\n", what);
	exit(1);
}

static void check(const char *wrong)
{
	if (wrong)
		die(wrong);
}

/* the file and a NUL after it, so a config reads as a string */
static uint8_t *read_file(const char *path, size_t *size)
{
	FILE *file = fopen(path, "rb");
	uint8_t *data;
	long length;

	if (!file || fseek(file, 0, SEEK_END) || (length = ftell(file)) < 0 ||
	    fseek(file, 0, SEEK_SET))
		die(path);
	data = malloc(length + 1);
	if (fread(data, 1, length, file) != (size_t)length)
		die(path);
	fclose(file);
	data[length] = 0;
	*size = length;
	return data;
}

int main(int argc, char **argv)
{
	size_t router_size, conf_size, size, image_size, dtb_size;
	uint32_t count, i;
	struct input *inputs;
	uint8_t *router, *image, *data, *dtb;
	char *conf, *field[ROUTE_FIELDS], *rest;
	uint64_t base, table_offset;
	FILE *out;
	int f;

	if (argc <= FIRST_ROUTE)
		die(USAGE);
	router = read_file(argv[1], &router_size);
	base = strtoull(argv[2], 0, 0);
	table_offset = strtoull(argv[3], 0, 0);
	conf = (char *)read_file(argv[4], &conf_size);
	count = argc - FIRST_ROUTE;
	inputs = calloc(count, sizeof(*inputs));
	for (i = 0; i < count; i++) {
		rest = argv[FIRST_ROUTE + i];
		for (f = 0; f < ROUTE_FIELDS; f++)
			if (!(field[f] = strsep(&rest, ",")))
				die(USAGE);
		if (rest)
			die(USAGE);
		check(find_soc(conf, field[0], &inputs[i].midr, &inputs[i].cbar));
		data = read_file(field[1], &size);
		check(add_bl31(&inputs[i], data, size));
		data = read_file(field[2], &size);
		dtb = read_file(field[3], &dtb_size);
		check(add_u_boot(&inputs[i], data, size, dtb, dtb_size, strtoull(field[4], 0, 0)));
	}
	check(pack(router, router_size, base, table_offset, inputs, count, &image, &image_size));
	out = fopen(argv[5], "wb");
	if (!out || fwrite(image, 1, image_size, out) != image_size || fclose(out))
		die(argv[5]);
	return 0;
}
