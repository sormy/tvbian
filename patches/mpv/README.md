# mpv patches

On desktop GL 2.1 with `ARB_texture_rg` but no float textures, as Mesa's `lima` (Mali-450) gives,
mpv samples two-component planes as luminance-alpha (`la8`), its second component from alpha. Its
EGL dma-buf interop imports an NV12 chroma plane as a `GR88` image all the same, whose alpha is 1:
`mpv --hwdec=vaapi`, which on lima falls back from `gpu-next` to `gpu`, showed every picture with
its Cr at maximum. `0001` offers `r8` and `rg8` there as sampled, not rendered, formats.
`packages/media/mpv` rebuilds Debian's `mpv` with it.

| Patch  | Does                                                            | Upstream |
| ------ | --------------------------------------------------------------- | -------- |
| `0001` | `r8` and `rg8` on GL 2.1 with `ARB_texture_rg` alone            | not sent |
| `0002` | VA-API surfaces in the compressed layouts the compositor offers | not sent |
| `0003` | VA-API `wl_buffer`s kept by their memory, not by surface        | not sent |
| `0004` | 10-bit frames shown in 10 bits while a plane takes them         | not sent |
| `0005` | the lines above a Rockchip AFBC picture skipped                 | not sent |
| `0006` | 10-bit video in the compressed layouts a plane takes            | not sent |

`0002` reads the video surface's own dmabuf feedback, not the default one, and has the decoder's
surfaces ask for the layouts it lists for 4:2:0 in Arm's AFBC or Amlogic's scatter FBC. When they
change, the decoder starts anew from the current frame, at the seek: started before it, VP9 met
packets without their references and fell back to software. Our labwc sends the offer
(`patches/labwc/0003`).

`0003` lets a VA driver hand out the decoder's own buffer, another for each picture of a surface, in
place of a copy into the surface's memory: `src/va-driver` does so for the M20's decoder.

`0004`: mpv asks once, as it starts, which formats the compositor takes, and narrows a 10-bit film
to 8 bits for good where the GPU cannot draw it. It now asks again as the video surface's feedback
changes, and the output chain starts or stops converting; the decoder goes on. Our labwc offers NV15
while the video is on a plane (`patches/labwc/0007`).

`0005`: Rockchip's decoders begin an H.264 or HEVC picture 4 lines down its AFBC buffer, so it was
shown 4 lines low, padding on top and its last 4 lines lost. VA-API cannot say so; `src/va-driver`
exports the surface as much taller, and mpv now starts below what an AFBC surface is taller by.
Measured on the M2 Plus: 4.00 lines low before, 0.00 after. Amlogic's pictures begin at the first
line and are left alone.

`0006`: an Amlogic display shows 10-bit video only as its decoder compresses it. mpv narrowed it to
8 bits on the CPU, some 35 of a 4K60 film's 60 frames on the M20. It now collects the layouts listed
for 10-bit 4:2:0 too and has the decoder's surfaces ask for those wherever the driver takes them. On
the RK3528 it gains as well: its decoder writes AFBC faster than NV15, and a 10-bit VP9 clip at 4K60
drops 0 of 477 frames where it dropped 316 to 413 of 600 (3518D, 6.1.172, 2026-12-23). labwc offers
AFBC to a video larger than 1080p alone, so up to 1080p it stays NV15.
