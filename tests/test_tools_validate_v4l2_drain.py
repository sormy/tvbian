"""tools/validate/v4l2_drain.py: a stream cut into the frames a stateful decoder is sent."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/validate"))
import v4l2_drain  # noqa: E402

JPEG = b"\xff\xd8" + b"a" * 5 + b"\xff\xd9"
VOL = b"\x00\x00\x01\xb0\x01\x00\x00\x01\x20vol"
VOP = b"\x00\x00\x01\xb6"


class FramesOf(unittest.TestCase):
    def test_each_frame_once(self) -> None:
        cases = {
            "one jpeg": ("MJPG", JPEG, [JPEG]),
            "jpegs back to back": ("MJPG", JPEG * 3, [JPEG] * 3),
            "headers ride with the first vop": (
                "MPG4",
                VOL + VOP + b"p1" + VOP + b"p2",
                [VOL + VOP + b"p1", VOP + b"p2"],
            ),
            "a stream of one vop": ("MPG4", VOP + b"p", [VOP + b"p"]),
        }
        for name, (fourcc, stream, frames) in cases.items():
            with self.subTest(name):
                self.assertEqual(v4l2_drain.frames_of(stream, fourcc), frames)


if __name__ == "__main__":
    unittest.main()
