"""Where a recipe's source comes from: a folder in the repo, an upstream git repository, Debian."""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from tvb_build import deb822, debversion
from tvb_build.deb822 import Paragraph

# the repo is mounted into the build container owned by another user
GIT = ["git", "-c", "safe.directory=*"]
# where a folder states its version; the first found wins
VERSIONS = [
    ("Makefile", re.compile(r"^VERSION\s*[:?]?=\s*(\S+)\s*$", re.MULTILINE)),
    ("CMakeLists.txt", re.compile(r"^project\(\S+\s+VERSION\s+([0-9.]+)", re.MULTILINE)),
]
# ls-remote's line for the commit an annotated tag names
PEELED = "^{}"
DEBIAN_SOURCES = Path("/etc/apt/sources.list.d/debian.sources")


class SourceError(Exception):
    pass


def git(*args: str) -> str:
    return subprocess.run([*GIT, *args], check=True, capture_output=True, text=True).stdout


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tracked_files(tree: Path) -> list[Path]:
    """The tree's files git tracks or would track, relative to it: never a build's output."""
    listing = git("-C", str(tree), "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    names = sorted({name for name in listing.split("\0") if name})
    return [Path(name) for name in names if (tree / name).is_file()]


@dataclass(frozen=True)
class PathSource:
    """Our own code, from a folder in the repo."""

    tree: Path
    name: str

    def version(self) -> str:
        for file_name, pattern in VERSIONS:
            file = self.tree / file_name
            found = pattern.search(file.read_text()) if file.is_file() else None
            if found:
                return found.group(1)
        names = " or ".join(file_name for file_name, _ in VERSIONS)
        raise SourceError(f"no version in {self.name}'s {names}")

    def inputs(self) -> list[str]:
        return [f"source/{f} {digest(self.tree / f)}" for f in tracked_files(self.tree)]

    def unpack(self, into: Path) -> None:
        for name in tracked_files(self.tree):
            (into / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.tree / name, into / name)

    def history(self) -> list[Path]:
        """The repo paths whose last commit dates the build."""
        return [self.tree]


@dataclass(frozen=True)
class Ref:
    name: str
    commit: str
    version: str


def remote_refs(url: str) -> dict[str, str]:
    """Each ref's commit, an annotated tag's the one it names."""
    listed: dict[str, str] = {}
    for line in git("ls-remote", url).splitlines():
        commit, name = line.split("\t")
        listed[name] = commit
    return {
        name: listed.get(name + PEELED, commit)
        for name, commit in listed.items()
        if not name.endswith(PEELED)
    }


@dataclass(frozen=True)
class GitSource:
    """An upstream's ref, the newest whose name the pattern matches; its group is the version."""

    url: str
    pattern: str

    @cached_property
    def ref(self) -> Ref:
        pattern = re.compile(self.pattern)
        matching = [
            Ref(name, commit, found.group(1))
            for name, commit in remote_refs(self.url).items()
            if (found := pattern.fullmatch(name))
        ]
        if not matching:
            raise SourceError(f"{self.url}: no ref matches {self.pattern}")
        return max(matching, key=lambda ref: debversion.sort_key(ref.version))

    def version(self) -> str:
        return self.ref.version

    def inputs(self) -> list[str]:
        return [f"source={self.ref.commit}"]

    def unpack(self, into: Path) -> None:
        into.mkdir(parents=True)
        in_tree = ("-C", str(into))
        git(*in_tree, "init", "-q")
        git(*in_tree, "fetch", "-q", "--depth", "1", self.url, self.ref.name)
        fetched = git(*in_tree, "rev-parse", "FETCH_HEAD^{commit}").strip()
        if fetched != self.ref.commit:
            raise SourceError(f"{self.url}: {self.ref.name} moved while fetching")
        git(*in_tree, "checkout", "-q", "FETCH_HEAD")
        shutil.rmtree(into / ".git")

    def history(self) -> list[Path]:
        return []


def newest_record(showsrc: str) -> Paragraph | None:
    records = deb822.parse(showsrc)
    return max(records, key=lambda r: debversion.sort_key(r["Version"])) if records else None


def dsc_sha256(record: Paragraph) -> str:
    return next(
        line.split()[0] for line in record["Checksums-Sha256"].splitlines() if line.endswith(".dsc")
    )


def binaries(record: Paragraph) -> list[Paragraph]:
    """Each binary deb's name and architectures, as debian/control has them; no installer udebs."""
    packages: list[Paragraph] = []
    for line in filter(None, record["Package-List"].splitlines()):
        name, package_type, *fields = line.split()
        if package_type != "deb":
            continue
        listed = next((f.removeprefix("arch=") for f in fields if f.startswith("arch=")), "any")
        packages.append({"Package": name, "Architecture": listed.replace(",", " ")})
    return packages


def with_debian_sources() -> None:
    """Debian's source packages listed beside its binaries."""
    text = DEBIAN_SOURCES.read_text()
    if "deb-src" in text:
        return
    listed = text.replace("Types: deb\n", "Types: deb deb-src\n")
    if listed == text:
        raise SourceError(f"{DEBIAN_SOURCES}: no 'Types: deb' to add deb-src to")
    DEBIAN_SOURCES.write_text(listed)
    subprocess.run(["apt-get", "-qq", "update"], check=True)


@dataclass(frozen=True)
class DebianSource:
    """Debian's newest source package of this name in the build's suite."""

    package: str

    @cached_property
    def record(self) -> Paragraph:
        with_debian_sources()
        listed = subprocess.run(
            ["apt-cache", "showsrc", "--only-source", self.package],
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        record = newest_record(listed)
        if record is None:
            raise SourceError(f"{self.package}: no such source in Debian")
        return record

    def version(self) -> str:
        return self.record["Version"]

    def inputs(self) -> list[str]:
        return [f"source={dsc_sha256(self.record)}"]

    def control(self) -> list[Paragraph]:
        relations = {k: v for k, v in self.record.items() if k.startswith("Build-Depends")}
        return [{"Source": self.package, **relations}, *binaries(self.record)]

    def unpack(self, into: Path) -> None:
        download = into.parent / "debian-source"
        download.mkdir(parents=True)
        subprocess.run(
            ["apt-get", "source", "-qq", "--only-source", f"{self.package}={self.version()}"],
            cwd=download,
            check=True,
        )
        (unpacked,) = [path for path in download.iterdir() if path.is_dir()]
        unpacked.rename(into)

    def history(self) -> list[Path]:
        return []


Source = PathSource | GitSource | DebianSource
