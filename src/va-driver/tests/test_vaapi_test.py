from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clients  # noqa: E402
import common  # noqa: E402
import decode  # noqa: E402
import encode  # noqa: E402
import vaapi_test  # noqa: E402
from common import Setup  # noqa: E402


class BoxTest(unittest.TestCase):
    def test_a_box_without_the_driver_has_nothing_to_test(self) -> None:
        empty = tempfile.mkdtemp()
        out = io.StringIO()
        argv = ["vaapi_test.py", "box", "--driver-dir", empty, "--clips", empty]
        with mock.patch.object(sys, "argv", argv), mock.patch("sys.stdout", out):
            self.assertEqual(vaapi_test.main(), vaapi_test.NOTHING_TO_TEST)
        self.assertIn("tvb_drv_video.so: the driver is not installed", out.getvalue())


class ProbeTest(unittest.TestCase):
    def test_a_missing_probe_reports_its_path(self) -> None:
        probe = Path("/usr/lib/tvb/vaapi-probe")
        setup = Setup(Path("/usr/lib"), probe, "tvb", "", "", Path("."), Path("."), True)
        with (
            mock.patch.object(Path, "exists", return_value=False),
            mock.patch.object(clients, "run") as run,
        ):
            self.assertEqual(
                list(clients.probe_case(setup)),
                [("probe.initialize", f"no {probe}")],
            )
        run.assert_not_called()


class DamageTest(unittest.TestCase):
    LIMIT_S = 4.0
    CLEAN = (0, 1.0, "", 30, 30)

    def test_each_failure_named(self) -> None:
        cases = {
            "clean": ({"a": self.CLEAN}, "h264", []),
            "slow": ({"a": (0, 5.0, "", 30, 30)}, "h264", ["over 4.0 s on a"]),
            "timed out": ({"a": (decode.TIMED_OUT, 1.0, "", 30, 30)}, "h264", ["over 4.0 s on a"]),
            "crashed": ({"a": (-11, 1.0, "", 30, 30)}, "h264", ["crashed on a"]),
            "short": (
                {"a": (0, 1.0, "Failed to sync\n", 20, 30)},
                "h264",
                ["fewer pictures than software on a, 20 of 30: Failed to sync"],
            ),
            "short where FFmpeg loses them": ({"a": (0, 1.0, "", 20, 30)}, "jpeg", []),
            "ended short by an error": (
                {"a": (1, 1.0, "", 0, 30)},
                "h264",
                ["fewer pictures than software on a, 0 of 30: no output"],
            ),
        }
        for case, (decodes, name, problems) in cases.items():
            with self.subTest(case):
                self.assertEqual(decode.decode_problems(decodes, name, self.LIMIT_S), problems)


class CrashTest(unittest.TestCase):
    """A client that gave pictures and then crashed: its verdict is the crash, not the pictures."""

    LINE = "0, 0, 0, 1, 100, " + "a" * 32

    def crashing(self, folder: str, out: str) -> dict[str, str]:
        ffmpeg = Path(folder) / "ffmpeg"
        ffmpeg.write_text(f"#!/bin/sh\necho '{out}'\nkill -SEGV $$\n")
        ffmpeg.chmod(0o755)
        return {"PATH": f"{folder}:{os.environ['PATH']}"}

    def test_checksums(self) -> None:
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.dict(os.environ, self.crashing(folder, self.LINE)),
        ):
            found = decode.framemd5(["ffmpeg"], dict(os.environ))
        self.assertEqual(found, ([], "crashed: ffmpeg by signal 11"))

    def test_a_held_clip(self) -> None:
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.dict(os.environ, self.crashing(folder, "n: 0 pts: 0")),
        ):
            work = Path(folder)
            (work / "luma.raw").write_bytes(b"0000")
            setup = Setup(work, work, "tvb", "", "", work, work, True)
            found = decode.luma_by_pts(setup, [], work / "clip", "", 4)
        self.assertEqual(found, ({}, "crashed: ffmpeg by signal 11"))

    def test_only_a_signal_is_a_crash(self) -> None:
        for rc in (0, 1, common.TIMED_OUT, common.NOT_FOUND):
            with self.subTest(rc):
                self.assertIsNone(common.crash(["ffmpeg"], rc))


class IdrHeadersTest(unittest.TestCase):
    def test_counts(self) -> None:
        h264, hevc = encode.NAL_RULES["h264"], encode.NAL_RULES["hevc"]
        for name, types, rule, found in [
            ("headers then IDR", [7, 8, 5, 1, 1], h264, (1, 0)),
            ("an SEI between", [7, 8, 6, 5, 1, 7, 8, 5], h264, (2, 0)),
            ("an IDR alone", [7, 8, 5, 1, 5], h264, (2, 1)),
            ("one IDR in two slices", [7, 8, 5, 5, 1], h264, (1, 0)),
            ("headers before the picture before", [7, 8, 1, 5], h264, (1, 1)),
            ("HEVC with its SEI", [32, 33, 34, 39, 20, 1, 32, 33, 34, 39, 20], hevc, (2, 0)),
            ("HEVC's CRA is no IDR", [32, 33, 34, 20, 1, 32, 33, 34, 21], hevc, (1, 0)),
        ]:
            with self.subTest(name):
                self.assertEqual(encode.idrs_and_bare(types, rule), found)


if __name__ == "__main__":
    unittest.main()
