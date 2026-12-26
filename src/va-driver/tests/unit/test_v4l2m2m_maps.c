/* backend_v4l2m2m.c's counted CAPTURE mapping: a picture read after its session closed, and after
 * a size change, finds its mapping alive — the last to let go munmaps it. The device is a fake:
 * the ioctl surface is wrapped at link time, and the paths under test are the backend's own. */
#define _GNU_SOURCE
#include <errno.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#include <linux/videodev2.h>

#include "../../src/driver.h"
#include "../../src/pixels.h"
#include "unit.h"

#define WIDTH 64
#define HEIGHT 64
#define LUMA_BYTES (WIDTH * HEIGHT)
#define CHROMA_BYTES (WIDTH * HEIGHT / 2)
/* one buffer's window of the fake device's memory, page-aligned as mmap's offsets must be */
#define WINDOW 8192
/* where the fake device's next QUERYBUF puts its buffer memory: it moves per query, as a device's
 * new allocation does not land on the address the freed one held */
static unsigned long next_offset;

static void fill_format(struct v4l2_format *f, enum v4l2_buf_type type)
{
    *f = (struct v4l2_format){ .type = type };
    f->fmt.pix_mp = (struct v4l2_pix_format_mplane){
        .pixelformat = V4L2_PIX_FMT_NV12M, .width = WIDTH, .height = HEIGHT, .num_planes = 2,
    };
    f->fmt.pix_mp.plane_fmt[0] =
        (struct v4l2_plane_pix_format){ .bytesperline = WIDTH, .sizeimage = LUMA_BYTES };
    f->fmt.pix_mp.plane_fmt[1] =
        (struct v4l2_plane_pix_format){ .bytesperline = WIDTH, .sizeimage = CHROMA_BYTES };
}

int __wrap_ioctl(int fd, unsigned long request, ...)
{
    (void)fd;
    va_list args;
    va_start(args, request);
    void *arg = va_arg(args, void *);
    va_end(args);
    switch (request) {
    case VIDIOC_REQBUFS:
        return 0;
    case VIDIOC_QUERYBUF: {
        struct v4l2_buffer *b = arg;
        if (b->type != V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE)
            break;
        b->length = 2;
        b->m.planes[0] =
            (struct v4l2_plane){ .length = LUMA_BYTES, .m.mem_offset = next_offset };
        b->m.planes[1] = (struct v4l2_plane){
            .length = CHROMA_BYTES, .m.mem_offset = next_offset + LUMA_BYTES,
        };
        next_offset += WINDOW;
        return 0;
    }
    case VIDIOC_EXPBUF: {
        struct v4l2_exportbuffer *e = arg;
        e->fd = memfd_create("fake-export", 0);
        return e->fd < 0 ? -errno : 0;
    }
    case VIDIOC_G_FMT:
        fill_format(arg, V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE);
        return 0;
    case VIDIOC_S_FMT:
        return 0;
    case VIDIOC_G_CTRL:
        ((struct v4l2_control *)arg)->value = 2;
        return 0;
    case VIDIOC_QBUF:
    case VIDIOC_DQBUF:
    case VIDIOC_STREAMON:
    case VIDIOC_STREAMOFF:
    case VIDIOC_S_SELECTION:
        return 0;
    }
    errno = ENOTTY;
    return -1;
}

#include "../../src/backend_v4l2m2m.c" /* the statics under test */

static void *xchecked(void *p)
{
    if (!p)
        exit(2);
    return p;
}

/* a decoder as m2m_decoder_open leaves it: the session's hold on refs, CAPTURE mapped and
 * streaming, its format the fake device answers G_FMT with */
static struct m2m *fake_decoder(void)
{
    struct m2m *m = xchecked(calloc(1, sizeof(*m)));
    m->fd = memfd_create("fake-v4l2", 0);
    if (m->fd < 0 || ftruncate(m->fd, 256 * 1024) < 0)
        exit(2);
    next_offset = 0;
    m->mplane = true;
    m->refs = 1;
    m->capture.type = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
    m->output.type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
    fill_format(&m->capture.format, m->capture.type);
    if (setup_queue(m, &m->capture, 4, true) < 0 || stream(m->fd, &m->capture, true) < 0)
        exit(2);
    return m;
}

static void luma_pattern(uint8_t *plane)
{
    for (unsigned r = 0; r < HEIGHT; r++)
        for (unsigned c = 0; c < WIDTH; c++)
            plane[r * WIDTH + c] = (uint8_t)(r * 4 + c);
}

static void chroma_pattern(uint8_t *plane)
{
    for (unsigned r = 0; r < HEIGHT / 2; r++)
        for (unsigned c = 0; c < WIDTH; c++)
            plane[r * WIDTH + c] = (uint8_t)(r + c + 1);
}

static void fill_pattern(struct engine_picture *p)
{
    /* the mapping is the device's own memory, writable; the field is const to its readers */
    luma_pattern((uint8_t *)p->maps[0]);
    chroma_pattern((uint8_t *)p->maps[1]);
}

/* the picture read back through pixels_from_engine must be the pattern written through its
 * mapping: a dead one fails here under the sanitizers, by name */
static void check_read(const struct engine_picture *p, const char *case_name)
{
    uint8_t *luma = xchecked(calloc(1, LUMA_BYTES));
    uint8_t *chroma = xchecked(calloc(1, CHROMA_BYTES));
    uint8_t *want_luma = xchecked(malloc(LUMA_BYTES));
    uint8_t *want_chroma = xchecked(malloc(CHROMA_BYTES));
    struct nv12_planes dst = {
        .luma = luma, .chroma = chroma, .luma_pitch = WIDTH, .chroma_pitch = WIDTH,
        .width = WIDTH, .height = HEIGHT,
    };
    luma_pattern(want_luma);
    chroma_pattern(want_chroma);
    int ret = pixels_from_engine(p, 0, 0, &dst);
    CHECK(ret == 0, "%s: the picture did not read: %d", case_name, ret);
    CHECK(memcmp(luma, want_luma, LUMA_BYTES) == 0, "%s: luma wrong", case_name);
    CHECK(memcmp(chroma, want_chroma, CHROMA_BYTES) == 0, "%s: chroma wrong", case_name);
    free(luma);
    free(chroma);
    free(want_luma);
    free(want_chroma);
}

static void size_change(void)
{
    printf("case: size change\n");
    fflush(stdout);
    struct m2m *m = fake_decoder();
    struct engine_picture *p = xchecked(picture_of(m, 0));
    fill_pattern(p);
    if (setup_capture(m) < 0)
        exit(2); /* the teardown a size change performs, its pictures orphaned */
    check_read(p, "size change");
    p->release(p);
    release_capture(m); /* the new generation's queue */
    m2m_put(m);         /* the session's hold */
}

static void session_close(void)
{
    printf("case: session close\n");
    fflush(stdout);
    struct m2m *m = fake_decoder();
    struct engine_picture *p = xchecked(picture_of(m, 0));
    fill_pattern(p);
    struct context c = { .engine = m };
    m2m_close(&c);
    check_read(p, "session close");
    p->release(p); /* the last hold: the session goes with it */
}

int main(void)
{
    size_change();
    session_close();
    return unit_report("v4l2m2m_maps");
}
