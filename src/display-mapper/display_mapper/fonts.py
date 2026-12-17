"""Digit font tables in a binary, found without running it: ten entries that are the 7-segment
digits under some bit order. A table gives the segments' bits; which grid each digit goes to is
the driver's code, for a recipe or emulation to read."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from display_mapper.panel import DIGIT_COUNT, Unsolved, solve_digits

ENTRY = 4
TWO_SEGMENTS, THREE_OR_FOUR, SIX_SEGMENTS, SEVEN_SEGMENTS = 2, (3, 4), 6, 7


@dataclass(frozen=True)
class Layout:
    """How a table's entries sit: its stride, and where in each entry the segment byte is."""

    name: str
    stride: int
    width: int
    key: int | None


LAYOUTS = (
    Layout("bytes", stride=1, width=1, key=None),
    Layout("16-bit", stride=2, width=2, key=None),
    Layout("32-bit", stride=4, width=4, key=None),
    Layout("character, byte pairs", stride=2, width=1, key=0),
)


@dataclass(frozen=True)
class FontTable:
    offset: int
    layout: str
    segment_bits: tuple[int, ...]


def plausible(entries: list[int]) -> bool:
    """The cheap tests a digit font passes, before the full solve."""
    zero, one, seven, eight = entries[0], entries[1], entries[7], entries[8]
    return (
        one.bit_count() == TWO_SEGMENTS
        and seven.bit_count() in THREE_OR_FOUR
        and zero.bit_count() == SIX_SEGMENTS
        and eight.bit_count() >= SEVEN_SEGMENTS
        and not one & ~seven
        and not one & ~zero
        and not zero & ~eight
    )


def entry(data: bytes, offset: int, layout: Layout, digit: int) -> int | None:
    """A digit's segment value in the table at offset, or None where a pair's key is no digit."""
    start = offset + digit * layout.stride
    if layout.key is None:
        return int.from_bytes(data[start : start + layout.width], "little")
    if data[start + layout.key] not in (digit, ord("0") + digit):
        return None
    return data[start + 1]


def entries_at(data: bytes, offset: int, layout: Layout) -> list[int] | None:
    one, eight = entry(data, offset, layout, 1), entry(data, offset, layout, 8)
    if one is None or eight is None or one.bit_count() != TWO_SEGMENTS:
        return None
    if eight.bit_count() < SEVEN_SEGMENTS:
        return None
    entries = [entry(data, offset, layout, digit) for digit in range(DIGIT_COUNT)]
    return [value for value in entries if value is not None] if None not in entries else None


def font_tables(data: bytes) -> Iterator[FontTable]:
    shown = [(digit,) for digit in range(DIGIT_COUNT)]
    for layout in LAYOUTS:
        last = len(data) - DIGIT_COUNT * layout.stride
        for offset in range(0, last, layout.stride if layout.key is None else 1):
            entries = entries_at(data, offset, layout)
            if entries is None or not plausible(entries):
                continue
            frames = [value.to_bytes(ENTRY, "little") for value in entries]
            try:
                (digit,) = solve_digits(shown, frames, ENTRY)
            except Unsolved:
                continue
            yield FontTable(offset, layout.name, tuple(p.segment for p in digit))
