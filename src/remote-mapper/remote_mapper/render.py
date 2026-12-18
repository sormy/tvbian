"""Every remote a vendor ships, in the form each kernel takes."""

from __future__ import annotations

from remote_mapper.keys import Protocol, Remote
from remote_mapper.tables import COMMAND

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


def key_tables(remotes: list[Remote]) -> str:
    """The vendor kernel's `ir_keyN` nodes, each command inverted as its driver reads it."""
    nodes: list[str] = []
    for remote in remotes:
        pairs = ", ".join(f"<{~k.command & COMMAND:#04x} {k.canonical}>" for k in remote.mapped())
        nodes.append(
            f"{remote.table.source} {{\n"
            f"\trockchip,usercode = <{remote.table.usercode:#06x}>;\n"
            f"\trockchip,key_table = {pairs};\n}};\n"
        )
    return "\n".join(nodes)
