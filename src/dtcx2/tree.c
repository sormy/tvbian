// SPDX-License-Identifier: GPL-2.0-or-later
/* The tree in memory: read from a blob, edited, written back with phandles and __symbols__. */

#include <libfdt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "internal.h"

#define BLOCK_SIZE (64 * 1024)
#define PHANDLE_SIZE 4
#define FIRST_PHANDLE 1
#define SYMBOLS "__symbols__"

struct block {
	struct block *next;
	size_t used, size;
	max_align_t data[];
};

void *arena_alloc(struct arena *arena, size_t size)
{
	struct block *block = arena->blocks;

	size = (size + sizeof(max_align_t) - 1) & ~(sizeof(max_align_t) - 1);
	if (!block || block->used + size > block->size) {
		size_t room = size > BLOCK_SIZE ? size : BLOCK_SIZE;

		block = malloc(sizeof(*block) + room);
		if (!block) {
			arena->failed = true;
			return NULL;
		}
		block->next = arena->blocks;
		block->used = 0;
		block->size = room;
		arena->blocks = block;
	}
	void *out = (char *)block->data + block->used;

	block->used += size;
	memset(out, 0, size);
	return out;
}

char *arena_strdup(struct arena *arena, const char *text)
{
	size_t len = strlen(text) + 1;
	char *out = arena_alloc(arena, len);

	if (out)
		memcpy(out, text, len);
	return out;
}

char *arena_printf(struct arena *arena, const char *format, ...)
{
	va_list args;

	va_start(args, format);
	int len = vsnprintf(NULL, 0, format, args);

	va_end(args);
	char *out = arena_alloc(arena, len + 1);

	if (!out)
		return NULL;
	va_start(args, format);
	vsnprintf(out, len + 1, format, args);
	va_end(args);
	return out;
}

void arena_free(struct arena *arena)
{
	while (arena->blocks) {
		struct block *next = arena->blocks->next;

		free(arena->blocks);
		arena->blocks = next;
	}
}

struct node *node_new(struct arena *arena, const char *name, enum side side)
{
	struct node *node = arena_alloc(arena, sizeof(*node));

	if (node) {
		node->name = name;
		node->side = side;
		node->offset = -1;
	}
	return node;
}

struct prop *prop_new(struct arena *arena, const char *name, const void *data, size_t len)
{
	struct prop *prop = arena_alloc(arena, sizeof(*prop));

	if (!prop)
		return NULL;
	prop->name = name;
	prop->len = len;
	prop->data = arena_alloc(arena, len ? len : 1);
	if (data && len && prop->data)
		memcpy(prop->data, data, len);
	return prop;
}

struct prop *prop_copy(struct arena *arena, const struct prop *prop)
{
	struct prop *out = prop_new(arena, prop->name, prop->data, prop->len);

	if (!out)
		return NULL;
	out->path_label = prop->path_label;
	out->path_of = prop->path_of;
	out->side = prop->side;
	if (prop->nrefs) {
		out->refs = arena_alloc(arena, prop->nrefs * sizeof(*out->refs));
		if (out->refs)
			memcpy(out->refs, prop->refs, prop->nrefs * sizeof(*out->refs));
		out->nrefs = prop->nrefs;
	}
	return out;
}

/* A node's own copy, its properties and labels, without its children. */
struct node *node_copy(struct arena *arena, const struct node *node, enum side side)
{
	struct node *out = node_new(arena, node->name, side);

	if (!out)
		return NULL;
	for (const struct prop *p = node->props; p; p = p->next)
		prop_append(out, prop_copy(arena, p));
	for (size_t i = 0; i < node->nlabels; i++)
		label_add(arena, out, node->labels[i]);
	out->omit_if_no_ref = node->omit_if_no_ref;
	return out;
}

struct prop *node_prop(const struct node *node, const char *name)
{
	for (struct prop *p = node->props; p; p = p->next)
		if (!strcmp(p->name, name))
			return p;
	return NULL;
}

void prop_append(struct node *node, struct prop *prop)
{
	struct prop **at = &node->props;

	if (!prop)
		return;
	while (*at)
		at = &(*at)->next;
	prop->next = NULL;
	*at = prop;
}

void prop_remove(struct node *node, struct prop *prop)
{
	for (struct prop **at = &node->props; *at; at = &(*at)->next)
		if (*at == prop) {
			*at = prop->next;
			return;
		}
}

void child_append(struct node *parent, struct node *child)
{
	struct node **at = &parent->children;

	if (!child)
		return;
	while (*at)
		at = &(*at)->next;
	child->next = NULL;
	child->parent = parent;
	*at = child;
}

void child_remove(struct node *parent, struct node *child)
{
	for (struct node **at = &parent->children; *at; at = &(*at)->next)
		if (*at == child) {
			*at = child->next;
			child->next = NULL;
			return;
		}
}

void label_add(struct arena *arena, struct node *node, const char *label)
{
	const char **labels = arena_alloc(arena, (node->nlabels + 1) * sizeof(*labels));

	if (!labels)
		return;
	if (node->nlabels)
		memcpy(labels, node->labels, node->nlabels * sizeof(*labels));
	labels[node->nlabels++] = label;
	node->labels = labels;
}

/* The label dtcx spells a reference to the node with: the least of its labels. */
const char *min_label(const struct node *node)
{
	const char *least = NULL;

	for (size_t i = 0; i < node->nlabels; i++)
		if (!least || strcmp(node->labels[i], least) < 0)
			least = node->labels[i];
	return least;
}

bool has_label(const struct node *node, const char *label)
{
	for (size_t i = 0; i < node->nlabels; i++)
		if (!strcmp(node->labels[i], label))
			return true;
	return false;
}

/* The node after this one in a walk of top's subtree, parents before children; NULL at its end. */
struct node *next_in_walk(struct node *node, struct node *top)
{
	if (node->children)
		return node->children;
	while (node && node != top) {
		if (node->next)
			return node->next;
		node = node->parent;
	}
	return NULL;
}

struct node *node_by_phandle(struct node *root, uint32_t phandle)
{
	for (struct node *n = root; n; n = next_in_walk(n, root))
		if (n->phandle == phandle)
			return n;
	return NULL;
}

struct node *node_by_label(struct node *root, const char *label)
{
	for (struct node *n = root; n; n = next_in_walk(n, root))
		if (has_label(n, label))
			return n;
	return NULL;
}

struct node *node_by_path(struct node *root, const char *path)
{
	struct node *node = root;

	while (node && *path) {
		while (*path == '/')
			path++;
		if (!*path)
			break;
		size_t len = strcspn(path, "/");
		struct node *child = node->children;

		while (child && (strlen(child->name) != len || strncmp(child->name, path, len)))
			child = child->next;
		node = child;
		path += len;
	}
	return node;
}

char *node_path(struct arena *arena, const struct node *node)
{
	size_t len = 0;

	for (const struct node *n = node; n->parent; n = n->parent)
		len += strlen(n->name) + 1;
	char *out = arena_alloc(arena, len + 2);

	if (!out)
		return NULL;
	if (!len) {
		out[0] = '/';
		return out;
	}
	size_t end = len;

	for (const struct node *n = node; n->parent; n = n->parent) {
		size_t name = strlen(n->name);

		end -= name;
		memcpy(out + end, n->name, name);
		out[--end] = '/';
	}
	return out;
}

static bool hex_digit(char c)
{
	return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
}

/* Past the leading zeros from start, as 0*(?=[0-9a-fA-F]) takes them; NULL where none can go. */
static const char *stripped_zeros(const char *start, const char *end)
{
	const char *p = start;

	while (p < end && *p == '0')
		p++;
	while (p > start && !(p < end && hex_digit(*p)))
		p--;
	return p < end && hex_digit(*p) ? p : NULL;
}

unsigned long long strtoull_hex(const char *text)
{
	unsigned long long value = 0;

	for (; hex_digit(*text); text++)
		value = value << 4 | (unsigned long long)(*text <= '9' ? *text - '0' :
							  (*text | 0x20) - 'a' + 10);
	return value;
}

/* A unit address as mainline writes it: hex, lower case, no prefix, no leading zeros. */
const char *unit_of(struct arena *arena, const char *name)
{
	const char *at = strchr(name, '@');

	if (!at)
		return "";
	char *out = arena_alloc(arena, strlen(at) + 1);
	char *o = out;

	if (!out)
		return "";
	for (const char *part = at + 1;;) {
		const char *end = part + strcspn(part, ",");
		bool prefixed = part[0] == '0' && part[1] == 'x';
		const char *p = stripped_zeros(prefixed ? part + 2 : part, end);

		if (prefixed && !p)
			p = stripped_zeros(part, end);
		if (!p)
			p = part;
		for (; p < end; p++)
			*o++ = (*p >= 'A' && *p <= 'F') ? *p - 'A' + 'a' : *p;
		if (!*end)
			break;
		*o++ = ',';
		part = end + 1;
	}
	return out;
}

const char *base_name(struct arena *arena, const char *name)
{
	size_t len = strcspn(name, "@");
	char *out = arena_alloc(arena, len + 1);

	if (out)
		memcpy(out, name, len);
	return out ? out : "";
}

static bool printable(uint8_t c)
{
	return (c >= 0x20 && c < 0x7f) || c == '\0' || (c >= '\a' && c <= '\r');
}

/* Whether dtc prints the value as strings, its guess for a blob's property. */
bool is_strings(const struct prop *prop)
{
	size_t nul = 0;

	if (!prop->len || prop->data[prop->len - 1] != '\0')
		return false;
	for (size_t i = 0; i < prop->len; i++) {
		if (!printable(prop->data[i]))
			return false;
		nul += prop->data[i] == '\0';
	}
	return nul <= prop->len - nul;
}

size_t cell_count(const struct prop *prop)
{
	return prop->len / 4;
}

uint32_t cell(const struct prop *prop, size_t index)
{
	return fdt32_to_cpu(((const fdt32_t *)prop->data)[index]);
}

bool contains_text(const struct prop *prop, const char *text)
{
	size_t len = strlen(text);

	for (size_t i = 0; i + len <= prop->len; i++)
		if (!memcmp(prop->data + i, text, len))
			return true;
	return false;
}

size_t string_count(const struct prop *prop)
{
	size_t count = 0;

	if (!is_strings(prop))
		return 0;
	for (size_t i = 0; i < prop->len; i++)
		count += prop->data[i] == '\0';
	return count;
}

const char *string_at(const struct prop *prop, size_t index)
{
	const char *s = (const char *)prop->data;

	while (index--)
		s += strlen(s) + 1;
	return s;
}

/* A node's compatibles, the Amlogic BSP's "amlogic, name" read without its space. */
size_t compatibles(struct arena *arena, const struct node *node, const char ***out)
{
	const struct prop *prop = node_prop(node, "compatible");
	size_t count = prop ? string_count(prop) : 0;

	*out = arena_alloc(arena, (count + 1) * sizeof(**out));
	if (!*out)
		return 0;
	for (size_t i = 0; i < count; i++) {
		const char *s = string_at(prop, i);
		char *c = arena_strdup(arena, s);
		char *o = c;

		for (const char *p = s; c && *p; p++) {
			*o++ = *p;
			if (*p == ',')
				while (p[1] == ' ' || p[1] == '\t')
					p++;
		}
		if (c)
			*o = '\0';
		(*out)[i] = c;
	}
	return count;
}

bool okay(const struct node *node)
{
	const struct prop *status = node_prop(node, "status");

	return !status || contains_text(status, "okay");
}

static struct node *read_node(struct arena *arena, const void *fdt, int offset,
			      const char *name, enum side side)
{
	struct node *node = node_new(arena, arena_strdup(arena, name), side);
	int at, child;

	if (!node)
		return NULL;
	node->offset = offset;
	fdt_for_each_property_offset(at, fdt, offset) {
		const char *pname;
		int len;
		const void *data = fdt_getprop_by_offset(fdt, at, &pname, &len);

		if (side == MAINLINE && !strcmp(pname, "phandle")) {
			node->phandle = fdt32_ld(data);
			continue;
		}
		if (!strcmp(pname, "phandle") || !strcmp(pname, "linux,phandle"))
			node->phandle = fdt32_ld(data);
		struct prop *prop = prop_new(arena, arena_strdup(arena, pname), data, len);

		if (prop)
			prop->side = side;
		prop_append(node, prop);
	}
	fdt_for_each_subnode(child, fdt, offset) {
		const char *cname = fdt_get_name(fdt, child, NULL);

		if (!node->parent && offset == 0 && cname[0] == '_' && cname[1] == '_')
			continue; /* __symbols__ and the fixups: read as labels and references */
		child_append(node, read_node(arena, fdt, child, cname, side));
	}
	return node;
}

static struct node *node_at_offset(struct node *root, int offset)
{
	for (struct node *n = root; n; n = next_in_walk(n, root))
		if (n->offset == offset)
			return n;
	return NULL;
}

int tree_read(struct arena *arena, const void *fdt, enum side side, struct tree *tree)
{
	int symbols, at;

	if (fdt_check_header(fdt))
		return DTCX2_BAD_TREE;
	tree->root = read_node(arena, fdt, 0, "/", side);
	if (!tree->root)
		return DTCX2_NO_MEMORY;
	symbols = fdt_path_offset(fdt, "/" SYMBOLS);
	if (symbols < 0)
		return arena->failed ? DTCX2_NO_MEMORY : DTCX2_OK;
	fdt_for_each_property_offset(at, fdt, symbols) {
		const char *label;
		const char *path = fdt_getprop_by_offset(fdt, at, &label, NULL);
		int offset = fdt_path_offset(fdt, path);
		struct node *node = offset >= 0 ? node_at_offset(tree->root, offset) : NULL;

		if (node)
			label_add(arena, node, arena_strdup(arena, label));
	}
	return arena->failed ? DTCX2_NO_MEMORY : DTCX2_OK;
}

static uint32_t assign_phandles(struct node *root)
{
	uint32_t next = FIRST_PHANDLE;

	for (struct node *n = root; n; n = next_in_walk(n, root))
		n->phandle = 0;
	for (struct node *n = root; n; n = next_in_walk(n, root))
		for (struct prop *p = n->props; p; p = p->next)
			for (size_t i = 0; i < p->nrefs; i++)
				if (!p->refs[i].target->phandle)
					p->refs[i].target->phandle = next++;
	return next;
}

static int write_node(struct arena *arena, void *out, struct node *node)
{
	int err = fdt_begin_node(out, node->parent ? node->name : "");

	for (struct prop *p = node->props; p && !err; p = p->next) {
		if (p->path_of) {
			err = fdt_property_string(out, p->name, node_path(arena, p->path_of));
			continue;
		}
		for (size_t i = 0; i < p->nrefs; i++) {
			fdt32_t handle = cpu_to_fdt32(p->refs[i].target->phandle);

			memcpy(p->data + p->refs[i].at, &handle, PHANDLE_SIZE);
		}
		err = fdt_property(out, p->name, p->data, p->len);
	}
	if (!err && node->phandle)
		err = fdt_property_u32(out, "phandle", node->phandle);
	for (struct node *c = node->children; c && !err; c = c->next)
		err = write_node(arena, out, c);
	if (!err && !node->parent && node->children) {
		err = fdt_begin_node(out, SYMBOLS);
		for (struct node *n = node; n && !err; n = next_in_walk(n, node))
			for (size_t i = 0; i < n->nlabels && !err; i++)
				err = fdt_property_string(out, n->labels[i], node_path(arena, n));
		if (!err)
			err = fdt_end_node(out);
	}
	return err ? err : fdt_end_node(out);
}

/* The tree as a blob: each referenced node numbered, each label in __symbols__. */
int tree_write(struct arena *arena, struct node *root, void *out, size_t size)
{
	int err;

	assign_phandles(root);
	err = fdt_create(out, size);
	if (!err)
		err = fdt_finish_reservemap(out);
	if (!err)
		err = write_node(arena, out, root);
	if (!err)
		err = fdt_finish(out);
	if (err == -FDT_ERR_NOSPACE)
		return DTCX2_NO_ROOM;
	return err ? DTCX2_BAD_TREE : DTCX2_OK;
}
