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

## 2026-12-08 — YouTube 4K60 on the M2 Plus: the network, then the page

- `youtube.py`, Big Buck Bunny VP9 4K60, next2 7.3.8, as shipped: 12–21 on screen, 21–34 decoded a
  second, clock 0.41–0.64×, 0.0 s buffered ahead in every play: the video starved.
- `CHROMIUM_FLAGS=--disable-quic`: 8.8 s buffered, 48–51 decoded a second, yet 12–17 on screen, 36
  dropped a second, CPU 96%. The video on Cluster0 at 1197x673, not composited.
- The local VP9 4K60 clip through MSE, `browser.py`: 60 decoded, 53–60 on screen in every layout,
  full width and 160px passing. The video path carries 4K60; YouTube's page does not leave it CPU.
- In the YouTube tab's renderer, two main threads at 73–94% each, one its service worker's; about
  1000 minor faults a second each, no swap, no reclaim: JavaScript, not memory pressure.
- `--disable-quic` now in `tvb-va-driver`'s Chromium flags; the browser process carries it. Five
  plays: 45–51 decoded a second, clock 0.61–0.83×, against 21–34 and 0.41–0.64× with QUIC. Two
  windowed plays still ended with 0.0 s buffered, the decoder at 45–50: the network is not yet out
  of the way there, the box's Wi-Fi holes a suspect.

## 2026-12-08 — the bar's redraw: Skia's draws unscissored

- `overlay`, H.264 1080p60, next2 7.3.8, labwc with wlroots `0008`, 3 s traced (viz, gpu, the GPU
  scheduler): 168 frames; viz's damage `0,0 0x0` in 155, `21,1410 59x28` in 12, the bar. The GPU's
  pixel jobs: labwc's 13, 0.1 ms median; Chromium's 26, of which 13, one per bar update every 250
  ms, took 13 to 18 ms.
- Mesa's Gallium trace (`GALLIUM_TRACE`) crashes Chromium's GPU process, exit 139: not usable.
- `LIMA_DEBUG=dump` over the same play: Chromium's 97 composite jobs cover all 141×94 tiles of its
  2256×1503 buffer, every draw's scissor the whole buffer; its raster jobs, 2272×128. lima bounds a
  job by the union of its draws' scissors, the viewport where the scissor is off (`lima_draw.c`),
  and reloads and writes back every tile in it.
- Skia crops a quad to a rect clip by geometry and turns the scissor off. Its GL backend passes a
  pass's content bounds to a tiler only through `GL_QCOM_tiled_rendering`
  (`GrGLGpu::beginCommandBuffer`), which Mesa does not offer. Next: a `patch.py` change scissoring
  each draw of a pass to its content bounds, as wlroots `0008` does for labwc.
- Debian's security build, 156.0.8078.129, carries a newer Skia than 156.0.8078.79, whose debug
  symbols are the only ones Debian publishes: `onBindPipeline` there sets `fCurrentPipelineBounds`
  (`this+0x88`) to `{0, 0, width, height}` and scissors an unscissored draw to it, off when it is
  the whole target. `fContentBounds` is at `this+0x44`, as `onBegin` passes it to
  `beginCommandBuffer`.
- `patch.py` 8: those bounds start from the pass's content bounds, `ldur q0, [x22, #0x44]` and
  `str q0, [x20, #0x88]!` for the two words storing them. On the M2 Plus, the same 3 s trace:
  Chromium's pixel jobs 0.1 ms median, the longest three 5 to 6 ms, against thirteen of 13 to 18 ms.
  `browser.py`, H.264 1080p60, every layout passes: `overlay` 59.5 (was 55.6), `fullscreen` 59.2
  (54.8), `page` 59.0 (55.1), `mse.overlay` 59.7, `mse.fullscreen` 59.2, `mse.page` 59.6. A
  watch-page screenshot and a long page scrolled twice draw whole, no stale strip.

## 2026-12-08 — a video's plane when its page goes, next2

- H.264 1080p60 on Cluster0 in the patched Chromium, M2 Plus, next2 7.3.8; then the tab navigated to
  `about:blank`, the playing `<video>` removed from the page, or set `display: none`: each time
  Cluster0 off within 1 s, Esmart0 alone after, and so once Chromium closed. 6.1's case, a YouTube
  video still on its plane after navigating, not tried here: 6.1 waits.

## 2026-12-08 — VP9 4K60 at 27 Mbps: MSE's shortfall was the page's timing

- The same 90 s VP9 4K60 at 27 Mbps, M2 Plus, next2 7.3.8, alone through FFmpeg: 75 a second on V4L2
  request or VA for 30 s; the whole clip through VA 78 linear, 98 AFBC.
- In Chromium, rkvdec's input queue traced in its own ftrace instance (`v4l2_qbuf`, `v4l2_dqbuf`,
  minor 6, type 10): 62.5 to 63.2 pictures a second in each play, MSE as file, hidden frames
  included; the queue never empty. No swap used, 43% of the CPU idle.
- An MSE play's decoding spanned 10 s, a file play's 14 s: the page fetches the 304 MB part before
  playing, and its warm-up ran from the page's load, so the window began as playback did. Timed from
  the first `playing` instead: every MSE play decodes 60.0 a second, its clock 1.00x.

  | Play          | `full` | `160px` | `overlay` | `fullscreen` | `page` |
  | ------------- | ------ | ------- | --------- | ------------ | ------ |
  | file, shown   | 20.1   | 60.0    | 56.4      | 56.9         | 57.5   |
  | file, dropped | 37.3   | 0.2     | 3.7       | 3.2          | 2.5    |
  | MSE, shown    | 59.4   | 60.0    | 57.9      | 57.0         | 57.5   |
  | MSE, dropped  | 0.4    | 0.0     | 2.2       | 3.0          | 2.7    |

## 2026-12-08 — VP9 4K60 `full` from a file: the plane refused, the VOP underrunning

- VOP2 planes sampled each 0.5 s over a run: from a file in `full` the video was on Cluster0
  (3840x2160 AFBC) in 4 of 18 samples, the rest composited; through MSE, 16 of 19. Not the plays'
  order (MSE first: file `full` 19.7 on screen), not the `loop` attribute (20.1), not the streams'
  metadata (the same colour fields, aspect, range).
- labwc `-V` logged to a file through the test session's command: 16 "planes refused a 3840x2160
  buffer: composited for a while" in a run, and 7,678 `eglCreateImageKHR` `EGL_BAD_MATCH`, Lima
  importing the AFBC picture to composite it: those frames never show.
- `drm.debug=0x04` over the file plays: no plane check refused the video, but `POST_BUF_EMPTY` at
  VP0, over 420,000 suppressed; the storm stops when the plays do. The plane test labwc sees fail is
  then likely the commit's.
- H.264 4K60 in the same five layouts underruns as much (1.3 million suppressed each), yet shows
  59.9 in `full`: the storm is this boot's, not VP9's, and not why VP9's `full` drops.
- On the pre-scale display module, the storm gone, `full` from a file still shows 8 to 43. Planes
  sampled: the video off Cluster0 for the play's first 18 s or all of it, without any plane refused
  by the kernel or labwc. `WAYLAND_DEBUG` on Chromium: no video subsurface the whole play, its only
  dmabufs the ARGB window and a 223x89 one, 285 commits in 19 s; Chromium draws the video itself.
  The fetch ruled out: loopback at 4 MB/s after a 100 MB burst. `--vmodule` on overlay code prints
  nothing in Debian's release build.
- Chromium 156's source: the file play is decoded by `VaapiVideoDecoder` (its own log), so no
  software fallback. Viz drops an overlay candidate that is not actively changing or whose power
  gain is below 0 (`overlay_processor_using_strategy.cc:609-611`); fullscreen is exempt. The page
  changed to start a file play at `canplaythrough` plus 5 s: `full` 57.9 and 58.4 on screen, the
  video on Cluster0 for every sample of both plays, where starting at once gave 8 to 43.
- Patch 9: the constructor of `OverlayProcessorUsingStrategy` at `0xd84135c` in
  `156.0.8078.129-1~deb13u1` stores `prioritization_config_` as
  `mov w8, #0x101; strh w8, [x0, #0x48]`, the tracker config's 0.3f and 100 after it; `mov w8, #1`
  leaves `damage_rate_threshold` off. One byte differs from the 8-patch binary. VP9 4K60 as a file
  in `full`, the page playing at once: 58.7 and 59.0 shown, the video on Cluster0 through both
  plays.
- `browser.py` on the M2 Plus with patch 9, `TVB_VA_AFBC=1`, every clip and layout: 88 pass. Every
  4K60 file play passes, `full` 59.0 to 60.0 shown; three 4K60 MSE plays at 56.8 in `overlay`,
  `fullscreen` and `page` fail by the bar, 3.2 dropped a second; `call` at 23.6 sent, the software
  encoder, as before.
- The 2 to 4 drops a second in `overlay`, `fullscreen` and `page` follow the player bar's redraws:
  H.264 4K60 in `overlay`, the bar's clock at 4 a second, 2.7 to 2.9 dropped a second; at 1 a
  second, 0.8 to 1.0; twice each, file and MSE alike. About 0.7 of a frame lost to each repaint of
  the window. Chromium's video subsurface is synchronised (`set_sync`): the video's frame waits for
  its window's commit, which waits for Lima's job.
- Lima's jobs over the two `overlay` plays (`gpu_scheduler` run and done, by fence): the long ones,
  16 to 40 ms from labwc and 10 to 35 ms from Chromium, come only as a page loads and ends. Through
  the steady play each bar repaint costs labwc and Chromium about 0.1 ms of pixel work each: the GPU
  is not why a frame drops. Chromium's damage is the bar's text alone, `damage(14, 940, 40, 19)` on
  its window. Next suspect: the CPU's work for a repaint, in the page and Viz, past a refresh.
- labwc's own commits block: in 1 s of a steady `overlay` play, `function_graph` on
  `drm_mode_atomic_ioctl` found 26 commits running `commit_tail` and its `wait_for_vblanks` inline,
  3 `drm_atomic_nonblocking_commit`. Its atomic ioctls take 8 to 14 ms each frame. A commit that
  changes only the video's plane carries no new composited buffer, and wlroots 0.18 makes only a
  buffer commit non-blocking: labwc sat in the kernel most of each refresh, and the bar's commit
  missed the next vblank. Each atomic check also spends 2 ms in
  `dw_hdmi_bridge_atomic_get_output_bus_fmts`'s `drm_match_cea_mode`.
- wlroots `0009`, a layers-only commit non-blocking: H.264 4K60 in `overlay` with the bar at 4
  repaints a second, 60.0 on screen and 0.0 dropped a second, file and MSE, against 57.1 and 2.8.
- The suite with wlroots `0009`: 91 pass, every 4K60 layout 59.9 to 60.0 on screen, 0.0 to 0.1
  dropped a second; the MSE 4K60 three, 56.8 before, pass. The call fails as before, 23.1 frames a
  second sent. Big Buck Bunny's VP9 4K60: `full` 59.9, `overlay` 59.8, `fullscreen` 59.7, `page`
  60.0, 0.0 to 0.3 dropped a second, against 2 to 4; one earlier `full` run 58.9 with 1.1 dropped.
- The full-screen bubble half hidden: `WAYLAND_DEBUG` in `fullscreen` shows the bubble a desync
  subsurface of the window (503×52 at 500, 45, made at 05.77 s) and the video a sync one made after
  it (1504×846 at 0, 78, at 06.70 s), with no `place_above` or `place_below` from Chromium. Each new
  subsurface goes on top, so the video covers the bubble's lower third. The planes agree: the video
  on Cluster0 at `zpos` 1 over the output's Esmart0 through the play. Chromium 156's
  `wayland_bubble.cc` and `wayland_subsurface.cc` stack the two only within their own kind. No flag
  changes it, and a fix adds code, more than `patch.py`'s in-place patches to the binary do.
- The black screens, unattended: Big Buck Bunny's VP9 4K60 in `full`, `overlay`, `fullscreen` and
  `page`, then `fullscreen` twice more, planes sampled every 0.1 s. The video's plane never leaves
  mid-play, and `dmesg` has nothing from the display. Not reproduced; the VP0 underrun storm the
  owner played through is gone with the prescale. One `fullscreen` play showed 46.7 with 16.0
  dropped a second; the two after it, 59.9 and 59.7.
- YouTube's menu, `youtube.py` windowed in AFBC on the M2 Plus: on next2 7.3.8 and on 6.1.172 alike
  it offers `hd2160` down to `tiny`, so the 720p cap seen once on 6.1 is gone. Both plays fail:
  next2 shows 13.1 a second, 0.2 s buffered ahead, the clock 0.52x, the network dry; 6.1 shows 39.3
  with 26.5 decoded a second, 20.5 s buffered, the clock 0.83x.
- 6.1.172 on the M2 Plus, local files: VP9 4K60 in every layout 57.8 to 60.0 on screen, 0.0 to 2.3
  dropped a second, file and MSE; a 640x360 60 fps VP9 clip 57.0 (file) and 59.9 (MSE). YouTube on
  6.1, twice: the player at `hd1080` (format 303) still decodes 640x360, 24.3 and 26.5 a second, the
  engine 27 interrupts a second, the CPU 78%, 12 to 20 s buffered, the clock 0.80x. A small VP9
  decodes at its rate on 6.1, so YouTube's slideshow is what the local page does not do: YouTube's
  switch of VP9 size mid-stream is the suspect, next reproduced in `browser.py`'s MSE page.
- A YouTube-like size switch on 6.1: the MSE page given 640x360 VP9 then 1920x1080 VP9 in one
  `SourceBuffer`, the second's init segment after the first, moved by `timestampOffset`. Twice: 52.9
  on screen with 7.1 dropped a second, then 59.6 with 0.4; without the switch 59.4 with 0.6. The
  play's log has no decoder error. The switch costs frames at times, but YouTube's steady 24 a
  second at 640x360 is not it. There the engine's 27 interrupts a second match the frames: the
  engine is fed slowly. The CPU is not held back (`ondemand`, 2016 MHz the limit, 56.6 °C). Next:
  Chromium's media log on YouTube, its decoder and its stream, through DevTools' `Media` domain.
- `youtube.py` names the video decoder, from DevTools' `Media` domain (`kVideoDecoderName`). YouTube
  on 6.1 a third time reached 4K60 VP9 (315): `VaapiVideoDecoder`, 53.4 decoded and 20.2 dropped a
  second, 37.8 on screen, the clock 0.90x, the CPU 88%, 5.6 s buffered. The engine decodes in
  hardware, and the same kernel plays a local 4K60 VP9 at 59 and more: the YouTube page's own load
  is what remains. YouTube's first quality varies run to run, 640x360 twice and 2160p once.
- YouTube on 6.1, threads sampled 75 s in: the page's renderer main thread 70.8% of a core, its
  `ThreadPoolServiceThread` (the renderer's IPC and I/O) 47.7 to 61.2%, Viz's compositor 22%, the
  `Media` thread 17%, labwc 12%. The page's service worker bypassed
  (`Network.setBypassServiceWorker`) changes nothing: the busy thread is not it. Two of these runs
  ran dry (0.0 s buffered, 21.7 and 24.0 on screen); YouTube's network side varies run to run, so
  one run is no measure of a change.
- The same threads through a local VP9 4K60 run on 6.1 (MSE 60.0 and 59.9 on screen): the renderer's
  `ThreadPoolServiceThread` never among the busy ones, Viz 21.9%, `Media` 18.8%. Its 48 to 61% on
  YouTube is YouTube's: its media arrives as a fetch stream in small pieces, where the local page
  fetches each part whole.
- The video plane left behind on 6.1, unattended: YouTube played, then left by `Page.navigate` to
  `about:blank`, then (another run) by a click on YouTube's logo; 3 to 4 s on, `summary` shows only
  Esmart0, the desktop, both times, and after the logo no `video` element is left in the page. Not
  reproduced; the item asks the owner's own steps.
- The desktop freezing during YouTube on next2, measured: a uinput mouse moved at 60 Hz, labwc's
  atomic ioctls traced. Idle, 3788 in 30 s, the longest gap 19 ms. Through a YouTube play whose
  clock ran at 0.10x, 82 gaps over 50 ms, the longest 203 ms; inside each, labwc silent 115 to 184
  ms, then a burst of ioctls before its next commit: it waits, it does not work. Another play at
  0.94x had no gap over 100 ms. Suspect: the flip waits on a late fence of the video's buffer, the
  cursor's flip with it; next, the flip events timed inside a stalled play's gaps.
- The cursor's stalls during YouTube, traced with the flip events and Lima's jobs: in a play at
  0.79x, 22 commit gaps over 100 ms in 20 s, each gap's flip event delivered only just before
  labwc's next commit (149 ms gap, flip at 142): the kernel held the flip. In one at 0.66x, three
  102 ms gaps, the flip at 94 to 98 ms; through each, Chromium's pixel jobs ran back to back, 11 to
  20 ms each, and labwc's own composition job ran only at 75 ms, 11 to 14 ms long. The flip waits
  for that job. Next: whether labwc's job queues behind Chromium's or depends on its page buffer.
- What labwc's late job waits on, with the scheduler's queue and dependency events: queued at the
  gap's start, it ran 144 to 184 ms later, depending on a fence of Chromium's pixel job (its page
  buffer, sampled by labwc's composition); Chromium's page jobs ran 50 to 70 ms each, back to back.
  The commit applied a buffer the GPU had not finished, and the whole output waited on it. Neither
  wlroots 0.19.2 nor its master waits for a client's buffer; wlroots `0010` does: a commit whose
  dmabuf has an unsignalled write fence is locked until it signals, the surface showing its last
  buffer meanwhile.
- With `0010`, four YouTube plays traced with the mouse moving: 2, 0, 4 and 78 gaps over 50 ms, at
  clocks 0.87, 0.80, 0.73 and 0.18x; before it, 82 at 0.10x. The 78 are another wait: labwc's job,
  free of Chromium's fence, queues behind Chromium's pixel jobs, 40 to 85 ms each, one of labwc's
  own 72 ms. The Mali-450 runs one job at a time, in submission order.
- The local suite with `0010`, H.264 and VP9 4K60 in every layout: 20 pass, 58.0 to 60.0 on screen,
  one VP9 MSE play 2.0 dropped a second, the rest 0.0 to 0.1.
- wlroots `0010` taken out: it does not do what it was for. Under it labwc exports the page's sync
  file on each commit (395 `EXPORT_SYNC_FILE` in 20 s), yet its composition jobs still list
  Chromium's pixel jobs among their dependencies (`90/pp`), queued at a gap's start and run 40 to
  110 ms later. What labwc's job waits on through Chromium's fence is not the commit's buffer, and
  is not known yet. glmark2's `refract` full screen, 168 to 204 ms a frame, stalls the cursor alike
  on `0009` and `0010` (106 and 132 gaps over 50 ms in 20 s, up to 216 and 181 ms): a client whose
  every GPU job is long holds labwc's on the Mali-450 whatever the commit timing.
- The call on the M2 Plus on next2 sends 23.2 of 30 fps because rkvenc never runs: 0 interrupts on
  `ff780000.video-codec` across it, 38 ms a frame encoded, the CPU's. rkvenc's H.264 profile menu
  lists Baseline, Main and High, not Constrained Baseline, so `tvb-va-driver` offers no
  `VAProfileH264ConstrainedBaseline` encoder, the profile WebRTC asks for. rkvenc's Baseline already
  writes `constraint_set0` and `constraint_set1`, a Constrained Baseline stream. A scratch driver
  mapping Constrained Baseline onto the Baseline item, not kept: 427 encoder interrupts, 30.1 fps
  sent, 12 ms a frame, at 640x360 while WebRTC's bandwidth estimate ramps up; 24.1 fps received. The
  menu item asked of the kernel's rkvenc patches.
- `tools/validate/browser.py`: Chromium's canvas call now holds a fake camera
  (`--use-fake-device-for-media-stream`), as Chromium names its encoder only to a page capturing
  one; its camera call keeps the real camera. On the M2 Plus on next2, with the scratch driver:
  pass, 30.1 fps sent, 28.6 received, encoder `VaapiVideoEncodeAccelerator`; the receiver's stats
  name `VaapiVideoDecoder`, 4.6 ms a frame.
- rkvenc's Constrained Baseline in the kernel's menu
  (`media-rkvenc-h264-constrained-baseline.patch`), checked by the same call with the shipped
  `tvb-va-driver`. Without it, on next2 7.3.8: failed, encoder `OpenH264`, 0 encoder interrupts.
  With it: pass, 29.9 fps sent, 28.7 received, encoder `VaapiVideoEncodeAccelerator`, 408 encoder
  interrupts.
- Chromium's suite on next2 7.3.8 with the day's kernel build (rkvenc Constrained Baseline, the
  IOMMU tree, Lima's shutdown reset): 92 pass, no failure, the call among them; the camera call
  untested, the M2 Plus having no camera.
- `tools/validate/browser.py` names Chromium's decoder: Chromium logs the making of its
  `VaapiVideoDecoder` or `V4L2VideoDecoder` at `--vmodule` 2, which the play line reads as it reads
  WebKit's GStreamer decoders. VP9 4K60 on the M2 Plus, every layout, file and MSE: 10 pass, each
  naming `VaapiVideoDecoder`.
- Chromium's switches all packaged: `chromium-gles2` installs `/etc/chromium.d/chromium-gles2`,
  turning on `WaylandOverlayDelegation`, which had come only from a test file on the box. Chromium
  keeps the last `--enable-features` alone, so it and `tvb-va-driver`'s file each add their features
  to one already given, in either order. On the M2 Plus with the test file gone: every Chromium
  process carries one `--enable-features` with all six; H.264 4K60, file and MSE, every layout, 10
  pass at 60.0 on screen but one at 59.9, `VaapiVideoDecoder`.
- YouTube on the M2 Plus on next2, with only the packaged switches. 4K60 windowed: 18.6 to 30.5 on
  screen, 26.5 to 46.3 decoded, clock 0.25 to 0.82×, 10.7 s buffered ahead; four cores 95% busy, the
  renderer's main thread 81% of a core and YouTube's `ServiceWorker` thread 77%. With service
  workers bypassed (DevTools `Network.setBypassServiceWorker`): 38.2 and 14.8 on screen, the main
  thread still 72 to 82%. `perf` over 10 s: no hotspot, the kernel's share spread over context
  switches. 1440p60 and 1080p60, window and full screen: 53 to 60 decoded, clock 0.75 to 1.00×, 12.7
  to 21.1 on screen, CPU 69 to 85%. Full screen at 1080p the video leaves Cluster0 and is composited
  at about 21 a second; hiding YouTube's controls and gradients by a style sheet keeps it off.
- YouTube 1080p60 windowed on the M2 Plus: the video on Cluster0 for the first samples, then off;
  Lima's `gp` interrupt at 103 to 273 a second throughout, against 0 to 2 for `browser.py`'s page
  playing VP9 1080p60. `document.getAnimations()` lists no running animation. A local MSE play
  switching 360p to 1080p mid-stream: pass, 60.0 on screen. `Browser.getHistograms` finds no overlay
  histogram. YouTube's embed page never started its player. In the same pass the local VP9 1080p60
  file play gave 40.0 on screen once, a failure; it passed in the suite before.
- YouTube 1080p60 off its plane, the causes ruled out on the M2 Plus. Chromium's trace over 4 s:
  `DirectRenderer::DrawFrame ProcessForOverlays` with 1 candidate in each of 85 frames, the root's
  damage the video's rectangle (1614x887), 85 `DRAW_AND_SWAP`, 21 a second as on screen. Ambient
  mode hidden by a style sheet, or off under an emulated light scheme: 25.8 and 27.8 on screen, GPU
  as busy. `--disable-gpu-rasterization`: 22.0 and 23.0. The player's box clips the video by half a
  CSS pixel (1047x589 in 1046.5x588.7, `overflow: hidden`, 12 px rounded corners on `ytd-player`);
  patch 3 with 1.0 px of slack in place of 0.01: 22.6 and 14.1, still off the plane. Lima's `gp`
  interrupt: 0 a second with the video on Cluster0, 100 to 300 off it.
- YouTube's video is an underlay: with `WAYLAND_DEBUG=1`, each video subsurface Chromium makes
  (`wl_surface#61`) is placed below the page's surface (`wl_surface#41`); on `browser.py`'s page the
  video's subsurface is left on top, in every layout but the in-page one, which places one below
  once and still passes at 60. Chromium's `IsOccluded` counts a quad whose `visible_rect` is not its
  `rect` as covered, which drives a video to the underlay strategy; YouTube's video overhangs its
  clipping box by half a CSS pixel. But removing the box's clip (`overflow: visible`), its rounded
  corners, and every other child of `#movie_player` still leaves the video below: 24.7 to 29.5 on
  screen.
- Why YouTube's video is an underlay, continued. Chromium's ranking keeps the on-top proposal first
  at equal power gain, so the on-top strategy proposes none: something counts as over the video.
  DevTools `LayerTree` during a play: two `VIDEO` layers, then `ytp-overlays-container`, the
  masthead, and a view transition's `::view-transition-old` snapshots over the page and the player.
  With `startViewTransition` removed before YouTube's scripts run, no view-transition layer is left
  and the video is still composited: 22.0 on screen. The page keeps tens of small layers
  (thumbnails, touch-feedback shapes); which of them overlaps the video, not known yet.
- The layers over YouTube's video, placed by their transforms: of 210, the one that draws over it is
  `.ytp-overlays-container`. Hidden by a style sheet: 26.3 on screen windowed, 22.0 full screen, the
  video still off its plane. The search for the page's occluder ends there; the way taken instead is
  labwc showing an underlay on a plane below the desktop's, which serves any page.
- Correction: labwc does show YouTube's underlaid video on a plane: VOP2's summary mid-play,
  Cluster0 at zpos 0 with the AFBC picture at 1197x673, Esmart0's ARGB desktop over it at zpos 1;
  the earlier "plane 0" samples counted only at moments it was not. The cost is the damage:
  `OverlayProcessorUsingStrategy::ComputeDamageExcludingOverlays`, for a single overlay without a
  surface damage index, subtracts the overlay's rectangle only when it is opaque and on top. An
  underlay's every new picture damages the page over it, so Chromium redraws its hole on the GPU and
  labwc recomposites the 2256x1504 desktop plane, each of 60 a second, and 19 to 26 reach the
  screen. Next: why YouTube's video quad has no `overlay_damage_index`.
- A video quad gets its surface's damage index only on whole device pixels
  (`SurfaceAggregator::FindQuadWithOverlayDamage`, within 0.01 px), and YouTube's video sits at
  27.5, 102, 1267.5x712.5 device pixels. Not the difference, though: `browser.py`'s overlay layout
  with the player at YouTube's 845x475 CSS px, 18.34 px from the left, VP9 1080p60 file and MSE:
  60.0 on screen. A first run of this never moved the player: the scratch harness read the shift
  from the host's environment, which its box side does not get. The same flaw voids the earlier
  local MSE play switching from 360p to 1080p: the switch never ran.
- Chromium's trace, the local overlay layout shifted, over 11.4 s: 534 frames drawn, the root's
  damage empty in 482, 2 overlay candidates a frame. YouTube's, from the earlier run: 85 frames in
  4.0 s, 1 candidate, the root's damage never empty: 1614x887 at 24,146 in 60, wider than the video,
  and the video's own 1267x713 in 22. Something beside YouTube's video repaints each frame; the
  local page's damage is taken out.
- What YouTube's page holds while its 1080p60 plays windowed (25.6 on screen): one `VIDEO`, at 24,80
  798x449 CSS px, no `canvas` anywhere, no running animation (`document.getAnimations()` empty). The
  repaint beside the video is no ambient canvas and no CSS animation. DevTools'
  `LayerTree.layerPainted` sends nothing on this Chromium, so the painting layer cannot be named
  that way.
- The earlier YouTube trace no longer stands: traced again from the browser target during a windowed
  1080p60 play, 122 frames in 3.1 s, 2 overlay candidates in each, the root's damage empty in 115.
  Chromium's damage is taken out as on the local page, and its display swaps 39 times a second,
  throttled 63 times a second waiting on labwc.
- Who queues Lima's jobs, from `gpu_scheduler:drm_sched_job_queue` over 5 s: during YouTube's
  windowed 1080p60 (26.0 on screen), Chromium's GPU process a gp and pp pair 59.8 times a second,
  labwc 20.0; during the local overlay layout's VP9 1080p60 (60.0 on screen), 3.2 to 8.0 and 2.0 to
  4.0. YouTube's GPU process draws on every new picture, the local page's does not.
- Not that draw's cause, each tried on the local page or YouTube:
  - a copy by the page: `drawImage`, WebGL texture uploads, `createImageBitmap`, `VideoFrame`,
    `requestVideoFrameCallback` wrapped for 3 s, none called; one `VIDEO` on the page;
  - the stream's BT.709 tag: the local clip retagged BT.709, 3.2 pairs a second, 60.0 on screen;
  - the resolution switch: a local MSE play from 360p to 1080p after 3 s, 60.0 on screen, at most 8
    pairs a second;
  - AFBC: YouTube in the linear layout, 20.2 on screen, 72 to 113 gp jobs a second.
- A `viz,gpu,gpu.service,media` trace during YouTube's play shows Skia finishing a paint pass about
  20 times a second, a third of the jobs: the rest are GPU work those categories do not record.
- Whose drawing the GPU process's jobs are, from Chromium's traces during YouTube's windowed
  1080p60: Skia ops replayed on `CrGpuMain` (`TextureOp`, `Clear`, `FillRectOp`), recorded on the
  `VizCompositorThread`: the display compositor's own frames, not the page's raster (14 raster tasks
  in 2.4 s, from 2.5 commits a second). viz's quad snapshots over 1 s: 79 tile quads and 37 coloured
  quads drawn, in frames whose root damage the overlay pass reports empty. The local page's
  empty-damage frames cost Lima 3 to 8 job pairs a second; the difference left standing is YouTube's
  video as an underlay, the local one on top.
- Not the GPU process's drawing either, Lima job pairs a second over 5 s: the player's 12 px rounded
  clip removed by a style sheet, 103.0 (25.8 on screen); the video muted, 107.2 (20.5).
- Underlay alone is cheap: the local overlay layout with a 2% black cover over the whole video, so
  Chromium places it below (`place_below` once a play under `WAYLAND_DEBUG`), 60.0 on screen, at
  most 8 job pairs a second.
- The GPU process's drawing on YouTube is its `.player-container-background-image`, a
  `YTD-THUMBNAIL` the size of the player under `blur(15px)`, beneath the video. Hidden by a style
  sheet: Chromium's GPU process 10.2 job pairs a second, labwc 1.0, against about 105 and 11 to 20.
  The frame rate stays: 24.4 on screen windowed, 13.6 full screen. The GPU load is not what holds
  YouTube's 1080p60 below 60; what paces Chromium's frames there is still open.
- What paces YouTube's frames, the blurred thumbnail hidden, windowed 1080p60: labwc's page flips
  (`drm_vblank_event_delivered`, 4 s) 81, gaps of 1 vblank 8 times, 2 vblanks 22, 3 vblanks 37, 4 or
  more 13. The box is CPU-bound by YouTube's script: `top -H`, the renderer's main thread 82 to 87%
  of a core, its `ServiceWorker` thread 78 to 88% even with `Network.setBypassServiceWorker`, the
  GPU process's main thread 26 to 42%, viz 14 to 19%, labwc 4 to 7%, load average 6.4 to 7.4 on 4
  cores. Not the CPU load alone: the local overlay layout under `stress-ng --cpu 3`, 58.3 on screen
  from the file, 59.3 from MSE.
- Where YouTube's frames wait, Chromium's `WAYLAND_DEBUG` and labwc's atomic ioctls and flips
  (ftrace on the TAI clock) lined up over 4 s, windowed 1080p60: Chromium commits its page and video
  surfaces together 21 times a second, a new buffer on each; labwc's frame callbacks come back a
  median 46 ms after the request. labwc's test and real atomic commits follow Chromium's commit and
  all succeed, 0.3 ms each; the flip lands a median 46 ms after labwc's commit. The local overlay
  layout attaches a new page buffer each frame too (890 against the video's 881), at 60.
- labwc's debug log (`labwc -d`, the session started from a copy through `sh`: `/run` is `noexec`)
  during the same play: the 7.3.8 kernel offers 13 planes, the Esmart regions among them, and
  libliftoff's search hits its 16 ms deadline 27 times in about 40 s. The video's layer (1197 px
  wide) goes to Cluster0 in 17 allocations with the composition on Esmart0 (score 2), and labwc
  turns it off again every few seconds ("layer enabled or disabled"), its priority falling from 60
  to 0 between. wlroots logs "Direct scan-out disabled by software cursor" 2791 times: a software
  cursor, though plane 143 (Esmart1-win0) is a cursor plane. VOP2's summary sampled 20 times in 6 s
  of the real check's play showed Esmart0 alone each time. 100 ms of search instead of 16 changed
  nothing (26.5 on screen windowed, 20.0 full screen).
- The test login after a reboot: greetd runs `initial_session` once per boot unless
  `/run/greetd.run` goes first.
- The software cursor is the user's own `~/.config/labwc/environment` on the M2 Plus, not the
  repo's: `WLR_NO_HARDWARE_CURSORS=1`, its comment keeping Cluster0 free of the cursor. wlroots then
  refuses direct scan-out on every frame ("Direct scan-out disabled by software cursor"), so labwc
  composites the page each frame and its flip waits for Lima. labwc run with `-C` on a copy of that
  folder without the line, plane 143 (Esmart1-win0) carrying the cursor: YouTube's windowed 1080p60
  38.2 on screen, 20.9 dropped (20 to 26 before); full screen 22.5. libliftoff now misses its 16 ms
  deadline 365 times in the play, and places composition, cursor and video together (score 3) in 11
  allocations; VOP2's summary sampled 20 times showed Esmart0 and Esmart1, not Cluster0.
- The 100 ms search with the hardware cursor: no deadline missed, three layers placed in 13 of 21
  allocations, 37.4 on screen windowed, 20.9 full screen: the search budget is not the limit. VOP2
  sampled every 2 s over a whole windowed run: Cluster0 carries the video in 13 of 75 samples, all
  early, and in none of the last 49.
- labwc built with a temporary log of its plane choice (`patches/labwc` left as it was; the binary
  run from `/var/tmp/tvb-dbg/labwc` by the test login), once a second over a windowed play: for 18
  of 26 s its only candidate is Chromium's whole 1280x720 window, translucent, no video beneath; for
  8 s the video (1920x1080, 798x449 on the output, covered) goes under. Chromium itself stops
  handing the video over as a subsurface most of the time. With the player's rounded clip removed by
  a style sheet: 42.5 on screen, 16.8 dropped, the video no candidate in the last 20 s logged.
- Chromium's buffers a second, from its `WAYLAND_DEBUG`, over a windowed 1080p60 play with the
  hardware cursor and no rounded clip: for its first 20 s no video surface, the page alone (a
  1280x720 ARGB subsurface) 33 to 41 times a second; then a subsurface of AFBC NV12 1920x1080
  pictures, labwc's log putting it under the page each second; at the end 46 to 49 pictures a
  second, the page 15. The video's absence from the planes earlier was this opening stretch, not
  labwc's choice. The shipped `/etc/xdg/labwc/environment` sets neither libliftoff nor the software
  cursor; `patches/labwc/README.md` now says what a software cursor costs.
- Page and video both on planes over the composite, instead of the video under it, tried with a
  temporary switch in labwc's patch: 37.6 on screen windowed, 18.6 full screen, unchanged. labwc's
  log: Chromium's 1280x720 page never qualifies for a plane: a translucent buffer qualifies only
  where the video beneath fills its translucent region, and the page's is all of it. Full screen,
  the video (1806x1016 on the output) is covered by more than one node in 16 of 30 seconds.

- Full-screen YouTube, by Chromium's `WAYLAND_DEBUG`: the video has its own subsurface for the first
  seconds, then gets `attach(nil)` and Chromium draws it into its 2256x1504 page, 13 to 25 times a
  second, with no protocol event at the switch. Ruled out there: the controls and gradients, the
  rounded clip, every `filter` and `backdrop-filter` (all hidden by a style sheet, 13.2 to 13.6),
  Chromium's power heuristic (patch 9 is in the installed binary: the patcher's output from Debian's
  binary compares equal), downscale learning (protected video only), copy requests (the checks take
  no screenshot). Our own 1080p60 clip plays 59.9 to 60.0 full screen in all three layouts, so the
  fault is the page's.
- The page's state at the switch: `document.fullscreenElement` is `<html>`, `ytd-app` and the player
  have dropped their full-screen markers, `ytd-watch-flexy` never took one; the window shows
  YouTube's ordinary watch page at 2256x1504, the video 1806x1016 at (275, 80), the sidebar beside
  it (Chromium's own screenshot). The same after a trusted click on the button
  (`Input.dispatchMouseEvent`, 28.6) and a trusted `f` key (25.2).
- YouTube's ambient mode (`#cinematics`, two canvases it redraws from the video) hidden by a style
  sheet: windowed 47.5 on screen, 11.6 dropped (from 38 to 42); full screen 24.9 (from 13). It is a
  setting in the player's menu.
- `tools/validate/youtube.py` starts full mode with `--kiosk`: the window already fills the screen,
  the button brings no `resize`, and `ytd-app` never takes its `fullscreen` attribute. Started at
  the windowed size instead and the button clicked by `Input.dispatchMouseEvent`: `resize` to
  2256x1504 at 2.4 s, `ytd-app` `fullscreen` at 8.5 s, but `ytd-watch-flexy` takes none in the next
  30 s, the video staying 1592x895 at (16, 12) in the watch page: 25.3 on screen, as from the kiosk
  window.

## 2026-12-09: the M2 Plus on 6.1.172

- Entered by `kexec_once.py`; Lima probes, the vendor VOP2 offers libliftoff 4 planes (7.3.8: 13).
  greetd is disabled on this box, so a test login from `/run` started the user's labwc, its
  configuration copied without `WLR_NO_HARDWARE_CURSORS`.
- `browser.py` for Chromium, H.264, HEVC and VP9 1080p60, ten layouts each: 29 of 30 pass, 59.3 to
  60.0 on screen. VP9 through MSE in the page layout fails, then passes: 54.3, 43.5 (19.1 dropped a
  second), 60.0.
- YouTube 1080p60 windowed, five runs: 25.3, 31.6, 26.1, 36.9, 37.2 on screen. A 100 ms plane search
  changes nothing. labwc's plane choice, logged: the video goes under the page whenever Chromium
  hands it over, as on 7.3.8. One run decoded 46.2 a second, the clock at 0.76x; the CPU at 2016 MHz
  most of the time under `ondemand`, the DRAM at 786 MHz, no transparent huge pages in this kernel.
- The same VP9 page case on 7.3.8, three runs: 60.0 on screen each.
- The owner's slideshow on 6.1, with the owner's own labwc configuration, its software cursor
  included: YouTube 360p30 windowed 19.2 on screen and 9.8 dropped a second; 1080p60 15.3 and 34.9
  dropped. The same 360p with the hardware cursor: 2.4 dropped.
- The VP9 page case on 6.1 twice more, the planes sampled each second: 59.3 and 60.0, so two
  failures in five runs.

## 2026-12-09: the M20, the GPU process lost with hardware video

- On the M20 (7.3.7, a forced EDID) every `browser.py` case ended "Session terminated": Chromium's
  GPU process exits (code 34, context lost) as a hardware-decoded H.264 1080p60 starts, restarts,
  and loses it again. No Lima or decoder fault in `dmesg`; no failing ioctl in its `strace`.
- `--disable-accelerated-video-decode`: no loss. `--disable-features=WaylandOverlayDelegation` with
  hardware decode: no loss. mpv's VA-API import into Lima of the same clip plays.
- The loss comes right after `video_decoder_pipeline` sets up its pool of 30 frames, before any
  frame; the `ProduceOverlay ... non-existent mailbox` and "Invalid mailbox" lines follow it, the
  restarted process meeting the old frames. libva's trace: Chromium creates a surface, exports it
  (read-only, separate layers, NV12 1920x1088 in one object), then creates the rest from buffers of
  its own.
- libva's trace: every call succeeds; 8 pictures decoded, then the process is gone.
  `WAYLAND_DEBUG=1`: up to the loss Chromium creates only its window's `AB24` buffers, no NV12: the
  context is lost inside the GPU process, before the video reaches labwc, whose renderer lists NV12
  `LINEAR` as texturable. Debian's build logs nothing more with `--vmodule`; the next step needs its
  symbols, which the M20's free space does not hold.
- The M20's labwc also failed every commit with libliftoff (as on the H313): the display interrupt
  still. Restarted without it, the screen flips (4788 to 5541 over 20 s); the loss remains.
- The loss, by gdb on the GPU process with Debian's `chromium-dbgsym` symbolized on the host: viz's
  `SkiaOutputSurfaceImplOnGpu::DidSwapBuffersCompleteInternal` marks it on a failed swap; every swap
  result from the browser succeeds. `GbmSurfacelessWayland::ScheduleOverlayPlane` gets the video's
  pixmap, a `NativePixmapDmaBuf` that cannot be scheduled: `WaylandSurfaceFactory` makes a
  `GbmPixmapWayland` only where GBM answers `gbm_device_is_format_supported(NV12, SCANOUT)`, and the
  released Mesa (`+tvb3`) does not. Our Mesa `0003` does: on the M2 Plus, with the local Mesa, 20
  frames become `GbmPixmapWayland`.
- The M20 with the local Mesa (`0003` to `0005`): 10 frames become `GbmPixmapWayland`, a 20 s play
  loses no context, the display interrupt moves. The released Mesa, the same play: lost every time.

## 2026-12-09: the M2 Plus's 6.1 numbers were taken after a kexec

- The 6.1.172 runs above were entered by `kexec_once` from 7.3.8. 7.3.8's VOP IOMMU kept paging
  across the kexec, so 6.1 logged `vp0 failed to attach dma mapping` and IOMMU stalls 60 a second
  through every play. Cold-booted 6.1 has no such error: its numbers are to be taken again.

## 2026-12-09: the M20 under `browser.py`, after the context loss

- Every case timed out unreported: a "Choose password for new keyring" dialog over the desktop,
  Chromium's new profile asking the test login's keyring, which a passwordless login never unlocks.
  `browser.py` now starts Chromium with `--password-store=basic`. A password login through greetd
  unlocks the keyring (`pam_gnome_keyring`).
- On 7.3.7 labwc also drives U-Boot's framebuffer, `simple-framebuffer` as card1, as a second
  output, 720x576 left of HDMI; turned off with `wlr-randr` for the run.
- `--only h264-1080p`, local Mesa: every case reports, every case fails. Decoded 33.9 to 38.2 a
  second, 19.9 to 29.8 of them dropped; on screen 9.6 to 14.6; the clock at 0.35x to 0.65x.

## 2026-12-09 — the M2 Plus on 6.1, cold-booted

- 6.1.172, rebooted (no kexec), `browser.py` with Chromium: 89 pass, 3 fail, 1 untested (no camera).
  H.264, HEVC and VP9 at 1080p60 and 4K60, every layout, 57.0 to 60.0 on screen; 4K30 at 29.6 to
  30.0.
- Two fail on the display, not the rate: H.264 through MSE and VP9 from a file at 160 px, each 60.0
  on screen with `POST_BUF_EMPTY` at VP0, 10 kernel messages.
- The call: hardware in 2 runs of 5 (`VaapiVideoEncodeAccelerator`, 30.0 sent; one of the two
  received 27.0), OpenH264 in the other 3 (19.2 to 30.1 sent), though `tvb-va-driver` offers
  Constrained Baseline encode over MPP. rkvenc took 107 interrupts in a run reported as OpenH264.
- Why the call leaves the hardware encoder, from Chromium's log with a scratch `tvb-va-driver`
  logging each encode's input (not kept). Below 360p WebRTC falls back by Chromium's rule: "Fallback
  to SW due to low resolution being less than 360p". At each resolution change, 640x360, 960x540 and
  1280x720 alike, Chromium hands the encoder a buffer of its own, imported as
  `VASurfaceAttribExternalBuffers`: NV12, one buffer, pitches 1.5 times the width for both planes,
  both planes at offset 0. The driver takes it; MPP refuses the strides
  (`invalid set w:h [960:540] stride [1440:0]`), the frame fails
  (`hal_h264e_vepu540c_status_check enc not done`), Chromium reports "Failed getting encode result"
  and WebRTC stays on OpenH264.
- GBM on the box (Mesa 25.0.7 with our patches, `lima` and `rockchip-drm`) refuses an NV12 buffer on
  every node, with no usage, scanout or linear: the layout is Chromium's own.
- Corrected: the buffer was the VA driver's own, in its AFBC layout (`exp_name` system heap, the
  driver's allocator), not a Chromium fallback; the driver's fix is in its worklog. The call then
  keeps `VaapiVideoEncodeAccelerator` in 5 runs of 5, 29.7 to 30.0 sent, and fails 4 of them on 24.6
  to 25.7 received.
- `browser.py`'s call now reports the receiver's `inbound-rtp`: frames decoded and dropped a second,
  and the decoder. Three calls on the M2 Plus (6.1): 29.5 to 29.9 decoded by `ExternalDecoder`, 0.0
  dropped, 24.7 to 26.1 presented by the `<video>` (`requestVideoFrameCallback`): the frames are
  lost between decode and the screen, while the page redraws its 1280x720 canvas each frame.
- Not the canvas: the call's source canvas is a CPU canvas outside the page. During a call the box
  is 79% busy, two Chromium processes at 123% and 90% of a core. A scratch `browser.py` painting the
  canvas at 30 a second instead of each display frame: 23.7 to 27.0 presented, 27.3 to 29.9 decoded,
  as before. Next suspect: decoded pictures arriving in bursts, two in one display frame, one never
  shown.
- The `<video>`'s callbacks undercount it: a scratch page logging `requestVideoFrameCallback`'s
  metadata over a call, 199 intervals: `presentedFrames` advanced by 2 in 28, the page rendering 2
  to 10 display frames apart; `mediaTime` advanced by 2 or 3 frames in 46. `browser.py` now counts
  `presentedFrames`. Six calls: received 28.2 to 30.1 in five, 24.8 in one; decoded 29.5 to 30.3.
  One of the six started below 360p and stayed on OpenH264 by Chromium's rule ("Fallback to SW due
  to low resolution being less than 360p").

## 2026-12-10 — the H313 at 4K60

- `browser.py --browsers chromium --only 4k60`, H313 on 7.3.8, Debian's Chromium 156 on Panfrost, a
  2256x1504 screen: all 30 cases fail, every one on `VaapiVideoDecoder`.
- HEVC and VP9 decode at their rate, 54 to 60 a second with the clock at 0.89x to 1.00x, and show 12
  to 28 on screen: 35 to 40 dropped a second after the decode.
- H.264 decodes 25 to 31 a second, the engine's 4K ceiling (31 alone through FFmpeg), the clock at
  0.32x to 0.61x; 6 to 12.5 on screen.

## 2026-12-10 — the H313's video on a plane

- With display planes on (libliftoff `0014`'s zpos fix, `WLR_DRM_FORCE_LIBLIFTOFF=1` for the
  session) and Debian's Chromium, `browser.py --only 4k60` as before: no video plane in the DRM
  state during a play. Debian's Chromium does not delegate a video to the compositor.
- `chromium-gles2` installed: its patch refused Chromium `.114` (a pattern found 0 times); on `.129`
  the patched binary is the M2 Plus's, byte for byte. With Mesa `+tvb3`, then our build of
  `0001`–`0005`, every HEVC and VP9 4K60 case failed: `gbm_bo_import` returned null for the decoded
  picture (`Cannot create bo with format=(Y_UV, 420, 8unorm, ExtSamplerOn)`), the GPU context lost.
- AFBC is why: Chromium gets Cedrus's AFBC pictures (`TVB_VA_AFBC=1`). Without it VP9 4K60 decodes
  32 to 47 a second, Cedrus's linear ceiling, and shows 4 to 14.
- Two refusals, each reproduced with a small GBM import on the box: Panfrost has no AFBC YUV mode
  (Mesa `0006` now imports one for a plane alone), and the VA driver exported Cedrus's AFBC with
  pitch 0, Cedrus's `bytesperline` for a compressed format
  (`panfrost: rejecting image due to invalid row stride`; any real pitch imports). An `LD_PRELOAD`
  shim on `gbm_bo_import` showed Chromium's call: NV12, two planes at offset 0, stride 0,
  `AFBC(16x16 | SPARSE | SPLIT)`.
- With both, the video is on the DE3's plane 0 as `YU08` with that modifier, under the desktop.
  `browser.py --only 4k60`: VP9 22 to 46 on screen (15 to 30 composited), HEVC 20 to 41 (12 to 21),
  each decoding 50 to 60 a second; H.264 unchanged at 6 to 15, its decoder's 4K ceiling.
- The H313 had an older wlroots build than the M2 Plus's, and a labwc neither box's newest; both
  updated to the newest builds: VP9 4K60 23 to 48 on screen, decoding 57 to 60; HEVC 4K60 worse and
  uneven, 28 to 59 decoded, 0 to 36 on screen, two cases showing none. Neither the CPU (12 to 60%
  idle) nor the GPU (held at its lowest clock, 504 MHz, by `simple_ondemand`) is busy during a play:
  the frames are lost in presenting them.

## 2026-12-10 — the address bar's WebUI popup costs the H313 a core

- During the H313's 4K60 plays, labwc's commits each flip at the next vblank, but come only when
  Chromium sends a frame, unevenly: 1 to 50 ms after the last flip. The box is near full: a renderer
  beside the page's used 0.8 to 1.2 cores the whole play.
- Its profile, with Debian's debug symbols for the build ID: V8 building objects and Blink resolving
  CSS variables. The remote-debugging target list names it: `chrome://omnibox-popup.top-chrome/`,
  with `omnibox_popup_aim.html`, loaded in kiosk mode too.
- `--disable-features=AimPopup` keeps it; `WebUIOmniboxPopup`, `WebUIOmniboxFullPopup` and
  `WebUIOmniboxAimPopup`, the names in the binary, remove it. `chromium-flags` now turns them off.
- H313, 4K60 shown: VP9 23 to 48 before, 28 to 52 after; HEVC 0 to 36 before, 23 to 48 after,
  decoding 52 to 60. M2 Plus: all 20 HEVC and VP9 4K60 cases pass at 59 to 60.
- What is left on the H313 is spread over eight of Chromium's threads, allocation, task scheduling
  and messaging between its processes, with the box 12% idle: no one function stands out.

## 2026-12-11 — the M2 Plus's 4K60 down to 16 on screen, not from the uncommitted work

- 6.1.172, rebooted after a lima fault. `browser.py --only 4k60` with Chromium: all 30 cases fail,
  H.264, HEVC and VP9 alike: 60 decoded a second, clock 1.00x, 12 to 18 on screen. On 12-09 and
  12-10 the same cases showed 57 to 60.
- Each component installed since, swapped for its build from HEAD (a scratch copy), VP9 4K60's ten
  cases: libliftoff 12.9 to 21.5 on screen, wlroots 15.7 to 17.9, Mesa 15.5 to 26.0, the VA driver
  9.1 to 15.9. Not the cause either: Sunshine stopped (12.7 to 18.2), the writeback detached, labwc
  without `-d` in the packaged session (14.1 to 17.9). Chromium's flags carry overlay delegation,
  the VA features and `TVB_VA_AFBC=1`.
- Sampled twice a second during a play: the video on Cluster0 as `YU08` AFBC in 18 of 31 playing
  samples, the GPU taking 11 to 18 `gp` interrupts a half second even then; off the plane, 16 to 66.
  labwc redraws its desktop plane with each picture, and the video leaves the plane for stretches.
- Not the cause either, VP9 4K60's ten cases again: the bar and dock stopped (15.6 to 26.7 on
  screen), the GPU governor at `performance` (16.3 to 25.1; the clock stays at 500 MHz, the CRU's
  cap), the hardware cursor, the owner's `WLR_NO_HARDWARE_CURSORS` left out of a copy of the labwc
  configuration (13.2 to 17.8), the screen at scale 1 instead of 1.5 (14.3 to 25.7). The boot menu,
  the board's trees and the 6.1 modules are unchanged since 12-03 and 12-09.
- On 7.3.8, by kexec, the same packages: VP9 4K60 passes in 8 of 10 cases, the other two 42.8 and
  46.7 on screen. The drop is 6.1's, where the VA driver decodes through MPP; 6.1 cold-booted passed
  on 12-09, so the VA driver's commits since are next, built at `6b156de`.
- Not needed: 6.1 rebooted, the same packages as the failing runs, VP9 4K60 passes 9 of 10, the
  tenth 54.7 on screen. After a 40 s Moonlight stream, the writeback left attached: 10 of 10. The
  drop belonged to that boot, 11 hours of package swaps, session restarts, streams and scheme
  switches; what wore it down is not reproduced.

## 2026-12-11 — the M2 Plus on a fresh 6.1, and the M20's H.264 1080p60

- M2 Plus, 6.1 rebooted: H.264 and HEVC 4K60, 20 cases, all pass at 59.5 to 60.0 on screen.
- M20, 7.3.7, a test login, `--only h264-1080p60`: all 10 fail, decoded 48.7 to 53.5 a second, 14.8
  to 23.0 dropped, 29.5 to 38.5 on screen, the clock at 0.69 to 0.91x; on 12-09, 34 to 38 decoded
  and 10 to 15 shown.

## 2026-12-11 — YouTube 4K60 on the M2 Plus, fresh 6.1

- `youtube.py`, VP9 4K60 (format 315), AFBC: windowed 20.2 on screen, 33.0 decoded and 12.6 dropped
  a second, clock 0.71x, CPU 81%; full screen 10.5, 38.4 decoded, 29.6 dropped, 0.43x.
- The same stream fetched by `yt-dlp`, 30 s, decoded by FFmpeg through the VA driver on the box: 76
  fps linear, 102 in AFBC. The decoder has the headroom; in the page it is starved.
- The embedded player (`/embed/<id>`) opened alone shows "Error 153": a probe of it would need a
  hosting page, and the player in a cross-origin frame; dropped.
- YouTube's TV interface, the same video, a TV's user agent: 1280x720 at 30 fps, none dropped, clock
  1.00x, the CPU 23% busy. No `movie_player` to ask a quality of; the page saw a 1504x1002 screen,
  and `--force-device-scale-factor=0.5` did not change it on Wayland. Not a road to 4K60 as it is.

## 2026-12-11 — the M20's H.264 1080p60: not the GPU's clock

- 7.3.8 with `linux/tvbian/amlogic/0014` by kexec, 2256x1504 EDID forced, test login,
  `--only h264-1080p60`, file and MSE plays:
  - `simple_ondemand`: full 19.2, overlay 19.8, fullscreen 18.7, page 24.2 on screen; 160px 44.4,
    MSE 160px 57.3; 51 to 61 decoded.
  - `performance`, 744 MHz: full 17.6, overlay 16.8, fullscreen 16.0, page 21.5; 160px 45.5, MSE
    160px 56.1.
  - journald off the kernel log: decoded 58.4 to 58.9 (55 to 57 with it), on screen unchanged.
  - libliftoff forced on: the overlay plane stays at `fb=0`; it has zpos 0 under the primary's 1.
- The MSE plays fell to 0 to 13 on screen in two of the runs, decoded 4.8 to 51: not looked into.

## 2026-12-11 — the M2 Plus's 1080p60 rechecked on a fresh 6.1

- `browser.py --browsers chromium --only 1080p60`, 30 plays: 28 pass at 57.6 to 60.0 on screen. VP9
  from a file at 160 px 52.7 on screen, 7.3 dropped; H.264 MSE at 160 px 60 on screen but 10
  `POST_BUF_EMPTY` at VP0. H.264 and HEVC show every picture decoded, where 6.1 lost H.264 to 54.8
  to 55.9 before.
- `--only call`, six runs: sent 29.6 to 30.1, decoded 29.4 to 30.1, none dropped, the page's video
  29.3, 28.6, 28.4, 28.8, 27.3 and 26.5 a second; three fail. The call item stands.
- The owner was testing on the M2 Plus during these runs. A shortfall here (VP9 at 160 px and full
  screen, the underrun, the call's 26.5 to 29.3) may be their load: to rerun on an idle box. A pass,
  and the H.264 4K60 decode rates, stand, since load only lowers a number.

## 2026-12-11 — YouTube signed out still stops before a minute

- M2 Plus, 6.1.172, the patched Chromium on a new profile, Big Buck Bunny at `hd1080`, the clock
  read every 10 s: 20.0, 26.8, 37.0, 47.0, then "Something went wrong. Refresh or try again later."
  and the clock at 0. The todo item stands.

## 2026-12-11 — the M2 Plus's 4K60 two hours up, idle

- 6.1.172, 2 h up, nobody on the box, `--only '4k60|vp9-1080p60'`: H.264, HEVC and VP9 4K60, 30
  plays, all pass at 59.1 to 60.0 on screen, no `POST_BUF_EMPTY`. VP9 1080p60 fails twice, 60
  decoded: 41.9 on screen at 160 px, 46.1 in the MSE overlay; the rest 57.6 to 60. The VP9 1080p
  shortfall seen while the owner tested is the box's own.

## 2026-12-11 — VP9 1080p60 at 160 px: an 8-times downscale on a plane

- M2 Plus, 6.1.172, idle, `--only vp9-1080p60` twice: 160 px fails each time, a file 41.3 on screen
  and MSE 44.3, 60 decoded; every other case 58.6 to 60.0.
- VOP0 sampled every second: at 160 px the video is on `Cluster0-win0`, `YU08` AFBC 1920x1080 to
  240x135, 8 times down each way. VP9 4K60 at 160 px (passing) never reaches a plane: 3840x2160 to
  240x135 is 16 times, so the GPU composites it. No `POST_BUF_EMPTY` in these runs: the screen's
  updates, not the display's fetch, are to measure next, each commit's time with the plane at 8x.
- Three more runs of `vp9-1080p60`, idle, 62 °C, four CPUs, DDR 786 MHz: the short cases move
  between runs (54.4 to 56.8 at full screen, 160 px, MSE overlay and page), and one 160 px play kept
  60 on screen but underran VP0 ten times, at lines 63 to 71: inside the 240x135 video at the
  screen's top left. The vendor driver (`vop2_setup_scale`) sets `ygt4` for a 1080 to 135 shrink, a
  line skip, but an AFBC picture is fetched in 16x16 tiles, so the skip saves no reads: the whole
  compressed picture is read within 135 lines. `SCALE_RATE` lets a Cluster plane take 8 times.
- My mistake to avoid: a `function_graph` tracer left on the global buffer prints events without the
  time `browser.py`'s flip count reads; every case then reads 0.0 on screen. A trace of my own goes
  in an instance, `/sys/kernel/tracing/instances/<name>`.
- The 8 times shrink alone, `display.py`'s `afbc_video` with a 1920x1080 AFBC picture of
  uncompressed superblocks (the most a fetch reads) and sizes added, held 20 s each: at 1920x1080
  and at the panel's 2256x1504, idle and under a looped 4K60 HEVC decode, 240x135, 274x154 and
  480x270, alone and under a transparent primary: no underrun. Past 8 times the plane refuses
  (240x134 from 1080). The ten underruns in Chromium fell within 0.1 ms, one frame's: the burst of a
  plane's set-up, not the plane's fetch. The drops are elsewhere; `afbc_video` lacks a 1080p picture
  and the shrinks below a quarter, a gap in the check.

## 2026-12-12 — the M2 Plus's 12 to 18 on screen, a boot's, not its uptime

- 6.1.172, rebooted by another session's test (the default tree, no package changed since the
  passing runs of 12-11 at 2 h up): `vp9-1080p60` and `h264-4k60` with Chromium, every case 14.7 to
  18.6 on screen, page 48 to 53, 60 decoded. The same with my commit trace on and off.
- Commits are fast: `drm_mode_atomic_ioctl` traced by kprobes in an instance, 18117 commits, median
  332 µs, p99 650 µs. VOP0 sampled twice a second: the video on `Cluster0-win0` in 234 of 446
  samples. The GPU is not slower: glmark2 full screen at 2256x1504 scores 28 (`texture` 46, `phong`
  24), as 43 to 50 at 1080p.
- So the drop belongs to the boot, from its first minute: the earlier "fell after 11 hours" was
  this. What differs between a good and a bad boot is not found: tree, packages, mode, clocks (GPU
  500 MHz, DDR 786 MHz, `aclk_vop` 498 MHz) and the plane masks read the same.
- Diffed against a good boot right after (every `h264-4k60` case 59.7 to 60): the same kernel log
  but for the CPU's PVTM (1359, `pvtm-volt-sel=2`, against 1347 and 1) and the CPU buses' clocks
  that follow it. Not the cause: four more reboots, two on `pvtm-volt-sel=2` and two on 1, all 40
  cases 59.7 to 60. Both bad boots known came from a reboot out of an unusual state, one after a
  lima fault, one after another session's kexec with the encoder's bus-interface resets; five clean
  reboots in a row were good. Next: a reboot after a lima fault, on purpose.
- A kexec into the running 6.1 with the default tree (`kexec_once.py`; 4 lima and IOMMU errors in
  the kexec'd kernel, as kexec there always leaves), then a reboot: all ten `h264-4k60` cases 59.7
  to 60. A kexec alone does not make a bad boot; what preceded tonight's was another session's
  encoder job with its bus-interface resets, then its reboot.
- The other session's steps repeated (a kexec into 6.1.172 with HEAD's tree, one 2-frame 1080p
  `mpi_enc_test` with no timeout or reset, a plain reboot): all ten `h264-4k60` cases 59.9 to 60.
  Eight good boots in a row now, none bad; no trigger found. The bad boot is to be caught when it
  comes: the next one is diffed for its plane search, labwc's damage and the GPU's job times, not
  its kernel log, which matched.

## 2026-12-12 — Chromium's call on an idle M2 Plus

- 6.1.172, nobody on the box, `--only call` four times: shown 28.4, 28.5, 29.9 and 29.7 a second,
  sent 29.9 to 30.1, decoded 29.8 to 30.1, none dropped, by `VaapiVideoEncodeAccelerator` and
  `VaapiVideoDecoder`. One run below the 28.5 pass mark. The shortfall was not the owner's load.

## 2026-12-23: a page frozen by a seek at a change of layout

- The H313 (6.18.71 debug, 6.18.70's packages): a looping 4K video drawn, then back on its plane,
  left the page without an answer in 8 of 30 rounds. No GPU timeout, no thread in a driver.
- The cause is patch 12's restart. A seek, here the loop's, that meets a decoder being chosen has no
  decoder to reset, and a frame still being read went on as if there were one. Seeks fired through a
  forced change on the 3518D (6.1.172): 4 of 6 pages frozen.
- Wrong turn: with that frame saved, and the frames since the last key frame held for the next
  decoder, the page answered, yet 1 page of 5 had its video standing: the frames held from before
  the seek went to the new decoder. They are dropped now where a seek came in.
- With both, seeks through a change: 12 of 12 pages right on each box; the looping case 30 of 30 on
  the H313; a source changed, its quality changed within one `MediaSource`, pause, full screen,
  hiding by style and speed at the same moment, one page each, `MediaSource` 4: right.
  `live.picture.seek-at-layout-change` fails with the pair before (3518D 3 of 3, H313 2 of 2) and
  passes with this one (3 of 3 on each).
- The VA driver now gives way at a key frame alone, so nothing is decoded twice or skipped. With key
  frames 5 s apart a 4K60 video had stood for up to 4.5 s.
- Not the restart's, seen on the way: a page without a single frame, its video decoding on, after
  the test's own quick switches between normal and full screen at its start: 3 of 5 starts on the M2
  Plus, 0 of 20 started any ordinary way. Minimised by the browser's button or the taskbar and
  brought back by the taskbar, a video is on its plane again each time (the 3518D).

## 2026-12-24: a video that waits for its page's redraw, five builds, none kept

- YouTube's glow, two 110x75 canvases stretched large, redraws the page 15 times a second. The M2
  Plus (6.1.172, 3840x2160), a copy of that page with a 4K60 film in a window: 24 to 27 shown a
  second, 52 to 54 without the glow.
- It is the tie, not the load: 52 to 54 too while another program keeps the GPU as busy (70 to 82 %
  against 74) off the screen. The display's next commit waits for the redraw's GPU jobs, the video's
  picture with it; Chromium allows two frames in flight and counts one as done when the pictures of
  the one before have come back.
- Tried, three plays each, means. b: labwc keeps its unfinished composition off the display while a
  video plays on a plane, and commits the video alone. a: the page's new picture waits for its fence
  as well. Buffers are Chromium's page buffers, one more than the frames in flight.

| labwc       | Chromium                            | Shown | Redraw finished, median and 90 % | Redraws composited |
| ----------- | ----------------------------------- | ----- | -------------------------------- | ------------------ |
| as released | 3 buffers, as released              | 25.4  | 58 and 82 ms                     | 14.3 a second      |
| b           | 3 buffers                           | 30.2  | 72 and 120 ms                    | 11.3               |
| a and b     | 3 buffers                           | 24.2  | 53 and 84 ms                     | 11.6               |
| b           | 5 buffers                           | 36.7  | 136 and 233 ms                   | 6.7                |
| a and b     | 5 buffers                           | 30.6  | 54 and 92 ms                     | 12.2               |
| as released | 3 buffers, the last series          | 26.9  | 57 and 78 ms                     | 14.5               |
| a and b     | 5 in flight, while a buffer is free | 25.8  | 56 and 88 ms                     | 12.1               |

- The lesson: what lets the video pass also lets the redraws pile up in the GPU's queue, or lands
  them later or in fewer steps. What is left is the redraw's own cost.
- That cost, not cut: Chromium draws the scaled canvases into a picture of their own first, for any
  2D scale over two or more layers. Without that pass 32.2 are shown, but the picture differs, by up
  to 10 of 255 inside and one pixel row at the edge.
- Wrong turns: a first count of the display's steps, 47 with b, held repeated pictures; and with a
  limit of one second on b's wait the video would have stopped with the desktop. A fence held open
  for 5 s: the video goes on with b, everything stands as released.

## 2026-12-24: a video drawn from its start stood still until its next key frame

- The rule: a video starts in AFBC; where Mesa refuses Chromium its picture before any plane showed
  it, the driver gives way at once, and the next decoder starts from the frames `DecoderStream`
  holds.
- The first measure was wrong. It read the screen's colours, "right after 1.4 to 2.7 s", on a clip
  that looks the same at every moment. The page's own clock (3518D, 6.1.172, 4K60 HEVC, a key frame
  every 5 s, turned): the picture of 5.00 s at clock 0.63 s, then none until 5.1 s. In 4K30 with a
  key frame a second it stood until the next one too.
- Wrong turn: too few frames held. 60 or 120 of them, 10 and 13 tries of 16 and 32 were late, while
  the driver gave way 2 to 50 pictures after the key frame each time.
- The cause: a decoder's first picture drops what was saved for the next, so a video's first group
  was never held, and the restart went on from the next key frame. The first picture drops them now
  only of a decoder that still takes an earlier one's; dropping none would offer a frame no decoder
  takes for ever.
- With it, five clips, six tries each of turned, filtered and half opaque, by the page's clock:

| Clip                      | Longest stand still | Picture with the clock for good from |
| ------------------------- | ------------------- | ------------------------------------ |
| HEVC 4K60, key frames 5 s | 0.4 to 1.1 s        | 0.1 to 2.1 s, once 5.2               |
| VP9 4K60                  | 0.4 to 1.2 s        | 0.2 to 3.1 s                         |
| HEVC 4K30, key frames 1 s | 0.1 to 0.7 s        | 0.2 to 1.3 s                         |
| HEVC 4K30, key frames 6 s | 0.3 to 0.8 s        | 0.1 to 1.6 s                         |
| HEVC 10-bit 4K30          | 0.3 to 0.6 s        | 0.1 to 0.2 s                         |

- All 30 ordinary starts of the same clips on a plane, the 8-bit ones in AFBC.
- `live.picture.4k.*` now wants the video moving as well as right. A clip with one key frame alone
  passed with the fault in: the decoder ran to its end and began again. With a second one at 6 s the
  patch before fails 11 of 12, this one passes 24 of 24, right after 0.8 to 3.3 s.
- A 4K60 video on a canvas shows 25 to 33 pictures in 8 s, the page drawn 40 to 66 times.
- The H313 (6.18.71, forced 1080p): `live.picture.4k.*` right and moving after 0.7 to 2.5 s, the
  ordinary one in AFBC for 8 s 3 of 3, `live.picture.seek-at-layout-change` 3 of 3, no new fault. A
  second video of one size, turned, was right for good only after 9.3 s in one clip of two.
- The M20 (6.18.71), where Chromium gets no compressed pictures and the rule never acts, by the
  page's clock, 36 starts each with these packages and those before: later than 2 s 7 and 7, the
  longest stand still 1.4 and 1.5 s.

## 2026-12-24: HEVC 4K30 by MSE stops at 8 s on the boxes with 2 GB

- `browser.py`'s five `hevc-4k30.mse` cases on the 3518D (6.1.172) and the H313: clock 0.61 to 0.63,
  9 pictures decoded a second, one wait of 3.7 to 3.9 s. From a file they play at 30; the M2 Plus,
  with 4 GB, plays them by MSE too.
- Wrong turn: the restart that changes a video's layout. With `TVB_VA_RESTARTS=0` it stalls alike,
  the plane stays in AFBC through the stall, and packages from before the rule stall on the H313.
- A page that logs its feeding (3518D): from 31 MB fed on `appendBuffer` throws
  `QuotaExceededError`. The buffered range, whole until then, splits at the next key frame, 7.97 and
  8.07 s; picture 235, the last before the gap, is the last decoded.
- The clip has open groups: 3 pictures shown before each later key frame follow it in the stream
  (`RASL` after a `CRA`), and are lost where a range begins at it. H.264 4K30 has none: refused 21
  times, it plays all 600 pictures.
- `--mse-video-buffer-size-limit-mb=80`: 599 pictures decoded, none refused, one range. With 30 it
  stops at picture 235 as without the switch.
- Not measured: why HEVC 4K60, with a gap of 3 pictures too, 0.05 s, does not stop.

## 2026-12-24: passes drawn that nothing reads

The M2 Plus, 6.1.172 and its `lima.ko`, 2256x1504, Mesa with `0008` for Chromium, turns taken. GPU
jobs from the kernel's own events.

- The cause of the GPU jobs of a second in `docs/rk35xx/worklog.md`: viz's
  `DirectRenderer::DrawFrame` draws a page's helper passes, then skips the root pass, their reader,
  where it has no damage. A video on a plane takes its damage from the root, not from the pass it
  sits in.
- It takes no glow: a still page with a video playing in a rounded box drew that pass 180 times in 3
  s, the root never.
- Proof first, by 51 bytes that skip the passes with the root and mark nothing: YouTube at 1080p,
  three plays a side, 0 GPU jobs over 100 ms, and 3, 2 and 3 without, the longest 3,373 ms.
- A first run of it proved nothing: on the box's 16 MB Mesa the plain side's piles overflowed the
  tile heap in both plays, and lima dropped the rest of Chromium's drawing, long jobs too.
- 17, as it is, by turns:

  | YouTube | Plays a side | Longest job with 17 | Without           | GP errors without |
  | ------- | ------------ | ------------------- | ----------------- | ----------------- |
  | 1080p   | 3            | under 100 ms        | 2,526 to 2,695 ms | 0                 |
  | 2160p   | 2            | 147 and 155 ms      | 4,044 and 274 ms  | 1, at 64 MB       |

- Chromium's GPU process on that still page: 57 % of a core, 68 without, two runs each.
- Full screen at 1080p showed fewer pictures with it, 23.8 to 26.5 a second against 26.9 to 28.4.
  Not a loss: beside a long job, the page standing still, 49 to 58 were shown, and otherwise 26.4
  without and 24.7 to 29.6 with it.
- Pictures with known colours, 65 right on both: a helper pass changing behind a cover, a rounded
  video and a full-screen one, uncovered whole and in part, a backdrop filter, screenshots
  meanwhile. The rough 51 bytes fail the screenshots, so a frame with a copy request is drawn as
  before.
- Not provoked: a stale picture, by the rough bytes either. That a skipped pass is marked undrawn
  rests on `ComputeScissorRectForRenderPass`, read.
- Its first jump stone was patch 15's: the only padding in a branch's reach. It took the place of
  two histograms in the function instead.
- Tried before it, in Mesa: lima dropping the draws a clear overwrites. Chromium clears by a scissor
  box, on one target a row and a column smaller than it draws.
- `browser.py`, Chromium: H.264 and HEVC in 8 bits 60 of 60, VP9 30 of 30; 4K60 at 59.2 to 60.0. Its
  `hevc10-4k60` fails here, as this morning's bundle holds none of the day's 10-bit work.
- `desktop.py`: 73 pass, 5 fail, `depth-change.4k` and the four drawn 4K videos, with the installed
  Chromium alike: those checks came with `afef68b5`, whose driver this box lacks.
- `live.browser.unread-passes` is new: 625 and 629 passes in a row that nothing read without 17, 1
  with it. Its first page had no helper pass and passed on both.
- The GPU's faults in those hours: a page fault as a Chromium is ended, six times, which
  `drm-lima-end-a-context-s-PP-queue-before-its-GP-queue` ends; one `gp task error`, without 17.

## 2026-12-24 — HEVC stood still by V4L2: two input buffers

- On the M20 with `meson-codecs` `0119`, HEVC in Chromium by V4L2 stopped at `loadedmetadata`: by
  `strace`, two packets queued, then nothing; five to ten decoder interrupts.
- By Chromium's source, 156.0.8078.129: every codec but H.264 gets 2 input buffers, refilled only as
  a picture comes out. `0119` holds an IDR picture back for reordering like any other, so a stream
  that reorders by 2 gives its first picture after the third packet. Before, the IDR left at once.
- Shown: the last module without `0119` plays, the first with it does not, 2 of 2 each; on main's
  the same clip encoded without B pictures plays, 2 of 2.
- 8 input buffers, one word more in patch 11: HEVC plays in 4 of 4 clips, 1080p60 and 4K60 in 8 and
  10 bits, on the same module. 80 seeks, 40 each in open and closed groups, end on the right
  picture, 316 and 313 ms median: each opens a new session, so each meets the fault anew.
- The rate those plays reached is not known: the runs were disturbed (`docs/todo/desktop.md`).

## 2026-12-25 — A video stood still for good once its V4L2 decoder gave up

- An HEVC 1080p60 play on the M20 gave 1100 pictures in 30 s and stopped near its clip's loop, about
  when meson-vdec was refused the memory for a new session.
- Reproduced with a meson-vdec that refuses it on demand, a 10 s clip with sound, looped: at the
  loop picture, sound and clock stand for 30 s, with no error event, until a seek. By VA the session
  outlives the loop, so nothing was refused.
- By source, 156.0.8078.129: the driver puts both queues in error, `poll()` answers `POLLERR` alone,
  and `WaitOnceForEvents` ignores it.
- Patch 18 makes it a decode error, and 12 selects a new decoder: the clip goes on in the same
  second, refused once or twice in a row.
- Beside the binary without it, on the M20 by V4L2: H.264, HEVC and VP9 1080p60 show 55.4, 55.9 and
  53.5 a second against 55.8, 55.7 and 51.6, on the same CPU. 40 of 40 seeks right in open groups of
  H.264 and of HEVC. In a pause the GPU process takes 0.2 % of a core.

## 2026-12-25 — A glow beside a film drawn twice

On the M2 Plus, 6.1.172 of the next release. A local page stands in for YouTube: two 110x75 canvases
stretched over the screen behind a film, one fading in over the other in 75 steps of 5 s.

- By a trace each step made three pictures of the screen: the canvases into one of their own, that
  into the page, labwc's copy. The first comes of
  `PropertyTreeManager::UpdateConditionalRenderSurfaceReasons`, reason
  `k2DScaleTransformWithCompositedDescendants`; a still glow makes none. The glow is drawn under the
  film as well: viz leaves out what is hidden within one pass, never of a quad that draws another.
- The film's pictures on screen of 60, labwc's copy gone by its `0012`:

  | Film, screen             | Shipped | labwc `0012` | and patch 19 |
  | ------------------------ | ------- | ------------ | ------------ |
  | 1080p 2.4:1, 1920x1080   | 40      | 53           | 59 to 60     |
  | 4K 2.4:1, 1920x1080      | 44      | 54           | 59           |
  | 4K 16:9, 2256x1504       | 29      | 44           | 45           |
  | YouTube 1080p, 2256x1504 | 22      | not taken    | 36           |

- The rule takes whole pixels only. On 1920x1080 a film 800 or 960 lines high gains, one of 803 or
  817 lies at half a pixel and does not; at a scale of 2 all four do. On 2256x1504 a 16:9 film's box
  lies at half a pixel.
- Tried and left: the layers of one corner and size anywhere, 59 there, and 55 of YouTube. Where the
  box lies at a fraction its pictures were at most 3 of 255 from the shipped ones, and a hair
  farther from software drawing in every case, 1.065 against 1.061 on average.
- The pictures of the rule taken: 12 glows at a fraction and 6 pages with groups of their own are
  the shipped ones to the bit. 12 pages it changes are at most 8 of 255 off the shipped, and nearer
  to software drawing in 11, 1 % farther in one.
- `live.browser.glow` is new: the page drawn some 220 times with none beside it; without 19 it
  fails. Its cave shares one stepping stone with 15's, told apart by the register each sets.
- With labwc `0012` as well: `desktop.py` 82 pass; `browser.py`'s 10-bit 4K60 at 160 px fails as
  before, and once the call. That is not of these patches: of 21 calls each, 9 failed without them
  and 7 with, 28.8 and 28.9 of 30 shown in the median.
