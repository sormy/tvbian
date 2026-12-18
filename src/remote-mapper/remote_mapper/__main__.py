"""Every remote a TV box's stock firmware knows, as each kernel takes it.

remote-mapper scan <tree> [--keylayout <dir>]... [--layout <file>] [--key <label>]...
    [--usercode <code>]... [--keymaps <dir>]
remote-mapper map <tree> [--keylayout <dir>]... [--layout <file>] [--key <label>]...
    [--usercode <code>]... (--keymap rc-<board> --title <model> | --key-tables)

A label is <usercode>:<command>=KEY_<name>: a key the printed button names.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from remote_mapper.keys import LabelError, Remote, check_labels, labelled, remote
from remote_mapper.mainline import keymaps, matches
from remote_mapper.render import Conflict, key_tables, keymap
from remote_mapper.tables import TableError, layout, layouts, tables

GENERIC = "Generic.kl"


def label(text: str) -> tuple[tuple[int, int], str]:
    code, _, key = text.partition("=")
    usercode, _, command = code.partition(":")
    if not key or not command:
        raise argparse.ArgumentTypeError(f"{text}: give <usercode>:<command>=KEY_<name>")
    return (int(usercode, 0), int(command, 0)), key


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="remote-mapper", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, purpose in (("scan", "every remote and its keys"), ("map", "a kernel's keymap")):
        command = commands.add_parser(name, help=purpose)
        command.add_argument("tree", type=Path, help="the factory tree, decompiled")
        command.add_argument("--keylayout", type=Path, action="append", default=[])
        command.add_argument("--layout", type=Path, help="the IR device's own keylayout")
        command.add_argument("--key", type=label, action="append", default=[], help="a label")
        command.add_argument("--usercode", type=lambda t: int(t, 0), action="append")
        if name == "scan":
            command.add_argument("--keymaps", type=Path, help="mainline's rc/keymaps folder")
        else:
            command.add_argument("--keymap", help="rc-<board>: a mainline keymap")
            command.add_argument("--title", default="", help="the model, in the keymap's text")
            command.add_argument("--key-tables", action="store_true", help="vendor ir_keyN")
    return parser.parse_args()


def remotes(options: argparse.Namespace) -> list[Remote]:
    found = layouts(options.keylayout)
    chain = [layout(options.layout)] if options.layout else []
    if GENERIC in found:
        chain.append(layout(found[GENERIC]))
    every = [remote(table, chain) for table in tables(options.tree.read_text(), found)]
    labels: dict[tuple[int, int], str] = dict(options.key)
    check_labels(every, labels)
    wanted: list[int] | None = options.usercode
    return [
        labelled(each, labels)
        for each in every
        if each.keys and (wanted is None or each.table.usercode in wanted)
    ]


def scan(options: argparse.Namespace, every: list[Remote]) -> None:
    maps = keymaps(options.keymaps) if options.keymaps else {}
    for each in every:
        table = each.table
        print(
            f"{table.source}: usercode {table.usercode:#06x}, {each.protocol.name}, "
            f"{len(each.keys)} keys, {len(each.mapped())} canonical"
        )
        for key in each.keys:
            said = key.canonical or f"waits on its label ({key.meaning})"
            print(f"  {each.scancode(key.command):#08x} {key.vendor:24} {said}")
        for match in matches(each, maps):
            print(f"  mainline {match.name}: {match.shared} scancodes, {match.agreeing} same key")


def main() -> None:
    options = arguments()
    every = remotes(options)
    if not every:
        sys.exit("remote-mapper: no remote with keys; Allwinner's keys need --keylayout")
    if options.command == "scan":
        scan(options, every)
        return
    if options.key_tables:
        sys.stdout.write(key_tables(every))
    elif options.keymap:
        sys.stdout.write(keymap(options.keymap, options.title or options.keymap, every))
    else:
        sys.exit("remote-mapper: map needs --keymap rc-<board> or --key-tables")
    for each in every:
        for key in each.waiting():
            print(f"{each.table.source} {key.command:#04x}: {key.meaning} waits", file=sys.stderr)


def run() -> None:
    try:
        main()
    except (TableError, Conflict, LabelError) as error:
        sys.exit(f"remote-mapper: {error}")


if __name__ == "__main__":
    run()
