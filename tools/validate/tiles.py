#!/usr/bin/env python3
"""A render target the GPU's whole tiles overrun: on the box, as root.

    python3 tiles.py

The display card's dumb buffers hold exactly the rows asked for. For each size, one is imported on
the GPU as a render target, a zeroed one after it, and the first is cleared to a marker colour. A
size whose rows end inside a 16-row tile passes when nothing of the marker reaches the neighbour:
the target refused, or its writes kept to its own buffer. Prints, per size, whether EGL took the
target and how many marker words landed next door. Exit 0 all passed, 1 a failure, 77 no GPU.
"""

import ctypes
import mmap
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import display  # noqa: E402

# a page-rounded 721-row buffer falls 15 rows short of its last tile; 720 is whole tiles; 1080 is
# a screen's height, 8 rows short
SIZES = ((1280, 721), (1280, 720), (1920, 1080))
BYTES_PER_PIXEL = 4
MARKER = (0x12, 0x34, 0x56)
MARKER_WORD = 0x123456  # XRGB8888's low three bytes, as the marker clears them
RGB_MASK = 0xFFFFFF
DRM_FORMAT_XRGB8888 = display.XRGB8888
EGL_PLATFORM_GBM_KHR, EGL_OPENGL_ES_API, EGL_NONE = 0x31D7, 0x30A0, 0x3038
EGL_LINUX_DMA_BUF_EXT, EGL_LINUX_DRM_FOURCC_EXT = 0x3270, 0x3271
EGL_DMA_BUF_PLANE0_FD_EXT, EGL_DMA_BUF_PLANE0_OFFSET_EXT, EGL_DMA_BUF_PLANE0_PITCH_EXT = (
    0x3272,
    0x3273,
    0x3274,
)
EGL_WIDTH, EGL_HEIGHT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT = 0x3057, 0x3056, 0x3040, 4
CONTEXT = [0x3098, 2, EGL_NONE]
GL_RENDERBUFFER, GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0 = 0x8D41, 0x8D40, 0x8CE0
GL_FRAMEBUFFER_COMPLETE, GL_COLOR_BUFFER_BIT = 0x8CD5, 0x4000
PRIME_FLAGS = 0o2000000 | 0o2  # O_CLOEXEC | O_RDWR
TILE_ROWS = 16


def marker_words(data):
    """The XRGB8888 pixels in data that are the marker, whatever their X byte."""
    words = memoryview(data).cast("I")
    count = sum(1 for w in words if w & RGB_MASK == MARKER_WORD)
    words.release()
    return count


def render_node():
    nodes = sorted(Path("/dev/dri").glob("renderD*"))
    return str(nodes[0]) if nodes else None


class Gles:
    """A GLES2 context on the GPU's render node, with no surface: it draws into imported buffers."""

    def __init__(self, node):
        self.fd = os.open(node, os.O_RDWR)
        gbm, self.egl = ctypes.CDLL("libgbm.so.1"), ctypes.CDLL("libEGL.so.1")
        self.gl = ctypes.CDLL("libGLESv2.so.2")
        gbm.gbm_create_device.restype = ctypes.c_void_p
        for f in ("eglGetPlatformDisplay", "eglCreateContext", "eglGetProcAddress"):
            getattr(self.egl, f).restype = ctypes.c_void_p
        device = gbm.gbm_create_device(self.fd)
        self.dpy = ctypes.c_void_p(
            self.egl.eglGetPlatformDisplay(EGL_PLATFORM_GBM_KHR, ctypes.c_void_p(device), None)
        )
        self.egl.eglInitialize(self.dpy, None, None)
        self.egl.eglBindAPI(EGL_OPENGL_ES_API)
        config, n = ctypes.c_void_p(), ctypes.c_int()
        wanted = (ctypes.c_int * 3)(EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT, EGL_NONE)
        self.egl.eglChooseConfig(self.dpy, wanted, ctypes.byref(config), 1, ctypes.byref(n))
        context = self.egl.eglCreateContext(self.dpy, config, None, (ctypes.c_int * 3)(*CONTEXT))
        self.egl.eglMakeCurrent(self.dpy, None, None, ctypes.c_void_p(context))
        self.create_image = self.function(
            b"eglCreateImageKHR",
            ctypes.c_void_p,
            [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p],
        )
        self.renderbuffer_storage = self.function(
            b"glEGLImageTargetRenderbufferStorageOES", None, [ctypes.c_uint, ctypes.c_void_p]
        )

    def function(self, name, restype, argtypes):
        address = self.egl.eglGetProcAddress(name)
        return ctypes.CFUNCTYPE(restype, *argtypes)(address)

    def image(self, fd, width, height, pitch):
        attributes = [EGL_WIDTH, width, EGL_HEIGHT, height]
        attributes += [EGL_LINUX_DRM_FOURCC_EXT, DRM_FORMAT_XRGB8888, EGL_DMA_BUF_PLANE0_FD_EXT, fd]
        attributes += [EGL_DMA_BUF_PLANE0_OFFSET_EXT, 0, EGL_DMA_BUF_PLANE0_PITCH_EXT, pitch]
        attributes.append(EGL_NONE)
        array = (ctypes.c_int * len(attributes))(*attributes)
        return self.create_image(self.dpy, None, EGL_LINUX_DMA_BUF_EXT, None, array)

    def clear(self, image):
        """The image cleared to the marker as a render target: the framebuffer's status."""
        gl, name = self.gl, ctypes.c_uint()
        gl.glGenRenderbuffers(1, ctypes.byref(name))
        gl.glBindRenderbuffer(GL_RENDERBUFFER, name)
        self.renderbuffer_storage(GL_RENDERBUFFER, image)
        framebuffer = ctypes.c_uint()
        gl.glGenFramebuffers(1, ctypes.byref(framebuffer))
        gl.glBindFramebuffer(GL_FRAMEBUFFER, framebuffer)
        gl.glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, name)
        status = gl.glCheckFramebufferStatus(GL_FRAMEBUFFER)
        gl.glClearColor(*(ctypes.c_float(c / 255) for c in MARKER), ctypes.c_float(1))
        gl.glClear(GL_COLOR_BUFFER_BIT)
        gl.glFinish()
        return status


class Dumb:
    """A display card's dumb buffer, exported as a dma-buf, mapped for reading."""

    def __init__(self, drm, width, height):
        self.drm = drm
        created = drm.call("dumb", display.CreateDumb(width=width, height=height, bpp=32))
        self.handle, self.pitch, self.size = created.handle, created.pitch, created.size
        prime = drm.call("prime", display.PrimeHandle(handle=self.handle, flags=PRIME_FLAGS))
        self.fd = prime.fd

    def markers(self):
        offset = self.drm.call("map", display.MapDumb(handle=self.handle)).offset
        with mmap.mmap(self.drm.fd, self.size, mmap.MAP_SHARED, mmap.PROT_READ, offset=offset) as m:
            view = memoryview(m)
            count = marker_words(view)
            view.release()
        return count

    def close(self):
        os.close(self.fd)
        self.drm.call("destroy-dumb", display.DestroyDumb(handle=self.handle))


def check(drm, gles, width, height):
    target, neighbour = Dumb(drm, width, height), Dumb(drm, width, height)
    try:
        image = gles.image(target.fd, width, height, target.pitch)
        gles.image(neighbour.fd, width, height, neighbour.pitch)
        tile_rows = -(-height // TILE_ROWS) * TILE_ROWS
        found = f"buffer {target.size} bytes, {tile_rows} rows of tiles {target.pitch * tile_rows}"
        if not image:
            return True, f"{found}; the import refused"
        status = gles.clear(image)
        landed = neighbour.markers()
        complete = "complete" if status == GL_FRAMEBUFFER_COMPLETE else f"status {status:#x}"
        return landed == 0, f"{found}; taken, {complete}, {landed} marker words next door"
    finally:
        target.close()
        neighbour.close()


def main():
    node = render_node()
    if node is None:
        print("SKIP tiles: no GPU render node")
        return 77
    drm, gles = display.Drm(display.display_card()), Gles(node)
    failed = False
    for width, height in SIZES:
        passed, found = check(drm, gles, width, height)
        print(f"{'PASS' if passed else 'FAIL'} tiles.{width}x{height}: {found}")
        failed |= not passed
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
