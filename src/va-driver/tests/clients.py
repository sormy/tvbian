"""Debian's clients on the driver: GStreamer, mpv, the probe, the speed runs."""

from __future__ import annotations

import contextlib
import json
import os
import re
import resource
import shutil
import socket
import subprocess
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

from common import (
    CLIP_RATE,
    ENCODES,
    ENCODE_FLOOR_DB,
    Line,
    REFUSED,
    SIZE,
    Setup,
    crash,
    last_line,
    run,
)
from clips import SEEK_SHADE_CLIPS, SHADE_CLIPS, SHADE_FRAMES, SHADES, Clip, shade_of
from decode import decode_args, framemd5, irq_count, judged, psnr_y, sample_format, software_frames
from encode import compare_with_source

# a width whose I420 rows GStreamer writes unpadded
RAW_WIDTH_MULTIPLE = 8
MPV_USING = "Using hardware decoding (vaapi-copy)"
MPV_ZERO_COPY = "Using hardware decoding (vaapi)"
# Mesa's words for a dma-buf it will not import
GPU_REJECTED = "rejecting image"
# the desktop's compositor, run headless for a client that needs a display
COMPOSITOR = "labwc"
COMPOSITOR_START_S = 10
# mpv's start, its IPC socket up, and one frame step reaching the compositor's output
MPV_START_S = 10
FRAME_SHOWN_S = 1.0
SEEK_SHOWN_S = 3.0
# places far apart, forward and back, each group visited again; none among a group's last pictures,
# where mpv, in software too, lands on the next group's first
SEEKS, SEEK_STEP, SEEK_FIRST = 40, 155, 5
CHANNEL_MAX = 255
# BT.601's limited range to RGB, as a GPU samples NV12 by default
LUMA_SCALE = 1.164
LUMA_FLOOR = 16
RED_FROM_CR = 1.596
GREEN_FROM_CB = 0.392
GREEN_FROM_CR = 0.813
BLUE_FROM_CB = 2.017
# the best of these: other work on a box only ever makes a run slower
SPEED_RUNS = 3
# our ffmpeg's own path to each engine, as the box's driver lists it, beside VA's speed
MPP_SERVICE = Path("/dev/mpp_service")
PLATFORM_DRIVERS = Path("/sys/bus/platform/drivers")
STATELESS_DRIVERS = ("cedrus", "rkvdec", "hantro-vpu")
STATEFUL_DRIVER = "meson-vdec"
V4L2_REQUEST = ["-hwaccel", "v4l2request", "-hwaccel_output_format", "drm_prime"]
# GStreamer's va decoder for each VA profile family: it has none for MPEG-4, H.263 or VC-1
GST_DECODERS = {
    "H264": "vah264dec",
    "HEVC": "vah265dec",
    "VP9": "vavp9dec",
    "VP8": "vavp8dec",
    "MPEG2": "vampeg2dec",
    "JPEG": "vajpegdec",
    "AV1": "vaav1dec",
}
# GStreamer's va encoder and parser for each of ENCODES
GST_ENCODERS = {
    "h264": ("vah264enc", "h264parse"),
    "hevc": ("vah265enc", "h265parse"),
    "jpeg": ("vajpegenc", "jpegparse"),
}


# clients


@contextlib.contextmanager
def headless_wayland() -> Iterator[dict[str, str] | None]:
    """A headless labwc, the desktop's compositor, and the environment a client needs to reach it;
    None where labwc is not installed or does not come up."""
    if not shutil.which(COMPOSITOR):
        yield None
        return
    with tempfile.TemporaryDirectory(prefix="tvb-wayland-") as runtime:
        os.chmod(runtime, 0o700)
        env = dict(os.environ, XDG_RUNTIME_DIR=runtime, WLR_BACKENDS="headless")
        # the desktop's autostart stays out: lxpolkit covers the video with an error in a service
        bare = Path(runtime) / "labwc"
        bare.mkdir()
        compositor = subprocess.Popen(
            [COMPOSITOR, "--config-dir", str(bare), "-s", "true"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            deadline = time.monotonic() + COMPOSITOR_START_S
            while time.monotonic() < deadline and not list(Path(runtime).glob("wayland-[0-9]")):
                time.sleep(0.1)
            sockets = sorted(p.name for p in Path(runtime).glob("wayland-[0-9]"))
            yield dict(XDG_RUNTIME_DIR=runtime, WAYLAND_DISPLAY=sockets[0]) if sockets else None
        finally:
            compositor.terminate()
            compositor.wait()


def mpv_case(setup: Setup, offers: set[str]) -> Iterator[Line]:
    clip = setup.clips / "h264-high.mp4"
    if "H264High/VLD" not in offers:
        yield "mpv.vaapi-copy", "unoffered"
        return
    device = [f"--vaapi-device={setup.device}"] if setup.on_box else []
    rc, log = run(
        ["mpv", "--no-config", "--vo=null", "--ao=null", "--hwdec=vaapi-copy"]
        + device
        + [str(clip)],
        env=setup.env(),
    )
    yield "mpv.vaapi-copy", "pass" if rc == 0 and MPV_USING in log else f"failed: {last_line(log)}"
    if not setup.on_box:
        return
    with headless_wayland() as wayland:
        if wayland is None:
            yield "mpv.vaapi", f"not run: no {COMPOSITOR} to show it on"
            return
        # an odd size: Cedrus pads its rows to a pitch the GPU may not import
        rc, log = run(
            [
                "mpv",
                "--no-config",
                "--hwdec=vaapi",
                "--vo=gpu",
                "--gpu-context=wayland",
                "--ao=null",
            ]
            + ["-v", str(setup.clips / "h264-odd.mp4")],
            env=dict(setup.env(), **wayland),
        )
    rejected = log.count(GPU_REJECTED)
    if rc != 0 or MPV_ZERO_COPY not in log:
        yield "mpv.vaapi", f"failed: {last_line(log)}"
    else:
        yield "mpv.vaapi", (
            "pass" if not rejected else f"failed: the GPU refused {rejected} pictures"
        )


def rgb_of(luma: int, cb: int, cr: int) -> tuple[int, int, int]:
    """The 8-bit RGB a display shows for a limited-range BT.601 colour, clipped as it clips."""
    y = LUMA_SCALE * (luma - LUMA_FLOOR)
    rgb = (
        y + RED_FROM_CR * (cr - 128),
        y - GREEN_FROM_CB * (cb - 128) - GREEN_FROM_CR * (cr - 128),
        y + BLUE_FROM_CB * (cb - 128),
    )
    return (clip_channel(rgb[0]), clip_channel(rgb[1]), clip_channel(rgb[2]))


def clip_channel(value: float) -> int:
    return min(CHANNEL_MAX, max(0, round(value)))


def nearest_shade(pixel: tuple[int, int, int]) -> int:
    """The shade the pixel is closest to."""
    return min(
        range(SHADES),
        key=lambda n: sum((a - b) ** 2 for a, b in zip(pixel, rgb_of(*shade_of(n)))),
    )


def centre_pixel(env: dict[str, str]) -> tuple[int, int, int] | None:
    """The middle of the compositor's output, by screencopy."""
    shot = subprocess.run(["grim", "-t", "ppm", "-"], env=env, capture_output=True)
    if shot.returncode != 0:
        return None
    fields = shot.stdout.split(maxsplit=4)
    width, height, pixels = int(fields[1]), int(fields[2]), fields[4]
    at = ((height // 2) * width + width // 2) * 3
    return pixels[at], pixels[at + 1], pixels[at + 2]


class MpvIpc:
    """mpv's JSON IPC: a command, and its reply among the events."""

    def __init__(self, path: Path) -> None:
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(MPV_START_S)
        self.sock.connect(str(path))
        self.reader = self.sock.makefile("r")
        self.request = 0

    def command(self, *args: object) -> object:
        self.request += 1
        self.sock.sendall(
            (json.dumps({"command": list(args), "request_id": self.request}) + "\n").encode()
        )
        for line in self.reader:
            reply = json.loads(line)
            if reply.get("request_id") == self.request:
                return reply.get("data")
        raise ConnectionError("mpv closed its IPC")


def shown_frame(ipc: MpvIpc, env: dict[str, str], patience_s: float) -> tuple[int, int]:
    """The frame mpv says it shows, and the shade the output does once it settles."""
    wanted = seen = -1
    deadline = time.monotonic() + patience_s
    while time.monotonic() < deadline and (seen != wanted % SHADES or wanted < 0):
        number = ipc.command("get_property", "estimated-frame-number")
        wanted = number if isinstance(number, int) else -1
        pixel = centre_pixel(env)
        seen = nearest_shade(pixel) if pixel else -1
    return wanted, seen


@contextlib.contextmanager
def paused_mpv(setup: Setup, clip: Path) -> Iterator[tuple[MpvIpc, dict[str, str]] | str]:
    """mpv on a headless desktop, its first frame shown, and the environment it runs in; or why it
    is not there."""
    with headless_wayland() as wayland, tempfile.TemporaryDirectory(prefix="tvb-mpv-") as work:
        if wayland is None:
            yield f"not run: no {COMPOSITOR} to show it on"
            return
        env = dict(setup.env(), **wayland)
        sock = Path(work) / "ipc"
        mpv = subprocess.Popen(
            ["mpv", "--no-config", "--vo=dmabuf-wayland", "--hwdec=vaapi", "--fs", "--pause"]
            + ["--keep-open=always", "--ao=null", f"--input-ipc-server={sock}", str(clip)],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            deadline = time.monotonic() + MPV_START_S
            while time.monotonic() < deadline and not sock.exists():
                time.sleep(0.1)
            if not sock.exists():
                yield "failed: mpv's IPC socket never came"
                return
            ipc = MpvIpc(sock)
            if shown_frame(ipc, env, MPV_START_S) != (0, 0):
                yield "failed: the first frame never showed"
                return
            yield ipc, env
        finally:
            mpv.kill()
            mpv.wait()


def export_order_verdict(setup: Setup, offers: set[str]) -> str:
    if "H264High/VLD" not in offers:
        return "unoffered"
    name = next(iter(SHADE_CLIPS))
    with paused_mpv(setup, setup.clips / f"{name}.{SHADE_CLIPS[name].container}") as started:
        if isinstance(started, str):
            return started
        ipc, env = started
        wrong = []
        for _ in range(SHADE_FRAMES - 1):
            ipc.command("frame-step")
            wanted, seen = shown_frame(ipc, env, FRAME_SHOWN_S)
            if wanted != seen:
                wrong.append(f"{wanted} showed {seen}")
    if wrong:
        return f"failed: {len(wrong)} of {SHADE_FRAMES - 1}, " + ", ".join(wrong[:5])
    return f"pass: {SHADE_FRAMES} frames, each shown as stepped"


def mpv_export_case(setup: Setup, offers: set[str]) -> Iterator[Line]:
    """mpv's dmabuf-wayland keeps one wl_buffer a surface from its first export: each frame stepped
    to must be the one the compositor shows."""
    yield "mpv.export-order", export_order_verdict(setup, offers)


def seeks_verdict(setup: Setup, name: str, clip: Clip, offers: set[str]) -> str:
    if f"{clip.profile}/VLD" not in offers:
        return "unoffered"
    with paused_mpv(setup, setup.clips / f"{name}.{clip.container}") as started:
        if isinstance(started, str):
            return started
        ipc, env = started
        wrong = []
        for k in range(SEEKS):
            target = (k * SEEK_STEP + SEEK_FIRST) % clip.frames
            # between two pictures' times, the later one is shown; a negative one is from the end
            ipc.command("seek", max(target - 0.5, 0) / CLIP_RATE, "absolute+exact")
            wanted = seen = -1
            deadline = time.monotonic() + SEEK_SHOWN_S
            # the frame before the seek may still be there
            while (wanted, seen) != (target, target % SHADES) and time.monotonic() < deadline:
                wanted, seen = shown_frame(ipc, env, FRAME_SHOWN_S)
            if (wanted, seen) != (target, target % SHADES):
                wrong.append(f"{target} at {wanted} showed {seen}")
    if wrong:
        return f"failed: {len(wrong)} of {SEEKS}, " + ", ".join(wrong[:5])
    return f"pass: {SEEKS} seeks one after another, each frame shown"


def mpv_seek_case(setup: Setup, offers: set[str]) -> Iterator[Line]:
    """Seeks in one decoding session, from open group to open group."""
    for name, clip in SEEK_SHADE_CLIPS.items():
        yield f"seek.{name}", seeks_verdict(setup, name, clip, offers)


def gst_element(setup: Setup, element: str) -> bool:
    rc, _ = run(["gst-inspect-1.0", element], env=setup.env())
    return rc == 0


# GStreamer's word that a plugin crashed while it registered its elements, so it lists none
GST_PLUGIN_CRASHED = re.compile(r"segmentation fault|blacklisted", re.I)


def gst_plugin_case(setup: Setup) -> Iterator[Line]:
    """GStreamer's va plugin loads with the driver: a crash in its probe hides every element."""
    rc, log = run(["gst-inspect-1.0", "va"], env=setup.env())
    crashed = GST_PLUGIN_CRASHED.search(log)
    yield "gstreamer.va-plugin", f"failed: {crashed.group(0)}" if crashed else "pass"


def gst_decoder(profile: str) -> str | None:
    return next((e for family, e in GST_DECODERS.items() if profile.startswith(family)), None)


def gstreamer_decode_case(setup: Setup, name: str, clip: Clip, offers: set[str]) -> Iterator[Line]:
    yield f"gstreamer.{name}", gstreamer_verdict(setup, name, clip, offers)


def gstreamer_verdict(setup: Setup, name: str, clip: Clip, offers: set[str]) -> str:
    """A clip through GStreamer's va decoder, against the same software decode as FFmpeg's."""
    path = setup.clips / f"{name}.{clip.container}"
    element = gst_decoder(clip.profile)
    if f"{clip.profile}/VLD" not in offers:
        return "unoffered"
    if element is None:
        return "unoffered by GStreamer's va"
    if not gst_element(setup, element):
        return f"no {element}: GStreamer's va lists a driver only on a DRM render node"
    if not path.exists():
        return "no clip"
    if clip.switch:
        return gstreamer_switch(setup, element, path)
    sample = sample_format(clip)
    decoded, hardware, engine_ran, log = gst_decode(setup, element, name, clip, sample)
    if name in REFUSED.get(setup.family, set()) and not hardware:
        return "pass: refused"
    software = software_frames(setup, path, sample)
    return judged(
        hardware, software, engine_ran, log, lambda: psnr_y(setup, decoded, "", path, sample)
    )


def gst_decode(
    setup: Setup, element: str, name: str, clip: Clip, sample: str
) -> tuple[list[str], list[str], bool, str]:
    """The clip through GStreamer to a file: FFmpeg's input arguments reading it back, its frames'
    checksums, whether the engine ran, and GStreamer's log."""
    path = setup.clips / f"{name}.{clip.container}"
    # GStreamer pads I420 rows to 4 bytes, so raw frames are packed at a width of a multiple of 8;
    # y4menc packs the others, 8-bit progressive alone as FFmpeg reads it
    raw = int(clip.size.split("x")[0]) % RAW_WIDTH_MULTIPLE == 0
    out = setup.work / f"gst-{name}.{'yuv' if raw else 'y4m'}"
    caps = f"video/x-raw,format={'I420_10LE' if clip.ten_bit else 'I420'}"
    sink = ["filesink", f"location={out}"]
    tail = [caps, "!"] + (sink if raw else ["y4menc", "!"] + sink)
    out.unlink(missing_ok=True)
    irqs = irq_count()
    rc, log = run(
        ["gst-launch-1.0", "-q", "filesrc", f"location={path}", "!", "parsebin", "!"]
        + [element, "!", "videoconvert", "!"]
        + tail,
        env=setup.env(),
    )
    engine_ran = not setup.on_box or irq_count() > irqs
    # raw frames carry no range: a JPEG's are full, as FFmpeg reads the clip's
    written = "yuvj420p" if clip.profile.startswith("JPEG") else sample
    decoded = (
        ["-f", "rawvideo", "-pix_fmt", written, "-s", clip.size, "-i", str(out)]
        if raw
        else ["-i", str(out)]
    )
    hardware: list[str] = []
    if rc == 0 and out.exists() and out.stat().st_size:
        hardware, _ = framemd5(
            ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error"] + decoded + ["-pix_fmt", sample],
            setup.env(),
        )
    return decoded, hardware, engine_ran, log


def gst_checksums(setup: Setup, decoder: str, path: Path) -> tuple[list[str], str]:
    """Each picture's MD5, at its own size, as the decoder hands it out: FFmpeg's framemd5's."""
    cmd = ["gst-launch-1.0", "-q", "filesrc", f"location={path}", "!", "parsebin", "!", decoder]
    cmd += ["!", "videoconvert", "!", "video/x-raw,format=I420", "!", "checksumsink", "hash=md5"]
    rc, log = run(cmd, env=setup.env())
    crashed = crash(cmd, rc)
    if crashed:
        return [], crashed
    return re.findall(r"\b([0-9a-f]{32})\b", log), log


def gstreamer_switch(setup: Setup, element: str, path: Path) -> str:
    """A size change mid-stream: the va decoder's pictures against FFmpeg's software decode."""
    software = software_frames(setup, path, "yuv420p")
    irqs = irq_count()
    hardware, log = gst_checksums(setup, element, path)
    engine_ran = not setup.on_box or irq_count() > irqs
    if not hardware:
        return f"failed: no frames: {last_line(log)}"
    if len(hardware) != len(software):
        return f"failed: {len(hardware)} of {len(software)} frames"
    if not engine_ran:
        return "failed: decoded, but the engine's interrupts did not move"
    differ = sum(h != s for h, s in zip(hardware, software))
    return f"pass: {len(hardware)} identical" if not differ else f"failed: {differ} frames differ"


def gstreamer_encode_case(setup: Setup, name: str, offers: set[str]) -> Iterator[Line]:
    """testsrc2 through GStreamer's va encoder, decoded back by FFmpeg against its source."""
    wanted, _, _, frames = ENCODES[name]
    element, parser = GST_ENCODERS[name]
    key = f"gstreamer.encode.{name}"
    if not wanted & offers:
        yield key, "unoffered"
        return
    if not gst_element(setup, element):
        yield key, f"no {element}: none listed for this driver"
        return
    source = f"testsrc2=size={SIZE}:rate={CLIP_RATE}"
    raw, out = setup.work / "gst-source.yuv", setup.work / f"gst-{name}.mkv"
    run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", source]
        + ["-frames:v", str(frames), "-pix_fmt", "nv12", "-f", "rawvideo", str(raw)]
    )
    width, height = SIZE.split("x")
    out.unlink(missing_ok=True)
    rc, log = run(
        ["gst-launch-1.0", "-q", "filesrc", f"location={raw}", "!", "rawvideoparse"]
        + [f"width={width}", f"height={height}", "format=nv12", f"framerate={CLIP_RATE}/1", "!"]
        + [element, "!", parser, "!", "matroskamux", "!", "filesink", f"location={out}"],
        env=setup.env(),
    )
    if rc != 0 or not out.exists():
        yield key, f"failed: {last_line(log)}"
        return
    count, y = compare_with_source(out, source, frames, setup.work)
    passed = count == frames and y >= ENCODE_FLOOR_DB
    verdict = "pass" if passed else "failed"
    yield key, f"{verdict}: {count} of {frames} frames, Y PSNR {y} dB, {out.stat().st_size} bytes"


def child_cpu_s() -> float:
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def timed(cmd: list[str], env: dict[str, str]) -> tuple[int, str, float, float]:
    """A command's exit, its log, and its wall and CPU seconds, its children's included."""
    cpu, start = child_cpu_s(), time.monotonic()
    rc, log = run(cmd, env=env)
    return rc, log, time.monotonic() - start, child_cpu_s() - cpu


def best_rate(
    whole: list[str], first: list[str], frames: int, env: dict[str, str]
) -> tuple[float, float] | str:
    """The best rate past start-up, frames a second and CPU ms a frame: the whole clip's cost less
    its first picture's; a failure's verdict."""
    best: tuple[float, float] | None = None
    for _ in range(SPEED_RUNS):
        rc, log, wall, cpu = timed(whole, env)
        if rc != 0:
            return f"failed: {last_line(log)}"
        rc, log, start_wall, start_cpu = timed(first, env)
        if rc != 0:
            return f"failed: one picture: {last_line(log)}"
        decoded = frames - 1
        run = (decoded / (wall - start_wall), (cpu - start_cpu) / decoded * 1000)
        best = run if best is None or run[0] > best[0] else best
    assert best is not None
    return best


def speed(rate: tuple[float, float] | str) -> str:
    return (
        rate if isinstance(rate, str) else f"pass: {rate[0]:.1f} fps, {rate[1]:.2f} ms CPU a frame"
    )


def native_args(codec: str) -> list[str] | None:
    """Our ffmpeg's own decoder for the box's engine, as the driver picks its backend."""
    if MPP_SERVICE.exists():
        return ["-c:v", f"{codec}_rkmpp"]
    if any((PLATFORM_DRIVERS / driver).is_dir() for driver in STATELESS_DRIVERS):
        return V4L2_REQUEST
    if (PLATFORM_DRIVERS / STATEFUL_DRIVER).is_dir():
        return ["-c:v", f"{codec}_v4l2m2m"]
    return None


def native_speed(va: tuple[float, float] | str, native: tuple[float, float] | str) -> str:
    """The native path's rate, and VA's share of it."""
    if isinstance(native, str) or isinstance(va, str):
        return speed(native)
    return f"{speed(native)}; VA at {va[0] / native[0]:.0%} of it"


def speed_case(setup: Setup, name: str, clip: Clip, offers: set[str]) -> Iterator[Line]:
    """Each client decodes the clip to nothing, as fast as the engine and the copies let it."""
    path = setup.clips / f"{name}.{clip.container}"
    codec = name.removeprefix("speed-")
    if f"{clip.profile}/VLD" not in offers:
        yield f"speed.ffmpeg.{codec}", "unoffered"
        yield f"speed.gstreamer.{codec}", "unoffered"
        return
    if not path.exists():
        yield f"speed.ffmpeg.{codec}", "no clip"
        return
    ffmpeg = ["ffmpeg", "-nostdin", "-v", "error"]
    whole, first = ["-f", "null", "-"], ["-frames:v", "1", "-f", "null", "-"]
    va_input = ffmpeg + decode_args(setup) + ["-i", str(path)]
    va = best_rate(va_input + whole, va_input + first, clip.frames, setup.env())
    yield f"speed.ffmpeg.{codec}", speed(va)
    native = native_args(codec)
    if native is None:
        yield f"speed.native.{codec}", "not run: no native path to this engine"
    else:
        native_input = ffmpeg + native + ["-i", str(path)]
        yield f"speed.native.{codec}", native_speed(
            va, best_rate(native_input + whole, native_input + first, clip.frames, setup.env())
        )
    element = gst_decoder(clip.profile)
    if element is None or not gst_element(setup, element):
        yield f"speed.gstreamer.{codec}", "not run: no GStreamer va decoder for it"
        return
    gst = ["gst-launch-1.0", "-q", "filesrc", f"location={path}", "!", "parsebin", "!", element]
    sink = ["!", "fakevideosink", "sync=false"]
    yield f"speed.gstreamer.{codec}", speed(
        best_rate(
            gst + sink, gst + ["!", "identity", "eos-after=1"] + sink, clip.frames, setup.env()
        )
    )


def probe_case(setup: Setup) -> Iterator[Line]:
    if not setup.probe.exists():
        yield "probe.initialize", f"no {setup.probe}"
        return
    rc, log = run([str(setup.probe), setup.device], env=setup.env())
    for line in log.splitlines():
        key, _, value = line.partition(" ")
        if key.startswith("probe."):
            yield key, value
