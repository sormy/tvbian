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
            ("recipe", RECIPE.replace("own", "shadow")),
            ("recipe", RECIPE.replace("path", "debian")),
            ("recipe", "Source: lib\nMode: debian\nKind: shadow\n"),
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
        shadow = replace(own, fields={**own.fields, "Kind": "shadow"})
        self.assertEqual(own.version("2"), "0.3-2")
        self.assertEqual(shadow.version("2"), "0.3+tvb2")


class Patches(RepoTestCase):
    def test_series_names_paths_under_patches(self) -> None:
        self.write("patches/lib/0001-a.patch", "a")
        self.write("packages/media/lib/series", "lib/0001-a.patch\n")
        self.assertEqual(self.load().patches, [self.root / "patches/lib/0001-a.patch"])

    def test_comments_and_blank_lines_skipped(self) -> None:
        self.write("patches/lib/0001-a.patch", "a")
        self.write("patches/lib/0002-b.patch", "b")
        series = "# kept out: an experiment\n# lib/0002-b.patch\n\nlib/0001-a.patch  # the fix\n"
        self.write("packages/media/lib/series", series)
        self.assertEqual(self.load().patches, [self.root / "patches/lib/0001-a.patch"])


APP_CONTROL = """Source: app
Build-Depends: debhelper-compat (= 13), liblib-dev (>= 0.3) [arm64] | libother,
 pkg-config:native <!nocheck>

Package: app
Architecture: any
Description: an application
"""


class BuildOrder(RepoTestCase):
    """packages/desktop/app sorts first by path, and builds with packages/media/lib's liblib-dev."""

    def setUp(self) -> None:
        super().setUp()
        self.write("packages/desktop/app/recipe", RECIPE.replace("src/lib", "src/app"))
        self.write("packages/desktop/app/debian/control", APP_CONTROL)
        self.write("src/app/Makefile", "VERSION = 1.0\n")

    def test_build_depends_names_alone(self) -> None:
        app = recipe.load(self.root, self.root / "packages/desktop/app")
        expected = {"debhelper-compat", "liblib-dev", "libother", "pkg-config"}
        self.assertEqual(app.build_depends, expected)

    def test_a_recipe_after_those_it_builds_with(self) -> None:
        names = [r.relative for r in recipe.every(self.root)]
        self.assertEqual(names, ["packages/media/lib", "packages/desktop/app"])

    def test_a_cycle_is_refused(self) -> None:
        self.write(
            "packages/media/lib/debian/control",
            "Source: lib\nBuild-Depends: app\n\nPackage: liblib-dev\n",
        )
        with self.assertRaises(recipe.RecipeError):
            recipe.every(self.root)
