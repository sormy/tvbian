// SPDX-License-Identifier: GPL-2.0-or-later
/* The tree model: names as dts.py reads them, values as dtc prints them, a blob round trip. */

#include <stdlib.h>

#include "check.h"
#include "internal.h"

#define BUFFER_SIZE 4096

static void unit_addresses(void)
{
	struct arena arena = { 0 };
	static const char *const cases[][2] = {
		{ "a@04020000", "4020000" }, { "a@0x0509", "509" }, { "a@0", "0" },
		{ "a", "" },                 { "a@0x0", "0" },      { "a@0zz", "0zz" },
		{ "a@00,0A", "0,a" },        { "a@0x", "0x" },
	};

	for (size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); i++)
		CHECK_TEXT(unit_of(&arena, cases[i][0]), cases[i][1]);
	CHECK_TEXT(base_name(&arena, "sdmmc@04020000"), "sdmmc");
	arena_free(&arena);
}

static struct prop *of(struct arena *arena, const char *name, const void *data, size_t len)
{
	return prop_new(arena, name, data, len);
}

static void values(void)
{
	struct arena arena = { 0 };
	const fdt32_t cells[] = { cpu_to_fdt32(0x61626300) }; /* "abc" as one cell */

	CHECK(is_strings(of(&arena, "s", "okay", 5)));
	CHECK(is_strings(of(&arena, "s", "a\0b", 4)));
	CHECK(is_strings(of(&arena, "s", cells, 4))); /* dtc prints it as "abc" too */
	CHECK(!is_strings(of(&arena, "s", "", 0)));
	CHECK(!is_strings(of(&arena, "s", "\0\0\0", 4))); /* more NULs than text */
	CHECK(!is_strings(of(&arena, "s", "ab", 2))); /* unterminated */
	CHECK(string_count(of(&arena, "s", "a\0bc", 5)) == 2);
	CHECK_TEXT(string_at(of(&arena, "s", "a\0bc", 5), 1), "bc");
	CHECK(contains_text(of(&arena, "status", "disabled", 9), "disable"));
	arena_free(&arena);
}

static void names(void)
{
	struct arena arena = { 0 };
	struct node *node = node_new(&arena, "n", VENDOR);
	const char **found;

	prop_append(node, prop_new(&arena, "compatible", "amlogic, meson-gxl\0x,y", 23));
	CHECK(compatibles(&arena, node, &found) == 2);
	CHECK_TEXT(found[0], "amlogic,meson-gxl");
	CHECK_TEXT(found[1], "x,y");
	CHECK(okay(node));
	prop_append(node, prop_new(&arena, "status", "disabled", 9));
	CHECK(!okay(node));
	arena_free(&arena);
}

static void round_trip(void)
{
	struct arena arena = { 0 };
	struct node *root = node_new(&arena, "/", OUTPUT);
	struct node *bus = node_new(&arena, "soc", OUTPUT);
	struct node *target = node_new(&arena, "pinctrl@300b000", OUTPUT);
	struct node *user = node_new(&arena, "mmc@4020000", OUTPUT);
	const fdt32_t cells[] = { 0, cpu_to_fdt32(5) };
	struct prop *pins = prop_new(&arena, "pinctrl-0", cells, sizeof(cells));
	void *blob = malloc(BUFFER_SIZE);
	struct tree read;

	child_append(root, bus);
	child_append(bus, target);
	child_append(bus, user);
	label_add(&arena, target, "pio");
	pins->refs = arena_alloc(&arena, sizeof(*pins->refs));
	pins->refs[0] = (struct ref){ .at = 0, .target = target };
	pins->nrefs = 1;
	prop_append(user, pins);
	CHECK_TEXT(node_path(&arena, user), "/soc/mmc@4020000");
	CHECK(node_by_path(root, "/soc/pinctrl@300b000") == target);
	CHECK(tree_write(&arena, root, blob, BUFFER_SIZE) == DTCX2_OK);
	CHECK(tree_read(&arena, blob, VENDOR, &read) == DTCX2_OK);

	struct node *pio = node_by_label(read.root, "pio");
	struct node *mmc = node_by_path(read.root, "/soc/mmc@4020000");
	struct prop *state = mmc ? node_prop(mmc, "pinctrl-0") : NULL;

	CHECK(pio && pio->phandle);
	CHECK(state && cell(state, 0) == pio->phandle && cell(state, 1) == 5);
	CHECK(!node_by_path(read.root, "/__symbols__")); /* read as labels, not a node */
	CHECK(tree_write(&arena, root, blob, 64) == DTCX2_NO_ROOM);
	free(blob);
	arena_free(&arena);
}

int main(void)
{
	unit_addresses();
	values();
	names();
	round_trip();
	DONE();
}
