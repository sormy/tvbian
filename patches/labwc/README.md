# labwc — a client's large buffer on a hardware plane

On the Mali-450 at 2256×1504, compositing a browser's page costs labwc 17 ms of a frame's GPU time,
and the page scrolls at 29 fps. The display hardware can show that buffer on an overlay plane and
scale it there; with `0001`, Falkon scrolls a plain page at 57 fps and a rich one at 42 fps on the
H96 Max M2 Plus. `packages/desktop/labwc` rebuilds Debian's `labwc` with it.

| Patch  | Does                                                              | Upstream                                      |
| ------ | ----------------------------------------------------------------- | --------------------------------------------- |
| `0001` | the largest opaque dmabuf that nothing covers, on an output layer | not sent                                      |
| `0002` | `$XDG_RUNTIME_DIR/tvb-screen-captured` while a client captures    | not sent                                      |
| `0003` | a 4K video told the compressed layouts a plane takes it in        | not sent                                      |
| `0004` | `$XDG_RUNTIME_DIR/tvb-video-shown`: which video a plane shows     | not sent                                      |
| `0005` | a full-screen page's own buffer shown over its video, not a copy  | not sent                                      |
| `0006` | a video alone on the display: the composition is not read at all  | not sent                                      |
| `0007` | a video told that a plane takes it in 10 bits                     | not sent                                      |
| `0008` | a video partly off the screen stays on its plane, cropped         | not sent                                      |
| `0009` | a popup goes before the window it belongs to                      | upstream, `30248e1ba3`; the 0.8 branch, #2958 |
| `0010` | a refused commit costs one frame, not the screen                  | not sent                                      |
| `0011` | P010 listed in the AFBC layouts a plane takes                     | not sent                                      |
| `0012` | `0005` beside a film's bars, too, and with the video on top       | not sent                                      |

It needs wlroots' libliftoff interface, `WLR_DRM_FORCE_LIBLIFTOFF=1`, the only DRM interface that
takes output layers, and on the RK3528 a plane search with time to finish (`patches/wlroots`).
`tvb-desktop` sets both on Rockchip's VOP2 and sun4i's DE3. Without the variable labwc behaves as
before. While a software cursor is drawn, as on a display without a cursor plane, nothing goes on
top, where it would hide the cursor; a video goes under the composited output. A buffer the hardware
refuses is composited again from the next frame; a video refused on top goes under for a while, as
where the only plane taking YUV lies beneath the primary, and one refused both ways is composited
until a retry. A frame where only a plane's buffer changed skips the composition, except while a
capture waits: screencopy copies only a commit that carries a composited buffer.

A buffer new to a plane is asked for by a test commit first, over the output, then under it, in the
same frame: committed unasked, a refusal left its place black for some 60 ms. A video refused both
ways is tried again after 250 ms, then ever later up to 5 s, counted for that video, by a timer
where nothing on the screen changes: a play's first pictures may lie in memory the display does not
read. On the M20 half the 4K plays took 7 s to their plane and now all take 2.5 to 3.2 (6.18.70,
2026-12-23). It needs our wlroots' `0011`; `0000` makes the package depend on it and on `0012`.

A buffer gets a plane from an eighth of the output on; a video counts by the pixels it is read from
as well, since a 4K one costs the GPU as much shown small. A linear 4K60 video in a still page on
the M2 Plus, GPU load and frames dropped a second (6.1.172, 2026-12-23):

| Shown at | Screen    | By its place alone | By its own pixels too |
| -------- | --------- | ------------------ | --------------------- |
| 1280x720 | 3840x2160 | 80 %, 40           | 0 %, 1                |
| 768x432  | 3840x2160 | 75 %, 31           | 0 %, 0.5              |
| 768x432  | 2256x1504 | 46 %, 17           | 0 %, 0.1              |
| 480x270  | 2256x1504 | 43 %, 3            | 0 %, 0.1              |

The RK3528's planes scale down 8 times: past it the kernel refuses, and the video is composited.

A commit of the plane's surface, or of a window it sits in, asks for a frame. The windows matter:
wlroots' scene asks none for a surface of which nothing is seen, and Chromium at a pause may commit
only its window, wholly under the video, and draw nothing more until it is answered. On the H313 2
of 18 such pauses were left waiting, one until a screen capture 6.7 s later, and that video came
back drawn by the page, off its plane. With the windows watched none of 30 waits (6.18.70,
2026-12-23). `tools/validate/desktop.py` checks it as `live.covered-window`.

`0002`: a capture copies what the GPU composites, and the Mali-450 cannot read a decoder's AFBC
picture, which stays on its plane and is missing from the capture. While screencopy or dmabuf export
holds an output's rendering, and for three seconds after its last frame, labwc keeps
`$XDG_RUNTIME_DIR/tvb-screen-captured`; the VA driver writes linear pictures while it exists. A
labwc that crashed leaves it behind, and the next one removes it as it starts.

`0003`: at 4K60 a linear picture is more than the H313's memory carries beside its decoder, and its
GPU cannot draw AFBC, so the desktop offers AFBC to no one by default. Once a video larger than
1080p has kept its place on a plane for a second, at once in full screen, labwc asks the kernel by
`DRM_MODE_ATOMIC_TEST_ONLY`, with a scratch buffer, which AFBC layouts a plane would take there, and
sends them in that surface's own dmabuf feedback. It withdraws them when the video is in sight
without a plane, or a new size fails the test. Where the one plane taking AFBC shows the desktop, as
the RK3528's Cluster0 often does, the test has the two trade places. mpv follows it
(`patches/mpv/0002`).

Amlogic's own compression is offered the same way: on the M20 a 4K60 video in it drops nothing after
the first 3 s, where NV12 shows 49 of 60. Only its scatter layout: the basic one hangs the S905L3,
whose display lists it all the same. The kernel's decoder needs meson-codecs `0091`.

A refused video is tried on a plane again after 250 ms, so the layouts are taken back only after 350
ms of frames that find it off its plane: sooner, one refusal would end them. They are offered again
5 s later, then each time after twice as long. wlroots' scene also ends an offer: it sends a surface
its own list when a frame first composites it or tries it on the primary plane. labwc sees that and
sends its list again with the same frame; to have the scene hold back would need new API in wlroots.
On the M20 a video refused twice in a play was back in 0.2 s each time, mpv's decoder never started
anew, and an overlay or the pointer over the video caused no further list (6.18.71, 2026-12-23).

`0004`: a browser's decoder writes AFBC by a switch and does not follow the feedback. labwc keeps
`$XDG_RUNTIME_DIR/tvb-video-shown` for it: `shown 3840 2160` while a plane shows a video of that
size, and `unseen` once an AFBC video has been in sight for 350 ms with no plane to take it and no
GPU to draw it, until its surface is gone or a plane would take a video there in AFBC. The VA driver
decodes linear meanwhile, and in AFBC again once a plane shows the video, and has our Chromium
change over in mid-play (`src/chromium-gles2`, patch 12). Two videos of one size are not told apart.

`0005`: a page over its full-screen video costs a copy of the whole output each time it changes, for
a picture that is the page's buffer already. Where that buffer is the output pixel for pixel, its
video fills what it leaves translucent and nothing lies over it, labwc commits it in the
composition's place. YouTube at 2160p60 with its ambient light, full screen on the M2 Plus at
1920x1080, then shows 53 to 58 of 60 where the copy leaves 26 to 42; at 3840x2160 it stays at 5 to
17, short of memory (6.1.172, 2026-12-23). A menu, a notification, the lock screen or a drawn cursor
brings the composition back. The H313 does not take this path yet.

`0006`: a full-screen video on a plane hides the composition, which the display still reads each
refresh. On the M20 that takes a 4K60 NV12 video from 60 frames a second to 49. Where nothing lies
over the video, all beside it is opaque black and no cursor shows, labwc has wlroots leave the
composition off the display (`patches/wlroots/0012`). A menu, a notification, the pointer, the lock
screen, a capture or the magnifier brings it back with the next frame, and so does whatever is not
known to be black. `t/scene-shows-only.c` holds those conditions at every package build. The desktop
is back 37 to 192 ms after what appears was asked for on the M2 Plus, 51 to 238 on the H313
(2026-12-23).

`0007`: the Mali-450 cannot draw a 10-bit picture, so no feedback lists one, and a player narrowed
each to 8 bits by the CPU: on the RK3528 mpv lost 133 of 366 frames at 4K30. A video of any size
that has kept its place on a plane is now told of NV15 beside the AFBC layouts, by the same test,
and mpv hands the decoder's picture over uncopied (`patches/mpv/0004`): 0 of 300 lost at 4K30, and
at 1080p60 30 % of a core in place of 97 (3518D, 6.1.172, 2026-12-23). The buffer the test shows has
a line more in 32, as 10-bit AFBC takes 16.5 bits a pixel: in one of 16 the kernel refused it. A
video that starts as P010, which Panfrost draws, is told as one in NV12 is; on the H616's plane that
needs `patches/libdrm/0001`, too: mpv's 10-bit 4K60 dropped 232 to 322 of 600 frames on the H313,
and none with both (three rounds by turns, 6.18.71, 2026-12-24).

`0008`: a window larger than the screen, as a 4K video's own size is on most, took its video off the
plane. The GPU cannot draw a compressed picture, so the video was black for 3.5 s on the M20 as full
screen was left, until mpv had started its decoder anew. The plane now shows the part in sight. On
the M2 Plus a 4K AFBC video half off each side, off a corner and past every side, at scale 1 and
1.5, matches the same window drawn by software (6.1.172, 2026-12-23).

`0009`: a client that dies with a menu or bubble open had its window freed first, and labwc then
read the popup's window: a crash, and the session with it. Two browsers killed at once ended it at
the first try, three times of three; 8 rounds with the patch (3518D, 6.1.172, 2026-12-24).

`0010`: after a commit the kernel refused, labwc asked for no other frame, and a video on its plane,
a capture or the pointer asked in vain: the screen stood still until something composited changed.
It now tries again a refresh later. With one commit refused on purpose, by a `drmModeAtomicCommit`
preloaded into labwc, a video over a still page stood until the test stopped waiting at 1.5 s, 10
times of 10; with the patch it lost one frame, 33 ms between two flips, 10 of 10. A refusal that
lasts costs 54 tries a second and no more CPU than the video did, 11 % of a core (M2 Plus, 6.1.172,
2026-12-24).

`0011`: Chromium puts a video on a plane only in a format a client is told of, and a GPU that reads
no P010 leaves it out, as the Mali-450. Its 10-bit videos were then drawn, which that GPU cannot
either: 58 decoded a second and nothing on the plane (3518D, 6.1.172, 2026-12-24). P010 is listed
with the AFBC layouts in which a plane takes `YUV420_10BIT`, and only where the GPU lists none.

`0012`: the page's own buffer is shown where the film leaves bars as well, and where the browser
puts the video over its page. What the page may let through must be black beneath it; Chromium's
window there is one clear pixel declared opaque, under which the scene draws nothing. Beside a glow
that fades in the bars, a 2.4:1 film at 60 on a 1920x1080 screen goes from 40 of 60 to 53, with
`chromium-gles2`'s 19 to 59 (the M2 Plus, 6.1.172, 2026-12-25). Where the scale does not divide the
screen's size, as 1504 lines at 1.5, the page is not the output pixel for pixel and is copied still.
