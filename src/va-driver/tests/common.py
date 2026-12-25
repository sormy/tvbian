"""What every part of the VA-API suite shares: settings, the box's setup, running a command."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

Line = tuple[str, str]
HERE = Path(__file__).resolve().parent
CASE_TIMEOUT = 120
# run()'s exit status for a command that outlived its timeout
TIMED_OUT = -1000
# and for one that is not installed
NOT_FOUND = -1001
CRASHED = "crashed"
CLIP_RATE = 30
SIZE = "640x360"
DRIVER_SUFFIX = "_drv_video.so"
ENCODE_FLOOR_DB = 30.0
ENCODE_FRAMES = 30
JPEG_FRAMES = 5

# VA profile and entrypoint, the client's encoder, its output, its frame count
# an encoder takes the best of its codec's profiles the engine offers
H264_ENCODES = {f"H264{p}/EncSlice" for p in ("High", "Main", "ConstrainedBaseline")}
ENCODES: dict[str, tuple[set[str], str, str, int]] = {
    "h264": (H264_ENCODES, "h264_vaapi", "h264", ENCODE_FRAMES),
    "hevc": ({"HEVCMain/EncSlice"}, "hevc_vaapi", "hevc", ENCODE_FRAMES),
    "jpeg": ({"JPEGBaseline/EncPicture"}, "mjpeg_vaapi", "mjpeg", JPEG_FRAMES),
}
# clips a family's engine may refuse, as MPP does: refused, or decoded right, never broken
REFUSED: dict[str, set[str]] = {
    "sunxi-h616": {"mpeg4-interlaced"},
    "rk35xx": {"mpeg2-interlaced", "mpeg4-interlaced"},
    "rk35xx-next2": {"mpeg4-interlaced"},
}


@dataclass(frozen=True)
class Setup:
    """Where the driver is and how a client reaches it."""

    driver_dir: Path
    probe: Path
    driver_name: str
    family: str
    device: str
    clips: Path
    work: Path
    on_box: bool

    def env(self, named: bool = True) -> dict[str, str]:
        env = dict(os.environ)
        env["LIBVA_DRIVERS_PATH"] = str(self.driver_dir)
        env["LD_LIBRARY_PATH"] = str(self.driver_dir)
        if named:
            env["LIBVA_DRIVER_NAME"] = self.driver_name
        # GStreamer's va plugin loads only the drivers it knows unless told otherwise
        env["GST_VA_ALL_DRIVERS"] = "1"
        # a registry of its own: one cached by a crashing build holds the va plugin blacklisted
        env["GST_REGISTRY"] = str(self.work / "gst-registry.bin")
        if not self.on_box:
            env["VAAPI_ENGINE"] = "lavc"
            env["DISPLAY"] = self.device
        return env


def run(
    cmd: list[str], env: dict[str, str] | None = None, timeout: int = CASE_TIMEOUT
) -> tuple[int, str]:
    try:
        done = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        return TIMED_OUT, "timed out"
    except FileNotFoundError:
        return NOT_FOUND, f"no {cmd[0]}"
    return done.returncode, done.stdout.decode(errors="replace")


def crash(cmd: list[str], rc: int) -> str | None:
    """A killed command's verdict, by its signal; None for any other exit status."""
    if rc >= 0 or rc in (TIMED_OUT, NOT_FOUND):
        return None
    return f"{CRASHED}: {cmd[0]} by signal {-rc}"


def last_line(text: str) -> str:
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return lines[-1][:160] if lines else "no output"


# verdicts


def verdict(value: str) -> str | None:
    if value.startswith(("pass", "unoffered", "made")) or not value:
        return None
    if value.startswith(("no ", "not run")):
        return "UNTESTED"
    return "FAIL"
