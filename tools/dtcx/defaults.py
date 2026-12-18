"""A target's defaults: what every board on it has been given, learned from their patches, written
into each tree for it, translated or not, so a board's patch holds only what is its own. A board
whose patch says otherwise overrides a default; a tree with no such node, or no node a default's
value names, skips it. The format is in README.md.

Usage: defaults.py [--sdio sdio.conf] <target> <tree.dts>   # the tree with its defaults, on stdout
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Collection
from pathlib import Path

from dtcx import DROP, Default, sdio_ids
from dts import Node, Prop, Source, compatibles, walk

PATH_LABEL = ":/"  # label:/path, a node named by its path that carries that label


def targets(root: Node, node: str) -> list[Node]:
    nodes = [n for _, n in walk(root)]
    if node.startswith("&"):
        return [n for n in nodes if node[1:] in n.labels]
    label, at, path = node.partition(PATH_LABEL)
    if at:
        found = targets(root, f"/{path}")
        for n in found:
            if label not in n.labels:
                n.labels.append(label)
        return found
    if not node.startswith("/"):
        return [n for n in nodes if node == n.name or node in compatibles(n)]
    if node == "/":
        return [root]
    parent_path, _, name = node.rpartition("/")
    parent = root if not parent_path else dict(walk(root)).get(parent_path)
    if parent is None:
        return []
    child = next((c for c in parent.children if c.name == name), None)
    if child is None:
        child = Node(name)
        parent.children.append(child)
    return [child]


def defaulted(root: Node, defaults: list[Default], sdio: Collection[str] = ()) -> None:
    """sdio: the SDIO IDs of the box's radio, which pick the defaults keyed by one."""
    for default in defaults:
        labels = {label for _, n in walk(root) for label in n.labels}
        if not labels.issuperset(default.labels) or (default.sdio and default.sdio not in sdio):
            continue
        prop = Prop.of(default.prop, default.value)
        for node in targets(root, default.node):
            at = next((i for i, p in enumerate(node.props) if p.name == default.prop), None)
            if default.value == DROP:
                node.props = [p for p in node.props if p.name != default.prop]
            elif at is None:
                node.props.append(prop)
            else:
                node.props[at] = prop


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a target's defaults into a tree.")
    parser.add_argument("target")
    parser.add_argument("tree", type=Path)
    parser.add_argument(
        "--sdio", type=Path, help="the board's sdio.conf: its radio's SDIO IDs, which pick defaults"
    )
    args = parser.parse_args()
    source = Source.parse(args.tree.read_text())
    defaulted(source.root, Default.load(args.target), sdio_ids(args.sdio) if args.sdio else [])
    sys.stdout.write(source.render())


if __name__ == "__main__":
    main()
