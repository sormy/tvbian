/* SPDX-License-Identifier: GPL-2.0-or-later */
/* A test's checks: each failure printed with its line, the run's status their count. */
#ifndef DTCX2_CHECK_H
#define DTCX2_CHECK_H

#include <stdio.h>
#include <string.h>

static int failures;

#define CHECK(condition)                                                              \
	do {                                                                          \
		if (!(condition)) {                                                   \
			fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #condition); \
			failures++;                                                   \
		}                                                                     \
	} while (0)

#define CHECK_TEXT(have, want)                                                        \
	do {                                                                          \
		const char *h_ = (have), *w_ = (want);                                \
		if (!h_ || strcmp(h_, w_)) {                                          \
			fprintf(stderr, "%s:%d: \"%s\", want \"%s\"\n", __FILE__,     \
				__LINE__, h_ ? h_ : "(null)", w_);                    \
			failures++;                                                   \
		}                                                                     \
	} while (0)

#define DONE()                                                                        \
	do {                                                                          \
		printf("%s: %s\n", __FILE__, failures ? "FAILED" : "ok");            \
		return failures ? 1 : 0;                                              \
	} while (0)

#endif
