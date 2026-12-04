"""A recipe's debs, by dpkg-buildpackage."""

from __future__ import annotations

import email.utils
import os
import shutil
import subprocess
from pathlib import Path

from tvb_build import build_depends
from tvb_build.config import Config
from tvb_build.plan import INPUTS_FIELD
from tvb_build.recipe import Recipe, RecipeError
from tvb_build.source import git

# the only source format whose debian/patches/series dpkg-source applies
QUILT = "3.0 (quilt)"
# the template too, where a package regenerates its control from one at build time
CONTROLS = ["debian/control", "debian/control.in"]
# a tree staged fresh each build: its files are new, their contents are not
CCACHE_SLOPPINESS = "include_file_mtime,include_file_ctime,time_macros"


def stamp_control(text: str, key: str) -> str:
    """Each binary package carries the input hash the next plan matches."""
    field = f"XB-{INPUTS_FIELD}: {key}"
    return "\n".join(
        line + ("\n" + field if line.startswith("Package:") else "") for line in text.splitlines()
    )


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


def stage(recipe: Recipe, version: str, key: str, config: Config) -> Path:
    """The source, its debian/ (ours, or Debian's) and the patches, stamped."""
    tree = config.stage / recipe.name / "src"
    shutil.rmtree(tree.parent, ignore_errors=True)
    recipe.upstream.unpack(tree)
    own = recipe.folder / "debian"
    if own.is_dir():
        shutil.copytree(own, tree / "debian")
    if recipe.patches:
        source_format = tree / "debian/source/format"
        found = source_format.read_text().strip() if source_format.is_file() else "1.0"
        if found != QUILT:
            raise RecipeError(f"{recipe.relative}: patches need source format {QUILT}, not {found}")
        add_patches(tree, recipe.patches)
    for control in (tree / name for name in CONTROLS):
        if control.is_file():
            control.write_text(stamp_control(control.read_text(), key) + "\n")
    log = tree / "debian/changelog"
    earlier = "\n" + log.read_text() if log.is_file() else ""
    log.write_text(changelog(recipe, version, config) + earlier)
    return tree


def environment(config: Config) -> dict[str, str]:
    """dpkg-buildpackage's, through ccache unless cache is off."""
    env = dict(os.environ, DEB_BUILD_OPTIONS=f"noautodbgsym parallel={config.cpus}")
    if config.cache:
        env.update(
            # set by whoever mounts a cache that outlives the build
            CCACHE_DIR=env.get("CCACHE_DIR", str(config.ccache_dir)),
            CCACHE_MAXSIZE=config.ccache_size,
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
    return [
        f"{b['Package']}_{version}_{built}.deb"
        for b in recipe.binaries
        if (built := file_architecture(b.get("Architecture", "any"), architecture))
    ]


def build(recipe: Recipe, version: str, key: str, config: Config) -> None:
    tree = stage(recipe, version, key, config)
    build_depends.install(tree, config)
    subprocess.run(
        ["dpkg-buildpackage", "-b", "-uc", "-us"], cwd=tree, env=environment(config), check=True
    )
    config.debs.mkdir(parents=True, exist_ok=True)
    for deb in sorted(tree.parent.glob("*.deb")):
        shutil.copy2(deb, config.debs / deb.name)
