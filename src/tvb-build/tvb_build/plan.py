"""A recipe's input hash, and whether the published repo already has its debs."""

from __future__ import annotations

import hashlib
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from tvb_build import deb822
from tvb_build.recipe import RECIPE, Recipe, tracked_files

INPUTS_FIELD = "X-Tvb-Inputs"
# the key length every deb in the published index carries, whatever built it
KEY_LENGTH = 16
TOOL = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    """What changes a build's bytes besides its files."""

    suite: str
    architecture: str
    debug: bool
    maintainer: str
    compiler: str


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


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs_key(recipe: Recipe, settings: Settings) -> str:
    """The recipe's fields, not its comments or order; every file's content."""
    lines = [" ".join(f"{k}={v}" for k, v in sorted(recipe.source.items()))]
    lines += [
        f"package/{f} {digest(recipe.folder / f)}"
        for f in tracked_files(recipe.folder)
        if f != Path(RECIPE)
    ]
    lines += [
        f"source/{f} {digest(recipe.source_tree / f)}" for f in tracked_files(recipe.source_tree)
    ]
    lines += [f"tool/{f.name} {digest(f)}" for f in sorted(TOOL.glob("*.py"))]
    lines += [f"suite={settings.suite}", f"architecture={settings.architecture}"]
    lines += [f"debug={settings.debug}", f"maintainer={settings.maintainer}"]
    if recipe.compiled:
        lines.append(f"compiler={settings.compiler}")
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:KEY_LENGTH]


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
    upstream = recipe.upstream_version()
    revision = re.compile(re.escape(upstream) + r"-(\d+)")
    revisions = [int(m.group(1)) for p in mine if (m := revision.fullmatch(p.version))]
    return Decision(f"{upstream}-{max(revisions, default=0) + 1}", "new")


def fetch(recipe: Recipe, version: str, published: list[Published], apt: str, debs: Path) -> None:
    for p in published:
        if p.source == recipe.source_package and p.version == version:
            name = p.filename.removeprefix("./")
            urllib.request.urlretrieve(f"{apt}/{name}", debs / Path(name).name)
