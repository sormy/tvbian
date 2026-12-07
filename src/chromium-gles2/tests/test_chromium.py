"""patch.py on a real Chromium, named by CHROMIUM: every site found, nothing else changed; and on
an ELF with no sites, this Python, nothing written. Each skipped where it has no binary."""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from patch import Binary

PATCHER = Path(__file__).resolve().parent.parent / "patch.py"
CHROMIUM = os.environ.get("CHROMIUM")
WORD_BYTES = 4
ELF_MAGIC = b"\x7fELF"
CAVE_LINE = re.compile(r"cave at (0x[0-9a-f]+), (\d+) words")
PATCH_LINE = re.compile(r"(0x[0-9a-f]+): 0x[0-9a-f]+ -> 0x[0-9a-f]+")


def run(source: Path, destination: Path) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, str(PATCHER), str(source), str(destination)]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def changed_offsets(before: Path, after: Path) -> set[int]:
    old, new = np.fromfile(before, "<u4"), np.fromfile(after, "<u4")
    return set((WORD_BYTES * np.nonzero(old != new)[0]).tolist())


@unittest.skipUnless(CHROMIUM, "CHROMIUM names no binary")
class Chromium(unittest.TestCase):
    def test_only_the_sites_change(self) -> None:
        source = Path(str(CHROMIUM))
        with tempfile.TemporaryDirectory() as work:
            patched = Path(work) / "chromium"
            result = run(source, patched)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(os.access(patched, os.X_OK))
            self.assertEqual(patched.stat().st_size, source.stat().st_size)
            changed = changed_offsets(source, patched)
        cave = CAVE_LINE.search(result.stdout)
        assert cave is not None
        start, words = int(cave[1], 16), int(cave[2])
        binary = Binary(str(source))
        sites = {binary.offset(int(pc, 16)) for pc in PATCH_LINE.findall(result.stdout)}
        cave_words = {binary.offset(start + WORD_BYTES * i) for i in range(words)}
        self.assertLessEqual(sites, changed)
        self.assertEqual(changed - sites - cave_words, set())


@unittest.skipUnless(Path(sys.executable).read_bytes()[:4] == ELF_MAGIC, "this Python is no ELF")
class NoChromium(unittest.TestCase):
    def test_nothing_written(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            patched = Path(work) / "out"
            result = run(Path(sys.executable), patched)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("nothing written", result.stderr)
            self.assertFalse(patched.exists())


if __name__ == "__main__":
    unittest.main()
