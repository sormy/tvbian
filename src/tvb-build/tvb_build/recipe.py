"""A package folder: its recipe, its patches, its control, and where its source comes from."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from tvb_build import deb822
from tvb_build.deb822 import Paragraph
from tvb_build.source import DebianSource, FilesSource, GitSource, HttpSource, PathSource, Source

RECIPE = "recipe"
SERIES = "series"
OWN_CONTROL = "debian/control"
# what joins the upstream version and our revision; a released shadow sorts above Debian's own build
# of that version, as apt only upgrades, and a local one below it, so an upgrade brings that back
SEPARATORS = {"own": "-", "shadow": "+tvb"}
LOCAL_SEPARATORS = {"own": "-", "shadow": "~"}
BUILD_DEPENDS = ["Build-Depends", "Build-Depends-Arch", "Build-Depends-Indep"]
# a shadow's, added to Debian's: what our patches build with
ADDED_BUILD_DEPENDS = "Build-Depends"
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
        return self.fields.get("Held", "")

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
        """The packages its build needs, alternatives included, without versions."""
        text = ",".join(self.control[0].get(field, "") for field in BUILD_DEPENDS)
        names = (PACKAGE_NAME.match(part.strip()) for part in re.split(r"[,|]", text))
        return {name.group() for name in names if name}

    @property
    def compiled(self) -> bool:
        return any(b.get("Architecture") != "all" for b in self.binaries)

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


def upstream(repo: Path, relative: Path, fields: Paragraph) -> Source:
    mode, source = fields.get("Mode"), fields.get("Source", "")
    pattern, suite = fields.get("Matching-Pattern"), fields.get("Suite")
    if mode in {"path", "files", "debian"} and pattern is not None:
        raise RecipeError(f"{relative}: Matching-Pattern given to a {mode} source")
    if mode != "debian" and suite is not None:
        raise RecipeError(f"{relative}: Suite given to a {mode} source")
    if (mode == "http") != ("Sha256" in fields):
        raise RecipeError(f"{relative}: Sha256 pins an http source, and only it")
    if mode == "path":
        return PathSource(repo / source, source)
    if mode == "files":
        return FilesSource(repo / source, source)
    if mode == "debian":
        return DebianSource(source, suite)
    if mode in {"git", "http"} and (pattern is None or re.compile(pattern).groups != 1):
        raise RecipeError(f"{relative}: Matching-Pattern needs one group, the version")
    if mode == "git" and pattern is not None:
        return GitSource(source, pattern)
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


def build_order(recipes: list[Recipe]) -> list[Recipe]:
    """Each recipe after those making a package it builds with; otherwise in the order given."""
    makers = {b["Package"]: r.relative for r in recipes for b in r.binaries}
    waits = {
        r.relative: {makers[n] for n in r.build_depends if n in makers} - {r.relative}
        for r in recipes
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
