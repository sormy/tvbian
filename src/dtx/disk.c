// SPDX-License-Identifier: GPL-2.0-or-later
/* Reading a stock eMMC: its little-endian fields, its GPT and Amlogic MPT partitions. */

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

const char MPT_MAGIC[] = "MPT";
#define MPT_COUNT 0x10
#define MPT_ENTRIES 0x18
#define MPT_ENTRY_SIZE 40
#define MPT_MAX_ENTRIES 32
#define MPT_NAME_SIZE 16
#define MPT_ENTRY_LENGTH 16
#define MPT_ENTRY_OFFSET 24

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

int read_at(const struct dtx_disk *disk, uint64_t at, void *buf, size_t size)
{
	return disk->read(disk->context, at, buf, size) ? DTX_READ_FAILED : DTX_OK;
}

static bool gpt_name_is(const unsigned char *name, const char *want)
{
	size_t i = 0;

	for (; i < GPT_NAME_CHARS && want[i]; i++)
		if (name[2 * i] != (unsigned char)want[i] || name[2 * i + 1])
			return false;
	return i == GPT_NAME_CHARS || (!name[2 * i] && !name[2 * i + 1]);
}

int gpt_partition(const struct dtx_disk *disk, const char *want, uint64_t *start)
{
	unsigned char header[GPT_ENTRY_SIZE + 4], entry[GPT_ENTRY_NAME + 2 * GPT_NAME_CHARS];
	int err = read_at(disk, GPT_AT, header, sizeof(header));
	uint32_t count = le32(header + GPT_COUNT), entry_size = le32(header + GPT_ENTRY_SIZE);

	*start = 0;
	if (err)
		return err;
	if (memcmp(header, "EFI PART", 8) || count > GPT_MAX_ENTRIES || entry_size < sizeof(entry))
		return DTX_OK;
	for (uint32_t i = 0; i < count; i++) {
		err = read_at(disk, le64(header + GPT_ENTRIES) * SECTOR + i * entry_size, entry,
			      sizeof(entry));
		if (err)
			return err;
		if (gpt_name_is(entry + GPT_ENTRY_NAME, want)) {
			*start = le64(entry + GPT_ENTRY_FIRST) * SECTOR;
			return DTX_OK;
		}
	}
	return DTX_OK;
}

int mpt_partition(const struct dtx_disk *disk, const char *want, uint64_t *start,
		  uint64_t *length)
{
	unsigned char table[MPT_ENTRIES + MPT_MAX_ENTRIES * MPT_ENTRY_SIZE];
	int err = read_at(disk, MPT_AT, table, sizeof(table));
	uint32_t count = le32(table + MPT_COUNT);

	*start = *length = 0;
	if (err)
		return err;
	if (memcmp(table, MPT_MAGIC, sizeof(MPT_MAGIC)) || count > MPT_MAX_ENTRIES)
		return DTX_OK;
	for (uint32_t i = 0; i < count; i++) {
		const unsigned char *entry = table + MPT_ENTRIES + i * MPT_ENTRY_SIZE;

		if (!strncmp((const char *)entry, want, MPT_NAME_SIZE)) {
			*start = le64(entry + MPT_ENTRY_OFFSET);
			*length = le64(entry + MPT_ENTRY_LENGTH);
			return DTX_OK;
		}
	}
	return DTX_OK;
}
