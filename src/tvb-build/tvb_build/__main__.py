"""tvb-build's command line, run from the repo's root in its build container."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from tvb_build import build, config, plan, recipe, source
from tvb_build.config import Config
from tvb_build.plan import Settings


def output(*command: str) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


def architecture() -> str:
    return output("dpkg", "--print-architecture")


def settings(current: Config) -> Settings:
    return Settings(
        suite=current.suite,
        architecture=architecture(),
        debug=current.debug,
        maintainer=current.maintainer,
    )


def plan_all(repo: Path, current: Config) -> None:
    published = plan.parse_index(current.index.read_text())
    recipes = recipe.every(repo)
    keys = plan.keys(recipes, settings(current))
    current.debs.mkdir(parents=True, exist_ok=True)
    for r in recipes:
        if r.held:
            print(f"package {r.relative} held: {r.held}")
            continue
        decision = plan.decide(r, keys[r.relative], published)
        print(f"package {r.relative} {decision.version} {decision.state}")
        if decision.state == "published":
            plan.fetch(r, decision.version, published, current.apt_url, current.debs)


def build_all(repo: Path, folder: Path | None, version: str | None, current: Config) -> None:
    """The recipe in folder, or every one."""
    recipes = recipe.every(repo)
    keys = plan.keys(recipes, settings(current))
    ours = set(recipe.makers(recipes))
    chosen = [recipe.load(repo, folder)] if folder else recipes
    for r in chosen:
        build.check_static(r, ours, current.debs, architecture())
        build.build(r, version or r.version(current.revision), keys[r.relative], current)


def test_all(repo: Path, folders: list[Path], current: Config) -> None:
    """The recipes in folders, or every one of our own code a release ships; any other recipe's
    tests run in its package build."""
    recipes = recipe.every(repo)
    keys = plan.keys(recipes, settings(current))
    named = [recipe.load(repo, f) for f in folders]
    for r in named or [r for r in recipes if r.tested_apart and not r.held]:
        if not r.tested_apart:
            print(f"{r.relative}: not a path source, its tests ran in its build")
            continue
        build.test(r, r.version(current.revision), keys[r.relative], current)


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="tvb-build", epilog=f"settings: {config.FILE}")
    commands = top.add_subparsers(dest="command", required=True)
    commands.add_parser("plan", help="a release plan line a recipe; published debs fetched")
    building = commands.add_parser("build", help="a recipe's debs, or every one's")
    building.add_argument("folder", nargs="?", type=Path)
    building.add_argument("version", nargs="?", help="<upstream>-<revision> if none")
    testing = commands.add_parser("test", help="our own code built whole, its tests run")
    testing.add_argument("folders", nargs="*", type=Path)
    listing = commands.add_parser("debs", help="the debs build makes")
    listing.add_argument("folder", type=Path)
    listing.add_argument("version")
    return top


def main(argv: list[str]) -> int:
    args = parser().parse_args(argv)
    repo = Path.cwd()
    try:
        current = config.load(repo, os.environ)
        if args.command == "plan":
            plan_all(repo, current)
        elif args.command == "debs":
            r = recipe.load(repo, args.folder)
            for name in build.deb_names(r, args.version, architecture()):
                print(current.debs / name)
        elif args.command == "test":
            test_all(repo, args.folders, current)
        else:
            build_all(repo, args.folder, args.version, current)
    except (config.ConfigError, recipe.RecipeError, source.SourceError) as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
