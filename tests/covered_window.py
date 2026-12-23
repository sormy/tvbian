"""A full-screen window its video covers whole, which commits that window alone and asks for a frame.

Chromium does so at a pause, and draws nothing more until the compositor answers.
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
CREATE_SURFACE, CREATE_REGION = 0, 1
REGION_ADD = 1
SURFACE_ATTACH, SURFACE_DAMAGE, SURFACE_FRAME, SURFACE_OPAQUE, SURFACE_COMMIT = 1, 2, 3, 4, 6
GET_SUBSURFACE = 1
SHELL_GET_SURFACE, SHELL_PONG, SHELL_PING = 2, 3, 0
GET_TOPLEVEL, ACK_CONFIGURE, CONFIGURE = 1, 4, 0
SET_FULLSCREEN = 11
CALLBACK_DONE = 0
CREATE_POOL, CREATE_BUFFER = 0, 0
XRGB8888, XRGB_BYTES = 1, 4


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

    def cover(self, size: Size) -> None:
        subcompositor = self.client.bind(SUBCOMPOSITOR)
        video, subsurface = self.surface(), self.client.new_id()
        self.client.send(subcompositor, GET_SUBSURFACE, words(subsurface, video, self.window))
        opaque = self.client.new_id()
        self.client.send(self.compositor, CREATE_REGION, words(opaque))
        self.client.send(opaque, REGION_ADD, words(0, 0, *size))
        self.client.send(video, SURFACE_OPAQUE, words(opaque))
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
