"""Kernel and module recipes: what they load, key, make, and refuse."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from tests.repo_fixture import SETTINGS
from tvb_build import kernel, linux, plan, recipe

STABLE = "https://git.example.org/linux.git"
KERNEL = f"Source: {STABLE}\nMode: git\nCommit: {'c' * 40}\nKind: kernel\n"
NEXT = KERNEL.replace("c" * 40, "d" * 40) + "Extends: packages/kernel/box\n"
MODULE = "Source: https://example.org/wifi.git\nMode: git\nCommit: {}\nKind: module\nKernels: {}\n"
COMMIT = "a" * 40
MIRROR = "https://mirror.example.org/linux.git"
WIFI = MODULE.format(COMMIT, "box box-next")
RETIRED_WIFI = "Module: wifi\nWhy: the kernel builds it\nSince: 2026-12-21\n"
RETIRED_BOX_NEXT = "Kernel: box-next\nBy: {}\nSince: 2026-12-21\n"
FRAGMENT = 'CONFIG_LOCALVERSION="-tvb-box"\nCONFIG_B=y\n'
CERTS = "Inputs: keyring/regdb/*.x509\n"
BOX_SERIES_REST = "linux/t.patch @debug  # a test hook\ndrivers/x:linux/b.patch\n"


class KernelRepo(unittest.TestCase):
    """packages/kernel/box, box-next on it, packages/modules/wifi for both and codec for neither."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write("packages/kernel/box/recipe", KERNEL + CERTS)
        self.write("packages/kernel/box/config/defconfig", "CONFIG_A=y\n")
        self.write("packages/kernel/box/config/fragment", FRAGMENT)
        self.write("packages/kernel/box/series", "# ours\nlinux/a.patch\n" + BOX_SERIES_REST)
        self.write("packages/kernel/box-next/recipe", NEXT)
        self.write("packages/kernel/box-next/config/fragment", "# CONFIG_B is not set\n")
        self.write("keyring/regdb/key.x509", "key")
        self.write("packages/modules/wifi/recipe", MODULE.format(COMMIT, "box box-next"))
        self.write("packages/modules/wifi/series", "src:wifi/w.patch\n")
        self.write("packages/modules/codec/recipe", MODULE.format(COMMIT, "other"))
        self.write("packages/modules/panel/recipe", MODULE.format(COMMIT, "*-next"))
        self.write(
            "packages/modules/clock/recipe", MODULE.removesuffix("Kernels: {}\n").format(COMMIT)
        )
        for name in ("linux/a.patch", "linux/b.patch", "linux/t.patch", "wifi/w.patch"):
            self.write(f"patches/{name}", name)
        subprocess.run(["git", "-C", str(self.root), "init", "-q"], check=True)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def load(self, folder: str) -> recipe.Recipe:
        return recipe.load(self.root, Path(folder))

    def every(self) -> list[recipe.Recipe]:
        return recipe.every(self.root)


class Stub(KernelRepo):
    """wifi retired: the kernel builds it now."""

    def setUp(self) -> None:
        super().setUp()
        (self.root / "packages/modules/wifi/recipe").unlink()
        (self.root / "packages/modules/wifi/series").unlink()

    def retire(self, kernels: str = "") -> None:
        self.write("packages/retired", RETIRED_WIFI + kernels)

    def wifi(self) -> recipe.Recipe:
        (found,) = [r for r in self.every() if r.relative == "packages/modules/wifi"]
        return found

    def test_its_reason_is_its_one_input(self) -> None:
        self.retire()
        self.assertEqual(self.wifi().upstream.inputs(), ["stub the kernel builds it"])

    def test_it_builds_against_the_kernels_it_names_or_every_one(self) -> None:
        cases = [("every kernel", "", {"box", "box-next"}), ("one", "Kernels: box\n", {"box"})]
        for name, kernels, built in cases:
            with self.subTest(name):
                self.retire(kernels)
                recipes = self.every()
                kernels_of_wifi = {
                    r.name
                    for r in recipes
                    if r.kind == recipe.KERNEL and self.wifi() in linux.modules(r, recipes)
                }
                self.assertEqual(kernels_of_wifi, built)

    def test_one_still_a_recipe_is_refused(self) -> None:
        self.retire()
        self.write("packages/modules/wifi/recipe", WIFI)
        with self.assertRaises(recipe.RecipeError):
            self.every()

    def test_its_package_depends_on_the_new_kernel_and_says_why(self) -> None:
        fields = kernel.stub_fields("wifi", "7.3.9-tvb-box", "7.3.9-2", "the kernel builds it")
        self.assertIn("Depends: linux-image-7.3.9-tvb-box (= 7.3.9-2)\n", fields)
        self.assertIn(" Empty: the kernel builds it. Safe to remove.\n", fields)


class Transitional(KernelRepo):
    """box-next renamed edge, taking over box-next's boxes."""

    def setUp(self) -> None:
        super().setUp()
        (self.root / "packages/kernel/box-next/recipe").unlink()
        (self.root / "packages/kernel/box-next/config/fragment").unlink()
        self.write("packages/kernel/edge/recipe", NEXT)
        self.write("packages/retired", RETIRED_BOX_NEXT.format("edge"))

    def test_its_metapackages_come_first(self) -> None:
        chain = self.load("packages/kernel/edge").chain
        self.assertEqual(
            linux.packages(chain, [], "7.3.11-1", debug=False)[:3],
            ["linux-image-tvb-edge", "linux-image-tvb-box-next", "linux-image-7.3.11-tvb-box"],
        )
        self.assertEqual(
            linux.packages(chain, [], "7.3.11-0+local", debug=True),
            ["linux-image-7.3.11-tvb-box-debug", "linux-headers-7.3.11-tvb-box-debug"],
        )

    def test_the_replaced_metapackage_installs_the_new_kernel(self) -> None:
        fields = kernel.transitional_fields("box-next", "edge", "7.3.11-1")
        self.assertIn("Depends: linux-image-tvb-edge (= 7.3.11-1)\n", fields)
        self.assertIn("Section: oldlibs\n", fields)

    @mock.patch.object(recipe.Recipe, "upstream_version", "7.3.11")
    def test_the_count_goes_on_from_the_replaced_kernel(self) -> None:
        edge = self.load("packages/kernel/edge")
        cases = [
            ("the replaced kernel's, same upstream", "linux-image-tvb-box-next", "7.3.11-11"),
            ("its own", "linux-image-tvb-edge", "7.3.11-11"),
            ("another kernel's", "linux-image-tvb-box", "7.3.11-1"),
        ]
        for name, package, version in cases:
            with self.subTest(name):
                index = [plan.Published(package, "7.3.11-10", "linux-upstream", "", "x")]
                self.assertEqual(plan.decide(edge, "aaaa", index), plan.Decision(version, "new"))

    def test_refused_still_a_recipe_or_into_no_kernel(self) -> None:
        cases = [
            ("still a recipe", "packages/kernel/box-next/recipe", NEXT),
            ("into no kernel", "packages/retired", RETIRED_BOX_NEXT.format("gone")),
        ]
        for name, path, text in cases:
            with self.subTest(name):
                self.write(path, text)
                with self.assertRaises(recipe.RecipeError):
                    self.every()


class Load(KernelRepo):
    def test_series_places_each_patch(self) -> None:
        box = self.load("packages/kernel/box")
        self.assertEqual(
            box.series(),
            [
                (".", self.root / "patches/linux/a.patch"),
                ("drivers/x", self.root / "patches/linux/b.patch"),
            ],
        )
        self.assertEqual(box.binaries, [{"Package": "linux-image-tvb-box", "Architecture": "any"}])
        self.assertEqual(self.load("packages/modules/wifi").binaries, [])

    def test_a_debug_line_applies_in_a_debug_build_alone_in_its_place(self) -> None:
        box = self.load("packages/kernel/box")
        patches = self.root / "patches/linux"
        self.assertEqual([p for _, p in box.series()], [patches / "a.patch", patches / "b.patch"])
        self.assertEqual(
            [p for _, p in box.series(debug=True)],
            [patches / "a.patch", patches / "t.patch", patches / "b.patch"],
        )
        self.assertEqual(
            box.patches, [patches / "a.patch", patches / "t.patch", patches / "b.patch"]
        )

    def test_a_chain_from_the_kernel_extended(self) -> None:
        chain = self.load("packages/kernel/box-next").chain
        self.assertEqual([r.name for r in chain], ["box", "box-next"])
        self.assertEqual(linux.defconfig(chain), self.root / "packages/kernel/box/config/defconfig")
        self.assertEqual(
            linux.fragments(chain),
            [self.root / f"packages/kernel/{n}/config/fragment" for n in ("box", "box-next")],
        )

    def test_refuses_the_unsupported(self) -> None:
        for folder, name, text in [
            ("packages/kernel/box", "recipe", KERNEL + "Kernels: box\n"),
            ("packages/kernel/box", "recipe", KERNEL.replace("git", "path")),
            ("packages/kernel/box", "recipe", KERNEL + "Follow: mainline\n"),
            ("packages/kernel/box", "recipe", KERNEL + "Follow: longterm\n"),
            ("packages/modules/wifi", "recipe", MODULE.format(COMMIT, "box") + "Follow: stable\n"),
            ("packages/modules/wifi", "recipe", MODULE.format(COMMIT, "box") + "Extends: x\n"),
            ("packages/modules/wifi", "series", "wifi/w.patch @debug\n"),
            ("packages/kernel/box", "series", "linux/a.patch @later\n"),
            ("packages/kernel/box", "recipe", KERNEL + "Inputs: keyring/none/*.x509\n"),
            ("packages/modules/wifi", "recipe", MODULE.format(COMMIT, "box") + CERTS),
            (
                "packages/modules/wifi",
                "recipe",
                MODULE.format(COMMIT, "box") + "Matching-Pattern: v(.+)\n",
            ),
        ]:
            with self.subTest(text=text):
                path = self.root / folder / name
                before = path.read_text() if path.is_file() else None
                self.write(f"{folder}/{name}", text)
                with self.assertRaises(recipe.RecipeError):
                    self.load(folder)
                if before is None:
                    path.unlink()
                else:
                    path.write_text(before)

    def test_dpkg_s_series_takes_no_folder(self) -> None:
        self.write("packages/media/lib/recipe", "Source: src/lib\nMode: path\nKind: own\n")
        self.write("packages/media/lib/debian/control", "Source: lib\n")
        self.write("packages/media/lib/series", "drivers/x:linux/b.patch\n")
        with self.assertRaises(recipe.RecipeError):
            self.load("packages/media/lib")


RETIRED_OLD = "Module: old\nWhy: gone\nKernels: box-next\nSince: 2026-12-21\n"
RETIRED_OLDER = "\nKernel: older\nBy: box\nSince: 2026-12-21\n"


class Keys(KernelRepo):
    def keys(self) -> dict[str, str]:
        return plan.keys(self.every(), SETTINGS)

    def moved(self, settings: plan.Settings = SETTINGS) -> set[str]:
        before = plan.keys(self.every(), SETTINGS)
        after = plan.keys(self.every(), settings)
        return {Path(f).name for f in before if f.startswith("packages/kernel/")} & {
            Path(f).name for f in before if before[f] != after[f]
        }

    def test_moved_by_what_the_build_reads(self) -> None:
        cases: list[tuple[str, str, set[str]]] = [
            ("packages/kernel/box/series", "# mine\n\nlinux/a.patch\n" + BOX_SERIES_REST, set()),
            ("patches/linux/t.patch", "a debug hook changed", set()),
            (
                "packages/kernel/box/config/fragment",
                "# a note\n" + FRAGMENT + "CONFIG_A=y\n",
                set(),
            ),
            ("keyring/regdb/README.md", "what the keys are", set()),
            ("packages/kernel/box/recipe", KERNEL.replace(STABLE, MIRROR) + CERTS, set()),
            ("packages/modules/wifi/recipe", MODULE.format(COMMIT, "box box-next other"), set()),
            ("packages/modules/wifi/recipe", WIFI + "Make-Args: A=1 B=2\n", {"box", "box-next"}),
            ("packages/modules/wifi/recipe", WIFI + "Make-Args:\n A=1\n B=2\n", set()),
            ("packages/modules/wifi/series", "", {"box", "box-next"}),
            ("packages/modules/codec/recipe", MODULE.format("b" * 40, "other"), set()),
            ("packages/kernel/box/config/fragment", "CONFIG_C=y\n", {"box", "box-next"}),
            ("packages/kernel/box-next/config/fragment", "", {"box-next"}),
            ("keyring/regdb/key.x509", "another", {"box", "box-next"}),
            ("packages/kernel/box/config/defconfig", "CONFIG_D=y\n", {"box", "box-next"}),
            ("packages/kernel/box/series", "linux/a.patch\n", {"box"}),
            ("patches/linux/a.patch", "changed", {"box"}),
            ("packages/kernel/box/recipe", KERNEL.replace("c" * 40, "e" * 40) + CERTS, {"box"}),
            ("packages/retired", RETIRED_OLD, {"box-next"}),
            ("packages/retired", RETIRED_OLD.replace("gone", "went"), {"box-next"}),
            ("packages/retired", RETIRED_OLD.replace("gone", "went") + RETIRED_OLDER, {"box"}),
        ]
        for name, text, moved in cases:
            with self.subTest(name=name, text=text):
                before = self.keys()
                self.write(name, text)
                after = self.keys()
                changed = {Path(f).name for f in before if f.startswith("packages/kernel/")} & {
                    Path(f).name for f in before if before[f] != after[f]
                }
                self.assertEqual(changed, moved)

    def test_moved_by_the_toolchain_and_a_debug_build_s_hooks(self) -> None:
        toolchain = replace(SETTINGS, toolchain="gcc 15.1.0, GNU ld 2.45")
        self.assertEqual(self.moved(toolchain), {"box", "box-next"})
        debug = replace(SETTINGS, debug=True)
        before = plan.keys(self.every(), debug)
        self.write("patches/linux/t.patch", "a debug hook changed")
        self.assertNotEqual(plan.keys(self.every(), debug), before)


class Packages(KernelRepo):
    def test_named_by_the_last_fragment_s_release(self) -> None:
        chain = self.load("packages/kernel/box-next").chain
        drivers = [self.load("packages/modules/wifi")]
        self.assertEqual(
            linux.packages(chain, drivers, "7.3.9-2", debug=False),
            [
                "linux-image-tvb-box-next",
                "linux-image-7.3.9-tvb-box",
                "linux-headers-7.3.9-tvb-box",
                "tvb-wifi-modules-7.3.9-tvb-box",
            ],
        )
        self.assertEqual(
            linux.packages(chain, [], "7.3.9-0+local", debug=True),
            ["linux-image-7.3.9-tvb-box-debug", "linux-headers-7.3.9-tvb-box-debug"],
        )

    def test_modules_by_their_kernels(self) -> None:
        recipes = self.every()
        cases = [("box", ["clock", "wifi"]), ("box-next", ["clock", "panel", "wifi"])]
        for name, expected in cases:
            with self.subTest(name):
                kernel_recipe = self.load(f"packages/kernel/{name}")
                found = sorted(m.name for m in linux.modules(kernel_recipe, recipes))
                self.assertEqual(found, expected)

    def test_a_published_kernel_s_debs_by_name(self) -> None:
        recipes = self.every()
        box = self.load("packages/kernel/box")
        published = [
            plan.Published(name, version, "linux-upstream", f"./{name}.deb", "")
            for name, version in [
                ("linux-image-6.18.68-tvb-box", "6.18.68-1"),
                ("tvb-wifi-modules-6.18.68-tvb-box", "6.18.68-1"),
                ("linux-image-6.18.68-tvb-other", "6.18.68-1"),
                ("linux-image-6.18.67-tvb-box", "6.18.67-1"),
            ]
        ]
        decision = plan.Decision("6.18.68-1", "published")
        found = plan.debs_of(box, recipes, decision, published)
        self.assertEqual(
            [p.package for p in found],
            ["linux-image-6.18.68-tvb-box", "tvb-wifi-modules-6.18.68-tvb-box"],
        )


class Config(unittest.TestCase):
    def test_the_last_line_naming_an_option_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "first", Path(tmp) / "second"
            first.write_text("CONFIG_A=y\nCONFIG_B=m\n# a comment\n")
            second.write_text("# CONFIG_A is not set\nCONFIG_C=n\n")
            wanted = linux.wanted_options([first, second])
        expected = {
            "CONFIG_A": "# CONFIG_A is not set",
            "CONFIG_B": "CONFIG_B=m",
            "CONFIG_C": "# CONFIG_C is not set",
        }
        self.assertEqual(wanted, expected)

    def test_dropped(self) -> None:
        config = "CONFIG_A=y\n# CONFIG_B is not set\n"
        for option, wanted, expected in [
            ("CONFIG_A", "CONFIG_A=y", False),
            ("CONFIG_A", "CONFIG_A=m", True),
            ("CONFIG_A", "# CONFIG_A is not set", True),
            ("CONFIG_B", "# CONFIG_B is not set", False),
            ("CONFIG_C", "# CONFIG_C is not set", False),
        ]:
            with self.subTest(wanted=wanted):
                self.assertEqual(kernel.dropped(config, option, wanted), expected)
