#!/usr/bin/env python3
"""A session package checked in a clean Debian before a box sees it, and on a box that runs it.

In the build container, from `./build.sh session-check <name>`: installed with what it depends on
from /out/debs (the session's, `whitesur-theme`, `tvb-va-driver`), its labwc started headless
on the CPU renderer, and its defaults, panels and switch checked.

On a box, from tools/validate/desktop.py, with `--box --clips DIR`: the same in a headless labwc of
its own, then the logged-in session as it runs: its panels, renderer, scale, idle cost and video;
with nobody logged in, the video in a headless labwc on the GPU as the box's desktop user.

Prints `session.<check> verdict` lines; exits 1 on any failure.
"""

from __future__ import annotations

import argparse
import base64
import importlib.machinery
import importlib.util
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, suppress
from pathlib import Path
from types import ModuleType
from typing import NamedTuple

from covered_window import unanswered, withheld
from screencopy import Capture, Colour, Refused, capture

DEBS = Path("/out/debs")
XDG_CONFIG = Path("/etc/xdg/labwc")
SHARE = Path("/usr/share/tvb-desktop")
NO_INPUT_DEVICES = "WLR_LIBINPUT_NO_DEVICES=1"
# pipewire-alsa's: ALSA's default would go to a PipeWire that only runs in a session
ALSA_TO_PIPEWIRE = Path("/usr/share/alsa/alsa.conf.d/99-pipewire-default.conf")
FIRST_ACCOUNT = "tvb-check-first"
DESKTOP_GROUPS = {"audio", "video", "render", "input"}
RUNTIME = Path("/tmp/tvb-session-check")
HEADLESS_RUNTIME = Path("/tmp/tvb-session-check-headless")
INTERFACE = "org.gnome.desktop.interface"
DARK = {
    "gtk-theme": "'WhiteSur-Dark'",
    "icon-theme": "'WhiteSur-dark'",
    "cursor-theme": "'WhiteSur-cursors'",
    "color-scheme": "'prefer-dark'",
    "font-name": "'Inter 10'",
}
LIGHT = {
    "gtk-theme": "'WhiteSur-Light'",
    "icon-theme": "'WhiteSur-light'",
    "color-scheme": "'prefer-light'",
}
# autostart's programs, and how many of each; lxpolkit needs the system bus a container lacks
PANELS = {"waybar": 2, "swaybg": 1, "mako": 1, "swayidle": 1}
USER_WAYBAR = ".config/waybar"
# what autostart starts in the user manager, so the units a graphical session wants run with it
SESSION_TARGETS = ("tvb-desktop.target", "graphical-session.target")
# what the check needs beyond the session's own depends
TOOLS = ["dbus-daemon", "dbus-bin", "debconf-utils", "ffmpeg"]
SETTLE_S = 10
DRM = Path("/sys/class/drm")
# an ALSA card's name, by part, and the output's on the desk
SOUND_CARDS = {"hdmi": "HDMI", "codec": "Analog", "spdif": "S/PDIF"}
POLL_S = 0.5
# regular accounts, as Debian numbers them
FIRST_UID, LAST_UID = 1000, 60000
# a picture of the bar, the dock and the gradient: a flat or empty screen has a handful
MIN_COLOURS = 64
# what labwc keeps in the runtime directory while a client captures the screen
CAPTURED_FLAG = "tvb-screen-captured"
CASE_TIMEOUT = 300
BAR_PIXEL = "400,4 1x1"  # clear of the bar's text
REPORT_PREFIX = "session."
SCALE_OUTPUTS = Path("/usr/libexec/tvb-desktop/scale-outputs")
# a compositor on the GPU maps Mesa's driver; pixman maps neither
GPU_LIBRARIES = ("libgallium", "_dri.so")
IDLE_S = 30
# the whole session at rest: labwc, the bar, the dock and the daemons
IDLE_CPU_MAX = 10.0
# /proc/<pid>/stat after the command's closing parenthesis, counted from 0
UTIME_FIELD, STIME_FIELD = 11, 12
# of a clip's length, both its position at the end and the time it took
PLAYED_SHARE = 0.95
# of the frames a clip shows once playing, the share mpv may drop
DROP_MAX = 0.01
# going full screen drops a handful, and a 4K video changing to AFBC a second later: judged apart
WARMUP_S = 3.0
# measured linear, which a player may better in AFBC
ENGINE_SHARE = 0.9
# what tvb-va-driver's mpv.conf picks in a Wayland session
SHIPPED_HWDEC, SHIPPED_VO = "vaapi", "dmabuf-wayland"
# the decoder playbin builds, as tvb-va-driver ranks them: its own, or on meson GStreamer's V4L2
GST_DECODER = re.compile(r"\b(va|v4l2)[a-z0-9]*dec\d+\b")
MESON_DECODER = Path("/sys/bus/platform/drivers/meson-vdec")
MPP = Path("/dev/mpp_service")  # Rockchip's decoders
# one clip a codec: the decoder picked does not change with the size
GST_CLIPS = "*-1080p60.mp4"
# tvb-va-driver's link to the node its engines' VA driver opens
VA_DEVICE = "/dev/dri/va"
# each DRM device's atomic state, and a YUV buffer in it: a video the display shows itself
DRM_STATES = Path("/sys/kernel/debug/dri")
VIDEO_BUFFER = re.compile(r"format=((?:NV|P0|YU)\w\w).*\n\s*modifier=(0x[0-9a-f]+)")
# every dma-buf there is: a video's pictures, in no process's own memory
DMA_BUFS = Path("/sys/kernel/debug/dma_buf/bufinfo")
DMA_BUF_COUNT = re.compile(r"Total (\d+) objects")
# a play's pictures are all there by then; from there on a few come and go
BUFFERS_SETTLE_S, BUFFERS_WATCH_S = 10.0, 10.0
BUFFERS_MORE_MAX = 10
# 62 at most on the RK3528, the desktop's five among them; a leak may have met the driver's bound
BUFFERS_MAX = 100
# viz's root pass, which reads the others; a pass may come ahead of it now and then
ROOT_PASS, UNREAD_PASSES_MAX = 1, 10
PASSES_WATCH_S = 15
BROWSER_CLIPS = ("h264-1080p60", "hevc-2160p60", "vp9p2-1080p60")
TEN_BIT_BUFFERS = ("NV15", "P010", "YU10")
TEN_BIT_CLIP = re.compile(r"(hevc10|vp9p2)-")
# Arm's vendor code, 8, and its AFBC type, 0
AFBC_MODIFIER = re.compile(r"0x80[0-9a-f]{13}$")
# into the clip: past going full screen, short of the end
PLANE_SAMPLE_S = 5.0
# the picture of a video on a plane: flat quadrants, read a fifth in from its corners, where neither
# the cover over its middle nor the page's bar reaches
QUADRANTS = "quadrants.mkv"
QUADRANT_COLOURS: dict[Colour, tuple[float, float]] = {
    (255, 0, 0): (0.2, 0.2),
    (0, 255, 0): (0.8, 0.2),
    (0, 0, 255): (0.2, 0.8),
    (255, 255, 255): (0.8, 0.8),
}
BLACK: Colour = (0, 0, 0)
# a writeback may give full or limited range, a screen of any size scaled: still far from another's
COLOUR_TOLERANCE = 60
LIST_SCREENS = ["wlr-randr", "--json"]
PIXEL_FOR_PIXEL = "1"
PICTURE_SCALES = (PIXEL_FOR_PIXEL, "1.5")
WINDOWED, FULL_SCREEN = "--autofit=50%", "--fs"
COVER_COLOUR: Colour = (255, 0, 255)
COVER = ["fuzzel", "--dmenu", "--width=8", "--lines=3", "--prompt= ", "--background=ff00ffff"]
BESIDE_PX = 16
# windows, a layer or a page moving between planes
PICTURE_SETTLE_S = 2.0
WINDOW_COMMITS = 5
FORCED_PLANES = "WLR_DRM_FORCE_LIBLIFTOFF"
VIDEO_FORMATS = ("NV", "P0", "YU")
PLANE_BOX = re.compile(r"crtc-pos=(\d+)x(\d+)\+(\d+)\+(\d+)")
PAGE = """<!doctype html><style>body{margin:0;background:#000;overflow:hidden}
video{display:block;width:100vw;LAYOUT}
div{position:fixed;top:48%;width:100%;height:4%;background:rgba(0,0,0,.5);color:#fff}</style>
<video autoplay loop muted src="CLIP"></video><div>controls</div>"""
# whole, and with its top out of view, as a page scrolled: a browser may show only one of them
PAGE_LAYOUTS = {"page": "height:100vh;object-fit:contain", "page.cut": "margin-top:-9px"}
# a video no plane can show, which the browser draws: as the style asks, or on a canvas
# a block that blinks blue and green while the video's pictures change, and is red once they stand
PULSE_BLOCK = """<div style="position:fixed;left:0;top:40vh;width:10vw;height:20vh"></div><script>
const video = document.querySelector("video"), pulse = document.querySelector("div").style;
let pictures = 0, beat = 0;
(function count() { video.requestVideoFrameCallback(() => { pictures++; count(); }); })();
setInterval(() => {
  beat = 1 - beat;
  pulse.background = pictures ? ["#0000ff", "#00ff00"][beat] : "#ff0000";
  pictures = 0;
}, 500);
</script>"""
DRAWN_PAGE = """<!doctype html><style>body{margin:0;background:#404040;overflow:hidden}
video,canvas{position:absolute;left:20vw;top:calc(50vh - 16.875vw);width:60vw;height:33.75vw}</style>
<video autoplay loop muted src="CLIP" style="STYLE"></video>""" + PULSE_BLOCK
CANVAS = """<canvas width=960 height=540></canvas><script>
const picture = document.querySelector("canvas").getContext("2d");
(function draw() { picture.drawImage(video, 0, 0, 960, 540); requestAnimationFrame(draw); })();
</script>"""
DRAWN_STYLES = {
    "rotated": "transform:rotate(8deg)",
    "filtered": "filter:saturate(.9)",
    "half-opaque": "opacity:.5",
    "canvas": "visibility:hidden",
}
PAGE_GREY: Colour = (64, 64, 64)
# a video in a rounded box over a see-through group, which takes a pass of its own; the page is still
ROUNDED_PAGE = """<!doctype html><style>body{background:#404040;overflow:hidden}
div{position:fixed}#group{inset:60px;opacity:.8}#group div{inset:0;background:#246}
#group div+div{background:#f80;opacity:.5;will-change:opacity}
#film{left:30vw;top:20vh;width:40vw;border-radius:12px;overflow:hidden}
video{display:block;width:100%}</style><div id=group><div></div><div></div></div>
<div id=film><video autoplay loop muted src="CLIP"></video></div>"""
# YouTube's glow in full screen: two small canvases stretched behind the film, one fading in over the
# other in 15 steps a second, seen in the bars a wide film leaves
GLOW_PAGE = """<!doctype html><style>body{background:#000;overflow:hidden;cursor:none}
#glow,video{position:absolute;left:0;top:calc(50vh - 100vw/4.8);width:100vw;height:calc(100vw/2.4)}
#glow>div{position:relative;width:100%;height:100%;transform:scale(2)}
canvas{position:absolute;left:0;top:0;width:100%;height:100%}video{object-fit:cover}</style>
<div id=glow><div><canvas width=110 height=75></canvas><canvas width=110 height=75></canvas></div></div>
<video autoplay loop muted src="CLIP"></video><script>
const canvases=[...document.querySelectorAll('canvas')];let hue=0;
const step=()=>{const c=canvases.reverse()[0],g=c.getContext('2d');c.parentElement.append(c);
for(let x=0;x<7;x++){g.fillStyle=`hsl(${hue+=47} 70% 50%)`;g.fillRect(x*16,0,16,75)}
c.animate([{opacity:0},{opacity:1}],{duration:5000,easing:'steps(75)'})};
step();step();setInterval(step,5000)</script>"""
# in the trace's time, most of its 15 steps a second
GLOW_STEPS_MIN = 60
# a 10-bit grey ramp, black at the left to white at the right: read at so many places
RAMP = "hevc10-ramp.mkv"
RAMP_SPOTS = 32
# a picture, grey, a red band along its top and a blue one along its bottom, by its lines: 4K, and
# 1080p, whose coded picture has 8 more
BANDS = {2160: "hevc-2160p-bands.mkv", 1080: "hevc-1080p-bands.mkv"}
BAND_LINES = 32
UHD_LINES = 2160
# the quadrants in 4K, to be AFBC, a second key frame far off
QUADRANTS_4K = "hevc-2160p-quadrants.mkv"
# a grey a picture, eight in turn; the page's corner names the grey of the picture it sought
GREYS_4K = "hevc-2160p-greys.mp4"
STEPS = 30
STEP_S = 0.7
STEPS_PAGE = """<!doctype html><style>body{margin:0;background:#000;overflow:hidden}
video{display:block;width:100vw}#sought{position:fixed;left:0;top:0;width:64px;height:64px}</style>
<video muted preload=auto src="CLIP"></video><div id=sought></div><script>
const video = document.querySelector('video'), sought = document.getElementById('sought');
const once = name => new Promise(done => video.addEventListener(name, done, {once: true}));
const wait = ms => new Promise(done => setTimeout(done, ms));
(async () => {
  if (video.readyState < 3) await once('canplay');
  await video.play(); await wait(2000); video.pause();
  const pictures = Math.round(video.duration * 60);
  for (let step = 0; ; step++) {
    const picture = (step * 197 + 5) % (pictures - 2), seeked = once('seeked');
    sought.style.background = '#f00';
    video.currentTime = (picture + 0.5) / 60;
    await seeked; await wait(200);
    const grey = Math.round((8 + 26 * (picture % 8)) * 255 / 219);
    sought.style.background = `rgb(${grey},${grey},${grey})`;
    await wait(STEP_MS);
  }
})();</script>"""
# one stream that changes its depth at one size, its 10-bit parts mirrored
DEPTH_PARTS = {
    "upright-8bit.m4s": 'video/mp4; codecs="hvc1.1.6.L123.B0"',
    "mirrored-10bit.m4s": 'video/mp4; codecs="hvc1.2.4.L123.B0"',
}
DEPTH_PARTS_4K = {
    "upright-8bit-4k.m4s": 'video/mp4; codecs="hvc1.1.6.L153.B0"',
    "mirrored-10bit-4k.m4s": 'video/mp4; codecs="hvc1.2.4.L153.B0"',
}
DEPTH_CHANGES = ["8 bits", "10 bits", "8 bits", "10 bits", "8 bits"]
PART_S = 4
DEPTH_STYLES = {"page": "", "rotated": "transform:rotate(3deg)"}
DEPTH_PAGE = """<!doctype html><style>body{margin:0;background:#404040;overflow:hidden}
video{display:block;width:100vw;STYLE}</style><video autoplay muted></video><script>
const parts = PARTS.map(([type, data]) =>
  [type, Uint8Array.from(atob(data), (byte) => byte.charCodeAt(0))]);
const source = new MediaSource();
document.querySelector("video").src = URL.createObjectURL(source);
source.addEventListener("sourceopen", async () => {
  const buffer = source.addSourceBuffer(parts[0][0]);
  for (let i = 0; i < CHANGES; i++) {
    const [type, data] = parts[i % 2];
    buffer.changeType(type);
    buffer.timestampOffset = i * PART_S;
    buffer.appendBuffer(data);
    await new Promise((done) => (buffer.onupdateend = done));
  }
  source.endOfStream();
});
</script>"""
# labwc's word on what the planes show, where none takes a video in AFBC: the VA driver then has Chromium
# start its decoder anew, linear, and again in AFBC once labwc's next word has stood for 3 s
SHOWN_FILE, UNSEEN = "tvb-video-shown", "unseen\n"
# our Mesa's word there: the process it refused a picture, and the inode of that picture's buffer
REFUSED_FILE = "tvb-video-drawn"
REFUSED_EVERY_S = 0.01
LINEAR_SPELLS, LINEAR_SPELL_S = 6, 5.0
# seeks a tenth of a second apart, so that some meet a decoder being chosen, with rests between,
# through every change and a little after
SEEK_EVERY_MS = 110
SEEKS = int((LINEAR_SPELLS * LINEAR_SPELL_S + 3) * 1000 / SEEK_EVERY_MS)
# a browser's first start on a slow box
BROWSER_START_S = 30.0
SEEK_PAGE = (
    """<!doctype html><style>body{margin:0;background:#404040;overflow:hidden}
video{position:absolute;left:20vw;top:calc(50vh - 16.875vw);width:60vw;height:33.75vw}
</style>
<video autoplay loop muted src="CLIP"></video>"""
    + PULSE_BLOCK
    + """<script>
let seeks = 0;
setInterval(() => {
  if (++seeks < SEEKS && seeks % 25 < 12) video.currentTime = seeks % 8;
}, SEEK_EVERY_MS);
</script>"""
)
PULSE: dict[Colour, str] = {(0, 0, 255): "blue", (0, 255, 0): "green", (255, 0, 0): "red"}
MOVING = ("blue", "green")
PULSE_SPOT = (0.05, 0.5)
PULSE_OVER_S = 1.0  # the block tells no more of the pictures before
OFF_LINES_MAX = 2.0  # half of the 4 lines a decoder's AFBC picture starts down
GREY_TOLERANCE = 12  # a writeback's full range read as limited, and not yet the wallpaper
UNREAD_GREEN: Colour = (0, 138, 0)  # YUV of zeros: a picture the GPU was let read and could not
DRAWN_WIDTH = 0.6  # of the screen's
# the decoder starts anew at a key frame, two seconds apart in the clip
DRAWN_WITHIN_S = 6.0
# a decoder that writes AFBC gives way at the first picture its browser is refused, key frame or not
DRAWN_4K_WITHIN_S = 4.0
# an ordinary video in AFBC stays so: watched past the 3 s that a linear one waits to return
PLANE_WATCH_S = 8.0
CHROMIUM = ["chromium", "--ozone-platform=wayland", "--kiosk", "--no-first-run"]
CHROMIUM += ["--password-store=basic", "--autoplay-policy=no-user-gesture-required"]

Line = tuple[str, str]


def run(cmd: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    try:
        done = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=CASE_TIMEOUT
        )
    except subprocess.TimeoutExpired:
        return -1, "timed out"
    return done.returncode, done.stdout.decode(errors="replace")


def last_line(text: str) -> str:
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return lines[-1][:160] if lines else "no output"


def wait_for(ready: Callable[[], bool], timeout_s: float = SETTLE_S) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if ready():
            return True
        time.sleep(POLL_S)
    return ready()


def install(name: str) -> Iterator[Line]:
    debs = [
        next(iter(sorted(DEBS.glob(pattern))), None)
        for pattern in (f"tvb-{name}_*.deb", "whitesur-theme_*.deb", "tvb-va-driver_*.deb")
    ]
    missing = [p for p, deb in zip(("session", "whitesur-theme", "tvb-va-driver"), debs) if not deb]
    if missing:
        yield "install", f"failed: no {', '.join(missing)} in {DEBS}: build them first"
        return
    run(["apt-get", "update", "-qq"])
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    # the session's apps, as --install-recommends gives them; not its depends' recommends
    _, recommends = run(["dpkg-deb", "-f", str(debs[0]), "Recommends"])
    apps = [name.strip() for name in recommends.split(",") if name.strip()]
    rc, log = run(
        ["apt-get", "install", "-y", "-qq", "--no-install-recommends"]
        + [str(deb) for deb in debs if deb]
        + apps
        + TOOLS,
        env,
    )
    yield "install", "pass" if rc == 0 else f"failed: {last_line(log)}"
    # every box has a system bus, and waybar dies without one
    Path("/run/dbus").mkdir(exist_ok=True)
    run(["dbus-daemon", "--system", "--fork"])


def configs() -> Iterator[Line]:
    greeter = SHARE / "greeter"
    for path in (
        XDG_CONFIG / "rc.xml",
        XDG_CONFIG / "menu.xml",
        greeter / "rc.xml",
        greeter / "menu.xml",
    ):
        key = f"config.{'greeter.' if path.parent == greeter else ''}{path.name}"
        try:
            ElementTree.parse(path)
            yield key, "pass"
        except (OSError, ElementTree.ParseError) as error:
            yield key, f"failed: {error}"
    # a labwc started with nothing plugged in, the greeter's included
    for path in (XDG_CONFIG / "environment", greeter / "environment"):
        key = f"config.{'greeter.' if path.parent == greeter else ''}{path.name}"
        lines = path.read_text().splitlines() if path.exists() else []
        yield key, "pass" if NO_INPUT_DEVICES in lines else f"failed: no {NO_INPUT_DEVICES}"
    greeter = tomllib.loads((SHARE / "greetd.toml").read_text())["default_session"]["command"]
    absent = [path for path in re.findall(r"/[\w./-]+", greeter) if not Path(path).exists()]
    absent += [p for p in ("labwc", "gtkgreet") if not shutil.which(p)]
    yield "config.greetd", "pass" if not absent else f"failed: no {', '.join(absent)}"
    rc, log = run(
        ["mpv", "--no-config", "--include=/etc/mpv/mpv.conf", "--vo=null", "--ao=null"]
        + ["--frames=3", "av://lavfi:testsrc"]
    )
    yield "config.mpv", "pass" if rc == 0 else f"failed: {last_line(log)}"


def settings(env: dict[str, str], expected: dict[str, str], key: str) -> Line:
    wrong = []
    for name, value in expected.items():
        _, got = run(["gsettings", "get", INTERFACE, name], env)
        if got.strip() != value:
            wrong.append(f"{name} {got.strip()}")
    return key, "pass" if not wrong else f"failed: {'; '.join(wrong)}"


def running(name: str, user: str = "root") -> list[str]:
    """The program's processes, without the dead that wait for a parent to read their exit."""
    return run(["pgrep", "-u", user, "-r", "D,R,S", "-x", name])[1].split()


def counts(names: dict[str, int], user: str = "root") -> dict[str, int]:
    return {name: len(running(name, user)) for name in names}


class Session:
    """labwc headless on the CPU renderer, with its own session bus and runtime directory."""

    def __init__(self) -> None:
        RUNTIME.mkdir(mode=0o700, exist_ok=True)
        rc, printed = run(["dbus-daemon", "--session", "--fork", "--print-address", "--print-pid"])
        address, bus_pid = printed.strip().splitlines()[:2]
        self.bus_pid = int(bus_pid)
        self.env = dict(
            os.environ,
            XDG_RUNTIME_DIR=str(RUNTIME),
            DBUS_SESSION_BUS_ADDRESS=address,
            WLR_BACKENDS="headless",
            WLR_RENDERER="pixman",
            WLR_LIBINPUT_NO_DEVICES="1",
        )
        self.labwc = subprocess.Popen(
            ["labwc"], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
        )
        wait_for(lambda: any(RUNTIME.glob("wayland-*")))
        socket = next(iter(sorted(p.name for p in RUNTIME.glob("wayland-?"))), "wayland-0")
        self.env.update(WAYLAND_DISPLAY=socket, LABWC_PID=str(self.labwc.pid))

    def close(self) -> str:
        self.labwc.terminate()
        _, errors = self.labwc.communicate(timeout=CASE_TIMEOUT)
        # autostart's programs outlive labwc; nothing else on a box runs them as root
        for name in list(PANELS) + ["lxpolkit"]:
            run(["pkill", "-u", "root", "-x", name])
        os.kill(self.bus_pid, signal.SIGTERM)
        return errors.decode(errors="replace")


def panels() -> Line:
    wait_for(lambda: counts(PANELS) == PANELS)
    got = counts(PANELS)
    wrong = [f"{name} {got[name]} of {n}" for name, n in PANELS.items() if got[name] != n]
    return "headless.autostart", "pass" if not wrong else f"failed: {'; '.join(wrong)}"


def bar_is_light(session: Session) -> bool:
    """The brightness of a pixel of the bar, clear of its text."""
    grim = ["grim", "-t", "ppm", "-g", BAR_PIXEL, "-"]
    shot = subprocess.run(grim, env=session.env, capture_output=True, timeout=CASE_TIMEOUT)
    return len(shot.stdout) > 3 and sum(shot.stdout[-3:]) / 3 > 128


def dock_pid() -> str:
    """The dock's, which outlives a switch of colours; the bar starts anew."""
    return run(["pgrep", "-u", "root", "-r", "D,R,S", "-f", "^waybar -c .*/dock.jsonc"])[1].strip()


def restyled(session: Session, dock: str, light: bool) -> str:
    wait_for(lambda: len(running("waybar")) == PANELS["waybar"] and bar_is_light(session) == light)
    if not dock or dock_pid() != dock:
        return "failed: the dock started anew"
    if len(running("waybar")) != PANELS["waybar"]:
        return "failed: no bar and dock, one each"
    return "pass" if bar_is_light(session) == light else "failed: the bar kept its colours"


def appearance(session: Session) -> Iterator[Line]:
    override = Path.home() / ".config/labwc/themerc-override"
    dock = dock_pid()
    rc, log = run(["tvb-appearance", "light"], session.env)
    if rc != 0:
        yield "appearance.light", f"failed: {last_line(log)}"
        return
    yield settings(session.env, LIGHT, "appearance.light")
    yield "appearance.light.labwc", "pass" if override.exists() else "failed: no themerc-override"
    yield "appearance.light.panels", restyled(session, dock, light=True)
    run(["tvb-appearance", "dark"], session.env)
    yield settings(session.env, DARK, "appearance.dark")
    yield "appearance.dark.labwc", "failed: themerc-override left" if override.exists() else "pass"
    yield "appearance.dark.panels", restyled(session, dock, light=False)


def scale(session: Session) -> Line:
    rc, log = run(["wlr-randr"], session.env)
    scaled = "Scale: 1.000000" in log
    return "headless.scale", "pass" if rc == 0 and scaled else f"failed: {last_line(log)}"


def colours_of_ppm(data: bytes) -> int:
    """Distinct colours in a binary P6 picture, every 16th pixel."""
    header, _, rest = data.partition(b"\n255\n")
    width, height = (int(n) for n in header.split()[1:3])
    pixels = rest[: width * height * 3]
    return len({pixels[i : i + 3] for i in range(0, len(pixels), 3 * 16)})


def screenshot(session: Session) -> Line:
    """Retaken until the panels have drawn: their processes start before their first frame."""
    shot = RUNTIME / "shot.ppm"
    log = ""
    colours = 0

    def drawn() -> bool:
        nonlocal log, colours
        rc, log = run(["grim", "-t", "ppm", str(shot)], session.env)
        colours = colours_of_ppm(shot.read_bytes()) if rc == 0 and shot.exists() else 0
        return colours >= MIN_COLOURS

    if wait_for(drawn):
        return "headless.screenshot", f"pass: {colours} colours"
    if not shot.exists():
        return "headless.screenshot", f"failed: {last_line(log)}"
    return "headless.screenshot", f"failed: {colours} colours"


def capture_flag(session: Session) -> Line:
    """The flag a capture raises, gone again once captures stop."""
    labwc = shutil.which("labwc")
    if not labwc or CAPTURED_FLAG.encode() not in Path(labwc).read_bytes():
        return "headless.capture-flag", "skipped: this labwc marks no capture"
    flag = RUNTIME / CAPTURED_FLAG
    rc, log = run(["grim", "-t", "ppm", str(RUNTIME / "capture.ppm")], session.env)
    if rc != 0:
        return "headless.capture-flag", f"failed: {last_line(log)}"
    if not flag.exists():
        return "headless.capture-flag", "failed: no flag after a capture"
    captured = time.monotonic()
    if not wait_for(lambda: not flag.exists()):
        return "headless.capture-flag", f"failed: the flag still there {SETTLE_S} s after"
    return "headless.capture-flag", f"pass: cleared {time.monotonic() - captured:.1f} s after"


class Live:
    """The session a user logged into: its labwc, and the environment its clients get."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.user = Path(f"/proc/{pid}").owner()
        environ = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
        found = dict(e.decode().split("=", 1) for e in environ if b"=" in e)
        runtime = Path(found.get("XDG_RUNTIME_DIR", ""))
        socket = next(iter(sorted(p.name for p in runtime.glob("wayland-?"))), "")
        self.display = runtime / socket
        self.env = {
            "XDG_RUNTIME_DIR": str(runtime),
            "WAYLAND_DISPLAY": socket,
            "DBUS_SESSION_BUS_ADDRESS": found.get("DBUS_SESSION_BUS_ADDRESS", ""),
            "HOME": f"/home/{self.user}",
            "LABWC_PID": str(pid),
        }
        # GStreamer's decoders as the session chose them: tvb-va-driver's, or not on meson
        self.env |= {k: v for k, v in found.items() if k.startswith("GST_")}
        self.forces_planes = FORCED_PLANES in found

    def command(self, cmd: list[str]) -> list[str]:
        """The program in the session's control group, as the dock starts one: a thread's nice
        counts only within its group."""
        group = Path(f"/proc/{self.pid}/cgroup").read_text().strip().removeprefix("0::")
        join = f'echo $$ >/sys/fs/cgroup{group}/cgroup.procs && exec "$@"'
        settings = [f"{k}={v}" for k, v in self.env.items()]
        as_user = ["runuser", "-u", self.user, "--", "env", *settings]
        return ["sh", "-c", join, "sh", *as_user, *cmd]

    def run(self, cmd: list[str]) -> tuple[int, str]:
        return run(self.command(cmd))

    @contextmanager
    def running(self, cmd: list[str]) -> Iterator[None]:
        """The program, in the session for as long as the block runs."""
        quiet = subprocess.DEVNULL
        process = subprocess.Popen(
            self.command(cmd), stdin=quiet, stdout=quiet, stderr=quiet, start_new_session=True
        )
        try:
            yield
        finally:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=SETTLE_S)


def logged_in() -> Live | None:
    _, listing = run(["pgrep", "-x", "labwc"])
    users = [int(pid) for pid in listing.split() if Path(f"/proc/{pid}").owner() != "root"]
    return Live(users[0]) if users else None


def scale_outputs() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("scale_outputs", str(SCALE_OUTPUTS))
    spec = importlib.util.spec_from_loader("scale_outputs", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def live_scale(live: Live) -> Line:
    rc, listing = live.run(LIST_SCREENS)
    if rc != 0:
        return "live.scale", f"failed: {last_line(listing)}"
    rule = scale_outputs()
    heads = json.loads(listing)
    wrong = [
        f"{output.name} {head['scale']}, not {output.scale()}"
        for head in heads
        for output, _ in rule.enabled_outputs([head])
        if head["scale"] != output.scale()
    ]
    return "live.scale", "pass" if not wrong else f"failed: {'; '.join(wrong)}"


def live_session_targets(live: Live) -> Line:
    _, states = live.run(["systemctl", "--user", "is-active", *SESSION_TARGETS])
    found = ", ".join(f"{t} {s}" for t, s in zip(SESSION_TARGETS, states.split()))
    active = states.split() == ["active"] * len(SESSION_TARGETS)
    return "live.session-targets", f"pass: {found}" if active else f"failed: {found or states}"


def live_renderer(live: Live) -> Line:
    maps = Path(f"/proc/{live.pid}/maps").read_text()
    on_gpu = any(library in maps for library in GPU_LIBRARIES)
    return "live.renderer", "pass: the GPU" if on_gpu else "failed: no GPU driver mapped"


def cpu_ticks(user: str) -> int:
    total = 0
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            if stat.parent.owner() != user:
                continue
            fields = stat.read_text().rsplit(")", 1)[1].split()
        except (OSError, KeyError):
            continue
        total += int(fields[UTIME_FIELD]) + int(fields[STIME_FIELD])
    return total


def live_idle(live: Live) -> Line:
    before = cpu_ticks(live.user)
    time.sleep(IDLE_S)
    used = (cpu_ticks(live.user) - before) / os.sysconf("SC_CLK_TCK") / IDLE_S * 100
    meminfo = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    in_use = (int(meminfo["MemTotal"].split()[0]) - int(meminfo["MemAvailable"].split()[0])) // 1024
    verdict = "pass" if used <= IDLE_CPU_MAX else "failed"
    return "live.idle", f"{verdict}: {used:.1f} % of a core over {IDLE_S} s, {in_use} MiB in use"


def decode_rates(live: Live, clip: Path) -> tuple[float, float] | None:
    """The clip's frame rate, and the rate the engine decodes it at with nothing shown."""
    decode = ["ffmpeg", "-nostdin", "-hwaccel", "vaapi", "-hwaccel_device", VA_DEVICE]
    decode += ["-hwaccel_output_format", "vaapi", "-i", str(clip), "-f", "null", "-"]
    _, log = live.run(decode)
    clip_rate = re.search(r"([0-9.]+) fps,", log)
    decoded = re.findall(r"fps=\s*([0-9.]+)", log)
    if clip_rate is None or not decoded:
        return None
    return float(clip_rate.group(1)), float(decoded[-1])


class Shown(NamedTuple):
    """How the screen gets a video: from a display plane, in a DRM format, or by the GPU."""

    drm_format: str = ""
    compressed: bool = False

    def __str__(self) -> str:
        if not self.drm_format:
            return "composited"
        return f"on a plane as {self.drm_format}{' in AFBC' if self.compressed else ''}"


def video_shown() -> Shown:
    for state in DRM_STATES.glob("*/state"):
        if video := VIDEO_BUFFER.search(state.read_text()):
            return Shown(video[1], bool(AFBC_MODIFIER.match(video[2])))
    return Shown()


def narrowed(clip: Path, shown: Shown) -> bool:
    """A 10-bit video on a plane in 8 bits, though its decoder writes 10, as meson's does not."""
    ten_bit = TEN_BIT_CLIP.match(clip.name) and not MESON_DECODER.exists()
    return bool(ten_bit and shown.drm_format and shown.drm_format not in TEN_BIT_BUFFERS)


def drops_before(samples: list[tuple[float, int]], end: float) -> int:
    """Frames dropped up to a position: mpv counts from 0 again when its decoder starts anew."""
    total = previous = 0
    for position, count in samples:
        if position > end:
            break
        total += count - previous if count >= previous else count
        previous = count
    return total


def live_playback(live: Live, clip: Path, where: str) -> Line:
    """Played to its end in real time where the engine keeps up; frames dropped once playing,
    judged; those dropped while going full screen, reported."""
    key = f"{where}.playback.{clip.stem}"
    rates = decode_rates(live, clip)
    if rates is None:
        return key, "failed: ffmpeg decoded nothing through VA"
    clip_rate, decoded = rates
    if decoded < clip_rate * ENGINE_SHARE:
        return key, f"skipped: the engine decodes {decoded:.0f} fps of the clip's {clip_rate:.0f}"
    status = "STATUS ${=time-pos} ${hwdec-current} ${estimated-frame-count} ${frame-drop-count}"
    status += " ${=duration} ${current-vo}"
    seen: list[Shown] = []
    sampler = threading.Timer(PLANE_SAMPLE_S, lambda: seen.append(video_shown()))
    started = time.monotonic()
    sampler.start()
    rc, log = live.run(["mpv", "--fs", "--ao=null", f"--term-status-msg={status}", str(clip)])
    wall = time.monotonic() - started
    sampler.cancel()
    samples = [
        line.split()[1:]
        for line in log.replace("\r", "\n").splitlines()
        if line.startswith("STATUS ") and len(line.split()) == 7
    ]
    if rc != 0 or not samples:
        return key, f"failed: {last_line(log)}"
    position, hwdec, frames, dropped, duration, vo = samples[-1]
    if hwdec != SHIPPED_HWDEC:
        return key, f"failed: decoded by {hwdec}, not {SHIPPED_HWDEC}"
    if vo != SHIPPED_VO:
        return key, f"failed: shown by {vo}, not {SHIPPED_VO}"
    length = float(duration) * PLAYED_SHARE
    if float(position) < length or wall < length:
        return (
            key,
            f"failed: played {float(position):.1f} of {float(duration):.1f} s in {wall:.1f} s",
        )
    drops = [(float(s[0]), int(s[3])) for s in samples]
    warm = drops_before(drops, WARMUP_S)
    steady = drops_before(drops, float(position)) - warm
    fluent = steady <= int(frames) * DROP_MAX
    verdict = "pass" if fluent and not (seen and narrowed(clip, seen[0])) else "failed"
    shown = f"{steady} of {frames} dropped, {warm} going full screen"
    shown += f", {seen[0]}" if seen else ", ended before it was looked at"
    return key, f"{verdict}: {shown}, the engine at {decoded:.0f} fps"


class VideoPlane(NamedTuple):
    name: str
    width: int
    height: int
    x: int
    y: int
    zpos: int
    # the lowest of the others': the desktop's
    desktop_zpos: int

    def stacked(self) -> str:
        return "under the desktop" if self.zpos < self.desktop_zpos else "over the desktop"

    def spot(self, across: float, down: float) -> tuple[int, int]:
        return self.x + int(self.width * across), self.y + int(self.height * down)


def video_plane(state: str) -> VideoPlane | None:
    """The plane a video is on, in a DRM device's atomic state."""
    video, others = None, []
    for block in re.split(r"(?m)^plane\[\d+\]: ", state.split("\ncrtc[")[0])[1:]:
        shown = re.search(r"format=(\S+)", block)
        box = PLANE_BOX.search(block)
        zpos = re.search(r"normalized-zpos=(\d+)", block)
        if "crtc=(null)" in block or not (shown and box and zpos):
            continue
        if shown[1].startswith(VIDEO_FORMATS):
            width, height, x, y = (int(n) for n in box.groups())
            video = VideoPlane(block.splitlines()[0], width, height, x, y, int(zpos[1]), 0)
        else:
            others.append(int(zpos[1]))
    return video._replace(desktop_zpos=min(others, default=0)) if video else None


def shown_plane() -> VideoPlane | None:
    planes = (video_plane(state.read_text()) for state in DRM_STATES.glob("*/state"))
    return next((plane for plane in planes if plane), None)


def near(got: Colour, wanted: Colour, tolerance: int = COLOUR_TOLERANCE) -> bool:
    return all(abs(a - b) <= tolerance for a, b in zip(got, wanted))


def wrong_colours(
    picture: Capture, plane: VideoPlane, desktop: Capture | None, covered: bool
) -> list[str]:
    """What the screen shows other than it should: the video's quadrants, the cover over its middle,
    and beside it the desktop as it was before, or a full screen's black."""
    wanted = {plane.spot(*share): colour for colour, share in QUADRANT_COLOURS.items()}
    if covered:
        wanted[picture.screen[0] // 2, picture.screen[1] // 2] = COVER_COLOUR
    if desktop and plane.x >= BESIDE_PX:
        beside = (plane.x - BESIDE_PX, plane.y + plane.height // 2)
        wanted[beside] = desktop.colour(*beside)
    if not desktop and plane.y >= BESIDE_PX:
        wanted[plane.x + plane.width // 2, plane.y - BESIDE_PX] = BLACK
    return [
        f"{picture.colour(x, y)} at {x},{y}, not {colour}"
        for (x, y), colour in wanted.items()
        if not near(picture.colour(x, y), colour)
    ]


def picture_verdict(live: Live, desktop: Capture | None, covered: bool) -> str:
    time.sleep(PICTURE_SETTLE_S)
    plane = shown_plane()
    picture = capture(live.display)
    if plane is None or picture is None:
        return "failed: the video is not on a plane"
    if shown_plane() != plane:
        return f"failed: the video left {plane.name} while it was read"
    where = f"{plane.width}x{plane.height} on {plane.name}, {plane.stacked()}"
    wrong = wrong_colours(picture, plane, desktop, covered)
    return f"failed: {where}: {'; '.join(wrong)}" if wrong else f"pass: {where}"


def ramp_picture(live: Live, clip: Path) -> Line:
    """A 10-bit video reaches its plane in 10 bits where its decoder writes them, its greys right."""
    key = "live.picture.ten-bit"
    with live.running(["mpv", "--fs", "--loop", "--ao=null", str(clip)]):
        wait_for(lambda: bool(video_shown().drm_format) and not narrowed(clip, video_shown()))
        time.sleep(PICTURE_SETTLE_S)
        plane, shown, picture = shown_plane(), video_shown(), capture(live.display)
    if plane is None or picture is None:
        return key, "failed: the video is not on a plane"
    if narrowed(clip, shown):
        return key, f"failed: {shown}, narrowed to 8 bits"
    shares = [(n + 0.5) / RAMP_SPOTS for n in range(RAMP_SPOTS)]
    greys = {share: round(255 * share) for share in shares}
    got = {share: picture.colour(*plane.spot(share, 0.5)) for share in shares}
    wrong = [
        f"{got[share]} for {grey}"
        for share, grey in greys.items()
        if not near(got[share], (grey, grey, grey), GREY_TOLERANCE)
    ]
    if wrong:
        return key, f"failed: {shown}, {len(wrong)} of {RAMP_SPOTS} greys wrong: {wrong[0]}"
    return key, f"pass: {shown}, {RAMP_SPOTS} greys right"


def lines_off(picture: Capture, plane: VideoPlane, lines: int) -> list[float]:
    """How many of its own lines low the video's two band borders are shown, by luma: a capture has
    half as many rows of colour, and fewer rows than a screen its writeback refuses."""
    x, _ = plane.spot(0.5, 0)
    screen_rows = plane.height / lines
    bands = {BAND_LINES // 2: (255, 0, 0), lines - BAND_LINES // 2: (0, 0, 255)}
    if not all(
        near(picture.colour(x, plane.y + int(line * screen_rows)), colour)
        for line, colour in bands.items()
    ):
        return []
    luma = picture.luma(x)
    captured = len(luma) / picture.screen[1]
    return [
        border_off(luma, (plane.y + border * screen_rows) * captured, screen_rows * captured)
        for border in (BAND_LINES, lines - BAND_LINES)
    ]


def border_off(luma: bytes, wanted: float, rows_a_line: float) -> float:
    """How many lines below its row a border is, by the share each row has of either side."""
    reach = BAND_LINES // 2 * rows_a_line
    start, end = round(wanted - reach), round(wanted + reach)
    above, below = luma[start], luma[end - 1]
    if above == below:
        return math.inf
    rows_above = sum((row - below) / (above - below) for row in luma[start:end])
    return (start + rows_above - wanted) / rows_a_line


def lines_verdict(live: Live, lines: int) -> str:
    """Only an AFBC picture begins lower than its buffer: a linear 4K one proves nothing where MPP
    decodes. A 1080p one may be either."""
    wait_for(lambda: video_shown().compressed if lines == UHD_LINES else shown_plane() is not None)
    time.sleep(PICTURE_SETTLE_S)
    plane, shown, picture = shown_plane(), video_shown(), capture(live.display)
    if plane is None or picture is None:
        return "failed: the video is not on a plane"
    off = lines_off(picture, plane, lines)
    if not off:
        return f"failed: {shown}, a band is not in sight"
    in_place = max(abs(lines) for lines in off) < OFF_LINES_MAX
    proves = shown.compressed or lines != UHD_LINES or not MPP.exists()
    verdict = "pass" if in_place and proves else "failed"
    return f"{verdict}: {shown}, its borders {off[0]:+.1f} and {off[1]:+.1f} lines off"


def lines_pictures(live: Live, clips: Path) -> Iterator[Line]:
    """A picture is shown from its first line to its last, wherever its decoder begins it."""
    page = PAGE.replace("LAYOUT", PAGE_LAYOUTS["page"])
    for lines, name in BANDS.items():
        clip = clips / name
        with live.running(["mpv", "--fs", "--loop", "--ao=null", str(clip)]):
            yield f"live.picture.lines.{lines}p", lines_verdict(live, lines)
        with browser_page(live, page.replace("CLIP", clip.as_uri())):
            yield f"live.picture.page.lines.{lines}p", lines_verdict(live, lines)


def mpv_pictures(live: Live, clip: Path, scale: str) -> Iterator[Line]:
    desktop = capture(live.display)
    for layout, option in (("window", WINDOWED), ("full", FULL_SCREEN)):
        key = f"live.picture.scale-{scale}.{layout}"
        beside = desktop if option == WINDOWED else None
        with live.running(["mpv", option, "--loop", "--ao=null", str(clip)]):
            wait_for(lambda: shown_plane() is not None)
            yield key, picture_verdict(live, beside, covered=False)
            with live.running(COVER):
                yield f"{key}.covered", picture_verdict(live, beside, covered=True)


@contextmanager
def browser_page(live: Live, html: str, flags: Sequence[str] = ()) -> Iterator[None]:
    """A page of its own in Chromium, full screen, on a new profile."""
    with tempfile.TemporaryDirectory(prefix="tvb-picture.", dir="/var/tmp") as home:
        page = Path(home) / "page.html"
        page.write_text(html)
        run(["chown", "-R", live.user, home])
        with live.running([*CHROMIUM, *flags, f"--user-data-dir={home}/profile", page.as_uri()]):
            yield


def page_picture(live: Live, clip: Path, name: str, layout: str) -> Line:
    """A page that draws over its own video, as a player's controls do."""
    page = PAGE.replace("CLIP", clip.as_uri()).replace("LAYOUT", layout)
    with browser_page(live, page):
        wait_for(lambda: shown_plane() is not None)
        return f"live.picture.scale-1.{name}", picture_verdict(live, None, covered=False)


def browser_pictures(live: Live, clip: Path) -> Iterator[Line]:
    if not shutil.which(CHROMIUM[0]):
        yield "live.picture.scale-1.page", "skipped: no Chromium"
        return
    for name, layout in PAGE_LAYOUTS.items():
        yield page_picture(live, clip, name, layout)
    for name, style in DRAWN_STYLES.items():
        yield drawn_picture(live, clip, name, style, f"live.picture.scale-1.{name}")


def depth_shown(picture: Capture) -> str:
    """Which part of the stream the screen shows, by where its quadrants are."""
    width, height = picture.screen
    seen: list[Colour] = []
    for part, mirrored in (("8 bits", False), ("10 bits", True)):
        spots = [(1 - x if mirrored else x, y) for x, y in QUADRANT_COLOURS.values()]
        seen = [picture.colour(int(width * x), int(height * y)) for x, y in spots]
        if all(near(got, wanted) for got, wanted in zip(seen, QUADRANT_COLOURS)):
            return part
    return f"neither: {seen}"


def depth_change(live: Live, clips: Path, parts_of: dict[str, str], name: str, style: str) -> Line:
    """A stream goes to 10 bits and back at one size: no picture of another part comes back in the
    frames the browser keeps across the change."""
    key = f"live.picture.depth-change.{name}"
    parts = [
        [kind, base64.b64encode((clips / part).read_bytes()).decode()]
        for part, kind in parts_of.items()
    ]
    page = DEPTH_PAGE.replace("STYLE", style).replace("PARTS", json.dumps(parts))
    page = page.replace("CHANGES", str(len(DEPTH_CHANGES))).replace("PART_S", str(PART_S))
    shown: list[str] = []
    with browser_page(live, page):
        started = wait_for(
            lambda: (seen := capture(live.display)) is not None and "bits" in depth_shown(seen)
        )
        if not started:
            return key, "failed: the stream never showed"
        # a box may play the 10-bit parts slower than they last
        give_up = time.monotonic() + 2 * PART_S * len(DEPTH_CHANGES)
        changed = time.monotonic()
        while time.monotonic() < give_up and (
            len(shown) < len(DEPTH_CHANGES) or time.monotonic() - changed < PICTURE_SETTLE_S
        ):
            picture = capture(live.display)
            if picture and (part := depth_shown(picture)) != (shown[-1] if shown else ""):
                shown.append(part)
                changed = time.monotonic()
    verdict = "pass" if shown == DEPTH_CHANGES else "failed"
    return key, f"{verdict}: {', then '.join(shown)}"


def pulse_seen(live: Live) -> str:
    picture = capture(live.display)
    if picture is None:
        return "nothing"
    got = picture.colour(*(int(size * at) for size, at in zip(picture.screen, PULSE_SPOT)))
    return next((name for colour, name in PULSE.items() if near(got, colour)), "nothing")


def layout_change_under_seeks(live: Live, clip: Path) -> Line:
    """Seeks while the browser changes decoders for another layout: its page still answers and its
    video still moves, both told by a pulse the page draws."""
    key = "live.picture.seek-at-layout-change"
    shown = live.display.parent / SHOWN_FILE
    page = SEEK_PAGE.replace("CLIP", clip.as_uri()).replace("SEEKS", str(SEEKS))
    with browser_page(live, page.replace("SEEK_EVERY_MS", str(SEEK_EVERY_MS))):
        if not wait_for(lambda: pulse_seen(live) in MOVING, BROWSER_START_S):
            return key, "failed: the video never played"
        for _ in range(LINEAR_SPELLS):
            shown.write_text(UNSEEN)
            time.sleep(LINEAR_SPELL_S)
        time.sleep(SETTLE_S / 2)
        end = time.monotonic() + SETTLE_S / 2
        seen = set[str]()
        while time.monotonic() < end:
            seen.add(pulse_seen(live))
    if seen != set(MOVING):
        what = "its video stands" if "red" in seen else "the page answers no more"
        return key, f"failed: after {LINEAR_SPELLS} spells in linear {what}"
    return key, f"pass: {LINEAR_SPELLS} spells in linear, the page answers and its video moves"


def as_drawn(name: str, colour: Colour) -> Colour:
    """The colour over the page's grey, through the style's opacity."""
    share = 0.5 if name == "half-opaque" else 1.0
    red, green, blue = (
        round(part * share + grey * (1 - share)) for part, grey in zip(colour, PAGE_GREY)
    )
    return red, green, blue


def is_unread(name: str, got: Colour) -> bool:
    return near(got, as_drawn(name, UNREAD_GREEN), GREY_TOLERANCE)


def drawn_colours(name: str, screen: tuple[int, int]) -> dict[tuple[int, int], Colour]:
    """A drawn video's quadrants on the screen, half way out from its middle, turned or not."""
    width = screen[0] * DRAWN_WIDTH
    height = width * 9 / 16
    left, top = (screen[0] - width) / 2, (screen[1] - height) / 2
    colours = {}
    for colour, (across, down) in QUADRANT_COLOURS.items():
        half_out = ((across + 0.5) / 2, (down + 0.5) / 2)
        spot = (int(left + width * half_out[0]), int(top + height * half_out[1]))
        colours[spot] = as_drawn(name, colour)
    return colours


def drawn_picture(
    live: Live, clip: Path, name: str, style: str, key: str, within_s: float = DRAWN_WITHIN_S
) -> Line:
    """A video the browser draws with the GPU, which cannot read a decoder's AFBC."""

    def wrong() -> list[Colour]:
        picture = capture(live.display)
        if picture is None:
            return [BLACK]
        spots = drawn_colours(name, picture.screen).items()
        seen = [(picture.colour(x, y), wanted) for (x, y), wanted in spots]
        return [got for got, wanted in seen if not near(got, wanted)]

    def page_shown() -> bool:
        picture = capture(live.display)
        return picture is not None and near(
            picture.colour(BESIDE_PX, BESIDE_PX), PAGE_GREY, GREY_TOLERANCE
        )

    def moves() -> bool:
        return pulse_seen(live) in MOVING

    page = DRAWN_PAGE.replace("STYLE", style) + (CANVAS if name == "canvas" else "")
    with browser_page(live, page.replace("CLIP", clip.as_uri())):
        if not wait_for(page_shown):
            return key, "failed: the page never showed"
        shown = time.monotonic()
        while (seen := wrong()) and time.monotonic() - shown < within_s:
            if any(is_unread(name, got) for got in seen):
                return key, f"failed: {seen}, a picture the GPU cannot read"
            time.sleep(POLL_S)
        after = time.monotonic() - shown
        if seen:
            return key, f"failed: {seen} after {after:.1f} s"
        time.sleep(PULSE_OVER_S)
        if not wait_for(moves, PICTURE_SETTLE_S):
            return key, f"failed: right after {after:.1f} s, then the video stands"
        if seen := wrong():
            return key, f"failed: right after {after:.1f} s, then {seen}"
        return key, f"pass: right and moving after {after:.1f} s"


def grey_step(colour: Colour) -> int | None:
    """Which of the clip's eight greys, 26 of its luma apart; none for a colour."""
    red, green, blue = colour
    if max(red, blue) - min(red, blue) > GREY_TOLERANCE or abs(red - green) > 2 * GREY_TOLERANCE:
        return None
    return round((green * 219 / 255 - 8) / 26)


def sought_4k(live: Live, clip: Path) -> Line:
    """A paused 4K video shows the picture sought, not one its buffer held before."""
    key = "live.picture.4k.sought"
    page = STEPS_PAGE.replace("CLIP", clip.as_uri()).replace("STEP_MS", str(int(STEP_S * 1000)))
    right, wrong = 0, list[str]()
    last: int | None = None
    with browser_page(live, page):
        if not wait_for(lambda: bool(video_shown().drm_format), BROWSER_START_S):
            return key, "failed: never on a plane"
        end = time.monotonic() + STEPS * 2 * STEP_S + SETTLE_S
        while right + len(wrong) < STEPS and time.monotonic() < end:
            time.sleep(POLL_S / 2)
            picture = capture(live.display)
            sought = grey_step(picture.colour(BESIDE_PX, BESIDE_PX)) if picture else None
            if picture is None or sought is None or sought == last:
                continue
            last = sought
            got = grey_step(picture.colour(picture.screen[0] // 2, picture.screen[1] // 2))
            if got == sought:
                right += 1
            else:
                wrong.append(f"{got} for {sought}")
    if right + len(wrong) < STEPS:
        return key, f"failed: {right + len(wrong)} of {STEPS} seeks came"
    if wrong:
        return key, f"failed: {len(wrong)} of {STEPS} seeks show another picture: {wrong[:4]}"
    return key, f"pass: {STEPS} seeks, each its own picture"


def ordinary_4k(live: Live, clip: Path) -> Line:
    """A 4K video as most pages show it: on its plane in AFBC from its first picture there on."""
    key = "live.picture.4k.ordinary"
    if MESON_DECODER.is_dir():
        return key, "skipped: a browser gets no compressed pictures on this box"
    with browser_page(live, PAGE.replace("CLIP", clip.as_uri()).replace("LAYOUT", "")):
        if not wait_for(lambda: bool(video_shown().drm_format), BROWSER_START_S):
            return key, "failed: never on a plane"
        end = time.monotonic() + PLANE_WATCH_S
        while (shown := video_shown()).compressed and time.monotonic() < end:
            time.sleep(POLL_S)
    if not shown.compressed:
        return key, f"failed: {shown}"
    return key, f"pass: {shown} for {PLANE_WATCH_S:.0f} s"


def refuse_another_picture(live: Live) -> None:
    """As Mesa tells the browser's decoders that it refused a picture, here none of theirs."""
    for command in Path("/proc").glob("[0-9]*/cmdline"):
        with suppress(OSError):
            if b"--type=gpu-process" in command.read_bytes():
                # no buffer's inode, and a refusal just now to a driver that reads a time there
                now_ms = time.monotonic_ns() // 1_000_000
                word = f"{command.parent.name} {now_ms}\n"
                (live.display.parent / REFUSED_FILE).write_text(word)


def ordinary_beside_a_refused(live: Live, clip: Path) -> Line:
    """A 4K video starts as another one of the browser is refused to its GPU, as a page's player
    before it: its decoder is not restarted, which before its first picture ends in software."""
    key = "live.picture.4k.beside-a-refused"
    if MESON_DECODER.is_dir():
        return key, "skipped: a browser gets no compressed pictures on this box"
    try:
        with browser_page(live, PAGE.replace("CLIP", clip.as_uri()).replace("LAYOUT", "")):
            give_up = time.monotonic() + BROWSER_START_S
            while not (shown := video_shown()).drm_format and time.monotonic() < give_up:
                refuse_another_picture(live)
                time.sleep(REFUSED_EVERY_S)
    finally:
        (live.display.parent / REFUSED_FILE).unlink(missing_ok=True)
    return key, f"{'pass' if shown.compressed else 'failed'}: {shown}"


@contextmanager
def rescaling(live: Live) -> Iterator[Callable[[str], None]]:
    """Sets the screens' scale, back to each one's own in the end."""
    own = {head["name"]: str(head["scale"]) for head in json.loads(live.run(LIST_SCREENS)[1])}

    def rescale(scales: dict[str, str]) -> None:
        for name, scale in scales.items():
            live.run(["wlr-randr", "--output", name, "--scale", scale])
        time.sleep(PICTURE_SETTLE_S)

    try:
        yield lambda scale: rescale(dict.fromkeys(own, scale))
    finally:
        rescale(own)


def live_picture(live: Live, clips: Path) -> Iterator[Line]:
    """A video on a display plane, as the display blends it with the desktop: read by its writeback,
    since a flip or a frame counted says nothing of what is seen."""
    key = "live.picture"
    if not live.forces_planes:
        yield key, "skipped: this session puts no video on a plane"
        return
    if not any(p.read_text().strip() == "connected" for p in DRM.glob("card*-HDMI-*/status")):
        yield key, "not run: no screen is connected"
        return
    try:
        if capture(live.display) is None:
            yield key, "skipped: this display has no writeback"
            return
    except Refused as sizes:
        yield key, f"skipped: the writeback takes none of {sizes}"
        return
    with rescaling(live) as rescale:
        for scale in PICTURE_SCALES:
            rescale(scale)
            yield from mpv_pictures(live, clips / QUADRANTS, scale)
            if scale == PIXEL_FOR_PIXEL:
                yield ramp_picture(live, clips / RAMP)
                yield from lines_pictures(live, clips)
                yield from browser_pictures(live, clips / QUADRANTS)
                for name, style in DEPTH_STYLES.items():
                    yield depth_change(live, clips, DEPTH_PARTS, name, style)
                yield depth_change(live, clips, DEPTH_PARTS_4K, "4k", "")
                yield layout_change_under_seeks(live, clips / BANDS[UHD_LINES])
                yield ordinary_4k(live, clips / QUADRANTS_4K)
                yield sought_4k(live, clips / GREYS_4K)
                yield ordinary_beside_a_refused(live, clips / QUADRANTS_4K)
                for name, style in DRAWN_STYLES.items():
                    yield drawn_picture(
                        live,
                        clips / QUADRANTS_4K,
                        name,
                        style,
                        f"live.picture.4k.{name}",
                        DRAWN_4K_WITHIN_S,
                    )


def dma_bufs() -> int:
    count = DMA_BUF_COUNT.search(DMA_BUFS.read_text())
    return int(count[1]) if count else 0


def browser_buffers(live: Live, clip: Path) -> Line:
    """A browser gives its pictures' memory back: one that does not starves the box in seconds."""
    key = f"live.browser.buffers.{clip.stem}"
    if not DMA_BUFS.exists():
        return key, "skipped: the kernel lists no dma-bufs"
    page = PAGE.replace("CLIP", clip.as_uri()).replace("LAYOUT", PAGE_LAYOUTS["page"])
    with browser_page(live, page):
        time.sleep(BUFFERS_SETTLE_S)
        settled = dma_bufs()
        time.sleep(BUFFERS_WATCH_S)
        later = dma_bufs()
    held = later <= BUFFERS_MAX and later - settled <= BUFFERS_MORE_MAX
    verdict = "pass" if held else "failed"
    return key, f"{verdict}: {settled} buffers, {later} after {BUFFERS_WATCH_S:.0f} s more"


def live_covered_window(live: Live) -> Line:
    """A window wholly under its video, on a plane of its own, still hears when to draw next."""
    key = "live.covered-window"
    if not live.forces_planes:
        return key, "skipped: this session puts no video on a plane"
    missed = unanswered(live.display, PICTURE_SETTLE_S, WINDOW_COMMITS)
    asked = f"{WINDOW_COMMITS} commits of the window alone"
    return key, f"failed: {missed} of {asked} unanswered" if missed else f"pass: {asked} answered"


def live_barred_window(live: Live) -> Line:
    """A page changed only beneath its film gets back each picture it replaced."""
    key = "live.barred-window"
    if not live.forces_planes:
        return key, "skipped: this session puts no video on a plane"
    with rescaling(live) as rescale:
        rescale(PIXEL_FOR_PIXEL)
        kept, shown = withheld(live.display, PICTURE_SETTLE_S, WINDOW_COMMITS)
    asked = f"{WINDOW_COMMITS} pictures of the page, {'on a plane' if shown else 'copied'}"
    return key, f"failed: {kept} kept of {asked}" if kept else f"pass: back came {asked}"


def live_gstreamer(live: Live, clip: Path) -> Line:
    """The decoder playbin picks in the session, by GStreamer's own verbose report."""
    key = f"live.gstreamer.{clip.stem}"
    sink = ["video-sink=fakevideosink sync=false", "audio-sink=fakesink"]
    rc, log = live.run(["gst-launch-1.0", "-v", "playbin", f"uri={clip.as_uri()}", *sink])
    decoders = sorted({m.group(0) for m in GST_DECODER.finditer(log)})
    want = "v4l2" if MESON_DECODER.is_dir() else "va"
    if rc != 0 or not decoders:
        return key, f"failed: no va or v4l2 decoder: {last_line(log)}"
    if not all(d.startswith(want) for d in decoders):
        return key, f"failed: {', '.join(decoders)}, not {want}"
    return key, f"pass: {', '.join(decoders)}"


def desktop_user() -> str | None:
    """The box's first account with a home: who a desktop session runs as."""
    for entry in Path("/etc/passwd").read_text().splitlines():
        name, _, uid, _, _, home, _ = entry.split(":")
        if FIRST_UID <= int(uid) < LAST_UID and Path(home).is_dir():
            return name
    return None


class HeadlessLive:
    """labwc headless on the GPU as a user, with a bus of its own: a logged-in session's stand-in."""

    def __init__(self, user: str) -> None:
        HEADLESS_RUNTIME.mkdir(mode=0o700, exist_ok=True)
        shutil.chown(HEADLESS_RUNTIME, user)
        env = {
            "XDG_RUNTIME_DIR": str(HEADLESS_RUNTIME),
            "WLR_BACKENDS": "headless",
            "WLR_RENDERER": "gles2",
            "WLR_HEADLESS_OUTPUTS": "1",
            "WLR_LIBINPUT_NO_DEVICES": "1",
        }
        command = ["runuser", "-u", user, "--", "env", *[f"{k}={v}" for k, v in env.items()]]
        self.process = subprocess.Popen(
            [*command, "dbus-run-session", "--", "labwc"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        wait_for(lambda: any(HEADLESS_RUNTIME.glob("wayland-?")))
        _, listing = run(["pgrep", "-u", user, "-x", "labwc"])
        self.live = Live(int(listing.split()[0])) if listing.split() else None

    def close(self) -> None:
        os.killpg(self.process.pid, signal.SIGTERM)
        self.process.wait(timeout=CASE_TIMEOUT)
        shutil.rmtree(HEADLESS_RUNTIME, ignore_errors=True)


def headless_playback(clips: Path) -> Iterator[Line]:
    user = desktop_user()
    if user is None:
        yield "headless", "not run: nobody is logged in, and the box has no desktop user"
        return
    session = HeadlessLive(user)
    try:
        if session.live is None:
            yield "headless", f"failed: labwc did not start as {user}"
            return
        for clip in sorted(clips.glob("*.mp4")):
            yield live_playback(session.live, clip, "headless")
    finally:
        session.close()


def drawn_passes(live: Live, html: str) -> list[int] | str:
    """The passes viz draws for a page with a video on a plane, in order; else why there are none."""
    if not shutil.which(CHROMIUM[0]):
        return "skipped: no Chromium"
    with tempfile.TemporaryDirectory(prefix="tvb-trace.", dir="/var/tmp") as folder:
        run(["chown", live.user, folder])
        trace = Path(folder) / "viz.json"
        traced = [
            "--trace-startup=viz",
            "--trace-startup-format=json",
            f"--trace-startup-duration={PASSES_WATCH_S}",
            f"--trace-startup-file={trace}",
        ]
        with browser_page(live, html, traced):
            if not wait_for(lambda: bool(video_shown().drm_format), BROWSER_START_S):
                return "skipped: the video is on no plane"
            if not wait_for(trace.exists, PASSES_WATCH_S + BROWSER_START_S):
                return "failed: no trace"
        events = json.loads(trace.read_text())["traceEvents"]
    drawn = sorted(
        (event["ts"], event["args"]["id"])
        for event in events
        if event["name"] == "DirectRenderer::DrawRenderPass" and "id" in event.get("args", {})
    )
    return [render_pass for _, render_pass in drawn]


def browser_passes(live: Live, clip: Path) -> Line:
    """A page beside a video on a plane is not drawn again for each of the video's pictures."""
    key = "live.browser.unread-passes"
    drawn = drawn_passes(live, ROUNDED_PAGE.replace("CLIP", clip.as_uri()))
    if isinstance(drawn, str):
        return key, drawn
    most = unread = 0
    for render_pass in drawn:
        unread = 0 if render_pass == ROOT_PASS else unread + 1
        most = max(most, unread)
    verdict = "pass" if drawn and most <= UNREAD_PASSES_MAX else "failed"
    return key, f"{verdict}: {len(drawn)} passes drawn, {most} in a row that nothing read"


def browser_glow(live: Live, clip: Path) -> Line:
    """A glow fading behind a film is drawn once a step, straight into the page."""
    key = "live.browser.glow"
    drawn = drawn_passes(live, GLOW_PAGE.replace("CLIP", clip.as_uri()))
    if isinstance(drawn, str):
        return key, drawn
    pages = drawn.count(ROOT_PASS)
    others = len(drawn) - pages
    verdict = "pass" if pages >= GLOW_STEPS_MIN and others <= UNREAD_PASSES_MAX else "failed"
    return key, f"{verdict}: the page drawn {pages} times, {others} pictures drawn for it"


def live_sound(live: Live) -> Line:
    """The box's outputs named by what they are, and HDMI the default while a screen is connected."""
    rc, dump = live.run(["pw-dump"])
    if rc != 0:
        return "live.sound", f"failed: {last_line(dump)}"
    names: dict[str, str] = {}
    chosen = {"default.audio.sink": "", "default.configured.audio.sink": ""}
    for entry in json.loads(dump[dump.index("[") :]):
        props = (entry.get("info") or {}).get("props") or {}
        if props.get("media.class") == "Audio/Sink":
            names[props["node.name"]] = props.get("node.description", "")
            card = props.get("alsa.card_name", "")
            wanted = next(
                (name for part, name in SOUND_CARDS.items() if part in card.lower()), None
            )
            if wanted and names[props["node.name"]] != wanted:
                return "live.sound", f"failed: {card} is named {names[props['node.name']]}"
        for item in entry.get("metadata") or []:
            if item["key"] in chosen:
                chosen[item["key"]] = item["value"]["name"]
    got = names.get(chosen["default.audio.sink"], "none")
    found = f"{', '.join(sorted(names.values()))}; default {got}"
    if chosen["default.configured.audio.sink"] in names:
        return "live.sound", f"pass: {found}, the user's choice"
    screen = any(p.read_text().strip() == "connected" for p in DRM.glob("card*-HDMI-*/status"))
    # an HDMI output alone may stay the default unplugged: some kernels report no jack
    others = {"Analog", "S/PDIF"} & set(names.values())
    if "HDMI" in names.values() and (screen or others) and (got == "HDMI") != screen:
        return "live.sound", f"failed: {found}, a screen {'' if screen else 'not '}connected"
    return "live.sound", f"pass: {found}"


def live_checks(clips: Path) -> Iterator[Line]:
    live = logged_in()
    if live is None:
        yield from headless_playback(clips)
        return
    want = dict(PANELS, lxpolkit=1)
    if (Path(live.env["HOME"]) / USER_WAYBAR).is_dir():
        want["waybar"] = 1  # panels runs the user's own config alone
    got = counts(want, live.user)
    wrong = [f"{name} {got[name]} of {n}" for name, n in want.items() if got[name] != n]
    yield "live.autostart", "pass" if not wrong else f"failed: {'; '.join(wrong)}"
    yield live_session_targets(live)
    yield live_renderer(live)
    yield live_scale(live)
    yield live_idle(live)
    yield live_sound(live)
    yield live_covered_window(live)
    yield live_barred_window(live)
    yield from live_picture(live, clips)
    for name in BROWSER_CLIPS:
        yield browser_buffers(live, clips / f"{name}.mp4")
    yield browser_passes(live, clips / f"{BROWSER_CLIPS[0]}.mp4")
    yield browser_glow(live, clips / f"{BROWSER_CLIPS[0]}.mp4")
    for clip in sorted(clips.glob("*.mp4")):
        yield live_playback(live, clip, "live")
    for clip in sorted(clips.glob(GST_CLIPS)):
        yield live_gstreamer(live, clip)


def alsa_default() -> Line:
    present = ALSA_TO_PIPEWIRE.exists()
    return "config.alsa", "failed: ALSA's default goes to PipeWire" if present else "pass"


def first_account(name: str) -> Iterator[Line]:
    """The account the install asks for: made with the desktop's groups, its password not kept; asked
    only while the box has no regular account."""
    answers = f"tvb-{name} tvb-{name}/user-name string {FIRST_ACCOUNT}\n"
    answers += f"tvb-{name} tvb-{name}/user-password password check\n"
    run(["sh", "-c", f"printf '{answers}' | debconf-set-selections"])
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    rc, log = run(["dpkg-reconfigure", f"tvb-{name}"], env)
    _, groups = run(["id", "-nG", FIRST_ACCOUNT])
    _, kept = run(["sh", "-c", f"debconf-show tvb-{name} | grep user-password"])
    missing = (DESKTOP_GROUPS & set(run(["getent", "group"])[1].replace(":", " ").split())) - set(
        groups.split()
    )
    if rc != 0 or not groups:
        yield "install.account", f"failed: {last_line(log)}"
    elif missing or "check" in kept:
        yield "install.account", f"failed: groups {groups.strip()}, password kept: {'check' in kept}"
    else:
        yield "install.account", "pass"
    run(
        [
            "sh",
            "-c",
            f"printf 'tvb-{name} tvb-{name}/user-name string tvb-check-second\\n' | debconf-set-selections",
        ]
    )
    run(["dpkg-reconfigure", f"tvb-{name}"], env)
    second = run(["id", "tvb-check-second"])[0] == 0
    yield "install.account.once", "failed: asked again with an account there" if second else "pass"
    run(["userdel", "-r", FIRST_ACCOUNT])


def check(name: str, clips: Path | None) -> Iterator[Line]:
    if clips is None:
        installed = list(install(name))
        yield from installed
        if any(verdict.startswith("failed") for _, verdict in installed):
            return
        yield from first_account(name)
    yield from configs()
    yield alsa_default()
    session = Session()
    try:
        yield settings(session.env, DARK, "settings.dark")
        yield panels()
        yield scale(session)
        yield screenshot(session)
        yield capture_flag(session)
        yield from appearance(session)
    finally:
        errors = session.close()
    theme_errors = [
        line for line in errors.splitlines() if "theme" in line.lower() and "rror" in line
    ]
    yield "headless.labwc", "pass" if not theme_errors else f"failed: {theme_errors[0][:160]}"
    if clips is not None:
        yield from live_checks(clips)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="the session: session/<name>/")
    parser.add_argument("--box", action="store_true", help="on a box that has it installed")
    parser.add_argument("--clips", type=Path, help="box: the clips mpv plays in the live session")
    args = parser.parse_args()
    if args.box and args.clips is None:
        parser.error("--box needs --clips")
    if args.box and not SHARE.exists():
        print(f"UNTESTED {REPORT_PREFIX}installed: tvb-{args.name} is not installed")
        return 0
    failures = 0
    for case, verdict in check(args.name, args.clips if args.box else None):
        # among other suites' lines in one report, these say they are the session's
        key = f"{REPORT_PREFIX}{case}"
        print(f"{key} {verdict}", flush=True)
        if verdict.startswith("failed"):
            print(f"FAIL {key}", flush=True)
            failures += 1
        elif verdict.startswith("not run"):
            print(f"UNTESTED {key}", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
