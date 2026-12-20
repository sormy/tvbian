/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * dtcx2: a vendor device tree written in mainline's dialect, on the fly, by a rules blob that
 * tools/dtcx/rules.py compiles from the vendor dialect's vocabulary and mainline's SoC tree.
 */
#ifndef DTCX2_H
#define DTCX2_H

#include <stddef.h>
#include <stdint.h>

enum dtcx2_error {
	DTCX2_OK = 0,
	DTCX2_NO_MEMORY = -1,
	DTCX2_BAD_TREE = -2,
	DTCX2_BAD_RULES = -3,
	DTCX2_NO_ROOM = -4,
	DTCX2_UNRESOLVED_REFERENCE = -5,
	DTCX2_NO_RULES = -6,
	DTCX2_AMBIGUOUS = -7,
	DTCX2_NO_STOCK = -8,
	DTCX2_NO_ENTRY = -9,
	DTCX2_READ_FAILED = -10,
};

/*
 * One decision the translation made away from the vendor tree: kind is none, unresolved,
 * dormant, unsupported or unknown, as translate.py's report names them.
 */
typedef void (*dtcx2_note)(void *context, const char *kind, const char *what, const char *where);

/* Which rules blob reads this tree: its index, DTCX2_NO_RULES or DTCX2_AMBIGUOUS. */
int dtcx2_detect(const void *tree, const void *const *rules, int count);

/* What dtcx2_translate reads: the stock tree, and what the box keeps beside it or reports. */
struct dtcx2_input {
	const void *vendor; /* the stock kernel tree */
	const void *config; /* sys_config's tree, where the boot package keeps it apart; or NULL */
	/* facts about the box, key=value as a board's BOARD_FACTS writes them (sdio=c8a1:0082) */
	const char *const *facts;
	size_t nfacts;
};

/* The vendor tree in mainline's dialect, written into out: DTCX2_OK or an error. */
int dtcx2_translate(const struct dtcx2_input *in, const void *rules, void *out, size_t size,
		    dtcx2_note note, void *context);

/* A vendor's eMMC, or a dump of one, as dtcx2_stock reads it. */
struct dtcx2_disk {
	/* size bytes at offset into buf: 0, or nonzero where the read failed */
	int (*read)(void *context, uint64_t offset, void *buf, size_t size);
	/* a gzip stream inflated into out: the bytes written, or negative */
	long (*gunzip)(const void *in, size_t in_size, void *out, size_t out_size);
	void *context;
};

/*
 * The stock kernel tree, where its vendor's eMMC keeps it, copied into out. soc and ram name the
 * entry of an Amlogic multi-DTB, as its stock U-Boot does (gxlx2, 2g); NULL where there is none.
 */
int dtcx2_stock(const struct dtcx2_disk *disk, const char *soc, const char *ram, void *out,
		size_t size);

/*
 * sys_config's tree, where an Allwinner boot package keeps it apart: inside its item u-boot, as a
 * 5.4 image packs it. out holds the item while it is searched.
 */
int dtcx2_stock_config(const struct dtcx2_disk *disk, void *out, size_t size);

/*
 * Facts about the box its stock firmware states in the files it installs, key=value as
 * dtcx2_input takes them, into facts: how many, at most max. One it cannot read is left out.
 */
size_t dtcx2_stock_facts(const struct dtcx2_disk *disk, const char **facts, size_t max);

const char *dtcx2_strerror(int error);

#endif
