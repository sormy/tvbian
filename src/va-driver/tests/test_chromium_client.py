"""clients/chromium: AFBC only under a labwc that tells the decoder what its planes show."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLIENT = Path(__file__).resolve().parents[1] / "clients/chromium"


def afbc(labwc: str, **given: str) -> str:
    """What the file leaves in TVB_VA_AFBC, sourced as Chromium's launcher does."""
    script = f'. "{CLIENT}"; printf %s "$TVB_VA_AFBC"'
    env = {"PATH": "/usr/bin:/bin", "LABWC_PID": labwc, **given}
    return subprocess.run(["sh", "-c", script], env=env, capture_output=True, text=True).stdout


@unittest.skipUnless(sys.platform == "linux", "reads /proc")
class ChromiumClient(unittest.TestCase):
    def labwc(self, marks: bytes) -> str:
        """A process whose program has the marks in it."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        program = Path(directory.name) / "labwc"
        program.write_bytes(Path("/bin/sleep").resolve().read_bytes() + marks)
        program.chmod(0o755)
        process = subprocess.Popen([program, "60"])
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return str(process.pid)

    def test_afbc_under_our_labwc(self) -> None:
        self.assertEqual(afbc(self.labwc(b"%s/tvb-video-shown")), "1")

    def test_none_asked_for(self) -> None:
        self.assertEqual(afbc(self.labwc(b"%s/tvb-video-shown"), TVB_VA_AFBC="0"), "0")

    def test_none_under_debians_labwc(self) -> None:
        self.assertEqual(afbc(self.labwc(b"")), "")

    def test_none_on_another_desktop(self) -> None:
        self.assertEqual(afbc(""), "")


if __name__ == "__main__":
    unittest.main()
