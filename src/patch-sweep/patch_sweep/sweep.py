"""Kernel patches other trees carry for our families, and which of them a patch folder lacks.

fetch   each source of sources.toml into <work>/src, its commits exported as patches
report  every patch indexed against <ours>, mainline and <declined>: <work>/report.tsv, and
        new-since-last.tsv; a declined entry no source still needs is printed as stale
check   a family line's new patches applied in order to a git tree: check-<family>-<line>.tsv
classify a check's conflicts sorted into present, upstream, ours, moved:
        conflicts-<family>-<line>.tsv
prune   the patches a check found to apply, cut down to a set that builds: kept- and
        dropped-<family>-<line>.txt
ours    every patch in <ours>: the kernels whose series use it, the sources that carry it: ours.tsv
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import tomllib
from dataclasses import dataclass, fields, replace
from email.header import decode_header, make_header
from pathlib import Path
from typing import NotRequired, TypedDict, cast

import yaml

from patch_sweep.classify import classify, our_files
from patch_sweep.common import (
    SUBJECT_SHOWN,
    TARGET,
    Row,
    apply,
    read,
    run,
    series_paths,
)
from patch_sweep.prune import prune

SOURCES = Path(__file__).with_name("sources.toml")
SUBJECT = re.compile(r"^Subject: (?:\[[^\]]*\] ?)*(.*(?:\n[ \t]+.*)*)", re.MULTILINE)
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
FILES_SHOWN = 200
# arm64 only: a 32-bit dts target adds rows nobody can take
ARM64_DTS = "arch/arm64/"
# check's verdicts for a patch our tree already has: it applies in reverse, or its file exists
IN_TREE_VERDICTS = {"upstream", "present"}
# a distribution's mark before an upstream subject: "FROMGIT(6.20): ", "[WIP-HDR]: ", "LOCAL: "
DISTRIBUTION_MARK = re.compile(
    r"^(?:\[[^\]]*\]\s*:?\s*|(?:FROMGIT|FROMLIST|BACKPORT|UPSTREAM)\([^)]*\)\s*:\s*|(?:WIP|LOCAL|HACK)\s*:\s*)+",
    re.IGNORECASE,
)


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


class DtsDirectory(TypedDict):
    source: str
    target: str


# a dashed key needs the functional form
ConfigSection = TypedDict("ConfigSection", {"dts-directories": list[DtsDirectory]}, total=False)


class PatchingConfig(TypedDict, total=False):
    config: ConfigSection


@dataclass(frozen=True)
class Patch:
    origin: str
    path: Path
    family: str
    line: str
    subject: str
    files: tuple[str, ...]
    key: str
    mails: tuple[str, ...] = ()  # every mail's subject, where a file carries a series


REPORT_FIELDS = tuple(f.name for f in fields(Row))


@dataclass(frozen=True)
class Carried:
    path: str
    kernels: str
    origins: str


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def bare_subject(subject: str) -> str:
    """A subject as upstream would title it: a distribution's mark taken off, then normalized."""
    return norm(DISTRIBUTION_MARK.sub("", subject.strip()))


@dataclass(frozen=True)
class Known:
    """What a candidate patch is matched against, each set as bare subjects or added-line keys."""

    subjects: set[str]
    keys: set[str]
    mainline: set[str]
    declined: set[str]
    in_tree: set[str]


def status_of(patch: Patch, known: Known) -> str:
    """ours where we carry its added lines, or some of its mails and the rest is upstream or
    declined; upstream where mainline has every mail; in-tree where a check found our tree has it;
    declined where we chose not to; else new."""
    mails = patch.mails or (patch.subject,)
    others = [bare_subject(mail) for mail in mails if norm(mail) not in known.subjects]
    settled = known.mainline | known.declined
    if patch.key in known.keys or (len(others) < len(mails) and settled.issuperset(others)):
        return "ours"
    if known.mainline.issuperset(others):
        return "upstream"
    if patch.key in known.in_tree:
        return "in-tree"
    return "declined" if bare_subject(patch.subject) in known.declined else "new"


def stale(
    declined: list[Declined], rows: list[Row], later_mails: set[str]
) -> list[tuple[Declined, str]]:
    """Each declined entry no longer needed: no source carries it, as a patch of its own or as a
    later mail of one, or it is ours or upstream now."""
    statuses: dict[str, set[str]] = {}
    for row in rows:
        statuses.setdefault(bare_subject(row.subject), set()).add(row.status)
    found: list[tuple[Declined, str]] = []
    for entry in declined:
        status = statuses.get(bare_subject(entry["subject"]), set())
        if not status and bare_subject(entry["subject"]) not in later_mails:
            found.append((entry, "no source carries it"))
        elif status and "declined" not in status:
            found.append((entry, f"it is {'/'.join(sorted(status))} now"))
    return found


def added_lines_key(text: str) -> str:
    """A patch's own content, its context and whitespace aside: the same in every tree."""
    added = (line[1:].strip() for line in text.splitlines() if line.startswith("+"))
    body = "".join(line for line in added if not line.startswith("++"))
    return hashlib.sha1(body.encode()).hexdigest()[:KEY_LENGTH]


def subjects_of(text: str) -> tuple[str, ...]:
    """Each mail's subject in a patch, its MIME-encoded words decoded."""
    joined = (re.sub(r"\s+", " ", found).strip() for found in SUBJECT.findall(text))
    return tuple(str(make_header(decode_header(subject))) for subject in joined)


def subject_of(text: str, fallback: str) -> str:
    """A patch's first subject, or fallback where it has none."""
    subjects = subjects_of(text)
    return subjects[0] if subjects else fallback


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


def sources() -> list[Source]:
    return cast(list[Source], tomllib.loads(SOURCES.read_text())["source"])


def mainline_source() -> Mainline:
    return cast(Mainline, tomllib.loads(SOURCES.read_text())["mainline"])


def write(path: Path, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["\t".join(REPORT_FIELDS)]
    lines += ["\t".join(str(getattr(row, field)) for field in REPORT_FIELDS) for row in rows]
    path.write_text("\n".join(lines) + "\n")


@dataclass(frozen=True)
class Sweep:
    """The sources fetched into work, indexed against the patch folder ours."""

    work: Path
    ours: Path
    declined_file: Path
    series: tuple[Path, ...]

    def used(self) -> dict[str, set[str]]:
        """Each patch a kernel's series lists, by its path in ours, with the kernels listing it."""
        kernels: dict[str, set[str]] = {}
        for series in self.series:
            for path in series_paths(series.read_text()):
                kernels.setdefault(path, set()).add(series.parent.name)
        return kernels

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

    def in_tree(self) -> set[str]:
        """The keys of patches a check found our tree already has: reversed cleanly, or present."""
        return {
            row.key
            for check in self.work.glob("check-*.tsv")
            for row in read(check)
            if row.status in IN_TREE_VERDICTS
        }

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
            for number, (sha, subject) in enumerate(c for c in own if c[1] not in base):
                text = run("git", "-C", str(git), "format-patch", "-1", "--stdout", sha)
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
        """The subjects and keys of every patch in ours that a kernel uses."""
        subjects: set[str] = set()
        keys: set[str] = set()
        used = self.used()
        for path in self.ours.rglob("*.patch"):
            if path.relative_to(self.ours).as_posix() not in used:
                continue
            text = path.read_text(errors="replace")
            subjects |= {norm(s) for s in subjects_of(text)} | {
                norm(re.sub(r"^\d+-", "", path.stem))
            }
            keys.add(added_lines_key(text))
        return subjects - {""}, keys - {added_lines_key("")}

    def report(self) -> None:
        subjects, keys = self.carried()
        mainline = self.mainline()
        declined = self.declined()
        refused = {bare_subject(entry["subject"]) for entry in declined}
        known = Known(subjects, keys, mainline, refused, self.in_tree())
        rows: dict[str, Row] = {}
        later_mails: set[str] = set()
        for patch in self.candidates():
            later_mails |= {bare_subject(mail) for mail in patch.mails[1:]}
            if patch.key in rows:
                first = rows[patch.key]
                rows[patch.key] = replace(first, origin=f"{first.origin},{patch.origin}")
                continue
            rows[patch.key] = Row(
                status=status_of(patch, known),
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
        for entry, why in stale(declined, list(rows.values()), later_mails):
            print(f"stale in {self.declined_file}: {entry['subject']}: {why}")

    def carried_report(self) -> None:
        """Every patch in ours: the kernels using it, the sources carrying it by key or subject."""
        by_key: dict[str, set[str]] = {}
        by_subject: dict[str, set[str]] = {}
        for patch in self.candidates():
            by_key.setdefault(patch.key, set()).add(patch.origin)
            by_subject.setdefault(bare_subject(patch.subject), set()).add(patch.origin)
        used = self.used()
        rows: list[Carried] = []
        for path in sorted(self.ours.rglob("*.patch")):
            text = path.read_text(errors="replace")
            key, subject = added_lines_key(text), bare_subject(subject_of(text, ""))
            origins = by_key.get(key, set()) | by_subject.get(subject, set())
            name = path.relative_to(self.ours).as_posix()
            rows.append(
                Carried(name, ",".join(sorted(used.get(name, set()))), ",".join(sorted(origins)))
            )
        out = self.work / "ours.tsv"
        out.write_text(
            "path\tkernels\torigins\n"
            + "".join(f"{r.path}\t{r.kernels}\t{r.origins}\n" for r in rows)
        )
        # a folder no series names at all is applied whole, by a script, not patch by patch
        listed = {r.path.split("/", 1)[0] for r in rows if r.kernels}
        unused = [r for r in rows if not r.kernels and r.path.split("/", 1)[0] in listed]
        whole = {r.path.split("/", 1)[0] for r in rows} - listed
        print(f"imported, used:   {sum(1 for r in rows if r.kernels and r.origins)}")
        print(f"ours alone, used: {sum(1 for r in rows if r.kernels and not r.origins)}")
        print(f"folders no series names, applied whole: {', '.join(sorted(whole))}")
        print(f"in a series folder, used by none: {len(unused)}")
        for r in unused:
            print(f"  unused {r.path}")

    def check(self, tree: Path, family: str, lines: list[str]) -> None:
        """A line's new patches applied in order to a git tree, each one committed that applies.
        Conflicts are retried after a full pass, until a pass applies none more: one can fail
        only because a later patch in the order had not landed yet."""
        wanted = [
            r
            for r in read(self.work / "report.tsv")
            if r.status == "new" and r.family in (family, "kernel") and r.line in lines
        ]
        results = [self.attempt(tree, row) for row in wanted]
        landed = True
        while landed:
            landed = False
            for index, row in enumerate(results):
                if row.status == "conflict":
                    fresh = self.attempt(tree, row)
                    if fresh.status != "conflict":
                        results[index] = fresh
                        landed = True
        write(self.work / f"check-{family}-{'+'.join(lines)}.tsv", results)

    def attempt(self, tree: Path, row: Row) -> Row:
        """One patch tried on the tree as it stands."""
        source = self.work / row.origin.split(",")[0].split(":", 1)[1]
        status = apply(tree, source, row.files.split(",")[0])
        print(f"{status:10} {row.subject[:SUBJECT_SHOWN]}")
        return replace(row, status=status)


def patch_of(origin: str, path: Path, entry: PathEntry | CommitEntry) -> Patch:
    text = path.read_text(errors="replace")
    files = tuple(sorted(set(TARGET.findall(text))))
    family = family_of(files, entry["family"])
    mails = subjects_of(text)
    subject = mails[0] if mails else path.stem
    return Patch(origin, path, family, entry["line"], subject, files, added_lines_key(text), mails)


def dts_directories(folder: Path) -> list[tuple[str, str]]:
    """A source's folders of whole dts files, from its patching config: each target as it is, and
    only arm64's. A folder without the config has none."""
    config = folder / "0000.patching_config.yaml"
    if not config.exists():
        return []
    parsed = cast(PatchingConfig, yaml.safe_load(config.read_text()) or {})
    section = parsed.get("config")
    if section is None:
        return []
    entries = section.get("dts-directories")
    if entries is None:
        return []
    return [
        (entry["source"], entry["target"])
        for entry in entries
        if entry["target"].startswith(ARM64_DTS)
    ]


def dts_files(origin: str, folder: Path, entry: PathEntry) -> list[Patch]:
    """A source's whole dts files, as patches that would add them: each at the target its patching
    config names, its place within the source folder kept."""
    found: list[Patch] = []
    for source, target in dts_directories(folder):
        root = folder / source
        for path in sorted(root.rglob("*.dts*")):
            if path.suffix not in (".dts", ".dtsi"):
                continue  # a .dts.disabled is the source's own way of disabling a board
            files = (f"{target}/{path.relative_to(root).as_posix()}",)
            key = hashlib.sha1(path.read_bytes()).hexdigest()[:KEY_LENGTH]
            found.append(
                Patch(origin, path, entry["family"], entry["line"], f"add {path.name}", files, key)
            )
    return found


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--work", type=Path, default=Path("build/patch-sweep"), help="its files")
    parser.add_argument("--ours", type=Path, default=Path("patches"), help="the patches we carry")
    parser.add_argument(
        "--series",
        type=Path,
        nargs="*",
        default=sorted(Path("packages").glob("*/*/series")),
        help="the series whose patches count as adopted: every package's",
    )
    parser.add_argument(
        "--declined",
        type=Path,
        default=Path("patches/declined.toml"),
        help="the patches we chose not to adopt, each with its reason",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("fetch")
    commands.add_parser("report")
    commands.add_parser("ours")
    checking = commands.add_parser("check")
    checking.add_argument("--tree", type=Path, required=True, help="a git tree, our series applied")
    checking.add_argument("--family", required=True, choices=FAMILIES)
    checking.add_argument("--line", required=True, help="the source lines, comma-separated")
    classifying = commands.add_parser("classify")
    classifying.add_argument(
        "--tree", type=Path, required=True, help="a git tree, our series applied"
    )
    classifying.add_argument("--check", type=Path, required=True, help="a check's tsv")
    classifying.add_argument(
        "--kernel-series",
        type=Path,
        required=True,
        help="one kernel's series: the files its patches change are ours",
    )
    classifying.add_argument(
        "--upstream", type=Path, help="a pristine upstream tree, read the same way, without git"
    )
    pruning = commands.add_parser("prune")
    pruning.add_argument("--tree", type=Path, required=True, help="a git tree, our series applied")
    pruning.add_argument("--check", type=Path, required=True, help="a check's tsv")
    pruning.add_argument(
        "--config", type=Path, required=True, help="the recipe's config: its defconfig and fragment"
    )
    pruning.add_argument(
        "--build",
        default=f"make -k -s -j{os.cpu_count()} ARCH=arm64 Image modules dtbs",
        help="the build command, split by shlex",
    )
    args = parser.parse_args()
    sweep = Sweep(
        work=args.work, ours=args.ours, declined_file=args.declined, series=tuple(args.series)
    )
    if args.command == "fetch":
        sweep.fetch()
    elif args.command == "report":
        sweep.report()
    elif args.command == "ours":
        sweep.carried_report()
    elif args.command == "check":
        sweep.check(args.tree, args.family, args.line.split(","))
    elif args.command == "classify":
        overlap = our_files(args.kernel_series, args.ours)
        classify(args.work, args.tree, args.check, overlap, args.upstream)
    else:
        try:
            builds = prune(args.work, args.tree, args.check, args.config, args.build)
        except ValueError as refused:
            parser.exit(2, f"prune: {refused}\n")
        if not builds:
            parser.exit(1, "prune: what is kept does not build\n")


if __name__ == "__main__":
    main()
