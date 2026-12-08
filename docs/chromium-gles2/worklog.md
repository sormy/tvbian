# The patched Chromium: worklog

## 2026-12-06

- `patch.py` moved from `research/` to `src/chromium-gles2/`, packaged as `chromium-gles2` (held):
  `preinst` diverts `/usr/lib/chromium/chromium` to `chromium.debian`, `postinst` patches it into
  place, and a trigger on `/usr/lib/chromium` patches each upgrade again; a build the patcher cannot
  place is linked back unpatched.
- Debian's `156.0.8078.114-1~deb13u1`, newer than the builds validated before: every site, the
  output byte-identical on the host and on the M2 Plus.
- On the M2 Plus the patcher peaked at 3.6 GB of 3.9: four int64 arrays over `.text`'s 62 million
  words, and `padding()` promoting its int8 scan to int64 by concatenating it with `[0]`. Only
  branches and ADRPs keep their targets now, the words are read in place from the mapped binary, and
  the patches are written into a copy: 1.0 GB peak, 743 MB of it anonymous, 13 s; the output
  unchanged.
- The package on the M2 Plus: install patched the binary to the host's bytes;
  `apt-get install --reinstall chromium` upgraded Chromium to `156.0.8078.129-1~deb13u1`, and the
  trigger patched that build too, every site; removal restored Debian's binary to its `md5sums`
  entry.
- `tools/validate/browser.py` now runs Chromium on a GLES 2-only GPU where the patched binary is
  installed. The M2 Plus on next2 7.3.7, the package installed, no one logged in, so each play in a
  headless labwc: every play's video engine interrupts moved, so all went through VA; 1080p60 and
  4K30 in H.264, HEVC and VP9 decoded at full rate, full window and 160 px; 4K60 stalled in most
  runs, 0 to 5.6 decoded a second, one run of the 160 px window holding 60. No play judged: flips
  are counted only in a logged-in desktop session, and a forced connector does not change that. The
  call failed below rate, 22.5 to 25.5 fps sent, on WebRTC's software encoder.
- By hand on the M2 Plus, logged in as `art`, Chromium `.129` patched, YouTube:
  - 6.1.172: the quality menu stops at 720p; every video is a slideshow, 360p too; a video left by
    navigating to another page keeps playing on its plane.
  - 7.3.8 next2, entered by kexec: 1080p by default, 4K60 offered; windowed and full screen both
    play; 4K60 at a few frames a second, silent; the whole desktop, cursor included, freezes while a
    video plays. Other videos play sound once HDMI is the default output.
  - Both kernels: the hardware cursor over a full-screen picture smears its right side horizontally;
    at the top of the screen it does not.
- `tools/validate/youtube.py`: Chromium on YouTube in the logged-in desktop, driven over its
  DevTools pipe; Big Buck Bunny 4K60 (`aqz-KE-bpKQ`), windowed and full screen. On the M2 Plus,
  next2 7.3.8: VP9 profile 0 3840×2160@60 (itag 315); 5.1 to 5.6 flips a second on screen, 19 to 45
  decoded and 15 to 36 dropped, the clock at 0.34× to 0.79×, CPU 84 to 94%: the renderer 128%, the
  GPU process 70%.
- The first runs counted 0 flips: `swayidle` had locked the desktop and the lock screen hid every
  window. `browser.py` and `youtube.py` now treat a locked desktop as no screen.
- Only the primary plane was in use, the composited desktop. labwc ran without
  `WLR_DRM_FORCE_LIBLIFTOFF`: nothing in `tvb-desktop` set it, so its plane patch never ran. With it
  and `WLR_DRM_LIBLIFTOFF_TIMEOUT_MS=16`, Chromium's 2256×1503 page went to Esmart0 over the
  desktop, but no frame was faster: the page is AB24, the video drawn into it by the GPU.
- `WAYLAND_DEBUG`: every buffer Chromium made was AB24 (the page and two small ones), one
  subsurface; no NV12 buffer, so no video for a plane. Mesa `0003` (GBM answering for YUV) was out
  of the series: without it Chromium never makes a VA-API frame an overlay. Mesa rebuilt with it.
- Mesa with `0003` installed: still no NV12 buffer from Chromium. labwc advertises NV12 (linear and
  AFBC) in its dmabuf feedback. Chromium's trace (`disabled-by-default-viz.debug.overlay_planes`):
  one overlay candidate a frame, the page; the video a `TextureDrawQuad` Skia drew.
- `WaylandOverlayDelegation` was not enabled: nothing in the repo turns it on. With it, Chromium
  hands the video to labwc as NV12 subsurfaces; labwc made 3840×2160 NV12 framebuffers, but no plane
  took them: Cluster0 reads YUV only as AFBC, and only Esmart0, the desktop's, has a 4K line buffer.
- `TVB_VA_AFBC=1`, delegation, Mesa `0003` and `0004`: the video on Cluster0 as `YU08` 3840×2160.
  Windowed, at 1197×673, VP0 underran (`POST_BUF_EMPTY`) about 80,000 times a second.
  `display.py --only afbc_video`, a static 4K AFBC picture on Cluster0 at 1920×1080: clean at 2× and
  8× down, underruns and an interrupt storm at 2.7×, 4× and 6×. Full screen, 1.7×: no underrun.
- YouTube reloads its page once on a new profile (`&themeRefresh=1`), about 24 s in; `youtube.py`
  plays again from the start when it does.
- Full screen, AFBC, delegation, QUIC on: the network service's IO thread took 20% of all CPU time
  (80% of a core), the renderer's main thread 17%; the CPU saturated, nothing buffered ahead, 17 to
  29 decoded a second. The box downloads at 125 Mbit/s and more over Wi-Fi: the link is not the
  limit.
- The same with `--disable-quic`: the clock at 0.97×, 52.9 decoded a second, 57 engine interrupts a
  second, but 8.2 flips on screen and 40.7 dropped a second: presentation is the limit now.
- labwc's debug log over a full-screen play: libliftoff tried 13 planes a layer, six of them
  Esmart's region planes, each refusing by a test commit; at 16 ms the search ran out 55 times. At
  50 ms no search ran out and each put the video on Cluster0, yet 8.4 flips a second. Sampled every
  2 s over the window, Cluster0 had no framebuffer: the video was composited; VP0 at 61 interrupts a
  second, no storm.
- AFBC is 4K60's requirement, not an experiment: Mesa `0004` in the series, the VA driver's Chromium
  file sets `TVB_VA_AFBC=1`. `youtube.py` runs each mode in AFBC, judged, and linear, measured.
- Why the full-screen video left Cluster0: labwc tries it under the desktop every 5 s, and
  libliftoff refused it on every plane, "has composited layer on top". Our libliftoff `0014` dropped
  the plane order checks where every zpos is mutable, but not that one: what is composited over a
  layer under the composition layer is drawn into the composition layer, above it. `0014` now says
  so, with a test in libliftoff's suite, `prop@underlay-mutable-zpos`, which fails without the
  change.
- With it, full screen, delegation, QUIC off: AFBC 22.5 flips a second (8.4 before), 48.2 decoded,
  clock 0.84×, no underrun; linear 4.5 flips. The CPU at 83%.
- Two more full-screen AFBC runs on it, under `perf`: 8.7 and 6.0 flips a second. One run judges
  nothing: YouTube's page varies run to run. Over 10 s of play: a renderer's main thread 21.7% of
  all CPU time (most of a core), YouTube's service worker 9.3%, child IO threads 7.4%, labwc 1.8%:
  the page's own threads are the limit now.
- Three runs without `perf`: 5.7, 9.6 and 13.6 flips a second; the 22.5 was the outlier.
- Not the page's CPU: in runs that decode 50 a second with the clock at 0.95× or more, 8 still show
  and 40 drop. `--force-device-scale-factor=1` changes nothing (9.0, 9.6, 7.1 against 8.2, 6.0,
  8.7). viz's damage is YouTube's spinner, 136×136, not the screen; it draws in 3 ms and promotes
  the video every frame.
- The wait is the Wayland round trip. Chromium commits a frame 0.6 ms after a frame callback, and
  only then: 14 to 20 commits a second. labwc's commits come 1 to 11 refresh periods apart.
- labwc's plane patch took a plane's surface out of the composition, so wlroots answered its
  presentation feedback "discarded": 10.8 a second against 7.5 presented. labwc `0001` now marks
  that surface scanned out before each commit: 0.4 discarded a second, 9.8 presented. Flips
  unchanged: 10.2, 8.1, 8.1.
- Where the frame waits, by labwc's own Wayland log and wlroots probes: Chromium commits 1.7 ms
  after a frame callback; labwc commits within 5 ms of that, then waits 52 to 79 ms for the page
  flip to complete before it can commit again. The kernel's commit worker waits 45 to 158 ms on
  fences, about 100 ms typically.
- Those fences are the GPU's: over 2 s of play, each pixel-processor job took a median 59 ms for
  labwc and 46 ms for Chromium, one each a displayed frame, queued behind each other 37 to 64 ms.
  Geometry jobs take 1 to 2 ms. The Mali-450's pixel processor caps the screen near 10 frames a
  second, though the video itself is on Cluster0 and needs no GPU.
- labwc taught to commit the planes alone when the composited output has no damage
  (`scene-helpers.c`, in our `0001`). Its pixel jobs did not stop: a 4K60 VP9 clip full screen in
  Chromium still ran one each flip, so something damages the composition every frame.
- The cost of a pass, no video: a full 2256x1504 redraw by labwc is 19 ms on the pixel processor at
  300 MHz, a cursor-sized one 11 ms. A tiled GPU pays most of a pass whatever its damage.
- The local 4K60 VP9 clip full screen, AFBC, delegation on: 60 decoded a second, 18 on screen. Over
  5 s, 68 flips, each 3 or 4 refresh periods apart; one pixel job each from labwc (20.6 ms) and
  Chromium (34.9 ms); labwc's atomic commit 0.34 ms. So both draw a full buffer each video frame.
- Why, by labwc's Wayland log and a log of its damage and plane choice: full screen, Chromium
  delegates no video. Its root surface holds a transparent single pixel, and a full-window
  subsurface takes a 2256x1503 RGB buffer each frame: the 4K picture drawn by Chromium's GPU, which
  Mesa's AFBC import lets it sample. labwc sees that subsurface damaged where the picture is
  (2234x1269 at y 117) and composites it; it finds no plane candidate in 3028 of 3052 frames, and
  the kernel shows only the primary plane in use. In the 160px runs the NV12 picture does go to its
  own subsurface. So the 35 ms job is Chromium scaling 4K on the GPU, and labwc's follows.
- Tried and reverted: labwc counting a YUV buffer opaque whatever its opaque region. It changed
  nothing: the buffer it was meant for was Chromium's RGB frame, not a video.
- Next: why Chromium's delegated compositing keeps a full-screen video in its own frame.
- The same on YouTube, and it is what spreads the runs. Each surface's buffers by second, from
  labwc's Wayland log: in one full-screen 4K run, seconds 40 to 50 sent 32 to 58 NV12 AFBC pictures
  a second to the video's subsurface and nothing composited, 21.3 on screen over the window; at
  other times, and through most of another run (5.6 on screen), Chromium sent its own 2256x1503
  frame instead, the picture drawn in it. Its trace shows the strategy processor
  (`OverlayProcessorUsingStrategy`) every frame; this build has no delegated processor, and
  `WaylandOverlayDelegation` does not bring one.
- `--enable-hardware-overlays=single-fullscreen,single-on-top,underlay` changed nothing for the
  better: composited nearly throughout, 7.7 on screen.
- Next: Chromium's reason for not promoting the 4K picture, frame by frame.
- The composited stretches are not the overlays: with YouTube's spinner, controls and gradients
  hidden by injected CSS, a run still composited 38 frames a second in two stretches before 4K
  started (an ad, or the start at low quality), then promoted 4K at 41 to 55 a second.
- While 4K was promoted, every presentation feedback came back discarded, 41 to 55 a second.
  Chromium asks for it on its root surface, which holds a transparent single pixel the scene never
  counts as shown; our labwc marked only the plane's own surface presented. Fixed in our labwc
  `0001`: after the frame is built, the plane's surface and every parent above it are marked
  presented, the scene having marked whatever it composited first. In the next run presentations
  matched attaches. Not yet confirmed in a promoted stretch: that run never promoted.
- Three more runs (one with `UseMultipleOverlays`): Chromium promotes the 4K picture in short
  bursts, mostly at the start, then composites it at 8 to 13 frames a second to the end, 4.1 to 6.8
  on screen. Something stateful decides; a candidate's frame rate falling while it is composited
  would keep it composited.
- Next: Chromium's overlay prioritization code, for what demotes a video and what promotes it again.
- Chromium's own rule, from its source (`components/viz/service/display/`): overlay strategies
  default to full screen, single on top and underlay, and the processor drops a candidate whose
  damage rate (the share of drawn frames where its picture changed, averaged over up to 100 changes,
  moved only by steps of 0.1) is under 0.3, unless the full-screen strategy proposed it. No switch
  turns that off. On this 3:2 screen a 16:9 video never fills the output, so it always faces the
  threshold: a stall or the spinner animating over a still picture can pull it under, and once
  composited the picture may not climb back. A downscale-failure memory exists too, for protected
  video only.
- A trace taken together with labwc's Wayland log caught the 720p start, promoted throughout (one or
  two candidates, two or three planes a frame), so the 4K demotion is not yet caught in a trace.
- Not the damage-rate rule: a trace from full screen through the switch to 4K shows one candidate
  promoted on every frame while the picture is composited. It is the wrong one. Each frame Chromium
  queues its primary buffer (ids 1 to 3) and one overlay that alternates between two buffers (4 and
  9), not the video's pool; Wayland shows that overlay as the full-window 2256x1503 RGB subsurface
  and the primary as the root's transparent single pixel. At the switch Chromium imported four 4K
  NV12 buffers (`CreateDmabufBasedBuffer`), showed a few, then composited to the end.
- So the picture is drawn into a render pass that is itself promoted, most likely because the video
  sits in a non-root render pass the page's effects make; a quad inside one is never a candidate.
- Next: the frame's render passes and the quad that puts the video in one.
- The quads drawn at 4K full screen (`disabled-by-default-viz.quads`): tiles, solid colours and two
  render-pass quads a frame, each drawn by "Bypass RPDQ", and no video quad at all. Chromium's
  strategies take candidates from the root render pass's own quads only, so a video inside another
  pass is never one.
- Not YouTube's rounded player: with `#player-api`'s 12 px corners removed the two passes stay (two
  gate runs, 7.8 and 27.5 on screen).
- Not 4K either: our own page, a bare `<video>` at 100vw by 100vh on black, composites full screen
  at 1080p60 too (22 on screen against 52 at 160 px, 60 decoded). A large video is left in a pass of
  its own, which the aggregator does not merge into the root; a small one is promoted.
- Next: why the surface aggregator keeps a full-window video's pass apart.
- Our own page was the bug in the local full-screen runs. Its `<video>` was inline at 100vw by
  100vh: the line's descender overflowed the page, a 15 px scrollbar appeared, and the viewport
  clipped the video (damage 2233 wide, not 2256), which Wayland's `CanHandleCandidate` refuses. The
  scale was not it (`--force-device-scale-factor=1` gave the same 22 against 52). With the video a
  block, `browser.py`'s pages give full screen, AFBC, delegation on: `vp9-4k60.mse.full` 60.0 on
  screen, 60 decoded, 0 dropped, twice; `vp9-1080p60.mse.full` 60.0. The first 4K60 pass.
- Still composited: the same 4K60 clip played as a file (`src`, not MSE), 17.7 and 17.8 on screen; a
  trace shows its texture quad drawn about 18 times a second, while the 1080p60 file is promoted.
  The streams are identical (`ffprobe`), so the file pipeline treats 4K frames differently.
- YouTube's case is separate: there the picture sits in a non-root render pass.
- Our local page in Chromium's tab full screen (`requestFullscreen`, as YouTube does) promotes a
  1080p60 file every time, about 60 a second (3 of 3); the same page full-window without it
  composited 4 of 4 this time, though it promoted once before. So full screen does not nest the
  page; YouTube's extra pass is YouTube's own.
- The video has its own frame sink (`FrameSinkId(7, 2147483649)`, content type video): Chromium
  embeds it as a surface, merged into the page's pass only when nothing above forces a pass. The
  `disabled-by-default-cc.debug` dump at 4K shows surfaces for opacity, a mask and a blend mode, but
  names only the browser's own UI layers, so which one holds the video is not yet known.
- With YouTube's player stripped to its video container (and the ambient backdrop hidden) the gate
  did worse: 2.0 to 7.0 on screen, clock 0.30 to 0.52x, 0.0 s buffered ahead, CPU 74%. The network
  is not the limit (160 to 177 Mbit/s from a Debian mirror over the box's Wi-Fi); the player fetches
  too late, the page's CPU the likely cause.
- CPU per Chromium process through a 4K60 gate run (AFBC, delegation, no QUIC; 20.1 on screen, clock
  0.75x), sampled every 2 s from `/proc/<pid>/stat`: YouTube's renderer 126 to 282%, the GPU process
  8 to 82%, the browser 4 to 84%, the network service 0 to 57%, labwc 2 to 18%, of four cores. The
  renderer is the busiest process the whole run; the GPU process, which decodes and composites,
  stays under one core. Two runs before it gave 9.4 (8.1 s buffered ahead) and 2.0 (0.0 s): the
  buffer starving is not every run's cause.
- YouTube's renderer by thread over 50 s of a 4K60 gate run (4.1 on screen, clock 0.73x): the main
  thread 86% of a core, `ServiceWorker` 31%, `ThreadPoolForeground` 29%, `Media` 9%, `Compositor`
  9%. The main thread, which runs the player's script, its appends and every frame's callbacks, is
  near saturated; YouTube's service worker takes a third of a core more.
- `youtube.py`'s full mode was never full screen during its window: a `requestFullscreen()` on
  `#movie_player` from a script resolves, and YouTube leaves full screen within 4 s
  (`document.fullscreenElement` null by the window). Every full-mode number before this was the
  watch page in a kiosk window. A JS profile of that page (`Profiler`, 15 s): main thread idle 2.1%,
  `maybeUpdateFlexibleMenuImpl` 10.3% and `getPlayerSize` 7.7% (forced layout of the page below the
  player), no window resize in the window.
- Fixed: full mode clicks YouTube's own `.ytp-fullscreen-button` and waits for the change, and fails
  if the page has left full screen before the window. YouTube then makes the whole document full
  screen, and it stays; the two functions leave the profile. The gate in true full screen, AFBC,
  delegation, no QUIC: 10.8 and 11.7 on screen, 48 to 50 decoded and 38 dropped a second, clock 0.62
  to 0.66x, 6.4 to 7.4 s buffered ahead. The buffer is no longer the limit.
- Viz in true YouTube full screen at 4K60 (AFBC, delegation, no QUIC), 12.1 s traced: 290 frames
  drawn, about 24 a second; 198 scheduled 3 planes with no damage (the video promoted), 92 with 2;
  `Swap throttled` 425 times. Chromium promotes the video now; it waits on each swap's completion
  before the next, so the limit has moved past Chromium, to labwc's presentation of its buffers.
- Kernel tracepoints (`gpu_scheduler`, `drm_vblank_event_delivered`) over 3.3 s of the gate in true
  full screen (1.3 on screen that run): labwc (DRM client 1342) composites 6.3 times a second, 13.6
  ms a job on the pixel processor, and the display flips 6.3 times a second, the same; the other
  client, Chromium, runs 51 pixel-processor jobs a second, 60% of the GPU, median 3.1 ms, up to 66.5
  ms. The VA driver uses no GPU. A Chromium trace of the same mode: viz draws 11 frames a second,
  `FinishPaintRenderPass` about 19 ms each, so a draw is several GPU jobs. labwc's frames queue
  behind Chromium's on the one GPU, and a flip waits for its buffer.
- With YouTube's spinner, bezel, controls, gradients and tooltips hidden in true full screen: 10.3
  on screen, as with them. The overlays are not what Chromium draws.
- The clock-timed traces of the last runs partly missed full screen: YouTube had left it for the
  watch page (damage `36,120 1581x890`, the player's box). Kernel tracepoints started inside
  `youtube.py`'s own window instead, full screen checked at its end, 17 s: the gate 10.7 on screen,
  46.7 decoded; flips 11.2 a second; labwc 11.3 pixel-processor jobs a second, 25% of the GPU (about
  22 ms each); Chromium 39.7 jobs a second, 70%. The GPU is saturated, and Chromium's jobs keep pace
  with decoding though a promoted frame draws no quad: a GPU job per decoded frame outside viz's
  draw, an import or a copy, is the suspect.
- Local 4K60 runs, kernel-traced: in `vp9-4k60.mse.160px` Chromium runs 0 to 1 pixel-processor jobs
  a second and labwc about 40 (16 ms each, composing the small video). Chromium's GPU work in the
  YouTube gate is YouTube's page, not a per-frame import. YouTube draws no video to a canvas or
  WebGL in the window (`drawImage`/`texImage2D` hooked: one 2D draw in 15 s).
- YouTube in full screen keeps its watch layout: `document.fullscreenElement` is `HTML`, `ytd-app`
  has `fullscreen` and the player `ytp-fullscreen`, yet `ytd-watch-flexy` stays `default-layout` and
  the player measures 1047x589 CSS pixels in a 1504x1002 viewport; `screen` reads 1504x1002 at 1.5.
  The same from a kiosk window, a maximized one, and a 1280x720 one gone full screen, whether
  entered by a click on `.ytp-fullscreen-button` or the `f` key from `Input.dispatchKeyEvent`.
- Viz in that state, traced inside the window: by the button, 7 frames a second drawn, the player
  box damaged (`210,120 1197x674`) and composited; Chromium 59% of the GPU, labwc 20%, flips 8.4. By
  the `f` key: 489 of 517 frames promoted with no damage, Chromium 17% of the GPU, labwc 4%, flips
  21.6, 21.1 on screen, but 34.5 decoded and 0.0 s buffered ahead: the player starves again once the
  GPU is free.
- No page error as YouTube enters full screen. The order on Wayland: `fullscreenchange` fires at the
  window's old size (1248x678), the resize to 1504x1002 after it. Leaving and re-entering by the `f`
  key once gave YouTube's full-screen layout (`ytd-watch-flexy` `fullscreen full-bleed-player`, the
  player 1504x1002 in `#full-bleed-container`); the same steps in the next run kept
  `default-layout`. The switch depends on timing; not yet reproduced at will.
- That next run, the video promoted in 605 of 634 frames: Chromium 27% of the GPU, labwc 7%, 25.9
  flips and 25.6 on screen, the best gate run yet; 41.4 decoded, clock 0.77x, 0.0 s buffered ahead.
  With the GPU free, the player starving is the limit.
- YouTube's own figures (`getStatsForNerds`) through the gate window, QUIC off: bandwidth 11 to 12.5
  Mbit/s, buffer health swinging 0 to 11 s, then the player reset to 0x0 with nothing buffered (the
  runs that read 0 decoded). QUIC on: 6.4 Mbit/s. VP9 4K60 (itag 315) needs about twice that. A
  plain `fetch()` of 50 MB from inside the same page: 45.9 Mbit/s while the 4K video plays, 99.3
  with it paused. Chromium's network is not the limit; YouTube's player, which handles what it
  fetches on the page's main thread, downloads at a quarter of what the page can.
- The CPU is not throttled: `ondemand`, 2016 MHz most of the time, 80 °C against a 95 °C first trip,
  no cooling state set.
- Twice now, the run in which YouTube did take its full-screen layout (the player in
  `#full-bleed-container`, 1504x1002) had playback dead in the window: video 0x0, 0 decoded, clock
  0, the page's main thread 89.6% idle (JS profile). The layout switch moves the player in the DOM;
  whether the video errors or its decoder fails to come back is not yet read. The display logged
  `POST_BUF_EMPTY` at vp0 1348 times by then (underruns).
- Runs of the instrumented copy fail often (`the player never started`, `Chromium did not answer`);
  the plain `youtube.py` starts the player.
- The dead playback is a reset, not a decoder failure: probed each second (`f` key to full screen,
  out and in again), the video plays to `currentTime` 60.0, waits there (state 3, ready state 2,
  decoded count still), then the player goes to -1 (unstarted) and the video to 0x0, time 0, no
  `MediaError`. Seen twice, both at 60.0, at 1280 wide (the quality not yet raised). It fits YouTube
  cutting off a client it does not trust after a minute; not yet confirmed. YouTube's segment
  requests do not go through the page's `fetch`; reading their HTTP status needs the net log.
  Another run without the reset stalled 5 s at 23.2.
- The 60 s reset is YouTube's servers cutting media off. Chromium's net log through a 4K60 gate:
  segment requests `rn` 1 to 5 bring about 168 MB (one minute of itag 315 at about 22 Mbit/s) at 20
  to 160 Mbit/s, 57 MB in 5.4 s for one; from `rn` 6 every request returns `200 OK` with no media,
  every 2 s, and the player resets. No 403. YouTube's `bandwidth_kbps` (11 Mbit/s) is its own
  estimate, not the link: requests run at 80 to 160 Mbit/s, between idle gaps of 17 to 33 s.
- The same without DevTools (Chromium launched on the video's URL with autoplay, net log only, a
  fresh profile, YouTube's own quality): media until about 68 s, then from `rn` 10 every response
  0.1 kB. Not our automation: a signed-out fresh profile on this box is cut off. YouTube does this
  to a client failing its attestation. Chromium logs
  `GL_INVALID_ENUM: glBindFramebuffer: Invalid framebuffer target` from a WebGL context on YouTube's
  page, with `--disable-webgl2` too; that run fetched no media at all, not yet read why.
- Correction to the plain runs above: an empty `200 OK` also comes while the player's buffer is full
  (a second visit had data at 65 s after empty replies), so a run without the playback position
  proves no cutoff. The position does: a 4K run (`f` key, DevTools reading only) on a profile used
  for a first visit 90 s before stalls at 59.9 s, waits, then the player shows "Something went
  wrong. Refresh or try again later." and resets. A fresh and a used profile both stop at a minute.
  Not WebGL: with `--disable-webgl` no WebGL error is logged and media stops at the same point of
  the plain run. The box's clock is NTP-synchronised, within a second of the host's.
- Firefox ESR on the same box is cut off too. The Wi-Fi receive counter every 10 s, YouTube at its
  own quality, autoplay, a fresh profile, no automation: Firefox downloads 1 to 8 MB each 10 s, 27.5
  MB once at about 100 s, then nothing for the five minutes left of a ten-minute video; Chromium the
  same shape over 3 min. The cutoff is not the patched Chromium's: it is the box or its address.
  About fifty automated fresh-profile 4K loads came from that address today, and YouTube may now be
  refusing it; YouTube runs pause for a few hours, then a single check.
- YouTube left for the synthetic page (`browser.py`), which gains two layouts: `overlay`, a player's
  control bar (translucent, its time changing four times a second) over the full-window video, and
  `fullscreen`, that player in HTML full screen, entered by a key `wtype` presses.
- The baseline, Chromium, AFBC, delegation on, every clip (1080p60, 4K30, 4K60 in H.264, HEVC, VP9):
  every `mse.full` passes; a file in `full` fails at 17.7 to 22.1 on screen for H.264 and VP9 (HEVC
  passes); every 60 fps clip at `160px` fails at 38 to 52; the 4K30 clips pass there. Every clip
  decodes at its rate: the losses are all in presentation.
- VP9 4K60 in the new layouts: `overlay` 54.8 (file) and 55.3 (MSE), 5 dropped a second;
  `fullscreen` 53.9 and 52.1, then 39.7 in a second run. Full screen held each time. Kernel
  tracepoints over `mse.fullscreen`: 40 flips a second, labwc composing 4 times (about 20 ms each),
  Chromium 8 GPU jobs (13 ms). Each bar update makes Chromium redraw its primary buffer, which labwc
  composes on the GPU, and the output's video flips wait behind that commit: a few composes cost
  many frames. Next: Chromium's primary buffer, above the video, on a plane of its own, so a bar
  update costs no compose.
- labwc: a page filling the output over a video gone under goes on the top plane too. VP9 4K60 after
  it: `overlay` 54.6 and 55.2, `fullscreen` 52.9 and 53.0, as before; libliftoff shows the page and
  video on planes with no composition and the drops stay. Removed.
- labwc holding a client's commit until its dma-buf's fence signals
  (`DMA_BUF_IOCTL_EXPORT_SYNC_FILE`, `wlr_surface_lock_pending`): `overlay` 56.0 and 56.4,
  `fullscreen` 53.2 and 53.4, noise. Removed.
- The bar updated once a second instead of four times: `mse.overlay` passes at 59.0 (1.6 dropped a
  second), `mse.fullscreen` 56.8. About one video frame is lost per bar update.
- `--disable-gpu-rasterization`, the bar's tile drawn on the CPU: `overlay` 55.8 and 55.3,
  `fullscreen` 53.7 and 53.3, as before. Not raster: next, a viz trace of a bar update.
- Chromium traced over 3 s of VP9 4K60 MSE, `overlay` against `full` (DevTools tracing: `viz`, `cc`,
  `gpu`, `wayland`). `full`: 60 swaps a second, one gap past 25 ms. `overlay`: 53.5 swaps a second,
  15 gaps of 31 to 53 ms, against 13 renderer draws (the bar). Of the gaps, 8 are Viz holding its
  draw for the renderer's frame (`ProxyMain::BeginMainFrame` 10 to 12.5 ms on `CrRendererMain`,
  aborted and run again) while the video's frames wait submitted; 7 are Viz's BeginFrames stopping
  for about 35 ms, the frame callbacks it runs on coming late from labwc, which composes the page
  for the bar. Next: which of the two each fix removes, the renderer's wait first.
- The bar's damage is small: Chromium marks 40×19 px an update (`WAYLAND_DEBUG`), and labwc with
  `WLR_SCENE_DEBUG_DAMAGE=highlight` repaints only the text. Yet labwc's lima jobs (PP) take 19.9 ms
  median, 4.3 a second, one per bar update. lima sizes a job by the scissor and wlroots 0.18 clips
  by geometry with the scissor off, so every job covers all 2256×1504: reload, shade, write back.
- wlroots `0008`: each GLES2 draw scissored to its region's extents. labwc's PP jobs 0.1 ms median.
  VP9 4K60, file and MSE: `160px` 60.0 and 60.0 (was 37.6 and 38.2), `overlay` 59.8 and 59.9,
  `fullscreen` 58.7 and 58.8, all pass; `mse.full` 60.0; the file in `full` alone fails, 18.3. A
  grim screenshot of the desktop is whole.
- Every clip in every layout on wlroots `0008`, Chromium, AFBC, delegation on: 63 of 72 plays pass.
  Every MSE play passes. A file in `full` fails for 8 of 9 clips, 18.2 to 50.4 on screen (VP9 4K30
  passes at 30.0); a file in `overlay` fails once, VP9 1080p60 at 22.4. The 4K30 clips show 32 to 34
  on screen in `overlay` and `fullscreen`, the bar's updates between the video's frames.
- A file's video is never an overlay candidate. Traced against MSE, VP9 4K60 in `full`: MSE has two
  candidates a frame, draws nothing, and swaps 60 a second; the file has one candidate (the page),
  draws the video as a texture quad over 2256×1269 every frame, and swaps 18 a second, its decoder
  underflowing every 116 ms behind it. VP9 4K30 as a file is composited the same way, at 30 a
  second, which keeps up. Ruled out: the `loop` attribute, and the colour tags (BT.709 tagged, the
  same). Next: what sets a frame's overlay candidacy for a file and not for MSE, in Chromium's
  source.
- The owner saw nothing on the M2 Plus's HDMI panel. The kernel had lost the panel's EDID after a
  test reset `edid_override` (written 05:04): the connector listed only the fallback modes, the CRTC
  ran 1024x768 at 65 MHz while labwc laid out 2256x1504, and VOP2 logged `POST_BUF_EMPTY` at vp0,
  about 90,000 a second at its worst. Flips counted on, so every play since then counted flips of a
  picture nobody saw, the 63-of-72 run included. Recovered without a reboot: `detect` into the
  connector's `status` read the EDID back, a replug made labwc take it, and 1080p then 2256x1504 at
  235.7 MHz brought the picture back, seen.
- Big Buck Bunny, the Blender Foundation's 2160p60 master, 90 s from 2:00: its H.264 (High 5.1, 6.9
  Mbps, copied) and a VP9 encode (libvpx realtime, 27 Mbps), with MSE parts. Chromium, AFBC,
  delegation on, the panel lit and watched, no `POST_BUF_EMPTY` over the run:

  | Clip      | `full`      | `160px`     | `overlay`   | `fullscreen` |
  | --------- | ----------- | ----------- | ----------- | ------------ |
  | H.264     | 59.9        | 60.0        | 58.7        | 57.9         |
  | H.264 MSE | 59.9        | 60.0        | 59.4        | 58.2         |
  | VP9       | 15.7        | 60.0        | 44.1        | 56.4         |
  | VP9 MSE   | 56.7 (.96x) | 58.1 (.96x) | 53.1 (.93x) | 54.2 (.92x)  |

  VP9 MSE decodes 56 to 58 a second at 27 Mbps, its clock falling behind. The owner, watching:
  smooth at times, random stutter; green noise where a frame is composited (AFBC on a GPU that
  cannot sample it); the "exit full screen" bubble half behind the video; black screens at times.

- The same with AFBC off (`TVB_VA_AFBC=0`), each play named on screen (`browser.py --label`), no
  `POST_BUF_EMPTY`:

  | Clip      | `full` | `160px` | `overlay` | `fullscreen` |
  | --------- | ------ | ------- | --------- | ------------ |
  | H.264     | 21.1   | 23.1    | 22.7      | 25.5         |
  | H.264 MSE | 18.1   | 23.1    | 20.2      | 20.5         |
  | VP9       | 8.6    | 46.8    | 29.6      | 25.8         |
  | VP9 MSE   | 50.0   | 57.3    | 33.7      | 34.7         |

  Linear H.264 decodes 30 to 39 a second, its clock at 0.5x; VP9 still 54 to 60. AFBC is what
  carries 4K60 here: with it H.264 passes in every layout.

- Again with AFBC on, each play labelled, the owner naming what each showed. Flips against the
  glass:

  | Play                   | Flips | Seen                      |
  | ---------------------- | ----- | ------------------------- |
  | H.264 `full`           | 60.0  | clean                     |
  | H.264 `160px`          | 60.0  | green garbage             |
  | H.264 `overlay`        | 58.7  | minor artifacts, at start |
  | H.264 `fullscreen`     | 57.0  | minor artifacts, at start |
  | H.264 MSE `full`       | 60.0  | clean                     |
  | H.264 MSE `160px`      | 60.0  | black                     |
  | H.264 MSE `overlay`    | 59.2  | artifacts, stutter        |
  | H.264 MSE `fullscreen` | 57.6  | artifacts, random stutter |
  | VP9 `full`             | 15.6  | green noise               |
  | VP9 `160px`            | 60.0  | green noise               |
  | VP9 `overlay`          | 58.0  | random artifacts          |
  | VP9 MSE `160px`        | 57.6  | black                     |

  A whole frame green: AFBC drawn by a GPU that cannot sample it. A file's video Chromium draws
  itself (never an overlay candidate), so every file it composites is green. An MSE video too small
  for a plane (`MIN_OUTPUT_FRACTION`) reaches labwc, which cannot sample it (wlroots `0005` keeps it
  for a plane) and draws nothing: black. Flips pass every one of them: `browser.py` cannot see a
  picture, and its passes on composited AFBC are void.

## 2026-12-07 — the owner's YouTube on the patched VOP2

- The M2 Plus, its desktop on `drm-rockchip-vop2-rk3528-cluster-prescale.patch`'s `rockchipdrm.ko`,
  Chromium windowed on YouTube, a 1080p game trailer: the video on Cluster0, AFBC 1920x1080 under
  the page, VOP2's interrupt about 80 a second. The owner: random stutter, the previous and next
  pictures interleaved, other artifacts, seconds clean between.
- Switched to 4K: green noise, the plane still taking 1080p frames when read: the 4K frames drawn on
  the GPU, not on the plane.
- V4L2 sets no fence on a picture it decodes and KMS waits on none from it: that a decoder never
  writes a picture still on screen rests on Chromium's order alone, a surface back in its pool only
  once the compositor releases its buffer. Next: the VA driver's decode of each surface beside
  Chromium's `wl_buffer` attach and release (`WAYLAND_DEBUG`), to show whether a surface is decoded
  into while on screen.
- The mixed pictures: wlroots' GLES2 texture locks its client buffer (`render/gles2/texture.c`), and
  so keeps it from `wl_buffer.release` while it is shown. `0005` keeps an AFBC buffer with no
  texture, and nothing locked it: wlroots unlocks a commit's buffer at its end, and Chromium had it
  back while Cluster0 scanned it, its decoder writing the next picture into it.
- One H.264 4K60 MSE play, `WAYLAND_DEBUG=1`, each video buffer's release set against the next
  commit on its surface: 1,292 released while still the surface's newest, 1 after. `0005` now locks
  the source where it has no texture, until the client buffer goes: 0 and 1,280; 59.2 on screen,
  60.0 decoded. The owner, watching: one Big Buck Bunny play perfect.
- The owner: while the video stutters the cursor is sluggish too.
- The full Big Buck Bunny set on the fixed `0005` and the pre-scaling VOP2, labelled, the owner
  naming each play: every play on a plane clean, the watch page included; files composited by
  Chromium green, `mse-160px` black. Flips: `full` 59.0 to 59.2; with the bar over the video
  (`overlay`, `fullscreen`, `page`) 49.6 to 52.4, 7 to 9 dropped a second, against 57.9 to 59.4
  before `0005` held its buffers; decode at 60 throughout. A buffer now comes back a frame later,
  and with the bar each frame its own commit: Chromium's decode pool is the suspect, not measured.
- The bar play's 51 against 58 to 59: the most buffers labwc holds at once is 3 either way, fewer
  often with the bar (132 commits against 271 in `full`), and Chromium commits fewer video pictures
  (569 against 685): it drops before it commits, not for want of buffers. On the installed
  `rockchipdrm.ko`, 51.6: not VOP2. On wlroots with `0005` unlocked, 58.4: the lock. Each buffer now
  comes back after the flip that replaced it, as a texture's does; what in Chromium waits on it, not
  yet found.
- What holds them: each buffer's hold, commit to release, from `WAYLAND_DEBUG`. `full`: median 28.8
  ms, p90 34.9; with the bar: median 27.7, p90 65.8, and 83 of 580 gaps between video commits over
  25 ms against 18 of 684. libliftoff searched 6 times in the log: not it. The GPU's jobs over 5 s
  of the bar play (`drm_sched_job_run`, `_done`): Chromium's GPU process 40 fragment jobs, median
  15.9 ms, longest 38.2, 561 ms in all; labwc's 20, 0.1 ms each. Each bar change redraws Chromium's
  whole page; the display commit carrying it, the video's flip with it, waits on that job, and the
  buffer it replaces comes back two frames late.
