#!/usr/bin/env python3
"""A Moonlight stream of the box's desktop, from the host, while the box plays a synthetic clip:
Moonlight's frames received, decoded and shown a second, the frames the network dropped, the box's
latency and Moonlight's waits for a keyframe; Sunshine's keyframe requests, import failures and
capture or encoder rebuilds. Then a stream asked while the box's output is off: Sunshine refuses it
and keeps running, and the output comes back on.

On the host, with Moonlight paired with the box's Sunshine:
  stream.py --box root@<box> [--seconds 30]
Needs the box's desktop user logged in and Sunshine running in that session. Exit 1 on any FAIL.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import signal
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

REPORT_PREFIX = "stream."
REPO = Path(__file__).resolve().parents[2]
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
MOONLIGHT = {
    "darwin": "/Applications/Moonlight.app/Contents/MacOS/Moonlight",
    "linux": "moonlight",
}
APP = "Desktop"
RESOLUTION = "1920x1080"
FRAME_RATE = 60
STREAM_S = 30
CLIP = REPO / "build/validate/stream/clip-1080p60.mp4"
CLIP_SECONDS = 30
BOX_CLIP = "/var/tmp/tvb-stream-clip.mp4"
SUNSHINE_UNIT = "app-dev.lizardbyte.app.Sunshine.service"
SUNSHINE_LOG = ".config/sunshine/sunshine.log"
FIRST_PACKET_TIMEOUT_S = 30
EXIT_TIMEOUT_S = 10
REFUSAL_TIMEOUT_S = 20
POLL_S = 0.5

LOG_REDIRECT = re.compile(r"Redirecting log output to (\S+)")
FIRST_PACKET = "Received first video packet"
STATS_HEADER = "Global video stats"
STATS = {
    "received": re.compile(r"Incoming frame rate from network: ([\d.]+) FPS"),
    "decoded": re.compile(r"Decoding frame rate: ([\d.]+) FPS"),
    "shown": re.compile(r"Rendering frame rate: ([\d.]+) FPS"),
    "network drop %": re.compile(r"Frames dropped by your network connection: ([\d.]+)%"),
    "host latency ms": re.compile(
        r"Host processing latency min/max/average: [\d.]+/[\d.]+/([\d.]+)"
    ),
}
IDR_WAIT = "Waiting for IDR frame"
SUNSHINE_EVENTS = {
    "keyframe requests": re.compile(r"IDX_REQUEST_IDR_FRAME"),
    "import failures": re.compile(r"Failed to import DMA-BUF|Couldn't import"),
    "rebuilds": re.compile(r"Creating encoder |Reinitializing capture"),
}
NO_MONITOR = "No monitor to capture"
# encoders made before it are Sunshine probing which it has
SESSION_START = "New streaming session started"


def moonlight_stats(log: str) -> dict[str, float] | None:
    """Moonlight's figures for the session, which it writes as it quits; None without them."""
    if STATS_HEADER not in log:
        return None
    stats = {name: float(m.group(1)) for name, rule in STATS.items() if (m := rule.search(log))}
    stats["keyframe waits"] = log.count(IDR_WAIT)
    return stats


def sunshine_events(log: str) -> dict[str, int]:
    """Sunshine's lines that say a stream suffered, counted; the stream's first encoder is not a
    rebuild."""
    counts = {name: len(rule.findall(log)) for name, rule in SUNSHINE_EVENTS.items()}
    streamed = log.partition(SESSION_START)[2]
    counts["rebuilds"] = max(len(SUNSHINE_EVENTS["rebuilds"].findall(streamed)) - 1, 0)
    return counts


def wait_for(ready: Callable[[], bool], seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if ready():
            return True
        time.sleep(POLL_S)
    return False


@dataclass
class Desktop:
    """The box's logged-in desktop: its user and the environment that user's clients get."""

    box: str
    user: str
    runtime: str
    display: str

    def run(self, command: str) -> str:
        done = subprocess.run(SSH + [self.box, command], capture_output=True, text=True)
        return done.stdout.strip()

    def as_user(self, command: str) -> str:
        env = f"XDG_RUNTIME_DIR={self.runtime} WAYLAND_DISPLAY={self.display}"
        env += f" DBUS_SESSION_BUS_ADDRESS=unix:path={self.runtime}/bus"
        return self.run(f"runuser -u {self.user} -- env {env} sh -c {shlex.quote(command)}")

    def sunshine_pid(self) -> str:
        return self.as_user(f"systemctl --user show -p MainPID --value {SUNSHINE_UNIT}")

    def sunshine_log_lines(self) -> int:
        return int(self.run(f"wc -l < ~{self.user}/{SUNSHINE_LOG}") or 0)

    def sunshine_log_since(self, line: int) -> str:
        return self.run(f"tail -n +{line + 1} ~{self.user}/{SUNSHINE_LOG}")

    def output(self) -> str:
        outputs = json.loads(self.as_user("wlr-randr --json") or "[]")
        return next((o["name"] for o in outputs if o.get("enabled")), "")


def desktop_of(box: str) -> Desktop | None:
    found = subprocess.run(
        SSH + [box, 'u=$(ps -o user= -C labwc | head -1); [ -n "$u" ] && echo $u $(id -u $u)'],
        capture_output=True,
        text=True,
    ).stdout.split()
    if len(found) != 2:
        return None
    user, uid = found
    return Desktop(box, user, f"/run/user/{uid}", "wayland-0")


class Moonlight:
    """Moonlight streaming the box's desktop, its log read from wherever it redirects it."""

    def __init__(self, host: str, output: Path) -> None:
        self.output = output
        command = [MOONLIGHT[sys.platform], "stream", host, APP]
        command += ["--resolution", RESOLUTION, "--fps", str(FRAME_RATE)]
        command += ["--display-mode", "windowed"]
        with output.open("w") as log:
            self.process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)

    def log(self) -> str:
        text = self.output.read_text(errors="replace")
        redirect = LOG_REDIRECT.search(text)
        if redirect and Path(redirect.group(1)).exists():
            return Path(redirect.group(1)).read_text(errors="replace")
        return text

    def stop(self) -> str:
        """Its log once it has quit, a signal asking it to, as a person closing it does."""
        if self.process.poll() is None:
            self.process.send_signal(signal.SIGTERM)
        try:
            self.process.wait(EXIT_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        return self.log()


def make_clip() -> None:
    if CLIP.exists():
        return
    CLIP.parent.mkdir(parents=True, exist_ok=True)
    video = f"testsrc2=size={RESOLUTION}:rate={FRAME_RATE}:duration={CLIP_SECONDS}"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", video]
        + ["-pix_fmt", "yuv420p", "-c:v", "libx264", str(CLIP)],
        check=True,
    )


def stream(desktop: Desktop, host: str, seconds: int, work: Path) -> Iterator[tuple[str, str]]:
    """The desktop streamed while a clip plays full screen on it."""
    if desktop.run(f"stat -c %s {BOX_CLIP} 2>/dev/null") != str(CLIP.stat().st_size):
        with CLIP.open("rb") as clip:
            subprocess.run(SSH + [desktop.box, f"cat > {BOX_CLIP}"], stdin=clip, check=True)
    desktop.as_user(
        f"setsid mpv --really-quiet --fs --loop --hwdec=auto {BOX_CLIP} >/dev/null 2>&1 </dev/null &"
    )
    pid, start = desktop.sunshine_pid(), desktop.sunshine_log_lines()
    moonlight = Moonlight(host, work / "moonlight.out")
    try:
        if not wait_for(lambda: FIRST_PACKET in moonlight.log(), FIRST_PACKET_TIMEOUT_S):
            yield "desktop", f"failed: no picture within {FIRST_PACKET_TIMEOUT_S} s"
            return
        streamed = wait_for(lambda: moonlight.process.poll() is not None, seconds)
    finally:
        log = moonlight.stop()
        desktop.run("pkill -x mpv")
    stats = moonlight_stats(log)
    events = sunshine_events(desktop.sunshine_log_since(start))
    found = ", ".join(f"{k} {v:g}" for k, v in (stats or {}).items())
    found += "; Sunshine " + ", ".join(f"{k} {v}" for k, v in events.items())
    if streamed:
        yield "desktop", f"failed: Moonlight ended the stream early; {found}"
    elif stats is None or not stats.get("shown"):
        yield "desktop", f"failed: no frames shown; {found}"
    elif desktop.sunshine_pid() != pid:
        yield "desktop", f"failed: Sunshine restarted; {found}"
    else:
        yield "desktop", f"pass: {found}"


def output_off(desktop: Desktop, host: str, work: Path) -> Iterator[tuple[str, str]]:
    """A stream asked with no output to capture: refused, Sunshine still running."""
    output = desktop.output()
    if not output:
        yield "output-off", "UNTESTED: no output enabled"
        return
    pid, start = desktop.sunshine_pid(), desktop.sunshine_log_lines()
    desktop.as_user(f"wlr-randr --output {output} --off")
    moonlight = Moonlight(host, work / "moonlight-off.out")
    try:
        refused = wait_for(
            lambda: desktop.sunshine_pid() != pid
            or NO_MONITOR in desktop.sunshine_log_since(start),
            REFUSAL_TIMEOUT_S,
        )
    finally:
        moonlight.stop()
        desktop.as_user(f"wlr-randr --output {output} --on")
    now = desktop.sunshine_pid()
    if now != pid:
        yield "output-off", f"failed: Sunshine restarted, pid {pid} then {now}"
    elif not refused:
        yield "output-off", f"failed: no refusal within {REFUSAL_TIMEOUT_S} s"
    else:
        yield "output-off", f"pass: refused, Sunshine still pid {pid}, {output} back on"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--box", required=True, help="root@<box>")
    parser.add_argument("--seconds", type=int, default=STREAM_S, help="how long to stream")
    args = parser.parse_args()
    host = args.box.split("@")[-1]
    work = REPO / "build/validate/stream"
    lines: list[tuple[str, str]] = []
    desktop = desktop_of(args.box)
    if sys.platform not in MOONLIGHT:
        lines.append(("moonlight", f"UNTESTED: no Moonlight known on {sys.platform}"))
    elif desktop is None:
        lines.append(("desktop", "UNTESTED: nobody logged into the box's desktop"))
    elif not desktop.sunshine_pid().strip("0"):
        lines.append(("sunshine", "UNTESTED: Sunshine not running in the desktop"))
    else:
        make_clip()
        lines += stream(desktop, host, args.seconds, work)
        lines += output_off(desktop, host, work)
    failed = False
    for key, verdict in lines:
        print(f"{REPORT_PREFIX}{key} {verdict}")
        failed |= verdict.startswith("failed")
    for key, verdict in lines:
        if verdict.startswith("failed"):
            print(f"FAIL {REPORT_PREFIX}{key}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
