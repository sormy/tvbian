/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef DTCX2_TRANSLATE_H
#define DTCX2_TRANSLATE_H

#include "internal.h"

/* what the report calls each outcome, as translate.py's does */
#define DROPPED "none"
#define UNRESOLVED "unresolved"
#define UNSUPPORTED "unsupported"
#define UNKNOWN "unknown"
#define MAINLINE_ACTION "mainline"
#define WRAPPER "wrapper"
#define WITHHOLD "withhold"

/* dt-bindings/gpio/gpio.h */
#define GPIO_ACTIVE_HIGH 0
#define GPIO_ACTIVE_LOW 1
#define GPIO_OPEN_DRAIN 6
#define GPIO_PULL_UP 16
#define GPIO_PULL_DOWN 32
/* a sunxi vendor gpio's cells after its controller: bank, pin, mux, pull, drive, data */
#define SUNXI_SPEC_CELLS 3
#define SUNXI_PULL_CELL 4
#define SUNXI_PULL_UP 1
#define SUNXI_PULL_DOWN 2

struct vec {
	void **items;
	size_t count, cap;
};

bool vec_push(struct arena *arena, struct vec *vec, void *item);
bool vec_has(const struct vec *vec, const void *item);
/* the value for a key, the one pushed last; keys and values pushed in pairs */
void *map_get(const struct vec *keys, const struct vec *values, const void *key);
void *map_get_text(const struct vec *keys, const struct vec *values, const char *key);

/* reg from the vendor's cell counts to mainline's under a node the vocabulary names */
struct cells {
	uint32_t vendor_address, vendor_size;
	uint32_t address, size;
};

struct completion {
	struct node *out, *mnode;
	bool stated;
};

/* a conversion the vocabulary names for a vendor node, run once the tree is whole */
struct built {
	const struct rule *rule;
	struct node *fnode;
	const struct prop *prop; /* the property the rule matched, for a property's conversion */
	const char *path;
};

/* an /aliases entry, converted once every node has its translated path */
struct alias {
	struct node *out;
	struct prop *prop;
	const char *path;
};

struct translator {
	struct arena *arena;
	const struct vocabulary *v;
	const struct dtcx2_input *in;
	struct report report;
	struct tree vendor, mainline;
	struct node *out;

	const char **lineage; /* compatibles of the node being read and the nodes above it */
	size_t nlineage;
	struct node *current; /* the vendor node whose properties are being read */
	const char **scopes; /* its compatibles and name, for scoped rules */
	size_t nscopes;
	const char *token; /* the node rule that matched, for the report */
	struct node *elsewhere; /* a mainline node the vendor's label names at another address */

	struct vec matched; /* mainline nodes a vendor node met */
	struct vec written_keys, written_values; /* mainline node -> its translated node */
	struct vec placed_keys, placed_values; /* translated node -> its mainline node */
	struct vec path_keys, path_values; /* vendor path -> translated path, for aliases */
	struct vec absolute_keys, absolute_values; /* mainline node -> its CPU address */
	struct vec completions, built, aliases;
	struct vec lifted; /* a wrapper's children, for its parent to take */
	struct vec shells; /* vendor-only nodes each of whose contents went elsewhere */
	struct vec pin_groups; /* the vendor's pin groups, translated */
	struct vec unscaled; /* labels of nodes whose OPP table was withheld */
	struct vec mainline_pins; /* nodes whose pin state completion took from mainline */
	struct vec used; /* vendor nodes a property references, pin states and aliases aside */
	struct vec regulator_names;
	/* struct built, each: the vendor's operating-points for OPP v2 tables, the supplies their
	 * OPPs bound, the hosts whose pin banks run at 1.8 V */
	struct vec opp_tables, opp_rails, low_banks;
};

/* translate.c */
const struct rule *find_rule(const struct translator *t, const struct rule_list *list,
			     const char *token, const char **scopes, size_t nscopes,
			     struct captures *captures);
const char *vendor_label(struct translator *t, const char *label);
const char *spelling(struct translator *t, const struct ref *ref);
int translate(struct translator *t);

/* props.c */
void translate_props(struct translator *t, struct node *fnode, struct node *out,
		     const char *path, const char **scopes, size_t nscopes,
		     const struct node *mnode, const struct cells *cells);
void run_aliases(struct translator *t);
bool shell_only(const struct node *out);
void add_completion(struct translator *t, struct node *out, struct node *mnode, bool stated);
void record_built(struct translator *t, struct vec *into, const struct rule *rule,
		  struct node *fnode, const struct prop *prop, const char *path);
struct prop *rule_value(struct translator *t, const struct rule *rule, const char *name);
struct prop *cells_prop(struct translator *t, const char *name, const uint32_t *cells,
			size_t count);
struct prop *revalued(struct translator *t, struct prop *prop, const char *name);
struct prop *sunxi_spec(struct translator *t, const struct prop *prop, const char *name,
			uint32_t flags, bool pull);

/* finish.c */
void unthrottle(struct translator *t);
void drop_unreferenced(struct translator *t);
void drop_unselected(struct translator *t);
void selected_functions(struct translator *t);
bool pinctrl_state(const char *name);
void contested(struct translator *t);
int resolve(struct translator *t);

/* convert.c */
int conversions(struct translator *t);

/* defaults.c */
void defaulted(struct translator *t);

#endif
