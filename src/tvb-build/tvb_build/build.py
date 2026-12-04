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
from tvb_build.recipe import GIT, Recipe, tracked_files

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
    inputs = [str(recipe.folder), str(recipe.source_tree)]
    stamp = subprocess.run(
        [*GIT, "-C", str(recipe.repo), "log", "-1", "--format=%ct", "--", *inputs],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    return int(stamp or 0)


def changelog(recipe: Recipe, version: str, config: Config) -> str:
    date = email.utils.formatdate(changed_at(recipe))
    return (
        f"{recipe.source_package} ({version}) {config.suite}; urgency=medium\n\n"
        f"  * Built by tvb-build.\n\n -- {config.maintainer}  {date}\n"
    )


def stage(recipe: Recipe, version: str, key: str, config: Config) -> Path:
    tree = config.stage / recipe.name / "src"
    shutil.rmtree(tree.parent, ignore_errors=True)
    for name in tracked_files(recipe.source_tree):
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(recipe.source_tree / name, tree / name)
    shutil.copytree(recipe.folder / "debian", tree / "debian")
    control = tree / "debian/control"
    control.write_text(stamp_control(control.read_text(), key) + "\n")
    (tree / "debian/changelog").write_text(changelog(recipe, version, config))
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


def deb_names(recipe: Recipe, version: str, architecture: str) -> list[str]:
    return [
        f"{b['Package']}_{version}_{'all' if b.get('Architecture') == 'all' else architecture}.deb"
        for b in recipe.binaries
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
