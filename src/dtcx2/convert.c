// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * Mainline nodes the vendor describes in its own nodes and properties: one conversion each, named
 * by the conf's action, written into the translated tree once it is whole, as conversions.py
 * writes them. Lookups read the tree as the conversions found it, as conversions.py's do.
 */

#include <string.h>

#include "translate.h"

#define SYSCONFIG_ON 1000000 /* sys_config's power_sply: 1000000 + mV, the leading 1 the rail's on */
#define VBUS_MICROVOLT 5000000
#define SDIO_MICROVOLT 3300000
#define LOW_BANK_MILLIVOLT 1800
#define MIXED_BANKS '?' /* pin groups spanning banks */
#define MAX_BANKS ('z' - 'a' + 1)
#define MICRO_PER_MILLI 1000
#define HZ_PER_KHZ 1000
#define I2C_GPIO_DELAY_US 5 /* half a 100 kHz clock, the TM1650 family's */
/* hdmi-connector's optional arguments: the DDC pin state, its bank, the SDA and SCL lines */
#define DDC_STATE_ARG 2
#define DDC_BANK_ARG 3
#define DDC_SDA_ARG 4
#define DDC_SCL_ARG 5
#define MMC_VDD_33_34 0x200000 /* the OCR bit for a card at 3.3 V */
#define NSEC_PER_SEC 1000000000ULL
#define GPIO_FLAGS_CELL 2 /* <&controller pin flags> */
#define IRQ_TYPE_EDGE_BOTH 3
#define RK_FUNC_GPIO 0
#define KEY_VENDOR 0x168
#define KEY_POWER 116
#define PWM_BLOCK_MASK 0xffu /* a Rockchip PWM block's four channels, 0x10 each */
#define PWM_CHANNEL_SIZE 0x10
#define PWM_POWER_KEYS 10 /* the block's power-key match slots */
#define NEC_BYTE 0xffu
#define SAI_SLOT_BITS 32 /* the vendor SAI's slot width, its reset value */
#define STEREO_SLOTS 2
#define CELL_SIZE 4
#define BITS 32
#define MAX_CLOCKS 8
#define MAX_STATES 8
#define MAX_ENTRIES 16

/* what aml_slot reads, and what only the vendor's driver does */
static const char *const SLOT_KNOWN[] = { "ocr_avail", "f_max",	       "caps",
					  "phandle",   "linux,phandle", "pinname",
					  "f_min",     "max_req_size",  "card_type" };
/* what aml_pwrseq reads, and what only the vendor's Wi-Fi driver does */
static const char *const WIFI_KNOWN[] = { "compatible",	 "status",	   "power_on_pin",
					  "pinctrl-names", "pinctrl-0",	   "dev_name",
					  "dhd_static_buf", "interrupt_pin", "interrupts",
					  "irq_trigger_type", "phandle",	   "linux,phandle" };
/* what aml_32k reads of a channel */
static const char *const PWM_TURN[] = { "pwms", "times", "duty-cycle", "phandle", "linux,phandle" };
static const char *const USB_PORT_TYPE[] = { "peripheral", "host", "otg" };

struct card {
	struct node *host, *fnode;
	const char *path;
};

struct conversions {
	struct translator *t;
	struct node *root;
	struct vec nodes; /* the tree as the conversions began, root first */
	struct vec label_keys, label_nodes; /* their labels, and those the conversions named */
	struct vec cards; /* SDIO hosts whose card's supply finish decides */
	struct vec supplied_rails, supplied_consumers; /* supplies a conversion fixed, by label */
	struct vec initial; /* labels of rails with a vendor initial voltage */
	const char *sleep_clock; /* a 32 kHz clock built for the Wi-Fi power sequence */
	/* the Bluetooth node finish writes: the rfkill's label, reset pin and path; its UART */
	bool bluetooth;
	const char *bluetooth_label;
	uint32_t bluetooth_pin[2];
	const char *bluetooth_path;
	const char *bluetooth_uart;
	const struct prop *bluetooth_wake;
};

static bool is(const char *a, const char *b)
{
	return !strcmp(a, b);
}

static bool listed(const char *const *list, size_t count, const char *name)
{
	for (size_t i = 0; i < count; i++)
		if (is(list[i], name))
			return true;
	return false;
}

#define LISTED(list, name) listed(list, sizeof(list) / sizeof(list[0]), name)

static void note(struct conversions *c, const char *kind, const char *what, const char *where)
{
	report(&c->t->report, kind, what, where);
}

static struct node *labelled(const struct conversions *c, const char *label)
{
	return label ? map_get_text(&c->label_keys, &c->label_nodes, label) : NULL;
}

static void remember(struct conversions *c, const char *label, struct node *node)
{
	vec_push(c->t->arena, &c->label_keys, (void *)label);
	vec_push(c->t->arena, &c->label_nodes, node);
}

/* A property dtcx prints as cells, <...>. */
static bool has_cells(const struct prop *prop)
{
	return prop && prop->len && !is_strings(prop);
}

static bool one_cell(const struct prop *prop)
{
	return has_cells(prop) && prop->len == CELL_SIZE;
}

static bool numbered_state(const char *name)
{
	const char *at = name + strlen("pinctrl-");

	if (strncmp(name, "pinctrl-", strlen("pinctrl-")) || !*at)
		return false;
	for (; *at; at++)
		if (*at < '0' || *at > '9')
			return false;
	return true;
}

/* property builders */

static struct prop *output(struct prop *prop)
{
	if (prop)
		prop->side = OUTPUT;
	return prop;
}

static struct prop *string_prop(struct conversions *c, const char *name, const char *value)
{
	return output(prop_new(c->t->arena, name, value, strlen(value) + 1));
}

static struct prop *strings_prop(struct conversions *c, const char *name, const char *const *list,
				 size_t count)
{
	size_t len = 0;

	for (size_t i = 0; i < count; i++)
		len += strlen(list[i]) + 1;
	struct prop *prop = output(prop_new(c->t->arena, name, NULL, len));

	for (size_t i = 0, at = 0; prop && i < count; at += strlen(list[i++]) + 1)
		memcpy(prop->data + at, list[i], strlen(list[i]) + 1);
	return prop;
}

static struct prop *flag(struct conversions *c, const char *name)
{
	return output(prop_new(c->t->arena, name, NULL, 0));
}

static struct prop *number(struct conversions *c, const char *name, uint32_t value)
{
	return cells_prop(c->t, name, &value, 1);
}

/* <&label cells...> */
static struct prop *referring(struct conversions *c, const char *name, const char *label,
			      const uint32_t *cells, size_t count)
{
	uint32_t all[MAX_ENTRIES] = { 0 };

	if (count >= MAX_ENTRIES)
		return NULL;
	if (count)
		memcpy(all + 1, cells, count * sizeof(*cells));
	struct prop *prop = cells_prop(c->t, name, all, count + 1);

	if (prop) {
		prop->refs = arena_alloc(c->t->arena, sizeof(*prop->refs));
		if (prop->refs) {
			prop->refs[0] = (struct ref){ .at = 0, .label = label };
			prop->nrefs = 1;
		}
	}
	return prop;
}

static struct prop *renamed(struct conversions *c, const struct prop *prop, const char *name)
{
	struct prop *out = prop ? prop_copy(c->t->arena, prop) : NULL;

	if (out)
		out->name = name;
	return output(out);
}

/* A vendor value as dtcx wrote it, its labels the vendor's own: what conversions.py copies without
 * relabelling. */
static struct prop *as_written(struct conversions *c, const struct prop *prop, const char *name)
{
	struct prop *out = renamed(c, prop, name);

	for (size_t i = 0; out && i < out->nrefs; i++)
		if (out->refs[i].target && out->refs[i].target->side == VENDOR) {
			out->refs[i].label = min_label(out->refs[i].target);
			out->refs[i].target = NULL;
		}
	return out;
}

/* The values one after another, as conversions.py joins them with ", ". */
static struct prop *joined(struct conversions *c, const char *name, struct prop *const *props,
			   size_t count)
{
	size_t len = 0, nrefs = 0;

	for (size_t i = 0; i < count; i++) {
		if (!props[i])
			return NULL;
		len += props[i]->len;
		nrefs += props[i]->nrefs;
	}
	struct prop *out = output(prop_new(c->t->arena, name, NULL, len));

	if (!out)
		return NULL;
	out->refs = arena_alloc(c->t->arena, (nrefs + 1) * sizeof(*out->refs));
	for (size_t i = 0, at = 0; out->refs && i < count; at += props[i++]->len) {
		memcpy(out->data + at, props[i]->data, props[i]->len);
		for (size_t r = 0; r < props[i]->nrefs; r++) {
			out->refs[out->nrefs] = props[i]->refs[r];
			out->refs[out->nrefs++].at += at;
		}
	}
	return out;
}

static void set_cell(struct prop *prop, size_t index, uint32_t value)
{
	fdt32_t raw = cpu_to_fdt32(value);

	memcpy(prop->data + index * CELL_SIZE, &raw, CELL_SIZE);
}

/* Each <&bank pin flags> of the other polarity. */
static struct prop *inverted(struct conversions *c, const struct prop *prop)
{
	struct prop *out = renamed(c, prop, prop->name);

	for (size_t i = 0; out && i < out->nrefs; i++) {
		size_t flags = out->refs[i].at / CELL_SIZE + GPIO_FLAGS_CELL;

		if (flags < cell_count(out))
			set_cell(out, flags, cell(out, flags) ^ GPIO_ACTIVE_LOW);
	}
	return out;
}

static struct prop *open_drain(struct conversions *c, const struct prop *prop, const char *name)
{
	struct prop *out = renamed(c, prop, name);

	if (out && cell_count(out) > GPIO_FLAGS_CELL)
		set_cell(out, GPIO_FLAGS_CELL, cell(out, GPIO_FLAGS_CELL) | GPIO_OPEN_DRAIN);
	return out;
}

/* node edits */

static void put(struct node *node, struct prop *prop)
{
	if (!prop)
		return;
	for (struct prop *p = node->props, *next; p; p = next) {
		next = p->next;
		if (is(p->name, prop->name))
			prop_remove(node, p);
	}
	prop_append(node, prop);
}

static void enabled(struct conversions *c, struct node *node)
{
	put(node, string_prop(c, "status", "okay"));
}

static void drop_prefixed(struct node *node, const char *prefix)
{
	for (struct prop *p = node->props, *next; p; p = next) {
		next = p->next;
		if (!strncmp(p->name, prefix, strlen(prefix)))
			prop_remove(node, p);
	}
}

static void fixed(struct conversions *c, struct node *node, uint32_t microvolt)
{
	prop_append(node, number(c, "regulator-min-microvolt", microvolt));
	prop_append(node, number(c, "regulator-max-microvolt", microvolt));
}

static void insert_at(struct node *node, size_t index, struct prop *prop)
{
	struct prop **at = &node->props;

	if (!prop)
		return;
	for (; *at && index; index--)
		at = &(*at)->next;
	prop->next = *at;
	*at = prop;
}

static struct node *new_node(struct conversions *c, const char *name, const char *label)
{
	struct node *node = node_new(c->t->arena, name, OUTPUT);

	if (node && label)
		label_add(c->t->arena, node, label);
	return node;
}

static struct node *child_named(const struct node *node, const char *name)
{
	for (struct node *child = node->children; child; child = child->next)
		if (is(child->name, name))
			return child;
	return NULL;
}

/* The node gets the property naming it; the node is the root's. */
static void add(struct conversions *c, struct node *node, const char *to, struct prop *prop)
{
	struct node *target = labelled(c, to);

	child_append(c->root, node);
	if (!target)
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "node %s: no %s to point at it", node->name, to), "/");
	else
		prop_append(target, prop);
}

/* The labelled regulators held at exactly microvolt, and the first of them. */
static size_t held(const struct conversions *c, uint32_t microvolt, struct node **first)
{
	size_t count = 0;

	for (size_t i = 0; i < c->nodes.count; i++) {
		struct node *n = c->nodes.items[i];
		bool any = false, all = true;

		for (const struct prop *p = n->props; n->nlabels && p; p = p->next)
			if (!strncmp(p->name, "regulator-m", strlen("regulator-m"))) {
				any = true;
				all = all && one_cell(p) && cell(p, 0) == microvolt;
			}
		if (n->nlabels && any && all && !count++)
			*first = n;
	}
	return count;
}

/* The vendor node's pin states, pinctrl-N in its order, joined as written. */
/* The vendor's pin states as one pinctrl-0, but the one pinctrl-names calls skip. */
static struct prop *vendor_states(struct conversions *c, const struct node *fnode,
				  const char *skip)
{
	const struct prop *names = node_prop(fnode, "pinctrl-names");
	struct prop *states[MAX_STATES];
	size_t count = 0;

	for (const struct prop *p = fnode->props; p && count < MAX_STATES; p = p->next) {
		if (!numbered_state(p->name))
			continue;
		size_t index = strtoul(p->name + strlen("pinctrl-"), NULL, 10);

		if (!(skip && names && index < string_count(names) && is(string_at(names, index), skip)))
			states[count++] = as_written(c, p, p->name);
	}
	return count ? joined(c, "pinctrl-0", states, count) : NULL;
}

/* A vendor node's clock references read through the clock vocabulary. */
static void clock_props(struct conversions *c, const struct node *fnode, const char *path,
			const char *name, struct node *into)
{
	const struct prop *found = node_prop(fnode, "clocks");
	struct prop *specs[MAX_CLOCKS];
	const char *names[MAX_CLOCKS];
	size_t count = 0;

	for (size_t i = 0; found && i < found->nrefs && count < MAX_CLOCKS; i++) {
		const struct ref *ref = &found->refs[i];
		const char *label = ref->target ? min_label(ref->target) : ref->label;
		size_t next = ref->at / CELL_SIZE + 1;
		bool has_cell = next < cell_count(found) &&
				!(i + 1 < found->nrefs && found->refs[i + 1].at == next * CELL_SIZE);
		const char *token =
			has_cell ? arena_printf(c->t->arena, "%s:%u", label, cell(found, next)) : label;
		struct captures captures;
		const struct rule *hit = label ? find_rule(c->t, &c->t->v->clocks, token, NULL, 0,
							   &captures)
					       : NULL;

		if (!hit && label)
			hit = find_rule(c->t, &c->t->v->clocks, label, NULL, 0, &captures);
		if (!hit)
			note(c, UNKNOWN, arena_printf(c->t->arena, "clock %s", token), path);
		else if (is(hit->action, "as")) {
			names[count] = name;
			specs[count++] = rule_value(c->t, hit, "clocks");
		}
	}
	if (!count)
		return;
	prop_append(into, joined(c, "clocks", specs, count));
	prop_append(into, strings_prop(c, "clock-names", names, count));
}

/* Allwinner: sys_config and the vendor's own drivers */

static void pwrseq(struct conversions *c, const struct built *b)
{
	const struct node *fnode = b->fnode;
	const struct prop *regon = node_prop(fnode, "wlan_regon");
	const struct prop *bus = node_prop(fnode, "wlan_busnum");

	if (!regon || !bus) {
		note(c, UNRESOLVED, "node wlan: no wlan_regon or wlan_busnum", b->path);
		return;
	}
	if (node_prop(fnode, "wlan_hostwake"))
		note(c, UNRESOLVED, "wlan_hostwake: the chip's out-of-band wake line", b->path);

	struct node *node = new_node(c, "pwrseq", "wifi_pwrseq");

	if (!node)
		return;
	prop_append(node, string_prop(c, "compatible", "mmc-pwrseq-simple"));
	clock_props(c, fnode, b->path, "ext_clock", node);
	prop_append(node, renamed(c, node_prop(fnode, "pinctrl-names"), "pinctrl-names"));
	prop_append(node, renamed(c, node_prop(fnode, "pinctrl-0"), "pinctrl-0"));
	const struct prop *clock = node_prop(node, "clocks");

	if (b->rule->nargs && clock) {
		prop_append(node, renamed(c, clock, "assigned-clocks"));
		prop_append(node, rule_value(c->t, b->rule, "assigned-clock-parents"));
	}
	/* chip_en, where it names a line, the vendor raises with wlan_regon */
	const struct prop *enable = node_prop(fnode, "chip_en");
	struct prop *resets[] = {
		sunxi_spec(c->t, regon, "reset-gpios", GPIO_ACTIVE_LOW, false),
		enable ? sunxi_spec(c->t, enable, "reset-gpios", GPIO_ACTIVE_LOW, false) : NULL,
	};

	prop_append(node, resets[1] ? joined(c, "reset-gpios", resets, 2) : resets[0]);

	const char *host_label = arena_printf(c->t->arena, "mmc%u", cell(bus, 0));
	struct node *host = labelled(c, host_label);

	add(c, node, host_label, referring(c, "mmc-pwrseq", "wifi_pwrseq", NULL, 0));
	if (!host)
		return;
	if (!node_prop(host, "non-removable"))
		prop_append(host, flag(c, "non-removable"));
	if (!child_named(host, "wifi@1")) {
		/* the card's function 1, which an ethernetN alias names for U-Boot's stable MAC */
		struct node *wifi = new_node(c, "wifi@1", "sdio_wifi");

		if (wifi)
			prop_append(wifi, number(c, "reg", 1));
		child_append(host, wifi);
	}
	if (!node_prop(host, "vmmc-supply")) {
		struct card *card = arena_alloc(c->t->arena, sizeof(*card));

		if (card) {
			*card = (struct card){ host, b->fnode, b->path };
			vec_push(c->t->arena, &c->cards, card);
		}
	}
}

static void card_supply(struct conversions *c, const struct card *card)
{
	const struct prop *named = node_prop(card->fnode, "wlan_power");
	struct node *rail = NULL;

	if (named && named->len) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "wlan_power \"%s\": the card's switched rail",
				  is_strings(named) ? (const char *)named->data : ""),
		     card->path);
		return;
	}
	size_t count = held(c, SDIO_MICROVOLT, &rail);

	if (count != 1) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "SDIO card supply: %zu rails at 3.3 V", count),
		     card->path);
		return;
	}
	prop_append(card->host, referring(c, "vmmc-supply", rail->labels[0], NULL, 0));
}

static void vbus(struct conversions *c, const struct built *b)
{
	const char *name = base_name(c->t->arena, b->fnode->name);
	char port[16] = "";
	size_t len = 0;

	for (; *name && len + 1 < sizeof(port); name++)
		if (*name >= '0' && *name <= '9')
			port[len++] = *name;
	port[len] = 0;

	struct node *phy = labelled(c, "usbphy");
	const struct prop *drive = node_prop(b->fnode, "usb_drv_vbus_gpio");

	if (phy && okay(b->fnode))
		enabled(c, phy);
	if (has_cells(drive)) {
		const char *regulator = arena_printf(c->t->arena, "usb%s-vbus", port);
		const char *label = arena_printf(c->t->arena, "reg_usb%s_vbus", port);
		struct node *node = new_node(c, regulator, label);

		if (!node)
			return;
		prop_append(node, string_prop(c, "compatible", "regulator-fixed"));
		prop_append(node, string_prop(c, "regulator-name", regulator));
		fixed(c, node, VBUS_MICROVOLT);
		prop_append(node, sunxi_spec(c->t, drive, "gpio", GPIO_ACTIVE_HIGH, false));
		prop_append(node, flag(c, "enable-active-high"));
		add(c, node, "usbphy",
		    referring(c, arena_printf(c->t->arena, "usb%s_vbus-supply", port), label, NULL,
			      0));
	}
	const struct prop *kind = node_prop(b->fnode, "usb_port_type");
	struct node *otg = labelled(c, "usbotg");

	if (one_cell(kind) && is(port, "0") && otg &&
	    cell(kind, 0) < sizeof(USB_PORT_TYPE) / sizeof(USB_PORT_TYPE[0]))
		prop_append(otg, string_prop(c, "dr_mode", USB_PORT_TYPE[cell(kind, 0)]));
}

static void enable(struct conversions *c, const struct built *b)
{
	for (int i = 0; i < b->rule->nargs; i++) {
		const char *label = rule_arg(b->rule, i);
		struct node *target = labelled(c, label);

		if (!target)
			note(c, UNKNOWN,
			     arena_printf(c->t->arena, "enable %s: no such label in the translation",
					  label),
			     b->path);
		else
			enabled(c, target);
	}
}

static bool spelled_in(const struct vec *labels, const char *label)
{
	for (size_t i = 0; label && i < labels->count; i++)
		if (is(labels->items[i], label))
			return true;
	return false;
}

/* The labels the named properties of the tree's nodes reference: a rail its consumer scales. */
static void scaled_rails(struct conversions *c, const char *name, struct vec *into)
{
	for (size_t i = 0; i < c->nodes.count; i++) {
		const struct prop *p = node_prop(c->nodes.items[i], name);

		for (size_t r = 0; p && r < p->nrefs; r++) {
			const char *label = spelling(c->t, &p->refs[r]);

			if (label)
				vec_push(c->t->arena, into, (void *)label);
		}
	}
}

static void boot_voltage(struct conversions *c, const struct built *b)
{
	struct vec scaled = { 0 };

	scaled_rails(c, "cpu-supply", &scaled);
	for (const struct prop *p = b->fnode->props; p; p = p->next) {
		size_t len = strlen(p->name);

		if (len <= strlen("_vol") || !is(p->name + len - strlen("_vol"), "_vol") ||
		    !one_cell(p) || cell(p, 0) < SYSCONFIG_ON)
			continue;
		const char *rail = arena_printf(c->t->arena, "%.*s", (int)(len - strlen("_vol")),
						p->name);
		struct node *target = NULL;

		for (size_t i = 0; !target && i < c->nodes.count; i++) {
			struct node *n = c->nodes.items[i];

			if (n->nlabels && is(n->name, rail))
				target = n;
		}
		if (!target) {
			note(c, UNRESOLVED,
			     arena_printf(c->t->arena, "power_sply %s: no %s regulator", p->name, rail),
			     b->path);
			continue;
		}
		bool kept = false;

		for (size_t l = 0; l < target->nlabels; l++)
			kept = kept || spelled_in(&scaled, target->labels[l]);
		if (kept)
			continue;
		drop_prefixed(target, "regulator-m");
		fixed(c, target, (cell(p, 0) - SYSCONFIG_ON) * MICRO_PER_MILLI);
	}
}

static void leds(struct conversions *c, const struct built *b)
{
	static const struct {
		const char *role, *label, *function, *state;
	} roles[] = { { "normal", "power", "power", "on" },
		      { "standby", "standby", "standby", "off" } };
	struct node *leds = NULL;

	for (size_t i = 0; i < sizeof(roles) / sizeof(roles[0]); i++) {
		const char *role = roles[i].role;
		const struct prop *pin_name =
			node_prop(b->fnode, arena_printf(c->t->arena, "%s_led", role));
		const struct prop *light =
			node_prop(b->fnode, arena_printf(c->t->arena, "%s_led_light", role));
		const struct prop *pin = pin_name && is_strings(pin_name)
						 ? node_prop(b->fnode, (const char *)pin_name->data)
						 : NULL;

		if (!pin || !one_cell(light))
			continue;
		struct node *led = new_node(c, arena_printf(c->t->arena, "led-%zu", i), NULL);

		if (!led)
			return;
		prop_append(led, string_prop(c, "label", roles[i].label));
		prop_append(led, string_prop(c, "function", roles[i].function));
		prop_append(led, sunxi_spec(c->t, pin, "gpios",
					    cell(light, 0) ? GPIO_ACTIVE_HIGH : GPIO_ACTIVE_LOW,
					    false));
		prop_append(led, string_prop(c, "default-state", roles[i].state));
		prop_append(led, flag(c, "retain-state-suspended"));
		prop_append(led, flag(c, "retain-state-shutdown"));
		if (!leds) {
			leds = new_node(c, "leds", NULL);
			if (!leds)
				return;
			prop_append(leds, string_prop(c, "compatible", "gpio-leds"));
			child_append(c->root, leds);
		}
		child_append(leds, led);
	}
}

/* The DDC lines as an i2c-gpio bus, which DDC/CI reaches where the controller's own master refuses
 * it; requesting a line as a GPIO takes it from the controller's mux. */
static void ddc_bus(struct conversions *c, struct node *controller, const struct built *b)
{
	const char *bank = rule_arg(b->rule, DDC_BANK_ARG);
	uint32_t sda[] = { strtoul(rule_arg(b->rule, DDC_SDA_ARG), NULL, 0), GPIO_OPEN_DRAIN };
	uint32_t scl[] = { strtoul(rule_arg(b->rule, DDC_SCL_ARG), NULL, 0), GPIO_OPEN_DRAIN };
	struct node *bus = new_node(c, "i2c-ddc", "hdmi_ddc");

	if (!bus)
		return;
	prop_append(bus, string_prop(c, "compatible", "i2c-gpio"));
	prop_append(bus, referring(c, "sda-gpios", bank, sda, 2));
	prop_append(bus, referring(c, "scl-gpios", bank, scl, 2));
	prop_append(bus, number(c, "i2c-gpio,delay-us", I2C_GPIO_DELAY_US));
	child_append(c->root, bus);
	prop_append(controller, referring(c, "ddc-i2c-bus", "hdmi_ddc", NULL, 0));
}

static void hdmi_connector(struct conversions *c, const struct built *b)
{
	const char *controller_label = rule_arg(b->rule, 0), *port_label = rule_arg(b->rule, 1);
	struct node *controller = labelled(c, controller_label), *port = labelled(c, port_label);

	if (!controller || !port) {
		note(c, UNKNOWN,
		     arena_printf(c->t->arena, "hdmi-connector: no %s or %s", controller_label,
				  port_label),
		     b->path);
		return;
	}
	if (!okay(controller))
		enabled(c, controller);
	struct prop *states = vendor_states(c, b->fnode, rule_arg(b->rule, DDC_STATE_ARG));

	if (states && !node_prop(controller, "pinctrl-0")) {
		prop_append(controller, string_prop(c, "pinctrl-names", "default"));
		prop_append(controller, states);
	}
	struct node *out = new_node(c, "endpoint", "hdmi_out_con");
	struct node *in = new_node(c, "endpoint", "hdmi_con_in");
	struct node *socket = new_node(c, "port", NULL);
	struct node *connector = new_node(c, "connector", NULL);

	if (!out || !in || !socket || !connector)
		return;
	prop_append(out, referring(c, "remote-endpoint", "hdmi_con_in", NULL, 0));
	child_append(port, out);
	prop_append(in, referring(c, "remote-endpoint", "hdmi_out_con", NULL, 0));
	child_append(socket, in);
	prop_append(connector, string_prop(c, "compatible", "hdmi-connector"));
	prop_append(connector, string_prop(c, "type", "a"));
	child_append(connector, socket);
	child_append(c->root, connector);
	if (b->rule->nargs > DDC_SCL_ARG)
		ddc_bus(c, controller, b);
}

static void bluetooth_reset(struct conversions *c, const struct built *b)
{
	const struct prop *line = node_prop(b->fnode, rule_arg(b->rule, 0));

	if (!has_cells(line) || cell_count(line) < SUNXI_SPEC_CELLS)
		return;
	c->bluetooth = true;
	c->bluetooth_label = b->fnode->nlabels ? b->fnode->labels[0] : NULL;
	c->bluetooth_pin[0] = cell(line, 1);
	c->bluetooth_pin[1] = cell(line, 2);
	c->bluetooth_path = b->path;
}

static void bluetooth_uart(struct conversions *c, const struct built *b)
{
	const struct prop *index = node_prop(b->fnode, "uart_index");

	if (has_cells(index)) {
		c->bluetooth_uart = arena_printf(c->t->arena, "uart%u", cell(index, 0));
		c->bluetooth_wake = node_prop(b->fnode, "bt_wake");
	}
	if (node_prop(b->fnode, "bt_hostwake"))
		note(c, UNRESOLVED, "bt_hostwake: the chip's host wake, which hci_h4 takes no IRQ of",
		     b->path);
}

/* A UART-attached chip's Bluetooth node on the vendor's UART; the board's patch names the chip. */
static void bluetooth_node(struct conversions *c)
{
	struct node *uart = labelled(c, c->bluetooth_uart);
	uint32_t reset[] = { c->bluetooth_pin[0], c->bluetooth_pin[1], GPIO_ACTIVE_LOW };

	if (!uart) {
		note(c, UNRESOLVED, "bt_rst_n: no UART the vendor's btlpm names", c->bluetooth_path);
		return;
	}
	struct node *node = new_node(c, "bluetooth", c->bluetooth_label);

	if (!node)
		return;
	prop_append(node, referring(c, "reset-gpios", "pio", reset, 3));
	if (c->bluetooth_wake && c->bluetooth_wake->len)
		prop_append(node, sunxi_spec(c->t,
					     as_written(c, c->bluetooth_wake, "device-wakeup-gpios"),
					     "device-wakeup-gpios", GPIO_ACTIVE_HIGH, false));
	child_append(uart, node);
}

static void bank_supply(struct conversions *c, char bank, uint32_t millivolt, const char *path)
{
	struct node *rail = NULL, *pio = labelled(c, "pio");
	size_t count = held(c, millivolt * MICRO_PER_MILLI, &rail);

	if (count != 1 || !pio) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "p%c at %u mV: %zu rails hold it", bank, millivolt,
				  count),
		     path);
		return;
	}
	put(pio, referring(c, arena_printf(c->t->arena, "vcc-p%c-supply", bank), rail->labels[0],
			   NULL, 0));
}

static void bank_bias(struct conversions *c, const struct built *b)
{
	for (const struct prop *p = b->fnode->props; p; p = p->next)
		if (strlen(p->name) == strlen("px_bias") && p->name[0] == 'p' &&
		    p->name[1] >= 'a' && p->name[1] <= 'z' && is(p->name + 2, "_bias") && one_cell(p))
			bank_supply(c, p->name[1], cell(p, 0), b->path);
}

/* bank folded with a pin group's banks: 0 before any pin, MIXED_BANKS once two differ. */
static char group_bank(const struct node *group, char bank)
{
	const struct prop *pins = group ? node_prop(group, "pins") : NULL;

	for (size_t i = 0; pins && is_strings(pins) && i < string_count(pins); i++) {
		const char *pin = string_at(pins, i);
		const char *digits = pin + 2;

		if (pin[0] != 'P' || pin[1] < 'A' || pin[1] > 'Z' || !*digits ||
		    strspn(digits, "0123456789") != strlen(digits))
			continue;
		char letter = (char)(pin[1] - 'A' + 'a');

		bank = !bank || bank == letter ? letter : MIXED_BANKS;
	}
	return bank;
}

/* The bank of a pin group a host runs at 1.8 V, the vendor's sdio-used-1v8. */
static void group_bank_1v8(struct conversions *c, const char *group, const char *path)
{
	char bank = group_bank(labelled(c, group), 0);

	if (!bank || bank == MIXED_BANKS) {
		note(c, UNRESOLVED, arena_printf(c->t->arena, "sdio-used-1v8: no one bank in %s", group),
		     path);
		return;
	}
	bank_supply(c, bank, LOW_BANK_MILLIVOLT, path);
}

static bool mmc_host(const struct node *node)
{
	const struct prop *compatible = node_prop(node, "compatible");

	for (size_t i = 0; compatible && is_strings(compatible) && i < string_count(compatible); i++) {
		const char *name = string_at(compatible, i);
		size_t len = strlen(name);

		if ((len >= strlen("-mmc") && is(name + len - strlen("-mmc"), "-mmc")) ||
		    (len >= strlen("-emmc") && is(name + len - strlen("-emmc"), "-emmc")))
			return true;
	}
	return false;
}

/* The bank a host wired to its device, eMMC or SDIO, enabled or left to U-Boot, has its pins in:
 * its I/O signals at that bank's voltage. An SD slot's card switches its own. */
static char host_bank(struct conversions *c, const struct node *host)
{
	const struct prop *pins = node_prop(host, "pinctrl-0");
	char bank = 0;

	if (!mmc_host(host) || !node_prop(host, "non-removable"))
		return 0;
	for (size_t r = 0; pins && r < pins->nrefs; r++)
		bank = group_bank(labelled(c, spelling(c->t, &pins->refs[r])), bank);
	return bank == MIXED_BANKS ? 0 : bank;
}

/* A fact vcc-p<bank>=<mV>, a bank's voltage measured on the box: its bank, or 0. */
static char measured_bank(const char *fact, uint32_t *millivolt)
{
	const char *digits = fact + strlen("vcc-px=");

	if (strncmp(fact, "vcc-p", strlen("vcc-p")) || fact[5] < 'a' || fact[5] > 'z' ||
	    fact[6] != '=' || !*digits || strspn(digits, "0123456789") != strlen(digits))
		return 0;
	*millivolt = (uint32_t)strtoul(digits, NULL, 10);
	return fact[5];
}

/* Each bank's voltage measured on the box, PIO_POW_VAL on an H616: its supply, over the vendor's
 * word, and each wired host's on it as its vqmmc-supply. */
static void measured_banks(struct conversions *c)
{
	char measured[MAX_BANKS + 1] = { 0 };
	size_t count = 0;
	struct node *pio = labelled(c, "pio");

	for (size_t i = 0; i < c->t->in->nfacts && count < MAX_BANKS; i++) {
		uint32_t millivolt = 0;
		char bank = measured_bank(c->t->in->facts[i], &millivolt);

		if (bank) {
			bank_supply(c, bank, millivolt, c->t->in->facts[i]);
			measured[count++] = bank;
		}
	}
	for (size_t i = 0; pio && count && i < c->nodes.count; i++) {
		struct node *host = c->nodes.items[i];
		char bank = host_bank(c, host);
		const struct prop *supply =
			bank && strchr(measured, bank) ?
				node_prop(pio, arena_printf(c->t->arena, "vcc-p%c-supply", bank)) :
				NULL;

		if (supply)
			put(host, renamed(c, supply, "vqmmc-supply"));
	}
}

/* A bank with no supply of its own, under a wired host: the host's vqmmc rail, which its device
 * signals at. */
static void hosts_supply_banks(struct conversions *c)
{
	struct node *pio = labelled(c, "pio");

	for (size_t i = 0; pio && i < c->nodes.count; i++) {
		struct node *host = c->nodes.items[i];
		char bank = host_bank(c, host);
		const struct prop *vqmmc = node_prop(host, "vqmmc-supply");
		const char *name = arena_printf(c->t->arena, "vcc-p%c-supply", bank);

		if (bank && vqmmc && !node_prop(pio, name))
			prop_append(pio, renamed(c, vqmmc, name));
	}
}

static void recovery_key(struct conversions *c, const struct built *b)
{
	const struct prop *used = node_prop(b->fnode, "recovery_key_used");
	const struct prop *key = node_prop(b->fnode, "recovery_key");
	uint32_t pressed = is(rule_arg(b->rule, 0), "low") ? GPIO_ACTIVE_LOW : GPIO_ACTIVE_HIGH;

	if (!one_cell(used) || !key || !cell(used, 0))
		return;
	struct node *keys = new_node(c, "gpio-keys", NULL), *button = new_node(c, "key", NULL);

	if (!keys || !button)
		return;
	prop_append(button, string_prop(c, "label", "recovery"));
	prop_append(button, number(c, "linux,code", KEY_VENDOR));
	prop_append(button, sunxi_spec(c->t, key, "gpios", pressed, false));
	prop_append(keys, string_prop(c, "compatible", "gpio-keys"));
	prop_append(keys, string_prop(c, "status", "disabled"));
	child_append(keys, button);
	child_append(c->root, keys);
	note(c, UNRESOLVED, "recovery key: is one fitted?", b->path);
}

/* Amlogic */

/* The card's 3.3 V rail, a fixed regulator, written once. */
static const char *card_rail(struct conversions *c)
{
	static const char label[] = "vcc_3v3";

	if (labelled(c, label))
		return label;
	struct node *node = new_node(c, "regulator-vcc-3v3", label);

	if (!node)
		return label;
	prop_append(node, string_prop(c, "compatible", "regulator-fixed"));
	prop_append(node, string_prop(c, "regulator-name", "VCC_3V3"));
	fixed(c, node, SDIO_MICROVOLT);
	prop_append(node, flag(c, "regulator-always-on"));
	child_append(c->root, node);
	remember(c, label, node);
	return label;
}

static void aml_slot(struct conversions *c, const struct built *b)
{
	const char *host_label = rule_arg(b->rule, 0);
	struct node *host = labelled(c, host_label);

	if (!host) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "slot %s: no host %s", b->fnode->name, host_label),
		     b->path);
		return;
	}
	const struct prop *ocr = node_prop(b->fnode, "ocr_avail");

	if (has_cells(ocr) && !(cell(ocr, 0) & MMC_VDD_33_34)) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "slot ocr_avail <0x%x>: a card not at 3.3 V",
				  cell(ocr, 0)),
		     b->path);
	} else if (ocr) {
		const char *rail = card_rail(c);

		if (!node_prop(host, "vmmc-supply"))
			prop_append(host, referring(c, "vmmc-supply", rail, NULL, 0));
		if (!node_prop(host, "vqmmc-supply"))
			prop_append(host, referring(c, "vqmmc-supply", rail, NULL, 0));
	}
	const struct prop *limit = node_prop(b->fnode, "f_max");
	const struct prop *have = node_prop(host, "max-frequency");

	if (has_cells(limit) && (!has_cells(have) || cell(limit, 0) < cell(have, 0)))
		put(host, renamed(c, limit, "max-frequency"));
	struct prop *caps = node_prop(b->fnode, "caps");

	caps = caps && is_strings(caps) ? revalued(c->t, caps, "caps") : NULL;
	for (size_t i = 0; caps && i < string_count(caps); i++) {
		const char *cap = string_at(caps, i);

		if (!strncmp(cap, "MMC_", strlen("MMC_")))
			note(c, UNRESOLVED, arena_printf(c->t->arena, "slot cap %s", cap), b->path);
		else if (!is(cap, "-") && !node_prop(host, cap))
			prop_append(host, flag(c, cap));
	}
	for (const struct prop *p = b->fnode->props; p; p = p->next)
		if (!LISTED(SLOT_KNOWN, p->name))
			note(c, UNRESOLVED, arena_printf(c->t->arena, "slot property %s", p->name),
			     b->path);
}

static void aml_pwrseq(struct conversions *c, const struct built *b)
{
	const struct prop *power = node_prop(b->fnode, "power_on_pin");

	if (!power) {
		note(c, UNRESOLVED, "node aml_wifi: no power_on_pin", b->path);
		return;
	}
	struct node *node = new_node(c, "sdio-pwrseq", "wifi_pwrseq");

	if (!node)
		return;
	prop_append(node, string_prop(c, "compatible", "mmc-pwrseq-simple"));
	prop_append(node, inverted(c, as_written(c, power, "reset-gpios")));
	for (const struct prop *p = b->fnode->props; p; p = p->next)
		if (!LISTED(WIFI_KNOWN, p->name))
			note(c, UNRESOLVED, arena_printf(c->t->arena, "aml_wifi property %s", p->name),
			     b->path);
	const struct prop *state = node_prop(b->fnode, "pinctrl-0");

	if (state) {
		prop_append(node, string_prop(c, "pinctrl-names", "default"));
		prop_append(node, as_written(c, state, "pinctrl-0"));
	}
	add(c, node, rule_arg(b->rule, 0), referring(c, "mmc-pwrseq", "wifi_pwrseq", NULL, 0));
	remember(c, "wifi_pwrseq", node);
}

/* n / d rounded half to even, as Python's round() */
static uint64_t rounded(uint64_t n, uint64_t d)
{
	uint64_t q = n / d, r = n % d;

	return 2 * r > d || (2 * r == d && q & 1) ? q + 1 : q;
}

static void aml_32k(struct conversions *c, const struct built *b)
{
	uint64_t periods = 0, turns = 0;
	const struct prop *first = NULL;
	bool whole = b->fnode->children != NULL;

	for (const struct node *turn = b->fnode->children; turn; turn = turn->next) {
		const struct prop *pwms = node_prop(turn, "pwms"), *times = node_prop(turn, "times");

		whole = whole && pwms && times && cell_count(pwms) > 3 && has_cells(times);
		if (!whole)
			break;
		first = first ? first : pwms;
		periods += (uint64_t)cell(pwms, 2) * cell(times, 0);
		turns += cell(times, 0);
	}
	if (!whole || !turns) {
		note(c, UNRESOLVED, "wifi_pwm_conf: a channel with no pwms or times", b->path);
		return;
	}
	for (const struct node *turn = b->fnode->children; turn; turn = turn->next)
		for (const struct prop *p = turn->props; p; p = p->next)
			if (!LISTED(PWM_TURN, p->name))
				note(c, UNRESOLVED,
				     arena_printf(c->t->arena, "wifi_pwm_conf property %s", p->name),
				     b->path);
	uint32_t mean = (uint32_t)rounded(periods, turns);
	struct prop *pwms = as_written(c, first, "pwms");
	struct node *node = new_node(c, "wifi32k", "wifi32k");

	if (!pwms || !node || !mean)
		return;
	set_cell(pwms, 2, mean);
	prop_append(node, string_prop(c, "compatible", "pwm-clock"));
	prop_append(node, number(c, "#clock-cells", 0));
	prop_append(node, number(c, "clock-frequency", (uint32_t)rounded(NSEC_PER_SEC, mean)));
	prop_append(node, pwms);
	child_append(c->root, node);
	c->sleep_clock = "wifi32k";
}

static void cec(struct conversions *c, const struct built *b)
{
	const char *controller_label = rule_arg(b->rule, 0), *hdmi_label = rule_arg(b->rule, 1);
	struct node *controller = labelled(c, controller_label);

	if (!controller || !labelled(c, hdmi_label)) {
		note(c, UNKNOWN,
		     arena_printf(c->t->arena, "cec: no %s or %s", controller_label, hdmi_label),
		     b->path);
		return;
	}
	if (!okay(b->fnode))
		return;
	enabled(c, controller);
	struct prop *states = vendor_states(c, b->fnode, NULL);

	if (states && !node_prop(controller, "pinctrl-0")) {
		prop_append(controller, string_prop(c, "pinctrl-names", "default"));
		prop_append(controller, states);
	}
	prop_append(controller, referring(c, "hdmi-phandle", hdmi_label, NULL, 0));
}

/* Rockchip */

static void console(struct conversions *c, const struct built *b)
{
	const struct prop *serial = node_prop(b->fnode, "rockchip,serial-id");
	const struct prop *pins = node_prop(b->fnode, "pinctrl-0");
	struct node *uart =
		has_cells(serial) ? labelled(c, arena_printf(c->t->arena, "uart%u", cell(serial, 0)))
				  : NULL;

	if (!okay(b->fnode))
		return;
	if (!uart || !pins) {
		note(c, UNRESOLVED, "console: no UART or pins for the FIQ debugger", b->path);
		return;
	}
	enabled(c, uart);
	put(uart, string_prop(c, "pinctrl-names", "default"));
	put(uart, renamed(c, pins, "pinctrl-0"));
}

static void panel_bus(struct conversions *c, const struct built *b)
{
	const struct prop *clock = node_prop(b->fnode, rule_arg(b->rule, 0));
	const struct prop *data = node_prop(b->fnode, rule_arg(b->rule, 1));

	if (!okay(b->fnode))
		return;
	if (!clock || !data) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "panel-bus: no %s or %s", rule_arg(b->rule, 0),
				  rule_arg(b->rule, 1)),
		     b->path);
		return;
	}
	struct node *node = new_node(c, "i2c-display", NULL);

	if (!node)
		return;
	prop_append(node, string_prop(c, "compatible", "i2c-gpio"));
	prop_append(node, open_drain(c, data, "sda-gpios"));
	prop_append(node, open_drain(c, clock, "scl-gpios"));
	prop_append(node, number(c, "i2c-gpio,delay-us", I2C_GPIO_DELAY_US));
	prop_append(node, number(c, "#address-cells", 1));
	prop_append(node, number(c, "#size-cells", 0));
	child_append(c->root, node);
}

/* The vendor's KEY_POWER entries of a remote's table as mainline NEC scancodes: its commands are
 * stored inverted, its usercode the address bytes second first; NEC where the high byte is the low
 * one inverted, else extended NEC. */
static size_t power_scancodes(const struct node *table, uint32_t *codes, size_t room)
{
	const struct prop *usercode = node_prop(table, "rockchip,usercode");
	const struct prop *keys = node_prop(table, "rockchip,key_table");
	size_t count = 0;

	if (!has_cells(usercode) || !has_cells(keys))
		return 0;
	uint32_t user = cell(usercode, 0);
	uint32_t low = user & NEC_BYTE, high = user >> 8 & NEC_BYTE;
	uint32_t address = high == (~low & NEC_BYTE) ? low << 8 : low << 16 | high << 8;

	for (size_t i = 0; i + 1 < cell_count(keys) && count < room; i += 2)
		if (cell(keys, i + 1) == KEY_POWER)
			codes[count++] = address | (~cell(keys, i) & NEC_BYTE);
	return count;
}

static uint32_t interrupt_cells(const struct node *node)
{
	for (const struct node *n = node; n; n = n->parent) {
		const struct prop *parent = node_prop(n, "interrupt-parent");

		if (parent && parent->nrefs && parent->refs[0].target) {
			const struct prop *cells =
				node_prop(parent->refs[0].target, "#interrupt-cells");

			return one_cell(cells) ? cell(cells, 0) : 0;
		}
	}
	return 0;
}

/* The vendor's power-key match for power-off, on the PWM block holding the receiver's channel. */
static struct node *ir_power_key(struct conversions *c, const struct built *b, uint32_t bank,
				 uint32_t pin)
{
	struct node *pwm = NULL;

	for (size_t i = 0; !pwm && i < b->fnode->nlabels; i++)
		pwm = labelled(c, b->fnode->labels[i]);
	const struct prop *block = pwm ? node_prop(pwm, "reg") : NULL;
	const struct prop *irqs = node_prop(b->fnode, "interrupts");
	const struct prop *state = node_prop(b->fnode, "pinctrl-0");
	uint32_t entry = interrupt_cells(b->fnode), codes[PWM_POWER_KEYS];
	size_t count = 0;

	for (const struct node *table = b->fnode->children; table; table = table->next)
		count += power_scancodes(table, codes + count, PWM_POWER_KEYS - count);
	if (!has_cells(block) || cell_count(block) != 4 || !entry || !has_cells(irqs) ||
	    cell_count(irqs) != 2 * entry || entry >= MAX_ENTRIES || !state || !count) {
		note(c, UNRESOLVED, "pwm-ir: no PWM block, power-key interrupt or KEY_POWER", b->path);
		return NULL;
	}
	uint32_t address = cell(block, 1), irq[MAX_ENTRIES];
	uint32_t reg[] = { cell(block, 0), address & ~PWM_BLOCK_MASK, cell(block, 2),
			   PWM_BLOCK_MASK + 1 };
	uint32_t receiver[] = { pin, IRQ_TYPE_EDGE_BOTH };
	static const char *const interrupt_names[] = { "power-key", "receiver" };
	static const char *const state_names[] = { "default", "power-off" };
	struct node *node = new_node(c, "ir-power-key", NULL);

	for (uint32_t i = 0; i < entry; i++)
		irq[i] = cell(irqs, entry + i);
	struct prop *interrupts[] = {
		referring(c, "interrupts-extended", "gic", irq, entry),
		referring(c, "interrupts-extended",
			  arena_printf(c->t->arena, "gpio%u", bank), receiver, 2),
	};
	if (!node)
		return NULL;
	prop_append(node, string_prop(c, "compatible", "rockchip,rk3528-ir-power-key"));
	prop_append(node, cells_prop(c->t, "reg", reg, 4));
	prop_append(node, joined(c, "interrupts-extended", interrupts, 2));
	prop_append(node, strings_prop(c, "interrupt-names", interrupt_names, 2));
	for (const struct prop *p = pwm->props; p; p = p->next)
		if (is(p->name, "clocks") || is(p->name, "clock-names"))
			prop_append(node, renamed(c, p, p->name));
	prop_append(node, strings_prop(c, "pinctrl-names", state_names, 2));
	prop_append(node, referring(c, "pinctrl-0", "ir_rx_gpio", NULL, 0));
	prop_append(node, renamed(c, state, "pinctrl-1"));
	prop_append(node, number(c, "rockchip,pwm-channel",
				 (address & PWM_BLOCK_MASK) / PWM_CHANNEL_SIZE));
	prop_append(node, cells_prop(c->t, "rockchip,power-key-scancodes", codes, count));
	return node;
}

static void pwm_ir(struct conversions *c, const struct built *b)
{
	const struct prop *state = node_prop(b->fnode, "pinctrl-0");
	struct node *group = state && state->nrefs == 1 && cell_count(state) == 1
				     ? labelled(c, spelling(c->t, &state->refs[0]))
				     : NULL;
	const struct prop *pins = group ? node_prop(group, "rockchip,pins") : NULL;
	struct node *parent = group ? group->parent : NULL;

	if (!pins || !parent || cell_count(pins) < 2) {
		note(c, UNRESOLVED, "pwm-ir: no receiver pin", b->path);
		return;
	}
	uint32_t bank = cell(pins, 0), pin = cell(pins, 1);
	uint32_t mux[] = { bank, pin, RK_FUNC_GPIO, 0 };
	struct node *rx = new_node(c, "ir-rx-gpio", "ir_rx_gpio");
	struct prop *muxed = cells_prop(c->t, "rockchip,pins", mux, 4);

	if (!rx || !muxed)
		return;
	muxed->refs = arena_alloc(c->t->arena, sizeof(*muxed->refs));
	if (muxed->refs) {
		muxed->refs[0] = (struct ref){ .at = 3 * CELL_SIZE, .label = "pcfg_pull_none" };
		muxed->nrefs = 1;
	}
	prop_append(rx, muxed);
	child_append(parent, rx);

	uint32_t line[] = { pin, GPIO_ACTIVE_LOW };
	struct node *receiver = new_node(c, "ir-receiver", NULL);
	struct node *power_key = ir_power_key(c, b, bank, pin);

	if (!receiver)
		return;
	prop_append(receiver, string_prop(c, "compatible", "gpio-ir-receiver"));
	prop_append(receiver,
		    referring(c, "gpios", arena_printf(c->t->arena, "gpio%u", bank), line, 2));
	if (!power_key) {
		prop_append(receiver, string_prop(c, "pinctrl-names", "default"));
		prop_append(receiver, referring(c, "pinctrl-0", "ir_rx_gpio", NULL, 0));
	} else {
		child_append(c->root, power_key);
	}
	prop_append(receiver, flag(c, "wakeup-source"));
	child_append(c->root, receiver);
}

static bool pwrseq_simple(const struct node *node)
{
	const struct prop *compatible = node_prop(node, "compatible");

	for (size_t i = 0; compatible && is_strings(compatible) && i < string_count(compatible); i++)
		if (is(string_at(compatible, i), "mmc-pwrseq-simple"))
			return true;
	return false;
}

static void radio_pcm(struct conversions *c, const struct built *b)
{
	const struct prop *pins = node_prop(b->fnode, "pinctrl-0");
	struct node *sai = labelled(c, "sai0");

	if (!okay(b->fnode) || !pins || !sai)
		return;
	put(sai, string_prop(c, "status", "okay"));
	for (size_t i = 0; i < c->nodes.count; i++) {
		struct node *sequence = c->nodes.items[i];
		struct prop *state = node_prop(sequence, "pinctrl-0");
		struct prop *both[] = { state, renamed(c, pins, "pinctrl-0") };

		if (pwrseq_simple(sequence) && state)
			put(sequence, joined(c, "pinctrl-0", both, 2));
	}
}

/* The UART a vendor pin state's labels name, uart<n>m...: its number. */
static const char *pins_uart(struct conversions *c, const struct prop *pins)
{
	for (size_t i = 0; i < pins->nrefs; i++) {
		const char *label =
			pins->refs[i].target ? min_label(pins->refs[i].target) : pins->refs[i].label;
		size_t digits = label && !strncmp(label, "uart", 4) ? strspn(label + 4, "0123456789")
								    : 0;

		if (digits && label[4 + digits] == 'm')
			return arena_printf(c->t->arena, "uart%.*s", (int)digits, label + 4);
	}
	return NULL;
}

static void rk_bluetooth(struct conversions *c, const struct built *b)
{
	if (!okay(b->fnode))
		return;
	const struct prop *pins = node_prop(b->fnode, "pinctrl-0");
	const struct prop *reset = node_prop(b->fnode, "BT,reset_gpio");
	struct node *uart = pins ? labelled(c, pins_uart(c, pins)) : NULL;
	struct prop *state = uart ? node_prop(uart, "pinctrl-0") : NULL;

	if (!uart || !state || !reset) {
		note(c, UNRESOLVED, "bluetooth-platdata: no UART, its pins or reset line", b->path);
		return;
	}
	struct prop *both[] = { state, renamed(c, pins, "pinctrl-0") };
	struct node *node = new_node(c, "bluetooth", NULL);
	const struct prop *wake = node_prop(b->fnode, "BT,wake_gpio");

	put(uart, joined(c, "pinctrl-0", both, 2));
	if (!node)
		return;
	prop_append(node, inverted(c, renamed(c, reset, "reset-gpios")));
	if (wake)
		prop_append(node, renamed(c, wake, "device-wakeup-gpios"));
	child_append(uart, node);
}

/* One <&controller cells...> of a GPIO list, and whether two name the same line. */
struct entry {
	const struct prop *prop;
	size_t at, len;
};

static size_t entries_of(const struct prop *prop, struct entry *out, size_t room)
{
	size_t count = 0;

	for (size_t i = 0; prop && i < prop->nrefs && count < room; i++) {
		size_t end = i + 1 < prop->nrefs ? prop->refs[i + 1].at : prop->len;

		out[count++] = (struct entry){ prop, i, end - prop->refs[i].at };
	}
	return count;
}

static bool same_line(struct conversions *c, const struct entry *a, const struct entry *b)
{
	const struct ref *ra = &a->prop->refs[a->at], *rb = &b->prop->refs[b->at];
	const char *la = spelling(c->t, ra), *lb = spelling(c->t, rb);

	return a->len == b->len && la && lb && is(la, lb) &&
	       !memcmp(a->prop->data + ra->at + CELL_SIZE, b->prop->data + rb->at + CELL_SIZE,
		       a->len - 2 * CELL_SIZE);
}

static void rk_wlan(struct conversions *c, const struct built *b)
{
	struct entry entries[MAX_ENTRIES], lines[MAX_ENTRIES];
	size_t nlines = 0;

	for (const struct prop *p = b->fnode->props; p; p = p->next)
		if (is(p->name, "WIFI,poweren_gpio") || is(p->name, "WIFI,reset_gpio"))
			nlines += entries_of(inverted(c, p), lines + nlines, MAX_ENTRIES - nlines);
	if (!okay(b->fnode) || !nlines)
		return;
	struct node *sequence = NULL;

	for (size_t i = 0; !sequence && i < c->nodes.count; i++)
		if (pwrseq_simple(c->nodes.items[i]))
			sequence = c->nodes.items[i];
	if (!sequence) {
		note(c, UNRESOLVED, "wlan-platdata: no SDIO power sequence for its lines", b->path);
		return;
	}
	size_t held = entries_of(node_prop(sequence, "reset-gpios"), entries, MAX_ENTRIES);
	size_t count = held;

	for (size_t l = 0; l < nlines && count < MAX_ENTRIES; l++) {
		bool known = false;

		for (size_t e = 0; e < held; e++)
			known = known || same_line(c, &lines[l], &entries[e]);
		if (!known)
			entries[count++] = lines[l];
	}
	struct prop *parts[MAX_ENTRIES];

	for (size_t e = 0; e < count; e++) {
		const struct prop *from = entries[e].prop;
		const struct ref *ref = &from->refs[entries[e].at];

		parts[e] = output(prop_new(c->t->arena, "reset-gpios", from->data + ref->at,
					   entries[e].len));
		if (!parts[e])
			return;
		parts[e]->refs = arena_alloc(c->t->arena, sizeof(*parts[e]->refs));
		if (parts[e]->refs) {
			parts[e]->refs[0] = *ref;
			parts[e]->refs[0].at = 0;
			parts[e]->nrefs = 1;
		}
	}
	put(sequence, joined(c, "reset-gpios", parts, count));
}

static void gpu_power(struct conversions *c, const struct built *b)
{
	const struct prop *coefficient = node_prop(b->fnode, "dynamic-coefficient");
	const char *last = strrchr(b->path, '/'), *start = last, *parent = NULL;
	struct node *gpu = NULL;

	while (start && start > b->path && start[-1] != '/')
		start--;
	if (start && start > b->path)
		parent = arena_printf(c->t->arena, "%.*s", (int)(last - start), start);
	for (size_t i = 0; parent && !gpu && i < c->nodes.count; i++)
		if (is(((struct node *)c->nodes.items[i])->name, parent))
			gpu = c->nodes.items[i];
	if (!coefficient || !gpu) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "node %s: no dynamic coefficient or GPU",
				  b->fnode->name),
		     b->path);
		return;
	}
	put(gpu, renamed(c, coefficient, "dynamic-power-coefficient"));
}

static void rk_sound_card(struct conversions *c, const struct built *b)
{
	const struct prop *cpu = node_prop(b->fnode, "rockchip,cpu");
	const struct prop *codec = node_prop(b->fnode, "rockchip,codec");

	if (!cpu || !codec) {
		note(c, UNKNOWN, "rk-sound-card: no rockchip,cpu or rockchip,codec", b->path);
		return;
	}
	struct node *card = new_node(c, b->fnode->name, NULL);
	struct node *cpu_dai = new_node(c, "simple-audio-card,cpu", NULL);
	struct node *codec_dai = new_node(c, "simple-audio-card,codec", NULL);
	const struct prop *name = node_prop(b->fnode, "rockchip,card-name");
	const struct prop *mclk_fs = node_prop(b->fnode, "rockchip,mclk-fs");

	if (!card || !cpu_dai || !codec_dai)
		return;
	prop_append(card, string_prop(c, "compatible", "simple-audio-card"));
	if (name)
		prop_append(card, renamed(c, name, "simple-audio-card,name"));
	prop_append(card, string_prop(c, "simple-audio-card,format", "i2s"));
	if (mclk_fs)
		prop_append(card, renamed(c, mclk_fs, "simple-audio-card,mclk-fs"));
	prop_append(cpu_dai, renamed(c, cpu, "sound-dai"));
	prop_append(cpu_dai, number(c, "dai-tdm-slot-num", STEREO_SLOTS));
	prop_append(cpu_dai, number(c, "dai-tdm-slot-width", SAI_SLOT_BITS));
	prop_append(codec_dai, renamed(c, codec, "sound-dai"));
	child_append(card, cpu_dai);
	child_append(card, codec_dai);
	child_append(c->root, card);
}

/* conversions an also line names: they edit a node the walk wrote */

/* The vendor node's translation: by its label, else the root's child of its name. */
static struct node *counterpart(const struct conversions *c, const struct node *fnode)
{
	for (size_t i = 0; i < fnode->nlabels; i++)
		if (labelled(c, fnode->labels[i]))
			return labelled(c, fnode->labels[i]);
	return child_named(c->root, fnode->name);
}

static void supply(struct conversions *c, const struct built *b)
{
	const char *consumer = rule_arg(b->rule, 0), *name = rule_arg(b->rule, 1);
	const char *rail = rule_arg(b->rule, 2);
	struct node *target = labelled(c, consumer);

	if (!target || !labelled(c, rail)) {
		note(c, UNRESOLVED,
		     arena_printf(c->t->arena, "supply %s: no %s or %s", name, consumer, rail),
		     b->path);
		return;
	}
	prop_append(target, referring(c, name, rail, NULL, 0));
	vec_push(c->t->arena, &c->supplied_rails, (void *)rail);
	vec_push(c->t->arena, &c->supplied_consumers, (void *)consumer);
}

static void init_voltage(struct conversions *c, const struct built *b)
{
	for (size_t i = 0; i < b->fnode->nlabels; i++)
		if (labelled(c, b->fnode->labels[i]))
			vec_push(c->t->arena, &c->initial, (void *)b->fnode->labels[i]);
}

/* Each rail with an initial voltage held there, unless a consumer's OPPs scale it. */
static void held_at_init(struct conversions *c)
{
	struct vec scaled = { 0 };

	for (size_t i = 0; i < c->nodes.count; i++) {
		const struct node *n = c->nodes.items[i];
		size_t suffix = strlen("-supply");

		for (const struct prop *p = n->props; node_prop(n, "operating-points-v2") && p;
		     p = p->next)
			for (size_t r = 0; strlen(p->name) >= suffix &&
					   is(p->name + strlen(p->name) - suffix, "-supply") &&
					   r < p->nrefs;
			     r++)
				if (spelling(c->t, &p->refs[r]))
					vec_push(c->t->arena, &scaled,
						 (void *)spelling(c->t, &p->refs[r]));
	}
	for (size_t i = 0; i < c->initial.count; i++) {
		struct node *rail = labelled(c, c->initial.items[i]);
		struct prop *initial = node_prop(rail, "regulator-init-microvolt");
		bool kept = false;

		if (initial)
			prop_remove(rail, initial);
		for (size_t l = 0; l < rail->nlabels; l++)
			kept = kept || spelled_in(&scaled, rail->labels[l]);
		if (!one_cell(initial) || kept)
			continue;
		drop_prefixed(rail, "regulator-m");
		fixed(c, rail, cell(initial, 0));
	}
}

/* A node's default pin group, where it names one with rockchip,pins. */
static struct node *pin_group(const struct conversions *c, const struct node *node)
{
	const struct prop *pins = node_prop(node, "pinctrl-0");
	struct node *group = pins && pins->nrefs ? labelled(c, spelling(c->t, &pins->refs[0]))
						 : NULL;

	return group && node_prop(group, "rockchip,pins") ? group : NULL;
}

#define RK_PIN_CELLS 4 /* <bank pin function &config> */

static bool has_pin(const struct prop *pins, uint32_t bank, uint32_t pin)
{
	for (size_t i = 0; i + 1 < cell_count(pins); i += RK_PIN_CELLS)
		if (cell(pins, i) == bank && cell(pins, i + 1) == pin)
			return true;
	return false;
}

/* Whether every pin of one group is another's, and the other has more. */
static bool pins_within(const struct prop *inner, const struct prop *outer)
{
	size_t count = 0, all = cell_count(outer) / RK_PIN_CELLS;

	for (size_t i = 0; i + 1 < cell_count(inner); i += RK_PIN_CELLS, count++)
		if (!has_pin(outer, cell(inner, i), cell(inner, i + 1)))
			return false;
	return count && count < all;
}

/* dw-hdmi's DDC, which refuses DDC/CI's address, on the I2C controller whose pins are the HDMI pin
 * group's: the group keeps the rest, CEC, and the controller is enabled. */
static void hdmi_ddc_i2c(struct conversions *c, const struct built *b)
{
	struct node *hdmi = counterpart(c, b->fnode);
	struct node *group = hdmi ? pin_group(c, hdmi) : NULL;
	struct prop *pins = group ? node_prop(group, "rockchip,pins") : NULL;

	if (!pins)
		return;
	for (size_t i = 0; i < c->nodes.count; i++) {
		struct node *node = c->nodes.items[i];
		struct node *bus = node->nlabels && strstr(base_name(c->t->arena, node->name), "i2c")
					   ? pin_group(c, node)
					   : NULL;
		const struct prop *taken = bus ? node_prop(bus, "rockchip,pins") : NULL;

		if (!taken || !pins_within(taken, pins))
			continue;
		struct prop *parts[MAX_ENTRIES];
		size_t count = 0;

		for (size_t at = 0; at + RK_PIN_CELLS <= cell_count(pins) && count < MAX_ENTRIES;
		     at += RK_PIN_CELLS) {
			if (has_pin(taken, cell(pins, at), cell(pins, at + 1)))
				continue;
			parts[count] = output(prop_new(c->t->arena, "rockchip,pins",
						       pins->data + at * CELL_SIZE,
						       RK_PIN_CELLS * CELL_SIZE));
			if (!parts[count])
				return;
			for (size_t r = 0; r < pins->nrefs; r++)
				if (pins->refs[r].at / CELL_SIZE / RK_PIN_CELLS == at / RK_PIN_CELLS) {
					parts[count]->refs = arena_alloc(c->t->arena,
									 sizeof(*parts[count]->refs));
					if (!parts[count]->refs)
						return;
					parts[count]->refs[0] = pins->refs[r];
					parts[count]->refs[0].at -= at * CELL_SIZE;
					parts[count]->nrefs = 1;
				}
			count++;
		}
		struct prop *kept = joined(c, "rockchip,pins", parts, count);

		if (kept) {
			kept->next = pins->next;
			*pins = *kept;
		}
		prop_append(hdmi, referring(c, "ddc-i2c-bus", node->labels[0], NULL, 0));
		enabled(c, node);
		return;
	}
	note(c, UNRESOLVED, "hdmi-ddc-i2c: no I2C controller on the HDMI pins' DDC", b->path);
}

/* The vendor's LEDs by role, args <vendor name>:<role>: each led-<role>, labelled with the role
 * the shared LED hooks drive, on while up for power, off for standby, kept through suspend and
 * shutdown; a vendor trigger would fight them. */
static void led_roles(struct conversions *c, const struct built *b)
{
	struct node *leds = counterpart(c, b->fnode);

	for (struct node *led = leds ? leds->children : NULL; led; led = led->next)
		for (int i = 0; i < b->rule->nargs; i++) {
			const char *arg = rule_arg(b->rule, i), *role = strchr(arg, ':');

			if (!role || strlen(led->name) != (size_t)(role - arg) ||
			    strncmp(led->name, arg, (size_t)(role - arg)))
				continue;
			role++;
			led->name = arena_printf(c->t->arena, "led-%s", role);
			for (struct prop *p = node_prop(led, "linux,default-trigger"); p;
			     p = node_prop(led, "linux,default-trigger"))
				prop_remove(led, p);
			put(led, string_prop(c, "default-state", is(role, "power") ? "on" : "off"));
			put(led, flag(c, "retain-state-suspended"));
			put(led, flag(c, "retain-state-shutdown"));
			put(led, string_prop(c, "label", role));
			break;
		}
}

/* The template's ADC key args[0], these boxes' one button, as the recovery button. */
static void adc_recovery(struct conversions *c, const struct built *b)
{
	struct node *keys = counterpart(c, b->fnode);
	struct node *key = keys ? child_named(keys, rule_arg(b->rule, 0)) : NULL;

	if (!key)
		return;
	key->name = "button-recovery";
	put(key, number(c, "linux,code", KEY_VENDOR));
	put(key, string_prop(c, "label", "recovery"));
}

/* A reset line the SDIO power sequence drives too, in that sequence's polarity. */
static void shared_reset(struct conversions *c, const struct built *b)
{
	struct node *node = counterpart(c, b->fnode);
	const struct prop *reset = node ? node_prop(node, "reset-gpios") : NULL;

	if (!reset || !reset->nrefs || reset->refs[0].at || cell_count(reset) < 3)
		return;
	const char *controller = spelling(c->t, &reset->refs[0]);

	for (size_t i = 0; controller && i < c->nodes.count; i++) {
		const struct node *other = c->nodes.items[i];
		const struct prop *shared = node_prop(other, "reset-gpios");
		const char *label = shared && shared->nrefs && !shared->refs[0].at
					    ? spelling(c->t, &shared->refs[0])
					    : NULL;

		if (other != node && label && is(label, controller) && cell_count(shared) > 2 &&
		    cell(shared, 1) == cell(reset, 1)) {
			put(node, renamed(c, shared, "reset-gpios"));
			return;
		}
	}
}

/* A vendor USB host's drvvbus-supply as the supply mainline's USB PHY enables for its port, the
 * number in the host's compatible. */
static void host_vbus(struct conversions *c, const struct built *b)
{
	const struct prop *supply = node_prop(b->fnode, "drvvbus-supply");
	const struct prop *compatible = node_prop(b->fnode, "compatible");
	struct node *phy = labelled(c, "usbphy");
	char port[16] = "";
	size_t len = 0;

	if (!supply || !phy || !okay(b->fnode))
		return;
	for (size_t i = 0; compatible && i < compatible->len && len + 1 < sizeof(port); i++)
		if (compatible->data[i] >= '0' && compatible->data[i] <= '9')
			port[len++] = (char)compatible->data[i];
	const char *name = arena_printf(c->t->arena, "usb%s_vbus-supply", port);

	if (!node_prop(phy, name))
		prop_append(phy, renamed(c, supply, name));
}

/* OPP tables */

static struct prop *opp_hz(struct conversions *c, uint64_t hz)
{
	uint32_t cells[] = { (uint32_t)(hz >> BITS), (uint32_t)hz };

	return cells_prop(c->t, "opp-hz", cells, 2);
}

static uint64_t hz_of(const struct prop *prop)
{
	return prop->len == 2 * CELL_SIZE ? (uint64_t)cell(prop, 0) << BITS | cell(prop, 1)
					  : cell(prop, 0);
}

/* A v1 operating-points list, <kHz uV> pairs, as the OPP v2 table it means. */
static struct node *opp_v2(struct conversions *c, const char *label, const struct prop *points)
{
	size_t count = cell_count(points) / 2;
	uint32_t *pairs = arena_alloc(c->t->arena, (2 * count + 2) * sizeof(*pairs));
	struct node *table = new_node(
		c, arena_printf(c->t->arena, "opp-table-%.*s", (int)strcspn(label, "_"), label),
		label);

	if (!pairs || !table || cell_count(points) % 2)
		return NULL;
	for (size_t i = 0; i < count; i++) {
		size_t at = i;

		pairs[2 * i] = cell(points, 2 * i);
		pairs[2 * i + 1] = cell(points, 2 * i + 1);
		for (; at && (pairs[2 * at - 2] > pairs[2 * at] ||
			      (pairs[2 * at - 2] == pairs[2 * at] &&
			       pairs[2 * at - 1] > pairs[2 * at + 1]));
		     at--) {
			uint32_t khz = pairs[2 * at], uv = pairs[2 * at + 1];

			pairs[2 * at] = pairs[2 * at - 2];
			pairs[2 * at + 1] = pairs[2 * at - 1];
			pairs[2 * at - 2] = khz;
			pairs[2 * at - 1] = uv;
		}
	}
	prop_append(table, string_prop(c, "compatible", "operating-points-v2"));
	for (size_t i = 0; i < count; i++) {
		uint64_t hz = (uint64_t)pairs[2 * i] * HZ_PER_KHZ;
		struct node *row = new_node(
			c, arena_printf(c->t->arena, "opp-%llu", (unsigned long long)hz), NULL);

		if (!row)
			return NULL;
		prop_append(row, opp_hz(c, hz));
		prop_append(row, number(c, "opp-microvolt", pairs[2 * i + 1]));
		child_append(table, row);
	}
	return table;
}

static struct prop *microvolt_for(struct conversions *c, const struct node *row, unsigned speed)
{
	struct prop *named =
		node_prop(row, arena_printf(c->t->arena, "opp-microvolt-speed%u", speed));

	return named ? named : node_prop(row, "opp-microvolt");
}

/* A table whose rows serve speed bins in OPP v2's form for them: one row a frequency, the bins'
 * mask, a voltage per bin as opp-microvolt-speed<bin>; a row no bin selects goes. */
static void speed_bins(struct conversions *c, struct node *table)
{
	struct vec rows = { 0 }, frequencies = { 0 };

	for (struct node *row = table->children; row; row = row->next)
		if (node_prop(row, "opp-hz") && one_cell(node_prop(row, "opp-supported-hw")))
			vec_push(c->t->arena, &rows, row);
	if (!rows.count)
		return;
	for (size_t i = 0; i < rows.count; i++) {
		const struct prop *hz = node_prop(rows.items[i], "opp-hz");
		bool seen = false;

		for (size_t f = 0; f < frequencies.count; f++) {
			const struct prop *other = frequencies.items[f];

			seen = seen || (other->len == hz->len && !memcmp(other->data, hz->data, hz->len));
		}
		if (!seen)
			vec_push(c->t->arena, &frequencies, (void *)hz);
	}
	for (struct node *row = table->children, *next; row; row = next) {
		next = row->next;
		if (node_prop(row, "opp-supported-hw"))
			child_remove(table, row);
	}
	for (size_t f = 0; f < frequencies.count; f++) {
		const struct prop *hz = frequencies.items[f];
		struct prop *volts[BITS] = { 0 };
		struct node *first = NULL;
		uint32_t mask = 0;

		for (size_t i = 0; i < rows.count; i++) {
			struct node *row = rows.items[i];
			const struct prop *own = node_prop(row, "opp-hz");
			uint32_t bits = cell(node_prop(row, "opp-supported-hw"), 0);

			if (own->len != hz->len || memcmp(own->data, hz->data, hz->len))
				continue;
			first = first ? first : row;
			for (unsigned speed = 0; speed < BITS && bits >> speed; speed++)
				if (bits >> speed & 1 && microvolt_for(c, row, speed))
					volts[speed] = microvolt_for(c, row, speed);
		}
		for (unsigned speed = 0; speed < BITS; speed++)
			mask |= volts[speed] ? 1u << speed : 0;
		if (!mask)
			continue;
		struct node *merged = new_node(
			c,
			arena_printf(c->t->arena, "opp-%llu", (unsigned long long)hz_of(hz)), NULL);

		if (!merged)
			return;
		prop_append(merged, renamed(c, hz, "opp-hz"));
		for (unsigned speed = 0; speed < BITS; speed++)
			if (volts[speed])
				prop_append(merged,
					    renamed(c, volts[speed],
						    arena_printf(c->t->arena,
								 "opp-microvolt-speed%u", speed)));
		for (const struct prop *p = first->props; p; p = p->next)
			if (!is(p->name, "opp-hz") && !is(p->name, "opp-supported-hw") &&
			    strncmp(p->name, "opp-microvolt", strlen("opp-microvolt")))
				prop_append(merged, renamed(c, p, p->name));
		prop_append(merged, number(c, "opp-supported-hw", mask));
		child_append(table, merged);
	}
}

static bool bin_voltage(const char *name)
{
	const char *digits = name + strlen("opp-microvolt-L");

	return !strncmp(name, "opp-microvolt-L", strlen("opp-microvolt-L")) && *digits &&
	       strspn(digits, "0123456789") == strlen(digits);
}

/* Python's comparison of two lists of numbers */
static bool above(const struct prop *a, const struct prop *b)
{
	size_t na = cell_count(a), nb = cell_count(b);

	for (size_t i = 0; i < na && i < nb; i++)
		if (cell(a, i) != cell(b, i))
			return cell(a, i) > cell(b, i);
	return na > nb;
}

/* The bins a table's selectors (rockchip,*-voltage-sel: low, high, bin triples) can name. */
static uint32_t selected_bins(const struct node *table)
{
	uint32_t bins = 0;

	for (const struct prop *p = table->props; p; p = p->next) {
		size_t len = strlen(p->name);

		if (strncmp(p->name, "rockchip,", strlen("rockchip,")) ||
		    len < strlen("-voltage-sel") ||
		    !is(p->name + len - strlen("-voltage-sel"), "-voltage-sel"))
			continue;
		for (size_t i = 2; i < cell_count(p); i += 3)
			bins |= cell(p, i) < BITS ? 1u << cell(p, i) : 0;
	}
	return bins;
}

/* Rows with a voltage per silicon bin, opp-microvolt-L<n>: opp-microvolt becomes the highest, which
 * every bin's chip runs at; a bin the vendor left to the default gets that default as its own. */
static void voltage_bins(struct conversions *c, struct node *table)
{
	uint32_t selectable = selected_bins(table);

	for (struct node *row = table->children; row; row = row->next) {
		struct prop *def = node_prop(row, "opp-microvolt"), *highest = NULL;
		uint32_t named = 0;

		for (struct prop *p = row->props; p; p = p->next)
			if (bin_voltage(p->name)) {
				unsigned long bin = strtoul(p->name + strlen("opp-microvolt-L"), NULL, 10);

				named |= bin < BITS ? 1u << bin : 0;
				highest = !highest || above(p, highest) ? p : highest;
			}
		if (!highest)
			continue;
		if (def && above(def, highest))
			highest = def;
		struct prop *top = renamed(c, highest, "opp-microvolt");

		if (def) {
			prop_remove(row, def);
			for (unsigned bin = 0; bin < BITS; bin++)
				if (selectable >> bin & 1 && !(named >> bin & 1))
					prop_append(row,
						    renamed(c, def,
							    arena_printf(c->t->arena,
									 "opp-microvolt-L%u", bin)));
		}
		insert_at(row, 1, top);
	}
}

/* A regulator its consumer's OPPs scale, held to the voltages those OPPs name, every bin's. */
static void opp_range(struct conversions *c, const char *rail, const char *opps)
{
	struct node *table = node_by_label(c->root, opps);
	struct node *target = node_by_label(c->root, rail);
	uint32_t low = UINT32_MAX, high = 0;

	if (!table || !target) {
		note(c, UNRESOLVED, arena_printf(c->t->arena, "opp-range: no %s or %s", opps, rail),
		     "/");
		return;
	}
	for (const struct node *row = table->children; row; row = row->next)
		for (const struct prop *p = row->props; p; p = p->next)
			for (size_t i = 0; !strncmp(p->name, "opp-microvolt", strlen("opp-microvolt")) &&
					   i < cell_count(p);
			     i++) {
				low = cell(p, i) < low ? cell(p, i) : low;
				high = cell(p, i) > high ? cell(p, i) : high;
			}
	if (low > high)
		return;
	drop_prefixed(target, "regulator-m");
	prop_append(target, number(c, "regulator-min-microvolt", low));
	prop_append(target, number(c, "regulator-max-microvolt", high));
}

/* Each (rail, OPP table) the vendor's supplies of scaled consumers name, once, in order. */
static void opp_ranges(struct conversions *c)
{
	struct vec rails = { 0 }, tables = { 0 };

	for (size_t i = 0; i < c->t->opp_rails.count; i++) {
		const struct built *b = c->t->opp_rails.items[i];
		const struct prop *table = node_prop(b->fnode, "operating-points-v2");

		for (size_t r = 0; r < b->prop->nrefs; r++)
			for (size_t o = 0; table && o < table->nrefs; o++) {
				vec_push(c->t->arena, &rails, (void *)spelling(c->t, &b->prop->refs[r]));
				vec_push(c->t->arena, &tables, (void *)spelling(c->t, &table->refs[o]));
			}
	}
	for (size_t i = 0; i < c->supplied_rails.count; i++) {
		const struct node *consumer = labelled(c, c->supplied_consumers.items[i]);
		const struct prop *table = node_prop(consumer, "operating-points-v2");

		for (size_t o = 0; table && o < table->nrefs; o++) {
			vec_push(c->t->arena, &rails, c->supplied_rails.items[i]);
			vec_push(c->t->arena, &tables, (void *)spelling(c->t, &table->refs[o]));
		}
	}
	for (size_t i = 0; i < rails.count; i++) {
		bool seen = !rails.items[i] || !tables.items[i];

		for (size_t s = 0; !seen && s < i; s++)
			seen = is(rails.items[s], rails.items[i]) && is(tables.items[s], tables.items[i]);
		if (!seen)
			opp_range(c, rails.items[i], tables.items[i]);
	}
}

static const struct {
	const char *action;
	void (*run)(struct conversions *c, const struct built *b);
} CONVERSIONS[] = {
	{ "pwrseq", pwrseq },
	{ "vbus", vbus },
	{ "enable", enable },
	{ "boot-voltage", boot_voltage },
	{ "leds", leds },
	{ "hdmi-connector", hdmi_connector },
	{ "bluetooth-reset", bluetooth_reset },
	{ "bluetooth-uart", bluetooth_uart },
	{ "bank-bias", bank_bias },
	{ "recovery-key", recovery_key },
	{ "aml-slot", aml_slot },
	{ "aml-pwrseq", aml_pwrseq },
	{ "aml-32k", aml_32k },
	{ "cec", cec },
	{ "console", console },
	{ "panel-bus", panel_bus },
	{ "pwm-ir", pwm_ir },
	{ "radio-pcm", radio_pcm },
	{ "rk-bluetooth", rk_bluetooth },
	{ "rk-wlan", rk_wlan },
	{ "gpu-power", gpu_power },
	{ "rk-sound-card", rk_sound_card },
	{ "supply", supply },
	{ "init-voltage", init_voltage },
	{ "hdmi-ddc-i2c", hdmi_ddc_i2c },
	{ "led-roles", led_roles },
	{ "adc-recovery", adc_recovery },
	{ "shared-reset", shared_reset },
	{ "host-vbus", host_vbus },
};

static void run(struct conversions *c, const struct built *b)
{
	for (size_t i = 0; i < sizeof(CONVERSIONS) / sizeof(CONVERSIONS[0]); i++)
		if (is(CONVERSIONS[i].action, b->rule->action)) {
			CONVERSIONS[i].run(c, b);
			return;
		}
	note(c, UNKNOWN, arena_printf(c->t->arena, "conversion %s not in dtcx2", b->rule->action),
	     b->path);
}

/* What needs every conversion done: the rails' initial voltages, the cards' supplies, the Bluetooth node, the sleep clock. */
static void finish(struct conversions *c)
{
	held_at_init(c);
	for (size_t i = 0; i < c->cards.count; i++)
		card_supply(c, c->cards.items[i]);
	if (c->bluetooth)
		bluetooth_node(c);
	struct node *pwrseq = labelled(c, "wifi_pwrseq");

	if (pwrseq && c->sleep_clock) {
		static const char *const names[] = { "ext_clock" };

		prop_append(pwrseq, referring(c, "clocks", c->sleep_clock, NULL, 0));
		prop_append(pwrseq, strings_prop(c, "clock-names", names, 1));
	}
}

int conversions(struct translator *t)
{
	struct conversions c = { .t = t, .root = t->out };
	struct vec tables = { 0 };

	for (size_t i = 0; i < t->opp_tables.count; i++) {
		const struct built *b = t->opp_tables.items[i];

		child_append(t->out, opp_v2(&c, rule_arg(b->rule, 0), b->prop));
	}
	for (struct node *n = next_in_walk(t->out, t->out); n; n = next_in_walk(n, t->out))
		vec_push(t->arena, &tables, n);
	for (size_t i = 0; i < tables.count; i++) {
		speed_bins(&c, tables.items[i]);
		voltage_bins(&c, tables.items[i]);
	}
	for (struct node *n = t->out; n; n = next_in_walk(n, t->out)) {
		vec_push(t->arena, &c.nodes, n);
		for (size_t l = 0; l < n->nlabels; l++)
			remember(&c, n->labels[l], n);
	}
	for (size_t i = 0; i < t->built.count; i++)
		run(&c, t->built.items[i]);
	finish(&c);
	opp_ranges(&c);
	for (size_t i = 0; i < t->low_banks.count; i++) {
		const struct built *b = t->low_banks.items[i];
		const struct prop *pins = node_prop(b->fnode, "pinctrl-0");

		for (size_t r = 0; pins && r < pins->nrefs; r++)
			group_bank_1v8(&c, spelling(t, &pins->refs[r]), b->path);
	}
	measured_banks(&c);
	hosts_supply_banks(&c);
	return t->arena->failed ? DTCX2_NO_MEMORY : DTCX2_OK;
}
