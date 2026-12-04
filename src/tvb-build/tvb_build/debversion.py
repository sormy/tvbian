"""Debian's version order, as dpkg --compare-versions has it."""

from __future__ import annotations

import re
from functools import cmp_to_key

NON_DIGITS = re.compile(r"\D*")
DIGITS = re.compile(r"\d*")
END = 0


def split(version: str) -> tuple[int, str, str]:
    """Epoch to the first colon, revision from the last hyphen, upstream version between."""
    epoch, colon, rest = version.partition(":")
    if not colon:
        epoch, rest = "", version
    upstream, dash, revision = rest.rpartition("-")
    if not dash:
        upstream, revision = rest, "0"
    return int(epoch or 0), upstream, revision


def weight(character: str) -> int:
    """A tilde before the end, the end before letters, letters before the rest."""
    if character == "~":
        return END - 1
    return ord(character) if character.isalpha() else ord(character) + 256


def sign(difference: int) -> int:
    return (difference > 0) - (difference < 0)


def compare_text(a: str, b: str) -> int:
    for i in range(max(len(a), len(b))):
        x = weight(a[i]) if i < len(a) else END
        y = weight(b[i]) if i < len(b) else END
        if x != y:
            return sign(x - y)
    return 0


def take(pattern: re.Pattern[str], text: str) -> tuple[str, str]:
    found = pattern.match(text)
    head = found.group() if found else ""
    return head, text[len(head) :]


def compare_part(a: str, b: str) -> int:
    while a or b:
        text_a, a = take(NON_DIGITS, a)
        text_b, b = take(NON_DIGITS, b)
        if order := compare_text(text_a, text_b):
            return order
        number_a, a = take(DIGITS, a)
        number_b, b = take(DIGITS, b)
        if order := sign(int(number_a or 0) - int(number_b or 0)):
            return order
    return 0


def compare(a: str, b: str) -> int:
    """Below zero when a sorts before b, zero when equal, above when after."""
    epoch_a, upstream_a, revision_a = split(a)
    epoch_b, upstream_b, revision_b = split(b)
    return (
        sign(epoch_a - epoch_b)
        or compare_part(upstream_a, upstream_b)
        or compare_part(revision_a, revision_b)
    )


sort_key = cmp_to_key(compare)
