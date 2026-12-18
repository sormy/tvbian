// SPDX-License-Identifier: GPL-2.0-or-later
#include <string.h>

#include "translate.h"

/* What a disabled node carries configures nothing; its questions wait for a board to enable it. */
void report(struct report *report, const char *kind, const char *what, const char *where)
{
	if (report->dormant && !strcmp(kind, DROPPED))
		return;
	if (report->dormant && !strcmp(kind, UNRESOLVED))
		kind = "dormant";
	if (report->note)
		report->note(report->context, kind, what, where && *where ? where : "/");
}
