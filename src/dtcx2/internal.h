/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef DTCX2_INTERNAL_H
#define DTCX2_INTERNAL_H

#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include <libfdt.h>

#include "dtcx2.h"

/* Every allocation of one translation, freed at once. */
struct arena {
	struct block *blocks;
	bool failed;
};

void *arena_alloc(struct arena *arena, size_t size);
char *arena_strdup(struct arena *arena, const char *text);
char *arena_printf(struct arena *arena, const char *format, ...);
void arena_free(struct arena *arena);

enum side { VENDOR, MAINLINE, OUTPUT };

/* A phandle cell in a property, and the node it names, or the label naming one not yet written. */
struct ref {
	size_t at;
	struct node *target;
	const char *label;
};

struct prop {
	const char *name;
	uint8_t *data;
	size_t len;
	struct ref *refs;
	size_t nrefs;
	/* the value is the path of the node this label names, as dtc writes &label in /aliases */
	const char *path_label;
	struct node *path_of;
	enum side side; /* the tree it was read from */
	struct prop *next;
};

struct node {
	const char *name;
	const char **labels;
	size_t nlabels;
	struct prop *props;
	struct node *children;
	struct node *next;
	struct node *parent;
	uint32_t phandle;
	enum side side;
	bool omit_if_no_ref;
	int offset; /* in the blob it was read from */
};

struct tree {
	struct node *root;
};

/* tree.c */
struct node *node_new(struct arena *arena, const char *name, enum side side);
struct prop *prop_new(struct arena *arena, const char *name, const void *data, size_t len);
struct prop *prop_copy(struct arena *arena, const struct prop *prop);
struct node *node_copy(struct arena *arena, const struct node *node, enum side side);
struct prop *node_prop(const struct node *node, const char *name);
void prop_append(struct node *node, struct prop *prop);
void prop_remove(struct node *node, struct prop *prop);
void child_append(struct node *parent, struct node *child);
void child_remove(struct node *parent, struct node *child);
void label_add(struct arena *arena, struct node *node, const char *label);
bool has_label(const struct node *node, const char *label);
const char *min_label(const struct node *node);
struct node *node_by_phandle(struct node *root, uint32_t phandle);
struct node *node_by_path(struct node *root, const char *path);
struct node *node_by_label(struct node *root, const char *label);
char *node_path(struct arena *arena, const struct node *node);
unsigned long long strtoull_hex(const char *text);
const char *unit_of(struct arena *arena, const char *name);
const char *base_name(struct arena *arena, const char *name);
struct node *next_in_walk(struct node *node, struct node *top);
int tree_read(struct arena *arena, const void *fdt, enum side side, struct tree *tree);
int tree_write(struct arena *arena, struct node *root, void *out, size_t size);

/* values, read as dtc would print them */
bool is_strings(const struct prop *prop);
size_t cell_count(const struct prop *prop);
uint32_t cell(const struct prop *prop, size_t index);
bool contains_text(const struct prop *prop, const char *text);
const char *string_at(const struct prop *prop, size_t index);
size_t string_count(const struct prop *prop);
size_t compatibles(struct arena *arena, const struct node *node, const char ***out);
bool okay(const struct node *node);

/* rules.c */
struct rule {
	const char *pattern;
	const char *action;
	const char *scope;
	const char *args; /* a string list */
	int nargs;
	int argslen;
	/* the value it writes, compiled: bytes, and the label each phandle cell names */
	const uint8_t *value;
	int valuelen;
	const fdt32_t *value_at;
	const char *value_labels;
	int nvalue_refs;
};

struct rule_list {
	struct rule *rules;
	size_t count;
};

struct compatible_map {
	const char *vendor;
	const char *mainline;
	int nmainline;
	int mainlinelen;
};

struct cells_rule {
	const char *node;
	uint32_t address, size;
};

#define MAX_CAPTURES 8

struct captures {
	const char *at[MAX_CAPTURES];
	size_t len[MAX_CAPTURES];
	int count;
};

/* a vendor dialect's own reference properties: its GPIO specifiers and bare phandles */
struct dialect {
	const char *gpio, *bare;
	int gpiolen, barelen;
};

struct vocabulary {
	const void *blob;
	struct rule_list names, labels, values, nodes, props, clocks, states, also;
	struct compatible_map *compatibles;
	size_t ncompatibles;
	struct cells_rule *cells;
	size_t ncells;
	const char *pin_group;
	int pin_grouplen;
	const char *config_pins; /* sys_config's pin controllers: label, then first bank and label */
	int config_pinslen;
	bool opp_hz_rendered;
	const void *mainline;
	const char *omitted;
	int omittedlen;
	int references; /* offset of /references */
	int renumber; /* offset of /renumber: cells mainline's headers number apart */
	int defaults; /* offset of /defaults: what every board on the target carries */
	struct dialect vendor;
};

int vocabulary_read(struct arena *arena, const void *blob, struct vocabulary *out);
bool pattern_match(const char *pattern, const char *token, struct captures *captures);
char *fill(struct arena *arena, const char *template, const struct captures *captures);
const char *rule_arg(const struct rule *rule, int index);
bool rule_has_arg(const struct rule *rule, const char *arg);
const struct compatible_map *compatible_rule(const struct vocabulary *v, const char *vendor);
bool glob_match(const char *pattern, const char *text);
bool any_glob(const char *list, int len, const char *text);
bool in_list(const char *list, int len, const char *text);

/* sys_config.c */
void sys_config_merge(struct arena *arena, const struct vocabulary *v, struct node *kernel,
		     struct node *config);

/* refs.c */
int vendor_references(struct arena *arena, const struct vocabulary *v, struct node *root);
int mainline_references(struct arena *arena, const void *fdt, struct node *root);

/* report.c */
struct report {
	dtcx2_note note;
	void *context;
	bool dormant;
};

void report(struct report *report, const char *kind, const char *what, const char *where);

#endif
