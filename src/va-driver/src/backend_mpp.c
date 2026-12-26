/*
 * Rockchip MPP: the rebuilt bitstream into libmpp's decoder, which hands each picture out once
 * decoded (MPP_DEC_SET_IMMEDIATE_OUT), into cacheable buffers it allocates as it needs them: a
 * picture a surface holds keeps its buffer. Encode through MPP's encoder, reading the surface's own dma-buf.
 * MPP decodes 10-bit only as NV15: a P010 surface exports it as it is, for display planes; a client
 * that shows 8-bit only has VideoProc narrow it. The CPU copies 8-bit pictures into surfaces' memory.
 */
#include <errno.h>
#include <linux/dma-buf.h>
#include <pthread.h>
#include <stdbool.h>
#include <sys/ioctl.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include <drm_fourcc.h>
#include <rockchip/mpp_log.h>
#include <rockchip/rk_mpi.h>
#include <rockchip/rk_venc_cfg.h>
/* MPP's own per-SoC table, linked in statically */
#include <rockchip/mpp_soc.h>

#include "driver.h"
#include "gpu.h"
#include "rga.h"
#include "settings.h"


#ifndef DRM_FORMAT_NV15
#define DRM_FORMAT_NV15 fourcc_code('N', 'V', '1', '5')
#endif
#define OUTPUT_TIMEOUT_MS 200
/* surfaces a context decodes into, as many as a client's pool may hold, and spares */
#define MAX_COMMITTED 64
/* refused packets, each after a frame wait, before a decode gives up */
#define MAX_PUT_TRIES 10
#define B_REFERENCES 2
/* B pictures in a row, more than any stream sends between two references */
#define B_RUN_LIMIT 4096
/* MPP's AFBC (MPP_FRAME_FBC_AFBC_V2), as mpp_buf_slot.c sizes it on a Linux build */
#define MPP_AFBC DRM_FORMAT_MOD_ARM_AFBC(AFBC_FORMAT_MOD_BLOCK_SIZE_16x16 | AFBC_FORMAT_MOD_SPARSE)
#define AFBC_BLOCK_PIXELS 256
#define AFBC_HEADER_BYTES 16
/* up to 1080p memory carries every picture linear, which the GPU can draw too */
#define LINEAR_PIXELS_MAX (1920 * 1088)
/* a 4:2:0 block's slot, 128-byte aligned */
#define AFBC_BLOCK_BYTES 384
#define AFBC_10_BIT_BLOCK_BYTES 512
/* H.264's and HEVC's pictures start 4 rows down, 16 rows past the picture for deblocking */
#define AFBC_TOP_ROWS 4
#define AFBC_EXTRA_ROWS 16
/* rows aligned past any codec's own, so a buffer is never short */
#define AFBC_ROW_ALIGN 64
/* more pictures or size changes than any DPB holds, out of one call: MPP is looping, not working */
#define MAX_TAKES 64
/* a JPEG decoded, or the engine is gone */
#define JPEG_WAIT_MS 2000
#define STAMP_BEGUN_SHIFT 32
#define PACKET_TIMEOUT_MS 2000
#define H264_LEVEL_5_1 51
#define H264_PROFILE_BASELINE 66
#define H264_PROFILE_MAIN 77
#define H264_PROFILE_HIGH 100

/* shared with the pictures it handed out, whose buffers MPP owns: they may outlive the context */
/* memory committed to MPP's group, all held by the driver but the one MPP is to decode the next
 * picture into: the target surface's, or a spare where MPP still reads the target's memory or no
 * surface takes MPP's layout */
struct committed {
    int fd;
    struct backing_layout layout;
    MppBuffer buffer;
    bool spare;
};

struct mpp_decoder {
    MppCtx ctx;
    MppApi *mpi;
    /* surfaces' own memory where MPP decodes into it; else CPU-cacheable buffers MPP allocates,
     * which the CPU unpacks NV15 and copies pictures out of */
    MppBufferGroup group;
    bool into_surfaces;
    /* VP9's rows padded to an odd multiple of 256 bytes, which no surface's pitch is */
    bool pads_rows;
    struct committed committed[MAX_COMMITTED];
    unsigned num_committed;
    /* left free for the picture last submitted, until MPP took it */
    struct committed *released;
    /* MPP's pictures', as its last size change gave it: none taken before that */
    struct backing_layout layout;
    /* MPP's end-of-stream frame came: nothing more will */
    bool ended;
    /* pictures MPP may predict from since its last reset, up to a B picture's two */
    unsigned references;
    /* pictures in the order MPP hands them out: a reference after the one before it, a B picture
     * between the two references it is shown between; one placed before the latest out and not
     * out itself is lost */
    uint64_t references_sent;
    uint64_t b_since_reference;
    uint64_t latest_out;
    unsigned refs;
};

struct mpp_encoder {
    MppCtx ctx;
    MppApi *mpi;
    MppEncCfg cfg;
    unsigned width;
    unsigned height;
    /* the input's layout, as MPP was last told it */
    unsigned pitch;
    unsigned rows;
};

struct mpp_picture {
    struct engine_picture base;
    MppFrame frame;
    struct mpp_decoder *decoder;
};

#define VLD VAEntrypointVLD
#define ENC VAEntrypointEncSlice

/* what MPP may run; init keeps what this SoC's clients do */
static const struct mpp_candidate {
    VAProfile profile;
    VAEntrypoint entrypoint;
    bool ten_bit;
} mpp_candidates[] = {
    { VAProfileH264ConstrainedBaseline, VLD, false },
    { VAProfileH264Main, VLD, false },
    { VAProfileH264High, VLD, false },
    { VAProfileHEVCMain, VLD, false },
    { VAProfileHEVCMain10, VLD, true },
    { VAProfileVP9Profile0, VLD, false },
    { VAProfileVP9Profile2, VLD, true },
    { VAProfileVP8Version0_3, VLD, false },
    { VAProfileMPEG2Simple, VLD, false },
    { VAProfileMPEG2Main, VLD, false },
    { VAProfileMPEG4Simple, VLD, false },
    { VAProfileMPEG4AdvancedSimple, VLD, false },
    { VAProfileH263Baseline, VLD, false },
    { VAProfileJPEGBaseline, VLD, false },
    { VAProfileH264ConstrainedBaseline, ENC, false },
    { VAProfileH264Main, ENC, false },
    { VAProfileH264High, ENC, false },
    { VAProfileHEVCMain, ENC, false },
    { VAProfileJPEGBaseline, VAEntrypointEncPicture, false },
};

#define NUM_CANDIDATES (sizeof(mpp_candidates) / sizeof(mpp_candidates[0]))
/* MPP's own device: its clients are reached through it */
#define MPP_SERVICE "/dev/mpp_service"
#define NUM_DEC_CLIENTS (sizeof(((MppSocInfo *)0)->dec_caps) / sizeof(MppDecHwCap *))
#define NUM_ENC_CLIENTS (sizeof(((MppSocInfo *)0)->enc_caps) / sizeof(MppEncHwCap *))
/* the quality factors MPP's JPEG encoder takes */
#define JPEG_QUALITY_MIN 1
#define JPEG_QUALITY_MAX 99
/* MPP's JPEG pictures: rows and lines padded to 16, room for 4:2:2 before the NV12 it is told */
#define JPEG_ALIGN 16
#define JPEG_BYTES_PER_PIXEL 2

static bool is_ten_bit(VAProfile profile)
{
    return profile == VAProfileHEVCMain10 || profile == VAProfileVP9Profile2;
}

/* H.264, HEVC and VP9: what MPP writes as AFBC a plane was seen to show */
static bool has_afbc(VAProfile profile)
{
    return profile == VAProfileH264ConstrainedBaseline || profile == VAProfileH264Main ||
           profile == VAProfileH264High || profile == VAProfileHEVCMain ||
           profile == VAProfileVP9Profile0 || is_ten_bit(profile);
}

static unsigned align_up(unsigned value, unsigned alignment)
{
    return (value + alignment - 1) & ~(alignment - 1);
}

static MppCodingType coding_of(VAProfile profile)
{
    switch (profile) {
    case VAProfileHEVCMain:
    case VAProfileHEVCMain10:
        return MPP_VIDEO_CodingHEVC;
    case VAProfileVP9Profile0:
    case VAProfileVP9Profile2:
        return MPP_VIDEO_CodingVP9;
    case VAProfileVP8Version0_3:
        return MPP_VIDEO_CodingVP8;
    case VAProfileMPEG2Simple:
    case VAProfileMPEG2Main:
        return MPP_VIDEO_CodingMPEG2;
    case VAProfileMPEG4Simple:
    case VAProfileMPEG4AdvancedSimple:
        return MPP_VIDEO_CodingMPEG4;
    case VAProfileH263Baseline:
        return MPP_VIDEO_CodingH263;
    case VAProfileJPEGBaseline:
        return MPP_VIDEO_CodingMJPEG;
    default:
        return MPP_VIDEO_CodingAVC;
    }
}

/* by the switch, for a client that lists no modifier: H.264, 40 a second at 4K, keeps up linear, and
 * in 10 bits nobody would tell the decoder that its client draws the video */
static bool afbc_wanted(const struct driver *drv, VAProfile profile, unsigned width,
                        unsigned height)
{
    return drv->afbc && has_afbc(profile) && coding_of(profile) != MPP_VIDEO_CodingAVC &&
           width * height > LINEAR_PIXELS_MAX &&
           (!is_ten_bit(profile) || gpu_takes_ten_bit_afbc(drv->render_fd, MPP_AFBC));
}

static bool takes_coding(uint32_t cap_coding, MppCodingType coding)
{
    int index = mpp_coding_to_index(coding);
    return index > 0 && index < 32 && cap_coding & 1u << index;
}

/* the candidate where one of this SoC's clients runs it; its size is the engine's, which MPP
 * refuses past at configure time: MPP's 4K and 8K flags only label a client */
static bool offer_of(const MppSocInfo *soc, const struct mpp_candidate *c, struct offer *o)
{
    MppCodingType coding = coding_of(c->profile);
    *o = (struct offer){ .profile = c->profile, .entrypoint = c->entrypoint };
    bool runs = false;
    for (size_t i = 0; c->entrypoint == VLD && i < NUM_DEC_CLIENTS; i++) {
        const MppDecHwCap *cap = soc->dec_caps[i];
        runs |= cap && takes_coding(cap->cap_coding, coding) && (!c->ten_bit || cap->cap_10bit);
    }
    bool encode = c->entrypoint != VLD;
    if (encode)
        o->rate_controls = VA_RC_CQP | VA_RC_CBR | VA_RC_VBR;
    for (size_t i = 0; encode && i < NUM_ENC_CLIENTS; i++) {
        const MppEncHwCap *cap = soc->enc_caps[i];
        runs |= cap && takes_coding(cap->cap_coding, coding);
    }
    return runs;
}

/* MPP knows per SoC which clients it has and what each takes */
/* the 2D engine, one a process: open before a client's sandbox closes over it */
static int narrower = -1;

static int mpp_backend_init(struct driver *drv)
{
    static struct offer offers[NUM_CANDIDATES];
    unsigned kept = 0;
    if (access(MPP_SERVICE, F_OK))
        return -ENODEV;
    const MppSocInfo *soc = mpp_get_soc_info();
    /* a client's stderr gets MPP's warnings and errors, not its every step */
    mpp_set_log_level(MPP_LOG_WARN);
    for (size_t i = 0; soc && i < NUM_CANDIDATES; i++)
        kept += offer_of(soc, &mpp_candidates[i], &offers[kept]);
    for (size_t i = 0; soc && i < NUM_DEC_CLIENTS; i++)
        if (soc->dec_caps[i] && soc->dec_caps[i]->cap_fbc)
            drv->compressed_modifier = MPP_AFBC;
    drv->offers = offers;
    drv->num_offers = kept;
    if (narrower < 0)
        narrower = rga_open();
    return kept ? 0 : -ENODEV;
}

static void mpp_backend_uninit(struct driver *drv)
{
}

static void decoder_put(struct mpp_decoder *d)
{
    if (--d->refs)
        return;
    if (d->ctx)
        mpp_destroy(d->ctx);
    for (unsigned i = 0; i < d->num_committed; i++)
        if (&d->committed[i] != d->released)
            mpp_buffer_put(d->committed[i].buffer);
    if (d->group)
        mpp_buffer_group_put(d->group);
    for (unsigned i = 0; i < d->num_committed; i++)
        if (d->committed[i].spare)
            dmabuf_free(d->committed[i].fd, d->committed[i].layout.size);
    free(d);
}

static void mpp_decoder_close(struct context *ctx)
{
    struct mpp_decoder *d = ctx->engine;
    if (!d)
        return;
    if (d->mpi)
        d->mpi->reset(d->ctx);
    decoder_put(d);
    ctx->engine = NULL;
}

static int mpp_decoder_open(struct driver *drv, struct context *ctx)
{
    struct mpp_decoder *d = calloc(1, sizeof(*d));
    RK_U32 immediate = 1;
    RK_U32 split = 0;
    RK_S64 timeout = OUTPUT_TIMEOUT_MS;

    if (!d)
        return -ENOMEM;
    d->refs = 1;
    d->references = B_REFERENCES;
    ctx->engine = d;
    bool asked = ctx->targets_take_compressed && has_afbc(ctx->config->offer->profile);
    bool compressed =
        asked || afbc_wanted(drv, ctx->config->offer->profile, ctx->width, ctx->height);
    ctx->compressed = compressed;
    /* linear, 10-bit comes out as NV15, which no surface takes as it is */
    d->into_surfaces = (compressed || !is_ten_bit(ctx->config->offer->profile)) &&
                       ctx->config->offer->profile != VAProfileJPEGBaseline;
    d->pads_rows = coding_of(ctx->config->offer->profile) == MPP_VIDEO_CodingVP9;
    if (mpp_create(&d->ctx, &d->mpi) != MPP_OK ||
        /* read as the parser starts: before mpp_init */
        d->mpi->control(d->ctx, MPP_DEC_SET_IMMEDIATE_OUT, &immediate) != MPP_OK ||
        /* each packet is one whole picture: none waits for the next one's start code */
        d->mpi->control(d->ctx, MPP_DEC_SET_PARSER_SPLIT_MODE, &split) != MPP_OK ||
        mpp_init(d->ctx, MPP_CTX_DEC, coding_of(ctx->config->offer->profile)) != MPP_OK ||
        d->mpi->control(d->ctx, MPP_SET_OUTPUT_TIMEOUT, &timeout) != MPP_OK ||
        /* MPP syncs each picture out of a cached group of its own for the CPU; the driver's
         * memory it leaves alone, and a reader syncs it */
        (ctx->config->codec->kind != CODEC_JPEG
             ? mpp_buffer_group_get_external(&d->group, MPP_BUFFER_TYPE_EXT_DMA)
             : mpp_buffer_group_get_internal(&d->group,
                                             MPP_BUFFER_TYPE_DRM | MPP_BUFFER_FLAGS_CACHABLE)) !=
            MPP_OK ||
        d->mpi->control(d->ctx, MPP_DEC_SET_EXT_BUF_GROUP, d->group) != MPP_OK)
        return -ENODEV;
    MppFrameFormat afbc = MPP_FRAME_FBC_AFBC_V2;
    if (compressed && d->mpi->control(d->ctx, MPP_DEC_SET_OUTPUT_FORMAT, &afbc) != MPP_OK)
        return -ENOTSUP;
    /* a JPEG's 4:2:2 or 4:4:4 converted by the engine to the NV12 a surface takes */
    MppFrameFormat nv12 = MPP_FMT_YUV420SP;
    if (ctx->config->codec->kind == CODEC_JPEG &&
        d->mpi->control(d->ctx, MPP_DEC_SET_OUTPUT_FORMAT, &nv12) != MPP_OK)
        return -ENOTSUP;
    return 0;
}

static void release_mpp_picture(struct engine_picture *picture)
{
    struct mpp_picture *p = (struct mpp_picture *)picture;
    mpp_frame_deinit(&p->frame);
    decoder_put(p->decoder);
    free(p);
}

static bool is_ten_bit_frame(MppFrame frame)
{
    return (mpp_frame_get_fmt(frame) & MPP_FRAME_FMT_MASK) == MPP_FMT_YUV420SP_10BIT;
}

static struct engine_picture *picture_of(struct mpp_decoder *d, MppFrame frame, bool ten_bit)
{
    MppBuffer buffer = mpp_frame_get_buffer(frame);
    struct mpp_picture *p = calloc(1, sizeof(*p));
    unsigned pitch = mpp_frame_get_hor_stride(frame);
    unsigned rows = mpp_frame_get_ver_stride(frame);
    if (!p || !buffer)
        return free(p), NULL;
    p->frame = frame;
    p->decoder = d;
    d->refs++;
    p->base = (struct engine_picture){
        .drm_format = ten_bit ? DRM_FORMAT_NV15 : DRM_FORMAT_NV12,
        .modifier = DRM_FORMAT_MOD_LINEAR,
        .width = mpp_frame_get_width(frame),
        .height = mpp_frame_get_height(frame),
        .num_objects = 1,
        .fds = { mpp_buffer_get_fd(buffer) },
        .sizes = { mpp_buffer_get_size(buffer) },
        .plane_offset = { 0, pitch * rows },
        .plane_pitch = { pitch, pitch },
        .release = release_mpp_picture,
    };
    if (MPP_FRAME_FMT_IS_AFBC(mpp_frame_get_fmt(frame))) {
        p->base.drm_format = ten_bit ? DRM_FORMAT_YUV420_10BIT : DRM_FORMAT_YUV420_8BIT;
        p->base.modifier = MPP_AFBC;
        p->base.top_offset = mpp_frame_get_offset_y(frame);
        p->base.plane_offset[1] = 0;
        p->base.plane_pitch[0] = afbc_pitch(mpp_frame_get_fbc_hdr_stride(frame), ten_bit);
        p->base.plane_pitch[1] = 0;
    }
    return &p->base;
}

/* how long a frame is waited for: 0 takes only what is out */
static void set_wait(struct mpp_decoder *d, RK_S64 ms)
{
    d->mpi->control(d->ctx, MPP_SET_OUTPUT_TIMEOUT, &ms);
}

static void sync_dmabuf(int fd, uint64_t flags)
{
    struct dma_buf_sync sync = { .flags = flags };
    ioctl(fd, DMA_BUF_IOCTL_SYNC, &sync);
}

static struct committed *committed_of(struct mpp_decoder *d, int fd)
{
    for (unsigned i = 0; i < d->num_committed; i++)
        if (d->committed[i].fd == fd)
            return &d->committed[i];
    return NULL;
}

/* committed held, as importing leaves it */
static struct committed *commit(struct mpp_decoder *d, int fd, const struct backing_layout *layout,
                                bool spare)
{
    size_t size = layout->size;
    if (d->num_committed == MAX_COMMITTED)
        return NULL;
    MppBufferInfo info = { .type = MPP_BUFFER_TYPE_EXT_DMA, .fd = fd, .size = size,
                           .index = (RK_S32)d->num_committed };
    struct committed *c = &d->committed[d->num_committed];
    /* the CPU's lines from allocating it written back and dropped: evicted later, they would land
     * on what the decoder wrote */
    sync_dmabuf(fd, DMA_BUF_SYNC_START | DMA_BUF_SYNC_RW);
    sync_dmabuf(fd, DMA_BUF_SYNC_END | DMA_BUF_SYNC_RW);
    if (mpp_buffer_import_with_tag(d->group, &info, &c->buffer, "tvb", __func__) != MPP_OK)
        return NULL;
    *c = (struct committed){ .fd = fd, .layout = *layout, .buffer = c->buffer, .spare = spare };
    d->num_committed++;
    return c;
}

/* MPP takes it for a picture as its last size change lays pictures out; a spare is copied from */
static bool fits(const struct mpp_decoder *d, const struct committed *c)
{
    return c->layout.size >= d->layout.size &&
           (c->spare || (c->layout.pitch == d->layout.pitch &&
                         c->layout.chroma_offset == d->layout.chroma_offset));
}

/* left free unless MPP still holds it */
static bool release(struct mpp_decoder *d, struct committed *c)
{
    mpp_buffer_put(c->buffer);
    if (mpp_buffer_group_unused(d->group) > 0) {
        d->released = c;
        return true;
    }
    mpp_buffer_inc_ref(c->buffer);
    return false;
}

static int release_spare(struct mpp_decoder *d, size_t size)
{
    for (unsigned i = 0; i < d->num_committed; i++)
        if (d->committed[i].spare && fits(d, &d->committed[i]) && release(d, &d->committed[i]))
            return 0;
    int fd = dmabuf_alloc(size);
    if (fd < 0)
        return -errno;
    const struct backing_layout any = { .size = size };
    struct committed *c = commit(d, fd, &any, true);
    if (!c) {
        dmabuf_free(fd, size);
        return -ENOBUFS;
    }
    return release(d, c) ? 0 : -EBUSY;
}

/* MPP's VP9 picture: rows an odd multiple of 256 bytes, 8 aligned in height, and a buffer of 1.8
 * times the luma */
#define VP9_PITCH_UNIT 256
#define VP9_ROW_ALIGN 8
#define VP9_SIZE_NUM 9
#define VP9_SIZE_DEN 5

/* a JPEG as jpegd writes NV12, 16 aligned, in room for the 4:2:2 it may decode first */
static struct backing_layout jpeg_layout(unsigned width, unsigned height)
{
    unsigned pitch = align_up(width, JPEG_ALIGN);
    unsigned luma = pitch * align_up(height, JPEG_ALIGN);
    return (struct backing_layout){ .pitch = pitch, .chroma_offset = luma,
                                    .size = (size_t)luma * JPEG_BYTES_PER_PIXEL };
}

/* the AFBC MPP decodes into, before it says: VOP2 takes the header row stride as the pitch */
static struct backing_layout afbc_layout(VAProfile profile, unsigned width, unsigned height)
{
    unsigned stride = align_up(width, AFBC_HDR_ALIGN);
    unsigned rows = align_up(height, AFBC_ROW_ALIGN) + AFBC_EXTRA_ROWS;
    unsigned blocks = stride * rows / AFBC_BLOCK_PIXELS;
    bool ten_bit = is_ten_bit(profile);
    unsigned size = align_up(blocks * AFBC_HEADER_BYTES, AFBC_HDR_ALIGN) +
                    blocks * (ten_bit ? AFBC_10_BIT_BLOCK_BYTES : AFBC_BLOCK_BYTES);
    return (struct backing_layout){ .pitch = afbc_pitch(width, ten_bit),
                                    .size = align_up(size, (unsigned)sysconf(_SC_PAGESIZE)),
                                    .modifier = MPP_AFBC,
                                    .top_offset = coding_of(profile) == MPP_VIDEO_CodingVP9
                                                      ? 0
                                                      : AFBC_TOP_ROWS };
}

static bool plan_mpp_layout(const struct driver *drv, uint32_t fourcc, unsigned width, unsigned height,
                            struct backing_layout *out)
{
    VAProfile decoding = drv->decoding;
    uint32_t as_decoded = is_ten_bit(decoding) ? VA_FOURCC_P010 : VA_FOURCC_NV12;
    if (fourcc == as_decoded && afbc_wanted(drv, decoding, width, height)) {
        *out = afbc_layout(decoding, width, height);
        return true;
    }
    if (fourcc != VA_FOURCC_NV12)
        return false;
    if (decoding == VAProfileJPEGBaseline) {
        *out = jpeg_layout(width, height);
        return true;
    }
    if (decoding != VAProfileVP9Profile0)
        return false;
    unsigned units = (width + VP9_PITCH_UNIT - 1) / VP9_PITCH_UNIT;
    unsigned pitch = (units | 1) * VP9_PITCH_UNIT;
    unsigned luma = pitch * align_up(height, VP9_ROW_ALIGN);
    *out = (struct backing_layout){ .pitch = pitch, .chroma_offset = luma,
                                    .size = (size_t)luma * VP9_SIZE_NUM / VP9_SIZE_DEN };
    return true;
}

static bool laid_out_as_mpp(const struct mpp_decoder *d, const struct backing *b)
{
    return b->size >= d->layout.size && b->pitch == d->layout.pitch &&
           b->chroma_offset == d->layout.chroma_offset && b->modifier == d->layout.modifier &&
           b->top_offset == d->layout.top_offset;
}

/* where MPP pads rows, memory the client has not seen is laid out again as MPP decodes, so the
 * picture lands in it and needs no copy; none once a surface was exported, as a client may take
 * that layout for every surface's */
static int ensure_mpp_backing(const struct driver *drv, const struct mpp_decoder *d,
                              struct surface *s)
{
    /* AFBC has no other layout to be exported in */
    bool compressed = d->layout.modifier != DRM_FORMAT_MOD_LINEAR;
    if (!compressed && (!d->pads_rows || !d->layout.size || drv->layout_seen))
        return surface_ensure_backing(s);
    if (s->backing && !laid_out_as_mpp(d, s->backing))
        surface_drop_unseen_backing(s);
    if (s->backing)
        return surface_ensure_backing(s);
    int fd = dmabuf_alloc(d->layout.size);
    struct backing_layout layout = d->layout;
    layout.allocated = true;
    return fd < 0 ? -errno : surface_adopt_backing(s, fd, &layout);
}

/* the target's memory left alone free in MPP's group, so MPP decodes into it, where it is laid
 * out as MPP lays out pictures */
static int release_target(const struct driver *drv, struct mpp_decoder *d, struct surface *s)
{
    if (!d->into_surfaces)
        return release_spare(d, d->layout.size);
    int ret = ensure_mpp_backing(drv, d, s);
    if (ret)
        return ret;
    const struct backing *b = s->backing;
    const struct backing_layout layout = { .pitch = b->pitch,
                                           .chroma_offset = b->chroma_offset,
                                           .size = b->size };
    struct committed *target = committed_of(d, b->fd);
    if (!target && !(target = commit(d, b->fd, &layout, false)))
        return -ENOBUFS;
    if (fits(d, target) && release(d, target))
        return 0;
    return release_spare(d, d->layout.size);
}

static int take_frame(struct driver *drv, struct mpp_decoder *d, VASurfaceID wanted, bool *got);

/* the memory last released held again once MPP took it, so that no later picture lands in it after
 * MPP lets go; done before the next is released, so MPP starts a picture while the client works.
 * One free at a time: MPP takes the first it freed, so each picture lands in its target's. What
 * came out meanwhile taken, as MPP may first want its size change acknowledged. */
static int hold_taken(struct driver *drv, struct mpp_decoder *d, VASurfaceID id, bool *got)
{
    int ret = 0;
    for (unsigned waited = 0; ret >= 0 && d->released; waited++) {
        /* taken, or left free before a size change MPP then announced and too small for it, or
         * never taken: held again either way */
        if (mpp_buffer_group_unused(d->group) == 0 || !fits(d, d->released) ||
            waited == OUTPUT_TIMEOUT_MS) {
            mpp_buffer_inc_ref(d->released->buffer);
            d->released = NULL;
            break;
        }
        set_wait(d, 0);
        if ((ret = take_frame(drv, d, id, got)) == 0)
            usleep(1000);
    }
    return ret;
}

/* the target's memory released once MPP's layout is known: the first picture's size change may
 * come only as MPP parses it */
static int release_when_laid_out(struct driver *drv, struct mpp_decoder *d, struct surface *s,
                                 VASurfaceID id, bool *got)
{
    int ret = 0;
    for (unsigned waited = 0; ret >= 0 && !d->released; waited++) {
        if (d->layout.size)
            return release_target(drv, d, s);
        if (waited == OUTPUT_TIMEOUT_MS)
            return 0;
        set_wait(d, 0);
        if ((ret = take_frame(drv, d, id, got)) == 0)
            usleep(1000);
    }
    return ret;
}

/* a packet's timestamp, which its picture brings back: the surface, and which picture begun on it */
static RK_S64 stamp_of(VASurfaceID id, const struct surface *s)
{
    return (RK_S64)((uint64_t)s->begun << STAMP_BEGUN_SHIFT | id);
}

/* the surface a picture was sent for, unless a later picture was begun on it since */
static struct surface *surface_stamped(struct driver *drv, RK_S64 stamp)
{
    VASurfaceID id = (VASurfaceID)stamp;
    struct surface *s = surface_of(drv, id);
    return s && stamp_of(id, s) == stamp ? s : NULL;
}

/* one picture out of MPP, bound to the surface it was decoded for, got once the wanted surface's
 * came; a size change acknowledged: 1 when something came out, 0 when nothing did */
static int take_frame(struct driver *drv, struct mpp_decoder *d, VASurfaceID wanted, bool *got)
{
    MppFrame frame = NULL;
    if (d->mpi->decode_get_frame(d->ctx, &frame) != MPP_OK || !frame)
        return 0;
    d->ended |= mpp_frame_get_eos(frame);
    if (mpp_frame_get_info_change(frame)) {
        unsigned pitch = mpp_frame_get_hor_stride(frame);
        d->layout = (struct backing_layout){ .pitch = pitch,
                                             .chroma_offset = pitch * mpp_frame_get_ver_stride(frame),
                                             .size = mpp_frame_get_buf_size(frame) };
        if (MPP_FRAME_FMT_IS_AFBC(mpp_frame_get_fmt(frame)))
            d->layout = (struct backing_layout){
                .pitch = afbc_pitch(mpp_frame_get_fbc_hdr_stride(frame),
                                    is_ten_bit_frame(frame)),
                .size = mpp_frame_get_buf_size(frame),
                .modifier = MPP_AFBC,
                .top_offset = mpp_frame_get_offset_y(frame),
            };
        mpp_frame_deinit(&frame);
        return d->mpi->control(d->ctx, MPP_DEC_SET_INFO_CHANGE_READY, NULL) == MPP_OK ? 1 : -EIO;
    }
    /* the memory released came out decoded: held again while MPP still holds it too */
    if (d->released && mpp_frame_get_buffer(frame) == d->released->buffer) {
        mpp_buffer_inc_ref(d->released->buffer);
        d->released = NULL;
    }
    struct surface *s = surface_stamped(drv, mpp_frame_get_pts(frame));
    MppFrameFormat format = mpp_frame_get_fmt(frame) & MPP_FRAME_FMT_MASK;
    bool ten_bit = is_ten_bit_frame(frame);
    /* a picture MPP decoded with errors is shown, marked damaged: its loss would end a client's
     * stream */
    bool damaged = mpp_frame_get_errinfo(frame) != 0;
    bool usable = s && !mpp_frame_get_discard(frame) &&
                  (format == MPP_FMT_YUV420SP || ten_bit);
    struct engine_picture *p = usable ? picture_of(d, frame, ten_bit) : NULL;
    if (!p) {
        mpp_frame_deinit(&frame);
        return 1;
    }
    *got |= s == surface_of(drv, wanted);
    s->damaged = damaged;
    if (s->out_order > d->latest_out)
        d->latest_out = s->out_order;
    /* held where MPP put it: memory no client has seen is dropped, not written, and a reader
     * converts the picture then */
    if (!d->into_surfaces)
        surface_drop_unseen_backing(s);
    int ret = surface_bind_picture(s, p);
    return ret < 0 ? ret : 1;
}

/* interlaced MPEG-2 and MPEG-4 came out of MPP with pictures repeated and broken, ffmpeg9's
 * decoders' alike */
static bool interlaced(const struct context *ctx)
{
    const VAPictureParameterBufferMPEG2 *mpeg2 = ctx->pic.picture_param;
    const VAPictureParameterBufferMPEG4 *mpeg4 = ctx->pic.picture_param;
    switch (ctx->config->codec->kind) {
    case CODEC_MPEG2:
        return !mpeg2->picture_coding_extension.bits.progressive_frame;
    case CODEC_MPEG4:
        return mpeg4->vol_fields.bits.interlaced;
    default:
        return false;
    }
}

static int mpp_sync(struct driver *drv, struct context *ctx, VASurfaceID id, bool last);

/* MPP's JPEG decoder takes the packet in a buffer of its own and writes a buffer handed it, through
 * the task API: the picture comes back with the task, bound to its surface at once */
static int decode_jpeg(struct driver *drv, struct mpp_decoder *d, const struct context *ctx,
                       const struct annexb *au)
{
    const struct backing_layout layout = jpeg_layout(ctx->width, ctx->height);
    struct surface *s = surface_of(drv, ctx->target);
    MppPacket packet = NULL;
    MppFrame frame = NULL, out = NULL;
    MppBuffer coded = NULL, buffer = NULL;
    MppTask task = NULL;
    int ret = -EIO;
    if (!s || mpp_buffer_get(d->group, &coded, au->size) != MPP_OK)
        return -ENOMEM;
    memcpy(mpp_buffer_get_ptr(coded), au->data, au->size);
    if (mpp_packet_init_with_buffer(&packet, coded) != MPP_OK)
        goto done;
    mpp_packet_set_length(packet, au->size);
    /* into the surface's own memory where it is laid out as jpegd writes, else a copy after */
    bool in_place = !surface_ensure_backing(s) && s->backing->pitch == layout.pitch &&
                    s->backing->chroma_offset == layout.chroma_offset &&
                    s->backing->size >= layout.size;
    if (in_place) {
        MppBufferInfo info = { .type = MPP_BUFFER_TYPE_EXT_DMA, .fd = s->backing->fd,
                               .size = s->backing->size };
        sync_dmabuf(info.fd, DMA_BUF_SYNC_START | DMA_BUF_SYNC_RW);
        sync_dmabuf(info.fd, DMA_BUF_SYNC_END | DMA_BUF_SYNC_RW);
        if (mpp_buffer_import(&buffer, &info) != MPP_OK)
            goto done;
    } else if (mpp_buffer_get(d->group, &buffer, layout.size) != MPP_OK) {
        goto done;
    }
    if (mpp_frame_init(&frame) != MPP_OK)
        goto done;
    mpp_frame_set_buffer(frame, buffer);
    if (d->mpi->poll(d->ctx, MPP_PORT_INPUT, (MppPollType)JPEG_WAIT_MS) != MPP_OK ||
        d->mpi->dequeue(d->ctx, MPP_PORT_INPUT, &task) != MPP_OK || !task)
        goto done;
    mpp_task_meta_set_packet(task, KEY_INPUT_PACKET, packet);
    mpp_task_meta_set_frame(task, KEY_OUTPUT_FRAME, frame);
    if (d->mpi->enqueue(d->ctx, MPP_PORT_INPUT, task) != MPP_OK ||
        d->mpi->poll(d->ctx, MPP_PORT_OUTPUT, (MppPollType)JPEG_WAIT_MS) != MPP_OK ||
        d->mpi->dequeue(d->ctx, MPP_PORT_OUTPUT, &task) != MPP_OK || !task)
        goto done;
    mpp_task_meta_get_frame(task, KEY_OUTPUT_FRAME, &out);
    d->mpi->enqueue(d->ctx, MPP_PORT_OUTPUT, task);
    if (out != frame || mpp_frame_get_errinfo(frame) || mpp_frame_get_discard(frame))
        goto done;
    if (in_place) {
        surface_mark_decoded(s);
        ret = 0;
        goto done;
    }
    struct engine_picture *p = picture_of(d, frame, false);
    if (!p) {
        ret = -ENOMEM;
        goto done;
    }
    frame = NULL;
    ret = surface_bind_picture(s, p);
done:
    if (frame)
        mpp_frame_deinit(&frame);
    if (buffer)
        mpp_buffer_put(buffer);
    if (packet)
        mpp_packet_deinit(&packet);
    mpp_buffer_put(coded);
    return ret;
}

/* a VP9 key frame of another size in one context, as GStreamer keeps it: the pictures in MPP taken,
 * and a decoder anew at it, as a new context gets */
static bool resized(const struct context *ctx)
{
    const VADecPictureParameterBufferVP9 *pp = ctx->pic.picture_param;
    return ctx->config->codec->kind == CODEC_VP9 && pp && !pp->pic_fields.bits.frame_type &&
           (pp->frame_width != ctx->width || pp->frame_height != ctx->height);
}

/* a picture's place in MPP's output: a B picture shown before the reference sent ahead of it */
static int place_in_out_order(struct mpp_decoder *d, struct surface *s, bool bidirectional)
{
    if (!bidirectional) {
        d->b_since_reference = 0;
        s->out_order = ++d->references_sent * B_RUN_LIMIT;
        return 0;
    }
    if (++d->b_since_reference == B_RUN_LIMIT)
        return -EINVAL;
    s->out_order = (d->references_sent - 1) * B_RUN_LIMIT + d->b_since_reference;
    return 0;
}

/* FFmpeg makes its surfaces as it needs them and creates a context with none: its first picture's
 * says what they take */
static bool asks_compressed_late(const struct context *ctx, const struct surface *target)
{
    const struct mpp_decoder *d = ctx->engine;
    bool first = !ctx->num_targets && !d->references_sent;
    return first && target && target->takes_compressed && !ctx->targets_take_compressed;
}

static int mpp_decode(struct driver *drv, struct context *ctx, const struct annexb *au)
{
    struct mpp_decoder *d = ctx->engine;
    MppPacket packet = NULL;
    bool got = false;
    int ret = 0;

    if (interlaced(ctx))
        return -ENOTSUP;
    if (asks_compressed_late(ctx, surface_of(drv, ctx->target))) {
        ctx->targets_take_compressed = true;
        mpp_decoder_close(ctx);
        if ((ret = mpp_decoder_open(drv, ctx)) < 0)
            return ret;
        d = ctx->engine;
    }
    if (ctx->config->codec->kind == CODEC_JPEG)
        return decode_jpeg(drv, d, ctx, au);
    /* MPP keeps its references past the client's flush */
    if (ctx->packet.jumped) {
        mpp_sync(drv, ctx, VA_INVALID_ID, true);
        return -ERESTART;
    }
    /* failed at once where MPP would drop it without a word, holding less than it predicts from */
    if (ctx->packet.predicted && d->references < (ctx->packet.bidirectional ? B_REFERENCES : 1))
        return -ENODATA;
    if (!ctx->packet.bidirectional && d->references < B_REFERENCES)
        d->references++;

    if (resized(ctx)) {
        const VADecPictureParameterBufferVP9 *pp = ctx->pic.picture_param;
        mpp_sync(drv, ctx, VA_INVALID_ID, true);
        mpp_decoder_close(ctx);
        ctx->width = pp->frame_width;
        ctx->height = pp->frame_height;
        if ((ret = mpp_decoder_open(drv, ctx)) < 0)
            return ret;
        d = ctx->engine;
    }
    struct surface *target = surface_of(drv, ctx->target);
    if (target && (ret = place_in_out_order(d, target, ctx->packet.bidirectional)) < 0)
        return ret;
    if (!target)
        return -EINVAL;
    if ((ret = hold_taken(drv, d, ctx->target, &got)) < 0)
        return ret;
    if (d->layout.size && (ret = release_target(drv, d, target)) < 0)
        return ret;
    if (mpp_packet_init(&packet, au->data, au->size) != MPP_OK)
        return -ENOMEM;
    mpp_packet_set_pts(packet, stamp_of(ctx->target, target));
    /* a full input queue drains as pictures come out */
    set_wait(d, OUTPUT_TIMEOUT_MS);
    for (int tries = 0; ret >= 0 && d->mpi->decode_put_packet(d->ctx, packet) != MPP_OK; tries++)
        ret = tries < MAX_PUT_TRIES ? take_frame(drv, d, ctx->target, &got) : -ETIMEDOUT;
    mpp_packet_deinit(&packet);
    /* MPP lays a stream out from its headers: a packet without one brings no layout to wait for */
    if (ret >= 0 && (d->layout.size || !ctx->packet.headerless))
        ret = release_when_laid_out(drv, d, target, ctx->target, &got);
    /* what is out already; a picture MPP still holds is sync's to wait for */
    set_wait(d, 0);
    for (int taken = 0; ret >= 0 && (ret = take_frame(drv, d, ctx->target, &got)) > 0; taken++)
        if (taken == MAX_TAKES)
            return -EIO;
    return ret < 0 ? ret : 0;
}

/* immediate output still holds a picture until the next one starts, which a client waiting on the
 * last never sends: the stream ended to MPP drains it, and MPP starts afresh */
static int mpp_sync(struct driver *drv, struct context *ctx, VASurfaceID id, bool last)
{
    struct mpp_decoder *d = ctx->engine;
    MppPacket end = NULL;
    bool got = false;
    int ret = 0;
    set_wait(d, 0);
    for (int taken = 0; !got && (ret = take_frame(drv, d, id, &got)) > 0; taken++)
        if (taken == MAX_TAKES)
            return -EIO;
    const struct surface *wanted = id == VA_INVALID_ID ? NULL : surface_of(drv, id);
    if (ret >= 0 && !got && wanted && !wanted->delivered && wanted->out_order < d->latest_out)
        return -ENODATA;
    if (ret < 0 || got || !last)
        return ret < 0 ? ret : 0;
    if (mpp_packet_init(&end, NULL, 0) != MPP_OK)
        return -ENOMEM;
    mpp_packet_set_eos(end);
    ret = d->mpi->decode_put_packet(d->ctx, end) == MPP_OK ? 0 : -EIO;
    mpp_packet_deinit(&end);
    set_wait(d, OUTPUT_TIMEOUT_MS);
    d->ended = false;
    /* a frame wait that brings nothing: MPP holds no more */
    for (int taken = 0; ret >= 0 && !got && !d->ended && taken < MAX_TAKES; taken++)
        if ((ret = take_frame(drv, d, id, &got)) == 0)
            break;
    d->mpi->reset(d->ctx);
    d->references = 0;
    /* a picture lost: the reset took the others still pending with it */
    if (id != VA_INVALID_ID)
        surfaces_give_up(drv, ctx);
    if (ctx->config->codec->restart)
        ctx->config->codec->restart(ctx->codec_state);
    return ret < 0 ? ret : got ? 0 : -ETIMEDOUT;
}

static int mpp_encoder_open(struct driver *drv, struct context *ctx, const struct encode_params *p)
{
    struct mpp_encoder *e = calloc(1, sizeof(*e));
    MppCodingType coding = coding_of(p->profile);
    MppEncHeaderMode header_mode = MPP_ENC_HEADER_MODE_EACH_IDR;
    RK_S64 timeout = PACKET_TIMEOUT_MS;

    if (!e)
        return -ENOMEM;
    ctx->engine = e;
    e->width = p->width;
    e->height = p->height;
    if (mpp_create(&e->ctx, &e->mpi) != MPP_OK || mpp_init(e->ctx, MPP_CTX_ENC, coding) != MPP_OK ||
        mpp_enc_cfg_init(&e->cfg) != MPP_OK ||
        e->mpi->control(e->ctx, MPP_ENC_GET_CFG, e->cfg) != MPP_OK)
        return -ENODEV;
    mpp_enc_cfg_set_s32(e->cfg, "prep:width", p->width);
    mpp_enc_cfg_set_s32(e->cfg, "prep:height", p->height);
    mpp_enc_cfg_set_s32(e->cfg, "prep:format", MPP_FMT_YUV420SP);
    mpp_enc_cfg_set_s32(e->cfg, "rc:fps_in_num", p->frame_rate_num);
    mpp_enc_cfg_set_s32(e->cfg, "rc:fps_in_denom", p->frame_rate_den);
    mpp_enc_cfg_set_s32(e->cfg, "rc:fps_out_num", p->frame_rate_num);
    mpp_enc_cfg_set_s32(e->cfg, "rc:fps_out_denom", p->frame_rate_den);
    mpp_enc_cfg_set_s32(e->cfg, "rc:gop", p->intra_period ? (int)p->intra_period : INT32_MAX);
    if (p->codec == CODEC_JPEG) {
        /* a JPEG's quality is its quantiser: fixed, MPP's factor the client's quality */
        int quality = p->jpeg_quality < JPEG_QUALITY_MIN   ? JPEG_QUALITY_MIN
                      : p->jpeg_quality > JPEG_QUALITY_MAX ? JPEG_QUALITY_MAX
                                                           : (int)p->jpeg_quality;
        mpp_enc_cfg_set_s32(e->cfg, "rc:mode", MPP_ENC_RC_MODE_FIXQP);
        for (const char *const *key =
                 (const char *const[]){ "jpeg:q_factor", "jpeg:qf_min", "jpeg:qf_max", NULL };
             *key; key++)
            mpp_enc_cfg_set_s32(e->cfg, *key, quality);
    } else if (p->rate_control & VA_RC_CQP) {
        mpp_enc_cfg_set_s32(e->cfg, "rc:mode", MPP_ENC_RC_MODE_FIXQP);
        for (const char *const *key = (const char *const[]){ "rc:qp_init", "rc:qp_min", "rc:qp_max",
                                                             "rc:qp_min_i", "rc:qp_max_i", NULL };
             *key; key++)
            mpp_enc_cfg_set_s32(e->cfg, *key, p->qp);
    } else {
        bool cbr = p->rate_control & VA_RC_CBR;
        unsigned target = cbr ? p->bit_rate : p->bit_rate / 100 * p->target_percent;
        mpp_enc_cfg_set_s32(e->cfg, "rc:mode", cbr ? MPP_ENC_RC_MODE_CBR : MPP_ENC_RC_MODE_VBR);
        mpp_enc_cfg_set_s32(e->cfg, "rc:bps_target", target);
        mpp_enc_cfg_set_s32(e->cfg, "rc:bps_max", p->bit_rate);
        mpp_enc_cfg_set_s32(e->cfg, "rc:bps_min", cbr ? p->bit_rate : target / 2);
    }
    mpp_enc_cfg_set_s32(e->cfg, "codec:type", coding);
    if (p->codec == CODEC_H264) {
        int profile = p->profile == VAProfileH264High ? H264_PROFILE_HIGH
                      : p->profile == VAProfileH264Main ? H264_PROFILE_MAIN
                                                        : H264_PROFILE_BASELINE;
        mpp_enc_cfg_set_s32(e->cfg, "h264:profile", profile);
        mpp_enc_cfg_set_s32(e->cfg, "h264:level", H264_LEVEL_5_1);
        mpp_enc_cfg_set_s32(e->cfg, "h264:cabac_en", profile != H264_PROFILE_BASELINE);
    }
    if (e->mpi->control(e->ctx, MPP_ENC_SET_CFG, e->cfg) != MPP_OK ||
        e->mpi->control(e->ctx, MPP_ENC_SET_HEADER_MODE, &header_mode) != MPP_OK ||
        e->mpi->control(e->ctx, MPP_SET_OUTPUT_TIMEOUT, &timeout) != MPP_OK)
        return -EINVAL;
    return 0;
}

static int mpp_encode(struct context *ctx, struct surface *input, bool idr, struct annexb *out)
{
    struct mpp_encoder *e = ctx->engine;
    const struct backing *b = input->backing;
    MppBufferInfo info = { .type = MPP_BUFFER_TYPE_EXT_DMA, .size = b->size, .fd = b->fd };
    MppBuffer buffer = NULL;
    MppFrame frame = NULL;
    MppPacket packet = NULL;
    int ret = -EIO;

    /* the surface's own dma-buf, no copy: its layout is the frame's strides, which MPP reads the
     * picture by from its configuration, not the frame */
    unsigned rows = b->chroma_offset / b->pitch;
    if (e->pitch != b->pitch || e->rows != rows) {
        mpp_enc_cfg_set_s32(e->cfg, "prep:hor_stride", b->pitch);
        mpp_enc_cfg_set_s32(e->cfg, "prep:ver_stride", rows);
        if (e->mpi->control(e->ctx, MPP_ENC_SET_CFG, e->cfg) != MPP_OK)
            return -EINVAL;
        e->pitch = b->pitch;
        e->rows = rows;
    }
    if (mpp_buffer_import(&buffer, &info) != MPP_OK || mpp_frame_init(&frame) != MPP_OK)
        goto done;
    mpp_frame_set_width(frame, e->width);
    mpp_frame_set_height(frame, e->height);
    mpp_frame_set_hor_stride(frame, b->pitch);
    mpp_frame_set_ver_stride(frame, rows);
    mpp_frame_set_fmt(frame, MPP_FMT_YUV420SP);
    mpp_frame_set_buffer(frame, buffer);
    if (idr)
        e->mpi->control(e->ctx, MPP_ENC_SET_IDR_FRAME, NULL);
    if (e->mpi->encode_put_frame(e->ctx, frame) != MPP_OK ||
        e->mpi->encode_get_packet(e->ctx, &packet) != MPP_OK || !packet)
        goto done;
    ret = annexb_append_raw(out, mpp_packet_get_pos(packet), mpp_packet_get_length(packet));
done:
    if (packet)
        mpp_packet_deinit(&packet);
    if (frame)
        mpp_frame_deinit(&frame);
    if (buffer)
        mpp_buffer_put(buffer);
    return ret;
}

static void mpp_encoder_close(struct context *ctx)
{
    struct mpp_encoder *e = ctx->engine;
    if (!e)
        return;
    if (e->cfg)
        mpp_enc_cfg_deinit(e->cfg);
    if (e->ctx)
        mpp_destroy(e->ctx);
    free(e);
    ctx->engine = NULL;
}

struct row_copy {
    uint8_t *dst;
    const uint8_t *src;
    unsigned dst_pitch, src_pitch, row_bytes, rows;
};

static void *copy_rows(void *arg)
{
    const struct row_copy *c = arg;
    if (c->dst_pitch == c->src_pitch && c->row_bytes == c->src_pitch)
        memcpy(c->dst, c->src, (size_t)c->src_pitch * c->rows);
    else
        for (unsigned row = 0; row < c->rows; row++)
            memcpy(c->dst + (size_t)row * c->dst_pitch, c->src + (size_t)row * c->src_pitch,
                   c->row_bytes);
    return NULL;
}

/* a 10-bit picture into 8 bits: 5 ms at 1080p and 20 ms at 4K, off the CPU */
static int narrow_picture(const struct engine_picture *p, const struct backing *b, unsigned width,
                          unsigned height)
{
    const struct rga_planes src = { p->fds[0], p->plane_pitch[0],
                                    p->plane_offset[1] / p->plane_pitch[0] };
    const struct rga_planes dst = { b->fd, b->pitch, b->chroma_offset / b->pitch };
    if (narrower < 0 || b->chroma_offset % b->pitch)
        return -ENOTSUP;
    return rga_narrow_nv15(narrower, &src, &dst, width, height);
}

/* its header names each block's place from its own start, so the bytes are the picture anywhere */
static int copy_compressed(const struct engine_picture *p, struct backing *b, const uint8_t *src)
{
    uint8_t *map = src && p->sizes[0] <= b->size ? backing_map(b) : NULL;
    if (!map)
        return -ENOMEM;
    size_t half = p->sizes[0] / 2;
    struct row_copy first = { map, src, half, half, half, 1 };
    struct row_copy rest = { map + half, src + half, p->sizes[0] - half, p->sizes[0] - half,
                             p->sizes[0] - half, 1 };
    pthread_t worker;

    sync_dmabuf(p->fds[0], DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
    sync_dmabuf(b->fd, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
    bool threaded = pthread_create(&worker, NULL, copy_rows, &first) == 0;
    if (!threaded)
        copy_rows(&first);
    copy_rows(&rest);
    if (threaded)
        pthread_join(worker, NULL);
    sync_dmabuf(b->fd, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    sync_dmabuf(p->fds[0], DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
    return 0;
}

/*
 * NV12 into an NV12 surface's memory by the CPU, from MPP's own mapping, unless MPP decoded into
 * the surface's memory itself: two threads copy a 4K picture in about 8 ms. NV15 goes to the
 * 2D engine, or the generic unpacking.
 */
static int cpu_copy_picture(const struct engine_picture *p, struct backing *b, uint32_t fourcc,
                            unsigned width, unsigned height)
{
    const struct mpp_picture *picture = (const struct mpp_picture *)p;
    const uint8_t *src = mpp_buffer_get_ptr(mpp_frame_get_buffer(picture->frame));
    unsigned src_pitch = p->plane_pitch[0];
    if (p->fds[0] == b->fd)
        return 0;
    if (p->modifier != DRM_FORMAT_MOD_LINEAR)
        return copy_compressed(p, b, src);
    if (fourcc == VA_FOURCC_NV12 && p->drm_format == DRM_FORMAT_NV15)
        return narrow_picture(p, b, width, height);
    if (!src || fourcc != VA_FOURCC_NV12 || p->drm_format != DRM_FORMAT_NV12)
        return -ENOTSUP;
    uint8_t *map = backing_map(b);
    if (!map)
        return -ENOMEM;
    /* the worker takes the top three quarters of the luma; this thread the rest and the chroma */
    unsigned split = height * 3 / 4;
    struct row_copy luma_top = { map, src, b->pitch, src_pitch, width, split };
    struct row_copy luma_rest = { map + (size_t)split * b->pitch,
                                  src + (size_t)split * src_pitch, b->pitch, src_pitch, width,
                                  height - split };
    struct row_copy chroma = { map + b->chroma_offset, src + p->plane_offset[1], b->pitch,
                               src_pitch, width, (height + 1) / 2 };
    pthread_t worker;

    sync_dmabuf(p->fds[0], DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
    sync_dmabuf(b->fd, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
    bool threaded = pthread_create(&worker, NULL, copy_rows, &luma_top) == 0;
    if (!threaded)
        copy_rows(&luma_top);
    copy_rows(&luma_rest);
    copy_rows(&chroma);
    if (threaded)
        pthread_join(worker, NULL);
    sync_dmabuf(b->fd, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    sync_dmabuf(p->fds[0], DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
    return 0;
}

const struct backend backend_mpp = {
    .name = "rkmpp",
    .init = mpp_backend_init,
    .uninit = mpp_backend_uninit,
    .decoder_open = mpp_decoder_open,
    .decode = mpp_decode,
    .decoder_close = mpp_decoder_close,
    .sync = mpp_sync,
    .copy_picture = cpu_copy_picture,
    .plan_layout = plan_mpp_layout,
    .decodes_into_backing = true,
    .packs_ten_bit = true,
    .encoder_open = mpp_encoder_open,
    .encode = mpp_encode,
    .encoder_close = mpp_encoder_close,
};
