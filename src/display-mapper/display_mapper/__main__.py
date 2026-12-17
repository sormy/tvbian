"""Extract a front panel's map from its vendor driver and write it as a tm16xx tree node.

The vendor's own drawing function runs under emulation: each call draws known digits into its
display RAM, and the bits each digit's segments light give their <grid segment> pairs. An icon
is a call that lights it, or a pair read elsewhere.

  Usage: display-mapper <vmlinux|module.ko|program> --ram <symbol>[:<bytes>]
             --compatible <name> [--compatible <name>]...
             --digits '<function>(<expression of d0, d1, ...>, ...)'
             [--icon <function>=<call>|<grid>,<segment>]... [--follow <regex>]

  Example: display-mapper vmlinux --ram Led_Buffer --compatible wxicore,aip1628 \\
             --compatible titanmec,tm1628 --digits 'Led_Time_Display(d0*10+d1, d2*10+d3)' \\
             --icon usb='usb_led_switch(1)' --icon colon='MDrv_Test(2)'
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from display_mapper.emulate import EmulationError, Image, Machine, stubbed
from display_mapper.panel import (
    Led,
    PanelMap,
    Position,
    Unsolved,
    bytes_per_grid,
    digit_frames,
    icon_positions,
    render,
    solve_digits,
)

DIGIT_NAME = re.compile(r"d(\d)")
ICON_CALLS = 100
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

    def values(self, digits: tuple[int, ...]) -> list[int]:
        return [evaluate(argument, digits) for argument in self.arguments]


def evaluate(node: ast.expr, digits: tuple[int, ...]) -> int:
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    match = DIGIT_NAME.fullmatch(node.id) if isinstance(node, ast.Name) else None
    if match and int(match.group(1)) < len(digits):
        return digits[int(match.group(1))]
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](evaluate(node.left, digits), evaluate(node.right, digits))
    raise Unsolved(f"not integer arithmetic over digits: {ast.unparse(node)}")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("binary", type=Path)
    parser.add_argument("--ram", required=True, help="display RAM symbol[:bytes]")
    parser.add_argument("--compatible", action="append", required=True)
    parser.add_argument("--digits", required=True, help="the call that draws d0, d1, ...")
    parser.add_argument("--icon", action="append", default=[], help="function=call|grid,segment")
    parser.add_argument("--follow", default="", help="functions that run, not return 0 (regex)")
    return parser.parse_args()


class Mapper:
    """One binary's driver: its display RAM, the chip's layout and the functions let run."""

    def __init__(self, image: Image, ram: str, compatible: list[str], follow: str) -> None:
        self.image = image
        self.follow = follow
        self.per_grid = bytes_per_grid(compatible)
        name, _, size = ram.partition(":")
        self.ram = (name, int(size, 0) if size else image.symbol(name).size)
        if not self.ram[1]:
            raise Unsolved(f"{name} has no size: give it as {name}:<bytes>")

    def machine(self, function: str) -> Machine:
        """A fresh run where only the called function and those --follow names execute."""
        escaped = re.escape(function)
        running = re.compile(f"{escaped}|{self.follow}" if self.follow else escaped)
        return Machine(self.image, stubbed(self.image, running))

    def digits(self, draw: Call) -> tuple[tuple[Position, ...], ...]:
        shown = digit_frames(draw.digit_count())
        frames: list[bytes] = []
        for digits_shown in shown:
            machine = self.machine(draw.function)
            machine.call(draw.function, draw.values(digits_shown))
            frames.append(machine.read(*self.ram))
        return solve_digits(shown, frames, self.per_grid)

    def icon(self, text: str, digits: set[Position]) -> list[Led]:
        """An icon's LEDs: a pair as given, or what its call lights, repeated as a timer is."""
        function, _, source = text.partition("=")
        if not function or not source:
            raise Unsolved(f"--icon {text}: give <function>=<call> or <function>=<grid>,<segment>")
        if re.fullmatch(r"\d+,\d+", source):
            grid, segment = (int(n) for n in source.split(","))
            return [Led(function, Position(grid, segment))]
        call = Call.parse(source)
        machine = self.machine(call.function)
        before = self.image.read(*self.ram)
        for _ in range(ICON_CALLS):
            machine.call(call.function, call.values(()))
            after = machine.read(*self.ram)
            lit = icon_positions(function, before, after, self.per_grid, digits)
            if lit:
                return lit
        raise Unsolved(f"{function}: {ICON_CALLS} calls of {source} lit no bit outside the digits")


def main() -> None:
    options = arguments()
    mapper = Mapper(Image(options.binary), options.ram, options.compatible, options.follow)
    digits = mapper.digits(Call.parse(options.digits))
    used = {position for digit in digits for position in digit}
    leds = [led for text in options.icon for led in mapper.icon(text, used)]
    sys.stdout.write(render(options.compatible, PanelMap(digits, tuple(leds))))


def run() -> None:
    try:
        main()
    except (Unsolved, EmulationError) as error:
        sys.exit(f"display-mapper: {error}")


if __name__ == "__main__":
    run()
