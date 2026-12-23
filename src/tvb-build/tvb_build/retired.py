"""packages/retired: what a release stops building, each kept as an empty package of its name so
`apt upgrade` moves a box on from any older release."""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from pathlib import Path

from tvb_build import deb822

FILE = "packages/retired"
# six months, at their longest: how long an entry stays after the release that ships it
KEPT = datetime.timedelta(days=184)
KERNEL, MODULE = "Kernel", "Module"
FIELDS = {KERNEL: {KERNEL, "By", "Since"}, MODULE: {MODULE, "Why", "Kernels", "Since"}}
OPTIONAL = {"Kernels"}


class RetiredError(Exception):
    pass


@dataclass(frozen=True)
class Kernel:
    """A kernel renamed or merged: its metapackage, empty, installs the kernel `by` names."""

    name: str
    by: str
    since: datetime.date


@dataclass(frozen=True)
class Module:
    """A driver the kernel now carries: an empty package for each kernel its old one was for,
    folder names or patterns as a module recipe's Kernels, none for every kernel."""

    name: str
    why: str
    kernels: str
    since: datetime.date


@dataclass(frozen=True)
class Retired:
    kernels: tuple[Kernel, ...]
    modules: tuple[Module, ...]

    def replaced_by(self, kernel: str) -> list[str]:
        return [k.name for k in self.kernels if k.by == kernel]

    def expired(self, today: datetime.date) -> list[str]:
        """Each entry kept long enough that deleting it strands no box."""
        entries = [*self.kernels, *self.modules]
        return [f"{e.name} since {e.since}" for e in entries if today - e.since > KEPT]


def checked(paragraph: deb822.Paragraph) -> tuple[str, deb822.Paragraph]:
    """Its kind, its fields that kind's, each required one there."""
    kinds = [k for k in FIELDS if k in paragraph]
    if len(kinds) != 1 or paragraph.keys() - FIELDS[kinds[0]]:
        raise RetiredError(f"{FILE}: {dict(paragraph)} is not a {KERNEL} or {MODULE} entry")
    kind = kinds[0]
    if missing := FIELDS[kind] - OPTIONAL - paragraph.keys():
        raise RetiredError(f"{FILE}: {paragraph[kind]} lacks {sorted(missing)}")
    try:
        datetime.date.fromisoformat(paragraph["Since"])
    except ValueError as error:
        raise RetiredError(f"{FILE}: {paragraph[kind]}: Since is a date, 2026-12-23") from error
    return kind, paragraph


def parse(document: str) -> Retired:
    entries = [checked(p) for p in deb822.parse(document)]
    since = datetime.date.fromisoformat
    return Retired(
        tuple(Kernel(p[KERNEL], p["By"], since(p["Since"])) for k, p in entries if k == KERNEL),
        tuple(
            Module(p[MODULE], p["Why"], p.get("Kernels", ""), since(p["Since"]))
            for k, p in entries
            if k == MODULE
        ),
    )


def load(repo: Path) -> Retired:
    path = repo / FILE
    return parse(path.read_text()) if path.is_file() else Retired((), ())
