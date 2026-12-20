/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Reading a stock eMMC: its little-endian fields, its GPT and Amlogic MPT partitions. */
#ifndef DTX_DISK_H
#define DTX_DISK_H

#include <stdint.h>

#include "dtx.h"

#define SECTOR 512ULL
/* Amlogic's partition table, at the start of its reserved partition */
#define MPT_AT (36ULL << 20)
extern const char MPT_MAGIC[4];

uint16_t le16(const unsigned char *at);
uint32_t le32(const unsigned char *at);
uint64_t le64(const unsigned char *at);

/* size bytes at `at` into buf: DTX_OK or DTX_READ_FAILED */
int read_at(const struct dtx_disk *disk, uint64_t at, void *buf, size_t size);

/* The byte where the GPT's partition of that name starts, or 0 where there is none. */
int gpt_partition(const struct dtx_disk *disk, const char *want, uint64_t *start);

/* The MPT's partition of that name: its byte offset and length, both 0 where there is none. */
int mpt_partition(const struct dtx_disk *disk, const char *want, uint64_t *start,
		  uint64_t *length);

#endif
