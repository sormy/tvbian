#!/usr/bin/env python3
"""Kernel patches other trees carry for our families, and which of them we lack.

fetch   each source of sources.toml into build/patchsweep/src, its commits exported as patches
report  every patch indexed against ours: build/patchsweep/report.tsv, and new-since-last.tsv
check   a family line's new patches applied in order to a git tree: check-<family>-<line>.tsv
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import NotRequired, TypedDict

REPO = Path(__file__).resolve().parents[2]
SOURCES = Path(__file__).with_name("sources.toml")
WORK = REPO / "build" / "patchsweep"
SUBJECT = re.compile(r"^Subject: (?:\[[^\]]*\] ?)*(.*(?:\n[ \t]+.*)*)", re.MULTILINE)
TARGET = re.compile(r"^\+\+\+ b/(\S+)", re.MULTILINE)
# a dts directory of whole files, copied into the tree rather than patched
DTS_DIRS = {"dt_64": "arch/arm64/boot/dts"}
VENDOR_DTS = {"rockchip": "rockchip", "amlogic": "amlogic", "allwinner": "allwinner"}
FAMILY_OF_FILE = (
    ("rockchip", re.compile(r"rockchip|/rk3\d|/rk35|rkvdec|hantro|vop2|/rk8")),
    ("amlogic", re.compile(r"amlogic|meson")),
    ("allwinner", re.compile(r"allwinner|sunxi|sun\d+i|cedrus|axp")),
)
DRIVER_DEPTH = {"gpu", "media", "staging", "net", "phy", "clk", "soc", "pmdomain", "mmc", "usb"}
# how far back a branch is fetched when its source names no date
SINCE_DEFAULT = "2025-01-01"
REPORT_FIELDS = ("status", "family", "line", "kind", "subject", "origin", "files", "key")


class PathEntry(TypedDict):
    path: str
    family: str
    line: str


class CommitEntry(TypedDict):
    branch: str
    base: str
    family: str
    line: str


class Source(TypedDict):
    name: str
    url: str
    since: NotRequired[str]
    paths: NotRequired[list[PathEntry]]
    commits: NotRequired[list[CommitEntry]]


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


@dataclass(frozen=True)
class Patch:
    origin: str
    path: Path
    family: str
    line: str
    subject: str
    files: tuple[str, ...]
    key: str

    @property
    def kind(self) -> str:
        return kind_of(self.files)


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def added_lines_key(text: str) -> str:
    added = (line[1:].strip() for line in text.splitlines() if line.startswith("+"))
    body = "".join(line for line in added if not line.startswith("++"))
    return hashlib.sha1(body.encode()).hexdigest()[:16]


def subject_of(text: str, fallback: str) -> str:
    found = SUBJECT.search(text)
    return re.sub(r"\s+", " ", found.group(1)).strip() if found else fallback


def kind_of(files: tuple[str, ...]) -> str:
    """What a patch touches: a board's tree, a SoC's, bindings, or a driver area."""
    code = [f for f in files if not f.startswith(("Documentation/", "include/dt-bindings/"))]
    if not code:
        return "bindings"
    trees = [f for f in code if f.startswith("arch/arm64/boot/dts/")]
    if trees and len(trees) == len(code):
        return "soc-dtsi" if any(f.endswith(".dtsi") for f in trees) else "board-dts"
    parts = code[0].split("/")
    if parts[0] == "drivers" and len(parts) > 3 and parts[1] in DRIVER_DEPTH:
        return "/".join(parts[:3])
    return "/".join(parts[:2]) if parts[0] in ("drivers", "sound") else parts[0]


def family_of(files: tuple[str, ...], declared: str) -> str:
    if declared != "all":
        return declared
    for family, pattern in FAMILY_OF_FILE:
        if any(pattern.search(f) for f in files):
            return family
    return "kernel"


def run(*command: str, cwd: Path | None = None) -> str:
    done = subprocess.run(command, cwd=cwd, check=True, capture_output=True)
    return done.stdout.decode(errors="replace")


def sources() -> list[Source]:
    return tomllib.loads(SOURCES.read_text())["source"]


def fetch_paths(source: Source) -> None:
    tree = WORK / "src" / source["name"]
    if not tree.exists():
        run(
            "git",
            "clone",
            "-q",
            "--depth",
            "1",
            "--filter=blob:none",
            "--sparse",
            source["url"],
            str(tree),
        )
    else:
        run("git", "fetch", "-q", "--depth", "1", "origin", "HEAD", cwd=tree)
        run("git", "reset", "-q", "--hard", "FETCH_HEAD", cwd=tree)
    run(
        "git",
        "sparse-checkout",
        "set",
        "--no-cone",
        *(f"/{p['path']}/" for p in source.get("paths", [])),
        cwd=tree,
    )


def fetch_commits(source: Source) -> None:
    """Each branch's commits whose subject its base lacks, exported one patch a commit."""
    git = WORK / "src" / f"{source['name']}.git"
    if not git.exists():
        run("git", "init", "-q", "--bare", str(git))
        run("git", "-C", str(git), "remote", "add", "src", source["url"])
    for entry in source.get("commits", []):
        base_url, base_ref = entry["base"].split()
        since = f"--shallow-since={source.get('since', SINCE_DEFAULT)}"
        run(
            "git",
            "-C",
            str(git),
            "fetch",
            "-q",
            "--filter=blob:none",
            since,
            "src",
            f"+{entry['branch']}:refs/src/{entry['line']}",
        )
        run(
            "git",
            "-C",
            str(git),
            "fetch",
            "-q",
            "--filter=tree:0",
            since,
            base_url,
            f"+{base_ref}:refs/base/{entry['line']}",
        )
        base = set(
            run(
                "git", "-C", str(git), "log", "--format=%s", f"refs/base/{entry['line']}"
            ).splitlines()
        )
        out = WORK / "commits" / source["name"] / entry["line"]
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        listing = run(
            "git",
            "-C",
            str(git),
            "log",
            "--reverse",
            "--no-merges",
            "--format=%H %s",
            f"refs/src/{entry['line']}",
        )
        own = [line.split(" ", 1) for line in listing.splitlines()]
        for number, (commit, subject) in enumerate(c for c in own if c[1] not in base):
            text = run("git", "-C", str(git), "format-patch", "-1", "--stdout", commit)
            (out / f"{number:05d}-{norm(subject)[:60]}.patch").write_text(text)


def ordered(folder: Path) -> list[Path]:
    """A folder's patches in its own order: its series.conf where it has one, else by name."""
    series = folder / "series.conf"
    if series.exists():
        listed = [
            l.split("#")[0].strip().lstrip("-").strip() for l in series.read_text().splitlines()
        ]
        return [folder / l for l in listed if l.endswith(".patch") and (folder / l).exists()]
    return sorted(folder.rglob("*.patch"), key=lambda p: p.relative_to(folder).as_posix())


def candidates() -> list[Patch]:
    found: list[Patch] = []
    for source in sources():
        for entry in source.get("paths", []):
            folder = WORK / "src" / source["name"] / entry["path"]
            found += [patch_of(source["name"], p, entry) for p in ordered(folder)]
            found += dts_files(source["name"], folder, entry)
        for entry in source.get("commits", []):
            folder = WORK / "commits" / source["name"] / entry["line"]
            found += [patch_of(source["name"], p, entry) for p in sorted(folder.glob("*.patch"))]
    return found


def patch_of(origin: str, path: Path, entry: PathEntry | CommitEntry) -> Patch:
    text = path.read_text(errors="replace")
    files = tuple(sorted(set(TARGET.findall(text))))
    return Patch(
        origin,
        path,
        family_of(files, entry["family"]),
        entry["line"],
        subject_of(text, path.stem),
        files,
        added_lines_key(text),
    )


def dts_files(origin: str, folder: Path, entry: PathEntry) -> list[Patch]:
    """A source's whole dts files, as patches that would add them."""
    found = []
    for directory, target in DTS_DIRS.items():
        for path in sorted((folder / directory).rglob("*.dts*")):
            files = (f"{target}/{VENDOR_DTS[entry['family']]}/{path.name}",)
            found.append(
                Patch(
                    origin,
                    path,
                    entry["family"],
                    entry["line"],
                    f"add {path.name}",
                    files,
                    hashlib.sha1(path.read_bytes()).hexdigest()[:16],
                )
            )
    return found


def ours() -> tuple[set[str], set[str]]:
    subjects, keys = set(), set()
    for path in (REPO / "patches").rglob("*.patch"):
        text = path.read_text(errors="replace")
        subjects |= {norm(subject_of(text, "")), norm(re.sub(r"^\d+-", "", path.stem))}
        keys.add(added_lines_key(text))
    return subjects - {""}, keys


def report(_: argparse.Namespace) -> None:
    subjects, keys = ours()
    rows: dict[str, Row] = {}
    for patch in candidates():
        if patch.key in rows:
            first = rows[patch.key]
            rows[patch.key] = replace(first, origin=f"{first.origin},{patch.origin}")
            continue
        carried = patch.key in keys or norm(patch.subject) in subjects
        rows[patch.key] = Row(
            status="ours" if carried else "new",
            family=patch.family,
            line=patch.line,
            kind=patch.kind,
            subject=patch.subject,
            origin=f"{patch.origin}:{patch.path.relative_to(WORK)}",
            files=",".join(patch.files)[:200],
            key=patch.key,
        )
    previous = WORK / "report.tsv"
    known = {row.key for row in read(previous)} if previous.exists() else set()
    write(previous, list(rows.values()))
    fresh = [r for r in rows.values() if r.status == "new" and r.key not in known]
    write(WORK / "new-since-last.tsv", fresh)
    summary: dict[tuple[str, str], int] = {}
    for row in rows.values():
        summary[row.family, row.status] = summary.get((row.family, row.status), 0) + 1
    for (family, status), count in sorted(summary.items()):
        print(f"{family:10} {status:5} {count}")
    print(f"new since the last report: {len(fresh)}")


def write(path: Path, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["\t".join(REPORT_FIELDS)]
    lines += ["\t".join(str(getattr(row, field)) for field in REPORT_FIELDS) for row in rows]
    path.write_text("\n".join(lines) + "\n")


def read(path: Path) -> list[Row]:
    return [Row(*line.split("\t")) for line in path.read_text().splitlines()[1:]]


def check(args: argparse.Namespace) -> None:
    """Apply a line's new patches in order to a git tree, each one committed that applies."""
    tree = Path(args.tree)
    lines = args.line.split(",")
    wanted = [
        r
        for r in read(WORK / "report.tsv")
        if r.status == "new" and r.family in (args.family, "kernel") and r.line in lines
    ]
    results = []
    for row in wanted:
        source = WORK / row.origin.split(",")[0].split(":", 1)[1]
        results.append(replace(row, status=apply(tree, source, row.files.split(",")[0])))
        print(f"{results[-1].status:10} {row.subject[:100]}")
    write(WORK / f"check-{args.family}-{args.line.replace(',', '+')}.tsv", results)


def apply(tree: Path, source: Path, first_file: str) -> str:
    if source.suffix != ".patch":
        target = tree / first_file
        if target.exists():
            return "present"
        target.write_bytes(source.read_bytes())
        return commit(tree, source.name)
    command = ["patch", "-p1", "--forward", "--batch", "-s", "-i", str(source)]
    if subprocess.run(command, cwd=tree, capture_output=True).returncode == 0:
        return commit(tree, source.name)
    run("git", "checkout", "-q", "--", ".", cwd=tree)
    run("git", "clean", "-qfd", cwd=tree)
    reverse = ["patch", "-p1", "-R", "--dry-run", "--batch", "-s", "-i", str(source)]
    return (
        "upstream"
        if subprocess.run(reverse, cwd=tree, capture_output=True).returncode == 0
        else "conflict"
    )


def commit(tree: Path, name: str) -> str:
    run("git", "add", "-A", cwd=tree)
    run("git", "commit", "-qm", name, cwd=tree)
    return "applies"


def fetch(_: argparse.Namespace) -> None:
    for source in sources():
        if "paths" in source:
            fetch_paths(source)
        if "commits" in source:
            fetch_commits(source)
        print(f"fetched {source['name']}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    commands = parser.add_subparsers(required=True)
    commands.add_parser("fetch").set_defaults(run=fetch)
    commands.add_parser("report").set_defaults(run=report)
    checking = commands.add_parser("check")
    checking.add_argument("--tree", required=True, help="a git tree with our series applied")
    checking.add_argument("--family", required=True, choices=sorted(VENDOR_DTS))
    checking.add_argument(
        "--line", required=True, help="the source lines to apply, comma-separated"
    )
    checking.set_defaults(run=check)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    sys.exit(main())
