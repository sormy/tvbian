"""Apply a base's fixes to a tree written in its dialect: each `fix` line in bases/<base>.conf names
a node and a property its vendor omits, and every tree on that base gets it.

A node that carries the property already keeps it when the value agrees, and stops the build when
it does not; a fix that matches no node stops it too.

Usage: fixes.py <base> <tree.dts>   # the fixed tree on stdout
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dtcx import Base, Fix
from dts import INDENT, NAME, NODE_CLOSE, NODE_OPEN

STRING = re.compile(r'"([^"]+)"')


@dataclass
class Block:
    """A node's place in the text: its name, depth, and the lines of its own properties."""

    name: str
    depth: int
    props: dict[str, str] = field(default_factory=dict)  # name -> its statement on one line
    status: int | None = None  # the line of its status property

    def matches(self, fix: Fix) -> bool:
        compatible = self.props.get("compatible", "")
        return fix.node == self.name or fix.node in STRING.findall(compatible)


def value(statement: str) -> str:
    _, _, rest = statement.partition("=")
    return " ".join(rest.split()).rstrip(";").strip()


def fixed(text: str, fixes: list[Fix]) -> str:
    lines = text.split("\n")
    inserts: dict[int, list[str]] = {}
    applied: set[int] = set()
    stack: list[Block] = []
    statement: list[str] = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if statement:
            statement.append(stripped)
        elif opened := NODE_OPEN.match(stripped):
            stack.append(Block(opened.group(2), len(stack) + 1))
            continue
        elif stripped == NODE_CLOSE and stack:
            block = stack.pop()
            for n, fix in enumerate(fixes):
                if not block.matches(fix):
                    continue
                applied.add(n)
                written = block.props.get(fix.prop)
                if written is None:
                    at = i if block.status is None else block.status
                    inserts.setdefault(at, []).append(
                        f"{INDENT * block.depth}{fix.prop} = {fix.value};"
                    )
                elif value(written) != " ".join(fix.value.split()):
                    sys.exit(f"{block.name}: {fix.prop} is {value(written)}, the fix {fix.value}")
            continue
        elif stack and NAME.match(stripped) and line.startswith(INDENT * stack[-1].depth):
            statement = [stripped]
        if statement and stripped.split("/*")[0].rstrip().endswith(";"):
            joined = " ".join(statement)
            name = NAME.match(statement[0])
            if name:
                stack[-1].props[name.group(1)] = joined
                if name.group(1) == "status":
                    stack[-1].status = i - len(statement) + 1
            statement = []
    missing = [f"{f.node} {f.prop}" for n, f in enumerate(fixes) if n not in applied]
    if missing:
        sys.exit(f"fixes matching no node: {', '.join(missing)}")
    out: list[str] = []
    for i, line in enumerate(lines):
        out += inserts.get(i, [])
        out.append(line)
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply a base's fixes to a tree in its dialect.")
    parser.add_argument("base", help="the tree's base, whose bases/<base>.conf fixes to apply")
    parser.add_argument("tree", type=Path)
    args = parser.parse_args()
    sys.stdout.write(fixed(args.tree.read_text(), Base.load(args.base).fixes))


if __name__ == "__main__":
    main()
