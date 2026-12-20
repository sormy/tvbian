// SPDX-License-Identifier: GPL-2.0-or-later
/* Reading a stock eMMC: its little-endian fields and its GPT partitions. */

#include <stdbool.h>
#include <string.h>

#include "disk.h"

#define GPT_AT SECTOR
#define GPT_ENTRIES 72
#define GPT_COUNT 80
#define GPT_ENTRY_SIZE 84
#define GPT_MAX_ENTRIES 128
#define GPT_ENTRY_FIRST 32
#define GPT_ENTRY_NAME 56
#define GPT_NAME_CHARS 36

uint16_t le16(const unsigned char *at)
{
	return at[0] | at[1] << 8;
}

uint32_t le32(const unsigned char *at)
{
	return at[0] | at[1] << 8 | at[2] << 16 | (uint32_t)at[3] << 24;
}

uint64_t le64(const unsigned char *at)
{
	return le32(at) | (uint64_t)le32(at + 4) << 32;
}

int read_at(const struct dtcx2_disk *disk, uint64_t at, void *buf, size_t size)
{
	return disk->read(disk->context, at, buf, size) ? DTCX2_READ_FAILED : DTCX2_OK;
}

static bool gpt_name_is(const unsigned char *name, const char *want)
{
	size_t i = 0;

	for (; i < GPT_NAME_CHARS && want[i]; i++)
		if (name[2 * i] != (unsigned char)want[i] || name[2 * i + 1])
			return false;
	return i == GPT_NAME_CHARS || (!name[2 * i] && !name[2 * i + 1]);
}

int gpt_partition(const struct dtcx2_disk *disk, const char *want, uint64_t *start)
{
	unsigned char header[GPT_ENTRY_SIZE + 4], entry[GPT_ENTRY_NAME + 2 * GPT_NAME_CHARS];
	int err = read_at(disk, GPT_AT, header, sizeof(header));
	uint32_t count = le32(header + GPT_COUNT), entry_size = le32(header + GPT_ENTRY_SIZE);

	*start = 0;
	if (err)
		return err;
	if (memcmp(header, "EFI PART", 8) || count > GPT_MAX_ENTRIES || entry_size < sizeof(entry))
		return DTCX2_OK;
	for (uint32_t i = 0; i < count; i++) {
		err = read_at(disk, le64(header + GPT_ENTRIES) * SECTOR + i * entry_size, entry,
			      sizeof(entry));
		if (err)
			return err;
		if (gpt_name_is(entry + GPT_ENTRY_NAME, want)) {
			*start = le64(entry + GPT_ENTRY_FIRST) * SECTOR;
			return DTCX2_OK;
		}
	}
	return DTCX2_OK;
}

