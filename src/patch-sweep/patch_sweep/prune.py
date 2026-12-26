"""The patches a check found to apply, cut down to a set that builds.

The tree is reset to its root commit each round and the kept patches applied in order for real,
each one committed under the sweep's identity as a reset anchor: a patch that fails is reset back
to its anchor, dropped, and the round goes on from there — nothing a dry run misjudges, and no
failed patch left behind to poison the next. A tree that carries commits of anyone else after its
root is refused: the prune rebuilds over them. The build command comes by argument, so a test can
pass a fake one; the rounds are printed, and kept- and dropped-<family>-<line>.txt go to --work."""

from __future__ import annotations

import re
import shlex
import subprocess
from pathlib import Path

from patch_sweep.common import IDENTITY, apply, naming, read, root_commit, run, touched

COMPILE_ERROR = re.compile(
    r"^(?:\./)?([\w./+-]+\.(?:c|h|dtsi?|S)):\d+(?::\d+)?: (?:fatal )?error", re.MULTILINE
)
DTC_ERROR = re.compile(r"^Error: (?:\./)?([\w./+-]+\.dtsi?):\d+", re.MULTILINE)
DTC_CHECK = re.compile(r"^(?:\./)?([\w./+-]+\.dtsi?):\d+\.\d+-\d+(?:\.\d+)?: ERROR", re.MULTILINE)
DTB_TARGET = re.compile(r"Makefile\.dtbs:\d+: (arch/\S+)\.dtb\]")
# a stuck build's log tail, and the two reasons a patch leaves the kept set
STUCK_LOG_CHARS = 20000
ROUNDS = 20
DROP_APPLY = "no longer applies once others are dropped"
DROP_BUILD = "fails to build"


def identity(tree: Path, base: str) -> None:
    """Refuse a tree whose commits after the root are not the sweep's: prune rebuilds over them."""
    log = run("git", "log", "--format=%an %ae %cn %ce", f"{base}..HEAD", cwd=tree)
    stray = [entry for entry in log.splitlines() if entry.split(" ") != [*IDENTITY, *IDENTITY]]
    if stray:
        raise ValueError(f"{len(stray)} commit(s) after the root are not the sweep's: {stray[0]}")


def failing(log: str) -> set[str]:
    """The files a build log names: compiles that errored, dtc's errors and checks, dtb targets."""
    files = (
        set(COMPILE_ERROR.findall(log)) | set(DTC_ERROR.findall(log)) | set(DTC_CHECK.findall(log))
    )
    return files | {f"{target}.dts" for target in DTB_TARGET.findall(log)}


def configure(tree: Path, config: Path) -> None:
    """The tree configured as the build does: its defconfig, the fragment merged, settled."""
    (tree / ".config").write_text((config / "defconfig").read_text())
    run(
        "scripts/kconfig/merge_config.sh",
        "-m",
        ".config",
        str((config / "fragment").resolve()),
        cwd=tree,
    )
    run("make", "-s", "ARCH=arm64", "olddefconfig", cwd=tree)


def prune(work: Path, tree: Path, check: Path, config: Path, build: str) -> bool:
    """Whether what is left builds; kept- and dropped- are written either way."""
    builds = False
    family, line = naming(check)
    base = root_commit(tree)
    identity(tree, base)
    # each with its first file: a whole dts names no target of its own
    kept: dict[Path, str] = {
        work / row.origin.split(",")[0].split(":", 1)[1]: row.files.split(",")[0]
        for row in read(check)
        if row.status == "applies"
    }
    dropped: list[tuple[str, str]] = []
    excludes = work / f"exclude-{family}-{line}.txt"
    excluded = (
        dict(entry.split("\t", 1) for entry in excludes.read_text().splitlines())
        if excludes.exists()
        else {}
    )
    dropped += [(patch.name, excluded[patch.name]) for patch in kept if patch.name in excluded]
    kept = {patch: file for patch, file in kept.items() if patch.name not in excluded}
    for round_ in range(1, ROUNDS + 1):
        run("git", "reset", "-q", "--hard", base, cwd=tree)
        run("git", "clean", "-qfd", cwd=tree)
        for patch, file in list(kept.items()):
            if apply(tree, patch, file) != "applies":
                del kept[patch]
                dropped.append((patch.name, DROP_APPLY))
        configure(tree, config)
        built = subprocess.run(
            shlex.split(build),
            cwd=tree,
            check=False,
            capture_output=True,
            text=True,
            errors="replace",
        )
        log = built.stdout + built.stderr
        print(f"round {round_}: {len(kept)} kept, build rc {built.returncode}", flush=True)
        builds = built.returncode == 0
        if builds:
            break
        blamed: set[Path] = set()
        for file in sorted(failing(log)):
            owners = [patch for patch, first in kept.items() if file in {first, *touched(patch)}]
            if owners:
                blamed.add(owners[-1])
                dropped.append((owners[-1].name, f"{file} {DROP_BUILD}"))
        if not blamed:
            (work / f"prune-{family}-{line}-stuck.log").write_text(log[-STUCK_LOG_CHARS:])
            print("failing files touched by no kept patch; see the stuck log", flush=True)
            break
        kept = {patch: file for patch, file in kept.items() if patch not in blamed}
    (work / f"kept-{family}-{line}.txt").write_text("".join(f"{patch}\n" for patch in kept))
    (work / f"dropped-{family}-{line}.txt").write_text(
        "".join(f"{name}\t{why}\n" for name, why in dropped)
    )
    return builds
