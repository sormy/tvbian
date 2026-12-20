// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * dtx_stock and dtx_stock_facts on the reads a real factory eMMC served them. `record <disk> <fixture>
 * [<soc> <ram>]` runs them on an image and keeps each read and what they returned; with no
 * arguments every fixture in tests/backups/ is replayed, a read it does not hold failing.
 */

#include <fcntl.h>
#include <glob.h>
#include <libfdt.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>
#include <zlib.h>

#include "check.h"
#include "dtx.h"

#define FIXTURES "tests/backups/*.reads.gz"
static const char MAGIC[] = "DTXR2";
#define TREE_MAX (1u << 20)
#define FACTS_MAX 16
#define NAME_MAX_LENGTH 64
#define READS_MAX 4096

struct read {
	uint64_t offset;
	uint32_t size;
	unsigned char *bytes;
};

/* What the readers returned: an error, or a tree's size and checksum. */
struct result {
	int32_t err;
	uint32_t size, crc;
};

struct fixture {
	char soc[NAME_MAX_LENGTH], ram[NAME_MAX_LENGTH];
	struct result stock;
	uint32_t nfacts, nreads;
	char facts[FACTS_MAX][NAME_MAX_LENGTH];
	struct read reads[READS_MAX];
	int fd;
};

static long gunzip(const void *in, size_t in_size, void *to, size_t to_size)
{
	z_stream stream = { .next_in = (Bytef *)in, .avail_in = in_size, .next_out = to,
			    .avail_out = to_size };
	long length = -1;

	if (inflateInit2(&stream, 15 + 16) != Z_OK)
		return -1;
	if (inflate(&stream, Z_FINISH) == Z_STREAM_END)
		length = stream.total_out;
	inflateEnd(&stream);
	return length;
}

static int record_read(void *context, uint64_t offset, void *buf, size_t size)
{
	struct fixture *f = context;
	struct read *r = &f->reads[f->nreads];

	if (pread(f->fd, buf, size, (off_t)offset) != (ssize_t)size)
		return 1;
	for (uint32_t i = 0; i < f->nreads; i++)
		if (f->reads[i].offset == offset && f->reads[i].size == size)
			return 0;
	if (f->nreads == READS_MAX)
		return 1;
	r->offset = offset;
	r->size = size;
	r->bytes = malloc(size);
	if (!r->bytes)
		return 1;
	memcpy(r->bytes, buf, size);
	f->nreads++;
	return 0;
}

static int replay_read(void *context, uint64_t offset, void *buf, size_t size)
{
	const struct fixture *f = context;

	for (uint32_t i = 0; i < f->nreads; i++)
		if (f->reads[i].offset == offset && f->reads[i].size == size) {
			memcpy(buf, f->reads[i].bytes, size);
			return 0;
		}
	fprintf(stderr, "a read the fixture lacks: %zu bytes at %llu\n", size,
		(unsigned long long)offset);
	return 1;
}

static struct result tree_result(int err, const void *tree)
{
	struct result r = { .err = err };

	if (!err) {
		r.size = fdt_totalsize(tree);
		r.crc = crc32(0, tree, r.size);
	}
	return r;
}

/* The readers on disk, their results into f. */
static void run(struct fixture *f, const struct dtx_disk *disk)
{
	static unsigned char tree[TREE_MAX];
	const char *facts[FACTS_MAX];
	const char *soc = *f->soc ? f->soc : NULL, *ram = *f->ram ? f->ram : NULL;

	f->stock = tree_result(dtx_stock(disk, soc, ram, tree, sizeof(tree)), tree);
	f->nfacts = dtx_stock_facts(disk, facts, FACTS_MAX);
	for (uint32_t i = 0; i < f->nfacts; i++)
		snprintf(f->facts[i], NAME_MAX_LENGTH, "%s", facts[i]);
}

static int put(gzFile gz, const void *at, unsigned size)
{
	return gzwrite(gz, at, size) != (int)size;
}

static int get(gzFile gz, void *at, unsigned size)
{
	return gzread(gz, at, size) != (int)size;
}

static int save(const struct fixture *f, const char *path)
{
	gzFile gz = gzopen(path, "wb9");
	int err = !gz;

	err = err || put(gz, MAGIC, sizeof(MAGIC)) || put(gz, f->soc, sizeof(f->soc)) ||
	      put(gz, f->ram, sizeof(f->ram)) || put(gz, &f->stock, sizeof(f->stock)) ||
	      put(gz, &f->nfacts, sizeof(f->nfacts)) ||
	      put(gz, f->facts, sizeof(f->facts)) || put(gz, &f->nreads, sizeof(f->nreads));
	for (uint32_t i = 0; !err && i < f->nreads; i++)
		err = put(gz, &f->reads[i].offset, sizeof(f->reads[i].offset)) ||
		      put(gz, &f->reads[i].size, sizeof(f->reads[i].size)) ||
		      put(gz, f->reads[i].bytes, f->reads[i].size);
	return (gz && gzclose(gz) != Z_OK) || err;
}

static int load(struct fixture *f, const char *path)
{
	char magic[sizeof(MAGIC)];
	gzFile gz = gzopen(path, "rb");
	int err = !gz;

	err = err || get(gz, magic, sizeof(magic)) || memcmp(magic, MAGIC, sizeof(MAGIC)) ||
	      get(gz, f->soc, sizeof(f->soc)) || get(gz, f->ram, sizeof(f->ram)) ||
	      get(gz, &f->stock, sizeof(f->stock)) ||
	      get(gz, &f->nfacts, sizeof(f->nfacts)) || get(gz, f->facts, sizeof(f->facts)) ||
	      get(gz, &f->nreads, sizeof(f->nreads)) || f->nfacts > FACTS_MAX ||
	      f->nreads > READS_MAX;
	for (uint32_t i = 0; !err && i < f->nreads; i++) {
		struct read *r = &f->reads[i];

		err = get(gz, &r->offset, sizeof(r->offset)) || get(gz, &r->size, sizeof(r->size)) ||
		      !(r->bytes = malloc(r->size)) || get(gz, r->bytes, r->size);
	}
	if (gz)
		gzclose(gz);
	return err;
}

static void release(struct fixture *f)
{
	for (uint32_t i = 0; i < f->nreads; i++)
		free(f->reads[i].bytes);
}

static int record(int argc, char **argv)
{
	static struct fixture f;
	struct dtx_disk disk = { record_read, gunzip, &f };
	int err;

	if (argc != 4 && argc != 6) {
		fprintf(stderr, "usage: test_backups record <disk> <fixture> [<soc> <ram>]\n");
		return 2;
	}
	f.fd = open(argv[2], O_RDONLY);
	if (f.fd < 0)
		return 1;
	if (argc == 6) {
		snprintf(f.soc, sizeof(f.soc), "%s", argv[4]);
		snprintf(f.ram, sizeof(f.ram), "%s", argv[5]);
	}
	run(&f, &disk);
	close(f.fd);
	err = save(&f, argv[3]);
	printf("%s: stock %d, %u bytes; %u facts; %u reads\n", argv[3], f.stock.err, f.stock.size,
	       f.nfacts, f.nreads);
	release(&f);
	return err;
}

static void replay(const char *path)
{
	static struct fixture want, have;
	struct dtx_disk disk = { replay_read, gunzip, &want };

	memset(&want, 0, sizeof(want));
	CHECK(!load(&want, path));
	memset(&have, 0, sizeof(have));
	memcpy(have.soc, want.soc, sizeof(want.soc));
	memcpy(have.ram, want.ram, sizeof(want.ram));
	run(&have, &disk);
	CHECK(!memcmp(&have.stock, &want.stock, sizeof(want.stock)));
	CHECK(have.nfacts == want.nfacts);
	for (uint32_t i = 0; i < want.nfacts && i < have.nfacts; i++)
		CHECK_TEXT(have.facts[i], want.facts[i]);
	if (failures)
		fprintf(stderr, "in %s\n", path);
	release(&want);
}

int main(int argc, char **argv)
{
	glob_t fixtures;

	if (argc > 1 && !strcmp(argv[1], "record"))
		return record(argc, argv);
	CHECK(!glob(FIXTURES, 0, NULL, &fixtures));
	for (size_t i = 0; i < fixtures.gl_pathc; i++)
		replay(fixtures.gl_pathv[i]);
	globfree(&fixtures);
	DONE();
}
