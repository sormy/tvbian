"""A stateful decoder driven as players drive it. Drained and restarted again and again, as a player
ending a segment or a VA client syncing a picture does: STOP, every picture out to the LAST buffer,
START, the next pictures; each frame sent comes out once. In lockstep, as GStreamer's VA decoders
do: a frame, then its picture before the next frame."""

import ctypes as C
import fcntl
import mmap
import os
import re
import select
import time
from dataclasses import dataclass

from v4l2_request import (
    DQBUF,
    MMAP,
    QBUF,
    QUERYBUF,
    READ,
    READ_WRITE,
    REQBUFS,
    S_FMT,
    STREAMON,
    WRITE,
    Buffer,
    Format,
    Plane,
    ReqBufs,
    ioc,
)

OUTPUT, CAPTURE = 10, 9  # V4L2_BUF_TYPE_VIDEO_{OUTPUT,CAPTURE}_MPLANE
OUTPUT_BUFFERS, CAPTURE_BUFFERS = 4, 12
OUTPUT_BYTES = 4 << 20
EVENT_SOURCE_CHANGE = 5
DEC_CMD_START, DEC_CMD_STOP = 0, 1
BUF_FLAG_LAST = 0x00100000
NV12M = int.from_bytes(b"NM12", "little")
FMT_FLAG_DYN_RESOLUTION = 0x8
# where each frame starts: a picture's start code, or H.264's and HEVC's access unit delimiter
FRAME_START = {
    "MJPG": b"\xff\xd8",
    "MPG2": b"\x00\x00\x01\x00",
    "MPG4": b"\x00\x00\x01\xb6",
    "H264": b"\x00\x00\x00\x01\x09",
    "HEVC": b"\x00\x00\x00\x01\x46",
}
IVF_MAGIC = b"DKIF"
IVF_FRAME_HEADER = 12


class Event(C.Structure):
    _fields_ = [
        ("type", C.c_uint32),
        ("u", C.c_int64 * 8),
        ("pending", C.c_uint32),
        ("sequence", C.c_uint32),
        ("timestamp", C.c_int64 * 2),
        ("id", C.c_uint32),
        ("reserved", C.c_uint32 * 8),
    ]


class EventSubscription(C.Structure):
    _fields_ = [
        ("type", C.c_uint32),
        ("id", C.c_uint32),
        ("flags", C.c_uint32),
        ("r", C.c_uint32 * 5),
    ]


class FmtDesc(C.Structure):
    _fields_ = [
        ("index", C.c_uint32),
        ("type", C.c_uint32),
        ("flags", C.c_uint32),
        ("description", C.c_char * 32),
        ("pixelformat", C.c_uint32),
        ("mbus_code", C.c_uint32),
        ("reserved", C.c_uint32 * 3),
    ]


class DecoderCmd(C.Structure):
    _fields_ = [("cmd", C.c_uint32), ("flags", C.c_uint32), ("raw", C.c_uint32 * 16)]


ENUM_FMT = ioc(READ_WRITE, "V", 2, C.sizeof(FmtDesc))
G_FMT = ioc(READ_WRITE, "V", 4, C.sizeof(Format))
DQEVENT = ioc(READ, "V", 89, C.sizeof(Event))
SUBSCRIBE_EVENT = ioc(WRITE, "V", 90, C.sizeof(EventSubscription))
DECODER_CMD = ioc(READ_WRITE, "V", 96, C.sizeof(DecoderCmd))


class Hung(Exception):
    """A wait the decoder never ended."""


@dataclass
class Drained:
    sent: int
    pictures: int
    lasts: int
    hung: str


@dataclass
class Stepped:
    sent: int
    pictures: int
    late: int
    hung: str


def frames_of(data: bytes, fourcc: str) -> list[bytes]:
    """Each coded frame: an IVF file's, or a raw stream's, its headers riding with the first."""
    if data.startswith(IVF_MAGIC):
        return ivf_frames(data)
    starts = [m.start() for m in re.finditer(re.escape(FRAME_START[fourcc]), data)]
    starts[0] = 0
    return [data[a:b] for a, b in zip(starts, starts[1:] + [len(data)])]


def ivf_frames(data: bytes) -> list[bytes]:
    frames, at = [], int.from_bytes(data[6:8], "little")
    while at < len(data):
        size = int.from_bytes(data[at : at + 4], "little")
        frames.append(data[at + IVF_FRAME_HEADER : at + IVF_FRAME_HEADER + size])
        at += IVF_FRAME_HEADER + size
    return frames


def dynamic_resolution(fd: int, pixelformat: int) -> bool:
    """Whether the decoder finds the picture size in the stream, and says so by an event."""
    index = 0
    while True:
        desc = FmtDesc(index=index, type=OUTPUT)
        try:
            fcntl.ioctl(fd, ENUM_FMT, desc)
        except OSError:
            return False
        if desc.pixelformat == pixelformat:
            return bool(desc.flags & FMT_FLAG_DYN_RESOLUTION)
        index += 1


class Decoder:
    """One session: OUTPUT buffers mapped for writing, CAPTURE pictures and LAST buffers counted."""

    def __init__(
        self, path: str, fourcc: str, width: int, height: int, wait_ms: int, capture_first: bool
    ):
        self.fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
        self.wait_ms = wait_ms
        self.progress = time.monotonic()
        pixelformat = int.from_bytes(fourcc.encode(), "little")
        f = Format(type=OUTPUT)
        f.fmt.pix_mp.pixelformat = pixelformat
        f.fmt.pix_mp.width, f.fmt.pix_mp.height = width, height
        f.fmt.pix_mp.num_planes = 1
        f.fmt.pix_mp.plane_fmt[0].sizeimage = OUTPUT_BYTES
        fcntl.ioctl(self.fd, S_FMT, f)
        fcntl.ioctl(self.fd, REQBUFS, ReqBufs(count=OUTPUT_BUFFERS, type=OUTPUT, memory=MMAP))
        self.maps = [self.map_output(i) for i in range(OUTPUT_BUFFERS)]
        self.free = list(range(OUTPUT_BUFFERS))
        fcntl.ioctl(self.fd, SUBSCRIBE_EVENT, EventSubscription(type=EVENT_SOURCE_CHANGE))
        fcntl.ioctl(self.fd, STREAMON, C.c_int(OUTPUT))
        self.capture_planes = 0
        self.pictures = self.lasts = 0
        self.announces_size = dynamic_resolution(self.fd, pixelformat)
        if capture_first:
            self.start_capture()

    def close(self) -> None:
        for m in self.maps:
            m.close()
        os.close(self.fd)

    def map_output(self, index: int) -> mmap.mmap:
        plane = Plane()
        buf = Buffer(index=index, type=OUTPUT, memory=MMAP, planes=C.addressof(plane), length=1)
        fcntl.ioctl(self.fd, QUERYBUF, buf)
        return mmap.mmap(self.fd, plane.length, offset=plane.mem_offset)

    def wait(self, events: int, what: str) -> int:
        poll = select.poll()
        poll.register(self.fd, events)
        ready = poll.poll(self.wait_ms)
        if not ready or time.monotonic() - self.progress > self.wait_ms / 1000:
            raise Hung(what)
        return ready[0][1]

    def send(self, frame: bytes) -> None:
        while not self.free:
            self.reclaim_output()
        i = self.free.pop()
        self.maps[i][: len(frame)] = frame
        plane = Plane(bytesused=len(frame))
        buf = Buffer(index=i, type=OUTPUT, memory=MMAP, planes=C.addressof(plane), length=1)
        fcntl.ioctl(self.fd, QBUF, buf)
        # without the event, CAPTURE takes the OUTPUT format's size once a frame is in, as FFmpeg does
        if not self.announces_size and not self.capture_planes:
            self.start_capture()
        self.service()

    def reclaim_output(self) -> None:
        plane = Plane()
        buf = Buffer(type=OUTPUT, memory=MMAP, planes=C.addressof(plane), length=1)
        try:
            fcntl.ioctl(self.fd, DQBUF, buf)
            self.free.append(buf.index)
            self.progress = time.monotonic()
        except BlockingIOError:
            self.service()
            self.wait(select.POLLOUT | select.POLLIN | select.POLLPRI, "an OUTPUT buffer back")

    def service(self) -> None:
        """A source change answered, then every picture ready."""
        if self.event():
            self.answer_source_change()
        while self.capture_planes and self.take_picture():
            pass

    def answer_source_change(self) -> None:
        """CAPTURE set up, or the queue already there kept, as the size is the OUTPUT format's."""
        if self.capture_planes:
            fcntl.ioctl(self.fd, DECODER_CMD, DecoderCmd(cmd=DEC_CMD_START))
        else:
            self.start_capture()

    def event(self) -> bool:
        try:
            fcntl.ioctl(self.fd, DQEVENT, Event())
            return True
        except FileNotFoundError:
            return False

    def start_capture(self) -> None:
        f = Format(type=CAPTURE)
        fcntl.ioctl(self.fd, G_FMT, f)
        f.fmt.pix_mp.pixelformat = NV12M
        fcntl.ioctl(self.fd, S_FMT, f)
        self.capture_planes = f.fmt.pix_mp.num_planes
        granted = ReqBufs(count=CAPTURE_BUFFERS, type=CAPTURE, memory=MMAP)
        fcntl.ioctl(self.fd, REQBUFS, granted)
        for i in range(granted.count):
            self.queue_capture(i)
        fcntl.ioctl(self.fd, STREAMON, C.c_int(CAPTURE))

    def capture_buffer(self, index: int = 0) -> tuple[Buffer, C.Array[Plane]]:
        planes = (Plane * self.capture_planes)()
        buf = Buffer(index=index, type=CAPTURE, memory=MMAP, planes=C.addressof(planes))
        buf.length = self.capture_planes
        return buf, planes

    def queue_capture(self, index: int) -> None:
        buf, _planes = self.capture_buffer(index)
        fcntl.ioctl(self.fd, QBUF, buf)

    def take_picture(self) -> bool:
        buf, planes = self.capture_buffer()
        try:
            fcntl.ioctl(self.fd, DQBUF, buf)
        except (BlockingIOError, BrokenPipeError):
            return False
        self.pictures += bool(planes[0].bytesused)
        self.lasts += bool(buf.flags & BUF_FLAG_LAST)
        self.progress = time.monotonic()
        self.queue_capture(buf.index)
        return True

    def await_pictures(self, count: int) -> bool:
        """Whether count pictures in all came out within the wait."""
        self.progress = time.monotonic()
        try:
            while self.pictures < count:
                self.wait(select.POLLIN | select.POLLPRI, "a picture")
                self.service()
        except Hung:
            return False
        return True

    def drain(self) -> None:
        """STOP, pictures until the LAST one, START."""
        lasts = self.lasts
        fcntl.ioctl(self.fd, DECODER_CMD, DecoderCmd(cmd=DEC_CMD_STOP))
        self.progress = time.monotonic()
        while self.lasts == lasts:
            self.wait(select.POLLIN | select.POLLPRI, f"LAST {lasts + 1}")
            self.service()
        fcntl.ioctl(self.fd, DECODER_CMD, DecoderCmd(cmd=DEC_CMD_START))


def drain_restart(
    device: str,
    fourcc: str,
    stream: bytes,
    size: tuple[int, int],
    rounds: int,
    wait_ms: int,
    capture_first: bool,
) -> Drained:
    """rounds of: the stream's frames sent from its start, then a drain and a restart; CAPTURE set
    up before the first frame, or as FFmpeg does, at the size event or after the first frame."""
    frames = frames_of(stream, fourcc)
    dec = Decoder(device, fourcc, *size, wait_ms, capture_first)
    sent, hung = 0, ""
    try:
        for _ in range(rounds):
            for frame in frames:
                dec.send(frame)
                sent += 1
            dec.drain()
    except Hung as wait:
        hung = str(wait)
    finally:
        dec.close()
    return Drained(sent, dec.pictures, dec.lasts, hung)


def lockstep(
    device: str, fourcc: str, stream: bytes, size: tuple[int, int], wait_ms: int
) -> Stepped:
    """Each frame of a stream with no reordering, then its own picture awaited before the next
    frame; a drain gives back what came late."""
    frames = frames_of(stream, fourcc)
    dec = Decoder(device, fourcc, *size, wait_ms, False)
    late, hung = 0, ""
    try:
        for sent, frame in enumerate(frames, 1):
            dec.send(frame)
            late += not dec.await_pictures(sent)
        dec.drain()
    except Hung as wait:
        hung = str(wait)
    finally:
        dec.close()
    return Stepped(len(frames), dec.pictures, late, hung)
