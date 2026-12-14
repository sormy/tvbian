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


class EncoderTest(unittest.TestCase):
    def test_stream_encoder_after_its_probes(self) -> None:
        log = "Creating encoder [h264_vaapi]\nNew streaming session started\nCreating encoder [hevc_vaapi]\n"
        self.assertEqual(stream.stream_encoder(log), "hevc_vaapi")
        self.assertIsNone(stream.stream_encoder("Creating encoder [h264_vaapi]\n"))

    def test_adapter(self) -> None:
        self.assertEqual(
            stream.adapter("Info: config: 'adapter_name' = /dev/dri/va\n"), "/dev/dri/va"
        )
        self.assertIsNone(stream.adapter(""))

    def test_verdicts(self) -> None:
        for encoder, node, verdict in [
            ("hevc_vaapi", "/dev/dri/va", "pass"),
            ("hevc_vaapi", "/dev/dri/renderD128", "failed"),
            ("libx264", "/dev/dri/va", "failed"),
            (None, None, "failed"),
        ]:
            with self.subTest(encoder=encoder, node=node):
                self.assertTrue(stream.encoder_verdict(encoder, node).startswith(verdict))


class FrameOrderTest(unittest.TestCase):
    def test_fit(self) -> None:
        for inner, outer, rect in [
            ((2256, 1504), (1920, 1080), stream.Rect(0.078125, 0.0, 0.84375, 1.0)),
            ((1920, 1080), (1920, 1080), stream.Rect(0.0, 0.0, 1.0, 1.0)),
            ((1920, 1080), (1080, 1080), stream.Rect(0.0, 0.21875, 1.0, 0.5625)),
        ]:
            with self.subTest(inner=inner, outer=outer):
                found = stream.fit(inner, outer)
                for got, want in zip(
                    (found.x, found.y, found.w, found.h), (rect.x, rect.y, rect.w, rect.h)
                ):
                    self.assertAlmostEqual(got, want)

    def test_bar_points_on_a_3_2_output(self) -> None:
        rows = stream.bar_points((1920, 1080), (2256, 1504), (1920, 1080), (1920, 1080))
        self.assertEqual(len(rows), len(stream.BAR_ROW_SHARES))
        first, last = rows[0][0], rows[0][-1]
        self.assertEqual((first[0], last[0]), (200, 1719))
        self.assertTrue(all(98 < y < 170 for row in rows for _, y in row))

    def test_frame_number(self) -> None:
        width = 4
        luma = bytes([255, 0, 255, 0])
        points = [(x, 0) for x in range(width)]
        self.assertEqual(stream.frame_number(luma, width, points), 0b0101)

    def test_order_verdicts(self) -> None:
        steady = [(n,) * 2 for n in range(100)]
        for name, rows, verdict in [
            ("in order", steady, "pass"),
            ("a step back", steady[:50] + [(48, 48)] + steady[50:], "failed"),
            ("the clip's loop", [(1798, 1798), (1799, 1799), (0, 0), (1, 1)], "pass"),
            ("torn", steady[:50] + [(50, 52)] * 2 + steady[52:], "failed"),
            ("caught mid-update", steady[:50] + [(49, 50)] + steady[50:], "pass"),
            ("every picture caught mid-update", [(n, n + 1) for n in range(100)], "pass"),
            ("each picture five times", [(n // 5,) * 2 for n in range(100)], "failed"),
            ("nothing recorded", [], "failed"),
        ]:
            with self.subTest(name):
                found = stream.order_verdict(rows, 1800, 60)
                self.assertTrue(found.startswith(verdict), found)


if __name__ == "__main__":
    unittest.main()
