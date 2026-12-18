// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * dtcx2 on the host, for tests and for trying a rules blob on a box's tree:
 *
 *   dtcx2 translate <rules> <vendor.dtb> <out.dtb>   report on stdout: kind, what, where
 *   dtcx2 detect <vendor.dtb> <rules>...             the rules blob that reads the tree
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "dtcx2.h"

#define OUT_SIZE (4 * 1024 * 1024)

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

static int translate(const char *rules_path, const char *vendor_path, const char *out_path)
{
	void *rules = slurp(rules_path), *vendor = slurp(vendor_path), *out = malloc(OUT_SIZE);
	int err = DTCX2_BAD_TREE;

	if (rules && vendor && out)
		err = dtcx2_translate(vendor, rules, out, OUT_SIZE, print_note, stdout);
	if (!err) {
		FILE *file = fopen(out_path, "wb");
		unsigned char *header = out;
		size_t size = (size_t)header[4] << 24 | header[5] << 16 | header[6] << 8 | header[7];

		if (!file || fwrite(out, 1, size, file) != size)
			err = DTCX2_NO_ROOM;
		if (file)
			fclose(file);
	}
	if (err)
		fprintf(stderr, "dtcx2: %s\n", dtcx2_strerror(err));
	free(rules);
	free(vendor);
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

int main(int argc, char **argv)
{
	if (argc == 5 && !strcmp(argv[1], "translate"))
		return translate(argv[2], argv[3], argv[4]);
	if (argc >= 4 && !strcmp(argv[1], "detect"))
		return detect(argv[2], argc - 3, argv + 3);
	fprintf(stderr, "usage: dtcx2 translate <rules> <vendor.dtb> <out.dtb>\n"
			"       dtcx2 detect <vendor.dtb> <rules>...\n");
	return EXIT_FAILURE;
}
