#!/usr/bin/env python3
"""A desktop session on a box: tests/session_check.py run there against the installed package and
the session a user is logged into, with clips mpv plays in it.

On the host:
  desktop.py --box root@<box> [--session desktop]
The clips are made once by the host's FFmpeg into build/validate/desktop/clips; the check and the
clips go to a private directory under the box's /var/tmp, which goes on exit. Exit 1 on any FAIL.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tarfile
from pathlib import Path

from va_driver import SSH, remote

REPO = Path(__file__).resolve().parents[2]
CHECK = REPO / "tests/session_check.py"
WAYLAND_CLIENTS = (REPO / "tests/screencopy.py", REPO / "tests/covered_window.py")
CLIPS = REPO / "build/validate/desktop/clips"
CHECK_TIMEOUT = 1800
CLIP_SECONDS = 10
X265 = ["-c:v", "libx265", "-preset", "ultrafast", "-x265-params", "log-level=error"]
VPX = ["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-row-mt", "1"]
ENCODERS = {
    "h264": ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryfast"],
    "hevc": ["-pix_fmt", "yuv420p", *X265],
    "vp9": ["-pix_fmt", "yuv420p", *VPX],
    "hevc10": ["-pix_fmt", "yuv420p10le", *X265],
    "vp9p2": ["-pix_fmt", "yuv420p10le", "-profile:v", "2", *VPX],
}
SIZES = {
    "1080p60": ("1920x1080", "60"),
    "2160p30": ("3840x2160", "30"),
    "2160p60": ("3840x2160", "60"),
}
# what a session plays without a dropped frame: each codec at 1080p60, 4K30 and 4K60
CLIP_RECIPES = {
    f"{codec}-{tag}": ["-s", size, "-r", rate, *encoder]
    for codec, encoder in ENCODERS.items()
    for tag, (size, rate) in SIZES.items()
}

# four flat quadrants, to tell by its colours that the screen shows the video, and all of it
QUADRANTS = "quadrants.mkv"
QUADRANT = "s=960x540:r=60:d=10"
QUADRANTS_FILTER = (
    f"color=red:{QUADRANT}[a];color=lime:{QUADRANT}[b];[a][b]hstack[top];"
    f"color=blue:{QUADRANT}[c];color=white:{QUADRANT}[d];[c][d]hstack[bottom];"
    "[top][bottom]vstack,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
)
# a 10-bit grey ramp across the picture, each of its codes about two columns wide
RAMP = "hevc10-ramp.mkv"
RAMP_FILTER = (
    "color=black:s=1920x1080:r=60:d=10,format=yuv420p10le,"
    "geq=lum='64+876*(X+0.5)/W':cb=512:cr=512"
)
# grey, its top 32 lines red and its bottom 32 blue: 4K to be AFBC, 1080p whose coded picture is taller
BANDS = {"hevc-2160p-bands.mkv": "3840x2160", "hevc-1080p-bands.mkv": "1920x1080"}
BANDS_FILTER = (
    "color=gray:s=SIZE:r=30:d=10,drawbox=h=32:color=red:t=fill,"
    "drawbox=y=ih-32:h=32:color=blue:t=fill,scale=out_color_matrix=bt709:out_range=tv,"
    "format=yuv420p"
)
# the quadrants in 4K, to be AFBC, a second key frame far off
QUADRANTS_4K = "hevc-2160p-quadrants.mkv"
QUADRANTS_4K_FILTER = QUADRANTS_FILTER.replace(QUADRANT, QUADRANT.replace("960x540", "1920x1080"))
KEY_FRAME_FAR_OFF = ["-g", "360"]
# one grey a picture, eight in turn, to tell a picture from its neighbours: 4K to be AFBC
GREYS_4K = "hevc-2160p-greys.mp4"
# a picture sought just before an open group's key frame shows that one, a fault of its own
CLOSED_GROUPS = ["-g", "60", "-tag:v", "hvc1", "-x265-params", "log-level=error:open-gop=0"]
GREYS_4K_FILTER = (
    "color=black:s=3840x2160:r=60:d=5,format=yuv420p,geq=lum='24+26*mod(N,8)':cb=128:cr=128"
)
# the quadrants again for a stream that changes its depth, the 10-bit part mirrored to tell it by
UPRIGHT, MIRRORED = "upright-8bit.m4s", "mirrored-10bit.m4s"
MIRRORED_FILTER = QUADRANTS_FILTER.replace("format=yuv420p", "hflip,format=yuv420p10le")
# in 4K too, whose 8 bits a decoder writes as AFBC and its 10 may not
UPRIGHT_4K, MIRRORED_4K = "upright-8bit-4k.m4s", "mirrored-10bit-4k.m4s"
MIRRORED_4K_FILTER = QUADRANTS_4K_FILTER.replace("format=yuv420p", "hflip,format=yuv420p10le")
SEGMENT = ["-t", "4", "-tag:v", "hvc1", "-f", "mp4"]
SEGMENT += ["-movflags", "frag_keyframe+empty_moov+default_base_moof"]
BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def encode(arguments: list[str], clip: Path) -> None:
    """The clip under its name only once it is whole: an encode cut short leaves none."""
    unfinished = CLIPS.parent / f"unfinished-{clip.name}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *arguments, str(unfinished)], check=True)
    unfinished.rename(clip)


def make_pictures() -> None:
    """The still clips a check knows the colours of."""
    for name, source, encoder, muxing in (
        (QUADRANTS, QUADRANTS_FILTER, "h264", []),
        (RAMP, RAMP_FILTER, "hevc10", []),
        *((name, BANDS_FILTER.replace("SIZE", size), "hevc", []) for name, size in BANDS.items()),
        (QUADRANTS_4K, QUADRANTS_4K_FILTER, "hevc", KEY_FRAME_FAR_OFF),
        (GREYS_4K, GREYS_4K_FILTER, "hevc", CLOSED_GROUPS),
        (UPRIGHT, QUADRANTS_FILTER, "hevc", SEGMENT),
        (MIRRORED, MIRRORED_FILTER, "hevc10", SEGMENT),
        (UPRIGHT_4K, QUADRANTS_4K_FILTER, "hevc", SEGMENT),
        (MIRRORED_4K, MIRRORED_4K_FILTER, "hevc10", SEGMENT),
    ):
        path = CLIPS / name
        if path.exists():
            continue
        coding = [*BT709, "-color_range", "tv", *ENCODERS[encoder], "-g", "120"]
        encode(["-filter_complex", source, *coding, *muxing], path)


def make_clips() -> None:
    CLIPS.mkdir(parents=True, exist_ok=True)
    for name, recipe in CLIP_RECIPES.items():
        path = CLIPS / f"{name}.mp4"
        if path.exists():
            continue
        size, rate = recipe[1], recipe[3]
        source = f"testsrc2=size={size}:rate={rate}:duration={CLIP_SECONDS}"
        encode(["-f", "lavfi", "-i", source, *recipe[4:]], path)


def send(box: str, box_dir: str) -> None:
    untar = subprocess.Popen(SSH + [box, f"tar -x -C {box_dir}"], stdin=subprocess.PIPE)
    assert untar.stdin
    with tarfile.open(fileobj=untar.stdin, mode="w|") as tar:
        tar.add(CHECK, CHECK.name)
        for client in WAYLAND_CLIENTS:
            tar.add(client, client.name)
        tar.add(CLIPS, "clips")
    untar.stdin.close()
    if untar.wait() != 0:
        sys.exit(f"could not copy the check to {box}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--box", required=True, help="the box, as ssh reaches it")
    parser.add_argument("--session", default="desktop", help="the session: session/<name>/")
    args = parser.parse_args()
    make_clips()
    make_pictures()
    made = remote(args.box, "mktemp -d /var/tmp/tvb-desktop.XXXXXX", capture=True)
    box_dir = made.stdout.strip()
    if made.returncode != 0 or not box_dir:
        sys.exit(f"could not reach {args.box}")
    try:
        send(args.box, box_dir)
        check = (
            f"chmod 755 {box_dir} {box_dir}/clips && chmod 644 {box_dir}/clips/* && "
            f"python3 {box_dir}/{CHECK.name} {args.session} --box --clips {box_dir}/clips"
        )
        return remote(args.box, check, timeout=CHECK_TIMEOUT).returncode
    finally:
        remote(args.box, f"rm -rf -- {box_dir}", timeout=30)


if __name__ == "__main__":
    sys.exit(main())
