"""check: a conflict retried after a full pass lands when its later patch has; apply's verdicts."""

import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

from patch_sweep import sweep
from patch_sweep.common import Row

X = "drivers/x.c"
Z = "drivers/z.c"
W = "drivers/w.c"
BOARD = "arch/arm64/boot/dts/amlogic/board.dts"


def diff(file: str, hunk: str) -> str:
    return f"diff --git a/{file} b/{file}\n--- a/{file}\n+++ b/{file}\n{hunk}\n"


A_PATCH = diff(Z, "@@ -1 +1,2 @@\n z\n+z2")
B_PATCH = diff(X, "@@ -1,3 +1,4 @@\n start\n middle\n+b2\n end")
C_PATCH = diff(X, "@@ -1,2 +1,3 @@\n start\n+middle\n end")
D_PATCH = diff(X, "@@ -1 +1 @@\n-nothing-matches\n+n")
E_PATCH = diff(W, "@@ -1 +1,2 @@\n a\n+b")


def git_tree(root: Path, files: dict[str, str]) -> Path:
    tree = root / "tree"
    for name, content in files.items():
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
    return tree


def tool_of(root: Path, rows: list[Row], patches: dict[str, str]) -> tuple[Path, sweep.Sweep]:
    """A work folder holding the patches and a report tsv of rows naming them."""
    work = root / "work"
    (work / "src").mkdir(parents=True)
    for name, text in patches.items():
        (work / "src" / name).write_text(text)
    sweep.write(work / "report.tsv", rows)
    tool = sweep.Sweep(
        work=work, ours=root / "ours", declined_file=root / "declined.toml", series=()
    )
    return work, tool


def new_row(origin: str, files: str = "", subject: str = "a line") -> Row:
    return Row("new", "amlogic", "7.3", "drivers", subject, f"armbian:src/{origin}", files, "k")


def run_check(tool: sweep.Sweep, tree: Path) -> None:
    with contextlib.redirect_stdout(io.StringIO()):
        tool.check(tree, "amlogic", ["7.3"])


class Check(unittest.TestCase):
    def test_a_conflict_lands_when_the_later_patch_has(self) -> None:
        """b needs c's line in its context: it fails the first pass and lands on a retry."""
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = git_tree(root, {X: "start\nend\n", Z: "z\n"})
            rows = [new_row(n) for n in ("a.patch", "b.patch", "c.patch")]
            patches = {"a.patch": A_PATCH, "b.patch": B_PATCH, "c.patch": C_PATCH}
            work, tool = tool_of(root, rows, patches)
            run_check(tool, tree)
            statuses = [row.status for row in sweep.read(work / "check-amlogic-7.3.tsv")]
            commits = subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=tree,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
        self.assertEqual(statuses, ["applies", "applies", "applies"])
        self.assertEqual(commits, "4\n")

    def test_a_true_conflict_stays_one(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = git_tree(root, {X: "start\nend\n"})
            work, tool = tool_of(root, [new_row("d.patch")], {"d.patch": D_PATCH})
            run_check(tool, tree)
            statuses = [row.status for row in sweep.read(work / "check-amlogic-7.3.tsv")]
        self.assertEqual(statuses, ["conflict"])

    def test_a_patch_the_tree_has_is_upstream(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = git_tree(root, {W: "a\nb\n"})
            work, tool = tool_of(root, [new_row("e.patch")], {"e.patch": E_PATCH})
            run_check(tool, tree)
            statuses = [row.status for row in sweep.read(work / "check-amlogic-7.3.tsv")]
        self.assertEqual(statuses, ["upstream"])

    def test_a_dts_file_there_is_present(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tree = git_tree(root, {BOARD: "/dts/v1;\n"})
            rows = [new_row("board.dts", BOARD, "add board.dts")]
            work, tool = tool_of(root, rows, {"board.dts": "/dts/v1;\n"})
            run_check(tool, tree)
            statuses = [row.status for row in sweep.read(work / "check-amlogic-7.3.tsv")]
        self.assertEqual(statuses, ["present"])

    def test_a_dts_file_not_there_is_copied(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            # the family's dts folder exists in every kernel tree; a placeholder stands in
            tree = git_tree(root, {Z: "z\n", "arch/arm64/boot/dts/amlogic/placeholder": ""})
            rows = [new_row("board.dts", BOARD, "add board.dts")]
            work, tool = tool_of(root, rows, {"board.dts": "/dts/v1;\n"})
            run_check(tool, tree)
            statuses = [row.status for row in sweep.read(work / "check-amlogic-7.3.tsv")]
            copied = (tree / BOARD).read_text()
        self.assertEqual(statuses, ["applies"])
        self.assertEqual(copied, "/dts/v1;\n")


if __name__ == "__main__":
    unittest.main()
