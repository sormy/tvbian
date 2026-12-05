"""A recipe's debs, by dpkg-buildpackage."""

from __future__ import annotations

import email.utils
import os
import re
import shutil
import subprocess
from pathlib import Path

from tvb_build import build_depends
from tvb_build.config import Config
from tvb_build.plan import INPUTS_FIELD
from tvb_build.recipe import CCACHE_OFF, Recipe, RecipeError
from tvb_build.source import git

# the only source format whose debian/patches/series dpkg-source applies
QUILT = "3.0 (quilt)"
BUILD_DEPENDS_LINE = re.compile(r"^Build-Depends:", re.MULTILINE)
# the template too, where a package regenerates its control from one at build time
CONTROLS = ["debian/control", "debian/control.in"]
# a tree staged fresh each build: its files are new, their contents are not; and files built with
# precompiled headers, which the cache otherwise refuses
CCACHE_SLOPPINESS = "include_file_mtime,include_file_ctime,time_macros,pch_defines"


def stamp_control(text: str, key: str) -> str:
    """Each binary package carries the input hash the next plan matches."""
    field = f"XB-{INPUTS_FIELD}: {key}"
    return "\n".join(
        line + ("\n" + field if line.startswith("Package:") else "") for line in text.splitlines()
    )


def add_build_depends(text: str, added: str) -> str:
    """The source paragraph's Build-Depends, added to."""
    listed, found = BUILD_DEPENDS_LINE.subn(f"Build-Depends: {added},", text, count=1)
    if not found:
        raise RecipeError(f"no Build-Depends to add {added} to")
    return listed


def changed_at(recipe: Recipe) -> int:
    """The last commit to its inputs: the changelog's date, and so SOURCE_DATE_EPOCH."""
    inputs = [str(path) for path in [recipe.folder, *recipe.upstream.history(), *recipe.patches]]
    stamp = git("-C", str(recipe.repo), "log", "-1", "--format=%ct", "--", *inputs).strip()
    return int(stamp or 0)


def changelog(recipe: Recipe, version: str, config: Config) -> str:
    date = email.utils.formatdate(changed_at(recipe))
    return (
        f"{recipe.source_package} ({version}) {config.suite}; urgency=medium\n\n"
        f"  * Built by tvb-build.\n\n -- {config.maintainer}  {date}\n"
    )


def add_patches(tree: Path, patches: list[Path]) -> None:
    """After any the source carries: dpkg-source applies them before the build."""
    folder = tree / "debian/patches"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "series").open("a") as series:
        for patch in patches:
            shutil.copy2(patch, folder / patch.name)
            series.write(patch.name + "\n")


def check_applied(tree: Path, recipe: Recipe) -> None:
    """dpkg-source takes a series whose first patch fails without fuzz for one already applied, and
    builds without it."""
    applied = tree / ".pc/applied-patches"
    names = applied.read_text().split() if applied.is_file() else []
    missing = [p.name for p in recipe.patches if p.name not in names]
    if missing:
        raise RecipeError(f"{recipe.relative}: not applied without fuzz, from {missing[0]}")


def stage(recipe: Recipe, version: str, key: str, config: Config) -> Path:
    """The source, its debian/ (ours, or Debian's) and the patches, stamped."""
    tree = config.stage / recipe.name / "src"
    shutil.rmtree(tree.parent, ignore_errors=True)
    recipe.upstream.unpack(tree)
    own = recipe.folder / "debian"
    if own.is_dir():
        # in place of any upstream ships
        shutil.rmtree(tree / "debian", ignore_errors=True)
        shutil.copytree(own, tree / "debian")
    if recipe.patches:
        source_format = tree / "debian/source/format"
        found = source_format.read_text().strip() if source_format.is_file() else "1.0"
        if found != QUILT:
            raise RecipeError(f"{recipe.relative}: patches need source format {QUILT}, not {found}")
        add_patches(tree, recipe.patches)
    log = tree / "debian/changelog"
    earlier = "\n" + log.read_text() if log.is_file() else ""
    log.write_text(changelog(recipe, version, config) + earlier)
    if recipe.patches:
        # applied before the stamps, so a patch to debian/control matches it as Debian wrote it
        subprocess.run(["dpkg-source", "--before-build", str(tree)], check=True)
        check_applied(tree, recipe)
    for control in (tree / name for name in CONTROLS):
        if control.is_file():
            text = stamp_control(control.read_text(), key) + "\n"
            added = recipe.added_build_depends
            control.write_text(text if added is None else add_build_depends(text, added))
    return tree


def environment(recipe: Recipe, config: Config) -> dict[str, str]:
    """dpkg-buildpackage's, through ccache unless cache or the recipe's is off. A recipe's own cache
    is in ccache_dir, never the one CCACHE_DIR names, which a CI keeps."""
    symbols = "" if config.debug else "noautodbgsym "
    env = dict(os.environ, DEB_BUILD_OPTIONS=f"{symbols}parallel={config.cpus}")
    own = recipe.ccache(config.ci)
    if not config.cache or own == CCACHE_OFF:
        return env
    if own is None:
        # set by whoever mounts a cache that outlives the build
        ccache_dir, size = env.get("CCACHE_DIR", str(config.ccache_dir)), config.ccache_size
    else:
        ccache_dir, size = str(config.ccache_dir / "own" / recipe.name), own
    env.update(
        CCACHE_DIR=ccache_dir,
        CCACHE_MAXSIZE=size,
        CCACHE_BASEDIR=str(config.stage),
        CCACHE_SLOPPINESS=CCACHE_SLOPPINESS,
        PATH=f"/usr/lib/ccache:{env['PATH']}",
        CC="gcc",
        CXX="g++",
    )
    return env


def file_architecture(listed: str, architecture: str) -> str | None:
    """A binary's architecture in its file name, or None where this architecture builds none."""
    if listed == "all":
        return "all"
    builds = {"any", "linux-any", architecture, f"linux-{architecture}", f"any-{architecture}"}
    return architecture if builds & set(listed.split()) else None


def deb_names(recipe: Recipe, version: str, architecture: str) -> list[str]:
    """dpkg's file names, which leave the epoch out."""
    unnumbered = version.partition(":")[2] or version
    return [
        f"{b['Package']}_{unnumbered}_{built}.deb"
        for b in recipe.binaries
        if (built := file_architecture(b.get("Architecture", "any"), architecture))
    ]


def build(recipe: Recipe, version: str, key: str, config: Config) -> None:
    tree = stage(recipe, version, key, config)
    build_depends.install(tree, config)
    subprocess.run(
        ["dpkg-buildpackage", "-b", "-uc", "-us"],
        cwd=tree,
        env=environment(recipe, config),
        check=True,
    )
    config.debs.mkdir(parents=True, exist_ok=True)
    for deb in sorted(tree.parent.glob("*.deb")):
        shutil.copy2(deb, config.debs / deb.name)
