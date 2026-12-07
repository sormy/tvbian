"""A staged tree's Build-Depends installed: ours from the built debs first, then Debian's."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from tvb_build.config import Config

SOURCE_LIST = Path("/etc/apt/sources.list.d/tvb-build.list")
PREFERENCES = Path("/etc/apt/preferences.d/tvb-build")
# a local file repository has no origin: this pins ours above Debian's, whatever the versions
PIN = 'Package: *\nPin: origin ""\nPin-Priority: 1001\n'


def index_debs(config: Config) -> Path:
    """The built debs as a flat apt repository in the stage."""
    repo = config.stage / ".apt"
    repo.mkdir(parents=True, exist_ok=True)
    debs = repo / "debs"
    debs.unlink(missing_ok=True)
    debs.symlink_to(config.debs)
    packages = subprocess.run(
        ["dpkg-scanpackages", "--multiversion", "debs"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    (repo / "Packages").write_text(packages)
    return repo


def install(tree: Path, config: Config, profiles: list[str]) -> None:
    """Every time: one already installed may be Debian's where a recipe makes ours."""
    repo = index_debs(config)
    SOURCE_LIST.write_text(f"deb [trusted=yes] file:{repo} ./\n")
    PREFERENCES.write_text(PIN)
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    subprocess.run(["apt-get", "-qq", "update"], check=True, env=env)
    chosen = [f"--build-profiles={','.join(profiles)}"] if profiles else []
    command = ["apt-get", "-qq", "--yes", *chosen, "build-dep", str(tree)]
    subprocess.run(command, check=True, env=env)
