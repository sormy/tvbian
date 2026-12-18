// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * dtcx2 on the host, for tests and for trying a rules blob on a box's tree:
 *
 *   dtcx2 translate <rules> <vendor.dtb> <out.dtb> [<config.dtb>]   report on stdout: kind,
 *                                                     what, where; config is sys_config's tree
 *   dtcx2 detect <vendor.dtb> <rules>...             the rules blob that reads the tree
 *   dtcx2 stock <disk> <out.dtb> [<soc> <ram>]       the stock tree on an eMMC or its dump
 *   dtcx2 config <disk> <out.dtb>                    sys_config's tree, where kept apart
 */

#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <zlib.h>

#include "dtcx2.h"

#define OUT_SIZE (4 * 1024 * 1024)

static int write_tree(const char *path, const void *tree)
{
	const unsigned char *header = tree;
	size_t size = (size_t)header[4] << 24 | header[5] << 16 | header[6] << 8 | header[7];
	FILE *file = fopen(path, "wb");
	int err = !file || fwrite(tree, 1, size, file) != size ? DTCX2_NO_ROOM : DTCX2_OK;

	if (file)
		fclose(file);
	return err;
}

static void *slurp(const char *path)
{
	FILE *file = fopen(path, "rb");
	char *data = NULL;
	long size;

	if (!file)
		return NULL;
	if (!fseek(file, 0, SEEK_END) && (size = ftell(file)) > 0 && !fseek(file, 0, SEEK_SET)) {
		data = malloc(size);
		if (data && fread(data, 1, size, file) != (size_t)size) {
			free(data);
			data = NULL;
		}
	}
	fclose(file);
	return data;
}

static void print_note(void *context, const char *kind, const char *what, const char *where)
{
	fprintf(context, "%s\t%s\t%s\n", kind, what, where);
}

static int translate(const char *rules_path, const char *vendor_path, const char *out_path,
		     const char *config_path)
{
	void *rules = slurp(rules_path), *out = malloc(OUT_SIZE);
	struct dtcx2_input in = { slurp(vendor_path), config_path ? slurp(config_path) : NULL };
	int err = DTCX2_BAD_TREE;

	if (rules && in.vendor && (in.config || !config_path) && out)
		err = dtcx2_translate(&in, rules, out, OUT_SIZE, print_note, stdout);
	if (!err)
		err = write_tree(out_path, out);
	if (err)
		fprintf(stderr, "dtcx2: %s\n", dtcx2_strerror(err));
	free(rules);
	free((void *)in.vendor);
	free((void *)in.config);
	free(out);
	return err ? EXIT_FAILURE : EXIT_SUCCESS;
}

static int detect(const char *vendor_path, int count, char **paths)
{
	void *vendor = slurp(vendor_path);
	const void **rules = calloc(count, sizeof(*rules));
	int found = DTCX2_BAD_TREE;

	for (int i = 0; rules && i < count; i++)
		rules[i] = slurp(paths[i]);
	if (vendor && rules)
		found = dtcx2_detect(vendor, (const void *const *)rules, count);
	if (found >= 0)
		printf("%s\n", paths[found]);
	else
		fprintf(stderr, "dtcx2: %s\n", dtcx2_strerror(found));
	for (int i = 0; rules && i < count; i++)
		free((void *)rules[i]);
	free(rules);
	free(vendor);
	return found >= 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}

static int read_file(void *context, uint64_t offset, void *buf, size_t size)
{
	return pread(*(int *)context, buf, size, (off_t)offset) != (ssize_t)size;
}

static long gunzip(const void *in, size_t in_size, void *out, size_t out_size)
{
	/* zlib's window bits for a gzip header */
	const int gzip_window = 15 + 16;
	z_stream stream = { .next_in = (Bytef *)in, .avail_in = in_size, .next_out = out,
			    .avail_out = out_size };
	long length = -1;

	if (inflateInit2(&stream, gzip_window) != Z_OK)
		return -1;
	if (inflate(&stream, Z_FINISH) == Z_STREAM_END)
		length = stream.total_out;
	inflateEnd(&stream);
	return length;
}

/* The stock kernel tree, or sys_config's tree where config is asked for. */
static int stock(const char *disk_path, const char *out_path, const char *soc, const char *ram,
		 bool config)
{
	int fd = open(disk_path, O_RDONLY);
	struct dtcx2_disk disk = { read_file, gunzip, &fd };
	void *out = malloc(OUT_SIZE);
	int err = fd < 0 ? DTCX2_READ_FAILED : out ? DTCX2_OK : DTCX2_NO_MEMORY;

	if (!err)
		err = config ? dtcx2_stock_config(&disk, out, OUT_SIZE) :
			       dtcx2_stock(&disk, soc, ram, out, OUT_SIZE);
	if (!err)
		err = write_tree(out_path, out);
	if (err)
		fprintf(stderr, "dtcx2: %s\n", dtcx2_strerror(err));
	if (fd >= 0)
		close(fd);
	free(out);
	return err ? EXIT_FAILURE : EXIT_SUCCESS;
}

int main(int argc, char **argv)
{
	if ((argc == 5 || argc == 6) && !strcmp(argv[1], "translate"))
		return translate(argv[2], argv[3], argv[4], argc == 6 ? argv[5] : NULL);
	if (argc >= 4 && !strcmp(argv[1], "detect"))
		return detect(argv[2], argc - 3, argv + 3);
	if ((argc == 4 || argc == 6) && !strcmp(argv[1], "stock"))
		return stock(argv[2], argv[3], argc == 6 ? argv[4] : NULL, argc == 6 ? argv[5] : NULL,
			     false);
	if (argc == 4 && !strcmp(argv[1], "config"))
		return stock(argv[2], argv[3], NULL, NULL, true);
	fprintf(stderr, "usage: dtcx2 translate <rules> <vendor.dtb> <out.dtb> [<config.dtb>]\n"
			"       dtcx2 detect <vendor.dtb> <rules>...\n"
			"       dtcx2 stock <disk> <out.dtb> [<soc> <ram>]\n"
			"       dtcx2 config <disk> <out.dtb>\n");
	return EXIT_FAILURE;
}
