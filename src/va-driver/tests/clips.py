"""The clips the suite decodes: made with FFmpeg's encoders, or fetched from FATE."""

from __future__ import annotations

import hashlib
import http.client
import time
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from common import CASE_TIMEOUT, CLIP_RATE, JPEG_FRAMES, Line, SIZE, last_line, run

FRAMES = 30
# not a multiple of any block size: the crop and the padding both get exercised
ODD_SIZE = "642x362"

X264 = ["-c:v", "libx264", "-preset", "veryfast"]
X265 = ["-c:v", "libx265", "-preset", "ultrafast", "-x265-params", "log-level=0"]
VPX9 = ["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8"]
VPX9_TOOLS = ["-c:v", "libvpx-vp9", "-deadline", "good", "-cpu-used", "4", "-b:v", "2M"]
VPX8 = ["-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "8"]
MPEG2 = ["-c:v", "mpeg2video", "-q:v", "3", "-bf", "2"]
MPEG4 = ["-c:v", "mpeg4", "-q:v", "3"]
H263_SIZE = "352x288"
FATE = "https://fate-suite.ffmpeg.org/"
# the FATE server resets or refuses a connection now and then, for seconds
FETCH_TRIES = 3
FETCH_PAUSE_S = 5
# up and down, as a site's player switches; widths whose I420 rows GStreamer writes unpadded, so
# its checksums meet FFmpeg's
SWITCH_SIZES = ("640x360", "1280x720", "640x360")


@dataclass(frozen=True)
class Clip:
    """A synthetic clip, the VA profile that decodes it, and whether it is 10-bit."""

    profile: str
    container: str
    encoder: list[str]
    size: str = SIZE
    ten_bit: bool = False
    frames: int = FRAMES
    # a FATE sample, its path in the suite and its SHA-256, in place of an encode
    fate: str = ""
    sha256: str = ""
    # sizes the clip changes to mid-stream, a key frame and its frames each: a context each in
    # FFmpeg, so its decode is judged, not its rebuilt headers or mapped controls
    switch: tuple[str, ...] = ()
    # FFmpeg's lavfi source, in place of testsrc2
    source: str = ""


CLIPS: dict[str, Clip] = {
    "h264-high": Clip("H264High", "mp4", X264 + ["-profile:v", "high", "-bf", "2"]),
    "h264-main-cavlc": Clip("H264Main", "mp4", X264 + ["-profile:v", "main", "-coder", "0"]),
    "h264-baseline": Clip("H264ConstrainedBaseline", "mp4", X264 + ["-profile:v", "baseline"]),
    "h264-slices": Clip("H264High", "mp4", X264 + ["-x264-params", "slices=4", "-bf", "3"]),
    "h264-weighted": Clip("H264High", "mp4", X264 + ["-x264-params", "weightb=1:weightp=2"]),
    "h264-scaling": Clip("H264High", "mp4", X264 + ["-x264-params", "cqm=jvt", "-bf", "2"]),
    "h264-mbaff": Clip(
        "H264High", "mp4", X264 + ["-flags", "+ildct+ilme", "-x264-params", "tff=1"]
    ),
    "h264-refs": Clip("H264High", "mp4", X264 + ["-refs", "6", "-bf", "3", "-b_strategy", "2"]),
    "h264-odd": Clip("H264High", "mp4", X264 + ["-bf", "2"], size=ODD_SIZE),
    "h264-high10": Clip(
        "H264High10", "mp4", X264 + ["-profile:v", "high10", "-bf", "2"], ten_bit=True
    ),
    "hevc-main": Clip("HEVCMain", "mp4", X265),
    "hevc-odd": Clip("HEVCMain", "mp4", X265, size=ODD_SIZE),
    "hevc-slices": Clip("HEVCMain", "mp4", X265[:-1] + ["log-level=0:slices=4"]),
    "hevc-scaling": Clip("HEVCMain", "mp4", X265[:-1] + ["log-level=0:scaling-list=default"]),
    "hevc-main10": Clip("HEVCMain10", "mp4", X265, ten_bit=True),
    # 4K HEVC whose first key frame passes the 4 MiB floor and fits the coded area: a driver that
    # gives every picture a fixed 4 MiB drops it, one that sizes the buffer by the picture decodes it
    "hevc-bigkey": Clip(
        "HEVCMain",
        "mp4",
        X265 + ["-crf", "24"],
        size="3840x2160",
        frames=1,
        source=f"testsrc2=size=3840x2160:rate={CLIP_RATE},noise=alls=100",
    ),
    "vp9-p0": Clip("VP9Profile0", "webm", VPX9),
    "vp9-odd": Clip("VP9Profile0", "webm", VPX9, size=ODD_SIZE),
    "vp9-p2": Clip("VP9Profile2", "webm", VPX9 + ["-profile:v", "2"], ten_bit=True),
    # hidden alt-refs, compound prediction, segmentation, two tile columns
    "vp9-tools": Clip("VP9Profile0", "webm", VPX9_TOOLS, size="1280x720"),
    "vp9-switch": Clip("VP9Profile0", "ivf", VPX9, switch=SWITCH_SIZES),
    "h264-switch": Clip("H264High", "h264", X264 + ["-bf", "2"], switch=SWITCH_SIZES),
    "hevc-switch": Clip("HEVCMain", "hevc", X265, switch=SWITCH_SIZES),
    "vp8": Clip("VP8Version0_3", "webm", VPX8),
    "vp8-odd": Clip("VP8Version0_3", "webm", VPX8, size=ODD_SIZE),
    "mpeg2": Clip("MPEG2Main", "mpg", MPEG2),
    "mpeg2-odd": Clip("MPEG2Main", "mpg", MPEG2, size=ODD_SIZE),
    "mpeg2-interlaced": Clip(
        "MPEG2Main", "mpg", MPEG2 + ["-flags", "+ildct+ilme", "-vf", "setfield=tff"]
    ),
    "jpeg": Clip(
        "JPEGBaseline", "avi", ["-c:v", "mjpeg", "-q:v", "3"], frames=JPEG_FRAMES, size=SIZE
    ),
    "mpeg4-sp": Clip("MPEG4Simple", "mp4", MPEG4),
    "mpeg4-odd": Clip("MPEG4Simple", "mp4", MPEG4, size=ODD_SIZE),
    # resync markers: video packets inside each VOP
    "mpeg4-packets": Clip("MPEG4Simple", "mp4", MPEG4 + ["-ps", "2000"]),
    "mpeg4-asp": Clip("MPEG4AdvancedSimple", "mp4", MPEG4 + ["-bf", "2", "-flags", "+qpel"]),
    "mpeg4-matrix": Clip("MPEG4AdvancedSimple", "mp4", MPEG4 + ["-bf", "1", "-mpeg_quant", "1"]),
    "mpeg4-interlaced": Clip(
        "MPEG4AdvancedSimple", "mp4", MPEG4 + ["-bf", "1", "-flags", "+ildct+ilme"]
    ),
    "h263": Clip("H263Baseline", "h263", ["-c:v", "h263", "-q:v", "3"], size=H263_SIZE),
    # GOB headers: each GOB a run of its own on Cedrus
    "h263-gobs": Clip(
        "H263Baseline", "h263", ["-c:v", "h263", "-q:v", "3", "-ps", "1000"], size=H263_SIZE
    ),
    "vc1-ap": Clip(
        "VC1Advanced",
        "vc1",
        [],
        fate="vc1/SA20021.vc1",
        sha256="99098ebb84a71b3a62d48988d79169843d73dbfd12c620961ab5f1973a9f1b05",
    ),
    "vc1-ap-slices": Clip(
        "VC1Advanced",
        "vc1",
        [],
        fate="vc1/SA10143.vc1",
        sha256="5d4a5dff66ca45f32331810fc7f845ab0600850a0ee97d05db32572bb588222e",
    ),
    "vc1-ap-interlaced": Clip(
        "VC1Advanced",
        "vc1",
        [],
        fate="vc1/ilaced_twomv.vc1",
        sha256="8052c6f2514d7b9e0e6322b4cde440a590cbf6c7e97487336eafa4145ba74d30",
    ),
    "vc1-main": Clip(
        "VC1Main",
        "rcv",
        [],
        fate="vc1/SMM0005.rcv",
        sha256="2de6e6efe960bb0d93b0bfc0229e0b3b1fcdca72eb4b3e290de5f24fafa456f9",
    ),
    "vc1-main-multires": Clip(
        "VC1Main",
        "rcv",
        [],
        fate="vc1/SMM0015.rcv",
        sha256="67baabd762ed35f70cd70c492e83e8744d068a5a567d9b19cc509851bf9f1d44",
    ),
}
# a closed key frame every RECOVERY_GOP pictures: a start damaged recovers at the second
RECOVERY_GOP = 10
GOP = [str(RECOVERY_GOP)]
RECOVERY_CLIPS: dict[str, Clip] = {
    "h264-recover": Clip(
        "H264High",
        "mp4",
        X264 + ["-bf", "2", "-g", *GOP, "-keyint_min", *GOP, "-sc_threshold", "0"],
    ),
    "hevc-recover": Clip(
        "HEVCMain",
        "mp4",
        X265[:-1]
        + [f"log-level=0:keyint={RECOVERY_GOP}:min-keyint={RECOVERY_GOP}:scenecut=0:open-gop=0"],
    ),
    "vp9-recover": Clip("VP9Profile0", "webm", VPX9 + ["-g", *GOP, "-keyint_min", *GOP]),
}
# open GOPs: a seek begins at a CRA picture, the pictures before it in output order left out. The
# order count wraps at 256, so the starts fall in both halves of its range
SEEK_GOP = 30
OPEN_X264 = X264 + ["-bf", "3", "-x264-params"]
OPEN_X264 += [f"open-gop=1:keyint={SEEK_GOP}:min-keyint={SEEK_GOP}:scenecut=0:b-adapt=0"]
SEEK_CLIPS: dict[str, Clip] = {
    "hevc-open-gop": Clip(
        "HEVCMain",
        "mp4",
        X265[:-1]
        + [
            f"log-level=0:keyint={SEEK_GOP}:min-keyint={SEEK_GOP}:scenecut=0:open-gop=1"
            ":bframes=4"
        ],
        frames=8 * SEEK_GOP,
    ),
    "h264-open-gop": Clip("H264High", "mp4", OPEN_X264, frames=8 * SEEK_GOP),
    # each picture an I picture and none an IDR but the first
    "h264-intra": Clip(
        "H264High", "mp4", OPEN_X264 + ["-force_key_frames", "expr:1"], frames=8 * SEEK_GOP
    ),
}
# closed ones, the same way: an IDR picture starts anew by itself
CLOSED_X264 = [option.replace("open-gop=1", "open-gop=0") for option in OPEN_X264]
CLOSED_SEEK_CLIPS: dict[str, Clip] = {
    "h264-closed-gop": Clip("H264High", "mp4", CLOSED_X264, frames=8 * SEEK_GOP),
}
# 4K clips each client decodes as fast as it can: frames a second and CPU time a frame, to compare
# run to run
SPEED_SIZE = "3840x2160"
# long enough that the engine's start-up, taken off, is small beside it
SPEED_FRAMES = 600
SPEED_CLIPS: dict[str, Clip] = {
    "speed-h264": Clip("H264High", "mp4", X264, size=SPEED_SIZE, frames=SPEED_FRAMES),
    "speed-hevc": Clip("HEVCMain", "mp4", X265, size=SPEED_SIZE, frames=SPEED_FRAMES),
    "speed-vp9": Clip("VP9Profile0", "webm", VPX9, size=SPEED_SIZE, frames=SPEED_FRAMES),
}


# each frame one flat colour of its own, luma and blue chroma stepped apart: the colours of frames
# a stale picture could show differ by far more than a picture's coding error
SHADE_LUMAS = 8
SHADE_CHROMAS = 8
SHADES = SHADE_LUMAS * SHADE_CHROMAS
LUMA_FIRST = 32
LUMA_STEP = 24
CHROMA_FIRST = 72
CHROMA_STEP = 16
NEUTRAL_CHROMA = 128
# past mpv's dmabuf-wayland WL_BUFFERS_WANTED, so it shows surfaces from its kept exports
SHADE_FRAMES = 60
SHADE_CLIPS = {
    "h264-shades": Clip(
        "H264High",
        "mp4",
        X264 + ["-bf", "2"],
        frames=SHADE_FRAMES,
        source=f"color=size={SIZE}:rate={CLIP_RATE},"
        f"geq=lum='{LUMA_FIRST}+{LUMA_STEP}*mod(N,{SHADE_LUMAS})'"
        f":cb='{CHROMA_FIRST}+{CHROMA_STEP}*mod(floor(N/{SHADE_LUMAS}),{SHADE_CHROMAS})'"
        f":cr={NEUTRAL_CHROMA}",
    ),
}


SHADE_SOURCE = SHADE_CLIPS["h264-shades"].source
SEEK_SHADE_FRAMES = 8 * SEEK_GOP
SEEK_SHADE_CLIPS = {
    "hevc-open-shades": Clip(
        "HEVCMain",
        "mp4",
        SEEK_CLIPS["hevc-open-gop"].encoder,
        frames=SEEK_SHADE_FRAMES,
        source=SHADE_SOURCE,
    ),
    "h264-open-shades": Clip(
        "H264High",
        "mp4",
        OPEN_X264,
        frames=SEEK_SHADE_FRAMES,
        source=SHADE_SOURCE,
    ),
}


def shade_of(frame: int) -> tuple[int, int, int]:
    """Frame n's Y, Cb, Cr."""
    luma = LUMA_FIRST + LUMA_STEP * (frame % SHADE_LUMAS)
    step = frame // SHADE_LUMAS % SHADE_CHROMAS
    return luma, CHROMA_FIRST + CHROMA_STEP * step, NEUTRAL_CHROMA


# clips


def make_clips(out: Path) -> Iterator[Line]:
    out.mkdir(parents=True, exist_ok=True)
    for name, clip in {
        **CLIPS,
        **SPEED_CLIPS,
        **RECOVERY_CLIPS,
        **SEEK_CLIPS,
        **CLOSED_SEEK_CLIPS,
        **SHADE_CLIPS,
        **SEEK_SHADE_CLIPS,
    }.items():
        path = out / f"{name}.{clip.container}"
        if path.exists():
            continue
        if clip.fate:
            yield f"clip.{name}", fetch(FATE + clip.fate, clip.sha256, path)
            continue
        if clip.switch:
            yield f"clip.{name}", make_switch(clip, path)
            continue
        pix_fmt = "yuv420p10le" if clip.ten_bit else "yuvj420p" if name == "jpeg" else "yuv420p"
        rc, log = run(
            ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi"]
            + ["-i", clip.source or f"testsrc2=size={clip.size}:rate={CLIP_RATE}"]
            + ["-frames:v", str(clip.frames)]
            + ["-pix_fmt", pix_fmt]
            + clip.encoder
            + [str(path)]
        )
        yield f"clip.{name}", "made" if rc == 0 else f"failed: {last_line(log)}"


def make_switch(clip: Clip, path: Path) -> str:
    """Each size's frames encoded apart, a key frame first, then joined in one stream: IVF's
    frames, or a raw stream's bytes, each part opening with its own parameter sets."""
    frames: list[bytes] = []
    for i, size in enumerate(clip.switch):
        part = path.with_suffix(f".{i}.{clip.container}")
        rc, log = run(
            ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi"]
            + ["-i", f"testsrc2=size={size}:rate={CLIP_RATE}", "-frames:v", str(clip.frames)]
            + ["-pix_fmt", "yuv420p"]
            + clip.encoder
            + [str(part)]
        )
        if rc != 0:
            return f"failed: {last_line(log)}"
        frames += ivf_frames(part) if clip.container == "ivf" else [part.read_bytes()]
        part.unlink()
    joined = ivf(frames, b"VP90", clip.switch[0]) if clip.container == "ivf" else b"".join(frames)
    path.write_bytes(joined)
    return "made"


def download(url: str) -> bytes | str:
    """The file's bytes, or the last try's error."""
    error = ""
    for attempt in range(FETCH_TRIES):
        if attempt:
            time.sleep(FETCH_PAUSE_S)
        try:
            with urllib.request.urlopen(url, timeout=CASE_TIMEOUT) as response:
                return response.read()
        except (OSError, http.client.HTTPException) as failure:
            error = str(failure)
    return error


def fetch(url: str, sha256: str, path: Path) -> str:
    data = download(url)
    if isinstance(data, str):
        return f"no clip: {url}, {FETCH_TRIES} tries: {data}"
    if hashlib.sha256(data).hexdigest() != sha256:
        return f"failed: {url} is not the sample pinned"
    path.write_bytes(data)
    return "made"


def ivf(frames: list[bytes], fourcc: bytes, size: str) -> bytes:
    width, height = (int(n) for n in size.split("x"))
    header = b"DKIF" + (0).to_bytes(2, "little") + (32).to_bytes(2, "little") + fourcc
    header += width.to_bytes(2, "little") + height.to_bytes(2, "little")
    header += (30).to_bytes(4, "little") + (1).to_bytes(4, "little")
    header += len(frames).to_bytes(4, "little") + bytes(4)
    body = b"".join(
        len(f).to_bytes(4, "little") + i.to_bytes(8, "little") + f for i, f in enumerate(frames)
    )
    return header + body


def ivf_frames(path: Path) -> list[bytes]:
    data = path.read_bytes()
    frames, at = [], 32
    while at + 12 <= len(data):
        size = int.from_bytes(data[at : at + 4], "little")
        frames.append(data[at + 12 : at + 12 + size])
        at += 12 + size
    return frames
