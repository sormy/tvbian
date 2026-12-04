"""A package folder: its recipe, its patches, its control, and where its source comes from."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from tvb_build import deb822
from tvb_build.deb822 import Paragraph
from tvb_build.source import DebianSource, GitSource, PathSource, Source

RECIPE = "recipe"
SERIES = "series"
OWN_CONTROL = "debian/control"
# what joins the upstream version and our revision: ours from upstream, or a shadow of Debian's,
# below Debian's own build of that version, which replaces it once we stop publishing
SEPARATORS = {"own": "-", "patched": "~tvb"}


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

    @cached_property
    def control(self) -> list[Paragraph]:
        if isinstance(self.upstream, DebianSource):
            return self.upstream.control()
        return deb822.parse((self.folder / OWN_CONTROL).read_text())

    @property
    def source_package(self) -> str:
        return self.control[0]["Source"]

    @property
    def binaries(self) -> list[Paragraph]:
        return self.control[1:]

    @property
    def compiled(self) -> bool:
        return any(b.get("Architecture") != "all" for b in self.binaries)

    @property
    def patches(self) -> list[Path]:
        """The series' patches, each a path under the repo's patches/."""
        series = self.folder / SERIES
        names = series.read_text().split() if series.is_file() else []
        return [self.repo / "patches" / name for name in names]

    def version(self, revision: str) -> str:
        return f"{self.upstream.version()}{SEPARATORS[self.fields['Kind']]}{revision}"


def upstream(repo: Path, relative: Path, fields: Paragraph) -> Source:
    mode, source = fields.get("Mode"), fields.get("Source", "")
    pattern = fields.get("Matching-Pattern")
    if mode in {"path", "debian"} and pattern is not None:
        raise RecipeError(f"{relative}: Matching-Pattern given to a {mode} source")
    if mode == "path":
        return PathSource(repo / source, source)
    if mode == "debian":
        return DebianSource(source)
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
    kind = fields.get("Kind")
    if kind not in SEPARATORS:
        raise RecipeError(f"{relative}: Kind {kind!r} unsupported")
    if (kind == "patched") != (fields.get("Mode") == "debian"):
        raise RecipeError(f"{relative}: Kind patched, and only it, takes Mode debian")
    if (kind == "own") != (folder / OWN_CONTROL).is_file():
        raise RecipeError(f"{relative}: Kind own brings its debian/, patched takes Debian's")
    recipe = Recipe(folder, repo, fields, upstream(repo, relative, fields))
    for patch in recipe.patches:
        if not patch.is_file():
            raise RecipeError(f"{relative}: no {patch.relative_to(repo)}")
    return recipe


def every(repo: Path) -> list[Recipe]:
    return [load(repo, path.parent) for path in sorted(repo.glob(f"packages/*/*/{RECIPE}"))]
