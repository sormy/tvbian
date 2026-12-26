"""A check's conflicts sorted: present, upstream, ours, moved — and the tree left alone."""

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from patch_sweep import classify, sweep
from patch_sweep.common import Row

X = "drivers/gpu/drm/lima/x.c"
Y = "drivers/gpu/drm/lima/y.c"
OURS = "drivers/gpu/drm/lima/old.c"


def touch(file: str) -> str:
    """A patch appending one line after "a" in file: the line is "<stem>-line"."""
    return (
        f"diff --git a/{file} b/{file}\n--- a/{file}\n+++ b/{file}\n"
        f"@@ -1 +1,2 @@\n a\n+{Path(file).stem}-line\n"
    )


def scenario(root: Path, tree_files: dict[str, str]) -> tuple[Path, Path]:
    """A git tree of tree_files and a work folder for the patches."""
    tree = root / "tree"
    for name, content in tree_files.items():
        path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    for command in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "base"]):
        subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", *command],
            cwd=tree,
            check=True,
            capture_output=True,
        )
    work = root / "work"
    (work / "src").mkdir(parents=True)
    return tree, work


def run_classify(
    work: Path, tree: Path, check: Path, overlap: set[str], upstream: Path | None
) -> None:
    with contextlib.redirect_stdout(io.StringIO()):
        classify.classify(work, tree, check, overlap, upstream)


def row_for(name: str) -> Row:
    """A conflict row naming the patch as a check's tsv carries it: source, then its work path."""
    return Row(
        "conflict",
        "rockchip",
        "7.3",
        "drivers/gpu/drm",
        f"a line in {name}",
        f"armbian:src/{name}",
        "",
        "k",
    )


class Classify(unittest.TestCase):
    def test_the_tree_already_has_it_is_present(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {X: "a\nx-line\n"})
            (work / "src" / "x.patch").write_text(touch(X))
            check = work / "check-rockchip-7.3.tsv"
            sweep.write(check, [row_for("x.patch")])
            run_classify(work, tree, check, set(), None)
            out = (work / "conflicts-rockchip-7.3.tsv").read_text()
        self.assertEqual(out, "present\tx.patch\ta line in x.patch\t\n")

    def test_a_deletion_is_present_only_where_the_file_is_gone(self) -> None:
        deletion = f"--- a/{X}\n+++ /dev/null\n@@ -1 +0,0 @@\n-a\n"
        for files, kind in (({Y: "a\n"}, "present"), ({X: "other\n"}, "moved")):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                tree, work = scenario(root, files)
                (work / "src" / "x.patch").write_text(deletion)
                check = work / "check-rockchip-7.3.tsv"
                sweep.write(check, [row_for("x.patch")])
                run_classify(work, tree, check, set(), None)
                out = (work / "conflicts-rockchip-7.3.tsv").read_text()
                self.assertEqual(out.split("\t")[0], kind)

    def test_a_file_edited_twice_in_one_patch_is_present(self) -> None:
        second = f"--- a/{X}\n+++ b/{X}\n@@ -1,2 +1,3 @@\n a\n x-line\n+again\n"
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {X: "a\nx-line\nagain\n"})
            (work / "src" / "x.patch").write_text(touch(X) + second)
            check = work / "check-rockchip-7.3.tsv"
            sweep.write(check, [row_for("x.patch")])
            run_classify(work, tree, check, set(), None)
            out = (work / "conflicts-rockchip-7.3.tsv").read_text()
        self.assertEqual(out.split("\t")[0], "present")

    def test_a_pristine_folder_inside_a_checkout_is_read_itself(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {Y: "a\n"})
            pristine = tree / "build/pristine"
            (pristine / Y).parent.mkdir(parents=True)
            (pristine / Y).write_text("a\n")
            (work / "src" / "y.patch").write_text(touch(Y))
            check = work / "check-rockchip-7.3.tsv"
            sweep.write(check, [row_for("y.patch")])
            run_classify(work, tree, check, set(), pristine)
            out = (work / "conflicts-rockchip-7.3.tsv").read_text()
        self.assertEqual(out.split("\t")[0], "moved")

    def test_a_file_our_series_changes_is_ours(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {Y: "a\n"})
            (work / "src" / "y.patch").write_text(touch(Y))
            check = work / "check-rockchip-7.3.tsv"
            sweep.write(check, [row_for("y.patch")])
            run_classify(work, tree, check, {Y}, None)
            out = (work / "conflicts-rockchip-7.3.tsv").read_text()
        self.assertEqual(out, f"ours\ty.patch\ta line in y.patch\t{Y}\n")

    def test_a_file_nobody_changes_is_moved(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {X: "a\n"})
            (work / "src" / "x.patch").write_text(touch(X))
            check = work / "check-rockchip-7.3.tsv"
            sweep.write(check, [row_for("x.patch")])
            run_classify(work, tree, check, {OURS}, None)
            out = (work / "conflicts-rockchip-7.3.tsv").read_text()
        self.assertEqual(out, "moved\tx.patch\ta line in x.patch\t\n")

    def test_a_pristine_tree_answers_upstream_over_ours(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {Y: "a\n"})
            pristine = root / "pristine"
            (pristine / "drivers/gpu/drm/lima").mkdir(parents=True)
            (pristine / Y).write_text("a\ny-line\n")
            (work / "src" / "y.patch").write_text(touch(Y))
            check = work / "check-rockchip-7.3.tsv"
            sweep.write(check, [row_for("y.patch")])
            run_classify(work, tree, check, {Y}, pristine)
            out = (work / "conflicts-rockchip-7.3.tsv").read_text()
        self.assertEqual(out, f"upstream\ty.patch\ta line in y.patch\t{Y}\n")

    def test_the_tree_is_left_alone(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {Y: "a\n"})
            head = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=tree, check=True, capture_output=True, text=True
            ).stdout
            (work / "src" / "y.patch").write_text(touch(Y))
            check = work / "check-rockchip-7.3.tsv"
            sweep.write(check, [row_for("y.patch")])
            run_classify(work, tree, check, {Y}, None)
            status = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=tree,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            after = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=tree, check=True, capture_output=True, text=True
            ).stdout
        self.assertEqual((status, after), ("", head))

    def test_the_output_is_named_from_the_check(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree, work = scenario(root, {X: "a\n"})
            (work / "src" / "x.patch").write_text(touch(X))
            check = work / "check-rockchip-7.3+mainline.tsv"
            sweep.write(check, [row_for("x.patch")])
            run_classify(work, tree, check, set(), None)
            named = [p.name for p in work.glob("conflicts-*.tsv")]
        self.assertEqual(named, ["conflicts-rockchip-7.3+mainline.tsv"])

    def test_our_files_reads_one_series_under_ours(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "ours" / "linux").mkdir(parents=True)
            (root / "ours" / "linux" / "a.patch").write_text(touch(OURS))
            series = root / "series"
            series.write_text(
                "# a comment\nlinux/a.patch\ndrivers/x:linux/b.patch\nlinux/gone.patch\n"
            )
            files = classify.our_files(series, root / "ours")
        self.assertEqual(files, {OURS})


if __name__ == "__main__":
    unittest.main()
