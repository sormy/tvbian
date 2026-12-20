/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Reading a stock eMMC: its little-endian fields and its GPT partitions. */
#ifndef DTCX2_DISK_H
#define DTCX2_DISK_H

#include <stdint.h>

#include "dtcx2.h"

#define SECTOR 512ULL

uint16_t le16(const unsigned char *at);
uint32_t le32(const unsigned char *at);
uint64_t le64(const unsigned char *at);

/* size bytes at `at` into buf: DTCX2_OK or DTCX2_READ_FAILED */
int read_at(const struct dtcx2_disk *disk, uint64_t at, void *buf, size_t size);

/* The byte where the GPT's partition of that name starts, or 0 where there is none. */
int gpt_partition(const struct dtcx2_disk *disk, const char *want, uint64_t *start);

#endif
