"""Linux key codes by name and number, from the kernel's own UAPI header."""

from __future__ import annotations

import re
from functools import cache
from pathlib import Path

HEADER = Path(__file__).parent / "input-event-codes.h"
DEFINE = re.compile(
    r"^#define\s+((?:KEY|BTN)_\w+)\s+(0x[0-9a-fA-F]+|\d+|(?:KEY|BTN)_\w+)", re.MULTILINE
)


@cache
def numbers() -> dict[str, int]:
    """Each key's number by name; an alias resolves to its target's."""
    found: dict[str, int] = {}
    for name, value in DEFINE.findall(HEADER.read_text()):
        number = found.get(value) if value[0].isalpha() else int(value, 0)
        if number is not None:
            found[name] = number
    return found


@cache
def names() -> dict[int, str]:
    """Each number's first name in the header, the one the kernel prints."""
    found: dict[int, str] = {}
    for name, number in numbers().items():
        found.setdefault(number, name)
    return found
