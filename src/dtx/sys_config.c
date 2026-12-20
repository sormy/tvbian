// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * sys_config's sections merged into a kernel tree, as the vendor's 4.9 U-Boot merges them: a 5.4
 * boot package keeps sys_config apart, in its U-Boot's own tree. Each section the kernel tree
 * lacks goes under its /soc without the unit address, and a pin in it names the kernel tree's pin
 * controller for its bank, where sys_config wrote a placeholder.
 */

#include <string.h>

#include "internal.h"

static const char SECTION[] = "device_type";
static const char SOC[] = "soc";
#define FIRST_BANK 'A'
#define BANK_CELL 1

static struct node *soc(struct arena *arena, struct node *root)
{
	for (struct node *child = root->children; child; child = child->next)
		if (!strcmp(base_name(arena, child->name), SOC))
			return child;
	return NULL;
}

static bool present(struct arena *arena, struct node *parent, const char *name)
{
	for (struct node *child = parent->children; child; child = child->next)
		if (!strcmp(base_name(arena, child->name), name))
			return true;
	return false;
}

/* The pin controller's label for a bank, by config-pins: <label> [<first bank> <label>]... */
static const char *controller(const struct vocabulary *v, uint32_t bank)
{
	const char *pins = v->config_pins, *label = pins;
	int at = strlen(pins) + 1;

	while (at < v->config_pinslen) {
		const char *first = pins + at, *name = first + strlen(first) + 1;

		if (bank >= (uint32_t)(first[0] - FIRST_BANK))
			label = name;
		at = name - pins + strlen(name) + 1;
	}
	return label;
}

/*
 * A sys_config pin, <placeholder bank pin ...>, on its bank's controller: a reference recorded
 * here, as its cells are sys_config's, not the controller's #gpio-cells.
 */
static void pin(struct arena *arena, const struct vocabulary *v, struct node *kernel,
		struct prop *prop)
{
	struct node *target;
	fdt32_t phandle;

	if (cell_count(prop) <= BANK_CELL)
		return;
	target = node_by_label(kernel, controller(v, cell(prop, BANK_CELL)));
	if (!target || !target->phandle)
		return;
	prop->refs = arena_alloc(arena, sizeof(*prop->refs));
	if (!prop->refs)
		return;
	phandle = cpu_to_fdt32(target->phandle);
	memcpy(prop->data, &phandle, sizeof(phandle));
	prop->refs[0] = (struct ref){ .at = 0, .target = target };
	prop->nrefs = 1;
}

void sys_config_merge(struct arena *arena, const struct vocabulary *v, struct node *kernel,
		     struct node *config)
{
	struct node *home = soc(arena, kernel), *from = soc(arena, config), *next;

	if (!home || !from || !v->config_pins)
		return;
	for (struct node *section = from->children; section; section = next) {
		const char *name = base_name(arena, section->name);

		next = section->next;
		if (!node_prop(section, SECTION) || present(arena, home, name))
			continue;
		child_remove(from, section);
		section->name = name;
		for (struct prop *p = section->props; p; p = p->next)
			if (any_glob(v->vendor.gpio, v->vendor.gpiolen, p->name))
				pin(arena, v, kernel, p);
		child_append(home, section);
	}
}
