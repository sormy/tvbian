#!/usr/bin/env python3
"""Each installed browser playing synthetic clips on a box, as a file and through Media Source
Extensions as video sites stream, at the window's size, in a site's small player, under a player's
control bar, and in HTML full screen with that bar, entered by a key `wtype` presses: the screen's
flips, whether the clip's picture is on the screen, the clock playback keeps, whether the video
engine decoded the frames, the decoder WebKit made, and any underrun the display driver logged. Then
a call between two peers in one page: its codec, the frames encoded and received, and whether the
box's encoder encoded them. On a screen, a screenshot taken while a clip plays: it finishes, whatever
the display's planes hold.

On the host:
  browser.py run --box root@<box> [--only REGEX] [--browsers falkon-wpe,chromium,...]
                [--falkon-root DIR] [--user NAME] [--demote FEATURE:NONE,...]
The clips are made once by the host's FFmpeg into build/validate/browser/clips, and kept on the box
in /var/tmp/tvb-browser-clips, each sent only where the box lacks it; this script goes to a private
directory under the box's /var/tmp, which goes on exit. Falkon plays by
default; Chromium and Firefox, references, when --browsers names them, and only on a GPU with
GLES 3, or with chromium-gles2 installed, Chromium on GLES 2; WPE's MiniBrowser only when named, to
debug WebKit without qtwpewebkit. Each browser runs as the user logged into the box unless --user
names one: in that user's labwc on a screen, where its flips are counted, or else in a headless
labwc at 1920x1080, where a play is not judged. Exit 1 on any FAIL.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shlex
import shutil
import signal
import tempfile
import subprocess
import sys
import tarfile
import threading
import time
from collections.abc import Buffer, Callable, Iterator
from dataclasses import dataclass, replace
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import BinaryIO
from urllib.parse import parse_qs, urlencode, urlparse

REPO = Path(__file__).resolve().parents[2]
CLIPS = REPO / "build/validate/browser/clips"
# the clips kept on the box between runs: a run sends only those it lacks at their size
BOX_CLIPS = "/var/tmp/tvb-browser-clips"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
REPORT_PREFIX = "browser."
CLIP_SECONDS = 20
# what a browser shows without dropping: each codec at 1080p60, 4K30 and 4K60
SIZES = {"1080p60": ("1920x1080", 60), "4k30": ("3840x2160", 30), "4k60": ("3840x2160", 60)}
ENCODERS = {
    "vp9": (
        "webm",
        ["-c:v", "libvpx-vp9", "-b:v", "20M", "-deadline", "realtime"]
        + ["-cpu-used", "8", "-row-mt", "1", "-c:a", "libopus"],
    ),
    "h264": ("mp4", ["-c:v", "libx264", "-preset", "ultrafast", "-b:v", "30M", "-c:a", "aac"]),
    "hevc": (
        "mp4",
        ["-c:v", "libx265", "-preset", "ultrafast", "-b:v", "30M", "-tag:v", "hvc1"]
        + ["-x265-params", "log-level=error:open-gop=0", "-c:a", "aac"],
    ),
}
# many streams have open groups, whose pictures reach across a keyframe: one clip keeps them
OPEN_GROUPS_CLIP = "hevc-1080p60"
OPEN_GROUPS = ["-x265-params", "log-level=error"]
# in 10 bits, at 4K60 alone: the most a decoder, the memory and the display carry
TEN_BIT, TEN_BIT_SIZE = ["-pix_fmt", "yuv420p10le"], "4k60"
TEN_BIT_ENCODERS = {
    "vp9p2": ("webm", ENCODERS["vp9"][1] + ["-profile:v", "2"] + TEN_BIT),
    "hevc10": ("mp4", ENCODERS["hevc"][1] + TEN_BIT),
}
KEYFRAME_FRAMES = "120"
# each clip as Media Source Extensions take it, as video sites stream: its video and audio apart, in
# buffers of their own, MP4 in fragments; the types of each, by codec
FRAGMENTED_MP4 = ["-movflags", "+frag_keyframe+empty_moov+default_base_moof"]
MSE_PARTS = {"video": "0:v", "audio": "0:a"}
MSE_TYPES = {
    "vp9": {"video": 'video/webm; codecs="vp9"', "audio": 'audio/webm; codecs="opus"'},
    "h264": {"video": 'video/mp4; codecs="avc1.640033"', "audio": 'audio/mp4; codecs="mp4a.40.2"'},
    "hevc": {
        "video": 'video/mp4; codecs="hvc1.1.6.L153.90"',
        "audio": 'audio/mp4; codecs="mp4a.40.2"',
    },
    "vp9p2": {"video": 'video/webm; codecs="vp09.02.51.10"', "audio": 'audio/webm; codecs="opus"'},
    "hevc10": {
        "video": 'video/mp4; codecs="hvc1.2.4.L153.90"',
        "audio": 'audio/mp4; codecs="mp4a.40.2"',
    },
}
# the GStreamer decoders WebKit makes, named in its log
GST_DECODERS_LOG = "GST_ELEMENT_FACTORY:4"
DECODER = re.compile(
    r'"((?:va|v4l2|v4l2sl|avdec_|vp8|vp9|dav1d|av1|openh264|libde265)[a-z0-9_]*dec)"'
)
# Chromium's hardware decoders, each logging its making at this verbosity
CHROMIUM_DECODER_LOG = [
    "--enable-logging=stderr",
    "--vmodule=vaapi_video_decoder=2,v4l2_video_decoder=2,v4l2_stateful_video_decoder=2,pipeline_impl=2,audio_renderer_impl=2,video_renderer_impl=2,audio_output_device=2",
]
CHROMIUM_DECODER = re.compile(r"\] ((?:Vaapi|V4L2)VideoDecoder)\(\)")
# the stateful decoder's making logs only in a debug build: its other lines name its file
CHROMIUM_STATEFUL_DECODER = re.compile(r"/v4l2_stateful_video_decoder\.cc:\d+\]")
STATEFUL_DECODER_NAME = "V4L2StatefulVideoDecoder"
WARMUP_S = 5
WINDOW_S = 10
LOAD_TIMEOUT_S = 90
RESULT_MARGIN_S = 30
STOP_TIMEOUT_S = 5
SCREENSHOT_TIMEOUT_S = 20
CAPTURE = "capture"
# every decoder takes it, and a layout that fills the screen puts it on a plane
CAPTURE_CLIP = "h264-1080p60.mp4"
DRI_STATES = "/sys/kernel/debug/dri/*/state"
MODIFIER = re.compile(r"modifier=(0x[0-9a-f]+)")
LINEAR = "0x0"
# a video buffer in a plane's state, which lists a framebuffer only where the plane shows one
VIDEO_BUFFER = re.compile(r"format=(NV|P0|YU)")
# testsrc2's yellow, magenta and cyan bars, as (red, green, blue) near full or near none
BARS = ((True, True, False), (True, False, True), (False, True, True))
FULL_MIN, NONE_MAX = 200, 60
# of each bar in the smallest player, 160 px wide, a tenth
BAR_PIXELS_MIN = 250
# labwc's while a screenshot is taken and a little after: a VA decoder opened under it writes linear
CAPTURED_FLAG = "tvb-screen-captured"
CAPTURED_FLAG_TIMEOUT_S = 10
PASS_SHARE = 0.95
# the video's layouts: the window's size, a site's small player, a player's control bar over the
# video, and that player in HTML full screen
FULL_WIDTH = "full"
OVERLAY = "overlay"
FULL_SCREEN = "fullscreen"
IN_PAGE = "page"
LAYOUTS = (FULL_WIDTH, "160px", OVERLAY, FULL_SCREEN, IN_PAGE)
# the key the page enters full screen on: a browser grants full screen to a user's input alone
FULL_SCREEN_KEY = "f"
ENGINE_IRQS = r"cedrus|vdpu|rkvdec|vdec|esparser|video-codec"
VA_PROFILE = Path("/etc/profile.d/tvb-va-driver.sh")
# WebKit's own browser on WPE: the same engine and media pipeline as Falkon's, drawn without Qt
FALKON = "falkon-wpe"
# WPE's own browser, without qtwpewebkit: to debug, trace and probe WebKit, never a default
MINIBROWSER = "wpe-minibrowser"
MINIBROWSER_PATH = Path("/usr/lib/aarch64-linux-gnu/wpe-webkit-2.0/MiniBrowser")
# what makes a Falkon ours: Debian's own is built on QtWebEngine, Chromium's engine
QTWPEWEBKIT = Path("usr/lib/aarch64-linux-gnu/libqtwpewebkit.so.0")
BROWSERS = (FALKON, "chromium", "firefox", MINIBROWSER)
# GPU drivers with no GLES 3, which Firefox's and Chromium's renderers need: there they are not run
GLES2_ONLY_DRIVERS = {"lima"}
# where chromium-gles2 moved Debian's Chromium, patching it into its place for GLES 2
CHROMIUM_GLES2_DIVERSION = Path("/usr/lib/chromium/chromium.debian")
HEADLESS = {
    "WLR_BACKENDS": "headless",
    "WLR_RENDERER": "gles2",
    "WLR_HEADLESS_OUTPUTS": "1",
    "WLR_LIBINPUT_NO_DEVICES": "1",
    "NO_AT_BRIDGE": "1",
}
# VA's own prefs left to the ones tvb-va-driver ships, the defaults a user gets
FIREFOX_PREFS = {
    "media.autoplay.default": "0",
    "media.autoplay.blocking_policy": "0",
    "browser.shell.checkDefaultBrowser": "false",
    "datareporting.policy.dataSubmissionEnabled": "false",
    "toolkit.telemetry.reportingpolicy.firstRun": "false",
    "browser.aboutwelcome.enabled": "false",
}
# the page: plays ?src muted and looped, and after a warm-up reports the frames presented in a window
PAGE = (
    """<!doctype html><meta charset=utf-8><title>browser check</title>
<body style="margin:0;background:#000">
<!-- a block: inline, its line overflows into a scrollbar clipping the video off a plane -->
<video id=v muted autoplay playsinline loop style="display:block;width:100vw;height:100vh"></video>
<script>
const params = new URLSearchParams(location.search);
const video = document.getElementById("v");
if (params.get("width")) Object.assign(video.style, {width: params.get("width"), height: "auto"});
// a player: the video in a box, a control bar over it, its time changing as a player's does
const player = document.createElement("div");
if (params.get("layout")) {
  player.style.cssText = "position:relative;width:100vw;height:100vh";
  video.replaceWith(player);
  player.append(video);
  video.style.cssText = "display:block;width:100%;height:100%";
  const bar = document.createElement("div");
  bar.style.cssText = "position:absolute;left:0;right:0;bottom:0;height:48px;padding:14px;" +
    "background:rgba(0,0,0,.6);color:#fff;font:16px sans-serif";
  player.append(bar);
  setInterval(() => { bar.textContent = `${video.currentTime.toFixed(1)} s`; }, 250);
}
// a site's watch page: the player two thirds wide, a heading above, a column beside, text below
if (params.get("layout") === "IN_PAGE") {
  document.body.style.cssText = "margin:0;background:#fff;color:#111;font:16px sans-serif;" +
    "overflow:hidden";
  player.style.cssText = "position:relative;float:left;width:66vw;height:calc(66vw * 9 / 16);" +
    "margin:0 24px 16px 24px";
  const text = (tag, line, times) => {
    const node = document.createElement(tag);
    node.textContent = Array(times).fill(line).join(" ");
    return node;
  };
  const words = "A paragraph of the page around the video, as a site lays one out.";
  document.body.prepend(text("h1", "A video on a watch page", 1));
  const column = text("div", words, 12);
  column.style.cssText = "overflow:hidden;padding-right:24px";
  player.after(column, text("p", words, 20));
}
// which play this is, for a person watching: the screen's top right in every layout, in the
// player where there is one, which full screen shows alone
if (params.get("label")) {
  // heard as well as seen: the browsers run with autoplay allowed
  video.muted = false;
  const label = document.createElement("div");
  label.style.cssText = "position:fixed;right:8px;top:8px;padding:4px 8px;z-index:1;" +
    "background:rgba(0,0,0,.6);color:#fff;font:16px monospace";
  label.textContent = params.get("label");
  (params.get("layout") ? player : document.body).append(label);
  // the last second's pictures, as the player counts them: decoded, and dropped of those
  let last = video.getVideoPlaybackQuality();
  setInterval(() => {
    const now = video.getVideoPlaybackQuality();
    const decoded = now.totalVideoFrames - last.totalVideoFrames;
    const dropped = now.droppedVideoFrames - last.droppedVideoFrames;
    label.textContent = `${params.get("label")}  ${decoded} decoded, ${dropped} dropped /s`;
    last = now;
  }, 1000);
}
if (params.get("layout") === "FULL_SCREEN") {
  addEventListener("keydown", () => document.fullscreenElement || player.requestFullscreen());
  const askKey = () => document.fullscreenElement ||
    fetch("/key?" + new URLSearchParams({tag: params.get("tag")}));
  askKey();
  setInterval(askKey, 2000);
}
const report = fields => fetch("/report?" + new URLSearchParams({tag: params.get("tag"), ...fields}));
video.onerror = () => report({error: `code ${video.error.code} ${video.error.message}`});
// as a player streams: a piece at a time, a few seconds ahead of the playhead, and what has played
// a while ago removed
const appendPiece = 1 << 20, aheadSeconds = 6;
const append = async (source, part) => {
  const buffer = source.addSourceBuffer(params.get(part + "type"));
  const data = new Uint8Array(await (await fetch(params.get(part))).arrayBuffer());
  const updated = () => new Promise((done, failed) => {
    buffer.addEventListener("updateend", done, {once: true});
    buffer.addEventListener("error", failed, {once: true});
  });
  const pause = ms => new Promise(wait => setTimeout(wait, ms));
  const bufferedAhead = () => buffer.buffered.length
    ? buffer.buffered.end(buffer.buffered.length - 1) - video.currentTime : 0;
  for (let at = 0; at < data.length;) {
    if (bufferedAhead() > aheadSeconds) {
      await pause(100);
      continue;
    }
    if (buffer.buffered.length && buffer.buffered.start(0) < video.currentTime - aheadSeconds) {
      buffer.remove(0, video.currentTime - aheadSeconds);
      await updated();
    }
    try {
      buffer.appendBuffer(data.subarray(at, at + appendPiece));
      await updated();
      at += appendPiece;
    } catch (e) {
      if (e.name !== "QuotaExceededError") throw e;
      await pause(250);
    }
  }
};
if (params.get("video")) {
  video.loop = false;
  const source = new MediaSource();
  video.src = URL.createObjectURL(source);
  source.addEventListener("sourceopen", async () => {
    try {
      await Promise.all([append(source, "video"), append(source, "audio")]);
      source.endOfStream();
    } catch (e) {
      report({error: `MSE: ${e}`});
    }
  });
} else video.src = params.get("src");
video.play().catch(e => report({error: `play rejected: ${e}`}));
let measuring = false, began = 0;
// the browser's own count of the frames it decoded and dropped, over the same window
const quality = () => video.getVideoPlaybackQuality ? video.getVideoPlaybackQuality()
  : {totalVideoFrames: 0, droppedVideoFrames: 0};
// the stalls: how often, and how long, playback waited for data in the window
let waits = 0, waited = 0, waitingSince = null;
video.addEventListener("waiting", () => {
  if (!measuring || waitingSince !== null) return;
  waits++;
  waitingSince = performance.now();
});
video.addEventListener("playing", () => {
  if (waitingSince === null) return;
  waited += performance.now() - waitingSince;
  waitingSince = null;
});
let firstQuality = null;
let firstClock = 0;
// timed from playback's start, not the page's: an MSE page first fetches its parts
video.addEventListener("playing", () => {
  setTimeout(() => { measuring = true; began = performance.now(); firstQuality = quality(); firstClock = video.currentTime; }, WARMUP * 1000);
  setTimeout(() => {
    const seconds = (performance.now() - began) / 1000, last = quality();
    report({size: `${video.videoWidth}x${video.videoHeight}`,
      decoded: (last.totalVideoFrames - firstQuality.totalVideoFrames) / seconds,
      dropped: (last.droppedVideoFrames - firstQuality.droppedVideoFrames) / seconds,
      clock: (video.currentTime - firstClock) / seconds, waits,
      fullscreen: !!document.fullscreenElement, waited: (waited + (waitingSince === null ? 0 : performance.now() - waitingSince)) / 1000});
  }, (WARMUP + WINDOW) * 1000);
}, {once: true});
</script>
""".replace("WARMUP", str(WARMUP_S))
    .replace("WINDOW", str(WINDOW_S))
    .replace("FULL_SCREEN", FULL_SCREEN)
    .replace("IN_PAGE", IN_PAGE)
)

# a call: a moving canvas streamed between two peers in the page, H.264 preferred, as a call's
# camera is; after a warm-up, the frames encoded and received in a window, the codec and the encoder
CALL_SIZE = (1280, 720)
CALL_RATE = 30
CALL_PAGE = """<!doctype html><meta charset=utf-8><title>call check</title>
<body style="margin:0;background:#000">
<!-- a block: inline, its line overflows into a scrollbar clipping the video off a plane -->
<video id=v muted autoplay playsinline style="display:block;width:100vw;height:100vh"></video>
<script>
const params = new URLSearchParams(location.search);
const video = document.getElementById("v");
const report = fields => fetch("/report?" + new URLSearchParams({tag: params.get("tag"), ...fields}));
// the page's own errors; another world's, as a browser's own scripts, come as a bare "Script error."
window.onerror = (message, source, line, column, error) => {
  if (error) report({error: `call: ${error.name}: ${error.message} at ${line}:${column}`});
};
window.onunhandledrejection = event => report({error: `call: ${event.reason}`});
const canvas = Object.assign(document.createElement("canvas"), {width: WIDTH, height: HEIGHT});
// on the CPU, as a camera's frames are: a GPU canvas is read back for each frame sent
const draw = canvas.getContext("2d", {willReadFrequently: true});
let tick = 0;
const paint = () => {
  draw.fillStyle = `hsl(${tick % 360} 60% 35%)`;
  draw.fillRect(0, 0, WIDTH, HEIGHT);
  draw.fillStyle = "#fff";
  draw.font = "96px sans-serif";
  draw.fillText(String(tick++), (tick * 7) % (WIDTH - 300), HEIGHT / 2);
  requestAnimationFrame(paint);
};
paint();
const sender = new RTCPeerConnection(), receiver = new RTCPeerConnection();
// each side's candidates, kept to say why a call never connects
const candidates = {sender: [], receiver: []};
sender.onicecandidate = e => {
  if (e.candidate) candidates.sender.push(e.candidate.candidate), receiver.addIceCandidate(e.candidate);
};
receiver.onicecandidate = e => {
  if (e.candidate) candidates.receiver.push(e.candidate.candidate), sender.addIceCandidate(e.candidate);
};
receiver.ontrack = e => { video.srcObject = new MediaStream([e.track]); };
// the canvas, or with ?camera the box's camera, as a call takes it
const source = async () => params.get("camera")
  ? (await navigator.mediaDevices.getUserMedia({video: {width: {ideal: WIDTH}, height: {ideal: HEIGHT}}}))
    .getVideoTracks()[0]
  : canvas.captureStream(RATE).getVideoTracks()[0];
let track = null;
(async () => {
  try {
    // held for the call: Chromium names its encoder only to a page capturing a camera
    if (params.get("hold")) window.held = await navigator.mediaDevices.getUserMedia({video: true});
    track = await source();
    const transceiver = sender.addTransceiver(track, {direction: "sendonly"});
    const h264 = (RTCRtpSender.getCapabilities("video")?.codecs || [])
      .filter(c => c.mimeType.toLowerCase() === "video/h264");
    if (h264.length && transceiver.setCodecPreferences) transceiver.setCodecPreferences(h264);
    await sender.setLocalDescription();
    await receiver.setRemoteDescription(sender.localDescription);
    await receiver.setLocalDescription();
    await sender.setRemoteDescription(receiver.localDescription);
  } catch (e) {
    report({error: e.name === "NotFoundError" ? "no camera" : `call: ${e}`});
  }
})();
const outbound = async () => {
  const stats = await sender.getStats();
  for (const stat of stats.values())
    if (stat.type === "outbound-rtp" && stat.kind === "video")
      return [stat, stats.get(stat.codecId), stats.get(stat.mediaSourceId)];
  return [null, null, null];
};
const inbound = async () => {
  for (const stat of (await receiver.getStats()).values())
    if (stat.type === "inbound-rtp" && stat.kind === "video") return stat;
  return null;
};
let firstIn = null;
let frames = 0, measuring = false, began = 0, first = null, firstSource = null, presentedAtStart = null;
// the compositor's count: a page that renders late gets one callback for frames shown between
const counted = (now, meta) => {
  if (measuring) {
    presentedAtStart ??= meta.presentedFrames;
    frames = meta.presentedFrames - presentedAtStart;
  }
  video.requestVideoFrameCallback(counted);
};
video.requestVideoFrameCallback(counted);
let paintedAtStart = 0;
setTimeout(async () => {
  [first, , firstSource] = await outbound(); firstIn = await inbound(); measuring = true; began = performance.now(); paintedAtStart = tick;
},
  WARMUP * 1000);
setTimeout(async () => {
  const seconds = (performance.now() - began) / 1000;
  const [last, codec, lastSource] = await outbound();
  const lastIn = await inbound();
  const rate = key => firstIn && lastIn ? ((lastIn[key] || 0) - (firstIn[key] || 0)) / seconds : -1;
  const grown = key => firstIn && lastIn ? (lastIn[key] || 0) - (firstIn[key] || 0) : 0;
  // the decoded frames' spacing: mean and standard deviation, in ms
  const gaps = grown("framesDecoded");
  const gap = gaps > 0 ? grown("totalInterFrameDelay") / gaps : 0;
  const gapSpread = gaps > 0 ? Math.sqrt(Math.max(grown("totalSquaredInterFrameDelay") / gaps - gap * gap, 0)) : 0;
  const ice = `ICE ${sender.iceConnectionState}, candidates ${candidates.sender.length}/` +
    `${candidates.receiver.length}: ${candidates.sender[0] || "none"}`;
  if (!first || !last) return report({error: `no video sent; ${ice}`});
  report({sent: (last.framesEncoded - first.framesEncoded) / seconds, received: frames / seconds,
    painted: (tick - paintedAtStart) / seconds,
    decoded: rate("framesDecoded"), dropped: rate("framesDropped"),
    gap: gap * 1000, gapSpread: gapSpread * 1000,
    decoder: lastIn ? lastIn.decoderImplementation || "unknown" : "unknown",
    captured: firstSource && lastSource ? (lastSource.frames - firstSource.frames) / seconds : -1,
    codec: codec ? codec.mimeType : "unknown", encoder: last.encoderImplementation || "unknown", ice,
    source: track ? `${track.label} ${track.getSettings().width}x${track.getSettings().height}` +
      ` at ${track.getSettings().frameRate}` : "none"});
}, (WARMUP + WINDOW) * 1000);
</script>
"""
for name, value in {"WIDTH": CALL_SIZE[0], "HEIGHT": CALL_SIZE[1], "RATE": CALL_RATE}.items():
    CALL_PAGE = CALL_PAGE.replace(name, str(value))
CALL_PAGE = CALL_PAGE.replace("WARMUP", str(WARMUP_S)).replace("WINDOW", str(WINDOW_S))
# the GStreamer encoders WebKit makes for a call; va and v4l2 ones run on the box's encoder
ENCODER = re.compile(r'"((?:va|v4l2|x264|openh264|vp8|vp9|mpp|rkmpp)[a-z0-9_]*enc)"')
HARDWARE_ENCODERS = ("va", "v4l2")
# Chromium's canvas call holds this camera, so its stats name the encoder
CHROMIUM_FAKE_CAMERA = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
# encoders a browser names in its own stats (encoderImplementation) that run on the CPU
SOFTWARE_ENCODERS = ("openh264", "libvpx", "x264", "libaom", "ffmpeg software", "unknown")

Line = tuple[str, str]


def encode(arguments: list[str], clip: Path) -> None:
    """The clip under its name only once it is whole: an encode cut short leaves none."""
    unfinished = CLIPS.parent / f"unfinished-{clip.name}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *arguments, str(unfinished)], check=True)
    unfinished.rename(clip)


def make_clips() -> None:
    (CLIPS / "mse").mkdir(parents=True, exist_ok=True)
    for codec, (container, encoder) in (ENCODERS | TEN_BIT_ENCODERS).items():
        for tag, (size, rate) in SIZES.items():
            if codec in TEN_BIT_ENCODERS and tag != TEN_BIT_SIZE:
                continue
            path = CLIPS / f"{codec}-{tag}.{container}"
            # a file as sites serve one, its index first; the parts as MSE takes them, in fragments
            faststart = ["-movflags", "+faststart"] if container == "mp4" else []
            fragmented = FRAGMENTED_MP4 if container == "mp4" else []
            if not path.exists():
                video = f"testsrc2=size={size}:rate={rate}:duration={CLIP_SECONDS}"
                encode(
                    ["-f", "lavfi", "-i", video]
                    + ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest"]
                    + ["-pix_fmt", "yuv420p", "-g", KEYFRAME_FRAMES]
                    + faststart
                    + encoder
                    + (OPEN_GROUPS if path.stem == OPEN_GROUPS_CLIP else []),
                    path,
                )
            for part, stream in MSE_PARTS.items():
                if not mse_part(path, part).exists():
                    encode(
                        ["-i", str(path), "-map", stream, "-c", "copy", *fragmented],
                        mse_part(path, part),
                    )


def mse_part(clip: Path, part: str) -> Path:
    return clip.parent / "mse" / f"{clip.stem}.{part}{clip.suffix}"


def clip_rate(clip: Path) -> int:
    return SIZES[clip.stem.split("-", 1)[1]][1]


# on the box


class Server(ThreadingHTTPServer):
    """The pages, the clips with range requests, and each page's report by its tag; and the decoders
    the run ranks down."""

    def __init__(
        self,
        root: Path,
        demote: str = "",
        gst_debug: str = "",
        extra_env: str = "",
        label: bool = False,
    ) -> None:
        self.root = root
        self.demote = demote
        self.gst_debug = gst_debug
        # KEY=VALUE,... given to every browser, to try a setting
        self.extra_env = dict(e.split("=", 1) for e in extra_env.split(",") if "=" in e)
        self.label = label
        # the plays so far, each one's number on its label for a person to name it by
        self.plays = 0
        self.reports: dict[str, dict[str, str]] = {}
        self.keys_wanted: set[str] = set()
        self.reported_at: dict[str, float] = {}
        # the logged-in desktop the browsers open in, on its real screen; None: a headless labwc
        self.screen: Session | None = None
        super().__init__(("127.0.0.1", 0), partial(Handler, directory=str(root)))
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def handle_error(self, request: object, client_address: object) -> None:
        pass  # a browser drops a clip's connection whenever it seeks or has enough

    @property
    def port(self) -> int:
        return self.server_address[1]


class Window(io.RawIOBase):
    """A range of a file, read as a whole file."""

    def __init__(self, path: Path, start: int, length: int) -> None:
        super().__init__()
        self.file = path.open("rb")
        self.file.seek(start)
        self.left = length

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Buffer) -> int:
        read = self.file.readinto(memoryview(buffer)[: self.left]) or 0
        self.left -= read
        return read

    def close(self) -> None:
        self.file.close()
        super().close()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path not in ("/report", "/key"):
            return super().do_GET()
        fields = {k: v[0] for k, v in parse_qs(url.query).items()}
        assert isinstance(self.server, Server)
        tag = fields.pop("tag", "")
        if url.path == "/key":
            self.server.keys_wanted.add(tag)
            self.send_response(204)
            self.end_headers()
            return
        self.server.reports[tag] = fields
        self.server.reported_at[tag] = time.monotonic()
        self.send_response(204)
        self.end_headers()

    def send_head(self) -> BinaryIO | None:
        path = Path(self.translate_path(self.path))
        wanted = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if not wanted or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        start = int(wanted.group(1))
        end = min(int(wanted.group(2) or size - 1), size - 1)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(str(path)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        return io.BufferedReader(Window(path, start, end - start + 1))


@dataclass
class Browser:
    name: str
    command: list[str]
    env: dict[str, str]


def browsers(profiles: Path, falkon_root: Path | None, names: frozenset[str]) -> list[Browser]:
    """Each named browser the box has, with a profile of its own under the run's directory."""
    found: list[Browser] = []
    if "firefox" in names and gles3() and shutil.which("firefox-esr"):
        profile = profiles / "firefox"
        profile.mkdir(parents=True, exist_ok=True)
        prefs = "".join(f'user_pref("{k}", {v});\n' for k, v in FIREFOX_PREFS.items())
        (profile / "user.js").write_text(prefs)
        command = ["firefox-esr", "--kiosk", "--no-remote", "--profile", str(profile)]
        found.append(Browser("firefox", command, {"MOZ_ENABLE_WAYLAND": "1"}))
    chromium_gpu = gles3() or CHROMIUM_GLES2_DIVERSION.exists()
    if "chromium" in names and chromium_gpu and shutil.which("chromium"):
        command = ["chromium", "--ozone-platform=wayland", "--kiosk", "--no-first-run"]
        # a new profile asks a locked keyring for a password, its dialog over the page
        command += [f"--user-data-dir={profiles / 'chromium'}", "--password-store=basic"]
        command += ["--autoplay-policy=no-user-gesture-required", *CHROMIUM_DECODER_LOG]
        found.append(Browser("chromium", command, {}))
    if MINIBROWSER in names and MINIBROWSER_PATH.exists():
        found.append(Browser(MINIBROWSER, [str(MINIBROWSER_PATH)], {"GST_DEBUG": GST_DECODERS_LOG}))
    # the packaged Falkon, unless a build's own install root is named
    falkon_root = falkon_root or (Path("/") if shutil.which("falkon") else None)
    if FALKON in names and falkon_root and is_wpe_falkon(falkon_root):
        usr = falkon_root / "usr"
        libs = f"{usr}/lib:{usr}/lib/aarch64-linux-gnu"
        env = {
            "QT_QPA_PLATFORM": "wayland",
            "LD_LIBRARY_PATH": libs,
            "FALKON_PLUGIN_PATH": f"{usr}/lib/aarch64-linux-gnu/qt6/plugins/falkon",
            "XDG_DATA_DIRS": f"{usr}/share:/usr/share",
            "XDG_CONFIG_HOME": str(profiles / "falkon/config"),
            "XDG_DATA_HOME": str(profiles / "falkon/data"),
            # one cache for every play: AdBlock's lists compile into it once, as on a user's box
            "XDG_CACHE_HOME": str(profiles.parent / "falkon-cache"),
            "GST_DEBUG": GST_DECODERS_LOG,
        }
        # the camera allowed on every site, as a user would for a call
        settings = profiles / "falkon/config/falkon/profiles/default/settings.ini"
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(f"[Site-Settings]\n{FALKON_CAMERA_SETTING}=1\n")
        found.append(Browser(FALKON, [f"{usr}/bin/falkon", "--no-remote"], env))
    return found


def is_wpe_falkon(root: Path) -> bool:
    return (root / QTWPEWEBKIT).exists()


def gles3() -> bool:
    drivers = {p.resolve().name for p in Path("/sys/class/drm").glob("renderD*/device/driver")}
    return bool(drivers - GLES2_ONLY_DRIVERS)


def logged_in_user() -> str | None:
    listing = subprocess.run(["pgrep", "-x", "labwc"], capture_output=True, text=True).stdout
    owners = [Path(f"/proc/{pid}").owner() for pid in listing.split()]
    return next((o for o in owners if o != "root"), None)


def irq_count() -> int:
    lines = Path("/proc/interrupts").read_text().splitlines()
    engine = [line for line in lines if re.search(ENGINE_IRQS, line)]
    return sum(int(n) for line in engine for n in line.split()[1:] if n.isdigit())


def dma_bufs() -> int:
    """Every dma-buf there is: a video's pictures, in no process's own memory."""
    listed = Path("/sys/kernel/debug/dma_buf/bufinfo")
    count = re.search(r"Total (\d+) objects", listed.read_text()) if listed.exists() else None
    return int(count[1]) if count else 0


LOCKER = "swaylock"
# the kernel's process name, as pgrep matches it
PROCESS_NAME_MAX = 15
TRACE = Path("/sys/kernel/tracing")
# each one a new picture sent to the screen
FLIP_EVENT = TRACE / "events/drm/drm_vblank_event_delivered/enable"
FLIP = re.compile(r"\s(\d+\.\d+): drm_vblank_event_delivered:")


def start_flips() -> None:
    """The kernel's DRM trace on, on the monotonic clock time.monotonic() reads."""
    (TRACE / "tracing_on").write_text("0")
    (TRACE / "trace_clock").write_text("mono")
    (TRACE / "trace").write_text("")
    FLIP_EVENT.write_text("1")
    (TRACE / "tracing_on").write_text("1")


def flips_per_second(start: float, end: float) -> float:
    (TRACE / "tracing_on").write_text("0")
    FLIP_EVENT.write_text("0")
    stamps = [float(m.group(1)) for m in FLIP.finditer((TRACE / "trace").read_text())]
    return sum(start <= t <= end for t in stamps) / (end - start)


DISPLAY_MANAGER = "greetd"
KMSG = "/dev/kmsg"
KMSG_RECORD = 8192
# what display drivers log when the controller found no pixels in time: VOP2's POST_BUF_EMPTY
UNDERRUN = re.compile(r"POST_BUF_EMPTY|underrun|underflow", re.IGNORECASE)


class KernelLog:
    """The kernel's messages from now on, read once, without blocking."""

    def __init__(self) -> None:
        self.fd = os.open(KMSG, os.O_RDONLY | os.O_NONBLOCK)
        os.lseek(self.fd, 0, os.SEEK_END)

    def read(self) -> list[str]:
        messages = []
        while True:
            try:
                record = os.read(self.fd, KMSG_RECORD)
            except BlockingIOError:
                break
            except BrokenPipeError:
                # records overwritten before they were read: the next read resumes at the oldest
                continue
            messages.append(record.decode(errors="replace").split(";", 1)[-1].strip())
        os.close(self.fd)
        return messages


def underruns(messages: list[str]) -> int:
    return sum(1 for message in messages if UNDERRUN.search(message))


def desktop_locked(user: str) -> bool:
    """A lock screen covers the desktop, and every window under it goes unshown."""
    return subprocess.run(["pgrep", "-x", "-u", user, LOCKER], capture_output=True).returncode == 0


def desktop_hidden(user: str) -> str:
    """What covers the screen where a desktop runs but not the user's, unlocked; "" where none
    runs, and the browsers play headless."""
    if subprocess.run(["systemctl", "is-active", "--quiet", DISPLAY_MANAGER]).returncode:
        return ""
    if desktop_locked(user):
        return "the desktop is locked"
    return f"{user} is not logged in: the screen shows {DISPLAY_MANAGER}'s login"


@dataclass
class Session:
    """The user's desktop: its labwc, and the environment labwc gives a program it starts."""

    labwc: int
    env: dict[str, str]

    def command(self, user: str, env: dict[str, str], program: list[str]) -> list[str]:
        """The program started as the dock starts one, in the session's control group: a thread's
        nice counts only within its group, and Chromium's renderer stays where it was started."""
        join = f'echo $$ >/sys/fs/cgroup{control_group(self.labwc)}/cgroup.procs && exec "$@"'
        variables = [f"{k}={v}" for k, v in {**self.env, **env}.items()]
        as_user = ["runuser", "-u", user, "--", "env", "-i", *variables]
        return ["sh", "-c", join, "sh", *as_user, *program]


def control_group(pid: int) -> str:
    return Path(f"/proc/{pid}/cgroup").read_text().strip().removeprefix("0::")


def renderers_outside(session: Session) -> list[str]:
    """The control groups of Chromium's renderers other than the session's."""
    listing = subprocess.run(["pgrep", "-f", "type=renderer"], capture_output=True, text=True)
    groups = {control_group(int(pid)) for pid in listing.stdout.split()}
    return sorted(groups - {control_group(session.labwc)})


def desktop_session(user: str) -> Session | None:
    """The user's labwc on a real screen, unlocked; None without one."""
    if desktop_locked(user):
        return None
    listing = subprocess.run(["pgrep", "-u", user], capture_output=True, text=True)
    for pid in map(int, listing.stdout.split()):
        try:
            environ = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
        except OSError:
            continue
        env = dict(e.decode(errors="replace").split("=", 1) for e in environ if b"=" in e)
        labwc = env.get("LABWC_PID", "")
        if not labwc or not Path(f"/proc/{labwc}").exists():
            continue
        # Xwayland's socket is its own
        if "WAYLAND_SOCKET" not in env and env.get("WLR_BACKENDS") != "headless":
            return Session(int(labwc), env)
    return None


def wait_for(ready: Callable[[], bool], seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if ready():
            return True
        time.sleep(0.5)
    return False


@dataclass
class Opened:
    """A page's report, if it made one, the browser's log, the decode engine's interrupts, the
    screen's flips a second over the page's window, where it played on a screen, and the display's
    underrun messages while the page was open."""

    report: dict[str, str] | None
    log: str
    engine_irqs: int
    flips: float | None
    underruns: int = 0


def open_page(
    server: Server,
    user: str,
    home: Path,
    browser: Browser,
    tag: str,
    page: str,
    query: dict[str, str],
    until: Callable[[], bool] | None = None,
) -> Opened:
    """A page in the browser, in the user's desktop on its screen or else in a headless labwc,
    until it reports (or until() holds) or the time runs out."""
    url = f"http://127.0.0.1:{server.port}/{page}?{urlencode({'tag': tag, **query})}"
    if server.screen:
        env = {**server.screen.env, **browser.env}
    else:
        runtime = home / f"runtime-{tag}"
        runtime.mkdir(mode=0o700)
        shutil.chown(runtime, user)
        env = {**HEADLESS, **browser.env, "XDG_RUNTIME_DIR": str(runtime), "HOME": f"/home/{user}"}
    env["TVB_DEMOTE"] = server.demote
    env |= server.extra_env
    if server.gst_debug and "GST_DEBUG" in env:
        env["GST_DEBUG"] += f",{server.gst_debug}"
    # --demote ranks decoders down after the profile ranks its own, to try another
    shell = f'[ -f {VA_PROFILE} ] && . {VA_PROFILE}; [ -z "$TVB_DEMOTE" ] || '
    shell += 'export GST_PLUGIN_FEATURE_RANK="$GST_PLUGIN_FEATURE_RANK,$TVB_DEMOTE"; exec "$@"'
    if server.screen:
        program = ["sh", "-c", shell, "sh", *browser.command, url]
        command = server.screen.command(user, env, program)
    else:
        command = ["runuser", "-u", user, "--", "env", "-u", "DBUS_SESSION_BUS_ADDRESS"]
        command += [f"{k}={v}" for k, v in env.items()]
        command += ["sh", "-c", shell, "sh", "dbus-run-session", "--", "labwc", "-s"]
        command += [shlex.join(browser.command + [url])]
    log_path = home / f"{tag}.log"
    log = log_path.open("w")
    irqs = irq_count()
    kernel = KernelLog()
    if server.screen:
        start_flips()
    process = subprocess.Popen(command, stdout=log, stderr=log, start_new_session=True)

    def done() -> bool:
        if tag in server.keys_wanted:
            server.keys_wanted.discard(tag)
            press_key(user, env)
        return until() if until else tag in server.reports

    try:
        wait_for(done, LOAD_TIMEOUT_S + WARMUP_S + WINDOW_S + RESULT_MARGIN_S)
    finally:
        stop(process)
        log.close()
    # kept beside the run, for a run on the box itself to read after
    logs = server.root / "logs"
    logs.mkdir(exist_ok=True)
    shutil.copy(log_path, logs / log_path.name)
    flips = None
    if server.screen and tag in server.reported_at:
        end = server.reported_at[tag]
        flips = flips_per_second(end - WINDOW_S, end)
    log_text = log_path.read_text(errors="replace")
    report = server.reports.get(tag)
    return Opened(report, log_text, irq_count() - irqs, flips, underruns(kernel.read()))


def press_key(user: str, env: dict[str, str]) -> None:
    """The full-screen key typed into the focused window, as the user's keyboard would."""
    typed = ["runuser", "-u", user, "--", "env", *[f"{k}={v}" for k, v in env.items()]]
    subprocess.run([*typed, "wtype", FULL_SCREEN_KEY], check=False, capture_output=True)


# Falkon's default for the camera on a site it has no setting for; 1 allows
FALKON_CAMERA_SETTING = "f_media_video_capture"
# where Falkon keeps a profile's AdBlock lists, under its profiles' directory
FALKON_ADBLOCK = Path("falkon/config/falkon/profiles/default/adblock")


def warm_falkon(server: Server, user: str, home: Path, falkon_root: Path | None) -> None:
    """Falkon once, until AdBlock's lists, EasyList with them, are compiled: a minute of a core on
    the H313, which would otherwise land in every play's measurement."""
    falkon = next(iter(browsers(home / "profiles-warm", falkon_root, frozenset({FALKON}))), None)
    if not falkon:
        return
    subprocess.run(["chown", "-R", user, str(home)], check=False)
    compiled = Path(falkon.env["XDG_CACHE_HOME"]) / "falkon/qtwpewebkit-content-filters"
    easylist = home / "profiles-warm" / FALKON_ADBLOCK / "easylist.txt"

    def easylist_compiled() -> bool:
        return easylist.exists() and any(
            c.stat().st_mtime > easylist.stat().st_mtime
            for c in compiled.glob("ContentRuleList-adblock-*")
        )

    open_page(
        server,
        user,
        home,
        falkon,
        "falkon-warm",
        "page.html",
        {},
        easylist_compiled,
    )


def play(
    server: Server, user: str, home: Path, browser: Browser, clip: Path, mse: bool, width: str
) -> str:
    """One clip in one browser, as a file or through MSE, at a width: the screen's flips against
    the clip's rate, with the page's clock, the engine's interrupts and the decoder the browser made
    beside them. No callback a frame: on a slow box it costs frames."""
    tag = f"{browser.name}-{clip.stem}{'-mse' if mse else ''}-{width}"
    query = {"src": f"clips/{clip.name}"}
    if width in (OVERLAY, FULL_SCREEN, IN_PAGE):
        query["layout"] = width
    elif width != FULL_WIDTH:
        query["width"] = width
    server.plays += 1
    if server.label:
        env = [f"{k}={v}" for k, v in server.extra_env.items()]
        query["label"] = " ".join([str(server.plays), "", tag, *env])
    if mse:
        for part, type in MSE_TYPES[clip.stem.split("-", 1)[0]].items():
            query[part] = f"clips/mse/{mse_part(clip, part).name}"
            query[f"{part}type"] = type
    if width == FULL_SCREEN and not shutil.which("wtype"):
        return "UNTESTED: no wtype to press the full-screen key: apt install wtype"
    shown: list[bool] = []

    def looked_at() -> bool:
        """Once the page has reported, its measured window over, and while it still plays."""
        if tag not in server.reports:
            return False
        if server.screen and "error" not in server.reports[tag]:
            shown.append(picture_shown(user, server.screen.env))
        return True

    opened = open_page(server, user, home, browser, tag, "page.html", query, looked_at)
    if opened.report is None:
        return f"failed: the page never reported; {last_line(opened.log)}"
    if "error" in opened.report:
        return f"failed: {opened.report['error']}"
    if width == FULL_SCREEN and opened.report.get("fullscreen") != "true":
        return "failed: the page was not in full screen at its report"
    clock = float(opened.report["clock"])
    made = set(DECODER.findall(opened.log)) | set(CHROMIUM_DECODER.findall(opened.log))
    if CHROMIUM_STATEFUL_DECODER.search(opened.log):
        made.add(STATEFUL_DECODER_NAME)
    decoders = "+".join(sorted(made)) or "decoder unknown"
    measured = f"clock {clock:.2f}x, {opened.report['size']}, {decoders}"
    if "decoded" in opened.report:
        measured += f", {float(opened.report['decoded']):.1f} decoded and "
        measured += f"{float(opened.report['dropped']):.1f} dropped a second"
    if "waits" in opened.report:
        measured += f", {opened.report['waits']} waits for {float(opened.report['waited']):.1f} s"
    if not opened.engine_irqs:
        return f"failed: {measured}, but the video engine's interrupts did not move"
    # what WebKit counts is not what reaches the screen: a play is judged by the screen's flips
    if opened.flips is None:
        return f"UNTESTED: no screen; {measured}"
    measured = f"{opened.flips:.1f} of {clip_rate(clip)} on screen, {measured}"
    if shown == [False]:
        return f"failed: no picture on the screen; {measured}"
    if opened.underruns:
        return f"failed: {measured}, the display underran ({opened.underruns} kernel messages)"
    if opened.flips < clip_rate(clip) * PASS_SHARE or clock < PASS_SHARE:
        return f"failed: {measured}"
    return f"pass: {measured}"


def plane_modifiers() -> str:
    """The layouts the display's planes scan out now, linear left out."""
    found = {
        m for state in Path("/").glob(DRI_STATES[1:]) for m in MODIFIER.findall(state.read_text())
    }
    return ", ".join(sorted(found - {LINEAR})) or "linear only"


def grim(user: str, env: dict[str, str]) -> list[str]:
    """A screenshot of the user's desktop, as a PPM on standard output."""
    taken = ["runuser", "-u", user, "--", "env", *[f"{k}={v}" for k, v in env.items()]]
    return taken + ["timeout", str(SCREENSHOT_TIMEOUT_S), "grim", "-t", "ppm", "-"]


def shows_bars(ppm: bytes) -> bool:
    """The clip's picture in a screenshot: enough pixels of each of three of its bars."""
    pixels = ppm.split(b"\n", 3)[-1]
    full = bytes(level >= FULL_MIN for level in range(256))
    none = bytes(level <= NONE_MAX for level in range(256))
    for bar in BARS:
        matches = -1
        for channel, lit in enumerate(bar):
            near = pixels[channel::3].translate(full if lit else none)
            matches &= int.from_bytes(near)
        if matches.bit_count() < BAR_PIXELS_MIN:
            return False
    return True


def picture_shown(user: str, screen: dict[str, str]) -> bool:
    """The clip on the screen: on a display plane, which a screenshot misses, or drawn by the GPU."""
    if any(VIDEO_BUFFER.search(s.read_text()) for s in Path("/").glob(DRI_STATES[1:])):
        return True
    shot = subprocess.run(grim(user, screen), capture_output=True)
    flag = Path(screen["XDG_RUNTIME_DIR"]) / CAPTURED_FLAG
    wait_for(lambda: not flag.exists(), CAPTURED_FLAG_TIMEOUT_S)
    return shot.returncode == 0 and shows_bars(shot.stdout)


def capture(server: Server, user: str, home: Path, browser: Browser, clip: Path) -> str:
    """A screenshot while the clip plays, as a stream or a screen recorder takes one."""
    session = server.screen
    if session is None:
        return "UNTESTED: no screen"
    tag = f"{browser.name}-{clip.stem}-{CAPTURE}"
    shot: list[str] = []

    def screenshot() -> bool:
        if tag not in server.reports:
            return False
        planes = plane_modifiers()
        start = time.monotonic()
        done = subprocess.run(
            grim(user, session.env), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
        )
        took = time.monotonic() - start
        if done.returncode == 0:
            shot.append(f"pass: taken in {took:.1f} s, planes {planes}")
        elif took >= SCREENSHOT_TIMEOUT_S:
            shot.append(f"failed: none within {SCREENSHOT_TIMEOUT_S} s, planes {planes}")
        else:
            shot.append(f"failed: {last_line(done.stderr)}, planes {planes}")
        return True

    opened = open_page(
        server, user, home, browser, tag, "page.html", {"src": f"clips/{clip.name}"}, screenshot
    )
    return shot[0] if shot else f"failed: the page never reported; {last_line(opened.log)}"


def call(server: Server, user: str, home: Path, browser: Browser, camera: bool) -> str:
    """A call in one browser, from a canvas or the box's camera: the frames it encodes and receives
    against the call's rate, its codec, and whether the encoder WebKit made runs on the box's
    encoder."""
    tag = f"{browser.name}-call{'-camera' if camera else ''}"
    params = {"camera": "1"} if camera else {}
    if browser.name == "chromium" and not camera:
        browser = replace(browser, command=browser.command + CHROMIUM_FAKE_CAMERA)
        params = {"hold": "1"}
    opened = open_page(server, user, home, browser, tag, "call.html", params)
    if opened.report is None:
        return f"failed: the page never reported; {last_line(opened.log)}"
    if opened.report.get("error") == "no camera":
        return "UNTESTED: no camera"
    if "error" in opened.report:
        return f"failed: {opened.report['error']}"
    sent, received = float(opened.report["sent"]), float(opened.report["received"])
    codec = opened.report["codec"]
    encoders = sorted(set(ENCODER.findall(opened.log)))
    painted = float(opened.report.get("painted", 0))
    captured = float(opened.report.get("captured", -1))
    decoded = float(opened.report.get("decoded", -1))
    dropped = float(opened.report.get("dropped", -1))
    measured = f"painted {painted:.1f}, captured {captured:.1f}, sent {sent:.1f} fps, received {received:.1f} fps, {codec}, "
    gap = float(opened.report.get("gap", -1))
    gap_spread = float(opened.report.get("gapSpread", -1))
    measured += f"decoded {decoded:.1f} and dropped {dropped:.1f} a second, "
    measured += f"{gap:.1f} ms apart ± {gap_spread:.1f}, by "
    measured += f"{opened.report.get('decoder', 'unknown')}, "
    measured += f"{opened.report.get('ice', '')}, "
    if camera:
        measured += f"camera {opened.report.get('source', 'unknown')}, "
    measured += (
        f"{'+'.join(encoders) or 'no GStreamer encoder'}, encoder {opened.report['encoder']}"
    )
    implementation = opened.report["encoder"].lower()
    on_box = any(e.startswith(HARDWARE_ENCODERS) for e in encoders) or not (
        any(name in implementation for name in SOFTWARE_ENCODERS)
    )
    if codec.lower() != "video/h264" or not on_box:
        return f"failed: {measured}, not H.264 from the box's encoder"
    if min(sent, received) < CALL_RATE * PASS_SHARE:
        return f"failed: {measured}"
    return f"pass: {measured}"


def last_line(log: str) -> str:
    lines = log.strip().splitlines()
    return lines[-1] if lines else "the browser printed nothing"


def close_own_browsers(user: str, found: list[Browser]) -> None:
    """The user's own windows of each browser played, closed as a window manager would: a play
    under them is hidden, and their video takes the plane."""
    for name in {Path(b.command[0]).name[:PROCESS_NAME_MAX] for b in found}:
        subprocess.run(["pkill", "-TERM", "-x", "-u", user, name], check=False)
        gone = lambda: subprocess.run(["pgrep", "-x", "-u", user, name]).returncode != 0
        wait_for(gone, STOP_TIMEOUT_S)


def stop(process: subprocess.Popen[bytes]) -> None:
    """The browser's whole session: the compositor, the bus and every process they started."""
    os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=STOP_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def check(
    run_dir: Path,
    only: str,
    names: frozenset[str],
    falkon_root: Path | None,
    user: str | None,
    demote: str,
    gst_debug: str,
    extra_env: str,
    label: bool,
) -> Iterator[Line]:
    user = user or logged_in_user()
    if not user:
        yield "user", "UNTESTED: no --user, and nobody is logged into a session"
        return
    (run_dir / "page.html").write_text(PAGE)
    (run_dir / "call.html").write_text(CALL_PAGE)
    # WebKit's sandbox cannot map a directory under /var/tmp, which it links to /tmp
    home = Path(tempfile.mkdtemp(prefix="tvb-browser-"))
    try:
        yield from play_all(
            run_dir, home, user, only, names, falkon_root, demote, gst_debug, extra_env, label
        )
    finally:
        shutil.rmtree(home, ignore_errors=True)


def play_all(
    run_dir: Path,
    home: Path,
    user: str,
    only: str,
    names: frozenset[str],
    falkon_root: Path | None,
    demote: str,
    gst_debug: str,
    extra_env: str,
    label: bool,
) -> Iterator[Line]:
    shutil.chown(home, user)
    if not browsers(home / "probe", falkon_root, names):
        yield "browsers", "UNTESTED: no browser installed"
        return
    server = Server(run_dir, demote, gst_debug, extra_env, label)
    server.screen = desktop_session(user)
    hidden = "" if server.screen else desktop_hidden(user)
    if hidden:
        yield "screen", f"failed: {hidden}"
        return
    if server.screen:
        close_own_browsers(user, browsers(home / "probe", falkon_root, names))
    if FALKON in names:
        warm_falkon(server, user, home, falkon_root)
    clips = sorted(
        c for c in (run_dir / "clips").iterdir() if c.is_file() and re.search(only, c.stem)
    )
    for clip in clips:
        for mse in (False, True):
            # a fresh profile each play: a killed browser restores its last session, a page that
            # would play beside the next
            profiles = home / f"profiles-{clip.stem}{'-mse' if mse else ''}"
            profiles.mkdir(exist_ok=True)
            # the warm profile's lists: the same text as compiled, not a download and a compile
            warm_lists = home / "profiles-warm" / FALKON_ADBLOCK
            if warm_lists.exists():
                shutil.copytree(warm_lists, profiles / FALKON_ADBLOCK, dirs_exist_ok=True)
            for browser in browsers(profiles, falkon_root, names):
                subprocess.run(["chown", "-R", user, str(profiles)], check=False)
                for width in LAYOUTS:
                    key = f"{browser.name}.{clip.stem}{'.mse' if mse else ''}.{width}"
                    result = play(server, user, home, browser, clip, mse, width)
                    if server.screen and desktop_locked(user):
                        yield key, "UNTESTED: the desktop locked during the play"
                        yield "screen", "failed: the desktop locked mid-run"
                        return
                    yield key, f"{result}, play {server.plays}" if server.label else result
    if server.screen and re.search(only, CAPTURE):
        profiles = home / f"profiles-{CAPTURE}"
        profiles.mkdir(exist_ok=True)
        for browser in browsers(profiles, falkon_root, names):
            subprocess.run(["chown", "-R", user, str(profiles)], check=False)
            yield f"{browser.name}.{CAPTURE}", capture(
                server, user, home, browser, run_dir / "clips" / CAPTURE_CLIP
            )
    for camera in (False, True):
        name = f"call{'-camera' if camera else ''}"
        if not re.search(only, name):
            continue
        profiles = home / f"profiles-{name}"
        profiles.mkdir(exist_ok=True)
        for browser in browsers(profiles, falkon_root, names):
            subprocess.run(["chown", "-R", user, str(profiles)], check=False)
            yield f"{browser.name}.{name}", call(server, user, home, browser, camera)


def on_box(args: argparse.Namespace) -> int:
    run_dir = Path(args.dir)
    os.chmod(run_dir, 0o755)
    failed = False
    names = frozenset(args.browsers.split(","))
    for key, result in check(
        run_dir,
        args.only,
        names,
        args.falkon_root,
        args.user,
        args.demote,
        args.gst_debug,
        args.env,
        args.label,
    ):
        print(f"{REPORT_PREFIX}{key} {result}", flush=True)
        if result.startswith("failed"):
            print(f"FAIL {REPORT_PREFIX}{key}", flush=True)
            failed = True
    return 1 if failed else 0


# on the host


def remote(
    box: str, command: str, capture: bool = False, timeout: float | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(SSH + [box, command], text=True, capture_output=capture, timeout=timeout)


def clip_sizes(root: Path) -> dict[str, int]:
    return {str(f.relative_to(root)): f.stat().st_size for f in root.rglob("*") if f.is_file()}


def clips_missing(here: dict[str, int], there: dict[str, int], only: str) -> list[str]:
    """The clips only selects, by their name up to its first dot, the box lacks or holds at another
    size."""
    return sorted(
        name
        for name, size in here.items()
        if there.get(name) != size and re.search(only, Path(name).name.split(".")[0])
    )


def box_clip_sizes(box: str) -> dict[str, int]:
    listing = remote(
        box, f"mkdir -p {BOX_CLIPS} && find {BOX_CLIPS} -type f -printf '%P %s\\n'", capture=True
    )
    return {
        name: int(size)
        for name, size in (line.rsplit(" ", 1) for line in listing.stdout.splitlines())
    }


def send(box: str, dest: str, files: list[tuple[Path, str]]) -> bool:
    """Each file to dest on the box, at its name there, in one stream."""
    untar = subprocess.Popen(SSH + [box, f"tar -x -C {dest}"], stdin=subprocess.PIPE)
    assert untar.stdin
    with tarfile.open(fileobj=untar.stdin, mode="w|") as tar:
        for path, name in files:
            tar.add(path, name)
    untar.stdin.close()
    return untar.wait() == 0


def from_host(args: argparse.Namespace) -> int:
    make_clips()
    made = remote(args.box, "mktemp -d /var/tmp/tvb-browser.XXXXXX", capture=True)
    box_dir = made.stdout.strip()
    if made.returncode != 0 or not box_dir:
        sys.exit(f"could not reach {args.box}")
    try:
        missing = clips_missing(clip_sizes(CLIPS), box_clip_sizes(args.box), args.only)
        sent = send(args.box, BOX_CLIPS, [(CLIPS / name, name) for name in missing])
        if not sent or not send(args.box, box_dir, [(Path(__file__), "browser.py")]):
            sys.exit(f"could not copy the check to {args.box}")
        remote(args.box, f"ln -s {BOX_CLIPS} {box_dir}/clips")
        command = f"python3 {box_dir}/browser.py box --dir {box_dir} --only {json.dumps(args.only)}"
        command += f" --browsers {args.browsers}"
        if args.falkon_root:
            command += f" --falkon-root {args.falkon_root}"
        if args.user:
            command += f" --user {args.user}"
        if args.demote:
            command += f" --demote {args.demote}"
        if args.gst_debug:
            command += f" --gst-debug {args.gst_debug}"
        if args.env:
            command += f" --env {shlex.quote(args.env)}"
        if args.label:
            command += " --label"
        returncode = remote(args.box, command).returncode
        logs = CLIPS.parent / "logs" / args.box.split("@")[-1]
        logs.mkdir(parents=True, exist_ok=True)
        fetched = subprocess.run(SSH + [args.box, f"tar -c -C {box_dir} logs"], capture_output=True)
        with tarfile.open(fileobj=io.BytesIO(fetched.stdout)) as tar:
            tar.extractall(logs.parent / "unpacked", filter="data")
        unpacked = logs.parent / "unpacked" / "logs"
        for log in unpacked.glob("*.log"):
            shutil.move(log, logs / log.name)
        shutil.rmtree(logs.parent / "unpacked", ignore_errors=True)
        return returncode
    finally:
        remote(args.box, f"rm -rf -- {box_dir}", timeout=60)


def browser_names(value: str) -> str:
    unknown = set(value.split(",")) - set(BROWSERS)
    if unknown:
        raise argparse.ArgumentTypeError(f"unknown browsers: {','.join(sorted(unknown))}")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("run", "box"):
        p = sub.add_parser(name)
        p.add_argument("--only", default="", help="a regex over <codec>-<size>, and call")
        p.add_argument(
            "--browsers",
            default=FALKON,
            type=browser_names,
            help=f"which play, comma-separated, of {','.join(BROWSERS)}; Falkon by default",
        )
        p.add_argument("--env", default="", help="KEY=VALUE,... given to every browser, to try one")
        p.add_argument(
            "--gst-debug", default="", help="GStreamer debug categories added for WebKit's browsers"
        )
        p.add_argument(
            "--demote",
            default="",
            help="GStreamer features ranked down for the run, as feature:NONE,...",
        )
        p.add_argument(
            "--falkon-root",
            type=Path,
            help="a Falkon build's install root on the box, its files under usr/; else the packaged",
        )
        p.add_argument("--user", help="who runs the browsers: by default, who is logged in")
        p.add_argument(
            "--label",
            action="store_true",
            help="each play's name in a corner, for a person watching",
        )
    sub.choices["run"].add_argument("--box", required=True, help="the box, as ssh reaches it")
    sub.choices["box"].add_argument("--dir", required=True)
    args = parser.parse_args()
    return from_host(args) if args.cmd == "run" else on_box(args)


if __name__ == "__main__":
    sys.exit(main())
