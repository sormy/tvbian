"""A call to a vendor function, written as Python: arithmetic and text over digits d0, d1..."""

from __future__ import annotations

import ast
import re
from collections.abc import Callable
from dataclasses import dataclass

from display_mapper.panel import Unsolved

DIGIT_NAME = re.compile(r"d(\d)")
OPERATORS: dict[type[ast.operator], Callable[[int, int], int]] = {
    ast.Add: int.__add__,
    ast.Sub: int.__sub__,
    ast.Mult: int.__mul__,
    ast.FloorDiv: int.__floordiv__,
    ast.Mod: int.__mod__,
}


@dataclass(frozen=True)
class Call:
    function: str
    arguments: tuple[ast.expr, ...]

    @staticmethod
    def parse(text: str) -> Call:
        try:
            tree = ast.parse(text, mode="eval").body
        except SyntaxError:
            raise Unsolved(f"not a call: {text}") from None
        if not isinstance(tree, ast.Call) or not isinstance(tree.func, ast.Name):
            raise Unsolved(f"not a call: {text}")
        return Call(tree.func.id, tuple(tree.args))

    def digit_count(self) -> int:
        names = {n.id for a in self.arguments for n in ast.walk(a) if isinstance(n, ast.Name)}
        places = sorted(int(m.group(1)) for n in names if (m := DIGIT_NAME.fullmatch(n)))
        if places != list(range(len(places))) or len(places) != len(names):
            raise Unsolved(f"{self.function}: digits are d0, d1, ... in order, and nothing else")
        return len(places)

    def values(self, digits: tuple[int, ...]) -> list[int | str]:
        return [evaluate(argument, digits) for argument in self.arguments]


def digit(node: ast.expr, digits: tuple[int, ...]) -> int | None:
    match = DIGIT_NAME.fullmatch(node.id) if isinstance(node, ast.Name) else None
    return digits[int(match.group(1))] if match and int(match.group(1)) < len(digits) else None


def evaluate(node: ast.expr, digits: tuple[int, ...]) -> int | str:
    """An argument's value: an integer, or text such as f"{d0}{d1}" for a char pointer."""
    if isinstance(node, ast.Constant) and isinstance(node.value, int | str):
        return node.value
    if (value := digit(node, digits)) is not None:
        return value
    if isinstance(node, ast.JoinedStr):
        return "".join(str(evaluate(part, digits)) for part in node.values)
    if isinstance(node, ast.FormattedValue) and node.format_spec is None:
        return evaluate(node.value, digits)
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = evaluate(node.left, digits), evaluate(node.right, digits)
        if isinstance(left, int) and isinstance(right, int):
            return OPERATORS[type(node.op)](left, right)
    raise Unsolved(f"not integer arithmetic or text over digits: {ast.unparse(node)}")
