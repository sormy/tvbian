// SPDX-License-Identifier: GPL-2.0-or-later
/* The target's defaults, then its fixes, in their order: what every board on it carries, set on
 * the translated tree, as translate.py's defaulted() and then fixes.py do. */
#include <string.h>
#include "translate.h"

#define PATH_LABEL ":/" /* label:/path, a node named by its path that carries that label */

static bool labels_present(struct translator *t, const char *labels, int count)
{
	for (int i = 0; i < count; i++, labels += strlen(labels) + 1)
		if (!node_by_label(t->out, labels))
			return false;
	return true;
}

static bool compatible_with(struct translator *t, const struct node *node, const char *name)
{
	const char **names;
	size_t count = compatibles(t->arena, node, &names);

	for (size_t i = 0; i < count; i++)
		if (!strcmp(names[i], name))
			return true;
	return false;
}

/* The node a /path names, created where only its last name is missing. */
static struct node *at_path(struct translator *t, const char *path)
{
	const char *slash = strrchr(path, '/');
	char *parent_path = arena_strdup(t->arena, path);
	struct node *parent, *node = node_by_path(t->out, path);

	if (node || !parent_path)
		return node;
	parent_path[slash - path] = '\0';
	parent = slash == path ? t->out : node_by_path(t->out, parent_path);
	if (!parent)
		return NULL;
	node = node_new(t->arena, slash + 1, OUTPUT);
	if (node)
		child_append(parent, node);
	return node;
}

static void set(struct translator *t, struct node *node, const struct prop *value, bool drop)
{
	struct prop *old = node_prop(node, value->name), *copy;

	if (drop) {
		if (old)
			prop_remove(node, old);
		return;
	}
	copy = prop_copy(t->arena, value);
	if (!copy)
		return;
	if (!old) {
		prop_append(node, copy);
	} else {
		copy->next = old->next;
		*old = *copy;
	}
}

static struct prop *default_value(struct translator *t, const void *blob, int offset,
				  const char *name)
{
	struct rule rule = { 0 };
	const char *path_label = fdt_getprop(blob, offset, "path-label", NULL);
	struct prop *prop;
	int len;

	if (path_label) {
		prop = prop_new(t->arena, name, NULL, 0);
		if (prop) {
			prop->side = OUTPUT;
			prop->path_label = path_label;
		}
		return prop;
	}
	rule.value = fdt_getprop(blob, offset, "value", &rule.valuelen);
	rule.value_at = fdt_getprop(blob, offset, "value-at", &len);
	rule.nvalue_refs = rule.value_at ? len / (int)sizeof(fdt32_t) : 0;
	rule.value_labels = fdt_getprop(blob, offset, "value-labels", NULL);
	return rule_value(t, &rule, name);
}

/* A default keyed by an SDIO ID, <vendor device>, applies only where the box's radio has it. */
static bool for_this_radio(struct translator *t, const void *blob, int offset)
{
	int len;
	const fdt32_t *sdio = fdt_getprop(blob, offset, "sdio", &len);

	if (!sdio)
		return true;
	if (len != 2 * (int)sizeof(*sdio))
		return false;
	for (size_t i = 0; i < t->in->nsdio; i++)
		if (t->in->sdio[i].vendor == fdt32_to_cpu(sdio[0]) &&
		    t->in->sdio[i].device == fdt32_to_cpu(sdio[1]))
			return true;
	return false;
}

static void apply(struct translator *t, const void *blob, int offset)
{
	const char *target = fdt_getprop(blob, offset, "node", NULL);
	const char *name = fdt_getprop(blob, offset, "prop", NULL);
	const char *path_label = fdt_getprop(blob, offset, "path-label", NULL);
	const char *labels = fdt_getprop(blob, offset, "value-labels", NULL);
	bool drop = fdt_getprop(blob, offset, "drop", NULL) != NULL;
	int count = labels ? fdt_stringlist_count(blob, offset, "value-labels") : 0;
	struct prop *value;

	if (!target || !name || !for_this_radio(t, blob, offset) || !labels_present(t, labels, count) ||
	    (path_label && !node_by_label(t->out, path_label)))
		return;
	value = default_value(t, blob, offset, name);
	if (!value)
		return;
	const char *labelled = strstr(target, PATH_LABEL);

	if (target[0] == '/' || (target[0] != '&' && labelled)) {
		struct node *node = at_path(t, labelled ? labelled + 1 : target);
		char *label = labelled ? arena_strdup(t->arena, target) : NULL;

		if (!node)
			return;
		if (label) {
			label[labelled - target] = '\0';
			if (!has_label(node, label))
				label_add(t->arena, node, label);
		}
		set(t, node, value, drop);
		return;
	}
	for (struct node *n = next_in_walk(t->out, t->out); n; n = next_in_walk(n, t->out)) {
		bool named = target[0] == '&' ? has_label(n, target + 1) :
			     !strcmp(n->name, target) || compatible_with(t, n, target);

		if (named)
			set(t, n, value, drop);
	}
}

void defaulted(struct translator *t)
{
	const void *blob = t->v->blob;
	int child;

	fdt_for_each_subnode(child, blob, t->v->defaults)
		apply(t, blob, child);
}
