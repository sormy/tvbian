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
AUD = b"\x00\x00\x00\x01\x09\x10"
IVF_HEADER = b"DKIF" + b"\x00\x00" + (32).to_bytes(2, "little") + bytes(24)


def ivf_frame(payload: bytes) -> bytes:
    return len(payload).to_bytes(4, "little") + bytes(8) + payload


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
            "h.264 cut at each delimiter": (
                "H264",
                AUD + b"sps" + AUD + b"p",
                [AUD + b"sps", AUD + b"p"],
            ),
            "ivf frames, whatever the fourcc": (
                "VP90",
                IVF_HEADER + ivf_frame(b"key") + ivf_frame(b"inter"),
                [b"key", b"inter"],
            ),
        }
        for name, (fourcc, stream, frames) in cases.items():
            with self.subTest(name):
                self.assertEqual(v4l2_drain.frames_of(stream, fourcc), frames)


if __name__ == "__main__":
    unittest.main()
