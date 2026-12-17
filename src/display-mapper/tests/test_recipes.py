"""display_mapper.recipes: each vendor's driver described, read and checked."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from display_mapper.recipes import RecipeError, recipes

VALID = """description = "a driver"
symbols = ["show", "buffer"]
compatible = ["titanmec,tm1628"]
digits = "show(d0, d1)"
ram = "buffer"

[icons]
colon = "4,3"
"""


class Recipes(unittest.TestCase):
    def test_the_shipped_recipes_read(self) -> None:
        self.assertEqual([r.name for r in recipes()], ["rockchip-fd655", "yxt-vfd"])

    def test_a_recipe_matches_a_binary_holding_all_its_symbols(self) -> None:
        recipe = self.read(VALID)
        self.assertEqual(recipe.icons, (("colon", "4,3"),))
        self.assertTrue(recipe.matches({"show", "buffer", "other"}))
        self.assertFalse(recipe.matches({"show"}))

    def test_refuses_a_malformed_recipe(self) -> None:
        cases = [
            ("no description", VALID.replace('description = "a driver"\n', ""), "description"),
            ("symbols not a list", VALID.replace('["show", "buffer"]', '"show"'), "symbols"),
            (
                "both ram and writes",
                VALID.replace("ram =", 'writes = "out"\nram ='),
                "ram or writes",
            ),
            ("neither", VALID.replace('ram = "buffer"\n', ""), "ram or writes"),
            ("an icon not text", VALID.replace('"4,3"', "4"), "colon is not text"),
        ]
        for name, text, message in cases:
            with self.subTest(name), self.assertRaisesRegex(RecipeError, message):
                self.read(text)

    def read(self, text: str):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "driver.toml").write_text(text)
            (recipe,) = recipes(Path(folder))
            return recipe


if __name__ == "__main__":
    unittest.main()
