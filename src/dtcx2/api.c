// SPDX-License-Identifier: GPL-2.0-or-later
/* dtcx2's entry points: which rules read a tree, and the tree translated by them. */

#include <libfdt.h>
#include <string.h>

#include "translate.h"

static bool in_compatibles(const void *tree, const char *wanted)
{
	struct arena arena = { 0 };
	struct tree read;
	bool found = false;

	if (tree_read(&arena, tree, VENDOR, &read)) {
		arena_free(&arena);
		return false;
	}
	for (struct node *n = read.root; n && !found; n = next_in_walk(n, read.root)) {
		const char **list;
		size_t count = compatibles(&arena, n, &list);

		for (size_t i = 0; i < count && !found; i++)
			found = !strcmp(list[i], wanted);
	}
	arena_free(&arena);
	return found;
}

/* Whether any of a detect line's alternatives holds for the tree. */
static bool holds(const void *tree, const void *rules, int line)
{
	int at;

	fdt_for_each_property_offset(at, rules, line) {
		const char *kind;
		int len;
		const char *words = fdt_getprop_by_offset(rules, at, &kind, &len);

		for (int w = 0; w < len; w += strlen(words + w) + 1) {
			if (!strcmp(kind, "node") && fdt_path_offset(tree, words + w) >= 0)
				return true;
			if (!strcmp(kind, "compatible") && in_compatibles(tree, words + w))
				return true;
		}
	}
	return false;
}

static bool detects(const void *tree, const void *rules)
{
	int detect = fdt_path_offset(rules, "/detect"), line, lines = 0;

	if (detect < 0)
		return false;
	fdt_for_each_subnode(line, rules, detect) {
		if (!holds(tree, rules, line))
			return false;
		lines++;
	}
	return lines > 0;
}

int dtcx2_detect(const void *tree, const void *const *rules, int count)
{
	int found = DTCX2_NO_RULES;

	if (fdt_check_header(tree))
		return DTCX2_BAD_TREE;
	for (int i = 0; i < count; i++) {
		if (fdt_check_header(rules[i]) || !detects(tree, rules[i]))
			continue;
		if (found >= 0)
			return DTCX2_AMBIGUOUS;
		found = i;
	}
	return found;
}

static void mark_omitted(struct translator *t)
{
	const char *paths = t->v->omitted;

	for (int at = 0; paths && at < t->v->omittedlen; at += strlen(paths + at) + 1) {
		struct node *node = node_by_path(t->mainline.root, paths + at);

		if (node)
			node->omit_if_no_ref = true;
	}
}

/* The vendor's labels its properties reference, pin states and aliases aside, as dtcx spells
 * them; and its regulators' names. */
static void survey(struct translator *t)
{
	struct node *root = t->vendor.root;

	for (struct node *n = root; n; n = next_in_walk(n, root)) {
		bool aliases = n->parent == root && !strcmp(n->name, "aliases");

		for (struct prop *p = n->props; p; p = p->next) {
			if (!strcmp(p->name, "regulator-name") && string_count(p) == 1)
				vec_push(t->arena, &t->regulator_names, (void *)string_at(p, 0));
			if (aliases || !strncmp(p->name, "pinctrl-", 8))
				continue;
			for (size_t i = 0; i < p->nrefs; i++) {
				const char *label = min_label(p->refs[i].target);

				if (label)
					vec_push(t->arena, &t->used, (void *)label);
			}
		}
	}
}

int dtcx2_translate(const struct dtcx2_input *in, const void *rules, void *out, size_t size,
		    dtcx2_note note, void *context)
{
	struct arena arena = { 0 };
	struct vocabulary v;
	struct translator t = { .arena = &arena, .v = &v, .in = in };
	struct tree config;
	int err;

	t.report = (struct report){ .note = note, .context = context };
	err = vocabulary_read(&arena, rules, &v);
	if (!err)
		err = tree_read(&arena, in->vendor, VENDOR, &t.vendor);
	if (!err && in->config) {
		err = tree_read(&arena, in->config, VENDOR, &config);
		if (!err)
			sys_config_merge(&arena, &v, t.vendor.root, config.root);
	}
	if (!err)
		err = tree_read(&arena, v.mainline, MAINLINE, &t.mainline);
	if (!err)
		err = mainline_references(&arena, v.mainline, t.mainline.root);
	if (!err)
		err = vendor_references(&arena, &v, t.vendor.root);
	if (!err) {
		mark_omitted(&t);
		survey(&t);
		err = translate(&t);
	}
	if (!err)
		err = tree_write(&arena, t.out, out, size);
	if (!err && arena.failed)
		err = DTCX2_NO_MEMORY;
	arena_free(&arena);
	return err;
}

const char *dtcx2_strerror(int error)
{
	switch (error) {
	case DTCX2_OK:
		return "ok";
	case DTCX2_NO_MEMORY:
		return "out of memory";
	case DTCX2_BAD_TREE:
		return "not a device tree blob";
	case DTCX2_BAD_RULES:
		return "not a dtcx2 rules blob of this format";
	case DTCX2_NO_ROOM:
		return "the translated tree does not fit its buffer";
	case DTCX2_UNRESOLVED_REFERENCE:
		return "a reference names no node of the translated tree";
	case DTCX2_NO_RULES:
		return "no rules read this tree";
	case DTCX2_AMBIGUOUS:
		return "more than one rules blob reads this tree";
	case DTCX2_NO_STOCK:
		return "no stock tree where its vendor keeps one";
	case DTCX2_NO_ENTRY:
		return "not one multi-DTB entry for this SoC and RAM";
	case DTCX2_READ_FAILED:
		return "the disk could not be read";
	}
	return "unknown error";
}
