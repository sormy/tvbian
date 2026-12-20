/* SPDX-License-Identifier: GPL-2.0-or-later */
/* A file in a stock Android's vendor partition. */
#ifndef DTX_VENDOR_H
#define DTX_VENDOR_H

#include <stddef.h>

#include "dtx.h"

/*
 * The file at path, from /, into out: its length in *length. DTX_NO_STOCK where there is no
 * vendor partition this reads, no such file or it is larger than size.
 */
int vendor_file(const struct dtx_disk *disk, const char *path, void *out, size_t size,
		size_t *length);

#endif
