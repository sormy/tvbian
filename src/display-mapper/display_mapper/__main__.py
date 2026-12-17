"""A front panel's tm16xx tree node, from its vendor driver.

display-mapper scan <binary>...      recipes that match, panel symbols, digit font tables
display-mapper map <binary>          the node, by the one recipe that matches
display-mapper map <binary> --recipe <name>
display-mapper map <binary> --compatible <name> --digits '<call of d0, d1, ...>'
    (--ram <symbol>[:<bytes>] | --writes <function>) [--icon <name>=<call>|<grid>,<segment>]...
    [--follow <regex>]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from elftools.common.exceptions import ELFError

from display_mapper.emulate import EmulationError, Image
from display_mapper.fonts import font_tables
from display_mapper.mapper import Driver, Mapper
from display_mapper.panel import Unsolved, render
from display_mapper.recipes import Recipe, RecipeError, recipes

PANEL_SYMBOL = re.compile(r"(?i)vfd|fd6[25]\d|tm16\d\d|aip16|led_?(show|time|disp)|front_?panel")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="display-mapper", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="what in a binary draws a panel")
    scan.add_argument("binaries", type=Path, nargs="+")
    draw = commands.add_parser("map", help="a driver's tm16xx tree node")
    draw.add_argument("binary", type=Path)
    draw.add_argument("--recipe", help="a recipe by name; else the one that matches")
    draw.add_argument("--compatible", action="append", help="the chip, as the binding names it")
    draw.add_argument("--digits", help="the call drawing digits d0, d1, ...")
    draw.add_argument("--ram", default="", help="display RAM symbol[:bytes]")
    draw.add_argument("--writes", default="", help="the function writing (command, byte)")
    draw.add_argument("--icon", action="append", default=[], help="name=call|grid,segment")
    draw.add_argument("--follow", default="", help="functions that run, not return 0 (regex)")
    return parser.parse_args()


def matching(image: Image) -> list[Recipe]:
    symbols = set(image.symbols)
    return [recipe for recipe in recipes() if recipe.matches(symbols)]


def scan(path: Path) -> None:
    print(f"{path}:")
    try:
        image = Image(path)
    except (ELFError, EmulationError) as error:
        print(f"  no symbols ({error}); a raw kernel Image gets them from vmlinux-to-elf")
    else:
        for recipe in matching(image):
            print(f"  recipe {recipe.name}: map {path} --recipe {recipe.name}")
        for name in sorted(n for n in image.symbols if PANEL_SYMBOL.search(n)):
            print(f"  symbol {name}")
    for table in font_tables(path.read_bytes()):
        bits = " ".join(map(str, table.segment_bits))
        print(f"  font at {table.offset:#x}, {table.layout}: a-g on bits {bits}")


def icon_parts(icon: str) -> tuple[str, str]:
    name, _, source = icon.partition("=")
    if not name or not source:
        raise Unsolved(f"--icon {icon}: give <name>=<call> or <name>=<grid>,<segment>")
    return name, source


def driver(image: Image, options: argparse.Namespace) -> Driver:
    if options.digits:
        if not options.compatible:
            raise Unsolved("--digits needs --compatible: the chip sets the display RAM's layout")
        icons = [icon_parts(icon) for icon in options.icon]
        return Driver(
            options.compatible, options.digits, options.ram, options.writes, options.follow, icons
        )
    found = [r for r in recipes() if r.name == options.recipe] if options.recipe else None
    found = found if found is not None else matching(image)
    if len(found) != 1:
        names = ", ".join(r.name for r in found) or "none"
        raise Unsolved(f"recipes matching: {names}; name one with --recipe, or give --digits")
    recipe = found[0]
    return Driver(
        options.compatible or recipe.compatible,
        recipe.digits,
        recipe.ram,
        recipe.writes,
        recipe.follow,
        recipe.icons,
    )


def main() -> None:
    options = arguments()
    if options.command == "scan":
        for path in options.binaries:
            scan(path)
        return
    image = Image(options.binary)
    chosen = driver(image, options)
    sys.stdout.write(render(chosen.compatible, Mapper(image, chosen).map()))


def run() -> None:
    try:
        main()
    except (Unsolved, EmulationError, RecipeError) as error:
        sys.exit(f"display-mapper: {error}")


if __name__ == "__main__":
    run()
