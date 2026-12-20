// SPDX-License-Identifier: GPL-2.0-or-later
/* Patterns as vocabulary.py's regexes match them, and fill as it fills them. */

#include "check.h"
#include "internal.h"

static void matches(const char *pattern, const char *token, const char *const *captures,
		    int count)
{
	struct captures found;

	CHECK(pattern_match(pattern, token, &found));
	CHECK(found.count == count);
	for (int i = 0; i < count && i < found.count; i++)
		CHECK(strlen(captures[i]) == found.len[i] &&
		      !strncmp(found.at[i], captures[i], found.len[i]));
}

static void patterns(void)
{
	matches("sdc{n}", "sdc2", (const char *const[]){ "2" }, 1);
	matches("{w}_thermal_zone", "gpu_thermal_zone", (const char *const[]){ "gpu" }, 1);
	matches("*_vol", "dcdc1_vol", NULL, 0);
	matches("opp@{n}-ab", "opp@480-ab", (const char *const[]){ "480" }, 1);
	matches("hdmi_power{n}", "hdmi_power12", (const char *const[]){ "12" }, 1);
	/* greedy, then backtracking, as (\d+)(\d+) splits 123 */
	matches("x{n}{n}", "x123", (const char *const[]){ "12", "3" }, 2);
	CHECK(!pattern_match("sdc{n}", "sdcx", NULL));
	CHECK(!pattern_match("sdc{n}", "sdc", NULL));
	CHECK(!pattern_match("{w}", "GPU", NULL)); /* [a-z] only */
	CHECK(!pattern_match("sdc", "sdc0", NULL)); /* anchored */
	CHECK(pattern_match("{x}", "{x}", NULL)); /* not a placeholder: literal */
}

static void filling(void)
{
	struct arena arena = { 0 };
	struct captures found;

	CHECK(pattern_match("{w}_thermal_zone", "gpu_thermal_zone", &found));
	CHECK_TEXT(fill(&arena, "{w}-thermal", &found), "gpu-thermal");
	CHECK(pattern_match("sdc{n}", "sdc1", &found));
	CHECK_TEXT(fill(&arena, "mmc{n}", &found), "mmc1");
	CHECK_TEXT(fill(&arena, "{n}{n}", &found), "1{n}"); /* fewer captures than places */
	CHECK_TEXT(fill(&arena, "plain", NULL), "plain");
	arena_free(&arena);
}

static void globs(void)
{
	CHECK(glob_match("#*-cells", "#gpio-cells"));
	CHECK(glob_match("*,mclk-fs", "rockchip,mclk-fs"));
	CHECK(glob_match("*fifo-size", "tx-fifo-size"));
	CHECK(glob_match("a?c", "abc"));
	CHECK(!glob_match("#*-cells", "#gpio-cell"));
	CHECK(any_glob("a\0b*\0", 5, "bcd"));
	CHECK(!any_glob("a\0b*\0", 5, "cd"));
}

int main(void)
{
	patterns();
	filling();
	globs();
	DONE();
}
