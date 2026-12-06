"""Encoding through VA, read back against the source."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from common import CLIP_RATE, ENCODES, ENCODE_FLOOR_DB, Line, SIZE, Setup, last_line, run

# encode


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
