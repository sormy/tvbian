"""A throwaway git repo holding packages/media/lib and src/lib."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from tvb_build import plan, recipe

SETTINGS = plan.Settings(
    suite="trixie",
    architecture="arm64",
    debug=False,
    maintainer="Us <us@example.org>",
    toolchain="gcc 14.2.0, GNU ld (GNU Binutils for Debian) 2.44",
)
RECIPE = "Source: src/lib\nMode: path\nKind: own\n"
CONTROL = """Source: lib
Maintainer: TVBian <archive@tvbian.com>

Package: liblib-dev
Architecture: any
Description: a library

Package: lib-tools
Architecture: any
Description: its tools
"""


class RepoTestCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "packages/media/lib"
        self.write("packages/media/lib/recipe", RECIPE)
        self.write("packages/media/lib/debian/control", CONTROL)
        self.write("src/lib/Makefile", "VERSION = 0.3\nall:\n")
        self.write("src/lib/lib.c", "int lib;\n")
        git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.org"]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-qm", "fixture"], check=True)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def load(self) -> recipe.Recipe:
        return recipe.load(self.root, self.folder)

    def key(self, settings: plan.Settings = SETTINGS) -> str:
        return plan.inputs_key(self.load(), settings, {})
