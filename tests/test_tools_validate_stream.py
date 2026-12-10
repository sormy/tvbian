"""tools/validate/stream.py: Moonlight's session figures and Sunshine's lines that a stream suffered."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/validate"))
import stream  # noqa: E402

STATS = """00:00:01 - SDL Info (0): Waiting for IDR frame
00:00:01 - SDL Info (0): Waiting for IDR frame
Global video stats
------------------
Incoming frame rate from network: 21.38 FPS
Decoding frame rate: 21.38 FPS
Rendering frame rate: 21.34 FPS
Host processing latency min/max/average: 31.1/154.6/52.4 ms
Frames dropped by your network connection: 0.00%
Frames dropped due to network jitter: 0.16%
"""


class MoonlightStatsTest(unittest.TestCase):
    def test_figures(self) -> None:
        self.assertEqual(
            stream.moonlight_stats(STATS),
            {
                "received": 21.38,
                "decoded": 21.38,
                "shown": 21.34,
                "network drop %": 0.0,
                "host latency ms": 52.4,
                "keyframe waits": 2,
            },
        )

    def test_none_before_it_quits(self) -> None:
        self.assertIsNone(stream.moonlight_stats("00:00:01 - SDL Info (0): Waiting for IDR frame"))


class SunshineEventsTest(unittest.TestCase):
    def test_counts(self) -> None:
        start = "Info: New streaming session started [active sessions: 1]\n"
        probes = "Info: Creating encoder [h264_vaapi]\nInfo: Creating encoder [hevc_vaapi]\n"
        for log, expected in [
            ("", {"keyframe requests": 0, "import failures": 0, "rebuilds": 0}),
            (
                probes + start + "Info: Creating encoder [hevc_vaapi]\n"
                "Debug: type [IDX_REQUEST_IDR_FRAME]\n",
                {"keyframe requests": 1, "import failures": 0, "rebuilds": 0},
            ),
            (
                probes + start + "Creating encoder [a]\nError: Failed to import DMA-BUF\n"
                "Info: Reinitializing capture: plane [1]\nCreating encoder [a]\n",
                {"keyframe requests": 0, "import failures": 1, "rebuilds": 2},
            ),
        ]:
            with self.subTest(log=log):
                self.assertEqual(stream.sunshine_events(log), expected)


if __name__ == "__main__":
    unittest.main()
