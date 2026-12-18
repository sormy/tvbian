"""Kernel patches other trees carry for our families, and which of them a patch folder lacks.

fetch   each source of sources.toml into <work>/src, its commits exported as patches
report  every patch indexed against <ours>, mainline and <declined>: <work>/report.tsv, and
        new-since-last.tsv; a declined entry no source still needs is printed as stale
check   a family line's new patches applied in order to a git tree: check-<family>-<line>.tsv
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import tomllib
from dataclasses import dataclass, fields, replace
from pathlib import Path
from typing import NotRequired, TypedDict, cast

SOURCES = Path(__file__).with_name("sources.toml")
SUBJECT = re.compile(r"^Subject: (?:\[[^\]]*\] ?)*(.*(?:\n[ \t]+.*)*)", re.MULTILINE)
TARGET = re.compile(r"^\+\+\+ b/(\S+)", re.MULTILINE)
# a source's folder of whole dts files, copied into the tree rather than patched
DTS_DIRS = {"dt_64": "arch/arm64/boot/dts"}
FAMILIES = ("rockchip", "amlogic", "allwinner")
FAMILY_OF_FILE = (
    ("rockchip", re.compile(r"rockchip|/rk3\d|/rk35|rkvdec|hantro|vop2|/rk8")),
    ("amlogic", re.compile(r"amlogic|meson")),
    ("allwinner", re.compile(r"allwinner|sunxi|sun\d+i|cedrus|axp")),
)
# a driver path deep enough to name its area: drivers/<subsystem>/<area>/<file>
DRIVER_PATH_PARTS = 3
DRIVER_DEPTH = {"gpu", "media", "staging", "net", "phy", "clk", "soc", "pmdomain", "mmc", "usb"}
# how far back a branch is fetched when its source names no date
SINCE_DEFAULT = "2025-01-01"
KEY_LENGTH = 16
SWEEP_IDENTITY = ("-c", "user.name=patch-sweep", "-c", "user.email=patch-sweep@localhost")
FILES_SHOWN = 200
# a distribution's mark before an upstream subject: "FROMGIT(6.20): ", "[WIP-HDR]: ", "LOCAL: "
DISTRIBUTION_MARK = re.compile(
    r"^(?:\[[^\]]*\]\s*:?\s*|(?:FROMGIT|FROMLIST|BACKPORT|UPSTREAM)\([^)]*\)\s*:\s*|(?:WIP|LOCAL|HACK)\s*:\s*)+",
    re.IGNORECASE,
)
SUBJECT_SHOWN = 100


class PathEntry(TypedDict):
    path: str
    family: str
    line: str


class CommitEntry(TypedDict):
    branch: str
    base: str
    family: str
    line: str


class Mainline(TypedDict):
    url: str
    ref: str
    since: str


class Declined(TypedDict):
    subject: str
    reason: str


class Source(TypedDict):
    name: str
    url: str
    since: NotRequired[str]
    paths: NotRequired[list[PathEntry]]
    commits: NotRequired[list[CommitEntry]]


@dataclass(frozen=True)
class Patch:
    origin: str
    path: Path
    family: str
    line: str
    subject: str
    files: tuple[str, ...]
    key: str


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


REPORT_FIELDS = tuple(f.name for f in fields(Row))


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def bare_subject(subject: str) -> str:
    """A subject as upstream would title it: a distribution's mark taken off, then normalized."""
    return norm(DISTRIBUTION_MARK.sub("", subject.strip()))


def status_of(
    patch: Patch, subjects: set[str], keys: set[str], mainline: set[str], declined: set[str]
) -> str:
    """ours where we carry it, upstream where mainline has it, declined where we chose not to."""
    if patch.key in keys or norm(patch.subject) in subjects:
        return "ours"
    bare = bare_subject(patch.subject)
    if bare in mainline:
        return "upstream"
    return "declined" if bare in declined else "new"


def stale(declined: list[Declined], rows: list[Row]) -> list[tuple[Declined, str]]:
    """Each declined entry no longer needed: no source carries it, or it is ours or upstream now."""
    statuses: dict[str, set[str]] = {}
    for row in rows:
        statuses.setdefault(bare_subject(row.subject), set()).add(row.status)
    found: list[tuple[Declined, str]] = []
    for entry in declined:
        status = statuses.get(bare_subject(entry["subject"]), set())
        if not status:
            found.append((entry, "no source carries it"))
        elif "declined" not in status:
            found.append((entry, f"it is {'/'.join(sorted(status))} now"))
    return found


def added_lines_key(text: str) -> str:
    """A patch's own content, its context and whitespace aside: the same in every tree."""
    added = (line[1:].strip() for line in text.splitlines() if line.startswith("+"))
    body = "".join(line for line in added if not line.startswith("++"))
    return hashlib.sha1(body.encode()).hexdigest()[:KEY_LENGTH]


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
    if parts[0] == "drivers" and len(parts) > DRIVER_PATH_PARTS and parts[1] in DRIVER_DEPTH:
        return "/".join(parts[:DRIVER_PATH_PARTS])
    return "/".join(parts[:2]) if parts[0] in ("drivers", "sound") else parts[0]


def family_of(files: tuple[str, ...], declared: str) -> str:
    """The family a source declares, or for a source of every family, the one its files name."""
    if declared != "all":
        return declared
    for family, pattern in FAMILY_OF_FILE:
        if any(pattern.search(f) for f in files):
            return family
    return "kernel"


def ordered(folder: Path) -> list[Path]:
    """A folder's patches in its own order: its series.conf where it has one, else by path."""
    series = folder / "series.conf"
    if series.exists():
        names = (
            line.split("#")[0].strip().lstrip("-").strip()
            for line in series.read_text().splitlines()
        )
        return [folder / n for n in names if n.endswith(".patch") and (folder / n).exists()]
    return sorted(folder.rglob("*.patch"), key=lambda p: p.relative_to(folder).as_posix())


def run(*command: str, cwd: Path | None = None) -> str:
    done = subprocess.run(command, cwd=cwd, check=True, capture_output=True)
    return done.stdout.decode(errors="replace")


def sources() -> list[Source]:
    return cast(list[Source], tomllib.loads(SOURCES.read_text())["source"])


def mainline_source() -> Mainline:
    return cast(Mainline, tomllib.loads(SOURCES.read_text())["mainline"])


def write(path: Path, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["\t".join(REPORT_FIELDS)]
    lines += ["\t".join(str(getattr(row, field)) for field in REPORT_FIELDS) for row in rows]
    path.write_text("\n".join(lines) + "\n")


def read(path: Path) -> list[Row]:
    return [Row(*line.split("\t")) for line in path.read_text().splitlines()[1:]]


@dataclass(frozen=True)
class Sweep:
    """The sources fetched into work, indexed against the patch folder ours."""

    work: Path
    ours: Path
    declined_file: Path

    def fetch(self) -> None:
        for source in sources():
            if "paths" in source:
                self.fetch_paths(source)
            if "commits" in source:
                self.fetch_commits(source)
            print(f"fetched {source['name']}")
        self.fetch_mainline()

    def fetch_mainline(self) -> None:
        """Mainline's commit subjects since a tag, its trees left out: what it has merged."""
        source = mainline_source()
        git = self.work / "mainline.git"
        if not git.exists():
            run("git", "init", "-q", "--bare", str(git))
        run("git", "-C", str(git), "fetch", "-q", "--filter=tree:0",
            f"--shallow-exclude={source['since']}", source["url"],
            f"+{source['ref']}:refs/mainline")  # fmt: skip
        log = run("git", "-C", str(git), "log", "--format=%s", "refs/mainline")
        (self.work / "mainline-subjects.txt").write_text(log)
        print(f"fetched mainline: {len(log.splitlines())} subjects since {source['since']}")

    def declined(self) -> list[Declined]:
        """The patches we chose not to adopt, with why; none without the file."""
        if not self.declined_file.exists():
            return []
        return cast(list[Declined], tomllib.loads(self.declined_file.read_text())["declined"])

    def mainline(self) -> set[str]:
        """Mainline's subjects as fetched, bare; none before a fetch."""
        listing = self.work / "mainline-subjects.txt"
        lines = listing.read_text().splitlines() if listing.exists() else []
        return {bare_subject(line) for line in lines} - {""}

    def fetch_paths(self, source: Source) -> None:
        tree = self.work / "src" / source["name"]
        if not tree.exists():
            run("git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
                source["url"], str(tree))  # fmt: skip
        else:
            run("git", "fetch", "-q", "--depth", "1", "origin", "HEAD", cwd=tree)
            run("git", "reset", "-q", "--hard", "FETCH_HEAD", cwd=tree)
        folders = (f"/{p['path']}/" for p in source.get("paths", []))
        run("git", "sparse-checkout", "set", "--no-cone", *folders, cwd=tree)

    def fetch_commits(self, source: Source) -> None:
        """Each branch's commits whose subject its base lacks, exported one patch a commit."""
        git = self.work / "src" / f"{source['name']}.git"
        if not git.exists():
            run("git", "init", "-q", "--bare", str(git))
            run("git", "-C", str(git), "remote", "add", "src", source["url"])
        since = f"--shallow-since={source.get('since', SINCE_DEFAULT)}"
        for entry in source.get("commits", []):
            base_url, base_ref = entry["base"].split()
            line = entry["line"]
            run("git", "-C", str(git), "fetch", "-q", "--filter=blob:none", since, "src",
                f"+{entry['branch']}:refs/src/{line}")  # fmt: skip
            run("git", "-C", str(git), "fetch", "-q", "--filter=tree:0", since, base_url,
                f"+{base_ref}:refs/base/{line}")  # fmt: skip
            base = set(
                run("git", "-C", str(git), "log", "--format=%s", f"refs/base/{line}").splitlines()
            )
            out = self.work / "commits" / source["name"] / line
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir(parents=True)
            listing = run("git", "-C", str(git), "log", "--reverse", "--no-merges",
                          "--format=%H %s", f"refs/src/{line}")  # fmt: skip
            own = [c.split(" ", 1) for c in listing.splitlines()]
            for number, (commit, subject) in enumerate(c for c in own if c[1] not in base):
                text = run("git", "-C", str(git), "format-patch", "-1", "--stdout", commit)
                (out / f"{number:05d}-{norm(subject)[:60]}.patch").write_text(text)

    def candidates(self) -> list[Patch]:
        found: list[Patch] = []
        for source in sources():
            for entry in source.get("paths", []):
                folder = self.work / "src" / source["name"] / entry["path"]
                found += [patch_of(source["name"], p, entry) for p in ordered(folder)]
                found += dts_files(source["name"], folder, entry)
            for commits in source.get("commits", []):
                folder = self.work / "commits" / source["name"] / commits["line"]
                found += [
                    patch_of(source["name"], p, commits) for p in sorted(folder.glob("*.patch"))
                ]
        return found

    def carried(self) -> tuple[set[str], set[str]]:
        """The subjects and keys of every patch in ours."""
        subjects: set[str] = set()
        keys: set[str] = set()
        for path in self.ours.rglob("*.patch"):
            text = path.read_text(errors="replace")
            subjects |= {norm(subject_of(text, "")), norm(re.sub(r"^\d+-", "", path.stem))}
            keys.add(added_lines_key(text))
        return subjects - {""}, keys - {added_lines_key("")}

    def report(self) -> None:
        subjects, keys = self.carried()
        mainline = self.mainline()
        declined = self.declined()
        refused = {bare_subject(entry["subject"]) for entry in declined}
        rows: dict[str, Row] = {}
        for patch in self.candidates():
            if patch.key in rows:
                first = rows[patch.key]
                rows[patch.key] = replace(first, origin=f"{first.origin},{patch.origin}")
                continue
            rows[patch.key] = Row(
                status=status_of(patch, subjects, keys, mainline, refused),
                family=patch.family,
                line=patch.line,
                kind=kind_of(patch.files),
                subject=patch.subject,
                origin=f"{patch.origin}:{patch.path.relative_to(self.work)}",
                files=",".join(patch.files)[:FILES_SHOWN],
                key=patch.key,
            )
        report = self.work / "report.tsv"
        known = {row.key for row in read(report)} if report.exists() else set[str]()
        write(report, list(rows.values()))
        fresh = [r for r in rows.values() if r.status == "new" and r.key not in known]
        write(self.work / "new-since-last.tsv", fresh)
        summary: dict[tuple[str, str], int] = {}
        for row in rows.values():
            summary[row.family, row.status] = summary.get((row.family, row.status), 0) + 1
        for (family, status), count in sorted(summary.items()):
            print(f"{family:10} {status:5} {count}")
        print(f"new since the last report: {len(fresh)}")
        for entry, why in stale(declined, list(rows.values())):
            print(f"stale in {self.declined_file}: {entry['subject']}: {why}")

    def check(self, tree: Path, family: str, lines: list[str]) -> None:
        """A line's new patches applied in order to a git tree, each one committed that applies."""
        wanted = [
            r
            for r in read(self.work / "report.tsv")
            if r.status == "new" and r.family in (family, "kernel") and r.line in lines
        ]
        results: list[Row] = []
        for row in wanted:
            source = self.work / row.origin.split(",")[0].split(":", 1)[1]
            results.append(replace(row, status=apply(tree, source, row.files.split(",")[0])))
            print(f"{results[-1].status:10} {row.subject[:SUBJECT_SHOWN]}")
        write(self.work / f"check-{family}-{'+'.join(lines)}.tsv", results)


def patch_of(origin: str, path: Path, entry: PathEntry | CommitEntry) -> Patch:
    text = path.read_text(errors="replace")
    files = tuple(sorted(set(TARGET.findall(text))))
    family = family_of(files, entry["family"])
    subject = subject_of(text, path.stem)
    return Patch(origin, path, family, entry["line"], subject, files, added_lines_key(text))


def dts_files(origin: str, folder: Path, entry: PathEntry) -> list[Patch]:
    """A source's whole dts files, as patches that would add them."""
    found: list[Patch] = []
    for directory, target in DTS_DIRS.items():
        for path in sorted((folder / directory).rglob("*.dts*")):
            files = (f"{target}/{entry['family']}/{path.name}",)
            key = hashlib.sha1(path.read_bytes()).hexdigest()[:KEY_LENGTH]
            found.append(
                Patch(origin, path, entry["family"], entry["line"], f"add {path.name}", files, key)
            )
    return found


def apply(tree: Path, source: Path, first_file: str) -> str:
    """applies, upstream (already in the tree), present (a dts file there), or conflict."""
    # patch runs in the tree: a path relative to here would find no file there
    source = source.resolve()
    if source.suffix != ".patch":
        target = tree / first_file
        if target.exists():
            return "present"
        target.write_bytes(source.read_bytes())
        return commit(tree, source.name)
    forward = ["patch", "-p1", "--forward", "--batch", "-s", "-i", str(source)]
    if subprocess.run(forward, check=False, cwd=tree, capture_output=True).returncode == 0:
        return commit(tree, source.name)
    run("git", "checkout", "-q", "--", ".", cwd=tree)
    run("git", "clean", "-qfd", cwd=tree)
    reverse = ["patch", "-p1", "-R", "--dry-run", "--batch", "-s", "-i", str(source)]
    inside = subprocess.run(reverse, check=False, cwd=tree, capture_output=True).returncode == 0
    return "upstream" if inside else "conflict"


def commit(tree: Path, name: str) -> str:
    run("git", "add", "-A", cwd=tree)
    run("git", *SWEEP_IDENTITY, "commit", "-qm", name, cwd=tree)
    return "applies"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--work", type=Path, default=Path("build/patch-sweep"), help="its files")
    parser.add_argument("--ours", type=Path, default=Path("patches"), help="the patches we carry")
    parser.add_argument(
        "--declined",
        type=Path,
        default=Path("patches/declined.toml"),
        help="the patches we chose not to adopt, each with its reason",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch")
    commands.add_parser("report")
    checking = commands.add_parser("check")
    checking.add_argument("--tree", type=Path, required=True, help="a git tree, our series applied")
    checking.add_argument("--family", required=True, choices=FAMILIES)
    checking.add_argument("--line", required=True, help="the source lines, comma-separated")
    args = parser.parse_args()
    sweep = Sweep(work=args.work, ours=args.ours, declined_file=args.declined)
    if args.command == "fetch":
        sweep.fetch()
    elif args.command == "report":
        sweep.report()
    else:
        sweep.check(args.tree, args.family, args.line.split(","))


if __name__ == "__main__":
    main()
