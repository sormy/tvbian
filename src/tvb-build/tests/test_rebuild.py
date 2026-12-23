"""When a recipe rebuilds and when it does not, a scenario a test, each modelled on our packages."""

from __future__ import annotations

import os
import subprocess
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.repo_fixture import RECIPE, SETTINGS, RepoTestCase
from tests.test_build import CONFIG
from tests.test_recipe import APP_CONTROL
from tvb_build import build, plan, recipe, source
from tvb_build.recipe import RecipeError
from tvb_build.source import SourceError

LIB = "packages/media/lib"
APP = "packages/desktop/app"
APP_RECIPE = RECIPE.replace("src/lib", "src/app")
FIRMWARE = "packages/modules/fw"
FIRMWARE_RECIPE = "Source: firmware/fw\nMode: files\nKind: own\n"
FIRMWARE_CONTROL = "Source: fw\n\nPackage: fw\nArchitecture: all\nDescription: firmware\n"
# tvb-base's dh-exec arrows, tvb-archive-keyring's debian/ file, a folder and two sources a line
FIRMWARE_INSTALL = """#!/usr/bin/dh-exec
# the chip's firmware
fw.bin usr/lib/firmware/
vdec/a.bin => usr/lib/firmware/a.bin
conf/one.conf conf/two.conf etc/fw/
themes usr/share/fw/
debian/fw.sources etc/apt/sources.list.d/
"""
FIRMWARE_INPUTS = [
    "conf/one.conf",
    "conf/two.conf",
    "fw.bin",
    "themes/dark/close.svg",
    "vdec/a.bin",
]


class KeyChanges(RepoTestCase):
    def moved(self, name: str, text: str) -> set[str]:
        """The folders whose keys a change to name moves."""
        before = plan.keys(recipe.every(self.root), SETTINGS)
        self.write(name, text)
        after = plan.keys(recipe.every(self.root), SETTINGS)
        return {folder for folder in after if after[folder] != before[folder]}


class Linked(KeyChanges):
    """app builds with lib's liblib-dev: as ffmpeg links rkmpp's statically, as labwc links
    wlroots' dynamically."""

    def setUp(self) -> None:
        super().setUp()
        self.write(f"{APP}/recipe", APP_RECIPE)
        self.write(f"{APP}/debian/control", APP_CONTROL)
        self.write("src/app/Makefile", "VERSION = 1.0\n")
        self.write("src/app/app.c", "int app;\n")

    def test_a_static_library_rebuilds_what_links_it(self) -> None:
        self.write(f"{APP}/recipe", APP_RECIPE + "Static-Build-Depends: liblib-dev\n")
        self.assertEqual(self.moved("src/lib/lib.c", "int lib2;\n"), {LIB, APP})

    def test_a_dynamic_library_rebuilds_alone(self) -> None:
        self.assertEqual(self.moved("src/lib/lib.c", "int lib2;\n"), {LIB})

    def test_what_links_a_library_rebuilds_alone(self) -> None:
        self.write(f"{APP}/recipe", APP_RECIPE + "Static-Build-Depends: liblib-dev\n")
        self.assertEqual(self.moved("src/app/app.c", "int app2;\n"), {APP})

    def test_static_names_a_build_dependency_of_ours_alone(self) -> None:
        # ours but not built with; built with but Debian's
        for name in ["lib-tools", "pkg-config"]:
            with self.subTest(name=name):
                self.write(f"{APP}/recipe", APP_RECIPE + f"Static-Build-Depends: {name}\n")
                with self.assertRaises(RecipeError):
                    plan.keys(recipe.every(self.root), SETTINGS)


# a -dev deb's files: rockchip-mpp's ships its library as an archive alone
ARCHIVE = ["./usr/include/lib.h", "./usr/lib/aarch64-linux-gnu/liblib.a"]
SHARED = [*ARCHIVE, "./usr/lib/aarch64-linux-gnu/liblib.so.1.0"]


class StaticChecked(RepoTestCase):
    """Static-Build-Depends is the recipe's word; the build checks it against our dependency's
    deb."""

    def check(
        self,
        declared: str,
        shipped: list[str] | None,
        control: str = APP_CONTROL,
        under: list[str] | None = None,
    ) -> None:
        self.write(f"{APP}/recipe", APP_RECIPE + declared)
        self.write(f"{APP}/debian/control", control)
        self.write("src/app/Makefile", "VERSION = 1.0\n")
        self.write("src/app/app.c", "int app;\n")
        debs = self.root / "debs"
        deb = debs / "liblib-dev_0.3-1_arm64.deb"
        if shipped is None:
            deb.unlink(missing_ok=True)
        else:
            self.write("debs/liblib-dev_0.3-1_arm64.deb", "deb")
        app = recipe.load(self.root, self.root / APP)
        with mock.patch.object(build, "deb_paths", return_value=shipped):
            build.check_ours(
                app,
                {"liblib-dev", "lib-tools"},
                debs,
                "arm64",
                build.profiles(app) if under is None else under,
            )

    def test_accepted(self) -> None:
        cases: list[tuple[str, list[str]]] = [
            ("Static-Build-Depends: liblib-dev\n", ARCHIVE),
            ("", SHARED),
        ]
        for declared, shipped in cases:
            with self.subTest(declared=declared):
                self.check(declared, shipped)

    def test_refused(self) -> None:
        cases: list[tuple[str, str, list[str] | None]] = [
            ("static, undeclared", "", ARCHIVE),
            ("declared, shared", "Static-Build-Depends: liblib-dev\n", SHARED),
            ("ours, unbuilt", "", None),
        ]
        for name, declared, shipped in cases:
            with self.subTest(name), self.assertRaises(RecipeError):
                self.check(declared, shipped)

    def test_a_deb_s_contents_read_by_column(self) -> None:
        listing = (
            "drwxr-xr-x root/root         0 2026-12-06 10:00 ./usr/lib/\n"
            "-rw-r--r-- root/root      4096 2026-12-06 10:00 ./usr/lib/liblib.a\n"
            "lrwxrwxrwx root/root         0 2026-12-06 10:00 ./usr/lib/liblib.so -> liblib.so.1\n"
            "-rw-r--r-- root/root        10 2026-12-06 10:00 ./usr/share/my file.txt\n"
        )
        self.assertEqual(
            build.contents_paths(listing),
            ["./usr/lib/", "./usr/lib/liblib.a", "./usr/lib/liblib.so", "./usr/share/my file.txt"],
        )

    def test_ours_its_tests_alone_need_may_be_unbuilt_but_for_them(self) -> None:
        # as tvb-va-driver's gstreamer1.0-tools <!nocheck>, which our own code's build skips
        tests_only = APP_CONTROL.replace("liblib-dev (>= 0.3) [arm64]", "liblib-dev <!nocheck>")
        self.check("", None, tests_only)
        with self.assertRaisesRegex(RecipeError, "ours and unbuilt"):
            self.check("", None, tests_only, under=[])

    def test_what_a_build_installs_by_its_profiles(self) -> None:
        control = (
            "Source: app\nBuild-Depends: always, tests <!nocheck>, docs <!nodoc>,\n"
            " cross <cross>, either <!nocheck> <cross>, both <!nocheck !nodoc>,\n"
            " twice, twice <!nocheck>, x86 [amd64 i386], not-arm [!arm64 !armhf],\n"
            " on-arm [linux-arm64], not-x86 [!amd64], x86-tests [amd64] <!nocheck>,\n"
            " first | second, x86-first [amd64] | fallback, tested <!nocheck> | untested\n"
        )
        self.write(f"{APP}/recipe", APP_RECIPE)
        self.write(f"{APP}/debian/control", control + "\nPackage: app\nArchitecture: any\n")
        self.write("src/app/Makefile", "VERSION = 1.0\n")
        app = recipe.load(self.root, self.root / APP)
        # unrestricted on arm64, or restricted to it; of alternatives, the first arm64 admits
        every = {"always", "twice", "on-arm", "not-x86", "first", "fallback"}
        cases: list[tuple[list[str], set[str]]] = [
            ([], every | {"tests", "docs", "either", "both", "tested"}),
            (["nocheck"], every | {"docs", "untested"}),
            (["nocheck", "cross"], every | {"docs", "cross", "either", "untested"}),
            (["nodoc"], every | {"tests", "either", "tested"}),
        ]
        for profiles, installed in cases:
            with self.subTest(profiles=profiles):
                self.assertEqual(app.build_depends_under(profiles, "arm64"), installed)


# src/lib laid out as src/rkhdrvivid: its docs, its tests and its example beside its code
OWN_CODE_EXTRAS = ["README.md", "test/units.c", "tests/test_lib.py", "example.c"]
IGNORED = ["**/*.md", "test", "tests", "example.c"]


def ignoring(*lines: str) -> str:
    """The fixture's recipe with Ignore-Inputs, one line each."""
    return RECIPE + "Ignore-Inputs:\n" + "".join(f" {line}\n" for line in lines)


class OwnCode(KeyChanges):
    """src/lib as src/rkhdrvivid: every file of its folder is an input but what Ignore-Inputs
    ignores, as .gitignore does; its README, tests and example are ignored."""

    def setUp(self) -> None:
        super().setUp()
        for name in OWN_CODE_EXTRAS:
            self.write(f"src/lib/{name}", f"{name}\n")
        self.write(f"{LIB}/recipe", ignoring(*IGNORED))

    def inputs(self) -> list[str]:
        upstream = self.load().upstream
        assert isinstance(upstream, source.FilesSource)
        return [str(f) for f in upstream.files()]

    def test_what_rebuilds_it(self) -> None:
        cases: list[tuple[str, str, set[str]]] = [
            ("src/lib/lib.c", "int lib2;\n", {LIB}),
            ("src/lib/Makefile", "VERSION = 0.3\nall: lib\n", {LIB}),
            ("src/lib/README.md", "# lib\n", set()),
            ("src/lib/example.c", "int example2;\n", set()),
            ("src/lib/test/units.c", "int units2;\n", set()),
            ("src/lib/tests/test_lib.py", "import lib\n", set()),
            (f"{LIB}/debian/rules", "#!/usr/bin/make -f\n", {LIB}),
            *[
                (f"{LIB}/{junk}", "junk\n", set())
                for junk in [
                    ".DS_Store",
                    "debian/rules~",
                    "debian/.rules.swp",
                    "debian/rules.orig",
                    "debian/control.rej",
                    "__pycache__/x.cpython-313.pyc",
                ]
            ],
        ]
        for name, text, moved in cases:
            with self.subTest(name=name):
                self.assertEqual(self.moved(name, text), moved)

    def test_a_new_file_of_any_kind_is_an_input_with_no_recipe_change(self) -> None:
        for name in ["new.c", "asm/new.S", "include/new.inc"]:
            with self.subTest(name=name):
                self.assertEqual(self.moved(f"src/lib/{name}", "new\n"), {LIB})
                self.assertIn(name, self.inputs())

    def test_without_ignore_inputs_every_file_is_one(self) -> None:
        self.write(f"{LIB}/recipe", RECIPE)
        self.assertEqual(self.inputs(), sorted(["Makefile", "lib.c", *OWN_CODE_EXTRAS]))

    def test_ignore_inputs_is_a_path_source_s_alone(self) -> None:
        self.write(f"{LIB}/recipe", ignoring("README.md").replace("path", "files"))
        with self.assertRaises(RecipeError):
            self.load()

    def test_a_field_changing_no_deb_moves_nothing(self) -> None:
        before = self.key()
        for field in ["Held: no person has used it yet\n", "Ccache: 12G, ci off\n"]:
            with self.subTest(field=field):
                self.write(f"{LIB}/recipe", ignoring(*IGNORED) + field)
                self.assertEqual(self.key(), before)

    def test_its_version_file_must_be_an_input(self) -> None:
        self.write(f"{LIB}/recipe", ignoring(*IGNORED, "Makefile"))
        with self.assertRaises(SourceError):
            self.load().version("1")

    def test_ignored_as_gitignore_does(self) -> None:
        for name in ["src/a.c", "src/b.h", "src/sub/c.c", "src/sub/deep/d.c", "x1.c", "x2.c"]:
            self.write(f"src/lib/{name}", "x\n")
        self.write("src/lib/my file.c", "x\n")
        code = ["Makefile", "lib.c", "my file.c", "x1.c", "x2.c"]
        source_tree = ["src/a.c", "src/b.h", "src/sub/c.c", "src/sub/deep/d.c"]
        cases: list[tuple[list[str], list[str]]] = [
            ([], [*code, *source_tree]),
            (["src"], code),
            (["src/*.c"], [*code, "src/b.h", "src/sub/c.c", "src/sub/deep/d.c"]),
            (["src/**/*.c"], [*code, "src/b.h"]),
            (["x?.c"], ["Makefile", "lib.c", "my file.c", *source_tree]),
            (["x[2].c"], ["Makefile", "lib.c", "my file.c", "x1.c", *source_tree]),
            (["'my *.c'"], ["Makefile", "lib.c", "x1.c", "x2.c", *source_tree]),
            # a folder a glob names takes every file under it
            (["src/*"], code),
            # the last line naming a file decides, ! taking it back
            (["src", "!src/sub/c.c"], [*code, "src/sub/c.c"]),
            (["src", "!src/sub", "src/sub/deep"], [*code, "src/sub/c.c"]),
        ]
        for lines, files in cases:
            with self.subTest(lines=lines):
                self.write(f"{LIB}/recipe", ignoring(*IGNORED, *lines))
                self.assertEqual(self.inputs(), sorted(files))

    def test_a_line_changing_nothing_is_refused(self) -> None:
        cases: list[list[str]] = [
            ["gone.c"],
            ["!lib.c"],
            ["README.md"],
            ["test", "test/units.c"],
            ["**"],
        ]
        for lines in cases:
            with self.subTest(lines=lines):
                self.write(f"{LIB}/recipe", ignoring(*IGNORED, *lines))
                with self.assertRaises(SourceError):
                    self.key()

    def test_a_malformed_line_is_refused(self) -> None:
        for line in ["'my file.c", "/etc/passwd", "../other", "src/../../x", "."]:
            with self.subTest(line=line):
                self.write(f"{LIB}/recipe", ignoring(*IGNORED, line))
                with self.assertRaises(RecipeError):
                    self.load()

    def test_patterns_one_way_written(self) -> None:
        cases: list[tuple[str, str]] = [
            ("src", "src"),
            ("./src", "src"),
            ("src/", "src"),
            ("src//a.c", "src/a.c"),
            ("./src/./a.c", "src/a.c"),
        ]
        for written, normal in cases:
            with self.subTest(written=written):
                self.assertEqual(recipe.normal_pattern(Path("r"), written), normal)

    def test_how_ignore_inputs_is_written_moves_nothing(self) -> None:
        before = self.key()
        for lines in [
            ["tests", "test", "**/*.md", "example.c"],
            ["./**/*.md", "test/", "./tests", "example.c"],
            ["**/*.md test tests example.c"],
        ]:
            with self.subTest(lines=lines):
                self.write(f"{LIB}/recipe", ignoring(*lines))
                self.assertEqual(self.key(), before)

    def test_its_build_gets_its_inputs_alone_and_its_test_the_whole_folder(self) -> None:
        upstream = self.load().upstream
        assert isinstance(upstream, source.FilesSource)
        for given, files in [
            (upstream, ["Makefile", "lib.c"]),
            (upstream.whole(), sorted(["Makefile", "lib.c", *OWN_CODE_EXTRAS])),
        ]:
            with self.subTest(files=files):
                into = self.root / "unpacked" / str(len(files))
                given.unpack(into)
                found = sorted(str(f.relative_to(into)) for f in into.rglob("*") if f.is_file())
                self.assertEqual(found, files)

    def test_its_changelog_dates_from_its_inputs_alone(self) -> None:
        dated = build.changed_at(self.load())
        self.commit("src/lib/README.md", "# lib\n", dated + 100)
        self.assertEqual(build.changed_at(self.load()), dated)
        self.commit("src/lib/lib.c", "int lib2;\n", dated + 200)
        self.assertEqual(build.changed_at(self.load()), dated + 200)

    def commit(self, name: str, text: str, stamp: int) -> None:
        self.write(name, text)
        date = f"@{stamp} +0000"
        env = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.org"]
        subprocess.run([*git, "add", name], check=True)
        subprocess.run([*git, "commit", "-qm", name], check=True, env=env)


class InstalledFiles(KeyChanges):
    """A files recipe as tvb-desktop's or a firmware's: the files its install lists name build it;
    the worklog and README beside them do not."""

    def setUp(self) -> None:
        super().setUp()
        self.write(f"{FIRMWARE}/recipe", FIRMWARE_RECIPE)
        self.write(f"{FIRMWARE}/debian/control", FIRMWARE_CONTROL)
        self.write(f"{FIRMWARE}/debian/fw.install", FIRMWARE_INSTALL)
        self.write(f"{FIRMWARE}/debian/fw.sources", "Types: deb\n")
        for name in [*FIRMWARE_INPUTS, "README.md", "worklog.md"]:
            self.write(f"firmware/fw/{name}", name)

    def firmware(self) -> recipe.Recipe:
        return recipe.load(self.root, self.root / FIRMWARE)

    def test_its_install_lists_name_its_inputs(self) -> None:
        upstream = self.firmware().upstream
        assert isinstance(upstream, source.FilesSource)
        self.assertEqual([str(f) for f in upstream.files()], FIRMWARE_INPUTS)

    def test_what_rebuilds_it(self) -> None:
        cases: list[tuple[str, set[str]]] = [
            ("firmware/fw/fw.bin", {FIRMWARE}),
            ("firmware/fw/themes/dark/close.svg", {FIRMWARE}),
            ("firmware/fw/themes/light/close.svg", {FIRMWARE}),
            (f"{FIRMWARE}/debian/fw.sources", {FIRMWARE}),
            ("firmware/fw/README.md", set()),
            ("firmware/fw/worklog.md", set()),
        ]
        for name, moved in cases:
            with self.subTest(name=name):
                self.assertEqual(self.moved(name, "changed\n"), moved)

    def test_a_listed_file_missing_is_refused(self) -> None:
        self.write(f"{FIRMWARE}/debian/fw.install", FIRMWARE_INSTALL + "gone.bin usr/lib/\n")
        with self.assertRaises(SourceError):
            self.firmware().upstream.inputs()

    def test_a_line_s_sources_normalised(self) -> None:
        cases: list[tuple[str, list[str]]] = [
            ("fw.bin usr/lib/firmware/", ["fw.bin"]),
            ("./fw.bin usr/lib/", ["fw.bin"]),
            ("themes/ usr/share/", ["themes"]),
            ("a.bin  b.bin   usr/lib/", ["a.bin", "b.bin"]),
            ("themes", ["themes"]),
            ("fw.bin => usr/lib/renamed.bin", ["fw.bin"]),
            # debhelper splits on whitespace alone: a space in a name is a glob's ?
            ("my?file.bin usr/lib/", ["my?file.bin"]),
        ]
        for line, sources in cases:
            with self.subTest(line=line):
                self.assertEqual(recipe.install_line_sources(Path("fw.install"), line), sources)

    def test_a_dh_exec_form_no_input_reads_is_refused(self) -> None:
        for line in ["[arm64] fw.bin usr/lib/", "${DEB_HOST_MULTIARCH}/x usr/lib/", "$(cmd) usr/"]:
            with self.subTest(line=line):
                self.write(f"{FIRMWARE}/debian/fw.install", FIRMWARE_INSTALL + line + "\n")
                with self.assertRaises(RecipeError):
                    self.firmware()

    def test_a_folder_no_install_list_names_is_refused(self) -> None:
        (self.root / FIRMWARE / "debian/fw.install").unlink()
        with self.assertRaises(RecipeError):
            self.firmware()


class TestsApart(RepoTestCase):
    """Our own code builds without its tests, which a test build of its whole folder runs; an
    upstream's builds with its own."""

    def profiles(self, given: recipe.Recipe) -> list[str]:
        with mock.patch("tvb_build.build.build_tree") as build_tree:
            build_tree.return_value = self.root / "stage/lib/src"
            build.build(given, "0.3-1", "aaaa", replace(CONFIG, debs=self.root / "debs"))
        profiles: list[str] = build_tree.call_args.args[4]
        return profiles

    def test_which_build_skips_its_tests(self) -> None:
        upstream = "Source: https://example.org/lib.git\nMode: git\nKind: own\n"
        self.write("packages/media/up/recipe", upstream + "Matching-Pattern: refs/tags/v(.*)\n")
        self.write("packages/media/up/debian/control", "Source: up\n\nPackage: up\n")
        self.write(f"{FIRMWARE}/recipe", FIRMWARE_RECIPE.replace("firmware/fw", "fw.bin"))
        self.write(f"{FIRMWARE}/debian/control", FIRMWARE_CONTROL)
        self.write("fw.bin", "firmware")
        for given, profiles in [
            (self.load(), [build.NOCHECK]),
            (recipe.load(self.root, self.root / "packages/media/up"), []),
            (recipe.load(self.root, self.root / FIRMWARE), []),
        ]:
            with self.subTest(given=given.relative):
                self.assertEqual(self.profiles(given), profiles)

    def test_nocheck_reaches_debhelper_and_apt(self) -> None:
        env = build.environment(self.load(), CONFIG, [build.NOCHECK])
        self.assertIn(build.NOCHECK, env["DEB_BUILD_OPTIONS"].split())
        self.assertEqual(env["DEB_BUILD_PROFILES"], build.NOCHECK)


class BuildFormat(RepoTestCase):
    """tvb-build's own code is no input: its build format, bumped when a deb's content changes."""

    def test_a_bump_rebuilds_every_package(self) -> None:
        before = self.key()
        with mock.patch.object(plan, "BUILD_FORMAT", plan.BUILD_FORMAT + 1):
            self.assertNotEqual(self.key(), before)

    def test_its_code_is_not_read(self) -> None:
        tool = Path(plan.__file__).resolve().parent
        read: list[Path] = []
        original = Path.read_bytes

        def recording(path: Path) -> bytes:
            read.append(path.resolve())
            return original(path)

        with mock.patch.object(Path, "read_bytes", recording):
            self.key()
        self.assertTrue(read)
        self.assertEqual([p for p in read if p.is_relative_to(tool)], [])
