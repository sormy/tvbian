"""A front panel's map, solved from display-RAM frames and written as a tm16xx tree node.

A frame is the controller's display RAM after the vendor drew known digits. Each RAM bit is one
<grid segment> pair; the bit that is lit exactly when a digit's segment is lit is that segment.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

SEGMENTS = "abcdefg"
DIGIT_COUNT = 10
# Lit segments per digit. Fonts differ only in 6's a, 7's f and 9's d, so those are not compared.
FONT = ("abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")
FONT_VARIANTS = {(6, "a"), (7, "f"), (9, "d")}


@dataclass(frozen=True)
class Chip:
    """A controller's display RAM: bytes per grid, and the command writing its first byte."""

    bytes_per_grid: int
    first_command: int
    command_step: int

    def ram(self, writes: Sequence[tuple[int, int]]) -> bytes:
        """Display RAM after a driver's (command, byte) writes, the last write to an address won."""
        memory = bytearray(GRIDS * self.bytes_per_grid)
        for command, value in writes:
            index, rest = divmod(command - self.first_command, self.command_step)
            if rest or not 0 <= index < len(memory):
                raise Unsolved(f"command {command:#x} is no display address")
            memory[index] = value & 0xFF
        return bytes(memory)


GRIDS = 8
TM1628 = Chip(bytes_per_grid=2, first_command=0xC0, command_step=1)
TM1650 = Chip(bytes_per_grid=1, first_command=0x68, command_step=2)
FD655 = Chip(bytes_per_grid=1, first_command=0x66, command_step=2)
HBS658 = Chip(bytes_per_grid=1, first_command=0xC0, command_step=2)
CHIPS = {
    "fdhisi,fd620": TM1628,
    "fdhisi,fd628": TM1628,
    "princeton,pt6964": TM1628,
    "titanmec,tm1618": TM1628,
    "titanmec,tm1620": TM1628,
    "titanmec,tm1628": TM1628,
    "titanmec,tm1638": TM1628,
    "wxicore,aip1618": TM1628,
    "wxicore,aip1628": TM1628,
    "fdhisi,fd650": TM1650,
    "titanmec,tm1650": TM1650,
    "wxicore,aip650": TM1650,
    "fdhisi,fd655": FD655,
    "fdhisi,fd6551": FD655,
    "winrise,hbs658": HBS658,
}
BITS = 8


@dataclass(frozen=True, order=True)
class Position:
    grid: int
    segment: int


@dataclass(frozen=True)
class Led:
    function: str
    position: Position


@dataclass(frozen=True)
class PanelMap:
    digits: tuple[tuple[Position, ...], ...]
    leds: tuple[Led, ...]


class Unsolved(Exception):
    pass


def chip(compatible: Sequence[str]) -> Chip:
    for name in compatible:
        if name in CHIPS:
            return CHIPS[name]
    raise Unsolved(f"no display RAM layout known for {', '.join(compatible)}")


def digit_frames(count: int) -> list[tuple[int, ...]]:
    """Digits to draw, one tuple a frame: every position sees every digit, each at its own time."""
    return [
        tuple((frame + place) % DIGIT_COUNT for place in range(count))
        for frame in range(DIGIT_COUNT)
    ]


def lit_positions(ram: bytes, per_grid: int) -> set[Position]:
    return {
        Position(index // per_grid, BITS * (index % per_grid) + bit)
        for index, byte in enumerate(ram)
        for bit in range(BITS)
        if byte >> bit & 1
    }


def solve_digits(
    shown: Sequence[tuple[int, ...]], frames: Sequence[bytes], per_grid: int
) -> tuple[tuple[Position, ...], ...]:
    lit = [lit_positions(ram, per_grid) for ram in frames]
    candidates: set[Position] = set[Position]().union(*lit)
    digits: list[tuple[Position, ...]] = []
    for place in range(len(shown[0])):
        segments: list[Position] = []
        for segment in SEGMENTS:
            expected = [
                (segment in FONT[digits_shown[place]], index)
                for index, digits_shown in enumerate(shown)
                if (digits_shown[place], segment) not in FONT_VARIANTS
            ]
            found = [
                position
                for position in sorted(candidates)
                if all((position in lit[index]) == on for on, index in expected)
            ]
            if len(found) != 1:
                raise Unsolved(f"digit {place} segment {segment}: {len(found)} RAM bits match")
            segments.append(found[0])
        digits.append(tuple(segments))
    used = [position for digit in digits for position in digit]
    if len(set(used)) != len(used):
        raise Unsolved("one RAM bit matched two segments")
    return tuple(digits)


def icon_positions(
    function: str, before: bytes, after: bytes, per_grid: int, digits: set[Position]
) -> list[Led]:
    lit = lit_positions(after, per_grid) - lit_positions(before, per_grid) - digits
    return [Led(function, position) for position in sorted(lit)]


def render(compatible: Sequence[str], panel: PanelMap) -> str:
    names = ", ".join(f'"{name}"' for name in compatible)
    lines = ["display {", f"\tcompatible = {names};", "", "\tdigits {"]
    lines += ["\t\t#address-cells = <1>;", "\t\t#size-cells = <0>;"]
    for place, digit in enumerate(panel.digits):
        cells = ", ".join(f"<{p.grid} {p.segment}>" for p in digit)
        lines += ["", f"\t\tdigit@{place:x} {{", f"\t\t\treg = <{place}>;"]
        lines += [f"\t\t\tsegments = {cells};", "\t\t};"]
    lines += ["\t};"]
    if panel.leds:
        lines += ["", "\tleds {", "\t\t#address-cells = <2>;", "\t\t#size-cells = <0>;"]
        seen: dict[str, int] = {}
        for led in sorted(panel.leds, key=lambda led: led.position):
            p = led.position
            lines += [
                "",
                f"\t\tled@{p.grid:x},{p.segment:x} {{",
                f"\t\t\treg = <{p.grid} {p.segment}>;",
            ]
            lines += [f'\t\t\tfunction = "{led.function}";']
            if led.function in seen:
                lines += [f"\t\t\tfunction-enumerator = <{seen[led.function]}>;"]
            seen[led.function] = seen.get(led.function, 0) + 1
            lines += ["\t\t};"]
        lines += ["\t};"]
    return "\n".join([*lines, "};", ""])
