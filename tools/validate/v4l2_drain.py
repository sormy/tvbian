"""A stateful decoder driven as players drive it. Drained and restarted again and again, as a player
ending a segment or a VA client syncing a picture does: STOP, every picture out to the LAST buffer,
START, the next pictures; each frame sent comes out once. In lockstep, as GStreamer's VA decoders
do: a frame, then its picture before the next frame. Starved: a client that keeps its pictures, so
that each next one waits for a CAPTURE buffer. Hoarded: a client that gives none back. Or refilled:
one that sends more only once a picture came out, as Chromium does."""

import ctypes as C
import fcntl
import hashlib
import itertools
import mmap
import os
import re
import select
import time
from collections import deque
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
AHEAD_ENOUGH = 4  # times its CAPTURE buffers in packets: a decoder that takes them all
EVENT_SOURCE_CHANGE = 5
DEC_CMD_START, DEC_CMD_STOP = 0, 1
BUF_FLAG_LAST = 0x00100000
NV12M = int.from_bytes(b"NM12", "little")
STILL_MS = 60  # a decoder quiet this long stands still: a 1080p picture takes 10 to 20
LATE_STOPS_MS = range(13)  # a 1080p picture's decode, a STOP each millisecond of it
QUIET_MS = 500  # and one this long takes no packet of itself any more
FMT_FLAG_DYN_RESOLUTION = 0x8
# where each frame starts: a picture's start code, or H.264's and HEVC's access unit delimiter
FRAME_START = {
    "MJPG": b"\xff\xd8",
    "MPG2": b"\x00\x00\x01\x00",
    "MPG4": b"\x00\x00\x01\xb6",
    "H264": b"\x00\x00\x00\x01\x09",
    "HEVC": b"\x00\x00\x00\x01\x46",
}
# where a frame's picture data starts, behind its parameter sets: H.264 slices, HEVC VCL units
PICTURE_NAL = {
    "H264": re.compile(rb"\x00\x00\x01[\x01\x05\x21\x25\x41\x45\x61\x65]"),
    "HEVC": re.compile(rb"\x00\x00\x01[\x00-\x3f]"),
}
# NAL units a VA-API client does not send, by NAL type: shift, mask, types
LEFT_OUT_NAL = {"H264": (0, 0x1F, {6, 9}), "HEVC": (1, 0x3F, {35, 39, 40})}
START_CODE = re.compile(rb"\x00\x00\x01")
# how lockstep sends a stream: as cut; its parameter sets first, alone; without the delimiters and
# SEI a VA-API client leaves out; or with CAPTURE first and a drain after each frame
STEP_MODES = ("whole", "apart", "bare", "synced")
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
class Starved:
    sent: int
    hashes: list[str]
    stood_still: int
    hung: str


@dataclass
class Ahead:
    buffers: int
    packets: int
    pictures: int


@dataclass
class Stepped:
    sent: int
    pictures: int
    late: int
    misstamped: int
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
        self.stamps: list[int] = []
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

    def send(self, frame: bytes, stamp: int = 0) -> None:
        while not self.free:
            self.reclaim_output()
        i = self.free.pop()
        self.maps[i][: len(frame)] = frame
        plane = Plane(bytesused=len(frame))
        buf = Buffer(index=i, type=OUTPUT, memory=MMAP, planes=C.addressof(plane), length=1)
        buf.timestamp[0] = stamp
        fcntl.ioctl(self.fd, QBUF, buf)
        # without the event, CAPTURE takes the OUTPUT format's size once a frame is in, as FFmpeg does
        if not self.announces_size and not self.capture_planes:
            self.start_capture()
        self.service()

    def awaited(self, what: str) -> str:
        """Without the size event there is no CAPTURE queue, so it is what is missing."""
        return what if self.capture_planes else "V4L2_EVENT_SOURCE_CHANGE"

    def await_capture(self) -> None:
        """CAPTURE set up at the size event: a STOP before it streams starts no drain."""
        self.progress = time.monotonic()
        while not self.capture_planes:
            self.wait(select.POLLIN | select.POLLPRI, self.awaited("CAPTURE"))
            self.service()

    def take_back_output(self) -> bool:
        plane = Plane()
        buf = Buffer(type=OUTPUT, memory=MMAP, planes=C.addressof(plane), length=1)
        try:
            fcntl.ioctl(self.fd, DQBUF, buf)
        except BlockingIOError:
            return False
        self.free.append(buf.index)
        self.progress = time.monotonic()
        return True

    def reclaim_output(self) -> None:
        if not self.take_back_output():
            self.service()
            events = select.POLLOUT | select.POLLIN | select.POLLPRI
            self.wait(events, self.awaited("an OUTPUT buffer back"))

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
        buffers = self.allocate_capture()
        for i in range(buffers):
            self.queue_capture(i)
        fcntl.ioctl(self.fd, STREAMON, C.c_int(CAPTURE))

    def allocate_capture(self) -> int:
        f = Format(type=CAPTURE)
        fcntl.ioctl(self.fd, G_FMT, f)
        f.fmt.pix_mp.pixelformat = NV12M
        fcntl.ioctl(self.fd, S_FMT, f)
        self.capture_planes = f.fmt.pix_mp.num_planes
        granted = ReqBufs(count=CAPTURE_BUFFERS, type=CAPTURE, memory=MMAP)
        fcntl.ioctl(self.fd, REQBUFS, granted)
        return granted.count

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
        if planes[0].bytesused:
            self.pictures += 1
            self.stamps.append(buf.timestamp[0])
        self.lasts += bool(buf.flags & BUF_FLAG_LAST)
        self.progress = time.monotonic()
        self.taken(buf.index, bool(planes[0].bytesused))
        return True

    def taken(self, index: int, has_picture: bool) -> None:
        self.queue_capture(index)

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
            self.wait(select.POLLIN | select.POLLPRI, self.awaited(f"LAST {lasts + 1}"))
            self.service()
        fcntl.ioctl(self.fd, DECODER_CMD, DecoderCmd(cmd=DEC_CMD_START))


class StarvedDecoder(Decoder):
    """Its client keeps every buffer from the keep_from-th picture on, and gives one back only once
    the decoder stands still; each picture's hash, as FFmpeg's framemd5 has it in NV12."""

    def __init__(self, path: str, fourcc: str, size: tuple[int, int], wait_ms: int, keep_from: int):
        self.luma_bytes = size[0] * size[1]
        self.keep_from = keep_from
        self.kept: list[int] = []
        self.pixels: dict[int, list[mmap.mmap]] = {}
        self.hashes: list[str] = []
        self.stood_still = 0
        super().__init__(path, fourcc, *size, wait_ms, False)

    def close(self) -> None:
        for plane in (plane for planes in self.pixels.values() for plane in planes):
            plane.close()
        super().close()

    def queue_capture(self, index: int) -> None:
        if index not in self.pixels:
            buf, planes = self.capture_buffer(index)
            fcntl.ioctl(self.fd, QUERYBUF, buf)
            self.pixels[index] = [
                mmap.mmap(self.fd, plane.length, offset=plane.mem_offset) for plane in planes
            ]
        super().queue_capture(index)

    def wait(self, events: int, what: str) -> int:
        poll = select.poll()
        poll.register(self.fd, events)
        ready = poll.poll(STILL_MS)
        if not ready and self.kept:
            self.stood_still += 1
            self.queue_capture(self.kept.pop(0))
        elif time.monotonic() - self.progress > self.wait_ms / 1000:
            raise Hung(what)
        return ready[0][1] if ready else 0

    def taken(self, index: int, has_picture: bool) -> None:
        if has_picture:
            luma, chroma = self.pixels[index]
            picture = luma[: self.luma_bytes] + chroma[: self.luma_bytes // 2]
            self.hashes.append(hashlib.md5(picture).hexdigest())
        if self.pictures < self.keep_from:
            self.queue_capture(index)
        else:
            self.kept.append(index)


class StreamingFirstDecoder(StarvedDecoder):
    """CAPTURE streams before a buffer is queued to it, as in Chromium."""

    def start_capture(self) -> None:
        buffers = self.allocate_capture()
        fcntl.ioctl(self.fd, STREAMON, C.c_int(CAPTURE))
        for i in range(buffers):
            self.queue_capture(i)


class HoardedDecoder(Decoder):
    """Its client gives no picture's buffer back."""

    buffers = 0

    def allocate_capture(self) -> int:
        self.buffers = super().allocate_capture()
        return self.buffers

    def taken(self, index: int, has_picture: bool) -> None:
        pass

    def takes_a_packet(self) -> bool:
        """Whether an OUTPUT buffer came back before the decoder went quiet."""
        poll = select.poll()
        poll.register(self.fd, select.POLLOUT | select.POLLIN | select.POLLPRI)
        end = time.monotonic() + QUIET_MS / 1000
        while time.monotonic() < end:
            self.service()
            if self.take_back_output():
                return True
            poll.poll(STILL_MS)
        return False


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


def drain_late(
    device: str, fourcc: str, stream: bytes, size: tuple[int, int], wait_ms: int
) -> Drained:
    """A round for each of LATE_STOPS_MS: the stream's frames, a STOP that long after all but the
    last picture came out, so while that one decodes, and a restart. A LAST too many ends the
    round after it with none."""
    frames = frames_of(stream, fourcc)
    dec = Decoder(device, fourcc, *size, wait_ms, True)
    sent, hung = 0, ""
    try:
        for late_ms in LATE_STOPS_MS:
            for frame in frames:
                dec.send(frame)
                sent += 1
            dec.await_pictures(sent - 1)
            time.sleep(late_ms / 1000)
            dec.drain()
        dec.service()
    except Hung as wait:
        hung = str(wait)
    finally:
        dec.close()
    return Drained(sent, dec.pictures, dec.lasts, hung)


def parameter_sets_apart(frame: bytes, fourcc: str) -> list[bytes]:
    """A frame's parameter sets in a packet of their own, ahead of its picture data, as a VA-API
    client sends them."""
    picture = PICTURE_NAL[fourcc].search(frame)
    if not picture:
        raise ValueError("a frame with no picture data")
    return [frame[: picture.start()], frame[picture.start() :]]


def bare(frame: bytes, fourcc: str) -> bytes:
    """A frame without the NAL units a VA-API client leaves out."""
    shift, mask, left_out = LEFT_OUT_NAL[fourcc]
    starts = [m.start() for m in START_CODE.finditer(frame)]
    units = [frame[a:b] for a, b in zip(starts, starts[1:] + [len(frame)])]
    return b"".join(unit for unit in units if (unit[3] >> shift) & mask not in left_out)


def lockstep(
    device: str,
    fourcc: str,
    stream: bytes,
    size: tuple[int, int],
    wait_ms: int,
    mode: str,
    depth: int = 0,
) -> Stepped:
    """Each frame of a stream, then every picture but the last depth sent awaited before the next
    frame, depth the stream's own reorder depth, each carrying its frame's timestamp; a drain gives
    back what came late. STEP_MODES says how the frames go."""
    frames = frames_of(stream, fourcc)
    if mode == "bare":
        frames = [bare(frame, fourcc) for frame in frames]
    packets = [(frame, True) for frame in frames]
    if mode == "apart":
        head, picture = parameter_sets_apart(frames[0], fourcc)
        packets[:1] = [(head, False), (picture, True)]
    synced = mode == "synced"
    dec = Decoder(device, fourcc, *size, wait_ms, synced)
    late, hung, stamps = 0, "", []
    try:
        for stamp, (packet, has_picture) in enumerate(packets):
            dec.send(packet, stamp)
            if has_picture:
                stamps.append(stamp)
                if synced:
                    dec.drain()
                late += not dec.await_pictures(len(stamps) - depth)
        dec.drain()
    except (Hung, OSError) as wait:
        hung = str(wait)
    finally:
        dec.close()
    # reordered pictures come out in display order: their stamps are a set, not a sequence
    out = sorted(dec.stamps) if depth else dec.stamps
    misstamped = sum(got != sent for got, sent in zip(out, stamps))
    return Stepped(len(frames), dec.pictures, late, misstamped, hung)


def announced(
    device: str, fourcc: str, stream: bytes, size: tuple[int, int], wait_ms: int
) -> Starved | None:
    """A stream's frames to a client that sets CAPTURE up only at the size event, as a VA driver
    does, then a drain; None from a decoder that announces no size."""
    frames = frames_of(stream, fourcc)
    dec, hung = StarvedDecoder(device, fourcc, size, wait_ms, keep_from=len(frames) + 1), ""
    if not dec.announces_size:
        dec.close()
        return None
    try:
        for frame in frames:
            dec.send(frame)
        dec.drain()
    except Hung as wait:
        hung = str(wait)
    finally:
        dec.close()
    return Starved(len(frames), dec.hashes, dec.stood_still, hung)


def ahead(device: str, fourcc: str, stream: bytes, size: tuple[int, int], wait_ms: int) -> Ahead:
    """A stream sent over and over to a client that keeps every picture: the packets the decoder
    took and the pictures it gave until it went quiet."""
    dec = HoardedDecoder(device, fourcc, *size, wait_ms, False)
    packets = 0
    try:
        for frame in itertools.cycle(frames_of(stream, fourcc)):
            if packets > AHEAD_ENOUGH * CAPTURE_BUFFERS:
                break
            if not dec.free and not dec.takes_a_packet():
                break
            dec.send(frame)
            packets += 1
        while dec.takes_a_packet():
            pass
        return Ahead(dec.buffers, packets - OUTPUT_BUFFERS + len(dec.free), dec.pictures)
    finally:
        dec.close()


def refilled(
    device: str, fourcc: str, stream: bytes, size: tuple[int, int], wait_ms: int
) -> Starved | None:
    """A stream's frames to a client that takes its OUTPUT buffers back only once a picture came
    out, as Chromium: a decoder that holds back more than the stream reorders stands still. None
    from a decoder that announces no size."""
    waiting = deque(frames_of(stream, fourcc))
    sent = len(waiting)
    dec, hung = StreamingFirstDecoder(device, fourcc, size, wait_ms, keep_from=sent + 1), ""
    if not dec.announces_size:
        dec.close()
        return None
    try:
        while waiting:
            seen = dec.pictures
            while dec.free and waiting:
                dec.send(waiting.popleft())
            if not dec.await_pictures(seen + 1):
                raise Hung(f"a picture, {sent - len(waiting)} frames in")
            while dec.take_back_output():
                pass
        dec.drain()
    except Hung as wait:
        hung = str(wait)
    finally:
        dec.close()
    return Starved(sent, dec.hashes, dec.stood_still, hung)


def drained_midway(
    device: str, fourcc: str, stream: bytes, size: tuple[int, int], wait_ms: int, every: int
) -> Starved:
    """A stream played through with a STOP and a START after every so many frames, anywhere in a
    group of pictures: a drain costs the decoder no reference."""
    frames = frames_of(stream, fourcc)
    dec, hung = StarvedDecoder(device, fourcc, size, wait_ms, keep_from=len(frames) + 1), ""
    try:
        for sent, frame in enumerate(frames, 1):
            dec.send(frame)
            if sent % every == 0:
                dec.await_capture()
                dec.drain()
        dec.drain()
    except (Hung, OSError) as why:
        hung = str(why)
    finally:
        dec.close()
    return Starved(len(frames), dec.hashes, dec.stood_still, hung)


def starve(
    device: str, fourcc: str, stream: bytes, size: tuple[int, int], wait_ms: int, keep_from: int
) -> Starved:
    """A stream's frames to a client that keeps its pictures, then a drain."""
    frames = frames_of(stream, fourcc)
    dec, hung = StarvedDecoder(device, fourcc, size, wait_ms, keep_from), ""
    try:
        for frame in frames:
            dec.send(frame)
        dec.drain()
    except Hung as wait:
        hung = str(wait)
    finally:
        dec.close()
    return Starved(len(frames), dec.hashes, dec.stood_still, hung)
