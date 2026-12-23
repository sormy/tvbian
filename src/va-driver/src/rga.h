/* Rockchip's 2D engine by its own driver's interface, rga_multicore's. */
#ifndef VAAPI_RGA_H
#define VAAPI_RGA_H

#include <stdint.h>

/* a dma-buf of two planes, the chroma after so many rows of the luma's pitch */
struct rga_planes {
    int fd;
    unsigned pitch;
    unsigned rows;
};

/* the engine's device, -1 where there is none */
int rga_open(void);
/* NV15 into NV12, each sample's low two bits dropped; -errno where the engine cannot: it reads a
 * pitch off 16 bytes wrong, and says nothing */
int rga_narrow_nv15(int rga, const struct rga_planes *src, const struct rga_planes *dst,
                    unsigned width, unsigned height);

#endif
