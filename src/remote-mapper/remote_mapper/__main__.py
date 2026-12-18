"""Every remote a TV box's stock firmware knows, as each kernel takes it.

remote-mapper layouts <image> <folder>    every key layout in a stock eMMC image, raw or xz
remote-mapper scan <tree> [--keylayout <dir>]... [--layout <file>] [--key <label>]...
    [--usercode <code>]... [--keymaps <dir>]
remote-mapper map <tree> [--keylayout <dir>]... [--layout <file>] [--key <label>]...
    [--usercode <code>]... (--keymap rc-<board> --title <model> | --key-tables | --normalize <dts>)

A label is <usercode>:<command>=KEY_<name>: a key the printed button names.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from remote_mapper.extract import ExtractError, extract
from remote_mapper.keys import LabelError, Remote, check_labels, labelled, remote
from remote_mapper.mainline import keymaps, matches
from remote_mapper.render import Conflict, key_tables, keymap, normalized
from remote_mapper.tables import TableError, device_layout, layout, layouts, tables

GENERIC = "Generic.kl"
POWER = "KEY_POWER"


def label(text: str) -> tuple[tuple[int, int], str]:
    code, _, key = text.partition("=")
    usercode, _, command = code.partition(":")
    if not key or not command:
        raise argparse.ArgumentTypeError(f"{text}: give <usercode>:<command>=KEY_<name>")
    return (int(usercode, 0), int(command, 0)), key


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="remote-mapper", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    copy = commands.add_parser("layouts", help="copy a stock image's key layouts out")
    copy.add_argument("image", type=Path)
    copy.add_argument("folder", type=Path)
    for name, purpose in (("scan", "every remote and its keys"), ("map", "a kernel's keymap")):
        command = commands.add_parser(name, help=purpose)
        command.add_argument("tree", type=Path, help="the factory tree, decompiled")
        command.add_argument("--keylayout", type=Path, action="append", default=[])
        command.add_argument(
            "--layout", type=Path, help="the IR device's layout, if not the tree's"
        )
        command.add_argument("--key", type=label, action="append", default=[], help="a label")
        command.add_argument("--usercode", type=lambda t: int(t, 0), action="append")
        if name == "scan":
            command.add_argument("--keymaps", type=Path, help="mainline's rc/keymaps folder")
        else:
            command.add_argument("--keymap", help="rc-<board>: a mainline keymap")
            command.add_argument("--title", default="", help="the model, in the keymap's text")
            command.add_argument("--key-tables", action="store_true", help="vendor ir_keyN")
            command.add_argument("--normalize", type=Path, help="a tree whose ir_keyN to rewrite")
    return parser.parse_args()


def all_remotes(options: argparse.Namespace) -> list[Remote]:
    """Every stock table read, each key's meaning through the layouts; none dropped or labelled."""
    found = layouts(options.keylayout)
    tree = options.tree.read_text()
    named = device_layout(tree)
    own: Path | None = options.layout or (found.get(named) if named else None)
    chain = [layout(path) for path in (own, found.get(GENERIC)) if path]
    used = [own or f"no {named or 'device layout'}", found.get(GENERIC, f"no {GENERIC}")]
    print("layouts:", *used, file=sys.stderr)
    return [remote(table, chain) for table in tables(tree, found)]


def remotes(options: argparse.Namespace) -> list[Remote]:
    """The remotes to write: the first table for a usercode, labels applied."""
    every = all_remotes(options)
    labels: dict[tuple[int, int], str] = dict(options.key)
    check_labels(every, labels)
    wanted: list[int] | None = options.usercode
    first: dict[int, Remote] = {}
    for each in every:
        if not each.keys or (wanted is not None and each.table.usercode not in wanted):
            continue
        earlier = first.setdefault(each.table.usercode, each)
        if earlier is not each:
            print(
                f"{each.table.source}: {earlier.table.source}'s usercode, read first",
                file=sys.stderr,
            )
    return [labelled(each, labels) for each in first.values()]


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
        for key in each.shadowed:
            print(f"  {each.scancode(key.command):#08x} {key.vendor:24} shadowed by the first")
        for match in matches(each, maps):
            print(f"  mainline {match.name}: {match.shared} scancodes, {match.agreeing} same key")


def layouts_out(image: Path, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    found = extract(image, folder)
    for filesystem, copied in found:
        print(f"{filesystem.offset:#x} {filesystem.volume or '?'}: {copied} layouts")
    if not any(copied for _, copied in found):
        sys.exit("remote-mapper: no key layout; a sparse image (super.fex) needs simg2img first")


def main() -> None:
    options = arguments()
    if options.command == "layouts":
        layouts_out(options.image, options.folder)
        return
    if options.command == "map" and options.normalize:
        text, changed = normalized(options.normalize.read_text(), all_remotes(options))
        sys.stdout.write(text)
        print(f"{changed} keys made canonical", file=sys.stderr)
        return
    every = remotes(options)
    if not every:
        sys.exit("remote-mapper: no remote with keys; Allwinner's keys need --keylayout")
    if options.command == "scan":
        scan(options, every)
        return
    if options.key_tables:
        sys.stdout.write(key_tables(every))
        power = sum(k.canonical == POWER for each in every for k in each.keys)
        print(f"{power} power keys: the vendor PWM wakes on 10, 16 on PWM v4", file=sys.stderr)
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
    except (TableError, Conflict, LabelError, ExtractError) as error:
        sys.exit(f"remote-mapper: {error}")


if __name__ == "__main__":
    run()
