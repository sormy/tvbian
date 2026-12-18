"""The vendors' remote tables: a factory tree's IR nodes and Android's keylayouts.

Every table is one remote: its NEC usercode as the vendors write it, the second address byte
high, and each command as the remote sends it, with the key the vendor gave it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from remote_mapper.codes import names

NODE = r"^\s*{name}\s*\{{(.*?)^\s*\}};"
ROCKCHIP_NODE = re.compile(NODE.format(name=r"(ir_key\d+)"), re.MULTILINE | re.DOTALL)
AMLOGIC_NODE = re.compile(NODE.format(name=r"(map_\d+)(?::\s*map_\d+)?"), re.MULTILINE | re.DOTALL)
USERCODE = re.compile(r"(?:rockchip,usercode|customcode)\s*=\s*<\s*(0x[0-9a-fA-F]+|\d+)\s*>")
ROCKCHIP_PAIR = re.compile(r"<\s*(0x[0-9a-fA-F]+|\d+)\s+(KEY_\w+|BTN_\w+|0x[0-9a-fA-F]+|\d+)\s*>")
AMLOGIC_KEYMAP = re.compile(r"\bkeymap\s*=\s*<([^>]*)>")
LAYOUT_LINE = re.compile(r"^\s*key\s+(0x[0-9a-fA-F]+|\d+)\s+(\w+)", re.MULTILINE)
CUSTOMER_LAYOUT = re.compile(r"customer_ir_([0-9a-fA-F]{4})\.kl")
REMOTECTL = "rockchip,remotectl-pwm"
PWM_NODE = re.compile(r"\bpwm@([0-9a-f]+)\s*\{")
COMMAND = 0xFF
KEYCODE = 0xFFFF


class TableError(Exception):
    pass


class Vendor(StrEnum):
    ROCKCHIP = "rockchip"
    AMLOGIC = "amlogic"
    ALLWINNER = "allwinner"


@dataclass(frozen=True)
class Table:
    """A vendor's keys for one remote: Linux's names, Android's on Allwinner."""

    source: str
    usercode: int
    keys: tuple[tuple[int, str], ...]
    vendor: Vendor

    @property
    def android(self) -> bool:
        return self.vendor is Vendor.ALLWINNER


def number(text: str) -> int:
    """Hex with its prefix, else decimal: key layouts write `09`."""
    return int(text, 16) if text.lower().startswith("0x") else int(text)


def linux_name(text: str) -> str:
    return text if text[0].isalpha() else names().get(number(text), text)


def rockchip_tables(tree: str) -> list[Table]:
    """`ir_keyN`: each command stored inverted, as the vendor driver reads the pulse train."""
    tables: list[Table] = []
    for name, body in ROCKCHIP_NODE.findall(tree):
        usercode = USERCODE.search(body)
        if usercode is None:
            raise TableError(f"{name}: no rockchip,usercode")
        keys = tuple(
            (~number(command) & COMMAND, linux_name(key))
            for command, key in ROCKCHIP_PAIR.findall(body)
        )
        tables.append(Table(name, number(usercode.group(1)), keys, Vendor.ROCKCHIP))
    return tables


def amlogic_tables(tree: str) -> list[Table]:
    """`map_N`: each keymap cell the command shifted over the Linux key number."""
    tables: list[Table] = []
    for name, body in AMLOGIC_NODE.findall(tree):
        usercode, keymap = USERCODE.search(body), AMLOGIC_KEYMAP.search(body)
        if usercode is None or keymap is None:
            raise TableError(f"{name}: no customcode or keymap")
        cells = [number(cell) for cell in keymap.group(1).split()]
        keys = tuple((cell >> 16 & COMMAND, linux_name(str(cell & KEYCODE))) for cell in cells)
        tables.append(Table(name, number(usercode.group(1)), keys, Vendor.AMLOGIC))
    return tables


def layout(path: Path) -> dict[int, str]:
    """A keylayout's `key <code> <ANDROID_NAME>` lines; usage lines are HID's, not ours."""
    return {number(code): name for code, name in LAYOUT_LINE.findall(path.read_text())}


def allwinner_tables(layouts: dict[str, Path]) -> list[Table]:
    """`customer_ir_<usercode>.kl`: Android's keys for one remote, by the command it sends.

    The tree's `ir_addr_codeN` lists only the remotes that wake the box.
    """
    tables: list[Table] = []
    for name, path in sorted(layouts.items()):
        if found := CUSTOMER_LAYOUT.fullmatch(name):
            keys = tuple(sorted(layout(path).items()))
            tables.append(Table(name, int(found.group(1), 16), keys, Vendor.ALLWINNER))
    return tables


def tables(tree: str, layouts: dict[str, Path]) -> list[Table]:
    return rockchip_tables(tree) + amlogic_tables(tree) + allwinner_tables(layouts)


def device_layout(tree: str) -> str | None:
    """Rockchip's IR layout, named after the address of the PWM block the remote's node is."""
    at = tree.find(REMOTECTL)
    nodes = PWM_NODE.findall(tree, 0, at) if at >= 0 else []
    return f"{nodes[-1]}_pwm.kl" if nodes else None


def layouts(folders: list[Path]) -> dict[str, Path]:
    """Every keylayout under the folders, by file name; a later folder's wins."""
    return {path.name: path for folder in folders for path in sorted(folder.rglob("*.kl"))}
