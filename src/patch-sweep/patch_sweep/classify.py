"""A check's conflicts sorted into what they are: present, upstream, ours, moved.

Each is judged by whether git can take the patch back out of the tree's root commit, or of a
pristine upstream directory; neither is changed. The output, <work>'s conflicts-<family>-<line>.tsv,
has a line a conflict: its kind, patch name, subject and the files of ours it overlaps."""

from __future__ import annotations

import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from patch_sweep.common import (
    SUBJECT_SHOWN,
    TARGET,
    carries,
    naming,
    read,
    root_commit,
    series_paths,
)


def read_root(tree: Path, index: Path) -> None:
    """The tree's root commit into an index of our own, so the tree's is left alone."""
    env = {**os.environ, "GIT_INDEX_FILE": str(index)}
    subprocess.run(["git", "read-tree", root_commit(tree)], cwd=tree, env=env, check=True)


def our_files(series: Path, ours: Path) -> set[str]:
    """The files one kernel's series patches change, as they add them: one kernel's series, not
    every package's — a union would call another family's conflict ours."""
    files: set[str] = set()
    for path in series_paths(series.read_text()):
        patch = ours / path
        if patch.is_file():
            files |= set(TARGET.findall(patch.read_text(errors="replace")))
    return files


def classify(
    work: Path,
    tree: Path,
    check: Path,
    overlap: set[str],
    upstream: Path | None,
) -> None:
    """Sort a check's conflicts into <work>/conflicts-<family>-<line>.tsv, against the tree's root
    commit and, where one is given, a pristine upstream tree; overlap is the set of files our
    series changes, from our_files()."""
    family, line = naming(check)
    lines: list[str] = []
    counts: Counter[str] = Counter()
    with tempfile.TemporaryDirectory() as name:
        index = Path(name).resolve() / "index"
        read_root(tree, index)
        for row in read(check):
            if row.status != "conflict":
                continue
            patch = work / row.origin.split(",")[0].split(":", 1)[1]
            shared = set(TARGET.findall(patch.read_text(errors="replace"))) & overlap
            if carries(tree, patch, index):
                kind = "present"
            elif upstream is not None and carries(upstream, patch):
                kind = "upstream"
            else:
                kind = "ours" if shared else "moved"
            counts[kind] += 1
            lines.append(f"{kind}\t{patch.name}\t{row.subject}\t{','.join(sorted(shared))}")
            print(f"{kind:8} {row.subject[:SUBJECT_SHOWN]}")
    (work / f"conflicts-{family}-{line}.tsv").write_text("\n".join(lines) + "\n")
    summary = ", ".join(f"{kind} {count}" for kind, count in sorted(counts.items()))
    print(f"conflicts: {summary}" if lines else "conflicts: none")
