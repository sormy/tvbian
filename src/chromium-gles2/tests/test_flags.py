"""chromium-flags, sourced as Chromium's wrapper does: each feature joins a list already given."""

import subprocess
import unittest
from pathlib import Path

FLAGS = Path(__file__).resolve().parent.parent / "chromium-flags"
ENABLED = "WaylandOverlayDelegation"
DISABLED = "WebUIOmniboxPopup,WebUIOmniboxFullPopup,WebUIOmniboxAimPopup"


def sourced(flags: str) -> str:
    script = f'. "{FLAGS}"; printf %s "$CHROMIUM_FLAGS"'
    env = {"CHROMIUM_FLAGS": flags, "PATH": "/usr/bin:/bin"}
    return subprocess.run(["sh", "-c", script], env=env, capture_output=True, text=True).stdout


class Flags(unittest.TestCase):
    def test_features_joined(self) -> None:
        cases = [
            ("", f" --enable-features={ENABLED} --disable-features={DISABLED}"),
            (
                "--enable-features=A --disable-features=B",
                f"--enable-features={ENABLED},A --disable-features={DISABLED},B",
            ),
            (
                "--disable-features=B",
                f"--disable-features={DISABLED},B --enable-features={ENABLED}",
            ),
        ]
        for given, expected in cases:
            with self.subTest(given=given):
                self.assertEqual(sourced(given), expected)


if __name__ == "__main__":
    unittest.main()
