/* SPDX-License-Identifier: GPL-2.0-or-later */
/* A file in a stock Android's vendor partition. */
#ifndef DTCX2_VENDOR_H
#define DTCX2_VENDOR_H

#include <stddef.h>

#include "dtcx2.h"

/*
 * The file at path, from /, into out: its length in *length. DTCX2_NO_STOCK where there is no
 * vendor partition this reads, no such file or it is larger than size.
 */
int vendor_file(const struct dtcx2_disk *disk, const char *path, void *out, size_t size,
		size_t *length);

#endif
