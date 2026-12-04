"""A package folder: its recipe, its debian/control, and the source it builds."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from tvb_build import deb822
from tvb_build.deb822 import Paragraph

RECIPE = "recipe"
# the repo is mounted into the build container owned by another user
GIT = ["git", "-c", "safe.directory=*"]
MODES = {"path"}
KINDS = {"own"}
# where a source states its version; the first found wins
VERSIONS = [
    ("Makefile", re.compile(r"^VERSION\s*[:?]?=\s*(\S+)\s*$", re.MULTILINE)),
    ("CMakeLists.txt", re.compile(r"^project\(\S+\s+VERSION\s+([0-9.]+)", re.MULTILINE)),
]


class RecipeError(Exception):
    pass


def tracked_files(tree: Path) -> list[Path]:
    """The tree's files git tracks or would track, relative to it: never a build's output."""
    listing = subprocess.run(
        [*GIT, "-C", str(tree), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    names = sorted({name for name in listing.split("\0") if name})
    return [Path(name) for name in names if (tree / name).is_file()]


@dataclass(frozen=True)
class Recipe:
    folder: Path
    repo: Path
    source: Paragraph
    control: list[Paragraph]

    @property
    def name(self) -> str:
        return self.folder.name

    @property
    def relative(self) -> str:
        return str(self.folder.relative_to(self.repo))

    @property
    def held(self) -> str:
        return self.source.get("Held", "")

    @property
    def source_package(self) -> str:
        return self.control[0]["Source"]

    @property
    def binaries(self) -> list[Paragraph]:
        return self.control[1:]

    @property
    def source_tree(self) -> Path:
        return self.repo / self.source["Source"]

    @property
    def compiled(self) -> bool:
        return any(b.get("Architecture") != "all" for b in self.binaries)

    def upstream_version(self) -> str:
        for name, pattern in VERSIONS:
            file = self.source_tree / name
            found = pattern.search(file.read_text()) if file.is_file() else None
            if found:
                return found.group(1)
        names = " or ".join(name for name, _ in VERSIONS)
        raise RecipeError(f"{self.relative}: no version in {self.source['Source']}'s {names}")


def load(repo: Path, folder: Path) -> Recipe:
    """The recipe in folder, relative to repo or absolute."""
    folder = repo / folder
    sources = deb822.parse((folder / RECIPE).read_text())
    if len(sources) != 1:
        raise RecipeError(f"{folder.relative_to(repo)}: not one source paragraph")
    recipe = Recipe(folder, repo, sources[0], deb822.parse((folder / "debian/control").read_text()))
    for field, supported in [("Mode", MODES), ("Kind", KINDS)]:
        if recipe.source.get(field) not in supported:
            raise RecipeError(
                f"{recipe.relative}: {field} {recipe.source.get(field)!r} unsupported"
            )
    if (folder / "series").exists():
        raise RecipeError(f"{recipe.relative}: a series, and patches are unsupported")
    return recipe


def every(repo: Path) -> list[Recipe]:
    return [load(repo, path.parent) for path in sorted(repo.glob(f"packages/*/*/{RECIPE}"))]
