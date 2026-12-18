// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * Which cells are phandles. The vendor tree's, by references.py's model, as dtcx reads the
 * factory tree; mainline's exactly, from the __local_fixups__ dtc wrote for its &references.
 */

#include <libfdt.h>
#include <string.h>

#include "internal.h"

#define MAX_LAYOUTS 3
#define NO_COUNT (-1)
#define BARE 0

struct layout {
	const char *cells; /* the provider's #-cells property, or NULL for a fixed count */
	int fixed;
};

struct reading {
	size_t *at;
	size_t count;
};

static bool ends_with(const char *text, const char *end)
{
	size_t len = strlen(text), elen = strlen(end);

	return len >= elen && !strcmp(text + len - elen, end);
}

static bool pinctrl_state(const char *name)
{
	if (strncmp(name, "pinctrl-", 8) || !name[8])
		return false;
	for (const char *p = name + 8; *p; p++)
		if (*p < '0' || *p > '9')
			return false;
	return true;
}

/* (^|[-_])gpios?$ */
static bool gpio_name(const char *name)
{
	static const char *const ends[] = { "gpio", "gpios" };

	for (size_t i = 0; i < 2; i++) {
		size_t len = strlen(name), elen = strlen(ends[i]);

		if (len < elen || strcmp(name + len - elen, ends[i]))
			continue;
		if (len == elen || name[len - elen - 1] == '-' || name[len - elen - 1] == '_')
			return true;
	}
	return false;
}

static int layouts_of(const struct vocabulary *v, const char *name, bool hog,
		      struct layout *out)
{
	int count = 0, node;

	if (hog && !strcmp(name, "gpios"))
		return 0;
	node = fdt_subnode_offset(v->blob, v->references, name);
	if (node >= 0) {
		const fdt32_t *fixed = fdt_getprop(v->blob, node, "fixed", NULL);
		const char *cells = fdt_getprop(v->blob, node, "cells", NULL);

		if (cells || fixed)
			out[count++] = (struct layout){ cells, fixed ? (int)fdt32_to_cpu(*fixed) : 0 };
	}
	if (pinctrl_state(name) || ends_with(name, "-supply") ||
	    any_glob(v->vendor.bare, v->vendor.barelen, name)) {
		bool have = false;

		for (int i = 0; i < count; i++)
			have |= !out[i].cells && out[i].fixed == BARE;
		if (!have)
			out[count++] = (struct layout){ NULL, BARE };
	}
	if (gpio_name(name) || in_list(v->vendor.gpio, v->vendor.gpiolen, name)) {
		bool have = false;

		for (int i = 0; i < count; i++)
			have |= out[i].cells && !strcmp(out[i].cells, "#gpio-cells");
		if (!have)
			out[count++] = (struct layout){ "#gpio-cells", 0 };
	}
	return count;
}

static int count_of(const struct node *target, const char *name)
{
	const struct prop *prop = node_prop(target, name);

	return prop && prop->len >= 4 ? (int)cell(prop, 0) : NO_COUNT;
}

/* Each phandle's index where cells are laid out so; false where they are not. */
static bool laid_out(struct node *root, const struct prop *prop, struct layout layout,
		     size_t *at, size_t *count)
{
	size_t cells = cell_count(prop);

	if (!layout.cells && cells == 1)
		layout.fixed = BARE;
	*count = 0;
	for (size_t i = 0; i < cells;) {
		uint32_t value = cell(prop, i);

		if (!value) {
			i++;
			continue;
		}
		struct node *target = node_by_phandle(root, value);

		if (!target)
			return false;
		int args = layout.cells ? count_of(target, layout.cells) : layout.fixed;

		if (args == NO_COUNT || i + 1 + args > cells)
			return false;
		at[(*count)++] = i;
		i += 1 + args;
	}
	return true;
}

static bool same_reading(const size_t *a, size_t na, const size_t *b, size_t nb)
{
	return na == nb && !memcmp(a, b, na * sizeof(*a));
}

/* references.py's Dialect.decode: one reading every layout that decodes agrees on. */
static bool decode(struct arena *arena, const struct vocabulary *v, struct node *root,
		   const struct prop *prop, bool hog, struct reading *out)
{
	struct layout layouts[MAX_LAYOUTS];
	size_t cells = cell_count(prop);
	int count, node = fdt_subnode_offset(v->blob, v->references, prop->name);
	const fdt32_t *entries = node >= 0 ? fdt_getprop(v->blob, node, "entries", NULL) : NULL;

	out->count = 0;
	out->at = arena_alloc(arena, (cells + 1) * sizeof(*out->at));
	if (!out->at)
		return false;
	if (entries) {
		uint32_t size = fdt32_to_cpu(entries[0]), index = fdt32_to_cpu(entries[1]);

		if (cells % size)
			return false;
		for (size_t i = index; i < cells; i += size) {
			if (!node_by_phandle(root, cell(prop, i)))
				return false;
			out->at[out->count++] = i;
		}
		return true;
	}
	count = layouts_of(v, prop->name, hog, layouts);
	bool found = false;
	size_t *scratch = arena_alloc(arena, (cells + 1) * sizeof(*scratch));

	for (int i = 0; i < count && scratch; i++) {
		size_t n;

		if (!laid_out(root, prop, layouts[i], scratch, &n))
			continue;
		if (found && !same_reading(out->at, out->count, scratch, n))
			return false;
		memcpy(out->at, scratch, n * sizeof(*scratch));
		out->count = n;
		found = true;
	}
	return found;
}

/* references.py's interrupt_map: each mapping's parent, by the #-cells on either side. */
static bool interrupt_map(struct arena *arena, struct node *root, struct node *node,
			  const struct prop *prop, struct reading *out)
{
	int interrupts = count_of(node, "#interrupt-cells");
	size_t cells = cell_count(prop), start = 0;

	out->count = 0;
	out->at = arena_alloc(arena, (cells + 1) * sizeof(*out->at));
	if (interrupts == NO_COUNT || !out->at)
		return false;
	int address = count_of(node, "#address-cells");
	size_t child = (address == NO_COUNT ? 0 : address) + interrupts;

	while (start < cells) {
		size_t at = start + child;
		struct node *parent = at < cells ? node_by_phandle(root, cell(prop, at)) : NULL;
		int parent_interrupts = parent ? count_of(parent, "#interrupt-cells") : NO_COUNT;

		if (parent_interrupts == NO_COUNT)
			return false;
		int parent_address = count_of(parent, "#address-cells");
		size_t width = (parent_address == NO_COUNT ? 0 : parent_address) + parent_interrupts;

		if (at + 1 + width > cells)
			return false;
		out->at[out->count++] = at;
		start = at + 1 + width;
	}
	return true;
}

static int add_refs(struct arena *arena, struct node *root, struct prop *prop,
		    const struct reading *reading)
{
	prop->refs = arena_alloc(arena, (reading->count + 1) * sizeof(*prop->refs));
	if (!prop->refs)
		return DTCX2_NO_MEMORY;
	for (size_t i = 0; i < reading->count; i++) {
		uint32_t handle = cell(prop, reading->at[i]);

		if (!handle)
			continue;
		prop->refs[prop->nrefs].at = reading->at[i] * 4;
		prop->refs[prop->nrefs++].target = node_by_phandle(root, handle);
	}
	return DTCX2_OK;
}

/* The target's number for a vendor's, by a table of vendor, target pairs. */
static uint32_t moved(const fdt32_t *table, int len, uint32_t value)
{
	for (int i = 0; table && i + 1 < len / 4; i += 2)
		if (fdt32_to_cpu(table[i]) == value)
			return fdt32_to_cpu(table[i + 1]);
	return value;
}

static void set_cell(struct prop *prop, size_t index, uint32_t value)
{
	fdt32_t raw = cpu_to_fdt32(value);

	memcpy(prop->data + index * 4, &raw, 4);
}

static bool provides(struct node *const *providers, size_t count, uint32_t handle)
{
	for (size_t i = 0; i < count; i++)
		if ((uint32_t)count_of(providers[i], "phandle") == handle)
			return true;
	return false;
}

/* Each cell after a reference to the provider in the rule's properties, as mainline numbers it. */
static void renumber_cells(struct arena *arena, const struct vocabulary *v, struct node *root,
			   int rule)
{
	const char *provider = fdt_getprop(v->blob, rule, "provider", NULL);
	int propslen, tablelen;
	const char *props = fdt_getprop(v->blob, rule, "props", &propslen);
	const fdt32_t *table = fdt_getprop(v->blob, rule, "table", &tablelen);
	struct node **providers = NULL;
	size_t count = 0;

	for (struct node *n = root; provider && n; n = next_in_walk(n, root))
		if (glob_match(provider, n->name) && count_of(n, "phandle") != NO_COUNT) {
			struct node **more = arena_alloc(arena, (count + 1) * sizeof(*more));

			if (!more)
				return;
			if (count)
				memcpy(more, providers, count * sizeof(*more));
			more[count++] = n;
			providers = more;
		}
	for (struct node *n = root; count && n; n = next_in_walk(n, root))
		for (struct prop *p = n->props; p; p = p->next)
			for (size_t i = 0; in_list(props, propslen, p->name) && i + 1 < cell_count(p);
			     i++)
				if (provides(providers, count, cell(p, i))) {
					set_cell(p, i + 1, moved(table, tablelen, cell(p, i + 1)));
					i++; /* a cell named is no reference */
				}
}

static bool gpio_layout(const struct vocabulary *v, const char *name, bool hog)
{
	struct layout layouts[MAX_LAYOUTS];
	int count = layouts_of(v, name, hog, layouts);

	for (int i = 0; i < count; i++)
		if (layouts[i].cells && !strcmp(layouts[i].cells, "#gpio-cells"))
			return true;
	return false;
}

/* A Meson pin, the cell before a GPIO's flags, as mainline numbers its bank's pins. */
static void renumber_pins(const struct vocabulary *v, struct node *root, int meson)
{
	int eelen, aolen;
	const fdt32_t *ee = fdt_getprop(v->blob, meson, "ee", &eelen);
	const fdt32_t *ao = fdt_getprop(v->blob, meson, "ao", &aolen);

	for (struct node *n = root; n; n = next_in_walk(n, root)) {
		bool hog = node_prop(n, "gpio-hog") != NULL;

		for (struct prop *p = n->props; p; p = p->next)
			for (size_t r = 0; p->nrefs && gpio_layout(v, p->name, hog) && r < p->nrefs;
			     r++) {
				const struct node *bank = p->refs[r].target;
				int cells = bank ? count_of(bank, "#gpio-cells") : NO_COUNT;
				size_t pin = p->refs[r].at / 4 + (size_t)cells - 1;
				const struct prop *bus =
					bank && bank->parent ? node_prop(bank->parent, "compatible")
							     : NULL;
				bool always_on = bus && contains_text(bus, "aobus");

				if (cells >= 2 && pin < cell_count(p))
					set_cell(p, pin,
						 always_on ? moved(ao, aolen, cell(p, pin))
							   : moved(ee, eelen, cell(p, pin)));
			}
	}
}

/* The cells dtcx names by the vendor's headers, numbered as mainline's headers number the names. */
static void renumber(struct arena *arena, const struct vocabulary *v, struct node *root)
{
	int rule;

	fdt_for_each_subnode(rule, v->blob, v->renumber) {
		if (!strcmp(fdt_get_name(v->blob, rule, NULL), "meson-gpio"))
			renumber_pins(v, root, rule);
		else
			renumber_cells(arena, v, root, rule);
	}
}

int vendor_references(struct arena *arena, const struct vocabulary *v, struct node *root)
{
	for (struct node *n = root; n; n = next_in_walk(n, root)) {
		bool hog = node_prop(n, "gpio-hog") != NULL;

		for (struct prop *p = n->props; p; p = p->next) {
			struct reading reading;
			bool found;

			if (!p->len || p->len % 4 || is_strings(p))
				continue;
			if (!strcmp(p->name, "interrupt-map"))
				found = interrupt_map(arena, root, n, p, &reading);
			else
				found = decode(arena, v, root, p, hog, &reading);
			if (found && reading.count && add_refs(arena, root, p, &reading))
				return DTCX2_NO_MEMORY;
		}
	}
	renumber(arena, v, root);
	return arena->failed ? DTCX2_NO_MEMORY : DTCX2_OK;
}

static int fixups(struct arena *arena, const void *fdt, int fixup, struct node *root,
		  struct node *node)
{
	int at, child;

	fdt_for_each_property_offset(at, fdt, fixup) {
		const char *name;
		int len;
		const fdt32_t *offsets = fdt_getprop_by_offset(fdt, at, &name, &len);
		struct prop *prop = node ? node_prop(node, name) : NULL;
		size_t count = len / sizeof(*offsets);

		if (!prop)
			return DTCX2_BAD_RULES;
		prop->refs = arena_alloc(arena, (count + 1) * sizeof(*prop->refs));
		if (!prop->refs)
			return DTCX2_NO_MEMORY;
		for (size_t i = 0; i < count; i++) {
			size_t offset = fdt32_to_cpu(offsets[i]);
			uint32_t handle;

			if (offset + 4 > prop->len)
				return DTCX2_BAD_RULES;
			memcpy(&handle, prop->data + offset, sizeof(handle));
			prop->refs[i].at = offset;
			prop->refs[i].target = node_by_phandle(root, fdt32_to_cpu(handle));
			if (!prop->refs[i].target)
				return DTCX2_BAD_RULES;
		}
		prop->nrefs = count;
	}
	fdt_for_each_subnode(child, fdt, fixup) {
		const char *name = fdt_get_name(fdt, child, NULL);
		struct node *below = node ? node->children : NULL;

		while (below && strcmp(below->name, name))
			below = below->next;
		int err = fixups(arena, fdt, child, root, below);

		if (err)
			return err;
	}
	return DTCX2_OK;
}

int mainline_references(struct arena *arena, const void *fdt, struct node *root)
{
	int fixup = fdt_path_offset(fdt, "/__local_fixups__");

	return fixup < 0 ? DTCX2_OK : fixups(arena, fdt, fixup, root, root);
}
