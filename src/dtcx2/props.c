// SPDX-License-Identifier: GPL-2.0-or-later
/* A vendor node's properties, each by the outcome its rule gives it. */

#include <string.h>

#include "translate.h"

#define SAME "same"
#define DEFAULT_STATE "default"
#define MAX_STATES 16
#define CELL_BITS 32

static bool is(const char *a, const char *b)
{
	return !strcmp(a, b);
}

/* A number as Python's int(text, 0) reads it. */
static bool parse_int(const char *text, long long *out)
{
	bool negative = *text == '-';
	unsigned long long value = 0;

	text += negative;
	if (text[0] == '0' && (text[1] == 'x' || text[1] == 'X')) {
		text += 2;
		if (!*text)
			return false;
		for (; *text; text++) {
			char c = *text | 0x20;

			if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f')))
				return false;
			value = value << 4 | (unsigned long long)(c <= '9' ? c - '0' : c - 'a' + 10);
		}
	} else {
		if (!*text)
			return false;
		for (; *text; text++) {
			if (*text < '0' || *text > '9')
				return false;
			value = value * 10 + (unsigned long long)(*text - '0');
		}
	}
	*out = negative ? -(long long)value : (long long)value;
	return true;
}

struct prop *cells_prop(struct translator *t, const char *name, const uint32_t *cells,
			size_t count)
{
	struct prop *prop = prop_new(t->arena, name, NULL, count * 4);

	for (size_t i = 0; prop && i < count; i++) {
		fdt32_t value = cpu_to_fdt32(cells[i]);

		memcpy(prop->data + 4 * i, &value, 4);
	}
	if (prop)
		prop->side = OUTPUT;
	return prop;
}

static struct prop *renamed_copy(struct translator *t, const struct prop *prop, const char *name)
{
	struct prop *out = prop_copy(t->arena, prop);

	if (out)
		out->name = name;
	return out;
}

/* The value a rule writes, compiled ahead with the label each phandle names. */
struct prop *rule_value(struct translator *t, const struct rule *rule, const char *name)
{
	struct prop *prop = prop_new(t->arena, name, rule->value, rule->valuelen);
	const char *label = rule->value_labels;

	if (!prop)
		return NULL;
	prop->side = OUTPUT;
	prop->refs = arena_alloc(t->arena, (rule->nvalue_refs + 1) * sizeof(*prop->refs));
	for (int i = 0; prop->refs && i < rule->nvalue_refs; i++) {
		prop->refs[i].at = fdt32_to_cpu(rule->value_at[i]);
		prop->refs[i].label = label;
		label += strlen(label) + 1;
	}
	prop->nrefs = rule->nvalue_refs;
	return prop;
}

/* Each string of the value as mainline names it, by the value rules of property name. */
struct prop *revalued(struct translator *t, struct prop *prop, const char *name)
{
	size_t count = string_count(prop), len = 0;
	const char **words = arena_alloc(t->arena, (count + 1) * sizeof(*words));

	if (!count || !words)
		return prop;
	for (size_t i = 0; i < count; i++) {
		const char *word = string_at(prop, i);

		words[i] = word;
		for (size_t r = 0; r < t->v->values.count; r++) {
			const struct rule *rule = &t->v->values.rules[r];
			struct captures captures;

			if (is(rule_arg(rule, 0), name) &&
			    pattern_match(rule->pattern, word, &captures)) {
				words[i] = fill(t->arena, rule_arg(rule, 1), &captures);
				break;
			}
		}
		len += strlen(words[i]) + 1;
	}
	struct prop *out = prop_new(t->arena, prop->name, NULL, len);

	for (size_t i = 0, at = 0; out && i < count; i++) {
		memcpy(out->data + at, words[i], strlen(words[i]) + 1);
		at += strlen(words[i]) + 1;
	}
	if (out)
		out->side = prop->side;
	return out;
}

/* reg from the vendor's cell counts to mainline's: a cell added in front as zero, a high cell
 * dropped where zero; a nonzero one reported, never cut. */
static struct prop *recelled(struct translator *t, const struct prop *prop,
			     const struct cells *cells, const char *path)
{
	size_t words = cell_count(prop), stride = cells->vendor_address + cells->vendor_size;
	uint32_t *keep = arena_alloc(t->arena, (words * 2 + 8) * sizeof(*keep));
	size_t kept = 0;

	if (!keep)
		return NULL;
	for (size_t start = 0; stride && start < words; start += stride) {
		size_t end = start + stride < words ? start + stride : words;
		size_t split = start + cells->vendor_address < end ? start + cells->vendor_address :
								      end;
		struct {
			size_t from, to;
			uint32_t target;
		} fields[] = { { start, split, cells->address }, { split, end, cells->size } };

		for (size_t f = 0; f < 2; f++) {
			long extra = (long)(fields[f].to - fields[f].from) - (long)fields[f].target;
			size_t len = fields[f].to - fields[f].from;
			size_t high = extra >= 0 ? (size_t)extra :
				      (long)len + extra > 0 ? (size_t)((long)len + extra) : 0;

			for (size_t i = 0; i < high; i++)
				if (cell(prop, fields[f].from + i)) {
					report(&t->report, UNKNOWN,
					       arena_printf(t->arena,
							    "value of %s: a nonzero high cell",
							    prop->name),
					       path);
					break;
				}
			for (long z = 0; z < -extra; z++)
				keep[kept++] = 0;
			for (size_t i = fields[f].from + (extra > 0 ? (size_t)extra : 0);
			     i < fields[f].to; i++)
				keep[kept++] = cell(prop, i);
		}
	}
	return cells_prop(t, prop->name, keep, kept);
}

/* A vendor gpio, <&pio bank pin mux pull drive data>, as mainline's <&pio bank pin flags>. */
/* A vendor gpio, <&pio bank pin mux pull drive data>, as mainline's <&pio bank pin flags>: the
 * polarity the binding gives it, which the vendor's cells do not carry; with pull, its pull cell as
 * a pull flag. */
struct prop *sunxi_spec(struct translator *t, const struct prop *prop, const char *name,
			uint32_t flags, bool pull)
{
	if (cell_count(prop) < SUNXI_SPEC_CELLS)
		return NULL;
	if (pull && cell_count(prop) > SUNXI_PULL_CELL) {
		uint32_t bias = cell(prop, SUNXI_PULL_CELL);

		flags |= bias == SUNXI_PULL_UP ? GPIO_PULL_UP : bias == SUNXI_PULL_DOWN ? GPIO_PULL_DOWN : 0;
	}
	uint32_t cells[] = { cell(prop, 0), cell(prop, 1), cell(prop, 2), flags };
	struct prop *out = cells_prop(t, name, cells, SUNXI_SPEC_CELLS + 1);

	if (out && prop->nrefs && !prop->refs[0].at) {
		out->refs = arena_alloc(t->arena, sizeof(*out->refs));
		if (out->refs) {
			out->refs[0] = prop->refs[0];
			out->nrefs = 1;
		}
	}
	return out;
}

static struct prop *sunxi_gpio(struct translator *t, const struct prop *prop,
			       const struct rule *rule, const char *path)
{
	uint32_t flags = is(rule_arg(rule, 0), "low") ? GPIO_ACTIVE_LOW : GPIO_ACTIVE_HIGH;

	if (cell_count(prop) <= SUNXI_PULL_CELL || !prop->nrefs || prop->refs[0].at) {
		report(&t->report, UNKNOWN, arena_printf(t->arena, "value of %s: not a gpio",
							 prop->name), path);
		return NULL;
	}
	return sunxi_spec(t, prop, prop->name, flags, rule_has_arg(rule, "pull"));
}

static bool node_used(const struct translator *t, const struct node *node)
{
	for (size_t i = 0; i < node->nlabels; i++)
		for (size_t u = 0; u < t->used.count; u++)
			if (is(node->labels[i], t->used.items[u]))
				return true;
	return false;
}

struct state {
	const char *name;
	struct prop *value;
};

static void insert_state(struct state *kept, size_t *count, const char *name, struct prop *value)
{
	size_t at = is(name, DEFAULT_STATE) ? 0 : *count;

	if (*count >= MAX_STATES)
		return;
	memmove(kept + at + 1, kept + at, (*count - at) * sizeof(*kept));
	kept[at] = (struct state){ name, value };
	(*count)++;
}

/* pinctrl-names read with its pinctrl-N: the default state kept, each other by its rule. */
static void pin_states(struct translator *t, const struct prop *prop, struct node *out,
		       const char *path)
{
	struct state kept[MAX_STATES];
	size_t count = 0, names = string_count(prop), len = 0;
	struct node *node = t->current;

	if (!is(prop->name, "pinctrl-names"))
		return;
	for (size_t index = 0; index < names; index++) {
		const char *name = string_at(prop, index);
		struct prop *state = node_prop(node, arena_printf(t->arena, "pinctrl-%zu", index));

		if (!state || !state->len)
			continue;
		if (is(name, DEFAULT_STATE)) {
			insert_state(kept, &count, name, state);
			continue;
		}
		const struct rule *rule = find_rule(t, &t->v->states, name, t->scopes, t->nscopes,
						    NULL);

		if (rule && is(rule->action, "used-as")) {
			if (node_used(t, node))
				insert_state(kept, &count, rule_arg(rule, 0), state);
		} else if (rule && (is(rule->action, SAME) || is(rule->action, "as"))) {
			insert_state(kept, &count, is(rule->action, "as") ? rule_arg(rule, 0) : name,
				     state);
		} else {
			report(&t->report,
			       rule && is(rule->action, DROPPED) ? DROPPED : UNRESOLVED,
			       arena_printf(t->arena, "pin state %s", name), path);
		}
	}
	if (!count || !is(kept[0].name, DEFAULT_STATE))
		return;
	for (size_t i = 0; i < count; i++)
		len += strlen(kept[i].name) + 1;
	struct prop *names_prop = prop_new(t->arena, "pinctrl-names", NULL, len);

	for (size_t i = 0, at = 0; names_prop && i < count; i++) {
		memcpy(names_prop->data + at, kept[i].name, strlen(kept[i].name) + 1);
		at += strlen(kept[i].name) + 1;
	}
	if (names_prop)
		names_prop->side = OUTPUT;
	prop_append(out, names_prop);
	for (size_t i = 0; i < count; i++)
		prop_append(out, renamed_copy(t, kept[i].value,
					      arena_printf(t->arena, "pinctrl-%zu", i)));
}

static bool regulator_named(const struct translator *t, const struct prop *prop)
{
	if (!is_strings(prop))
		return false;
	for (size_t i = 0; i < t->regulator_names.count; i++)
		if (is(t->regulator_names.items[i], string_at(prop, 0)) && string_count(prop) == 1)
			return true;
	return false;
}

static void numbered(struct translator *t, struct node *out, const struct prop *prop,
		     const struct rule *rule, const char *path)
{
	if (prop->len != 4 || is_strings(prop)) {
		report(&t->report, UNKNOWN,
		       arena_printf(t->arena, "value of %s: not one number", prop->name), path);
		return;
	}
	uint32_t number = cell(prop, 0);

	if (is(rule->action, "flag")) {
		for (int i = 0; i < rule->nargs; i++) {
			const char *arg = rule_arg(rule, i), *colon = strchr(arg, ':');
			char *key = arena_strdup(t->arena, arg);
			long long value;

			if (!colon || !key)
				continue;
			key[colon - arg] = '\0';
			if (!parse_int(key, &value) || value != number)
				continue;
			if (!is(colon + 1, "-"))
				prop_append(out, prop_new(t->arena, colon + 1, NULL, 0));
			return;
		}
		report(&t->report, UNRESOLVED, arena_printf(t->arena, "property %s", prop->name),
		       path);
		return;
	}
	if (is(rule->action, "scale")) {
		long long step, offset, unset;

		parse_int(rule_arg(rule, 1), &step);
		parse_int(rule_arg(rule, 2), &offset);
		for (int i = 3; i < rule->nargs; i++) {
			char *arg = arena_strdup(t->arena, rule_arg(rule, i));
			size_t len = arg ? strlen(arg) : 0;

			if (len < 2 || strcmp(arg + len - 2, ":-"))
				continue;
			arg[strcspn(arg, ":")] = '\0';
			if (parse_int(arg, &unset) && unset == number)
				return;
		}
		uint32_t scaled = (uint32_t)(number * step + offset);

		prop_append(out, cells_prop(t, rule_arg(rule, 0), &scaled, 1));
		return;
	}
	if (is(rule->action, "bits")) {
		uint32_t mapped = 0;
		bool moved[CELL_BITS] = { false };

		for (int i = 0; i < rule->nargs; i++) {
			const char *arg = rule_arg(rule, i), *colon = strchr(arg, ':');
			long long from, to;
			char *key = arena_strdup(t->arena, arg);

			if (!colon || !key)
				continue;
			key[colon - arg] = '\0';
			if (!parse_int(key, &from) || !parse_int(colon + 1, &to) || from < 0 ||
			    from >= CELL_BITS)
				continue;
			moved[from] = true;
			if (number >> from & 1)
				mapped |= 1u << to;
		}
		for (int bit = 0; bit < CELL_BITS && number >> bit; bit++)
			if (number >> bit & 1 && !moved[bit])
				report(&t->report, UNRESOLVED,
				       arena_printf(t->arena, "property %s: vendor bit %d",
						    prop->name, bit),
				       path);
		prop_append(out, cells_prop(t, prop->name, &mapped, 1));
		return;
	}
	report(&t->report, UNKNOWN, arena_printf(t->arena, "action %s", rule->action), path);
}

static void converted(struct translator *t, struct node *out, const struct prop *prop,
		      const struct rule *rule, const struct captures *captures, const char *path)
{
	const char *action = rule->action;

	if (is(action, DROPPED) || is(action, WITHHOLD) ||
	    (is(action, "none-if-empty") && !prop->len)) {
		if (is(action, DROPPED))
			report(&t->report, DROPPED, arena_printf(t->arena, "property %s", prop->name),
			       path);
	} else if (is(action, "none-if-empty") && rule->nargs == 1 && rule_has_arg(rule, SAME)) {
		prop_append(out, prop_copy(t->arena, prop));
	} else if (is(action, "none-if-empty") || is(action, UNRESOLVED)) {
		report(&t->report, UNRESOLVED, arena_printf(t->arena, "property %s", rule->pattern),
		       path);
	} else if (is(action, SAME) || is(action, "same-with")) {
		prop_append(out, prop_copy(t->arena, prop));
	} else if (is(action, "pinctrl")) {
		pin_states(t, prop, out, path);
	} else if (is(action, "gpio")) {
		prop_append(out, sunxi_gpio(t, prop, rule, path));
	} else if (is(action, "opp-v2")) {
		record_built(t, &t->opp_tables, rule, t->current, prop, path);
		struct prop *table = prop_new(t->arena, "operating-points-v2", NULL, 4);

		if (table) {
			table->side = OUTPUT;
			table->refs = arena_alloc(t->arena, sizeof(*table->refs));
			if (table->refs) {
				table->refs[0].label = rule_arg(rule, 0);
				table->nrefs = 1;
			}
		}
		prop_append(out, table);
	} else if (is(action, "bank-1v8")) {
		record_built(t, &t->low_banks, rule, t->current, prop, path);
	} else if (is(action, "supply-name")) {
		if (regulator_named(t, prop))
			report(&t->report, UNRESOLVED,
			       arena_printf(t->arena, "property %s", rule->pattern), path);
	} else if (is(action, "implies")) {
		prop_append(out, rule_value(t, rule, rule_arg(rule, 0)));
	} else if (is(action, "opp-range")) {
		record_built(t, &t->opp_rails, rule, t->current, prop, path);
		prop_append(out, prop_copy(t->arena, prop));
	} else if (is(action, "as")) {
		const char *name = fill(t->arena, rule_arg(rule, 0), captures);

		prop_append(out, revalued(t, renamed_copy(t, prop, name), name));
	} else {
		numbered(t, out, prop, rule, path);
	}
}

void translate_props(struct translator *t, struct node *fnode, struct node *out,
		     const char *path, const char **scopes, size_t nscopes,
		     const struct node *mnode, const struct cells *cells)
{
	const char **vendor;

	if (!mnode && compatibles(t->arena, fnode, &vendor)) {
		const struct compatible_map *map = compatible_rule(t->v, vendor[0]);
		struct prop *compatible = prop_new(t->arena, "compatible", map->mainline,
						   map->mainline ? map->mainlinelen : 0);

		if (compatible)
			compatible->side = OUTPUT;
		prop_append(out, compatible);
	}
	t->current = fnode;
	t->scopes = scopes;
	t->nscopes = nscopes;
	for (struct prop *prop = fnode->props; prop; prop = prop->next) {
		struct captures captures;
		const struct rule *rule;

		if (is(prop->name, "compatible"))
			continue;
		rule = find_rule(t, &t->v->props, prop->name, scopes, nscopes, &captures);
		if (!rule) {
			report(&t->report, UNKNOWN, arena_printf(t->arena, "property %s", prop->name),
			       path);
			continue;
		}
		if (is(rule->action, "shadowed-by") || (is(rule->action, MAINLINE_ACTION) && mnode))
			continue;
		bool same = is(rule->action, SAME) || is(rule->action, MAINLINE_ACTION);

		if (is(prop->name, "reg") && cells && prop->len && same) {
			prop_append(out, recelled(t, prop, cells, path));
			continue;
		}
		if (is(prop->name, "ranges") && cells && prop->len &&
		    (cells->vendor_address != cells->address || cells->vendor_size != cells->size)) {
			report(&t->report, UNKNOWN, "value of ranges: across cell counts", path);
			continue;
		}
		if (is(rule->action, "alias")) {
			struct alias *alias = arena_alloc(t->arena, sizeof(*alias));

			if (alias) {
				*alias = (struct alias){ out, prop, path };
				vec_push(t->arena, &t->aliases, alias);
			}
			continue;
		}
		if (is(rule->action, MAINLINE_ACTION)) {
			prop_append(out, prop_copy(t->arena, prop));
			continue;
		}
		converted(t, out, prop, rule, &captures, path);
	}
}

/* Each /aliases entry as the label or path of the node its vendor path became. */
void run_aliases(struct translator *t)
{
	for (size_t i = 0; i < t->aliases.count; i++) {
		struct alias *alias = t->aliases.items[i];

		if (!is_strings(alias->prop))
			continue;
		const char *target = map_get_text(&t->path_keys, &t->path_values,
						  string_at(alias->prop, 0));
		struct node *mnode = target ? node_by_path(t->mainline.root, target) : NULL;

		if (!target)
			continue;
		struct prop *prop;

		if (mnode && mnode->nlabels) {
			prop = prop_new(t->arena, alias->prop->name, NULL, 0);
			if (prop)
				prop->path_label = mnode->labels[0];
		} else {
			prop = prop_new(t->arena, alias->prop->name, target, strlen(target) + 1);
		}
		if (prop)
			prop->side = OUTPUT;
		prop_append(alias->out, prop);
	}
}

bool shell_only(const struct node *out)
{
	for (const struct prop *p = out->props; p; p = p->next) {
		if (!is(p->name, "device_type") && !is(p->name, "status"))
			return false;
		if (is(p->name, "device_type") && is_strings(p) &&
		    (is(string_at(p, 0), "memory") || is(string_at(p, 0), "cpu")))
			return false;
	}
	return true;
}

void add_completion(struct translator *t, struct node *out, struct node *mnode, bool stated)
{
	struct completion *c = arena_alloc(t->arena, sizeof(*c));

	if (c) {
		*c = (struct completion){ out, mnode, stated };
		vec_push(t->arena, &t->completions, c);
	}
}

void record_built(struct translator *t, struct vec *into, const struct rule *rule,
		  struct node *fnode, const struct prop *prop, const char *path)
{
	struct built *b = arena_alloc(t->arena, sizeof(*b));

	if (b) {
		*b = (struct built){ rule, fnode, prop, path };
		vec_push(t->arena, into, b);
	}
}
