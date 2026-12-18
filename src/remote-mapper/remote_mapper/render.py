"""Every remote a vendor ships, in the form each kernel takes."""

from __future__ import annotations

import re

from remote_mapper.keys import Protocol, Remote
from remote_mapper.tables import COMMAND, ROCKCHIP_NODE, ROCKCHIP_PAIR, Vendor, linux_name, number

VENDOR_KEYS = 60
KEYMAP = """\
// SPDX-License-Identifier: GPL-2.0+

#include <media/rc-map.h>
#include <linux/module.h>

/*
 * Keymap for every remote the {title}'s stock firmware knows, each key as
 * its vendor table means it.
 */

static struct rc_map_table {ident}[] = {{
{entries}}};

static struct rc_map_list {ident}_map = {{
	.map = {{
		.scan     = {ident},
		.size     = ARRAY_SIZE({ident}),
		.rc_proto = {protocol},
		.name     = {macro},
	}}
}};

static int __init init_rc_map_{ident}(void)
{{
	return rc_map_register(&{ident}_map);
}}

static void __exit exit_rc_map_{ident}(void)
{{
	rc_map_unregister(&{ident}_map);
}}

module_init(init_rc_map_{ident})
module_exit(exit_rc_map_{ident})

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("{title} remote controller keytable");
"""


class Conflict(Exception):
    pass


def scancodes(remotes: list[Remote]) -> dict[int, str]:
    """Every canonical key by scancode; one scancode meaning two keys is refused."""
    found: dict[int, str] = {}
    for remote in remotes:
        for key in remote.mapped():
            scancode, canonical = remote.scancode(key.command), key.canonical or ""
            if found.setdefault(scancode, canonical) != canonical:
                raise Conflict(f"{scancode:#x} is {found[scancode]} and {canonical}")
    return found


def keymap(name: str, title: str, remotes: list[Remote]) -> str:
    """One NEC keymap: the decoder reports plain and extended frames alike, whichever it names."""
    scancodes(remotes)
    ident = name.removeprefix("rc-").replace("-", "_")
    protocol = Protocol.NEC if any(r.protocol is Protocol.NEC for r in remotes) else Protocol.NECX
    lines: list[str] = []
    for remote in remotes:
        lines.append(f"\t/* {remote.table.source}, {remote.protocol.name} */\n")
        lines += [
            f"\t{{ {remote.scancode(key.command):#06x}, {key.canonical} }},\n"
            for key in remote.mapped()
        ]
    return KEYMAP.format(
        title=title,
        ident=ident,
        entries="".join(lines),
        protocol=protocol.value,
        macro=f"RC_MAP_{ident.upper()}",
    )


def normalized(tree: str, remotes: list[Remote]) -> tuple[str, int]:
    """A tree's `ir_keyN` pairs given their canonical keys, in place, and how many changed.

    A pair changes only where it still holds stock's key: a key chosen by its label stays.
    """
    stock = {
        (r.table.source, k.command): k
        for r in remotes
        if r.table.vendor is Vendor.ROCKCHIP
        for k in r.keys
    }
    changed = 0

    def node(found: re.Match[str]) -> str:
        name = found.group(1)

        def pair(item: re.Match[str]) -> str:
            nonlocal changed
            key = stock.get((name, ~number(item.group(1)) & COMMAND))
            held = item.group(2)
            if (
                not key
                or not key.canonical
                or held == key.canonical
                or linux_name(held) != key.vendor
            ):
                return item.group(0)
            changed += 1
            return f"<{item.group(1)} {key.canonical}>"

        return ROCKCHIP_PAIR.sub(pair, found.group(0))

    return ROCKCHIP_NODE.sub(node, tree), changed


def key_tables(remotes: list[Remote]) -> str:
    """Rockchip's vendor kernel's `ir_keyN` nodes, stock's with canonical keys.

    Its driver reads each command inverted, and at most `MAX_NUM_KEYS` (60) keys a table, unchecked:
    more overrun the next table. A key with no canonical one keeps stock's: a key left out is dead.
    """
    nodes: list[str] = []
    for remote in remotes:
        if remote.table.vendor is not Vendor.ROCKCHIP:
            raise Conflict(f"{remote.table.source}: only Rockchip's vendor kernel takes ir_keyN")
        if len(remote.table.keys) > VENDOR_KEYS:
            raise Conflict(
                f"{remote.table.source}: {len(remote.table.keys)} keys, the driver holds 60"
            )
        pairs = ", ".join(
            f"<{~k.command & COMMAND:#04x} {k.canonical or k.vendor}>" for k in remote.keys
        )
        nodes.append(
            f"{remote.table.source} {{\n"
            f"\trockchip,usercode = <{remote.table.usercode:#06x}>;\n"
            f"\trockchip,key_table = {pairs};\n}};\n"
        )
    return "\n".join(nodes)
