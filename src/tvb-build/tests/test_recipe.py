from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.repo_fixture import RECIPE, RepoTestCase
from tvb_build import recipe, source

HTTP = (
    "Source: https://example.org/lib-0.3.tar.xz\nMode: http\nKind: own\n"
    "Matching-Pattern: lib-(.+)\\.tar\\.xz\nSha256: " + "0" * 64 + "\n"
)


GIT = "Source: https://example.org/lib.git\nMode: git\nKind: own\nMatching-Pattern: v(.+)\n"


class Load(RepoTestCase):
    def test_refuses_the_unsupported(self) -> None:
        for name, text in [
            ("recipe", RECIPE.replace("path", "git")),
            ("recipe", RECIPE + "Matching-Pattern: v(1)\n"),
            ("recipe", RECIPE.replace("path", "files") + "Matching-Pattern: v(1)\n"),
            ("recipe", RECIPE + "Suite: sid\n"),
            ("recipe", RECIPE + "Build-Depends: librice-dev\n"),
            ("recipe", RECIPE + "Ccache: 12\n"),
            ("recipe", RECIPE + "Ccache: ci on\n"),
            ("recipe", RECIPE + "Ccache: home 12G\n"),
            ("recipe", RECIPE + "Ccache: ci off, ci 2G\n"),
            ("recipe", RECIPE.replace("path", "git") + "Matching-Pattern: v(1)\\.(2)\n"),
            ("recipe", RECIPE.replace("own", "shadow")),
            ("recipe", RECIPE.replace("path", "debian")),
            ("recipe", "Source: lib\nMode: debian\nKind: shadow\n"),
            ("series", "lib/missing.patch\n"),
            ("recipe", RECIPE + "\n" + RECIPE),
            ("recipe", RECIPE + "Epoch: one\n"),
            ("recipe", "Source: lib\nMode: debian\nKind: shadow\nEpoch: 1\n"),
            ("recipe", RECIPE + "Sha256: " + "0" * 64 + "\n"),
            ("recipe", HTTP.replace("Sha256: " + "0" * 64, "Sha256: 0")),
            ("recipe", HTTP.replace("Sha256: " + "0" * 64 + "\n", "")),
            ("recipe", HTTP.replace("Matching-Pattern: lib-(.+)\\.tar\\.xz\n", "")),
            ("recipe", HTTP + "Submodules: yes\n"),
            ("recipe", GIT + "Submodules: no\n"),
        ]:
            with self.subTest(text=text):
                self.write(f"packages/media/lib/{name}", text)
                with self.assertRaises(recipe.RecipeError):
                    self.load()
                (self.folder / "series").unlink(missing_ok=True)
                self.write("packages/media/lib/recipe", RECIPE)

    def test_a_shadow_from_its_suite(self) -> None:
        (self.folder / "debian/control").unlink()
        self.write("packages/media/lib/recipe", "Source: lib\nMode: debian\nKind: shadow\n")
        self.assertEqual(self.load().upstream, source.DebianSource("lib"))
        self.write(
            "packages/media/lib/recipe", "Source: lib\nMode: debian\nKind: shadow\nSuite: sid\n"
        )
        self.assertEqual(self.load().upstream, source.DebianSource("lib", "sid"))

    def test_a_shadows_build_depends_added_to_debians(self) -> None:
        recipe = self.load()
        debian = mock.Mock(spec=source.DebianSource)
        debian.control.return_value = [
            {"Source": "lib", "Build-Depends": "debhelper-compat (= 13)"}
        ]
        fields = {**recipe.fields, "Kind": "shadow", "Build-Depends": "librice-dev"}
        shadow = replace(recipe, fields=fields, upstream=debian)
        self.assertEqual(shadow.build_depends, {"librice-dev", "debhelper-compat"})

    def test_a_release_tarball(self) -> None:
        self.write("packages/media/lib/recipe", HTTP)
        tarball = source.HttpSource(
            "https://example.org/lib-0.3.tar.xz", r"lib-(.+)\.tar\.xz", "0" * 64
        )
        self.assertEqual(self.load().upstream, tarball)
        self.assertEqual(tarball.version(), "0.3")
        self.assertEqual(tarball.inputs(), ["source=" + "0" * 64])

    def test_a_git_source_with_its_submodules(self) -> None:
        self.write("packages/media/lib/recipe", GIT + "Submodules: yes\n")
        expected = source.GitSource("https://example.org/lib.git", "v(.+)", submodules=True)
        self.assertEqual(self.load().upstream, expected)

    def test_a_file_installed_twice_is_one_input(self) -> None:
        self.write("packages/media/lib/recipe", "Source: src/lib\nMode: files\nKind: own\n")
        twice = "#!/usr/bin/dh-exec\nlib.conf => usr/lib/a/lib.conf\nlib.conf => usr/lib/b/\n"
        self.write("packages/media/lib/debian/lib.install", twice)
        self.write("src/lib/lib.conf", "")
        upstream = self.load().upstream
        assert isinstance(upstream, source.FilesSource)
        self.assertEqual(upstream.inputs_named, ("lib.conf",))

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

    def test_a_local_build(self) -> None:
        own = self.load()
        shadow = replace(own, fields={**own.fields, "Kind": "shadow"})
        self.assertEqual(own.version("0+local"), "0.3-0+local")
        self.assertEqual(shadow.version("0+local"), "0.3~0+local")
        self.assertEqual(shadow.version(""), "0.3+tvb")

    def test_files_have_no_upstream_version(self) -> None:
        self.write("packages/media/lib/recipe", "Source: src/lib\nMode: files\nKind: own\n")
        self.write("packages/media/lib/debian/lib.install", "lib.c usr/share/lib/\n")
        self.assertEqual(self.load().version("2"), "2")
        self.assertEqual(self.load().version("0+local"), "0+local")

    def test_an_epoch(self) -> None:
        self.write("packages/media/lib/recipe", RECIPE + "Epoch: 1\n")
        self.assertEqual(self.load().version("2"), "1:0.3-2")


class Ccache(RepoTestCase):
    def test_ccache_for_both_each_place_overriding(self) -> None:
        recipe = self.load()
        for fields, local, ci in [
            ({}, None, None),
            ({"Ccache": "12G"}, "12G", "12G"),
            ({"Ccache": "ci off, local 12G"}, "12G", "off"),
            ({"Ccache": "12G, ci off"}, "12G", "off"),
            ({"Ccache": "local off"}, "off", None),
        ]:
            with self.subTest(fields=fields):
                both = replace(recipe, fields={**recipe.fields, **fields})
                self.assertEqual((both.ccache(ci=False), both.ccache(ci=True)), (local, ci))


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
        self.write("src/app/app.c", "int app;\n")

    def test_build_depends_names_alone(self) -> None:
        app = recipe.load(self.root, self.root / "packages/desktop/app")
        expected = {"debhelper-compat", "liblib-dev", "libother", "pkg-config"}
        self.assertEqual(app.build_depends, expected)

    def test_a_recipe_after_those_it_builds_with(self) -> None:
        names = [r.relative for r in recipe.every(self.root)]
        self.assertEqual(names, ["packages/media/lib", "packages/desktop/app"])

    def test_a_held_recipe_s_packages_are_debian_s(self) -> None:
        self.write("packages/media/lib/recipe", RECIPE + "Held: untested\n")
        self.assertEqual(recipe.released(recipe.every(self.root)), {"app"})

    def with_builders(self, folder: str) -> list[str]:
        recipes = recipe.every(self.root)
        return [r.relative for r in recipe.with_builders(recipes, [Path(folder)])]

    def test_a_folder_brings_what_it_builds_with(self) -> None:
        for folder, names in [
            ("packages/media/lib", ["packages/media/lib"]),
            ("packages/desktop/app", ["packages/media/lib", "packages/desktop/app"]),
        ]:
            with self.subTest(folder=folder):
                self.assertEqual(self.with_builders(folder), names)

    def test_a_folder_brings_no_held_builder(self) -> None:
        self.write("packages/media/lib/recipe", RECIPE + "Held: untested\n")
        self.assertEqual(self.with_builders("packages/desktop/app"), ["packages/desktop/app"])

    def test_a_folder_no_release_ships_is_refused(self) -> None:
        self.write("packages/media/lib/recipe", RECIPE + "Held: untested\n")
        for folder in ("packages/media/lib", "packages/media/none"):
            with self.subTest(folder=folder), self.assertRaises(recipe.RecipeError):
                self.with_builders(folder)

    def test_a_cycle_is_refused(self) -> None:
        self.write(
            "packages/media/lib/debian/control",
            "Source: lib\nBuild-Depends: app\n\nPackage: liblib-dev\n",
        )
        with self.assertRaises(recipe.RecipeError):
            recipe.every(self.root)
