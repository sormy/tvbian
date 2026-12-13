"""A package folder: its recipe, its patches, its control, and where its source comes from."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from tvb_build import deb822
from tvb_build.deb822 import Paragraph
from tvb_build.source import (
    EVERY_FILE,
    EXCLUDED,
    DebianSource,
    FilesSource,
    GitSource,
    HttpSource,
    PathSource,
    Source,
)

RECIPE = "recipe"
SERIES = "series"
OWN_CONTROL = "debian/control"
# what joins the upstream version and our revision; a released shadow sorts above Debian's own build
# of that version, as apt only upgrades, and a local one below it, so an upgrade brings that back
SEPARATORS = {"own": "-", "shadow": "+tvb"}
LOCAL_SEPARATORS = {"own": "-", "shadow": "~"}
BUILD_DEPENDS = ["Build-Depends", "Build-Depends-Arch", "Build-Depends-Indep"]
# a build dependency's architecture list, [amd64 arm64] or [!armel]
ARCHITECTURE_LIST = re.compile(r"\[([^\]]*)\]")
# a build dependency's restriction list, <nocheck> or <!nocheck !cross>
RESTRICTION_LIST = re.compile(r"<([^>]*)>")
# a path source's files that are not inputs, as .gitignore names them; every other file is one
IGNORE_INPUTS = "Ignore-Inputs"
# a .gitignore line's mark taking back what lines above it ignore
TAKEN_BACK = "!"
# build dependencies of ours linked in statically: a change to one rebuilds what links it
STATIC = "Static-Build-Depends"
INSTALL_LISTS = "debian/*.install"
# dh-exec's "source => destination"; dh_install's "source... destination" or "source"
DH_EXEC_ARROW = "=>"
# dh-exec's architecture filters, variables and commands
DH_EXEC_UNREAD = ("[", "${", "$(")
# a shadow's, added to Debian's: what our patches build with
ADDED_BUILD_DEPENDS = "Build-Depends"
# a git source's submodules fetched with it
SUBMODULES = "Submodules"
SUBMODULES_ON = "yes"
# why a recipe stays out of releases
HELD = "Held"
# a recipe's compiler cache, off or its own of a size: "12G" for both, then a place's: "12G, ci off"
CCACHE = "Ccache"
CCACHE_ITEM = re.compile(r"(?:(ci|local) )?(off|\d+[KMGT])")
CCACHE_BOTH = ""
CCACHE_OFF = "off"
PACKAGE_NAME = re.compile(r"[a-z0-9][a-z0-9+.-]+")
# an own package's, above every version it was published at before: a shadow takes Debian's
EPOCH = "Epoch"
SHA256 = re.compile(r"[0-9a-f]{64}")


class RecipeError(Exception):
    pass


def names_architecture(architecture: str) -> set[str]:
    """What an architecture field may name to take in this architecture, on Linux."""
    return {"any", "linux-any", architecture, f"linux-{architecture}", f"any-{architecture}"}


def architectures_hold(listed: str, architecture: str) -> bool:
    """An architecture list, all names or all !names, takes in this architecture; none, every."""
    terms = listed.split()
    if not terms:
        return True
    named = {term.removeprefix("!") for term in terms} & names_architecture(architecture)
    return not named if terms[0].startswith("!") else bool(named)


def holds(restrictions: str, profiles: list[str]) -> bool:
    """Every term of one restriction list: a profile active, or !one inactive."""
    return all(
        (term.removeprefix("!") in profiles) != term.startswith("!")
        for term in restrictions.split()
    )


@dataclass(frozen=True)
class Recipe:
    folder: Path
    repo: Path
    fields: Paragraph
    upstream: Source

    @property
    def name(self) -> str:
        return self.folder.name

    @property
    def relative(self) -> str:
        return str(self.folder.relative_to(self.repo))

    @property
    def held(self) -> str:
        return self.fields.get(HELD, "")

    def ccache(self, ci: bool) -> str | None:
        """Its cache in CI or locally: off, the size of its own, or None to share one."""
        places = ccache_places(self.fields.get(CCACHE, ""))
        return places.get("ci" if ci else "local", places.get(CCACHE_BOTH))

    @property
    def added_build_depends(self) -> str | None:
        return self.fields.get(ADDED_BUILD_DEPENDS)

    @cached_property
    def control(self) -> list[Paragraph]:
        if not isinstance(self.upstream, DebianSource):
            return deb822.parse((self.folder / OWN_CONTROL).read_text())
        source, *binaries = self.upstream.control()
        if self.added_build_depends is not None:
            debian = source.get("Build-Depends", "")
            source = {**source, "Build-Depends": f"{self.added_build_depends}, {debian}"}
        return [source, *binaries]

    @property
    def source_package(self) -> str:
        return self.control[0]["Source"]

    @property
    def binaries(self) -> list[Paragraph]:
        return self.control[1:]

    @property
    def build_depends(self) -> set[str]:
        """The packages its build needs under any profile, alternatives included."""
        return {name for group in self.build_depends_groups() for name, _, _ in group}

    def build_depends_under(self, profiles: list[str], architecture: str) -> set[str]:
        """The packages a build under these profiles, on this architecture, installs, as dpkg
        reduces them: each alternative whose architecture list, [a b] or [!c], names this one and
        whose restriction formula, <a !b> <c>, admits it stays, and of each group the first."""
        installed: set[str] = set()
        for group in self.build_depends_groups():
            admitted = [
                name
                for name, arches, lists in group
                if architectures_hold(arches, architecture)
                and (not lists or any(holds(r, profiles) for r in lists))
            ]
            installed |= set(admitted[:1])
        return installed

    def build_depends_groups(self) -> list[list[tuple[str, str, list[str]]]]:
        """Each group of alternatives: every alternative's name, without its version, its
        architecture list and its restriction lists."""
        text = ",".join(self.control[0].get(field, "") for field in BUILD_DEPENDS)
        groups: list[list[tuple[str, str, list[str]]]] = []
        for group in text.split(","):
            alternatives: list[tuple[str, str, list[str]]] = []
            for part in group.split("|"):
                name = PACKAGE_NAME.match(part.strip())
                if name:
                    arches = ARCHITECTURE_LIST.search(part)
                    listed = arches.group(1) if arches else ""
                    alternatives.append((name.group(), listed, RESTRICTION_LIST.findall(part)))
            groups.append(alternatives)
        return groups

    @property
    def static(self) -> set[str]:
        return set(re.split(r"[,\s]+", self.fields.get(STATIC, "").strip())) - {""}

    @property
    def tested_apart(self) -> bool:
        """Our own code, tested by a build of its whole folder: a package build skips its tests."""
        return isinstance(self.upstream, PathSource)

    @property
    def patches(self) -> list[Path]:
        """The series' patches, each a path under the repo's patches/; a # starts a comment."""
        series = self.folder / SERIES
        lines = series.read_text().splitlines() if series.is_file() else []
        names = (line.partition("#")[0].strip() for line in lines)
        return [self.repo / "patches" / name for name in names if name]

    def version(self, revision: str) -> str:
        epoch = f"{self.fields[EPOCH]}:" if EPOCH in self.fields else ""
        upstream = self.upstream.version()
        if not upstream:  # files: the revision is the whole version
            return f"{epoch}{revision}"
        # a release's revision is a number; the plan reads the version before it with none
        released = revision == "" or revision.isdigit()
        separator = (SEPARATORS if released else LOCAL_SEPARATORS)[self.fields["Kind"]]
        return f"{epoch}{upstream}{separator}{revision}"


def ccache_places(text: str) -> dict[str, str]:
    """Each place's value; CCACHE_BOTH's where an item names none."""
    places: dict[str, str] = {}
    for item in filter(None, (part.strip() for part in text.split(","))):
        found = CCACHE_ITEM.fullmatch(item)
        if found is None:
            raise RecipeError(f"{CCACHE}: {item!r} is not 'off' or a size, for ci or local")
        place = found.group(1) or CCACHE_BOTH
        if place in places:
            raise RecipeError(f"{CCACHE}: {item!r} sets its place twice")
        places[place] = found.group(2)
    return places


def install_sources(folder: Path) -> tuple[str, ...]:
    """What a package's install lists take from its source, each once, its own debian/ left out."""
    found: list[str] = []
    for listing in sorted(folder.glob(INSTALL_LISTS)):
        for line in map(str.strip, listing.read_text().splitlines()):
            if not line or line.startswith("#"):
                continue
            unread = [form for form in DH_EXEC_UNREAD if form in line]
            if unread:
                raise RecipeError(
                    f"{listing}: {line!r} uses dh-exec's {unread}, which no input reads"
                )
            sources = install_line_sources(listing, line)
            found += [s for s in sources if not s.startswith("debian/") and s not in found]
    return tuple(found)


def install_line_sources(listing: Path, line: str) -> list[str]:
    """A line's sources: before dh-exec's arrow, or every word but a destination after two."""
    if DH_EXEC_ARROW in line:
        words = [line.partition(DH_EXEC_ARROW)[0].strip()]
    else:
        words = line.split()
        words = words[:-1] or words
    return [normal_pattern(listing, w) for w in words]


def ignored_patterns(relative: Path, text: str) -> tuple[str, ...]:
    """Ignore-Inputs' lines as the source's input globs, in order: each ignores what it names, one
    after ! takes it back; split as a shell would, so a name with a space is quoted."""
    try:
        words = shlex.split(text)
    except ValueError as error:
        raise RecipeError(f"{relative}: {IGNORE_INPUTS}: {error}") from error
    patterns: list[str] = []
    for word in words:
        glob = normal_pattern(relative, word.removeprefix(TAKEN_BACK))
        patterns.append(glob if word.startswith(TAKEN_BACK) else EXCLUDED + glob)
    return tuple(patterns)


def normal_pattern(relative: Path, pattern: str) -> str:
    """A glob from a folder's root, one way written: ./src, src/ and src//a as src and src/a; an
    empty, absolute or .. one refused."""
    parts = [part for part in pattern.split("/") if part not in {"", "."}]
    if not parts or pattern.startswith("/") or ".." in parts:
        raise RecipeError(f"{relative}: {pattern!r} is no path inside its folder")
    return "/".join(parts)


def refuse_fields_of_other_modes(relative: Path, mode: str | None, fields: Paragraph) -> None:
    if mode in {"path", "files", "debian"} and "Matching-Pattern" in fields:
        raise RecipeError(f"{relative}: Matching-Pattern given to a {mode} source")
    if mode != "debian" and "Suite" in fields:
        raise RecipeError(f"{relative}: Suite given to a {mode} source")
    if (mode == "http") != ("Sha256" in fields):
        raise RecipeError(f"{relative}: Sha256 pins an http source, and only it")
    submodules = fields.get(SUBMODULES)
    if submodules is not None and (mode != "git" or submodules != SUBMODULES_ON):
        raise RecipeError(f"{relative}: {SUBMODULES}: {SUBMODULES_ON} is for a git source only")
    if mode != "path" and IGNORE_INPUTS in fields:
        raise RecipeError(f"{relative}: {IGNORE_INPUTS} names a path source's files, and only its")


def upstream(repo: Path, relative: Path, fields: Paragraph) -> Source:
    mode, source = fields.get("Mode"), fields.get("Source", "")
    pattern, suite = fields.get("Matching-Pattern"), fields.get("Suite")
    refuse_fields_of_other_modes(relative, mode, fields)
    if mode == "path":
        ignored = ignored_patterns(relative, fields.get(IGNORE_INPUTS, ""))
        return PathSource(repo / source, source, (EVERY_FILE, *ignored))
    if mode == "files":
        named = install_sources(repo / relative)
        if not named and (repo / source).is_dir():
            raise RecipeError(f"{relative}: no install list names a file of {source}")
        return FilesSource(repo / source, source, named)
    if mode == "debian":
        return DebianSource(source, suite)
    if mode in {"git", "http"} and (pattern is None or re.compile(pattern).groups != 1):
        raise RecipeError(f"{relative}: Matching-Pattern needs one group, the version")
    if mode == "git" and pattern is not None:
        return GitSource(source, pattern, fields.get(SUBMODULES) == SUBMODULES_ON)
    if mode == "http" and pattern is not None:
        sha256 = fields["Sha256"]
        if not SHA256.fullmatch(sha256):
            raise RecipeError(f"{relative}: Sha256 {sha256!r} is not a SHA-256")
        return HttpSource(source, pattern, sha256)
    raise RecipeError(f"{relative}: Mode {mode!r} unsupported")


def load(repo: Path, folder: Path) -> Recipe:
    """The recipe in folder, relative to repo or absolute."""
    folder = repo / folder
    relative = folder.relative_to(repo)
    sources = deb822.parse((folder / RECIPE).read_text())
    if len(sources) != 1:
        raise RecipeError(f"{relative}: not one source paragraph")
    fields = sources[0]
    kind = fields.get("Kind")
    if kind not in SEPARATORS:
        raise RecipeError(f"{relative}: Kind {kind!r} unsupported")
    if (kind == "shadow") != (fields.get("Mode") == "debian"):
        raise RecipeError(f"{relative}: Kind shadow, and only it, takes Mode debian")
    if (kind == "own") != (folder / OWN_CONTROL).is_file():
        raise RecipeError(f"{relative}: Kind own brings its debian/, a shadow takes Debian's")
    if kind != "own" and EPOCH in fields:
        raise RecipeError(f"{relative}: {EPOCH} is an own package's; a shadow takes Debian's")
    if not fields.get(EPOCH, "0").isdigit():
        raise RecipeError(f"{relative}: {EPOCH} {fields[EPOCH]!r} is not a number")
    if kind == "own" and ADDED_BUILD_DEPENDS in fields:
        raise RecipeError(f"{relative}: {ADDED_BUILD_DEPENDS} is in its debian/control")
    try:
        ccache_places(fields.get(CCACHE, ""))
    except RecipeError as error:
        raise RecipeError(f"{relative}: {error}") from error
    recipe = Recipe(folder, repo, fields, upstream(repo, relative, fields))
    for patch in recipe.patches:
        if not patch.is_file():
            raise RecipeError(f"{relative}: no {patch.relative_to(repo)}")
    return recipe


def makers(recipes: list[Recipe]) -> dict[str, str]:
    """Each package our recipes make, and the folder of the recipe making it."""
    return {b["Package"]: r.relative for r in recipes for b in r.binaries}


def released(recipes: list[Recipe]) -> set[str]:
    """Each package a release makes: a held recipe's comes from Debian."""
    return set(makers([r for r in recipes if not r.held]))


def build_order(recipes: list[Recipe]) -> list[Recipe]:
    """Each recipe after those making a package it builds with; otherwise in the order given."""
    made = makers(recipes)
    waits = {
        r.relative: {made[n] for n in r.build_depends if n in made} - {r.relative} for r in recipes
    }
    ordered: list[Recipe] = []
    done: set[str] = set()
    while len(ordered) < len(recipes):
        ready = [r for r in recipes if r.relative not in done and waits[r.relative] <= done]
        if not ready:
            raise RecipeError(f"a build dependency cycle among {sorted(set(waits) - done)}")
        ordered.append(ready[0])
        done.add(ready[0].relative)
    return ordered


def every(repo: Path) -> list[Recipe]:
    """Every recipe, in build order."""
    paths = sorted(repo.glob(f"packages/*/*/{RECIPE}"))
    return build_order([load(repo, path.parent) for path in paths])
