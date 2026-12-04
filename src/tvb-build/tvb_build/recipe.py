"""A package folder: its recipe, its debian/control, and where its source comes from."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from tvb_build import deb822
from tvb_build.deb822 import Paragraph
from tvb_build.source import GitSource, PathSource, Source

RECIPE = "recipe"
KINDS = {"own"}


class RecipeError(Exception):
    pass


@dataclass(frozen=True)
class Recipe:
    folder: Path
    repo: Path
    fields: Paragraph
    control: list[Paragraph]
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

    @property
    def source_package(self) -> str:
        return self.control[0]["Source"]

    @property
    def binaries(self) -> list[Paragraph]:
        return self.control[1:]

    @property
    def compiled(self) -> bool:
        return any(b.get("Architecture") != "all" for b in self.binaries)


def upstream(repo: Path, relative: Path, fields: Paragraph) -> Source:
    mode, source = fields.get("Mode"), fields.get("Source", "")
    pattern = fields.get("Matching-Pattern")
    if mode == "path":
        if pattern is not None:
            raise RecipeError(f"{relative}: Matching-Pattern given to a path source")
        return PathSource(repo / source, source)
    if mode == "git":
        if pattern is None or re.compile(pattern).groups != 1:
            raise RecipeError(f"{relative}: Matching-Pattern needs one group, the version")
        return GitSource(source, pattern)
    raise RecipeError(f"{relative}: Mode {mode!r} unsupported")


def load(repo: Path, folder: Path) -> Recipe:
    """The recipe in folder, relative to repo or absolute."""
    folder = repo / folder
    relative = folder.relative_to(repo)
    sources = deb822.parse((folder / RECIPE).read_text())
    if len(sources) != 1:
        raise RecipeError(f"{relative}: not one source paragraph")
    fields = sources[0]
    if fields.get("Kind") not in KINDS:
        raise RecipeError(f"{relative}: Kind {fields.get('Kind')!r} unsupported")
    if (folder / "series").exists():
        raise RecipeError(f"{relative}: a series, and patches are unsupported")
    control = deb822.parse((folder / "debian/control").read_text())
    return Recipe(folder, repo, fields, control, upstream(repo, relative, fields))


def every(repo: Path) -> list[Recipe]:
    return [load(repo, path.parent) for path in sorted(repo.glob(f"packages/*/*/{RECIPE}"))]
