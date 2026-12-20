"""Apply a base's fixes to a tree written in its dialect: each `fix` line in bases/<base>.conf names
a node and a property its vendor omits, or writes wrong, and every tree on that base gets it.

A node that carries the property already keeps it when the value agrees; a fix written `over` the
vendor's value replaces exactly that value. Any other value stops the build, and so does a fix that
matches no node.

Usage: fixes.py <base> <tree.dts>   # the fixed tree on stdout
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dtxpy import Base, Fix
from dts import INDENT, NAME, NODE_CLOSE, NODE_OPEN

STRING = re.compile(r'"([^"]+)"')


@dataclass
class Block:
    """A node's place in the text: its name, depth, and the lines of its own properties."""

    name: str
    depth: int
    props: dict[str, Statement] = field(default_factory=dict)
    status: int | None = None  # the line of its status property

    def matches(self, fix: Fix) -> bool:
        compatible = self.props.get("compatible")
        written = STRING.findall(compatible.text) if compatible else []
        return fix.node == self.name or fix.node in written


@dataclass
class Statement:
    """A property as written: on one line, and the lines it spans."""

    text: str
    first: int
    last: int


def value(statement: str) -> str:
    _, _, rest = statement.partition("=")
    return normal(rest.rstrip().rstrip(";"))


def normal(text: str) -> str:
    return " ".join(text.split())


def fixed(text: str, fixes: list[Fix]) -> str:
    lines = text.split("\n")
    inserts: dict[int, list[str]] = {}
    replaced: dict[int, int] = {}  # first line -> last line, written over by the insert at first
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
                line = f"{INDENT * block.depth}{fix.prop} = {fix.value};"
                if written is None:
                    inserts.setdefault(i if block.status is None else block.status, []).append(line)
                elif value(written.text) == normal(fix.value):
                    continue
                elif fix.over and value(written.text) == normal(fix.over):
                    inserts.setdefault(written.first, []).append(line)
                    replaced[written.first] = written.last
                else:
                    sys.exit(
                        f"{block.name}: {fix.prop} is {value(written.text)}, the fix {fix.value}"
                    )
            continue
        elif stack and NAME.match(stripped) and line.startswith(INDENT * stack[-1].depth):
            statement = [stripped]
        if statement and stripped.split("/*")[0].rstrip().endswith(";"):
            first = i - len(statement) + 1
            name = NAME.match(statement[0])
            if name:
                stack[-1].props[name.group(1)] = Statement(" ".join(statement), first, i)
                if name.group(1) == "status":
                    stack[-1].status = first
            statement = []
    missing = [f"{f.node} {f.prop}" for n, f in enumerate(fixes) if n not in applied]
    if missing:
        sys.exit(f"fixes matching no node: {', '.join(missing)}")
    out: list[str] = []
    skip_to = -1
    for i, line in enumerate(lines):
        out += inserts.get(i, [])
        skip_to = replaced.get(i, skip_to)
        if i > skip_to:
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
