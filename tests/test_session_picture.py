"""tests/session_check.py's picture of a video on a plane: the planes read, the colours judged."""

from __future__ import annotations

import unittest

from screencopy import Capture, sizes
from session_check import (
    UHD_LINES,
    VideoPlane,
    is_unread,
    lines_off,
    video_plane,
    wrong_colours,
)

SCREEN = (64, 48)
RED, GREEN, BLUE = (63, 102, 240), (173, 42, 26), (32, 240, 118)
WHITE, BLACK, MAGENTA = (235, 128, 128), (16, 128, 128), (78, 214, 230)
VIDEO = VideoPlane("plane-0", 64, 36, 0, 6, 0, 1)


def screen(quadrants: tuple[tuple[int, int, int], ...], cover: bool = False) -> Capture:
    """Black bars above and below the video's quadrants, and a cover over the middle."""
    width, height = SCREEN

    def code(x: int, y: int) -> tuple[int, int, int]:
        if cover and 28 <= x < 36 and 20 <= y < 28:
            return MAGENTA
        if not VIDEO.y <= y < VIDEO.y + VIDEO.height:
            return BLACK
        return quadrants[(y >= height // 2) * 2 + (x >= width // 2)]

    luma = bytes(code(x, y)[0] for y in range(height) for x in range(width))
    chroma = bytes(
        part for y in range(0, height, 2) for x in range(0, width, 2) for part in code(x, y)[1:]
    )
    return Capture(SCREEN, SCREEN, luma + chroma)


def state(video_zpos: int, desktop_zpos: int) -> str:
    def plane(name: str, crtc: str, kind: str, zpos: int) -> str:
        return (
            f"plane[37]: {name}\n\tcrtc={crtc}\n\t\tformat={kind} little-endian (0x0)\n"
            f"\tcrtc-pos=64x36+0+6\n\tnormalized-zpos={zpos}\n"
        )

    return (
        plane("plane-0", "crtc-0", "NV12", video_zpos)
        + plane("plane-1", "crtc-0", "AR24", desktop_zpos)
        + plane("plane-2", "(null)", "NV12", 0)
        + "crtc[43]: crtc-0\n\tformat=NV12\n"
    )


class PictureTest(unittest.TestCase):
    CASES = [
        # (what, quadrants, cover drawn, cover expected, colours wrong)
        ("the video", (RED, GREEN, BLUE, WHITE), False, False, 0),
        ("the video covered", (RED, GREEN, BLUE, WHITE), True, True, 0),
        ("black in the video's place", (BLACK,) * 4, False, False, 4),
        ("two quadrants exchanged", (GREEN, RED, BLUE, WHITE), False, False, 2),
        ("the cover missing", (RED, GREEN, BLUE, WHITE), False, True, 1),
    ]

    def test_colours(self) -> None:
        for what, quadrants, cover, covered, wrong in self.CASES:
            with self.subTest(what):
                found = wrong_colours(screen(quadrants, cover), VIDEO, None, covered)
                self.assertEqual(len(found), wrong, found)

    def test_a_spot_beside_a_window(self) -> None:
        window = VideoPlane("plane-0", 32, 36, 32, 6, 0, 1)
        before, after = screen((RED,) * 4), screen((BLUE,) * 4)
        beside = [w for w in wrong_colours(after, window, before, False) if " at 16,24," in w]
        self.assertEqual(len(beside), 1)


class VideoPlaneTest(unittest.TestCase):
    def test_stacking(self) -> None:
        for zposes, stacked in (((0, 1), "under the desktop"), ((1, 0), "over the desktop")):
            plane = video_plane(state(*zposes))
            assert plane is not None
            self.assertEqual((plane.name, plane.stacked()), ("plane-0", stacked))

    def test_no_video(self) -> None:
        self.assertIsNone(video_plane(state(0, 1).replace("NV12", "XR24")))


class SizesTest(unittest.TestCase):
    CASES = [
        # (screen, what the writeback is asked for)
        ((2256, 1504), [(2256, 1504), (1616, 1080), (800, 540)]),
        ((1920, 1080), [(1920, 1080), (960, 540)]),
        ((3840, 2160), [(3840, 2160), (1920, 1080), (960, 540)]),
    ]

    def test_sizes(self) -> None:
        for size, wanted in self.CASES:
            with self.subTest(size):
                self.assertEqual(sizes(size), wanted)


class Unread(unittest.TestCase):
    # the green a Mali-G31 drew for AFBC, the page's grey through a writeback, the clip's own green
    CASES = [
        ("rotated", (0, 138, 0), True),
        ("half-opaque", (28, 97, 28), True),
        ("rotated", (56, 56, 56), False),
        ("half-opaque", (56, 56, 56), False),
        ("rotated", (0, 255, 0), False),
        ("rotated", (0, 0, 0), False),
    ]

    def test_is_unread(self) -> None:
        for style, got, wanted in self.CASES:
            with self.subTest(style=style, got=got):
                self.assertEqual(is_unread(style, got), wanted)


class LinesOff(unittest.TestCase):
    """A 4K video's bands on a plane, as a capture of the screen's or of fewer rows has them."""

    WIDTH = 16
    CASES = [
        # (screen's rows, captured, plane's first row, plane's rows)
        (1080, 1080, 0, 1080),
        (1504, 1504, 117, 1269),
        (1504, 1080, 117, 1269),
        (1504, 1080, 118, 1269),
    ]

    def shown(self, screen: int, captured: int, plane: VideoPlane, lines_down: int) -> Capture:
        def code(row: float) -> tuple[int, int, int]:
            line = (row * screen / captured - plane.y) * UHD_LINES / plane.height
            if not 0 <= line < UHD_LINES:
                return BLACK
            line -= lines_down
            return RED if line < 32 else BLUE if line >= UHD_LINES - 32 else (126, 128, 128)

        parts = [(n + 0.5) / 20 for n in range(20)]
        luma = [round(sum(code(y + part)[0] for part in parts) / 20) for y in range(captured)]
        chroma = [code(y + 1)[1:] for y in range(0, captured, 2)]
        return Capture(
            (self.WIDTH, screen),
            (self.WIDTH, captured),
            b"".join(bytes([row]) * self.WIDTH for row in luma)
            + b"".join(bytes(pair) * (self.WIDTH // 2) for pair in chroma),
        )

    def test_lines_off(self) -> None:
        for screen, captured, first, rows in self.CASES:
            plane = VideoPlane("plane-0", self.WIDTH, rows, 0, first, 0, 1)
            for down in (0, 4):
                with self.subTest(screen=screen, captured=captured, first=first, down=down):
                    off = lines_off(self.shown(screen, captured, plane, down), plane, UHD_LINES)
                    self.assertEqual(len(off), 2)
                    for got in off:
                        self.assertAlmostEqual(got, down, delta=0.2)

    def test_band_out_of_sight(self) -> None:
        plane = VideoPlane("plane-0", self.WIDTH, 1080, 0, 0, 0, 1)
        self.assertEqual(lines_off(self.shown(1080, 1080, plane, 40), plane, UHD_LINES), [])


if __name__ == "__main__":
    unittest.main()
