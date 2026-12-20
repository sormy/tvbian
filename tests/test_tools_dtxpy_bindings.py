"""tools/dtxpy/bindings.py: a kernel's bindings with its recipe's patches to them applied."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/dtxpy"))
from bindings import BINDINGS, apply, binding_parts  # noqa: E402

BINDING = "properties:\n  reg: true\n"
PATCH = f"""Subject: [PATCH] mixed

--- a/drivers/x.c
+++ b/drivers/x.c
@@ -1 +1 @@
-old
+new
--- a/{BINDINGS}/x.yaml
+++ b/{BINDINGS}/x.yaml
@@ -1,2 +1,3 @@
 properties:
   reg: true
+  clocks: true
"""


class BindingsTest(unittest.TestCase):
    def test_only_a_patch_s_binding_parts_are_taken(self) -> None:
        parts = binding_parts(PATCH)
        self.assertIn(f"+++ b/{BINDINGS}/x.yaml", parts)
        self.assertNotIn("drivers/x.c", parts)

    def test_the_recipe_s_binding_changes_land_on_the_kernel_s_bindings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "kernel" / BINDINGS).mkdir(parents=True)
            (root / "kernel" / BINDINGS / "x.yaml").write_text(BINDING)
            (root / "patches").mkdir()
            (root / "patches/x.patch").write_text(PATCH)
            (root / "patches/none.patch").write_text("--- a/drivers/y.c\n+++ b/drivers/y.c\n")
            recipe = root / "packages/kernel/box"
            recipe.mkdir(parents=True)
            (recipe / "series").write_text("none.patch\nx.patch\n")
            with mock.patch("mainline.REPO", root):
                applied = apply(root / "kernel", recipe, root / "out")
            self.assertEqual(applied, ["patches/x.patch"])
            yaml = (root / "out" / BINDINGS / "x.yaml").read_text()
            self.assertEqual(yaml, BINDING + "  clocks: true\n")


if __name__ == "__main__":
    unittest.main()
