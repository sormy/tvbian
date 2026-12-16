/* Screencopy of the first output into NV12 buffers the display's writeback fills, for a time:
 * a new buffer each frame (fresh) or a pool reused in turn (pool:N). Prints frames a second. */
#include <fcntl.h>
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <poll.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>

#include "linux-dmabuf-v1-client.h"
#include "wlr-screencopy-unstable-v1-client.h"

#define DMA_HEAP "/dev/dma_heap/system"
#define DRM_FORMAT_NV12 0x3231564e
#define MACROBLOCK_ROWS 16
#define MAX_POOL 16
/* the clip's frame number: 16 bars across its top tenth, read at a quarter and three quarters down */
#define FRAME_BITS 16
#define BAR_BAND_SHARE 0.1
#define WHITE_THRESHOLD 128
#define LOOP_SHARE 0.5
#define CLIP_FRAMES 1800

struct nv12 {
    int fd;
    struct wl_buffer *buffer;
    const uint8_t *luma;
    size_t size;
};

struct order {
    int last;
    unsigned fresh, same, older, torn;
};

static uint32_t capture_width, capture_height;

static struct wl_output *output;
static struct zwlr_screencopy_manager_v1 *manager;
static struct zwp_linux_dmabuf_v1 *dmabuf;
struct capture {
    struct zwlr_screencopy_frame_v1 *frame;
    struct nv12 fresh;
    bool nv12_offered, buffer_done, copying, ready, failed;
    double asked;
    struct nv12 *filled;
};

static double now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static void global(void *data, struct wl_registry *registry, uint32_t name, const char *interface,
                   uint32_t version)
{
    if (!strcmp(interface, wl_output_interface.name) && !output)
        output = wl_registry_bind(registry, name, &wl_output_interface, 1);
    else if (!strcmp(interface, zwlr_screencopy_manager_v1_interface.name))
        manager = wl_registry_bind(registry, name, &zwlr_screencopy_manager_v1_interface, 3);
    else if (!strcmp(interface, zwp_linux_dmabuf_v1_interface.name))
        dmabuf = wl_registry_bind(registry, name, &zwp_linux_dmabuf_v1_interface, 3);
}

static void global_remove(void *data, struct wl_registry *registry, uint32_t name) {}

static const struct wl_registry_listener registry_listener = { global, global_remove };

static void on_buffer(void *data, struct zwlr_screencopy_frame_v1 *frame, uint32_t format,
                      uint32_t width, uint32_t height, uint32_t stride) {}
static void on_flags(void *data, struct zwlr_screencopy_frame_v1 *frame, uint32_t flags) {}
static void on_ready(void *data, struct zwlr_screencopy_frame_v1 *frame, uint32_t hi, uint32_t lo,
                     uint32_t nsec)
{
    ((struct capture *)data)->ready = true;
}
static void on_failed(void *data, struct zwlr_screencopy_frame_v1 *frame)
{
    ((struct capture *)data)->failed = true;
}
static void on_damage(void *data, struct zwlr_screencopy_frame_v1 *frame, uint32_t x, uint32_t y,
                      uint32_t w, uint32_t h) {}
static void on_linux_dmabuf(void *data, struct zwlr_screencopy_frame_v1 *frame, uint32_t format,
                            uint32_t width, uint32_t height)
{
    if (format == DRM_FORMAT_NV12)
        ((struct capture *)data)->nv12_offered = true;
}
static void on_buffer_done(void *data, struct zwlr_screencopy_frame_v1 *frame)
{
    ((struct capture *)data)->buffer_done = true;
}

static const struct zwlr_screencopy_frame_v1_listener frame_listener = {
    on_buffer, on_flags, on_ready, on_failed, on_damage, on_linux_dmabuf, on_buffer_done,
};

static struct nv12 nv12_create(uint32_t width, uint32_t height)
{
    uint32_t rows = (height + MACROBLOCK_ROWS - 1) / MACROBLOCK_ROWS * MACROBLOCK_ROWS;
    struct dma_heap_allocation_data allocation = {
        .len = (size_t)width * rows * 3 / 2,
        .fd_flags = O_RDWR | O_CLOEXEC,
    };
    int heap = open(DMA_HEAP, O_RDWR | O_CLOEXEC);
    if (heap < 0 || ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &allocation) < 0) {
        perror(DMA_HEAP);
        exit(1);
    }
    close(heap);
    struct zwp_linux_buffer_params_v1 *params = zwp_linux_dmabuf_v1_create_params(dmabuf);
    zwp_linux_buffer_params_v1_add(params, allocation.fd, 0, 0, width, 0, 0);
    zwp_linux_buffer_params_v1_add(params, allocation.fd, 1, width * height, width, 0, 0);
    struct nv12 b = { allocation.fd,
                      zwp_linux_buffer_params_v1_create_immed(params, width, height,
                                                              DRM_FORMAT_NV12, 0),
                      mmap(NULL, allocation.len, PROT_READ, MAP_SHARED, allocation.fd, 0),
                      allocation.len };
    zwp_linux_buffer_params_v1_destroy(params);
    return b;
}

/* The clip's frame number in a captured picture, once the writeback has written it; -1 if the
 * two rows of bars disagree. The clip is 16:9, centred in the capture. */
static int read_number(const struct nv12 *b)
{
    struct pollfd written = { b->fd, POLLIN, 0 };
    if (!getenv("WBCOPY_NO_FENCE_WAIT"))
        poll(&written, 1, 1000);
    struct dma_buf_sync sync = { DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ };
    ioctl(b->fd, DMA_BUF_IOCTL_SYNC, &sync);
    double clip_height = capture_width * 9.0 / 16, top = (capture_height - clip_height) / 2;
    int numbers[2] = { 0, 0 };
    for (int row = 0; row < 2; row++) {
        int y = top + clip_height * BAR_BAND_SHARE * (row ? 0.75 : 0.25);
        for (int bit = 0; bit < FRAME_BITS; bit++) {
            int x = (bit + 0.5) * capture_width / FRAME_BITS;
            if (b->luma[(size_t)y * capture_width + x] > WHITE_THRESHOLD)
                numbers[row] |= 1 << bit;
        }
    }
    sync.flags = DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ;
    ioctl(b->fd, DMA_BUF_IOCTL_SYNC, &sync);
    return numbers[0] == numbers[1] ? numbers[0] : -1;
}

static void count_order(struct order *o, int number)
{
    if (number < 0)
        o->torn++;
    else if (number == o->last)
        o->same++;
    else if (number < o->last && o->last - number < CLIP_FRAMES * LOOP_SHARE)
        o->older++;
    else
        o->fresh++;
    if (number >= 0)
        o->last = number;
}

static void nv12_destroy(struct nv12 *b)
{
    munmap((void *)b->luma, b->size);
    wl_buffer_destroy(b->buffer);
    close(b->fd);
}

int main(int argc, char **argv)
{
    if (argc != 6) {
        fprintf(stderr, "usage: %s fresh|pool:N <width> <height> <seconds> <frames in flight>\n", argv[0]);
        return 2;
    }
    int pool_size = strncmp(argv[1], "pool:", 5) ? 0 : atoi(argv[1] + 5);
    uint32_t width = atoi(argv[2]), height = atoi(argv[3]);
    capture_width = width;
    capture_height = height;
    struct order order = { -1, 0, 0, 0, 0 };
    double seconds = atof(argv[4]);
    int in_flight = atoi(argv[5]);
    if (pool_size > MAX_POOL || in_flight < 1 || in_flight > MAX_POOL)
        return 2;

    struct wl_display *display = wl_display_connect(NULL);
    if (!display)
        return 1;
    wl_registry_add_listener(wl_display_get_registry(display), &registry_listener, NULL);
    wl_display_roundtrip(display);
    if (!output || !manager || !dmabuf) {
        fprintf(stderr, "no output, screencopy or linux-dmabuf\n");
        return 1;
    }

    struct nv12 pool[MAX_POOL];
    for (int i = 0; i < pool_size; i++)
        pool[i] = nv12_create(width, height);

    unsigned frames = 0, refused = 0, asked_count = 0;
    double copy_time = 0, start = now();
    struct capture captures[MAX_POOL] = { 0 }, held = { 0 };
    for (;;) {
        bool running = now() - start < seconds, busy = false;
        for (int i = 0; i < in_flight; i++) {
            struct capture *c = &captures[i];
            if (!c->frame && running) {
                *c = (struct capture){ .frame = zwlr_screencopy_manager_v1_capture_output(manager, 0, output) };
                zwlr_screencopy_frame_v1_add_listener(c->frame, &frame_listener, c);
            }
            if (c->frame && c->buffer_done && !c->copying && !c->failed) {
                if (!c->nv12_offered) {
                    fprintf(stderr, "the compositor offers no NV12\n");
                    return 1;
                }
                struct nv12 *b = pool_size ? &pool[asked_count % pool_size]
                                           : (c->fresh = nv12_create(width, height), &c->fresh);
                asked_count++;
                c->filled = b;
                c->asked = now();
                c->copying = true;
                zwlr_screencopy_frame_v1_copy_with_damage(c->frame, b->buffer);
            }
            if (c->frame && (c->ready || c->failed)) {
                copy_time += now() - c->asked;
                zwlr_screencopy_frame_v1_destroy(c->frame);
                /* WBCOPY_READ_AT_ONCE: this picture is read on its ready, as an encoder handed it
                 * would; otherwise the one before is read now, while this one may still be written */
                if (getenv("WBCOPY_READ_AT_ONCE") && c->ready) {
                    count_order(&order, read_number(c->filled));
                    if (!pool_size)
                        nv12_destroy(&c->fresh);
                    c->frame = NULL;
                    i--;
                    continue;
                }
                if (held.filled) {
                    count_order(&order, read_number(held.filled));
                    if (!pool_size)
                        nv12_destroy(&held.fresh);
                }
                held = (struct capture){ 0 };
                if (c->ready) {
                    held.fresh = c->fresh;
                    held.filled = pool_size ? c->filled : &held.fresh;
                } else if (!pool_size && c->fresh.buffer) {
                    nv12_destroy(&c->fresh);
                }
                frames += c->ready;
                refused += c->failed;
                c->frame = NULL;
                i--;
                continue;
            }
            busy |= c->frame != NULL;
        }
        if (!busy)
            break;
        if (wl_display_dispatch(display) < 0)
            return 1;
    }
    double elapsed = now() - start;
    printf("%s %ux%u, %d in flight: %.1f frames a second, copy %.1f ms mean, %u refused; "
           "pictures new %.1f a second, %u repeated, %u older, %u torn\n",
           argv[1], width, height, in_flight, frames / elapsed,
           1000 * copy_time / (frames + refused), refused, order.fresh / elapsed, order.same,
           order.older, order.torn);
    for (int i = 0; i < pool_size; i++)
        nv12_destroy(&pool[i]);
    wl_display_disconnect(display);
    return refused ? 1 : 0;
}
