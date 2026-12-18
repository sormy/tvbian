"""Every Android key layout in a stock eMMC image, raw or xz, read as a stream.

Each ext4 the image holds is cut out to a scratch file, its key layout folders copied by
e2tools' `e2ls` and `e2cp`, and the cut deleted: one filesystem on disk at a time.
"""

from __future__ import annotations

import io
import lzma
import shutil
import struct
import subprocess
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

BLOCK = 4096
SUPERBLOCK = 1024
EXT4_MAGIC = b"\x53\xef"
MAGIC_AT = SUPERBLOCK + 0x38
BLOCKS_AT = SUPERBLOCK + 0x04
LOG_SIZE_AT = SUPERBLOCK + 0x18
VOLUME_AT = slice(SUPERBLOCK + 0x78, SUPERBLOCK + 0x88)
LARGEST_LOG_SIZE = 6
LAYOUT_FOLDERS = (
    "/system/usr/keylayout",
    "/usr/keylayout",
    "/vendor/usr/keylayout",
    "/odm/usr/keylayout",
    "/product/usr/keylayout",
)
HID_LAYOUT = "Vendor_"


class ExtractError(Exception):
    pass


@dataclass(frozen=True)
class Filesystem:
    offset: int
    size: int
    volume: str


def superblock(block: bytes, offset: int) -> Filesystem | None:
    """An ext4 starting at this block: its magic, a block size ext4 allows, its volume name."""
    if len(block) < BLOCK or block[MAGIC_AT : MAGIC_AT + 2] != EXT4_MAGIC:
        return None
    (blocks,) = struct.unpack_from("<I", block, BLOCKS_AT)
    (log_size,) = struct.unpack_from("<I", block, LOG_SIZE_AT)
    if log_size > LARGEST_LOG_SIZE or not blocks:
        return None
    volume = block[VOLUME_AT].rstrip(b"\0").decode(errors="replace")
    return Filesystem(offset, blocks * (SUPERBLOCK << log_size), volume)


def opened(image: Path) -> io.BufferedIOBase:
    return lzma.open(image) if image.suffix == ".xz" else image.open("rb")


def filesystems(stream: io.BufferedIOBase, scratch: Path) -> Iterator[tuple[Filesystem, Path]]:
    """Each ext4 in the stream, cut to a scratch file that lives until the next one is read."""
    offset = 0
    while block := stream.read(BLOCK):
        found = superblock(block, offset)
        offset += len(block)
        if found is None:
            continue
        cut = scratch / "filesystem.ext4"
        with cut.open("wb") as out:
            out.write(block[: found.size])
            left = found.size - len(block)
            while left > 0 and (piece := stream.read(min(left, 1 << 22))):
                out.write(piece)
                left -= len(piece)
                offset += len(piece)
        yield found, cut
        cut.unlink()


def e2(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(arguments, capture_output=True, text=True, check=False)


def copy_layouts(cut: Path, name: str, out: Path) -> int:
    copied = 0
    for folder in LAYOUT_FOLDERS:
        listing = e2("e2ls", f"{cut}:{folder}")
        files = (
            [f for f in listing.stdout.split() if f.endswith(".kl")]
            if not listing.returncode
            else []
        )
        for file in (f for f in files if not f.startswith(HID_LAYOUT)):
            target = out / name / folder.strip("/").replace("/", "_") / file
            target.parent.mkdir(parents=True, exist_ok=True)
            if e2("e2cp", f"{cut}:{folder}/{file}", str(target)).returncode:
                raise ExtractError(f"e2cp failed on {name}:{folder}/{file}")
            copied += 1
    return copied


def extract(image: Path, out: Path) -> list[tuple[Filesystem, int]]:
    """Each filesystem found and how many layouts it gave, into out/<n>-<volume>/<folder>/."""
    if shutil.which("e2ls") is None or shutil.which("e2cp") is None:
        raise ExtractError("needs e2tools' e2ls and e2cp: ./build.sh tool e2tools")
    found: list[tuple[Filesystem, int]] = []
    with opened(image) as stream, tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        for index, (filesystem, cut) in enumerate(filesystems(stream, Path(scratch))):
            name = f"{index}-{filesystem.volume.strip('/') or 'root'}"
            found.append((filesystem, copy_layouts(cut, name, out)))
    return found
