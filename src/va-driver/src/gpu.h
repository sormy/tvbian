/* What the display's own GPU reads, as its Mesa driver says. */
#ifndef VAAPI_GPU_H
#define VAAPI_GPU_H

#include <stdbool.h>
#include <stdint.h>

/* true where there is no GPU to ask */
bool gpu_reads(int render_fd, uint32_t drm_format);

#endif
