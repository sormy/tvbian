"""A recipe's input hash, and whether the published repo already has its debs."""

from __future__ import annotations

import hashlib
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from tvb_build import deb822
from tvb_build.recipe import (
    CCACHE,
    HELD,
    IGNORE_INPUTS,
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
# or whose effect the key holds already: the files it builds from, the keys of what it links
UNHASHED = {HELD, CCACHE, IGNORE_INPUTS, STATIC}


@dataclass(frozen=True)
class Settings:
    """What changes a build's bytes besides its files."""

    suite: str
    architecture: str
    debug: bool
    maintainer: str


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
    built = {k: " ".join(v.split()) for k, v in recipe.fields.items() if k not in UNHASHED}
    lines = [" ".join(f"{k}={v}" for k, v in sorted(built.items()))]
    lines += [f"linked/{folder} {key}" for folder, key in sorted(linked.items())]
    lines += [
        f"package/{f} {digest(recipe.folder / f)}"
        for f in tracked_files(recipe.folder)
        if f != Path(RECIPE)
    ]
    lines += recipe.upstream.inputs()
    lines += [f"patch/{p.relative_to(recipe.repo)} {digest(p)}" for p in recipe.patches]
    lines.append(f"build-format={BUILD_FORMAT}")
    lines += [f"suite={settings.suite}", f"architecture={settings.architecture}"]
    lines += [f"debug={settings.debug}", f"maintainer={settings.maintainer}"]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:KEY_LENGTH]


def keys(recipes: list[Recipe], settings: Settings) -> dict[str, str]:
    """Each recipe's key by folder. One of ours it links in statically rebuilds it when it changes;
    one it links dynamically does not, its soname and its Depends version carrying the change."""
    made = makers(recipes)
    found: dict[str, str] = {}
    for r in build_order(recipes):
        unknown = r.static - (r.build_depends & made.keys())
        if unknown:
            raise RecipeError(
                f"{r.relative}: Static-Build-Depends names no build dependency of ours: {unknown}"
            )
        found[r.relative] = inputs_key(r, settings, {made[n]: found[made[n]] for n in r.static})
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
    """Published at the version whose inputs match, else new at its upstream's next revision."""
    first = recipe.binaries[0]["Package"]
    mine = [p for p in published if p.package == first]
    matching = [p for p in mine if p.inputs == key]
    if matching:
        return Decision(matching[-1].version, "published")
    revision = re.compile(re.escape(recipe.version("")) + r"(\d+)")
    revisions = [int(m.group(1)) for p in mine if (m := revision.fullmatch(p.version))]
    return Decision(recipe.version(str(max(revisions, default=0) + 1)), "new")


def fetch(recipe: Recipe, version: str, published: list[Published], apt: str, debs: Path) -> None:
    for p in published:
        if p.source == recipe.source_package and p.version == version:
            name = p.filename.removeprefix("./")
            urllib.request.urlretrieve(f"{apt}/{name}", debs / Path(name).name)
