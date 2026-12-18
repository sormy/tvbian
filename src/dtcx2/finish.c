// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * The translated tree finished as translate.py's text compiles: what nothing references
 * dropped, each reference bound to the node its label or path names in the translated tree.
 */

#include <libfdt.h>
#include <string.h>

#include "translate.h"

static bool is(const char *a, const char *b)
{
	return !strcmp(a, b);
}

static bool in_texts(const struct vec *texts, const char *text)
{
	for (size_t i = 0; text && i < texts->count; i++)
		if (is(texts->items[i], text))
			return true;
	return false;
}

/* Every label the translated tree's text references: its &label tokens. */
static struct vec referenced_labels(struct translator *t)
{
	struct vec out = { 0 };

	for (struct node *n = t->out; n; n = next_in_walk(n, t->out))
		for (struct prop *p = n->props; p; p = p->next) {
			for (size_t i = 0; i < p->nrefs; i++) {
				const char *label = spelling(t, &p->refs[i]);

				if (label)
					vec_push(t->arena, &out, (void *)label);
			}
			if (p->path_label)
				vec_push(t->arena, &out, (void *)p->path_label);
		}
	return out;
}

static bool labelled_in(const struct node *node, const struct vec *labels)
{
	for (size_t i = 0; i < node->nlabels; i++)
		if (in_texts(labels, node->labels[i]))
			return true;
	return false;
}

/* Each cooling map naming a node whose OPP table was withheld, gone: nothing scales it. */
void unthrottle(struct translator *t)
{
	for (struct node *n = t->out; n; n = next_in_walk(n, t->out)) {
		if (!is(n->name, "cooling-maps"))
			continue;
		for (struct node *map = n->children, *next; map; map = next) {
			struct prop *device = node_prop(map, "cooling-device");
			bool throttles = false;

			next = map->next;
			for (size_t i = 0; device && i < device->nrefs; i++)
				throttles |= in_texts(&t->unscaled, spelling(t, &device->refs[i]));
			if (throttles)
				child_remove(n, map);
		}
	}
}

/* Each shell still empty once the conversions ran, and referenced by nothing, gone. */
void drop_unreferenced(struct translator *t)
{
	struct vec referenced = referenced_labels(t);
	struct vec nodes = { 0 };

	for (struct node *n = t->out; n; n = next_in_walk(n, t->out))
		vec_push(t->arena, &nodes, n);
	for (size_t i = 0; i < nodes.count; i++) {
		struct node *parent = nodes.items[i];

		for (struct node *c = parent->children, *next; c; c = next) {
			next = c->next;
			if (vec_has(&t->shells, c) && !c->children && shell_only(c) &&
			    !labelled_in(c, &referenced))
				child_remove(parent, c);
		}
	}
}

static bool emptied(struct translator *t, struct node *node, const struct vec *referenced)
{
	bool held = node->children != NULL;

	for (struct node *c = node->children, *next; c; c = next) {
		next = c->next;
		bool unselected = vec_has(&t->pin_groups, c) && !labelled_in(c, referenced);

		if (unselected || emptied(t, c, referenced))
			child_remove(node, c);
	}
	return held && !node->children && !node->props;
}

/* Each vendor pin group nothing references, gone, and a node that held only such groups. */
void drop_unselected(struct translator *t)
{
	struct vec referenced = referenced_labels(t);

	emptied(t, t->out, &referenced);
}

bool pinctrl_state(const char *name)
{
	if (strncmp(name, "pinctrl-", 8) || !name[8])
		return false;
	for (const char *p = name + 8; *p; p++)
		if (*p < '0' || *p > '9')
			return false;
	return true;
}

static bool function_known(const void *blob, int pins, const char *function)
{
	int at;

	fdt_for_each_property_offset(at, blob, pins) {
		int len;
		const char *names = fdt_getprop_by_offset(blob, at, NULL, &len);

		if (in_list(names, len, function))
			return true;
	}
	return false;
}

static void check_mux(struct translator *t, int pins, const struct node *mux,
		      const struct prop *state, const char *path)
{
	const struct prop *function = node_prop(mux, "function");
	const struct prop *listed = node_prop(mux, "pins");
	const char *name = function && string_count(function) == 1 ? string_at(function, 0) : "";

	if (!listed)
		listed = node_prop(mux, "groups");
	if (!*name)
		return;
	if (!function_known(t->v->blob, pins, name)) {
		report(&t->report, UNKNOWN,
		       arena_printf(t->arena, "pin function %s selected by %s", name, state->name),
		       path);
		return;
	}
	for (size_t i = 0; listed && i < string_count(listed); i++) {
		const char *pin = string_at(listed, i);
		int len;
		const char *has = fdt_getprop(t->v->blob, pins, pin, &len);

		if (!in_list(has, has ? len : 0, name))
			report(&t->report, UNRESOLVED,
			       arena_printf(t->arena, "pin function %s not on %s, by %s", name, pin,
					    state->name),
			       path);
	}
}

/* a rockchip,pins entry: bank, pin, function, configuration */
#define ROCKCHIP_PIN_CELLS 4

/* The pins a pin group muxes: Rockchip's bank and pin of each rockchip,pins entry, sunxi's pins by
 * name; Amlogic's groups name none, the driver holds them. */
static void group_pins(struct translator *t, const struct node *group, struct vec *pins)
{
	const struct prop *rockchip = group ? node_prop(group, "rockchip,pins") : NULL;
	const struct prop *sunxi = group ? node_prop(group, "pins") : NULL;

	if (rockchip) {
		for (size_t i = 0; i + 1 < rockchip->len / sizeof(fdt32_t); i += ROCKCHIP_PIN_CELLS)
			vec_push(t->arena, pins,
				 (void *)arena_printf(t->arena, "%u %u", cell(rockchip, i),
						      cell(rockchip, i + 1)));
		return;
	}
	for (size_t i = 0; sunxi && i < string_count(sunxi); i++)
		vec_push(t->arena, pins, (void *)string_at(sunxi, i));
}

static void state_pins(struct translator *t, const struct node *node, struct vec *pins)
{
	for (const struct prop *p = node->props; p; p = p->next) {
		if (!pinctrl_state(p->name))
			continue;
		for (size_t i = 0; i < p->nrefs; i++) {
			const char *label = spelling(t, &p->refs[i]);

			group_pins(t, label ? node_by_label(t->out, label) : NULL, pins);
		}
	}
}

/* A pin state completion took from mainline, gone where an enabled node's own pin state muxes one
 * of its pins: the vendor runs that pin as something else on this board. */
void contested(struct translator *t)
{
	struct vec claimed = { 0 };

	for (struct node *n = t->out; n; n = next_in_walk(n, t->out))
		if (okay(n) && !vec_has(&t->mainline_pins, n))
			state_pins(t, n, &claimed);
	for (size_t i = 0; i < t->mainline_pins.count; i++) {
		struct node *n = t->mainline_pins.items[i];
		struct vec pins = { 0 };
		bool hit = false;

		state_pins(t, n, &pins);
		for (size_t p = 0; p < pins.count; p++)
			hit |= in_texts(&claimed, pins.items[p]);
		if (!hit)
			continue;
		for (struct prop *p = n->props, *next; p; p = next) {
			next = p->next;
			if (!strncmp(p->name, "pinctrl-", strlen("pinctrl-")))
				prop_remove(n, p);
		}
		report(&t->report, DROPPED, "mainline pin state", node_path(t->arena, n));
	}
}

/* Each pin function an enabled node's pin state selects, one mainline's pinctrl has. */
void selected_functions(struct translator *t)
{
	int pins = fdt_path_offset(t->v->blob, "/pin-functions");

	if (pins < 0 || fdt_first_property_offset(t->v->blob, pins) < 0)
		return;
	for (struct node *n = t->out->children ? t->out : NULL; n; n = next_in_walk(n, t->out)) {
		if (n == t->out || !okay(n))
			continue;
		for (struct prop *p = n->props; p; p = p->next) {
			if (!pinctrl_state(p->name))
				continue;
			for (size_t i = 0; i < p->nrefs; i++) {
				const char *label = spelling(t, &p->refs[i]);
				struct node *group = label ? node_by_label(t->out, label) : NULL;

				if (!group)
					continue;
				check_mux(t, pins, group, p, node_path(t->arena, n));
				for (struct node *c = group->children; c; c = c->next)
					check_mux(t, pins, c, p, node_path(t->arena, n));
			}
		}
	}
}

/* The translated node a reference names: by the label its text spells, else by path. */
static struct node *bound(struct translator *t, const struct ref *ref)
{
	const char *label = spelling(t, ref);

	if (ref->target && ref->target->side == OUTPUT)
		return ref->target;
	if (label)
		return node_by_label(t->out, label);
	return ref->target ? node_by_path(t->out, node_path(t->arena, ref->target)) : NULL;
}

static bool targeted(const struct node *root, const struct node *node)
{
	for (const struct node *n = root; n; n = next_in_walk((struct node *)n, (struct node *)root))
		for (const struct prop *p = n->props; p; p = p->next) {
			if (p->path_of == node)
				return true;
			for (size_t i = 0; i < p->nrefs; i++)
				if (p->refs[i].target == node)
					return true;
		}
	return false;
}

/* Each node dtc keeps only where referenced, gone where nothing does; a labelled one stays, as
 * dtc keeps it when it writes __symbols__. */
static void omit_unreferenced(struct translator *t)
{
	struct vec omitted = { 0 };

	for (struct node *n = t->out; n; n = next_in_walk(n, t->out))
		if (n->omit_if_no_ref && !n->nlabels && !targeted(t->out, n))
			vec_push(t->arena, &omitted, n);
	for (size_t i = 0; i < omitted.count; i++) {
		struct node *n = omitted.items[i];

		child_remove(n->parent, n);
	}
}

int resolve(struct translator *t)
{
	for (struct node *n = t->out; n; n = next_in_walk(n, t->out))
		for (struct prop *p = n->props; p; p = p->next) {
			for (size_t i = 0; i < p->nrefs; i++) {
				struct node *target = bound(t, &p->refs[i]);

				if (!target) {
					const char *label = spelling(t, &p->refs[i]);

					report(&t->report, "error",
					       arena_printf(t->arena, "reference to %s in %s",
							    label ? label : "a path", p->name),
					       node_path(t->arena, n));
					return DTCX2_UNRESOLVED_REFERENCE;
				}
				p->refs[i].target = target;
			}
			if (p->path_label) {
				p->path_of = node_by_label(t->out, p->path_label);
				if (!p->path_of)
					return DTCX2_UNRESOLVED_REFERENCE;
			}
		}
	omit_unreferenced(t);
	return t->arena->failed ? DTCX2_NO_MEMORY : DTCX2_OK;
}
