#include "gpu.h"

#include <drm_fourcc.h>
#include <gbm.h>

bool gpu_takes(int render_fd, uint32_t drm_format, uint64_t modifier)
{
    struct gbm_device *gpu = gbm_create_device(render_fd);
    if (!gpu)
        return true;
    /* a GPU may import a compressed picture that it cannot draw */
    uint32_t usage = modifier == DRM_FORMAT_MOD_LINEAR ? 0 : GBM_BO_USE_SCANOUT;
    bool takes = gbm_device_is_format_supported(gpu, drm_format, usage) &&
                 gbm_device_get_format_modifier_plane_count(gpu, drm_format, modifier) > 0;
    gbm_device_destroy(gpu);
    return takes;
}

bool gpu_takes_ten_bit_afbc(int render_fd, uint64_t modifier)
{
    static enum { UNASKED, TAKES, TAKES_NOT } ten_bit = UNASKED;
    if (ten_bit == UNASKED)
        ten_bit = gpu_takes(render_fd, DRM_FORMAT_P010, modifier) ? TAKES : TAKES_NOT;
    return ten_bit == TAKES;
}
