# The M20's H.264 encoder fed RGB

Whether the GXLX2's HCODEC takes a screen capture's 32-bit RGB and converts it to YUV itself, so no
GPU conversion is needed. It does, up to its 1920x1088 limit.

`0001` applies to `meson-sm1-codecs` after `packages/modules/meson-venc`'s patches. It offers
`V4L2_PIX_FMT_RGBX32` (`XB24`), passes its one plane to MFDIN in the vendor's linear mode (`iformat`
12, `r2y_en`), and drops the vendor's forcing of every `FMT_RGBA8888` frame through GE2D scaling,
which our kernel does not build.

Measured on the M20, 6.18.68 with `0081`, by kexec, 2026-12-15 (box: `rgbenc.sh`-style FFmpeg
`h264_v4l2m2m` runs, `testsrc2` at 1920x1080, 8 Mbit/s, decoded in software against the source):

| Input                           | Y PSNR  | U PSNR  | V PSNR  | 300 frames |
| ------------------------------- | ------- | ------- | ------- | ---------- |
| NV12                            | 45.6 dB | 44.1 dB | 44.3 dB | 4.84 s     |
| RGBX, through the vendor's GE2D | 5.5 dB  | 4.7 dB  | 4.8 dB  | —          |
| RGBX, MFDIN converting          | 44.2 dB | 43.5 dB | 43.6 dB | 6.98 s     |

The times include FFmpeg copying each frame into the encoder's buffers on the CPU (9.5 s of CPU for
RGBX, 4.8 s for NV12). The encoder refuses 2256x1504 from any input (`Stepwise 64x64 - 1920x1088`).

Not done: the conversion matrix and range MFDIN applies; the HEVC encoder; a VA-API path that hands
Sunshine's capture to it as a dma-buf.
