# labwc — a client's large buffer on a hardware plane

On the Mali-450 at 2256×1504, compositing a browser's page costs labwc 17 ms of a frame's GPU time,
and the page scrolls at 29 fps. The display hardware can show that buffer on an overlay plane and
scale it there; with `0001`, Falkon scrolls a plain page at 57 fps and a rich one at 42 fps on the
H96 Max M2 Plus. `packages/desktop/labwc` rebuilds Debian's `labwc` with it.

| Patch  | Does                                                              | Upstream |
| ------ | ----------------------------------------------------------------- | -------- |
| `0001` | the largest opaque dmabuf that nothing covers, on an output layer | not sent |
| `0002` | `$XDG_RUNTIME_DIR/tvb-screen-captured` while a client captures    | not sent |

It needs wlroots' libliftoff interface, `WLR_DRM_FORCE_LIBLIFTOFF=1`, the only DRM interface that
takes output layers, and on the RK3528 a plane search with time to finish (`patches/wlroots`).
`tvb-desktop` sets both on Rockchip's VOP2 and sun4i's DE3. Without the variable labwc behaves as
before. While a software cursor is drawn, as on a display without a cursor plane, nothing goes on
top, where it would hide the cursor; a video goes under the composited output. A buffer the hardware
refuses is composited again from the next frame; a video refused on top goes under for a while, as
where the only plane taking YUV lies beneath the primary, and one refused both ways is composited
until a retry. A frame where only a plane's buffer changed skips the composition, except while a
capture waits: screencopy copies only a commit that carries a composited buffer.

`0002`: a capture copies what the GPU composites, and the Mali-450 cannot read a decoder's AFBC
picture, which stays on its plane and is missing from the capture. While screencopy or dmabuf export
holds an output's rendering, and for three seconds after its last frame, labwc keeps
`$XDG_RUNTIME_DIR/tvb-screen-captured`; the VA driver writes linear pictures while it exists. A
labwc that crashed leaves it behind, and the next one removes it as it starts.
