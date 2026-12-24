#!/usr/bin/env python3
"""Whether the GPU's driver imports the layouts it says it takes, and refuses to draw a compressed one.

On the box, after gpu.py sent it there:  layouts.py [<render node>]

For NV12 and P010 in each layout: GBM's word, a real import for scan-out, and what GL says to the same
buffer as a texture. tvb-va-driver asks GBM the first and Chromium does the second: where they differ,
its GPU process dies. Needs no screen. Exit 1 where they do, or where a compressed picture is drawn.
"""

from __future__ import annotations

import ctypes as C
import fcntl
import os
import struct
import sys
from pathlib import Path

HEAP = Path("/dev/dma_heap/system")
HEAP_ALLOC = 0xC0184800
WIDTH, HEIGHT, SIZE = 64, 64, 1 << 20
# bytes a sample, and tvb-va-driver's pitch of an AFBC picture this wide
FORMATS = {"NV12": (1, 96), "P010": (2, 120)}
ARM_AFBC, SPLIT, SPARSE, YTR, TILED, SC = 0x08 << 56, 1 << 5, 1 << 6, 1 << 4, 1 << 8, 1 << 9
ARM_AFBC_MASK = 0xFFF << 52  # the vendor, and which of its kinds
BLOCK_16, BLOCK_32 = 1, 2
LAYOUTS = {
    "linear": 0,
    "AFBC sparse": ARM_AFBC | BLOCK_16 | SPARSE,
    "AFBC sparse split": ARM_AFBC | BLOCK_16 | SPARSE | SPLIT,
    "AFBC sparse YTR": ARM_AFBC | BLOCK_16 | SPARSE | YTR,
    "AFBC 32x8 split": ARM_AFBC | BLOCK_32 | SPARSE | SPLIT,
    "AFBC tiled": ARM_AFBC | BLOCK_16 | SPARSE | TILED | SC,
    "Arm u-interleaved": 0x08 << 56 | 1 << 52 | 1,
    "Arm AFRC": 0x08 << 56 | 2 << 52 | 1,
    "Mediatek tiled": 0x0A << 56 | 1,
    "Vivante tiled": 0x06 << 56 | 1,
}
SCANOUT = 1
IMPORT_FD_MODIFIER = 0x5504
EGL_PLATFORM_GBM, EGL_LINUX_DMA_BUF, EGL_NONE = 0x31D7, 0x3270, 0x3038
EGL_WIDTH, EGL_HEIGHT, EGL_FOURCC = 0x3057, 0x3056, 0x3271
PLANE_ATTRIBUTES = (
    (0x3272, 0x3273, 0x3274, 0x3443, 0x3444),
    (0x3275, 0x3276, 0x3277, 0x3445, 0x3446),
)
EGL_ES_API, EGL_CONTEXT_VERSION = 0x30A0, 0x3098
GL_TEXTURE_EXTERNAL = 0x8D65
GL_RENDERER = 0x1F01
RENDER_NODE = "/dev/dri/va"


class Picture(C.Structure):
    _fields_ = [
        ("width", C.c_uint32),
        ("height", C.c_uint32),
        ("format", C.c_uint32),
        ("num_fds", C.c_uint32),
        ("fds", C.c_int * 4),
        ("strides", C.c_int * 4),
        ("offsets", C.c_int * 4),
        ("modifier", C.c_uint64),
    ]


def functions(library: str, returns: dict[str, type | None]) -> C.CDLL:
    lib = C.CDLL(library)
    for name, kind in returns.items():
        getattr(lib, name).restype = kind
    return lib


def picture_memory() -> int:
    if not HEAP.exists():
        fd = os.memfd_create("picture")
        os.ftruncate(fd, SIZE)
        return fd
    with HEAP.open("rb") as heap:
        got = fcntl.ioctl(
            heap, HEAP_ALLOC, struct.pack("QIIQ", SIZE, 0, os.O_RDWR | os.O_CLOEXEC, 0)
        )
    return struct.unpack("QIIQ", got)[1]


class Gpu:
    """GBM, EGL and GLES 2 on one render node."""

    def __init__(self, node: str) -> None:
        self.gbm = functions(
            "libgbm.so.1", {"gbm_create_device": C.c_void_p, "gbm_bo_import": C.c_void_p}
        )
        self.gles = functions("libGLESv2.so.2", {"glGetError": C.c_uint, "glGetString": C.c_char_p})
        egl = functions(
            "libEGL.so.1",
            {
                "eglGetProcAddress": C.c_void_p,
                "eglGetPlatformDisplay": C.c_void_p,
                "eglCreateContext": C.c_void_p,
            },
        )
        pointer = C.c_void_p
        self.create_image = C.CFUNCTYPE(pointer, pointer, pointer, C.c_uint, pointer, pointer)(
            egl.eglGetProcAddress(b"eglCreateImageKHR")
        )
        self.destroy_image = C.CFUNCTYPE(C.c_uint, pointer, pointer)(
            egl.eglGetProcAddress(b"eglDestroyImageKHR")
        )
        self.image_to_texture = C.CFUNCTYPE(None, C.c_uint, pointer)(
            egl.eglGetProcAddress(b"glEGLImageTargetTexture2DOES")
        )
        self.device = pointer(self.gbm.gbm_create_device(os.open(node, os.O_RDWR | os.O_CLOEXEC)))
        self.display = pointer(egl.eglGetPlatformDisplay(EGL_PLATFORM_GBM, self.device, None))
        if not egl.eglInitialize(self.display, None, None) or not egl.eglBindAPI(EGL_ES_API):
            sys.exit(f"no EGL on {node}")
        version = (C.c_int32 * 3)(EGL_CONTEXT_VERSION, 2, EGL_NONE)
        context = pointer(egl.eglCreateContext(self.display, None, None, version))
        if not egl.eglMakeCurrent(self.display, None, None, context):
            sys.exit(f"no context: {egl.eglGetError():#x}")
        texture = C.c_uint()
        self.gles.glGenTextures(1, C.byref(texture))
        self.gles.glBindTexture(GL_TEXTURE_EXTERNAL, texture)
        self.name = (self.gles.glGetString(GL_RENDERER) or b"?").decode()

    def says(self, fourcc: int, modifier: int) -> bool:
        """As tvb-va-driver asks: a GPU may import a compressed picture for a plane that it cannot draw."""
        use = SCANOUT if modifier & ARM_AFBC_MASK == ARM_AFBC else 0
        listed = self.gbm.gbm_device_is_format_supported(self.device, fourcc, use)
        planes = self.gbm.gbm_device_get_format_modifier_plane_count(
            self.device, fourcc, C.c_uint64(modifier)
        )
        return bool(listed) and planes > 0

    def imports(self, fourcc: int, fd: int, stride: int, modifier: int) -> bool:
        picture = Picture(WIDTH, HEIGHT, fourcc, 2, modifier=modifier)
        for plane in range(2):
            picture.fds[plane], picture.strides[plane] = fd, stride
            picture.offsets[plane] = plane * stride * HEIGHT
        buffer = self.gbm.gbm_bo_import(self.device, IMPORT_FD_MODIFIER, C.byref(picture), SCANOUT)
        if buffer:
            self.gbm.gbm_bo_destroy(C.c_void_p(buffer))
        return bool(buffer)

    def draws(self, fourcc: int, fd: int, stride: int, modifier: int) -> bool:
        """Whether GL takes the picture as an external texture."""
        attributes = [EGL_WIDTH, WIDTH, EGL_HEIGHT, HEIGHT, EGL_FOURCC, fourcc]
        for plane, names in enumerate(PLANE_ATTRIBUTES):
            values = (fd, plane * stride * HEIGHT, stride, modifier & 0xFFFFFFFF, modifier >> 32)
            attributes += [n for pair in zip(names, values) for n in pair]
        ints = [C.c_int32(n).value for n in [*attributes, EGL_NONE]]
        array = (C.c_int32 * len(ints))(*ints)
        image = self.create_image(self.display, None, EGL_LINUX_DMA_BUF, None, array)
        if not image:
            return False
        self.gles.glGetError()
        self.image_to_texture(GL_TEXTURE_EXTERNAL, image)
        error = self.gles.glGetError()
        self.destroy_image(self.display, image)
        return not error


def main() -> int:
    node = sys.argv[1] if len(sys.argv) > 1 else RENDER_NODE
    gpu, memory, wrong = Gpu(node), picture_memory(), 0
    print(node, gpu.name)
    for name, (sample, afbc_pitch) in FORMATS.items():
        fourcc = int.from_bytes(name.encode(), "little")
        for layout, modifier in LAYOUTS.items():
            compressed = layout.startswith("AFBC")
            stride = afbc_pitch if compressed else WIDTH * sample
            said = gpu.says(fourcc, modifier)
            imported = gpu.imports(fourcc, memory, stride, modifier)
            drawn = gpu.draws(fourcc, memory, stride, modifier)
            bad = said != imported or (compressed and drawn)
            wrong += bad
            print(
                f"{'FAIL' if bad else 'pass'} {name} {layout}: said to be {'taken' if said else 'refused'}, "
                f"{'imported' if imported else 'not imported'}, {'drawn' if drawn else 'not drawn'}"
            )
    return int(wrong > 0)


if __name__ == "__main__":
    sys.exit(main())
