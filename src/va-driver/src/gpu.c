#include "gpu.h"

#include <gbm.h>

bool gpu_reads(int render_fd, uint32_t drm_format)
{
    struct gbm_device *gpu = gbm_create_device(render_fd);
    if (!gpu)
        return true;
    bool reads = gbm_device_is_format_supported(gpu, drm_format, 0);
    gbm_device_destroy(gpu);
    return reads;
}
