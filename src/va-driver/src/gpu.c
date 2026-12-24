#include "gpu.h"

#include <gbm.h>

bool gpu_takes(int render_fd, uint32_t drm_format, uint64_t modifier)
{
    struct gbm_device *gpu = gbm_create_device(render_fd);
    if (!gpu)
        return true;
    bool takes = gbm_device_is_format_supported(gpu, drm_format, 0) &&
                 gbm_device_get_format_modifier_plane_count(gpu, drm_format, modifier) > 0;
    gbm_device_destroy(gpu);
    return takes;
}
