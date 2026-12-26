"""prune: the tree it refuses, the rounds it prints, the sets it writes."""

import contextlib
import io
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from patch_sweep import prune, sweep
from patch_sweep.common import Row

X = "drivers/x.c"
Y = "drivers/y.c"

A_PATCH = f"diff --git a/{X} b/{X}\n--- a/{X}\n+++ b/{X}\n@@ -1,3 +1,3 @@\n 1\n-2\n+two\n 3\n"
B_PATCH = f"diff --git a/{Y} b/{Y}\n--- a/{Y}\n+++ b/{Y}\n@@ -1 +1,2 @@\n z\n+z2\n"


def kernel_tree(root: Path, x: str = "1\n2\n3\n") -> Path:
    """A kernel-shaped git tree: the driver files, a Makefile and the merge script the configure
    step needs, all in one root commit."""
    tree = root / "tree"
    (tree / "drivers").mkdir(parents=True)
    (tree / X).write_text(x)
    (tree / Y).write_text("z\n")
    (tree / "Makefile").write_text("olddefconfig:\n\t@true\n")
    scripts = tree / "scripts" / "kconfig"
    scripts.mkdir(parents=True)
    merge = scripts / "merge_config.sh"
    merge.write_text('#!/bin/sh\ncat "$3" >> "$2"\n')
    merge.chmod(merge.stat().st_mode | stat.S_IXUSR)
    for command in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "base"]):
        subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", *command],
            cwd=tree,
            check=True,
            capture_output=True,
        )
    return tree


def work_of(root: Path) -> tuple[Path, Path]:
    """A work folder with both patches and the check tsv naming them."""
    work = root / "work"
    (work / "src").mkdir(parents=True)
    (work / "src" / "a.patch").write_text(A_PATCH)
    (work / "src" / "b.patch").write_text(B_PATCH)
    check = work / "check-rockchip-7.3.tsv"
    rows = [
        Row("applies", "rockchip", "7.3", "drivers", f"patch {n}", f"armbian:src/{n}", "", "k")
        for n in ("a.patch", "b.patch")
    ]
    sweep.write(check, rows)
    return work, check


def config_of(root: Path) -> Path:
    config = root / "config"
    config.mkdir()
    (config / "defconfig").write_text("CONFIG_X=y\n")
    (config / "fragment").write_text("# fragment\n")
    return config


def run_prune(work: Path, tree: Path, check: Path, config: Path, build: str) -> io.StringIO:
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        prune.prune(work, tree, check, config, build)
    return printed


def fail_once_script(root: Path, file: str) -> str:
    """A build command that fails naming file once, then passes."""
    script = root / "build.sh"
    script.write_text(
        f'#!/bin/sh\nn=$(cat "{root}/count" 2>/dev/null || echo 0)\n'
        f'echo $((n + 1)) > "{root}/count"\n[ "$n" -ge 1 ] && exit 0\n'
        f'echo "{file}:1:1: error: boom"\nexit 1\n'
    )
    return f"sh {script}"


class Prune(unittest.TestCase):
    def test_a_failing_file_blames_the_last_patch_that_touched_it(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = kernel_tree(root)
            work, check = work_of(root)
            build = fail_once_script(root, X)
            printed = run_prune(work, tree, check, config_of(root), build)
            kept = (work / "kept-rockchip-7.3.txt").read_text()
            dropped = (work / "dropped-rockchip-7.3.txt").read_text()
            x_now = (tree / X).read_text()
            commits = subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=tree,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
        self.assertEqual(kept, f"{work}/src/b.patch\n")
        self.assertEqual(dropped, f"a.patch\t{X} fails to build\n")
        self.assertEqual(x_now, "1\n2\n3\n")
        self.assertEqual(commits, "2\n")
        self.assertIn("round 1: 2 kept, build rc 1", printed.getvalue())
        self.assertIn("round 2: 1 kept, build rc 0", printed.getvalue())

    def test_a_whole_dts_is_added_and_blamed_by_its_file(self) -> None:
        dts = "arch/arm64/boot/dts/rockchip/box.dts"
        for build, kept_expected in (("true", ["a.patch", "box.dts"]), ("fail", ["a.patch"])):
            with self.subTest(build=build), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                tree = kernel_tree(root)
                work, check = work_of(root)
                (work / "src" / "box.dts").write_text("/dts-v1/;\n")
                rows = [
                    Row("applies", "rockchip", "7.3", "k", n, f"armbian:src/{n}", files, "k")
                    for n, files in (("a.patch", X), ("box.dts", dts))
                ]
                sweep.write(check, rows)
                command = fail_once_script(root, dts) if build == "fail" else build
                run_prune(work, tree, check, config_of(root), command)
                kept = (work / "kept-rockchip-7.3.txt").read_text().splitlines()
                self.assertEqual([Path(patch).name for patch in kept], kept_expected)
                self.assertEqual((tree / dts).exists(), build == "true")

    def test_paths_relative_to_here_are_found_from_the_tree(self) -> None:
        with tempfile.TemporaryDirectory() as name, contextlib.chdir(name):
            root = Path()
            tree = kernel_tree(root)
            work, check = work_of(root)
            run_prune(work, tree, check, config_of(root), "true")
            kept = (work / "kept-rockchip-7.3.txt").read_text()
        self.assertEqual(kept, "work/src/a.patch\nwork/src/b.patch\n")

    def test_a_tree_with_a_foreign_commit_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = kernel_tree(root)
            (tree / Y).write_text("changed\n")
            subprocess.run(["git", "add", "-A"], cwd=tree, check=True, capture_output=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.email=o@x",
                    "-c",
                    "user.name=other",
                    "commit",
                    "-qm",
                    "foreign",
                ],
                cwd=tree,
                check=True,
                capture_output=True,
            )
            work, check = work_of(root)
            with self.assertRaises(ValueError):
                run_prune(work, tree, check, config_of(root), "true")

    def test_an_excluded_patch_is_dropped_before_building(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = kernel_tree(root)
            work, check = work_of(root)
            (work / "exclude-rockchip-7.3.txt").write_text("a.patch\tmarked do-not-merge\n")
            run_prune(work, tree, check, config_of(root), "true")
            kept = (work / "kept-rockchip-7.3.txt").read_text()
            dropped = (work / "dropped-rockchip-7.3.txt").read_text()
        self.assertEqual(kept, f"{work}/src/b.patch\n")
        self.assertEqual(dropped, "a.patch\tmarked do-not-merge\n")

    def test_a_patch_that_no_longer_applies_is_dropped_and_the_round_goes_on(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = kernel_tree(root, x="1\n2\nfour\n")
            work, check = work_of(root)
            # a hunk whose every line misses the file: no fuzz can rescue it
            (work / "src" / "a.patch").write_text(
                f"diff --git a/{X} b/{X}\n--- a/{X}\n+++ b/{X}\n@@ -1,3 +1,3 @@\n"
                " one\n-two\n+TWO\n three\n"
            )
            run_prune(work, tree, check, config_of(root), "true")
            kept = (work / "kept-rockchip-7.3.txt").read_text()
            dropped = (work / "dropped-rockchip-7.3.txt").read_text()
            status = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=tree,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.splitlines()
        self.assertEqual(kept, f"{work}/src/b.patch\n")
        self.assertIn("a.patch\tno longer applies once others are dropped", dropped)
        # the configure step leaves .config untracked; no tracked file is left changed
        self.assertEqual([line for line in status if not line.startswith("??")], [])

    def test_a_failing_file_no_patch_touched_ends_it_unbuilt(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = kernel_tree(root)
            work, check = work_of(root)
            build = fail_once_script(root, "drivers/unknown.c").replace(
                '[ "$n" -ge 1 ] && exit 0\n', ""
            )
            with contextlib.redirect_stdout(io.StringIO()):
                builds = prune.prune(work, tree, check, config_of(root), build)
            stuck = (work / "prune-rockchip-7.3-stuck.log").read_text()
            kept = (work / "kept-rockchip-7.3.txt").read_text()
        self.assertFalse(builds)
        self.assertIn("drivers/unknown.c:1:1: error", stuck)
        self.assertEqual(kept, f"{work}/src/a.patch\n{work}/src/b.patch\n")


if __name__ == "__main__":
    unittest.main()
