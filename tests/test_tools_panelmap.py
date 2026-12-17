"""tools/panelmap/panel.py: a panel's map solved from display-RAM frames, written as a tree node."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/panelmap"))
from panel import (  # noqa: E402
    FONT,
    SEGMENTS,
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

# Four digits on segments 7-4, segments a-g on grids 0-6: one byte of two per grid used.
TRANSPOSED = tuple(tuple(Position(grid, 7 - place) for grid in range(7)) for place in range(4))
# Four digits on grids 1-4, a vendor's segment order per grid: one byte per grid.
DIRECT = tuple(
    tuple(Position(grid, segment) for segment in (3, 1, 2, 6, 4, 5, 0)) for grid in (4, 3, 2, 1)
)
COLON = Position(4, 3)


def ram(lit: set[Position], per_grid: int, grids: int = 7) -> bytes:
    memory = bytearray(grids * per_grid)
    for position in lit:
        memory[position.grid * per_grid + position.segment // 8] |= 1 << position.segment % 8
    return bytes(memory)


def draw(
    digits: tuple[tuple[Position, ...], ...],
    shown: tuple[int, ...],
    per_grid: int,
    font: tuple[str, ...] = FONT,
) -> bytes:
    lit = {
        digit[SEGMENTS.index(segment)]
        for digit, value in zip(digits, shown)
        for segment in font[value]
    }
    return ram(lit, per_grid)


class SolveDigits(unittest.TestCase):
    def test_recovers_each_layout(self) -> None:
        seven_with_f = tuple(f + "f" if value == 7 else f for value, f in enumerate(FONT))
        cases = [
            ("transposed, two bytes a grid", TRANSPOSED, 2, FONT),
            ("direct, one byte a grid", DIRECT, 1, FONT),
            ("a font whose 7 lights f", TRANSPOSED, 2, seven_with_f),
        ]
        for name, digits, per_grid, font in cases:
            with self.subTest(name):
                shown = digit_frames(len(digits))
                frames = [draw(digits, s, per_grid, font) for s in shown]
                self.assertEqual(solve_digits(shown, frames, per_grid), digits)

    def test_refuses_frames_that_do_not_tell_positions_apart(self) -> None:
        shown = [(value,) * 4 for value in range(10)]
        frames = [draw(TRANSPOSED, s, 2) for s in shown]
        with self.assertRaisesRegex(Unsolved, "digit 0 segment a: 4 RAM bits match"):
            solve_digits(shown, frames, 2)

    def test_refuses_a_segment_no_bit_follows(self) -> None:
        shown = digit_frames(4)
        frames = [draw(TRANSPOSED, s, 2) for s in shown]
        frames[3] = bytes(len(frames[3]))
        with self.assertRaisesRegex(Unsolved, "0 RAM bits match"):
            solve_digits(shown, frames, 2)

    def test_every_position_sees_every_digit(self) -> None:
        for place in range(8):
            with self.subTest(place=place):
                self.assertEqual({s[place] for s in digit_frames(8)}, set(range(10)))


class Icons(unittest.TestCase):
    def test_a_call_s_new_bits_outside_the_digits(self) -> None:
        digits = {p for digit in TRANSPOSED for p in digit}
        before = ram({Position(0, 3)}, 2)
        after = ram({Position(0, 3), COLON, Position(2, 7)}, 2)
        self.assertEqual(icon_positions("colon", before, after, 2, digits), [Led("colon", COLON)])

    def test_nothing_new_is_no_icon(self) -> None:
        self.assertEqual(icon_positions("usb", ram(set(), 2), ram(set(), 2), 2, set()), [])


class Layout(unittest.TestCase):
    def test_bytes_per_grid_from_the_first_known_compatible(self) -> None:
        cases = [(["wxicore,aip1628", "titanmec,tm1628"], 2), (["fdhisi,fd6551"], 1)]
        for compatible, expected in cases:
            with self.subTest(compatible=compatible):
                self.assertEqual(bytes_per_grid(compatible), expected)

    def test_refuses_an_unknown_controller(self) -> None:
        with self.assertRaisesRegex(Unsolved, "no RAM layout known for acme,x1"):
            bytes_per_grid(["acme,x1"])


class Render(unittest.TestCase):
    def test_a_node_the_tm16xx_binding_takes(self) -> None:
        leds = (Led("wlan", Position(3, 3)), Led("colon", COLON), Led("wlan", Position(2, 3)))
        text = render(["wxicore,aip1628", "titanmec,tm1628"], PanelMap(TRANSPOSED[:1], leds))
        self.assertEqual(
            text,
            """display {
\tcompatible = "wxicore,aip1628", "titanmec,tm1628";

\tdigits {
\t\t#address-cells = <1>;
\t\t#size-cells = <0>;

\t\tdigit@0 {
\t\t\treg = <0>;
\t\t\tsegments = <0 7>, <1 7>, <2 7>, <3 7>, <4 7>, <5 7>, <6 7>;
\t\t};
\t};

\tleds {
\t\t#address-cells = <2>;
\t\t#size-cells = <0>;

\t\tled@2,3 {
\t\t\treg = <2 3>;
\t\t\tfunction = "wlan";
\t\t};

\t\tled@3,3 {
\t\t\treg = <3 3>;
\t\t\tfunction = "wlan";
\t\t\tfunction-enumerator = <1>;
\t\t};

\t\tled@4,3 {
\t\t\treg = <4 3>;
\t\t\tfunction = "colon";
\t\t};
\t};
};
""",
        )


if __name__ == "__main__":
    unittest.main()
