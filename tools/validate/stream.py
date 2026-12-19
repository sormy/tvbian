#!/usr/bin/env python3
"""A Moonlight stream of the box's desktop, from the host, while the box plays a synthetic clip:
Moonlight's frames received, decoded and shown a second, the frames the network dropped, the box's
latency and Moonlight's waits for a keyframe; the clip's frames the box's player dropped; Sunshine's
keyframe requests, import failures and capture or encoder rebuilds; its sound's period in PipeWire
and the cycles missed. On macOS, Moonlight's window recorded: each frame's number, drawn in bars
across the clip's top, read back to find frames older than the one before, frames torn, and the new
pictures a second. Then a stream asked while the box's output is off: Sunshine refuses it and keeps
running, and the output comes back on.

On the host, with Moonlight paired with the box's Sunshine:
  stream.py --box root@<box> [--seconds 30]
Needs the box's desktop user logged in and Sunshine running in that session, and on macOS the
terminal's Screen Recording and Accessibility permissions. Exit 1 on any FAIL.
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
CLIP = REPO / "build/validate/stream/numbered-1080p60.mp4"
CLIP_SECONDS = 30
BOX_CLIP = "/var/tmp/tvb-stream-clip.mp4"
LOCKER = "swaylock"
PLAYER_SOCKET = "tvb-stream-mpv.sock"
PLAYER_DROPS = """
import json, socket, sys, time
ask = b'{"command": ["get_property", "frame-drop-count"]}\\n'
last = total = 0
while True:
    try:
        with socket.socket(socket.AF_UNIX) as player:
            player.connect(sys.argv[1])
            player.sendall(ask)
            now = json.loads(player.recv(4096).splitlines()[0]).get("data") or 0
    except OSError:
        break
    total += now - last if now >= last else now
    last = now
    with open(sys.argv[2], "w") as out:
        out.write(str(total))
    time.sleep(0.5)
"""
PLAYER_DROPS_FILE = "tvb-stream-drops"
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
# Sunshine's sink in `pw-top -b`: its quantum and its count of missed cycles
AUDIO_SINK = re.compile(
    r"^R\s+\d+\s+(\d+)\s+\d+\s+\S+\s+\S+\s+\S+\s+\S+\s+(\d+)\s.*sink-sunshine-\w+$", re.M
)
# tvb-desktop's pulse.min.quantum
AUDIO_MIN_QUANTUM = 256
# encoders made before it are Sunshine probing which it has
SESSION_START = "New streaming session started"
ENCODER = re.compile(r"Creating encoder \[(\w+)\]")
ADAPTER = re.compile(r"config: 'adapter_name' = (\S+)")
# the GPU's render node, linked so by tvb-va-driver, whose drop-in gives it Sunshine
VA_NODE = "/dev/dri/va"
VA_SUFFIX = "_vaapi"
# each clip frame's number in bars across its top, the low bit leftmost: white a 1
FRAME_BITS = 16
BAR_BAND_SHARE = 0.1
BAR_ROW_SHARES = (0.25, 0.75)
BLACK, WHITE_THRESHOLD = 0, 128
NEW_PICTURE_SHARE = 0.9
# a step back past half the clip is its loop
LOOP_SHARE = 0.5
SCREEN_DEVICE = re.compile(r"\[(\d+)\] Capture screen 0")
# macOS's standard title bar, in points, above Moonlight's picture
TITLE_BAR_PT = 28
MOONLIGHT_WINDOW = (
    'tell application "System Events" to tell (first process whose unix id is {pid}) '
    "to get {{position, size}} of window 1"
)
SCREEN_POINTS = 'ObjC.import("AppKit"); $.NSScreen.mainScreen.frame.size.width'
FRONTMOST = (
    'tell application "System Events" to get unix id of first process whose frontmost is true'
)


@dataclass(frozen=True)
class Rect:
    """A rectangle as shares of the one around it."""

    x: float
    y: float
    w: float
    h: float

    def at(self, u: float, v: float) -> tuple[float, float]:
        return self.x + u * self.w, self.y + v * self.h


def fit(inner: tuple[int, int], outer: tuple[int, int]) -> Rect:
    """Where a picture shown whole and centred lands in another, its aspect kept."""
    scale = min(outer[0] / inner[0], outer[1] / inner[1])
    w, h = inner[0] * scale / outer[0], inner[1] * scale / outer[1]
    return Rect((1 - w) / 2, (1 - h) / 2, w, h)


def bar_points(
    clip: tuple[int, int], output: tuple[int, int], stream: tuple[int, int], window: tuple[int, int]
) -> list[list[tuple[int, int]]]:
    """Each sampled row's point in each bar, in the window's pixels: the clip full screen on the
    output, the output fitted into the stream, the stream into Moonlight's window."""
    rects = [fit(clip, output), fit(output, stream), fit(stream, window)]

    def place(u: float, v: float) -> tuple[int, int]:
        for rect in rects:
            u, v = rect.at(u, v)
        return int(u * window[0]), int(v * window[1])

    return [
        [place((bit + 0.5) / FRAME_BITS, BAR_BAND_SHARE * row) for bit in range(FRAME_BITS)]
        for row in BAR_ROW_SHARES
    ]


def frame_number(luma: bytes, width: int, points: list[tuple[int, int]]) -> int:
    return sum(
        1 << bit for bit, (x, y) in enumerate(points) if luma[y * width + x] > WHITE_THRESHOLD
    )


def order_verdict(rows: list[tuple[int, ...]], clip_frames: int, recorded_rate: float) -> str:
    """Frames read back from the recording: none older than the one before, none torn, and new
    pictures at the clip's rate. A frame whose rows disagree once is the recording catching
    Moonlight's window mid-update; one held is a torn picture. A picture shown only mid-update is
    still a new one: the rate counts each frame's numbers the frame before lacked."""
    whole = [row[0] for row in rows if len(set(row)) == 1]
    pairs = list(zip(whole, whole[1:]))
    back = sum(0 < before - after < clip_frames * LOOP_SHARE for before, after in pairs)
    torn = sum(len(set(row)) > 1 and row == held for row, held in zip(rows, rows[1:]))
    shown = sum(len(set(row) - set(last)) for last, row in zip(rows, rows[1:]))
    rate = shown / max(len(rows) - 1, 1) * recorded_rate
    found = f"{len(rows)} frames, {back} older than the one before, {torn} torn, "
    found += f"new pictures {rate:.1f} a second"
    in_order = rows and not back and not torn and rate >= FRAME_RATE * NEW_PICTURE_SHARE
    return f"pass: {found}" if in_order else f"failed: {found}"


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


def stream_encoder(log: str) -> str | None:
    """The encoder Sunshine made for the stream, after its probes."""
    found = ENCODER.search(log.partition(SESSION_START)[2])
    return found.group(1) if found else None


def adapter(log: str) -> str | None:
    """The node Sunshine was given to encode on."""
    found = ADAPTER.search(log)
    return found.group(1) if found else None


def encoder_verdict(encoder: str | None, node: str | None) -> str:
    found = f"{encoder or 'none'} on {node or 'no node named'}"
    through_va = encoder is not None and encoder.endswith(VA_SUFFIX) and node == VA_NODE
    return f"pass: {found}" if through_va else f"failed: {found}, not VA on {VA_NODE}"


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

    def outputs(self) -> list[dict[str, object]]:
        return json.loads(self.as_user("wlr-randr --json") or "[]")

    def output(self) -> str:
        return next((str(o["name"]) for o in self.outputs() if o.get("enabled")), "")

    def audio_sink(self) -> tuple[int, int] | None:
        """Sunshine's sink as PipeWire runs it: its quantum and the cycles it has missed."""
        found = AUDIO_SINK.findall(self.as_user("pw-top -b -n 2"))
        return (int(found[-1][0]), int(found[-1][1])) if found else None

    def count_player_drops(self) -> None:
        """Sums the clip's mpv drops, whose count restarts at each loop, until mpv quits."""
        script = shlex.quote(PLAYER_DROPS)
        out = f"{self.runtime}/{PLAYER_DROPS_FILE}"
        poller = f"setsid python3 -c {script} {self.player_socket()} {out}"
        self.as_user(f"rm -f {out}; {poller} </dev/null >/dev/null 2>&1 &")

    def player_drops(self) -> int | None:
        found = self.as_user(f"cat {self.runtime}/{PLAYER_DROPS_FILE} 2>/dev/null")
        return int(found) if found.isdigit() else None

    def player_socket(self) -> str:
        return f"{self.runtime}/{PLAYER_SOCKET}"

    def locked(self) -> bool:
        return bool(self.run(f"pgrep -u {self.user} -x {LOCKER}"))

    def output_size(self) -> tuple[int, int] | None:
        """The enabled output's mode, in pixels, as Sunshine captures it."""
        for output in self.outputs():
            modes = output.get("modes")
            if output.get("enabled") and isinstance(modes, list):
                for mode in modes:
                    if isinstance(mode, dict) and mode.get("current"):
                        return int(mode["width"]), int(mode["height"])
        return None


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


class Recording:
    """The host's screen, recorded by FFmpeg's avfoundation, and Moonlight's picture in it: its
    window moves once the picture starts, so it is found when the recording ends."""

    def __init__(self, seconds: int, path: Path, moonlight: int) -> None:
        self.path, self.moonlight = path, moonlight
        self.covered = False
        self.pixels_per_point = self.scale()
        command = ["ffmpeg", "-v", "error", "-y", "-f", "avfoundation", "-capture_cursor", "0"]
        command += ["-framerate", str(FRAME_RATE), "-pixel_format", "nv12"]
        command += ["-i", f"{self.screen()}:none", "-t", str(seconds)]
        command += ["-c:v", "h264_videotoolbox", "-b:v", "40M", str(path)]
        self.process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def watch(self) -> None:
        """Notes another app in front: the recording then holds its window, not Moonlight's."""
        found = subprocess.run(["osascript", "-e", FRONTMOST], capture_output=True, text=True)
        self.covered |= found.stdout.strip() != str(self.moonlight)

    def picture(self) -> tuple[int, int, int, int]:
        """Moonlight's window below its title bar, in the recording's pixels: x, y, w, h."""
        found = subprocess.run(
            ["osascript", "-e", MOONLIGHT_WINDOW.format(pid=self.moonlight)],
            capture_output=True,
            text=True,
        )
        x, y, w, h = (int(n) for n in found.stdout.split(","))
        scale = self.pixels_per_point
        return (
            int(x * scale),
            int((y + TITLE_BAR_PT) * scale),
            int(w * scale),
            int((h - TITLE_BAR_PT) * scale),
        )

    def scale(self) -> float:
        """Pixels a point: the screen device's width over the main screen's in points."""
        points = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", SCREEN_POINTS], capture_output=True, text=True
        )
        probe = ["ffmpeg", "-f", "avfoundation", "-i", f"{self.screen()}:none", "-frames:v", "1"]
        probe += ["-f", "null", "-"]
        shown = subprocess.run(probe, capture_output=True, text=True).stderr
        pixels = re.search(r"Video: \w+.*?, (\d+)x\d+", shown)
        return int(pixels.group(1)) / float(points.stdout) if pixels else 1.0

    @staticmethod
    def screen() -> str:
        listed = subprocess.run(
            ["ffmpeg", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
            capture_output=True,
            text=True,
        ).stderr
        found = SCREEN_DEVICE.search(listed)
        return found.group(1) if found else "1"

    def rows(
        self, points_in: Callable[[tuple[int, int]], list[list[tuple[int, int]]]]
    ) -> list[tuple[int, ...]]:
        """Each recorded frame's numbers, one a sampled row, once the recording ends; Moonlight
        still showing."""
        self.process.wait()
        x, y, width, height = self.picture()
        points = points_in((width, height))
        top = min(py for row in points for _, py in row)
        band = max(py for row in points for _, py in row) - top + 1
        command = ["ffmpeg", "-v", "error", "-i", str(self.path)]
        command += ["-vf", f"crop={width}:{band}:{x}:{y + top}"]
        command += ["-f", "rawvideo", "-pix_fmt", "gray", "-"]
        luma = subprocess.run(command, capture_output=True).stdout
        frame = width * band
        return [
            tuple(
                frame_number(luma[i : i + frame], width, [(px, py - top) for px, py in row])
                for row in points
            )
            for i in range(0, len(luma) - frame + 1, frame)
        ]


def make_clip() -> None:
    if CLIP.exists():
        return
    CLIP.parent.mkdir(parents=True, exist_ok=True)
    video = f"testsrc2=size={RESOLUTION}:rate={FRAME_RATE}:duration={CLIP_SECONDS}"
    band = f"h=ih*{BAR_BAND_SHARE}"
    bars = [f"drawbox=x=0:y=0:w=iw:{band}:color=black:t=fill"] + [
        f"drawbox=x=iw*{bit}/{FRAME_BITS}:y=0:w=iw/{FRAME_BITS}:{band}:color=white:t=fill"
        f":enable='bitand(n,{1 << bit})'"
        for bit in range(FRAME_BITS)
    ]
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", video, "-vf", ",".join(bars)]
        + ["-pix_fmt", "yuv420p", "-c:v", "libx264", str(CLIP)],
        check=True,
    )


def stream(desktop: Desktop, host: str, seconds: int, work: Path) -> Iterator[tuple[str, str]]:
    """The desktop streamed while a clip plays full screen on it."""
    if desktop.run(f"stat -c %s {BOX_CLIP} 2>/dev/null") != str(CLIP.stat().st_size):
        with CLIP.open("rb") as clip:
            subprocess.run(SSH + [desktop.box, f"cat > {BOX_CLIP}"], stdin=clip, check=True)
    desktop.as_user(
        f"setsid mpv --really-quiet --fs --loop --hwdec=auto"
        f" --input-ipc-server={desktop.player_socket()} {BOX_CLIP} >/dev/null 2>&1 </dev/null &"
    )
    pid, start = desktop.sunshine_pid(), desktop.sunshine_log_lines()
    locked = desktop.locked()
    moonlight = Moonlight(host, work / "moonlight.out")
    try:
        if not wait_for(lambda: FIRST_PACKET in moonlight.log(), FIRST_PACKET_TIMEOUT_S):
            yield "desktop", f"failed: no picture within {FIRST_PACKET_TIMEOUT_S} s"
            return
        sink_at_start = desktop.audio_sink()
        desktop.count_player_drops()
        recording = (
            Recording(seconds, work / "moonlight.mp4", moonlight.process.pid)
            if sys.platform == "darwin"
            else None
        )

        def ended() -> bool:
            if recording:
                recording.watch()
            return moonlight.process.poll() is not None

        streamed = wait_for(ended, seconds)
        sink_at_end = desktop.audio_sink()
        drops = desktop.player_drops()
        rows = recording.rows(lambda window: order_points(desktop, window)) if recording else None
    finally:
        log = moonlight.stop()
        desktop.run("pkill -x mpv")
    stats = moonlight_stats(log)
    streamed_log = desktop.sunshine_log_since(start)
    events = sunshine_events(streamed_log)
    found = ", ".join(f"{k} {v:g}" for k, v in (stats or {}).items())
    found += "; Sunshine " + ", ".join(f"{k} {v}" for k, v in events.items())
    if drops is not None:
        found += f"; the box's player dropped {drops}"
    if streamed:
        yield "desktop", f"failed: Moonlight ended the stream early; {found}"
    elif stats is None or not stats.get("shown"):
        yield "desktop", f"failed: no frames shown; {found}"
    elif desktop.sunshine_pid() != pid:
        yield "desktop", f"failed: Sunshine restarted; {found}"
    else:
        yield "desktop", f"pass: {found}"
    node = adapter(desktop.sunshine_log_since(0))
    yield "encoder", encoder_verdict(stream_encoder(streamed_log), node)
    yield "audio", audio_verdict(sink_at_start, sink_at_end)
    if rows is None:
        yield "order", "UNTESTED: Moonlight's window is recorded on macOS alone"
    elif recording and recording.covered:
        yield "order", "UNTESTED: another app came in front of Moonlight's window"
    elif locked:
        yield "order", f"UNTESTED: the desktop is locked, {LOCKER} shown"
    else:
        yield "order", order_verdict(rows, CLIP_SECONDS * FRAME_RATE, FRAME_RATE)


def audio_verdict(start: tuple[int, int] | None, end: tuple[int, int] | None) -> str:
    if start is None or end is None:
        return "UNTESTED: no Sunshine sink in PipeWire"
    found = f"quantum {end[0]}, {end[1] - start[1]} cycles missed while streaming"
    return f"pass: {found}" if end[0] >= AUDIO_MIN_QUANTUM else f"failed: {found}"


def order_points(desktop: Desktop, window: tuple[int, int]) -> list[list[tuple[int, int]]]:
    width, height = (int(n) for n in RESOLUTION.split("x"))
    output = desktop.output_size() or (width, height)
    return bar_points((width, height), output, (width, height), window)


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
