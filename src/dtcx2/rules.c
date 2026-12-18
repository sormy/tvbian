// SPDX-License-Identifier: GPL-2.0-or-later
/* The rules blob: the vendor dialect's vocabulary, mainline's tree, the reference model. */

#include <libfdt.h>
#include <string.h>

#include "internal.h"

#define FORMAT 3
#define PLACEHOLDER_LEN 3 /* {n} or {w} */

static bool digit(char c)
{
	return c >= '0' && c <= '9';
}

static bool lower(char c)
{
	return c >= 'a' && c <= 'z';
}

static bool placeholder(const char *p)
{
	return p[0] == '{' && (p[1] == 'n' || p[1] == 'w') && p[2] == '}';
}

/* As the regex translate.py builds: {n} is (\d+), {w} ([a-z]+), * .*, each greedy. */
static bool match_from(const char *p, const char *t, struct captures *c)
{
	if (!*p)
		return !*t;
	if (placeholder(p)) {
		bool (*accepts)(char) = p[1] == 'n' ? digit : lower;
		size_t n = 0;

		while (t[n] && accepts(t[n]))
			n++;
		if (c->count >= MAX_CAPTURES)
			return false;
		for (; n >= 1; n--) {
			c->at[c->count] = t;
			c->len[c->count++] = n;
			if (match_from(p + PLACEHOLDER_LEN, t + n, c))
				return true;
			c->count--;
		}
		return false;
	}
	if (*p == '*') {
		for (size_t n = strlen(t);; n--) {
			if (match_from(p + 1, t + n, c))
				return true;
			if (!n)
				return false;
		}
	}
	return *p == *t && match_from(p + 1, t + 1, c);
}

bool pattern_match(const char *pattern, const char *token, struct captures *captures)
{
	struct captures scratch;

	if (!captures)
		captures = &scratch;
	captures->count = 0;
	return match_from(pattern, token, captures);
}

/* The template with each {n} or {w} replaced by the next capture, in order. */
char *fill(struct arena *arena, const char *template, const struct captures *captures)
{
	size_t len = strlen(template) + 1;
	int next = 0;

	for (int i = 0; captures && i < captures->count; i++)
		len += captures->len[i];
	char *out = arena_alloc(arena, len);
	char *o = out;

	if (!out)
		return NULL;
	for (const char *p = template; *p;) {
		if (captures && next < captures->count && placeholder(p)) {
			memcpy(o, captures->at[next], captures->len[next]);
			o += captures->len[next++];
			p += PLACEHOLDER_LEN;
		} else {
			*o++ = *p++;
		}
	}
	return out;
}

/* fnmatch with * and ?, as references.py's patterns need. */
bool glob_match(const char *pattern, const char *text)
{
	if (!*pattern)
		return !*text;
	if (*pattern == '*') {
		for (const char *t = text;; t++) {
			if (glob_match(pattern + 1, t))
				return true;
			if (!*t)
				return false;
		}
	}
	if (!*text)
		return false;
	return (*pattern == '?' || *pattern == *text) && glob_match(pattern + 1, text + 1);
}

bool any_glob(const char *list, int len, const char *text)
{
	for (int at = 0; list && at < len; at += strlen(list + at) + 1)
		if (glob_match(list + at, text))
			return true;
	return false;
}

bool in_list(const char *list, int len, const char *text)
{
	for (int at = 0; list && at < len; at += strlen(list + at) + 1)
		if (!strcmp(list + at, text))
			return true;
	return false;
}

const char *rule_arg(const struct rule *rule, int index)
{
	const char *at = rule->args;

	if (!at || index >= rule->nargs)
		return "";
	while (index--)
		at += strlen(at) + 1;
	return at;
}

bool rule_has_arg(const struct rule *rule, const char *arg)
{
	return in_list(rule->args, rule->argslen, arg);
}

const struct compatible_map *compatible_rule(const struct vocabulary *v, const char *vendor)
{
	for (size_t i = 0; i < v->ncompatibles; i++)
		if (!strcmp(v->compatibles[i].vendor, vendor))
			return &v->compatibles[i];
	return NULL;
}

static size_t subnodes(const void *blob, int parent)
{
	size_t count = 0;
	int child;

	fdt_for_each_subnode(child, blob, parent)
		count++;
	return count;
}

static int rule_list_read(struct arena *arena, const void *blob, const char *path,
			  struct rule_list *out)
{
	int parent = fdt_path_offset(blob, path), child;
	size_t i = 0;

	if (parent < 0)
		return DTCX2_BAD_RULES;
	out->count = subnodes(blob, parent);
	out->rules = arena_alloc(arena, (out->count + 1) * sizeof(*out->rules));
	if (!out->rules)
		return DTCX2_NO_MEMORY;
	fdt_for_each_subnode(child, blob, parent) {
		struct rule *rule = &out->rules[i++];
		int len;

		rule->pattern = fdt_getprop(blob, child, "pattern", NULL);
		rule->action = fdt_getprop(blob, child, "action", NULL);
		rule->scope = fdt_getprop(blob, child, "scope", NULL);
		rule->args = fdt_getprop(blob, child, "args", &rule->argslen);
		rule->nargs = rule->args ? fdt_stringlist_count(blob, child, "args") : 0;
		rule->value = fdt_getprop(blob, child, "value", &rule->valuelen);
		rule->value_at = fdt_getprop(blob, child, "value-at", &len);
		rule->nvalue_refs = rule->value_at ? len / (int)sizeof(fdt32_t) : 0;
		rule->value_labels = fdt_getprop(blob, child, "value-labels", NULL);
		if (!rule->pattern || !rule->action)
			return DTCX2_BAD_RULES;
		if (!rule->scope)
			rule->scope = "";
	}
	return DTCX2_OK;
}

static int maps_read(struct arena *arena, const void *blob, struct vocabulary *v)
{
	int parent = fdt_path_offset(blob, "/vocabulary/compatibles"), child;
	size_t i = 0;

	if (parent < 0)
		return DTCX2_BAD_RULES;
	v->ncompatibles = subnodes(blob, parent);
	v->compatibles = arena_alloc(arena, (v->ncompatibles + 1) * sizeof(*v->compatibles));
	if (!v->compatibles)
		return DTCX2_NO_MEMORY;
	fdt_for_each_subnode(child, blob, parent) {
		struct compatible_map *map = &v->compatibles[i++];

		map->vendor = fdt_getprop(blob, child, "vendor", NULL);
		map->mainline = fdt_getprop(blob, child, "mainline", &map->mainlinelen);
		map->nmainline = map->mainline ? fdt_stringlist_count(blob, child, "mainline") : 0;
		if (!map->vendor)
			return DTCX2_BAD_RULES;
	}
	parent = fdt_path_offset(blob, "/vocabulary/cells");
	if (parent < 0)
		return DTCX2_BAD_RULES;
	i = 0;
	v->ncells = subnodes(blob, parent);
	v->cells = arena_alloc(arena, (v->ncells + 1) * sizeof(*v->cells));
	if (!v->cells)
		return DTCX2_NO_MEMORY;
	fdt_for_each_subnode(child, blob, parent) {
		int len;
		const fdt32_t *cells = fdt_getprop(blob, child, "cells", &len);

		v->cells[i].node = fdt_getprop(blob, child, "node", NULL);
		if (!cells || len != 2 * sizeof(*cells) || !v->cells[i].node)
			return DTCX2_BAD_RULES;
		v->cells[i].address = fdt32_to_cpu(cells[0]);
		v->cells[i++].size = fdt32_to_cpu(cells[1]);
	}
	return DTCX2_OK;
}

static void dialect_read(const void *blob, const char *path, struct dialect *out)
{
	int node = fdt_path_offset(blob, path);

	if (node < 0)
		return;
	out->gpio = fdt_getprop(blob, node, "gpio", &out->gpiolen);
	out->bare = fdt_getprop(blob, node, "bare", &out->barelen);
}

int vocabulary_read(struct arena *arena, const void *blob, struct vocabulary *v)
{
	static const struct {
		const char *path;
		size_t offset;
	} lists[] = {
		{ "/names", offsetof(struct vocabulary, names) },
		{ "/labels", offsetof(struct vocabulary, labels) },
		{ "/values", offsetof(struct vocabulary, values) },
		{ "/nodes", offsetof(struct vocabulary, nodes) },
		{ "/props", offsetof(struct vocabulary, props) },
		{ "/clocks", offsetof(struct vocabulary, clocks) },
		{ "/states", offsetof(struct vocabulary, states) },
		{ "/also", offsetof(struct vocabulary, also) },
	};
	const fdt32_t *format;
	int err, node;

	if (fdt_check_header(blob))
		return DTCX2_BAD_RULES;
	format = fdt_getprop(blob, 0, "dtcx2-rules", NULL);
	if (!format || fdt32_to_cpu(*format) != FORMAT)
		return DTCX2_BAD_RULES;
	memset(v, 0, sizeof(*v));
	v->blob = blob;
	for (size_t i = 0; i < sizeof(lists) / sizeof(lists[0]); i++) {
		err = rule_list_read(arena, blob, lists[i].path,
				     (struct rule_list *)((char *)v + lists[i].offset));
		if (err)
			return err;
	}
	err = maps_read(arena, blob, v);
	if (err)
		return err;
	node = fdt_path_offset(blob, "/vocabulary");
	v->pin_group = fdt_getprop(blob, node, "pin-group", &v->pin_grouplen);
	v->config_pins = fdt_getprop(blob, node, "config-pins", &v->config_pinslen);
	v->opp_hz_rendered = fdt_getprop(blob, node, "opp-hz-rendered", NULL) != NULL;
	node = fdt_path_offset(blob, "/mainline");
	if (node < 0)
		return DTCX2_BAD_RULES;
	int len;
	const void *tree = fdt_getprop(blob, node, "tree", &len);
	void *aligned = tree ? arena_alloc(arena, len) : NULL; /* libfdt reads 8-byte aligned */

	if (!aligned)
		return tree ? DTCX2_NO_MEMORY : DTCX2_BAD_RULES;
	memcpy(aligned, tree, len);
	v->mainline = aligned;
	v->omitted = fdt_getprop(blob, node, "omit-if-no-ref", &v->omittedlen);
	v->references = fdt_path_offset(blob, "/references");
	if (v->references < 0)
		return DTCX2_BAD_RULES;
	dialect_read(blob, "/references/vendor", &v->vendor);
	v->renumber = fdt_path_offset(blob, "/renumber");
	v->defaults = fdt_path_offset(blob, "/defaults");
	return v->renumber < 0 || v->defaults < 0 ? DTCX2_BAD_RULES : DTCX2_OK;
}
