"""What patch-sweep's commands share: a row's shape, a check's tsv, a tree's commits, a patch
applied to a tree and the test whether it is in already."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

TARGET = re.compile(r"^\+\+\+ b/(\S+)", re.MULTILINE)
REMOVED = re.compile(r"^--- a/(\S+)", re.MULTILINE)
# the identity a sweep's own commits carry, and the only ones a prune rebuilds over
SWEEP_IDENTITY = ("-c", "user.name=patch-sweep", "-c", "user.email=patch-sweep@localhost")
IDENTITY = ("patch-sweep", "patch-sweep@localhost")
SUBJECT_SHOWN = 100
# on macOS `patch` is Apple's, which misjudges what GNU's gets right
PATCH = shutil.which("gpatch") or "patch"


@dataclass(frozen=True)
class Row:
    status: str
    family: str
    line: str
    kind: str
    subject: str
    origin: str
    files: str
    key: str


def run(*command: str, cwd: Path | None = None) -> str:
    done = subprocess.run(command, cwd=cwd, check=True, capture_output=True)
    return done.stdout.decode(errors="replace")


def read(path: Path) -> list[Row]:
    return [Row(*line.split("\t")) for line in path.read_text().splitlines()[1:]]


def commit(tree: Path, name: str) -> str:
    run("git", "add", "-A", cwd=tree)
    run("git", *SWEEP_IDENTITY, "commit", "-qm", name, cwd=tree)
    return "applies"


def naming(check: Path) -> tuple[str, str]:
    """The family and line from a check file's name: check-rockchip-7.3.tsv's, rockchip and 7.3."""
    family, _, line = check.name.removesuffix(".tsv").removeprefix("check-").partition("-")
    return family, line


def series_paths(text: str) -> list[str]:
    """The patch paths a series lists, its folder prefix and flags taken off."""
    paths: list[str] = []
    for line in text.splitlines():
        entry = line.split("#", 1)[0].split()
        if entry:
            paths.append(entry[0].split(":", 1)[-1])
    return paths


def root_commit(tree: Path) -> str:
    """The tree's first commit: our series, before any sweep patch landed on it."""
    return run("git", "rev-list", "--max-parents=0", "HEAD", cwd=tree).split()[0]


def touched(patch: Path) -> set[str]:
    """The files a patch's hunks touch, both its sides named, /dev/null aside."""
    text = patch.read_text(errors="replace")
    names = set(TARGET.findall(text)) | set(REMOVED.findall(text))
    return {name for name in names if name != "/dev/null"}


def carries(tree: Path, patch: Path, index: Path | None = None) -> bool:
    """Whether a folder's files, or a git index in place of them, have the patch already."""
    command = ["git", "apply", "--check", "--reverse", "-C1"]
    # without a ceiling, git in a folder inside another checkout skips every file and succeeds
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(tree.resolve().parent)}
    if index is not None:
        command.append("--cached")
        env["GIT_INDEX_FILE"] = str(index)
    command.append(str(patch.resolve()))
    done = subprocess.run(command, cwd=tree.resolve(), env=env, check=False, capture_output=True)
    return done.returncode == 0


def apply(tree: Path, source: Path, first_file: str) -> str:
    """applies, upstream (already in the tree), present (a dts file there), or conflict."""
    if source.suffix != ".patch":
        target = tree / first_file
        if target.exists():
            return "present"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        return commit(tree, source.name)
    forward = [PATCH, "-p1", "--forward", "--batch", "-s", "-i", str(source.resolve())]
    if subprocess.run(forward, check=False, cwd=tree, capture_output=True).returncode == 0:
        return commit(tree, source.name)
    run("git", "checkout", "-q", "--", ".", cwd=tree)
    run("git", "clean", "-qfd", cwd=tree)
    return "upstream" if carries(tree, source) else "conflict"
