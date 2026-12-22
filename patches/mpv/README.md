# mpv patches

On desktop GL 2.1 with `ARB_texture_rg` but no float textures, as Mesa's `lima` (Mali-450) gives,
mpv samples two-component planes as luminance-alpha (`la8`), its second component from alpha. Its
EGL dma-buf interop imports an NV12 chroma plane as a `GR88` image all the same, whose alpha is 1:
`mpv --hwdec=vaapi`, which on lima falls back from `gpu-next` to `gpu`, showed every picture with
its Cr at maximum. `0001` offers `r8` and `rg8` there as sampled, not rendered, formats.
`packages/media/mpv` rebuilds Debian's `mpv` with it.

| Patch  | Does                                                 | Upstream |
| ------ | ---------------------------------------------------- | -------- |
| `0001` | `r8` and `rg8` on GL 2.1 with `ARB_texture_rg` alone | not sent |
