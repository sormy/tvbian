"""tools/validate/browser.py: the page server's ranges, reports and key requests, a clip's rate by
its name, the clips a box lacks, and what hides the desktop."""

from __future__ import annotations

import sys
import tempfile
import subprocess
import unittest
import urllib.request
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/validate"))
import browser  # noqa: E402

CLIP = bytes(range(256)) * 4


class ServerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        (self.root / "clip.webm").write_bytes(CLIP)
        self.server = browser.Server(self.root)
        self.addCleanup(self.server.shutdown)

    def get(self, path: str, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        url = f"http://127.0.0.1:{self.server.port}{path}"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {})) as reply:
            return reply.status, reply.read()

    def test_ranges(self) -> None:
        for wanted, status, body in [
            ("bytes=10-19", 206, CLIP[10:20]),
            ("bytes=1000-", 206, CLIP[1000:]),
            ("bytes=1000-5000", 206, CLIP[1000:]),
            ("", 200, CLIP),
        ]:
            with self.subTest(wanted=wanted):
                self.assertEqual(self.get("/clip.webm", {"Range": wanted}), (status, body))

    def test_report_kept_by_tag(self) -> None:
        self.get("/report?tag=chromium-vp9-4k60&fps=59.9&media=1.00&size=3840x2160")
        self.assertEqual(
            self.server.reports["chromium-vp9-4k60"],
            {"fps": "59.9", "media": "1.00", "size": "3840x2160"},
        )

    def test_key_wanted_by_tag_not_reported(self) -> None:
        self.get("/key?tag=chromium-vp9-4k60-fullscreen")
        self.assertEqual(self.server.keys_wanted, {"chromium-vp9-4k60-fullscreen"})
        self.assertEqual(self.server.reports, {})


class ClipRateTest(unittest.TestCase):
    def test_rate_from_name(self) -> None:
        for name, rate in [("vp9-4k60.webm", 60), ("h264-4k30.mp4", 30), ("hevc-1080p60.mp4", 60)]:
            with self.subTest(name=name):
                self.assertEqual(browser.clip_rate(Path(name)), rate)


class ClipsMissingTest(unittest.TestCase):
    def test_sent_only_where_the_box_lacks_it(self) -> None:
        here = {"vp9-4k60.webm": 10, "mse/vp9-4k60.video.webm": 8, "h264-4k60.mp4": 5}
        there = {"vp9-4k60.webm": 10, "mse/vp9-4k60.video.webm": 7, "old.mp4": 1}
        self.assertEqual(
            browser.clips_missing(here, there), ["h264-4k60.mp4", "mse/vp9-4k60.video.webm"]
        )


class DesktopHiddenTest(unittest.TestCase):
    def test_what_covers_the_screen(self) -> None:
        for manager_up, locked, hidden in [
            (False, False, ""),
            (True, True, "the desktop is locked"),
            (True, False, "art is not logged in: the screen shows greetd's login"),
        ]:
            with self.subTest(manager_up=manager_up, locked=locked):
                done = subprocess.CompletedProcess([], 0 if manager_up else 3)
                with mock.patch.object(
                    browser.subprocess, "run", return_value=done
                ), mock.patch.object(browser, "desktop_locked", return_value=locked):
                    self.assertEqual(browser.desktop_hidden("art"), hidden)


if __name__ == "__main__":
    unittest.main()
