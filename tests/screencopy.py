"""The screen as its display planes blend, read by the display's own writeback.

labwc's screencopy offers NV12 only where a writeback fills it, which leaves every plane as it is; any
other capture, `grim`'s with them, has the compositor draw the planes' content itself. Speaks
Wayland's wire protocol: a box has no Wayland binding for Python.
"""

from __future__ import annotations

import fcntl
import mmap
import os
import select
import socket
import struct
from collections.abc import Callable, Iterator
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

Colour = tuple[int, int, int]
Size = tuple[int, int]

NV12 = 0x3231564E
DMA_HEAP = Path("/dev/dma_heap/system")
DMA_HEAP_ALLOC = 0xC0184800
DMA_BUF_SYNC = 0x40086200
SYNC_READ_START, SYNC_READ_END = 1, 5
REPLY_S = 3.0
# a writeback may refuse the screen's size: next it is fitted into 1080p, then halved, the width in
# whole macroblocks, as an engine without a stride writes its rows
FITTED = (1920, 1080)
WIDTH_STEP = 16

DISPLAY = 1
DISPLAY_SYNC, DISPLAY_GET_REGISTRY = 0, 1
DISPLAY_ERROR = 0
REGISTRY_BIND, REGISTRY_GLOBAL = 0, 0
MANAGER_CAPTURE_OUTPUT = 0
FRAME_COPY = 0
FRAME_READY, FRAME_FAILED, FRAME_DMABUF, FRAME_BUFFER_DONE = 2, 3, 5, 6
DMABUF_CREATE_PARAMS = 1
PARAMS_ADD, PARAMS_CREATE_IMMED = 1, 3
OUTPUT = ("wl_output", 1)
MANAGER = ("zwlr_screencopy_manager_v1", 3)
DMABUF = ("zwp_linux_dmabuf_v1", 3)


class Refused(Exception):
    """The writeback takes no frame of this size."""


class Event(NamedTuple):
    sender: int
    opcode: int
    data: bytes


class Capture(NamedTuple):
    screen: Size
    size: Size
    nv12: bytes

    def colour(self, x: int, y: int) -> Colour:
        """The BT.709 limited-range colour at a pixel of the screen."""
        width, height = self.size
        column, row = x * width // self.screen[0], y * height // self.screen[1]
        chroma = width * height + row // 2 * width + column // 2 * 2
        luma = (self.nv12[row * width + column] - 16) / 219
        cb, cr = ((code - 128) / 224 for code in self.nv12[chroma : chroma + 2])
        rgb = (luma + 1.5748 * cr, luma - 0.1873 * cb - 0.4681 * cr, luma + 1.8556 * cb)
        red, green, blue = (min(255, max(0, round(part * 255))) for part in rgb)
        return red, green, blue

    def luma(self, x: int) -> bytes:
        """The luma of the captured rows, top to bottom, at a column of the screen."""
        width, height = self.size
        return self.nv12[x * width // self.screen[0] : width * height : width]


def words(*values: int) -> bytes:
    return struct.pack(f"{len(values)}I", *values)


def text(value: str) -> bytes:
    data = value.encode() + b"\0"
    return words(len(data)) + data + b"\0" * (-len(data) % 4)


class Client:
    """A Wayland connection, its messages sent and read one at a time."""

    def __init__(self, display: Path) -> None:
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.settimeout(REPLY_S)
        self.socket.connect(str(display))
        self.last_id = DISPLAY
        self.unread = b""
        self.names: dict[str, int] = {}
        self.registry = self.new_id()
        self.send(DISPLAY, DISPLAY_GET_REGISTRY, words(self.registry))
        listed = self.new_id()
        self.send(DISPLAY, DISPLAY_SYNC, words(listed))
        for event in self.events_until(lambda e: e.sender == listed):
            if (event.sender, event.opcode) == (self.registry, REGISTRY_GLOBAL):
                name, length = struct.unpack_from("II", event.data)
                self.names[event.data[8 : 8 + length - 1].decode()] = name

    def close(self) -> None:
        self.socket.close()

    def new_id(self) -> int:
        """The next object's: the compositor takes them in order only, each used before the next."""
        self.last_id += 1
        return self.last_id

    def send(self, target: int, opcode: int, data: bytes, fd: int | None = None) -> None:
        message = words(target, (len(data) + 8) << 16 | opcode) + data
        socket.send_fds(self.socket, [message], [] if fd is None else [fd])

    def bind(self, interface: tuple[str, int]) -> int:
        kind, version = interface
        bound = self.new_id()
        request = words(self.names[kind]) + text(kind) + words(version, bound)
        self.send(self.registry, REGISTRY_BIND, request)
        return bound

    def read(self, length: int) -> bytes:
        while len(self.unread) < length:
            received = self.socket.recv(65536)
            if not received:
                raise ConnectionError("the compositor closed the connection")
            self.unread += received
        data, self.unread = self.unread[:length], self.unread[length:]
        return data

    def events_until(self, last: Callable[[Event], bool]) -> Iterator[Event]:
        while True:
            sender, header = struct.unpack("II", self.read(8))
            event = Event(sender, header & 0xFFFF, self.read((header >> 16) - 8))
            if (sender, event.opcode) == (DISPLAY, DISPLAY_ERROR):
                raise ConnectionError(f"protocol error: {event.data!r}")
            yield event
            if last(event):
                return


def sizes(screen: Size) -> list[Size]:
    """What to ask the writeback for, in turn."""
    width, height = screen
    share = min(1.0, FITTED[0] / width, FITTED[1] / height)
    wanted = [screen]
    for part in (share, share / 2):
        size = (int(width * part) // WIDTH_STEP * WIDTH_STEP, int(height * part) // 2 * 2)
        if size not in wanted:
            wanted.append(size)
    return wanted


def allocate(length: int) -> int:
    with open(DMA_HEAP, "rb+", buffering=0) as heap:
        request = bytearray(struct.pack("QIIQ", length, 0, os.O_RDWR | os.O_CLOEXEC, 0))
        fcntl.ioctl(heap, DMA_HEAP_ALLOC, request)
        return struct.unpack_from("I", request, 8)[0]


def written(buffer: int, length: int) -> bytes:
    """The buffer once the display's write to it is over: a frame is ready before that."""
    select.select([buffer], [], [], REPLY_S)
    with mmap.mmap(buffer, length) as mapped:
        fcntl.ioctl(buffer, DMA_BUF_SYNC, struct.pack("Q", SYNC_READ_START))
        data = mapped[:]
        fcntl.ioctl(buffer, DMA_BUF_SYNC, struct.pack("Q", SYNC_READ_END))
    return data


def request_frame(client: Client) -> tuple[int, Size | None]:
    """A frame of the first output, and the output's size where a writeback can fill it."""
    output, manager = client.bind(OUTPUT), client.bind(MANAGER)
    frame = client.new_id()
    client.send(manager, MANAGER_CAPTURE_OUTPUT, words(frame, 1, output))
    screen = None
    for event in client.events_until(lambda e: (e.sender, e.opcode) == (frame, FRAME_BUFFER_DONE)):
        if (event.sender, event.opcode) == (frame, FRAME_DMABUF):
            kind, width, height = struct.unpack("III", event.data)
            screen = (width, height) if kind == NV12 else screen
    return frame, screen


def copy(client: Client, frame: int, screen: Size, size: Size) -> Capture:
    width, height = size
    length = width * height * 3 // 2
    buffer = allocate(length)
    try:
        dmabuf = client.bind(DMABUF)
        params, imported = client.new_id(), client.new_id()
        client.send(dmabuf, DMABUF_CREATE_PARAMS, words(params))
        for plane, offset in enumerate((0, width * height)):
            client.send(params, PARAMS_ADD, words(plane, offset, width, 0, 0), buffer)
        client.send(params, PARAMS_CREATE_IMMED, words(imported, width, height, NV12, 0))
        client.send(frame, FRAME_COPY, words(imported))
        outcome = 0
        for event in client.events_until(
            lambda e: e.sender == frame and e.opcode in (FRAME_READY, FRAME_FAILED)
        ):
            outcome = event.opcode
        if outcome == FRAME_FAILED:
            raise Refused(f"{width}x{height}")
        return Capture(screen, size, written(buffer, length))
    finally:
        os.close(buffer)


def capture(display: Path) -> Capture | None:
    """The first output, at the first size its writeback takes; None where it has no writeback."""
    with closing(Client(display)) as client:
        _, screen = request_frame(client)
    if screen is None:
        return None
    refused = []
    for size in sizes(screen):
        with closing(Client(display)) as client:
            frame, _ = request_frame(client)
            try:
                return copy(client, frame, screen, size)
            except Refused as size_refused:
                refused.append(str(size_refused))
    raise Refused(", ".join(refused))
