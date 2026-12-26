/* Surfaces and images: memory owned from creation, imported, or a decoded picture bound late. */
#define _GNU_SOURCE
#include <errno.h>
#include <stdlib.h>
#include <fcntl.h>
#include <poll.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#include <drm_fourcc.h>
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <va/va_drmcommon.h>

#include "driver.h"
#include "gpu.h"
#include "memory.h"
#include "pixels.h"

#define DMA_HEAP "/dev/dma_heap/system"
/* meson's display has no IOMMU: its planes show contiguous memory alone */
#define CONTIGUOUS_DISPLAY "/sys/bus/platform/drivers/meson-drm"
#define CONTIGUOUS_HEAP "/dev/dma_heap/default_cma_region"
/* the largest NV12 picture: a deeper or larger one leaves the pool to the decoder */
#define CONTIGUOUS_SIZE_MAX (4096 * 2304 * 3 / 2)
/* how long a sync waits for a held picture, looking every SYNC_POLL_MS */
#define SYNC_PATIENCE_MS 1000
#define SYNC_POLL_MS 5
#define USEC_PER_MSEC 1000
#define MS_PER_SECOND 1000
#define NS_PER_MS 1000000
#define BITS_PER_BYTE 8
/* limited-range black */
#define BLACK_LUMA 16
#define NEUTRAL_CHROMA 128

uint64_t monotonic_ms(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint64_t)now.tv_sec * MS_PER_SECOND + (uint64_t)now.tv_nsec / NS_PER_MS;
}
#define HEIGHT_ALIGN 16
#define SURFACE_SIZE_MIN 16
#define SURFACE_SIZE_MAX 8192
#define NUM_SURFACE_ATTRIBS 8
/* of an AFBC surface's separate layers, the one whose byte offset is the lines above the picture:
 * no display reads it, and our compositor starts below them */
#define AFBC_LINES_ABOVE_LAYER 1
/* four samples in five bytes */
#define NV15_GROUP_BYTES 5
#define NV15_PITCH(width) ((width) / 4 * NV15_GROUP_BYTES)
#define ALIGN(value, to) (((value) + (to) - 1) / (to) * (to))

#ifndef DRM_FORMAT_NV15
#define DRM_FORMAT_NV15 fourcc_code('N', 'V', '1', '5')
#endif

static const VAImageFormat image_formats[] = {
    { .fourcc = VA_FOURCC_NV12, .byte_order = VA_LSB_FIRST, .bits_per_pixel = 12 },
    { .fourcc = VA_FOURCC_P010, .byte_order = VA_LSB_FIRST, .bits_per_pixel = 24 },
};
#define NUM_IMAGE_FORMATS (sizeof(image_formats) / sizeof(image_formats[0]))

/* one engine a process: the family's */
static const struct backend *engine;

void surface_set_engine(const struct backend *backend)
{
    engine = backend;
}

uint32_t surface_fourcc_of(unsigned rt_format)
{
    return rt_format == VA_RT_FORMAT_YUV420_10 ? VA_FOURCC_P010 : VA_FOURCC_NV12;
}

static unsigned bytes_per_sample(uint32_t fourcc)
{
    return fourcc == VA_FOURCC_P010 ? 2 : 1;
}

static struct nv12_planes planes_of_backing(const struct surface *s)
{
    struct backing *b = s->backing;
    uint8_t *map = backing_map(b);
    return (struct nv12_planes){
        .luma = map,
        .chroma = map ? map + b->chroma_offset : NULL,
        .luma_pitch = b->pitch,
        .chroma_pitch = b->pitch,
        .width = s->width,
        .height = s->height,
        .ten_bit = s->fourcc == VA_FOURCC_P010,
    };
}

static void sync_backing(const struct backing *b, uint64_t flags)
{
    struct dma_buf_sync sync = { .flags = flags | DMA_BUF_SYNC_RW };
    ioctl(b->fd, DMA_BUF_IOCTL_SYNC, &sync);
}

/* all of it written and none read: what the cache holds of it needs no invalidating before */
static void sync_backing_written(const struct backing *b, uint64_t flags)
{
    struct dma_buf_sync sync = { .flags = flags | DMA_BUF_SYNC_WRITE };
    ioctl(b->fd, DMA_BUF_IOCTL_SYNC, &sync);
}

static int memfd_alloc(size_t size)
{
    int fd = memfd_create("tvb-va-surface", MFD_CLOEXEC);
    if (fd >= 0 && ftruncate(fd, size) < 0) {
        close(fd);
        return -1;
    }
    return fd;
}

static int heap_alloc(const char *path, size_t size)
{
    int heap = open(path, O_RDWR | O_CLOEXEC);
    if (heap < 0)
        return -1;
    struct dma_heap_allocation_data alloc = { .len = size, .fd_flags = O_RDWR | O_CLOEXEC };
    int ret = ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &alloc);
    close(heap);
    return ret ? -1 : (int)alloc.fd;
}

/* a dma-buf the display can show where it takes one, else from the system heap; a memfd only where
 * there is no heap, as on the host: no GPU imports one, so a heap the user may not open is a failure */
int dmabuf_alloc(size_t size)
{
    int fd = -1;
    if (!memory_take(size)) {
        errno = ENOMEM;
        return -1;
    }
    if (size <= CONTIGUOUS_SIZE_MAX && access(CONTIGUOUS_DISPLAY, F_OK) == 0)
        fd = heap_alloc(CONTIGUOUS_HEAP, size);
    if (fd < 0)
        fd = heap_alloc(DMA_HEAP, size);
    if (fd < 0 && errno == ENOENT)
        fd = memfd_alloc(size);
    if (fd < 0)
        memory_give(size);
    return fd;
}

void dmabuf_free(int fd, size_t size)
{
    close(fd);
    memory_give(size);
}

static void memory_close(int fd, size_t size, bool allocated)
{
    if (allocated)
        dmabuf_free(fd, size);
    else
        close(fd);
}

static struct backing *backing_from_fd(int fd, size_t size, unsigned pitch, unsigned chroma_offset)
{
    struct backing *b = calloc(1, sizeof(*b));
    if (!b)
        return NULL;
    *b = (struct backing){ .fd = fd, .size = size, .pitch = pitch, .chroma_offset = chroma_offset };
    return b;
}

uint8_t *backing_map(struct backing *b)
{
    if (!b->map) {
        void *map = mmap(NULL, b->size, PROT_READ | PROT_WRITE, MAP_SHARED, b->fd, 0);
        b->map = map == MAP_FAILED ? NULL : map;
    }
    return b->map;
}

static void backing_free(struct backing *b)
{
    if (!b)
        return;
    if (b->map)
        munmap(b->map, b->size);
    memory_close(b->fd, b->size, b->allocated);
    free(b);
}

static unsigned min_of(unsigned a, unsigned b)
{
    return a < b ? a : b;
}

/* An engine ignores a dma-buf's fences: the GPU's work on a surface is waited for here, and past
 * the patience the engine goes ahead. DMA_BUF_SYNC_READ: the fences a reader waits for. */
static void wait_fences(int fd, uint32_t access)
{
    struct dma_buf_export_sync_file fences = { .flags = access, .fd = -1 };
    if (ioctl(fd, DMA_BUF_IOCTL_EXPORT_SYNC_FILE, &fences) < 0)
        return;
    struct pollfd fence = { .fd = fences.fd, .events = POLLIN };
    poll(&fence, 1, SYNC_PATIENCE_MS);
    close(fences.fd);
}

static void release_picture(struct surface *s)
{
    /* the engine writes its buffer again: the compositor's reads of it done first */
    if (s->picture_exported)
        wait_fences(s->picture->fds[0], DMA_BUF_SYNC_WRITE);
    if (s->picture && s->picture->release)
        s->picture->release(s->picture);
    s->picture = NULL;
    s->picture_exported = false;
}

static bool copies_compressed(const struct backing *b, const struct engine_picture *p)
{
    return engine && engine->copy_picture && b->modifier == p->modifier &&
           b->pitch == p->plane_pitch[0] && b->top_offset == p->top_offset;
}

static int copy_picture_to_backing(struct surface *s, const struct engine_picture *picture)
{
    /* a display follows an AFBC header anywhere, and pixels in its place wedge it: the same layout's
     * bytes alone */
    if (s->backing->modifier != DRM_FORMAT_MOD_LINEAR)
        return copies_compressed(s->backing, picture)
                   ? engine->copy_picture(picture, s->backing, s->fourcc, s->width, s->height)
                   : -ENOTSUP;
    struct nv12_planes dst = planes_of_backing(s);
    dst.width = min_of(dst.width, picture->width);
    dst.height = min_of(dst.height, picture->height);
    if (engine && engine->copy_picture &&
        engine->copy_picture(picture, s->backing, s->fourcc, dst.width, dst.height) == 0)
        return 0;
    if (!dst.luma)
        return -ENOMEM;
    sync_backing_written(s->backing, DMA_BUF_SYNC_START);
    int ret = pixels_from_engine(picture, 0, 0, &dst);
    sync_backing_written(s->backing, DMA_BUF_SYNC_END);
    return ret;
}

int surface_adopt_backing(struct surface *s, int fd, const struct backing_layout *layout)
{
    if (!(s->backing = backing_from_fd(fd, layout->size, layout->pitch, layout->chroma_offset))) {
        memory_close(fd, layout->size, layout->allocated);
        return -ENOMEM;
    }
    s->backing->allocated = layout->allocated;
    s->backing->modifier = layout->modifier;
    s->backing->top_offset = layout->top_offset;
    int ret = s->picture ? copy_picture_to_backing(s, s->picture) : 0;
    release_picture(s);
    return ret;
}

/* before an engine reads it: the GPU's draw into it done */
void surface_wait_writes(const struct surface *s)
{
    if (s->backing)
        wait_fences(s->backing->fd, DMA_BUF_SYNC_READ);
}

/* before an engine writes it: the compositor's reads of the picture it held done too */
void surface_wait_idle(const struct surface *s)
{
    if (s->backing)
        wait_fences(s->backing->fd, DMA_BUF_SYNC_WRITE);
}

int surface_ensure_backing(struct surface *s)
{
    if (s->backing)
        return 0;
    if (s->planned.size) {
        int fd = dmabuf_alloc(s->planned.size);
        struct backing_layout layout = s->planned;
        layout.allocated = true;
        return fd < 0 ? -errno : surface_adopt_backing(s, fd, &layout);
    }
    unsigned pitch = ALIGN(s->width * bytes_per_sample(s->fourcc), GPU_PLANE_ALIGN);
    unsigned luma_rows = ALIGN(s->height, HEIGHT_ALIGN);
    /* a GPU drawing into the surface writes whole tiles of rows, the chroma plane's last too */
    unsigned chroma_rows = ALIGN(luma_rows / 2, HEIGHT_ALIGN);
    size_t size = (size_t)pitch * (engine && engine->decodes_into_backing ? luma_rows * 2
                                                                         : luma_rows + chroma_rows);
    /* the whole pages the heap gives: an encoder asks a little past the picture */
    size = ALIGN(size, (size_t)sysconf(_SC_PAGESIZE));
    int fd = dmabuf_alloc(size);
    if (fd < 0)
        return -errno;
    const struct backing_layout layout = { .pitch = pitch, .chroma_offset = pitch * luma_rows, .size = size,
                                           .allocated = true };
    return surface_adopt_backing(s, fd, &layout);
}

/* the decoder's own memory where it lends some, so its pictures need no copy */
static int ensure_decodable_backing(struct driver *drv, VASurfaceID id, struct surface *s)
{
    if (!s->backing && engine && engine->lend_backing && engine->lend_backing(drv, id, s) == 0)
        return 0;
    return surface_ensure_backing(s);
}

void surface_drop_unseen_backing(struct surface *s)
{
    if (s->backing && !s->backing->imported && !s->exported && !s->images) {
        backing_free(s->backing);
        s->backing = NULL;
    }
}

static bool lends_picture(const struct driver *drv, const struct surface *s)
{
    return drv->exports_each_picture && engine->lends_pictures && !s->exported_empty && !s->images;
}

void surface_drop_replaced_backing(const struct driver *drv, struct surface *s)
{
    if (lends_picture(drv, s))
        s->exported = false;
    surface_drop_unseen_backing(s);
}

void surface_mark_decoded(struct surface *s)
{
    release_picture(s);
    s->delivered = true;
}

/* rows of one 8-bit value, or P010's same level */
static void fill_rows(uint8_t *plane, unsigned pitch, unsigned rows, unsigned samples,
                      uint8_t value, bool ten_bit)
{
    uint16_t sample = (uint16_t)(value << BITS_PER_BYTE);
    for (unsigned row = 0; row < rows; row++) {
        uint8_t *line = plane + (size_t)row * pitch;
        if (!ten_bit)
            memset(line, value, samples);
        else
            for (unsigned i = 0; i < samples; i++)
                memcpy(line + i * sizeof(sample), &sample, sizeof(sample));
    }
}

static int surface_show_black(struct surface *s)
{
    release_picture(s);
    int ret = surface_ensure_backing(s);
    if (ret)
        return ret;
    struct nv12_planes p = planes_of_backing(s);
    if (!p.luma || s->backing->modifier != DRM_FORMAT_MOD_LINEAR)
        return -ENOTSUP;
    sync_backing(s->backing, DMA_BUF_SYNC_START);
    fill_rows(p.luma, p.luma_pitch, p.height, p.width, BLACK_LUMA, p.ten_bit);
    fill_rows(p.chroma, p.chroma_pitch, (p.height + 1) / 2, (p.width + 1) & ~1u, NEUTRAL_CHROMA,
              p.ten_bit);
    sync_backing(s->backing, DMA_BUF_SYNC_END);
    s->delivered = true;
    return 0;
}

bool surface_give_up(struct surface *s)
{
    if (surface_show_black(s) != 0)
        return false;
    return s->damaged = true;
}

void surfaces_give_up(struct driver *drv, const struct context *c)
{
    for (unsigned i = 0; i < drv->surfaces.capacity; i++) {
        struct surface *s = drv->surfaces.items[i];
        if (s && s->context == c && s->submitted && !s->delivered && !s->hidden)
            surface_give_up(s);
    }
}

static uint32_t drm_format_of(uint32_t fourcc)
{
    return fourcc == VA_FOURCC_P010 ? DRM_FORMAT_P010 : DRM_FORMAT_NV12;
}

static bool is_compressed_picture(const struct engine_picture *p)
{
    return p && p->modifier != DRM_FORMAT_MOD_LINEAR;
}

/* held as is, converted only when read in another layout; copied into the surface's own memory
 * where it has some. A compressed picture, which the CPU cannot read, is held, unless it landed
 * beside the memory the client may already show for it. */
int surface_bind_picture(struct surface *s, struct engine_picture *picture)
{
    release_picture(s);
    s->picture = picture;
    s->delivered |= picture != NULL;
    if (!picture || !s->backing)
        return 0;
    if (is_compressed_picture(picture) &&
        (picture->fds[0] == s->backing->fd || !copies_compressed(s->backing, picture)))
        return 0;
    int ret = copy_picture_to_backing(s, picture);
    release_picture(s);
    return ret;
}

void surface_free(struct surface *s)
{
    if (!s)
        return;
    release_picture(s);
    backing_free(s->backing);
    free(s);
}

/* creation, and import of the client's own buffers */

static struct backing *import_external(const VASurfaceAttribExternalBuffers *ext, unsigned index)
{
    if (index >= ext->num_buffers || ext->num_planes != 2 || ext->pitches[0] != ext->pitches[1])
        return NULL;
    int fd = dup((int)ext->buffers[index]);
    struct backing *b = fd >= 0 ? backing_from_fd(fd, ext->data_size, ext->pitches[0],
                                                  ext->offsets[1])
                                : NULL;
    if (!b && fd >= 0)
        close(fd);
    return b;
}

static struct backing *import_prime2(const VADRMPRIMESurfaceDescriptor *desc)
{
    unsigned planes = desc->num_layers == 1 ? desc->layers[0].num_planes : desc->num_layers;
    unsigned pitch = desc->layers[0].pitch[0];
    unsigned chroma_offset = desc->num_layers == 1 ? desc->layers[0].offset[1]
                                                   : desc->layers[1].offset[0];
    if (desc->num_objects != 1 || planes != 2 ||
        desc->objects[0].drm_format_modifier != DRM_FORMAT_MOD_LINEAR)
        return NULL;
    int fd = dup(desc->objects[0].fd);
    struct backing *b = fd >= 0 ? backing_from_fd(fd, desc->objects[0].size, pitch, chroma_offset)
                                : NULL;
    if (!b && fd >= 0)
        close(fd);
    return b;
}

struct creation {
    uint32_t fourcc;
    uint32_t memory_type;
    const void *external;
    const VADRMFormatModifierList *modifiers;
};

static VAStatus parse_attributes(const VASurfaceAttrib *attribs, unsigned num_attribs,
                                 struct creation *c)
{
    for (unsigned i = 0; i < num_attribs; i++) {
        const VASurfaceAttrib *a = &attribs[i];
        if (!(a->flags & VA_SURFACE_ATTRIB_SETTABLE))
            continue;
        switch (a->type) {
        case VASurfaceAttribPixelFormat:
            c->fourcc = a->value.value.i;
            if (c->fourcc != VA_FOURCC_NV12 && c->fourcc != VA_FOURCC_P010)
                return VA_STATUS_ERROR_UNSUPPORTED_RT_FORMAT;
            break;
        case VASurfaceAttribMemoryType:
            c->memory_type = a->value.value.i;
            break;
        case VASurfaceAttribExternalBufferDescriptor:
            c->external = a->value.value.p;
            break;
        case VASurfaceAttribDRMFormatModifiers:
            c->modifiers = a->value.value.p;
            break;
        default:
            break;
        }
    }
    bool imports = c->memory_type == VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME ||
                   c->memory_type == VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2;
    if (imports != !!c->external || (c->memory_type & ~(VA_SURFACE_ATTRIB_MEM_TYPE_VA |
                                                        VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME |
                                                        VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2)))
        return VA_STATUS_ERROR_UNSUPPORTED_MEMORY_TYPE;
    return VA_STATUS_SUCCESS;
}

static bool lists_modifier(const VADRMFormatModifierList *list, uint64_t modifier)
{
    for (unsigned i = 0; list && i < list->num_modifiers; i++)
        if (list->modifiers[i] == modifier)
            return true;
    return false;
}

static VAStatus destroy_surfaces(VADriverContextP ctx, VASurfaceID *ids, int num_surfaces)
{
    struct driver *drv = DRIVER(ctx);
    for (int i = 0; i < num_surfaces; i++) {
        pthread_mutex_lock(&drv->lock);
        surface_free(handle_take(drv, &drv->surfaces, ids[i]));
        pthread_mutex_unlock(&drv->lock);
    }
    return VA_STATUS_SUCCESS;
}

/* what a client gets that names no pixel format, as Chromium, which draws some of its videos: 10 bits
 * where its GPU reads them, else 8, as a picture the GPU cannot read is black */
static uint32_t fourcc_for_gpu(VADriverContextP ctx, unsigned rt_format)
{
    static enum { UNASKED, READS, READS_NOT } ten_bit = UNASKED;
    const struct drm_state *drm = ctx->drm_state;
    uint32_t fourcc = surface_fourcc_of(rt_format);
    if (fourcc != VA_FOURCC_P010 || !drm || drm->fd < 0)
        return fourcc;
    if (ten_bit == UNASKED)
        ten_bit = gpu_takes(drm->fd, DRM_FORMAT_P010, DRM_FORMAT_MOD_LINEAR) ? READS : READS_NOT;
    return ten_bit == READS ? fourcc : VA_FOURCC_NV12;
}

bool surface_gpu_draws(VADriverContextP ctx, unsigned rt_format)
{
    return fourcc_for_gpu(ctx, rt_format) == surface_fourcc_of(rt_format);
}

/* written compressed, a picture is for a display plane: what the GPU reads has no say */
static bool planned_compressed(VADriverContextP ctx, uint32_t fourcc, unsigned width,
                               unsigned height)
{
    struct backing_layout layout;
    return engine && engine->plan_layout &&
           engine->plan_layout(DRIVER(ctx), fourcc, width, height, &layout) &&
           layout.modifier != DRM_FORMAT_MOD_LINEAR;
}

static VAStatus create_surfaces2(VADriverContextP ctx, unsigned format, unsigned width,
                                 unsigned height, VASurfaceID *ids, unsigned num_surfaces,
                                 VASurfaceAttrib *attribs, unsigned num_attribs)
{
    struct creation c = { 0 };
    VAStatus status = parse_attributes(attribs, num_attribs, &c);
    if (status != VA_STATUS_SUCCESS)
        return status;
    if (format != VA_RT_FORMAT_YUV420 && format != VA_RT_FORMAT_YUV420_10)
        return VA_STATUS_ERROR_UNSUPPORTED_RT_FORMAT;
    if (!c.fourcc)
        c.fourcc = planned_compressed(ctx, surface_fourcc_of(format), width, height)
                       ? surface_fourcc_of(format)
                       : fourcc_for_gpu(ctx, format);
    uint64_t compressed = c.fourcc == VA_FOURCC_P010 && DRIVER(ctx)->compressed_modifier_10bit
                              ? DRIVER(ctx)->compressed_modifier_10bit
                              : DRIVER(ctx)->compressed_modifier;
    bool takes_linear = !c.modifiers || lists_modifier(c.modifiers, DRM_FORMAT_MOD_LINEAR);
    bool takes_compressed = compressed && lists_modifier(c.modifiers, compressed);
    if (!takes_linear && (!takes_compressed || c.external))
        return VA_STATUS_ERROR_ATTR_NOT_SUPPORTED;

    for (unsigned i = 0; i < num_surfaces; i++) {
        struct surface *s = calloc(1, sizeof(*s));
        if (s) {
            *s = (struct surface){ .width = width,
                                   .height = height,
                                   .fourcc = c.fourcc,
                                   .takes_linear = takes_linear,
                                   .takes_compressed = takes_compressed };
            if (!c.external && engine && engine->plan_layout)
                engine->plan_layout(DRIVER(ctx), c.fourcc, width, height, &s->planned);
            if (c.memory_type == VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME)
                s->backing = import_external(c.external, i);
            else if (c.memory_type == VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2)
                s->backing = import_prime2(c.external);
            if (s->backing)
                s->backing->imported = true;
        }
        ids[i] = s && (s->backing || !c.external) ? handle_add(DRIVER(ctx), &DRIVER(ctx)->surfaces, s)
                                                   : VA_INVALID_ID;
        if (ids[i] == VA_INVALID_ID) {
            surface_free(s);
            destroy_surfaces(ctx, ids, i);
            return c.external ? VA_STATUS_ERROR_INVALID_PARAMETER
                              : VA_STATUS_ERROR_ALLOCATION_FAILED;
        }
    }
    return VA_STATUS_SUCCESS;
}

static VAStatus create_surfaces(VADriverContextP ctx, int width, int height, int format,
                                int num_surfaces, VASurfaceID *ids)
{
    return create_surfaces2(ctx, format, width, height, ids, num_surfaces, NULL, 0);
}

static VAStatus query_surface_attributes(VADriverContextP ctx, VAConfigID config_id,
                                         VASurfaceAttrib *attribs, unsigned *num_attribs)
{
    const struct config *config = handle_get(DRIVER(ctx), &DRIVER(ctx)->configs, config_id);
    if (!config)
        return VA_STATUS_ERROR_INVALID_CONFIG;
    if (!attribs) {
        *num_attribs = NUM_SURFACE_ATTRIBS;
        return VA_STATUS_SUCCESS;
    }
    if (*num_attribs < NUM_SURFACE_ATTRIBS)
        return VA_STATUS_ERROR_MAX_NUM_EXCEEDED;
    bool ten_bit = config->rt_format == VA_RT_FORMAT_YUV420_10;
    uint32_t listed_fourcc = surface_fourcc_of(config->rt_format);
    const struct {
        VASurfaceAttribType type;
        uint32_t flags;
        int value;
    } values[NUM_SURFACE_ATTRIBS - 1] = {
        { VASurfaceAttribPixelFormat, VA_SURFACE_ATTRIB_SETTABLE, (int)listed_fourcc },
        { VASurfaceAttribMinWidth, 0, SURFACE_SIZE_MIN },
        { VASurfaceAttribMinHeight, 0, SURFACE_SIZE_MIN },
        { VASurfaceAttribMaxWidth, 0, SURFACE_SIZE_MAX },
        { VASurfaceAttribMaxHeight, 0, SURFACE_SIZE_MAX },
        { VASurfaceAttribMemoryType, VA_SURFACE_ATTRIB_SETTABLE,
          VA_SURFACE_ATTRIB_MEM_TYPE_VA | VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME |
              VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2 },
        { VASurfaceAttribExternalBufferDescriptor, VA_SURFACE_ATTRIB_SETTABLE, 0 },
    };
    unsigned n = 0;
    for (unsigned i = 0; i < NUM_SURFACE_ATTRIBS - 1; i++) {
        attribs[n++] = (VASurfaceAttrib){
            .type = values[i].type,
            .flags = VA_SURFACE_ATTRIB_GETTABLE | values[i].flags,
            .value = { .type = values[i].type == VASurfaceAttribExternalBufferDescriptor
                                   ? VAGenericValueTypePointer
                                   : VAGenericValueTypeInteger,
                       .value.i = values[i].value },
        };
    }
    /* 10-bit configs take 8-bit surfaces too, for clients that probe with NV12 */
    if (ten_bit)
        attribs[n++] = (VASurfaceAttrib){
            .type = VASurfaceAttribPixelFormat,
            .flags = VA_SURFACE_ATTRIB_GETTABLE | VA_SURFACE_ATTRIB_SETTABLE,
            .value = { .type = VAGenericValueTypeInteger, .value.i = VA_FOURCC_NV12 },
        };
    *num_attribs = n;
    return VA_STATUS_SUCCESS;
}

static VAStatus sync_surface(VADriverContextP ctx, VASurfaceID id)
{
    struct driver *drv = DRIVER(ctx);
    struct surface *s = handle_get(drv, &drv->surfaces, id);
    if (!s)
        return VA_STATUS_ERROR_INVALID_SURFACE;
    /* a stateful decoder hands a picture out after later packets: the lock is let go between
     * looks, so a client's other threads can send them */
    /* counted on the clock: an engine's sync may itself wait */
    for (uint64_t start = monotonic_ms();;) {
        bool last = monotonic_ms() - start >= SYNC_PATIENCE_MS;
        pthread_mutex_lock(&drv->lock);
        bool lost = s->submitted && !s->delivered && !s->hidden;
        bool engine = lost && s->context && drv->backend->sync;
        int synced = engine ? drv->backend->sync(drv, s->context, id, last) : 0;
        if (engine)
            lost = synced < 0 || !s->delivered;
        /* -ENODATA: the engine knows the picture lost, so no patience is due */
        bool done = !lost || !engine || last || synced == -ENODATA;
        if (lost && done)
            surface_give_up(s);
        bool damaged = s->damaged;
        pthread_mutex_unlock(&drv->lock);
        if (done)
            return lost || damaged ? VA_STATUS_ERROR_DECODING_ERROR : VA_STATUS_SUCCESS;
        usleep(SYNC_POLL_MS * USEC_PER_MSEC);
    }
}

static VAStatus query_surface_status(VADriverContextP ctx, VASurfaceID id, VASurfaceStatus *status)
{
    VAStatus synced = sync_surface(ctx, id);
    *status = VASurfaceReady;
    return synced == VA_STATUS_ERROR_INVALID_SURFACE ? synced : VA_STATUS_SUCCESS;
}

/* export: the surface's memory, or the engine picture's own dma-bufs */

static uint32_t plane_format_of(uint32_t fourcc, unsigned plane)
{
    if (fourcc == VA_FOURCC_P010)
        return plane ? DRM_FORMAT_GR1616 : DRM_FORMAT_R16;
    return plane ? DRM_FORMAT_GR88 : DRM_FORMAT_R8;
}

struct plane_layout {
    unsigned object_index;
    unsigned offset;
    unsigned pitch;
};

static void fill_layers(VADRMPRIMESurfaceDescriptor *out, uint32_t fourcc, uint32_t drm_format,
                        bool separate, const struct plane_layout planes[2])
{
    out->num_layers = separate ? 2 : 1;
    for (unsigned p = 0; p < 2; p++) {
        unsigned layer = separate ? p : 0, slot = separate ? 0 : p;
        out->layers[layer].drm_format = separate ? plane_format_of(fourcc, p) : drm_format;
        out->layers[layer].num_planes = separate ? 1 : 2;
        out->layers[layer].object_index[slot] = planes[p].object_index;
        out->layers[layer].offset[slot] = planes[p].offset;
        out->layers[layer].pitch[slot] = planes[p].pitch;
    }
}

static bool exportable(const struct engine_picture *p, uint32_t fourcc)
{
    if (!p || p->drm_format != drm_format_of(fourcc) || p->modifier != DRM_FORMAT_MOD_LINEAR)
        return false;
    for (unsigned i = 0; i < PICTURE_PLANES; i++)
        if (p->plane_pitch[i] % GPU_PLANE_ALIGN || p->plane_offset[i] % GPU_PLANE_ALIGN)
            return false;
    return true;
}

static void export_picture(const struct engine_picture *p, uint32_t fourcc, bool separate,
                           VADRMPRIMESurfaceDescriptor *out)
{
    struct plane_layout planes[2];
    out->num_objects = p->num_objects;
    for (unsigned i = 0; i < p->num_objects; i++) {
        out->objects[i].fd = dup(p->fds[i]);
        out->objects[i].size = p->sizes[i];
        out->objects[i].drm_format_modifier = p->modifier;
    }
    for (int plane = 0; plane < 2; plane++)
        planes[plane] = (struct plane_layout){ p->plane_object[plane], p->plane_offset[plane],
                                               p->plane_pitch[plane] };
    fill_layers(out, fourcc, p->drm_format, separate, planes);
}

/* one plane, as FFmpeg's v4l2-request and Kodi hand AFBC to the display and GPU; for a client
 * that takes a layer a plane, the format's layers on that one plane, all but the first copies the
 * display does not read */
static void export_afbc(int fd, size_t size, uint64_t modifier, uint32_t whole_format,
                        uint32_t fourcc, bool separate, unsigned pitch, unsigned lines_above,
                        VADRMPRIMESurfaceDescriptor *out)
{
    out->height += lines_above;
    out->num_objects = 1;
    out->objects[0].fd = dup(fd);
    out->objects[0].size = size;
    out->objects[0].drm_format_modifier = modifier;
    out->num_layers = separate ? 2 : 1;
    for (unsigned i = 0; i < out->num_layers; i++) {
        out->layers[i].drm_format = separate ? plane_format_of(fourcc, i) : whole_format;
        out->layers[i].num_planes = 1;
        out->layers[i].pitch[0] = pitch;
    }
    if (separate)
        out->layers[AFBC_LINES_ABOVE_LAYER].offset[0] = lines_above * pitch;
}

static void export_backing(struct surface *s, bool separate, VADRMPRIMESurfaceDescriptor *out)
{
    const struct backing *b = s->backing;
    s->exported = true;
    if (b->modifier != DRM_FORMAT_MOD_LINEAR) {
        uint32_t whole = s->fourcc == VA_FOURCC_P010 ? DRM_FORMAT_YUV420_10BIT
                                                     : DRM_FORMAT_YUV420_8BIT;
        export_afbc(b->fd, b->size, b->modifier, whole, s->fourcc, separate, b->pitch, b->top_offset,
                    out);
        return;
    }
    const struct plane_layout planes[2] = { { 0, 0, b->pitch }, { 0, b->chroma_offset, b->pitch } };
    out->num_objects = 1;
    out->objects[0].fd = dup(b->fd);
    out->objects[0].size = b->size;
    out->objects[0].drm_format_modifier = DRM_FORMAT_MOD_LINEAR;
    fill_layers(out, s->fourcc, drm_format_of(s->fourcc), separate, planes);
}

static bool is_compressed(const struct surface *s)
{
    return is_compressed_picture(s->picture) ||
           (s->backing && s->backing->modifier != DRM_FORMAT_MOD_LINEAR);
}

static void export_compressed(const struct engine_picture *p, uint32_t fourcc, bool separate,
                              VADRMPRIMESurfaceDescriptor *out)
{
    export_afbc(p->fds[0], p->sizes[0], p->modifier, p->drm_format, fourcc, separate,
                p->plane_pitch[0], p->top_offset, out);
}

/* for a display plane: NV15 has no formats a layer a plane, and few GPUs draw it */
static bool exports_packed(const struct surface *s, bool separate)
{
    bool packed = s->picture ? s->picture->drm_format == DRM_FORMAT_NV15
                             : engine && engine->packs_ten_bit;
    /* a picture given up is black in memory of its own */
    bool readable = s->backing && !(s->damaged && !s->picture);
    return packed && s->fourcc == VA_FOURCC_P010 && !separate && !readable;
}

/* one 10-bit code throughout */
static void fill_packed(uint8_t *plane, size_t size, uint64_t code)
{
    const uint64_t group = code | code << 10 | code << 20 | code << 30;
    for (size_t i = 0; i + NV15_GROUP_BYTES <= size; i += NV15_GROUP_BYTES)
        memcpy(plane + i, &group, NV15_GROUP_BYTES);
}

/* the picture as it is; where there is none, black laid out alike, also for a client that asks by
 * a new surface which format it will get */
static VAStatus export_packed(struct surface *s, VADRMPRIMESurfaceDescriptor *out)
{
    if (s->picture) {
        export_picture(s->picture, s->fourcc, false, out);
        s->picture_exported = true;
        return VA_STATUS_SUCCESS;
    }
    unsigned pitch = NV15_PITCH(ALIGN(s->width, GPU_PLANE_ALIGN));
    unsigned rows = ALIGN(s->height, HEIGHT_ALIGN);
    size_t size = ALIGN((size_t)pitch * rows * 3 / 2, (size_t)sysconf(_SC_PAGESIZE));
    int fd = dmabuf_alloc(size);
    struct backing *black = fd < 0 ? NULL : backing_from_fd(fd, size, pitch, pitch * rows);
    if (black)
        black->allocated = true;
    else if (fd >= 0)
        dmabuf_free(fd, size);
    uint8_t *map = black ? backing_map(black) : NULL;
    if (!map) {
        backing_free(black);
        return VA_STATUS_ERROR_ALLOCATION_FAILED;
    }
    sync_backing(black, DMA_BUF_SYNC_START);
    fill_packed(map, black->chroma_offset, BLACK_LUMA << 2);
    fill_packed(map + black->chroma_offset, black->chroma_offset / 2, NEUTRAL_CHROMA << 2);
    sync_backing(black, DMA_BUF_SYNC_END);
    const struct engine_picture blank = { .drm_format = DRM_FORMAT_NV15,
                                          .modifier = DRM_FORMAT_MOD_LINEAR,
                                          .num_objects = 1,
                                          .fds = { fd },
                                          .sizes = { size },
                                          .plane_offset = { 0, pitch * rows },
                                          .plane_pitch = { pitch, pitch } };
    export_picture(&blank, s->fourcc, false, out);
    backing_free(black);
    return VA_STATUS_SUCCESS;
}

/* a client that exports a surface again for a later picture reads what it is given each time */
static void note_export(struct driver *drv, struct surface *s)
{
    if (!s->delivered) {
        s->exported_empty = true;
        return;
    }
    drv->exports_each_picture |= s->exported_picture && s->exported_picture != s->begun;
    s->exported_picture = s->begun;
}

static VAStatus export_surface_handle(VADriverContextP ctx, VASurfaceID surface_id,
                                      uint32_t mem_type, uint32_t flags, void *descriptor)
{
    struct driver *drv = DRIVER(ctx);
    struct surface *s = handle_get(drv, &drv->surfaces, surface_id);
    VADRMPRIMESurfaceDescriptor *out = descriptor;
    bool separate = flags & VA_EXPORT_SURFACE_SEPARATE_LAYERS;
    VAStatus status = VA_STATUS_SUCCESS;

    if (!s)
        return VA_STATUS_ERROR_INVALID_SURFACE;
    if (mem_type != VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME_2)
        return VA_STATUS_ERROR_UNSUPPORTED_MEMORY_TYPE;
    /* a picture still due is bound first: a compressed one goes out as it is */
    sync_surface(ctx, surface_id);
    memset(out, 0, sizeof(*out));
    out->fourcc = s->fourcc;
    out->width = s->width;
    out->height = s->height;
    pthread_mutex_lock(&drv->lock);
    drv->layout_seen = true;
    note_export(drv, s);
    /* memory the surface keeps, until the client is seen to export each picture: one may hold what
     * it exported, as a wl_buffer, and show it for the surface's later pictures */
    if (is_compressed_picture(s->picture))
        export_compressed(s->picture, s->fourcc, separate, out);
    else if (exports_packed(s, separate))
        status = export_packed(s, out);
    else if (engine && exportable(s->picture, s->fourcc) &&
             (engine->pictures_stay_with_surface || (!s->backing && lends_picture(drv, s)))) {
        export_picture(s->picture, s->fourcc, separate, out);
        s->picture_exported = engine->lends_pictures;
    }
    else if (ensure_decodable_backing(drv, surface_id, s) == 0)
        export_backing(s, separate, out);
    else
        status = VA_STATUS_ERROR_ALLOCATION_FAILED;
    pthread_mutex_unlock(&drv->lock);
    return status;
}

/* images: CPU access to a surface, copied or derived */

static VAStatus query_image_formats(VADriverContextP ctx, VAImageFormat *formats, int *num_formats)
{
    memcpy(formats, image_formats, sizeof(image_formats));
    *num_formats = NUM_IMAGE_FORMATS;
    return VA_STATUS_SUCCESS;
}

static VAStatus add_image(struct driver *drv, VAImage *image, struct va_buffer *b)
{
    VAImage *stored = malloc(sizeof(*stored));
    if (!stored)
        return VA_STATUS_ERROR_ALLOCATION_FAILED;
    if ((image->buf = handle_add(drv, &drv->buffers, b)) == VA_INVALID_ID ||
        (image->image_id = handle_add(drv, &drv->images, stored)) == VA_INVALID_ID) {
        handle_take(drv, &drv->buffers, image->buf);
        free(stored);
        return VA_STATUS_ERROR_ALLOCATION_FAILED;
    }
    *stored = *image;
    return VA_STATUS_SUCCESS;
}

static VAStatus create_image(VADriverContextP ctx, VAImageFormat *format, int width, int height,
                             VAImage *image)
{
    if (format->fourcc != VA_FOURCC_NV12 && format->fourcc != VA_FOURCC_P010)
        return VA_STATUS_ERROR_INVALID_IMAGE_FORMAT;
    unsigned pitch = ALIGN(width * bytes_per_sample(format->fourcc), GPU_PLANE_ALIGN);
    unsigned luma_size = pitch * height;
    struct va_buffer *b = calloc(1, sizeof(*b));

    *image = (VAImage){
        .format = format->fourcc == VA_FOURCC_P010 ? image_formats[1] : image_formats[0],
        .width = width,
        .height = height,
        .data_size = luma_size + pitch * ((height + 1) / 2),
        .num_planes = 2,
        .pitches = { pitch, pitch },
        .offsets = { 0, luma_size },
    };
    if (!b || !(b->data = calloc(1, image->data_size))) {
        free(b);
        return VA_STATUS_ERROR_ALLOCATION_FAILED;
    }
    *b = (struct va_buffer){ .type = VAImageBufferType, .element_size = image->data_size,
                             .num_elements = 1, .data = b->data };
    VAStatus status = add_image(DRIVER(ctx), image, b);
    if (status != VA_STATUS_SUCCESS) {
        free(b->data);
        free(b);
    }
    return status;
}

static VAStatus derive_image(VADriverContextP ctx, VASurfaceID surface_id, VAImage *image)
{
    struct driver *drv = DRIVER(ctx);
    struct surface *s = handle_get(drv, &drv->surfaces, surface_id);
    if (!s)
        return VA_STATUS_ERROR_INVALID_SURFACE;
    if (is_compressed(s))
        return VA_STATUS_ERROR_UNIMPLEMENTED;
    pthread_mutex_lock(&drv->lock);
    bool empty = !s->backing && !s->picture;
    int ret = ensure_decodable_backing(drv, surface_id, s);
    pthread_mutex_unlock(&drv->lock);
    uint8_t *map = ret ? NULL : backing_map(s->backing);
    struct va_buffer *b = map ? calloc(1, sizeof(*b)) : NULL;
    if (!b)
        return VA_STATUS_ERROR_ALLOCATION_FAILED;
    const struct backing *backing = s->backing;
    *b = (struct va_buffer){ .type = VAImageBufferType, .element_size = backing->size,
                             .num_elements = 1, .data = map, .derived_from = s,
                             .untouched = empty };
    s->images++;
    *image = (VAImage){
        .format = s->fourcc == VA_FOURCC_P010 ? image_formats[1] : image_formats[0],
        .width = s->width,
        .height = s->height,
        .data_size = backing->size,
        .num_planes = 2,
        .pitches = { backing->pitch, backing->pitch },
        .offsets = { 0, backing->chroma_offset },
    };
    VAStatus status = add_image(drv, image, b);
    if (status != VA_STATUS_SUCCESS) {
        s->images--;
        free(b);
    }
    return status;
}

static VAStatus destroy_image(VADriverContextP ctx, VAImageID image_id)
{
    struct driver *drv = DRIVER(ctx);
    VAImage *image = handle_take(drv, &drv->images, image_id);
    if (!image)
        return VA_STATUS_ERROR_INVALID_IMAGE;
    struct va_buffer *b = handle_take(drv, &drv->buffers, image->buf);
    if (b && b->derived_from) {
        b->derived_from->images--;
        /* as FFmpeg asks each pool's first surface what it derives */
        if (b->untouched && !b->derived_from->delivered)
            surface_drop_unseen_backing(b->derived_from);
    } else if (b) {
        free(b->data);
    }
    free(b);
    free(image);
    return VA_STATUS_SUCCESS;
}

static struct nv12_planes planes_of_image(const VAImage *image, uint8_t *data)
{
    return (struct nv12_planes){
        .luma = data + image->offsets[0],
        .chroma = data + image->offsets[1],
        .luma_pitch = image->pitches[0],
        .chroma_pitch = image->pitches[1],
        .width = image->width,
        .height = image->height,
        .ten_bit = image->format.fourcc == VA_FOURCC_P010,
    };
}

static VAStatus get_image(VADriverContextP ctx, VASurfaceID surface_id, int x, int y,
                          unsigned width, unsigned height, VAImageID image_id)
{
    struct driver *drv = DRIVER(ctx);
    struct surface *s = handle_get(drv, &drv->surfaces, surface_id);
    VAImage *image = handle_get(drv, &drv->images, image_id);
    struct va_buffer *b = image ? handle_get(drv, &drv->buffers, image->buf) : NULL;
    VAStatus status = VA_STATUS_ERROR_OPERATION_FAILED;

    if (!s)
        return VA_STATUS_ERROR_INVALID_SURFACE;
    if (!b)
        return VA_STATUS_ERROR_INVALID_IMAGE;
    if (is_compressed(s))
        return VA_STATUS_ERROR_UNIMPLEMENTED;
    if (x < 0 || y < 0 || (unsigned)x >= s->width || (unsigned)y >= s->height)
        return VA_STATUS_ERROR_INVALID_PARAMETER;
    struct nv12_planes dst = planes_of_image(image, b->data);
    pthread_mutex_lock(&drv->lock);
    /* never decoded, as a picture a client began and dropped: black, not a failed read */
    if (!s->backing && !s->picture)
        surface_show_black(s);
    if (s->backing) {
        struct nv12_planes src = planes_of_backing(s);
        dst.width = min_of(min_of(width, dst.width), s->width - x);
        dst.height = min_of(min_of(height, dst.height), s->height - y);
        sync_backing(s->backing, DMA_BUF_SYNC_START);
        if (src.luma && src.ten_bit == dst.ten_bit) {
            unsigned bytes = dst.width * bytes_per_sample(s->fourcc);
            for (unsigned row = 0; row < dst.height; row++)
                memcpy(dst.luma + (size_t)row * dst.luma_pitch,
                       src.luma + (size_t)(y + row) * src.luma_pitch + x * bytes_per_sample(s->fourcc),
                       bytes);
            for (unsigned row = 0; row < (dst.height + 1) / 2; row++)
                memcpy(dst.chroma + (size_t)row * dst.chroma_pitch,
                       src.chroma + (size_t)(y / 2 + row) * src.chroma_pitch +
                           (x & ~1u) * bytes_per_sample(s->fourcc),
                       (bytes + 1) & ~1u);
            status = VA_STATUS_SUCCESS;
        }
        sync_backing(s->backing, DMA_BUF_SYNC_END);
    } else if (s->picture) {
        dst.width = min_of(min_of(width, dst.width), s->picture->width - x);
        dst.height = min_of(min_of(height, dst.height), s->picture->height - y);
        if (pixels_from_engine(s->picture, x, y, &dst) == 0)
            status = VA_STATUS_SUCCESS;
    }
    pthread_mutex_unlock(&drv->lock);
    return status;
}

VAStatus surface_convert(VADriverContextP ctx, VASurfaceID src_id, VASurfaceID dst_id)
{
    struct driver *drv = DRIVER(ctx);
    VAStatus synced = sync_surface(ctx, src_id);
    if (synced != VA_STATUS_SUCCESS)
        return synced;
    struct surface *src = handle_get(drv, &drv->surfaces, src_id);
    struct surface *dst = handle_get(drv, &drv->surfaces, dst_id);
    if (is_compressed(src))
        return VA_STATUS_ERROR_UNIMPLEMENTED;
    pthread_mutex_lock(&drv->lock);
    int ret = surface_ensure_backing(dst);
    struct nv12_planes out = ret ? (struct nv12_planes){ 0 } : planes_of_backing(dst);
    if (!ret && !out.luma)
        ret = -ENOMEM;
    if (!ret) {
        sync_backing(dst->backing, DMA_BUF_SYNC_START);
        if (src->backing) {
            struct nv12_planes in = planes_of_backing(src);
            const struct source from = {
                .layout = in.ten_bit ? LAYOUT_P010 : LAYOUT_NV12,
                .data = { in.luma, in.chroma },
                .pitch = { in.luma_pitch, in.chroma_pitch },
            };
            sync_backing(src->backing, DMA_BUF_SYNC_START);
            ret = in.luma ? pixels_copy(&from, 0, 0, &out) : -ENOMEM;
            sync_backing(src->backing, DMA_BUF_SYNC_END);
        } else {
            ret = src->picture ? pixels_from_engine(src->picture, 0, 0, &out) : -EINVAL;
        }
        sync_backing(dst->backing, DMA_BUF_SYNC_END);
    }
    dst->delivered = !ret;
    pthread_mutex_unlock(&drv->lock);
    return ret ? VA_STATUS_ERROR_OPERATION_FAILED : VA_STATUS_SUCCESS;
}

static VAStatus put_image(VADriverContextP ctx, VASurfaceID surface_id, VAImageID image_id,
                          int src_x, int src_y, unsigned src_width, unsigned src_height,
                          int dest_x, int dest_y, unsigned dest_width, unsigned dest_height)
{
    struct driver *drv = DRIVER(ctx);
    struct surface *s = handle_get(drv, &drv->surfaces, surface_id);
    VAImage *image = handle_get(drv, &drv->images, image_id);
    struct va_buffer *b = image ? handle_get(drv, &drv->buffers, image->buf) : NULL;

    if (!s)
        return VA_STATUS_ERROR_INVALID_SURFACE;
    if (!b)
        return VA_STATUS_ERROR_INVALID_IMAGE;
    if (is_compressed(s) || src_width != dest_width || src_height != dest_height || src_x ||
        src_y || dest_x ||
        dest_y || (image->format.fourcc == VA_FOURCC_P010) != (s->fourcc == VA_FOURCC_P010))
        return VA_STATUS_ERROR_UNIMPLEMENTED;
    pthread_mutex_lock(&drv->lock);
    int ret = ensure_decodable_backing(drv, surface_id, s);
    if (!ret && !backing_map(s->backing))
        ret = -ENOMEM;
    if (!ret) {
        struct nv12_planes src = planes_of_image(image, b->data);
        struct nv12_planes dst = planes_of_backing(s);
        unsigned bytes = min_of(min_of(src_width, image->width), s->width) * bytes_per_sample(s->fourcc);
        unsigned rows = min_of(min_of(src_height, image->height), s->height);
        sync_backing(s->backing, DMA_BUF_SYNC_START);
        for (unsigned row = 0; row < rows; row++)
            memcpy(dst.luma + (size_t)row * dst.luma_pitch, src.luma + (size_t)row * src.luma_pitch,
                   bytes);
        for (unsigned row = 0; row < (rows + 1) / 2; row++)
            memcpy(dst.chroma + (size_t)row * dst.chroma_pitch,
                   src.chroma + (size_t)row * src.chroma_pitch, (bytes + 1) & ~1u);
        sync_backing(s->backing, DMA_BUF_SYNC_END);
    }
    pthread_mutex_unlock(&drv->lock);
    return ret ? VA_STATUS_ERROR_ALLOCATION_FAILED : VA_STATUS_SUCCESS;
}

static VAStatus acquire_buffer_handle(VADriverContextP ctx, VABufferID buf_id, VABufferInfo *info)
{
    struct va_buffer *b = handle_get(DRIVER(ctx), &DRIVER(ctx)->buffers, buf_id);
    if (!b)
        return VA_STATUS_ERROR_INVALID_BUFFER;
    if (!b->derived_from || (info->mem_type && !(info->mem_type & (VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME |
                                                                    VA_SURFACE_ATTRIB_MEM_TYPE_KERNEL_DRM))))
        return VA_STATUS_ERROR_UNSUPPORTED_MEMORY_TYPE;
    b->untouched = false;
    info->handle = b->derived_from->backing->fd;
    info->type = b->type;
    info->mem_type = VA_SURFACE_ATTRIB_MEM_TYPE_DRM_PRIME;
    info->mem_size = b->derived_from->backing->size;
    return VA_STATUS_SUCCESS;
}

static VAStatus release_buffer_handle(VADriverContextP ctx, VABufferID buf_id)
{
    return handle_get(DRIVER(ctx), &DRIVER(ctx)->buffers, buf_id) ? VA_STATUS_SUCCESS
                                                                  : VA_STATUS_ERROR_INVALID_BUFFER;
}

void surface_vtable(struct VADriverVTable *vt)
{
    vt->vaCreateSurfaces = create_surfaces;
    vt->vaCreateSurfaces2 = create_surfaces2;
    vt->vaDestroySurfaces = destroy_surfaces;
    vt->vaQuerySurfaceAttributes = query_surface_attributes;
    vt->vaSyncSurface = sync_surface;
    vt->vaQuerySurfaceStatus = query_surface_status;
    vt->vaExportSurfaceHandle = export_surface_handle;
    vt->vaQueryImageFormats = query_image_formats;
    vt->vaCreateImage = create_image;
    vt->vaDeriveImage = derive_image;
    vt->vaDestroyImage = destroy_image;
    vt->vaGetImage = get_image;
    vt->vaPutImage = put_image;
    vt->vaAcquireBufferHandle = acquire_buffer_handle;
    vt->vaReleaseBufferHandle = release_buffer_handle;
}
