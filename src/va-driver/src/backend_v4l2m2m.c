/*
 * V4L2 stateful mem2mem, the Amlogic decoder and encoders: the rebuilt bitstream queued as
 * OUTPUT, the pictures dequeued from CAPTURE. Every access unit is stamped with its surface
 * and carries its own parameter sets, which the meson decoder needs ahead of the first one;
 * a resolution change reallocates CAPTURE while surfaces still hold the old pictures.
 */
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#include <drm_fourcc.h>
#include <linux/dma-buf.h>
#include <linux/videodev2.h>

#include "driver.h"
#include "settings.h"
#include "v4l2.h"

/* Amlogic's own compressed picture, in 8 and 10 bits, by meson-vdec's names (meson-codecs 0025): the
 * header of its scatter layout. Its basic layout is never asked for: written so, it hangs the
 * S905L3. */
#define V4L2_PIX_FMT_AM_FBC8 v4l2_fourcc('A', 'M', 'F', '8')
#define V4L2_PIX_FMT_AM_FBC10 v4l2_fourcc('A', 'M', 'F', 'A')
#define AM_FBC8_MODIFIER                                                                           \
    DRM_FORMAT_MOD_AMLOGIC_FBC(AMLOGIC_FBC_LAYOUT_SCATTER, AMLOGIC_FBC_OPTION_MEM_SAVING)
#define AM_FBC10_MODIFIER DRM_FORMAT_MOD_AMLOGIC_FBC(AMLOGIC_FBC_LAYOUT_SCATTER, 0)
/* the layout has no pitch and the display reads none; Wayland's dmabuf protocol refuses 0 */
#define AM_FBC_NOMINAL_PITCH 64

#define MAX_BUFFERS 32
#define OUTPUT_BUFFERS 8
/* pictures surfaces hold beyond the decoder's own: VA has no call that hands one back, so a
 * picture stays bound to its surface until the surface is decoded into again */
#define EXTRA_CAPTURE 16
/* what those pictures may take in all, at 4K two dozen of them */
#define CAPTURE_BUDGET (288u << 20)
/* CAPTURE buffers never lent out: meson's VP9 takes no packet with 3 or fewer */
#define CAPTURE_RESERVE 6
#define OUTPUT_WAIT_MS 200
#define SYNC_WAIT_MS 1000
/* a decoder quiet for twice its slowest 1080p picture, meson's 30 ms, holds it */
#define QUIET_MS 60
/* times that before its first picture: meson's takes 74 ms to one at 1080p and 340 at 4K, its
 * references' memory allocated first */
#define FIRST_PICTURE_QUIET 3
#define FULL_HD_PIXELS (1920u * 1080u)
#define ENCODE_WAIT_MS 2000
#define PERCENT 100
/* a raw picture's bytesused: every plane full */
#define WHOLE_PLANES ((size_t)-1)

/* one mapping of a CAPTURE buffer's plane: the queue's hold plus every picture lent from it, the
 * last to let go munmaps and frees. */
struct buffer_map {
    void *addr;
    size_t length;
    atomic_uint refs;
};

static struct buffer_map *buffer_map_new(void *addr, size_t length)
{
    struct buffer_map *map = malloc(sizeof(*map));
    if (!map)
        return NULL;
    *map = (struct buffer_map){ .addr = addr, .length = length };
    atomic_init(&map->refs, 1);
    return map;
}

static void buffer_map_put(struct buffer_map *map)
{
    if (map && atomic_fetch_sub(&map->refs, 1) == 1) {
        munmap(map->addr, map->length);
        free(map);
    }
}

struct m2m_buffer {
    void *map[PICTURE_PLANES];
    size_t length[PICTURE_PLANES];
    /* CAPTURE only: the plane's counted mapping, NULL where the queue maps none */
    struct buffer_map *maps[PICTURE_PLANES];
    int fds[PICTURE_PLANES];
    bool queued;
};

struct m2m_queue {
    enum v4l2_buf_type type;
    enum v4l2_memory memory;
    struct v4l2_format format;
    struct m2m_buffer buffers[MAX_BUFFERS];
    unsigned count;
    bool streaming;
};

/* shared with the pictures it handed out, which may outlive the context */
struct m2m {
    int fd;
    /* multi-planar, as meson's are; Cedrus's stateful nodes are single-planar */
    bool mplane;
    /* the decoder tells its picture size by event; one that cannot has it read after a packet */
    bool dynamic_resolution;
    /* CAPTURE got no buffer past the decoder's own: pictures are copied out at once */
    bool copies_out;
    /* the client's surfaces list the compressed layout of their depth: CAPTURE in it where the
     * stream has that depth too */
    uint32_t compressed;
    /* a hidden VP9 frame with the header that shows it */
    struct annexb shown;
    /* when the decoder last took a packet or gave anything back */
    uint64_t active_ms;
    /* CAPTURE gave a picture since it was set up */
    bool started;
    /* surfaces whose pictures are still to come, in the order sent */
    VASurfaceID due[MAX_BUFFERS];
    unsigned first_due, num_due;
    /* opened after a drain or an abort: the old session's references are gone */
    bool lost_references;
    /* the kernel gave the session up: its queues answer every call with EIO */
    bool aborted;
    bool announces_size;
    /* the encoder takes dma-bufs: a surface laid out as it reads goes in as it is */
    bool imports_input;
    unsigned refs;
    unsigned generation;
    /* CAPTURE buffers of this generation the surfaces hold */
    unsigned held;
    int num_targets;
    /* the scaled CAPTURE asked (meson-codecs 0017), set as CAPTURE is next allocated */
    unsigned scaled_width;
    unsigned scaled_height;
    struct m2m_queue output;
    struct m2m_queue capture;
};

struct m2m_picture {
    struct engine_picture base;
    struct m2m *m;
    unsigned index;
    unsigned generation;
    /* the queue's counted mappings this picture holds, one per object plane */
    struct buffer_map *maps[PICTURE_PLANES];
};

#define VLD VAEntrypointVLD
#define ENC VAEntrypointEncSlice

#define H264_PROFILE V4L2_CID_MPEG_VIDEO_H264_PROFILE
#define HEVC_PROFILE V4L2_CID_MPEG_VIDEO_HEVC_PROFILE

/* what a stateful device may take; init keeps what it does. A 10-bit stream an engine writes as
 * 8 bits is widened into the client's 10-bit surface. */
static const struct v4l2_candidate m2m_candidates[] = {
    { VAProfileH264ConstrainedBaseline, VLD, V4L2_PIX_FMT_H264, H264_PROFILE,
      V4L2_MPEG_VIDEO_H264_PROFILE_CONSTRAINED_BASELINE, false },
    { VAProfileH264Main, VLD, V4L2_PIX_FMT_H264, H264_PROFILE,
      V4L2_MPEG_VIDEO_H264_PROFILE_MAIN, false },
    { VAProfileH264High, VLD, V4L2_PIX_FMT_H264, H264_PROFILE,
      V4L2_MPEG_VIDEO_H264_PROFILE_HIGH, false },
    { VAProfileHEVCMain, VLD, V4L2_PIX_FMT_HEVC, HEVC_PROFILE,
      V4L2_MPEG_VIDEO_HEVC_PROFILE_MAIN, false },
    { VAProfileHEVCMain10, VLD, V4L2_PIX_FMT_HEVC, HEVC_PROFILE,
      V4L2_MPEG_VIDEO_HEVC_PROFILE_MAIN_10, false },
    { VAProfileVP9Profile0, VLD, V4L2_PIX_FMT_VP9, V4L2_CID_MPEG_VIDEO_VP9_PROFILE,
      V4L2_MPEG_VIDEO_VP9_PROFILE_0, false },
    { VAProfileVP9Profile2, VLD, V4L2_PIX_FMT_VP9, V4L2_CID_MPEG_VIDEO_VP9_PROFILE,
      V4L2_MPEG_VIDEO_VP9_PROFILE_2, false },
    { VAProfileVP8Version0_3, VLD, V4L2_PIX_FMT_VP8, 0, 0, false },
    { VAProfileMPEG2Simple, VLD, V4L2_PIX_FMT_MPEG2, 0, 0, false },
    { VAProfileMPEG2Main, VLD, V4L2_PIX_FMT_MPEG2, 0, 0, false },
    { VAProfileJPEGBaseline, VLD, V4L2_PIX_FMT_MJPEG, 0, 0, false },
    { VAProfileJPEGBaseline, VLD, V4L2_PIX_FMT_JPEG, 0, 0, false },
    { VAProfileMPEG4Simple, VLD, V4L2_PIX_FMT_MPEG4, 0, 0, false },
    { VAProfileMPEG4AdvancedSimple, VLD, V4L2_PIX_FMT_MPEG4, 0, 0, false },
    { VAProfileVC1Advanced, VLD, V4L2_PIX_FMT_VC1_ANNEX_G, 0, 0, false },
    { VAProfileH264ConstrainedBaseline, ENC, V4L2_PIX_FMT_H264, H264_PROFILE,
      V4L2_MPEG_VIDEO_H264_PROFILE_CONSTRAINED_BASELINE, false },
    { VAProfileH264Main, ENC, V4L2_PIX_FMT_H264, H264_PROFILE,
      V4L2_MPEG_VIDEO_H264_PROFILE_MAIN, false },
    { VAProfileH264High, ENC, V4L2_PIX_FMT_H264, H264_PROFILE,
      V4L2_MPEG_VIDEO_H264_PROFILE_HIGH, false },
    /* where the menu ends at Main: a Main stream is a High one, and FFmpeg's default is High */
    { VAProfileH264High, ENC, V4L2_PIX_FMT_H264, H264_PROFILE,
      V4L2_MPEG_VIDEO_H264_PROFILE_MAIN, false },
    { VAProfileHEVCMain, ENC, V4L2_PIX_FMT_HEVC, HEVC_PROFILE,
      V4L2_MPEG_VIDEO_HEVC_PROFILE_MAIN, false },
};

#define NUM_CANDIDATES (sizeof(m2m_candidates) / sizeof(m2m_candidates[0]))

static uint32_t coded_format(enum codec_kind codec)
{
    switch (codec) {
    case CODEC_H264:
        return V4L2_PIX_FMT_H264;
    case CODEC_HEVC:
        return V4L2_PIX_FMT_HEVC;
    case CODEC_VP9:
        return V4L2_PIX_FMT_VP9;
    case CODEC_VP8:
        return V4L2_PIX_FMT_VP8;
    case CODEC_MPEG2:
        return V4L2_PIX_FMT_MPEG2;
    case CODEC_JPEG:
        return V4L2_PIX_FMT_MJPEG;
    case CODEC_MPEG4:
        return V4L2_PIX_FMT_MPEG4;
    case CODEC_VC1:
        return V4L2_PIX_FMT_VC1_ANNEX_G;
    }
    return 0;
}

/* the stateful device whose coded queue takes the format: OUTPUT to decode, CAPTURE to encode */
static int open_device(struct m2m *m, bool coded_output, uint32_t pixelformat)
{
    uint32_t flags = 0;
    int fd = v4l2_open_coded(pixelformat, coded_output, &m->mplane, &flags);
    m->output.type = m->mplane ? V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE : V4L2_BUF_TYPE_VIDEO_OUTPUT;
    m->capture.type = m->mplane ? V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE : V4L2_BUF_TYPE_VIDEO_CAPTURE;
    m->dynamic_resolution = flags & V4L2_FMT_FLAG_DYN_RESOLUTION;
    return fd < 0 ? -ENODEV : fd;
}

static unsigned num_planes(const struct m2m *m, const struct m2m_queue *q)
{
    return m->mplane ? q->format.fmt.pix_mp.num_planes : 1;
}

static unsigned bytes_per_line(const struct m2m *m, const struct m2m_queue *q, unsigned plane)
{
    return m->mplane ? q->format.fmt.pix_mp.plane_fmt[plane].bytesperline
                     : q->format.fmt.pix.bytesperline;
}

static unsigned format_width(const struct m2m *m, const struct m2m_queue *q)
{
    return m->mplane ? q->format.fmt.pix_mp.width : q->format.fmt.pix.width;
}

static uint32_t pixel_format(const struct m2m *m, const struct m2m_queue *q)
{
    return m->mplane ? q->format.fmt.pix_mp.pixelformat : q->format.fmt.pix.pixelformat;
}

static unsigned format_height(const struct m2m *m, const struct m2m_queue *q)
{
    return m->mplane ? q->format.fmt.pix_mp.height : q->format.fmt.pix.height;
}

/* a format of either kind: the coded one with its buffer size, or a raw one */
static void set_format(const struct m2m *m, struct m2m_queue *q, uint32_t pixelformat,
                       unsigned width, unsigned height, unsigned sizeimage)
{
    q->format = (struct v4l2_format){ .type = q->type };
    if (m->mplane) {
        q->format.fmt.pix_mp = (struct v4l2_pix_format_mplane){
            .pixelformat = pixelformat, .width = width, .height = height,
            .num_planes = sizeimage ? 1 : 2, .plane_fmt[0].sizeimage = sizeimage };
    } else {
        q->format.fmt.pix = (struct v4l2_pix_format){
            .pixelformat = pixelformat, .width = width, .height = height, .sizeimage = sizeimage };
    }
}

/* a size past the engine's comes back clamped */
static bool clamped(const struct m2m *m, const struct m2m_queue *q, unsigned width, unsigned height)
{
    return format_width(m, q) < width || format_height(m, q) < height;
}

static void unmap_queue(struct m2m_queue *q)
{
    for (unsigned i = 0; i < q->count; i++) {
        for (unsigned p = 0; p < PICTURE_PLANES; p++) {
            if (q->buffers[i].maps[p])
                buffer_map_put(q->buffers[i].maps[p]);
            else if (q->buffers[i].map[p])
                munmap(q->buffers[i].map[p], q->buffers[i].length[p]);
            if (q->buffers[i].fds[p] <= 0)
                continue;
            if (q->memory == V4L2_MEMORY_DMABUF)
                dmabuf_free(q->buffers[i].fds[p], q->buffers[i].length[p]);
            else
                close(q->buffers[i].fds[p]);
        }
    }
    memset(q->buffers, 0, sizeof(q->buffers));
    q->count = 0;
}

/* buffers requested, mapped, and for CAPTURE exported, so pictures go out as dma-bufs */
static int setup_queue(const struct m2m *m, struct m2m_queue *q, unsigned count, bool export)
{
    int fd = m->fd;
    struct v4l2_requestbuffers request = { .count = count, .type = q->type,
                                           .memory = V4L2_MEMORY_MMAP };
    if (ioctl(fd, VIDIOC_REQBUFS, &request) < 0)
        return -errno;
    q->memory = V4L2_MEMORY_MMAP;
    q->count = request.count < MAX_BUFFERS ? request.count : MAX_BUFFERS;
    for (unsigned i = 0; i < q->count; i++) {
        struct v4l2_plane planes[VIDEO_MAX_PLANES] = { 0 };
        struct v4l2_buffer buffer = { .index = i, .type = q->type, .memory = V4L2_MEMORY_MMAP,
                                      .length = VIDEO_MAX_PLANES, .m.planes = planes };
        if (!m->mplane)
            buffer = (struct v4l2_buffer){ .index = i, .type = q->type, .memory = V4L2_MEMORY_MMAP };
        if (ioctl(fd, VIDIOC_QUERYBUF, &buffer) < 0)
            return -errno;
        if (!m->mplane)
            planes[0] = (struct v4l2_plane){ .length = buffer.length,
                                             .m.mem_offset = buffer.m.offset };
        unsigned count_planes = m->mplane ? buffer.length : 1;
        for (unsigned p = 0; p < count_planes && p < PICTURE_PLANES; p++) {
            struct m2m_buffer *b = &q->buffers[i];
            b->length[p] = planes[p].length;
            b->map[p] = mmap(NULL, planes[p].length, PROT_READ | PROT_WRITE, MAP_SHARED, fd,
                             planes[p].m.mem_offset);
            if (b->map[p] == MAP_FAILED)
                return b->map[p] = NULL, -errno;
            if (export) {
                struct buffer_map *map = buffer_map_new(b->map[p], planes[p].length);
                if (!map)
                    return munmap(b->map[p], planes[p].length), b->map[p] = NULL, -ENOMEM;
                b->maps[p] = map;
            }
            struct v4l2_exportbuffer exported = { .type = q->type, .index = i, .plane = p,
                                                  .flags = O_RDONLY | O_CLOEXEC };
            if (export && ioctl(fd, VIDIOC_EXPBUF, &exported) < 0)
                return -errno;
            b->fds[p] = export ? exported.fd : -1;
        }
    }
    return 0;
}

static const struct timeval NO_STAMP;

static int queue_error(struct m2m *m)
{
    int error = errno;
    m->aborted |= error == EIO;
    return -error;
}

static int queue_buffer(struct m2m *m, struct m2m_queue *q, unsigned index, size_t bytes,
                        struct timeval stamp)
{
    unsigned planes_used = num_planes(m, q);
    struct v4l2_plane planes[VIDEO_MAX_PLANES] = { 0 };
    struct v4l2_buffer buffer = { .index = index, .type = q->type, .memory = V4L2_MEMORY_MMAP,
                                  .timestamp = stamp };
    const struct m2m_buffer *b = &q->buffers[index];
    /* a picture goes to the GPU unread; a CPU read syncs the dma-buf itself */
    if (q == &m->capture)
        buffer.flags = V4L2_BUF_FLAG_NO_CACHE_INVALIDATE | V4L2_BUF_FLAG_NO_CACHE_CLEAN;
    if (m->mplane) {
        buffer.length = planes_used;
        buffer.m.planes = planes;
        for (unsigned p = 0; p < planes_used; p++)
            planes[p].bytesused = bytes == WHOLE_PLANES ? b->length[p] : p ? 0 : bytes;
    } else {
        buffer.bytesused = bytes == WHOLE_PLANES ? b->length[0] : bytes;
    }
    if (ioctl(m->fd, VIDIOC_QBUF, &buffer) < 0)
        return queue_error(m);
    q->buffers[index].queued = true;
    return 0;
}

/* planes[0].bytesused says what came back, single-planar or not */
static int dequeue_buffer(struct m2m *m, struct m2m_queue *q, struct v4l2_buffer *buffer,
                          struct v4l2_plane *planes)
{
    *buffer = (struct v4l2_buffer){ .type = q->type, .memory = q->memory };
    if (m->mplane) {
        buffer->length = VIDEO_MAX_PLANES;
        buffer->m.planes = planes;
    }
    if (ioctl(m->fd, VIDIOC_DQBUF, buffer) < 0)
        return queue_error(m);
    if (!m->mplane)
        planes[0].bytesused = buffer->bytesused;
    q->buffers[buffer->index].queued = false;
    return 0;
}

static int stream(int fd, struct m2m_queue *q, bool on)
{
    enum v4l2_buf_type type = q->type;
    if (ioctl(fd, on ? VIDIOC_STREAMON : VIDIOC_STREAMOFF, &type) < 0)
        return -errno;
    q->streaming = on;
    return 0;
}

static void m2m_put(struct m2m *m)
{
    if (--m->refs)
        return;
    unmap_queue(&m->output);
    unmap_queue(&m->capture);
    close(m->fd);
    annexb_free(&m->shown);
    free(m);
}

/* what becomes of the codecs whose decoder holds its last pictures until more stream comes, when
 * a client syncs on one first: the drain that frees it costs the next pictures their references */
enum held_pictures {
    /* offered; a picture that lost its references is refused */
    HELD_REFUSE,
    /* not offered */
    HELD_OFF,
    /* offered; every picture handed out as decoded */
    HELD_DECODED,
};

#define HELD_ENV "VAAPI_HELD_PICTURES"
#define HELD_KEY "held-pictures"

static enum held_pictures held_pictures = HELD_REFUSE;

static enum held_pictures held_setting(void)
{
    const char *value = setting(HELD_ENV, HELD_KEY);
    if (value && !strcmp(value, "off"))
        return HELD_OFF;
    if (value && !strcmp(value, "decoded"))
        return HELD_DECODED;
    return HELD_REFUSE;
}

static bool holds_pictures(uint32_t pixelformat)
{
    return pixelformat == V4L2_PIX_FMT_MPEG2 || pixelformat == V4L2_PIX_FMT_MPEG4 ||
           pixelformat == V4L2_PIX_FMT_VC1_ANNEX_G;
}

/* meson lists it for a codec that writes it, once that is chosen */
static bool writes_fbc(void)
{
    struct v4l2_format coded = { .type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
                                 .fmt.pix_mp = { .pixelformat = V4L2_PIX_FMT_HEVC,
                                                 .width = 1920, .height = 1080,
                                                 .num_planes = 1 } };
    bool mplane;
    uint32_t flags;
    int fd = v4l2_open_coded(V4L2_PIX_FMT_HEVC, true, &mplane, &flags);
    if (fd < 0)
        return false;
    bool listed = mplane && !ioctl(fd, VIDIOC_S_FMT, &coded) &&
                  v4l2_queue_takes(fd, V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE,
                                   V4L2_PIX_FMT_AM_FBC8, &flags);
    close(fd);
    return listed;
}

static int m2m_init(struct driver *drv)
{
    static struct v4l2_candidate kept[NUM_CANDIDATES];
    static struct offer offers[NUM_CANDIDATES];
    unsigned count = 0;
    held_pictures = held_setting();
    for (unsigned i = 0; i < NUM_CANDIDATES; i++)
        if (held_pictures != HELD_OFF || !holds_pictures(m2m_candidates[i].pixelformat))
            kept[count++] = m2m_candidates[i];
    drv->offers = offers;
    drv->num_offers = v4l2_offers(kept, count, offers);
    bool fbc = writes_fbc();
    drv->compressed_modifier = fbc ? AM_FBC8_MODIFIER : 0;
    drv->compressed_modifier_10bit = fbc ? AM_FBC10_MODIFIER : 0;
    return drv->num_offers ? 0 : -ENODEV;
}

static void m2m_uninit(struct driver *drv)
{
}

/* a COMPOSE rectangle on CAPTURE: the decoder scales by 1, 2 or 4 to fit it */
static int request_scaling(const struct m2m *m)
{
    struct v4l2_selection compose = {
        .type = V4L2_BUF_TYPE_VIDEO_CAPTURE,
        .target = V4L2_SEL_TGT_COMPOSE,
        .flags = V4L2_SEL_FLAG_LE,
        .r = { .width = m->scaled_width, .height = m->scaled_height },
    };
    if (!m->scaled_width)
        return 0;
    if (ioctl(m->fd, VIDIOC_S_SELECTION, &compose) < 0)
        return -errno;
    return compose.r.width == m->scaled_width && compose.r.height == m->scaled_height ? 0
                                                                                      : -ENOTSUP;
}

/* one CAPTURE buffer's bytes, every plane */
static size_t picture_bytes(const struct m2m *m)
{
    const struct v4l2_format *f = &m->capture.format;
    size_t bytes = 0;
    for (unsigned p = 0; m->mplane && p < f->fmt.pix_mp.num_planes; p++)
        bytes += f->fmt.pix_mp.plane_fmt[p].sizeimage;
    return m->mplane ? (bytes ? bytes : 1) : (f->fmt.pix.sizeimage ? f->fmt.pix.sizeimage : 1);
}

/* the DRM format of CAPTURE's pictures, 0 for one the driver does not read */
static uint32_t drm_format_of_capture(const struct m2m *m)
{
    switch (pixel_format(m, &m->capture)) {
    case V4L2_PIX_FMT_NV12M:
    case V4L2_PIX_FMT_NV12:
        return DRM_FORMAT_NV12;
    case V4L2_PIX_FMT_YUV420M:
        return DRM_FORMAT_YUV420;
    case V4L2_PIX_FMT_AM_FBC8:
        return DRM_FORMAT_YUV420_8BIT;
    case V4L2_PIX_FMT_AM_FBC10:
        return DRM_FORMAT_YUV420_10BIT;
    default:
        return 0;
    }
}

static bool is_fbc(const struct m2m *m)
{
    uint32_t format = pixel_format(m, &m->capture);
    return format == V4L2_PIX_FMT_AM_FBC8 || format == V4L2_PIX_FMT_AM_FBC10;
}

static uint64_t modifier_of_capture(const struct m2m *m)
{
    switch (pixel_format(m, &m->capture)) {
    case V4L2_PIX_FMT_AM_FBC8:
        return AM_FBC8_MODIFIER;
    case V4L2_PIX_FMT_AM_FBC10:
        return AM_FBC10_MODIFIER;
    default:
        return DRM_FORMAT_MOD_LINEAR;
    }
}

static bool set_capture_format(struct m2m *m, uint32_t pixelformat)
{
    if (m->mplane)
        m->capture.format.fmt.pix_mp.pixelformat = pixelformat;
    else
        m->capture.format.fmt.pix.pixelformat = pixelformat;
    return !ioctl(m->fd, VIDIOC_S_FMT, &m->capture.format);
}

/* CAPTURE's buffers given back; a picture handed out keeps its own by its dma-buf */
static void release_capture(struct m2m *m)
{
    struct v4l2_requestbuffers none = { .type = m->capture.type, .memory = V4L2_MEMORY_MMAP };
    if (m->capture.streaming)
        stream(m->fd, &m->capture, false);
    unmap_queue(&m->capture);
    ioctl(m->fd, VIDIOC_REQBUFS, &none);
    m->generation++;
    m->held = 0;
}

/* the decoder told its picture size: CAPTURE again, held pictures orphaned, not waited for */
static int setup_capture(struct m2m *m)
{
    struct v4l2_control min_buffers = { .id = V4L2_CID_MIN_BUFFERS_FOR_CAPTURE };
    release_capture(m);
    int ret = request_scaling(m);
    if (ret < 0)
        return ret;
    m->capture.format.type = m->capture.type;
    if (ioctl(m->fd, VIDIOC_G_FMT, &m->capture.format) < 0)
        return -errno;
    /* NV12 asked for; a decoder that writes three planes alone, as meson's MJPEG, is taken so,
     * and anything else refused */
    uint32_t nv12 = m->mplane ? V4L2_PIX_FMT_NV12M : V4L2_PIX_FMT_NV12;
    /* a stream of the other depth, or another codec's, answers in another format: on as NV12 */
    bool fbc = m->compressed && !m->scaled_width && set_capture_format(m, m->compressed) &&
               pixel_format(m, &m->capture) == m->compressed;
    if (!fbc && pixel_format(m, &m->capture) != nv12 && !set_capture_format(m, nv12))
        return -errno;
    if (!drm_format_of_capture(m))
        return -ENOTSUP;
    ioctl(m->fd, VIDIOC_G_CTRL, &min_buffers);
    unsigned needed = min_buffers.value + m->num_targets;
    unsigned budget = CAPTURE_BUDGET / picture_bytes(m);
    unsigned count = needed + (budget > needed + EXTRA_CAPTURE ? EXTRA_CAPTURE
                               : budget > needed             ? budget - needed
                                                             : 1);
    count = count < MAX_BUFFERS ? count : MAX_BUFFERS;
    ret = setup_queue(m, &m->capture, count, true);
    m->copies_out = m->capture.count <= (unsigned)min_buffers.value;
    for (unsigned i = 0; !ret && i < m->capture.count; i++)
        ret = queue_buffer(m, &m->capture, i, 0, NO_STAMP);
    if (!ret)
        ret = stream(m->fd, &m->capture, true);
    /* the decoder starts now: the setup's own time is no quiet of its */
    m->active_ms = monotonic_ms();
    m->started = false;
    return ret;
}

static void release_m2m_picture(struct engine_picture *picture)
{
    struct m2m_picture *p = (struct m2m_picture *)picture;
    struct m2m *m = p->m;
    if (p->generation == m->generation) {
        m->held--;
        if (m->capture.streaming)
            queue_buffer(m, &m->capture, p->index, 0, NO_STAMP);
    }
    for (unsigned i = 0; i < p->base.num_objects; i++) {
        buffer_map_put(p->maps[i]);
        close(p->base.fds[i]);
    }
    free(p);
    m2m_put(m);
}

static struct engine_picture *picture_of(struct m2m *m, unsigned index)
{
    const struct m2m_queue *q = &m->capture;
    const struct m2m_buffer *b = &q->buffers[index];
    struct m2m_picture *p = calloc(1, sizeof(*p));
    unsigned objects = num_planes(m, q);
    unsigned height = format_height(m, q);
    if (!p)
        return NULL;
    *p = (struct m2m_picture){ .m = m, .index = index, .generation = m->generation };
    p->base = (struct engine_picture){
        .drm_format = drm_format_of_capture(m),
        .modifier = modifier_of_capture(m),
        .width = format_width(m, q),
        .height = height,
        .num_objects = objects,
        .release = release_m2m_picture,
    };
    if (is_fbc(m)) {
        p->base.plane_pitch[0] = AM_FBC_NOMINAL_PITCH;
    } else if (objects == 1) {
        /* single-plane NV12: chroma follows luma in the one buffer */
        p->base.plane_offset[1] = bytes_per_line(m, q, 0) * height;
        p->base.plane_pitch[0] = p->base.plane_pitch[1] = bytes_per_line(m, q, 0);
    } else {
        for (unsigned i = 0; i < objects; i++) {
            p->base.plane_object[i] = i;
            p->base.plane_pitch[i] = bytes_per_line(m, q, i);
        }
    }
    for (unsigned i = 0; i < p->base.num_objects; i++) {
        p->base.fds[i] = dup(b->fds[i]);
        p->base.sizes[i] = b->length[i];
        p->maps[i] = b->maps[i];
        p->base.maps[i] = b->maps[i]->addr;
        atomic_fetch_add(&b->maps[i]->refs, 1);
    }
    m->refs++;
    m->held++;
    return &p->base;
}

/* the surface a picture was stamped with, unless a later picture was begun on it since */
static struct surface *stamped_surface(struct driver *drv, const struct v4l2_buffer *buffer)
{
    struct surface *s = surface_of(drv, buffer->timestamp.tv_usec);
    return s && buffer->timestamp.tv_sec == s->begun ? s : NULL;
}

/* one decoded picture onto the surface it was stamped with; a picture for none goes back */
static int deliver(struct driver *drv, struct m2m *m, const struct v4l2_buffer *buffer,
                   size_t bytesused)
{
    struct surface *s = stamped_surface(drv, buffer);
    if (!bytesused || !s)
        return queue_buffer(m, &m->capture, buffer->index, 0, NO_STAMP);
    struct engine_picture *p = picture_of(m, buffer->index);
    /* a compressed one the CPU cannot read is held always */
    bool copied = !is_fbc(m) && (m->copies_out || m->held + CAPTURE_RESERVE > m->capture.count);
    if (!copied)
        surface_drop_replaced_backing(drv, s);
    int ret = p ? surface_bind_picture(s, p) : -ENOMEM;
    s->damaged = buffer->flags & V4L2_BUF_FLAG_ERROR;
    return ret || !copied ? ret : surface_ensure_backing(s);
}

/* every decoded picture ready, onto its surface: 1 if the wanted surface's came, -EPIPE at the
 * last of a drain */
/* VP8 and VP9 give each shown picture as it is decoded: none is held back for a later one */
static bool reorders(const struct context *ctx)
{
    return ctx->config->codec->kind != CODEC_VP8 && ctx->config->codec->kind != CODEC_VP9;
}

static unsigned place_in_due(const struct m2m *m, VASurfaceID id)
{
    unsigned place = 0;
    while (place < m->num_due && m->due[(m->first_due + place) % MAX_BUFFERS] != id)
        place++;
    return place;
}

/* the oldest due up to this place given back, or overtaken by one that was: lost, not late */
static void forget_due(struct m2m *m, unsigned count)
{
    m->first_due = (m->first_due + count) % MAX_BUFFERS;
    m->num_due -= count;
}

static int take_pictures(struct driver *drv, struct m2m *m, VASurfaceID wanted)
{
    struct v4l2_plane planes[VIDEO_MAX_PLANES];
    struct v4l2_buffer buffer;
    int got = 0, ret = 0;
    while (m->capture.streaming && !(ret = dequeue_buffer(m, &m->capture, &buffer, planes))) {
        m->started = true;
        if ((ret = deliver(drv, m, &buffer, planes[0].bytesused)) < 0)
            return ret;
        unsigned place = place_in_due(m, buffer.timestamp.tv_usec);
        if (planes[0].bytesused && place < m->num_due)
            forget_due(m, place + 1);
        got |= planes[0].bytesused && buffer.timestamp.tv_usec == wanted &&
               stamped_surface(drv, &buffer);
        if (buffer.flags & V4L2_BUF_FLAG_LAST)
            return got ? 1 : -EPIPE;
    }
    return !m->capture.streaming || ret == -EAGAIN ? got : ret;
}

/* finished OUTPUT buffers, true if any; an aborted session shows here */
static bool take_back_output(struct m2m *m)
{
    struct v4l2_plane planes[VIDEO_MAX_PLANES];
    struct v4l2_buffer buffer;
    bool any = false;
    while (!dequeue_buffer(m, &m->output, &buffer, planes))
        any = true;
    return any;
}

/* events, finished OUTPUT buffers and decoded pictures: 1 once the wanted surface has its
 * picture, -EPIPE once a drain has ended, 0 when nothing came for timeout_ms or, for a caller
 * waiting to queue a packet, once an OUTPUT buffer is free. Pictures of the old size come out
 * before CAPTURE is set up for a new one. */
static int service(struct driver *drv, struct m2m *m, VASurfaceID wanted, bool for_output,
                   int timeout_ms)
{
    struct pollfd pfd = { .fd = m->fd, .events = POLLIN | POLLPRI };
    while (poll(&pfd, 1, timeout_ms) > 0) {
        m->active_ms = monotonic_ms();
        struct v4l2_event event;
        bool freed = take_back_output(m);
        if (pfd.revents & POLLERR)
            return -EIO;
        bool changed = pfd.revents & POLLPRI && !ioctl(m->fd, VIDIOC_DQEVENT, &event) &&
                       event.type == V4L2_EVENT_SOURCE_CHANGE;
        int ret = pfd.revents & POLLIN || changed ? take_pictures(drv, m, wanted) : 0;
        int set_up = changed ? setup_capture(m) : 0;
        if (ret || set_up < 0)
            return set_up < 0 ? set_up : ret;
        if (for_output && freed)
            return 0;
    }
    return 0;
}

static bool set_control(int fd, uint32_t id, int value)
{
    struct v4l2_control control = { .id = id, .value = value };
    return !ioctl(fd, VIDIOC_S_CTRL, &control);
}

/* the client's H.264 profile, which the device writes into the SPS: its default is its own; the
 * first the device takes, as offered */
static void h264_profile(int fd, VAProfile profile)
{
    for (unsigned i = 0; i < sizeof(m2m_candidates) / sizeof(m2m_candidates[0]); i++)
        if (m2m_candidates[i].profile == profile && m2m_candidates[i].entrypoint != VLD &&
            m2m_candidates[i].menu == H264_PROFILE &&
            set_control(fd, H264_PROFILE, m2m_candidates[i].item))
            return;
}

/* the longest GOP the device takes: the client marks every IDR it wants, and a forced key frame
 * resets no device's own count */
static void client_gop(int fd)
{
    struct v4l2_queryctrl gop = { .id = V4L2_CID_MPEG_VIDEO_GOP_SIZE };
    if (!ioctl(fd, VIDIOC_QUERYCTRL, &gop))
        set_control(fd, V4L2_CID_MPEG_VIDEO_GOP_SIZE, gop.maximum);
}

static int m2m_decoder_open(struct driver *drv, struct context *ctx)
{
    uint32_t pixelformat = coded_format(ctx->config->codec->kind);
    struct m2m *m = calloc(1, sizeof(*m));
    struct v4l2_event_subscription changes = { .type = V4L2_EVENT_SOURCE_CHANGE };
    if (!m)
        return -ENOMEM;
    *m = (struct m2m){ .refs = 1, .num_targets = ctx->num_targets };
    ctx->engine = m;
    /* a JPEG decoder lists MJPG, as Cedrus's, or JPEG, as Rockchip's jpegd */
    if ((m->fd = open_device(m, true, pixelformat)) < 0 && pixelformat == V4L2_PIX_FMT_MJPEG)
        m->fd = open_device(m, true, pixelformat = V4L2_PIX_FMT_JPEG);
    if (m->fd < 0)
        return m->fd;
    set_format(m, &m->output, pixelformat, ctx->width, ctx->height,
               coded_buffer_size(ctx->width, ctx->height));
    if (ioctl(m->fd, VIDIOC_S_FMT, &m->output.format) < 0)
        return -errno;
    if (clamped(m, &m->output, ctx->width, ctx->height))
        return -ERANGE;
    /* a format the decoder cannot size itself, as meson's MPEG, waits for CAPTURE to stream */
    m->announces_size = m->dynamic_resolution && !ioctl(m->fd, VIDIOC_SUBSCRIBE_EVENT, &changes);
    int ret = setup_queue(m, &m->output, OUTPUT_BUFFERS, false);
    return ret ? ret : stream(m->fd, &m->output, true);
}

static int free_output(struct m2m *m)
{
    for (unsigned i = 0; i < m->output.count; i++)
        if (!m->output.buffers[i].queued)
            return i;
    return -EAGAIN;
}

static void m2m_close(struct context *ctx)
{
    struct m2m *m = ctx->engine;
    if (!m)
        return;
    if (m->fd >= 0) {
        stream(m->fd, &m->output, false);
        release_capture(m);
    }
    m->capture.streaming = false;
    m2m_put(m);
    ctx->engine = NULL;
}

/* none of the headers built so far reached the session: they go out again */
static void resend_headers(const struct context *ctx)
{
    if (ctx->config->codec->restart)
        ctx->config->codec->restart(ctx->codec_state);
}

/* the session closed, its pictures staying with their surfaces, and a new one begun */
static int reopen(struct driver *drv, struct context *ctx)
{
    m2m_close(ctx);
    int ret = m2m_decoder_open(drv, ctx);
    struct m2m *m = ctx->engine;
    if (m) {
        m->lost_references = true;
        /* tried again at the next picture */
        m->aborted = ret < 0;
    }
    resend_headers(ctx);
    return ret;
}

/* what an aborted session still owed is lost; the picture in hand goes to the new one */
static int restart_aborted(struct driver *drv, struct context *ctx)
{
    struct surface *target = surface_of(drv, ctx->target);
    if (target)
        target->submitted = false;
    surfaces_give_up(drv, ctx);
    int ret = reopen(drv, ctx);
    return ret < 0 ? ret : -ERESTART;
}

static int send_packet(struct driver *drv, struct context *ctx, const struct annexb *au)
{
    struct m2m *m = ctx->engine;
    int index, ret;

    /* taken at the next source change: the first picture's, before CAPTURE exists */
    m->scaled_width = ctx->scaled_width;
    m->scaled_height = ctx->scaled_height;
    struct surface *target = surface_of(drv, ctx->target);
    m->compressed = !drv->compressed_modifier || !target || !target->takes_compressed ? 0
                    : target->fourcc == VA_FOURCC_P010 ? V4L2_PIX_FMT_AM_FBC10
                                                       : V4L2_PIX_FMT_AM_FBC8;
    /* refused rather than decoded wrong, until a picture that predicts from nothing */
    bool predicted = ctx->packet.predicted || ctx->packet.needs_earlier ||
                     (!reorders(ctx) && ctx->packet.headerless);
    if (m->lost_references && predicted && held_pictures == HELD_REFUSE) {
        resend_headers(ctx);
        return -ENODATA;
    }
    m->lost_references = false;
    bool hidden = ctx->config->codec->kind == CODEC_VP9 && ctx->packet.hidden;
    if (hidden && !vp9_show_hidden(au, &m->shown)) {
        au = &m->shown;
        hidden = false;
        if (target)
            target->hidden = false;
    }
    while ((index = free_output(m)) < 0)
        if ((ret = service(drv, m, VA_INVALID_ID, true, OUTPUT_WAIT_MS)) < 0 ||
            (index = free_output(m)) < 0)
            return ret < 0 ? ret : -ETIMEDOUT;
    if (au->size > m->output.buffers[index].length[0])
        return -E2BIG;
    memcpy(m->output.buffers[index].map[0], au->data, au->size);
    /* stamped always: an unstamped packet's pictures all came back at 0 */
    struct timeval stamp = { .tv_sec = target ? target->begun : 0, .tv_usec = ctx->target };
    if ((ret = queue_buffer(m, &m->output, index, au->size, stamp)) < 0)
        return ret;
    m->active_ms = monotonic_ms();
    if (m->num_due == MAX_BUFFERS)
        forget_due(m, 1);
    if (!hidden)
        m->due[(m->first_due + m->num_due++) % MAX_BUFFERS] = ctx->target;
    if (!m->announces_size && !m->capture.streaming && (ret = setup_capture(m)) < 0)
        return ret;
    /* what is done already; a picture still held is sync's to wait for */
    ret = service(drv, m, ctx->target, false, 0);
    return ret < 0 ? ret : 0;
}

static int decoder_command(const struct m2m *m, uint32_t cmd)
{
    struct v4l2_decoder_cmd command = { .cmd = cmd };
    return ioctl(m->fd, VIDIOC_DECODER_CMD, &command) < 0 ? -errno : 0;
}

/* every picture of this session a surface holds, copied into the surface's own memory so its
 * CAPTURE buffer goes back: each picture a drain still decodes waits for one, and its LAST too.
 * One the client may be showing stays: the reserve serves the drain. */
static int free_capture(struct driver *drv, const struct m2m *m)
{
    int ret = 0;
    for (unsigned i = 0; i < drv->surfaces.capacity && !ret; i++) {
        struct surface *s = drv->surfaces.items[i];
        const struct m2m_picture *p = s && s->picture && s->picture->release == release_m2m_picture
                                          ? (const struct m2m_picture *)s->picture
                                          : NULL;
        if (p && !is_fbc(m) && !s->picture_exported && p->m == m && p->generation == m->generation)
            ret = surface_ensure_backing(s);
    }
    return ret;
}

/* a stateful decoder keeps its references past the client's flush: what it still owes comes out, and
 * a new session begins */
static int begin_anew(struct driver *drv, struct context *ctx)
{
    struct m2m *m = ctx->engine;
    if (free_capture(drv, m) == 0 && decoder_command(m, V4L2_DEC_CMD_STOP) == 0)
        service(drv, m, VA_INVALID_ID, false, SYNC_WAIT_MS);
    int ret = reopen(drv, ctx);
    return ret < 0 ? ret : -ERESTART;
}

static int m2m_decode(struct driver *drv, struct context *ctx, const struct annexb *au)
{
    struct m2m *m = ctx->engine;
    /* the packets before may have ended the session since */
    take_back_output(m);
    if (!m->aborted && ctx->packet.jumped && m->capture.streaming)
        return begin_anew(drv, ctx);
    int ret = m->aborted ? -EIO : send_packet(drv, ctx, au);
    return m->aborted ? restart_aborted(drv, ctx) : ret;
}

/* OUTPUT as dma-bufs, each with memory of our own for a surface laid out otherwise; false where
 * the device takes none, or two planes */
static bool setup_imported_input(struct m2m *m)
{
    struct m2m_queue *q = &m->output;
    struct v4l2_requestbuffers request = { .count = OUTPUT_BUFFERS, .type = q->type,
                                           .memory = V4L2_MEMORY_DMABUF };
    if (m->mplane || ioctl(m->fd, VIDIOC_REQBUFS, &request) < 0)
        return false;
    q->memory = V4L2_MEMORY_DMABUF;
    q->count = request.count < MAX_BUFFERS ? request.count : MAX_BUFFERS;
    size_t size = q->format.fmt.pix.sizeimage;
    for (unsigned i = 0; i < q->count; i++) {
        struct m2m_buffer *b = &q->buffers[i];
        b->length[0] = size;
        b->fds[0] = dmabuf_alloc(size);
        if (b->fds[0] < 0)
            return false;
        b->map[0] = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, b->fds[0], 0);
        if (b->map[0] == MAP_FAILED)
            return b->map[0] = NULL, false;
    }
    return true;
}

static void release_input(struct m2m *m)
{
    struct v4l2_requestbuffers none = { .type = m->output.type, .memory = m->output.memory };
    unmap_queue(&m->output);
    ioctl(m->fd, VIDIOC_REQBUFS, &none);
}

static int m2m_encoder_open(struct driver *drv, struct context *ctx, const struct encode_params *p)
{
    uint32_t pixelformat = coded_format(p->codec);
    struct m2m *m = calloc(1, sizeof(*m));
    if (!m)
        return -ENOMEM;
    *m = (struct m2m){ .refs = 1 };
    ctx->engine = m;
    if ((m->fd = open_device(m, false, pixelformat)) < 0)
        return m->fd;
    set_format(m, &m->capture, pixelformat, p->width, p->height, CODED_BUFFER_SIZE);
    set_format(m, &m->output, m->mplane ? V4L2_PIX_FMT_NV12M : V4L2_PIX_FMT_NV12, p->width,
               p->height, 0);
    struct v4l2_streamparm rate = { .type = m->output.type };
    rate.parm.output.timeperframe = (struct v4l2_fract){ p->frame_rate_den, p->frame_rate_num };
    if (ioctl(m->fd, VIDIOC_S_FMT, &m->capture.format) < 0 ||
        ioctl(m->fd, VIDIOC_S_FMT, &m->output.format) < 0)
        return -errno;
    if (clamped(m, &m->output, p->width, p->height))
        return -ERANGE;
    ioctl(m->fd, VIDIOC_S_PARM, &rate);
    if (p->codec == CODEC_JPEG) {
        set_control(m->fd, V4L2_CID_JPEG_COMPRESSION_QUALITY, p->jpeg_quality);
    } else {
        bool cqp = p->rate_control & VA_RC_CQP;
        client_gop(m->fd);
        /* a client recovering from a loss decodes from the IDR it asked for, headers included */
        set_control(m->fd, V4L2_CID_MPEG_VIDEO_PREPEND_SPSPPS_TO_IDR, 1);
        h264_profile(m->fd, p->profile);
        set_control(m->fd, V4L2_CID_MPEG_VIDEO_FRAME_RC_ENABLE, !cqp);
        set_control(m->fd, V4L2_CID_MPEG_VIDEO_BITRATE_MODE,
                    p->rate_control & VA_RC_CBR ? V4L2_MPEG_VIDEO_BITRATE_MODE_CBR
                                                : V4L2_MPEG_VIDEO_BITRATE_MODE_VBR);
        set_control(m->fd, V4L2_CID_MPEG_VIDEO_BITRATE,
                    cqp ? 0 : p->bit_rate / PERCENT * p->target_percent);
        set_control(m->fd, V4L2_CID_MPEG_VIDEO_BITRATE_PEAK, p->bit_rate);
        bool hevc = p->codec == CODEC_HEVC;
        set_control(m->fd, hevc ? V4L2_CID_MPEG_VIDEO_HEVC_I_FRAME_QP
                                : V4L2_CID_MPEG_VIDEO_H264_I_FRAME_QP, p->qp);
        set_control(m->fd, hevc ? V4L2_CID_MPEG_VIDEO_HEVC_P_FRAME_QP
                                : V4L2_CID_MPEG_VIDEO_H264_P_FRAME_QP, p->qp);
    }
    m->imports_input = setup_imported_input(m);
    if (!m->imports_input)
        release_input(m);
    int ret = m->imports_input ? 0 : setup_queue(m, &m->output, OUTPUT_BUFFERS, false);
    if (!ret)
        ret = setup_queue(m, &m->capture, OUTPUT_BUFFERS, false);
    for (unsigned i = 0; !ret && i < m->capture.count; i++)
        ret = queue_buffer(m, &m->capture, i, 0, NO_STAMP);
    if (!ret)
        ret = stream(m->fd, &m->output, true);
    return ret ? ret : stream(m->fd, &m->capture, true);
}

/* the surface's NV12 into the encoder's buffer, plane for plane at its stride */
static int copy_input(const struct m2m *m, unsigned index, struct backing *b,
                       unsigned height)
{
    const struct m2m_queue *q = &m->output;
    const struct m2m_buffer *dst = &q->buffers[index];
    bool two_planes = num_planes(m, q) == 2;
    unsigned pitch = bytes_per_line(m, q, 0);
    uint8_t *luma = dst->map[0];
    uint8_t *chroma = two_planes ? dst->map[1] : luma + (size_t)pitch * format_height(m, q);
    unsigned chroma_pitch = bytes_per_line(m, q, two_planes);
    unsigned bytes = pitch < b->pitch ? pitch : b->pitch;
    const uint8_t *map = backing_map(b);
    if (!map)
        return -ENOMEM;
    for (unsigned row = 0; row < height; row++)
        memcpy(luma + (size_t)row * pitch, map + (size_t)row * b->pitch, bytes);
    for (unsigned row = 0; row < (height + 1) / 2; row++)
        memcpy(chroma + (size_t)row * chroma_pitch, map + b->chroma_offset + (size_t)row * b->pitch,
               bytes);
    return 0;
}

static bool laid_out_as_input(const struct m2m *m, const struct backing *b)
{
    unsigned pitch = bytes_per_line(m, &m->output, 0);
    return b->pitch == pitch && b->chroma_offset == (size_t)pitch * format_height(m, &m->output) &&
           b->size >= m->output.format.fmt.pix.sizeimage;
}

/* the surface's memory itself where it is laid out as the encoder reads, else a copy in ours */
static int queue_imported_input(struct m2m *m, unsigned index, struct backing *b, unsigned height)
{
    struct m2m_buffer *own = &m->output.buffers[index];
    int fd = b->fd;
    if (!laid_out_as_input(m, b)) {
        struct dma_buf_sync sync = { .flags = DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE };
        ioctl(own->fds[0], DMA_BUF_IOCTL_SYNC, &sync);
        int ret = copy_input(m, index, b, height);
        sync.flags = DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE;
        ioctl(own->fds[0], DMA_BUF_IOCTL_SYNC, &sync);
        if (ret < 0)
            return ret;
        fd = own->fds[0];
    }
    struct v4l2_buffer buffer = { .index = index, .type = m->output.type,
                                  .memory = V4L2_MEMORY_DMABUF, .m.fd = fd,
                                  .length = (unsigned)(fd == b->fd ? b->size : own->length[0]),
                                  .bytesused = m->output.format.fmt.pix.sizeimage };
    if (ioctl(m->fd, VIDIOC_QBUF, &buffer) < 0)
        return -errno;
    own->queued = true;
    return 0;
}

static int m2m_encode(struct context *ctx, struct surface *input, bool idr, struct annexb *out)
{
    struct m2m *m = ctx->engine;
    struct v4l2_plane planes[VIDEO_MAX_PLANES];
    struct v4l2_buffer buffer;
    struct pollfd pfd = { .fd = m->fd, .events = POLLIN };
    int index = free_output(m), ret;

    while (index < 0 && !dequeue_buffer(m, &m->output, &buffer, planes))
        index = buffer.index;
    if (index < 0)
        return -EAGAIN;
    if (idr)
        set_control(m->fd, V4L2_CID_MPEG_VIDEO_FORCE_KEY_FRAME, 1);
    if (m->imports_input) {
        if ((ret = queue_imported_input(m, index, input->backing, input->height)) < 0)
            return ret;
    } else if ((ret = copy_input(m, index, input->backing, input->height)) < 0 ||
               (ret = queue_buffer(m, &m->output, index, WHOLE_PLANES, NO_STAMP)) < 0) {
        return ret;
    }
    if (poll(&pfd, 1, ENCODE_WAIT_MS) <= 0 || dequeue_buffer(m, &m->capture, &buffer, planes))
        return -ETIMEDOUT;
    ret = annexb_append_raw(out, m->capture.buffers[buffer.index].map[0], planes[0].bytesused);
    queue_buffer(m, &m->capture, buffer.index, 0, NO_STAMP);
    return ret;
}

/* a larger picture takes longer: a 4K one, four times a 1080p one's */
static uint64_t quiet_ms(const struct context *ctx)
{
    const struct m2m *m = ctx->engine;
    unsigned pictures = ctx->width * ctx->height / FULL_HD_PIXELS;
    return QUIET_MS * (pictures > 1 ? pictures : 1) * (m->started ? 1 : FIRST_PICTURE_QUIET);
}

/* the decoder holds pictures until later packets come, which a client waiting on one never sends:
 * once it is quiet it is drained, every picture it holds comes out, and the stream goes on in a new
 * session, its headers sent again. Meson's ends at a drain: V4L2_DEC_CMD_START does not resume it. */
static int m2m_sync(struct driver *drv, struct context *ctx, VASurfaceID id, bool last)
{
    struct m2m *m = ctx->engine;
    int ret;
    if (!m)
        return -ENODEV;
    ret = service(drv, m, id, false, 0);
    if (m->aborted)
        return -ENODATA;
    if (ret)
        return ret < 0 ? ret : 0;
    if (!reorders(ctx) && place_in_due(m, id) == m->num_due)
        return -ENODATA;
    /* STOP starts no drain while CAPTURE is not streaming: no LAST would come */
    if (!m->capture.streaming ||
        (!last && (!reorders(ctx) || monotonic_ms() - m->active_ms < quiet_ms(ctx))))
        return 0;
    if ((ret = free_capture(drv, m)) < 0)
        return ret;
    /* a decoder that cannot drain now, as Cedrus's JPEG, may still hand the picture out */
    if (decoder_command(m, V4L2_DEC_CMD_STOP) < 0)
        return (ret = service(drv, m, id, false, SYNC_WAIT_MS)) > 0 ? 0 : ret ? ret : -ETIMEDOUT;
    ret = service(drv, m, VA_INVALID_ID, false, SYNC_WAIT_MS);
    /* the old session stays while surfaces hold its pictures */
    int reopened = reopen(drv, ctx);
    if (ret != -EPIPE)
        return ret < 0 ? ret : -ETIMEDOUT;
    return reopened;
}

const struct backend backend_v4l2m2m = {
    .name = "v4l2m2m",
    .init = m2m_init,
    .uninit = m2m_uninit,
    .decoder_open = m2m_decoder_open,
    .decode = m2m_decode,
    .decoder_close = m2m_close,
    /* meson-codecs 0017: the HEVC and VP9 cores scale; the others have no scaler */
    .scaled_codecs = 1u << CODEC_HEVC | 1u << CODEC_VP9,
    .max_scale_factor = 4,
    .sync = m2m_sync,
    .lends_pictures = true,
    .encoder_open = m2m_encoder_open,
    .encode = m2m_encode,
    .encoder_close = m2m_close,
};
