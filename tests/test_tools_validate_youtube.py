"""youtube.py's verdict on a measured play."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/validate"))
import youtube  # noqa: E402

SMOOTH = youtube.FRAME_RATE * youtube.PASS_SHARE


def window(flips: float, clock: float, irqs: float, paused: bool) -> youtube.Window:
    return youtube.Window(flips, 60.0, 0.0, clock, irqs, 0.5, 0, {"paused": paused})


class VerdictTest(unittest.TestCase):
    def test_verdicts(self) -> None:
        cases = [
            ("smooth", window(60.0, 1.0, 400.0, False), "pass"),
            ("at the share", window(SMOOTH, youtube.PASS_SHARE, 400.0, False), "pass"),
            ("few flips", window(SMOOTH - 0.1, 1.0, 400.0, False), "failed"),
            ("a slow clock", window(60.0, youtube.PASS_SHARE - 0.01, 400.0, False), "failed"),
            ("paused", window(60.0, 1.0, 400.0, True), "failed"),
            ("no engine", window(60.0, 1.0, 0.0, False), "failed"),
        ]
        for name, measured, expected in cases:
            with self.subTest(name):
                self.assertEqual(youtube.verdict(measured), expected)


if __name__ == "__main__":
    unittest.main()
