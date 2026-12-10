"""tools/validate/tiles.py: the marker's pixels counted in a neighbour's bytes."""

from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/validate"))
import tiles  # noqa: E402


class MarkerWordsTest(unittest.TestCase):
    def test_counted_whatever_the_x_byte(self) -> None:
        for words, expected in [
            ([0, 0, 0], 0),
            ([0xFF123456, 0x00123456, 0], 2),
            ([0xFF123457, 0x12345600], 0),
        ]:
            with self.subTest(words=words):
                data = struct.pack(f"<{len(words)}I", *words)
                self.assertEqual(tiles.marker_words(data), expected)


if __name__ == "__main__":
    unittest.main()
