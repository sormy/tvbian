"""Where a recipe's source comes from: a folder in the repo, an upstream git repository, Debian."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import urllib.request
from dataclasses import dataclass, replace
from functools import cache, cached_property
from pathlib import Path
from typing import Self, cast

from tvb_build import deb822, debversion
from tvb_build.deb822 import Paragraph

# the repo is mounted into the build container owned by another user
GIT = ["git", "-c", "safe.directory=*"]
# where a folder states its version; the first found wins
VERSIONS = [
    ("Makefile", re.compile(r"^VERSION\s*[:?]?=\s*(\S+)\s*$", re.MULTILINE)),
    ("CMakeLists.txt", re.compile(r"^project\(\S+\s+VERSION\s+([0-9.]+)", re.MULTILINE)),
]
# a Linux tree's: make kernelversion's parts
LINUX_MAKEFILE = "Makefile"
LINUX_VERSION_FIELDS = ("VERSION", "PATCHLEVEL", "SUBLEVEL", "EXTRAVERSION")
LINUX_VERSION = re.compile(rf"^({'|'.join(LINUX_VERSION_FIELDS)})\s*=[ \t]*(\S*)", re.MULTILINE)
# ls-remote's line for the commit an annotated tag names
PEELED = "^{}"
# every file under a folder: where a path source's inputs start, and a test build's whole folder
EVERY_FILE = "**"
# an input glob's mark leaving out what it names; as in .gitignore, the last glob naming a file
# decides
EXCLUDED = "!"
DEBIAN_SOURCES = Path("/etc/apt/sources.list.d/debian.sources")
DEBIAN_ARCHIVE = "http://deb.debian.org/debian"
DEBIAN_KEYRING = "/usr/share/keyrings/debian-archive-keyring.pgp"
# another suite's source packages, apart from the build's apt so they never reach its installs
SUITES_APT = Path("/var/lib/tvb-build/suites")


# a git source's input when its submodules are fetched: their commits are the ref's own
SUBMODULES_INPUT = "submodules"
GITHUB = "https://github.com/"
# kernel.org's cgit refuses urllib's own
USER_AGENT = "tvb-build"
GITHUB_RAW = "https://raw.githubusercontent.com/"
# seconds; a stalled server fails the plan instead of hanging it
FETCH_TIMEOUT = 60
# kernel.org's releases, each kind's newest first
KERNEL_RELEASES = "https://www.kernel.org/releases.json"


class SourceError(Exception):
    pass


def linux_version(makefile: str) -> str:
    """The version a Linux tree's top Makefile states, as make kernelversion prints it."""
    parts = dict(LINUX_VERSION.findall(makefile))
    missing = [field for field in LINUX_VERSION_FIELDS if field not in parts]
    if missing:
        raise SourceError(f"{LINUX_MAKEFILE}: no {', '.join(missing)}")
    return f"{parts['VERSION']}.{parts['PATCHLEVEL']}.{parts['SUBLEVEL']}{parts['EXTRAVERSION']}"


def fetch_text(address: str) -> str:
    request = urllib.request.Request(address, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT) as response:
            text: str = response.read().decode()
    except OSError as error:
        raise SourceError(f"{address}: {error}") from error
    return text


def file_address(repository: str, commit: str, path: str) -> str:
    """One file of a repository at a commit: GitHub's raw file, or cgit's plain one."""
    if repository.startswith(GITHUB):
        project = repository.removeprefix(GITHUB).removesuffix(".git")
        return f"{GITHUB_RAW}{project}/{commit}/{path}"
    return f"{repository}/plain/{path}?id={commit}"


@cache
def followed(moniker: str) -> str:
    """The pattern matching kernel.org's newest release of that kind, longterm or stable, alone."""
    listing: object = json.loads(fetch_text(KERNEL_RELEASES))
    found = (
        cast("dict[str, object]", listing).get("releases") if isinstance(listing, dict) else None
    )
    releases = cast("list[object]", found) if isinstance(found, list) else []
    for release in releases:
        fields = cast("dict[str, object]", release) if isinstance(release, dict) else {}
        version = fields.get("version")
        if fields.get("moniker") == moniker and isinstance(version, str):
            return rf"refs/tags/v({re.escape(version)})"
    raise SourceError(f"{KERNEL_RELEASES}: no {moniker} release")


def git(*args: str) -> str:
    return subprocess.run([*GIT, *args], check=True, capture_output=True, text=True).stdout


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# never an input, whatever a tree's .gitignore leaves out: editors', patch's and the OS's leftovers
JUNK = (
    "**/.DS_Store",
    "**/*~",
    "**/*.sw?",
    "**/.#*",
    "**/#*#",
    "**/*.orig",
    "**/*.rej",
    "**/*.bak",
    "**/*.tmp",
    "**/__pycache__/**",
    "**/*.py[co]",
)


def tracked_files(tree: Path) -> list[Path]:
    """The tree's files git tracks or would track, relative to it: never a build's output."""
    listing = git("-C", str(tree), "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    names = sorted({name for name in listing.split("\0") if name})
    files = [Path(name) for name in names if (tree / name).is_file()]
    return [f for f in files if not any(f.full_match(junk) for junk in JUNK)]


def named_by(file: Path, pattern: str) -> bool:
    """A glob from the folder's root names a file, or a folder and every file under it."""
    return file.full_match(pattern) or file.full_match(f"{pattern}/**")


@dataclass(frozen=True)
class FilesSource:
    """Files from the repo with no upstream version: one file, or a folder's inputs, the files its
    globs name. The build gets those alone, so a file it needs and nobody named fails it."""

    path: Path
    name: str
    inputs_named: tuple[str, ...]

    def version(self) -> str:
        return ""

    def files(self) -> list[Path]:
        if self.path.is_file():
            return [Path(self.path.name)]
        tracked = tracked_files(self.path)
        chosen: set[Path] = set()
        for pattern in self.inputs_named:
            named = {f for f in tracked if named_by(f, pattern.removeprefix(EXCLUDED))}
            changed = named & chosen if pattern.startswith(EXCLUDED) else named - chosen
            if not changed:
                raise SourceError(f"{self.name}: {pattern} changes none of its inputs")
            chosen ^= changed
        if not chosen:
            raise SourceError(f"{self.name}: no input is left")
        return sorted(chosen)

    def whole(self) -> Self:
        return replace(self, inputs_named=(EVERY_FILE,))

    @property
    def root(self) -> Path:
        return self.path.parent if self.path.is_file() else self.path

    def inputs(self) -> list[str]:
        return [f"source/{f} {digest(self.root / f)}" for f in self.files()]

    def unpack(self, into: Path) -> None:
        for name in self.files():
            (into / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.root / name, into / name)

    def history(self) -> list[Path]:
        return [self.root / f for f in self.files()]


@dataclass(frozen=True)
class PathSource(FilesSource):
    """Our own code, from a folder in the repo."""

    def version(self) -> str:
        """From the first version file found, an input: the version is in every deb."""
        for file_name, pattern in VERSIONS:
            file = self.path / file_name
            found = pattern.search(file.read_text()) if file.is_file() else None
            if found and Path(file_name) not in self.files():
                raise SourceError(f"{self.name}: its version's {file_name} is not an input")
            if found:
                return found.group(1)
        names = " or ".join(file_name for file_name, _ in VERSIONS)
        raise SourceError(f"no version in {self.name}'s {names}")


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
    """An upstream's ref, the newest whose name the pattern matches, its group the version; or
    kernel.org's newest release of the kind it follows; or a commit alone, which states no
    version."""

    url: str
    pattern: str | None
    # its submodules too, at the commits the ref pins
    submodules: bool = False
    # the recipe's pin, or the commit its plan resolved, built even if its ref has moved on since
    commit: str | None = None
    # the paths fetched, blob-less, where a driver is one folder of a large repository
    subdirs: tuple[str, ...] = ()
    # kernel.org's release kind, longterm or stable, in place of a pattern
    follow: str | None = None
    # the same repository elsewhere, tried in order when url cannot be listed or read
    mirrors: tuple[str, ...] = ()

    @cached_property
    def listing(self) -> tuple[str, dict[str, str]]:
        """The first of url and its mirrors that lists its refs, and those refs."""
        failed: list[str] = []
        for address in (self.url, *self.mirrors):
            try:
                return address, remote_refs(address)
            except subprocess.CalledProcessError as error:
                failed.append(f"{address}: {str(error.stderr).strip()}")
        raise SourceError("; ".join(failed))

    @cached_property
    def ref(self) -> Ref:
        wanted = self.pattern or (followed(self.follow) if self.follow else None)
        if wanted is None:
            return Ref(str(self.commit), str(self.commit), "")
        pattern = re.compile(wanted)
        matching = [
            Ref(name, commit, found.group(1))
            for name, commit in self.listing[1].items()
            if (found := pattern.fullmatch(name))
        ]
        if not matching:
            raise SourceError(f"{self.url}: no ref matches {wanted}")
        if self.commit is not None:
            planned = [ref for ref in matching if ref.commit == self.commit]
            return planned[0] if planned else Ref(self.commit, self.commit, "")
        return max(matching, key=lambda ref: debversion.sort_key(ref.version))

    def version(self) -> str:
        if not self.ref.version:
            raise SourceError(f"{self.url}: commit {self.ref.commit} states no version")
        return self.ref.version

    def inputs(self) -> list[str]:
        return [f"source={self.ref.commit}", *([SUBMODULES_INPUT] if self.submodules else [])]

    def read(self, path: str) -> str:
        """One file at the ref's commit, from the address listed, else from the others."""
        commit, listed = self.ref.commit, self.listing[0]
        failed: list[str] = []
        for address in dict.fromkeys((listed, self.url, *self.mirrors)):
            try:
                return fetch_text(file_address(address, commit, path))
            except SourceError as error:
                failed.append(str(error))
        raise SourceError("; ".join(failed))

    def unpack(self, into: Path) -> None:
        """The ref's tree, its files dated by its commit, as a release tarball's are."""
        into.mkdir(parents=True)
        in_tree = ("-C", str(into))
        git(*in_tree, "init", "-q")
        # origin, which a relative submodule URL is resolved against
        git(*in_tree, "remote", "add", "origin", self.listing[0])
        blobless = ["--filter=blob:none"] if self.subdirs else []
        git(*in_tree, "fetch", "-q", "--depth", "1", *blobless, "origin", self.ref.name)
        fetched = git(*in_tree, "rev-parse", "FETCH_HEAD^{commit}").strip()
        if fetched != self.ref.commit:
            raise SourceError(f"{self.url}: {self.ref.name} moved while fetching")
        if self.submodules:
            git(*in_tree, "checkout", "-q", "FETCH_HEAD")
            git(*in_tree, "submodule", "update", "-q", "--init", "--recursive", "--depth", "1")
            # each submodule's .git, a file naming its history inside the top one
            for link in into.rglob(".git"):
                if link.is_file():
                    link.unlink()
        else:
            archive = into.parent / "source.tar"
            git(*in_tree, "archive", f"--output={archive}", "FETCH_HEAD", "--", *self.subdirs)
            subprocess.run(["tar", "-xf", str(archive), "-C", str(into)], check=True)
            archive.unlink()
        shutil.rmtree(into / ".git")

    def history(self) -> list[Path]:
        return []


@dataclass(frozen=True)
class HttpSource:
    """An upstream's release tarball, at a pinned SHA-256; the pattern's group on its name is the
    version."""

    url: str
    pattern: str
    sha256: str

    @property
    def file_name(self) -> str:
        return self.url.rsplit("/", 1)[-1]

    def version(self) -> str:
        found = re.fullmatch(self.pattern, self.file_name)
        if found is None:
            raise SourceError(f"{self.url}: its name does not match {self.pattern}")
        return found.group(1)

    def inputs(self) -> list[str]:
        return [f"source={self.sha256}"]

    def unpack(self, into: Path) -> None:
        tarball = into.parent / self.file_name
        into.mkdir(parents=True)
        urllib.request.urlretrieve(self.url, tarball)
        if digest(tarball) != self.sha256:
            raise SourceError(f"{self.url}: not the SHA-256 its recipe pins")
        subprocess.run(
            ["tar", "-xf", str(tarball), "-C", str(into), "--strip-components=1"], check=True
        )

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


@cache
def suite_apt(suite: str) -> tuple[str, ...]:
    """apt's options to see the suite's source packages alone, listed afresh once a run."""
    root = SUITES_APT / suite
    (root / "lists/partial").mkdir(parents=True, exist_ok=True)
    sources = root / "sources.list"
    sources.write_text(f"deb-src [signed-by={DEBIAN_KEYRING}] {DEBIAN_ARCHIVE} {suite} main\n")
    options = (
        *("-o", f"Dir::Etc::SourceList={sources}"),
        *("-o", "Dir::Etc::SourceParts=/dev/null"),
        *("-o", f"Dir::State::Lists={root / 'lists'}"),
    )
    subprocess.run(["apt-get", "-qq", *options, "update"], check=True)
    return options


@dataclass(frozen=True)
class DebianSource:
    """Debian's newest source package of this name, in the build's suite or the one named."""

    package: str
    suite: str | None = None

    @cached_property
    def apt(self) -> tuple[str, ...]:
        if self.suite is not None:
            return suite_apt(self.suite)
        with_debian_sources()
        return ()

    @cached_property
    def record(self) -> Paragraph:
        listed = subprocess.run(
            ["apt-cache", *self.apt, "showsrc", "--only-source", self.package],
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
            [
                *("apt-get", *self.apt, "source", "-qq", "--only-source"),
                f"{self.package}={self.version()}",
            ],
            cwd=download,
            check=True,
        )
        (unpacked,) = [path for path in download.iterdir() if path.is_dir()]
        unpacked.rename(into)

    def history(self) -> list[Path]:
        return []


@dataclass(frozen=True)
class StubSource:
    """A retired module's: no files, the reason its package is empty its one input."""

    why: str

    def version(self) -> str:
        return ""

    def inputs(self) -> list[str]:
        return [f"stub {self.why}"]

    def unpack(self, into: Path) -> None:
        into.mkdir(parents=True, exist_ok=True)

    def history(self) -> list[Path]:
        return []


Source = PathSource | FilesSource | GitSource | HttpSource | DebianSource | StubSource
