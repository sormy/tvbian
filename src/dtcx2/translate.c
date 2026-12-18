// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * A vendor tree in mainline's dialect, as tools/dtcx/translate.py writes it: each vendor node
 * meets its counterpart in mainline's SoC tree; the SoC's facts are mainline's, the board's the
 * vendor's; every vendor token has the outcome the vocabulary gives it, or is reported.
 */

#include <string.h>

#include "translate.h"

#define SHADOWED "shadowed-by"
#define KEPT_WITH "same-with"
#define OPP_TABLE "operating-points-v2"
#define PINS_SUFFIX "-pins"
#define LETTERS 26
#define SPEC_ADDRESS_CELLS 2
#define SPEC_SIZE_CELLS 1
#define MAX_TOKENS 16 /* a node's name with its unit address, its compatibles, its name */

/* vocabulary.BUILT: vendor nodes written as the mainline nodes they describe */
static const char *const built_actions[] = {
	"pwrseq", "vbus", "enable", "boot-voltage", "leds", "hdmi-connector",
	"bluetooth-reset", "bluetooth-uart", "bank-bias", "recovery-key", "supply",
	"aml-slot", "aml-pwrseq", "aml-32k", "cec", "rk-sound-card", "pwm-ir",
	"init-voltage", "hdmi-ddc-i2c", "console", "led-roles", "adc-recovery",
	"shared-reset", "radio-pcm", "gpu-power", "rk-bluetooth", "rk-wlan", "panel-bus",
	"host-vbus",
};

bool vec_push(struct arena *arena, struct vec *vec, void *item)
{
	if (vec->count == vec->cap) {
		size_t cap = vec->cap * 2 + 8;
		void **items = arena_alloc(arena, cap * sizeof(*items));

		if (!items)
			return false;
		if (vec->count)
			memcpy(items, vec->items, vec->count * sizeof(*items));
		vec->items = items;
		vec->cap = cap;
	}
	vec->items[vec->count++] = item;
	return true;
}

bool vec_has(const struct vec *vec, const void *item)
{
	for (size_t i = 0; i < vec->count; i++)
		if (vec->items[i] == item)
			return true;
	return false;
}

void *map_get(const struct vec *keys, const struct vec *values, const void *key)
{
	for (size_t i = keys->count; i-- > 0;)
		if (keys->items[i] == key)
			return values->items[i];
	return NULL;
}

void *map_get_text(const struct vec *keys, const struct vec *values, const char *key)
{
	for (size_t i = keys->count; i-- > 0;)
		if (!strcmp(keys->items[i], key))
			return values->items[i];
	return NULL;
}

static bool is(const char *a, const char *b)
{
	return !strcmp(a, b);
}

static bool built(const char *action)
{
	for (size_t i = 0; i < sizeof(built_actions) / sizeof(built_actions[0]); i++)
		if (is(action, built_actions[i]))
			return true;
	return false;
}

static bool in_scopes(const char *scope, const char **scopes, size_t count)
{
	for (size_t i = 0; i < count; i++)
		if (is(scopes[i], scope))
			return true;
	return false;
}

/* The node also has a property its driver reads in this one's place. */
static bool shadowed(const struct translator *t, const struct rule *rule)
{
	for (int i = 0; t->current && i < rule->nargs; i++)
		if (node_prop(t->current, rule_arg(rule, i)))
			return true;
	return false;
}

/* The rule for a token: one scoped to this node's compatible or name first. */
const struct rule *find_rule(const struct translator *t, const struct rule_list *list,
			     const char *token, const char **scopes, size_t nscopes,
			     struct captures *captures)
{
	for (int scoped = 1; scoped >= 0; scoped--)
		for (size_t i = 0; i < list->count; i++) {
			const struct rule *rule = &list->rules[i];
			bool conditional = is(rule->action, SHADOWED) || is(rule->action, KEPT_WITH);

			if ((rule->scope[0] != '\0') != scoped)
				continue;
			if (scoped && !in_scopes(rule->scope, scopes, nscopes))
				continue;
			if (pattern_match(rule->pattern, token, captures) &&
			    !(conditional && !shadowed(t, rule)))
				return rule;
		}
	return NULL;
}

/* The token as mainline names it, by a rule scoped to a compatible of this node or one above. */
static const char *renamed(struct translator *t, const struct rule_list *list, const char *token,
			   const char **scopes, size_t nscopes)
{
	struct captures captures;
	const struct rule *rule = find_rule(t, list, token, scopes, nscopes, &captures);

	return rule ? fill(t->arena, rule_arg(rule, 0), &captures) : NULL;
}

/* A vendor label as the translation spells it: renamed, "-" where it is dropped. */
const char *vendor_label(struct translator *t, const char *label)
{
	const char *name = renamed(t, &t->v->labels, label, NULL, 0);

	return name ? name : label;
}

/* How the translated tree's text names a reference's target: a label, or NULL for a path. */
const char *spelling(struct translator *t, const struct ref *ref)
{
	if (!ref->target)
		return ref->label;
	if (ref->target->side == VENDOR) {
		const char *label = min_label(ref->target);

		return label ? vendor_label(t, label) : NULL;
	}
	return ref->target->nlabels ? ref->target->labels[0] : NULL;
}

static bool pin_group(const struct translator *t, const struct node *node)
{
	const char *names = t->v->pin_group;

	for (int at = 0; names && at < t->v->pin_grouplen; at += strlen(names + at) + 1)
		if (node_prop(node, names + at))
			return true;
	return false;
}

static bool ladder(const struct node *mnode)
{
	const struct prop *compatible = node_prop(mnode, "compatible");

	return compatible && contains_text(compatible, OPP_TABLE);
}

static uint32_t prop_u32(const struct node *node, const char *name, uint32_t otherwise)
{
	const struct prop *prop = node_prop(node, name);

	return prop && prop->len >= 4 ? cell(prop, 0) : otherwise;
}

static uint64_t cells_number(const struct prop *prop, size_t from, size_t count)
{
	uint64_t value = 0;

	for (size_t i = 0; i < count; i++)
		value = value << 32 | cell(prop, from + i);
	return value;
}

static bool hex_only(const char *text)
{
	if (!*text)
		return false;
	for (; *text; text++)
		if (!((*text >= '0' && *text <= '9') || (*text >= 'a' && *text <= 'f')))
			return false;
	return true;
}

/* A node's unit address through each bus's ranges up to the root, NULL where none. */
static const char *cpu_address(struct translator *t, const struct node *node)
{
	const char *address = unit_of(t->arena, node->name);
	char *first = arena_strdup(t->arena, address);

	if (!first)
		return NULL;
	first[strcspn(first, ",")] = '\0';
	if (!hex_only(first))
		return NULL;
	uint64_t value = strtoull_hex(first);

	for (const struct node *bus = node->parent; bus && bus->parent; bus = bus->parent) {
		const struct prop *ranges = node_prop(bus, "ranges");

		if (!ranges)
			return NULL;
		if (!ranges->len)
			continue;
		size_t child = prop_u32(bus, "#address-cells", SPEC_ADDRESS_CELLS);
		size_t parent = prop_u32(bus->parent, "#address-cells", SPEC_ADDRESS_CELLS);
		size_t size = prop_u32(bus, "#size-cells", SPEC_SIZE_CELLS);
		size_t stride = child + parent + size, cells = cell_count(ranges);
		bool found = false;

		for (size_t at = 0; stride && at + stride <= cells; at += stride) {
			uint64_t base = cells_number(ranges, at, child);
			uint64_t target = cells_number(ranges, at + child, parent);
			uint64_t length = cells_number(ranges, at + child + parent, size);

			if (base <= value && value < base + length) {
				value = value - base + target;
				found = true;
				break;
			}
		}
		if (!found)
			return NULL;
	}
	return arena_printf(t->arena, "%llx", (unsigned long long)value);
}

static const char *absolute(struct translator *t, const struct node *mnode)
{
	const char *found = map_get(&t->absolute_keys, &t->absolute_values, mnode);

	if (!found && !vec_has(&t->absolute_keys, mnode)) {
		found = cpu_address(t, mnode);
		vec_push(t->arena, &t->absolute_keys, (void *)mnode);
		vec_push(t->arena, &t->absolute_values, (void *)found);
	}
	return found;
}

/* The one mainline node at this address, as its unit address or as the CPU sees it. */
static struct node *mainline_at(struct translator *t, const char *address)
{
	struct node *found = NULL, *root = t->mainline.root;

	if (!*address)
		return NULL;
	for (struct node *n = root; n; n = next_in_walk(n, root)) {
		const char *cpu = absolute(t, n);

		if (is(unit_of(t->arena, n->name), address) || (cpu && is(cpu, address))) {
			if (found)
				return NULL;
			found = n;
		}
	}
	return found;
}

/* The one mainline node of this name anywhere. */
static struct node *mainline_named(struct translator *t, const char *name)
{
	struct node *found = NULL, *root = t->mainline.root;

	for (struct node *n = root->children ? root->children : NULL; n; n = next_in_walk(n, root))
		if (is(n->name, name)) {
			if (found)
				return NULL;
			found = n;
		}
	return found;
}

/* parent's child at this unit address, else of this name. */
static struct node *mainline_child(struct translator *t, struct node *parent, const char *name,
				   const char *address)
{
	struct node *at = NULL, *named = NULL;
	int nat = 0, nnamed = 0;

	for (struct node *c = parent->children; c; c = c->next) {
		if (*address && is(unit_of(t->arena, c->name), address)) {
			at = c;
			nat++;
		}
		if (is(base_name(t->arena, c->name), name)) {
			named = c;
			nnamed++;
		}
	}
	return nat == 1 ? at : nnamed == 1 ? named : NULL;
}

/* Where a node's registers start, read as one cell or as two. */
static size_t reg_starts(struct translator *t, const struct node *node, const char **out)
{
	const struct prop *reg = node_prop(node, "reg");

	if (!reg || !reg->len || reg->len % 4 || is_strings(reg))
		return 0;
	uint32_t first = cell(reg, 0);
	uint32_t last = cell_count(reg) > 1 ? cell(reg, 1) : first;

	out[0] = arena_printf(t->arena, "%x", first);
	out[1] = arena_printf(t->arena, "%llx", (unsigned long long)first << 32 | last);
	return 2;
}

/* Whether the mainline node a label names sits at the vendor node's address. */
static bool located(struct translator *t, const struct node *fnode, struct node *mnode)
{
	const char *vendor = unit_of(t->arena, fnode->name);
	const char *mainline = unit_of(t->arena, mnode->name);
	const char *starts[2], *cpu = absolute(t, mnode);
	size_t count;

	if (!*vendor || !*mainline)
		return true;
	count = reg_starts(t, fnode, starts);
	for (size_t i = 0; i <= count; i++) {
		const char *at = i ? starts[i - 1] : vendor;

		if (is(at, mainline) || (cpu && is(at, cpu)))
			return true;
	}
	return false;
}

/* Where the vocabulary names the vendor compatible's mainline one, the mainline node has it. */
static bool agrees(struct translator *t, const struct node *fnode, const struct node *mnode)
{
	const char **vendor, **mainline;
	size_t nvendor = compatibles(t->arena, fnode, &vendor);
	const struct compatible_map *map = nvendor ? compatible_rule(t->v, vendor[0]) : NULL;

	if (!map || !map->nmainline)
		return true;
	size_t nmainline = compatibles(t->arena, mnode, &mainline);

	for (size_t i = 0; i < nmainline; i++)
		if (in_list(map->mainline, map->mainlinelen, mainline[i]))
			return true;
	return false;
}

/* The mainline node this vendor node is, never one whose compatible says it is another block. */
static struct node *counterpart(struct translator *t, const struct node *fnode,
				struct node *mparent)
{
	const char *base = base_name(t->arena, fnode->name);
	const char *name = renamed(t, &t->v->names, base, t->lineage, t->nlineage);
	const char *address = unit_of(t->arena, fnode->name);
	struct vec candidates = { 0 };

	if (!name)
		name = base;
	t->elsewhere = NULL;
	for (size_t i = 0; i < fnode->nlabels; i++) {
		struct node *labelled = node_by_label(t->mainline.root,
						      vendor_label(t, fnode->labels[i]));

		if (labelled && !located(t, fnode, labelled)) {
			if (!t->elsewhere)
				t->elsewhere = labelled;
			continue;
		}
		vec_push(t->arena, &candidates, labelled);
	}
	vec_push(t->arena, &candidates, mparent ? mainline_child(t, mparent, name, address) : NULL);
	if (!*address && !(mparent && ladder(mparent))) {
		vec_push(t->arena, &candidates, mainline_named(t, name));
	} else {
		const char **vendor;

		if (compatibles(t->arena, fnode, &vendor))
			vec_push(t->arena, &candidates, mainline_at(t, address));
	}
	for (size_t i = 0; i < candidates.count; i++)
		if (candidates.items[i] && agrees(t, fnode, candidates.items[i]))
			return candidates.items[i];
	return NULL;
}

/* A node with reg and no unit address is named after its first reg cell. */
static const char *reg_address(struct translator *t, const struct node *fnode)
{
	const struct prop *reg = node_prop(fnode, "reg");

	if (!reg || reg->len < 4 || reg->len % 4 || is_strings(reg))
		return "";
	return arena_printf(t->arena, "%x", cell(reg, 0));
}

/* A pin group's vendor unit as the letter the vendor's labels give it. */
static const char *variant(struct translator *t, const char *address)
{
	unsigned long long number = strtoull_hex(address);

	return number < LETTERS ? arena_printf(t->arena, "%c", (int)('a' + number)) : address;
}

static char *dashed(char *name)
{
	for (char *p = name; p && *p; p++)
		if (*p == '_')
			*p = '-';
	return name;
}

static bool ends_with(const char *text, const char *end)
{
	size_t len = strlen(text), elen = strlen(end);

	return len >= elen && !strcmp(text + len - elen, end);
}

static const char *unmatched_name(struct translator *t, const struct node *fnode)
{
	const char *base = base_name(t->arena, fnode->name);
	const char *name = renamed(t, &t->v->names, base, t->lineage, t->nlineage);
	const char *address = unit_of(t->arena, fnode->name);

	if (!name)
		name = base;
	if (!*address)
		address = reg_address(t, fnode);
	if (pin_group(t, fnode) && !ends_with(name, "-pins") && !ends_with(name, "_pins"))
		return dashed(*address ? arena_printf(t->arena, "%s-%s" PINS_SUFFIX, name,
						      variant(t, address)) :
					 arena_printf(t->arena, "%s" PINS_SUFFIX, name));
	if (*address)
		return arena_printf(t->arena, ends_with(name, "-") ? "%s%s" : "%s@%s", name, address);
	return name;
}

static void vendor_cells(const struct node *fnode, struct cells *out)
{
	out->vendor_address = prop_u32(fnode, "#address-cells", SPEC_ADDRESS_CELLS);
	out->vendor_size = prop_u32(fnode, "#size-cells", SPEC_SIZE_CELLS);
}

static const struct cells_rule *cells_rule(const struct translator *t, const char *base)
{
	for (size_t i = 0; i < t->v->ncells; i++)
		if (is(t->v->cells[i].node, base))
			return &t->v->cells[i];
	return NULL;
}

/* A wrapper's child with the wrapper's pin state where it has none. */
static struct node *with_state_of(struct translator *t, const struct node *wrapper,
				  struct node *child)
{
	bool wrapper_state = false;

	for (struct prop *p = wrapper->props; p; p = p->next)
		wrapper_state |= !strncmp(p->name, "pinctrl-", 8);
	for (struct prop *p = child->props; p; p = p->next)
		if (!strncmp(p->name, "pinctrl-", 8))
			return child;
	if (!wrapper_state)
		return child;
	struct node *out = node_copy(t->arena, child, VENDOR);

	out->children = child->children;
	out->parent = child->parent;
	out->phandle = child->phandle;
	for (struct prop *p = wrapper->props; p; p = p->next)
		if (!strncmp(p->name, "pinctrl-", 8))
			prop_append(out, prop_copy(t->arena, p));
	return out;
}

/* Another vendor node for a block already written: its properties added to the block's. */
static void merge(struct translator *t, struct node *out, struct node *from, const char *path)
{
	for (struct prop *p = from->props, *next; p; p = next) {
		struct prop *have = node_prop(out, p->name);

		next = p->next;
		if (!have)
			prop_append(out, p);
		else if (have->len != p->len || memcmp(have->data, p->data, p->len))
			report(&t->report, UNRESOLVED,
			       arena_printf(t->arena, "property %s: two vendor nodes differ", p->name),
			       path);
	}
	for (struct node *c = from->children, *next; c; c = next) {
		next = c->next;
		child_append(out, c);
	}
}

static struct node *translate_node(struct translator *t, struct node *fnode, const char *path,
				   struct node *mparent, const struct cells *cells);

static struct node *translated(struct translator *t, struct node *fnode, const char *path,
			       struct node *mparent, const struct cells *cells)
{
	const char **vendor;
	size_t nvendor = compatibles(t->arena, fnode, &vendor);
	const char **scopes = arena_alloc(t->arena, (nvendor + 1) * sizeof(*scopes));
	const char *base = base_name(t->arena, fnode->name);
	const char *tokens[MAX_TOKENS];
	size_t ntokens = 0;

	if (!scopes)
		return NULL;
	memcpy(scopes, vendor, nvendor * sizeof(*scopes));
	scopes[nvendor] = base;
	if (*unit_of(t->arena, fnode->name))
		tokens[ntokens++] = fnode->name;
	for (size_t i = 0; i <= nvendor && ntokens < MAX_TOKENS - 1; i++)
		tokens[ntokens++] = scopes[i];
	tokens[ntokens++] = fnode->name;
	for (size_t i = 0; i < ntokens; i++) {
		const struct rule *rule = find_rule(t, &t->v->nodes, tokens[i], NULL, 0, NULL);

		t->token = rule ? rule->pattern : tokens[i];
		if (!rule)
			continue;
		if (built(rule->action)) {
			record_built(t, &t->built, rule, fnode, NULL, path);
			return NULL;
		}
		if (is(rule->action, WRAPPER)) {
			for (struct node *c = fnode->children; c; c = c->next) {
				struct node *child = with_state_of(t, fnode, c);
				struct node *out = translate_node(
					t, child, arena_printf(t->arena, "%s/%s", path, child->name),
					mparent, cells);

				if (out)
					vec_push(t->arena, &t->lifted, out);
			}
			return NULL;
		}
		if (is(rule->action, "unused-by")) {
			const struct prop *flag = node_prop(fnode, rule_arg(rule, 0));

			if (flag && !(flag->len == 4 && !is_strings(flag) && !cell(flag, 0)))
				report(&t->report, UNRESOLVED,
				       arena_printf(t->arena, "node %s", t->token), path);
			return NULL;
		}
		if (is(rule->action, DROPPED) || is(rule->action, UNRESOLVED) ||
		    is(rule->action, UNSUPPORTED)) {
			report(&t->report, rule->action, arena_printf(t->arena, "node %s", t->token),
			       path);
			return NULL;
		}
		break;
	}
	if (okay(fnode))
		for (size_t i = 0; i <= nvendor; i++) {
			const struct rule *rule = find_rule(t, &t->v->also, scopes[i], NULL, 0, NULL);

			if (rule) {
				record_built(t, &t->built, rule, fnode, NULL, path);
				break;
			}
		}
	struct node *mnode = *path ? counterpart(t, fnode, mparent) : t->mainline.root;

	if (!mnode && t->elsewhere) {
		report(&t->report, UNRESOLVED,
		       arena_printf(t->arena, "label at another address: %s",
				    node_path(t->arena, t->elsewhere)),
		       path);
		return NULL;
	}
	if (mnode)
		vec_push(t->arena, &t->matched, mnode);
	if (!mnode && nvendor && !compatible_rule(t->v, vendor[0])) {
		report(&t->report, UNKNOWN, arena_printf(t->arena, "compatible %s", vendor[0]),
		       path);
		return NULL;
	}
	struct node *out = node_new(t->arena, mnode ? mnode->name : unmatched_name(t, fnode),
				    OUTPUT);

	if (!out)
		return NULL;
	if (mnode) {
		for (size_t i = 0; i < mnode->nlabels; i++)
			label_add(t->arena, out, mnode->labels[i]);
	} else {
		for (size_t i = 0; i < fnode->nlabels; i++) {
			const char *label = vendor_label(t, fnode->labels[i]);

			if (!is(label, "-"))
				label_add(t->arena, out, label);
		}
	}
	const char *parent_path = *path ? arena_strdup(t->arena, path) : "/";
	char *slash = parent_path ? strrchr(parent_path, '/') : NULL;

	if (slash && slash != parent_path)
		*slash = '\0';
	else if (slash)
		parent_path = "/";
	const char *above = map_get_text(&t->path_keys, &t->path_values, parent_path);
	const char *translated_path;

	if (mnode)
		translated_path = node_path(t->arena, mnode);
	else if (*path)
		translated_path = arena_printf(t->arena, "%s/%s",
					       above && strcmp(above, "/") ? above : "", out->name);
	else
		translated_path = "/";
	vec_push(t->arena, &t->path_keys, (void *)(*path ? path : "/"));
	vec_push(t->arena, &t->path_values, (void *)translated_path);
	translate_props(t, fnode, out, path, scopes, nvendor + 1, mnode, cells);

	const struct cells_rule *inner_rule = cells_rule(t, base);
	struct cells inner;

	if (inner_rule) {
		vendor_cells(fnode, &inner);
		inner.address = inner_rule->address;
		inner.size = inner_rule->size;
	}
	struct vec lifted = t->lifted;

	t->lifted = (struct vec){ 0 };
	for (struct node *c = fnode->children; c; c = c->next)
		child_append(out, translate_node(t, c, arena_printf(t->arena, "%s/%s", path, c->name),
						 mnode, inner_rule ? &inner : NULL));
	for (size_t i = 0; i < t->lifted.count; i++)
		child_append(out, t->lifted.items[i]);
	t->lifted = lifted;

	struct node *written = mnode ? map_get(&t->written_keys, &t->written_values, mnode) : NULL;

	if (written) {
		merge(t, written, out, path);
		return NULL;
	}
	if (!mnode && pin_group(t, fnode))
		vec_push(t->arena, &t->pin_groups, out);
	if (!mnode && !out->children && shell_only(out))
		vec_push(t->arena, &t->shells, out);
	if (mnode) {
		vec_push(t->arena, &t->placed_keys, out);
		vec_push(t->arena, &t->placed_values, mnode);
		vec_push(t->arena, &t->written_keys, mnode);
		vec_push(t->arena, &t->written_values, out);
		add_completion(t, out, mnode, node_prop(fnode, "status") != NULL);
	}
	return out;
}

static struct node *translate_node(struct translator *t, struct node *fnode, const char *path,
				   struct node *mparent, const struct cells *cells)
{
	const char **above = t->lineage;
	size_t nabove = t->nlineage;
	bool asleep = t->report.dormant;
	const char **vendor;
	size_t nvendor = compatibles(t->arena, fnode, &vendor);
	const struct prop *status = node_prop(fnode, "status");
	const char **lineage = arena_alloc(t->arena, (nabove + nvendor + 1) * sizeof(*lineage));

	if (!lineage)
		return NULL;
	memcpy(lineage, above, nabove * sizeof(*lineage));
	memcpy(lineage + nabove, vendor, nvendor * sizeof(*lineage));
	t->lineage = lineage;
	t->nlineage = nabove + nvendor;
	t->report.dormant = asleep || (status && contains_text(status, "disable"));
	struct node *out = translated(t, fnode, path, mparent, cells);

	t->lineage = above;
	t->nlineage = nabove;
	t->report.dormant = asleep;
	return out;
}

/* The mainline node and its subtree, less the nodes vendor nodes met. */
static struct node *unmatched(struct translator *t, struct node *mnode)
{
	struct node *out = node_copy(t->arena, mnode, OUTPUT);

	for (struct node *c = mnode->children; c; c = c->next)
		if (!vec_has(&t->matched, c))
			child_append(out, unmatched(t, c));
	vec_push(t->arena, &t->placed_keys, out);
	vec_push(t->arena, &t->placed_values, mnode);
	return out;
}

static bool withheld(struct translator *t, const char *name, const struct node *mnode)
{
	const char **scopes;
	size_t count = compatibles(t->arena, mnode, &scopes);
	const char **all = arena_alloc(t->arena, (count + 1) * sizeof(*all));

	if (!all)
		return false;
	memcpy(all, scopes, count * sizeof(*all));
	all[count] = base_name(t->arena, mnode->name);
	const struct rule *rule = find_rule(t, &t->v->props, name, all, count + 1, NULL);

	return rule && is(rule->action, WITHHOLD);
}

static uint64_t opp_rate(const struct node *row)
{
	const struct prop *hz = node_prop(row, "opp-hz");

	if (!hz || hz->len < 8 || hz->len % 8)
		return 0;
	return cells_number(hz, 0, 2);
}

/* What mainline's node says and the vendor's does not. */
static void complete(struct translator *t, struct node *out, struct node *mnode, bool stated)
{
	bool enabled = !node_prop(mnode, "status");
	struct prop *status = node_prop(out, "status");

	if (enabled && status && contains_text(status, "okay"))
		prop_remove(out, status);
	if (!enabled && !node_prop(out, "status") && !stated)
		prop_append(out, prop_new(t->arena, "status", "okay", sizeof("okay")));
	struct prop *own = out->props;

	out->props = NULL;
	for (struct prop *p = mnode->props; p; p = p->next) {
		bool have = false;

		for (struct prop *o = own; o; o = o->next)
			have |= is(o->name, p->name);
		if (have || withheld(t, p->name, mnode))
			continue;
		prop_append(out, prop_copy(t->arena, p));
		if (pinctrl_state(p->name) && !vec_has(&t->mainline_pins, out))
			vec_push(t->arena, &t->mainline_pins, out);
	}
	for (struct prop *p = own, *next; p; p = next) {
		next = p->next;
		prop_append(out, p);
	}
	if (!node_prop(out, OPP_TABLE) && withheld(t, OPP_TABLE, mnode))
		for (size_t i = 0; i < out->nlabels; i++)
			vec_push(t->arena, &t->unscaled, (void *)out->labels[i]);
	bool is_ladder = ladder(mnode);
	uint64_t slowest = 0;

	for (struct node *c = out->children; c; c = c->next) {
		uint64_t rate = opp_rate(c);

		if (!strncmp(c->name, "opp-", 4) && (!slowest || rate < slowest))
			slowest = rate;
	}
	for (struct node *c = mnode->children; c; c = c->next) {
		bool named = false;

		if (is_ladder && !strncmp(c->name, "opp-", 4) &&
		    !(node_prop(c, "opp-suspend") && opp_rate(c) > 0 && opp_rate(c) < slowest))
			continue;
		for (struct node *o = out->children; o; o = o->next)
			named |= is(o->name, c->name);
		if (!named && !vec_has(&t->matched, c))
			child_append(out, unmatched(t, c));
	}
}

/* Each node with a mainline counterpart moved under the node at its mainline parent's place. */
static void relocate(struct translator *t, struct node *root)
{
	struct vec parents = { 0 }, at_keys = { 0 }, at_values = { 0 };

	for (struct node *n = root; n; n = next_in_walk(n, root)) {
		struct node *mnode = map_get(&t->placed_keys, &t->placed_values, n);

		vec_push(t->arena, &parents, n);
		if (mnode) {
			vec_push(t->arena, &at_keys, mnode);
			vec_push(t->arena, &at_values, n);
		}
	}
	vec_push(t->arena, &at_keys, t->mainline.root);
	vec_push(t->arena, &at_values, root);
	for (size_t i = 0; i < parents.count; i++) {
		struct node *parent = parents.items[i];

		for (struct node *c = parent->children, *next; c; c = next) {
			struct node *target = map_get(&t->placed_keys, &t->placed_values, c);
			struct node *home;

			next = c->next;
			if (!target)
				continue;
			home = map_get(&at_keys, &at_values,
				       target->parent ? target->parent : t->mainline.root);
			if (home && home != parent) {
				child_remove(parent, c);
				child_append(home, c);
			}
		}
	}
}

int translate(struct translator *t)
{
	int err;

	t->out = translate_node(t, t->vendor.root, "", NULL, NULL);
	if (!t->out)
		t->out = node_new(t->arena, "/", OUTPUT);
	t->out->name = "/";
	run_aliases(t);
	for (size_t i = 0; i < t->completions.count; i++) {
		struct completion *c = t->completions.items[i];

		complete(t, c->out, c->mnode, c->stated);
	}
	relocate(t, t->out);
	err = conversions(t);
	if (err)
		return err;
	unthrottle(t);
	drop_unreferenced(t);
	contested(t);
	drop_unselected(t);
	selected_functions(t);
	defaulted(t);
	return t->arena->failed ? DTCX2_NO_MEMORY : resolve(t);
}
