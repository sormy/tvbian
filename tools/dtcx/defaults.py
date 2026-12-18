"""A target's defaults: what every board on it has been given, learned from their patches, written
into its translated trees so a board's patch holds only what is its own. A board whose patch says
otherwise overrides a default; a tree with no such node, or no node a default's value names, skips
it. The format is in README.md.
"""

from __future__ import annotations

from dtcx import DROP, Default
from dts import Node, Prop, compatibles, walk


def targets(root: Node, node: str) -> list[Node]:
    nodes = [n for _, n in walk(root)]
    if node.startswith("&"):
        return [n for n in nodes if node[1:] in n.labels]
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


def defaulted(root: Node, defaults: list[Default]) -> None:
    labels = {label for _, n in walk(root) for label in n.labels}
    for default in defaults:
        if not labels.issuperset(default.labels):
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
