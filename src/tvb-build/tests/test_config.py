from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tvb_build import config

FILE = """Suite: trixie
Debug: false
Revision: 0+local
Cpus: all
Cache: true
Ci: false
Ccache-Dir: /work/ccache
Ccache-Size: 5G
Stage: /build
Debs: /out/debs
Index: /out/release/Packages.published
Apt-Url: https://example.org/apt
Maintainer: Someone <someone@example.org>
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
        environ["TVB_BUILD_CCACHE_DIR"] = "/ccache"
        loaded = config.load(self.repo, environ)
        self.assertEqual((loaded.suite, loaded.debug, loaded.cpus), ("forky", True, 4))
        self.assertEqual(loaded.ccache_dir, Path("/ccache"))

    def test_refused(self) -> None:
        cases: list[tuple[str, str, dict[str, str]]] = [
            ("a field missing", FILE.replace("Suite: trixie\n", ""), {}),
            ("two paragraphs", FILE + "\nSuite: forky\n", {}),
            ("not a boolean", FILE, {"TVB_BUILD_CACHE": "yes"}),
            ("not a count", FILE, {"TVB_BUILD_CPUS": "four"}),
            ("no cpus", FILE, {"TVB_BUILD_CPUS": "0"}),
        ]
        for name, text, environ in cases:
            with self.subTest(name):
                self.write(text)
                with self.assertRaises(config.ConfigError):
                    config.load(self.repo, environ)
