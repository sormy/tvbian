"""A recipe's input hash, and whether the published repo already has its debs."""

from __future__ import annotations

import hashlib
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from tvb_build import deb822, linux
from tvb_build.recipe import (
    CCACHE,
    COMMIT,
    FOLLOW,
    HELD,
    IGNORE_INPUTS,
    INPUTS,
    KERNEL,
    KERNELS,
    MODULE,
    RECIPE,
    STATIC,
    Recipe,
    RecipeError,
    build_order,
    makers,
)
from tvb_build.source import digest, tracked_files

INPUTS_FIELD = "X-Tvb-Inputs"
# the key length every deb in the published index carries, whatever built it
KEY_LENGTH = 16
# how tvb-build turns a recipe into debs: bumped by hand when a change to it changes what a deb
# holds, never for one that leaves the debs alone, so only such a change rebuilds every package
BUILD_FORMAT = 1
# a recipe's fields no deb's content depends on, whether it is released and its compiler cache,
# or whose effect the key holds already: the files it builds from, the keys of what it links, a
# module's kernels, each holding its key
UNHASHED = {HELD, CCACHE, IGNORE_INPUTS, STATIC, INPUTS, KERNELS}
# a kernel's or module's fields that only find its commit, which its key holds
FINDING = {"Source", "Matching-Pattern", COMMIT, FOLLOW}


@dataclass(frozen=True)
class Settings:
    """What changes a build's bytes besides its files."""

    suite: str
    architecture: str
    debug: bool
    maintainer: str
    # gcc's and ld's versions, which a kernel's and its modules' bytes follow
    toolchain: str


@dataclass(frozen=True)
class Published:
    package: str
    version: str
    source: str
    filename: str
    inputs: str


@dataclass(frozen=True)
class Decision:
    version: str
    state: Literal["new", "published"]


def inputs_key(recipe: Recipe, settings: Settings, linked: dict[str, str]) -> str:
    """The recipe's fields that shape a deb, not their comments, order or layout; every input
    file's content; the keys of the recipes of ours it links in statically, by folder."""
    tree = recipe.kind in {KERNEL, MODULE}
    unhashed = UNHASHED | FINDING if tree else UNHASHED
    built = {k: " ".join(v.split()) for k, v in recipe.fields.items() if k not in unhashed}
    lines = [" ".join(f"{k}={v}" for k, v in sorted(built.items()))]
    lines += [f"linked/{folder} {key}" for folder, key in sorted(linked.items())]
    lines += tree_inputs(recipe, settings) if tree else package_inputs(recipe)
    lines.append(f"build-format={BUILD_FORMAT}")
    lines += [f"suite={settings.suite}", f"architecture={settings.architecture}"]
    lines += [f"debug={settings.debug}", f"maintainer={settings.maintainer}"]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:KEY_LENGTH]


def package_inputs(recipe: Recipe) -> list[str]:
    """Every file in its folder, the files its Inputs name, its source, every patch its series
    names."""
    lines = [
        f"package/{f} {digest(recipe.folder / f)}"
        for f in tracked_files(recipe.folder)
        if f != Path(RECIPE)
    ]
    lines += [f"input/{file.relative_to(recipe.repo)} {digest(file)}" for file in recipe.inputs]
    lines += recipe.upstream.inputs()
    lines += [f"patch/{p.relative_to(recipe.repo)} {digest(p)}" for p in recipe.patches]
    return lines


def tree_inputs(recipe: Recipe, settings: Settings) -> list[str]:
    """A kernel's or module's, as its build reads them: the files its Inputs name, the options its
    config sets, the kernels retired into it, its commit, the patches it applies in order, the
    toolchain. No comment, blank line or patch it does not apply moves them."""
    named = sorted({file for r in recipe.chain for file in r.inputs})
    lines = [f"input/{file.relative_to(recipe.repo)} {digest(file)}" for file in named]
    if recipe.kind == KERNEL:
        config = [linux.defconfig(recipe.chain), *linux.fragments(recipe.chain)]
        lines += sorted(linux.wanted_options(config).values())
        lines += [f"replaces/{name}" for name in recipe.replaced]
    lines += recipe.upstream.inputs()
    lines += [
        f"patch/{folder}:{p.relative_to(recipe.repo)} {digest(p)}"
        for folder, p in recipe.series(settings.debug)
    ]
    lines.append(f"toolchain={settings.toolchain}")
    return lines


def keys(recipes: list[Recipe], settings: Settings) -> dict[str, str]:
    """Each recipe's key by folder. One of ours it links in statically rebuilds it when it changes;
    one it links dynamically does not, its soname and its Depends version carrying the change. A
    kernel's holds the modules built against it; of the kernels it extends, only the config it
    takes and the files that config reads."""
    made = makers(recipes)
    found: dict[str, str] = {}
    for r in build_order(recipes):
        unknown = r.static - (r.build_depends & made.keys())
        if unknown:
            raise RecipeError(
                f"{r.relative}: Static-Build-Depends names no build dependency of ours: {unknown}"
            )
        linked = {made[n]: found[made[n]] for n in r.static}
        if r.kind == KERNEL:
            drivers = linux.modules(r, recipes)
            linked |= {m.relative: inputs_key(m, settings, {}) for m in drivers}
        found[r.relative] = inputs_key(r, settings, linked)
    return found


def parse_index(text: str) -> list[Published]:
    return [
        Published(
            package=p["Package"],
            version=p["Version"],
            source=p.get("Source", p["Package"]).split(" ")[0],
            filename=p.get("Filename", ""),
            inputs=p.get(INPUTS_FIELD, ""),
        )
        for p in deb822.parse(text)
    ]


def decide(recipe: Recipe, key: str, published: list[Published]) -> Decision:
    """Published at the version whose inputs match, else new at its upstream's next revision,
    counted over every package it makes: a kernel's count goes on from those it replaces, so their
    metapackages upgrade."""
    first = recipe.binaries[0]["Package"]
    names = {b["Package"] for b in recipe.binaries}
    mine = [p for p in published if p.package in names]
    matching = [p for p in mine if p.package == first and p.inputs == key]
    if matching:
        return Decision(matching[-1].version, "published")
    revision = re.compile(re.escape(recipe.version("")) + r"(\d+)")
    revisions = [int(m.group(1)) for p in mine if (m := revision.fullmatch(p.version))]
    return Decision(recipe.version(str(max(revisions, default=0) + 1)), "new")


def debs_of(
    recipe: Recipe, recipes: list[Recipe], decision: Decision, published: list[Published]
) -> list[Published]:
    """A recipe's published debs at the version decided: a kernel's build makes packages of other
    sources, named by its release; any other's carry its source."""
    if recipe.kind == KERNEL:
        drivers = linux.modules(recipe, recipes)
        made = set(linux.packages(recipe.chain, drivers, decision.version, debug=False))
        ours = [p for p in published if p.package in made]
    else:
        ours = [p for p in published if p.source == recipe.source_package]
    return [p for p in ours if p.version == decision.version]


def fetch(debs: list[Published], apt: str, into: Path) -> None:
    for p in debs:
        name = p.filename.removeprefix("./")
        urllib.request.urlretrieve(f"{apt}/{name}", into / Path(name).name)
