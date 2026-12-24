/* What the display's own GPU takes, as its Mesa driver says. */
#ifndef VAAPI_GPU_H
#define VAAPI_GPU_H

#include <stdbool.h>
#include <stdint.h>

/* whether it imports pictures laid out so: linear ones to draw, compressed ones perhaps for a
 * display plane alone; true where there is no GPU to ask */
bool gpu_takes(int render_fd, uint32_t drm_format, uint64_t modifier);
/* asked once: an import its Mesa refuses takes Chromium's GPU process down */
bool gpu_takes_ten_bit_afbc(int render_fd, uint64_t modifier);

#endif
