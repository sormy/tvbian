from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tvb_build import config

FILE = """suite = "trixie"
debug = false
revision = "0~local"
cpus = "all"
cache = true
ci = false
ccache_dir = "/work/ccache"
ccache_size = "5G"
stage = "/build"
debs = "/out/debs"
index = "/out/release/Packages.published"
apt_url = "https://example.org/apt"
maintainer = "Someone <someone@example.org>"
"""


class Load(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.write(FILE)

    def write(self, text: str) -> None:
        (self.repo / config.FILE).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / config.FILE).write_text(text)

    def test_the_file(self) -> None:
        loaded = config.load(self.repo, {})
        self.assertEqual((loaded.suite, loaded.debug, loaded.cache), ("trixie", False, True))
        self.assertEqual(loaded.stage, Path("/build"))

    def test_the_environment_wins(self) -> None:
        environ = {"TVB_BUILD_SUITE": "forky", "TVB_BUILD_DEBUG": "1", "TVB_BUILD_CPUS": "4"}
        loaded = config.load(self.repo, environ)
        self.assertEqual((loaded.suite, loaded.debug, loaded.cpus), ("forky", True, 4))

    def test_refused(self) -> None:
        cases: list[tuple[str, str, dict[str, str]]] = [
            ("a key missing", FILE.replace('suite = "trixie"\n', ""), {}),
            ("not a boolean", FILE, {"TVB_BUILD_CACHE": "yes"}),
            ("not a count", FILE, {"TVB_BUILD_CPUS": "four"}),
            ("no cpus", FILE, {"TVB_BUILD_CPUS": "0"}),
        ]
        for name, text, environ in cases:
            with self.subTest(name):
                self.write(text)
                with self.assertRaises(config.ConfigError):
                    config.load(self.repo, environ)
