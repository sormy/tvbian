from __future__ import annotations

from dataclasses import replace

from tests.repo_fixture import RECIPE, RepoTestCase
from tvb_build import recipe, source


class Load(RepoTestCase):
    def test_refuses_the_unsupported(self) -> None:
        for name, text in [
            ("recipe", RECIPE.replace("path", "git")),
            ("recipe", RECIPE + "Matching-Pattern: v(1)\n"),
            ("recipe", RECIPE.replace("path", "git") + "Matching-Pattern: v(1)\\.(2)\n"),
            ("recipe", RECIPE.replace("own", "patched")),
            ("recipe", RECIPE.replace("path", "debian")),
            ("recipe", "Source: lib\nMode: debian\nKind: patched\n"),
            ("series", "lib/missing.patch\n"),
            ("recipe", RECIPE + "\n" + RECIPE),
        ]:
            with self.subTest(text=text):
                self.write(f"packages/media/lib/{name}", text)
                with self.assertRaises(recipe.RecipeError):
                    self.load()
                (self.folder / "series").unlink(missing_ok=True)
                self.write("packages/media/lib/recipe", RECIPE)

    def test_version_from_the_makefile(self) -> None:
        self.assertEqual(self.load().upstream.version(), "0.3")

    def test_no_version_is_an_error(self) -> None:
        self.write("src/lib/Makefile", "all:\n")
        with self.assertRaises(source.SourceError):
            self.load().upstream.version()


class CMakeVersion(RepoTestCase):
    def test_from_project(self) -> None:
        (self.root / "src/lib/Makefile").unlink()
        self.write("src/lib/CMakeLists.txt", "project(lib VERSION 1.2.3 LANGUAGES C)\n")
        self.assertEqual(self.load().upstream.version(), "1.2.3")


class Versions(RepoTestCase):
    def test_by_kind(self) -> None:
        own = self.load()
        patched = replace(own, fields={**own.fields, "Kind": "patched"})
        self.assertEqual(own.version("2"), "0.3-2")
        self.assertEqual(patched.version("2"), "0.3~tvb2")


class Patches(RepoTestCase):
    def test_series_names_paths_under_patches(self) -> None:
        self.write("patches/lib/0001-a.patch", "a")
        self.write("packages/media/lib/series", "lib/0001-a.patch\n")
        self.assertEqual(self.load().patches, [self.root / "patches/lib/0001-a.patch"])
