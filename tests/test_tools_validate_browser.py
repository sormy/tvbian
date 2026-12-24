"""tools/validate/browser.py: the page server's ranges, reports and key requests, a clip's rate by
its name, the clips a box lacks, what hides the desktop, a lock that ends a run, a screenshot
taken during a play, the clip's picture in one, the display's underrun messages, and which Falkon is ours.
"""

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


class FalkonTest(unittest.TestCase):
    def test_only_a_falkon_beside_qtwpewebkit_is_ours(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.assertFalse(browser.is_wpe_falkon(root))
        library = root / browser.QTWPEWEBKIT
        library.parent.mkdir(parents=True)
        library.touch()
        self.assertTrue(browser.is_wpe_falkon(root))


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
        self.get("/report?tag=chromium-vp9-4k60&clock=1.00&size=3840x2160")
        self.assertEqual(
            self.server.reports["chromium-vp9-4k60"],
            {"clock": "1.00", "size": "3840x2160"},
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
        for only, missing in [
            (".", ["h264-4k60.mp4", "mse/vp9-4k60.video.webm"]),
            ("vp9", ["mse/vp9-4k60.video.webm"]),
            ("call", []),
        ]:
            with self.subTest(only=only):
                self.assertEqual(browser.clips_missing(here, there, only), missing)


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


class SessionTest(unittest.TestCase):
    def test_started_as_the_dock_starts_a_program(self) -> None:
        session = browser.Session(7, {"WAYLAND_DISPLAY": "wayland-0", "LANG": "C"})
        with mock.patch.object(browser, "control_group", return_value="/s.scope"):
            command = session.command("art", {"LANG": "de_DE"}, ["chromium"])
        self.assertIn("/sys/fs/cgroup/s.scope/cgroup.procs", command[2])
        self.assertEqual(
            command[-4:], ["-i", "WAYLAND_DISPLAY=wayland-0", "LANG=de_DE", "chromium"]
        )

    def test_a_renderer_outside_is_named(self) -> None:
        for renderer, outside in [("/s.scope", []), ("/root.scope", ["/root.scope"])]:
            groups = {7: "/s.scope", 8: renderer}
            listed = subprocess.CompletedProcess([], 0, stdout="8\n")
            with self.subTest(renderer=renderer), mock.patch.object(
                browser.subprocess, "run", return_value=listed
            ), mock.patch.object(browser, "control_group", side_effect=groups.get):
                self.assertEqual(browser.renderers_outside(browser.Session(7, {})), outside)


class LockedMidRunTest(unittest.TestCase):
    def test_a_lock_ends_the_run_and_says_so(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, home = Path(tmp) / "run", Path(tmp) / "home"
            (run_dir / "clips").mkdir(parents=True)
            (run_dir / "clips" / "h264-1080p60.mp4").write_bytes(CLIP)
            home.mkdir()
            found = [mock.Mock()]
            found[0].name = "chromium"
            with mock.patch.multiple(
                browser,
                Server=mock.Mock(return_value=mock.Mock(label=False)),
                desktop_session=mock.Mock(return_value=browser.Session(7, {})),
                browsers=mock.Mock(return_value=found),
                close_own_browsers=mock.Mock(),
                play=mock.Mock(return_value="pass: 60.0 on screen"),
                desktop_locked=mock.Mock(side_effect=[False, True]),
            ), mock.patch.object(browser.shutil, "chown"), mock.patch.object(
                browser.subprocess, "run"
            ):
                lines = list(
                    browser.play_all(
                        run_dir,
                        home,
                        "art",
                        "h264",
                        frozenset({"chromium"}),
                        None,
                        "",
                        "",
                        "",
                        False,
                    )
                )
        self.assertEqual(
            lines,
            [
                (f"chromium.h264-1080p60.{browser.LAYOUTS[0]}", "pass: 60.0 on screen"),
                (
                    f"chromium.h264-1080p60.{browser.LAYOUTS[1]}",
                    "UNTESTED: the desktop locked during the play",
                ),
                ("screen", "failed: the desktop locked mid-run"),
            ],
        )


class CaptureTest(unittest.TestCase):
    PLANES = "0x800000000000041"

    def verdict(self, reported: bool, rc: int, seconds: float, stderr: str = "") -> str:
        server = mock.Mock(screen=browser.Session(7, {}), reports={})
        found = mock.Mock()
        found.name = "chromium"

        def open_page(*args: object) -> browser.Opened:
            tag, until = args[4], args[7]
            if reported:
                server.reports[tag] = {}
                assert callable(until) and until()
            return browser.Opened(None, "the page's log", 0, None)

        done = subprocess.CompletedProcess([], rc, None, stderr)
        with mock.patch.multiple(
            browser,
            open_page=open_page,
            plane_modifiers=mock.Mock(return_value=self.PLANES),
        ), mock.patch.object(browser.subprocess, "run", return_value=done), mock.patch.object(
            browser.time, "monotonic", side_effect=[0.0, seconds]
        ):
            return browser.capture(server, "art", Path("/home"), found, Path("h264-1080p60.mp4"))

    def test_verdicts(self) -> None:
        timeout = browser.SCREENSHOT_TIMEOUT_S
        for reported, rc, seconds, stderr, expected in [
            (True, 0, 1.1, "", f"pass: taken in 1.1 s, planes {self.PLANES}"),
            (True, 124, timeout, "", f"failed: none within {timeout} s, planes {self.PLANES}"),
            (
                True,
                1,
                0.1,
                "no wlr-screencopy\n",
                f"failed: no wlr-screencopy, planes {self.PLANES}",
            ),
            (False, 0, 0.0, "", "failed: the page never reported; the page's log"),
        ]:
            with self.subTest(rc=rc, reported=reported):
                self.assertEqual(self.verdict(reported, rc, seconds, stderr), expected)


class PictureTest(unittest.TestCase):
    GREEN_PAGE = bytes((0, 136, 0))
    BARS = (bytes((255, 255, 0)), bytes((255, 0, 255)), bytes((0, 255, 255)))

    def shot(self, *pixels: bytes) -> bytes:
        return b"P6\n100 60\n255\n" + self.GREEN_PAGE * 3000 + b"".join(pixels)

    def test_the_bars_of_the_clip_or_not(self) -> None:
        enough, short = browser.BAR_PIXELS_MIN, browser.BAR_PIXELS_MIN - 1
        yellow, magenta, cyan = self.BARS
        for name, shot, expected in [
            ("the clip", self.shot(yellow * enough, magenta * enough, cyan * enough), True),
            (
                "one bar too small",
                self.shot(yellow * enough, magenta * enough, cyan * short),
                False,
            ),
            ("a white rectangle", self.shot(b"\xff" * 9000), False),
            ("a black rectangle", self.shot(bytes(9000)), False),
            ("nothing", b"", False),
        ]:
            with self.subTest(name):
                self.assertEqual(browser.shows_bars(shot), expected)


class UnderrunsTest(unittest.TestCase):
    def test_counted(self) -> None:
        vop2 = "rockchip-drm display-subsystem: [drm] *ERROR* POST_BUF_EMPTY irq err at vp0"
        for messages, expected in [
            ([], 0),
            (["lima ff700000.gpu: mmu page fault"], 0),
            ([vop2, vop2, "vop2_isr: 449531 callbacks suppressed"], 2),
            (["meson-drm: VIU FIFO underflow"], 1),
        ]:
            with self.subTest(messages=messages):
                self.assertEqual(browser.underruns(messages), expected)


if __name__ == "__main__":
    unittest.main()
