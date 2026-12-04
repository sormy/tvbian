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
from tvb_build.recipe import Recipe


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
        compiler=output("gcc", "-dumpfullversion"),
    )


def plan_all(repo: Path, current: Config) -> None:
    published = plan.parse_index(current.index.read_text())
    build_settings = settings(current)
    current.debs.mkdir(parents=True, exist_ok=True)
    for r in recipe.every(repo):
        if r.held:
            print(f"package {r.relative} held: {r.held}")
            continue
        decision = plan.decide(r, plan.inputs_key(r, build_settings), published)
        print(f"package {r.relative} {decision.version} {decision.state}")
        if decision.state == "published":
            plan.fetch(r, decision.version, published, current.apt_url, current.debs)


def build_all(recipes: list[Recipe], version: str | None, current: Config) -> None:
    build_settings = settings(current)
    for r in recipes:
        key = plan.inputs_key(r, build_settings)
        build.build(r, version or f"{r.upstream.version()}-{current.revision}", key, current)


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="tvb-build", epilog=f"settings: {config.FILE}")
    commands = top.add_subparsers(dest="command", required=True)
    commands.add_parser("plan", help="a release plan line a recipe; published debs fetched")
    building = commands.add_parser("build", help="a recipe's debs, or every one's")
    building.add_argument("folder", nargs="?", type=Path)
    building.add_argument("version", nargs="?", help="<upstream>-<revision> if none")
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
        else:
            chosen = [recipe.load(repo, args.folder)] if args.folder else recipe.every(repo)
            build_all(chosen, args.version, current)
    except (config.ConfigError, recipe.RecipeError, source.SourceError) as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
