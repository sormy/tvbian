#!/usr/bin/env python3
"""dtcx2 stock on every board's factory eMMC image in backup/: the tree it finds is the board's
factory_board.dtb, byte for byte. An integration test: it needs the images, which are not in git,
and a C compiler with libfdt and zlib. A board without an image is skipped.

  Usage: tests/dtcx2_stock.py [board...]
"""

from __future__ import annotations

import lzma
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DTCX2 = REPO / "src/dtcx2"
# every vendor keeps its tree in the eMMC's first 160 MiB, past Rockchip's boot partition
HEAD = 160 << 20
CHUNK = 1 << 20
# the Amlogic multi-DTB entry each board's stock U-Boot picks, by its boot log
MULTI_ENTRY = {"h96max-m20": ["gxlx2", "2g"]}


def head(image: Path, out: Path) -> None:
    with lzma.open(image) as source, out.open("wb") as sink:
        while sink.tell() < HEAD and (chunk := source.read(CHUNK)):
            sink.write(chunk)


def check(board: str, tmp: Path) -> bool:
    image = REPO / "backup" / f"{board}-stock.img.xz"
    factory = REPO / "boards" / board / "factory_board.dtb"
    if not image.is_file() or not factory.is_file():
        print(f"{board}: skipped, no image")
        return True
    disk, found = tmp / f"{board}.img", tmp / f"{board}.dtb"
    head(image, disk)
    run = subprocess.run(
        [str(DTCX2 / "dtcx2"), "stock", str(disk), str(found), *MULTI_ENTRY.get(board, [])],
        capture_output=True,
        text=True,
    )
    disk.unlink()
    same = run.returncode == 0 and found.read_bytes() == factory.read_bytes()
    print(f"{board}: {'same' if same else 'DIFFERS ' + run.stderr.strip()}")
    return same


def main() -> None:
    subprocess.run(["make", "-s", "-C", str(DTCX2)], check=True)
    boards = sys.argv[1:] or sorted(p.parent.name for p in REPO.glob("boards/*/board.conf"))
    with tempfile.TemporaryDirectory() as tmp:
        results = [check(board, Path(tmp)) for board in boards]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
