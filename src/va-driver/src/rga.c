#include "rga.h"

#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <sys/ioctl.h>

#define RGA_DEVICE "/dev/rga"
#define RGA_BLIT_SYNC 0x5017
#define RGA_NV12 0x0a
#define RGA_NV15 0x20
#define RGA_RASTER 1
#define NV15_PITCH_ALIGN 16
/* both images through the IOMMU, by their dma-bufs */
#define RGA_MMU_FLAGS (1u << 31 | 1u << 10 | 1u << 8 | 2u << 4 | 1u)

/* struct rga_img_info_t; a 10-bit image's pitch is in bytes too */
struct rga_image {
    uint64_t fd;
    uint64_t chroma, v;
    uint32_t format;
    uint16_t width, height;
    uint16_t x, y;
    uint16_t pitch, rows;
    uint16_t byte_order, alpha_swap, rotation;
    uint16_t layout;
    uint16_t unused[4];
};

/* struct rga_req, of which a copy sets these */
struct rga_request {
    uint8_t mode;
    struct rga_image src, dst, pattern;
    uint64_t masks[2];
    struct {
        uint16_t left, right, top, bottom;
    } clip;
    uint8_t blending[80];
    struct {
        uint8_t enabled;
        uint64_t base;
        uint32_t flags;
    } mmu;
    uint8_t others[200];
};
_Static_assert(offsetof(struct rga_request, dst) == 64 && offsetof(struct rga_request, clip) == 192 &&
                   offsetof(struct rga_request, mmu) == 280 && sizeof(struct rga_request) == 504,
               "the driver's struct rga_req");

int rga_open(void)
{
    return open(RGA_DEVICE, O_RDWR | O_CLOEXEC);
}

int rga_narrow_nv15(int rga, const struct rga_planes *src, const struct rga_planes *dst,
                    unsigned width, unsigned height)
{
    if (src->pitch % NV15_PITCH_ALIGN)
        return -EINVAL;
    struct rga_request request = {
        .src = { .fd = (uint64_t)src->fd, .format = RGA_NV15, .width = (uint16_t)width,
                 .height = (uint16_t)height, .pitch = (uint16_t)src->pitch,
                 .rows = (uint16_t)src->rows, .layout = RGA_RASTER },
        .dst = { .fd = (uint64_t)dst->fd, .format = RGA_NV12, .width = (uint16_t)width,
                 .height = (uint16_t)height, .pitch = (uint16_t)dst->pitch,
                 .rows = (uint16_t)dst->rows, .layout = RGA_RASTER },
        .clip = { .right = (uint16_t)(width - 1), .bottom = (uint16_t)(height - 1) },
        .mmu = { .enabled = 1, .flags = RGA_MMU_FLAGS },
    };
    return ioctl(rga, RGA_BLIT_SYNC, &request) < 0 ? -errno : 0;
}
