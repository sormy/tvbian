# wlroots — time for libliftoff to find a plane

libliftoff tries plane allocations by atomic test commits and gives up after 1 ms. The RK3528's VOP2
on its vendor kernel needs more for one test than that, so the search ends before the overlay plane
and every output layer is composited. `0003` takes the budget from `WLR_DRM_LIBLIFTOFF_TIMEOUT_MS`;
16 lets labwc's planes (`patches/labwc`) through, with no misses. A search runs only when the layers
change, so the budget costs little. `packages/desktop/wlroots` rebuilds Debian's `wlroots` with it.

| Patch  | Does                                                                        | Upstream                       |
| ------ | --------------------------------------------------------------------------- | ------------------------------ |
| `0001` | custom modes handled when a connector connects                              | 0.18.3, backported             |
| `0002` | an output enabled with a custom mode set                                    | 0.18.3, backported             |
| `0003` | libliftoff's allocation timeout from the environment                        | not sent                       |
| `0004` | output layers can stack under the composited output                         | not sent                       |
| `0005` | a client buffer the renderer cannot sample is kept, for a plane to scan out | not sent                       |
| `0006` | NV12 and P010 in AFBC taken as YUV420_8BIT and _10BIT, one plane            | experiment                     |
| `0007` | a synchronized subsurface's damage scaled by its viewport                   | master, `fba00c4a`, backported |
| `0008` | each GLES2 draw scissored to the region it covers                           | not sent                       |
| `0009` | a commit of output layers alone made non-blocking                           | not sent                       |
| `0010` | an NV12 screencopy filled by the display's writeback                        | not sendable as is             |
| `0011` | a test commit tells which output layers a plane takes                       | not sent                       |
| `0012` | the composited content left off the display for a commit                    | not sent                       |
| `0013` | the lines above a picture in an AFBC buffer skipped                         | TVBian only                    |
| `0014` | the GL context left bound where none was before                             | not sent                       |
| `0015` | output layers make way where the cursor finds no plane                      | not sent                       |

`0005` lets a video decoded to AFBC, which the Mali-450 cannot sample, reach the plane that reads
it: without it wlroots drops the buffer at commit, and the surface keeps its previous one. A texture
holds its buffer until it is no longer shown, so `0005` holds one it keeps without a texture as
long: else the client has it back at commit and decodes into the picture on screen. `0006` lets
Chromium's AFBC video, which it can only call NV12 or P010, reach mainline VOP2's Cluster0, which
reads AFBC 4:2:0 only as `YUV420_8BIT` or `_10BIT`; an experiment while AFBC is tried end to end. It
also counts the AFBC formats and NV15 as opaque: a video thought translucent stays off the planes.

`0007` is Kenny Levinsen's, authorship and message kept. A synchronized subsurface's commit is
cached with only what it changed, so its damage was converted without the viewport set earlier: a
page Chromium hands over as a viewport-scaled subsurface, as it does with overlay delegation, was
repainted only over buffer size ÷ scale (⅔ at 1.5), the rest left stale and flickering.

`0008` bounds a tiling GPU's render job by the damage. wlroots clips a draw by its geometry, with
the scissor test off, and lima then renders every tile of the output: a 40×19 change, a video
player's clock, cost labwc a 20 ms job on the Mali-450 at 2256×1504, and the video's flips waited
behind it. With it the job takes 0.1 ms.

`0009` lets a commit of output layers alone, a video's plane with the composited buffer kept, return
at once. Made blocking, it held labwc's thread up to a refresh each frame, and a client commit that
arrived meanwhile missed the next vblank.

`0010` captures an output by its DRM writeback connector where its CRTC has one: a whole-output
screencopy frame offers NV12 first, an NV12 dmabuf is tested against the kernel and written at the
output's next commit that changes the picture, its composited buffer or a plane, and the frame is
ready on the job's out-fence. Where the writeback connector has `Broadcast RGB`, it asks for `Full`:
a stream's viewer wants full range. Planes stay planes, so no render lock is taken and labwc's
capture flag stays down. A buffer the writeback refuses fails the frame, not the client. It accepts
a buffer smaller than the frame announced, which `wlr-screencopy` does not allow; split in two, the
backend's writeback and its capture, and written for `ext-image-copy-capture-v1`, it could be sent.

Debian packages no 0.18.3 (sid went to 0.19 and 0.20, another ABI, which labwc 0.8 does not build
against), so its DRM fixes are backported onto Debian's 0.18.2.

`0011` fills in `wlr_output_layer_state.accepted` after `wlr_output_test_state()` as its header
says, not after a commit alone: labwc learnt that no plane takes a video once its place was black on
the screen. The package provides `wlroots-layer-tests` (`0000`), which our labwc depends on.

`0012` adds `wlr_output_set_composition_hidden()`: the next commit, if it has no buffer, leaves the
primary plane off. Every other commit shows it again, so a compositor that stops asking has it back;
one that would need composition for a layer fails rather than show black. The package provides
`wlroots-hidden-composition` for it.

`0013` is TVBian only: an agreement between `src/va-driver` and this backend by a field made for
something else, which upstream has no other user for. Rockchip's decoders begin an H.264 or HEVC
picture 4 lines down its AFBC buffer, and neither VA-API nor linux-dmabuf can say so; Chromium
showed it 4 lines low. The driver puts the lines, times the pitch, into the byte offset of the
second plane, which AFBC does not have and Chromium passes on unread. The framebuffer is made as
much taller and scanned out from below them. A value other than 0 to 16 whole lines is ignored, and
none reaches KMS, which refuses an offset for a plane that is not there. mpv takes the surface as
one plane and crops by itself (`patches/mpv/0005`).

`0014`: each import, update or end of a client's texture binds the GL context and then restores what
was bound before, in labwc nothing. Unbinding flushes, and on Panfrost a flush allocates, maps and
unmaps buffers, though a video on a plane is never drawn. Left bound, labwc takes 2.5 ms of CPU a
frame where it took 3.4, the H313 playing 1080p60 full screen in Chromium (6.18.70, 2026-12-23).
Another renderer's context is still restored, and a renderer made anew after a GPU reset binds its
own: tried on the H313 by a preloaded library that reports the reset, as Mesa reports none there.

`0015`: wlroots cannot commit while the cursor has no plane, and libliftoff takes the cursor for one
layer among the others. Where the planes do not take all, each frame was given up. After one such
frame the output layers are composited in the next commit and told so, and it goes out. With the
cursor refused a plane on purpose as long as a video holds one, the M2 Plus showed no frame in 2 s,
and shows the first after 33 to 75 ms with the patch, 10 rounds each; refused once, no frame is lost
either way (6.1.172, labwc `0010`, 2026-12-24).
