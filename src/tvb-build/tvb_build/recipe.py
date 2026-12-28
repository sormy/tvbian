"""A package folder: its recipe, its patches, its control, and where its source comes from."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from tvb_build import deb822, retired
from tvb_build.deb822 import Paragraph
from tvb_build.source import (
    EVERY_FILE,
    EXCLUDED,
    LINUX_MAKEFILE,
    DebianSource,
    FilesSource,
    GitSource,
    HttpSource,
    PathSource,
    Source,
    StubSource,
    linux_version,
)

RECIPE = "recipe"
SERIES = "series"
# a kernel series line's tag: a test hook, applied in a debug build alone
DEBUG_TAG = "@debug"
# a kernel or module series line's folder in the tree, before the patch: "drivers/media:a.patch"
SERIES_DIRECTORY = ":"
TREE_ROOT = "."
OWN_CONTROL = "debian/control"
# a kernel, built by its own Makefile's bindeb-pkg with the out-of-tree modules naming it; a module
# makes nothing alone
KERNEL, MODULE = "kernel", "module"
# what joins the upstream version and our revision; a released shadow sorts above Debian's own build
# of that version, as apt only upgrades, and a local one below it, so an upgrade brings that back
SEPARATORS = {"own": "-", "shadow": "+tvb", KERNEL: "-", MODULE: "-"}
LOCAL_SEPARATORS = {"own": "-", "shadow": "~", KERNEL: "-", MODULE: "-"}
# a git source's pinned commit, in place of a pattern
COMMIT = "Commit"
# a git source's folders, the rest of its repository never fetched
SUBDIRS = "Subdirs"
# a git source's copies elsewhere, tried in order when its own cannot be listed
MIRROR = "Mirror"
# the kernel recipe whose defconfig and fragment a kernel builds on
EXTENDS = "Extends"
# a kernel's kernel.org release kind, in place of a pattern
FOLLOW = "Follow"
FOLLOWED = {"longterm", "stable"}
# a module's kernels, by folder name
KERNELS = "Kernels"
# a module's make arguments, split as a shell would
MAKE_ARGS = "Make-Args"
# a kernel's or own recipe's repo files its build reads besides its own, by glob
INPUTS = "Inputs"
INPUT_KINDS = {KERNEL, "own"}
# each kind's own fields
KIND_FIELDS = {KERNEL: {EXTENDS, FOLLOW}, MODULE: {KERNELS, MAKE_ARGS}}
# where a retired module's recipe was, naming its stub
MODULES = "packages/modules"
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
    def kind(self) -> str:
        return self.fields["Kind"]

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
        if self.kind == KERNEL:
            # the metapackage, whose inputs stand for every package the build makes, then the
            # metapackages of the kernels it replaces
            metas = [{"Package": f"linux-image-tvb-{n}", "Architecture": "any"} for n in self.metas]
            return [{"Source": self.name}, *metas]
        if self.kind == MODULE:
            return [{"Source": self.name}]
        if not isinstance(self.upstream, DebianSource):
            return deb822.parse((self.folder / OWN_CONTROL).read_text())
        source, *binaries = self.upstream.control()
        if self.added_build_depends is not None:
            debian = source.get("Build-Depends", "")
            source = {**source, "Build-Depends": f"{self.added_build_depends}, {debian}"}
        return [source, *binaries]

    @cached_property
    def replaced(self) -> list[str]:
        """The kernels retired into this one, by folder name."""
        return retired.load(self.repo).replaced_by(self.name)

    @property
    def metas(self) -> list[str]:
        """A kernel's metapackages, by kernel: its own, then each it replaces."""
        return [self.name, *self.replaced]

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

    @cached_property
    def entries(self) -> list[tuple[str, Path, tuple[str, ...]]]:
        """Its series' lines: the tree's folder a patch applies in, its path under the repo's
        patches/, and its tags; a # starts a comment."""
        series = self.folder / SERIES
        lines = series.read_text().splitlines() if series.is_file() else []
        found: list[tuple[str, Path, tuple[str, ...]]] = []
        for line in filter(None, (line.partition("#")[0].strip() for line in lines)):
            name, *tags = line.split()
            folder, _, patch = name.rpartition(SERIES_DIRECTORY)
            found.append((folder or TREE_ROOT, self.repo / "patches" / patch, tuple(tags)))
        return found

    @property
    def patches(self) -> list[Path]:
        """Every patch its series names, a debug build's too."""
        return [p for _, p, _ in self.entries]

    def series(self, debug: bool = False) -> list[tuple[str, Path]]:
        """The patches a build applies, in order, each with its tree's folder."""
        return [(f, p) for f, p, tags in self.entries if debug or DEBUG_TAG not in tags]

    @property
    def inputs(self) -> list[Path]:
        """The repo files its build reads besides its own."""
        named = (self.repo.glob(pattern) for pattern in self.fields.get(INPUTS, "").split())
        return sorted(p for found in named for p in found if p.is_file())

    @cached_property
    def chain(self) -> list[Recipe]:
        """The kernel recipes it builds on, the first extended first, then itself."""
        extended = self.fields.get(EXTENDS)
        return [*(load(self.repo, Path(extended)).chain if extended else []), self]

    @cached_property
    def upstream_version(self) -> str:
        """A kernel's is its tree's Makefile's, the version every package it makes carries."""
        if self.kind == KERNEL:
            assert isinstance(self.upstream, GitSource)
            return linux_version(self.upstream.read(LINUX_MAKEFILE))
        return self.upstream.version()

    def version(self, revision: str) -> str:
        epoch = f"{self.fields[EPOCH]}:" if EPOCH in self.fields else ""
        upstream = self.upstream_version
        if not upstream:  # files: the revision is the whole version
            return f"{epoch}{revision}"
        # a release's revision is a number; the plan reads the version before it with none
        released = revision == "" or revision.isdigit()
        separator = (SEPARATORS if released else LOCAL_SEPARATORS)[self.kind]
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
    if mode != "git" and any(f in fields for f in (COMMIT, SUBDIRS, MIRROR)):
        raise RecipeError(f"{relative}: {COMMIT}, {SUBDIRS} and {MIRROR} are a git source's")
    if mode == "git" and sum(f in fields for f in ("Matching-Pattern", COMMIT, FOLLOW)) != 1:
        raise RecipeError(
            f"{relative}: a git source takes a Matching-Pattern, {COMMIT} or {FOLLOW}"
        )


def refuse_fields_of_other_kinds(repo: Path, relative: Path, kind: str, fields: Paragraph) -> None:
    for owner, owned in KIND_FIELDS.items():
        if kind != owner and owned & fields.keys():
            raise RecipeError(f"{relative}: {sorted(owned & fields.keys())} are a {owner}'s")
    if INPUTS in fields and kind not in INPUT_KINDS:
        raise RecipeError(f"{relative}: {INPUTS} are a kernel's or an own recipe's")
    if kind == KERNEL and fields.get("Mode") != "git":
        raise RecipeError(f"{relative}: a kernel's version is its tree's Makefile's: Mode git")
    if fields.get(FOLLOW, next(iter(FOLLOWED))) not in FOLLOWED:
        raise RecipeError(f"{relative}: {FOLLOW} is one of {sorted(FOLLOWED)}")
    for pattern in fields.get(INPUTS, "").split():
        if not any(p.is_file() for p in repo.glob(pattern)):
            raise RecipeError(f"{relative}: {INPUTS}: {pattern} names no file")


def refuse_series_of_other_kinds(relative: Path, recipe: Recipe) -> None:
    """A tree's folder and the debug tag are tvb-build's: dpkg's quilt knows neither."""
    placed = [f for f, _, _ in recipe.entries if f != TREE_ROOT]
    if placed and recipe.kind not in {KERNEL, MODULE}:
        raise RecipeError(f"{relative}: dpkg applies a series at the tree's root, not {placed[0]}")
    tags = {t for _, _, found in recipe.entries for t in found}
    if tags - {DEBUG_TAG}:
        raise RecipeError(f"{relative}: series tags {sorted(tags - {DEBUG_TAG})}: only {DEBUG_TAG}")
    if tags and recipe.kind != KERNEL:
        raise RecipeError(f"{relative}: {DEBUG_TAG} marks a kernel's test hooks")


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
    pinned = COMMIT in fields or FOLLOW in fields
    if (
        mode in {"git", "http"}
        and not pinned
        and (pattern is None or re.compile(pattern).groups != 1)
    ):
        raise RecipeError(f"{relative}: Matching-Pattern needs one group, the version")
    if mode == "git":
        submodules = fields.get(SUBMODULES) == SUBMODULES_ON
        subdirs = tuple(fields.get(SUBDIRS, "").split())
        mirrors = tuple(fields.get(MIRROR, "").split())
        return GitSource(
            source, pattern, submodules, fields.get(COMMIT), subdirs, fields.get(FOLLOW), mirrors
        )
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
    refuse_fields_of_other_kinds(repo, relative, kind, fields)
    try:
        ccache_places(fields.get(CCACHE, ""))
    except RecipeError as error:
        raise RecipeError(f"{relative}: {error}") from error
    recipe = Recipe(folder, repo, fields, upstream(repo, relative, fields))
    for patch in recipe.patches:
        if not patch.is_file():
            raise RecipeError(f"{relative}: no {patch.relative_to(repo)}")
    refuse_series_of_other_kinds(relative, recipe)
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


def with_builders(recipes: list[Recipe], folders: list[Path]) -> list[Recipe]:
    """The recipes in folders, each one a release ships, and every one of ours they build with."""
    by_folder = {r.relative: r for r in recipes}
    made = makers([r for r in recipes if not r.held])
    chosen: set[str] = set()
    for folder in folders:
        r = by_folder.get(str(folder))
        if r is None:
            raise RecipeError(f"{folder}: no recipe")
        if r.held:
            raise RecipeError(f"{folder}: held: {r.held}")
        if r.kind == MODULE:
            raise RecipeError(f"{folder}: ships with its kernels: name them")
        chosen.add(r.relative)
    waiting = list(chosen)
    while waiting:
        needs = {made[n] for n in by_folder[waiting.pop()].build_depends if n in made} - chosen
        chosen |= needs
        waiting += needs
    return [r for r in recipes if r.relative in chosen]


def every(repo: Path) -> list[Recipe]:
    """Every recipe, in build order."""
    paths = sorted(repo.glob(f"packages/*/*/{RECIPE}"))
    recipes = [load(repo, path.parent) for path in paths]
    gone = retired.load(repo)
    refuse_retired_recipes(recipes, gone)
    return build_order([*recipes, *(stub(repo, m) for m in gone.modules)])


def stub(repo: Path, module: retired.Module) -> Recipe:
    """A retired module, building an empty package against the kernels it names."""
    kernels = {KERNELS: module.kernels} if module.kernels else {}
    fields = {"Kind": MODULE, **kernels}
    return Recipe(repo / MODULES / module.name, repo, fields, StubSource(module.why))


def refuse_retired_recipes(recipes: list[Recipe], gone: retired.Retired) -> None:
    """A retired package builds no more; a kernel retires into one still built."""
    built = {(r.kind, r.name) for r in recipes}
    entries = [(KERNEL, k.name) for k in gone.kernels] + [(MODULE, m.name) for m in gone.modules]
    if kept := [name for kind, name in entries if (kind, name) in built]:
        raise RecipeError(f"{retired.FILE}: {', '.join(kept)} retired, still a recipe")
    if lost := [k.name for k in gone.kernels if (KERNEL, k.by) not in built]:
        raise RecipeError(f"{retired.FILE}: {', '.join(lost)} retired into no kernel recipe")
