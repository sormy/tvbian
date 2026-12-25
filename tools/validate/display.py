#!/usr/bin/env python3
"""The display path on a running box: its planes, their composition and pace, its colour stages
and the HDMI output.

Runs on the box, as root, unattended, with HDMI unplugged, since a real screen's EDID gets in the
synthetic ones' way, and nothing else on the display (no compositor, no player):

    python3 display.py

A synthetic HDR10/HLG EDID stands in through debugfs for the run; then the connector meets SDR,
HDR10, HLG and HDR10-and-HLG screens the same way. The connector's own EDID and force state come
back after.

Checks, each skipped where the box lacks what it needs:
  - planes: every plane the CRTC offers, listed (type, zpos, alpha, modifiers, formats), a YUV
    video plane with an interface plane that can sit above it;
  - compose: the interface over the scaled video plane, opaque and transparent, by writeback;
  - blend: the interface at half alpha over the video plane in each pixel blend mode, by writeback:
    premultiplied colours in Pre-multiplied and straight ones in Coverage blend source-over, None
    shows the colour opaque; a plane without the property blends as Pre-multiplied, KMS's default;
  - planes-all: every plane at once, each in its own cell and zpos, the YUV ones scaled, then a YUV
    plane over another, by writeback;
  - writeback-formats: each format a capture can be read back in: listed, the quadrant pattern
    comes back right at centres and corners; unlisted, refused;
  - writeback-scale: the capture at a ladder of sizes below the mode, one axis or both, right where
    the engine scales, refused where not; one larger than the mode refused;
  - writeback-ladder: each ladder mode the screen offers, captured in each listed format, full size
    or half where the engine scales, right, or refused;
  - rotation: each transform a plane offers puts a quadrant pattern's colours where it should,
    by writeback, or is refused;
  - afbc-video: a decoder's 4K AFBC picture on each plane taking it, full screen and in smaller
    windows down to a quarter of the screen's width: refused, or held with no underrun and no
    interrupt storm;
  - writeback-stream: the video plane full screen, written back each frame to the largest NV12 the
    writeback takes at the screen's shape, each written while the next is committed: at the
    refresh rate, each done a frame later, the video's luma ramp read back where it belongs;
  - writeback-unpacked: an NV12 capture 1128 wide, its rows not packed, refused or right;
  - writeback-range: black and white captured in NV12 at limited range with the writeback's
    Broadcast RGB at Automatic or Limited 16:235, at full range with it at Full;
  - writeback-self-timed: the quadrant pattern captured with no screen on the CRTC, twice, the
    writeback timing itself, then with the screen on again, each right;
  - lut: a plane's SUNXI_CDC_LUT3D refuses malformed blobs, and tables (identity, a channel mix,
    an inversion switched while active, held across flips, then the tone mappings HDR10 to SDR,
    HLG to SDR, SDR to PQ and HLG to PQ on 64 YUV patches) come back by writeback within two 8-bit
    codes of the same table interpolated trilinearly;
  - sdr2hdr: the CRTC's HDR_EXT_DATA refuses a short blob, then Rockchip's SDR to HDR stage takes
    seven colours to PQ and to HLG within two 8-bit codes of BT.2408's mapping, by writeback;
  - colorop: a plane's SDR-to-PQ and SDR-to-HLG color pipeline against BT.2408's SDR in HDR by
    writeback, and its refusals: part bypassed, a negative coefficient, two planes' pipelines apart;
    then the bottom plane's PQ-to-SDR pipeline on greys and colours against PQ decoded to a 100-nit
    display and gamma 2.2, and its refusals: part bypassed, a multiplier past the gain's range, on a
    plane above; an interface at half alpha over it, source-over; then, there, a bottom plane with
    no pipeline passed unmapped beneath an SDR plane mapped to PQ;
  - scope: each stage under the interface, the planes it maps: its own alone, or the whole output;
  - pacing: a minute of nonblocking commits, each after the last flip event, the video plane
    scaled and an idle plane in every commit, as a player makes them: none refused;
  - hdmi: SDR, PQ and HLG with max bpc 8 and 10 give the InfoFrames and colorimetry the dw-hdmi
    registers then hold;
  - hdr10plus: the CRTC's HDR10PLUS_VSIF refuses a short payload and a wrong OUI, then a payload,
    a second one and none (HDMI's own VSIF back) switch the dw-hdmi VSIF in place, with no mode set,
    and a mode set keeps it;
  - underruns: the CRTC's TCON underflow count holds still over a static picture;
  - rating: a synthetic HDMI 2.0 screen offering 8K to 720p at 24 to 120 Hz; each mode the driver
    keeps, 10 s at a player's pace with the video at the mode's size, sustained with every flip on
    time, no underrun and nothing new in the kernel log; the verdicts, the largest mode and the
    fastest;
  - sinks: each synthetic screen gets HDR for the EOTFs it lists; what the box sends for the rest
    is recorded, as are the mappings the engine did and those left to the GPU.
Exit 0 all passed, 1 a failure, 77 nothing to check.
"""

import argparse
import contextlib
import ctypes
import errno
import fcntl
import glob
import itertools
import math
import mmap
import os
import select
import re
import struct
from pathlib import Path
import subprocess
import sys
import time

# ---- DRM uAPI, as drm.h and drm_mode.h lay it out
u32, u64, u16 = ctypes.c_uint32, ctypes.c_uint64, ctypes.c_uint16


def S(name, fields):
    return type(name, (ctypes.Structure,), {"_fields_": fields})


ClientCap = S("ClientCap", [("capability", u64), ("value", u64)])
CardRes = S(
    "CardRes",
    [
        ("fbs", u64),
        ("crtcs", u64),
        ("connectors", u64),
        ("encoders", u64),
        ("count_fbs", u32),
        ("count_crtcs", u32),
        ("count_connectors", u32),
        ("count_encoders", u32),
        ("min_w", u32),
        ("max_w", u32),
        ("min_h", u32),
        ("max_h", u32),
    ],
)
ModeInfo = S(
    "ModeInfo",
    [
        ("clock", u32),
        ("hdisplay", u16),
        ("hsync_start", u16),
        ("hsync_end", u16),
        ("htotal", u16),
        ("hskew", u16),
        ("vdisplay", u16),
        ("vsync_start", u16),
        ("vsync_end", u16),
        ("vtotal", u16),
        ("vscan", u16),
        ("vrefresh", u32),
        ("flags", u32),
        ("type", u32),
        ("name", ctypes.c_char * 32),
    ],
)
Crtc = S(
    "Crtc",
    [
        ("set_connectors", u64),
        ("count_connectors", u32),
        ("crtc_id", u32),
        ("fb_id", u32),
        ("x", u32),
        ("y", u32),
        ("gamma_size", u32),
        ("mode_valid", u32),
        ("mode", ModeInfo),
    ],
)
Connector = S(
    "Connector",
    [
        ("encoders", u64),
        ("modes", u64),
        ("props", u64),
        ("prop_values", u64),
        ("count_modes", u32),
        ("count_props", u32),
        ("count_encoders", u32),
        ("encoder_id", u32),
        ("connector_id", u32),
        ("connector_type", u32),
        ("connector_type_id", u32),
        ("connection", u32),
        ("mm_width", u32),
        ("mm_height", u32),
        ("subpixel", u32),
        ("pad", u32),
    ],
)
PlaneRes = S("PlaneRes", [("planes", u64), ("count_planes", u32)])
Plane = S(
    "Plane",
    [
        ("plane_id", u32),
        ("crtc_id", u32),
        ("fb_id", u32),
        ("possible_crtcs", u32),
        ("gamma_size", u32),
        ("count_format_types", u32),
        ("format_types", u64),
    ],
)
ObjProps = S(
    "ObjProps",
    [("props", u64), ("values", u64), ("count_props", u32), ("obj_id", u32), ("obj_type", u32)],
)
Property = S(
    "Property",
    [
        ("values", u64),
        ("enum_blobs", u64),
        ("prop_id", u32),
        ("flags", u32),
        ("name", ctypes.c_char * 32),
        ("count_values", u32),
        ("count_enum_blobs", u32),
    ],
)
PropEnum = S("PropEnum", [("value", u64), ("name", ctypes.c_char * 32)])
CreateBlob = S("CreateBlob", [("data", u64), ("length", u32), ("blob_id", u32)])
GetBlob = S("GetBlob", [("blob_id", u32), ("length", u32), ("data", u64)])
BlobId = S("BlobId", [("blob_id", u32)])
# libdrm's own, as xf86drmMode.h lays them out
PropertyBlob = S("PropertyBlob", [("id", u32), ("length", u32), ("data", ctypes.c_void_p)])
FormatModifier = S(
    "FormatModifier", [("fmt_idx", u32), ("mod_idx", u32), ("fmt", u32), ("mod", u64)]
)
CreateDumb = S(
    "CreateDumb",
    [
        ("height", u32),
        ("width", u32),
        ("bpp", u32),
        ("flags", u32),
        ("handle", u32),
        ("pitch", u32),
        ("size", u64),
    ],
)
MapDumb = S("MapDumb", [("handle", u32), ("pad", u32), ("offset", u64)])
FbId = S("FbId", [("fb_id", u32)])
DestroyDumb = S("DestroyDumb", [("handle", u32)])
PrimeHandle = S("PrimeHandle", [("handle", u32), ("flags", u32), ("fd", ctypes.c_int32)])
FbCmd2 = S(
    "FbCmd2",
    [
        ("fb_id", u32),
        ("width", u32),
        ("height", u32),
        ("pixel_format", u32),
        ("flags", u32),
        ("handles", u32 * 4),
        ("pitches", u32 * 4),
        ("offsets", u32 * 4),
        ("modifier", u64 * 4),
    ],
)
Atomic = S(
    "Atomic",
    [
        ("flags", u32),
        ("count_objs", u32),
        ("objs", u64),
        ("count_props", u64),
        ("props", u64),
        ("values", u64),
        ("reserved", u64),
        ("user_data", u64),
    ],
)


def iowr(nr, struct_type):
    return (3 << 30) | (ctypes.sizeof(struct_type) << 16) | (ord("d") << 8) | nr


IOCTL = {
    "cap": iowr(0x0D, ClientCap),
    "res": iowr(0xA0, CardRes),
    "crtc": iowr(0xA1, Crtc),
    "connector": iowr(0xA7, Connector),
    "planes": iowr(0xB5, PlaneRes),
    "plane": iowr(0xB6, Plane),
    "props": iowr(0xB9, ObjProps),
    "property": iowr(0xAA, Property),
    "blob": iowr(0xBD, CreateBlob),
    "unblob": iowr(0xBE, BlobId),
    "getblob": iowr(0xAC, GetBlob),
    "dumb": iowr(0xB2, CreateDumb),
    "map": iowr(0xB3, MapDumb),
    "addfb2": iowr(0xB8, FbCmd2),
    "rmfb": iowr(0xAF, FbId),
    "destroy-dumb": iowr(0xB4, DestroyDumb),
    "prime": iowr(0x2D, PrimeHandle),
    "atomic": iowr(0xBC, Atomic),
}
CAP_ATOMIC, CAP_WRITEBACK = 3, 5
OBJ_CRTC, OBJ_CONNECTOR, OBJ_PLANE = 0xCCCCCCCC, 0xC0C0C0C0, 0xEEEEEEEE
CONNECTOR_HDMIA, CONNECTOR_WRITEBACK = 11, 18
PAGE_FLIP_EVENT, TEST_ONLY, NONBLOCK, ALLOW_MODESET = 0x1, 0x100, 0x200, 0x400
PROP_IMMUTABLE = 0x4
# set where a plane has them, as a YUV plane without COLOR_ENCODING takes BT.709
OPTIONAL_PLANE_PROPS = {"COLOR_ENCODING", "COLOR_RANGE", "EOTF", "zpos"}
# dw-hdmi's input video mapping and colour depth registers
TX_INVID0, VP_PR_CD = 0x0200, 0x0801
# max bpc 10 on a 4:2:0-capable screen: 10-bit RGB where it fits HDMI 2.0, 10-bit YCbCr 4:2:0 at
# 4K60 where 10-bit RGB would need 742.5 MHz; (AVI format, TX_INVID0, VP_PR_CD)
DEEP_COLOUR_CASES = [(1920, ("RGB", 0x03, 0x50)), (3840, ("YCbCr 4:2:0", 0x0B, 0x50))]
# the vendor 6.1 kernel's own: 4:2:0 only past HDMI 1.4's rate, and 30-bit colour
VENDOR_DEEP_COLOUR = {"color_format": 3, "color_depth": 10}
# a colour away from both ends, and the CRTC gamma curves it goes through
GAMMA_SIGNAL = (105, 174, 49)
GAMMA_TABLES = (
    ("identity", lambda v: v),
    ("inversion", lambda v: 1 - v),
    ("square", lambda v: v * v),
)
# a window's region plane, by the vendor's name: Esmart0-win1 is Esmart0-win0's region 1
REGION_NAME = re.compile(r"^(.*-win)([1-9])$")
REGION_RGBS = [(200, 40, 40), (40, 200, 40), (40, 40, 200), (200, 200, 40)]
# DRM's 3D frame packing mode flag; dw-hdmi's vendor InfoFrame payload, active lines and the
# payload frame packing sends: HDMI_Video_Format 3D, 3D_Structure 0
MODE_FLAG_3D_MASK, MODE_FLAG_3D_FRAME_PACKING = 0x1F << 14, 1 << 14
CAP_STEREO_3D = 1
# DRM's plane color pipelines: their client cap, the colorop object, PQ 125's 1.0 in nits, and
# S31.32's one and sign
CAP_COLOR_PIPELINE, OBJ_COLOROP = 7, 0xFAFAFAFA
PQ_125_UNIT_NITS = 80
S31_32_ONE, S31_32_SIGN = 1 << 32, 1 << 63
# a plane's SDR-to-HDR pipeline, then its last curve by target
SDR_TO_HDR = ("Gamma 2.2", "3x4 Matrix", "Multiplier")
HDR_CURVES = {"PQ": "PQ 125 Inverse EOTF", "HLG": "HLG Inverse EOTF"}
# a plane's PQ-to-SDR pipeline; the display's white it maps to, in nits; a multiplier past the
# gain's range; an interface colour and its alpha laid over it; its signals, PQ codes: greys and
# colours, saturated ones beside
PQ_TO_SDR = ("PQ 125 EOTF", "3x4 Matrix", "Multiplier", "Gamma 2.2 Inverse")
# where the kernel offers a tone map: its luminance LUT after the EOTF
PQ_TO_SDR_TONE = PQ_TO_SDR[:1] + ("1D LUT Luminance",) + PQ_TO_SDR[1:]
# the PQ to SDR tone map: its points, a halving and a compressing curve y = x / (1 + k x), on the
# luma of the PQ code values as BT.2020 weighs them
PQ2SDR_TONE_POINTS = 257
PQ2SDR_TONE_HALF = 0.5
PQ2SDR_TONE_K = 50
BT2020_LUMA = (0.2627, 0.6780, 0.0593)
LUT32_ONE = (1 << 32) - 1
PQ2SDR_WHITE_NITS = 100
PQ2SDR_MULT_PAST = 10
# a coefficient that rounds to 32 in Q10, past the engine's signed 16 bits
PQ2SDR_CSC_PAST = ((31.9999, 0, 0), (0, 1, 0), (0, 0, 1))
PQ2SDR_OVER, PQ2SDR_OVER_ALPHA = (200, 30, 30), 128
# the blend check's interface colour and alpha, over the video plane
BLEND_RGB, BLEND_ALPHA = (200, 100, 0), 128
PQ2SDR_SIGNALS = tuple((v, v, v) for v in (0, 32, 64, 96, 128, 160, 255)) + (
    (224, 64, 0),
    (64, 224, 128),
    (0, 96, 224),
    (255, 160, 64),
)
IDENTITY3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
FC_VSDPAYLOAD0, FC_VSDPAYLOAD1, FC_INVACTV0, FC_INVACTV1 = 0x1032, 0x1033, 0x1005, 0x1006
FRAME_PACKING_PAYLOAD = (0x40, 0x00)
# dw-hdmi's packetizer: the 4:2:2 packing, 16, 20 or 24 bits
VP_REMAP = 0x0803
# (width at 60 Hz, "color format" asked, max bpc) -> (AVI format, VP_PR_CD depth, VP_REMAP): 4:4:4
# at 10 bits where its TMDS rate fits, 8 at 4K60; 4:2:2 20-bit at the pixel clock, 4K60 included
COLOR_FORMAT_CASES = [
    ((1920, "YUV 4:4:4", 10), ("YCbCr 4:4:4", 5, 0)),
    ((1920, "YUV 4:4:4", 8), ("YCbCr 4:4:4", 4, 0)),
    ((1920, "YUV 4:2:2", 10), ("YCbCr 4:2:2", 0, 1)),
    ((3840, "YUV 4:2:2", 10), ("YCbCr 4:2:2", 0, 1)),
    ((3840, "YUV 4:4:4", 10), ("YCbCr 4:4:4", 4, 0)),
    ((3840, "RGB", 10), ("RGB", 4, 0)),
    ((1920, "YUV 4:2:0", 8), ("YCbCr 4:2:0", 4, 0)),
    ((3840, "YUV 4:2:0", 8), ("YCbCr 4:2:0", 4, 0)),
]
# dw-hdmi's audio: I2S lanes enabled, AVI-style channel count, sample packet layout
AUD_CONF0, FC_AUDICONF0, FC_AUDSCONF = 0x3100, 0x1025, 0x1063
# every LPCM combination HDMI carries to a screen taking 8 channels: its rates, stereo, 5.1 and 7.1,
# and each sample container
HDMI_RATES = (32000, 44100, 48000, 88200, 96000, 176400, 192000)
HDMI_CHANNELS = (2, 6, 8)
LPCM_SAMPLES = ("S16_LE", "S24_LE", "S32_LE")
# aplay's words for a combination the card does not take, or plays at another rate
NOT_OFFERED = re.compile(r"non available|not available|not accurate|invalid argument", re.I)
# IEC 61937 passthrough as IEC958 subframes, non-audio: (channels, Hz, the AUD_CONF2 mode dw-hdmi
# takes it in): stereo NLPCM at AC-3 and DTS rates and at four times them for E-AC-3 and DTS-HD HRA,
# and 8 channels at 192 kHz as HBR for TrueHD and DTS-HD MA; AUD_CONF1 its width
AUD_CONF1, AUD_CONF2, AUD_CONF1_BPCUV = 0x3101, 0x3103, 0x15
NLPCM, HBR = 0x02, 0x01
PASSTHROUGH_CASES = [(2, rate, NLPCM) for rate in (32000, 44100, 48000, 176400, 192000)] + [
    (8, 192000, HBR)
]
# a cursor: its side, its colour, and the desktop's under it
CURSOR_SIDE, CURSOR_RGB, DESKTOP_RGB = 64, (220, 30, 30), (40, 40, 40)
# the picture beside a cursor, sampled along its row this many pixels apart
BESIDE_STEP = 24
PLAY_SECONDS = 3
PLAY_SLACK = 0.3
# where the driver picks the bus format itself, the check is judged; elsewhere recorded
DEEP_COLOUR_HDMI = b"rockchip,rk3528-dw-hdmi"
# what an atomic check answers for a state the driver cannot show
REFUSED = {errno.EINVAL, errno.ERANGE}
# a capture width no multiple of 16, its pitch padded past the row: the RK3528's case
UNPACKED_CAPTURE_WIDTH = 1128
# the pattern's quadrants, (column, row)
# black and white side by side, and each Broadcast RGB setting's Y' for them; every other capture
# asks for Automatic, as a client before may have left the setting at Full
QUADRANT_RANGE = {
    (0, 0): (0, 0, 0),
    (1, 0): (255, 255, 255),
    (0, 1): (0, 0, 0),
    (1, 1): (255, 255, 255),
}
RANGE_CODES = {"Automatic": (16, 235), "Full": (0, 255), "Limited 16:235": (16, 235)}
RANGE_TOLERANCE = 2
QUADRANT_RGB = {
    (0, 0): (200, 40, 40),
    (1, 0): (40, 200, 40),
    (0, 1): (40, 40, 200),
    (1, 1): (200, 200, 40),
}
# a transform: whether it swaps the source's sides, and where each source quadrant lands on screen;
# DRM's rotations turn counter-clockwise
ROTATIONS = {
    "rotate-0": (False, {(0, 0): (0, 0), (1, 0): (1, 0), (0, 1): (0, 1), (1, 1): (1, 1)}),
    "rotate-180": (False, {(0, 0): (1, 1), (1, 0): (0, 1), (0, 1): (1, 0), (1, 1): (0, 0)}),
    "reflect-x": (False, {(0, 0): (1, 0), (1, 0): (0, 0), (0, 1): (1, 1), (1, 1): (0, 1)}),
    "reflect-y": (False, {(0, 0): (0, 1), (1, 0): (1, 1), (0, 1): (0, 0), (1, 1): (1, 0)}),
    "rotate-90": (True, {(0, 0): (0, 1), (1, 0): (0, 0), (0, 1): (1, 1), (1, 1): (1, 0)}),
    "rotate-270": (True, {(0, 0): (1, 0), (1, 0): (1, 1), (0, 1): (0, 0), (1, 1): (0, 1)}),
}
PLANE_TYPES = {0: "overlay", 1: "primary", 2: "cursor"}
# AFBC: Arm's 16x16 superblock layout, no YTR or split; a 16-byte header a superblock, then its 16
# 4x4 sub-blocks, size code 1 for one stored uncompressed
AFBC_16X16 = 0x08 << 56 | 1
AFBC_SIDE, AFBC_BLOCK, AFBC_HEADER_BYTES, AFBC_UNCOMPRESSED = 256, 16, 16, 1
# lines of it shown, as a player crops 1080 from 1088: not a whole number of superblocks
AFBC_CROPPED_LINES = 240
# a decoder's 4K picture in AFBC, as rkvdec writes it: 16x16 superblocks, sparse, YUV 4:2:0 in 12
# bits a pixel
YUV420_8BIT = 0x38305559
AFBC_SPARSE = 1 << 6
AFBC_VIDEO_SIZE = (3840, 2160)
AFBC_YUV420_BPP = 12
# the picture's width as a share of the screen's: full screen, then the windows a player asks
# 2.5× and 2.86× down on a 1080p mode: either side of where Rockchip's RK3528 starts to drop lines
VIDEO_SHARES = (1.0, 0.8, 0.75, 0.7, 2 / 3, 0.5, 1 / 3, 0.25)
VIDEO_HOLD_SECONDS = 3
# writeback-stream: a stream's capture each frame, the video plane's grey read back
STREAM_FRAMES = 120
STREAM_VIDEO_SIZE = (1920, 1080)
STREAM_LAST_WAIT_SECONDS = 0.1
# a writeback's interrupt may follow the vblank that ends its frame: the H616's by 0.44 ms
STREAM_WRITTEN_FRAMES = 0.25
WRITEBACK_WAIT_SECONDS = 2
STREAM_GREY = 128
STREAM_RAMP_LOW, STREAM_RAMP_SPAN = 48, 160
STREAM_TOLERANCE = 6
STREAM_RATE_SHARE = 0.95
STREAM_CAPTURES = 3
STREAM_GRID = 8
# writeback-order: two flat pictures in turn, told apart by which side of the split their luma reads
ORDER_LUMAS = (48, 208)
ORDER_SPLIT = 128
ORDER_ROWS = 16
# an interrupt line this busy is a storm: no display block needs one this often
IRQ_STORM_PER_SECOND = 10000
FB_MODIFIERS = 1 << 1
PACING_SECONDS = 60
# a session's units, in the order they let the display go: the display manager, then the seat
# daemon, which keeps DRM master on the card with no session
SESSION_UNITS = ("greetd.service", "seatd.service")
RUNG_SECONDS = 10
# Kernel log lines that only a screen absent from the bus raises, not a box falling behind.
NO_SCREEN_NOISE = re.compile(r"scdc|ddc|i2c|edid|hpd|hot.?plug|phy", re.I)
# Kernel log lines from buses and radios off the display path: a rung falls on its own lines only.
OFF_PATH_NOISE = re.compile(r"usb\d*-port|\bSKW|wlan\d|\bmmc\d|Bluetooth", re.I)
PLANE_STATE_LINE = re.compile(r"^plane\[(\d+)\]: (\S+)", re.M)
EBUSY = 16
XRGB8888, ARGB8888, NV12, P010 = 0x34325258, 0x34325241, 0x3231564E, 0x30313050
RGB888, RGB565 = 0x34324752, 0x36314752


def fourcc(code):
    return int.from_bytes(code.encode(), "little")


BGR888, NV21, YUV420, AYUV = fourcc("BG24"), fourcc("NV21"), fourcc("YU12"), fourcc("AYUV")
PACKED_BPP = {RGB888: 24, BGR888: 24, RGB565: 16}
# a 32-bit RGB format's channel shifts, R, G, B, and the bits a channel
PACKED_RGB = {
    fourcc(code): layout
    for codes, layout in (
        (("XR24", "AR24"), (16, 8, 0, 8)),
        (("XB24", "AB24"), (0, 8, 16, 8)),
        (("RX24", "RA24"), (24, 16, 8, 8)),
        (("BX24", "BA24"), (8, 16, 24, 8)),
        (("XR30", "AR30"), (20, 10, 0, 10)),
        (("XB30", "AB30"), (0, 10, 20, 10)),
    )
    for code in codes
}
# 4:2:0 with 8-bit codes: its chroma planes, as (plane, byte) offsets of Cb and Cr
CHROMA_420 = {NV12: ((1, 0), (1, 1)), NV21: ((1, 1), (1, 0)), YUV420: ((1, 0), (2, 0))}
YCBCR_CAPTURES = (AYUV, *CHROMA_420)
# every format a capture can be read back in, the writeback format ladder
WRITEBACK_LADDER = (*PACKED_RGB, RGB888, BGR888, RGB565, AYUV, *CHROMA_420)
# a corner point this far inside the capture: clear of a 4:2:0 chroma sample shared with nothing
CAPTURE_CORNER_INSET = 2
# the writeback scale ladder: a capture's width and height as fractions of the mode's
WRITEBACK_SCALES = {
    "3/4": (3 / 4, 3 / 4),
    "1/2": (1 / 2, 1 / 2),
    "1/4": (1 / 4, 1 / 4),
    "1/8": (1 / 8, 1 / 8),
    "1/2 across": (1 / 2, 1),
    "1/2 down": (1, 1 / 2),
    "3/4 across": (3 / 4, 1),
    "3/4 across, 1/2 down": (3 / 4, 1 / 2),
    "2/3 by 3/5": (2 / 3, 3 / 5),
    "2x": (2, 2),
}
# an engine that scales its writeback, tried where it refuses the mode's size
HALF_CAPTURE = 2
# the matrices an engine may write an RGB output's Y'CbCr in: no property says which
WRITEBACK_MATRICES = (601, 709)
LUT_POINTS = 17
TOLERANCE = 2
# a Y'CbCr capture's codes: an engine's 10-bit result rounded or cut to 8 bits
YCBCR_TOLERANCE = 1
# a 5-bit channel read back: half a step of the 8-bit code it stands for
RGB565_TOLERANCE = TOLERANCE + 255 // 31 // 2


def display_card():
    """The DRM card with connectors: a GPU loaded first takes card0."""
    names = sorted(Path("/sys/class/drm").glob("card*-*"))
    return f"/dev/dri/{names[0].name.split('-')[0]}" if names else "/dev/dri/card0"


class Drm:
    def __init__(self, path):
        self.fd = os.open(path, os.O_RDWR)
        self.prop_ids = {}

    def call(self, name, arg):
        fcntl.ioctl(self.fd, IOCTL[name], arg)
        return arg

    def ids(self, count):
        return (u32 * max(count, 1))()

    def props(self, obj, kind):
        p = self.call("props", ObjProps(obj_id=obj, obj_type=kind))
        ids, values = self.ids(p.count_props), (u64 * max(p.count_props, 1))()
        self.call(
            "props",
            ObjProps(
                props=ctypes.addressof(ids),
                values=ctypes.addressof(values),
                count_props=p.count_props,
                obj_id=obj,
                obj_type=kind,
            ),
        )
        result = {}
        for i in range(p.count_props):
            prop = self.call("property", Property(prop_id=ids[i]))
            result[prop.name.decode()] = (ids[i], values[i], prop)
        return result

    def enums(self, prop):
        """An enum or bitmask property's names, each to its value or, for a bitmask, its bit."""
        enums = (PropEnum * prop.count_enum_blobs)()
        self.call(
            "property",
            Property(
                prop_id=prop.prop_id,
                enum_blobs=ctypes.addressof(enums),
                count_enum_blobs=prop.count_enum_blobs,
            ),
        )
        return {e.name.decode(): e.value for e in enums}

    def enum_value(self, prop, name):
        return self.enums(prop)[name]

    def blob(self, data):
        buffer = ctypes.create_string_buffer(data, len(data))
        return self.call(
            "blob", CreateBlob(data=ctypes.addressof(buffer), length=len(data))
        ).blob_id

    def unblob(self, blob_id):
        self.call("unblob", BlobId(blob_id=blob_id))

    def getblob(self, blob_id):
        length = self.call("getblob", GetBlob(blob_id=blob_id)).length
        data = ctypes.create_string_buffer(length)
        self.call("getblob", GetBlob(blob_id=blob_id, length=length, data=ctypes.addressof(data)))
        return data.raw

    def prop_range(self, prop):
        values = (u64 * 2)()
        self.call(
            "property",
            Property(prop_id=prop.prop_id, values=ctypes.addressof(values), count_values=2),
        )
        return values[0], values[1]

    def wait_flip(self, timeout=1.0):
        """True once a page-flip event arrives on the card."""
        ready, _, _ = select.select([self.fd], [], [], timeout)
        return bool(ready) and len(os.read(self.fd, 4096)) > 0

    def commit(self, changes, flags=ALLOW_MODESET):
        """changes: {object id: {property id: value}}; an error comes back as its errno."""
        objs = list(changes)
        counts = (u32 * len(objs))(*[len(changes[o]) for o in objs])
        flat = [(p, v) for o in objs for p, v in changes[o].items()]
        props = (u32 * len(flat))(*[p for p, _ in flat])
        values = (u64 * len(flat))(*[v & (2**64 - 1) for _, v in flat])
        objarr = (u32 * len(objs))(*objs)
        try:
            self.call(
                "atomic",
                Atomic(
                    flags=flags,
                    count_objs=len(objs),
                    objs=ctypes.addressof(objarr),
                    count_props=ctypes.addressof(counts),
                    props=ctypes.addressof(props),
                    values=ctypes.addressof(values),
                ),
            )
            return 0
        except OSError as error:
            return error.errno


class Buffer:
    handle = fb = 0  # none yet: an allocation that fails leaves nothing to free

    def __init__(self, drm, width, height, fourcc, unpadded=False):
        """unpadded: rows width pixels apart, as a writeback engine without a stride writes them,
        inside the dumb buffer, whose rows are at least as long."""
        self.drm = drm
        yuv = fourcc in (P010, *CHROMA_420)
        bpp = 16 if fourcc == P010 else 8 if yuv else PACKED_BPP.get(fourcc, 32)
        d = drm.call(
            "dumb", CreateDumb(height=height * 3 // 2 if yuv else height, width=width, bpp=bpp)
        )
        self.handle = d.handle
        pitch = width * bpp // 8 if unpadded else d.pitch
        self.width, self.height, self.pitch, self.format = width, height, pitch, fourcc
        self.layout = self.plane_layout(pitch)
        cmd = FbCmd2(width=width, height=height, pixel_format=fourcc)
        for i, (offset, plane_pitch) in enumerate(self.layout):
            cmd.handles[i], cmd.pitches[i], cmd.offsets[i] = d.handle, plane_pitch, offset
        self.fb = drm.call("addfb2", cmd).fb_id
        offset = drm.call("map", MapDumb(handle=d.handle)).offset
        self.map = mmap.mmap(
            drm.fd, d.size, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=offset
        )

    def plane_layout(self, pitch):
        """Each plane's offset and pitch in the one dumb buffer."""
        luma = pitch * self.height
        if self.format == YUV420:
            return [
                (0, pitch),
                (luma, pitch // 2),
                (luma + pitch // 2 * self.height // 2, pitch // 2),
            ]
        if self.format in (P010, *CHROMA_420):
            return [(0, pitch), (luma, pitch)]
        return [(0, pitch)]

    def codes(self, x, y):
        """A Y'CbCr capture's 8-bit Y', Cb and Cr at a pixel."""
        if self.format == AYUV:  # A, Y, Cb, Cr from the top byte down
            (value,) = struct.unpack_from("<I", self.map, y * self.pitch + x * 4)
            return value >> 16 & 255, value >> 8 & 255, value & 255
        (cb_plane, cb_byte), (cr_plane, cr_byte) = CHROMA_420[self.format]
        step = 2 if self.format != YUV420 else 1
        at = lambda plane, byte: (
            self.layout[plane][0] + y // 2 * self.layout[plane][1] + x // 2 * step + byte
        )
        return (
            self.map[y * self.pitch + x],
            self.map[at(cb_plane, cb_byte)],
            self.map[at(cr_plane, cr_byte)],
        )

    def __del__(self):
        """Its memory back once the check that made it lets it go: without the display's IOMMU every
        buffer is contiguous, and a run's buffers outgrow the CMA pool. A closed card freed it."""
        try:
            if self.fb:
                self.drm.call("rmfb", FbId(fb_id=self.fb))
            if self.handle:
                self.drm.call("destroy-dumb", DestroyDumb(handle=self.handle))
        except OSError:
            pass

    def fill_rgb(self, rgb, alpha=255, rows=None):
        row = struct.pack("<I", alpha << 24 | rgb[0] << 16 | rgb[1] << 8 | rgb[2]) * self.width
        for y in rows or range(self.height):
            self.map[y * self.pitch : y * self.pitch + len(row)] = row

    def fill_quadrants(self, rgbs):
        """XRGB8888, each quadrant one colour: rgbs[(column, row)]."""
        pixel = lambda rgb: struct.pack("<I", 0xFF << 24 | rgb[0] << 16 | rgb[1] << 8 | rgb[2])
        half = self.width // 2
        for qy in (0, 1):
            row = pixel(rgbs[(0, qy)]) * half + pixel(rgbs[(1, qy)]) * (self.width - half)
            for y in range(qy * self.height // 2, (qy + 1) * self.height // 2):
                self.map[y * self.pitch : y * self.pitch + len(row)] = row

    def fill_yuv(self, code):
        """The whole NV12 picture one 8-bit Y'CbCr code."""
        for y in range(self.height):
            self.map[y * self.pitch : y * self.pitch + self.width] = bytes([code[0]]) * self.width
        for y in range(self.height // 2):
            row = (self.height + y) * self.pitch
            self.map[row : row + self.width] = bytes([code[1], code[2]]) * (self.width // 2)

    def fill_patches(self, codes, grid, side):
        """YUV codes, row-major over a grid of square patches; P010 codes are 10-bit."""
        wide = self.format == P010
        pack = (lambda c: struct.pack("<H", c << 6)) if wide else (lambda c: bytes([c]))
        for py in range(grid):
            for y in range(side):
                luma = b"".join(pack(codes[py * grid + px][0]) * side for px in range(grid))
                row = py * side + y
                self.map[row * self.pitch : row * self.pitch + len(luma)] = luma
            for y in range(side // 2):
                chroma = b"".join(
                    (pack(codes[py * grid + px][1]) + pack(codes[py * grid + px][2])) * (side // 2)
                    for px in range(grid)
                )
                row = self.height + py * side // 2 + y
                self.map[row * self.pitch : row * self.pitch + len(chroma)] = chroma

    def pixel(self, x, y, matrix=709):
        """R'G'B' 8-bit, by the format's DRM definition; a Y'CbCr capture read as limited range by
        matrix, BT.709 for a YCbCr output."""
        if self.format in YCBCR_CAPTURES:
            return to8(yuv_to_rgb([c * 4 / 1023 for c in self.codes(x, y)], matrix))
        if self.format in (RGB888, BGR888):  # memory order B, G, R; BGR888's R, G, B
            b, g, r = self.map[y * self.pitch + x * 3 : y * self.pitch + x * 3 + 3]
            return (r, g, b) if self.format == RGB888 else (b, g, r)
        if self.format == RGB565:
            (value,) = struct.unpack_from("<H", self.map, y * self.pitch + x * 2)
            r, g, b = value >> 11, value >> 5 & 63, value & 31
            return r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2
        (value,) = struct.unpack_from("<I", self.map, y * self.pitch + x * 4)
        *shifts, bits = PACKED_RGB.get(self.format, PACKED_RGB[XRGB8888])
        return tuple((value >> shift & (1 << bits) - 1) >> bits - 8 for shift in shifts)


# ---- colour, enough to build tone-mapping tables a display engine applies
def rotation_value(bits, name):
    """A rotation property's value: DRM takes exactly one rotate- bit, a reflection beside it."""
    value = 1 << bits[name]
    return value | 1 << bits["rotate-0"] if name.startswith("reflect-") else value


def pq_eotf(e):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    p = min(max(e, 0.0), 1.0) ** (1 / m2)
    return (max(p - c1, 0.0) / (c2 - c3 * p)) ** (1 / m1) * 10000


def pq_oetf(nits):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    y = (max(nits, 0.0) / 10000) ** m1
    return ((c1 + c2 * y) / (1 + c3 * y)) ** m2


def pq_tone_mapped(signal, curve, white):
    """A PQ pixel tone-mapped as the RK3528's engine does and shown at white with gamma 2.2: the curve
    maps the luma of its PQ codes, and its light scales by what that does to the luma's light."""
    codes = [c / 255 for c in signal]
    luma = sum(w * c for w, c in zip(BT2020_LUMA, codes))
    scale = pq_eotf(curve(luma)) / pq_eotf(luma) if pq_eotf(luma) else 0
    return to8([(pq_eotf(c) * scale / white) ** (1 / 2.2) for c in codes])


def hlg_eotf(e, peak=1000.0):
    a, b, c = 0.17883277, 0.28466892, 0.55991073
    e = [min(max(x, 0.0), 1.0) for x in e]
    lin = [x * x / 3 if x <= 0.5 else (math.exp((x - c) / a) + b) / 12 for x in e]
    luma = 0.2627 * lin[0] + 0.6780 * lin[1] + 0.0593 * lin[2]
    gain = peak * luma**0.2 if luma > 0 else 0.0
    return [gain * x for x in lin]


def bt1886(nits, white=100.0):
    return min(max(nits / white, 0.0), 1.0) ** (1 / 2.4)


def tone(nits, peak=1000.0, white=100.0):
    x = nits / white
    return white * x * (1 + x / (peak / white) ** 2) / (1 + x)


BT2020_TO_709 = ((1.6605, -0.5876, -0.0728), (-0.1246, 1.1329, -0.0083), (-0.0182, -0.1006, 1.1187))
BT709_TO_2020 = (
    (0.627404, 0.329283, 0.043313),
    (0.069097, 0.919540, 0.011362),
    (0.016391, 0.088013, 0.895595),
)
SDR_WHITE = 0.203  # of 1000 nits
# greys, primaries and a mid green: an SDR to HDR stage's checks
SDR2HDR_SIGNALS = (
    (64, 64, 64),
    (128, 128, 128),
    (255, 255, 255),
    (255, 0, 0),
    (0, 255, 0),
    (0, 0, 255),
    (105, 174, 49),
)
KR_KB = {601: (0.299, 0.114), 709: (0.2126, 0.0722), 2020: (0.2627, 0.0593)}


def matrix(m, v):
    return [sum(m[r][c] * v[c] for c in range(3)) for r in range(3)]


def yuv_to_rgb(v, space):
    """Limited-range Y'CbCr, normalized 10-bit codes, to R'G'B' 0..1."""
    kr, kb = KR_KB[space]
    y, u, w = (v[0] * 1023 - 64) / 876, (v[1] * 1023 - 512) / 896, (v[2] * 1023 - 512) / 896
    r, b = y + 2 * (1 - kr) * w, y + 2 * (1 - kb) * u
    return [r, (y - kr * r - kb * b) / (1 - kr - kb), b]


def rgb_to_yuv(rgb, space):
    kr, kb = KR_KB[space]
    r, g, b = [min(max(c, 0.0), 1.0) for c in rgb]
    y = kr * r + (1 - kr - kb) * g + kb * b
    return [
        (y * 876 + 64) / 1023,
        ((b - y) / (2 * (1 - kb)) * 896 + 512) / 1023,
        ((r - y) / (2 * (1 - kr)) * 896 + 512) / 1023,
    ]


def hdr10_to_sdr(v):
    lin = [tone(pq_eotf(c)) for c in yuv_to_rgb(v, 2020)]
    return rgb_to_yuv([bt1886(c) for c in matrix(BT2020_TO_709, lin)], 709)


def hlg_to_sdr(v):
    lin = [tone(c) for c in hlg_eotf(yuv_to_rgb(v, 2020))]
    return rgb_to_yuv([bt1886(c) for c in matrix(BT2020_TO_709, lin)], 709)


def sdr_to_pq(v):
    lin = [100 * min(max(c, 0.0), 1.0) ** 2.4 for c in yuv_to_rgb(v, 709)]
    return rgb_to_yuv([pq_oetf(c) for c in matrix(BT709_TO_2020, lin)], 2020)


def hlg_to_pq(v):
    return rgb_to_yuv([pq_oetf(c) for c in hlg_eotf(yuv_to_rgb(v, 2020))], 2020)


def hlg_oetf(e):
    a, b, c = 0.17883277, 0.28466892, 0.55991073
    return math.sqrt(3 * e) if e <= 1 / 12 else a * math.log(12 * e - b) + c


def sdr_to_hdr(rgb, target):
    """BT.2408's SDR in HDR: gamma 2.2, BT.709 to BT.2020, white at 203 nits of PQ or of a 1000-nit HLG."""
    lin = [SDR_WHITE * c for c in matrix(BT709_TO_2020, [c**2.2 for c in rgb])]
    if target == "PQ":
        return [pq_oetf(c * 1000) for c in lin]
    luma = 0.2627 * lin[0] + 0.6780 * lin[1] + 0.0593 * lin[2]
    gain = luma ** (1 / 1.2 - 1) if luma > 0 else 0.0
    return [hlg_oetf(gain * c) for c in lin]


# ---- Rockchip's VOP2 SDR to HDR stage: struct hdr_extend for its CRTC's HDR_EXT_DATA
# The SDR inverse-gamma segments, as the engine takes them: 137 slopes, the input each segment
# starts at, and the slope index each one changes at.
RK_INV_GAMMA = (
    0,
    49,
    223,
    545,
    1026,
    1677,
    2504,
    3515,
    4715,
    6110,
    7704,
    3959,
    4870,
    5886,
    7007,
    3577,
    4198,
    4874,
    5604,
    6391,
    7235,
    8136,
    4126,
    4609,
    5122,
    5664,
    6235,
    6837,
    7470,
    8133,
    4109,
    4458,
    4822,
    5202,
    5598,
    6010,
    6438,
    6881,
    7342,
    7818,
    3939,
    4187,
    4442,
    4706,
    4978,
    5259,
    5548,
    5845,
    6151,
    6466,
    6789,
    7121,
    7461,
    7810,
    8168,
    4106,
    4290,
    4478,
    4671,
    4868,
    5070,
    5275,
    5486,
    5701,
    5920,
    6144,
    6373,
    6606,
    6843,
    7086,
    7332,
    7584,
    7840,
    8101,
    4067,
    4200,
    4335,
    4473,
    4613,
    4755,
    4900,
    5047,
    5196,
    5348,
    5503,
    5659,
    5818,
    5980,
    6144,
    6310,
    6479,
    6650,
    6823,
    6999,
    7178,
    7359,
    7542,
    7728,
    7916,
    8107,
    4066,
    4162,
    4260,
    4360,
    4460,
    4562,
    4665,
    4769,
    4875,
    4982,
    5090,
    5199,
    5310,
    5422,
    5535,
    5649,
    5765,
    5882,
    6000,
    6120,
    6241,
    6363,
    6486,
    6611,
    6737,
    6864,
    6993,
    7123,
    7254,
    7387,
    7521,
    7656,
    7792,
    7930,
    8069,
    4043,
    4114,
    0,
)
RK_INV_GAMMA_START = (0, 81, 106, 155, 212, 285, 398, 543, 744, 1017, 1024, 0)
RK_INV_GAMMA_CHANGE = (0, 11, 15, 22, 30, 40, 55, 74, 100, 135, 137, 0)
# Per target: the SDR white's log scale and the engine's r and t terms, then sdr2hdr_ctrl (gating,
# and bit 3 for an HLG output) and hdr_mode (SDR2HDR10_USERSPACE, SDR2HLG_USERSPACE).
RK_TARGETS = {
    "PQ": (SDR_WHITE / 10, 1020, 0, 4913, 0x2, 100),
    "HLG": (SDR_WHITE, 850, -171, 4094, 0xA, 101),
}
RK_HDRVIVID_EN = 0x203  # enable, gating, tone-scale bypass
RK_HDR_EXTEND_SIZE = 12428
RK_HDRVIVID_WORDS = 799
RK_WORD = {
    "ctrl": 0,
    "fix": 1,
    "t_fix": 2,
    "csc": 3,
    "hdrvivid": 8,
    "inv_gamma": 365,
    "start": 434,
    "change": 440,
    "smgain": 446,
    "hdr_mode": 510,
}


def rk_sdr2hdr(target):
    white, scale, r_fix, t_fix, ctrl, mode = RK_TARGETS[target]
    regs = [0] * RK_HDRVIVID_WORDS
    q13 = [round(c * 8192) for row in BT709_TO_2020 for c in row] + [0]
    s_fix = -round(math.log10(white) * scale)
    pairs = lambda v: [v[i] | v[i + 1] << 16 for i in range(0, len(v), 2)]
    for name, words in (
        ("ctrl", [ctrl]),
        ("fix", [s_fix & 0xFFF | (r_fix & 0xFFF) << 16]),
        ("t_fix", [t_fix]),
        ("csc", pairs(q13)),
        ("hdrvivid", [RK_HDRVIVID_EN]),
        ("inv_gamma", pairs(RK_INV_GAMMA)),
        ("start", pairs(RK_INV_GAMMA_START)),
        ("change", pairs(RK_INV_GAMMA_CHANGE)),
        ("smgain", [1024 | 1024 << 16] * 64),
        ("hdr_mode", [mode]),
    ):
        regs[RK_WORD[name] : RK_WORD[name] + len(words)] = words
    data = struct.pack(f"<2I{RK_HDRVIVID_WORDS}I", 0, 4 * RK_HDRVIVID_WORDS, *regs)
    return data.ljust(RK_HDR_EXTEND_SIZE, b"\0")


def lattice(f):
    """17^3 nodes, the first component fastest, as 0..1 floats."""
    n = LUT_POINTS - 1
    return [
        f([x / n, y / n, z / n])
        for z in range(LUT_POINTS)
        for y in range(LUT_POINTS)
        for x in range(LUT_POINTS)
    ]


def quantized(nodes):
    """Each node as the hardware keeps it, 10 bits, and the KMS blob carrying it."""
    unorm = [[round(min(max(c, 0.0), 1.0) * 65535) for c in node] for node in nodes]
    blob = b"".join(struct.pack("<4H", *node, 0) for node in unorm)
    return [[round(c * 1023 / 65535) / 1023 for c in node] for node in unorm], blob


def trilinear(nodes, v):
    n = LUT_POINTS - 1
    base, frac = [], []
    for c in v:
        p = min(max(c, 0.0), 1.0) * n
        i = min(int(p), n - 1)
        base.append(i)
        frac.append(p - i)
    out = [0.0, 0.0, 0.0]
    for corner in range(8):
        weight, at = 1.0, []
        for c in range(3):
            bit = corner >> c & 1
            at.append(base[c] + bit)
            weight *= frac[c] if bit else 1 - frac[c]
        node = nodes[(at[2] * LUT_POINTS + at[1]) * LUT_POINTS + at[0]]
        for c in range(3):
            out[c] += weight * node[c]
    return out


def to8(rgb):
    return tuple(round(min(max(c, 0.0), 1.0) * 255) for c in rgb)


def edid_block(data):
    return data + bytes([(-sum(data)) & 0xFF])


# ---- a synthetic screen over whatever the box has: the HDMI connector's EDID through debugfs
EOTF_SDR, EOTF_PQ, EOTF_HLG = 0, 2, 3
SINKS = {
    "SDR": 1 << EOTF_SDR,
    "HDR10": 1 << EOTF_SDR | 1 << EOTF_PQ,
    "HLG": 1 << EOTF_SDR | 1 << EOTF_HLG,
    "HDR10 and HLG": 1 << EOTF_SDR | 1 << EOTF_PQ | 1 << EOTF_HLG,
}


# The rating's modes: name: (CTA VIC, width, height, refresh). 8K and 4K120 need HDMI 2.1, so a box on
# HDMI 2.0 prunes them; 24 Hz is film's rate, 120 Hz frame-sequential 3D's and fast panels'.
LADDER = {
    "8K60": (199, 7680, 4320, 60),
    "8K30": (196, 7680, 4320, 30),
    "4K120": (118, 3840, 2160, 120),
    "4K60": (97, 3840, 2160, 60),
    "4K50": (96, 3840, 2160, 50),
    "4K30": (95, 3840, 2160, 30),
    "4K24": (93, 3840, 2160, 24),
    "1080p120": (63, 1920, 1080, 120),
    "1080p60": (16, 1920, 1080, 60),
    "1080p50": (31, 1920, 1080, 50),
    "1080p24": (32, 1920, 1080, 24),
    "1080i60": (5, 1920, 1080, 60),
    "1080i50": (20, 1920, 1080, 50),
    "720p120": (47, 1280, 720, 120),
    "720p60": (4, 1280, 720, 60),
    "720p50": (19, 1280, 720, 50),
    "576p50": (17, 720, 576, 50),
    "480p60": (3, 720, 480, 60),
    "576i50": (21, 720, 576, 50),
    "480i60": (6, 720, 480, 60),
}
# broadcast's rungs: the 50 Hz family and the interlaced modes, each offered one held, not only the
# largest and fastest
BROADCAST_LADDER = (
    "4K50",
    "1080p50",
    "1080i60",
    "1080i50",
    "720p50",
    "576p50",
    "480p60",
    "576i50",
    "480i60",
)
# Two verdicts from the same runs, each its rungs most demanding first: how large, and how fast.
RESOLUTION_LADDER = ("8K60", "8K30", "4K60", "4K30", "4K24", "1080p60", "1080p24", "720p60")
RATE_LADDER = ("4K120", "1080p120", "720p120", "4K60", "1080p60", "720p60")
# Detailed timings: pixel clock kHz, then active, blank, sync offset, sync width for H and for V.
DTD_4K60 = (594000, 3840, 560, 176, 88, 2160, 90, 8, 10)
DTD_1080P60 = (148500, 1920, 280, 88, 44, 1080, 45, 4, 5)


def dtd(clock, ha, hb, hso, hsw, va, vb, vso, vsw):
    """An EDID detailed timing, 592x301 mm, digital separate sync, +H +V."""
    return struct.pack("<H", clock // 10) + bytes(
        [
            ha & 255,
            hb & 255,
            ha >> 8 << 4 | hb >> 8,
            va & 255,
            vb & 255,
            va >> 8 << 4 | vb >> 8,
            hso & 255,
            hsw & 255,
            (vso & 15) << 4 | vsw & 15,
            hso >> 8 << 6 | hsw >> 8 << 4 | vso >> 4 << 2 | vsw >> 4,
            0x50,
            0x2D,
            0x21,
            0x00,
            0x00,
            0x1E,
        ]
    )


def hdr_edid(
    eotfs=SINKS["HDR10 and HLG"], ladder=False, y420=False, surround=False, ycc=False, stereo=False
):
    """1080p60, or with ladder 4K60 first and every LADDER mode, as an HDMI 2.0 screen; RGB only so a
    writeback can follow the output, BT.2020; HDR static metadata for the EOTF bits beyond SDR, none
    for an SDR screen. With y420 it also takes every mode as YCbCr 4:2:0, 10 bits deep; with ycc,
    YCbCr 4:4:4 and 4:2:2; with surround, 8-channel LPCM to 192 kHz on 7.1 speakers; with stereo,
    HDMI 1.4's 3D_present, its mandatory 3D formats of the modes it lists."""
    base = b"\x00\xff\xff\xff\xff\xff\xff\x00" + struct.pack(">H", 20 << 10 | 22 << 5 | 2)  # TVB
    base += struct.pack("<HIBB", 1, 1, 1, 34) + bytes([1, 3, 0x80, 0x50, 0x2D, 0x78, 0x0A])
    base += (
        bytes([0x0D, 0xC9, 0xA0, 0x57, 0x47, 0x98, 0x27, 0x12, 0x48, 0x4C, 0, 0, 0])
        + b"\x01\x01" * 8
    )
    base += dtd(*(DTD_4K60 if ladder else DTD_1080P60))
    base += b"\x00\x00\x00\xfc\x00" + b"TVB HDR test\n"
    base += (
        b"\x00\x00\x00\xfd\x00"
        + bytes([24, 75, 15, 140, 60 if ladder else 30, 0, 0x0A])
        + b"\x20" * 6
    )
    base += b"\x00\x00\x00\x10\x00" + b"\x00" * 13 + b"\x01"
    vics = [m[0] for m in LADDER.values()] if ladder else [16, 4]
    blocks = bytes([0x40 | len(vics)] + vics)
    vsdb = [0x03, 0x0C, 0x00, 0x10, 0x00, 0x30, 68 if ladder else 0x2D]  # HDMI, 10/12-bit
    vsdb += [0x20, 0x80, 0x00] if stereo else [0x00]  # HDMI_Video_present, 3D_present
    blocks += bytes([0x60 | len(vsdb)] + vsdb)
    if ladder:
        # HDMI 2.0: 600 MHz, SCDC, and 10-bit 4:2:0 where asked
        blocks += bytes([0x67, 0xD8, 0x5D, 0xC4, 0x01, 120, 0x80, 0x01 if y420 else 0x00])
    if surround:
        blocks += bytes([0x23, 0x0F, 0x7F, 0x07])  # LPCM, 8 channels, 32-192 kHz, 16/20/24-bit
        blocks += bytes([0x83, 0x4F, 0x00, 0x00])  # speakers: 7.1
    if y420:
        blocks += bytes([0xE1, 0x0F])  # YCbCr 4:2:0 capability map, no bitmap: every mode
    blocks += bytes([0xE3, 0x05, 0xC0, 0x00])  # BT.2020 RGB and YCC
    if eotfs & ~(1 << EOTF_SDR):
        blocks += bytes([0xE6, 0x06, eotfs, 0x01, 0x78, 0x50, 0x00])  # HDR static, type 1
    # basic audio, and YCbCr 4:4:4 and 4:2:2 where asked
    ext = bytes([0x02, 0x03, 4 + len(blocks), 0x70 if ycc else 0x40]) + blocks
    return edid_block(base) + edid_block(ext + bytes(127 - len(ext)))


def hdmi_sound_card():
    """The card whose own name says HDMI, or else the one card with a sink's ELD: an Amlogic box's
    single card carries HDMI among its links."""
    cards = sorted(glob.glob("/proc/asound/card[0-9]*"))
    named = [c for c in cards if "hdmi" in Path(f"{c}/id").read_text().lower()]
    with_eld = [c for c in cards if glob.glob(f"{c}/eld#*")]
    found = named or with_eld
    return found[0].removeprefix("/proc/asound/card") if found else None


def play_reading(card, channels, rate, read, timeout=5.0, sample="S32_LE"):
    """PLAY_SECONDS of silence, read() once the stream runs: (seconds, aplay's error or the rate
    the card opened at in place of rate, read())."""
    started = time.monotonic()
    play = subprocess.Popen(
        ["aplay", "-q", "-D", f"hw:{card},0", "-c", str(channels), "-r", str(rate)]
        + ["-f", sample, "-d", str(PLAY_SECONDS), "/dev/zero"],
        stderr=subprocess.PIPE,
        text=True,
    )
    status = Path(f"/proc/asound/card{card}/pcm0p/sub0/status")
    while play.poll() is None and time.monotonic() - started < timeout:
        if "RUNNING" in status.read_text():
            break
        time.sleep(0.05)
    opened = re.search(r"^rate: (\d+)", status.with_name("hw_params").read_text(), re.M)
    seen = read() or {}
    try:
        error = play.communicate(timeout=timeout + PLAY_SECONDS)[1].strip().split("\n")[0]
    except subprocess.TimeoutExpired:
        play.kill()
        play.wait()
        error = f"hung: aplay still running after {timeout + PLAY_SECONDS:.0f} s"
    if opened and int(opened[1]) != rate:
        error = f"the card opened at {opened[1]} Hz {error}".strip()
    return time.monotonic() - started, error, seen


@contextlib.contextmanager
def non_audio(card):
    """The card's IEC958 channel status marked non-audio, as a player passing a bitstream through
    sets it; audio again after."""
    subprocess.run(["iecset", "-c", str(card), "audio", "off"], capture_output=True, check=True)
    try:
        yield
    finally:
        subprocess.run(["iecset", "-c", str(card), "audio", "on"], capture_output=True)


def unit_state(unit):
    """systemctl's word for unit: active, activating, inactive, failed and the rest."""
    done = subprocess.run(["systemctl", "is-active", unit], capture_output=True, text=True)
    return done.stdout.strip()


@contextlib.contextmanager
def display_free():
    """The display to ourselves: a running session's compositor holds DRM master, which every
    modeset here needs; the session is back when the run ends."""
    states = {unit: unit_state(unit) for unit in SESSION_UNITS}
    # each stopped whatever it reads: a greeter between its restarts reads inactive with its restart
    # queued, then switches the console's VT mid-run, and the console's client turns every output off
    for unit in SESSION_UNITS:
        subprocess.run(["systemctl", "stop", unit], check=False)
    try:
        yield
    finally:
        # only what ran steadily comes back: a unit caught restarting would loop on through the next run
        for unit in reversed([u for u, s in states.items() if s == "active"]):
            subprocess.run(["systemctl", "start", unit], check=False)


@contextlib.contextmanager
def hdr_sink(edid=None):
    """Gives the HDMI connector a synthetic screen, edid or else the HDR10 and HLG one, over any
    screen attached: the checks then answer for the screen they expect, unattended. True while it
    stands in; the connector's own EDID and force state come back after."""
    found = [
        (d, c)
        for d in glob.glob("/sys/kernel/debug/dri/*/HDMI-A-1")
        for c in glob.glob("/sys/class/drm/card*-HDMI-A-1")
        if os.path.exists(f"{d}/edid_override")
    ]
    if not found:
        yield False
        return
    debugfs, sysfs = found[0]
    if edid is None:
        print("NOTE a synthetic HDR10/HLG EDID stands in for the HDMI screen")
        edid = hdr_edid()
    with open(f"{debugfs}/force") as f:
        force = f.read().strip()
    try:
        with open(f"{debugfs}/edid_override", "wb") as f:
            f.write(edid)
        # a status change, not a write, is what makes 6.12 re-read the EDID
        for state in ("off", "on"):
            with open(f"{sysfs}/status", "w") as f:
                f.write(state)
        settled_mode()
        yield True
    finally:
        with open(f"{debugfs}/edid_override", "w") as f:
            f.write("reset")
        for state in ("off", "on" if force == "on" else "detect"):
            with open(f"{sysfs}/status", "w") as f:
                f.write(state)


def settled_mode(timeout=10.0, steady=1.0):
    """Waits for the active CRTC's mode to hold still: a new EDID moves it after the probe."""
    drm = Drm(display_card())
    last, since, end = None, time.monotonic(), time.monotonic() + timeout
    while time.monotonic() < end:
        res = drm.call("res", CardRes())
        crtcs = drm.ids(res.count_crtcs)
        drm.call("res", CardRes(crtcs=ctypes.addressof(crtcs), count_crtcs=res.count_crtcs))
        modes = [
            (c.mode.hdisplay, c.mode.vdisplay)
            for c in (drm.call("crtc", Crtc(crtc_id=i)) for i in crtcs)
            if c.mode_valid
        ]
        if modes != last:
            last, since = modes, time.monotonic()
        elif modes and time.monotonic() - since >= steady:
            break
        time.sleep(0.1)
    os.close(drm.fd)


def kernel_log():
    """The kernel's warnings and worse, oldest first."""
    result = subprocess.run(
        ["dmesg", "--level=emerg,alert,crit,err,warn"], capture_output=True, text=True
    )
    return result.stdout.splitlines()


def plane_names():
    """Each plane's driver name, by id, from the DRM state in debugfs."""
    names = {}
    for path in glob.glob("/sys/kernel/debug/dri/*/state"):
        with open(path) as f:
            names.update({int(m[1]): m[2] for m in PLANE_STATE_LINE.finditer(f.read())})
    return names


def underrun_count():
    """Underruns so far: sun4i's debugfs counter, Rockchip's per-line POST_BUF_EMPTY in the log, or None
    where the driver reports none."""
    counters = glob.glob("/sys/kernel/debug/dri/*/crtc-*/underruns")
    if counters:
        with open(counters[0]) as f:
            return int(f.read())
    if glob.glob("/sys/bus/platform/drivers/rockchip-vop2"):
        return sum("POST_BUF_EMPTY" in line for line in kernel_log())
    return None


# ---- the box


class AfbcQuadrants(Buffer):
    """An AFBC XRGB8888 square, each quadrant one colour, written as uncompressed sub-blocks: what a
    plane shows of it needs no AFBC encoder to check."""

    def __init__(self, drm, rgbs, modifier=AFBC_16X16):
        self.drm, self.handle, self.fb = drm, 0, 0
        size, blocks = AFBC_SIDE, AFBC_SIDE // AFBC_BLOCK
        header = blocks * blocks * AFBC_HEADER_BYTES
        body = AFBC_BLOCK * AFBC_BLOCK * 4
        d = drm.call("dumb", CreateDumb(height=size * 2, width=size, bpp=32))
        self.handle = d.handle
        offset = drm.call("map", MapDumb(handle=d.handle)).offset
        self.map = mmap.mmap(
            drm.fd, d.size, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=offset
        )
        sizes = sum(AFBC_UNCOMPRESSED << (6 * i) for i in range(16)).to_bytes(12, "little")
        for n in range(blocks * blocks):
            bx, by = n % blocks, n // blocks
            rgb = rgbs[(2 * bx // blocks, 2 * by // blocks)]
            start = header + n * body
            self.map[n * AFBC_HEADER_BYTES : (n + 1) * AFBC_HEADER_BYTES] = (
                struct.pack("<I", start) + sizes
            )
            self.map[start : start + body] = struct.pack("<4B", rgb[2], rgb[1], rgb[0], 255) * (
                body // 4
            )
        self.width = self.height = size
        self.pitch, self.format = size * 4, XRGB8888
        cmd = FbCmd2(width=size, height=size, pixel_format=XRGB8888, flags=FB_MODIFIERS)
        cmd.handles[0], cmd.pitches[0], cmd.modifier[0] = d.handle, self.pitch, modifier
        self.fb = drm.call("addfb2", cmd).fb_id


class AfbcPicture:
    """A 4K AFBC YUV420_8BIT picture of uncompressed superblocks, laid out as the kernel sizes one:
    what it shows does not matter, only what the plane fetches."""

    def __init__(self, drm, modifier):
        self.drm, self.handle, self.fb = drm, 0, 0
        self.width, self.height = AFBC_VIDEO_SIZE
        self.format, self.pitch = YUV420_8BIT, self.width * AFBC_YUV420_BPP // 8
        superblocks = self.width * self.height // (AFBC_BLOCK * AFBC_BLOCK)
        header = superblocks * AFBC_HEADER_BYTES
        body = AFBC_BLOCK * AFBC_BLOCK * AFBC_YUV420_BPP // 8
        size = header + superblocks * body
        d = drm.call("dumb", CreateDumb(height=-(-size // self.width), width=self.width, bpp=8))
        self.handle = d.handle
        offset = drm.call("map", MapDumb(handle=d.handle)).offset
        self.map = mmap.mmap(
            drm.fd, d.size, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=offset
        )
        sizes = sum(AFBC_UNCOMPRESSED << (6 * i) for i in range(16)).to_bytes(12, "little")
        self.map[:header] = b"".join(
            struct.pack("<I", header + n * body) + sizes for n in range(superblocks)
        )
        cmd = FbCmd2(
            width=self.width, height=self.height, pixel_format=YUV420_8BIT, flags=FB_MODIFIERS
        )
        cmd.handles[0], cmd.pitches[0], cmd.modifier[0] = d.handle, self.pitch, modifier
        self.fb = drm.call("addfb2", cmd).fb_id


def stream_luma(across, down):
    """writeback-stream's video: luma rising STREAM_RAMP_SPAN codes left to right and as much top to
    bottom from STREAM_RAMP_LOW, across and down each 0 to 1."""
    return STREAM_RAMP_LOW + round(STREAM_RAMP_SPAN * (across + down) / 2)


# struct sync_file_info: name[32], status, flags, num_fences, pad, sync_fence_info
SYNC_FILE_INFO = struct.Struct("<32siIIIQ")
SYNC_IOC_FILE_INFO = 0xC0000000 | SYNC_FILE_INFO.size << 16 | ord(">") << 8 | 4


def fence_error(fence, timeout):
    """The sync file fence's outcome within timeout, as an errno: ETIMEDOUT where it never
    signalled, its error where it signalled one, 0 else; the fence is closed either way."""
    ready, _, _ = select.select([fence], [], [], timeout)
    info = bytearray(SYNC_FILE_INFO.size)
    if ready:
        fcntl.ioctl(fence, SYNC_IOC_FILE_INFO, info)
    os.close(fence)
    if not ready:
        return errno.ETIMEDOUT
    status = SYNC_FILE_INFO.unpack(info)[1]
    return -status if status < 0 else 0


def fence_signalled(fence, timeout=0.0):
    """True once the sync file fence signals within timeout; the fence is closed either way."""
    ready, _, _ = select.select([fence], [], [], timeout)
    os.close(fence)
    return bool(ready)


def busiest_irq_lines():
    """Each interrupt line's count over every CPU, by its name."""
    counts = {}
    with open("/proc/interrupts") as f:
        for line in f.readlines()[1:]:
            fields = line.split()
            numbers = list(itertools.takewhile(str.isdigit, fields[1:]))
            counts[" ".join(fields[len(numbers) + 1 :])] = sum(map(int, numbers))
    return counts


class Box:
    def __init__(self):
        self.drm = Drm(display_card())
        for cap in (CAP_ATOMIC, CAP_WRITEBACK):
            self.drm.call("cap", ClientCap(capability=cap, value=1))
        res = self.drm.call("res", CardRes())
        crtcs, connectors = self.drm.ids(res.count_crtcs), self.drm.ids(res.count_connectors)
        self.drm.call(
            "res",
            CardRes(
                crtcs=ctypes.addressof(crtcs),
                connectors=ctypes.addressof(connectors),
                count_crtcs=res.count_crtcs,
                count_connectors=res.count_connectors,
            ),
        )
        self.crtc = self.index = None
        for i in range(res.count_crtcs):
            c = self.drm.call("crtc", Crtc(crtc_id=crtcs[i]))
            if c.mode_valid and self.crtc is None:
                self.crtc, self.index, self.mode = c.crtc_id, i, c.mode
        self.writeback = self.hdmi_connector = None
        for i in range(res.count_connectors):
            c = self.drm.call("connector", Connector(connector_id=connectors[i]))
            if c.connector_type == CONNECTOR_WRITEBACK:
                self.writeback = c.connector_id
            if c.connector_type == CONNECTOR_HDMIA and c.connection == 1:
                self.hdmi_connector = c.connector_id
        pr = self.drm.call("planes", PlaneRes())
        self.plane_ids = self.drm.ids(pr.count_planes)
        self.drm.call(
            "planes",
            PlaneRes(planes=ctypes.addressof(self.plane_ids), count_planes=pr.count_planes),
        )
        if self.hdmi_connector and res.count_crtcs:
            modes = self.connector_modes()
            shown = self.crtc is not None and any(bytes(m) == bytes(self.mode) for m in modes)
            if not shown:
                # nothing set a mode, or the screen changed under it (fbcon follows a hotplug on 6.1, not 6.12):
                # the preferred one, on the active CRTC, else the first the HDMI encoder takes; the
                # active one may be another output's, composite's on the RK3528
                active = [] if self.index is None else [self.index]
                error = None
                for i in active + [i for i in range(res.count_crtcs) if i not in active]:
                    self.crtc, self.index = crtcs[i], i
                    error = (self.detach_planes() or self.set_mode(modes[0])) if modes else None
                    if not error:
                        break
                if not modes or error:
                    print(f"RECORD hdmi: no mode set ({len(modes)} modes, errno {error})")
                    self.crtc = self.index = None
        names = plane_names()
        self.planes, self.region_planes = [], []
        for plane_id in self.plane_ids:
            p = self.drm.call("plane", Plane(plane_id=plane_id))
            if self.crtc is not None and p.possible_crtcs & 1 << self.index:
                # a region shows only with its window: the regions check alone composes it
                region = REGION_NAME.match(names.get(p.plane_id, ""))
                (self.region_planes if region else self.planes).append(p.plane_id)
        self.lut_planes = [
            p for p in self.planes if "SUNXI_CDC_LUT3D" in self.drm.props(p, OBJ_PLANE)
        ]
        self.bypass_color_pipelines()
        self.failures = self.passes = 0
        self.maps = set()
        self.synthetic_sink = False
        self.video_plane = self.ui_plane = None
        self.ui_planes: list[int] = []

    def prop(self, obj, kind, name):
        return self.drm.props(obj, kind)[name][0]

    def bypass_color_pipelines(self):
        """Every plane's color pipeline to bypass, as a program before may have left one set: a
        commit from a client that cannot see it is refused. The capability goes again after, as
        it hides the planes' legacy color properties."""
        try:
            self.drm.call("cap", ClientCap(capability=CAP_COLOR_PIPELINE, value=1))
        except OSError:
            return
        changes = {}
        for plane in self.planes + self.region_planes:
            prop = self.drm.props(plane, OBJ_PLANE).get("COLOR_PIPELINE")
            if prop and prop[1]:
                changes[plane] = {prop[0]: 0}
        if changes:
            self.drm.commit(changes, ALLOW_MODESET)
        self.drm.call("cap", ClientCap(capability=CAP_COLOR_PIPELINE, value=0))

    def check(self, name, ok, detail=""):
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())
        self.passes += ok
        self.failures += not ok
        return ok

    def show(self, plane, buffer, lut, encoding=None, capture=None, crtc=None):
        """Only this plane on the CRTC, full screen; with a capture buffer, waits for its writeback."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        extra = {} if lut is None else {"SUNXI_CDC_LUT3D": lut}
        if encoding is not None:
            extra.update(COLOR_ENCODING=encoding, COLOR_RANGE="YCbCr limited range")
        rect = (0, 0, width if buffer.format == XRGB8888 else height, height)
        return self.compose([(plane, buffer, rect, extra)], capture, crtc)

    def compose(
        self, layers, capture=None, crtc=None, flags=ALLOW_MODESET, objects=None, fences=None
    ):
        """layers: (plane, buffer, (x, y, w, h), {property: value or enum name}); every other plane off.
        A plane's EOTF goes back to SDR, its rotation to none, its color pipeline to bypass, its
        pixel blend mode to KMS's default where offered, unless a layer sets it; objects: other objects'
        {property id: value}, as colorops'. A capture is waited for, unless fences takes its
        writeback's fence, to wait on and close."""
        changes = {
            p: {self.prop(p, OBJ_PLANE, "FB_ID"): 0, self.prop(p, OBJ_PLANE, "CRTC_ID"): 0}
            for p in self.planes + self.region_planes
            if p not in [layer[0] for layer in layers]
        }
        for plane, buffer, (x, y, w, h), extra in layers:
            props = self.drm.props(plane, OBJ_PLANE)
            values = {
                "FB_ID": buffer.fb,
                "CRTC_ID": self.crtc,
                "SRC_X": 0,
                "SRC_Y": 0,
                "SRC_W": buffer.width << 16,
                "SRC_H": buffer.height << 16,
                "CRTC_X": x,
                "CRTC_Y": y,
                "CRTC_W": w,
                "CRTC_H": h,
            }
            if "EOTF" in props:
                values["EOTF"] = 0
            if "rotation" in props:
                values["rotation"] = rotation_value(
                    self.drm.enums(props["rotation"][2]), "rotate-0"
                )
            if "COLOR_PIPELINE" in props:
                values["COLOR_PIPELINE"] = 0
            blend = props.get("pixel blend mode")
            if blend and "Pre-multiplied" in self.drm.enums(blend[2]):
                values["pixel blend mode"] = "Pre-multiplied"
            values.update(extra)
            for name in OPTIONAL_PLANE_PROPS - set(props):
                values.pop(name, None)
            changes[plane] = {
                props[k][0]: self.drm.enum_value(props[k][2], v) if isinstance(v, str) else v
                for k, v in values.items()
            }
        mode_blob = self.crtc_back_on(changes)
        if crtc:
            changes.setdefault(self.crtc, {}).update(
                {self.prop(self.crtc, OBJ_CRTC, k): v for k, v in crtc.items()}
            )
        changes.update(objects or {})
        fence = ctypes.c_int32(-1)
        if capture:
            changes[self.writeback] = self.writeback_range_default() | changes.get(
                self.writeback, {}
            )
            changes[self.writeback].update(
                {
                    self.prop(self.writeback, OBJ_CONNECTOR, "CRTC_ID"): self.crtc,
                    self.prop(self.writeback, OBJ_CONNECTOR, "WRITEBACK_FB_ID"): capture.fb,
                    self.prop(
                        self.writeback, OBJ_CONNECTOR, "WRITEBACK_OUT_FENCE_PTR"
                    ): ctypes.addressof(fence),
                }
            )
        error = self.drm.commit(changes, flags)
        if mode_blob:
            self.drm.unblob(mode_blob)
        if not error and capture:
            if fences is not None:
                fences.append(fence.value)
            else:
                error = fence_error(fence.value, WRITEBACK_WAIT_SECONDS)
        return error

    def output_state(self):
        """The CRTC and HDMI as the kernel holds them, for a failure to say what it met."""
        active = self.drm.props(self.crtc, OBJ_CRTC)["ACTIVE"][1]
        bound = self.drm.props(self.hdmi_connector, OBJ_CONNECTOR)["CRTC_ID"][1]
        status = next(iter(glob.glob("/sys/class/drm/card*-HDMI-A-1/status")), None)
        seen = Path(status).read_text().strip() if status else "?"
        return f"CRTC {self.crtc} active {active}, HDMI on CRTC {bound}, HDMI {seen}"

    def crtc_back_on(self, changes):
        """The CRTC on again in changes, with the run's mode, where DRM turned it off: freeing the
        framebuffer its primary plane shows does. The mode's blob, to free after the commit; None
        where the CRTC is on."""
        if self.drm.props(self.crtc, OBJ_CRTC)["ACTIVE"][1]:
            return None
        blob = self.drm.blob(bytes(self.mode))
        changes[self.crtc] = {
            self.prop(self.crtc, OBJ_CRTC, "MODE_ID"): blob,
            self.prop(self.crtc, OBJ_CRTC, "ACTIVE"): 1,
        }
        connector = self.prop(self.hdmi_connector, OBJ_CONNECTOR, "CRTC_ID")
        changes[self.hdmi_connector] = {connector: self.crtc}
        return blob

    def plane_info(self, plane):
        p = self.drm.call("plane", Plane(plane_id=plane))
        fourccs = self.drm.ids(p.count_format_types)
        self.drm.call(
            "plane",
            Plane(
                plane_id=plane,
                count_format_types=p.count_format_types,
                format_types=ctypes.addressof(fourccs),
            ),
        )
        props = self.drm.props(plane, OBJ_PLANE)
        modifiers = 0
        if "IN_FORMATS" in props and props["IN_FORMATS"][1]:
            blob = self.drm.getblob(props["IN_FORMATS"][1])
            modifiers = struct.unpack_from("<5I", blob)[4]
        zpos = self.drm.prop_range(props["zpos"][2]) if "zpos" in props else (0, 0)
        return {
            "type": PLANE_TYPES.get(props["type"][1], "?"),
            "formats": list(fourccs[: p.count_format_types]),
            "modifiers": modifiers,
            "zpos": zpos,
            "zpos_fixed": "zpos" in props and bool(props["zpos"][2].flags & PROP_IMMUTABLE),
            "alpha": "alpha" in props,
            "props": props,
        }

    def planes_record(self):
        """H20: every plane the CRTC offers, and the video plane and interface plane the checks compose."""
        name = lambda f: struct.pack("<I", f).decode(errors="replace")
        info = {p: self.plane_info(p) for p in self.planes}
        for p, i in info.items():
            print(
                f"PLANE {p} {i['type']} zpos {i['zpos'][0]}..{i['zpos'][1]}{' fixed' if i['zpos_fixed'] else ''} "
                f"alpha {'yes' if i['alpha'] else 'no'} modifiers {i['modifiers']} "
                f"formats {' '.join(name(f) for f in i['formats'])}"
            )
        video = [p for p, i in info.items() if NV12 in i["formats"]]
        if video:
            self.video_plane = video[0]
            self.ui_planes = [
                p
                for p, i in info.items()
                if p != self.video_plane
                and ARGB8888 in i["formats"]
                and i["zpos"][1] > info[self.video_plane]["zpos"][0]
            ]
            self.ui_plane = next(iter(self.ui_planes), None)
        self.check(
            "planes: a YUV video plane and an interface plane above it",
            bool(self.video_plane and self.ui_plane),
            f"(video {self.video_plane}, interface {self.ui_plane})",
        )

    def layer_zpos(self, plane, level):
        """A zpos that puts the plane at level (0 below, 1 above) where it can be set."""
        info = self.plane_info(plane)
        return (
            {}
            if info["zpos_fixed"] or "zpos" not in info["props"]
            else {"zpos": info["zpos"][0] + level}
        )

    def capture_buffer(self):
        """A writeback target the engine takes: full size, or half where it scales its writeback; NV12
        where the output is YCbCr and the engine converts no YCbCr back to RGB."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        for scale in (1, 2):
            for fourcc in (XRGB8888, ARGB8888, NV12):
                capture = Buffer(self.drm, width // scale, height // scale, fourcc, unpadded=True)
                if not self.show(
                    self.planes[0], Buffer(self.drm, width, height, XRGB8888), None, capture=capture
                ):
                    return capture
        return None

    def video_and_interface(
        self,
        video_extra=None,
        crtc=None,
        capture=None,
        ui_rgb=(40, 200, 40),
        ui_alpha=255,
        ui_extra=None,
    ):
        """The video plane scaled to the screen, NV12 BT.709 limited; the interface over its top half,
        transparent below. Returns (error, interface pixel, video pixel, expected video colour)."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        code = (81, 90, 240)
        video = Buffer(self.drm, 640, 360, NV12)
        video.fill_yuv(code)
        ui = Buffer(self.drm, width, height, ARGB8888)
        ui.fill_rgb(ui_rgb, ui_alpha, range(height // 2))
        ui.fill_rgb((0, 0, 0), 0, range(height // 2, height))
        layers = [
            (
                self.video_plane,
                video,
                (0, 0, width, height),
                dict(
                    COLOR_ENCODING="ITU-R BT.709 YCbCr",
                    COLOR_RANGE="YCbCr limited range",
                    **self.layer_zpos(self.video_plane, 0),
                    **(video_extra or {}),
                ),
            ),
            (
                self.ui_plane,
                ui,
                (0, 0, width, height),
                {**self.layer_zpos(self.ui_plane, 1), **(ui_extra or {})},
            ),
        ]
        error = self.compose(layers, capture, crtc)
        want = to8(
            yuv_to_rgb([(code[0] * 4) / 1023, (code[1] * 4) / 1023, (code[2] * 4) / 1023], 709)
        )
        if error or not capture:
            return error, None, None, want
        return (
            0,
            capture.pixel(capture.width // 2, capture.height // 4),
            capture.pixel(capture.width // 2, capture.height * 3 // 4),
            want,
        )

    def compose_check(self):
        """H21: the engine composes the interface over the scaled video plane, alpha and all."""
        if not (self.video_plane and self.ui_plane) or not self.writeback:
            print(
                f"SKIP compose: {'no writeback connector' if self.video_plane and self.ui_plane else 'no video and interface planes'}"
            )
            return
        capture = self.capture_buffer()
        if not capture:
            print("SKIP compose: the writeback takes no capture at this mode")
            return
        error, ui, video, want = self.video_and_interface(capture=capture)
        diff = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
        self.check(
            "compose: interface over the scaled video plane",
            not error and diff(ui, (40, 200, 40)) <= TOLERANCE and diff(video, want) <= TOLERANCE,
            f"(errno {error}, interface {ui}, video {video} want {want})",
        )

    def blend_check(self):
        """The interface at half alpha over the video plane, in each pixel blend mode it offers."""
        if not (self.video_plane and self.ui_plane) or not self.writeback:
            print("SKIP blend: no video and interface planes, or no writeback connector")
            return
        capture = self.capture_buffer()
        if not capture:
            print("SKIP blend: the writeback takes no capture at this mode")
            return
        a = BLEND_ALPHA / 255
        premultiplied = tuple(round(c * a) for c in BLEND_RGB)
        cases = [("Pre-multiplied", premultiplied), ("Coverage", BLEND_RGB), ("None", BLEND_RGB)]
        if "pixel blend mode" not in self.drm.props(self.ui_plane, OBJ_PLANE):
            cases = [(None, premultiplied)]
        diff = lambda p, q: max(abs(x - y) for x, y in zip(p, q))
        for mode, rgb in cases:
            extra = {"pixel blend mode": mode} if mode else {}
            error, ui, _, want = self.video_and_interface(
                capture=capture, ui_rgb=rgb, ui_alpha=BLEND_ALPHA, ui_extra=extra
            )
            if mode == "None":
                expect = BLEND_RGB
            else:
                expect = tuple(round(c * a + w * (1 - a)) for c, w in zip(BLEND_RGB, want))
            self.check(
                f"blend: {mode or 'no property, KMS default'}",
                not error and diff(ui, expect) <= TOLERANCE,
                f"(errno {error}, interface {ui} want {expect})",
            )

    def modifiers(self, props):
        """The format modifiers a plane's IN_FORMATS lists."""
        if "IN_FORMATS" not in props or not props["IN_FORMATS"][1]:
            return []
        blob = self.drm.getblob(props["IN_FORMATS"][1])
        count, offset = struct.unpack_from("<2I", blob, 16)
        return [struct.unpack_from("<Q", blob, offset + 16 + 24 * i)[0] for i in range(count)]

    def plane_layouts(self):
        """The layouts libdrm says a plane takes each of its formats in, as a compositor reads them,
        against the kernel's list: a mask of 64 formats a modifier."""
        libdrm = ctypes.CDLL("libdrm.so.2")
        for plane in self.planes:
            props = self.plane_info(plane)["props"]
            if "IN_FORMATS" not in props or not props["IN_FORMATS"][1]:
                continue
            blob = self.drm.getblob(props["IN_FORMATS"][1])
            _, _, formats, formats_at, modifiers, modifiers_at = struct.unpack_from("<6I", blob)
            fourccs = struct.unpack_from(f"<{formats}I", blob, formats_at)
            listed = set()
            for i in range(modifiers):
                at = modifiers_at + 24 * i
                mask, first, _, modifier = struct.unpack_from("<QIIQ", blob, at)
                listed |= {(fourccs[first + n], modifier) for n in range(64) if mask >> n & 1}
            read, data = FormatModifier(), ctypes.create_string_buffer(blob, len(blob))
            whole = PropertyBlob(length=len(blob), data=ctypes.addressof(data))
            told = set()
            while libdrm.drmModeFormatModifierBlobIterNext(ctypes.byref(whole), ctypes.byref(read)):
                told.add((read.fmt, read.mod))
            self.check(
                f"libdrm reads plane {plane}'s {formats} formats in {modifiers} layouts",
                told == listed,
                f"{len(listed)} pairs, {len(told ^ listed)} read wrong",
            )

    def afbc_video(self):
        """A decoder's 4K AFBC picture on each plane taking it, full screen and in each window a
        player asks, alone and under a transparent primary plane as a compositor's underlay:
        refused, or held with no underrun and no interrupt storm."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        primary = next(
            (
                p
                for p in self.planes
                if self.plane_info(p)["type"] == "primary"
                and ARGB8888 in self.plane_info(p)["formats"]
            ),
            None,
        )
        for plane in self.planes:
            modifiers = self.modifiers(self.drm.props(plane, OBJ_PLANE))
            if YUV420_8BIT not in self.plane_info(plane)["formats"] or AFBC_16X16 not in modifiers:
                continue
            sparse = AFBC_16X16 | AFBC_SPARSE
            picture = AfbcPicture(self.drm, sparse if sparse in modifiers else AFBC_16X16)
            interface = Buffer(self.drm, width, height, ARGB8888)
            interface.fill_rgb((0, 0, 0), alpha=0)
            for share in VIDEO_SHARES:
                w = round(width * share) & ~1
                h = min(height, w * picture.height // picture.width) & ~1
                rect = ((width - w) // 2, (height - h) // 2, w, h)
                label = f"afbc-video: plane {plane} {picture.width}x{picture.height} at {w}x{h}"
                self.held(label, [(plane, picture, rect, {})])
                if primary is not None and primary != plane:
                    under = [
                        (plane, picture, rect, {"zpos": 0}),
                        (primary, interface, (0, 0, width, height), {"zpos": 1}),
                    ]
                    self.held(f"{label} under plane {primary}", under)

    def writeback_stream(self):
        """A stream's capture: the video plane full screen, written back each frame for
        STREAM_FRAMES to the largest NV12 the writeback takes at the screen's shape, each frame
        committed at the last flip while the one before it is written back: at the refresh rate,
        every writeback done a frame later, the video's luma ramp read back where it belongs."""
        if not self.writeback or not self.video_plane:
            print("SKIP writeback-stream: no writeback connector, or no video plane")
            return
        video = Buffer(self.drm, *STREAM_VIDEO_SIZE, NV12)
        video.fill_yuv((STREAM_GREY,) * 3)
        for y in range(video.height):
            row = bytes(stream_luma(x / video.width, y / video.height) for x in range(video.width))
            video.map[y * video.pitch : y * video.pitch + video.width] = row
        layers = [(self.video_plane, video, (0, 0, self.mode.hdisplay, self.mode.vdisplay), {})]
        captures = self.stream_captures(layers)
        if not captures:
            self.check("writeback-stream: an NV12 capture at the screen's shape", False)
            return
        failed = late = unwritten = 0
        pending = None
        start = time.monotonic()
        for n in range(STREAM_FRAMES):
            fences = []
            capture = captures[n % len(captures)]
            flags = NONBLOCK | PAGE_FLIP_EVENT
            failed += bool(self.compose(layers, capture, flags=flags, fences=fences))
            late += not self.drm.wait_flip()
            if pending is not None:
                unwritten += not fence_signalled(pending, self.written_wait())
            pending = fences[0] if fences else None
        if pending is not None:
            unwritten += not fence_signalled(pending, STREAM_LAST_WAIT_SECONDS)
        rate = STREAM_FRAMES / (time.monotonic() - start)
        points = [
            (
                (2 * i + 1) * capture.width // (2 * STREAM_GRID),
                (2 * j + 1) * capture.height // (2 * STREAM_GRID),
            )
            for i in range(STREAM_GRID)
            for j in range(STREAM_GRID)
        ]
        want = lambda x, y: (stream_luma(x / capture.width, y / capture.height), 128, 128)
        off = [
            (x, y, capture.codes(x, y), want(x, y))
            for x, y in points
            if any(abs(c - w) > STREAM_TOLERANCE for c, w in zip(capture.codes(x, y), want(x, y)))
        ]
        self.check(
            f"writeback-stream: {capture.width}x{capture.height} NV12 each frame",
            not (failed or late or unwritten)
            and not off
            and rate >= STREAM_RATE_SHARE * self.mode.vrefresh,
            f"({failed} failed, {late} without a flip, {unwritten} not written a frame later,"
            f" {rate:.1f}/s at {self.mode.vrefresh} Hz, {len(off)} of {len(points)} points off the"
            f" ramp{", " + str(off) if off else ""})",
        )

    def writeback_order(self, flipped=False):
        """A stream's capture of a changing video: two flat pictures shown in turn, a frame each,
        each written back for STREAM_FRAMES; every capture read once its fence signals is whole,
        one picture top to bottom, and the one its commit showed. Flipped, the video plane takes the
        other picture while the capture is written, as a player's own commit does under a
        compositor's capture."""
        name = "writeback-order-flipped" if flipped else "writeback-order"
        if not self.writeback or not self.video_plane:
            print(f"SKIP {name}: no writeback connector, or no video plane")
            return
        videos = []
        for luma in ORDER_LUMAS:
            video = Buffer(self.drm, *STREAM_VIDEO_SIZE, NV12)
            video.fill_yuv((luma, STREAM_GREY, STREAM_GREY))
            videos.append(video)
        screen = (0, 0, self.mode.hdisplay, self.mode.vdisplay)
        shown = lambda n: [(self.video_plane, videos[n % len(videos)], screen, {})]
        captures = self.stream_captures(shown(0))
        if not captures:
            self.check(f"{name}: an NV12 capture at the screen's shape", False)
            return
        column = [
            (captures[0].width // 2, (2 * j + 1) * captures[0].height // (2 * ORDER_ROWS))
            for j in range(ORDER_ROWS)
        ]
        whole = torn = other = unwritten = 0
        pending = None
        for n in range(STREAM_FRAMES):
            fences = []
            capture = captures[n % len(captures)]
            self.compose(shown(n), capture, flags=NONBLOCK | PAGE_FLIP_EVENT, fences=fences)
            self.drm.wait_flip()
            if flipped:
                self.compose(shown(n + 1), flags=NONBLOCK | PAGE_FLIP_EVENT)
                self.drm.wait_flip()
            if pending is not None:
                whole, torn, other, unwritten = self.judge_capture(
                    pending, column, (whole, torn, other, unwritten), self.written_wait()
                )
            pending = (fences[0], captures[n % len(captures)], n % len(videos)) if fences else None
        if pending is not None:
            whole, torn, other, unwritten = self.judge_capture(
                pending, column, (whole, torn, other, unwritten), STREAM_LAST_WAIT_SECONDS
            )
        self.check(
            f"{name}: {captures[0].width}x{captures[0].height} NV12 each frame whole",
            whole and not (torn or other or unwritten),
            f"({whole} whole as shown, {torn} torn, {other} the other picture,"
            f" {unwritten} not written a frame later)",
        )

    def written_wait(self):
        """How long past a flip a capture its frame ended may still be signalling."""
        return STREAM_WRITTEN_FRAMES / self.mode.vrefresh

    def writeback_order_flipped(self):
        self.writeback_order(flipped=True)

    @staticmethod
    def judge_capture(pending, column, counts, timeout=0.0):
        """A capture's column of points read once its fence signals: whole and the picture its
        commit showed, torn between the two, or whole but the other one."""
        fence, capture, shown = pending
        whole, torn, other, unwritten = counts
        if not fence_signalled(fence, timeout):
            return whole, torn, other, unwritten + 1
        halves = {capture.codes(x, y)[0] >= ORDER_SPLIT for x, y in column}
        if len(halves) > 1:
            return whole, torn + 1, other, unwritten
        if halves == {bool(shown)}:
            return whole + 1, torn, other, unwritten
        return whole, torn, other + 1, unwritten

    def stream_captures(self, layers):
        """STREAM_CAPTURES NV12 buffers of the largest size the writeback takes at the screen's
        shape, full or half, its width a multiple of 16; none where it takes neither."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        for scale in (1, 2):
            size = (width // scale & ~15, height // scale)
            capture = Buffer(self.drm, *size, NV12, unpadded=True)
            if not self.compose(layers, capture):
                spares = [
                    Buffer(self.drm, *size, NV12, unpadded=True) for _ in range(STREAM_CAPTURES - 1)
                ]
                return [capture, *spares]
        return []

    def held(self, label, layers):
        """The layers shown for a while: refused, or held with no underrun and no storm."""
        underruns, irqs, start = underrun_count(), busiest_irq_lines(), time.monotonic()
        error = self.compose(layers)
        if error in REFUSED:
            print(f"{label} refused")
            return
        time.sleep(VIDEO_HOLD_SECONDS)
        seconds = time.monotonic() - start
        line, rate = max(
            ((n, (c - irqs.get(n, 0)) / seconds) for n, c in busiest_irq_lines().items()),
            key=lambda item: item[1],
        )
        now = underrun_count()
        missed = None if underruns is None or now is None else now - underruns
        self.check(
            label,
            not error and not missed and rate < IRQ_STORM_PER_SECOND,
            f"(errno {error}, {missed} underruns, busiest interrupt {line} {rate:.0f}/s)",
        )

    def regions(self):
        """Each window with region planes by writeback: the window and its regions in turn, each a
        strip below the one before; refused alone, after a gap, beside or above the one before, or
        at another zpos."""
        names = plane_names()
        by_name = {n: p for p, n in names.items() if p in self.planes + self.region_planes}
        windows = {}
        for name, plane in by_name.items():
            m = REGION_NAME.match(name)
            if m and m.group(1) + "0" in by_name:
                windows.setdefault(m.group(1) + "0", {})[int(m.group(2))] = plane
        capture = self.capture_buffer() if self.writeback else None
        if not windows or not capture:
            print("SKIP regions: no region plane, or no writeback capture")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        for window_name, regions in windows.items():
            chain = [by_name[window_name]] + [regions[n] for n in sorted(regions)]
            zpos = self.drm.props(chain[0], OBJ_PLANE)["zpos"][1]
            strip = height // len(chain)
            buffers = []
            for colour in REGION_RGBS[: len(chain)]:
                buffers.append(Buffer(self.drm, width, strip, XRGB8888))
                buffers[-1].fill_rgb(colour)
            layer = lambda n, row, z=zpos, x=0, w=width: (
                chain[n],
                buffers[n],
                (x, row * strip, w, strip),
                {"zpos": z},
            )
            error = self.compose([layer(n, n) for n in range(len(chain))], capture)
            got = [
                capture.pixel(capture.width // 2, (2 * n + 1) * capture.height // (2 * len(chain)))
                for n in range(len(chain))
            ]
            self.check(
                f"regions: {window_name} and its {len(chain) - 1} regions in turn",
                not error and got == REGION_RGBS[: len(chain)],
                f"(errno {error}, strips {got})",
            )
            refusals = {
                "a region alone": [layer(1, 1)],
                "a region after a gap": [layer(0, 0), layer(2, 2)],
                "a region beside its window": [
                    layer(0, 0, w=width // 2),
                    layer(1, 0, x=width // 2, w=width // 2),
                ],
                "a region above its window": [layer(0, 1), layer(1, 0)],
                "a region at another zpos": [layer(0, 0), layer(1, 1, z=zpos + 1)],
            }
            for case, layers in refusals.items():
                error = self.compose(layers, flags=TEST_ONLY | ALLOW_MODESET)
                self.check(
                    f"regions: {window_name} {case} refused", error in REFUSED, f"(errno {error})"
                )

    def writeback_listed(self):
        """The formats the writeback connector lists."""
        blob = self.drm.props(self.writeback, OBJ_CONNECTOR)["WRITEBACK_PIXEL_FORMATS"][1]
        return [f for (f,) in struct.iter_unpack("<I", self.drm.getblob(blob))]

    def capture_wrong(self, capture, quadrants=QUADRANT_RGB):
        """The quadrant pattern's points a capture has wrong, each quadrant's centre and outer corner:
        R'G'B', or a Y'CbCr capture's codes by the matrix that fits best. Returns (wrong, matrix).
        """
        w, h = capture.width, capture.height
        inset = CAPTURE_CORNER_INSET
        points = {
            q: [
                ((2 * q[0] + 1) * w // 4, (2 * q[1] + 1) * h // 4),
                (w - 1 - inset if q[0] else inset, h - 1 - inset if q[1] else inset),
            ]
            for q in quadrants
        }
        ycbcr = capture.format in YCBCR_CAPTURES
        tolerance = (
            YCBCR_TOLERANCE
            if ycbcr
            else RGB565_TOLERANCE if capture.format == RGB565 else TOLERANCE
        )
        diff = lambda a, b: max(abs(x - y) for x, y in zip(a, b))

        def wrong_by(matrix):
            found = []
            for q, rgb in quadrants.items():
                want = (
                    [c * 1023 / 4 for c in rgb_to_yuv([v / 255 for v in rgb], matrix)]
                    if ycbcr
                    else rgb
                )
                for x, y in points[q]:
                    seen = capture.codes(x, y) if ycbcr else capture.pixel(x, y)
                    if diff(seen, want) > tolerance:
                        found.append(((x, y), tuple(seen)))
            return found

        matrices = WRITEBACK_MATRICES if ycbcr else WRITEBACK_MATRICES[:1]
        return min(((wrong_by(m), m) for m in matrices), key=lambda found: len(found[0]))

    def capture_pattern(self, fourcc, scale=1, size=None, objects=None, quadrants=QUADRANT_RGB):
        """The quadrant pattern full screen, captured in fourcc at size, or 1/scale of the mode;
        objects: other objects' changes, to compose. Returns (capture, errno): ETIMEDOUT where the
        capture was taken and never written."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        pattern = Buffer(self.drm, width, height, XRGB8888)
        pattern.fill_quadrants(quadrants)
        out_w, out_h = size or (width // scale, height // scale)
        try:
            capture = Buffer(self.drm, out_w, out_h, fourcc, unpadded=True)
        except OSError as refused:
            return None, refused.errno
        return capture, self.compose(
            [(self.planes[0], pattern, (0, 0, width, height), {})], capture, objects=objects
        )

    def writeback_unpacked(self):
        """An NV12 capture whose rows are not packed, a width no multiple of 16 in a pitch padded
        past it: refused, or the quadrant pattern right."""
        if not self.writeback:
            print("SKIP writeback-unpacked: no writeback connector")
            return
        size = (UNPACKED_CAPTURE_WIDTH, self.mode.vdisplay)
        capture, error = self.capture_pattern(NV12, size=size)
        if capture is None or error not in (0, errno.ETIMEDOUT):
            self.check("writeback-unpacked: refused or right", True, f"(refused, errno {error})")
            return
        wrong = self.capture_wrong(capture)[0] if not error else ["never written"]
        self.check(
            "writeback-unpacked: refused or right",
            not wrong,
            f"({capture.width}x{capture.height} pitch {capture.pitch}, wrong {wrong[:2]})",
        )

    def writeback_range_default(self):
        """The writeback's Broadcast RGB at Automatic, where it has one."""
        props = self.drm.props(self.writeback, OBJ_CONNECTOR)
        if "Broadcast RGB" not in props:
            return {}
        prop, _, values = props["Broadcast RGB"]
        return {prop: self.drm.enum_value(values, "Automatic")}

    def writeback_range(self):
        """Black and white captured in NV12 at each range the writeback's Broadcast RGB chooses,
        its Y' within RANGE_TOLERANCE of the range's codes."""
        props = self.drm.props(self.writeback, OBJ_CONNECTOR) if self.writeback else {}
        if "Broadcast RGB" not in props:
            print("SKIP writeback-range: no Broadcast RGB on the writeback connector")
            return
        prop, _, values = props["Broadcast RGB"]
        width, height = self.mode.hdisplay, self.mode.vdisplay
        for setting, (black, white) in RANGE_CODES.items():
            objects = {self.writeback: {prop: self.drm.enum_value(values, setting)}}
            capture, error = self.capture_pattern(NV12, objects=objects, quadrants=QUADRANT_RANGE)
            got = (
                [capture.codes(x * width // 4, y * height // 4)[0] for x, y in ((1, 1), (3, 1))]
                if capture is not None and not error
                else None
            )
            right = got is not None and all(
                abs(code - want) <= RANGE_TOLERANCE for code, want in zip(got, (black, white))
            )
            self.check(
                f"writeback-range: {setting}, Y' {black} and {white}",
                right,
                f"(Y' {got})" if got is not None else f"(errno {error})",
            )

    def writeback_self_timed(self):
        """Captures with no screen on the CRTC, timed by the writeback itself, twice, the second of
        another picture, then one with the screen on again: each the pattern it was given."""
        if not self.writeback:
            print("SKIP writeback-self-timed: no writeback connector")
            return
        screen = self.prop(self.hdmi_connector, OBJ_CONNECTOR, "CRTC_ID")
        colours = list(QUADRANT_RGB.values())
        rotated = dict(zip(QUADRANT_RGB, colours[1:] + colours[:1]))
        steps = (
            ("self-timed", {self.hdmi_connector: {screen: 0}}, QUADRANT_RGB),
            ("self-timed, another picture", {self.hdmi_connector: {screen: 0}}, rotated),
            ("the screen's timing after", {self.hdmi_connector: {screen: self.crtc}}, QUADRANT_RGB),
        )
        seen = []
        for name, objects, quadrants in steps:
            capture, error = self.capture_pattern(XRGB8888, objects=objects, quadrants=quadrants)
            wrong = self.capture_wrong(capture, quadrants)[0] if capture and not error else ["none"]
            seen.append((name, error, wrong[:2]))
        self.check(
            "writeback-self-timed: no screen twice, then the screen's timing",
            all(not error and not wrong for _, error, wrong in seen),
            f"({'; '.join(f'{n}: errno {e}, wrong {w}' for n, e, w in seen)})",
        )

    def writeback_formats(self):
        """The writeback format ladder, every format a capture can be read back in, at the mode's
        size: a listed one captures the quadrant pattern right, at full size or half where the
        engine scales its writeback; an unlisted one is refused; a listed one with no reader here
        fails, unread."""
        if not self.writeback:
            print("SKIP writeback: no writeback connector")
            return
        listed = self.writeback_listed()
        for fourcc in dict.fromkeys(WRITEBACK_LADDER + tuple(listed)):
            name = fourcc.to_bytes(4, "little").decode()
            if fourcc not in WRITEBACK_LADDER:
                self.check(f"writeback: {name}", False, "(listed, no reader for it here)")
                continue
            if fourcc not in listed:
                capture, error = self.capture_pattern(fourcc)
                self.check(
                    f"writeback: {name} unlisted, refused",
                    error not in (0, errno.ETIMEDOUT),
                    f"(errno {error})",
                )
                continue
            capture, error = self.capture_pattern(fourcc)
            if error not in (0, errno.ETIMEDOUT):
                print(f"RECORD writeback: {name} refused at full size (errno {error})")
                capture, error = self.capture_pattern(fourcc, HALF_CAPTURE)
            if capture is None or error:
                self.check(f"writeback: {name}", False, f"(errno {error})")
                continue
            wrong, matrix = self.capture_wrong(capture)
            how = f", BT.{matrix}" if fourcc in YCBCR_CAPTURES else ""
            self.check(
                f"writeback: {name}",
                not wrong,
                f"({capture.width}x{capture.height}{how}, wrong {wrong[:4]})",
            )

    def writeback_ladder(self):
        """The writeback resolution ladder: each RESOLUTION_LADDER mode the driver offers, captured
        full size, or half where the engine scales its writeback, in each listed format read back
        here, the quadrant pattern read back; a size the engine cannot write is refused, never
        written wrong or left unwritten."""
        if not (self.writeback and self.hdmi_connector and self.crtc is not None):
            print("SKIP writeback ladder: no writeback connector, HDMI connector or CRTC")
            return
        formats = [f for f in self.writeback_listed() if f in WRITEBACK_LADDER]
        offered = self.connector_modes()
        captured = 0
        for name in RESOLUTION_LADDER:
            _, ha, va, hz = LADDER[name]
            mode = next(
                (
                    m
                    for m in offered
                    if (m.hdisplay, m.vdisplay, m.vrefresh) == (ha, va, hz)
                    and not m.flags & MODE_INTERLACE
                ),
                None,
            )
            if mode is None:
                print(f"RECORD writeback ladder: {name} not offered")
                continue
            error = self.detach_planes() or self.set_mode(mode)
            if error:
                print(f"RECORD writeback ladder: {name} not set (errno {error})")
                continue
            for fourcc in formats:
                label = f"writeback ladder: {name} {fourcc.to_bytes(4, 'little').decode()}"
                capture, error = self.capture_pattern(fourcc)
                if error not in (0, errno.ETIMEDOUT):
                    print(f"RECORD {label} refused at full size (errno {error})")
                    capture, error = self.capture_pattern(fourcc, HALF_CAPTURE)
                if error not in (0, errno.ETIMEDOUT):
                    print(f"RECORD {label} refused (errno {error})")
                    continue
                if capture:
                    label += f" {capture.width}x{capture.height}"
                wrong = self.capture_wrong(capture)[0] if capture and not error else []
                self.check(label, not error and not wrong, f"(errno {error}, wrong {wrong[:4]})")
                captured += not error and not wrong
        self.check("writeback ladder: a size captured", captured > 0, f"({captured} captures)")

    def writeback_scale(self):
        """The writeback scale ladder at the mode: each WRITEBACK_SCALES size, in the first listed
        RGB format and in NV12 where listed, the quadrant pattern read back where the engine takes
        it, refused where it does not; a capture larger than the mode refused."""
        if not self.writeback:
            print("SKIP writeback scale: no writeback connector")
            return
        listed = self.writeback_listed()
        rgb = next((f for f in listed if f in WRITEBACK_LADDER and f not in YCBCR_CAPTURES), None)
        formats = [f for f in (rgb, NV12 if NV12 in listed else None) if f is not None]
        width, height = self.mode.hdisplay, self.mode.vdisplay
        scaled = 0
        for name, (fw, fh) in WRITEBACK_SCALES.items():
            # even sides: a 4:2:0 capture's chroma halves them
            size = (int(width * fw) & ~1, int(height * fh) & ~1)
            for fourcc in formats:
                label = (
                    f"writeback scale: {name} {size[0]}x{size[1]} "
                    + fourcc.to_bytes(4, "little").decode()
                )
                capture, error = self.capture_pattern(fourcc, size=size)
                if fw > 1 or fh > 1:
                    self.check(
                        label + " refused", error not in (0, errno.ETIMEDOUT), f"(errno {error})"
                    )
                    continue
                if error not in (0, errno.ETIMEDOUT):
                    print(f"RECORD {label} refused (errno {error})")
                    continue
                wrong = self.capture_wrong(capture)[0] if capture and not error else []
                self.check(label, not error and not wrong, f"(errno {error}, wrong {wrong[:4]})")
                scaled += size != (width, height) and not error and not wrong
        print(f"RECORD writeback scale: {scaled} scaled captures right")

    def rotation(self):
        """Every plane offering rotation, each single transform it lists, a quadrant pattern full
        screen, by writeback: each quadrant's colour where the transform puts it, or refused."""
        capture = self.capture_buffer() if self.writeback else None
        if not capture:
            print("SKIP rotation: no writeback capture at this mode")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        diff = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
        seen = lambda qx, qy: capture.pixel(
            (2 * qx + 1) * capture.width // 4, (2 * qy + 1) * capture.height // 4
        )
        for plane in self.planes:
            props = self.drm.props(plane, OBJ_PLANE)
            if "rotation" not in props:
                continue
            bits = self.drm.enums(props["rotation"][2])
            afbc = AFBC_16X16 in self.modifiers(props)
            kinds = ["linear"] + (["AFBC", "AFBC cropped"] if afbc else [])
            for kind, (name, (turned, moved)) in ((k, r) for k in kinds for r in ROTATIONS.items()):
                if name not in bits:
                    continue
                w, h = (height, width) if turned else (width, height)
                if kind.startswith("AFBC"):
                    pattern = AfbcQuadrants(self.drm, QUADRANT_RGB)
                    if kind == "AFBC cropped":
                        pattern.height = AFBC_CROPPED_LINES
                else:
                    pattern = Buffer(self.drm, w, h, XRGB8888)
                    pattern.fill_quadrants(QUADRANT_RGB)
                label = f"plane {plane} {name}" + ("" if kind == "linear" else f" {kind}")
                error = self.compose(
                    [
                        (
                            plane,
                            pattern,
                            (0, 0, width, height),
                            {"rotation": rotation_value(bits, name)},
                        )
                    ],
                    capture,
                )
                if error in REFUSED:
                    print(f"rotation: {label} refused")
                    continue
                misplaced = [
                    (src, seen(*dst))
                    for src, dst in moved.items()
                    if diff(seen(*dst), QUADRANT_RGB[src]) > TOLERANCE
                ]
                self.check(
                    f"rotation: {label}",
                    not error and not misplaced,
                    f"(errno {error}, misplaced {misplaced})",
                )

    def planes_all(self):
        """H16: every plane on the CRTC at once, each in its own cell at its own zpos, the YUV ones
        scaled up; then a YUV plane over another, by writeback."""
        capture = self.capture_buffer() if self.writeback else None
        if not capture:
            print("SKIP planes-all: no writeback capture at this mode")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        cols = math.ceil(math.sqrt(len(self.planes)))
        cw, ch = width // cols, height // math.ceil(len(self.planes) / cols)
        rgbs = [
            (200, 40, 40),
            (40, 200, 40),
            (40, 40, 200),
            (200, 200, 40),
            (200, 40, 200),
            (40, 200, 200),
        ]
        codes = [(81, 90, 240), (145, 54, 34), (41, 240, 110), (170, 166, 16)]
        sample = lambda x, y: capture.pixel(
            x * capture.width // width, y * capture.height // height
        )
        diff = lambda a, b: max(abs(x - y) for x, y in zip(a, b))

        def layer(plane, i, rect, scale):
            info = self.plane_info(plane)
            extra = {}
            if not info["zpos_fixed"] and "zpos" in info["props"]:
                extra["zpos"] = min(info["zpos"][1], info["zpos"][0] + i)
            if NV12 in info["formats"]:
                code = codes[i % len(codes)]
                buffer = Buffer(self.drm, rect[2] // scale & ~1, rect[3] // scale & ~1, NV12)
                buffer.fill_yuv(code)
                extra.update(COLOR_ENCODING="ITU-R BT.709 YCbCr", COLOR_RANGE="YCbCr limited range")
                return (plane, buffer, rect, extra), to8(
                    yuv_to_rgb([c * 4 / 1023 for c in code], 709)
                )
            fourcc = ARGB8888 if ARGB8888 in info["formats"] else XRGB8888
            buffer = Buffer(self.drm, rect[2], rect[3], fourcc)
            buffer.fill_rgb(rgbs[i % len(rgbs)])
            return (plane, buffer, rect, extra), rgbs[i % len(rgbs)]

        cells = [
            ((i % cols) * cw + 8, (i // cols) * ch + 8, cw - 16 & ~1, ch - 16 & ~1)
            for i in range(len(self.planes))
        ]
        layers, wants = zip(
            *(layer(p, i, rect, 2) for i, (p, rect) in enumerate(zip(self.planes, cells)))
        )
        error = self.compose(list(layers), capture)
        seen = [sample(x + w // 2, y + h // 2) for x, y, w, h in cells] if not error else []
        bad = [
            f"plane {layers[i][0]} {seen[i]} want {wants[i]}"
            for i in range(len(seen))
            if diff(seen[i], wants[i]) > TOLERANCE
        ]
        self.check(
            f"planes-all: {len(self.planes)} planes at once, each in its cell",
            not error and not bad,
            f"(errno {error}{', ' + '; '.join(bad) if bad else ''})",
        )

        video = [p for p in self.planes if NV12 in self.plane_info(p)["formats"]]
        if len(video) < 2:
            print(f"SKIP planes-all: {len(video)} YUV plane, none to stack")
            return
        (under, want_under), (over, want_over) = layer(
            video[0], 0, (0, 0, width, height), 4
        ), layer(video[1], 1, (width // 4, height // 4, width // 2 & ~1, height // 2 & ~1), 2)
        error = self.compose([under, over], capture)
        inner, outer = (
            (sample(width // 2, height // 2), sample(width // 8, height // 8))
            if not error
            else (None, None)
        )
        self.check(
            "planes-all: a YUV plane over another",
            not error
            and diff(inner, want_over) <= TOLERANCE
            and diff(outer, want_under) <= TOLERANCE,
            f"(errno {error}, inner {inner} want {want_over}, outer {outer} want {want_under})",
        )

    def pace(self, seconds, frame_size):
        """Nonblocking commits, each after the last flip event, as a player makes them: the video plane
        full screen from frames of frame_size, the interface over it, an idle plane in every commit.
        """
        width, height = self.mode.hdisplay, self.mode.vdisplay
        frames = [Buffer(self.drm, *frame_size, NV12) for _ in range(2)]
        for i, frame in enumerate(frames):
            frame.fill_yuv((16 + 200 * i, 128, 128))
        ui = Buffer(self.drm, width, height, ARGB8888)
        ui.fill_rgb((40, 200, 40), 255, range(height // 2))
        ui.fill_rgb((0, 0, 0), 0, range(height // 2, height))
        error = self.compose(
            [
                (
                    self.video_plane,
                    frames[0],
                    (0, 0, width, height),
                    dict(
                        COLOR_ENCODING="ITU-R BT.709 YCbCr",
                        COLOR_RANGE="YCbCr limited range",
                        **self.layer_zpos(self.video_plane, 0),
                    ),
                ),
                (self.ui_plane, ui, (0, 0, width, height), self.layer_zpos(self.ui_plane, 1)),
            ]
        )
        fb = self.prop(self.video_plane, OBJ_PLANE, "FB_ID")
        idle = [p for p in self.planes if p not in (self.video_plane, self.ui_plane)][:1]
        commits = refused = failed = late = 0
        end = time.monotonic() + seconds
        while not error and time.monotonic() < end:
            changes = {self.video_plane: {fb: frames[commits % 2].fb}}
            for p in idle:
                changes[p] = {
                    self.prop(p, OBJ_PLANE, "FB_ID"): 0,
                    self.prop(p, OBJ_PLANE, "CRTC_ID"): 0,
                }
            result = self.drm.commit(changes, NONBLOCK | PAGE_FLIP_EVENT)
            commits += 1
            if result == EBUSY:
                refused += 1
                time.sleep(0.004)
            elif result:
                if not failed:
                    print(
                        f"RECORD pacing: commit {commits} failed, errno {result}: {self.output_state()}"
                    )
                failed += 1
            elif not self.drm.wait_flip():
                late += 1
        return {
            "error": error,
            "commits": commits,
            "rate": commits / seconds,
            "refused": refused,
            "failed": failed,
            "late": late,
        }

    def pacing(self):
        """H23: a player's pace for a minute, the video at the mode's size."""
        if not (self.video_plane and self.ui_plane):
            print("SKIP pacing: no video and interface planes")
            return
        r = self.pace(PACING_SECONDS, (self.mode.hdisplay, self.mode.vdisplay))
        self.check(
            f"pacing: {PACING_SECONDS} s of flip-paced nonblocking commits",
            not r["error"] and not r["refused"] and not r["failed"] and not r["late"],
            f"(errno {r['error']}, {r['commits']} commits, {r['rate']:.1f}/s, {r['refused']} refused, "
            f"{r['failed']} failed, {r['late']} without an event)",
        )

    def connector_modes(self):
        c = self.drm.call("connector", Connector(connector_id=self.hdmi_connector))
        modes = (ModeInfo * max(c.count_modes, 1))()
        self.drm.call(
            "connector",
            Connector(
                connector_id=self.hdmi_connector,
                count_modes=c.count_modes,
                modes=ctypes.addressof(modes),
            ),
        )
        return list(modes[: c.count_modes])

    def detach_planes(self):
        """Every plane off the CRTC: a buffer left from before, the console's, may not cover the next
        mode, which a plane that must cover the CRTC refuses."""
        on_crtc = [
            p
            for p in self.plane_ids
            if self.drm.call("plane", Plane(plane_id=p)).crtc_id == self.crtc
        ]
        return self.drm.commit(
            {
                p: {self.prop(p, OBJ_PLANE, "FB_ID"): 0, self.prop(p, OBJ_PLANE, "CRTC_ID"): 0}
                for p in on_crtc
            }
        )

    def set_mode(self, mode):
        blob = self.drm.blob(bytes(mode))
        error = self.drm.commit(
            {
                self.crtc: {
                    self.prop(self.crtc, OBJ_CRTC, "MODE_ID"): blob,
                    self.prop(self.crtc, OBJ_CRTC, "ACTIVE"): 1,
                },
                self.hdmi_connector: {
                    self.prop(self.hdmi_connector, OBJ_CONNECTOR, "CRTC_ID"): self.crtc
                },
            }
        )
        if not error:
            self.mode = mode
        return error

    def rating(self):
        """Each LADDER mode the driver offers, at a player's pace with the video at the mode's size:
        sustained when every flip is on time, with no underrun and nothing new in the kernel log. The
        verdicts: the first sustained rung of RESOLUTION_LADDER and of RATE_LADDER."""
        if not (
            self.hdmi_connector and self.crtc is not None and self.video_plane and self.ui_plane
        ):
            print("SKIP rating: no HDMI connector, CRTC with a mode, or video and interface planes")
            return
        offered = self.connector_modes()
        print(
            "RECORD rating: offered "
            + " ".join(sorted({f"{m.hdisplay}x{m.vdisplay}@{m.vrefresh}" for m in offered}))
        )
        sustained, tried = set(), set()
        for name, (_, ha, va, hz) in LADDER.items():
            interlaced = name[-3] == "i"  # 1080i60: the scan is the name's, the timing the same
            mode = next(
                (
                    m
                    for m in offered
                    if (m.hdisplay, m.vdisplay, m.vrefresh) == (ha, va, hz)
                    and bool(m.flags & MODE_INTERLACE) == interlaced
                ),
                None,
            )
            if mode is None:
                print(f"RECORD rating: {name} not offered: the driver pruned it")
                continue
            tried.add(name)
            log, counter = kernel_log(), underrun_count()
            error = self.detach_planes() or self.set_mode(mode)
            time.sleep(0.5)
            r = {"error": error}
            # a plane's share of the line buffer can be short of the mode's width
            for self.ui_plane in self.ui_planes if not error else ():
                r = self.pace(RUNG_SECONDS, (min(ha, 3840), min(va, 2160)))
                if not r["error"]:
                    break
            error = r["error"]
            new = [line for line in kernel_log()[len(log) :]]
            glitches = [
                line
                for line in new
                if not NO_SCREEN_NOISE.search(line) and not OFF_PATH_NOISE.search(line)
            ]
            underruns = None if counter is None else underrun_count() - counter
            ok = (
                not error
                and not r["refused"]
                and not r["failed"]
                and not r["late"]
                and r["rate"] >= 0.95 * mode.vrefresh
                and not glitches
                and not underruns
            )
            detail = (
                f"errno {error}"
                if error
                else f"{r['commits']} commits, {r['rate']:.1f}/s of {mode.vrefresh}, {r['refused']} refused, "
                f"{r['late']} late, {'underruns unmeasured' if underruns is None else f'{underruns} underruns'}, "
                f"{len(glitches)} kernel lines"
            )
            verdict = (
                "not sustained"
                if not ok
                else "kept pace, underruns unmeasured" if underruns is None else "sustained"
            )
            print(f"RECORD rating: {name} {verdict} ({detail})")
            for line in sorted(set(re.sub(r"^\[[ 0-9.]+\] ", "", g) for g in glitches))[:3]:
                print(f"  kernel: {line}")
            if len(new) > len(glitches):
                print(
                    f"  ({len(new) - len(glitches)} lines from the absent screen or off the display path, not counted)"
                )
            if ok:
                sustained.add(name)
        size = next((n for n in RESOLUTION_LADDER if n in sustained), None)
        rate = next((n for n in RATE_LADDER if n in sustained), None)
        unmeasured = (
            " (underruns unmeasured: the driver reports none)" if underrun_count() is None else ""
        )
        print(f"RATING display: largest {size or 'none'}, fastest {rate or 'none'}{unmeasured}")
        self.check(
            "rating: the display sustains a ladder mode", bool(sustained), f"({size}, {rate})"
        )
        offered_broadcast = [n for n in BROADCAST_LADDER if n in tried]
        held = [n for n in offered_broadcast if n in sustained]
        self.check(
            "rating: the display sustains each broadcast mode it offers",
            held == offered_broadcast,
            f"({' '.join(held) or 'none'} of {' '.join(offered_broadcast) or 'none offered'})",
        )

    def scope(self):
        """H24: what each colour stage maps, the interface and an HDR video plane under it."""
        if not (self.video_plane and self.ui_plane) or not self.writeback:
            print(
                f"SKIP scope: {'no writeback connector' if self.video_plane and self.ui_plane else 'no video and interface planes'}"
            )
            return
        capture = self.capture_buffer()
        if not capture:
            print("SKIP scope: the writeback takes no capture at this mode")
            return
        diff = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
        _, ui0, video0, _ = self.video_and_interface(capture=capture)
        if self.video_plane in self.lut_planes:
            nodes, data = quantized(lattice(lambda v: [1 - c for c in v]))
            blob = self.drm.blob(data)
            error, ui, video, _ = self.video_and_interface(
                {"SUNXI_CDC_LUT3D": blob}, capture=capture
            )
            per_plane = not error and diff(ui, ui0) <= TOLERANCE and diff(video, video0) > TOLERANCE
            self.check(
                "scope: SUNXI_CDC_LUT3D maps its plane alone",
                per_plane,
                f"(errno {error}, interface {ui0} -> {ui}, video {video0} -> {video})",
            )
            self.drm.unblob(blob)
        if "HDR_EXT_DATA" in self.drm.props(self.crtc, OBJ_CRTC):
            blob = self.drm.blob(rk_sdr2hdr("PQ"))
            tagged = {"EOTF": 2} if "EOTF" in self.plane_info(self.video_plane)["props"] else {}
            _, _, hdr0, _ = self.video_and_interface(tagged, capture=capture)
            error, ui, hdr, _ = self.video_and_interface(tagged, {"HDR_EXT_DATA": blob}, capture)
            want = to8(sdr_to_hdr([c / 255 for c in (40, 200, 40)], "PQ"))
            mapped = not error and diff(ui, want) <= TOLERANCE
            scope = (
                "per plane, the PQ video plane passing"
                if diff(hdr, hdr0) <= TOLERANCE
                else "the whole output"
            )
            self.check(
                f"scope: HDR_EXT_DATA SDR to PQ maps the interface; scope {scope}",
                mapped,
                f"(errno {error}, interface {ui} want {want}, PQ video {hdr0} -> {hdr})",
            )
            self.drm.unblob(blob)
            self.compose(
                [(self.video_plane, Buffer(self.drm, 64, 64, XRGB8888), (0, 0, 64, 64), {})],
                crtc={"HDR_EXT_DATA": 0},
            )

    def record_maps(self):
        """H25: the mappings the engine did, and those left to the GPU."""
        mappings = ("HDR10 to SDR", "HLG to SDR", "SDR to PQ", "SDR to HLG", "HLG to PQ")
        engine = [m for m in mappings if m in self.maps]
        print(
            f"RECORD maps in the engine: {', '.join(engine) or 'none'}; "
            f"to the GPU: {', '.join(m for m in mappings if m not in engine) or 'none'}"
        )

    def gamma(self):
        """The CRTC's gamma LUT, by writeback: each GAMMA_TABLES curve maps a colour as it says,
        and no table restores it."""
        props = self.drm.props(self.crtc, OBJ_CRTC) if self.crtc is not None else {}
        planes = [p for p in self.planes if XRGB8888 in self.plane_info(p)["formats"]]
        if "GAMMA_LUT" not in props or not self.writeback or not planes:
            print("SKIP gamma: no CRTC GAMMA_LUT, writeback connector or XRGB8888 plane")
            return
        capture = self.capture_buffer()
        if capture is None:
            print("SKIP gamma: the writeback takes no capture")
            return
        rgb = Buffer(self.drm, 256, 256, XRGB8888)
        rgb.fill_rgb(GAMMA_SIGNAL)
        size = props["GAMMA_LUT_SIZE"][1]
        centre = (capture.width // 2, capture.height // 2)
        results = []
        for name, curve in (*GAMMA_TABLES, ("none", None)):
            blob = 0
            if curve is not None:
                entries = [round(curve(i / (size - 1)) * 0xFFFF) for i in range(size)]
                blob = self.drm.blob(b"".join(struct.pack("<4H", e, e, e, 0) for e in entries))
            error = self.drm.commit({self.crtc: {props["GAMMA_LUT"][0]: blob}})
            error = error or self.show(planes[0], rgb, None, capture=capture)
            curve = curve or (lambda v: v)
            want = tuple(round(curve(c / 255) * 255) for c in GAMMA_SIGNAL)
            got = capture.pixel(*centre) if not error else None
            results.append((name, error, got, want))
            if blob:
                self.drm.unblob(blob)
        if all(not error and got == GAMMA_SIGNAL for _, error, got, _ in results):
            print("UNTESTED gamma: tables taken, none in the writeback: it is taken before gamma")
            return
        for name, error, got, want in results:
            self.check(
                f"gamma: {name}",
                not error and max(abs(a - b) for a, b in zip(got, want)) <= TOLERANCE,
                f"got {got} want {want} (errno {error})",
            )

    def lut(self):
        if not self.lut_planes or not self.writeback:
            print("SKIP lut: no plane with SUNXI_CDC_LUT3D, or no writeback connector")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        capture = Buffer(self.drm, width // 2, height // 2, XRGB8888, unpadded=True)
        for plane in self.lut_planes:
            lut_prop = self.prop(plane, OBJ_PLANE, "SUNXI_CDC_LUT3D")
            good = quantized(lattice(lambda v: v))[1]
            for name, data in (("short", good[:-8]), ("reserved", good[:-2] + b"\x01\x00")):
                blob = self.drm.blob(data)
                error = self.drm.commit({plane: {lut_prop: blob}}, TEST_ONLY)
                self.check(f"plane {plane}: a {name} blob refused", error == 22, f"(errno {error})")
                self.drm.unblob(blob)
            error = self.drm.commit({plane: {lut_prop: 0xFFFFFFF0}}, TEST_ONLY)
            self.check(f"plane {plane}: an unknown blob refused", error == 22, f"(errno {error})")

            rgb = Buffer(self.drm, 256, 256, XRGB8888)
            signal = (105, 174, 49)
            rgb.fill_rgb(signal)
            centre = (width // 4, height // 4)
            tables = [
                ("identity", lambda v: v),
                (
                    "channel mix",
                    lambda v: [
                        0.4 * v[0] + 0.2 * v[1] + 0.1 * v[2],
                        0.1 * v[0] + 0.3 * v[1] + 0.4 * v[2],
                        0.2 * v[0] + 0.3 * v[1] + 0.1 * v[2],
                    ],
                ),
                ("inversion, switched while active", lambda v: [1 - c for c in v]),
            ]
            for name, f in tables:
                nodes, data = quantized(lattice(f))
                blob = self.drm.blob(data)
                error = self.show(plane, rgb, blob, capture=capture)
                want = to8(trilinear(nodes, [c / 255 for c in signal]))
                got = capture.pixel(*centre) if not error else None
                self.check(
                    f"plane {plane}: RGB {name}",
                    not error and max(abs(a - b) for a, b in zip(got, want)) <= TOLERANCE,
                    f"got {got} want {want}",
                )
                if name == "channel mix":
                    held = 0
                    for flip in range(60):
                        rgb.fill_rgb(signal)
                        self.show(plane, rgb, blob, capture=capture if flip % 10 == 9 else None)
                        held += (
                            flip % 10 == 9
                            and max(abs(a - b) for a, b in zip(capture.pixel(*centre), want))
                            <= TOLERANCE
                        )
                    self.check(
                        f"plane {plane}: the table held across 60 flips",
                        held == 6,
                        f"({held} of 6 captures)",
                    )
                self.drm.unblob(blob)

            grid, side = 8, 64
            cases = [
                ("HDR10 to SDR", P010, 2020, hdr10_to_sdr, "ITU-R BT.709 YCbCr", 709),
                ("HLG to SDR", P010, 2020, hlg_to_sdr, "ITU-R BT.709 YCbCr", 709),
                ("SDR to PQ", NV12, 709, sdr_to_pq, "ITU-R BT.2020 YCbCr", 2020),
                ("HLG to PQ", P010, 2020, hlg_to_pq, "ITU-R BT.2020 YCbCr", 2020),
            ]
            seed = 12345
            for name, fourcc, _, f, encoding, out_space in cases:
                depth = 1023 if fourcc == P010 else 255
                scale = 4 if fourcc == P010 else 1
                codes = []
                for i in range(grid * grid):
                    if i < 16:
                        codes.append(((16 + i * 219 // 15) * scale, 128 * scale, 128 * scale))
                    else:
                        seed = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
                        codes.append(
                            (
                                (16 + (seed >> 8) % 220) * scale,
                                (40 + (seed >> 12) % 177) * scale,
                                (40 + (seed >> 16) % 177) * scale,
                            )
                        )
                picture = Buffer(self.drm, grid * side, grid * side, fourcc)
                picture.fill_patches(codes, grid, side)
                nodes, data = quantized(lattice(f))
                blob = self.drm.blob(data)
                error = self.show(plane, picture, blob, encoding, capture) or self.show(
                    plane, picture, blob, encoding, capture
                )
                worst, total = 0, 0
                for i, code in enumerate(codes):
                    x = (i % grid * side + side // 2) * height // (grid * side) // 2
                    y = (i // grid * side + side // 2) * height // (grid * side) // 2
                    want = to8(yuv_to_rgb(trilinear(nodes, [c / depth for c in code]), out_space))
                    got = capture.pixel(x, y)
                    error_here = max(abs(a - b) for a, b in zip(got, want))
                    worst, total = max(worst, error_here), total + error_here
                if self.check(
                    f"plane {plane}: {name}, 64 patches",
                    not error and worst <= TOLERANCE,
                    (
                        f"max {worst} mean {total / len(codes):.2f}"
                        if not error
                        else f"(errno {error})"
                    ),
                ):
                    self.maps.add(name)
                self.drm.unblob(blob)
            self.show(plane, rgb, 0)

    def color_pipelines(self, ops=SDR_TO_HDR + (HDR_CURVES["PQ"],)):
        """Each plane offering a color pipeline of ops: the chain's colorop ids; none where the
        kernel predates the client cap or its driver offers none."""
        try:
            self.drm.call("cap", ClientCap(capability=CAP_COLOR_PIPELINE, value=1))
        except OSError as error:  # a kernel before the cap, or a driver without pipelines
            if error.errno not in (errno.EINVAL, errno.EOPNOTSUPP):
                raise
            return {}
        found = {}
        for plane in self.planes:
            prop = self.drm.props(plane, OBJ_PLANE).get("COLOR_PIPELINE")
            for first in (
                (v for n, v in self.drm.enums(prop[2]).items() if n != "Bypass") if prop else ()
            ):
                chain, op = [], first
                while op:
                    chain.append(op)
                    op = self.drm.props(op, OBJ_COLOROP)["NEXT"][1]
                if len(chain) == len(ops) and all(map(self.colorop_offers, chain, ops)):
                    found[plane] = chain
        return found

    def colorop_offers(self, op, name):
        """Whether a colorop offers name: a curve among its curves, or its type."""
        props = self.drm.props(op, OBJ_COLOROP)
        if "CURVE_1D_TYPE" in props:
            return name in self.drm.enums(props["CURVE_1D_TYPE"][2])
        _, value, prop = props["TYPE"]
        return self.drm.enums(prop).get(name) == value

    def sdr_to_hdr(self, chain, target="PQ", matrix=BT709_TO_2020, white=SDR_WHITE, bypass=()):
        """The colorops' {property id: value} for SDR to the target: white in thousands of nits,
        each op named in bypass left out."""
        # HLG's 1.0 is its 1000-nit peak
        unit = PQ_125_UNIT_NITS / 1000 if target == "PQ" else 1
        ops = SDR_TO_HDR + (HDR_CURVES[target],)
        return self.pipeline_objects(chain, ops, matrix, white / unit, bypass)

    def pq_to_sdr_pipelines(self):
        """The planes' PQ to SDR pipelines and their ops: with a tone map where the kernel has
        one, else without."""
        for ops in (PQ_TO_SDR_TONE, PQ_TO_SDR):
            if pipelines := self.color_pipelines(ops):
                return pipelines, ops
        return {}, PQ_TO_SDR

    def pipeline_objects(self, chain, ops, matrix, mult, bypass=(), tone=None):
        """The colorops' {property id: value}, each set by its kind: a curve, the matrix, the
        multiplier, and a luminance tone map from tone's points (bypassed without them); each op
        of bypass left out."""
        ctm = []
        for row in matrix:
            for c in list(row) + [0]:
                ctm.append(round(abs(c) * S31_32_ONE) | (S31_32_SIGN if c < 0 else 0))
        settings = {
            "3x4 Matrix": {"DATA": self.drm.blob(struct.pack("<12Q", *ctm))},
            "Multiplier": {"MULTIPLIER": round(mult * S31_32_ONE)},
            "1D LUT Luminance": {"DATA": self.tone_blob(tone)} if tone else {"BYPASS": 1},
        }
        objects = {}
        for i, (op, name) in enumerate(zip(chain, ops)):
            props = self.drm.props(op, OBJ_COLOROP)
            values = {"BYPASS": int(name in bypass), **settings.get(name, {})}
            if "CURVE_1D_TYPE" in props:
                values["CURVE_1D_TYPE"] = self.drm.enum_value(props["CURVE_1D_TYPE"][2], name)
            objects[op] = {props[k][0]: v for k, v in values.items()}
        return objects

    def tone_blob(self, points):
        """A tone map's points, 0 to 1, as drm_color_lut32 entries with the value in red."""
        lut = b"".join(
            struct.pack("<4I", round(min(max(v, 0), 1) * LUT32_ONE), 0, 0, 0) for v in points
        )
        return self.drm.blob(lut)

    def colorop(self):
        """SDR to PQ and to HLG by a plane's color pipeline, against BT.2408's SDR in HDR by
        writeback; part of it bypassed, a negative coefficient or two planes' whites apart
        refused."""
        pipelines = self.color_pipelines() if self.writeback else {}
        if not pipelines:
            print("SKIP colorop: no plane offers SDR to PQ, or no writeback connector")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        capture = Buffer(self.drm, width, height, ARGB8888, unpadded=True)
        rgb = Buffer(self.drm, 256, 256, XRGB8888)
        plane, chain = next(iter(pipelines.items()))
        on = {"COLOR_PIPELINE": chain[0]}
        layer = lambda p, x: (p, rgb, (x, 0, width // 2, height), on)
        for target, curve in HDR_CURVES.items():
            if not self.colorop_offers(chain[-1], curve):
                print(f"SKIP colorop: the pipeline's last curve lacks {curve}")
                continue
            worst, error = 0, 0
            for signal in SDR2HDR_SIGNALS:
                rgb.fill_rgb(signal)
                objects = self.sdr_to_hdr(chain, target)
                error = error or self.compose(
                    [(plane, rgb, (0, 0, width, height), on)], capture, objects=objects
                )
                want = to8(sdr_to_hdr([c / 255 for c in signal], target))
                got = capture.pixel(width // 2, height // 2)
                worst = max([worst] + [abs(a - b) for a, b in zip(got, want)])
            self.check(
                f"colorop: SDR to {target} at 203 nits, 7 colours",
                not error and worst <= TOLERANCE,
                f"max {worst}" if not error else f"(errno {error})",
            )
        negative = [list(BT709_TO_2020[0]), list(BT709_TO_2020[1]), list(BT709_TO_2020[2])]
        negative[0][1] = -negative[0][1]
        refusals = {
            "part bypassed": [self.sdr_to_hdr(chain, bypass=(HDR_CURVES["PQ"],))],
            "a negative coefficient": [self.sdr_to_hdr(chain, matrix=negative)],
        }
        for case, objects in refusals.items():
            error = self.compose(
                [layer(plane, 0)], objects=objects[0], flags=TEST_ONLY | ALLOW_MODESET
            )
            self.check(f"colorop: {case} refused", error in REFUSED, f"(errno {error})")
        self.colorop_pq_to_sdr(capture, rgb)
        self.colorop_hdr_beneath(capture, rgb, pipelines)
        if len(pipelines) < 2:
            print("SKIP colorop: one plane offers SDR to PQ, none to share it")
            return
        (first, a), (second, b) = list(pipelines.items())[:2]
        for case, b_white, refused in (("alike", SDR_WHITE, False), ("whites apart", 0.1, True)):
            objects = {**self.sdr_to_hdr(a), **self.sdr_to_hdr(b, white=b_white)}
            layers = [
                layer(first, 0),
                (second, rgb, (width // 2, 0, width // 2, height), {"COLOR_PIPELINE": b[0]}),
            ]
            error = self.compose(layers, objects=objects, flags=TEST_ONLY | ALLOW_MODESET)
            self.check(
                f"colorop: two planes {case} {'refused' if refused else 'taken'}",
                (error in REFUSED) if refused else not error,
                f"(errno {error})",
            )

    def colorop_pq_to_sdr(self, capture, rgb):
        """The bottom plane's PQ to SDR pipeline against PQ decoded to the display's white and
        gamma 2.2, the matrix at identity; part bypassed, a multiplier past range and the pipeline
        on a plane above refused."""
        pipelines, ops = self.pq_to_sdr_pipelines()
        if not pipelines:
            print("SKIP colorop: no plane offers PQ to SDR")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        (plane, chain), *above = pipelines.items()
        full = (0, 0, width, height)
        on = {"COLOR_PIPELINE": chain[0]}
        mult = PQ_125_UNIT_NITS / PQ2SDR_WHITE_NITS
        objects = self.pipeline_objects(chain, ops, IDENTITY3, mult)
        worst, error, seen = 0, 0, []
        for signal in PQ2SDR_SIGNALS:
            rgb.fill_rgb(signal)
            error = error or self.compose([(plane, rgb, full, on)], capture, objects=objects)
            want = to8([(pq_eotf(c / 255) / PQ2SDR_WHITE_NITS) ** (1 / 2.2) for c in signal])
            got = capture.pixel(width // 2, height // 2)[:3]
            seen.append(f"{signal}->{tuple(got)}")
            worst = max([worst] + [abs(a - b) for a, b in zip(got, want)])
        print("  PQ to SDR: " + " ".join(seen))
        self.check(
            f"colorop: PQ to SDR at {PQ2SDR_WHITE_NITS} nits, {len(PQ2SDR_SIGNALS)} signals",
            not error and worst <= TOLERANCE,
            f"max {worst}" if not error else f"(errno {error})",
        )
        if above:
            self.colorop_over_pq_to_sdr(capture, rgb, plane, objects, on, above[0][0], ops)
        if "1D LUT Luminance" in ops:
            self.colorop_tone_map(capture, rgb, plane, chain, on, mult)
        else:
            print("SKIP colorop: PQ to SDR has no tone map on this kernel")
        refusals = {
            "part bypassed": (
                [(plane, rgb, full, on)],
                self.pipeline_objects(chain, ops, IDENTITY3, mult, bypass=("Gamma 2.2 Inverse",)),
            ),
            "a multiplier past range": (
                [(plane, rgb, full, on)],
                self.pipeline_objects(chain, ops, IDENTITY3, PQ2SDR_MULT_PAST),
            ),
            "a coefficient past Q10's range": (
                [(plane, rgb, full, on)],
                self.pipeline_objects(chain, ops, PQ2SDR_CSC_PAST, mult),
            ),
        }
        if above:
            top, top_chain = above[0]
            refusals["on a plane above"] = (
                [
                    (plane, rgb, full, {"zpos": 0}),
                    (top, rgb, full, {"zpos": 1, "COLOR_PIPELINE": top_chain[0]}),
                ],
                self.pipeline_objects(top_chain, ops, IDENTITY3, mult),
            )
        for case, (layers, objects) in refusals.items():
            error = self.compose(layers, objects=objects, flags=TEST_ONLY | ALLOW_MODESET)
            self.check(f"colorop: PQ to SDR {case} refused", error in REFUSED, f"(errno {error})")

    def colorop_tone_map(self, capture, rgb, plane, chain, on, mult):
        """The PQ to SDR tone map: an identity table as the table bypassed; a halving and a
        compressing curve as the engine maps them, on the luma of the PQ codes."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        full = (0, 0, width, height)
        n = PQ2SDR_TONE_POINTS
        ramp = [i / (n - 1) for i in range(n)]

        def shown(signal, tone):
            rgb.fill_rgb(signal)
            objects = self.pipeline_objects(chain, PQ_TO_SDR_TONE, IDENTITY3, mult, tone=tone)
            error = self.compose([(plane, rgb, full, on)], capture, objects=objects)
            return error, capture.pixel(width // 2, height // 2)[:3]

        worst, error = 0, 0
        for signal in PQ2SDR_SIGNALS:
            e1, bypassed = shown(signal, None)
            e2, identity = shown(signal, ramp)
            error = error or e1 or e2
            worst = max([worst] + [abs(a - b) for a, b in zip(bypassed, identity)])
        self.check(
            "colorop: PQ to SDR tone map at identity as bypassed",
            not error and worst <= TOLERANCE,
            f"max {worst}" if not error else f"(errno {error})",
        )
        curves = {
            "halving": lambda x: PQ2SDR_TONE_HALF * x,
            f"compressing at k {PQ2SDR_TONE_K}": lambda x: x / (1 + PQ2SDR_TONE_K * x),
        }
        for name, curve in curves.items():
            worst, error, seen = 0, 0, []
            for signal in PQ2SDR_SIGNALS:
                e, got = shown(signal, [curve(x) for x in ramp])
                error = error or e
                want = pq_tone_mapped(signal, curve, PQ2SDR_WHITE_NITS)
                seen.append(f"{signal}->{tuple(got)}")
                worst = max([worst] + [abs(a - b) for a, b in zip(got, want)])
            print(f"  tone map {name}: " + " ".join(seen))
            self.check(
                f"colorop: PQ to SDR tone map {name}, on the PQ codes' luma",
                not error and worst <= TOLERANCE,
                f"max {worst}" if not error else f"(errno {error})",
            )

    def colorop_over_pq_to_sdr(self, capture, rgb, plane, objects, on, top, ops):
        """A half-transparent interface plane over the PQ to SDR plane blends as source-over,
        premultiplied, on its half; the other half shows the mapped plane alone."""
        width, height = self.mode.hdisplay, self.mode.vdisplay
        overlay = Buffer(self.drm, 256, 256, ARGB8888)
        a = PQ2SDR_OVER_ALPHA / 255
        overlay.fill_rgb(tuple(round(c * a) for c in PQ2SDR_OVER), PQ2SDR_OVER_ALPHA)
        grey = PQ2SDR_SIGNALS[2]
        rgb.fill_rgb(grey)
        layers = [
            (plane, rgb, (0, 0, width, height), {**on, "zpos": 0}),
            (top, overlay, (width // 2, 0, width - width // 2, height), {"zpos": 1}),
        ]
        error = self.compose(layers, capture, objects=objects)
        mapped = to8([(pq_eotf(c / 255) / PQ2SDR_WHITE_NITS) ** (1 / 2.2) for c in grey])
        want = tuple(round(o * a + (1 - a) * m) for o, m in zip(PQ2SDR_OVER, mapped))
        beneath = capture.pixel(width // 4, height // 2)[:3]
        over = capture.pixel(3 * width // 4, height // 2)[:3]
        worst = max(abs(x - y) for x, y in zip(beneath + over, mapped + want))
        self.check(
            f"colorop: an interface at alpha {PQ2SDR_OVER_ALPHA} over PQ to SDR",
            not error and worst <= TOLERANCE,
            (
                f"{tuple(over)} want {want}, beneath {tuple(beneath)}"
                if not error
                else f"(errno {error})"
            ),
        )

    def colorop_hdr_beneath(self, capture, rgb, pipelines):
        """Where the bottom plane offers PQ to SDR: that plane with no pipeline comes out as it went
        in, beside a plane above mapped SDR to PQ."""
        if not self.pq_to_sdr_pipelines()[0] or len(pipelines) < 2:
            print("SKIP colorop: no HDR engine, or no two planes offering SDR to PQ")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        (bottom, _), (top, chain) = list(pipelines.items())[:2]
        layers = [
            (bottom, rgb, (0, 0, width, height), {"zpos": 0}),
            (
                top,
                rgb,
                (width // 2, 0, width - width // 2, height),
                {"zpos": 1, "COLOR_PIPELINE": chain[0]},
            ),
        ]
        worst, error = 0, 0
        for signal in SDR2HDR_SIGNALS:
            rgb.fill_rgb(signal)
            error = error or self.compose(layers, capture, objects=self.sdr_to_hdr(chain))
            beneath = capture.pixel(width // 4, height // 2)[:3]
            above = capture.pixel(3 * width // 4, height // 2)[:3]
            want = to8(sdr_to_hdr([c / 255 for c in signal], "PQ"))
            worst = max(
                [worst]
                + [abs(a - b) for a, b in zip(beneath, signal)]
                + [abs(a - b) for a, b in zip(above, want)]
            )
        self.check(
            "colorop: a plane passed beneath SDR to PQ, 7 colours",
            not error and worst <= TOLERANCE,
            f"max {worst}" if not error else f"(errno {error})",
        )

    def sdr2hdr(self):
        props = self.drm.props(self.crtc, OBJ_CRTC)
        if "HDR_EXT_DATA" not in props or not self.writeback:
            print("SKIP sdr2hdr: the CRTC lacks HDR_EXT_DATA, or no writeback connector")
            return
        blob = self.drm.blob(rk_sdr2hdr("PQ")[:-4])
        error = self.drm.commit({self.crtc: {props["HDR_EXT_DATA"][0]: blob}}, TEST_ONLY)
        self.check("sdr2hdr: a short HDR_EXT_DATA refused", error == 22, f"(errno {error})")
        self.drm.unblob(blob)
        width, height = self.mode.hdisplay, self.mode.vdisplay
        capture = Buffer(self.drm, width, height, ARGB8888, unpadded=True)
        rgb = Buffer(self.drm, 256, 256, XRGB8888)
        plane = self.planes[0]
        error = self.show(plane, rgb, None, capture=capture)
        if error:
            print(f"SKIP sdr2hdr: baseline RGB writeback refused (errno {error})")
            return
        for target in RK_TARGETS:
            blob = self.drm.blob(rk_sdr2hdr(target))
            worst, error = 0, 0
            for signal in SDR2HDR_SIGNALS:
                rgb.fill_rgb(signal)
                error = error or self.show(
                    plane, rgb, None, capture=capture, crtc={"HDR_EXT_DATA": blob}
                )
                want = to8(sdr_to_hdr([c / 255 for c in signal], target))
                got = capture.pixel(width // 2, height // 2)
                worst = max([worst] + [abs(a - b) for a, b in zip(got, want)])
            if self.check(
                f"sdr2hdr: SDR to {target}, 7 colours",
                not error and worst <= TOLERANCE,
                f"max {worst}" if not error else f"(errno {error})",
            ):
                self.maps.add(f"SDR to {target}")
            self.drm.unblob(blob)
        self.show(plane, rgb, None, crtc={"HDR_EXT_DATA": 0})

    def hdmi_registers(self):
        paths = glob.glob("/sys/kernel/debug/regmap/*.hdmi/registers") + glob.glob(
            "/sys/kernel/debug/regmap/*.hdmi-tx/registers"
        )
        if not paths:
            return None
        with open(paths[0]) as f:
            regs = {
                int(address, 16): int(value, 16)
                for address, value in (line.split(":") for line in f)
            }
        addresses = sorted(regs)
        stride = (
            math.gcd(*(b - a for a, b in zip(addresses, addresses[1:]))) or 1
        )  # 4 at reg-io-width 4
        return {address // stride: value for address, value in regs.items()}

    def hdmi_signal(self, props, eotf, bpc):
        """Sets the output SDR (eotf None) or HDR, reads back what the controller sends:
        (errno, DRM InfoFrame EOTF or None, AVI pixel format, AVI extended colorimetry)."""
        blob = 0
        if eotf is not None:
            # hdr_output_metadata: type 0, then the static type 1 block: EOTF, BT.2020 primaries, D65,
            # 1000 / 0.005 nits, MaxCLL 1000, MaxFALL 400.
            blob = self.drm.blob(
                struct.pack(
                    "<I2B8H4H2x",
                    0,
                    eotf,
                    0,
                    35400,
                    14600,
                    8500,
                    39850,
                    6550,
                    2300,
                    15635,
                    16450,
                    1000,
                    50,
                    1000,
                    400,
                )
            )
        # BT.2020 as YCbCr, or as RGB where the output is RGB; a connector without Colorspace sends its own
        for space in ("Default",) if eotf is None else ("BT2020_YCC", "BT2020_RGB"):
            values = {props["HDR_OUTPUT_METADATA"][0]: blob, props["max bpc"][0]: bpc}
            if "Colorspace" in props:
                values[props["Colorspace"][0]] = self.drm.enum_value(props["Colorspace"][2], space)
            error = self.drm.commit({self.hdmi_connector: values})
            if not error:
                break
        # A forced connector has no hot-plug signal, and Rockchip's dw-hdmi then sets its InfoFrames only
        # as the output comes up: cycle it.
        if not error and self.synthetic_sink:
            active = self.prop(self.crtc, OBJ_CRTC, "ACTIVE")
            error = self.drm.commit({self.crtc: {active: 0}}) or self.drm.commit(
                {self.crtc: {active: 1}}
            )
        time.sleep(1)
        if blob:
            self.drm.unblob(blob)
        regs = self.hdmi_registers()
        sent = regs[0x116A] if regs[0x10E3] & 0x80 else None
        fmt = {0: "RGB", 1: "YCbCr 4:2:2", 2: "YCbCr 4:4:4", 3: "YCbCr 4:2:0"}[regs[0x1019] & 3]
        return error, sent, fmt, regs[0x101B] >> 4 & 7

    def hdmi_props(self, case):
        if not self.hdmi_connector or self.hdmi_registers() is None:
            print(
                f"SKIP {case}: no connected HDMI connector, or no dw-hdmi register map in debugfs"
            )
            return None
        props = self.drm.props(self.hdmi_connector, OBJ_CONNECTOR)
        if not all(k in props for k in ("HDR_OUTPUT_METADATA", "max bpc")):
            print(f"SKIP {case}: the connector lacks HDR_OUTPUT_METADATA or max bpc")
            return None
        return props

    def hdmi_sdr(self, props, bpc):
        values = {props["HDR_OUTPUT_METADATA"][0]: 0, props["max bpc"][0]: bpc}
        if "Colorspace" in props:
            values[props["Colorspace"][0]] = self.drm.enum_value(props["Colorspace"][2], "Default")
        self.drm.commit({self.hdmi_connector: values})

    def hdmi(self):
        props = self.hdmi_props("hdmi")
        if not props:
            return
        bpc_before = props["max bpc"][1]
        low, high = self.drm.prop_range(props["max bpc"][2])
        for eotf, name in ((None, "SDR"), (EOTF_PQ, "PQ"), (EOTF_HLG, "HLG")):
            for bpc in [b for b in (8, 10) if low <= b <= high]:
                error, sent, fmt, ec = self.hdmi_signal(props, eotf, bpc)
                # without Colorspace the colorimetry is the driver's: recorded, not judged
                ok = (
                    not error
                    and sent == eotf
                    and ("Colorspace" not in props or (ec == 6) == (eotf is not None))
                )
                self.check(
                    f"hdmi: {name}, max bpc {bpc}",
                    ok,
                    f"(errno {error}) DRM InfoFrame {'off' if sent is None else 'EOTF %d' % sent}, {fmt}, EC {ec}",
                )
        self.hdmi_sdr(props, bpc_before)

    def deep_colour(self):
        """Max bpc 10 at 1080p60 and 4K60, by dw-hdmi's registers: the format DEEP_COLOUR_CASES
        names, judged where the driver picks it, recorded elsewhere."""
        props = self.hdmi_props("deep colour")
        if not props or self.hdmi_registers() is None:
            print("SKIP deep colour: no HDMI connector, or no dw-hdmi register map in debugfs")
            return
        judged = dt_compatible(DEEP_COLOUR_HDMI) and "hdmi_output_format" not in props
        # the vendor 6.1 kernel takes depth and 4:2:0 from its own properties, not max bpc alone
        vendor = {k: v for k, v in VENDOR_DEEP_COLOUR.items() if k in props}
        before = {props[k][0]: props[k][1] for k in vendor}
        if vendor:
            self.drm.commit({self.hdmi_connector: {props[k][0]: v for k, v in vendor.items()}})
        mode = self.mode
        for width, want in DEEP_COLOUR_CASES:
            modes = [m for m in self.connector_modes() if m.hdisplay == width and m.vrefresh == 60]
            if not modes:
                print(f"SKIP deep colour: no {width}-wide 60 Hz mode offered")
                continue
            self.set_mode(modes[0])
            error, _, fmt, _ = self.hdmi_signal(props, None, 10)
            regs = self.hdmi_registers() or {}
            got = (fmt, regs.get(TX_INVID0, 0), regs.get(VP_PR_CD, 0))
            line = f"{width}-wide 60 Hz, max bpc 10: AVI {fmt}, TX_INVID0 {got[1]:#04x}, "
            line += f"VP_PR_CD {got[2]:#04x}"
            if judged:
                self.check(f"deep colour: {line}", not error and got == want, f"(errno {error})")
            else:
                print(f"RECORD deep colour: {line}")
        if before:
            self.drm.commit({self.hdmi_connector: before})
        self.set_mode(mode)
        self.hdmi_sdr(props, 8)

    def color_format(self):
        """Each COLOR_FORMAT_CASES format the connector offers, asked of a screen taking them all, by
        dw-hdmi's registers; "AUTO" after."""
        props = self.hdmi_props("color format")
        if not props or "color format" not in props:
            print("SKIP color format: the connector lacks the color format property")
            return
        prop, _, enum = props["color format"]
        mode = self.mode
        offered = self.drm.enums(enum)
        for (width, asked, bpc), want in COLOR_FORMAT_CASES:
            if asked not in offered:
                print(f"SKIP color format: {asked} not offered")
                continue
            modes = [m for m in self.connector_modes() if m.hdisplay == width and m.vrefresh == 60]
            if not modes:
                print(f"SKIP color format: no {width}-wide 60 Hz mode offered")
                continue
            self.set_mode(modes[0])
            refused = self.drm.commit(
                {self.hdmi_connector: {prop: self.drm.enum_value(enum, asked)}}
            )
            error, _, fmt, _ = self.hdmi_signal(props, None, bpc)
            error = refused or error
            regs = self.hdmi_registers() or {}
            got = (fmt, regs.get(VP_PR_CD, 0) >> 4, regs.get(VP_REMAP, 0) & 3)
            self.check(
                f"color format: {asked} at {width}-wide 60 Hz, max bpc {bpc}",
                not error and got == want,
                f"(AVI {got[0]}, depth {got[1]}, 4:2:2 remap {got[2]}, errno {error})",
            )
        self.drm.commit({self.hdmi_connector: {prop: self.drm.enum_value(enum, "AUTO")}})
        self.set_mode(mode)
        self.hdmi_sdr(props, 8)

    def stereo(self):
        """Each frame-packed mode a 3D screen offers: both views and the space between them as one
        frame, and the vendor InfoFrame saying frame packing, by dw-hdmi's registers."""
        if self.hdmi_registers() is None or not self.hdmi_connector:
            print("SKIP stereo: no HDMI connector or dw-hdmi register map")
            return
        self.drm.call("cap", ClientCap(capability=CAP_STEREO_3D, value=1))
        packed = [
            m
            for m in self.connector_modes()
            if m.flags & MODE_FLAG_3D_MASK == MODE_FLAG_3D_FRAME_PACKING
        ]
        if not packed:
            print("SKIP stereo: the driver offers no frame-packed mode")
            return
        mode = self.mode
        for m in packed:
            error = self.set_mode(m)
            regs = self.hdmi_registers() or {}
            lines = regs.get(FC_INVACTV1, 0) << 8 | regs.get(FC_INVACTV0, 0)
            payload = (regs.get(FC_VSDPAYLOAD0), regs.get(FC_VSDPAYLOAD1))
            want = 2 * m.vdisplay + m.vtotal - m.vdisplay
            self.check(
                f"stereo: {m.hdisplay}x{m.vdisplay}@{m.vrefresh} frame packing",
                not error and lines == want and payload == FRAME_PACKING_PAYLOAD,
                f"(errno {error}, {lines} active lines of {want}, payload {payload})",
            )
        self.set_mode(mode)

    def hdmi_audio(self):
        """Against a screen taking 8-channel LPCM: every rate, channel count and sample container the
        card offers plays in real time, the controller set to a lane per channel pair, the channel
        count and the multichannel layout past two; what it does not offer, listed."""
        card = hdmi_sound_card()
        if card is None or self.crtc is None or self.hdmi_registers() is None:
            print("SKIP hdmi audio: no HDMI sound card, mode, or dw-hdmi register map")
            return
        for rate, channels, sample in itertools.product(HDMI_RATES, HDMI_CHANNELS, LPCM_SAMPLES):
            name = f"hdmi audio: {channels} channels at {rate} Hz, {sample}"
            took, error, regs = play_reading(
                card, channels, rate, self.hdmi_registers, sample=sample
            )
            if NOT_OFFERED.search(error):
                print(f"SKIP {name}: not offered ({error.strip()})")
                continue
            got = (regs.get(AUD_CONF0, 0) & 0xF, regs.get(FC_AUDICONF0, 0) >> 4 & 7)
            got += (regs.get(FC_AUDSCONF, 0) & 1,)
            want = ((1 << math.ceil(channels / 2)) - 1, channels - 1, int(channels > 2))
            self.check(
                name,
                not error and abs(took - PLAY_SECONDS) <= PLAY_SLACK and got == want,
                f"({took:.2f} s, lanes {got[0]:#x}, CC {got[1]}, layout {got[2]}) {error}",
            )
        for channels, rate, mode in PASSTHROUGH_CASES:
            name = f"hdmi audio: IEC 61937 passthrough, {channels} channels at {rate} Hz"
            with non_audio(card):
                took, error, regs = play_reading(
                    card, channels, rate, self.hdmi_registers, sample="IEC958_SUBFRAME_LE"
                )
            if NOT_OFFERED.search(error):
                print(f"SKIP {name}: not offered ({error.strip()})")
                continue
            got = (regs.get(AUD_CONF1, 0), regs.get(AUD_CONF2, 0))
            self.check(
                name,
                not error
                and abs(took - PLAY_SECONDS) <= PLAY_SLACK
                and got == (AUD_CONF1_BPCUV, mode),
                f"({took:.2f} s, AUD_CONF1 {got[0]:#x}, AUD_CONF2 {got[1]:#x}) {error}",
            )

    def sinks(self, name, eotfs):
        """Against a synthetic screen: HDR sent for each EOTF it lists; what the box does with the rest."""
        props = self.hdmi_props(f"sinks {name}")
        if not props:
            return
        for eotf, signal in ((EOTF_PQ, "PQ"), (EOTF_HLG, "HLG")):
            error, sent, _, _ = self.hdmi_signal(props, eotf, 8)
            if eotfs >> eotf & 1:
                self.check(
                    f"sinks: a {name} screen takes {signal}",
                    not error and sent == eotf,
                    f"(errno {error}, DRM InfoFrame {'off' if sent is None else 'EOTF %d' % sent})",
                )
            else:
                print(
                    f"RECORD sinks: a {name} screen, {signal} asked: errno {error}, DRM InfoFrame "
                    f"{'off' if sent is None else 'EOTF %d' % sent}"
                )
        self.hdmi_sdr(props, 8)

    def hdr10plus(self):
        regs = self.hdmi_registers()
        if not self.hdmi_connector or regs is None:
            print(
                "SKIP hdr10plus: no connected HDMI connector, or no dw-hdmi register map in debugfs"
            )
            return
        props = self.drm.props(self.crtc, OBJ_CRTC)
        if "HDR10PLUS_VSIF" not in props:
            print("SKIP hdr10plus: the CRTC lacks HDR10PLUS_VSIF")
            return
        prop = props["HDR10PLUS_VSIF"][0]
        connector_props = self.drm.props(self.hdmi_connector, OBJ_CONNECTOR)
        bpc = connector_props["max bpc"][0]
        oui = bytes((0x8B, 0x84, 0x90))

        def sent():
            regs = self.hdmi_registers()
            if not regs[0x10B3] & 0x08:
                return None
            return (
                bytes(
                    [regs[0x1029], regs[0x1030], regs[0x1031]]
                    + [regs[0x1032 + i] for i in range(24)]
                ),
                regs[0x102A],
            )

        for name, data in (
            ("short", oui + bytes(23)),
            ("wrong OUI", bytes(3) + bytes(range(1, 25))),
        ):
            blob = self.drm.blob(data)
            error = self.drm.commit({self.crtc: {prop: blob}}, TEST_ONLY)
            self.check(f"hdr10plus: a {name} payload refused", error == 22, f"(errno {error})")
            self.drm.unblob(blob)
        for name, data in (
            ("a payload", oui + bytes(range(1, 25))),
            ("a second payload", oui + bytes(range(64, 88))),
            ("none", None),
        ):
            blob = self.drm.blob(data) if data else 0
            error = self.drm.commit({self.crtc: {prop: blob}}, 0)
            time.sleep(0.2)
            got = sent()
            # none: the slot goes back to HDMI's own VSIF, OUI 0x000c03
            ok = not error and (
                got == (data, 27) if data else got is None or got[0][:3] == bytes((3, 12, 0))
            )
            self.check(
                f"hdr10plus: {name} in place, no mode set",
                ok,
                f"(errno {error}, VSIF {'off' if got is None else got[0][:6].hex() + '..., size %d' % got[1]})",
            )
            if blob:
                self.drm.unblob(blob)
        data = oui + bytes(range(1, 25))
        blob = self.drm.blob(data)
        before = connector_props["max bpc"][1]
        error = self.drm.commit(
            {self.crtc: {prop: blob}, self.hdmi_connector: {bpc: 10 if before != 10 else 8}}
        )
        time.sleep(1)
        got = sent()
        self.check(
            "hdr10plus: kept across a mode set",
            not error and got == (data, 27),
            f"(errno {error}, VSIF {'off' if got is None else 'sent'})",
        )
        self.drm.commit({self.crtc: {prop: 0}, self.hdmi_connector: {bpc: before}})
        self.drm.unblob(blob)

    def cursor(self):
        """The CRTC's cursor plane over the desktop: a CURSOR_SIDE square shows where it is put, on
        the screen and half past each corner, the desktop beside it."""
        types = {p: self.plane_info(p)["type"] for p in self.planes}
        cursors = [p for p, t in types.items() if t == "cursor"]
        primary = next((p for p, t in types.items() if t == "primary"), None)
        capture = self.capture_buffer() if self.writeback and cursors and primary else None
        if capture is None:
            print("SKIP cursor: no cursor plane, primary plane or writeback capture")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        desktop = Buffer(self.drm, width, height, XRGB8888)
        desktop.fill_rgb(DESKTOP_RGB)
        cursor = Buffer(self.drm, CURSOR_SIDE, CURSOR_SIDE, ARGB8888)
        cursor.fill_rgb(CURSOR_RGB)
        half = CURSOR_SIDE // 2
        scale = capture.width / width
        diff = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
        for name, (x, y) in (
            ("on the screen", (width // 4, height // 4)),
            ("past the bottom right", (width - half, height - half)),
            ("past the top left", (-half, -half)),
        ):
            error = self.compose(
                [
                    (primary, desktop, (0, 0, width, height), {}),
                    (cursors[0], cursor, (x, y, CURSOR_SIDE, CURSOR_SIDE), {}),
                ],
                capture,
            )
            inside = (
                (max(x, 0) + min(x + CURSOR_SIDE, width)) // 2,
                (max(y, 0) + min(y + CURSOR_SIDE, height)) // 2,
            )
            beside = (inside[0], y - 8 if y > 8 else y + CURSOR_SIDE + 8)
            seen = [capture.pixel(int(px * scale), int(py * scale)) for px, py in (inside, beside)]
            self.check(
                f"cursor: {name}",
                not error
                and diff(seen[0], CURSOR_RGB) <= TOLERANCE
                and diff(seen[1], DESKTOP_RGB) <= TOLERANCE,
                f"(errno {error}, cursor {seen[0]}, beside {seen[1]})",
            )

    def writeback_no_modeset(self):
        """A capture joins the active CRTC, and leaves it, with no modeset: each commit made without
        ALLOW_MODESET, which the kernel refuses where it would disable and re-enable the CRTC."""
        capture = self.capture_buffer() if self.writeback and self.ui_plane else None
        if capture is None:
            print("SKIP writeback-no-modeset: no writeback capture or interface plane")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        desktop = Buffer(self.drm, width, height, XRGB8888)
        desktop.fill_rgb(DESKTOP_RGB)
        layers = [(self.ui_plane, desktop, (0, 0, width, height), {})]
        attach = self.prop(self.writeback, OBJ_CONNECTOR, "CRTC_ID")
        detached = {self.writeback: {attach: 0}}
        setup = self.compose(layers, objects=detached)
        joined = self.compose(layers, capture, flags=0)
        left = self.compose(layers, objects=detached, flags=0)
        self.check(
            "writeback-no-modeset: a capture joins and leaves the CRTC",
            not setup and not joined and not left,
            f"(errno: setup {setup}, join {joined}, leave {left})",
        )

    def cursor_over_afbc(self):
        """The cursor plane over a full-screen AFBC picture on each plane taking one, as over a
        decoder's frame in a browser, opaque and as a pointer is drawn, transparent but for a band
        through its middle: the cursor where it is put, and the picture beside it along its row,
        left and right, the quadrant's colour."""
        types = {p: self.plane_info(p)["type"] for p in self.planes}
        cursors = [p for p, t in types.items() if t == "cursor"]
        capture = self.capture_buffer() if self.writeback and cursors else None
        if capture is None:
            print("SKIP cursor-over-afbc: no cursor plane or writeback capture")
            return
        width, height = self.mode.hdisplay, self.mode.vdisplay
        opaque = Buffer(self.drm, CURSOR_SIDE, CURSOR_SIDE, ARGB8888)
        opaque.fill_rgb(CURSOR_RGB)
        banded = Buffer(self.drm, CURSOR_SIDE, CURSOR_SIDE, ARGB8888)
        banded.fill_rgb(CURSOR_RGB, alpha=0)
        third = CURSOR_SIDE // 3
        banded.fill_rgb(CURSOR_RGB, rows=range(third, CURSOR_SIDE - third))
        afbc_planes = [
            p
            for p, t in types.items()
            if t != "cursor"
            and XRGB8888 in self.plane_info(p)["formats"]
            and AFBC_16X16 in self.modifiers(self.drm.props(p, OBJ_PLANE))
        ]
        if not afbc_planes:
            print("SKIP cursor-over-afbc: no plane takes AFBC")
            return
        picture = AfbcQuadrants(self.drm, QUADRANT_RGB)
        scale = capture.width / width
        diff = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
        quadrant = lambda px, py: QUADRANT_RGB[(2 * px // width, 2 * py // height)]
        seen = lambda px, py: capture.pixel(int(px * scale), int(py * scale))
        places = (
            ("in the top left quadrant", (width // 4 - CURSOR_SIDE, height // 4)),
            ("in the bottom right quadrant", (3 * width // 4, 3 * height // 4)),
            ("at the top", (width // 4, 0)),
        )
        cursor_kinds = (("opaque", opaque), ("banded", banded))
        for plane in afbc_planes:
            for (kind, cursor), (place, (x, y)) in itertools.product(cursor_kinds, places):
                label = f"cursor-over-afbc: plane {plane}, {kind} cursor {place}"
                error = self.compose(
                    [
                        (plane, picture, (0, 0, width, height), {}),
                        (cursors[0], cursor, (x, y, CURSOR_SIDE, CURSOR_SIDE), {}),
                    ],
                    capture,
                )
                if error in REFUSED:
                    print(f"{label}: refused")
                    continue
                row = y + CURSOR_SIDE // 2
                left_end = (x // (width // 2)) * width // 2
                right_end = left_end + width // 2
                # a step clear of the quadrant's edges, where the scaled picture blends two colours
                beside = [
                    *range(x - BESIDE_STEP, left_end + BESIDE_STEP, -BESIDE_STEP),
                    *range(x + CURSOR_SIDE + BESIDE_STEP, right_end - BESIDE_STEP, BESIDE_STEP),
                ]
                samples = [(px, seen(px, row)) for px in beside]
                wrong = [
                    (px, rgb) for px, rgb in samples if diff(rgb, quadrant(px, row)) > TOLERANCE
                ]
                inside = seen(x + CURSOR_SIDE // 2, row)
                self.check(
                    label,
                    not error and diff(inside, CURSOR_RGB) <= TOLERANCE and not wrong,
                    f"(errno {error}, cursor {inside}, {len(wrong)} of {len(beside)} beside wrong"
                    f"{', first ' + str(wrong[:3]) if wrong else ''})",
                )

    def underruns(self):
        counters = glob.glob("/sys/kernel/debug/dri/*/crtc-*/underruns")
        if not counters or not self.lut_planes:
            print("SKIP underruns: no underrun counter in debugfs")
            return
        with open(counters[0]) as f:
            first = int(f.read())
        buffer = Buffer(self.drm, 256, 256, XRGB8888)
        buffer.fill_rgb((128, 128, 128))
        self.show(self.lut_planes[0], buffer, 0)
        time.sleep(3)
        with open(counters[0]) as f:
            last = int(f.read())
        self.check("underruns: none over a static picture, 3 s", last == first, f"({last - first})")


# ---- composite: display.md H12's unattended half; the picture itself needs a screen
CONNECTOR_COMPOSITE = 5
MODE_INTERLACE = 0x10
STANDARDS = {576: "PAL", 480: "NTSC"}
BARS = (
    (235, 235, 235),
    (235, 235, 16),
    (16, 235, 235),
    (16, 235, 16),
    (235, 16, 16),
    (16, 16, 235),
)
# a bar comes back as its colour when each channel stays on its side of mid-scale: the composite
# path converts to YCbCr and back, which moves saturated colours by tens of codes
MID_SCALE = 128
ENCODER_WORDS = 16
# the TV encoder's enable bit, by vendor, where its layout is known: (word, bit). Only these
# are read: on the RK3528, reading the TVE's range through /dev/mem hangs the bus
ENCODER_ENABLE = {"allwinner": (0, 0)}


class Composite:
    """Composite-1 forced on; each standard set on a CRTC that takes it, colour bars on a plane read
    back by writeback; the TV encoder's registers while on; the connector forced off after, as the
    image's command line leaves it."""

    def __init__(self, drm):
        self.drm, self.failures, self.passes = drm, 0, 0
        self.mode_set = False
        for cap in (CAP_ATOMIC, CAP_WRITEBACK):
            drm.call("cap", ClientCap(capability=cap, value=1))
        res = drm.call("res", CardRes())
        crtcs, connectors = drm.ids(res.count_crtcs), drm.ids(res.count_connectors)
        drm.call(
            "res",
            CardRes(
                crtcs=ctypes.addressof(crtcs),
                connectors=ctypes.addressof(connectors),
                count_crtcs=res.count_crtcs,
                count_connectors=res.count_connectors,
            ),
        )
        self.crtcs = list(crtcs[: res.count_crtcs])
        self.connector = self.writeback = None
        for i in range(res.count_connectors):
            c = drm.call("connector", Connector(connector_id=connectors[i]))
            if c.connector_type == CONNECTOR_COMPOSITE:
                self.connector = c.connector_id
            if c.connector_type == CONNECTOR_WRITEBACK:
                self.writeback = c.connector_id
        pr = drm.call("planes", PlaneRes())
        ids = drm.ids(pr.count_planes)
        drm.call("planes", PlaneRes(planes=ctypes.addressof(ids), count_planes=pr.count_planes))
        self.planes = [drm.call("plane", Plane(plane_id=ids[i])) for i in range(pr.count_planes)]
        self.encoders = {}  # each standard's encoder registers

    def check(self, name, ok, detail=""):
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())
        self.passes += ok
        self.failures += not ok

    def prop(self, obj, kind, name):
        return self.drm.props(obj, kind)[name][0]

    def modes(self):
        c = self.drm.call("connector", Connector(connector_id=self.connector))
        modes = (ModeInfo * max(c.count_modes, 1))()
        self.drm.call(
            "connector",
            Connector(
                connector_id=self.connector,
                count_modes=c.count_modes,
                modes=ctypes.addressof(modes),
            ),
        )
        return list(modes[: c.count_modes])

    def changes(self, crtc, mode, plane, bars, capture, fence):
        """The connector on crtc at mode, bars full screen on plane, and the writeback."""
        width, height = mode.hdisplay, mode.vdisplay
        plane_props = self.drm.props(plane, OBJ_PLANE)
        values = {
            "FB_ID": bars.fb,
            "CRTC_ID": crtc,
            "SRC_X": 0,
            "SRC_Y": 0,
            "SRC_W": width << 16,
            "SRC_H": height << 16,
            "CRTC_X": 0,
            "CRTC_Y": 0,
            "CRTC_W": width,
            "CRTC_H": height,
        }
        changes = {
            crtc: {
                self.prop(crtc, OBJ_CRTC, "MODE_ID"): self.drm.blob(bytes(mode)),
                self.prop(crtc, OBJ_CRTC, "ACTIVE"): 1,
            },
            self.connector: {self.prop(self.connector, OBJ_CONNECTOR, "CRTC_ID"): crtc},
            plane: {plane_props[k][0]: v for k, v in values.items()},
        }
        tv_mode = self.drm.props(self.connector, OBJ_CONNECTOR).get("TV mode")
        if tv_mode is not None:  # the standard is the connector's property, not the mode's size
            standard = STANDARDS[mode.vdisplay]
            changes[self.connector][tv_mode[0]] = self.drm.enum_value(tv_mode[2], standard)
        if capture is not None:
            changes[self.writeback] = {
                self.prop(self.writeback, OBJ_CONNECTOR, "CRTC_ID"): crtc,
                self.prop(self.writeback, OBJ_CONNECTOR, "WRITEBACK_FB_ID"): capture.fb,
                self.prop(
                    self.writeback, OBJ_CONNECTOR, "WRITEBACK_OUT_FENCE_PTR"
                ): ctypes.addressof(fence),
            }
        return changes

    def placement(self, mode, bars):
        """The first CRTC and plane the driver takes the connector on, at mode."""
        for index, crtc in enumerate(self.crtcs):
            for plane in self.planes:
                if not plane.possible_crtcs & 1 << index:
                    continue
                changes = self.changes(crtc, mode, plane.plane_id, bars, None, None)
                if not self.drm.commit(changes, TEST_ONLY | ALLOW_MODESET):
                    return crtc, plane.plane_id
        return None

    def standard(self, mode):
        name = STANDARDS.get(mode.vdisplay, f"{mode.hdisplay}x{mode.vdisplay}")
        width, height = mode.hdisplay, mode.vdisplay
        bars = Buffer(self.drm, width, height, XRGB8888)
        side = width // len(BARS)
        for y in range(height):
            row = b"".join(
                struct.pack("<I", 255 << 24 | r << 16 | g << 8 | b) * side for r, g, b in BARS
            )
            bars.map[y * bars.pitch : y * bars.pitch + len(row)] = row
        placed = self.placement(mode, bars)
        if placed is None:
            self.check(f"composite {name}", False, "no CRTC and plane take it")
            return
        crtc, plane = placed
        interlaced = "interlaced" if mode.flags & MODE_INTERLACE else "progressive"
        self.check(f"composite {name}", True, f"{width}x{height} {interlaced} on CRTC {crtc}")
        capture, error, ready = None, 0, False
        start = time.monotonic()
        lines = height // 2 if mode.flags & MODE_INTERLACE else height  # writeback takes a field
        for fourcc, scale in ((XRGB8888, 1), (ARGB8888, 1), (NV12, 1), (XRGB8888, 2), (NV12, 2)):
            if self.writeback is None:
                break
            capture = Buffer(self.drm, width // scale, lines // scale, fourcc, unpadded=True)
            fence = ctypes.c_int32(-1)
            error = self.drm.commit(
                self.changes(crtc, mode, plane, bars, capture, fence), ALLOW_MODESET
            )
            if not error:
                ready = bool(select.select([fence.value], [], [], 2)[0])
                os.close(fence.value)
                break
        if self.writeback is None or error:
            error = self.drm.commit(
                self.changes(crtc, mode, plane, bars, None, None), ALLOW_MODESET
            )
            capture = None
        if error:  # the test commit placed it; the real one must take too
            self.check(f"composite {name} mode set", False, f"the commit failed, error {error}")
        else:
            self.mode_set = True
            print(f"RECORD composite {name} mode set: {(time.monotonic() - start) * 1000:.0f} ms")
        encoder = encoder_registers() if not error else None  # only while the driver powers it
        if self.writeback is None:
            print(f"SKIP composite {name} writeback: no writeback connector")
        elif capture is None:
            self.check(f"composite {name} writeback", False, "every capture format refused")
        else:
            scale = width // capture.width
            seen = [
                capture.pixel((side * i + side // 2) // scale, capture.height // 2)
                for i in range(len(BARS))
            ]
            kept = all(
                (a > MID_SCALE) == (b > MID_SCALE)
                for got, want in zip(seen, BARS)
                for a, b in zip(got, want)
            )
            detail = f"colour bars {'kept' if kept else 'LOST'}, {capture.width}x{capture.height}"
            self.check(
                f"composite {name} writeback",
                ready and kept,
                detail if ready else "no frame in 2 s",
            )
            print(f"RECORD composite {name} writeback bars: {seen}")
        # the CRTC off whole, the writeback with it: left enabled with the writeback alone, every
        # later commit moving the writeback is refused
        off = {
            crtc: {
                self.prop(crtc, OBJ_CRTC, "ACTIVE"): 0,
                self.prop(crtc, OBJ_CRTC, "MODE_ID"): 0,
            },
            self.connector: {self.prop(self.connector, OBJ_CONNECTOR, "CRTC_ID"): 0},
            plane: {
                self.prop(plane, OBJ_PLANE, "FB_ID"): 0,
                self.prop(plane, OBJ_PLANE, "CRTC_ID"): 0,
            },
        }
        if self.writeback is not None:
            off[self.writeback] = {self.prop(self.writeback, OBJ_CONNECTOR, "CRTC_ID"): 0}
        self.drm.commit(off, ALLOW_MODESET)
        if encoder is None:
            print(f"SKIP composite {name} encoder: no TV encoder node, or the output never came on")
            return
        vendor, words = encoder
        if words is None:
            print(
                f"UNTESTED composite {name} encoder: {vendor}'s TVE registers are not read safely"
            )
            return
        self.encoders[name] = words
        print(f"RECORD composite {name} encoder: {' '.join(f'{w:08x}' for w in words)}")
        if vendor in ENCODER_ENABLE:
            word, bit = ENCODER_ENABLE[vendor]
            self.check(f"composite {name} encoder", bool(words[word] >> bit & 1), "enabled")

    def detach_writeback(self):
        """The writeback connector off every CRTC: left bound, the driver refuses the next mode set."""
        if self.writeback is not None:
            self.drm.commit(
                {self.writeback: {self.prop(self.writeback, OBJ_CONNECTOR, "CRTC_ID"): 0}},
                ALLOW_MODESET,
            )

    def run(self):
        if self.connector is None:
            print("SKIP composite: no composite connector")
            return
        self.detach_writeback()
        status = next(iter(glob.glob("/sys/class/drm/card*-Composite-*/status")), None)
        if status:
            Path(status).write_text("on")
        try:
            offered = {
                STANDARDS.get(m.vdisplay): m for m in self.modes() if m.vdisplay in STANDARDS
            }
            self.check("composite modes", bool(offered), " ".join(sorted(k for k in offered if k)))
            for mode in offered.values():
                self.standard(mode)
            if len(self.encoders) > 1:
                programs = {tuple(words) for words in self.encoders.values()}
                self.check(
                    "composite standards",
                    len(programs) == len(self.encoders),
                    "each programs the encoder its own way",
                )
        finally:
            if status:
                Path(status).write_text("off")


def dt_compatible(name):
    """Whether a device tree node is compatible with name."""
    return any(
        name in Path(c).read_bytes().split(b"\0")
        for c in glob.glob("/proc/device-tree/**/compatible", recursive=True)
    )


def encoder_registers():
    """The TV encoder's vendor and first registers, as the tree places it; None without one. Read
    only while the output is on: a block whose power domain is off can stall the bus."""
    for compatible in glob.glob("/proc/device-tree/**/compatible", recursive=True):
        names = Path(compatible).read_bytes().split(b"\0")
        found = [n for n in names if b"tv-encoder" in n or n.endswith(b"-tve")]
        if not found:
            continue
        vendor = found[0].decode().split(",")[0]
        if vendor not in ENCODER_ENABLE:
            return vendor, None
        node = Path(compatible).parent
        cells = int.from_bytes((node.parent / "#address-cells").read_bytes(), "big")
        address = int.from_bytes((node / "reg").read_bytes()[: cells * 4], "big")
        fd = os.open("/dev/mem", os.O_RDONLY | os.O_SYNC)
        try:
            page = address & ~0xFFF
            m = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ, offset=page)
            words = struct.unpack_from(f"<{ENCODER_WORDS}I", m, address - page)
            m.close()
        finally:
            os.close(fd)
        return vendor, words
    return None


def hdmi_writeback_available():
    with hdr_sink(hdr_edid()) as synthetic:
        if not synthetic:
            return False
        box = Box()
        try:
            return bool(box.crtc and box.writeback and box.planes and box.capture_buffer())
        finally:
            os.close(box.drm.fd)


def run_composite():
    composite = Composite(Drm(display_card()))
    try:
        composite.run()
    finally:
        os.close(composite.drm.fd)
    return composite


def main(sinks, ladder):
    """HDMI checks and sink variations, then composite and the return to HDMI."""
    with hdr_sink() as synthetic:
        box = run(synthetic)
    if box is None:
        composite = run_composite()
        print(f"{composite.passes} passed, {composite.failures} failed")
        return 1 if composite.failures else 0 if composite.passes else 77

    def rating(sink_box):
        sink_box.video_plane, sink_box.ui_plane = box.video_plane, box.ui_plane
        sink_box.ui_planes = box.ui_planes
        sink_box.rating()

    if ladder:
        against(box, hdr_edid(ladder=True), rating)
    for name in sinks:
        eotfs = SINKS[name]
        if not against(box, hdr_edid(eotfs), lambda b: b.sinks(name, eotfs)):
            break
    for check, edid in OWN_SCREEN_CHECKS.items():
        if ladder or check != "writeback_ladder":
            against(box, edid(), getattr(Box, check))
    hdmi_before = hdmi_writeback_available()
    composite = run_composite()
    box.passes += composite.passes
    box.failures += composite.failures
    if hdmi_before and composite.mode_set:
        box.check("HDMI writeback after composite", hdmi_writeback_available())
    else:
        print("SKIP HDMI writeback after composite: baseline capture or composite mode unavailable")
    print(f"{box.passes} passed, {box.failures} failed")
    return 1 if box.failures else 0 if box.passes else 77


# checks each run against a screen of its own, as the EDID that screen sends
OWN_SCREEN_CHECKS = {
    "writeback_ladder": lambda: hdr_edid(ladder=True),
    "hdmi_audio": lambda: hdr_edid(SINKS["SDR"], surround=True),
    "deep_colour": lambda: hdr_edid(ladder=True, y420=True),
    "color_format": lambda: hdr_edid(SINKS["SDR"], ladder=True, y420=True, ycc=True),
    "stereo": lambda: hdr_edid(SINKS["SDR"], ladder=True, stereo=True),
}


def against(box, edid, check):
    """check(a Box) against the synthetic screen edid, its results added to box's; False where the
    kernel takes no EDID override."""
    with hdr_sink(edid) as synthetic:
        if not synthetic:
            return False
        sink_box = Box()
        sink_box.synthetic_sink = True
        try:
            check(sink_box)
        finally:
            os.close(sink_box.drm.fd)
        box.passes += sink_box.passes
        box.failures += sink_box.failures
        return True


def run(synthetic_sink, only=None):
    box = Box()
    box.synthetic_sink = synthetic_sink
    if box.crtc is None:
        print("SKIP: no active CRTC")
        return None
    print(
        f"CRTC {box.crtc} {box.mode.hdisplay}x{box.mode.vdisplay}, LUT planes {box.lut_planes}, writeback {box.writeback}"
    )
    box.planes_record()
    if only is not None:
        for check in only:
            getattr(box, check)()
        os.close(box.drm.fd)
        return box
    box.gamma()  # first: a gamma table set must leave every plane check after it passing
    box.compose_check()
    box.blend_check()
    box.planes_all()
    box.writeback_formats()
    box.writeback_scale()
    box.rotation()
    box.plane_layouts()
    box.afbc_video()
    box.writeback_stream()
    box.writeback_order()
    box.writeback_order_flipped()
    box.writeback_self_timed()
    box.writeback_unpacked()
    box.writeback_range()
    box.writeback_no_modeset()
    box.regions()
    box.lut()
    box.sdr2hdr()
    box.colorop()
    box.scope()
    box.pacing()
    box.hdmi()
    box.hdr10plus()
    box.cursor()
    box.cursor_over_afbc()
    box.underruns()
    box.record_maps()
    os.close(box.drm.fd)
    return box


def composite_only():
    """The composite check alone, for the default profile."""
    composite = run_composite()
    return 1 if composite.failures else 0 if composite.passes else 77


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="the display, unattended")
    parser.add_argument("--sinks", default=",".join(SINKS), help=f"of {', '.join(SINKS)}")
    parser.add_argument("--no-ladder", action="store_true", help="skip the rating's mode ladder")
    parser.add_argument(
        "--only", default="", help="Box checks alone, comma-separated, as afbc_video"
    )
    with display_free():
        if sys.argv[1:] == ["composite"]:
            sys.exit(composite_only())
        args = parser.parse_args()
        if args.only:
            only = args.only.split(",")
            with hdr_sink() as synthetic:
                box = run(synthetic, [c for c in only if c not in OWN_SCREEN_CHECKS])
            for check in (c for c in only if c in OWN_SCREEN_CHECKS):
                if box is not None:
                    against(box, OWN_SCREEN_CHECKS[check](), getattr(Box, check))
            sys.exit(1 if box is None or box.failures else 0)
        sys.exit(main(args.sinks.split(","), not args.no_ladder))
