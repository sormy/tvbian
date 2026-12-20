// SPDX-License-Identifier: GPL-2.0-or-later
/* Facts the stock firmware states in the files it installs for its board. */

#include "dtcx2.h"
#include "vendor.h"

/* The SWT6621S's NV file: stock installs its vendor's _SHARE or _ALONE copy by the antenna. */
static const char SWT6621S_NV[] = "/etc/firmware/SWT6621S_NV_SDIO.bin";
#define SWT6621S_NV_SIZE 220
/* the only bytes the two copies differ in: 0 in _SHARE, 1 in _ALONE */
static const size_t SWT6621S_ANTENNA_FLAGS[] = { 0x20, 0x24 };
#define SWT6621S_FLAG_COUNT (sizeof(SWT6621S_ANTENNA_FLAGS) / sizeof(*SWT6621S_ANTENNA_FLAGS))
static const char SWT6621S_SHARED[] = "swt6621s.bt_antenna=shared";
static const char SWT6621S_ALONE[] = "swt6621s.bt_antenna=alone";

static const char *swt6621s_antenna(const struct dtcx2_disk *disk)
{
	unsigned char nv[SWT6621S_NV_SIZE];
	size_t length;
	unsigned char flag;

	if (vendor_file(disk, SWT6621S_NV, nv, sizeof(nv), &length) || length != sizeof(nv))
		return NULL;
	flag = nv[SWT6621S_ANTENNA_FLAGS[0]];
	for (size_t i = 1; i < SWT6621S_FLAG_COUNT; i++)
		if (nv[SWT6621S_ANTENNA_FLAGS[i]] != flag)
			return NULL;
	return flag == 0 ? SWT6621S_SHARED : flag == 1 ? SWT6621S_ALONE : NULL;
}

size_t dtcx2_stock_facts(const struct dtcx2_disk *disk, const char **facts, size_t max)
{
	const char *(*const readers[])(const struct dtcx2_disk *) = { swt6621s_antenna };
	size_t count = 0;

	for (size_t i = 0; i < sizeof(readers) / sizeof(*readers) && count < max; i++) {
		const char *fact = readers[i](disk);

		if (fact)
			facts[count++] = fact;
	}
	return count;
}
