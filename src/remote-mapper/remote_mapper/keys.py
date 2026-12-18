"""Each vendor key's meaning and the canonical key for it, by NEC scancode.

A Linux key means what Android's layouts make of it: the device's own layout, else `Generic.kl`.
Android's name then gives the canonical key, one per printed label, as `docs/remote-keymap.md`
chooses them. A name with no canonical key waits on the printed label. Rockchip's Android names
its mouse key `PROFILE_SWITCH`: the H96 Max remote's command 0x2f, `MOUSE` on Allwinner.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum

from remote_mapper.codes import numbers
from remote_mapper.tables import COMMAND, Table

ADDRESS_BITS = 8
CANONICAL = {
    "POWER": "KEY_POWER",
    "DPAD_UP": "KEY_UP",
    "DPAD_DOWN": "KEY_DOWN",
    "DPAD_LEFT": "KEY_LEFT",
    "DPAD_RIGHT": "KEY_RIGHT",
    "DPAD_CENTER": "KEY_OK",
    "BACK": "KEY_BACK",
    "HOME": "KEY_HOMEPAGE",
    "MENU": "KEY_MENU",
    "MOUSE": "KEY_TOUCHPAD_TOGGLE",
    "PROFILE_SWITCH": "KEY_TOUCHPAD_TOGGLE",
    "SEARCH": "KEY_SEARCH",
    "VOICE_ASSIST": "KEY_SEARCH",
    "SETTINGS": "KEY_CONFIG",
    "DEL": "KEY_BACKSPACE",
    "VOLUME_UP": "KEY_VOLUMEUP",
    "VOLUME_DOWN": "KEY_VOLUMEDOWN",
    "VOLUME_MUTE": "KEY_MUTE",
    "MEDIA_PREVIOUS": "KEY_PREVIOUSSONG",
    "MEDIA_NEXT": "KEY_NEXTSONG",
    "MEDIA_PLAY_PAUSE": "KEY_PLAYPAUSE",
    "MEDIA_PLAY": "KEY_PLAY",
    "MEDIA_PAUSE": "KEY_PAUSE",
    "MEDIA_STOP": "KEY_STOP",
    "MEDIA_REWIND": "KEY_REWIND",
    "MEDIA_FAST_FORWARD": "KEY_FASTFORWARD",
    "CHANNEL_UP": "KEY_CHANNELUP",
    "CHANNEL_DOWN": "KEY_CHANNELDOWN",
    "CHANNELUP": "KEY_CHANNELUP",
    "CHANNELDOWN": "KEY_CHANNELDOWN",
    "CAPTIONS": "KEY_SUBTITLE",
    "PROG_RED": "KEY_RED",
    "PROG_GREEN": "KEY_GREEN",
    "PROG_YELLOW": "KEY_YELLOW",
    "PROG_BLUE": "KEY_BLUE",
    **{str(digit): f"KEY_{digit}" for digit in range(10)},
}
CANONICAL_KEYS = {*CANONICAL.values(), "KEY_TOUCHPAD_TOGGLE"}


class LabelError(Exception):
    pass


class Protocol(StrEnum):
    NEC = "RC_PROTO_NEC"
    NECX = "RC_PROTO_NECX"


@dataclass(frozen=True)
class Key:
    command: int
    vendor: str
    meaning: str
    canonical: str | None


@dataclass(frozen=True)
class Remote:
    """A table's keys; a command listed again is `shadowed`: its driver takes the first."""

    table: Table
    protocol: Protocol
    keys: tuple[Key, ...]
    shadowed: tuple[Key, ...] = ()

    def scancode(self, command: int) -> int:
        """Address then command; extended NEC keeps both address bytes."""
        low, high = self.table.usercode & COMMAND, self.table.usercode >> ADDRESS_BITS
        address = low if self.protocol is Protocol.NEC else low << ADDRESS_BITS | high
        return address << ADDRESS_BITS | command

    def mapped(self) -> list[Key]:
        return [key for key in self.keys if key.canonical]

    def waiting(self) -> list[Key]:
        return [key for key in self.keys if not key.canonical]


def protocol(usercode: int) -> Protocol:
    """Plain NEC sends the address byte, then its inverse."""
    low, high = usercode & COMMAND, usercode >> ADDRESS_BITS
    return Protocol.NEC if high == ~low & COMMAND else Protocol.NECX


def meaning(table: Table, vendor: str, layouts: list[dict[int, str]]) -> str:
    """Android's name for a key: the first layout mapping its number, else the Linux name."""
    if table.android:
        return vendor
    code = numbers().get(vendor)
    return next((found[code] for found in layouts if code in found), vendor)


def canonical(meaning: str) -> str | None:
    return meaning if meaning in CANONICAL_KEYS else CANONICAL.get(meaning)


def check_labels(remotes: list[Remote], labels: dict[tuple[int, int], str]) -> None:
    """Each label names a Linux key and a command some remote sends."""
    sent = {(each.table.usercode, key.command) for each in remotes for key in each.keys}
    for (usercode, command), key in labels.items():
        if key not in numbers():
            raise LabelError(f"{key} is no Linux key")
        if (usercode, command) not in sent:
            raise LabelError(f"no remote sends {usercode:#06x}:{command:#04x}")


def labelled(each: Remote, labels: dict[tuple[int, int], str]) -> Remote:
    """A key its printed label names, seen on the remote or pressed, over the vendor's."""
    keys = tuple(
        replace(key, canonical=labels.get((each.table.usercode, key.command), key.canonical))
        for key in each.keys
    )
    return replace(each, keys=keys)


def remote(table: Table, layouts: list[dict[int, str]]) -> Remote:
    first: dict[int, Key] = {}
    shadowed: list[Key] = []
    for command, vendor in table.keys:
        said = meaning(table, vendor, layouts)
        key = Key(command, vendor, said, canonical(said))
        if first.setdefault(command, key) is not key:
            shadowed.append(key)
    return Remote(table, protocol(table.usercode), tuple(first.values()), tuple(shadowed))
