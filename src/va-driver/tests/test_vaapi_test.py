from __future__ import annotations

import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clients  # noqa: E402
import decode  # noqa: E402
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


if __name__ == "__main__":
    unittest.main()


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
