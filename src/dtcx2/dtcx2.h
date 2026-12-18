/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * dtcx2: a vendor device tree written in mainline's dialect, on the fly, by a rules blob that
 * tools/dtcx/rules.py compiles from the vendor dialect's vocabulary and mainline's SoC tree.
 */
#ifndef DTCX2_H
#define DTCX2_H

#include <stddef.h>

enum dtcx2_error {
	DTCX2_OK = 0,
	DTCX2_NO_MEMORY = -1,
	DTCX2_BAD_TREE = -2,
	DTCX2_BAD_RULES = -3,
	DTCX2_NO_ROOM = -4,
	DTCX2_UNRESOLVED_REFERENCE = -5,
	DTCX2_NO_RULES = -6,
	DTCX2_AMBIGUOUS = -7,
};

/*
 * One decision the translation made away from the vendor tree: kind is none, unresolved,
 * dormant, unsupported or unknown, as translate.py's report names them.
 */
typedef void (*dtcx2_note)(void *context, const char *kind, const char *what, const char *where);

/* Which rules blob reads this tree: its index, DTCX2_NO_RULES or DTCX2_AMBIGUOUS. */
int dtcx2_detect(const void *tree, const void *const *rules, int count);

/* The vendor tree in mainline's dialect, written into out: DTCX2_OK or an error. */
int dtcx2_translate(const void *vendor, const void *rules, void *out, size_t size,
		    dtcx2_note note, void *context);

const char *dtcx2_strerror(int error);

#endif
