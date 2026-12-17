"""Recipes: how one vendor's panel driver draws, so its map comes out of the binary by name.

A recipe matches a binary holding all its symbols. It names the call drawing the digits, where
they land (a display RAM buffer, or a function writing each (command, byte) to the chip), and
how each icon lights: a call, or a pair its source names.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import TypeGuard

RECIPES = Path(__file__).parent / "recipes"


class RecipeError(Exception):
    pass


def is_list(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def is_table(value: object) -> TypeGuard[dict[str, object]]:
    """TOML's tables are keyed by text."""
    return isinstance(value, dict)


@dataclass(frozen=True)
class Recipe:
    name: str
    description: str
    symbols: tuple[str, ...]
    compatible: tuple[str, ...]
    digits: str
    ram: str
    writes: str
    follow: str
    icons: tuple[tuple[str, str], ...]

    def matches(self, symbols: set[str]) -> bool:
        return all(symbol in symbols for symbol in self.symbols)


def text(table: dict[str, object], key: str, where: str, default: str | None = None) -> str:
    value = table.get(key, default)
    if not isinstance(value, str):
        raise RecipeError(f"{where}: {key} is not text")
    return value


def texts(table: dict[str, object], key: str, where: str) -> tuple[str, ...]:
    value = table.get(key)
    if not is_list(value) or not value:
        raise RecipeError(f"{where}: {key} is not a list of text")
    items: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise RecipeError(f"{where}: {key} holds something not text")
        items.append(item)
    return tuple(items)


def parse(path: Path) -> Recipe:
    where = path.name
    table: dict[str, object] = tomllib.loads(path.read_text())
    icons = table.get("icons", {})
    if not is_table(icons):
        raise RecipeError(f"{where}: icons is not a table")
    recipe = Recipe(
        name=path.stem,
        description=text(table, "description", where),
        symbols=texts(table, "symbols", where),
        compatible=texts(table, "compatible", where),
        digits=text(table, "digits", where),
        ram=text(table, "ram", where, ""),
        writes=text(table, "writes", where, ""),
        follow=text(table, "follow", where, ""),
        icons=tuple((name, text(icons, name, where)) for name in icons),
    )
    if bool(recipe.ram) == bool(recipe.writes):
        raise RecipeError(f"{where}: give ram or writes, one of them")
    return recipe


def recipes(folder: Path = RECIPES) -> list[Recipe]:
    return [parse(path) for path in sorted(folder.glob("*.toml"))]
