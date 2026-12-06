"""What the driver offers, and what its package installs."""

from __future__ import annotations

import grp
import re
import stat
from collections.abc import Iterator
from pathlib import Path

from common import DRIVER_SUFFIX, Line, Setup, last_line, run

# tvb-va-driver's udev link to the GPU's render node, and the node programs open unless told
VA_LINK = Path("/dev/dri/va")
FIRST_RENDER_NODE = Path("/dev/dri/renderD128")
# where a desktop user's surfaces get their own memory, opened to this group by the udev rule
SYSTEM_HEAP = Path("/dev/dma_heap/system")
HEAP_GROUP = "video"
HEAP_MODE = 0o660
# the browsers' VA defaults the package ships, each with a setting it must carry
BROWSER_DEFAULTS = {
    Path("/usr/lib/firefox-esr/defaults/pref/tvb-va-driver.js"): "media.ffmpeg.vaapi.enabled",
    Path("/etc/chromium.d/tvb-va-driver"): "--hardware-video-device-path=/dev/dri/va",
}


# vainfo


def offered(setup: Setup) -> tuple[set[str], str]:
    """The driver's profile/entrypoint pairs, as vainfo prints them."""
    rc, log = run(["vainfo"] + display_args(setup), env=setup.env())
    pairs = set(re.findall(r"VAProfile(\w+)\s*:\s*VAEntrypoint(\w+)", log))
    return {f"{profile}/{entrypoint}" for profile, entrypoint in pairs}, log


def display_args(setup: Setup) -> list[str]:
    if setup.on_box:
        return ["--display", "drm", "--device", setup.device]
    return ["--display", "x11"]


def vainfo(setup: Setup, offers: set[str], log: str) -> Iterator[Line]:
    vendor = re.search(r"Driver version: (.*)", log)
    yield "vainfo.vendor", vendor.group(1) if vendor else f"failed: {last_line(log)}"
    yield "vainfo.offers", " ".join(sorted(offers)) if offers else "failed: none"
    if setup.on_box:
        rc, by_node = run(["vainfo"] + display_args(setup), env=setup.env(named=False))
        found = re.search(r"Driver version: (.*)", by_node)
        yield "vainfo.by-node-name", (
            f"pass: {found.group(1)}" if found else f"failed: {last_line(by_node)}"
        )


def node_driver(node: Path) -> str:
    return Path(f"/sys/class/drm/{node.name}/device/driver").resolve().name


def node_case(setup: Setup) -> Iterator[Line]:
    """/dev/dri/va is the render node of the GPU the driver is named for, and the first one."""
    if not VA_LINK.is_symlink():
        yield "node.va-link", "failed: no /dev/dri/va: tvb-va-driver's udev rule did not run"
        return
    node = VA_LINK.resolve()
    driver = node_driver(node)
    # the build links the driver under its GPU's DRM name beside its own
    gpus = {p.name.removesuffix(DRIVER_SUFFIX) for p in setup.driver_dir.glob(f"*{DRIVER_SUFFIX}")}
    gpus.discard(setup.driver_name)
    if not node.name.startswith("renderD") or driver not in gpus:
        yield "node.va-link", f"failed: {node.name} is {driver}'s, not {' or '.join(sorted(gpus))}'s"
        return
    rc, log = run(["vainfo", "--display", "drm", "--device", str(VA_LINK)], env=setup.env(False))
    found = re.search(r"Driver version: (.*)", log)
    yield "node.va-link", (
        f"pass: {node.name}, {found.group(1)}" if found else (f"failed: {last_line(log)}")
    )
    first = FIRST_RENDER_NODE.resolve()
    yield "node.first-render", (
        "pass"
        if first == node
        else f"failed: {first.name} is {node_driver(first)}'s, a display driver's render node"
    )


def package_case() -> Iterator[Line]:
    """What the installed package sets up beside the driver: the heap, the browsers' defaults."""
    if not SYSTEM_HEAP.exists():
        yield "package.heap", "unsupported: no system heap"
    else:
        info = SYSTEM_HEAP.stat()
        group = grp.getgrgid(info.st_gid).gr_name
        mode = stat.S_IMODE(info.st_mode)
        yield "package.heap", (
            "pass"
            if group == HEAP_GROUP and mode & HEAP_MODE == HEAP_MODE
            else f"failed: {group} {mode:o}, not {HEAP_GROUP} {HEAP_MODE:o}"
        )
    for path, setting in BROWSER_DEFAULTS.items():
        key = f"package.{path.name}"
        if not path.exists():
            yield key, f"failed: no {path}"
        else:
            yield key, "pass" if setting in path.read_text() else f"failed: no {setting}"
