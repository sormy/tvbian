"""Full-screen windows under a video, as Chromium's, and what the compositor owes them.

One that its video covers whole commits itself alone at a pause and asks for a frame; one whose video
leaves bars changes its picture beneath the video alone and waits for the last one back. Until it is
answered Chromium draws nothing more.
"""

from __future__ import annotations

import os
import struct
import time
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryFile

from screencopy import (
    DMABUF,
    DMABUF_CREATE_PARAMS,
    NV12,
    PARAMS_ADD,
    PARAMS_CREATE_IMMED,
    Client,
    Event,
    Size,
    allocate,
    words,
)

COMPOSITOR = ("wl_compositor", 4)
SUBCOMPOSITOR = ("wl_subcompositor", 1)
SHELL = ("xdg_wm_base", 1)
SHARED_MEMORY = ("wl_shm", 1)
SEAT = ("wl_seat", 1)
VIEWPORTER = ("wp_viewporter", 1)
SINGLE_PIXEL = ("wp_single_pixel_buffer_manager_v1", 1)
CREATE_SURFACE, CREATE_REGION = 0, 1
REGION_ADD = 1
SURFACE_ATTACH, SURFACE_DAMAGE, SURFACE_FRAME, SURFACE_OPAQUE, SURFACE_COMMIT = 1, 2, 3, 4, 6
GET_SUBSURFACE = 1
SUBSURFACE_POSITION = 1
GET_VIEWPORT, VIEWPORT_DESTINATION, CREATE_PIXEL = 1, 2, 1
SHELL_GET_SURFACE, SHELL_PONG, SHELL_PING = 2, 3, 0
GET_TOPLEVEL, ACK_CONFIGURE, CONFIGURE = 1, 4, 0
SET_FULLSCREEN = 11
CALLBACK_DONE = 0
GET_POINTER, POINTER_ENTER, SET_CURSOR = 0, 0, 0
BUFFER_RELEASE = 0
CREATE_POOL, CREATE_BUFFER = 0, 0
XRGB8888, XRGB_BYTES = 1, 4
# the page's own picture: one a plane takes, declared opaque nowhere, as Chromium's
AB24 = 0x34324241
# what of the height a wide film leaves above it, and below
BAR_SHARE = 8
# the compositor's own picture is in another format
PAGE_BUFFER = "format=AB24"
DRM_STATES = Path("/sys/kernel/debug/dri")
# a picture between two changes, so that each is shown
CHANGES_APART_S = 0.1


class CoveredWindow:
    def __init__(self, client: Client) -> None:
        self.client = client
        self.compositor = client.bind(COMPOSITOR)
        self.shell = client.bind(SHELL)
        self.dmabuf = client.bind(DMABUF)
        self.window = self.surface()
        self.shell_surface = client.new_id()
        client.send(self.shell, SHELL_GET_SURFACE, words(self.shell_surface, self.window))
        self.toplevel = client.new_id()
        client.send(self.shell_surface, GET_TOPLEVEL, words(self.toplevel))
        client.send(self.toplevel, SET_FULLSCREEN, words(0))
        client.send(self.window, SURFACE_COMMIT, b"")
        size = self.configured()
        self.cover(size)
        self.show(self.window, self.plain(size), size)

    def surface(self) -> int:
        surface = self.client.new_id()
        self.client.send(self.compositor, CREATE_SURFACE, words(surface))
        return surface

    def heard(self, event: Event) -> None:
        """What a client must answer, or be closed."""
        if (event.sender, event.opcode) == (self.shell, SHELL_PING):
            self.client.send(self.shell, SHELL_PONG, event.data)
        if (event.sender, event.opcode) == (self.shell_surface, CONFIGURE):
            self.client.send(self.shell_surface, ACK_CONFIGURE, event.data)

    def configured(self) -> Size:
        size = (0, 0)
        for event in self.client.events_until(
            lambda e: (e.sender, e.opcode) == (self.shell_surface, CONFIGURE)
        ):
            self.heard(event)
            if (event.sender, event.opcode) == (self.toplevel, CONFIGURE):
                width, height = struct.unpack_from("II", event.data)
                size = (width, height)
        return size

    def plain(self, size: Size) -> int:
        """A black picture no plane takes, as a window's own is: on one, it would be the video."""
        width, height = size
        client = self.client
        memory = client.bind(SHARED_MEMORY)
        length = width * height * XRGB_BYTES
        pool = client.new_id()
        with TemporaryFile() as file:
            file.truncate(length)
            client.send(memory, CREATE_POOL, words(pool, length), file.fileno())
        picture = client.new_id()
        layout = words(picture, 0, width, height, width * XRGB_BYTES, XRGB8888)
        client.send(pool, CREATE_BUFFER, layout)
        return picture

    def decoded(self, size: Size) -> int:
        """A blank NV12 picture, as a video decoder's."""
        width, height = size
        client = self.client
        params = client.new_id()
        client.send(self.dmabuf, DMABUF_CREATE_PARAMS, words(params))
        buffer = allocate(width * height * 3 // 2)
        for plane, offset in enumerate((0, width * height)):
            client.send(params, PARAMS_ADD, words(plane, offset, width, 0, 0), buffer)
        os.close(buffer)
        picture = client.new_id()
        client.send(params, PARAMS_CREATE_IMMED, words(picture, width, height, NV12, 0))
        return picture

    def show(self, surface: int, picture: int, size: Size) -> None:
        self.client.send(surface, SURFACE_ATTACH, words(picture, 0, 0))
        self.client.send(surface, SURFACE_DAMAGE, words(0, 0, *size))
        self.client.send(surface, SURFACE_COMMIT, b"")

    def declare_opaque(self, surface: int, size: Size) -> None:
        opaque = self.client.new_id()
        self.client.send(self.compositor, CREATE_REGION, words(opaque))
        self.client.send(opaque, REGION_ADD, words(0, 0, *size))
        self.client.send(surface, SURFACE_OPAQUE, words(opaque))

    def cover(self, size: Size) -> None:
        subcompositor = self.client.bind(SUBCOMPOSITOR)
        video, subsurface = self.surface(), self.client.new_id()
        self.client.send(subcompositor, GET_SUBSURFACE, words(subsurface, video, self.window))
        self.declare_opaque(video, size)
        self.show(video, self.decoded(size), size)

    def answered(self) -> bool:
        """Whether the window's own commit is answered within the client's reply time."""
        frame = self.client.new_id()
        self.client.send(self.window, SURFACE_FRAME, words(frame))
        self.client.send(self.window, SURFACE_COMMIT, b"")
        try:
            for event in self.client.events_until(
                lambda e: (e.sender, e.opcode) == (frame, CALLBACK_DONE)
            ):
                self.heard(event)
        except TimeoutError:
            return False
        return True


def unanswered(display: Path, settle: float, commits: int) -> int:
    """How many of the window's commits the compositor leaves unanswered."""
    with closing(Client(display)) as client:
        window = CoveredWindow(client)
        time.sleep(settle)
        return sum(not window.answered() for _ in range(commits))


class BarredWindow(CoveredWindow):
    """As Chromium's: one clear pixel declared opaque, over it the page, over that a film with bars."""

    def __init__(self, client: Client) -> None:
        self.pointer = 0
        super().__init__(client)

    def heard(self, event: Event) -> None:
        super().heard(event)
        # a pointer the compositor draws has it compose the whole screen
        if (event.sender, event.opcode) == (self.pointer, POINTER_ENTER):
            self.client.send(self.pointer, SET_CURSOR, event.data[:4] + words(0, 0, 0))

    def cover(self, size: Size) -> None:
        self.size, self.bar = size, size[1] // BAR_SHARE
        seat = self.client.bind(SEAT)
        self.pointer = self.client.new_id()
        self.client.send(seat, GET_POINTER, words(self.pointer))
        self.subcompositor = self.client.bind(SUBCOMPOSITOR)
        self.pages = [self.picture(size), self.picture(size)]
        self.page = self.above(0)
        self.show(self.page, self.pages[0], size)
        film = (size[0] // 2 * 2, (size[1] - 2 * self.bar) // 2 * 2)
        video = self.above(self.bar)
        self.declare_opaque(video, film)
        self.show(video, self.decoded(film), film)

    def plain(self, size: Size) -> int:
        client = self.client
        viewporter, pixels = client.bind(VIEWPORTER), client.bind(SINGLE_PIXEL)
        viewport = client.new_id()
        client.send(viewporter, GET_VIEWPORT, words(viewport, self.window))
        client.send(viewport, VIEWPORT_DESTINATION, words(*size))
        self.declare_opaque(self.window, size)
        clear = client.new_id()
        client.send(pixels, CREATE_PIXEL, words(clear, 0, 0, 0, 0))
        return clear

    def above(self, top: int) -> int:
        surface, subsurface = self.surface(), self.client.new_id()
        self.client.send(
            self.subcompositor, GET_SUBSURFACE, words(subsurface, surface, self.window)
        )
        self.client.send(subsurface, SUBSURFACE_POSITION, words(0, top))
        return surface

    def picture(self, size: Size) -> int:
        width, height = size
        client = self.client
        params = client.new_id()
        client.send(self.dmabuf, DMABUF_CREATE_PARAMS, words(params))
        buffer = allocate(width * height * XRGB_BYTES)
        client.send(params, PARAMS_ADD, words(0, 0, width * XRGB_BYTES, 0, 0), buffer)
        os.close(buffer)
        picture = client.new_id()
        client.send(params, PARAMS_CREATE_IMMED, words(picture, width, height, AB24, 0))
        return picture

    def returned(self) -> bool:
        """Whether the page's picture comes back once another, changed beneath the video, took over."""
        last, following = self.pages
        width, height = self.size
        self.client.send(self.page, SURFACE_ATTACH, words(following, 0, 0))
        hidden = (0, 2 * self.bar, width, height - 4 * self.bar)
        self.client.send(self.page, SURFACE_DAMAGE, words(*hidden))
        self.client.send(self.page, SURFACE_COMMIT, b"")
        self.client.send(self.window, SURFACE_COMMIT, b"")
        self.pages.reverse()
        try:
            for event in self.client.events_until(
                lambda e: (e.sender, e.opcode) == (last, BUFFER_RELEASE)
            ):
                self.heard(event)
        except TimeoutError:
            return False
        return True


def withheld(display: Path, settle: float, changes: int) -> tuple[int, bool]:
    """How many of the page's pictures the compositor keeps though another took their place, and
    whether the page's own buffer was on a plane."""
    kept = 0
    with closing(Client(display)) as client:
        window = BarredWindow(client)
        time.sleep(settle)
        for _ in range(changes):
            kept += not window.returned()
            time.sleep(CHANGES_APART_S)
        return kept, any(PAGE_BUFFER in p.read_text() for p in DRM_STATES.glob("*/state"))
