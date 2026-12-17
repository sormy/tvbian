"""display_mapper.fonts: digit font tables found in a binary's bytes, under any bit order."""

from __future__ import annotations

import unittest

from display_mapper.fonts import FontTable, font_tables
from display_mapper.panel import FONT, SEGMENTS

STANDARD = (0, 1, 2, 3, 4, 5, 6)
REORDERED = (3, 1, 2, 6, 4, 5, 0)
PADDING = b"\x11" * 8


def font(bits: tuple[int, ...]) -> list[int]:
    return [sum(1 << bits[SEGMENTS.index(s)] for s in digit) for digit in FONT]


class FontTables(unittest.TestCase):
    def test_each_layout_and_bit_order(self) -> None:
        pairs = b"".join(bytes([ord("0") + d, v]) for d, v in enumerate(font(STANDARD)))
        cases = [
            ("bytes", bytes(font(REORDERED)), REORDERED),
            ("16-bit", b"".join(v.to_bytes(2, "little") for v in font(STANDARD)), STANDARD),
            ("32-bit", b"".join(v.to_bytes(4, "little") for v in font(STANDARD)), STANDARD),
            ("character, byte pairs", pairs, STANDARD),
        ]
        for layout, table, bits in cases:
            with self.subTest(layout):
                found = list(font_tables(PADDING + table + PADDING))
                self.assertIn(FontTable(len(PADDING), layout, bits), found)

    def test_ten_bytes_that_are_no_font(self) -> None:
        near_miss = bytearray(font(STANDARD))
        near_miss[3] = 0x7F
        self.assertEqual(list(font_tables(PADDING + bytes(near_miss) + PADDING)), [])


if __name__ == "__main__":
    unittest.main()
