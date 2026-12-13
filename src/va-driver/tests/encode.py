"""Encoding through VA, read back against the source."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from common import CLIP_RATE, ENCODES, ENCODE_FLOOR_DB, Line, SIZE, Setup, last_line, run

# encode

START_CODE = re.compile(rb"\x00\x00\x01")
KEY_INTERVAL = 10


@dataclass(frozen=True)
class NalRule:
    """A codec's NAL units: the type from the byte after a start code, which carry a picture, which
    are an IDR's, and the parameter sets an IDR needs ahead of it."""

    type_of: Callable[[int], int]
    picture_types: range
    idr_types: frozenset[int]
    headers: frozenset[int]


NAL_RULES = {
    "h264": NalRule(lambda byte: byte & 0x1F, range(1, 6), frozenset({5}), frozenset({7, 8})),
    "hevc": NalRule(
        lambda byte: byte >> 1 & 0x3F, range(0, 32), frozenset({19, 20}), frozenset({32, 33, 34})
    ),
}


def encode_case(setup: Setup, name: str, offers: set[str], rate: list[str]) -> Iterator[Line]:
    wanted, encoder, extension, frames = ENCODES[name]
    key = f"encode.{name}{'.cbr' if rate else ''}"
    if not wanted & offers:
        yield key, "unoffered"
        return
    out = setup.work / f"{name}{'-cbr' if rate else ''}.{extension}"
    source = f"testsrc2=size={SIZE}:rate={CLIP_RATE}"
    rc, log = run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-y"]
        + ["-init_hw_device", f"vaapi=va:{setup.device}", "-filter_hw_device", "va"]
        + ["-f", "lavfi", "-i", source, "-frames:v", str(frames)]
        + ["-vf", "format=nv12,hwupload", "-c:v", encoder]
        + rate
        + [str(out)],
        env=setup.env(),
    )
    if rc != 0 and "RC mode" in log:
        yield key, "unoffered: the engine takes no such rate control"
        return
    if rc != 0 or not out.exists():
        yield key, f"failed: {last_line(log)}"
        return
    count, y = compare_with_source(out, source, frames, setup.work)
    passed = count == frames and y >= ENCODE_FLOOR_DB
    verdict = "pass" if passed else "failed"
    yield key, f"{verdict}: {count} of {frames} frames, Y PSNR {y} dB, {out.stat().st_size} bytes"
    rc, size = run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height"]
        + ["-of", "csv=p=0:s=x", str(out)]
    )
    size = size.strip()
    yield f"{key}.size", "pass: " + size if size == SIZE else f"failed: {size}, asked {SIZE}"


def compare_with_source(encoded: Path, source: str, frames: int, work: Path) -> tuple[int, float]:
    """Frames decoded back, and their luma PSNR against the source, both as raw pictures."""
    decoded, original = work / "decoded.yuv", work / "original.yuv"
    raw = ["-pix_fmt", "yuv420p", "-f", "rawvideo", "-y"]
    width, height = (int(n) for n in SIZE.split("x"))
    crop = ["-vf", f"crop={width}:{height}:0:0"]
    run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(encoded)] + crop + raw + [str(decoded)])
    run(
        ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", source]
        + ["-frames:v", str(frames)]
        + raw
        + [str(original)]
    )
    count = decoded.stat().st_size // (width * height * 3 // 2) if decoded.exists() else 0
    yuv = ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", SIZE]
    rc, log = run(
        ["ffmpeg", "-nostdin", "-hide_banner"]
        + yuv
        + ["-i", str(decoded)]
        + yuv
        + ["-i", str(original), "-filter_complex", "psnr", "-f", "null", "-"]
    )
    found = re.search(r"PSNR y:([\d.]+|inf)", log)
    return count, (
        float("inf")
        if found and found.group(1) == "inf"
        else float(found.group(1)) if found else 0.0
    )


def nal_types(stream: bytes, type_of: Callable[[int], int]) -> list[int]:
    return [type_of(stream[m.end()]) for m in START_CODE.finditer(stream) if m.end() < len(stream)]


def idrs_and_bare(types: list[int], rule: NalRule) -> tuple[int, int]:
    """The IDRs, a picture's slices counted once, and those without the parameter sets among the
    units since the picture before: an SEI may come between."""
    idrs = bare = 0
    since_picture: set[int] = set()
    previous = None
    for t in types:
        if t in rule.idr_types and previous not in rule.idr_types:
            idrs += 1
            bare += not rule.headers <= since_picture
        if t in rule.picture_types:
            since_picture = set()
        else:
            since_picture.add(t)
        previous = t
    return idrs, bare


def idr_headers_case(setup: Setup, name: str, offers: set[str]) -> Iterator[Line]:
    """Every IDR a client forces opens with its parameter sets: a client recovers from one."""
    wanted, encoder, extension, frames = ENCODES[name]
    key = f"encode.{name}.idr-headers"
    if not wanted & offers:
        yield key, "unoffered"
        return
    out = setup.work / f"{name}-idr.{extension}"
    rc, log = run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-y"]
        + ["-init_hw_device", f"vaapi=va:{setup.device}", "-filter_hw_device", "va"]
        + ["-f", "lavfi", "-i", f"testsrc2=size={SIZE}:rate={CLIP_RATE}", "-frames:v", str(frames)]
        + ["-vf", "format=nv12,hwupload", "-c:v", encoder, "-bf", "0"]
        + ["-force_key_frames", f"expr:not(mod(n,{KEY_INTERVAL}))"]
        + [str(out)],
        env=setup.env(),
    )
    if rc != 0 or not out.exists():
        yield key, f"failed: {last_line(log)}"
        return
    rule = NAL_RULES[name]
    idrs, bare = idrs_and_bare(nal_types(out.read_bytes(), rule.type_of), rule)
    wanted_idrs = -(-frames // KEY_INTERVAL)
    verdict = "pass" if idrs == wanted_idrs and not bare else "failed"
    yield key, f"{verdict}: {idrs} IDRs of {wanted_idrs} forced, {bare} without headers"
