#!/usr/bin/env python3
"""The VA-API driver against Debian's own clients: decode, encode, surface calls.

On the build host, the CPU test engine behind an Xvfb display (make check):
    vaapi_test.py unit --driver-dir DIR   the C unit tests, then the rebuilds replayed
    vaapi_test.py host --driver-dir DIR
On a box, the family's engine behind its render node, with the clips made on the host:
    vaapi_test.py clips --out DIR
    vaapi_test.py box --driver-dir DIR --clips DIR [--probe FILE]
        [--driver-name tvb|v4l2_request] [--device /dev/dri/renderD128]

Every line is "key value"; "FAIL key" or "UNTESTED key" follows one whose check failed or could
not run. Python's standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

from common import DRIVER_SUFFIX, ENCODES, Line, Setup, verdict
from clips import (
    CLIPS,
    CLOSED_SEEK_CLIPS,
    RECOVERY_CLIPS,
    SEEK_CLIPS,
    SPEED_CLIPS,
    VPX9_TOOLS,
    make_clips,
)
from vainfo import node_case, offered, package_case, vainfo
from decode import damage_case, decode_case, recovery_case, seek_case, vpp_case
from encode import NAL_RULES, encode_case, idr_headers_case
from clients import (
    gst_plugin_case,
    gstreamer_decode_case,
    gstreamer_encode_case,
    mpv_case,
    mpv_export_case,
    mpv_seek_case,
    probe_case,
    speed_case,
)
from cedrus import MAPPED_PROFILES, mapping_case
from rebuild import unit_suite

HOST_DISPLAY = ":9"
REPORT_PREFIX = "va."
NOTHING_TO_TEST = 77  # the regression suite's exit status for a step this box cannot run
VPX9_TOOLS += ["-auto-alt-ref", "1", "-lag-in-frames", "10", "-aq-mode", "3", "-tile-columns", "1"]
# one clip a codec and profile, each damaged DAMAGE_REPEATS ways by FFmpeg's noise filter, as
# video.py's corrupt suite does: the first packet hit hard, bytes flipped thin or thick, one dropped
DAMAGE_CLIPS = ["h264-high", "hevc-main", "hevc-main10", "vp9-p0", "vp9-p2", "vp8", "mpeg2"]
DAMAGE_CLIPS += ["mpeg4-sp", "h263", "vc1-ap", "vc1-main", "jpeg"]
# the clients the suite drives, and the Debian package each comes in
TOOLS = {
    "vainfo": "vainfo",
    "ffmpeg": "ffmpeg",
    "mpv": "mpv",
    "gst-launch-1.0": "gstreamer1.0-tools gstreamer1.0-plugins-bad",
}


def suite(setup: Setup) -> Iterator[Line]:
    missing = [tool for tool in TOOLS if not shutil.which(tool)]
    for tool in missing:
        yield f"tool.{tool}", f"no {tool}: apt install {TOOLS[tool]}"
    if "vainfo" in missing or "ffmpeg" in missing:
        return
    offers, log = offered(setup)
    yield from vainfo(setup, offers, log)
    if setup.on_box:
        yield from node_case(setup)
        yield from package_case()
    if not offers:
        return
    for name, clip in CLIPS.items():
        yield from decode_case(setup, name, clip, offers)
    for name in DAMAGE_CLIPS:
        yield from damage_case(setup, name, CLIPS[name], offers)
    for name, clip in RECOVERY_CLIPS.items():
        yield from recovery_case(setup, name, clip, offers)
    for name, clip in {**SEEK_CLIPS, **CLOSED_SEEK_CLIPS}.items():
        yield from seek_case(setup, name, clip, offers)
    yield from vpp_case(setup, offers)
    for name in ENCODES:
        yield from encode_case(setup, name, offers, [])
    yield from encode_case(setup, "h264", offers, ["-b:v", "2M"])
    for name in NAL_RULES:
        yield from idr_headers_case(setup, name, offers)
    if "mpv" not in missing:
        yield from mpv_case(setup, offers)
        if setup.on_box and shutil.which("grim"):
            yield from mpv_export_case(setup, offers)
            yield from mpv_seek_case(setup, offers)
    if "gst-launch-1.0" not in missing:
        yield from gst_plugin_case(setup)
        for name, clip in CLIPS.items():
            yield from gstreamer_decode_case(setup, name, clip, offers)
        for name in ENCODES:
            yield from gstreamer_encode_case(setup, name, offers)
    yield from probe_case(setup)
    if setup.on_box:
        for name, clip in SPEED_CLIPS.items():
            yield from speed_case(setup, name, clip, offers)
    if not setup.on_box:
        for name, clip in CLIPS.items():
            if (
                clip.profile.startswith(MAPPED_PROFILES)
                and name != "h264-high10"
                and not clip.switch
            ):
                yield from mapping_case(setup, name, clip)


def emit(lines: Iterator[Line]) -> int:
    failures = 0
    for case, value in lines:
        # among other suites' lines in one report, these say they are the VA driver's
        key = f"{REPORT_PREFIX}{case}"
        print(f"{key} {value}", flush=True)
        judged = verdict(value) if not key.endswith((".vendor", ".offers")) else None
        if judged:
            print(f"{judged} {key}", flush=True)
            failures += judged == "FAIL"
    return failures


@contextlib.contextmanager
def x_server(display: str) -> Iterator[None]:
    server = subprocess.Popen(
        ["Xvfb", display, "-nolisten", "tcp"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        time.sleep(1)
        yield
    finally:
        server.terminate()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("mode", choices=["host", "unit", "box", "clips"])
    parser.add_argument("--driver-dir", type=Path, help="where tvb_drv_video.so is")
    parser.add_argument("--clips", type=Path, default=Path("build/clips"))
    parser.add_argument("--driver-name", default="tvb", help="the driver's libva name")
    parser.add_argument("--probe", type=Path, help="va_probe, if not beside the driver")
    parser.add_argument("--out", type=Path, help="clips: where to make them")
    parser.add_argument("--device", default="/dev/dri/renderD128", help="box: the render node")
    parser.add_argument("--family", default="", help="box: the board family, for its refusals")
    args = parser.parse_args()
    if args.mode != "clips" and not args.driver_dir:
        parser.error("--driver-dir is needed")
    return args


def setup_of(args: argparse.Namespace, work: Path, on_box: bool) -> Setup:
    return Setup(
        args.driver_dir,
        args.probe or args.driver_dir / "va_probe",
        args.driver_name,
        args.family if on_box else "",
        args.device if on_box else HOST_DISPLAY,
        args.clips,
        work,
        on_box=on_box,
    )


def run_box(args: argparse.Namespace, work: Path) -> int:
    """The installed driver against the box's engine, on clips made on the host."""
    driver = args.driver_dir / f"{args.driver_name}{DRIVER_SUFFIX}"
    if not driver.exists():
        print(f"no {driver}: the driver is not installed")
        return NOTHING_TO_TEST
    return 1 if emit(suite(setup_of(args, work, on_box=True))) else 0


def run_host(args: argparse.Namespace, work: Path) -> int:
    """The CPU test engine behind an Xvfb display: the unit suite, or the clients' suite."""
    if not shutil.which("Xvfb"):
        sys.exit("the host suite needs Xvfb: libva's DRM display needs a render node")
    setup = setup_of(args, work, on_box=False)
    with x_server(HOST_DISPLAY):
        failures = emit(make_clips(args.clips))
        if args.mode == "unit":
            failures += emit(unit_suite(setup, args.driver_dir / "unit"))
        else:
            failures += emit(suite(setup))
    return 1 if failures else 0


def main() -> int:
    args = parse_args()
    if args.mode == "clips":
        return emit(make_clips(args.out or args.clips))
    with tempfile.TemporaryDirectory() as work:
        return (run_box if args.mode == "box" else run_host)(args, Path(work))


if __name__ == "__main__":
    sys.exit(main())
