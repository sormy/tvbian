#!/usr/bin/env python3
"""Chromium playing a YouTube video in the logged-in user's desktop, as a person watches one:
windowed and full screen, each with the decoder's pictures in AFBC, judged, and linear, measured
alone, at the quality asked for. It prints the format YouTube chose, Chromium's decoder, the
screen's flips, the frames the page decoded and dropped, the video's clock against the wall's, the
video engine's interrupts and the CPU's load, each a second over the window measured.

On the host:
  youtube.py run --box root@<box> [--video ID] [--quality hd2160] [--modes window,full]
                [--layouts afbc,linear]
                [--env KEY=VALUE,...]
Needs a user logged into a desktop on a screen, and the network. Exit 1 on any FAIL.
"""

from __future__ import annotations

import argparse
import fcntl
import itertools
import json
import os
import select
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
from dataclasses import dataclass
from pathlib import Path

import browser

REPORT_PREFIX = "youtube."
# the gate: Big Buck Bunny, the Blender Foundation's 4K60 upload
VIDEO = "aqz-KE-bpKQ"
FRAME_RATE = 60
QUALITY = "hd2160"
MODES = ("window", "full")
# each mode with the decoder's pictures in AFBC and linear: the VA driver's switch, on only at 1;
# only AFBC is judged, 4K60 linear being more than the memory carries
AFBC_SWITCH = "TVB_VA_AFBC"
LAYOUTS = {"afbc": "1", "linear": "0"}
JUDGED = "afbc"
UNJUDGED = "measured"
WINDOW_SIZE = "1280,720"
LOAD_TIMEOUT_S = 60
AD_TIMEOUT_S = 90
BOOT_TIMEOUT_S = 120
BUFFER_S = 10
BUFFER_TIMEOUT_S = 60
WARMUP_S = 10
SETTLE_S = 15
WINDOW_S = 15
CALL_TIMEOUT_S = 20
PASS_SHARE = browser.PASS_SHARE
# a browser that gives no picture's memory back takes one a frame
MORE_BUFFERS_MAX = 10
# the size of a video its player has taken away, as with "An error occurred"
NO_VIDEO = "0x0"
# YouTube may reload its page once after it has started playing
PAGE_LOADS = 2
RELOADED = "navigated or closed"
# when the page was loaded: another value later is another page, the quality asked lost with it
PAGE_LOADED = "performance.timeOrigin"
# Chromium's DevTools over a pipe: it reads commands on fd 3 and answers on fd 4, each JSON ended by
# a NUL
DEVTOOLS_IN, DEVTOOLS_OUT = 3, 4
MESSAGE_END = b"\0"
# where the pipe's ends wait: above the fds the shell moves them to, within dash's single digit
SPARE_FD = 5

PLAYER = "document.getElementById('movie_player')"
CONSENT_REJECT = """(() => {
  const reject = [...document.querySelectorAll('button')].find(b => /reject all/i.test(b.innerText));
  if (reject) reject.click();
})()"""
PLAYING = f"""(() => {{
  {CONSENT_REJECT};
  const p = {PLAYER}, v = document.querySelector('video');
  return !!(p && v && p.getPlayerState && v.readyState >= 2);
}})()"""
ASK_QUALITY = f"""(() => {{
  const p = {PLAYER};
  p.setPlaybackQualityRange(QUALITY, QUALITY);
  p.playVideo();
  return p.getAvailableQualityLevels().join(' ');
}})()"""
# YouTube shows the player in a bare page first, without the rounded corners and the ambient light its
# app brings about half a minute later: the video waits for that, so a person's page is measured. Its
# quality is asked first, as a change throws the buffer away, and both again if the page reloads
HELD_AND_BOOTED = f"""(() => {{
  if (!window.tvbHold) {{
    {ASK_QUALITY};
    window.tvbHold = setInterval(() => document.querySelector('video').pause(), 200);
  }}
  const player = document.querySelector('ytd-watch-flexy #movie_player');
  return !!player && player.getBoundingClientRect().width > 0;
}})()"""
RELEASE = f"""(() => {{
  clearInterval(window.tvbHold);
  {PLAYER}.seekTo(0, true);
}})()"""
BUFFERED = f"""(() => {{
  const v = document.querySelector('video'), last = v.buffered.length - 1;
  return !v.paused && last >= 0 && v.buffered.end(last) - v.currentTime >= {BUFFER_S};
}})()"""
AD_SHOWING = f"{PLAYER}.classList.contains('ad-showing')"
# YouTube's own button: a full screen a script asks for, YouTube leaves within seconds
FULL_SCREEN = """new Promise(entered => {
  if (document.fullscreenElement) return entered(true);
  const changed = () => entered(!!document.fullscreenElement);
  document.addEventListener('fullscreenchange', changed, {once: true});
  document.querySelector('.ytp-fullscreen-button').click();
})"""
IN_FULL_SCREEN = "document.fullscreenElement !== null"
SAMPLE = f"""(() => {{
  const p = {PLAYER}, v = document.querySelector('video'), q = v.getVideoPlaybackQuality();
  const nerds = p.getStatsForNerds ? p.getStatsForNerds() : {{}};
  return {{now: (performance.timeOrigin + performance.now()) / 1000,
    clock: v.currentTime, decoded: q.totalVideoFrames, dropped: q.droppedVideoFrames,
    size: v.videoWidth + 'x' + v.videoHeight, quality: p.getPlaybackQuality(),
    codecs: nerds.codecs || '', format: nerds.resolution || '', paused: v.paused,
    ahead: [...Array(v.buffered.length).keys()]
      .filter(i => v.buffered.start(i) <= v.currentTime && v.currentTime <= v.buffered.end(i))
      .map(i => v.buffered.end(i) - v.currentTime)[0] || 0}};
}})()"""


class DevtoolsError(Exception):
    pass


class Devtools:
    """Chromium's DevTools protocol over its pipe, commands sent into the page's session."""

    def __init__(self, to_browser: int, from_browser: int) -> None:
        self.to_browser = to_browser
        self.from_browser = from_browser
        self.pending = b""
        self.next_id = 0
        self.session: str | None = None
        self.media: dict[str, str] = {}

    def call(self, method: str, params: dict[str, object] | None = None) -> dict[str, object]:
        self.next_id += 1
        message: dict[str, object] = {"id": self.next_id, "method": method, "params": params or {}}
        if self.session and not method.startswith("Target."):
            message["sessionId"] = self.session
        os.write(self.to_browser, json.dumps(message).encode() + MESSAGE_END)
        deadline = time.monotonic() + CALL_TIMEOUT_S
        while True:
            answer = self.read(deadline)
            self.note_media(answer)
            if answer.get("id") == self.next_id:
                if "error" in answer:
                    raise DevtoolsError(f"{method}: {answer['error']}")
                result = answer.get("result", {})
                assert isinstance(result, dict)
                return result

    def read(self, deadline: float) -> dict[str, object]:
        while MESSAGE_END not in self.pending:
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([self.from_browser], [], [], left)[0]:
                raise DevtoolsError("Chromium did not answer")
            chunk = os.read(self.from_browser, 1 << 16)
            if not chunk:
                raise DevtoolsError("Chromium closed its pipe")
            self.pending += chunk
        message, self.pending = self.pending.split(MESSAGE_END, 1)
        parsed = json.loads(message)
        assert isinstance(parsed, dict)
        return parsed

    def note_media(self, message: dict[str, object]) -> None:
        """The player properties chrome://media-internals shows, the last of each."""
        if message.get("method") != "Media.playerPropertiesChanged":
            return
        params = message.get("params")
        assert isinstance(params, dict)
        for prop in params.get("properties", []):
            self.media[str(prop["name"])] = str(prop["value"])

    def attach_page(self) -> None:
        targets = self.call("Target.getTargets")["targetInfos"]
        assert isinstance(targets, list)
        page = next(t for t in targets if t["type"] == "page")
        attached = self.call(
            "Target.attachToTarget", {"targetId": page["targetId"], "flatten": True}
        )
        self.session = str(attached["sessionId"])
        self.call("Media.enable")

    def evaluate(self, expression: str) -> object:
        """The expression's value, awaited, run as if the user had clicked."""
        params = {"expression": expression, "returnByValue": True, "awaitPromise": True}
        result = self.call("Runtime.evaluate", {**params, "userGesture": True})
        if "exceptionDetails" in result:
            raise DevtoolsError(f"{expression[:40]}…: {result['exceptionDetails']}")
        value = result["result"]
        assert isinstance(value, dict)
        return value.get("value")

    def wait_for(self, expression: str, seconds: float) -> object:
        """The expression's first true value, asked again while the page reloads; None if none."""
        found: list[object] = []

        def holds() -> bool:
            try:
                found.append(self.evaluate(expression))
            except DevtoolsError:
                return False
            return bool(found[-1])

        return found[-1] if browser.wait_for(holds, seconds) else None

    def close(self) -> None:
        os.close(self.to_browser)
        os.close(self.from_browser)


def cpu_busy() -> tuple[int, int]:
    """The CPUs' busy and total jiffies since boot."""
    fields = [int(n) for n in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:]]
    idle = fields[3] + fields[4]
    return sum(fields) - idle, sum(fields)


@dataclass
class Window:
    """What a play did over the window measured, a second."""

    flips: float
    decoded: float
    dropped: float
    clock: float
    engine_irqs: float
    cpu: float
    more_buffers: int
    end: dict[str, object]


def measure(devtools: Devtools) -> Window:
    first = devtools.wait_for(SAMPLE, LOAD_TIMEOUT_S)
    assert isinstance(first, dict)
    irqs, busy, buffers = browser.irq_count(), cpu_busy(), browser.dma_bufs()
    browser.start_flips()
    start = time.monotonic()
    time.sleep(WINDOW_S)
    last = devtools.wait_for(SAMPLE, LOAD_TIMEOUT_S)
    end = time.monotonic()
    assert isinstance(last, dict)
    flips = browser.flips_per_second(start, end)
    busy_end = cpu_busy()
    # by the page's own clock: a busy page answers seconds late
    page_seconds = float(last["now"]) - float(first["now"])

    def rate(key: str) -> float:
        return (float(last[key]) - float(first[key])) / page_seconds

    cpu = (busy_end[0] - busy[0]) / max(busy_end[1] - busy[1], 1)
    irq_rate = (browser.irq_count() - irqs) / (end - start)
    more = browser.dma_bufs() - buffers
    return Window(flips, rate("decoded"), rate("dropped"), rate("clock"), irq_rate, cpu, more, last)


def spare(fd: int) -> int:
    moved = fcntl.fcntl(fd, fcntl.F_DUPFD, SPARE_FD)
    os.close(fd)
    return moved


def launch(
    user: str,
    session: browser.Session,
    extra_env: str,
    profile: Path,
    mode: str,
    url: str,
    log: Path,
) -> tuple[subprocess.Popen[bytes], Devtools]:
    """Chromium in the user's desktop on its own profile, its DevTools on a pipe."""
    command = [
        *("chromium", "--ozone-platform=wayland", "--no-first-run", "--no-default-browser-check"),
        *(f"--user-data-dir={profile}", "--autoplay-policy=no-user-gesture-required"),
        "--remote-debugging-pipe",
        "--kiosk" if mode == "full" else f"--window-size={WINDOW_SIZE}",
        url,
    ]
    to_browser_read, to_browser = os.pipe()
    from_browser, from_browser_write = os.pipe()
    to_browser_read = spare(to_browser_read)
    from_browser_write = spare(from_browser_write)
    env = dict(e.split("=", 1) for e in extra_env.split(",") if "=" in e)
    # the pipe's ends moved to the fds Chromium reads, after the profile names the VA driver
    shell = f"[ -f {browser.VA_PROFILE} ] && . {browser.VA_PROFILE}; "
    shell += f"exec {DEVTOOLS_IN}<&{to_browser_read} {DEVTOOLS_OUT}>&{from_browser_write} "
    shell += f'{to_browser_read}<&- {from_browser_write}>&-; exec "$@"'
    with log.open("w") as output:
        process = subprocess.Popen(
            session.command(user, env, ["sh", "-c", shell, "sh", *command]),
            stdout=output,
            stderr=output,
            pass_fds=(to_browser_read, from_browser_write),
            start_new_session=True,
        )
    os.close(to_browser_read)
    os.close(from_browser_write)
    return process, Devtools(to_browser, from_browser)


def play(devtools: Devtools, mode: str, quality: str) -> str:
    """The video played and measured, from the start again if YouTube reloads its page, as it does
    once on a new profile."""
    devtools.attach_page()
    for load in range(PAGE_LOADS):
        try:
            return played(devtools, mode, quality)
        except DevtoolsError as error:
            if RELOADED not in str(error) or load == PAGE_LOADS - 1:
                raise
    raise AssertionError("unreachable")


def settle(devtools: Devtools) -> None:
    """YouTube's first visit on a new profile, which reloads its page and installs its worker: a load
    no person's browser has at each play."""
    devtools.attach_page()
    devtools.wait_for(PLAYING, LOAD_TIMEOUT_S)
    devtools.wait_for(HELD_AND_BOOTED.replace("QUALITY", json.dumps("small")), BOOT_TIMEOUT_S)
    time.sleep(SETTLE_S)


def verdict(window: Window) -> str:
    """A play passes playing, on the video engine, near the frame rate and the wall's clock."""
    playing = not window.end["paused"] and window.engine_irqs > 0
    smooth = window.flips >= FRAME_RATE * PASS_SHARE and window.clock >= PASS_SHARE
    held = window.more_buffers <= MORE_BUFFERS_MAX
    return "pass" if playing and smooth and held else "failed"


def played(devtools: Devtools, mode: str, quality: str) -> str:
    """The video started at the quality asked, past consent and ads, then measured."""
    if not devtools.wait_for(PLAYING, LOAD_TIMEOUT_S):
        return "failed: the player never started"
    if not devtools.wait_for(
        HELD_AND_BOOTED.replace("QUALITY", json.dumps(quality)), BOOT_TIMEOUT_S
    ):
        return "failed: YouTube's own page never came"
    loaded = devtools.evaluate(PAGE_LOADED)
    devtools.evaluate(RELEASE)
    ask = ASK_QUALITY.replace("QUALITY", json.dumps(quality))
    offered = devtools.wait_for(ask, LOAD_TIMEOUT_S)
    if not devtools.wait_for(f"!{AD_SHOWING}", AD_TIMEOUT_S):
        return "failed: an ad never ended"
    devtools.wait_for(ask, LOAD_TIMEOUT_S)
    if mode == "full":
        devtools.wait_for(FULL_SCREEN, LOAD_TIMEOUT_S)
        # YouTube hides a pointer some seconds after its last move; until then the desktop draws it
        devtools.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": 200, "y": 200})
        devtools.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": 220, "y": 210})
    devtools.wait_for(BUFFERED, BUFFER_TIMEOUT_S)
    time.sleep(WARMUP_S)
    if devtools.evaluate(PAGE_LOADED) != loaded:
        raise DevtoolsError(f"the page {RELOADED}")
    if mode == "full" and not devtools.evaluate(IN_FULL_SCREEN):
        return "failed: the player left full screen"
    window = measure(devtools)
    if window.decoded < 0:
        window = measure(devtools)
    if window.decoded < 0:
        return "failed: YouTube restarted the video in each window measured"
    end = window.end
    if end["size"] == NO_VIDEO:
        return "failed: YouTube ended the play"
    measured = (
        f"{window.flips:.1f} on screen, {window.decoded:.1f} decoded and {window.dropped:.1f}"
        f" dropped a second, clock {window.clock:.2f}x, {end['quality']} {end['size']}"
        f" {end['format']} {end['codecs']}, engine {window.engine_irqs:.0f} irq/s,"
        f" CPU {window.cpu:.0%}, {window.more_buffers:+} dma-bufs, {float(str(end['ahead'])):.1f} s buffered ahead,"
        f" decoder {devtools.media.get('kVideoDecoderName', 'unknown')}; offered {offered}"
    )
    return f"{verdict(window)}: {measured}"


def on_box(args: argparse.Namespace) -> int:
    run_dir = Path(args.dir)
    user = args.user or browser.logged_in_user()
    session = browser.desktop_session(user) if user else None
    if user and browser.desktop_locked(user):
        print(f"{REPORT_PREFIX}desktop UNTESTED: {user}'s desktop is locked")
        return 0
    if not user or not session:
        print(f"{REPORT_PREFIX}desktop UNTESTED: nobody is logged into a desktop on a screen")
        return 0
    os.chmod(run_dir, 0o755)
    failed = False
    url = f"https://www.youtube.com/watch?v={args.video}"
    layouts = args.layouts.split(",")
    profile = run_dir / "profile"
    profile.mkdir()
    shutil.chown(profile, user)
    process, devtools = launch(
        user, session, args.env, profile, "window", url, run_dir / "first.log"
    )
    try:
        settle(devtools)
        if strays := browser.renderers_outside(session):
            print(f"{REPORT_PREFIX}desktop UNTESTED: Chromium's renderer runs in {strays[0]}")
            return 1
    finally:
        browser.stop(process)
        devtools.close()
    for mode, layout in itertools.product(args.modes.split(","), layouts):
        switch = LAYOUTS[layout]
        key = f"{mode}.{layout}"
        env = f"{AFBC_SWITCH}={switch},{args.env}"
        process, devtools = launch(user, session, env, profile, mode, url, run_dir / f"{key}.log")
        try:
            result = play(devtools, mode, args.quality)
        except DevtoolsError as error:
            result = f"failed: {error}"
        finally:
            browser.stop(process)
            devtools.close()
        if browser.desktop_locked(user):
            print(f"{REPORT_PREFIX}{key} UNTESTED: the desktop locked during the play")
            print(f"{REPORT_PREFIX}desktop UNTESTED: {user}'s desktop locked mid-run")
            return 1 if failed else 0
        if layout != JUDGED:
            result = f"{UNJUDGED}:{result.split(':', 1)[1]}"
        print(f"{REPORT_PREFIX}{key} {result}", flush=True)
        if result.startswith("failed"):
            print(f"FAIL {REPORT_PREFIX}{key}", flush=True)
            failed = True
    return 1 if failed else 0


def from_host(args: argparse.Namespace) -> int:
    made = browser.remote(args.box, "mktemp -d /var/tmp/tvb-youtube.XXXXXX", capture=True)
    box_dir = made.stdout.strip()
    if made.returncode != 0 or not box_dir:
        sys.exit(f"could not reach {args.box}")
    try:
        untar = subprocess.Popen(
            browser.SSH + [args.box, f"tar -x -C {box_dir}"], stdin=subprocess.PIPE
        )
        assert untar.stdin
        with tarfile.open(fileobj=untar.stdin, mode="w|") as tar:
            tar.add(__file__, "youtube.py")
            tar.add(browser.__file__, "browser.py")
        untar.stdin.close()
        if untar.wait() != 0:
            sys.exit(f"could not copy the check to {args.box}")
        command = [
            *("python3", f"{box_dir}/youtube.py", "box", "--dir", box_dir),
            *(
                "--video",
                args.video,
                "--quality",
                args.quality,
                "--modes",
                args.modes,
                "--layouts",
                args.layouts,
            ),
            *("--env", args.env),
        ]
        if args.user:
            command += ["--user", args.user]
        return browser.remote(args.box, shlex.join(command)).returncode
    finally:
        browser.remote(args.box, f"rm -rf -- {box_dir}", timeout=60)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("run", "box"):
        p = sub.add_parser(name)
        p.add_argument("--video", default=VIDEO, help="a YouTube video's id")
        p.add_argument("--quality", default=QUALITY, help="the quality asked of YouTube's player")
        p.add_argument("--modes", default=",".join(MODES), help="window, full, or both")
        p.add_argument("--layouts", default=",".join(LAYOUTS), help="afbc, linear, or both")
        p.add_argument("--user", help="whose desktop: by default, who is logged in")
        p.add_argument("--env", default="", help="KEY=VALUE,... given to Chromium, to try one")
    sub.choices["run"].add_argument("--box", required=True, help="the box, as ssh reaches it")
    sub.choices["box"].add_argument("--dir", required=True)
    args = parser.parse_args()
    return from_host(args) if args.cmd == "run" else on_box(args)


if __name__ == "__main__":
    sys.exit(main())
