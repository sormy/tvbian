"""Decoding each clip through VA against the CPU: whole, damaged, scaled."""

from __future__ import annotations

import contextlib
import math
import re
import time
from collections.abc import Callable, Iterator
from pathlib import Path

from common import CLIP_RATE, CRASHED, Line, REFUSED, Setup, TIMED_OUT, crash, last_line, run
from clips import CLIPS, Clip, RECOVERY_GOP, SEEK_GOP

LOSSY_FLOOR_DB = 50.0
# per engine, the interrupts that prove the hardware decoded
ENGINE_IRQS = r"cedrus|vdpu|rkvdec|vdec|esparser|jpegd|video-codec"
TEN_BIT_SURFACES = ["p010le", "nv12"]
# 10-bit clips a client that shows 8-bit alone turns to NV12 by video processing, as mpv does
VPP_CLIPS = ["hevc-main10", "vp9-p2"]
VPP_TO_NV12 = "scale_vaapi=format=nv12,hwdownload,format=nv12,"
# clips whose last pictures a family's engine holds until more stream comes: FFmpeg's command line
# syncs each before sending the next, and the driver refuses what the drain cost its references.
# What comes out must be right.
HELD: dict[str, set[str]] = {
    "meson-gxl": {
        "mpeg2",
        "mpeg2-odd",
        "mpeg2-interlaced",
        "mpeg4-sp",
        "mpeg4-odd",
        "mpeg4-packets",
    }
    | {"mpeg4-asp", "mpeg4-matrix", "mpeg4-interlaced", "vc1-ap", "vc1-ap-slices"}
    | {"vc1-ap-interlaced"},
}
DAMAGE = {
    "header": r"noise=amount=if(eq(n\,0)\,{r}+20\,0)",
    "sparse": "noise=amount={r}+5000",
    "dense": "noise=amount={r}+50",
    "lost": r"noise=drop=eq(n\,1+mod({r}\,2))",
}
DAMAGE_REPEATS = 5
DAMAGE_TIMEOUT = 20
# clips whose damaged pictures FFmpeg's own decoder drops before VA sees them, its software
# decoder keeping them: their count is not the driver's
SHORT_BY_FFMPEG = {
    "jpeg": "MJPEG's Huffman tables that do not parse end the picture before vaBeginPicture",
}
# a picture's line in FFmpeg's framemd5 output: its checksum
FRAME_MD5 = re.compile(r"(?:\d+,\s*){5}([0-9a-f]{32})$", re.M)
# what a damaged clip, read back, may take beyond the clean one: a viewer's longest freeze
DAMAGE_STALL_S = 3
# a status line's "timeout 0" or "timeout=0" is a flag reading none: Rockchip's vendor decoder
# prints it as it resets after a bad picture, its recovery
KERNEL_FAULTS = re.compile(
    r"fault|timed out|time out|timeout(?![ =]0\b)|oops|BUG|WARNING|Call trace", re.I
)
# FFmpeg's word that the VA hwaccel refused a stream or a picture
HWACCEL_REFUSED = re.compile(r"Failed to (end picture decode|create decode context)|hwaccel init")


# decode


def irq_count() -> int:
    with contextlib.suppress(OSError):
        lines = Path("/proc/interrupts").read_text().splitlines()
        return sum(
            sum(int(n) for n in line.split()[1:] if n.isdigit())
            for line in lines
            if re.search(ENGINE_IRQS, line)
        )
    return 0


def decode_args(setup: Setup) -> list[str]:
    return ["-hwaccel", "vaapi", "-hwaccel_output_format", "vaapi", "-hwaccel_device", setup.device]


def framemd5(cmd: list[str], env: dict[str, str]) -> tuple[list[str], str]:
    """Each picture's checksum, and the log; a crash gives no picture, and its verdict as the log."""
    rc, out = run(cmd + ["-f", "framemd5", "-"], env=env)
    crashed = crash(cmd, rc)
    return ([], crashed) if crashed else (FRAME_MD5.findall(out), out)


def black_frame(setup: Setup, path: Path) -> str | None:
    """The checksum of a limited-range black NV12 picture at the clip's size."""
    frames, _ = framemd5(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-i", str(path)]
        + ["-vf", "lutyuv=y=16:u=128:v=128,format=nv12", "-frames:v", "1"],
        setup.env(),
    )
    return frames[0] if frames else None


def refusal_case(setup: Setup, key: str, path: Path) -> Iterator[Line]:
    """A clip the engine cannot decode: the driver refuses it, and any picture out of it is black,
    as a client flushing the surfaces it began hands them out.

    Judged by the pictures out, not the engine's interrupts: other work on a shared box moves those.
    """
    frames, log = framemd5(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error"]
        + decode_args(setup)
        + ["-i", str(path), "-vf", "hwdownload,format=nv12"],
        setup.env(),
    )
    refused = HWACCEL_REFUSED.search(log)
    black = black_frame(setup, path)
    shown = [frame for frame in frames if frame != black]
    yield key, (
        f"pass: refused, {len(frames)} black pictures out"
        if refused and not shown
        else f"failed: {len(shown)} pictures out not black,"
        f" {'refused' if refused else f'not refused: {last_line(log)}'}"
    )


def psnr_y(setup: Setup, decoded: list[str], chain: str, clip: Path, sample: str) -> float | None:
    return psnr_and_log(setup, decoded, chain, clip, sample)[0]


def psnr_and_log(
    setup: Setup, decoded: list[str], chain: str, clip: Path, sample: str
) -> tuple[float | None, str]:
    """Luma PSNR of the decoded input, through the chain, against the clip's software decode."""
    # one timebase for both, as psnr pairs pictures by time and the inputs' timebases differ
    pace = "settb=AVTB,setpts=N"
    graph = f"[0:v]{chain}format={sample},{pace}[a];[1:v]format={sample},{pace}[b];[a][b]psnr"
    cmd = ["ffmpeg", "-nostdin", "-hide_banner"] + decoded
    cmd += ["-i", str(clip), "-filter_complex", graph, "-f", "null", "-"]
    rc, log = run(cmd, env=setup.env())
    crashed = crash(cmd, rc)
    if crashed:
        return None, crashed
    found = re.search(r"PSNR y:(inf|[\d.]+)", log)
    if not found:
        return None, log
    return float("inf") if found.group(1) == "inf" else float(found.group(1)), log


def decode_case(setup: Setup, name: str, clip: Clip, offers: set[str]) -> Iterator[Line]:
    path = setup.clips / f"{name}.{clip.container}"
    key = f"decode.{name}"
    if f"{clip.profile}/VLD" not in offers:
        yield key, "unoffered"
        return
    if not path.exists():
        yield key, "no clip"
        return
    if name in REFUSED.get(setup.family, set()):
        refusal = list(refusal_case(setup, key, path))
        if refusal[0][1].startswith("pass: refused"):
            yield from refusal
            return
    if name in HELD.get(setup.family, set()):
        yield from held_case(setup, key, path)
        return
    sample = sample_format(clip)
    software = software_frames(setup, path, sample)
    irqs = irq_count()
    hardware, log, download = hardware_frames(setup, path, clip)
    engine_ran = not setup.on_box or irq_count() > irqs
    decoded = decode_args(setup) + ["-i", str(path)]
    yield key, judged(
        hardware,
        software,
        engine_ran,
        log,
        lambda: psnr_y(setup, decoded, f"{download},", path, sample),
    )


def hardware_frames(setup: Setup, path: Path, clip: Clip) -> tuple[list[str], str, str]:
    """The pictures decoded through VA and downloaded, FFmpeg's log, and the download filter."""
    sample = sample_format(clip)
    hardware: list[str] = []
    log = download = ""
    # a 10-bit config's surfaces are P010, or NV12 for a client that asks it
    for surface_format in TEN_BIT_SURFACES if clip.ten_bit else ["nv12"]:
        download = f"hwdownload,format={surface_format}"
        hardware, log = framemd5(
            ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error"]
            + decode_args(setup)
            + ["-i", str(path), "-vf", f"{download},format={sample}", "-noautoscale"],
            setup.env(),
        )
        if hardware or log.startswith(CRASHED):
            break
    return hardware, log, download


def kernel_log() -> list[str]:
    """The kernel's log lines, or none where it cannot be read."""
    rc, out = run(["dmesg"])
    return out.splitlines() if rc == 0 else []


def damage_case(setup: Setup, name: str, clip: Clip, offers: set[str]) -> Iterator[Line]:
    yield f"damage.{name}", damage_verdict(setup, name, clip, offers)


def damage_verdict(setup: Setup, name: str, clip: Clip, offers: set[str]) -> str:
    """The clip damaged every DAMAGE way, each decoded through VA and read back as a player reads it:
    none stalls past DAMAGE_STALL_S beyond the clean clip, crashes, or gives fewer pictures than
    FFmpeg's software decode of the same damage, the kernel logs no fault, and the clean clip then
    decodes to the same pictures as before.
    """
    path = setup.clips / f"{name}.{clip.container}"
    if f"{clip.profile}/VLD" not in offers or name in REFUSED.get(setup.family, set()):
        return "unoffered"
    if not path.exists():
        return "no clip"
    clean, log, download = hardware_frames(setup, path, clip)
    if log.startswith(CRASHED):
        return f"failed: the clean clip {log}"
    if not clean:
        return f"not run: the clean clip decodes no picture: {last_line(log)}"
    _, clean_s, _, _ = read_back(setup, path, download)
    kernel_before = len(kernel_log())
    decodes = damaged_decodes(setup, path, name, download)
    if isinstance(decodes, str):
        return decodes
    problems = decode_problems(decodes, name, clean_s + DAMAGE_STALL_S)
    faults = [line for line in kernel_log()[kernel_before:] if KERNEL_FAULTS.search(line)]
    after, _, _ = hardware_frames(setup, path, clip)
    problems += [f"kernel: {faults[0][:100]}"] if faults else []
    problems += [] if after == clean else ["the clean clip decodes otherwise after"]
    worst = max(took for _, took, *_ in decodes.values())
    return (
        f"failed: {', '.join(problems)}, of {len(decodes)}"
        if problems
        else f"pass: {len(decodes)} decodes, the slowest {worst:.1f} s against the clean"
        f" {clean_s:.1f} s, none crashed or short of software's pictures, the kernel quiet, the clip"
        " unchanged"
    )


# a damaged decode: its exit status, seconds, log, pictures read back, and software's pictures
DamagedDecode = tuple[int, float, str, int, int]


def decode_problems(decodes: dict[str, DamagedDecode], name: str, limit: float) -> list[str]:
    """Each way the damaged decodes failed: too slow, crashed, or short of software's pictures."""
    slow = [d for d, (rc, took, *_) in decodes.items() if rc == TIMED_OUT or took > limit]
    crashed = [d for d, (rc, *_) in decodes.items() if crash(["ffmpeg"], rc)]
    short = [
        d
        for d, (rc, _, _, out, software) in decodes.items()
        if rc >= 0 and out < software and name not in SHORT_BY_FFMPEG
    ]
    problems = [f"over {limit:.1f} s on {', '.join(slow)}"] if slow else []
    problems += [f"crashed on {', '.join(crashed)}"] if crashed else []
    if short:
        _, _, log, out, software = decodes[short[0]]
        problems.append(
            f"fewer pictures than software on {', '.join(short)}, {out} of {software}:"
            f" {why_ended(log)}"
        )
    return problems


def damaged_decodes(
    setup: Setup, path: Path, name: str, download: str
) -> dict[str, DamagedDecode] | str:
    """Each damage's decode through VA, read back, by "damage repeat": its exit status, seconds, log
    and pictures, and the software decode's pictures; or why the clip could not be damaged."""
    decodes: dict[str, tuple[int, float, str, int, int]] = {}
    for damage, bsf in DAMAGE.items():
        for r in range(DAMAGE_REPEATS):
            damaged = setup.work / f"damaged-{name}-{damage}-{r}.mkv"
            rc, log = run(
                ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-c", "copy"]
                + ["-bsf:v", bsf.format(r=r), str(damaged)]
            )
            if rc != 0:
                return f"failed: could not damage it {damage}: {last_line(log)}"
            _, software = run(
                ["ffmpeg", "-nostdin", "-v", "error", "-i", str(damaged), "-f", "framemd5", "-"]
            )
            decodes[f"{damage} {r}"] = (
                *read_back(setup, damaged, download),
                len(FRAME_MD5.findall(software)),
            )
            damaged.unlink()
    return decodes


def why_ended(log: str) -> str:
    """FFmpeg's first failure in a log: its last lines only say the decode ended."""
    failed = [line for line in log.splitlines() if "Failed" in line]
    return failed[0][:160] if failed else last_line(log)


def read_back(setup: Setup, path: Path, download: str) -> tuple[int, float, str, int]:
    """The clip decoded through VA, each picture synced and read as a player's: exit status,
    seconds, log and pictures."""
    start = time.monotonic()
    rc, log = run(
        ["ffmpeg", "-nostdin", "-v", "error"]
        + decode_args(setup)
        + ["-i", str(path), "-vf", download, "-f", "framemd5", "-"],
        env=setup.env(),
        timeout=DAMAGE_TIMEOUT,
    )
    return rc, time.monotonic() - start, log, len(FRAME_MD5.findall(log))


def recovered_pictures(setup: Setup, damaged: Path) -> tuple[list[str], list[str], str]:
    """The damaged clip's pictures from its second key frame, through VA and in software, and VA's
    log."""
    # by timestamp, so a picture the engine drops before the key frame shifts none after it; half a
    # picture early, as Matroska's millisecond timestamps put the key frame just before its time
    recovered = f"select=gte(t\\,({RECOVERY_GOP}-0.5)/{CLIP_RATE})"
    passthrough = ["-fps_mode", "passthrough"]
    hardware, log = framemd5(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error"]
        + decode_args(setup)
        + ["-i", str(damaged), "-vf", f"hwdownload,format=nv12,format=yuv420p,{recovered}"]
        + passthrough,
        setup.env(),
    )
    software, _ = framemd5(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-threads", "1", "-i", str(damaged)]
        + ["-vf", f"format=yuv420p,{recovered}"]
        + passthrough,
        setup.env(),
    )
    return hardware, software, log


def recovery_verdict(setup: Setup, name: str, clip: Clip, offers: set[str]) -> str:
    """The clip's first packet damaged, decoded through VA: from its second key frame on, every
    picture as software decodes the same damaged clip."""
    path = setup.clips / f"{name}.{clip.container}"
    if f"{clip.profile}/VLD" not in offers or name in REFUSED.get(setup.family, set()):
        return "unoffered"
    if not path.exists():
        return "no clip"
    damaged = setup.work / f"damaged-{name}.mkv"
    rc, log = run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(path), "-c", "copy"]
        + ["-bsf:v", DAMAGE["header"].format(r=0), str(damaged)]
    )
    if rc != 0:
        return f"failed: could not damage it: {last_line(log)}"
    hardware, software, log = recovered_pictures(setup, damaged)
    damaged.unlink()
    expected = clip.frames - RECOVERY_GOP
    if len(software) != expected:
        return f"not run: software recovers {len(software)} of {expected} pictures"
    if hardware == software:
        return f"pass: {expected} pictures from the second key frame identical to software"
    same = sum(h == w for h, w in zip(hardware, software))
    return f"failed: {len(hardware)} of {expected} out, {same} identical: {last_line(log)}"


def recovery_case(setup: Setup, name: str, clip: Clip, offers: set[str]) -> Iterator[Line]:
    yield f"damage.{name}", recovery_verdict(setup, name, clip, offers)


def sample_format(clip: Clip) -> str:
    return "yuv420p10le" if clip.ten_bit else "yuv420p"


def software_frames(setup: Setup, path: Path, sample: str) -> list[str]:
    # one thread, as the test engine runs: FFmpeg's MPEG-4 decoder predicts interlaced B-VOPs
    # otherwise when frame-threaded
    # -noautoscale: each picture at its own size, as a switch clip changes it
    frames, _ = framemd5(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-threads", "1"]
        + ["-i", str(path), "-pix_fmt", sample, "-noautoscale"],
        setup.env(),
    )
    return frames


def vpp_case(setup: Setup, offers: set[str]) -> Iterator[Line]:
    """A 10-bit decode turned to NV12 on its surfaces, against the clip's software decode."""
    for name in VPP_CLIPS:
        clip = CLIPS[name]
        path = setup.clips / f"{name}.{clip.container}"
        key = f"vpp.{name}"
        if f"{clip.profile}/VLD" not in offers or "None/VideoProc" not in offers:
            yield key, "unoffered"
            continue
        decoded = decode_args(setup) + ["-i", str(path)]
        y, log = psnr_and_log(setup, decoded, VPP_TO_NV12, path, "yuv420p")
        if y is None:
            yield key, f"failed: {last_line(log)}"
        else:
            yield key, f"{'pass' if y >= LOSSY_FLOOR_DB else 'failed'}: Y PSNR {y} dB"


def judged(
    hardware: list[str],
    software: list[str],
    engine_ran: bool,
    log: str,
    psnr: Callable[[], float | None],
) -> str:
    """A decode's verdict: identical to software, or close enough by luma PSNR."""
    if not hardware:
        return f"failed: no frames: {last_line(log)}"
    if len(hardware) != len(software):
        return f"failed: {len(hardware)} of {len(software)} frames"
    if not engine_ran:
        return "failed: decoded, but the engine's interrupts did not move"
    if hardware == software:
        return f"pass: {len(hardware)} of {len(software)} identical"
    y = psnr()
    verdict = "pass" if y is not None and y >= LOSSY_FLOOR_DB else "failed"
    return f"{verdict}: {len(hardware)} frames, Y PSNR {y} dB"


def luma_by_pts(
    setup: Setup, decode: list[str], path: Path, chain: str, size: int
) -> tuple[dict[str, bytes], str]:
    """Each picture's luma, keyed by its timestamp, as showinfo saw it go out, and the log; a crash
    gives no picture, and its verdict as the log."""
    raw = setup.work / "luma.raw"
    raw.unlink(missing_ok=True)
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "info"] + decode + ["-i", str(path)]
    cmd += ["-vf", f"{chain}format=gray,showinfo", "-f", "rawvideo", "-y", str(raw)]
    rc, log = run(cmd, env=setup.env())
    crashed = crash(cmd, rc)
    if crashed:
        return {}, crashed
    data = raw.read_bytes() if raw.exists() else b""
    stamps = re.findall(r"\bn:\s*\d+\s+pts:\s*(-?\d+)", log)
    return {pts: data[i * size : (i + 1) * size] for i, pts in enumerate(stamps)}, log


def luma_psnr(a: bytes, b: bytes) -> float:
    squares = sum((x - y) * (x - y) for x, y in zip(a, b))
    return float("inf") if not squares else 10 * math.log10(255 * 255 * len(a) / squares)


def held_case(setup: Setup, key: str, path: Path) -> Iterator[Line]:
    rc, probe = run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height"]
        + ["-of", "csv=s=x:p=0", str(path)]
    )
    size = re.search(r"(\d+)x(\d+)", probe)
    if not size:
        yield key, f"failed: no size from ffprobe: {last_line(probe)}"
        return
    width, height = int(size.group(1)), int(size.group(2))
    software, _ = luma_by_pts(setup, ["-threads", "1"], path, "", width * height)
    hardware, log = luma_by_pts(
        setup, decode_args(setup), path, "hwdownload,format=nv12,", width * height
    )
    if not hardware:
        yield key, f"failed: no frames: {last_line(log)}"
        return
    unknown = [pts for pts in hardware if pts not in software]
    if unknown:
        yield key, f"failed: pictures at {unknown[:4]} that software never shows"
        return
    worst = min(luma_psnr(hardware[pts], software[pts]) for pts in hardware)
    verdict = "pass" if worst >= LOSSY_FLOOR_DB else "failed"
    yield key, (
        f"{verdict}: {len(hardware)} of {len(software)} out, the rest refused; "
        f"worst Y PSNR {worst:.1f} dB"
    )


def seek_verdict(setup: Setup, name: str, clip: Clip, offers: set[str]) -> str:
    """The clip sought to each key frame but the first: every picture from there on as software
    decodes it from the same seek."""
    path = setup.clips / f"{name}.{clip.container}"
    if f"{clip.profile}/VLD" not in offers or name in REFUSED.get(setup.family, set()):
        return "unoffered"
    if not path.exists():
        return "no clip"
    starts = range(SEEK_GOP, clip.frames, SEEK_GOP)
    broken = []
    for start in starts:
        ffmpeg = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error"]
        sought = ["-ss", f"{start / CLIP_RATE:.6f}", "-i", str(path), "-fps_mode", "passthrough"]
        hardware, log = framemd5(
            ffmpeg + decode_args(setup) + [*sought, "-vf", "hwdownload,format=nv12,format=yuv420p"],
            setup.env(),
        )
        software, _ = framemd5([*ffmpeg, *sought, "-vf", "format=yuv420p"], setup.env())
        if len(software) != clip.frames - start:
            return f"not run: software gives {len(software)} pictures from {start}"
        same = sum(h == w for h, w in zip(hardware, software))
        if hardware != software:
            why = f" ({log})" if log.startswith(CRASHED) else ""
            broken.append(f"{same} of {len(software)} from {start}{why}")
    if broken:
        return f"failed: identical {', '.join(broken)}"
    return f"pass: identical from each of {len(starts)} key frames"


def seek_case(setup: Setup, name: str, clip: Clip, offers: set[str]) -> Iterator[Line]:
    yield f"seek.{name}", seek_verdict(setup, name, clip, offers)
