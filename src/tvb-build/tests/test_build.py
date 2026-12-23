from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.repo_fixture import CONTROL, RepoTestCase
from tvb_build import build
from tvb_build.config import Config
from tvb_build.recipe import Recipe, RecipeError

CONFIG = Config(
    suite="trixie",
    debug=False,
    revision="0+local",
    cpus=2,
    cache=True,
    ci=False,
    ccache_dir=Path("/work/ccache"),
    ccache_size="5G",
    stage=Path("/build"),
    debs=Path("/out/debs"),
    index=Path("/out/release/Packages.published"),
    apt_url="https://example.org/apt",
    maintainer="Us <us@example.org>",
)


class DebNames(RepoTestCase):
    def test_architecture_any_and_all_and_none_for_another(self) -> None:
        tools_for_all = CONTROL.replace("any\nDescription: its", "all\nDescription: its")
        x86_only = "\nPackage: lib-x86\nArchitecture: amd64 i386\nDescription: x86 only\n"
        self.write("packages/media/lib/debian/control", tools_for_all + x86_only)
        self.assertEqual(
            build.deb_names(self.load(), "0.3-1", "arm64"),
            ["liblib-dev_0.3-1_arm64.deb", "lib-tools_0.3-1_all.deb"],
        )

    def test_without_the_epoch(self) -> None:
        self.write("packages/media/lib/debian/control", CONTROL)
        self.assertEqual(
            build.deb_names(self.load(), "1:0.3-1", "arm64")[0], "liblib-dev_0.3-1_arm64.deb"
        )

    def test_file_architecture(self) -> None:
        for listed, expected in [
            ("all", "all"),
            ("any", "arm64"),
            ("linux-any", "arm64"),
            ("amd64 arm64", "arm64"),
            ("amd64 i386", None),
        ]:
            with self.subTest(listed=listed):
                self.assertEqual(build.file_architecture(listed, "arm64"), expected)


class StampControl(unittest.TestCase):
    def test_every_binary_carries_the_key(self) -> None:
        stamped = build.stamp_control(CONTROL, "aaaa")
        self.assertEqual(stamped.count("XB-X-Tvb-Inputs: aaaa"), 2)
        self.assertNotIn("Source: lib\nXB-", stamped)


class Stage(RepoTestCase):
    def test_patches_appended_and_changelog_entry_prepended(self) -> None:
        self.write("patches/lib/0001-a.patch", "a")
        self.write("packages/media/lib/series", "lib/0001-a.patch\n")
        self.write("packages/media/lib/debian/patches/series", "debian.patch\n")
        self.write("packages/media/lib/debian/source/format", "3.0 (quilt)\n")
        self.write("packages/media/lib/debian/changelog", "lib (0.3-0) trixie; urgency=medium\n")
        applied = "stage/lib/src/.pc/applied-patches"

        def dpkg_source(command: list[str], **_: object) -> object:
            if command[0] == "dpkg-source":
                self.write(applied, "0001-a.patch\n")
            return mock.DEFAULT

        with mock.patch("tvb_build.build.subprocess") as build_subprocess:
            run = build_subprocess.run
            run.side_effect = dpkg_source
            tree = build.stage(
                self.load(), "0.3-1", "aaaa", replace(CONFIG, stage=self.root / "stage")
            )
        run.assert_any_call(["dpkg-source", "--before-build", str(tree)], check=True)
        series = (tree / "debian/patches/series").read_text()
        self.assertEqual(series, "debian.patch\n0001-a.patch\n")
        self.assertTrue((tree / "debian/patches/0001-a.patch").is_file())
        changelog = (tree / "debian/changelog").read_text()
        self.assertTrue(changelog.startswith("lib (0.3-1) trixie"))
        self.assertTrue(changelog.endswith("\nlib (0.3-0) trixie; urgency=medium\n"))

    def test_a_series_dpkg_source_skipped_is_refused(self) -> None:
        self.write("patches/lib/0001-a.patch", "a")
        self.write("packages/media/lib/series", "lib/0001-a.patch\n")
        self.write("packages/media/lib/debian/source/format", "3.0 (quilt)\n")
        with mock.patch("tvb_build.build.subprocess"), self.assertRaises(RecipeError):
            build.stage(self.load(), "0.3-1", "aaaa", replace(CONFIG, stage=self.root / "stage"))

    def test_patches_refused_where_dpkg_source_would_ignore_them(self) -> None:
        self.write("patches/lib/0001-a.patch", "a")
        self.write("packages/media/lib/series", "lib/0001-a.patch\n")
        with self.assertRaises(RecipeError):
            build.stage(self.load(), "0.3-1", "aaaa", replace(CONFIG, stage=self.root / "stage"))

    def test_build_depends_added_to(self) -> None:
        text = (
            "Source: lib\nBuild-Depends: debhelper-compat (= 13),\n gcc\nBuild-Depends-Indep: doc\n"
        )
        self.assertEqual(
            build.add_build_depends(text, "librice-dev"),
            text.replace("Build-Depends:", "Build-Depends: librice-dev,", 1),
        )
        with self.assertRaises(RecipeError):
            build.add_build_depends("Source: lib\n", "librice-dev")

    def test_a_control_template_stamped_too(self) -> None:
        self.write("packages/media/lib/debian/control.in", CONTROL)
        tree = build.stage(self.load(), "0.3-1", "aaaa", replace(CONFIG, stage=self.root / "stage"))
        template = (tree / "debian/control.in").read_text()
        self.assertEqual(template.count("XB-X-Tvb-Inputs: aaaa"), 2)

    def test_source_debian_and_changelog(self) -> None:
        self.write("src/lib/debian/rules", "upstream's\n")
        self.write("src/lib/.gitignore", "build/\n")
        self.write("src/lib/build/lib.o", "object")
        tree = build.stage(self.load(), "0.3-1", "aaaa", replace(CONFIG, stage=self.root / "stage"))
        self.assertEqual(tree, self.root / "stage/lib/src")
        self.assertTrue((tree / "lib.c").is_file())
        self.assertFalse((tree / "build").exists())
        self.assertIn("XB-X-Tvb-Inputs: aaaa", (tree / "debian/control").read_text())
        self.assertFalse((tree / "debian/control.in").exists())
        self.assertFalse((tree / "debian/rules").exists())
        changelog = (tree / "debian/changelog").read_text()
        self.assertTrue(changelog.startswith("lib (0.3-1) trixie; urgency=medium\n"))
        self.assertIn(" -- Us <us@example.org>  ", changelog)


class Deliver(unittest.TestCase):
    def test_a_new_deb_replaces_the_old_and_nothing_partial_stays(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            built, debs = Path(scratch, "built"), Path(scratch, "debs")
            built.mkdir()
            debs.mkdir()
            (debs / "a_1.deb").write_text("old")
            (built / "a_1.deb").write_text("new")
            (built / "a_1.changes").touch()
            build.deliver(built, debs)
            self.assertEqual([p.name for p in debs.iterdir()], ["a_1.deb"])
            self.assertEqual((debs / "a_1.deb").read_text(), "new")


class Environment(RepoTestCase):
    def test_cases(self) -> None:
        shared, own = self.load(), self.load()
        own = replace(own, fields={**own.fields, "Ccache": "12G, ci off"})
        no_cache, ci = replace(CONFIG, cache=False), replace(CONFIG, ci=True)
        cases: list[tuple[str, Recipe, Config, dict[str, str], str | None, str | None]] = [
            ("cache", shared, CONFIG, {}, "/work/ccache", "5G"),
            ("a mounted cache wins", shared, CONFIG, {"CCACHE_DIR": "/ccache"}, "/ccache", "5G"),
            ("CI's shared", shared, ci, {"CCACHE_DIR": "/ccache"}, "/ccache", "5G"),
            ("off in CI", own, ci, {"CCACHE_DIR": "/ccache"}, "/ccache", None),
            (
                "both by Ccache",
                replace(own, fields={**own.fields, "Ccache": "2G"}),
                ci,
                {},
                "/work/ccache/own/lib",
                "2G",
            ),
            (
                "its own, never the mounted one",
                own,
                CONFIG,
                {"CCACHE_DIR": "/c"},
                "/work/ccache/own/lib",
                "12G",
            ),
            ("no cache", shared, no_cache, {}, None, None),
            (
                "no cache, CCACHE_DIR passed through",
                own,
                no_cache,
                {"CCACHE_DIR": "/c"},
                "/c",
                None,
            ),
        ]
        for name, recipe, config, environ, ccache_dir, size in cases:
            only = {"PATH": "/usr/bin", **environ}
            with self.subTest(name), mock.patch.dict("os.environ", only, clear=True):
                env = build.environment(recipe, config, [])
                self.assertEqual(env["DEB_BUILD_OPTIONS"], "noautodbgsym parallel=2")
                self.assertEqual(env.get("CCACHE_DIR"), ccache_dir)
                self.assertEqual(env.get("CCACHE_MAXSIZE"), size)
                self.assertEqual(env["PATH"].startswith("/usr/lib/ccache:"), size is not None)

    def test_a_debug_build_keeps_its_debug_symbols(self) -> None:
        for debug, options in ((False, "noautodbgsym parallel=2"), (True, "parallel=2")):
            with self.subTest(debug=debug):
                env = build.environment(self.load(), replace(CONFIG, debug=debug), [])
                self.assertEqual(env["DEB_BUILD_OPTIONS"], options)
