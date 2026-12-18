"""Mainline's keymaps that already hold a remote: reuse before adding one."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from remote_mapper.keys import Remote

ENTRY = re.compile(r"\{\s*(0x[0-9a-fA-F]+)\s*,\s*(KEY_\w+|BTN_\w+)\s*\}")
NEC = re.compile(r"\.rc_proto\s*=\s*RC_PROTO_NEC")
COVERED = 0.5
AGREEING = 0.25


@dataclass(frozen=True)
class Match:
    name: str
    shared: int
    agreeing: int


def keymaps(folder: Path) -> dict[str, dict[int, str]]:
    """The NEC keymaps: only they hold the address in their scancodes."""
    texts = {path.stem: path.read_text() for path in sorted(folder.glob("rc-*.c"))}
    return {
        name: {int(code, 0): key for code, key in ENTRY.findall(text)}
        for name, text in texts.items()
        if NEC.search(text)
    }


def matches(remote: Remote, maps: dict[str, dict[int, str]]) -> list[Match]:
    """Keymaps holding half the remote's scancodes, a quarter of those its keys: the same remote.

    A remote sharing only the address agrees on no key.
    """
    ours = {remote.scancode(key.command): key.canonical for key in remote.keys}
    found: list[Match] = []
    for name, theirs in maps.items():
        shared = ours.keys() & theirs.keys()
        agreeing = sum(ours[code] == theirs[code] for code in shared)
        if ours and len(shared) >= COVERED * len(ours) and agreeing >= AGREEING * len(shared):
            found.append(Match(name, len(shared), agreeing))
    return sorted(found, key=lambda match: -match.shared)
