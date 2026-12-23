"""What a kernel recipe makes: its version, its config's files, its release and its packages."""

from __future__ import annotations

import re
from fnmatch import fnmatchcase
from pathlib import Path

from tvb_build.recipe import KERNELS, MODULE, Recipe

# a kernel recipe's own files, apart from the build system's
CONFIG = "config"
DEFCONFIG = "defconfig"
FRAGMENT = "fragment"
LOCALVERSION = re.compile(r'^CONFIG_LOCALVERSION="(.*)"$', re.MULTILINE)
META = "linux-image-tvb-"
# a module's Kernels when it names none
EVERY_KERNEL = "*"
NOT_SET = "# {} is not set"
# a debug build's release, so it never replaces a release kernel in the debs or on a box
DEBUG_SUFFIX = "-debug"


def defconfig(chain: list[Recipe]) -> Path:
    """The nearest recipe's, from the kernel itself back to the one it extends."""
    found = (r.folder / CONFIG / DEFCONFIG for r in reversed(chain))
    return next(p for p in found if p.is_file())


def fragments(chain: list[Recipe]) -> list[Path]:
    """Every recipe's, the one extended first: a later fragment wins."""
    found = (r.folder / CONFIG / FRAGMENT for r in chain)
    return [p for p in found if p.is_file()]


def wanted_options(config: list[Path]) -> dict[str, str]:
    """Each option the config files set or unset, by the last line naming it."""
    wanted: dict[str, str] = {}
    for file in config:
        for line in file.read_text().splitlines():
            option, _, value = line.partition("=")
            if line.startswith("CONFIG_"):
                # merge_config writes =n as "is not set"
                wanted[option] = NOT_SET.format(option) if value == "n" else line
            elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
                wanted[line.split()[1]] = line
    return wanted


def release(chain: list[Recipe], version: str, debug: bool) -> str:
    """make kernelrelease's: the upstream version and the last fragment's CONFIG_LOCALVERSION."""
    named = [found for f in fragments(chain) for found in LOCALVERSION.findall(f.read_text())]
    upstream = version.rpartition("-")[0]
    return upstream + (named[-1] if named else "") + (DEBUG_SUFFIX if debug else "")


def modules(kernel: Recipe, recipes: list[Recipe]) -> list[Recipe]:
    """The out-of-tree drivers built against this kernel: each module whose Kernels, folder names
    or patterns, match it."""
    return [
        r
        for r in recipes
        if r.kind == MODULE
        and any(fnmatchcase(kernel.name, k) for k in r.fields.get(KERNELS, EVERY_KERNEL).split())
    ]


def packages(chain: list[Recipe], drivers: list[Recipe], version: str, debug: bool) -> list[str]:
    """Each package a kernel's build makes; the metapackages, a release's alone, first."""
    krel = release(chain, version, debug)
    made = [f"linux-image-{krel}", f"linux-headers-{krel}"]
    made += [f"tvb-{m.name}-modules-{krel}" for m in drivers]
    return made if debug else [*(META + n for n in chain[-1].metas), *made]
