// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * dtcx2 on the host, for tests and for trying a rules blob on a box's tree:
 *
 *   dtcx2 translate [--config <config.dtb>] [--fact <key=value>]... <rules> <vendor.dtb>
 *         <out.dtb>          report on stdout: kind, what, where; config is sys_config's tree,
 *                            each fact one about the box (sdio=c8a1:0082)
 *   dtcx2 detect <vendor.dtb> <rules>...             the rules blob that reads the tree
 *   dtcx2 stock <disk> <out.dtb> [<soc> <ram>]       the stock tree on an eMMC or its dump
 *   dtcx2 config <disk> <out.dtb>                    sys_config's tree, where kept apart
 *   dtcx2 facts <disk>                               the facts its stock firmware states
 */

#include <fcntl.h>
#include <getopt.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <zlib.h>

#include "dtcx2.h"

#define OUT_SIZE (4 * 1024 * 1024)
#define MAX_FACTS 16
#define TRANSLATE_USAGE \
	"usage: dtcx2 translate [--config <config.dtb>] [--fact <key=value>]... <rules> " \
	"<vendor.dtb> <out.dtb>\n"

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

static int translate_usage(void)
{
	fprintf(stderr, TRANSLATE_USAGE);
	return EXIT_FAILURE;
}

static int translate(int argc, char **argv)
{
	static const struct option options[] = { { "config", required_argument, NULL, 'c' },
						 { "fact", required_argument, NULL, 'f' },
						 { 0 } };
	const char *facts[MAX_FACTS];
	const char *config_path = NULL;
	struct dtcx2_input in = { .facts = facts };
	void *rules, *out;
	int err = DTCX2_BAD_TREE, option;

	while ((option = getopt_long(argc, argv, "", options, NULL)) != -1) {
		if (option == 'c')
			config_path = optarg;
		else if (option == 'f' && in.nfacts < MAX_FACTS && strchr(optarg, '='))
			facts[in.nfacts++] = optarg;
		else
			return translate_usage();
	}
	if (argc - optind != 3)
		return translate_usage();
	rules = slurp(argv[optind]);
	in.vendor = slurp(argv[optind + 1]);
	in.config = config_path ? slurp(config_path) : NULL;
	out = malloc(OUT_SIZE);
	if (rules && in.vendor && (in.config || !config_path) && out)
		err = dtcx2_translate(&in, rules, out, OUT_SIZE, print_note, stdout);
	if (!err)
		err = write_tree(argv[optind + 2], out);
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

/* The facts the stock firmware states, one a line. */
static int facts(const char *disk_path)
{
	int fd = open(disk_path, O_RDONLY);
	struct dtcx2_disk disk = { read_file, gunzip, &fd };
	const char *found[MAX_FACTS];
	size_t count;

	if (fd < 0) {
		fprintf(stderr, "dtcx2: %s\n", dtcx2_strerror(DTCX2_READ_FAILED));
		return EXIT_FAILURE;
	}
	count = dtcx2_stock_facts(&disk, found, MAX_FACTS);
	for (size_t i = 0; i < count; i++)
		printf("%s\n", found[i]);
	close(fd);
	return EXIT_SUCCESS;
}

int main(int argc, char **argv)
{
	if (argc >= 2 && !strcmp(argv[1], "translate"))
		return translate(argc - 1, argv + 1);
	if (argc >= 4 && !strcmp(argv[1], "detect"))
		return detect(argv[2], argc - 3, argv + 3);
	if ((argc == 4 || argc == 6) && !strcmp(argv[1], "stock"))
		return stock(argv[2], argv[3], argc == 6 ? argv[4] : NULL, argc == 6 ? argv[5] : NULL,
			     false);
	if (argc == 4 && !strcmp(argv[1], "config"))
		return stock(argv[2], argv[3], NULL, NULL, true);
	if (argc == 3 && !strcmp(argv[1], "facts"))
		return facts(argv[2]);
	fprintf(stderr, TRANSLATE_USAGE
			"       dtcx2 detect <vendor.dtb> <rules>...\n"
			"       dtcx2 stock <disk> <out.dtb> [<soc> <ram>]\n"
			"       dtcx2 config <disk> <out.dtb>\n"
			"       dtcx2 facts <disk>\n");
	return EXIT_FAILURE;
}
