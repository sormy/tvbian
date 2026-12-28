"""tvb-build's command line, run from the repo's root in its build container."""

from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from tvb_build import build, config, kernel, linux, plan, recipe, retired, source
from tvb_build.config import Config
from tvb_build.plan import Settings


def output(*command: str) -> str:
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


def architecture() -> str:
    return output("dpkg", "--print-architecture")


def toolchain() -> str:
    linker = output("ld", "--version").splitlines()[0]
    return f"gcc {output('gcc', '-dumpfullversion')}, {linker}"


def settings(current: Config) -> Settings:
    return Settings(
        suite=current.suite,
        architecture=architecture(),
        debug=current.debug,
        maintainer=current.maintainer,
        toolchain=toolchain(),
    )


def plan_all(repo: Path, folders: list[Path], current: Config) -> None:
    """A line a recipe; given folders, theirs and those of the recipes of ours they build with."""
    published = plan.parse_index(current.index.read_text())
    recipes = recipe.every(repo)
    keys = plan.keys(recipes, settings(current))
    current.debs.mkdir(parents=True, exist_ok=True)
    for r in recipe.with_builders(recipes, folders) if folders else recipes:
        if r.kind == recipe.MODULE:
            continue
        if r.held:
            print(f"package {r.relative} held: {r.held}")
            continue
        decision = plan.decide(r, keys[r.relative], published)
        if r.kind == recipe.KERNEL:
            # the commit its build takes, so an upstream release since changes nothing
            assert isinstance(r.upstream, source.GitSource)
            commit = r.upstream.ref.commit
            print(f"kernel {r.relative} {decision.version} {decision.state} {commit}")
        else:
            print(f"package {r.relative} {decision.version} {decision.state}")
        if decision.state == "published":
            debs = plan.debs_of(r, recipes, decision, published)
            plan.fetch(debs, current.apt_url, current.debs)
    for entry in retired.load(repo).expired(datetime.date.today()):
        print(f"{retired.FILE}: {entry}, kept six months: its entry may go", file=sys.stderr)


def pinned(r: recipe.Recipe, commit: str | None) -> recipe.Recipe:
    """At the commit its plan resolved, if given."""
    if commit is None or not isinstance(r.upstream, source.GitSource):
        return r
    return replace(r, upstream=replace(r.upstream, commit=commit))


def build_all(
    repo: Path, folder: Path | None, planned: tuple[str | None, str | None], current: Config
) -> None:
    """The recipe in folder, or every one; a module's builds with its kernels."""
    version, commit = planned
    chosen_folder = (repo / folder).relative_to(repo) if folder else None
    recipes = [
        pinned(r, commit) if Path(r.relative) == chosen_folder else r for r in recipe.every(repo)
    ]
    keys = plan.keys(recipes, settings(current))
    ours = recipe.released(recipes)
    chosen = [r for r in recipes if chosen_folder in {None, Path(r.relative)}]
    if not chosen:
        raise recipe.RecipeError(f"{folder}: no recipe")
    for r in chosen:
        built = version or r.version(current.revision)
        if r.kind == recipe.KERNEL:
            drivers = linux.modules(r, recipes)
            kernel.KernelBuild(r, drivers, built, keys[r.relative], current).run()
        elif r.kind == recipe.MODULE:
            if folder:
                kernels = r.fields.get(recipe.KERNELS, linux.EVERY_KERNEL)
                raise recipe.RecipeError(f"{r.relative}: builds with the kernels {kernels}")
        else:
            build.check_ours(r, ours, current.debs, architecture(), build.profiles(r))
            build.build(r, built, keys[r.relative], current)


def test_all(repo: Path, folders: list[Path], current: Config) -> None:
    """The recipes in folders, or every one of our own code a release ships; any other recipe's
    tests run in its package build."""
    recipes = recipe.every(repo)
    keys = plan.keys(recipes, settings(current))
    ours = recipe.released(recipes)
    named = [recipe.load(repo, f) for f in folders]
    for r in named or [r for r in recipes if r.tested_apart and not r.held]:
        if not r.tested_apart:
            print(f"{r.relative}: not a path source, its tests ran in its build")
            continue
        build.check_ours(r, ours, current.debs, architecture(), [])
        build.test(r, r.version(current.revision), keys[r.relative], current)


def deb_names(repo: Path, folder: Path, version: str, current: Config) -> list[str]:
    r = recipe.load(repo, folder)
    if r.kind != recipe.KERNEL:
        return build.deb_names(r, version, architecture())
    drivers = linux.modules(r, recipe.every(repo))
    made = linux.packages(r.chain, drivers, version, current.debug)
    return [f"{name}_{version}_{kernel.ARCHITECTURE}.deb" for name in made]


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="tvb-build", epilog=f"settings: {config.FILE}")
    commands = top.add_subparsers(dest="command", required=True)
    planning = commands.add_parser(
        "plan", help="a release plan line a recipe; published debs fetched"
    )
    planning.add_argument("folders", nargs="*", type=Path, help="these alone, for a patch release")
    building = commands.add_parser("build", help="a recipe's debs, or every one's")
    building.add_argument("folder", nargs="?", type=Path)
    building.add_argument("version", nargs="?", help="<upstream>-<revision> if none")
    building.add_argument("commit", nargs="?", help="a git source's, as its plan resolved")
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
            plan_all(repo, args.folders, current)
        elif args.command == "debs":
            for name in deb_names(repo, args.folder, args.version, current):
                print(current.debs / name)
        elif args.command == "test":
            test_all(repo, args.folders, current)
        else:
            build_all(repo, args.folder, (args.version, args.commit), current)
    except (
        config.ConfigError,
        recipe.RecipeError,
        retired.RetiredError,
        source.SourceError,
    ) as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
