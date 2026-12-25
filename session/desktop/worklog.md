# Desktop worklog

## 2026-11-17 — gaps closed without a box, untested on one

- `tvb-desktop`: a udev rule starts greetd on a DRM hotplug, for a screen plugged in after a
  headless boot.
- `tvb-desktop`: kanshi, now a depend, runs in the greeter and the session and re-applies each
  screen's scale whenever the set of screens changes; wlroots already gives a new screen its
  preferred mode. `scale-outputs` ran only at greeter start and login.

## 2026-11-25 — greetd no longer starts at boot

- On next2 the M2 Plus's greeter, labwc running gtkgreet on VT 7, exited at once: greetd restarted
  it until systemd gave up, and between restarts its greeter took the console's VT, the kernel's
  fbdev client then turning every output off under the display checks.
- `postinst` disables greetd on the first install: the desktop is started by hand while it is
  experimental. The suite's system step fails a display manager enabled at boot (`units.autostart`).
  greetd disabled on the M2 Plus; greetd and gtkgreet purged on the M20 and the H313, left over from
  `tvb-desktop`'s removal.

## 2026-12-05 — WhiteSur a recipe

- `extras/whitesur` moved to `packages/desktop/whitesur`, held as the desktop is: the GTK theme's
  tag the source, the icons at the same tag and the cursors at their commit fetched by
  `debian/rules`, each hash checked; `Epoch: 1` above `2026.09.10+tvb2`, the extra's last
  publication. The last extra: `extras/`, its build, plan and repo steps and its test removed.
- Its payload against the M2 Plus's installed `2026.09.10+tvb2`: the same 21229 files at the same
  paths; 28 PNGs of the Dark theme's `unity/` differ in their `tIME` chunk alone, the image data
  identical.

## 2026-12-06 — the M2 Plus as a desk, by hand

- `tvb-desktop`, our `labwc`, `wlroots`, `libliftoff` and `whitesur-theme` installed by `apt-get`:
  no app the menu lists came with them, `foot` included, since `tvb-base` turns recommends off;
  `apt-get install --install-recommends`, as the control file says, brings them.
- Two Chromium entries in `art`'s `~/.local/share/applications`, from November tests, launched
  copies in `/var/tmp` long gone; deleted.
- PipeWire lists HDMI, S/PDIF and the analog codec all as "Built-in Audio Stereo", the
  `stereo-fallback` profile: no ALSA UCM profile for these cards, `alsa-ucm-conf` not installed.
  `art`'s default was the analog output; `wpctl set-default` to HDMI, and YouTube plays sound.
- Chromium's own three title buttons, on the left, liked over the hand-drawn labwc theme's.

## 2026-12-08 — the screen streamed to a Mac

- Sunshine 2026.914, upstream's trixie arm64 deb, on the M2 Plus: it announces itself over Avahi and
  finds labwc's screencopy, and every encoder fails at its EGL context, `0x3009`: it asks OpenGL 3,
  and lima offers 2.1. `patches/sunshine/0001` gives it an OpenGL 2.1 path, built in a trixie
  container: `trying OpenGL 2.1`, then `Found H.264 encoder: h264_vaapi`, our VA driver on rkvenc;
  HEVC and AV1 are not offered.
- Moonlight on the Mac listed the box only once Sunshine listened on IPv6 too,
  `address_family = both`: the box announces a global IPv6 address, and Sunshine took IPv4 alone.
- Paired through Sunshine's API: `/api/pin` takes the pending pairing's id with the PIN. labwc's
  `0001` now composites what the GPU can draw while a capture holds the output.

## 2026-12-08 — the stream black after a second

- Moonlight showed the desktop for a second, then black, at 1080p as at 4K. Sunshine's log: every
  5–10 s `Couldn't import RGB Image: 0000300C`, then the encoder rebuilt. A logged descriptor showed
  the failing frame's fds as -1: a capture that timed out on the idle screen stayed requested, a
  second was asked beside it, and their two answers handed the encoder a frame twice.
- `patches/sunshine/0002` keeps one request outstanding. Moonlight's command line on the Mac,
  `stream <box> Desktop --resolution 1920x1080 --fps 60`, reproduces it unattended: 34 s with no
  import failure and one keyframe, against a failure every 5–10 s before.
- The GPU fault at 4K was the VA driver's: its worklog has it. A labwc that saw it drew no frame
  until restarted.
- The encoder takes 4K: the VA driver offers H.264 encode to 7680x8192, and 240 frames of
  `h264_vaapi` take 4.6 s at 1920x1080, 7.5 s at 2256x1504 and 17.7 s at 3840x2160, 52, 32 and 13.5
  fps. A 4K60 request streams slowly, not wrongly. `patches/sunshine/0003`'s
  `max_resolution = 1920x1080`: Moonlight asking 3840x2160 gets 1920x1080
  (`Encoding 1920x1080, within max_resolution`), its decoder reinitialised to 1920x1088 and scaling
  up; 25 s, no import failure, one keyframe.
- Still black with all three patches: the stream's own packets, dumped and decoded, were luma 0. A
  shader writing a constant showed the draw lands; the capture's own buffer was never filled, as
  labwc answered no capture at all, `grim` included. `swayidle` had locked the session after 15
  minutes; while locked labwc answers none, and with `0002` Sunshine waits on its one request,
  encoding its blank frame. Killing `swaylock` leaves the session locked, as the lock protocol
  requires: a new login brought captures back, and Moonlight showed the desktop at 1920x1080 for a
  3840x2160 request. The earlier "labwc after a GPU fault" may have been the same lock: unproven.
- The stream showed the desktop, but the cursor did not move: `/dev/uinput` was `root` 0600.
  `uinput` is a module here, unloaded; Sunshine's postinst triggers its udev rule on `/dev/uinput`
  but loads only `uhid`, so the rule had no device to apply to until a boot. `modprobe uinput` gave
  it `root:input` 0660 with the user's ACL.
- Opening YouTube froze the stream: Sunshine sent 119 Mbit/s, the bitrate Moonlight's 4K setting
  asks, over the box's Wi-Fi (287 Mbit/s link, 12 `setup TXBA failed`), and Moonlight requested a
  keyframe every 120 frames, `Waiting for IDR frame`. `max_bitrate = 20000` caps it:
  `Streaming bitrate is 20000000`. Not yet checked under a playing video.
- YouTube through the stream: the video area came out as noise, Chromium decoding to AFBC
  (`TVB_VA_AFBC=1`), which stays on its plane where a capture does not see it. Overridden on the box
  for streaming, `/etc/chromium.d/zzz-tvb-stream` with `TVB_VA_AFBC=0`. Sunshine aborted once
  (`status=6/ABRT`) 70 s into a YouTube stream, with no message before it; `systemd-coredump` and
  `gdb` are on the box for the next one.
- The capture flag moved from Sunshine's Desktop app to labwc, `patches/labwc/0002`: set while
  screencopy or dmabuf export holds an output's rendering, cleared three seconds after the last
  frame. A Moonlight stream: present during it, still there 1 s after Moonlight was killed, gone 6 s
  after (`screen captured` 41.4 s, `no longer captured` 48.4 s), no Sunshine `undo` needed. The
  session check's `headless.capture-flag` on the box: `cleared 3.0 s after`.
- Sunshine moved to `v2026.1207.215152`. Upstream since `v2026.914` waits on a capture request that
  outlived a timeout (`d23354d`), our old `0002`, dropped; it also closes a render-node descriptor
  ours leaked, 20 held after a few sessions. `0001` applied unchanged; the `max_resolution` cap
  moved into `capture()`, which now picks the encoder per stream. Its deb's version `0.0.0` sorts
  below the old build's `0.0.0-63d35f7-dirty`: installed with `--allow-downgrades`. A Moonlight 4K
  request: `Encoding 1920x1080`, the desktop shown, no import failure, one keyframe.

## 2026-12-08 — Sunshine's stalls: a Wi-Fi hole, then no IDR Moonlight could use

- A stall, caught: Sunshine encoding on, about 19 fps; Moonlight asking an IDR every 6.4 s, then
  disconnecting. Moonlight's log: `Network dropped 1 frame`, audio lost at the same moment (11
  packets, 55 ms), then `Waiting for IDR frame` until its drop limit.
- The loss is the M2 Plus's Wi-Fi uplink. A steady 20 Mbit/s UDP stream to the Mac, no Sunshine:
  120–200 packets lost every ~8.5 s. The same test from three other boxes on the same access point:
  the H96 Max M20 and 3518 none, the H313 four holes. The box's driver took 30 packets every 16.7 ms
  right through each hole; its `tx_dropped` counted 1–2. Not Bluetooth: the same with it off. Not
  the bar: the H313 runs none. Sunshine's sends never failed (`verbose` log).
- Why a hole became a stall: the VA driver's IDRs after the first carried no SPS or PPS
  (docs/va-driver). Fixed: each hole now costs 1–2 frames.
- Sunshine segfaulted once as a stream started: an HDMI hotplug bounce removed the output while
  `wlr_t::init` ran, and it indexed an empty monitor list.

## 2026-12-08 — a lock during a run named, not counted as a failure

- `browser.py` and `youtube.py` check the lock after each play: a play the lock covered is
  `UNTESTED: the desktop locked during the play`, and the run ends there, saying why. A unit test
  with the lock arriving after the first play fails without the check, passes with it.

## 2026-12-08 — a screenshot never finished while an AFBC video played

- The M2 Plus on next2 7.3.8, Chromium playing an H.264 file on Cluster0 as AFBC: `grim` waited over
  five minutes. labwc's `0001` skipped the composition on a frame where only the plane's buffer
  changed, and screencopy copies only a commit with a composited buffer (wlroots 0.18.2
  `wlr_screencopy_v1.c`). A drawable buffer leaves its plane while a capture runs, so composition
  resumed; an AFBC one stays, so no frame ever carried one.
- Fixed: the shortcut is not taken while `attach_render_locks` is held, as screencopy holds it.
  `browser.py`'s new `chromium.capture`: `failed: none within 20 s, planes 0x800000000000041`
  without the fix, `pass: taken in 1.1 s` with it.
- Mesa `0004` marks an imported AFBC buffer compressed, so Mesa refuses it as a texture. Chromium
  drawing the video itself, a 480x270 player at `opacity: 0.9`: 21,993 colours, mostly green
  `[0, 122, 25]`, before; black under the page's tint (`[0, 0, 25]`, 49 colours) after. The same
  player without opacity goes on Cluster0 either way: black in a capture, the picture on screen.
  `chromium.h264-1080p60` on the new Mesa: `full` and `160px` 60.0 on screen; `overlay`,
  `fullscreen` and `page` 55.5–55.9 with about 4 dropped a second, the drops seen before.
- A file's video goes on a plane now, AFBC on Cluster0, as labwc takes any buffer the GPU cannot
  sample. Chromium 4K60 files in a full window: H.264 59.4 and HEVC 59.2 on screen, against about 18
  when composited; `160px` 60.0. `overlay` and `fullscreen` 53.0–53.3 with about 7 dropped a second,
  `page` 55.9 with 4: the drops seen with MSE.

## 2026-12-08 — Sunshine crashed on a stream with no output left

- Reproduced: Sunshine started with HDMI-A-1, `wlr-randr --output HDMI-A-1 --off` (labwc withdraws
  the `wl_output`, checked on a headless labwc: 1 to 0), then a Moonlight stream: SIGSEGV, core
  dumped, the service restarted. `wlr_t::init` read `interface.monitors[0]` of an empty list. With
  no output at Sunshine's start it exits cleanly instead (`Unable to find display or encoder`).
- `patches/sunshine/0003` fails the capture where no monitor is left. The same steps: Sunshine's PID
  unchanged, `No monitor to capture` every 200 ms while Moonlight waits; output on, the next stream
  `Selected monitor [... (HDMI-A-1)]`.

## 2026-12-08 — the Moonlight round trip as a test

- `tools/validate/stream.py`, from the Mac, on the M2 Plus with a 1080p60 `testsrc2` clip playing
  full screen in mpv:
  `received 24.02, decoded 24.02, shown 23.99, network drop % 0.54, host latency ms 39.9, keyframe waits 2; Sunshine keyframe requests 3, import failures 0, rebuilds 0`.
- Its `output-off` case against Sunshine without `0003`:
  `failed: Sunshine restarted, pid 18172 then 0`; with it:
  `pass: refused, Sunshine still pid 19925, HDMI-A-1 back on`.

## 2026-12-08 — the stalls' Wi-Fi holes: the Mac, not the box

- The 120–200-packet holes blamed on the M2 Plus's uplink are the Mac's: the same stream to the M20
  loses at most four packets at a time, and the 3518 loses holes of the same size to the Mac. The
  Mac's `awdl0` is active; whether AWDL causes them waits on a run with it down.

## 2026-12-08 — lima's render targets past their buffers

- A dumb buffer from the display card holds exactly its rows; imported on lima and cleared, its last
  16-row tile wrote past it. `tools/validate/tiles.py`, a zeroed buffer imported after it, on Mesa
  25.0.7 with `0001` to `0004`: 1280x721, 73,728 bytes short, 18,432 marker words next door;
  1920x1080, 61,440 short, 15,360; 1280x720, whole tiles, none. No lima fault either time.
- labwc's own buffers at 1920x1080 are 8,355,840 bytes, 1088 rows: Mesa's GBM marks them shared, and
  lima rounds a shared buffer's rows up to whole tiles.
- `patches/mesa/0005` refuses the render target where its surface is made, not the import: a
  decoder's picture whose last tile row is short is sampled, never written. With it: 1280x721 and
  1920x1080 incomplete (`0x8cd6`), the clear `GL_INVALID_FRAMEBUFFER_OPERATION`, nothing next door;
  1280x720 renders. The desktop at 1920x1080 and 2256x1504 draws whole, nothing refused; Chromium's
  H.264 1080p60 plays pass in every layout. Its call check fails as before the change, 22 fps sent.

## 2026-12-08 — a locked screen streams

- `swaylock -f` over the desktop, labwc with `0001`'s capture fix: `grim` answers at once, its
  picture the lock's colour, `202040`; `stream.py` with the session locked throughout passes, 29.1
  shown a second, no import failure. The black stream of the morning was the capture labwc never
  answered, not the lock.

## 2026-12-08 — Debian's Falkon on Qt WebEngine: GLES 2 and VA-API

- The M2 Plus, next2 7.3.8: `falkon` 25.04.1-1 on `libqt6webenginecore6` 6.8.2 (Chromium 122).
- GLES 2 needs no patch: `chrome://gpu` shows `gl=desktop-gl, angle=none`, Mesa's OpenGL ES 2.0 on
  Mali-450, compositing, rasterisation and WebGL in hardware. The GPU runs in Falkon's own process.
- Chromium's Wayland overlay patches have nothing to act on: Qt draws the page in its own scene
  graph, not through Chromium's Ozone Wayland, so a video is a texture Qt composites.
- No VA-API: the library neither links nor names libva (`vaInitialize` absent), only the features'
  names. `chrome://gpu`'s decode table stays empty with `--enable-features=VaapiVideoDecoder,...`,
  `--hardware-video-device-path=/dev/dri/va` and `--ignore-gpu-blocklist`, set through
  `QTWEBENGINE_CHROMIUM_FLAGS` (Qt's own later `--enable-features` replaces it) or
  `--webEngineArgs`.
- H.264 1080p60 as a file: 58.8 decoded a second on the CPU, 18 to 20 on screen, with the features
  or without; through MSE 45 decoded, 15 shown, the clock at 0.75x.

## 2026-12-09: a box with no input device

- The M20, `tvb-desktop` installed, its HDMI given the panel's EDID: the user's labwc exits at
  start, "libinput initialization failed, no input devices", "unable to start the wlroots backend";
  greetd restarts it until systemd's start limit. `WLR_LIBINPUT_NO_DEVICES=1` in
  `/etc/xdg/labwc/environment` (`session/desktop/environment`): the session starts, both waybars
  with it.

## 2026-12-09: libliftoff on VOP2 alone

- On the H313 (7.3.8, a forced EDID, no screen) Chromium decoded 60 a second in hardware and showed
  none: `browser.py` 0.0 on screen, Chromium's "buggy presentation feedback". The TCON's interrupt
  count stayed at 897: no page flip. labwc's `-d` log: `Failed to commit output HDMI-A-1` on every
  frame, with `WLR_DRM_FORCE_LIBLIFTOFF=1`. Without the two `WLR_DRM_*` lines the count moves.
- They leave `environment` for a user environment generator, `60-tvb-desktop`, printing them where
  `/sys/bus/platform/drivers/rockchip-vop2` exists: the name on 6.1 and in next2's `rockchipdrm.ko`.
  The M2 Plus prints both, the M20 none.
- Without them, `browser.py --only h264-1080p` on the H313: decoded 56 to 60 a second in every case,
  on screen 19.4 to 30.4 at full size, in full screen and as an overlay, 41.9 and 46.3 at 160 px.
- The same on VP9 and HEVC 1080p60: decoded 59 to 60 a second in every case; on screen 25.3 to 40.8
  at full size, in full screen and as an overlay, 46.3 to 52.1 at 160 px.

## 2026-12-09 — Sunshine's base: its newest release, floating

- `v2026.1207.215152`, the release the patches were made on, is gone upstream: LizardByte deletes
  old prereleases, and the stable `v2026.914` lacks a capture fix we rely on. The patches now follow
  the newest release. `0001` to `0003` apply in order to `v2026.1210.14002`.
- Still needed there: it asks an OpenGL 3 context (`EGL_CONTEXT_CLIENT_VERSION` 3), and
  `wlr_t::init` still reads `interface.monitors[0]` unchecked.

## 2026-12-09 — Sunshine's newest release on the M2 Plus

- `v2026.1210.14002` with `0001` to `0003`, built by `docs/remote-desktop.md`'s steps, installed
  over the `v2026.1207.215152` build: `trying OpenGL 2.1`, then H.264 and now HEVC found on
  `h264_vaapi` and `hevc_vaapi`; Moonlight on the Mac streams HEVC. A new upstream path logs
  `Couldn't create EGL context in privileged thread` at each encoder probe; streams are unaffected.
- `stream.py`: `received 23.66, decoded 23.66, shown 23.66`, no import failure, `rebuilds 4`;
  `output-off` refused, Sunshine's PID unchanged.
- The four were no rebuilds: Sunshine probes H.264, HEVC and AV1 as each stream starts, before
  `New streaming session started`, and creates its encoder once after it. `stream.py` now counts
  rebuilds from the session's start: the same log, 4 before, 0 after. Run again: `received 23.47`,
  `rebuilds 0`, `output-off` passing.

## 2026-12-09 — Sunshine as a package

- `packages/desktop/sunshine`: its newest release tag with its submodules, `patches/sunshine`, and a
  `debian/` of ours mirroring upstream's deb: the capabilities set in the postinst, and `uinput` and
  `uhid` loaded there too.
- debhelper's cmake keeps FetchContent offline (`FETCHCONTENT_FULLY_DISCONNECTED`): CPM's
  dependencies, `tray` and `libdisplaydevice` among them, were never fetched. Turned off for this
  package; the release's `package-lock.cmake` names each by tag or commit.
- Ten compilers in the build's 8 GB: `cc1plus` killed. `config.cpp` with `-g` peaks at 1.6 GB, so
  `debian/rules` runs one job per 2 GB of memory: 4 here.
- `2026.1210.14002-0+local` on the M2 Plus over the guide's build, by `apt-get install`: `getcap`
  `cap_sys_admin,cap_sys_nice=p`, `/dev/uinput` `root:input` 0660 with the user's ACL (built in on
  6.1), `Sunshine version: 2026.1210.14002`. `stream.py`:
  `received 23.53, decoded 23.53, shown 23.53`, `import failures 0, rebuilds 0`; `output-off`
  refused.

## 2026-12-10 — Sunshine held, and on the VA driver by its unit

- Held as `tvb-va-driver` is, which it now depends on. `tvb-va-driver` ships a drop-in for
  Sunshine's user service: `ExecStart=/usr/bin/sunshine encoder=vaapi adapter_name=/dev/dri/va`,
  arguments overriding the user's own `sunshine.conf`. On the M2 Plus: the command line as set,
  `config: 'adapter_name' = /dev/dri/va`, `/dev/dri/va` linking `renderD128`.
- `stream.py`'s new `encoder` check: `pass: hevc_vaapi on /dev/dri/va`.
- The owner sees Moonlight on the Mac show old and new frames interleaved during the run. FFmpeg's
  `hevc_vaapi` and `h264_vaapi` through the driver on the box, 300 frames each carrying its number:
  decoded in order, none backwards, none missing. The encoder alone keeps order; the capture is
  next.

- Sunshine's packets dumped (a scratch build writing each encoded packet to a file) while mpv plays
  a 60 fps clip numbered in bars, streamed to Moonlight at 1920x1080: 335 frames, each picture
  twice, 5 clip frames between new pictures (about 12 a second), 8 frames 1 or 2 clip frames older
  than the one before, 5 torn. The encoder alone keeps order, so the capture is next: labwc's
  `wlr-screencopy`, which Sunshine paces at 60 Hz.
- `grim` captures the clip's bars 300 times, 185 ms apart, through the same `wlr-screencopy` into
  shared memory: frame numbers rising, none backwards, where Sunshine's rate would give about 7.
  Left: Sunshine's dmabuf copy at 60 Hz and its GPU conversion before the encoder.
- Sunshine's NV12 conversion ends in `glFlush`; a scratch build with `glFinish` there: 124 frames,
  none torn, none encoded twice, 6 clip frames apart, steady after the first 60, which hold 9 swaps
  of neighbouring pictures (255, 248, 271, 259). The VA driver encodes a surface without waiting for
  the GPU's write fence on its dmabuf; the swaps at the stream's start are a second fault.
- The VA driver waits for an input surface's write fence before an encode (`surface_wait_writes` in
  `encode_end_picture`); Sunshine's own `glFlush` kept: 331 frames, none torn (5 before). Still each
  picture twice, about 12 new a second. 5 steps back, each after a picture from ahead (250, 266,
  260): a shown video buffer rewritten by a newer decode while the capture reads it.
- The driver waits for a decode's target to be idle too (`surface_wait_idle`), mpv on it: 334 frames
  clean, then 580 with 3 torn and 2 back, all within 8 frames of the clip's loop.
- `stream.py` gains its `order` check: the clip's frame numbers in bars (16 `drawbox`es, each
  switched by a bit of `n`), Moonlight's window recorded by FFmpeg's avfoundation on the Mac, its
  place from System Events, the bars' place by fitting clip into output, output into stream, stream
  into window. The installed driver:
  `failed: 1800 frames, 97 older than the one before, 10 torn, new pictures 11.5 a second`. The
  driver with both waits, bind-mounted over the installed one for the run: 0 older, 0 torn, 8.8 a
  second, Moonlight's host latency 183 ms against 29.
- The GPU scheduler's trace, 8 s of a stream on the installed driver: the Mali-450's fragment
  processor busy 96% of the time. labwc's jobs (the screen copies) 47.7 a second, median 1.97 ms,
  60% of the time; Sunshine's (its NV12 conversion) 47.6 a second, median 1.26 ms, 35%. A stream
  that waits for the GPU's work runs at what is left: about 9 pictures a second.

## 2026-12-10 — libliftoff on the H313: the cursor's zpos

- Why labwc fails every commit on the H313 with `WLR_DRM_FORCE_LIBLIFTOFF=1`: a root labwc on tty2,
  the `wpe` session left on tty7, 15 s idle, `drm.debug=0x14`. 3 commits failed, each
  `Failed to scan-out cursor plane` (wlroots' `backend/drm/libliftoff.c`), the kernel logging no
  refused check: libliftoff refused the cursor layer on every plane, "incompatible properties".
- The cursor layer's zpos was 3: wlroots gives it `wl_list_length(&crtc->layers) + 1`, past every
  layer it has made on the CRTC, shown or not. The DE3's planes take a zpos of 0 to 2 (`drm_info`),
  and `0014` wrote the layer's zpos as it was. The kernel normalizes zpos (`normalized-zpos` in the
  DRM state differs from the value written), so only the order counts.
- `0014` now writes a layer's rank among the visible layers' zpos values. Its test
  `prop@mutable-zpos-range` (three planes of range 0 to 2, a hidden layer under a cursor at 3) fails
  without the change and passes with it; the suite 60 of 60.
- The same capture with the rebuilt `libliftoff.so.0` on `LD_LIBRARY_PATH`: 0 failed commits, the
  cursor on the cursor plane (47). Nothing installed on the box changed.

## 2026-12-10 — a stream captured by the display's writeback

- Sunshine on the M2 Plus with the installed VA driver (2026-12-07): `stream.py` received 22.83,
  `order` failed: 9 older, 7 torn, new pictures 1.4 a second.
- wlroots `0010` and Sunshine `0004`: `Capturing NV12 at 1128x752` (`max_resolution = 1920x1080`,
  half of 2256x1504), every frame garbage, 1800 of 1800 torn. The RK3528's writeback has no stride
  register and rounds its width down to 16: it wrote rows 1120 wide into a buffer of pitch 1152.
  Sunshine now asks a width a multiple of 16, rows packed: 1120x752. The kernel accepting the pitch
  is an item on `rk35xx`'s page.
- Then 24.55 received, new pictures 0.1 a second: a video's frame comes as a commit of its plane
  alone (`0009`), which the writeback skipped. `0010` writes back at every commit that changes the
  picture, buffer or layers.
- `stream.py`: received 38.59, shown 38.57, host latency 13.5 ms, network drop 1.96 %; `order` 0
  older, 0 torn, new pictures 19.6 a second. The owner played a 1080p video in Chromium with its
  sound through Moonlight.
- apt skipped the rebuilt `libwlroots-0.18`, its version unchanged; `dpkg -i` installs it.

## 2026-12-11 — the writeback at the screen's full size

- `0002`'s `max_resolution` dropped: `0004` streams the screen's own size, divided by
  `SUNSHINE_SCALE_DOWN` where it is set.
  `Capturing NV12 at 2256x1504 through the display's writeback`,
  `Encoding 2256x1504, the display's capture size`; the encoder at 30 fps (`/proc/mpp_service`),
  HEVC, 20 Mbit/s.
- `stream.py`, 1080p60 numbered clip on its plane: received 19.75, shown 19.61; `order` 1200 frames,
  0 older, 0 torn, new pictures 19.7 a second. Lima had failed to wake at 04:28
  (`mmu command 6 timeout`, `resume ip 2 fail`), so labwc's own drawing was black through this run;
  the clip's plane needs no GPU. Rerun on a working GPU still to do.
- `output-off` failed: no refusal within 20 s, where the GPU copy refuses at once. An item on
  `rk35xx`'s page.
- The stream's grey where the desktop was black: the writeback writes limited-range YUV, black 16,
  and Moonlight asked full range (`encoderCscMode 3`). An item on `rk35xx`'s page.

## 2026-12-11 — Sunshine's tray icon

Sunshine's tray on the bar showed its colour logo with a status badge, filling its slot to the Wi-Fi
icon beside it; the others are WhiteSur-dark's monochrome icons. Waybar scales a pixmap to the icon
height, so the artwork, not the size, set it apart. Sunshine `0005` takes the white macOS tray
artwork on Linux, as macOS does; notifications keep the colour logo.

The tray's items had no gap between them: the bar set no `spacing` for it, and waybar's default is
none, while every other module's padding leaves 20 px. `bar.jsonc` sets `"tray": { "spacing": 20 }`;
on the M2 Plus, whose user has a copy of the bar's config, the same line went into that copy, and
the bar shows the tray's icons as far apart as the others.

## 2026-12-11 — the bar kept its dark style under a light scheme

On the M2 Plus `tvb-appearance` switched GTK, the icons and labwc, but the bar stayed dark: `panels`
starts waybar on the user's own `~/.config/waybar` wherever it exists, and that copy, the shipped
bar and dock with a Chromium launcher added on 2026-11-24, came with a `style.css` importing
`dark.css`. `panels` now styles a user's own config by the scheme unless it has a `style.css` of its
own. On the box the new `panels` replaces the packaged one, and the copy's `style.css` moved to
`/var/tmp/art-waybar-style.css`: the bar turns light and back with the scheme. Sunshine's white tray
icon nearly vanishes on the light bar: a todo.

## 2026-12-11 — Sunshine's tray icon in both schemes

The white tray artwork nearly vanished on the light bar: waybar draws an application's pixmap as it
comes, and takes a named icon from the GTK icon theme. Sunshine `0005` now names its tray icons,
`sunshine-tray` and its states, installed into `hicolor` white; our package adds them to
WhiteSur-dark in `#f2f2f2` and WhiteSur-light in `#363636`, the badges' black outlines in each bar's
background. On the M2 Plus the tray item sends `IconName` `sunshine-tray`, and GTK resolves it in
each theme to that theme's copy. Installing the package under the running Sunshine removed the files
its previous build loaded, and its icon went blank until Sunshine restarted.

## 2026-12-11 — `browser.py` measured Debian's Falkon as ours

On the M2 Plus, with neither `wpewebkit` nor `qtwpewebkit` installed, `browser.py` took Debian's
Falkon, built on QtWebEngine, as `falkon-wpe`: VP9 4K60 decoded in software, 18 to 21 a second and 3
on screen. It now takes a Falkon only beside `libqtwpewebkit.so.0`, and reports "no browser
installed" otherwise. The WebKit items wait on the held WPE stack being installed.

## 2026-12-11 — a black screen from an abandoned lock

- M2 Plus, 6.1, my test login: two `swaylock -f -c 202020` running together under one `swayidle`.
  `pkill -USR1 -x swaylock` to both: labwc then drew only the cursor on black, the kernel quiet,
  every client alive; a session restart brought the desktop back. The second time a signalled
  swaylock left the screen black; `AGENTS.md` now says to restart the session instead.
- The black screen earlier the same evening was not this: lima's job timed out at 22:11:59 and its
  MMU at 22:13:08 (`resume ip 3 fail`), while Sunshine streamed and Chromium played YouTube; a new
  session drew black too, and only a reboot brought the desktop back.
- The "two swaylocks" are one lock and its password helper: swaylock 1.8.2 forks `spawn_comm_child`
  (`comm.c`) before it connects, a child reading password requests on a pipe (`pipe_read`, no
  socket); `-f`'s own parent exits, so both show parent 1. labwc 0.8.3 confirms the lock:
  `WAYLAND_DEBUG=1` shows `ext_session_lock_v1.locked()` 1.2 ms after `lock`, then the lock surface
  configured. The locks seen that night were swayidle's own, at once when I resumed it from
  `SIGSTOP` past its 900 s; the black screen came only from my `SIGUSR1`. No bug; the todo item it
  raised was wrong and is gone.

## 2026-12-13 — the session reaches `graphical-session.target`

- Sunshine's package enables upstream's user unit for `graphical-session.target`, and it never
  started: greetd runs `session`, which ran labwc outside the user manager, and nothing started that
  target. `tvb-desktop.target`, bound to it, is started by `autostart` once
  `dbus-update-activation-environment` has given the manager `WAYLAND_DISPLAY` and
  `XDG_CURRENT_DESKTOP`; `session` stops it as labwc exits.
- The target also starts the units Debian enables for it: `waybar.service` with the default config,
  failing and restarting beside `panels`' bar, and `mako.service` beside `autostart`'s. A drop-in
  skips both in our session; `autostart` keeps running them, as the headless check's session, with
  no user manager, needs. `foot-server` and `ssh-agent` start as Debian means them to.
- `session_check.py`'s `live.session-targets`, the M2 Plus on 6.1.172, a login through greetd's
  `initial_session`: HEAD's `autostart` and `session`
  `failed: tvb-desktop.target inactive, graphical-session.target inactive`, no Sunshine; with the
  change `pass`, Sunshine running within 10 s, capturing 2256x1504 through the writeback; one each
  of `mako`, `swaybg`, `swayidle`, `lxpolkit`, no restarts. At logout the targets, Sunshine, mako
  and waybar stopped within 2 s.

## 2026-12-13 — Mesa with only the drivers a box uses

- Chromium's GPU process spends 424 ms in `ui::CreateGbmDevice` on the M2 Plus: Debian's arm64
  `libgallium` (35 MB) carries some twenty drivers and links `libLLVM` (123 MB).
- `mesa/0000` trims `debian/rules` on arm64: `lima`, `panfrost`, `softpipe`, `virgl`, no LLVM, no
  Vulkan. `libgallium` 17.8 MB, no LLVM in `ldd`; the DRI links keep `rockchip`, `meson` and
  `sun4i-drm`.
- `gbm_create_device` then EGL init, five runs each in a fresh process: the M20, `lima`, 145 to 60
  ms, init 12 ms either way; the H313, `panfrost`, 132 to 52 ms, init 10 ms and 9. `glmark2`'s
  `build` validates on both, the H313 on a software screen; 398 and 135 FPS.
- The M2 Plus, `lima` on Rockchip's display, was out on Wi-Fi tests: not run there yet.

## 2026-12-13 — Chromium's start on the trimmed Mesa, M20

- Windowed Chromium in the session, to a loaded local page, three runs each,
  `--password-store=basic`: Debian's Mesa 4.67, 4.38, 4.45 s; the trimmed one 4.01, 4.19, 4.03 s.
  About 0.4 s, what the GBM time predicted.
- An auto-login session has no password for `pam_gnome_keyring`: Chromium opens GNOME Keyring's
  new-keyring dialog and waits on it. `tvb-desktop` logs in at the greeter, and `browser.py` passes
  `--password-store=basic`.
- Installing only four of Debian's Mesa packages over ours made apt remove `libglx-mesa0`'s
  dependants, labwc, `tvb-desktop` and Chromium among them. Swapping all five, simulated first with
  `apt-get -s`, removes nothing.

## 2026-12-13 — the M20's video on its overlay plane

- The VA driver's sync before export, on the M2 Plus (MPP) and the H313 (request), `desktop.py`: the
  same results as before it, every clip on a plane; VP9 4K60 62 of 600 on the M2 Plus, HEVC 4K60 383
  on the H313.
- libliftoff `0015`: with fixed zpos, a plane under the primary takes a layer under the composition
  layer. Its test fails without it (abort on the overlay's layer) and passes with it; 61 of 61.
- The M20, 7.3.8 by kexec, a forced 2256x1504 EDID, libliftoff forced on: the HEVC 1080p60 clip in
  mpv on `meson_overlay_plane` as NV12 at 2256x1269, the composited desktop on the primary.
  `desktop.py`: every 1080p60 clip 0 dropped, on a plane (H.264 239 dropped composited, the same
  kernel and screen); VP9 4K30 0 on a plane, VP9 4K60 297 on a plane; HEVC 4K30 4 and 4K60 2,
  composited. That the picture shows through the desktop's hole is not seen: meson has no writeback.
- HEVC 4K: 12 of 17 exports are single-fd surface memory. At 4K meson grants capture buffers up to
  what CMA holds, no more than its minimum, so the driver copies each picture into the system heap.

## 2026-12-13 — `desktop.py` on the H313

- The H313 on 6.18.66, a forced 2256x1504 EDID, the session as a temporary user through greetd's
  `initial_session`. Its `tvb-desktop` dated from 2026-12-09: `live.session-targets` failed, as on
  the M20, until the current package went in.
- Then every live check passes: autostart, targets, the GPU renderer, scale, idle 0.0 % of a core
  and 358 MiB. 1080p60 drops 1, 0, 0 of 600 (H.264, HEVC, VP9); HEVC and VP9 4K30 0 of 300. H.264
  4K30 and 4K60 skipped, the engine at 26 fps; VP9 4K60 skipped at 54.
- HEVC 4K60 fails, 432 of 600 dropped, its engine at 60 fps: the GPU composites every frame, with no
  video plane on Allwinner.

## 2026-12-13 — libliftoff on the H313's DE3

- `tvb-desktop`'s generator turned libliftoff on for VOP2 alone, after wlroots failed every commit
  on sun4i's display. libliftoff `0014`, installed since, fixed that: forced on, a full `desktop.py`
  logged no failed commit.
- With it, through the package's generator: every clip mpv plays goes on a DE3 plane as NV12, the
  desktop on another. The 1080p60 and 4K30 results are unchanged (0 dropped); HEVC 4K60 drops 386
  and 388 of 600, against 432 composited. mpv takes 62 % of a core. The engine decodes it at 60 fps
  to null, `ve` at 624 MHz, `mbus` at 400 MHz; the vendor tree sets no rate, its driver does.

## 2026-12-13 — a video plane on the M20

- The M20 on its installed 7.3.7: simpledrm, a module, bound U-Boot's framebuffer at 9.6 s, after
  meson-drm at 7.5 s; labwc drove both cards, and with the HDMI disconnected its one output was
  simpledrm's `Unknown-1` at 720x576. Every M20 `desktop.py` run so far had that card beside
  meson's. Its installed kernels all predate `ebcee32`; the 7.3.8 built 2026-12-12, entered by
  `kexec_once.py`, has meson and lima alone.
- meson's planes: the primary, RGB, at zpos 1; the overlay, YUV, at 0. Both immutable.
- With libliftoff forced on, labwc never offered the video: `wlr_output_is_direct_scanout_allowed`
  is false under a software cursor (211 times in one play) and the M20 has no cursor plane. labwc
  `0001` now stands down only for a capture (`attach_render_locks`); under a software cursor, and
  for a while after the planes refuse a video on top, a video goes under the composition. Refused
  both ways, it was retried every frame, 109 times in 10 s; now it waits for the retry, 3 in 12 s.
- Offered, the video still has no framebuffer: `drmPrimeFDToHandle` fails, `-EINVAL` from
  `drm_gem_dma_prime_import_sg_table`, the buffer contiguous for 1 MiB. meson's decoder needs every
  capture buffer queued, so the VA driver copies each picture into a system-heap surface.
- With the new labwc: the H313 every clip on a plane, HEVC 4K60 396 of 600 (388 before); the M2 Plus
  on 6.1 every clip on a plane, all pass but VP9 4K60, 83 of 600 (38 and 0 in earlier runs).

## 2026-12-13 — the M20's video buffer imported by its display

- The failed imports were not the decoder's buffers. `bufinfo` during playback: 23 + 23
  `videobuf2_dma_contig` (NV12 in two planes, 2,088,960 and 1,044,480 bytes, one sg entry each) and
  one `system` buffer of 3,133,440 bytes, which the heap gives as 30 entries of up to 1 MiB.
  ffmpeg's decode got 23 capture buffers of a minimum 7, so the driver copied nothing.
- mpv, `WAYLAND_DEBUG`: of 16 dmabufs, 9 had the chroma at offset 2,088,960 of one fd, a surface's
  own memory. mpv exports a surface before `vaSyncSurface`; on m2m its picture is not yet taken
  then, so the export gave the surface heap memory and every later picture was copied into it.
- The driver now syncs a surface before exporting it. The host suite passes, 154 lines. On the M20
  all 16 exports are the decoder's two-plane buffers, and labwc's video layer gets a framebuffer.
- libliftoff then refuses plane 42: "has composited layer on top". Its composition layer and
  wlroots' primary layer share zpos 1 and the composited buffer; whichever is left unallocated
  counts as composited over the video at zpos 0, though what it holds is drawn on the primary, over
  plane 42.

## 2026-12-13 — `desktop.py` to the end on the M20 and the M2 Plus

- The M2 Plus, 6.1.172 `0+local`: the trimmed Mesa, five runs each, `gbm_create_device` 105–148 ms
  untrimmed (our patched build), 42–58 ms trimmed; Chromium to a loaded page 6.76 (cold), 3.35, 3.40
  s untrimmed, 3.00, 2.99, 2.97 s trimmed. `glmark2` `build` validates.
- `live_scale` read `scale-outputs`' pairs as outputs; fixed, `desktop.py` runs to the end.
- `live.autostart` expected two waybars; with `~/.config/waybar`, as art has on the M2 Plus,
  `panels` runs the user's config alone. The check now expects one there.
- The M20's `tvb-desktop` dated from 2026-12-09, before the session target: `live.session-targets`
  failed until the current package went in. Installed under a running user manager, the waybar and
  mako drop-ins wait for a `daemon-reload`; a logout ends that manager.
- Clean runs, each session through greetd's `initial_session`: autostart, session targets, renderer,
  scale and idle pass on both, idle 0.0 and 0.5 % of a core. Every 1080p60 clip and HEVC and VP9
  4K30 pass on both. Dropped, M20 then M2 Plus: H.264 4K30 131 of 300 and 0; H.264 4K60 347 and 280
  of 600; HEVC 4K60 417 and 2; VP9 4K60 357 and 38. The M20's failures are all past its engine's 4K
  rates (H.264 30 fps, HEVC 47, VP9 58).
- `desktop.py`'s playback first decodes each clip through VA to null, as the session's user, and
  skips a clip the engine decodes slower than its rate, both rates printed. The M2 Plus then passes
  every line, H.264 4K60 skipped at 43 fps of 60, VP9 4K60 0 dropped this run. On the M20 H.264 4K60
  decodes at 58 by hand, at the clip's rate, so it plays and drops 354: the GPU composites it.
- The M20's idle failed at 14.6 %: its HDMI, `connected` with an empty EDID at 1024x768, sent a
  `change` uevent about every 10 s; `swaybg` under `WAYLAND_DEBUG` got 107 layer configures and 24
  output events in 40 s and redrew 11 times, `perf` all in pixman, 175 ticks in 10 s.
- `session_check`'s playback now reports where the video went: a YUV buffer in any DRM device's
  atomic state, sampled 5 s into the clip. The H313 reports every clip on a plane, the M20 every one
  composited.
- The M20 in the same pass, its HDMI sink hotplugging every 10 s (`swaybg` at 11.8 % of a core, idle
  7.5 %): H.264 1080p60 dropped 23 of 600, VP9 7, VP9 4K30 8 of 300; this morning's run without the
  hotplugs dropped none.

## 2026-12-13 — the cursor stall under `refract`, on 6.1 on the M2 Plus

- Lima context priority, built whole: a kernel patch after Panfrost's JM contexts (6.1, 6.12 and
  7.3.8), Mesa offering `EGL_IMG_context_priority` through it, labwc given `CAP_SYS_NICE` in its
  `postinst`. With it: 136, 1262, 2110 commits in three runs; stock `lima` with the same Mesa and
  labwc: 136, 1262, 2112. The first scratch module's 105-a-second result was a good run, not
  priority. Dropped.
- The stall is in some full-screen runs only: after a boot 184 commits and 91 gaps, five runs in a
  row; after a session restart 1276 then 2112. Not the GPU's clock (800 MHz loaded either way), not
  `refract`'s rate (5 to 6 FPS from cold), not the plane: good runs had the composited layer on
  `Esmart2` (the cursor-type plane) and on `Cluster0`.
- `refract` in a 1280x720 and a 2200x1400 window, the pointer visible: 2400 commits, longest gap 35
  ms. labwc's composition does not wait behind the client's GPU jobs.
- Unsetting `WLR_DRM_FORCE_LIBLIFTOFF` before `labwc` does nothing: labwc's `environment` file sets
  it again.

## 2026-12-13 — HEVC 4K60 on the M20: a new decoder session a second

- ffmpeg alone, HEVC 4K60: 23 capture buffers of a minimum 7, CMA 518 MB free.
- mpv in the session, one VA context (`LIBVA_TRACE`), yet `/dev/video0` opened at 50.4, 51.3, 53.6,
  54.7, 55.3, 56.4, 57.5 and 58.5 s; one session got 23 buffers and an overlapping one 4. The m2m
  backend's sync drains and reopens once the decoder is quiet past 80 ms at 4K, and keeps the old
  session while surfaces hold its pictures.
- The reopen loop, traced: past the first drain, meson's drain of a session that has no CAPTURE yet
  ends in no `LAST` buffer, so it waits out `SYNC_WAIT_MS`, 1 s, holding the driver lock. A
  `vaSyncSurface` queued behind it starts with its patience spent, and its `last` drains the next
  session, 50 ms old: about one session a second.
- Tried in the working tree: a session without CAPTURE streaming is not drained, and a drain gives
  up the pictures it did not bring out. Opens in 10 s from 10 to 4. Drops without strace 56, 7 and 7
  of 600 against 2 in `desktop.py` before; still composited. Not yet shown better.
- `./build.sh package-test` runs the tests without building the deb: three runs of this entry's
  first try went to the box with the old driver.
- `desktop.py` on the M20, headless, liftoff on, the driver without and with that change in turn:
  HEVC 4K60 0 and 0 dropped of 600 without, 369 and 0 with; HEVC 4K30 11 and 21 without, 2 and 7
  with; VP9 4K60 146 and 172 without, 159 and 174 with. Reverted: no better, once far worse.
- Meson's `vdec_decoder_cmd` returns 0 and does nothing while either queue is not streaming, as the
  V4L2 stateful decoder spec asks: our driver's 1 s wait for `LAST` was its own bug. The driver now
  drains no session whose CAPTURE is not streaming, alone, without the give-up.
- Its check, the same HEVC 4K60 clip in mpv on the M20 with a screen, 10 s: decoder opens 10 and 9
  without it, 4 and 6 with it; dropped 19 and 7 without, 15 and 16 with; composited every time.
  `desktop.py` headless, two runs each: HEVC 4K60 0 and 2 without, 2 and 2 with; VP9 4K60 185 and
  172 without, 166 and 153 with; HEVC 4K30 2 and 2 without, 0 and 26 with.
- At each remaining drain the decoder holds every CAPTURE buffer (23 of 23, 4 of 4): not starved. A
  throwaway log at the drain: every one by quiet, not patience; 82–83 ms with packets waiting, and
  twice 223 and 264 ms with all 8 OUTPUT buffers queued.
- The longest gap between pictures, ffmpeg alone on the M20: HEVC 1080p60 30 ms, H.264 1080p60 32
  ms, HEVC 4K60 110 ms against `quiet_ms`' 20 and 80.
- `QUIET_MS` 60, the same clip in mpv, 10 s: one drain, the picture on `meson_overlay_plane` with
  liftoff on, but 327 and 332 of 600 dropped (20 ms: 14 and 26, composited); liftoff off,
  composited, 398 and 365 (20 ms: 18 and 26). Reverted: kept in its first session, the stream plays
  from the engine's own buffers and drops every other picture; the drains' new sessions copy each
  picture out and keep up.
- The engine's own buffers, `QUIET_MS` 60, liftoff off, strace: 432 pictures in 10 s, 18.4 ms apart
  on average, 30 gaps past 25 ms, the longest 291 ms; the decoder holds 17–21 of 23 CAPTURE buffers
  most of the time; the client keeps a picture 51 ms median, 102 at p90. 351 dropped.
- `WAYLAND_DEBUG`, 10 s: mpv makes 17 `wl_buffer`s from the engine's buffers, 16 from copies, so
  nothing is imported per frame; it attaches 76 frames from the engine's buffers against 173 from
  copies.
- mpv counts the loss as VO drops (`frame-drop-count` 394 against 15), none in the decoder. Its
  `dmabuf-wayland` (0.40.0) exports a surface only to make a `wl_buffer`, and once it has
  `WL_BUFFERS_WANTED` it reuses the one made for that surface's ID.
- A throwaway build logging each export's dmabuf inode, HEVC 4K60 in mpv, 10 s: the M20
  (`QUIET_MS` 60) 22 exports of 8 surfaces, 11 with other memory than the surface's first; the M2
  Plus (MPP) 22 of 10, 4. mpv shows a stale engine buffer for those surfaces. Both boxes back on the
  working tree's driver.
- The VA driver exports a surface's own memory, never the engine buffer its latest picture is in,
  except where each surface decodes into a CAPTURE buffer of its own (the request backend,
  `pictures_stay_with_surface`). The export logger past mpv's three-export probe: no surface's
  memory changes, on the M2 Plus and the M20. The H313's request path kept its memory before too.
- `desktop.py`: the M2 Plus every clip on a plane, VP9 4K60 35 of 600, the rest 0. The H313,
  headless, the same as without the change (1080p 25–32). The M20 with a screen: 1080p 41–242, 4K
  124–343; 0 for all but VP9 4K60 without the change, whose exports past the probe moved for 7–9 of
  17–18. A 4K HEVC Main 10 clip on the M2 Plus: on `Esmart0`, 0 dropped, either way.

## 2026-12-13 — `mpv.export-order` reading the screen right

- The case misread every box: it compared screenshots against unclipped RGB, so frame 0's (19,
  41, 0) matched frame 24, and took the frame from `time-pos`, which lags a step. Clipped, and from
  `estimated-frame-number`, the M2 Plus's readings map to frames 0–5 as stepped, `wlshm` and the VA
  driver's dmabuf alike; the closest two of the 60 shades are 6 apart in RGB.
- mpv shows its first picture about 2.5 s after start on the M20 and 3 s on the M2 Plus; the case
  now waits for frame 0, bounded by `MPV_START_S`, before it steps.
- The M20, headless labwc: `wlshm` shows frames 0–3 as stepped; `dmabuf-wayland` shows (0, 136, 0),
  NV12 all zeros, then black, with `stream.deb` and `own2.deb` alike. The GPU composites empty
  memory from the M20's exported surfaces.
- `shown_frame` read mpv's frame number once, before mpv had one: it waited for frame -1. Read each
  poll, the M2 Plus passes, 60 frames as stepped, twice each with `stream.deb` and `own2.deb`: a
  paused 640x360 H.264 stepped a frame at a time never moves a surface's memory on MPP, so the case
  does not show the stale exports of 4K60 at full rate.
- The stale exports on screen, the M2 Plus, `stream.deb` against `own2.deb`: stepped, 4K HEVC and 4K
  H.264 shades pass 60 of 60 with both. Played at twice the rate, `grim` reads 13 frames in 8 s, too
  coarse: every jump back is the loop's, with both. The stable export goes in on the export log's
  moved memory: a stale picture is wrong whatever its rate.

## 2026-12-13 — the M20's exported surfaces composited as zeros

- `mpv.export-order` on the H313, 6.18.66: 60 frames as stepped, with `stream.deb` and `own2.deb`.
- The M20, 7.3.8: the copy into a surface's own memory syncs both dma-bufs around it, and the
  engine's own buffers (`stream.deb`) show the same zeros, so not the copy. labwc's headless GLES2
  renderer on `card1` lists NV12 as a texture format and logs no import failure; dmesg stays quiet.
  The M2 Plus, the same Mali-450 and Mesa build (`25.0.7-2+deb13u1~0+local`) on 6.1, shows each
  frame: the difference is the box or its kernel. Neither the generator nor an environment file sets
  liftoff.
- Ruled out as comparisons: GStreamer's `v4l2h264dec` into `waylandsink`, dmabuf or copied, ends the
  2 s clip before a capture lands; mpv's `--vo=gpu` on GLES2 shows red-tinted wrong colours on both
  boxes. Next: an EGL import of an exported surface with a known picture, read back, on both.

## 2026-12-14 — the M20's shades decode, by kernel

- An EGL probe on the GPU's render node, a VA surface filled by `vaPutImage` (Y 150, Cb 90, Cr 200),
  exported composed and imported as NV12: 255, 113, 79 read back (255, 112, 79 expected) at 256x256,
  640x360 and 1920x1080, on the M20 and the M2 Plus. The import is sound.
- `hwdownload` of VA decodes on the M20 under 7.3.8: frame 0 zeros, then 16, 128, 128, with
  `base.deb`, `stream.deb` and `own2.deb` alike; `h264_v4l2m2m` decoded the clip right.
- Five variants compared VA against software next, in one ssh: no output, and the box came back at
  04:31 UTC on its default 7.3.7, the journal before the reset in RAM.
- Under 7.3.7 the clip, no B-frames, `testsrc2` 640x360, noise and 720p all match software, 60 of
  60, the box up throughout. `mpv.export-order` there: frames 5 to 10 black, the rest as stepped,
  with `stream.deb` and `own2.deb` alike.
- `kexec_once.py 7.3.8-tvb-meson64`, the installed Dec 6 build: the first VA decode of the clip hung
  the box; the watchdog brought it back on 7.3.7 in 20 s. No pstore record.

## 2026-12-14 — the M2 Plus's stream with its GPU awake

- 6.1.172, art's session through greetd, Sunshine on `hevc_vaapi` at 2256x1504 through the
  writeback, `stream.py`: 120 s received 19.93, `order` 7200 frames, 85 older, 1641 torn, new
  pictures 3.4 a second. 60 s each with the VA driver before and after the stable export: 60 and 31
  older, 913 and 936 torn, 4.7 and 2.9 new. Not the VA driver.
- labwc built from before `6209674` (from a clone, against our wlroots) against the current one: 0.0
  new pictures a second with both, a wrong reading. My session script restarted greetd without
  ending the old session: four labwc processes, the newest without the display, its captures never
  completing (`grim` hung, `wlr-randr` failed to apply). The script now ends the session first.
- One labwc, two 60 s runs: received 19.94 and 19.91, 33 and 29 older, 940 and 863 torn, new
  pictures 2.9 and 2.5 a second. Captures complete, fresh and after the output off and on.
- The last untorn run, 2026-12-11, had lima failed to wake, labwc's drawing black: the clip's plane
  alone changed. With the GPU awake this is the first measure.
- 30 s into a stream, mpv's clip is on `Esmart0-win0` (NV12, 1920x1080 to 2256x1269), labwc's
  composited AR24 layer above it: the capture keeps the video on its plane, as wlroots `0010` takes
  no render lock. Not composition, then: the writeback's jobs against the encoder's reads are next.
- `display.py`'s new `writeback-order`: two flat NV12 pictures (luma 48 and 208) on the video plane
  in turn, each frame written back, each capture's column of 16 points read once its fence signals.
  The M2 Plus, 6.1, 1920x1080: 120 whole as shown, 0 torn, 0 the other picture, 0 late. The kernel's
  writeback is whole and in order; the stream's tear is Sunshine's or wlroots'. Next: Sunshine
  `0004`'s two capture frames against VA's in-place encode.
- `output-off` passed in all four runs today, refused at once on the writeback path: the `rk35xx`
  item for it is closed.
- Not the encoder's buffers: Sunshine `0004` takes a fresh `dma_heap` buffer for every capture, and
  the VA driver `dup`s an imported surface's fd, so a capture's memory lives while it is encoded.
- mpv with `--hwdec=no` in a copy of `stream.py`: 26.2 received, 0.0 new pictures, nothing torn: the
  bars never read, so no answer. Next: whether the screen itself tears, the decoder's picture
  written into a buffer still scanned out (KMS adds no fence a writer waits on).
- `writeback-order-flipped`: the video plane takes the other picture while each capture is written,
  as mpv's own commits do under labwc's capture. The M2 Plus at 1920x1080 and at 2256x1504: 120
  whole as shown, 0 torn, both modes.
- The video stayed on its plane in 60 of 60 samples through a stream. A stream's rows dumped: frame
  numbers 33022 and 41214 from an 1800-frame clip, bits 1 to 7 always set. A frame of the kept
  recording (2560x1208): Moonlight shows the clip whole, 2334 wide, its bar band at y 0 to 82, the
  box's letterbox above it cut off; `order_points` samples y 119 and 170, in the colour bars, whose
  green, yellow and cyan read as set bits. The torn and older frames are `stream.py`'s: the window's
  content runs past the size macOS reports, less `TITLE_BAR_PT`.
- The misread's cause: two Moonlight processes, the idle launcher and the stream.
  `tell process "Moonlight"` found the launcher's window, 1280x632 at (224, 243). The stream's own
  window opens there and moves to (173, 154), 1382x810, once its picture starts, about when the
  recording begins, so a crop taken at the start was wrong either way. `stream.py` now records the
  whole screen, finds the stream's window by its PID once the recording ends, and decodes only the
  band the bars are sampled in (a full-picture decode held about 10 GB).
- Two more false readings, both from the Mac: ffmpeg screen captures left by killed runs held the
  screen device, so the next run's probe hung; and a crash dialog from a run I aborted covered bits
  6 to 9, reading 66 as 2.
- A frame whose rows disagree once is the recording catching Moonlight's window mid-update: one a
  picture change, never held. `order` now counts a torn picture only when it is held, and reads
  order and rate from frames whose rows agree.
- The M2 Plus, a clear screen, two 40 s runs: 0 older, 0 torn, new pictures 19.7 and 20.0 a second;
  Moonlight received 19.8 and 19.9. The stream is whole and in order, at a third of the video's
  rate.

## 2026-12-14 — the M2 Plus's stream at 20 frames a second

- mpv on the box shows the clip at 60 with and without a stream (601 frames in 10 s; 900 in 15 s
  during one, none dropped). CPU during a stream: Sunshine 36%, labwc 14%.
- Sunshine run by hand with `WAYLAND_DEBUG=client` (the service stopped; `runuser` needs
  `HOME=/home/art`, or its tray throws at start). Captures complete 33.3 ms apart: `copy` to `ready`
  about 24 ms, `ready` to the next `copy` about 9 ms (`capture_output`, then `params.create` and its
  `created`). The buffer is 2256x1504 NV12, the screen's size.
- Moonlight's incoming rate: 29.85 with no video playing, 19.85 with mpv playing the clip, same run,
  same Sunshine. Two refreshes a capture with one in flight; a third when a video plane's own commit
  takes the refresh the writeback's commit waits for.
- Correction: the writeback already rides a layer-only commit (`WLR_OUTPUT_STATE_WRITEBACK_FRAME` is
  `BUFFER | LAYERS`). The third refresh is the frame event: under a playing video a flip is always
  pending, so a capture request waits for the next vblank before its commit, where an idle output
  commits at once.
- wlroots releases a capture's framebuffer once its commit is made, so the next capture can ride the
  next commit; Sunshine's one request in flight is the limit. Two refreshes from request to `ready`
  is the floor while `ready` waits for the out-fence.
- Upstream Sunshine (`v2026.1214.917`) polls a captured dma-buf's planes before encoding
  (`finish_acquire`), as stock wlroots sends a rendered copy's `ready` before the GPU finishes. So
  `0010` now imports the writeback's out-fence into the buffer (`DMA_BUF_IOCTL_IMPORT_SYNC_FILE`,
  write) and sends `ready` at once; where the import fails, it waits as before. The installed
  Sunshine (`2026.1210.14002`, a tag gone upstream) has no such wait, so both ship together.
- `0004` applies to `v2026.1214.917` with context fuzz in one hunk; refreshed. The rest of the
  series applies as it stands.
- The M2 Plus, `sunshine` `2026.1214.917` from the refreshed series, our wlroots unchanged: 20.03 a
  second, 0 older, 0 torn, host latency 28.9 ms. Two earlier runs read 0.0 new pictures: `swayidle`
  had locked the desktop 34 min before (two `swaylock`, grey `202020`), and the stream showed the
  lock. `stream.py` now reports `order` untested while `swaylock` runs.
- With the fence-importing `0010`: `copy` to `ready` fell from 24 to about 8 ms, but `ready` to the
  next `capture_output` grew to about 32 ms: Sunshine's `finish_acquire` waits out the same fence,
  and the frame is encoded and paced before the next request. Still 20.0 and 20.06 a second, whole
  and in order; host latency 59 ms against 29. The wait moved into Sunshine, and alone it costs 30
  ms of latency. Both are on the box for the Sunshine half (old binaries in `/var/tmp/rollback`).
- The Sunshine half: ask for the next frame at `ready`, before this one's fence. Not inside
  `acquire_frame`: the request's `copy` is sent only by dispatching events, and a `ready` arriving
  in that dispatch destroys `current_frame` before its fds reach the encoder. In order: the VA
  snapshot moves the readied frame's fds into its image, then asks for the next and dispatches until
  its `copy` is sent, then waits on the moved fds' fence.
- `0006` (ask for the next frame at `ready`, before its fence): `ready` to `capture_output` 0.2 ms,
  but `copy` to `ready` grew to about 41 ms; still 20 a second, 58 ms host latency.
- `display.py` on the box, no session: `writeback-stream` 59.4 jobs a second at 60 Hz, so the
  kernel's writeback keeps up.
- A tracefs trace of a stream (`sys_enter_ioctl` and `sys_exit_ioctl` for labwc, the vblank events,
  the GPU scheduler, `sendmsg` and `recvmsg` for labwc and every Sunshine thread): labwc commits on
  every refresh and runs no GPU job. Each capture: `AddFB2` and a test commit as the copy comes in,
  the next frame event's commit, and its framebuffer closed (`CLOSEFB`, `EINVAL` on 6.1, then
  `RmFB`) about 2 ms later, as its `ready` releases it. Sunshine's capture thread receives `ready`,
  sends `capture_output`, then `params.create`, and receives `created` within 7 ms. Its `copy`
  leaves only 24 ms later, just after the next vblank: it is asked from the `created` handler, and
  libwayland holds it until the next dispatch flushes. `0006` now flushes once the copy is asked.
- With the flush: Moonlight receives 38.25 and 38.37 frames a second, every picture whole and in
  order, but 19.2 and 20.8 new pictures a second; host latency 73 ms. mpv decodes 60 (901 in 15 s,
  none dropped), and the video plane's framebuffer changes 60.0 times a second during the stream
  (60.2 without), read from `dri/0/state` 850 times a second. Sunshine logs no fence drops or
  timeouts. So about half the frames Moonlight receives repeat a picture, between the writeback and
  the encoder. `0004` imports each capture as a new VA surface; whether our VA driver or MPP maps a
  fresh dma-buf onto an old import is next, then whether consecutive captures differ.
- Correction: nothing repeats. Of 1182 recorded frames only about 420 had rows that agree; at 38
  frames a second most of Moonlight's pictures are seen only mid-update, and `order` read its rate
  from agreeing frames alone. Distinct numbers in any row: 760 in 19.7 s, 38.6 a second, as
  Moonlight's 38.2. `order` now counts, in each frame, the numbers the frame before lacked: 38.1 and
  36.7 new pictures a second, 0 older, 0 torn. The 73 ms host latency starts at `ready`, now the
  commit, a refresh or two before the pixels: part of the rise against 29 ms is the moved start.
- A trace of this build: every other capture loses a refresh. A capture committed just after a
  vblank is latched at the next and written over the refresh after, so its fence signals two vblanks
  after the commit. Sunshine's capture thread waited on it after asking ahead, so the next capture's
  `ready`, sent at the following commit, sat unread until then. `0006` now leaves the wait to the
  encoder: `encode_in_place` polls the capture's dma-buf before importing it, and refuses one not
  written within a second.
- With `0006`'s encoder-side wait: captures come every refresh (a trace: `ready` after each vblank's
  commit), but Moonlight receives 27.3 and 26.8 a second, host latency 59 ms. The encoder takes
  2256x1504, the screen's size, and HEVC at 3.4 MP a frame keeps it below 60; the 38 before was that
  ceiling with half the captures lost.
- `0004` now streams the screen fitted into the client's size, shape kept, never larger: 1616x1080
  for 1920x1080. The writeback refused it
  (`The display's writeback refused the NV12 capture; capturing in RGB`), and the GPU copy gave 12.5
  a second, host latency 150 ms: the RK3528's writeback scales any width but only full or half
  height (rk35xx worklog, 2026-12-10). Next: the capture tries the fitted size, then half the
  screen, before RGB, at setup, since the encoder is made at the capture's size before the first
  frame.
- `0004` tries the fitted size, then half the screen fitted, then the screen's own: on the M2 Plus
  `Capturing NV12 at 1120x752 through the display's writeback`. Moonlight 35.2 and 33.9 a second,
  host latency 41 ms, 0 older, 0 torn. A trace: one copy each refresh, so captures come at 60; the
  encoder took the newest capture each time and waited out its writeback, about 28 ms a frame.
  `0006` now holds each capture and hands out the one before, written by the next answer; the
  encoder-side poll is dropped.
- With the held capture: Moonlight 59.9 and 59.3 a second, new pictures 57.1 and 58.8, 0 older, 0
  torn, host latency 41 ms, at 1120x752 by writeback. All of `stream.py`: `desktop`, `encoder`,
  `order` and `output-off` pass; `output-off` now refuses at once, the size trial finding no frame
  with the screen off.
- Chromium 4K60 on the M2 Plus, 6.1.172, 8 h 47 min since boot, the stream tests before it:
  `browser.py run --browsers chromium --only 4k60`, all 30 pass. H.264, HEVC and VP9, file and MSE,
  full, 160 px, overlay, full screen and page: 59.6 to 60.0 on screen, 59.9 to 60.2 decoded, at most
  0.4 dropped a second, `VaapiVideoDecoder`, clock 1.00x; the page's `requestVideoFrameCallback`
  46.3 to 53.0. A good boot, as the todo's; the bad boots not seen.

## 2026-12-14 — the cursor stall: a commit waits for the client's rendering

- The M2 Plus on 6.1.172, after a session restart: idle 2366 commits in 20 s, longest gap 19 ms;
  `refract` full screen 190 and 186 commits, 92 gaps over 50 ms, longest 1421 and 1416 ms. The bad
  state, two runs in a row. (`cursorgap.py` read 0 commits until tracing was on again: a trace of
  mine had left `tracing_on` at 0.)
- Traced: labwc's atomic commit, the vblank events and Lima's jobs. At the longest gap of a 6 s run
  (236 ms): labwc commits at 0, Lima's fragment job for `refract`'s frame runs 113 ms and ends at
  196, and the flip is delivered at 208, the next vblank. labwc commits next at 236. The commit had
  carried `refract`'s buffer onto its plane before its rendering ended, and the kernel held the flip
  for its fence; labwc waits for each flip, so the cursor waits too.
- wlroots waits for a client's fence only with explicit sync (`linux-drm-syncobj`, 0.18 to master);
  an implicitly synced dmabuf is applied at its commit. `0011`: a committed dmabuf whose rendering
  is pending (its read sync file, `DMA_BUF_IOCTL_EXPORT_SYNC_FILE`, not yet signalled) locks the
  surface's state until it signals, as syncobj's acquire point does.
- `0011` measured, a session restart before each run: with it 186, 186, 186 commits, 92 gaps,
  longest 1594, 1558, 1614 ms; without it 184, 184, 186, 91 to 92 gaps, longest 1416 to 1420 ms. No
  change: dropped.
- The planes and the jobs' submitters, in a stalled run: `Esmart0` glmark2's 3008x2004 buffer,
  `Cluster0` the composited layer, the same fb 50 ms apart, `Esmart2` (the cursor plane) no fb;
  `drm_sched_job` 23494 from glmark2 and 4 from labwc. glmark2 hides the pointer over its surface,
  so labwc has no cursor to move and commits only for `refract`'s frames, 5 to 6 a second: the
  "stall" is the measurement. The flip at 208 ms in the trace above was the frame carrying
  `refract`'s buffer, not a cursor waiting.
- Reliability, the M2 Plus, 60 fps build: a 300 s stream received 59.61, new pictures 57.3, 17731
  frames, 0 older, 0 torn, host latency 41.2 ms, network drop 0.71 %, 103 keyframe waits (21
  Sunshine keyframe requests, over Wi-Fi). Four 15 s streams after it: 59.29 to 59.64. Sunshine one
  PID throughout. Its log's five `Error: [wlgrab] No monitor to capture` are each run's `output-off`
  check, the refusal it asks for; my filter had hidden that check's lines.

## 2026-12-14 — Chromium's call on the M2 Plus

- `browser.py run --browsers chromium --only call`, three runs: received (presented, by
  `requestVideoFrameCallback`'s `presentedFrames`) 29.2, 25.8, 29.2 a second; decoded 29.8 to 30.0,
  dropped 0, `VaapiVideoDecoder`, sent 29.9 to 30.1 by `VaapiVideoEncodeAccelerator`. The middle run
  fails the 28.5 line.
- During a call (`top -H`): the renderer's main thread 51 %, `Media` 27 %, `VizCompositor` 13 %, the
  CPU at 2016 MHz, half idle. With the GPU's governor at `performance` (800 MHz): 29.1, 29.6, 28.0;
  restored to `simple_ondemand` after. Not the GPU's clock, not a saturated thread.
- Guess, unshown: frames decoded unevenly, two in one refresh, the first never presented.
- `browser.py`'s call reports the decoded frames' spacing (inbound `totalInterFrameDelay` and its
  square over the window). Four runs: presented 29.2, 24.9, 29.1, 29.2; decoded 30.0, 29.7, 29.9,
  30.0; spacing 33.5 ± 12.0, 33.6 ± 14.7, 33.6 ± 13.8, 33.6 ± 11.0 ms. Frames often come under a
  refresh apart, so one of a pair is never shown: the usual 0.8 a second short. The source is a
  canvas painted at 60 and captured at 30, its frames on 60 Hz steps. The dip to 24.9 has no wider
  spread than the passes: another cause, open.
- Planes mid-call, four runs: presented 28.6, 28.4, 29.8, 28.2. In the 29.8 run the remote video was
  on `Cluster0` as the decoder's own `YU08` 640x360; in the others on `Esmart0` as an `NV12` copy at
  960x540 or 1280x720. A lead, four runs.

## 2026-12-14 — Sunshine on the M20 and the H313

- Both boxes free by tvbian-kernel's and tvbian-packaging's word. Installed our libwlroots (the
  boxes had other `0~local` builds, md5 differing) and Sunshine; `sunshine.conf` as
  `docs/sunshine.md` has it; the synthetic 2256x1504 EDID forced on each HDMI (both disconnected);
  the M20's composite output (`Unknown-1`, 720x576) turned off with `wlr-randr`.
- Pairing unattended: `moonlight pair <host> --pin <pin>` on the Mac, then Sunshine's `GET /api/pin`
  for the pending request's `pairing_id` and `POST /api/pin` with it and the PIN. Stale requests
  from an earlier try get the PIN instead (`Incorrect PIN`): cancel every pending one first
  (`DELETE /api/pin`). The H313 has no `curl`; the box's Python makes the calls.
- The H313 (H616, Mali-G31 on panfrost, 7.3.8): Sunshine crashed at start trying VA-API, a jump to
  address 0 after `Using level 4.2`. Frame 1's call: `mov w0, #0x8d40` (`GL_FRAMEBUFFER`), the
  attachment counted up, `blr x4`: `ctx.FramebufferTexture` (`graphics.h:201`), null because
  panfrost gives OpenGL 3.1 and glFramebufferTexture is core from 3.2. Our FFmpeg's `h264_vaapi`
  encodes every size on the box, so not the driver. `sunshine/0007` attaches with
  glFramebufferTexture2D where glFramebufferTexture is missing: Sunshine starts, finds `h264_vaapi`.
- The H313 streams: `Capturing NV12 at 1616x1080 through the display's writeback`, H.264 by VA,
  27.96 a second, host latency 96.6 ms, 0 older, 0 torn; `output-off` passes. Moonlight at 1280x720:
  1072x720, 30.09 a second, 73 ms. The encoder alone (`color` source, 600 frames): 60.3 a second at
  1616x1080, 115.8 at 1120x752; mpv shows the clip at 60 (602 in 10 s). The cap is the H616's
  writeback, two frames a capture (allwinner todo, `0834`).
- The M20 (7.3.7, Mali-450): no writeback, so the GPU copy; Moonlight shows black, HEVC by VA at
  10.4 to 11.4 a second, host latency 136 ms; with `encoder=software` (a runtime drop-in sorted
  after `tvb-va-driver.conf`) black too, libx264 at 3.8. `grim` reads the desktop right. A todo.

## 2026-12-14 — Chromium on the H313, and a session the greeter took

- `browser.py --browsers chromium --only 4k60` on the H313: every case 0.2 on screen, page 0 fps,
  while VA decoded 59 to 60 a second; 1080p60 the same. A fresh session, with our libwlroots or the
  box's own, showed 1080p60 at 52.
- The cause was the test setup: the session ran from greetd's `initial_session` (a scratch config),
  and `display.py --only writeback_stream` stopped and restarted greetd. The autologin session
  survived, the greeter's own labwc started beside it and took the screen; `display.py` itself could
  not take DRM master (`errno 13`) and left its HDR10/HLG EDID on HDMI. Reproduced by running
  `display.py` again; switching HDMI off and on with `wlr-randr` did not reproduce it. A box running
  sessions through the greeter ends them with greetd.
- Writing `detect` to a forced connector's `status` un-forces it; `on` again forces it.
- `browser.py --browsers chromium --only 4k60` on the H313 in a clean session, 7.3.8: HEVC 23 to 49
  on screen of 53 to 60 decoded; VP9 28 to 52 of 60; H.264 decodes 25 to 32 a second, played at 0.25
  to 0.62x, 5 to 17 on screen. Every case fails; 160 px and full the best, page the worst.

## 2026-12-14 — the H313's writeback each frame, and Sunshine still at half

- `linux/tvbian/allwinner/0836`, the next capture's addresses in the writeback's other group and its
  START written while one runs: `display.py` on 7.3.8, `writeback_stream` 59.8 a second,
  `writeback_order` 120 whole as shown, 0 torn; every other writeback check passes. The checks now
  allow a quarter frame past the flip for a capture's fence: the H616's interrupt follows the vblank
  by 0.44 ms.
- Sunshine on it: 27.05 a second, `stream.order` 25.8 new pictures a second. Traced: labwc commits
  each frame (`0x300` test, `0x201` commit, 121 each in 2 s), but carries a writeback on 28 a
  second; Sunshine's copy request comes 24 to 30 ms after the capture before it signals, after the
  next commit has gone. `wait_for_next_request` paces each snapshot, which asks for one frame and
  waits for the one before: two refreshes a lap where the capture lands a frame after its commit.
- The H.264 encoder on 60 decoded frames of the stream clip at 1616x1080, uploaded by the CPU: 50.6
  a second; not the limit.
- `sunshine/0006` now holds two captures, the oldest handed out.
- Two captures held, the oldest handed out: 27.47 a second, `stream.order` 7 older than the one
  before; taken back out of `0006`. `0836` passes every writeback check on 6.18.67 too, 59.7 a
  second.

### 2026-12-14: the H313's stream at 27

- Two captures held in wlgrab `0006`, the oldest handed out: 27.47 a second, `stream.order` 7 older
  than the one before. Asking for the next capture at once instead of a frame's pacing after: 27.4,
  then 26.9 after a fresh session. Both taken back out.
- `0836` passes every `display.py` writeback check on 6.18.67, 59.7 a second; committed.
- The video engine sets the rate. On the box, H.264 VA at 1616x1080 from `testsrc2`: 49 a second
  alone, 32 while `mpv --hwdec=v4l2request` decodes the stream clip; `testsrc2` alone 74.
- After `stream.py`'s output-off step, the next stream on 6.18.67 with `0836` stands still: 0.0 new
  pictures, 18.7 received, and labwc makes no commit for a traced second. mpv plays when started
  alone. Reproduced from a fresh session: first run 26.9, second 0.0.
- On 6.18.66 without `0836`: two cedrus timeouts during the first stream and Sunshine aborted
  (`status=6/ABRT`); the next stream had no picture within 30 s. Decode and encode together without
  Sunshine for 40 s: no timeout.
- Cedrus traced with `function` on `cedrus_*` while mpv shows the clip and VA encodes: both timeouts
  were an H.264 decode triggered 0.4 to 0.6 ms after an encode's finish interrupt, 2 in about 3000
  encode-to-decode switches, none decode-to-decode. The watchdog's engine and IOMMU reset recovers;
  the next job finishes 6 ms later.
- An experiment kernel built from a conf named `sunxi64-exp` got no `aic8800` module:
  `modules/*.conf` lists the configs it builds for by name. The H313 is on Wi-Fi only (eth0 no
  carrier), so the kexec'd kernel looked hung three times; its on-disk journal (with
  `tvb-journal-ram` masked) shows it ran. Power cycled on the strip's port 5 each time.
- Experiment 1, on 6.18.68 with all its modules: the decoder read `VE_RESET`'s `SYNC_IDLE` and
  `CACHE_SYNC_IDLE` before switching modes. Idle at all 8488 decodes, and a timeout came anyway: not
  an engine still writing. Experiment 2: the decoder pulses its own reset when it finds `VE_MODE`
  still in encoder mode.
- Experiment 2 (decoder reset when `VE_MODE` still has `ENC_ENABLE`): reset at each of 4388 and 7371
  encode-to-decode switches; still two timeouts in 900 s, again a decode right after an encode. Not
  enough.
- The vendor's side: the BSP's `cedar_ve.c` locks decode, encode and the shared registers at `0x00`
  and `0x04` separately; libcedarc's VE layer ships only as `libVE.so`. The open CedarX `ve.c`
  (`allwinner-zh/media-codec`) resets the whole engine, the CRU reset by `IOCTL_RESET_VE`, for both
  `VeResetDecoder` and `VeResetEncoder`. Experiment 3: that reset at an encode-to-decode switch.
- Experiment 3 (the whole engine's CRU reset when `VE_MODE` still has `ENC_ENABLE`): no timeout in
  two 300 s runs, 7354 and 7392 resets. The clip decoded by `-hwaccel v4l2request` during a VA
  encode: all 1800 frame MD5s identical to a decode alone, three runs. The encode beside mpv stays
  at 25 a second. Kept as `linux/tvbian/allwinner/0837`.
- `0837` committed after the same test on 6.18.68 and 7.3.9: no timeout in 300 s, every frame MD5
  identical. Sunshine on 7.3.9 with `0837`, two `stream.py` runs: 26.9 and 28.5 new pictures a
  second, the second run after the output-off step no longer frozen, no cedrus timeout. The freeze
  was the cedrus hang.

## 2026-12-14 — Chromium's 4K60 on the H313

- `browser.py --only "(hevc|vp9)-4k60"` on 7.3.9 with `0837`: VP9 4K60 decoded at 59 to 60 a second
  in every layout, on screen 27.9 (page) to 51.4 (MSE 160 px), 13 to 32 dropped a second.
- `top -H` during VP9 4K60: 14 % idle, the CPU at its top 1344 MHz most of the time (stock's ladder
  stops there too); the GPU at 504 of 600 MHz. VizCompositor 39 %, Media 38 %, the renderer 31 %,
  labwc 28 %.
- Chromium offers the video as NV12 on a subsurface (24 `create_immed` NV12 in `WAYLAND_DEBUG`), and
  labwc puts it on `plane-0` as `YU08` 3840x2160 at 2256x1269: the overlay path works.
- `perf record -a -g` over 8 s: chromium 46 %, the kernel 39 %; by thread the main thread 16 %, the
  decode thread 16 %, Media 12 %, Viz 10 %, IPC 10 %, labwc 9 %. No hot spot: `memcpy` 2.3 % in all,
  about 1.5 ms a frame, not a picture's copy; the kernel's share is context switches, socket sends
  and V4L2 request ioctls. Chromium's per-frame work across its processes fills four A53s.
- H.264 4K60 decodes at 25 to 32: the H616 is specified for H.264 to 4K30.

## 2026-12-14 — Sunshine's black stream on the M20

- 7.3.7, HDMI forced on, Sunshine 2026.1214.917: `stream.py` received 11.1 a second, 0.0 new
  pictures. Sunshine has no OpenGL 3 context on `lima` and takes our OpenGL 2.1 path, HEVC by VA.
- `WAYLAND_DEBUG=client` on Sunshine: labwc offers XRGB8888 (`875713112`) 2256x1504 by dmabuf;
  Sunshine's buffer is linear, pitch 9024; 74 `copy` requests in 6 s, each answered `ready`, none
  `failed`. labwc's own framebuffers are linear XR24 too.
- labwc's log goes to `tty7`. A scratch session script under `/run` never started: `/run` is
  `noexec`, so greetd's `initial_session` failed until its start limit. Next: the script run by
  `sh`, labwc `-d` into a file, to see whether the copy or Sunshine's import reads black.
- With the session script run by `sh` and `labwc -d` logging: no error during the stream; labwc
  enables and disables direct scan-out each frame, mpv's VA picture on the primary plane.
- `grim` while mpv plays the clip full screen: by VA all black (average 0 of 255), in software 104,
  the desktop alone 51. A window of the clip: in software its red, green and white bars; by VA
  black. The planes during the window: only `meson_primary_plane` (XR24); `kmsgrab` of it shows the
  window black on the screen itself. labwc composites the VA surface with `lima`, and it comes out
  black; Sunshine's stream is that copy. The VA driver's todo "`meson-gxl` exported surfaces
  composited show the picture" covers it.
- Not `lima` alone: on the M2 Plus (6.1.172, `lima` too) a windowed VA mpv and a software one both
  show the clip in `grim`'s copy, the GPU sampling the NV12 picture. The M20's black is its export:
  a system-heap surface the CPU fills, synced around the copy (`copy_picture_to_backing`).
- The M2 Plus's session was locked (`swaylock` from idle): restarted, as the rule says.
- Unconfirmed: the M20 boot I tested on (20:34 to 20:53 UTC, 7.3.7 entered by kexec from 7.3.9)
  logged 2,777 meson-vdec "Firmware load fail (DMA hang?)" errors, by the kernel session's count.
  The black VA window may have been a failed decode, not a black composite. To repeat on a clean
  boot: the M20's decoder log empty of firmware failures, a VA frame's bytes read back
  (`hwdownload`), then the window by `grim`.
- Repeated on a clean boot (7.3.7 through U-Boot, 0 firmware failures before and after): 30 VA
  frames read back by `hwdownload` average luma 119, the clip's picture; the windowed VA mpv is
  black in `grim`, the software one shows the bars. The decode is right; its composite is black.
  Confirmed.
- Not the composite. On the clean boot, windowed mpv: software 100 (average luma of the window),
  `vaapi-copy` with `--vo=gpu` 12, `vaapi-copy` and `vaapi` with `dmabuf-wayland` 12. `vaapi-copy`
  draws a CPU copy as a plain texture, so the frames themselves are black.
- `mpv --vo=null --hwdec=vaapi-copy` headless: 55 surfaces "decoded with errors" in 20 s, whether
  `--untimed`, `--no-audio`, one thread or no extra frames, on `/dev/dri/va` too. ffmpeg on the same
  device, as `art`, paced by `-re` or holding 8 extra frames: 600 frames, luma equal to software's.
- `strace` of mpv: 4 packets queued, then a wait on the first surface; nothing comes out for about
  30 ms, the m2m backend drains (`VIDIOC_DECODER_CMD`) and reopens: 11 pictures from 38 packets in
  12 s. ffmpeg: 271 from 279, one drain, at the end. mpv decodes and downloads in one thread;
  ffmpeg's decoder runs in its own and keeps feeding. The clip: H.264 High, `has_b_frames=2`.

## 2026-12-14 — Sunshine's abort on an encoder error, `0008`

- Reproduced on the H313's 6.18.66, mpv by VA beside a stream: a cedrus timeout at 156.8 s, "Failed
  to end picture encode issue: 24", and 8.6 s later `SIGABRT` in `session::video`.
- Symbols from a rebuild with `TVB_BUILD_DEBUG=1`, its build id equal to the crashed binary's: the
  abort is in FFmpeg's `hw_base_encode_pick_next`, from `avcodec_send_frame(nullptr)` in
  `~avcodec_encode_session_t`: the failed session's encoder flushed. Sunshine's capture loop starts
  a new session after a failed encode; only the flush killed it.
- `0008`: a session whose encode failed is not flushed.
- Test on the H313's 6.18.68-1, one `vaEndPicture` failed on purpose by an `LD_PRELOAD` shim (the
  900th, code 24): the old binary aborted and restarted; with `0008` the same pid, "Could not encode
  video packet", one rebuild, the stream on at 28.75 a second.
- Found on the way, after the baseline reset reinstalled `tvb-va-driver`: `/dev/dma_heap/system`
  stayed `root` 0600, its udev rule not applied until a boot. The VA driver fell back to a `memfd`
  for exported surfaces; lima refused it ("Couldn't import YUV target: 00003003"), panfrost crashed
  on it (`panfrost_bo_import`, `pan_bo.c:494`, no GEM handle). `udevadm trigger` fixed both.
- On the H313's 6.18.68-1 the stream shows no new pictures (`stream.order` 0.0 a second) while mpv's
  VA picture is right in `grim`. Whether 6.18.68-1 carries `0836` is open.
- The M20 on its baseline, 6.18.68-1 by a cold boot through U-Boot, with local Mesa, wlroots, labwc,
  tvb-desktop, `tvb-va-driver` and Sunshine with `0008`: mpv `vaapi-copy` decodes the clip's 240
  frames in 4.8 s, none damaged, no drain. The 7.3.7 stall was that kernel's. The stream: HEVC by
  VA, 8.7 received a second, 5.0 new pictures: no longer black, slow.
- `tvb-va-driver`'s postinst now triggers `dma_heap` with `drm`: installed on the M20, the heap went
  from `root` 0600 to `video` 0660 without a reboot.

## 2026-12-14 — the H313's stream showed no new pictures

- On 6.18.68-1 (cold boot), local Mesa, wlroots, labwc, `tvb-desktop` and Sunshine with `0008`:
  Moonlight received 28 pictures a second, all the desktop's flat gray, while mpv played the stream
  check's clip full screen. `grim` showed the clip.
- Ruled out: the kernel's writeback (`display.py`: every format and scale right); the screencopy
  path (gdb in labwc: each copy takes the writeback, its fence, its done, no failure); the VA driver
  (a `DMA_BUF_SYNC` around the encoder's input copy, and reverting `b3b12f5`: still 0.0).
- The plane state while mpv played: the clip on plane 0 (NV12, zpos 0) under the XR24 primary (zpos
  1). labwc had asked for the layer over the output (`underlay 0`); libliftoff's log put it on plane
  33 at zpos 2 against the composition's 0, yet no zpos was written.
- The box ran Debian's `libliftoff0 0.5.0-1.1`: the baseline reset had purged ours, and my reinstall
  of the held desktop stack missed it. Ours installed: the video plane at zpos 1 over the primary's
  0, and the stream at 27.5 new pictures a second.

## 2026-12-14 — the H313's stream copied each frame on the CPU

- On 6.18.68-1, local wlroots, labwc, libliftoff, `tvb-va-driver` and Sunshine: `strace` on Sunshine
  showed every encoder input queued with length 2,626,000, the cedrus encoder's own buffer.
  Sunshine's NV12 buffer at 1616x1080 is 2,617,920, short of the encoder's `sizeimage`, so the VA
  driver copied each capture into its own buffer on the CPU.
- `0004` now sizes the buffer to whole 16-row macroblocks, 2,637,824: every input queued directly.
  Received 35.3, 37.0 and 38.0 a second against 26.6 to 27.5; host latency 66 to 69 ms against 118.
- A wait in the VA driver on the buffer's write fence before the direct queue made no difference:
  older frames 0, 1, 3 with it and 1, 1, 0 without, none torn, in 591 each. Dropped.
- Streams then turned black after the first one each time. The stream check's output-off probe
  cycles HDMI; after it, Sunshine asked for 3 captures and got 1, labwc logged one
  `Atomic commit failed: Device or resource busy` a stream (its log is on tty7, read from
  `/dev/vcs7`). Without the probe, 3 of 3 streams stayed live. A todo on the desktop page.
- labwc exited once, 20 s after a gdb with breakpoints in it detached on its timeout: no core, no
  log line. Not repeated; gdb stays off a live compositor.

## 2026-12-14 — a stream's black showed grey in Moonlight

- Moonlight on the Mac showed the H313's black as RGB 28, its own letterbox 0. The capture is Y 16
  (writeback, limited range). Sunshine labelled the stream with the client's request, full range.
- First fix: Sunshine `0004` labels the writeback's real range, limited. The stream then said "Color
  range: MPEG", and black was still 28.
- Moonlight's Vulkan renderer (`plvk.cpp`, `mapAvFrameToPlacebo`) forces full range on every frame.
  Turning off HDR, then 4:4:4, left it on Vulkan, still 28: the stream's label cannot help.
- Mainline has no writeback range choice: `malidp_mw.c` writes BT.709 limited only; elsewhere a
  streamer converts RGB itself, with the client's range (Sunshine's `sws_t::apply_colorspace`).
- Fix: `linux-sunxi` `0839` gives the writeback connector `Broadcast RGB`; `Full` writes full-range
  YCbCr. wlroots `0010` asks for `Full`, Sunshine `0004` labels the stream full. On the H313
  (6.18.68 with `0831`, `0838`, `0839`, kexec from the installed kernel): black 0, white white.
- `display.py`'s `writeback-range`: Y' 16 and 235 at Automatic and Limited, 0 and 255 at Full. Its
  other captures ask for Automatic, as a stream leaves the setting at Full.
- `video.py`'s encode check read FFmpeg's summary, which shows a stream without a VUI as limited; it
  reads the header now, and the encode asks for limited BT.709 on the test picture. MPP declares it
  once asked; asked nothing it writes no range, as FFmpeg's own VA encoder.

## 2026-12-15 — the RK3528's writeback range

- The vendor driver turns the writeback's RGB to YCbCr on with `WB_CTRL` bit 5 alone; only the
  RK3572 gets coefficients. Neither driver, nor mainline's header, names bit 6 or bits 9 to 18.
- Probe kernel (not kept): a `rockchipdrm` parameter ORed into `WB_CTRL` on every capture, the M2
  Plus on 6.1.172 by kexec, black and white captured in NV12 by `display.py`'s code. Bits 6 and 9 to
  15: Y' 16 and 235, as without. Bits 16 to 18: nothing written. No range bit found.
- Sunshine `0004` labels full range only where the writeback connector has `Broadcast RGB`: the H313
  streams full (black 0 in Moonlight), the M2 Plus's connector has none, so limited.

## 2026-12-15 — the M20's black streams

- Reproduced on 6.18.68-1, labwc at 2256x1504 (test EDID): 4 of 8 streams black, 0 new pictures.
- Not capture: Sunshine's screencopy buffer held opaque black (mean byte 63.8), and `grim` read
  black from the screen in the same streams, about 128 in the live ones. Only the primary plane in
  use. The todo's earlier "`grim` showed the clip" was wrong.
- Not Sunshine: mpv opened during a plain FFmpeg VA encode shows black, 5 of 6 runs; opened alone, 8
  of 8 live; with `--hwdec=no` beside an encode, 5 of 5 live.
- Headless VA and V4L2 decodes during an encode read back right (luma 122.1, as software).
- ftrace of `meson_vdec`: in a black run the decoder is stopped and restarted mid-play (one
  `vdec_stop_streaming`, a second `vdec_start_decoder`); alone, neither. That is the VA driver's
  `m2m_sync` drain: quiet past `quiet_ms` (20 ms at 1080p), it drains and reopens the session, and
  the sync that gets nothing paints the surface black (`surface_give_up`).
- Job time, job start to `dst_buf_done`, 600 pictures of the 1080p60 clip: alone median 10.1 ms, max
  12.4; beside a VA HEVC encode median 11.0, p99 19.3, max 20.5. Decode speed 1.61x alone, 1.02x
  beside either encode.
- `VAAPI_HELD_PICTURES=decoded` still black: the drains repeat while the encode slows the decoder.
- `QUIET_MS` 60 (twice meson's slowest 1080p picture, 30 ms): mpv beside an HEVC encode live 5 of 5,
  6 of 6 streams live at 6.1 to 7.5 received a second, under Sunshine's verbose log.
- The VA suite on the M20 fails every H.264, MPEG-2, MPEG-4 and VC-1 decode and hung the box:
  `h264-high` 14.1 dB with HEAD's driver as with `QUIET_MS` 60, `meson-vdec` logging "unable to
  begin H.264 picture: -22". Passed on 2026-12-05; reported to the kernel session.

## 2026-12-15 — the M20's stream rate, live

- With the VA fixes (`ea4f6c9`, `f8d6709`), stock `meson_vdec`, 3 streams: 8.8 to 10.2 received a
  second, 4.5 to 5.0 new pictures, host latency 253 to 262 ms, all live.
- Display flips (`drm_vblank_event_delivered`, 5 s): idle 0, mpv alone 30 a second, mpv while
  streamed 11.
- GPU devfreq while streamed: 285 to 500 MHz under `simple_ondemand`; `performance` (744 MHz) gave
  11 to 12 flips and 4.5 new pictures, the same.
- Sunshine 105 % of a core: `session::video` 21 %, `video::capture` 20 %, audio 15 %; mpv 72 %,
  PipeWire 48 %. `perf`: no hot symbol over 6 % (`__pi_clear_page` in `video::capture`).

## 2026-12-15 — the H313's stream after an output cycle

- H313 on 6.18.68 with `0831`, `0838`, `0839` by kexec, the session up.
  `wlr-randr --output HDMI-A-1 --off`, 2 s, `--on`, 3 s, then a 10 s stream: 17 of 18 live (23.5 to
  35.4 new pictures a second), one at 0.2; no "Atomic commit failed" and no "busy with a previous
  commit" in any.
- A first run came out `UNTESTED`: swayidle had locked the session (900 s idle), not the cycle.

## 2026-12-15 — MPEG-2 by VA wrong once labwc has run, on the M20

- 6.18.68-1, stock `meson_vdec`, VA driver `f8d6709`, `mpeg2.mpg` against software, lowest Y PSNR:
  cold boot 68.0; after `hevc_vaapi` and `h264_vaapi` encodes 68.0; HDMI forced on (EDID override),
  no session, 68.0; labwc started with Sunshine held off (a `ConditionPathExists` drop-in) 33.2.
- Wrong pictures: frames 0, 10 and 20 (the I pictures, and a B).
- Stays at 33.2 after labwc and Sunshine stop, after `wlr-randr --off`, and after
  `modprobe -r meson_vdec`; a reboot clears it. `h264-odd` stayed at 99 dB throughout.
- CMA free 500 MiB without labwc, 454 with; 16 CAPTURE buffers used either way.
- Split by labwc's environment, each from a cold boot, `mpeg2_v4l2m2m` before and after labwc:
  `WLR_RENDERER=pixman` 68.0 and 68.0; `WLR_DRM_NO_MODIFIERS=1` 68.0 then 33.2;
  `WLR_BACKENDS=headless` (GLES, no KMS) 68.0 then 33.2; default 68.0 then 33.2.

## 2026-12-15 — the M20's stream: buffers per frame, then the GPU's fill rate

- Memory bandwidth not probed; the owner notes the M20's DDR is about the RK3528's.
- lima's scheduler events (`drm_sched_job_run`/`done`), mpv full screen at 2256x1504: alone, labwc
  30 composites a second at 25.1 ms, the fragment pipe 75 % busy. Streamed: labwc 11 at 34.8 ms,
  Sunshine about 4 conversions, the pipe 44 % busy: the stages waiting on each other.
- mpv in a 640x360 window: labwc 59 flips at 8.8 ms, Sunshine still 8.1 received: Sunshine's side.
- `strace` on Sunshine's `video::capture`: 13 `LIMA_GEM_CREATE` in 4 s, 73 ms each, a new GBM buffer
  per frame; `session::video` frees each, `GEM_CLOSE` 32 ms. Upstream master does the same.
- Sunshine `0009` keeps the buffers: no `GEM_CREATE` in a stream; 11.0 to 11.4 received, 5.6 to 6.5
  new pictures (was 8.8 to 10.4 and 4.1 to 5.0), latency 229 to 241 ms.
- Asking for the next frame as one is handed out, as `0006` does for writeback: 10.8 to 11.4
  received, 5.5 to 6.2 new pictures, no change; dropped.
- With `0009` the fragment pipe is 98 % busy: labwc 16 jobs at 45.3 ms (composite and the copy into
  Sunshine's buffer), Sunshine 11 at 24.1 ms. Whether the GPU's clock or memory bounds it: not yet
  probed.
- H313 (writeback, NV12) after a fresh session, two streams each: `0008` 25.7 to 26.1 received, 113
  to 115 ms; `0009` 29.5 to 29.8, 91 to 92 ms; new pictures 20 to 24 both. Earlier the same box gave
  35 to 38 at 62 to 69 ms.
- GPU clock split, `min_freq` = `max_freq` pinned, two streams each: 285 MHz 9.8 to 9.9 received,
  5.0 new pictures, labwc's job 49.2 ms; 500 MHz 11.0 to 11.4, 5.5 to 5.8, 28.1 ms. Pinned at 744,
  `cur_freq` read 500 (10.9 to 11.0, 5.4 to 5.5). A 1.75x clock gives 12 to 14 % more: not the GPU's
  clock. What sets the pace: not yet probed.
- The 744 MHz pin repeated during a stream: `cur_freq` and the clock tree's `mali` 744 MHz
  throughout, the GPU's cooling device 0 of 6, 76 to 78 °C; 11.3 received, 6.4 new pictures. The
  earlier 500 reading did not reproduce; its cooling state was not read, so its cause is unknown.
- Who wakes whom, 4 s of `sched_switch`/`sched_waking` with interrupt and timer context: Sunshine's
  `video::capture` 0.12 s on the CPU, waits 2.97 s woken by `pp_bcast` (lima's fragment interrupt)
  and 0.79 s by labwc; `session::video` 0.84 s on the CPU, 2.23 s woken by `pp_bcast`; labwc 0.70 s
  on the CPU, waiting on Sunshine (1.74 s) and mpv (1.13 s). Both Sunshine threads wait on GPU jobs.
  Why a 1.75x clock barely helps (labwc's job 49 to 28 ms): not yet probed.

## 2026-12-15 — the H313's stream while the box plays VP9

- Sunshine sends H.264, HEVC, AV1, MPEG-2 or H.263+ (`src/video.h`), never VP9; `stream.py` plays an
  H.264 clip. The numbered clip re-encoded to VP9 (`libvpx-vp9`, 8 Mbit/s), mpv playing it instead.
- H313, 6.18.68-1, session just restarted, Sunshine `0009`, two streams each, alternating: VP9 40.9
  to 41.4 received, 37.0 to 39.1 new pictures, 54 ms; H.264 34.0 to 34.1, 26.3 to 31.5, 71 ms.
  Nothing older or torn, Sunshine never restarted, no abort in the journal.
- A first pass came out `UNTESTED`: swayidle had locked the hour-old session.

## 2026-12-15 — the H313's encoder during a stream; LibreELEC's Amlogic patches

- LibreELEC's `projects/Amlogic/patches/linux` (232 patches): no encoder, VDIN or GE2D. It carries a
  new stateless decoder, `amvdec` (MPEG-2, H.264, HEVC, VP9, VC-1, AV1; replaces staging
  `meson-vdec`), a G12+ deinterlacer, dw-hdmi deep colour and HDR, and a `videobuf2-dma-contig`
  dma-buf CPU-sync fix, which we carry only on `rk35xx-next2`.
- The H313's VA request backend asks for non-coherent CAPTURE buffers with cache hints (Cedrus
  `0813`), and `sunxi64` lacks that fix. Probed on 6.18.68-1: a VA decode read back through
  `hwdownload` matched software frame for frame, 300 of 300 in H.264 and in HEVC. No fault; nothing
  changed. The M20's `v4l2m2m` backend never asks for non-coherent buffers.
- `stream.py` with a private trace instance on `v4l2_qbuf`/`v4l2_dqbuf` (the `vb2_v4l2_*` events
  never fire here): Sunshine queued 28.4 encodes a second, qbuf to dqbuf 8.9 ms median, 18.8 p90, an
  encode in flight 33% of the window. mpv decoded at 59.8. The encoder idles two thirds of the time:
  the stream's limit is before it. The todo's "video engine is the limit" was wrong.
- Where the H313's stream waits (`waits.sh`, 4 s of a 27-a-second stream): Sunshine's encode thread
  waits 2.15 s on its capture thread and 1.11 s on Cedrus; the capture thread 1.69 s on the
  writeback's interrupt and 1.30 s on labwc. labwc is on the CPU 2.30 s of the 4, waits 0.85 s on
  the display's vblank.
- labwc's profile (`perf`, 999 Hz, 4 s): 57% kernel, flat. `drm_prime_fd_to_handle_ioctl` 9.1%,
  `drm_gem_close_ioctl` 4.7%, dma-buf map and unmap with cache clean and invalidate about 8%.
  `strace` for 2 s: 80 `PRIME_FD_TO_HANDLE`, 193 `GEM_CLOSE`; labwc holds 40 `videobuf2_dma_contig`
  dma-bufs of 6266880 bytes, mpv's Cedrus pictures. Each picture is imported anew each frame, its 6
  MB cleaned from the cache for the display. Which side drops the import (mpv's buffers or wlroots'
  cache) not yet read. DWARF call graphs gave no user frames.
- The imports' source, gdb on `drmPrimeFDToHandle` during a stream: `wlr_drm_connector_writeback`
  (wlroots `0010`) and linux-dmabuf's buffer creation. Sunshine `0004`'s NV12 path allocated a 6 MB
  DMA-heap buffer and a `wl_buffer` each frame; wlroots' caches were never the cause. Without a
  stream labwc imports nothing while mpv plays.
- Tried: the NV12 buffers pooled with `0009`'s RGB ones (a Sunshine `0010`). 40 s streams on
  6.18.68-1, imports 25 s in: `ADDFB` 22 and 19 in 2 s down to 2 and 1, imports 95 and 96 down to 18
  and 9; received 28.7 to 29.8. But 14 and 32 frames older than the one before, where `0009` gives
  3, and artifacts on screen: a reused NV12 buffer is written while the encoder still reads it, as
  the NV12 frame is encoded in place. Reverted; the box is back on `0009`. A pool needs to know when
  the encoder is done with a buffer, not only when the frame is dropped.
- The imports left after it are mpv creating buffers in its first seconds: `stream.py` starts mpv
  with the stream, and mpv keeps a buffer per VA surface, 30 at steady state.
- A screencopy client of my own, `research/writeback-capture-rate/wbcopy.c`, in place of patching
  Sunshine: NV12 captures into a new buffer each frame or a pool, frame numbers read back. On
  6.18.68-1 30.1 a second either way, labwc 25 to 31% of a core fresh and 19 to 24% pooled; labwc's
  flips 30 a second while it runs, 60 without. Two in flight: wlroots refuses the second, still
  30.1.
- 6.18.68-1 was built at 10:16 UTC on 2026-12-14, `linux/tvbian/allwinner/0836` committed at 15:24
  UTC: the released kernel lacks it. Kexec of the local sunxi64 build (17:04 today, `0836` and the
  kernel session's `0296`): 59.6 to 60.0 captures a second, labwc's flips at 60, every picture read
  back new and in order, one and two in flight. This is the H313's "earlier rate": my 35 to 38 came
  from a kexec'd kernel with `0836`.
- On that kernel two Sunshine `0009` streams: 26.2 and 36.1 received, 8.3 and 1.7 new pictures, 28
  and 6 older. Reading each picture one capture later without the fence wait stays right in
  `wbcopy`, so an early read is not yet shown. The box is back on 6.18.68-1.
- Same kernel again: `wbcopy` reading each picture the moment `ready` comes, fenced and unfenced,
  one and two in flight: every picture new and in order. 200 s with new buffers each frame: 2 to 5
  repeated with two in flight, none older. Sunshine `0009` streams: 36.1 received with 35.1 new,
  then 2.6 new with 9 older, then 35.4 and 35.5 new. With the two stale runs before, 3 of 6 stale,
  each one from its start to its end, the clean ones clean throughout: something set once per
  stream. A stale run's log not yet read. The encoder waits for the buffer's write fence
  (`encode.c`, `SYNC_PATIENCE_MS` 1000).
- 2026-12-16, H313 on the local sunxi64 build with `0836` again: 17 Sunshine `0009` streams, each
  log kept. 15 clean (34.4 to 36.7 new pictures a second, 0 older), run 10 0.0 new, run 17 17.7 new
  with 16 older. The logs of a clean and a stale run match line for line. Run 17's recording shows
  why: a terminal window covered Moonlight's for the whole run, and the order check read numbers
  from its text. The "stale streams" were the test, not Sunshine or the VA driver. `stream.py` now
  asks for the frontmost app at each poll and reports the order UNTESTED when another one was in
  front: of 3 runs after, 2 UNTESTED, 1 read 34.8 new, 0 older. The H313's remaining gap is the
  rate: 35 received a second against 60.
- 2026-12-16, H313 on the local build with `0836`, finding what holds a stream at 35 a second.
  During a 40 s stream: 17.6 % idle across 4 cores, labwc 61 % of a core, Sunshine's audio threads
  and PipeWire about 90 % together, for a clip without sound. `stream_audio = disabled` in
  `sunshine.conf`: 55.5 received, 57 % idle; but 12 to 19 new pictures a second. 379 writeback jobs
  in 10 s, 600 vblanks. A read sync (`DMA_BUF_SYNC_START`) around the VA driver's `copy_input`
  changed nothing (11.2, 13.0 new): reverted. A probe build reading the clip's number from each
  buffer the encoder takes: 892 encodes, 457 the same number as the one before, steps of 6 and 7
  between: the screen itself changed every sixth or seventh frame. mpv's `frame-drop-count` over its
  IPC socket: 450 drops in 10 s of that stream. Without Sunshine, 10 s each: `wbcopy` damage and
  plain copies, one and two in flight, 0 or 1 drops; FFmpeg's `testsrc2` at 55 a second without an
  encode 0, with `h264_vaapi` 112, at 35 a second 96. The decoder and the encoder share the H313's
  video engine.
- 2026-12-16, the H313's stream audio, released 6.18.68-1. `pw-top` mid-stream: Sunshine's sink at a
  128-frame quantum (2.7 ms), its error count up 75 in about 2 s; Sunshine's capture asks 240.
  `clock.min-quantum` 256 at runtime: 41.7 and 45.5 received against 40.5 and 41.8, errors 3 and 31.
  As `pulse.min.quantum = 256/48000` in `/usr/share/pipewire/pipewire-pulse.conf.d/`, `stream.py`'s
  new audio check: quantum 256 and 15 cycles missed in a 10 s stream; without it 128 and 192. perf,
  whole box, 8 s: 7 % idle; PipeWire's data loop 12.5 %, Sunshine's `audio::encode` 6.8 % and
  `stream::audioBr` 5.7 % (mostly the kernel's UDP send), `pipewire-pulse` 3.6 %. Opus at Sunshine's
  settings (48 kHz stereo, 5 ms, 512 kbit/s CBR, restricted low delay) in a standalone C test on the
  box: silence 5.9 % of a core at complexity 10, 4.6 % at 0.
- 2026-12-16, the H313 on 6.18.68-1: mpv's `frame-drop-count` playing the 1080p60 H.264 clip full
  screen, the box 99 % idle: 52 in each of three 7 s windows. The local build with `0836` and
  `0296`, by kexec, the same check: 0, 0, 0. Beside FFmpeg's `h264_vaapi` at 55 a second on
  6.18.68-1: 609 drops in 10 s at 1616x1080, 129 at 1280x720, 97 at 960x640; at 30 a second 336 at
  1616x1080, 93 at 960x640; at 15 a second 128; none, 73. Not comparable with the `0836` runs.
- 2026-12-16, the M2 Plus on 6.1.172, four `systemctl reboot`s,
  `browser.py run --browsers chromium --only '^h264-4k60'` after each: 40 of 40 pass, 59.8 to 60.2
  on screen, 60 decoded. With the eight good reboots before, 12 boots without the 12 to 18 fps boot:
  the item is closed. The box had been reset to the apt baseline on 2026-12-14, the held desktop
  stack purged. Local `chromium-gles2`, `tvb-desktop`, `tvb-va-driver`, `whitesur-theme`, labwc,
  wlroots and libliftoff over the released Mesa (`+tvb4`): every case `PIPELINE_ERROR_DECODE` or
  `DISCONNECTED`, Chromium's GPU process lost its context as `VaapiVideoDecoder` started; FFmpeg's
  VA decode of the same clip 94 fps. The local Mesa too, its held `0003` and `0004` (YUV and AFBC
  through GBM): 10 of 10 pass. Chromium's VA video on the Mali-450 needs that Mesa. The baseline
  restored after, the local packages purged.

## 2026-12-16 — Sunshine's abort under a playing video, not seen again

- The M2 Plus on 6.1.172, the held desktop stack and Sunshine 2026.1215 (`0008`, `0009`),
  `stream.py --seconds 600`: 600 s streamed while mpv played the 1080p60 clip, 59.99 received, 58.9
  new pictures a second, 35,462 frames in order, no rebuilds; Sunshine the same pid at the end,
  `coredumpctl list` empty. The abort of 2026-12-08, 70 s into a YouTube stream, did not recur in
  eight times that; `0008` removed the abort of a failed encode's flush. Item closed.
- The same run's audio check failed, quantum 128 and 142 missed cycles: the local `tvb-desktop`
  build predated `pipewire-pulse.conf`. Rebuilt and installed, 60 s: quantum 256, 0 cycles missed.

## 2026-12-16 — Chromium's 4K60 on the M2 Plus by codec

- 6.1.172, the held desktop stack, `browser.py --browsers chromium --only '^(hevc|vp9)-4k60$'`: HEVC
  4K60 59.8 to 60 on screen in all 10 cases, 60 decoded, at most 0.2 dropped a second.
- VP9 4K60 in the same run: `mse.fullscreen` failed, 43.9 on screen, 18.5 dropped; `full` 57.3, 2.6
  dropped; `160px` 59.9 on screen yet 15.5 dropped. Two runs of VP9 alone after: all 20 cases pass,
  58.1 to 60 on screen, at most 1.8 dropped (`mse.page`). After them `soc-thermal` 67 °C, the CPU's
  cap 2016 MHz, no thermal line in the kernel's log. Filed in `desktop.md`.
- `browser.py --only '^(h264|hevc|vp9)-4k60$'`, twice back to back: 59 of 60 cases pass, 58.8 to 60
  on screen; run 1's VP9 `mse.fullscreen` failed again, 54.7 on screen, 5.8 dropped, 60 decoded.
  `journalctl -k` holds no VOP2 underrun in the runs' time, only `stream.py`'s output-off check an
  hour before.
- `browser.py` with full screen alone, VP9 4K60, five runs with `--trace-startup`: `mse.fullscreen`
  58.0 to 59.5 on screen in four (0.7 to 3.2 dropped), 52.5 in the fifth (9.2 dropped, 59.9
  decoded). Its trace, read with a local wire-format reader (Chrome's track events carry incremental
  timestamps per packet sequence): `SkiaOutputSurfaceImplOnGpu::SwapBuffers` no gap past 33.3 ms;
  `VideoFrameSubmitter::SubmitFrame` 74.6 a second over 15.2 s, 46 gaps past 34 ms, 7 past 100 ms,
  the worst 0.6 to 1.4 s. The renderer stalls; the GPU process keeps time.
- The failing trace's slices paired by track: on the renderer's `Media` thread
  `MojoVideoDecoder::OnVideoFrameDecoded` past 34 ms 105 times, worst 140 ms; on
  `VideoFrameCompositor`, `VideoFrameSubmitter::OnBeginFrame` 175 times, worst 237 ms; no slice
  traced inside either. A passing VP9 4K60 full-screen file play, sampled over 8 s from
  `/proc/stat`: 39 % of the four cores busy.
- `mse.fullscreen` alone (a scratch `browser.py` with full screen only), 11 more rounds with a
  sampler of the renderer's `Media` and `VideoFrameCompo` threads every 10 ms: 53.3 on screen in
  one, 58.4 to 60 in the rest. In passing rounds both threads sleep in `futex_wait_queue` 63 to 74 %
  of samples, `R` 17 to 29 %. The failing round's samples were lost to a sampler that hung, and its
  `schedstat` read printed nothing. VP9 4K60 rounds today: 21, of which 4 failed (43.9, 54.7, 52.5,
  53.3 on screen), none of the last 9. Parked.

## 2026-12-16 — the M20's video off its plane: surfaces from the system heap

- 6.18.68-1, a 2256x1504 test EDID, `WLR_DRM_FORCE_LIBLIFTOFF=1` and
  `WLR_DRM_LIBLIFTOFF_TIMEOUT_MS=16` in `/etc/xdg/labwc/environment`, labwc run with `-d`: mpv's
  H.264 1080p60 (`dmabuf-wayland`) and Chromium's both composited, `meson_overlay_plane` at `fb=0`.
  The log: `drmPrimeFDToHandle failed: Invalid argument` four times, the video's layer
  `forced composition` with `FB_ID = 0`. libliftoff never saw a buffer to place.
- meson's display refuses that memory; since `b3b12f5` an exported m2m surface has its own memory
  from `/dev/dma_heap/system`.
- A probe build allocating from `/dev/dma_heap/default_cma_region`: first runs worse (15.3 on screen
  full size), as the node is root `0600` and the desktop user's surfaces failed. With the node
  opened to `video`: mpv's video on plane 40 as NV12, no import failure; Chromium full size 56.1,
  MSE full size 55.1, against 24.6 and 26.9 on the system heap.
- Wrong turn: truncating labwc's log with `: >` under a running labwc left it null-filled and its
  counts unreadable; each run since starts a fresh labwc.
- The candidate fix: the contiguous heap first, the system heap where it is absent or full, the udev
  rule opening both. Installed as a package on the M20: full 55.5, full screen 46.4, MSE full 53.0,
  MSE full screen 48.7 on screen, the video on the plane in every sampled second.
- `va_driver.py` with it: the M20 27 failures, wrong pictures (`h264-slices` 6.5 dB, `h264-refs`
  10.0 dB, GStreamer's `hevc-main` 9.2 dB, interlaced MPEG-2, MPEG-4 and VC-1, `mpv.export-order`),
  and FFmpeg's H.264 at 28.94 ms of CPU a frame against 7.46 on 2026-12-05; the H313 9 against 3
  with the driver from `HEAD` right after, 4 of the 6 more damage checks, 2 GStreamer's CPU a frame.
  Not committed; the patch kept in `build/pending/va-driver-contiguous-heap.patch`.
- Wrong turn: the M20's run with the driver from `HEAD` read as 0 failures, but it ended after three
  checks, `ssh: connect to host h96max-m20 port 22: Operation timed out`. tvbian-kernel's runs with
  `HEAD` and the released `meson_vdec` fail 20 to 22 (`h264-refs` 12.6 dB): the heap's share of the
  M20's failures is unmeasured.

## 2026-12-16 — the H313's Chromium 4K60 drop within a boot, not reproduced

- 6.18.68, local Mesa and `chromium-gles2`, `tvb-va-driver` from `HEAD`,
  `browser.py --only vp9-4k60` full screen: in the boot that had run the VA suite twice (once with
  the contiguous-heap build), been locked and had its session restarted, six rounds showed 24.6 to
  27.9 on screen against 35 to 42 earlier, decoding 55 to 60, the video on plane 33 as YU08.
- After a reboot: 40.5 to 41.7 in two rounds; eight rounds in a row 39.9 to 40.8 (MSE 40.8 to 42.5),
  the dma-buf count 5, `SUnreclaim` 48.1 to 48.9 MB, labwc 91 files, `CmaFree` 14.8 MB throughout.
- Then each suspect alone, three rounds after it: a session restart 40.1 to 41.4; a round under
  `perf record -a` 36.0 itself, 40.7 and 39.4 after; the VA suite with the desktop locked by it,
  then a session restart, 39.8 to 40.2. Nothing of the old session survived its restart.
- The suite that run: 7 failures against 3 earlier in the day, the same driver.

## 2026-12-16 — the H313's Chromium 4K60: where the CPU goes

- 6.18.68, local Mesa, `chromium-gles2` and `tvb-va-driver` from `HEAD`, VP9 4K60 full screen (36.7
  to 38.5 on screen in these runs).
- Wrong turn: profiles taken 14 to 16 s after Chromium or its GPU process appeared caught the next
  case's start: `do_lookup_x` and `_dl_relocate_object` (the loader), `do_exit`, GTK. Synced to the
  GPU process opening `/dev/video*`, past the 5 s warm-up, the loader is gone.
- In the measured window (`perf record -a -g -F 199`, 8 s): idle 2.8 %, Chromium's code 53.2 %, the
  kernel 35.6 %, labwc 8.5 %. Kernel inclusive: system calls 24.2 % (futex 5.6, ioctl 4.5, socket
  sends 4.2), scheduling 7.8 %. `finish_task_switch` and `_raw_spin_unlock_irqrestore` at the top
  are where interrupts come back on: the GIC-400 has no pseudo-NMI. Their callers spread across
  Chromium's threads.
- `perf stat -a`, 5 s: 81 page faults a second, 2,933 context switches, 383 migrations; only the
  timer interrupt above 100 a second (1,185).
- `strace -c` on the GPU process, 5 s: futex 1,845, ioctl 1,564, sendto 770, recvmsg 318.
- With `chromium-dbgsym_156.0.8078.149-1~deb13u1` from `debian-security-debug` (the patched binary
  keeps Debian's build ID, `a38d37a6…`): Chromium's own samples are flat. `PartitionRoot::Alloc`
  1.24 %, `FreeInline` 1.21 %, `SequenceManagerImpl::SelectNextTaskImpl` 0.81 %,
  `ThreadControllerWithMessagePumpImpl::DoWork` 0.73 %, `ipcz::Router::Flush` 0.42 %: the allocator,
  task scheduling and Mojo IPC across the GPU, renderer and browser processes.
- `--in-process-gpu` (in `/etc/chromium.d/zzz-probe`, removed after): 16.7 to 18.3 on screen in two
  rounds, against 35.7 to 41.9 without. Dead end.

## 2026-12-16 — 160 px on the M2 Plus: AFBC 8× down on Cluster0

- 6.1.172, the held desktop stack (local Mesa, wlroots, labwc, libliftoff, `tvb-desktop`,
  `tvb-va-driver` from `HEAD`, `chromium-gles2`), 2256x1504 test EDID at scale 1.5, `browser.py` at
  `160px` alone, clip by clip, `POST_BUF_EMPTY` lines counted per clip: HEVC 1080p60 from a file
  +20, VP9 1080p60 from a file +10, every other clip and every MSE play 0; 59.9 to 60 on screen in
  all.
- The planes during it: HEVC 1080p60 on `Cluster0-win0` as `YU08`, `src` 1920x1080, `crtc` 240x135;
  HEVC 4K60 on no plane but the primary, composited.
- HEVC 1080p60 and 4K60 again: 0 more, both pass.- Five more HEVC 1080p60 plays at 160 px: one added
  20 printed lines, the rest 0. Between printed lines `vop2_isr: 1399 callbacks suppressed` and
  1,429: a storm of about 280 a second through the play, at lines 44 to 90 of VP0, inside the
  video's 135 rows at the top left.- Six more HEVC 1080p60 plays with
  `/sys/class/devfreq/dmc/cur_freq` read every second: 786 MHz, the top of 324, 528, 666 and 786, in
  all 305 samples; four of six plays underran.
- The page pausing the video 8 s after `play()` (a probe copy of `browser.py`), the decoder's open
  timed by the GPU process holding `mpp_service`: underruns printed 2 and 12 s after a file play's
  open and 11 s after an MSE play's, after the pause. A still picture on Cluster0 underruns too.
- mpv cannot stand in: at 240x135 labwc composites its video, with or without `TVB_VA_AFBC=1`.
- tvbian-kernel, the HK1 on 6.1.172 at 2256x1504: a still 1920x1088 AFBC picture, uncompressed
  superblocks, on Cluster0 2× to 8× down for 10 s, 26 holds, no underrun.- tvbian-kernel on the M2
  Plus itself, no Chromium: a still 1920x1088 AFBC picture on Cluster0 at 8× alone, and under a
  transparent full-screen ARGB8888 plane at 8×, 6× and 4×: 0 underruns in 16 holds. They restarted
  the session after.
- Then 32 Chromium plays at 160 px, HEVC and VP9 1080p60, file and MSE, the same boot, kernel, stack
  and clips: 0 underruns, against 11 of 19 HEVC file plays before their probe. The DRM state,
  `summary` and `active_regs` dumped 4 s into each play, all passing.
- tvbian-kernel's lead, a vendor `EOTF` left at an HDR curve on Cluster0: plane 124 has no `EOTF`
  property on 6.1.172 (`modetest -w 124:EOTF:2`: "PLANE 124 has no EOTF property"); its summary
  reads `eotf[0]`, SDR, `pixel_blend_mode[0]`. A session restart and 3 more rounds: 0 underruns.
  Their probe had set zpos, rotation and blend mode on Cluster0 and Esmart0 and made two modesets.

## 2026-12-17: the M20's heap A/B in the VA suite

- Fresh boots, `tvb-va-driver` from `HEAD` (system heap) against the parked contiguous-heap patch.
- Released `meson_vdec`: system heap 61 checks then a reset after `va.damage.jpeg`; contiguous 49
  then a reset after `va.decode.vc1-main-multires`. Same verdict on all 49 shared.
- tvbian-kernel's `0082` module (md5 `867263f27697`, insmodded): contiguous 15 checks then a reset
  after `va.decode.h264-mbaff`; system heap 61 then a reset after `va.damage.jpeg`. Same verdict on
  all 15 shared. The previous boot's journal ends with no oops each time.
- The heap changes no check's verdict. Whether it brings the reset sooner is unmeasured; the patch
  stays parked.

## 2026-12-17: Sunshine's audio on the H313

- Released 6.18.68, local `tvb-desktop` (its `pipewire-pulse.conf` had been missing: an older local
  build, quantum 128; reinstalled), Sunshine `0009`, `stream.py --seconds 40`.
- Only a session's first stream counts: `stream.py` ends with the output-off check, and without
  `0831` the next stream in that session is frozen (18.8 received, 0.1 new pictures a second).
- Per thread over 10 s of a stream, % of a core: Sunshine's audio sends 23.1, PipeWire's data loop
  17.2, `pipewire-pulse` 13.4 and 13.1, WirePlumber 11.7, Opus 10.2. With no stream WirePlumber and
  PipeWire use nothing.
- Quantum 256 against 240 (`clock.force-quantum`), fresh session each, two rounds: 38.04 and 38.18
  received against 37.47 and 38.17, 66 ms either way, 28 to 30 cycles missed against 27. No lever.
- Sunshine's 11 to 13 % at idle was its start: after 2 min it has used 1.17 s in all.
- Sunshine's audio sender, `perf` over 8 s of a stream (39.8 received): the kernel 49.6 % of the two
  audio threads' samples, Sunshine 9.6, libc 4.5, `libcrypto` 4.1 (AES in hardware, about 1 GB/s),
  `aic8800_fdrv` 4.1: the H313 streams over Wi-Fi, Ethernet unplugged.
- `strace -c` for 5 s on each sender: audio 1480 `sendmsg`, video 352. Audio sends each packet
  alone; 296 a second fits 200 Opus packets at 5 ms and Sunshine's 4+2 parity blocks.
- Probe, `ctypes` on the box, 200-byte UDP packets to this Mac every 5 ms with 2 parity every
  fourth, 20 s each: idle, 300 single sends 3.4 to 3.8 % of a core (kernel and user), 200 calls with
  `sendmmsg` 3.5 to 4.2; during a stream (36.2 received) 20.2 against 19.1. Dropped.

## 2026-12-17: Chromium's 4K60 on three RK boards, 6.1

- Held stack, 6.1.172, test EDID, `browser.py --only '4k60$'`: the M2 Plus 6 rounds, the HK1 and the
  3518D 3 each. H.264 and HEVC 59.7 to 60.0 (the 3518D 57.6 to 59.7); VP9 under 57 in 10 of 188
  plays, with this night's other VP9 runs (41.8 to 56.8), all decoding 59.7 to 60 and dropping 3.3
  to 19.2 a second.
- The 3518D and the HK1 lacked `wtype`: every full-screen play "not in full screen". Installed;
  `browser.py` now calls that untested (`7041146`).
- Sampling every Chromium thread once a second in bash (forks) took over 2.5 s a pass and may have
  caused drops; in Python, matching processes by `comm` (Chromium rewrites `cmdline`), 16 plays
  passed, 59.1 to 60.0, dropping 0.1 to 1.0 a second: no failing play to compare.
- FFmpeg VA decode on the HK1, each frame's arrival timed, 600 frames, twice: VP9 11.4 ms median,
  max 29.4 and 29.6, 5 and 7 over 16.7 ms; HEVC 11.7, max 15.1; H.264 10.0, max 13.5. With
  `hwdownload` every codec read 82 ms: the copy, not the decode.
- next2 7.3.9 by `kexec_once.py`, the HK1 (3 rounds) and the 3518D (2, next2 installed, default back
  on 6.1): VP9 under 57 in 3 of 50 plays (49.1, 51.6, 45.7, each 60 decoded, 9.0 to 15.4 dropped);
  H.264 and HEVC 58.6 and up in 99 of 100. The 100th, the 3518D's HEVC at 160 px: 0 flips in the
  window, the page's callback silent, 60.2 decoded (`rk35xx-mainline.md`).
- The VP9 timing probe on next2 (the HK1): the same 5 frames over 16.7 ms as on 6.1, max 29.5. In 3
  runs they sit at frames 43, 121, 241, 361 and 481 each time, and 39, 198 and 199 once each: the
  clip's large packets, 217 to 280 KB against 36 KB mean.
- mpv on the same clips, the HK1 on next2, `--vo=dmabuf-wayland`, 600 frames: VP9 67 to 91 drops
  with 0, 6 or 16 `--hwdec-extra-frames`, HEVC 53 and 55, all the output's: a cause of mpv's own, no
  stand-in for Chromium's.
- What the slow VP9 frames are: packet 120 is the keyframe (216 KB, `K`), packet 121 the slow one
  (266 KB, no `K`). Through `vp9_superframe_split` the clip's 1200 packets become 1212 frames;
  packet 121 splits into 245789 and 19949 bytes at one timestamp: a superframe, a hidden reference
  frame beside the shown one, two decodes. Not the keyframes, as first written above.
- 6.12.69 (`rk35xx-next`) on the M2 Plus, installed beside 6.1 (default kept), by `kexec_once.py`, 3
  rounds: VP9 under 57 in 3 of 30 (52.8, 52.5, 44.1; 60 decoded, 8.0 to 19.0 dropped); H.264 and
  HEVC all 60 at 59.6 and up.
- A/B on the M2 Plus on 6.12: the VP9 clip as made against one re-encoded without hidden frames
  (`-auto-alt-ref 0 -lag-in-frames 0`, 1200 packets, 1200 frames, largest 217 KB), alternating: as
  made 20 plays, 2 under 57 (41.4, 51.2); without 11 plays, 2 under 57 (40.3, 54.3). The superframes
  are not the trigger. The rest of the 12 rounds were lost: this Mac lost the box from 06:46 to
  07:31 UTC while the box played on (up 5671 s, Chromium starting every 22 s): host side.
- VP9 in MP4 against WebM, the same stream remuxed (`-c copy`, `vp09`, Opus), the M2 Plus on 6.12, 6
  rounds each alternating: MP4 60 plays, 2 under 57 (`fullscreen` 46.3 and 44.7); WebM 30 file
  plays, 1 (`page` 55.4). WebM's MSE plays all failed to load in that run
  (`CHUNK_DEMUXER_ERROR_APPEND_FAILED`, then "no supported source"): both probes' parts in the box's
  one clip folder. Removed the MP4 copies; a normal VP9 round then 10 of 10, 58.1 to 60. Not the
  container. A first run lost an hour to a lock taken while the box sat idle.
- Tracing inside `browser.py`: `--trace-startup-format=json` wrote no file in 20 plays (flags from
  `/etc/chromium.d` or the command line, the file in `/var/tmp` or the home, the stop delayed 10 s);
  the same flags in a standalone launch wrote 6 to 8 MB. `--trace-startup-format=proto` with the
  stop delayed 20 s wrote one. The M2 Plus on 6.12, VP9 4K60 full screen, 5 traced rounds: 58.4,
  58.9, 58.5, 59.6, 55.5 on screen.
- The 55.5 round's slices over 50 ms, by start: `VizCompositorThread` `Graphics.Pipeline` 208 ms at
  731 ms, before any renderer stall; then `Media` `MojoVideoDecoder::OnVideoFrameDecoded` and
  `VideoFrameCompositor` `VideoFrameSubmitter::OnBeginFrame` stalling 50 to 241 ms, six pairs
  starting and ending within 0.1 ms of each other (1862.4 to 1983.5, 2944.0 to 3018.8): both wait on
  one lock.
- A sampler of those threads' state and `wchan` (`/proc`, aimed at 10 ms, reached about 13 a
  second), 7 untraced rounds: 59.9, 59.8, 60.0, 59.7, 59.7, 59.0, 54.3. In the 60.0 and the 54.3
  rounds alike the threads sleep only in `futex_wait_queue`, `do_epoll_wait` or `0`; no `D` state.
  Whole-round shares within 4 points of each other except `VideoFrameCompo` running (21.2 % against
  12.4 %).
- A trace with `base,mojom,ipc,sequence_manager` added, 3 rounds: 59.6, 59.4, 54.7. In the 54.7 play
  the long slices moved: `Media` `OnVideoFrameDecoded` at most 49 ms; `ThreadController active` 393
  ms on `Chrome_ChildIOThread`, 370 ms on `CrRendererMain`, 516 ms on `CrGpuMain`; nothing over 5 ms
  traced inside the four stalls over 50 ms.
- `perf sched record` over each of 14 untraced rounds (60.0 in 8, 59.8 to 59.9 in 3, 57.2, 54.3):
  the worst wait for a core, the 59.9 round against the 54.3, `Media` 14.2 ms against under 13.4,
  `VizCompositorThread` 13.4 against 16.6, Chromium's threads together 17.5 against 31.4, the
  longest in the seconds Chromium starts. Not scheduling. Sunshine runs idle on the box throughout.
- The `.149` debug package here is build ID `7722acc4…`; the box's `chromium` and `chromium.debian`
  are `a38d37a6…`: no symbols for a profile.
- Switch stacks of a failing round (46.4 on screen), `perf sched record -g` with the matching debug
  file in place: every wait over 50 ms of `VideoFrameCompositor`, `Media` and `VizCompositorThread`
  falls in the first 2.5 s after they start; none in the steady play. The two sync calls among them
  are `GpuChannelProxy::CreateCommandBuffer`, at context creation.
- Runs a second in the steady play, a 60.0 round against that one: labwc 163.8 against 121.4 (0.74;
  on screen 46.4/60 = 0.77), Chromium's threads 5 to 11 % fewer. labwc's waits over 10 ms are all in
  `epoll_pwait` under `wl_display_run`.
- The display's planes twice a second over 24 rounds after a session restart (22 at 60.0 and 0.0
  dropped, one 59.7, one 43.1): the video on `Cluster0` as `YU08` 3840x2160 in every round's play,
  the failing one's too. Not the plane.
- Flips (`drm_vblank_event_delivered`), the DDR and GPU clocks, a 60.0 round against 55.9 and 42.4:
  vblanks between flips 1 in 889, 793, 415, 2 in 4, 49, 232; DDR 786 MHz and the GPU 500 MHz in
  every sample. Not the clocks.
- labwc's atomic commits (`0xc03864bc`, two a frame on fds 0x10 and 0x12) against the flips, the
  first 34 rounds (33 at 59.5 or more, one 45.9): in the 60.0 round its first commit 0.6 ms after
  the flip before it (median), the flip 15.7 ms after its last; in the 45.9 round 7.5 ms after when
  the next flip comes one vblank later (496), 24.2 ms when two (200). labwc commits when Chromium's
  frame arrives, which comes later after each vblank in a failing play.
- Today's VP9 4K60 full-screen rounds since the session restart: 62 of 66 at 59.5 or more, 4 under
  57 (43.1, 55.9, 42.4, 45.9).
- Wrong turn: the M2 Plus's unreachable spells today were put down to this Mac sleeping. The third,
  10:34:42 to 10:51:56 UTC, came with this Mac held awake by `caffeinate`, the box up 17732 s after,
  `setup TXBA failed` four times in it: the box's Wi-Fi. Filed in `swt6621s.md`.
- The flips-and-commits run ended at round 36 on that spell: 35 rounds, 34 at 59.5 or more, one
  45.9.
- `/proc/stat` and each Chromium thread's ticks once a second, no tracer, 12 rounds after a session
  restart (59.5 to 60.0 in 11, one 45.9): the four cores in the steady play 55.6 % busy in both kept
  59.9 rounds, 54.2 % in the 45.9 one; `VizCompositorThread` 22, 22 and 20 %, `Media` 17 % in all
  three, the renderer's main thread 16, 16 and 15 %. The box is not short of CPU.
- The run ended at round 13 on a fourth Wi-Fi spell, 11:01:36 to 11:09:35 UTC, with no TXBA line in
  it.
- A guess tested: Chromium's own 60 Hz frame timer locked out of phase with the display for a whole
  play. `labwc` offers `wp_presentation` v1. 50 rounds with `--disable-gpu-vsync` (on the command
  line, seen in `/proc`): 3 under 57 (51.9, 56.4, 56.7), 47 at 59.5 or more, against 4 in 66 without
  it. Not the timer, or not this one.
- The browser process's main thread in the CPU rounds: 19 and 18 % in the 59.9 rounds, 15 % in the
  45.9 one.
- Chromium's Wayland messages (`WAYLAND_DEBUG=client`, the play's log kept by a scratch copy of
  `browser.py`), 28 rounds, 2 under 57 (40.9, 43.9): from the frame callback's `done` to the main
  surface's next `commit`, median 4.9 ms and p90 10.3 in a 60.0 round, 16.1 and 32.6 in the 40.9,
  15.2 and 30.6 in the 43.9; its `frame` request as late. Presented frames one refresh apart 882,
  402, 442 times; two apart 13, 193, 197. The video subsurface cycles 22 to 24 buffers, released 41
  to 44 ms after attach (median), reattached after 290 to 340 ms.
- `--enable-features=WaylandExternalBeginFrameSource` (`kWaylandExternalBeginFrameSource` in the
  binary; its `begin_frame_source_wayland` logs compiled out): 20 rounds, all 20.3 to 20.5 on
  screen; the commit 0.4 ms after `done`, presented frames 3 refreshes apart 237 times in 316.
  Worse; dropped.

## 2026-12-17 — the M20's Chromium at 4K60

- 6.18.68, tvbian-kernel's `meson-vdec` with `0083` (`/var/tmp/meson-vdec-0083.ko`, md5
  `15e2c2bf5bcf…`) loaded by `insmod`, local Mesa, `chromium-gles2` installed (lima is GLES 2:
  `browser.py` found no browser without it), HDMI forced on with the 2256x1504 test EDID.
- The test greetd config's session first failed to start: its greeter exited five times and hit the
  start limit, the initial session never ran. After `systemctl reset-failed`, the same config with
  each command's output sent to a file started labwc for `art`.
- `browser.py --only '^(vp9|h264|hevc)-4k60$'`, one round, 30 plays: 5.9 to 11.6 on screen, one HEVC
  `full` play 0.0 (4.5 decoded a second); decoded 22.5 to 32.7 a second, dropped 17.0 to 24.4; the
  clock 0.32x to 0.65x. `board.md`'s 4K decode to NV12 is about 28 a second: the decoder's limit on
  this path.
- The H313 on 6.18.68 (`chromium-gles2`, `tvb-va-driver` local; its desktop user is `wpe`, its
  session restarted from a lock), `browser.py --only '^(vp9|h264|hevc)-4k60$'`, one round, 30 plays:
  HEVC 23.9 to 54.0 on screen, VP9 29.2 to 54.2, both decoding 52.3 to 59.6 a second; H.264 6.7 to
  17.0, decoding 23.9 to 31.2. `160px` highest in each (52.5 to 54.2 for HEVC and VP9), `page`
  lowest.
- Amlogic FBC for Chromium, tried and reverted. `TVB_VA_AFBC=1` reached the request and MPP backends
  only; the stateful backend always asked NV12. A change made it ask meson's decoder for `AMF8`
  under the setting (answered `AMF8`/`AMFA` by depth for HEVC and VP9, NV12 for the rest) and label
  the picture `DRM_FORMAT_MOD_AMLOGIC_FBC`. 6.18.68 with tvbian-kernel's HEAD `meson-vdec`: HEVC
  4K60 decodes 58.1 (`full`), 60.2 (`160px`) and 58.6 (`overlay`) a second against about 28 to NV12;
  15.3, 54.6 and 15.0 on screen; `meson_overlay_plane` at `fb=0`.
- With wlroots `0006` widened to fold NV12 in Amlogic FBC and `WLR_DRM_FORCE_LIBLIFTOFF=1`, on
  tvbian-kernel's `-debug` kexec kernel: HEVC `full` 15.6 and `fullscreen` 15.3 on screen, VP9
  `fullscreen` 17.3 (59.5 decoded), VP9 `full` 3.3. Two HEVC plays after a session restart stalled
  at 4.8 decoded a second; that kernel carried a VP9 change tvbian-kernel says stalls the decoder.
  labwc's debug log: `drmPrimeFDToHandle failed: Invalid argument`, the video's layer forced to
  composition. Chromium's `WAYLAND_DEBUG`: its buffers are 3840x2160 NV12, pitch 3840, modifier 0.
- A guess, that lima refusing Amlogic's modifier in a GBM import made Chromium copy, was wrong: with
  Mesa `0004` widened to take it (and the two changes above), back on the released 6.18.68 with
  HEAD's `meson-vdec`, Chromium still sent 19 linear NV12 buffers and the overlay stayed at `fb=0`.
- The cause, from the code: Chromium exports each VA surface once, before decoding into it. The
  request and MPP backends decode into the surface's own memory (`pictures_stay_with_surface`,
  `plan_layout`); the stateful backend has neither, so the export is a linear buffer of the driver's
  and each NV12 picture is copied into it from CAPTURE on the CPU. An FBC picture cannot be copied:
  Chromium's buffers never get it, and the counts above are flips of buffers without the video. All
  three changes reverted; the diff is kept out of the tree.
- After tvbian-kernel's reboot, greetd hit its start limit ("greeter exited without creating a
  session"), and `art`'s labwc stopped at once: `libinput initialization failed, no input devices`,
  with `event0` to `event2` in `/dev/input`. `WLR_LIBINPUT_NO_DEVICES=1` in its environment let it
  start.

## 2026-12-17: the greeter with no input device

- The M20 rebooted on the released 6.18.68, nothing plugged in, `/dev/input` empty, HDMI
  `disconnected`: greetd's greeter exits five times and greetd stops at its start limit. With no
  screen that is the design: `greeter-hotplug.rules` starts it when one is plugged in.
- With a screen (HDMI forced on with the test EDID) and no input device, from a clean start, the
  greeter's labwc (its output sent to a file through a `/run` greetd config) stops on
  `libinput initialization failed, no input devices`: the 9 December fix,
  `WLR_LIBINPUT_NO_DEVICES=1` in `/etc/xdg/labwc/environment`, misses it, as `labwc -C` reads only
  the greeter's own folder. With that line in `/usr/share/tvb-desktop/greeter/environment`, labwc
  and gtkgreet start and stay up; the same from the built `tvb-desktop` on the stock greetd config.
- This afternoon's autologin failure on libinput was the test's own: the
  `~/.config/labwc/environment` written for the libliftoff test held no such line and was read in
  place of `/etc/xdg`'s. Why this morning's greeter gave up with the connector forced on,
  `/dev/input` then unchecked: not known.

## 2026-12-17: Chromium 4K60 on 6.12

- rk35xx-next 6.12.69 built from HEAD. Installing it was not done (it moves the menu's default): its
  kernel and module packages extracted under `/var/tmp/k612`, the modules (and the module packages'
  `updates/`) copied to `/lib/modules/6.12.69-tvb-rk35xx`, an initrd made there by `mkinitramfs`,
  entered by `kexec_once.py --kernel= --initrd= --tree=/usr/lib/tvb/board.dtb`; the menu's checksum
  unchanged.
- First entered from 7.3.9 (itself kexec'd from 6.1): on the HK1 VOP2 logged
  `[drm:vop2_isr] *ERROR* BUS_ERROR irq err` at the 2256x1504p60 modeset, and reads of
  `/sys/kernel/debug/dri/0/state` stayed in D state in `drm_modeset_lock`; labwc ran. Round: the
  3518D 30 of 30 pass; the HK1 27 of 30, an H.264 `full` play whose page never reported, VP9 `full`
  55.2 and `mse.overlay` 49.3.
- Rebooted to the default 6.1.172, 6.12.69 entered from there: no BUS_ERROR, the state reads at
  once: the lock was the 7.3.9 kexec's leftover. Round,
  `browser.py --only '^(vp9|h264|hevc)-4k60$'`: the 3518D H.264 59.7 to 60.0, HEVC 59.3 to 60.0, VP9
  59.0 to 60.0; the HK1 H.264 and HEVC 60.0 to 60.1, VP9 59.9 to 60.0; 60 of 60 pass.
- The H313 on sunxi64-next 7.3.9, built from HEAD, staged and entered the same way from its default
  6.18.68 (menu checksum unchanged), the 2256x1504 test EDID, `wpe`'s session: 0 of 30 pass. HEVC
  22.9 to 48.7 on screen, VP9 28.2 to 51.7, both decoding 52.2 to 60.2 a second; H.264 6.1 to 15.1,
  decoding 24.9 to 30.6. As on 6.18.68 this morning: the kernel is not the difference.
- On 7.3.9, a full-screen HEVC 4K60 play with `labwc -d` (a wrapper in `/usr/local/bin`, removed
  after): 29.6 on screen, 58.3 decoded. 386 buffers "Failed to create texture, the buffer is left to
  scan-out"; libliftoff's allocation with the video's layer on plane 35 reused from log line 1140 to
  2099, most of the play. A DRM state read during an earlier play showed plane 35 with the video's
  rectangle and `fb=0`, unexplained beside the log.
- The H313's CPU during a full-screen HEVC 4K60 play on 7.3.9, sampled once the video engine's clock
  is on (`ve` enable count above 0; a sample 28 s after Chromium's start caught it idle): 3.1 %
  idle, 62.8 % user, 33.8 % system; `ondemand` at the top step, 1344 MHz (85189 of the time units
  there), 56 °C. Per thread: `Media` 50.4 %, the GPU process's main 37.2 %, `VizCompositor` 36.1 %,
  a GPU `ThreadPool` 33.5 %, labwc 25.7 %. `perf record -a -F 499`, 6 s: no symbol above 7.5 %
  (`finish_task_switch`), then `_raw_spin_unlock_irqrestore` 5.4 %, `__memcpy_generic` 3.8 %; by
  thread, Chromium's main 14.1 %, `VizCompositorTh` 7.6 %, `Media` 7.4 %. Plays: 29.7 and 27.5 on
  screen, 58.7 and 57.8 decoded; 24.0 and 57.1 under `perf`.
- `perf record -a -g`, the same play: `__memcpy_generic`'s callers in `Media` are
  `FFmpegH265ToAnnexBBitstreamConverter::ConvertPacket` 0.79 %, `DecoderBuffer::CopyFrom` 0.35 % and
  `MojoDecoderBufferWriter`'s data pipe write 0.48 %: the compressed stream, no picture copied on
  the CPU.

## 2026-12-17: Sunshine on 6.12

- Of the RK boxes only the M2 Plus has Sunshine (`2026.1215.162219-0+local`); the HK1 and the 3518D
  have none. The M2 Plus on 6.12.69 by kexec, `stream.py --box root@h96max-m2-plus --seconds 60`:
  received 60.02, shown 60.01, host latency 39.1 ms, the order check untested as the desktop was
  locked. After a session restart: received 60, decoded 60, shown 59.89, host latency 39.6 ms, no
  network drop, no rebuild; `hevc_vaapi` on `/dev/dri/va`; audio quantum 256, 0 cycles missed; order
  3546 frames, none older than the one before, none torn, 59.5 new pictures a second; output off
  refused, Sunshine the same pid.

## 2026-12-17: Sunshine on 7.3.9

- The M2 Plus, rk35xx-next2 7.3.9 (local build of 2026-12-16), entered by `kexec_once.py` from
  6.12.69, itself a kexec: the box reset and came back on its default 6.1.172, 7.3.9 leaving no
  journal, as `docs/rk35xx/worklog.md` recorded on 2026-12-14. From 6.1.172 it came up.
- HDMI `disconnected` on 7.3.9 where 6.12 had it forced; forced with the test EDID.
- `stream.py --seconds 60`: received 20.11, 15.2 new pictures a second, host latency 70.2 ms,
  `h264_vaapi`: the VA driver offered no HEVC encode on mainline's `rkvenc`, whose formats and
  `hevc_profile` menu have it. Sunshine's first NV12 writeback capture was refused, so it captured
  RGB.
- `backend_request.c` offers `VAProfileHEVCMain` encode where a stateful node takes HEVC. Installed
  on the box: `vainfo` lists it; the stream encodes `hevc_vaapi`, received 21.97, 15.0 new pictures,
  70.9 ms, the box 98 % idle, the capture NV12 by writeback, none refused. The encoder is not the
  limit (`rkvenc` 72 a second at 1080p, `docs/rk35xx/worklog-mainline.md`).
- `display.py --only writeback_stream,...` on 7.3.9: its session stop skipped labwc (`seatd` not
  loaded, labwc in the user's scope), so the first two runs competed with it. With labwc stopped by
  `pkill -x`: `writeback_stream` 40 of 40 commits failed, 2.9 a second; with `drm.debug=0x16`, run
  again, none failed, 39.5 a second, none written by the frame after, the debug log naming no
  refusal. `writeback_unpacked`, 1128 wide: taken and sheared, where 6.1 and 6.12 refuse it. Both
  filed in `docs/todo/rk35xx.md`.

## 2026-12-17: the H313's stream and PipeWire's quantum

- The H313 on the local 6.18.68 build (`0836` in the series since 2026-12-14, build 2026-12-16), its
  image alone entered by `kexec_once.py --kernel=` from the installed 6.18.68 (`sun4i-drm` built
  in), `wpe`'s session, the test EDID. `stream.py --seconds 60`, Sunshine `h264_vaapi`.
- `pw-metadata -n settings 0 clock.force-quantum`, as `wpe`:

  | Quantum | Received | New pictures | Older | Host latency | Cycles missed |
  | ------- | -------- | ------------ | ----- | ------------ | ------------- |
  | 256     | 38.75    | 39.1         | 0     | 62.3 ms      | 20            |
  | 1024    | 49.14    | 18.8         | 16    | 59.3 ms      | 0             |
  | 256     | 39.22    | 38.8         | 1     | 62 ms        | 24            |
  | 1024    | 49.04    | 18.9         | 9     | 59 ms        | 0             |

- mpv on the box alone, 12 s of the stream's clip at `--fs --hwdec=auto`: 14 frames dropped at
  either quantum; the clip has no audio, so mpv's timing is not the audio clock's.
- So the larger quantum leaves Sunshine more CPU to capture, and the screen fewer new pictures. Not
  measured yet: labwc's commits a second, and which carry a new picture, during each.
- Why the new pictures halved: `perf stat -e drm:drm_vblank_event_delivered` over 20 s of each
  stream, 1200 at both quanta, so labwc flips every refresh. The stream's mpv swapped mid-stream for
  one printing `frame-drop-count`: 4 dropped in 20 s at 256 (received 51.92 that run), 578 in 19 s
  at 1024 (55.07). The clip is H.264, decoded on the engine Sunshine encodes on: more encodes, fewer
  decodes, as `desktop.md`'s 1080p60-while-streaming item measured.
- The numbered clip in VP9 (host FFmpeg, `libvpx-vp9 -deadline realtime -b:v 8M`), a copy of
  `stream.py` pointed at it, removed after; two streams each, alternating:

  | Quantum | Received     | New pictures | Older |
  | ------- | ------------ | ------------ | ----- |
  | 256     | 45.45, 45.29 | 43.9, 45.1   | 0, 0  |
  | 1024    | 49.0, 48.37  | 47.5, 47.0   | 0, 0  |

  8 % more for a 21 ms quantum against 5.3 ms: not taken.

## 2026-12-17: what holds the H313's stream at 45

- The H313, 6.18.68 local (with `0836`: `display.py` `writeback_stream` 59.7 a second, order whole,
  despite the image's build stamp of 10:16 UTC 2026-12-14), the VP9 numbered clip, capture and
  encode 1616x1080 from the 2256x1504 test screen: 43.4 to 45.1 received.
- `top -H` mid-stream: 25 % idle; labwc 57.5 % of a core, mpv 33 % (its `lua/osc` 14 %), Sunshine's
  `video::capture` 24 %, `session::video` 20 %, `audio` 17.5 %. `perf`: `__pi_clear_page` 3.2 % of
  the box, all from `video::capture`'s `DMA_HEAP_IOCTL_ALLOC`.
- The encoder, `v4l2_qbuf`/`v4l2_dqbuf` traced over 5 s: 46.9 frames a second, each 7.2 ms median
  (9.6 p90, 12.5 max), busy 36 % of the time; a frame submitted every 21.7 ms median, the next one
  arriving 14.2 ms after a packet. Not the limit.
- `strace -T` on `video::capture`, 672 ms: no idle; 292 ms in system calls (`ppoll` 167, the heap
  allocations 34 for 18, `close` 20, Wayland's `sendmsg` and `recvmsg` 53), 381 ms between them,
  gaps of 3 to 10 ms after a `recvmsg`. Each frame allocates a buffer, closes one, and creates a
  `wl_buffer` that labwc imports.
- After a `display.py` run the connector was left without the test EDID, at 1024x768: streams there
  received 59.1 to 59.4, 52.2 to 58.4 new. Discarded as a different size; it says the cost grows
  with the picture.
- Sunshine `0010`: the writeback's NV12 buffers kept with their `wl_buffer`, as `0009` keeps RGB
  ones, a buffer reused once no frame holds its lease and more than `NV12_IMPORTS_IN_FLIGHT` (8, the
  encoder's imports kept for reading back) frames came after it. The earlier pool reused after 2
  frames. Built on upstream 2026.1216.54335, so a baseline of the same release without `0010`.
- The H313, VP9 clip, three streams each, in this order: with `0010` 58.43, 49.07, 57.9 received
  (54.9, 44.9, 55.1 new); without 45.3, 45.43, 45.5 (44.4, 44.2, 45.0); with 58.42, 58.26, 58.61
  (55.9, 56.4, 57.1). None older or torn in any. `strace -c` on `video::capture` mid-stream: no
  `ioctl` in 3 s, so no allocation; `ppoll` 64 % of its system time.
- The H313, `stream.py`'s H.264 clip, with `0010`: 52.16 received, 19.8 new pictures, 11 older; the
  1024 quantum gave the same shape without `0010` (49, 18.8, 16 older): a faster stream takes the
  engine from the clip's decode.
- The M2 Plus, 6.1.172, `stream.py`, four streams each: with `0010` 59.99, 60, 59.94, 59.99
  received, 52.5, 57.0, 53.2, 56.7 new; without 59.92, 59.94, 59.93, 59.87 and 53.1, 57.7, 56.9,
  56.3. None older or torn. The M2 Plus keeps `0010`.

## 2026-12-17: Chromium's VP9 stalls on 6.1 are waits

- The HK1, 6.1.172, the test EDID, `linux-perf` installed. `perf record -a -g -F 499` through
  `browser.py --only '^vp9-4k60$'`: 9 of 10 plays 58.6 to 60.0 on screen, `mse.full` 49.0, 10.8
  dropped. Unbroken on-CPU runs (samples under 2.5 periods apart) of 25 ms or more, by thread:
  Chromium's start (as `runuser`) 0.8 to 1.0 s loading GTK's CSS, each play's renderer and GPU main
  threads in its first 2 s; in the failing play (`Media` from 10320 s) none by `Media`,
  `VideoFrameCompositor` or `VizCompositorThread`. labwc ran 51 to 84 ms once a play, at its start.
  Debian's Chromium resolves to `[unknown]`: no symbols.
- `chromium-dbgsym` `156.0.8078.149-1~deb13u1` from `debian-security-debug` installed on the HK1.
  `perf record -a -g -e sched:sched_switch`, filtered to `Media` and `VideoFrameCompo` switching out
  or in, through `browser.py --only '^vp9-4k60$'` rounds: 30 plays passed in three rounds, the
  fourth's `mse.full` failed at 44.2 on screen, 15.6 dropped, 60.0 decoded. Every wait of the two
  threads over 20 ms is in `MessagePumpDefault::Run`'s `WaitableEvent::TimedWait`: idle, no lock.
  Long idle waits (40 to 300 ms) a play: the failing play's `Media` 2 and `VideoFrameCompo` 2, the
  clean plays' 0 to 3 and 2 to 6.
- The GPU process's threads during a play: `chromium` (its main), `VizCompositorTh`, three
  `ThreadPoolSingl`, `ThreadPoolForeg`, `ThreadPoolServi`, `ThreadPoolPrese`, `ThreadPoolAudio`,
  `Chrome_ChildIOT`, `GpuWatchdog`, `HangWatcher`, `PerfettoTrace`, `mpp_dec_parser`, `mpp_dec_hal`.
  Chromium's command line is one space-joined title: match `--type=gpu-process` as a substring.
- The same recording for the GPU process (`chromium`, `VizCompositorTh`, `ThreadPoolSingl`,
  `mpp_dec_parser`, `mpp_dec_hal`), one round: `mse.full` 48.6 and `mse.fullscreen` 49.9 on screen,
  60.0 decoded, the other 8 at 59.3 to 60.0. Waits of 20 to 300 ms outside a message loop:
  `WorkerThread::WaitForWork` (idle workers) and `ZygoteHostImpl::FinishSandboxedZygoteLaunch` (page
  start) only. MPP's two threads, per play: 1094 to 1530 waits, 107 to 115 of them over 40 ms, 7.0
  to 7.4 a second, the failing plays inside that spread. MPP's library has no symbols.
- `perf record -e drm:drm_vblank_event_delivered -e sched:sched_switch` (labwc only) through a
  round: `mse.fullscreen` failed at 54.6 on screen, 60.0 decoded, 6.4 dropped; the other 9 at 59.4
  to 60.0. Page flips a second in its window: 58, 53, 51, 58, 56, 57, 57, 54, 54, 55, 55, 54, 54,
  55, each second with 2 to 7 flip gaps over 25 ms. Clean plays: 56 to 60, mostly 60, 0 to 3 gaps.
  labwc runs over 12 ms only at a play's start and end, the page loading. Between plays the flips
  stop for 4 s.
- uprobes with `chromium-dbgsym`: `wl_proxy_marshal_flags` in Chromium's bundled libwayland (opcode
  6, all `wl_surface`) and wlroots' `wlr_output_commit_state`, with page flips. Five rounds, 50
  plays, all passed: against about one failing play in 10 to 20 without them, so the probes may
  perturb the timing. One round's 18729 Chromium surface commits (two a frame, all from the GPU
  process's main thread) and 9144 labwc output commits, against the flip before each, in ms after
  it: labwc 0 (70%), 1 (22%); Chromium 6 (13%), 7 (20%), 8 (19%), 9 (13%), 10 (7%), and 13 to 16 ms
  11%.
- `perf record -g -e sched:sched_switch` of `chromium` threads switching out, one round, all 10
  passed. A `perf` string filter needs quotes (`prev_comm == "chromium"`); unquoted, perf exits 255
  and leaves an empty file. The GPU process's main thread (Ozone, Wayland, `gpu::` frames), about
  243 switches out a second: `MessagePumpDefault::Run`'s idle wait 60 to 63%, mojo channel writes
  5%, a lock in the message loop or `gpu::Scheduler::RunNextTask` 7%, `EGL_CreateSyncKHR` 1 to 2%,
  `GL_DrawArrays`' submit about 1%, `CreateBufferWithModifiers` and `CreateBufferFromHandle` about
  1% each: Chromium allocates and imports a few buffers a second in steady playback.
- Chromium's startup trace on the HK1: `/etc/chromium.d/zz-tvb-trace` adds
  `--trace-startup=viz,gpu,media,benchmark --trace-startup-duration=30 --trace-startup-file=/var/tmp/ctrace/$$.json`.
  browser.py closes Chromium before the trace is renamed, so each play leaves a
  `.org.chromium.Chromium.*` temp file, Perfetto protobuf, read with the `perfetto` Python package's
  trace processor. One round: `overlay` 55.4 and `mse.page` 56.0 failed, the other 8 at 57.9 to
  60.0.
- In each trace's middle 60%, intervals of `DelayBasedBeginFrameSource::OnTimerTick` average 15.55
  to 16.74 ms, mostly 13 to 21. Draw (`DisplayScheduler::DrawAndSwap`) gaps of 29 ms or more:
  `mse.page` (failed) 41 of 382, `overlay` (failed) 12 of 332, `fullscreen` 6 of 494, `mse.overlay`
  3 of 507. `Swap throttled` falls inside 149 to 417 of the normal gaps in every trace, and inside 1
  to 22 of the long ones. 15 of `mse.page`'s 41 long gaps hold no `VaapiVideoDecoder::Decode`.
- A round with the startup trace and `perf record -e drm:drm_vblank_event_delivered` together
  (`overlay` 55.5 and `fullscreen` 56.5 failed). The trace's clock snapshots map it to
  `CLOCK_MONOTONIC` (`to_monotonic()`). Against the flip before: `OnTimerTick` 0 to 2 ms in 81 to
  93%, `OnBeginFrameDeadline` mostly 4 to 10, `DrawAndSwap`'s end 6 to 14, `WaitForPresentation`'s
  end 2 to 4, alike in failing and clean plays. `VaapiWrapper::Execute_Locked` past the first 10%:
  median 1.6 to 1.9 ms, at most one over 16 ms, in all eight traces; the 239 ms was startup.
- Draw gaps over 25 ms a second: failing 2.8, 3.3, 4.5, 6.3; clean 1.5, 1.9, 2.0, 2.9. Before each,
  `VideoFrameSubmitter::SubmitFrame` had sent a frame (by its `debug.frame`) not sent before in 14
  of 14, 15 of 24, 22 of 24, 24 of 24, 32 of 32, 33 of 35, 58 of 60 and 59 of 67. The swap before a
  missed draw ended under 9 ms after the flip in 52 to 78%, against 43 to 48% before a normal draw.
- Each new video frame through viz, by `SubmitFrame` against the next `Surface::ActivateFrame`,
  `OnBeginFrameDeadline` and `DrawAndSwap`. Frames whose draw came after a gap over 25 ms, failing
  plays: submit to draw median 4.6, 6.0, 8.8, 9.3 ms, `Swap throttled` between in 3 to 21%; the
  previous draw to the submit 18.1 to 27.6 ms. Clean plays' few: 10.6 to 13.5 ms and 22 to 58%.
  Frames drawn on time, every play: submit to activate 1.8 to 2.1 ms, to draw 3.8 to 4.1.
- The renderer's side: `VideoFrameSubmitter::OnBeginFrame` 16.5 to 16.6 ms apart (median, p90 18.5
  to 22.1 in failing plays), its submit 0.6 to 0.8 ms after it, for late frames and on-time ones
  alike.
- `Pre-submit buffering`: 752 slices averaging 224 ms in the failing `fullscreen`, 698 averaging 233
  ms in the clean `mse.fullscreen`: the renderer holds about 13 decoded frames ahead in both.
  `PlatformVideoFramePool` releases 777 to 872, no waits on it. The HK1 runs `chromium-gles2`'s
  patched binary, `WaylandOverlayDelegation`, `TVB_VA_AFBC=1`, and labwc with
  `WLR_DRM_FORCE_LIBLIFTOFF=1`.
- Frames `VideoRendererImpl::Render` picks (`debug.frame`'s `timestamp:`), step to step past the
  first 10%: failing `fullscreen` 42 repeats, 33 skips, 27 repeats followed by a skip; `overlay` 10,
  9, 8; `mse.page` 56, 55, 38; `overlay` (earlier round) 13, 12, 11. Clean plays: 0 to 4 repeats, no
  skip. `UpdateCurrentFrame`'s `deadline_min` steps 17 ms in all, a few 33.
- The same round from a copy of browser.py whose clips have no audio track (`-an`, a video MSE
  buffer alone): three rounds, 30 plays, on screen 59.6, 59.8, 59.9 ×4, 60.0 ×23, 60.1. Today's
  rounds with the clips' silent `anullsrc` track: 80 plays, 22 under 59.6, lowest 44.2.
- PipeWire on the HK1: 48 kHz, `clock.quantum` 1024 (21 ms), min 32, max 2048. Three rounds with the
  audio track and `clock.force-quantum 256` set after each session start: on screen 47.2 (`page`,
  failed), 59.2 ×2, 59.4, 59.7, 59.9 ×4, 60.0 ×21: 4 of 30 under 59.6, against 22 of 80 at 1024. Not
  checked yet that Chromium's stream ran at 256.
- browser.py's page plays muted unless `--label`, so every round above played muted: Chromium's
  audio renderer ran with no PipeWire stream and no sound device open (`pw-top`, its fds), its clock
  a timer. With `--label`, three rounds: `full` and `160px` 59.7 to 60.1, the other six plays 54.9
  to 56.6 in every round, 3.0 to 4.9 dropped a second. The label alone, the video kept muted (a copy
  without `video.muted = false`), one round: the same six at 55.9 to 57.2, `full` and `160px` 59.7
  and 60.0. The label, a text updated each second over the player, costs them 4 a second: `--label`
  plays measure an element over the video, not the audio.
- Unmuted without the label (a copy of browser.py setting `video.muted = false` for every play):
  three rounds, 30 plays, 59.8, 59.9 ×7, 60.0 ×22. Muted playback is what skips. Chromium 156's
  binary holds no `SuspendMutedAudio` string; it holds `SetRenderMutedAudio` and
  `kRenderMutedAudio`.
- `render_muted_audio_` is offset 552 in `AudioRendererImpl` (`SetRenderMutedAudio`'s
  `ldrb w9, [x0, #552]`); the constructor clears it with `strb wzr, [x19, #552]` at 0x420eb20, `w8`
  holding 1 since 0x420eb08. The word made `strb w8, [x19, #552]` in a copy of the installed binary,
  swapped in for three muted rounds: 30 plays, 58.7, 59.7 ×2, 59.8 ×2, 59.9 ×6, 60.0 ×19. In
  `patch.py` as patch 10: its output from Debian's binary differs from the installed one in that
  word alone; the suite passes against it on the box. With it, a muted play opens a Chromium stream
  in PipeWire (`pw-top`: F32LE, 48 kHz, quantum 1024, on the `acodec` sink).
- `./build.sh package-test packages/desktop/chromium-gles2` stops in the planner: its container's
  `git ls-remote` of kernel.org's stable tree exits 128, while the host's reaches it.

## 2026-12-17: the M20's stateful backend decoding into Chromium's surfaces

- meson-sm1-codecs `eb7a444`: both queues take `VB2_MMAP | VB2_DMABUF` on `vb2_dma_contig`, so an
  imported CAPTURE buffer must be contiguous. `amvdec_set_canvases` walks the CAPTURE buffers queued
  when the codec configures and writes their addresses into canvases: an index keeps its memory for
  the session, imported or not. HEVC (`codec_hevc.c` new frame), VP9 (`codec_vp9.c`, skipping a
  buffer still referenced) and H.264 multi (`codec_h264_g12a.c`, with our `0084`) each decode into
  `v4l2_m2m_dst_buf_remove`'s buffer, the oldest free one queued.
- So the surface Chromium exports can be CAPTURE buffer `i` only if each picture is steered into its
  target's buffer. To probe: after the start, queue a buffer back only when its surface is the next
  target, just before that packet.
- The probe, a Python client of `/dev/video2` on the M20 (released 6.18.68-1, without `0084`): every
  CAPTURE buffer queued at the start, then after each had come out once, one buffer given back just
  before each packet, the one out longest. A synthetic 1080p HEVC (x265, 3 B-frames, AUDs), 15
  buffers, minimum 7: 88 pictures, 64 steered, none in its buffer; each landed in the buffer given
  back 4 to 8 packets earlier, the free buffers already queued taken first. VP9 (24 buffers,
  minimum 16) stalled in the probe's own wait loop after CAPTURE was set up; not followed, as VP9
  takes its buffer by the same call.
- Chromium 156's `media/gpu/vaapi/vaapi_video_decoder.cc`: its frame pool's allocator creates a VA
  surface, exports it once (`ExportVASurfaceAsNativePixmapDmaBuf`) and wraps the dma-buf as a pool
  frame; `CreateSurface` then maps the surface ID to that frame (`allocated_va_surfaces_`,
  `output_frames_`). A surface's memory is fixed for the pool's life.
- A draft that bound each packet to the CAPTURE buffer queued just before it (HEVC, VP9, H.264
  multi, over HEAD's 76 vdec patches on v6.18.68) was dropped unbuilt: the owner's decision is no
  binding in `meson-codecs`.

## 2026-12-18: Chromium's own V4L2 decoder on the M20

- Debian's arm64 Chromium 156 is built with `use_v4l2_codec=true` beside `use_vaapi=true`
  (`debian/rules`); `media/base/decoder.cc` picks V4L2 over VA with `PreferV4L2VideoAcceleration`,
  off by default. Its stateful decoder is `V4L2StatefulVideoDecoder`, picked where the decoder lists
  H.264, VP8 or VP9 as a stateful format.
- The M20, released 6.18.68-1, the feature added by a temporary `/etc/chromium.d` file:
  `browser.py --only '^h264-1080p60$'`, 10 of 10 plays never report. The GPU process holds
  `/dev/video2` and not the VA driver's node.
- One play by hand with `--vmodule=*v4l2*=4,video_decoder_pipeline=3`: the source change comes,
  CAPTURE reads `NM12` 1920x1080, 11 buffers wanted; the pipeline logs `Initializing ImageProcessor`
  and CAPTURE stays at 0 buffers while OUTPUT fills to 13 of 16.
- `video_decoder_pipeline.cc`: on Linux without VA's allocator, a CAPTURE format the renderer takes
  (`NV12`) lets the driver allocate and keeps the map; any other sets up an image processor.
  `v4l2-ctl --list-formats` per coded format on the M20: `NM12` for every codec, `AMF8`/`AMFA` too
  for HEVC and VP9, `YM12` for MPEG-4 and MJPEG; no single-buffer `NV12`.
- Why: meson-vdec's single-buffer `NV12` reports the visible height while `set_canvas_nv12` puts
  chroma at `get_output_size`, the height aligned (1088 for 1080): the bring-up's "chroma 8 rows
  low", after which GXLX2 kept `NM12` alone.

## 2026-12-18: patch 10 on the HK1's next2

- The HK1 on 7.3.9 next2 by `kexec_once.py`, Debian's Chromium 156.0.8078.149 patched on the box by
  `patch.py` (one byte from the installed one), `browser.py --only '^vp9-4k60$'`, six rounds of ten:
  every play decoded 58.7 to 60.2 a second, the clock 1.00x, 0 waits. `160px` showed 56.4 to 58.9;
  `page` 47.5 to 57.6, 0.8 to 1.4 dropped a second.
- Every play is `UNTESTED: no screen`: the HK1 runs no greetd, so `browser.py` plays in a headless
  labwc and counts no flips. Forcing HDMI on with the BOE EDID changes nothing for that. The 6.1
  numbers for patch 10 were headless too.
- One `fullscreen` play failed once, not in full screen at its report, while the EDID override had
  just put a connector up; not seen in the other 59.

## 2026-12-18: Chromium's V4L2 decoder with single-buffer NV12 on the M20

- meson-codecs 0085 (single-plane NV12 reports its coded height) and 0086 (GXLX2 H.264 offers NV12),
  on 6.18.68-tvb-meson64-debug by `kexec_once.py`: H.264 lists `NM12` and `NV12`.
- `browser.py --only '^h264-1080p60$'`: 10 of 10 plays on `V4L2StatefulVideoDecoder`, 59.7 to 60.0
  decoded a second, clock 1.00x; before, 0 of 10. Headless: the M20 runs no desktop.
- A round of HEVC and VP9 1080p60, H.264 4K30, HEVC and VP9 4K60, stopped in VP9 as each play waited
  out its timeout. Per play log: H.264 4K30 offered `NM12,NV12` and chose a format in 10 of 10, no
  image processor; VP9 offered `NM12` alone and stalled; HEVC never reached the stateful decoder (no
  CAPTURE line in 20 of 20). The logs were removed with the run's directory before they were
  fetched: the counts are from the box.
- The VA suite on the same kernel failed `vc1-ap` at 13.5 dB, exact the same evening without the two
  patches. VC-1 offers `NM12` alone and reports 704x480 on the patched kernel, a path 0085 does not
  change: a rerun on it and on the released kernel decides.
- VP9 writes its uncompressed picture through the SAO addresses only for `NV12M`; 0087 and 0088 give
  single-plane `NV12` the same write, chroma at the reported pitch times the coded height (the HEVC
  core's pitch is 32-aligned, the output size's width 64), and offer it on GXLX2.

## 2026-12-18: HEVC and VP9 through Chromium's V4L2 decoder on the M20

- 6.18.68-tvb-meson64-debug with meson-codecs 0083 to 0089: HEVC and VP9 list `NV12`; Chromium
  (patch 11 for HEVC, `PreferV4L2VideoAcceleration`) chose `NV12` in every play, no image processor.
  Plays: HEVC 1080p60 2 of 10, VP9 1080p60 6 of 10, both 4K60 0 of 10; each failure logged
  `Failed to allocate enough CAPTURE buffers, requested= 10 actual= 4`.
- Mid-play, CMA at its lowest (13 MB of 512 free): 5 dma-bufs (4 x 3.5 MB `drm`, one 4 KB), one
  decoder fd. `echo 1 > /proc/sys/vm/drop_caches`: Cached 1263 to 382 MB, CmaFree 13 to 236 MB,
  AnonPages unchanged. Page cache holds the CMA; meson-codecs 0039 counts only free CMA pages.
- The rest of that HEVC 1080p60 round, after the drop: 9 of 10 started; 6 decoded 59.9 to 60.3 a
  second; overlay 0.0, fullscreen 16.4 and MSE full 5.8, with no kernel error and CAPTURE set up
  (`NV12`, 10 slots, the driver wanting 7). The one failure, before the drop, got 9 of 10: Chromium
  gives up one buffer short.

## 2026-12-18: the HEVC stall in Chromium's V4L2 decoder, on the M20

- Revised meson-codecs 0039 (CAPTURE up to the codec's maximum): 40 of 40 HEVC and VP9 plays got
  their buffers with no `drop_caches`. VP9 1080p60 10 of 10 at 59.9 to 60.4 decoded a second, VP9
  4K60 10 of 10 at 55.8 to 60.7. HEVC stalled in 12 of 20, at 0, about 6 or about 16.
- Chromium at `v4l2_stateful_video_decoder=4`, a stalled play: OUTPUT 2 of 2 and CAPTURE 4 of 10
  queued to the driver, 12 frames decoded, then none. Chromium is not starving the decoder.
- `meson_vdec` dynamic debug, the first stalled play: pictures 0 to 12 decoded, 0 to 9 output; 10
  and 12 wait on 11 for display order. Then no packet entered the parser for 15 s, with both OUTPUT
  buffers queued; the stop gave back buffers 7 and 9 (pictures 10 and 12).
- Frame-based HEVC takes a packet only with a CAPTURE buffer ready. Of the 4 queued, 2 hold the
  reordered pictures; the other 2 were not ready. `codec_hevc_hold_capture_buf` keeps a returned
  buffer still referenced. HEVC reports `min_buffers` = the DPB size, 7; H.264 reports refs + 5. Not
  measured: how many buffers were held back at the stall.
- meson-codecs 0090's prints (`held reference`, `input waits`), one HEVC 1080p60 round on the M20:
  at most 2 references held back (896 times 1, 557 times 2); input waited 2,176 times with 0 CAPTURE
  ready and 2 to 4 pending, each wait cleared. The decoder stays inside the 7 it reports
  (`max_dec_pic_buffering` 4 + 1 + `HEVC_DPB_BUFFER_MARGIN` 2), so a larger minimum is no fix.
- No play deadlocked this round. The slow ones (`full` 16.4 a second, `mse.full` 5.8) were Chromium
  asking for little: the `full` play's 15 s fed 315 packets, the decoder showed 311, then the test
  closed the browser. They are the layouts that paint 0 frames with no screen; VP9 in the same
  layouts decodes 60. The earlier round's play that stopped taking input is not reproduced here.
- The M20 had no desktop all day: after each kexec greetd's greeter exited within 3 s, 5 times, and
  greetd stopped at its start limit; `browser.py` read the missing session as no screen. Restarted
  once, the greeter came up; `art` logged in by a `/run` greetd config, HDMI forced on with
  `edid-boe-2256x1504.bin`.
- On screen, the same build: HEVC and VP9 1080p60 pass 10 of 10 each, 59.2 to 60.0 of 60 shown,
  every layout. The headless slow layouts were the missing screen. 4K60 fails in all 20: 16.8 to
  40.9 shown, 47 to 59.8 decoded, 7 to 24 dropped a second, composited on Mali-450; HEVC MSE full
  screen decoded nothing once.
- The greeter on cold boots of the M20's released 6.18.68: one got through on greetd's fifth start,
  one stopped at the start limit, so a kexec is not the cause. Its output, through a temporary
  greetd config running `labwc -d`: at boot HDMI-A-1, no EDID ("Failed to parse EDID", 1024x768
  fallback), flips connected and disconnected about every 0.27 s; each greeter ends after a
  disconnect, gtkgreet logging `GLib-GObject-CRITICAL ... invalid (NULL) class pointer` before the
  compositor reports `Connection reset by peer`. Later in the boot the status settles to mostly
  disconnected.
- gtkgreet 0.8 (Debian's `0.8-1+b1`) with `-l` under a headless labwc on the M20, as `art`:
  `wlr-randr --output HEADLESS-1 --off` ended it with SIGSEGV, exit 139; under gdb the same step
  ended it normally. Its `reload_outputs` destroys the window of a monitor gone, and nothing holds
  its `GtkApplication`, which ends with its last window. Upstream's head (`347f0c9`) is the same.

## 2026-12-18: `chromium-gles2` with patches 10 and 11, 4K60 on 6.1

- Built by `./build.sh package packages/desktop/chromium-gles2` (held). On the M2 Plus its patched
  binary is byte-identical to `patch.py` run on `chromium.debian`, patch 11's site among those
  patched.
- 6.1.172, a desktop logged in by a `/run` greetd config, HDMI forced on with
  `edid-boe-2256x1504.bin`, `browser.py --only '4k60$'` then three `^vp9-4k60$` rounds:
  - M2 Plus: H.264 59.9 to 60.0, HEVC 59.7 to 60.0, VP9 59.5 to 60.0; VP9 30 more 59.6 to 60.0.
  - 3518D: H.264 58.6 to 60.0, HEVC 57.3 to 60.0, VP9 57.7 to 59.7; VP9 30 more 57.6 to 60.0.
- VP9 4K60: 80 of 80 pass, where before patch 10 10 of 188 plays fell under 57.
- The same 4K60 round on each kernel line's build of the day, by kexec, matched modules swapped into
  `/lib/modules` (the old sets kept beside as `.old0629` and `.pkg1214`), then back to 6.1:
  - The M2 Plus on `rk35xx-next` 6.12.69 (built 15:19, 830e255's fixes): 30 of 30, H.264 59.6 to
    60.1, HEVC 59.9 to 60.0, VP9 59.1 to 60.0. The 6.12.69 installed before was a 2026-06-29 local
    build with no `/dev/mpp_service`; no result taken on it.
  - The 3518D on next2 7.3.9 (imports, Rocket NPU, its committed next2 tree): 28 of 30, H.264 57.5
    to 60.0, HEVC 59.1 to 59.9, VP9 58.4 to 59.8; HEVC full screen 56.5 (4.2 dropped a second); VP9
    `full` 0.0 shown, 0 page frames, 59.8 decoded, Chromium's log clean. `rocket.ko` present,
    unbound: the RK3528 has no NPU. tvbian-kernel put each box's installed module set back
    afterwards; the day's sets stay in `/var/tmp/next-0418` and `next2-0418`.

## 2026-12-18: the H313's Chromium 4K60, where the CPU goes

- `perf record -a -g -F 499` for 8 s of HEVC 4K60 `full` (22.2 shown, 57.3 decoded), 6.18.68,
  `chromium-dbgsym`: by thread `chromium` (main threads) 17.2 %, `ThreadPoolSingl` (the decoder)
  15.9 %, `Media` 12.1 %, `Chrome_ChildIOT` 9.8 %, `VizCompositorTh` 9.0 %, labwc 5.9 %; idle 1.7 %.
  By object Chromium 49.5 %, kernel 36.4 %, libc 8.3 %, the VA driver 0.4 %.
- Flat: `partition_alloc` and the task scheduler lead Chromium's own symbols at about 1 % each; the
  kernel's `finish_task_switch` 7.8 %, `_raw_spin_unlock_irqrestore` 5.1 %. Inclusive, the decoder
  thread's `H265Decoder::Decode` 8.6 % and mojo `Transmit` 6.4 %; a main thread's
  `Connector::ReadAllAvailableMessages` 14.8 %; `Media`'s `SendMessage` 7 %, futex 4.8 %.
- `--in-process-gpu`, one HEVC round: 11.1 to 27.2 shown (without it 22.0 to 51.4), decoding 52.6 to
  60.0. A dead end.

## 2026-12-18: Sunshine at 4K60 on the M2 Plus

- A 4K60 test screen: `qemu-edid -x 3840 -y 2160` alone leaves 3840x2160 out of the mode list (no
  CTA block, so DVI's clock limit); with its first timing set to CTA's VIC 97 (594 MHz) and a CTA
  block of VICs 97, 16, 4, an HDMI VSDB and an HF-VSDB at 600 MHz, VOP2 runs 3840x2160p60 at
  `dclk_vop0` 594 MHz. Kept as `tools/validate/edid-qemu-3840x2160.bin`.
- `stream.py`, 6.1.172, Moonlight at 1920x1080: at 2256x1504 58.5 received, 55.4 new pictures, all
  pass; at 3840x2160 received 58.8, 59.0, 53.1 and new pictures 42.8, 50.1, 46.2. Moonlight's frames
  lost to the network 0.7 to 6.8 % between runs.
- Sunshine captures NV12 at 1920x1080 through the writeback, scaled there, `hevc_vaapi` on rkmpp.
- `mpv` alone on the 4K screen: 0 drops in 15 s. During a stream: 12 in 30 s, now counted by
  `stream.py` (its counter restarts at each loop of the clip, so a poller on the box sums it).
- Is that loss the box's Wi-Fi (SWT6621S, 6.1.172, -36 dBm, 5.5 GHz, power save off)? Both ends are
  on Wi-Fi. UDP from the box to the Mac (`iperf3`, then a paced sender: N packets of 1400 bytes back
  to back every 1/60 s): steady 20 and 100 Mbit/s 0 %; bursts of 30, 60 and 200 for 15 s 0 % (200 is
  134 Mbit/s); bursts of 60 for 60 s 0.02 %. The link saturates near 95 Mbit/s steady.
  `iperf3 -b 20M/N` does not pace: it sent about 190 Mbit/s.
- Across a 4K stream: UDP send-buffer errors 0, the qdisc 0 dropped, `wlan0` 7 of 24414 dropped;
  that stream lost 0 % of its frames. No sign of the driver; the Mac's side is uncounted.
- The capture alone, `wbcopy pool:4` (the H313's 2026-12-16 build), the stream clip in `mpv` on the
  4K screen: 1920x1080 40.1 and 39.3 a second, copy 15.3 and 15.7 ms mean, 1 in flight; 2 in flight
  40.0, 417 refused. 960x540 refused every copy. Its frame-number reading says 0.1 new a second
  here, which `stream.py`'s 42.8 to 50.1 contradicts: its bars are read in the wrong place on this
  geometry, so that column is ignored.
- At 2256x1504 Sunshine captured 1120x752, not 1080p (its log): the earlier 55.4 of 58.5 is a
  smaller picture, not a like-for-like baseline. `wbcopy` there refused 1920x1080 and 1616x1080.
- More `wbcopy` sizes on the 4K screen: 3840x2160 40.0 a second, copy 13.0 ms mean, 0 refused;
  1920x1080 40.0, 15.3 ms; 2560x1440 refused every copy. The writeback takes the output whole or
  halved, and four times the pixels keep the same rate.

## 2026-12-19: gtkgreet through a screen that goes

Under a headless labwc on the M2 Plus (6.1.172), `gtkgreet -l -c true` as the greeter runs it.

- First probe: `wlr-randr --output HEADLESS-1 --off` as soon as `gtkgreet` appeared. Debian's
  0.8-1+b1 and ours with `g_application_hold` both died with SIGSEGV (139), the core in
  `layer_surface_set_monitor`. The hold looked useless.
- gtk-layer-shell 0.9.1 lists "handle monitors appearing and disappearing more correctly" (PR #198,
  four commits); Debian has 0.9.0. Built with them: still 139 in 2 of 3, 0 in the third. A wrong
  turn: dropped.
- The probe was the wrong case: off within 0.5 s of the start, before the first window is mapped.
  With 3 s first: Debian's gtkgreet exits 0 in 3 of 3 (the app ends with its last window); with the
  hold it stays up through off and on in 3 of 3 on either library, its window drawn again (`grim`:
  11462 bytes, against 3079 for the empty screen).
- The M20's case, 20 off/on flaps 0.27 s apart from the greeter's start: Debian's 0 of 5 alive, ours
  5 of 5 alive and drawn, on either library. The crash in the first instant stays, Low.

## 2026-12-22: gtkgreet on the M20's boot

The release had taken the held desktop stack off every box: with `tvb-desktop` gone, so was its
greetd drop-in, and greetd ran Debian's `agreety` on VT 7. That was the "greetd fails" reported
after the regression, not the kernel. The stack rebuilt and put back (14 packages, `apt-get -s`
first: 0 removed), the M20 on 6.18.70, HDMI flapping at boot with nothing plugged in:

| gtkgreet        | Boots         | Reached the greeter | Exits a boot          |
| --------------- | ------------- | ------------------- | --------------------- |
| ours            | 4 reboots     | 4                   | 1, 1, 2, 2            |
| ours            | 2 port cycles | 2                   | 1, 1                  |
| Debian 0.8-1+b1 | 2 reboots     | 0                   | 5, then greetd failed |

Each boot logged 19 to 46 hotplug runs of `tvb-front-panel`. The exits left are gtkgreet's own, then
`greeter.sh`'s `labwc --exit`; the first-instant crash seen under headless labwc is the likely one.

## 2026-12-22: HEVC 4K60 on the H313: mpv short of bandwidth, Chromium not

The H313 on 6.18.70, the held stack of 2026-12-22, its session at 2256x1504, `browser.py` and mpv on
the same 4K60 HEVC clip:

| Player                                        | Shown a second     | Decoded a second |
| --------------------------------------------- | ------------------ | ---------------- |
| Chromium, full window / full screen / overlay | 19.8 / 22.5 / 22.7 | 57.7 to 60.2     |
| Chromium, 160 px                              | 47.3               | 59.7             |
| mpv `dmabuf-wayland`, 600 frames              | 242 shown          |                  |
| mpv `gpu`, 600 frames                         | 289 shown          |                  |

Mid-play Chromium runs no video-decoder process: the decoder is in its GPU process (83 % of a core),
the renderer 110 %. Decoding to null through VA: 57.7 fps alone, 46.4 beside one core copying a 64
MB buffer, 58.0 alone again. The DRAM is at the factory's 600 MHz.

First read as one bandwidth limit for every player: wrong. Those timings are linear, and Chromium
decodes AFBC (`TVB_VA_AFBC=1`, set by `tvb-va-driver`). Sampled during its play, the 3840x2160 plane
is `YU08`, modifier `0x800000000000061`, and `full` shows 22.2 of 60 all the same.

| HEVC 4K60                     | Linear          | `TVB_VA_AFBC=1`   |
| ----------------------------- | --------------- | ----------------- |
| To null                       | 57.8 fps        | 73.1 fps          |
| To null, one core copying     | 46.4 fps        | 57.1 fps          |
| mpv `dmabuf-wayland`, dropped | 358, 437 of 600 | no frame reported |
| mpv `gpu`, dropped            | 311, 309 of 600 | 425 of 600        |

A plane switched off keeps its old `src-pos` in the DRM state file: only one with a framebuffer says
what is shown.

mpv refuses the AFBC picture itself: "Format 'YU08' with modifier '(0800000000000061)' is not
supported by the compositor". `vo_wayland_valid_format` reads the compositor's default feedback, and
Panfrost cannot draw AFBC YUV (`patches/mesa/README.md`). A throwaway mpv 0.40.0 that takes that
modifier, run from `/var/tmp`, HEVC 4K60 full screen by `dmabuf-wayland`; in the first two rounds
the picture was seen on its plane as `YU08`, with a framebuffer:

| Run    | Dropped of 600 | After the first second            |
| ------ | -------------- | --------------------------------- |
| Linear | 432, 429, 429  | 390 in the third, the one sampled |
| AFBC   | 50, 46, 45, 51 | 0 and 1 in the last two, sampled  |

Frames counted by mpv, the picture not looked at by a person. A linear `--vo=gpu` play in the same
session logged a Panfrost page fault.

Chromium 156 on the same clip, now a bare looping `<video>` in a kiosk page: the screen's flips by
the kernel's DRM trace over 10 s, from 18 s after the start, plays interleaved:

| Page                                   | Flips a second         | CPU idle           |
| -------------------------------------- | ---------------------- | ------------------ |
| `requestVideoFrameCallback` each frame | 27.5, 26.5             | 5.6, 4.6 %         |
| The same and `browser.py`'s logging    | 27.9, 26.5             | 5.7, 4.3 %         |
| Bare                                   | 37.8, 35.6, 36.8, 38.3 | 11.2 down to 7.3 % |
| Bare, `muted`                          | 37.6, 36.8             | 10.7, 10.0 %       |
| Bare, `--audio-buffer-size=4096`       | 41.7, 42.2             | 17.4, 17.9 %       |
| Bare, the clip without its audio track | 47.3, 46.9, 47.4       | 20.8 to 21.5 %     |

The first round of plays read 0 flips: `browser.py` leaves the trace's `tracing_on` at 0. The sound
goes through PipeWire at 1024 samples; Chromium's `Media` thread wakes 153 times a second,
`pipewire-pulse` 167, the two data loops 132 and 69.

`browser.py` without its callback, the same session: HEVC 4K60 `full` 33.8, `160px` 50.6, `overlay`
24.4, `fullscreen` 24.6, `page` 22.1; through MSE 39.8, 54.6, 32.5, 31.0, 25.3. H.264 1080p60 47.6
to 51.2 in all ten. The spacing of the flips over 10 s, H.264 1080p60, full screen:

| Play                                 | Flips a second         | CPU idle   | One refresh late |
| ------------------------------------ | ---------------------- | ---------- | ---------------- |
| mpv                                  | 59.8                   | 80 %       | 2                |
| Chromium, `ondemand`                 | 51.1, 50.2, 51.0, 50.9 | 30 to 31 % | 70, 77, 71, 78   |
| Chromium, `performance`              | 51.0, 50.6             | 34 %       | 77, 73           |
| Chromium, the clip without its sound | 52.7                   | 39 %       | 64               |

The owner's choice: mpv in AFBC windowed and full screen. The throwaway mpv, windowed at half the
screen, the planes read from the DRM state, ten times over 5 s:

| Window at 1127x633                  | The video's plane | Dropped in 5 s |
| ----------------------------------- | ----------------- | -------------- |
| HEVC 4K60, linear                   | NV12              | 151            |
| HEVC 4K60, AFBC                     | none              | not counted    |
| HEVC 1080p60, AFBC                  | YU08, AFBC        | 0              |
| The same beside a second AFBC video | the first's alone | 0              |

Kernel `0096` refuses the 4K window: the scaler cannot shrink it that far and AFBC skips the coarse
stage. Chromium meets the same today, its HEVC pictures AFBC: 4K at `50vw` and 160 px and 1080p at
160 px have no plane, and grim, which then sees all there is, shows a white or black rectangle.
1080p at `50vw` and 4K at `100vw` are on a plane.

Wrong turn: Mesa 25.2's AFBC YUV support as the fix. 4 of its 18 commits apply to 25.0.7, so
Debian's 26.1.6 from `trixie-backports` was unpacked in `/var/tmp` on the H313 instead. EGL there
lists `YU08` and no AFBC modifier for any format. The GPU's `AFBC_FEATURES` reads 0x10001, which
Mesa takes as built without AFBC. With an `LD_PRELOAD` shim answering 0, EGL lists AFBC for `YU08`,
and a headless labwc drawing mpv's 4K AFBC frame logs `js fault, DATA_INVALID_FAULT` and shows
black, the pointer gone too; without the shim, and on our Mesa, black with the pointer; the linear
frame is right.

The VA driver keeping 1080p linear, tried on both decoders of the request backend. Chromium, a bare
page at 2256x1504, flips a second and CPU idle:

| 1080p60, full width         | AFBC       | Linear              |
| --------------------------- | ---------- | ------------------- |
| H313, Cedrus, HEVC          | 56.8, 41 % | 52.1 and 52.8, 34 % |
| H313, Cedrus, VP9           | 58.8, 47 % | 53.5, 39 %          |
| 3518D, rkvdec, 7.3.10, HEVC | 59.7, 65 % | 57.6, 56 %          |
| 3518D, rkvdec, 7.3.10, VP9  | 58.2, 69 % | 58.3, 62 %          |

On the H313 the 160 px player shows its picture in linear, a rectangle in AFBC. On the 3518D the
AFBC one has a plane, 240x135, so linear only costs there: the limit is Cedrus's alone. At the
limit, 1920x1080 (1088 coded) is NV12 on its plane, 1920x1096 and 4K are AFBC. The 3518D, entered by
kexec from 6.1.172, keeps its AFBC at 1080p with the driver as committed.

## 2026-12-22: mpv in AFBC where a plane takes it

labwc `0003` and mpv `0002`, the H313 on 6.18.70 at 2256x1504. labwc's answers for a 3840x2160
video: offered at 2256x1269 and 2028x1140, not at 80 % or half the screen; never for 1080p.

| H313      | Linear, mpv's count | `desktop.py` after                     |
| --------- | ------------------- | -------------------------------------- |
| HEVC 4K60 | 358 to 437 of 600   | 0 of 600, 31 in the first 3 s, in AFBC |
| VP9 4K60  | not measured        | 0 of 600, 40 in the first 3 s, in AFBC |

From full screen to a small window the first new frame comes 0.7 to 2.1 s after the offer ends, six
plays, by mpv's log; the window is then linear and drops about 40 a second. Timing it by grim misled
twice: one screenshot takes 2.6 s there.

The first mpv `0002` started its decoder before the seek: VP9 4K30 fell back to software. On the M2
Plus nothing switches: the MPP backend refuses the modifier. Its VP9 4K60, six plays each, dropped
95 to 211 of 600 with the old labwc and mpv and 153 to 192 with the new, all in the first 2 to 5 s.
labwc's test there takes 33 ms, once a video.

## 2026-12-22: why Chromium's 1080p60 is late on the H313

A `--trace-startup` of the bare page with the kernel's flips on the same clock, H.264 1080p60, 6 s,
the trace itself lowering it to 36 a second. 232 times Chromium marked `Swap throttled`, two swaps
pending of two. By the trace, median and 90th percentile:

| Step                                   | ms         |
| -------------------------------------- | ---------- |
| draw to the Wayland commit             | 8.3, 18.7  |
| commit to the next flip                | 9.7, 19.2  |
| commit to the swap acknowledged        | 13.3, 30.7 |
| flip to the presentation feedback read | 3.5, 9.8   |

What did not close it, bare page, flips a second:

| Change                                                                   | With                                        | Without                |
| ------------------------------------------------------------------------ | ------------------------------------------- | ---------------------- |
| Limit of 3: `mov w0, #3` at `0xd7f0de4` of 156.0.8078.159, by bind mount | 52.1; then GPU process crashes, 3.6 and 4.0 | 49.9, 50.4, 50.4       |
| The same, HEVC 4K60                                                      | crashed; 32.2                               | 33.1, 35.9             |
| labwc and Chromium's display threads at nice -10                         | 49.5, 48.3, 49.8                            | 48.7, 50.6, 50.6, 50.8 |

`perf` over a linear HEVC 1080p60 play finds no hot function: `memcpy` 3 % in all, the kernel 40 %,
in thread switches. No switch in this Chromium sets the limit but `--double-buffer-compositing`,
which lowers it.

The same play in linear and in AFBC, the AFBC by the VA driver of that morning bind-mounted, traced
in `viz,gpu,wayland,ozone` alone, which leaves the rate as it is; two rounds each, median and 90th
percentile in ms:

| HEVC 1080p60, 2256x1504 | Linear                   | AFBC                     |
| ----------------------- | ------------------------ | ------------------------ |
| flips a second          | 50.3, 51.1               | 55.0, 54.6               |
| draw to commit          | 4.3 / 14.3, 4.6 / 12.3   | 4.1 / 11.0, 4.2 / 12.1   |
| commit to flip          | 9.3 / 17.1, 8.8 / 16.6   | 8.8 / 16.0, 9.0 / 15.0   |
| commit to acknowledged  | 12.5 / 22.1, 12.3 / 20.4 | 12.3 / 18.5, 11.9 / 17.2 |

The screen's own reads count too. The bare page, flips a second, two interleaved rounds:

| Clip          | 2256x1504, scale 1.5 | 1920x1080, scale 1 |
| ------------- | -------------------- | ------------------ |
| H.264 1080p60 | 50.8, 51.1           | 52.1, 52.4         |
| HEVC 1080p60  | 52.1, 52.1           | 54.3, 54.6         |
| VP9 1080p60   | 52.3, 52.6           | 56.4, 55.9         |
| HEVC 4K60     | 33 to 36 (earlier)   | 49.9               |

`browser.py` now looks at the screen once a play's window is over: the video on a plane, or else
three of testsrc2's bars in a screenshot. Chromium, HEVC, both boxes at 2256x1504, ten layouts each:

| Clip         | H313, 6.18.70                         | M2 Plus, 6.1.172                     |
| ------------ | ------------------------------------- | ------------------------------------ |
| HEVC 1080p60 | file 51.0 to 53.7, MSE 58.0 to 59.9   | 59.7 to 60.0, one underrun at 160 px |
| HEVC 4K60    | 20.6 to 43.0; no picture: 160px, page | 59.8 to 60.0; no picture: 160px      |

The plays without a picture counted 22.5 to 60.0 flips a second.

## 2026-12-22: scale and standby, on the 3518D

6.1.172, synthetic EDIDs. A screen plugged in after login already got its scale: kanshi reruns
`scale-outputs`. An EDID giving its aspect ratio as its size (160x90 mm) got 2048x1152 at 2.5, now
its own mode at 1; a 145x95 mm panel, which arrives as 140x100, a 4:3 mode at 2.25, now its own at
3.25.

A drop of the connector for 0.5 s and its return cost 5.0 s of CPU, now 1.9 s. swaybg drew
`wallpaper.svg` at its declared 3840 px in 3.3 s; declared 960 wide 0.39 s, 480 0.27 s, 240 0.24 s.
It is 480x270 now, 62 dB against the old picture, with 32 MB less memory. A hotplug event without a
drop costs nothing measurable.

## 2026-12-22: Chromium's decoder started anew in mid-play

The H313, Chromium 156.0.8078.159, 4K60 clips with a key frame every 2 s, a throwaway VA driver that
fails one decode when a flag file comes or goes and then decodes in the other layout. Unpatched, a
decode that fails after the first frame ends the video. `DecoderStream<video>::OnDecodeDone`'s last
branch sent to `ReinitializeDecoder` instead kept the failed decoder, first in the new list, with
its old frames: HEVC went on over stale pictures, VP9 failed, two pages of four crashed. Sent to
`BeginDecoderSelection` after `FinalizeDecoderSelection`, a new decoder comes: HEVC and H.264 went
on, one page crashed (HEVC to AFBC), not again in 13 more. VP9 needed its parser's refusal of a
frame between key frames, before the first one, taken as a frame to skip. Then 12 of 12: VP9 three
times each way, HEVC to AFBC four times, VP9 and H.264 in the 160 px player, their pictures in the
screenshots, back 0.5 to 2.4 s after the flag.

## 2026-12-22: 1080p60 on the M20

6.18.70, 2256x1504 by the BOE EDID, that day's stack. Chromium by `browser.py`, ten layouts a clip,
frames on screen of 60:

| Clip          | As shipped: VA, GPU       | V4L2 decoder and planes              |
| ------------- | ------------------------- | ------------------------------------ |
| H.264 1080p60 | 2 pass, the rest 20 to 30 | 9 pass, `fullscreen` 53.6            |
| HEVC 1080p60  | 2 pass, the rest 19 to 26 | 10 pass, 59.2 to 60.0                |
| VP9 1080p60   | 2 pass, the rest 19 to 26 | 10 pass, 58.1 to 60.0                |
| HEVC 4K60     | 4 to 8                    | 4 to 26, 2 MSE plays decoded nothing |

mpv by `dmabuf-wayland`, planes on, 12 s plays, drops after the first 3 s: 211, 30 and 63 for H.264,
HEVC and VP9 1080p60 with the VA driver's surfaces from `/dev/dma_heap/system`, 1, 0 and 0 with
`default_cma_region` bind-mounted over it, on `meson_overlay_plane`; HEVC 4K60 339. Planes alone
leave mpv composited.

Void: `/usr/bin/chromium` empties `CHROMIUM_FLAGS` before it reads `/etc/chromium.d`, so
`browser.py --env CHROMIUM_FLAGS=` reaches nothing. The H313's play without
`UseSurfaceLayerForVideo`, taken out above, tested nothing. A file in `/etc/chromium.d` does reach
it.

## 2026-12-22: no blank 4K video in Chromium, and 4K60 VP9 in mpv on the RK3528

labwc `0004`, the VA driver and Chromium patches 12 and 13, from packages. `browser.py`, HEVC and
VP9 4K60 and HEVC 1080p60, 30 plays a box: a picture in every one.

| 4K60, flips a second | H313, 6.18.70                          | M2 Plus, 6.1.172             |
| -------------------- | -------------------------------------- | ---------------------------- |
| `full` and larger    | HEVC 22.9 to 38.5, VP9 40.0 to 48.7    | all pass                     |
| `160px`              | 11.9 to 18.4, without a picture before | all pass, without one before |
| `page`               | 9.4 to 10.3, without a picture before  | all pass                     |

The M2 Plus passes 29 of 30, its miss the known underrun of HEVC 1080p60 at 160 px. The first labwc
`0004` took a video on its plane for one nothing showed, as the scene lists it between two
placements, and had it change layout every few seconds: 10 a second on the H313, 50 on the M2 Plus.

labwc `0003`'s test now trades the video's plane with a busy one: on the M2 Plus the desktop sits on
Cluster0, the one plane that takes AFBC, in most sessions, and AFBC was offered in 0 of 5; now in 5
of 5. mpv's VP9 4K60 there: 51 to 65 of 600 dropped in six plays, none after 3 s, against 104 to
224; by `desktop.py` 0 after 3 s. The 33 ms given above for this test came from a trace without a
test commit in it, and is void.

## 2026-12-22: the dock's own icons, Falkon's look, sound by name

On the 3518D (6.1.172), the desk drawn off screen on wlroots' headless backend.

- The dock's browser button was a compass that started Falkon, on a box without Falkon too. Each
  launcher now prints its icon only where its app is installed, and waybar hides one without an
  icon. GTK's own lookup from Python found the same icons, at 1.9 s a login on the M2 Plus.
- Falkon without `qt6-wayland` and `qt6-svg-plugins` ran on Xwayland with blank buttons and in Qt's
  theme; with both it has its icons, its tabs' close buttons and the desk's dark and light colours.
- ACP reads a comma in a jack's name as an index: `rockchip,hdmi` must be quoted.
- WirePlumber 0.5.8 turned an unplugged card off and found its profile "already set" on its return:
  HDMI gone after 1 of 24 replugs; with the profile pinned, 0 of 80.
- With no default sink mpv fails to start or hangs, hence the silent "No output".
- Stopping greetd leaves the desktop running, and `loginctl terminate-session` then does nothing,
  the session already closing; `systemctl stop session-<n>.scope` ends it.
- `tvb-appearance` recolours the bar and the dock as they run: waybar reloads its style as the file
  changes, one CSS file a user that imports the dark or the light one. `session_check.py` reads a
  pixel of the bar and the two processes' numbers, there and back twice, on the H313 (6.18.70).
- Chromium patch 12 as of `c29f9d86` stopped an H.264 file for good at its first switch of layout, 6
  of 6 on the M2 Plus (6.1.172): the file's parameter sets go out once a bitstream converter, and
  the new decoder got none. With a new converter on each restart, 12 of 12 plays go on, opened at
  140 px or shrunk to it and widened; `browser.py` passes H.264 4K60 in 10 of 10 layouts, 9 of 10
  before. HEVC and VP9 as before.
- The underrun at 160 px on the M2 Plus, 1080p60 AFBC on Cluster0, 12 s a play, the VOP's interrupts
  counted: 8× down 4 of 24 plays (HEVC 2 of 11, VP9 2 of 11, H.264 0 of 2), 7.9× 0 of 24, 7.1× and
  5.3× 0 of 6 each. Counting the kernel log's lines by position missed them all: its buffer wraps.
- A clip's loop is a seek, which starts a stopped H.264 file again and hides the stop from a test.

## 2026-12-22: YouTube on the H313

`youtube.py`, 6.18.70, 2256x1504, AFBC, the patched Chromium.

| Asked, mode   | Shown | Decoded | Dropped | Clock | CPU  | Played                   |
| ------------- | ----- | ------- | ------- | ----- | ---- | ------------------------ |
| 1080p, window | 28.2  | 55.2    | 28.6    | 0.84× | 96 % | VP9 1920x1080 at 60      |
| 1080p, full   | 31.1  | 56.4    | 29.9    | 0.79× | 96 % | VP9 1920x1080 at 60      |
| 2160p, window | 29.9  | 24.3    | 4.9     | 0.90× | 94 % | 640x360, no 4K picture   |
| 2160p, full   | 45.5  | 1.3     | 0.8     | 0.27× | 97 % | 3840x2160, nothing ahead |

By thread over 10 s, twice, at 1080p in a window, percent of a core: the page's main 86 and 65, its
thread pool 29 and 67, Chromium's browser process 51 and 39, its GPU process's main 47 and 49 and
`VizCompositorTh` 21 and 22, labwc 16 and 18.

The session check in a clean Debian had the bar dead all along: waybar 0.12.0 exits there without a
system bus, and `pgrep` counted what was left of it. It starts a bus now and counts the living; the
bar draws, and the switch between light and dark passes both ways.

In the logged-in session on the 3518D a bar recoloured as it ran kept Sunshine's tray icon of the
dark theme, white on the light bar: waybar 0.12.0 loads a tray icon again only as its app changes
it. So a switch starts the bar anew and recolours the dock alone as it runs.

VP9 4K60 in Chromium on the M2 Plus (6.1.172, 2026-12-22): 40 of 40 plays pass, 59.6 to 60.0 of 60
on screen. The shortfall of 2026-12-16, 4 of 21 rounds, was the muted video's null sink, which
`chromium-gles2`'s patch 10 took out two days later; none of the 80 VP9 plays recorded there since
fell short.

Sound on the H313 (6.18.70, the packaged `tvb-desktop`): its cards read Analog and HDMI. With
nothing saved HDMI is the default while the screen is connected and Analog while not, 3 of 3
replugs; Analog once chosen stays through a replug.

The M2 Plus on 6.1.172 with Cluster windows refusing exactly 8× down, by kexec: 1080p at 160 px 0 of
24 plays underran and 4K at 320 px 0 of 12, against 12 of 48 and 8 of 12; all fell back to linear
with a right picture, 59.4 to 59.9 and 53.2 to 57.6 a second. At 161, 322 and 1500 px 11 of 11 kept
the plane. Its sound cards read Analog, HDMI and S/PDIF.

`session.live.sound` checks the outputs' names and HDMI as the default while a screen is connected,
a user's own choice let be: right on the H313 and the 3518D with the screen on and off, and it fails
on the H313 without our WirePlumber rules and with HDMI ranked last.

## 2026-12-23: 8× down on 6.12, and the output a stream leaves

The M2 Plus on 6.12.69, by kexec from 6.1, AFBC on Cluster0 at exactly 8× down: released, 7 of 24
plays at 1080p and 7 of 12 at 4K underran; with 8× refused, 0 of 24 and 0 of 12, all drawn linear by
the GPU with a right picture, at three refused checks a play. A kexec from 6.12 reset the box once
more.

Sunshine's sound calls by `pactl` on the H313: a null sink made the default, then the earlier
default set back, leaves that one in `default.configured.audio.sink`. With no set-back and the null
sink gone, the default is HDMI as a TV comes on, or the Analog chosen before, after a restart of
WirePlumber too.

Sunshine `0011`, on the 3518D (6.1.172, PipeWire 1.4.2, WirePlumber 0.5.8) with a small program
around Sunshine's own `audio::capture()`: after two streams with the screen off and nothing chosen,
HDMI is the default as the screen comes on, a restart of WirePlumber between or not, where it stayed
on the other output before; an output the user chose is kept. Leaving out the set-back alone was not
enough: a saved null sink is taken again as soon as the next stream loads it, so a stream that keeps
the host's sound unloads them. A default saved by an earlier stream goes with `wpctl clear-default`,
once.

YouTube at 4K60 full screen on the H313 (6.18.70), sampled every 10 s for as long as it played, 150
s, on a new profile and again on the same one: the page's process alone takes 150 to 210 % of a core
throughout, and the profile's cache changes nothing. By `perf` with Chromium's symbols about 60 s
after the start, the page's main thread (21 % of all samples) scans and parses scripts, and its pool
(17 %) mostly marks and sweeps V8's heap. YouTube fell to 480p to 1080p by itself within a minute
and stopped the video after about 150 s.

next2 7.3.10 on the M2 Plus holds exactly 8× down on Cluster0: 0 of 24 plays at 1080p and 0 of 12 at
4K underran, the interrupt for it enabled and nothing logged, so mainline's VOP2 needs no refusal.
The first try hung the box, reset by its watchdog: it read the VOP's whole `registers` file under
`/sys/kernel/debug/regmap`.

The same page on the H313, `perf` 80 s into the play, 2026-12-23:

- V8 with 512 MB of old space to start and semi-spaces of 32 MB: 4 mark-compacts in a play against
  28, and no smoother, 1080p60 at 7 to 29 shown a second against 5 to 31.
- A new profile's play carries YouTube's service worker install: Chromium compiles and serializes
  its scripts whole (`GenerateFullCodeCache`, only while installing), 17 % of the box. On a profile
  where it was done that thread is idle, and 2160p60 shows 14 to 32 a second all the same.
- 426x240 at 30 in a window: 91 to 95 % CPU, the page's process 146 to 198 % of a core, the GPU
  process 77 to 107, the browser 48 to 74.

## 2026-12-23: the M20's video plane read back

The GXL's VPP reads one pixel of the blended picture: selector 2 (`VPP_MATRIX_CTRL` = `0x800`), the
position in `VPP_MATRIX_PROBE_POS` as x<<16 | y, 10-bit limited-range BT.709 in
`VPP_MATRIX_PROBE_COLOR`; `0x7000` is the reset value. On flat colours within one level, on markers
within two pixels.

With libliftoff on, a 1080p video in full screen was black: VD1 had it in its place, and the primary
plane over it alpha 255 there, 0 in a window (`kmsgrab`). wlroots leaves a black rect out of the
scene as its background is black already, labwc's punched one with it. At scale 1.5 only where
nothing lies over the video, at scale 1 in a window too. With punched rects let be: mpv and
Chromium, H.264, HEVC and VP9, windowed, full screen, under a window and under the pointer, 170 to
300 points a scene right, but for two single points that read right when repeated. The plays counted
as passes here before counted frames alone.

## 2026-12-23: what YouTube's page costs on the M2 Plus

6.1.172, 2160p60 VP9 in AFBC, 2256x1504, parts of the page hidden by a style sheet in turn within
one play, 6 s a row, after YouTube's own page has come:

| Mode        | As it is                           | Corners square                   | And the glow hidden               |
| ----------- | ---------------------------------- | -------------------------------- | --------------------------------- |
| Full screen | 13.6, 9.5 shown, 75 % dropped      | not run                          | 55.8, 59.2 shown, 12, 1 % dropped |
| Window      | 14.5, 14.6 shown, 65, 63 % dropped | 14.2 to 19.3, 56 to 68 % dropped | 54.6, 59.3 shown, 11, 1 % dropped |

- With its rounded corners the video in a window is on Cluster0 0 % of the time, without them 100 %,
  5 changes of 5; in full screen it is there either way.
- With the glow the GPU runs 86 to 148 jobs a second, without it 0 to 15. With its fade alone
  paused, 8 % dropped against 63. A redraw in full screen: 13 ms in Chromium's first pass, 14 to 20
  in its page's, 25 to 27 in labwc's copy, the GPU 96 % busy. The glow shows in bars of 78 px above
  and below the video on this 3:2 screen.
- The player's controls hidden or shown: no difference.
- On the H313 at 1080p60, before that page came: from a draw to the display's answer 34 ms (median),
  55 at the 90th percentile, the draw itself 3.4 ms of CPU; Chromium's display threads at nice -10
  or real-time gave no clear gain.
- Full screen on 16:9 screens (synthetic EDIDs, scale 1), the video on Cluster0 throughout, as it is
  and with the glow hidden: 1920x1080 42.4 and 30.6 shown, then 59.8 and 59.7; 3840x2160 22.1 and
  1.1, then 48.0 and 53.7, where the CPU is 81 to 89 % busy and the GPU nearly idle. A redraw at
  3840x2160: labwc 182 to 302 ms, Chromium 26 to 147.

The black video of the M20 on boxes that can put a video over the desktop, read by the display's
writeback with the video on its plane: VOP2 (the 3518D, 6.1.172) and DE33 (the H313, 6.18.70) show
an uncovered video right, as labwc puts it above the desktop; covered it goes below, and at scale 1
it was black under a window, the launcher and a page's own bar, 4K HEVC in AFBC on the H313 too. At
1.5 right. With `0004` fixed 60 of 60 captures right on the 3518D and 28 of 28 on the H313. The
H313's writeback takes NV12 at 1616x1080, not at 2256x1504.

The M20 on 6.18.70 with libliftoff on by `tvb-desktop`'s generator, the packages as built,
2256x1504: `browser.py` passes Chromium's 1080p60 in 30 of 30 plays, 57.7 to 60.0 of 60 on screen;
`desktop.py` drops 0 of 600 in H.264, HEVC and VP9 1080p60 after 3 s, on the plane. 4K is
composited: 104 of 300 and 276 of 600 dropped in HEVC, 112 and 290 in VP9.

`desktop.py` reads the blended picture since `ff7940af`: on the 3518D 9 of 9 right with wlroots
`0004` fixed, 3 black without. Chromium there, 1080p H.264 at scale 1, eight layouts of a page by
the writeback: the three with the video whole are right and on a plane, scrolled or not; the five
with it partly cut off, one by a single pixel, are black and on none. Three of those with
`TVB_VA_AFBC=0` are right, drawn by the GPU.

`desktop.py` on the H313 (6.18.70, the packages of that night, 2256x1504): the picture right in 9 of
9 cases, covered and not, at scale 1 and 1.5; mpv drops none of 600 after 3 s in HEVC and VP9 4K60,
on the plane in AFBC, nor in H.264 and HEVC 1080p60, one in VP9 1080p60.

YouTube's own page on the H313 (6.18.70, 2256x1504 at 1.5), full screen by its button, the glow
shown and hidden in turn, 6 s a row: 1080p60 12.0, 11.5, 12.0 shown a second, 58 to 60 decoded, CPU
99 %; asked for 2160p it played 720p and 1080p, 21.3, 23.6, 16.4 and 17.3 shown. The button was
pressed before YouTube's own page had come, which leaves the watch page on screen, the video
1047x589 of 1504x1002, on no plane in any row; the M2 Plus does the same so, and takes the real
layout when it is pressed after: these rows say nothing of a real full screen. The page takes 42 to
69 s to come.

labwc showing a full-screen page's own buffer over its video (a build of `0005` in review), YouTube
2160p60 on its own page on the M2 Plus (6.1.172), switched within one play: on a 1920x1080 screen
52.5 and 57.7 shown a second against 25.6 and 41.5; at 3840x2160 5.4 to 16.9 against 1.1 to 3.8,
Chromium's redraw going from 29 to 317 ms as labwc's 187 ms copy goes. The 2256x1504 panel does not
gain: the video leaves bars. Read by the writeback the colours are right, under a menu, a terminal
and the lock screen too.

Chromium's patch 14 cuts every clipped candidate to what shows: on the 3518D, scrolling past a 1080p
video at 1.5, the video is black in 2 of 221 captures against 117 of 219, at scale 1 in 0 of 220;
cut at any side or by its box it is right and on its plane in H.264, HEVC, VP9 and 4K60 HEVC, its
edges within 0.5 px at scale 1 and 2 px at 1.5. Mesa logs `fixed-rate compression not enabled` each
time Chromium draws an AFBC picture itself.

labwc `0005` from its recipe, `youtube.py` as it waits for YouTube's own page (`2a98ace7`), full
screen on a 1920x1080 screen: the M2 Plus shows 48.9 and 45.7 of 60 at 2160p60, 37.5 with the labwc
before; the H313 23.5 at 1080p60. Chromium closed in full screen 20 times of 20 without harm, a
notification over the page shown. In YouTube's real full screen the H313 (2256x1504, the labwc
before) shows 1080p60 at 11.8 to 20.7 with the glow and 26.7 to 36.2 without, the video on its
plane, the CPU at 94 to 99 %.

The 3518D (6.1.172) with our mpv and labwc `0005`: `desktop.py` passes all it runs, 4K60 HEVC and
VP9 0 of 600 dropped in AFBC. The black beside a video there: in every capture with the 2256-wide
desktop on Esmart2 and the video ending at 2160, never with it on Esmart0; clean with the video
ending at 2047, black from 2056, linear and AFBC alike.

`chromium-gles2` 15 (`a7429795`), `youtube.py` full screen, the page whole, with it and without: the
M2 Plus at 1920x1080, 2160p60: 58.0 and 59.1 shown, 47.6 and 49.9; at 3840x2160: 28.5 and 40.1, 4.5
and 4.9; the H313 at 1920x1080, 1080p60: 34.1 and 33.9, 27.0. The package as built: 57.5. Uncovering
the page behind a video, in linear, right by the writeback in every case over three rounds. lima's
heap grew in 313 of 313 calls, no `gp task error` meanwhile.

The H313 (6.18.70) with `chromium-gles2` 14: scrolling past a 1080p H.264 video, no black in 102
captures at scale 1 nor in 107 at 1.5; 4K HEVC in AFBC on its plane is right, cut at its top too.
The same clip drawn by Chromium is solid green, Mesa refusing nothing.

10-bit in Chromium on the 3518D (6.1.172): it asks a VA driver for the 8-bit format for HEVC Main10
and drops the profile where only 10 bits are offered; with both offered it takes the stream and
makes 10-bit surfaces all the same, and `eglCreateImage` fails for every picture: black. VP9 Profile
2 is black so today. FFmpeg, GStreamer and mpv choose as before with both offered, an HDR10 clip's
colours and a dark ramp of ten steps right in mpv.

The H313's CPU by `perf` in YouTube's real full screen, 1080p60 on a 1920x1080 screen, a browser
open for three minutes, 33 of 60 shown at 99 % busy: Chromium passing frames along 37 %, the page's
compiling and garbage collection 20 %, its script 16 %, the decoder's thread 11 %, labwc 5 %;
wlroots, the VA driver, Mesa and labwc's own code about 1.5 % together. A new browser's housekeeping
took 9 % more. Chromium asks for the default dmabuf feedback alone, never a surface's, so labwc
cannot steer its page's layout.

The green of a drawn 4K video on the H313: Mesa takes an NV12 import for `R8_G8B8_420_UNORM`, which
it counts as RGB, and `0006` let the GPU sample AFBC it cannot read. With formats of several planes
refused (`decab379`) the video, rotated, filtered, half opaque or in a canvas, is black at first and
right after 1.4 to 4.1 s, never green in samples 0.1 s apart (6.18.70, 4K HEVC).

YouTube 2160p60 full screen on the M2 Plus at 1920x1080 with the pointer drawn by labwc 56.6 to 59.1
shown (mean 58.1), on a plane of its own 52.9 to 58.4 (56.0), five plays each: the page's buffer on
Esmart0, the pointer on Esmart2, the video on Cluster0 throughout. On the H313 at 1080p60, 37.3 and
36.6 as shipped; one play each: 36.2 with `--disable-low-end-device-mode`, which left 100 MB less
free, 37.1 with IPC straight to the compositor, 34.6 with `NoCompositorFrameAcks`. YouTube ends a
play signed out about 25 s after its own page has started.

## 2026-12-25: Sunshine 2026.1225 against 2026.1222

The recipe takes upstream's newest tag, and that moved before the release; upstream has deleted the
tag of 2026.1222. The H313 on 6.18.71 at 1920x1080, `stream.py --seconds 60` to the host, which was
building FFmpeg beside it:

| Version         | Runs | New pictures a second         | Received     | Host latency    |
| --------------- | ---- | ----------------------------- | ------------ | --------------- |
| 2026.1222.2918  | 6    | 42.1 to 56.9, 50.9 on average | 59.0 to 59.5 | 46.1 to 48.6 ms |
| 2026.1225.24740 | 4    | 36.6 to 56.4, 47.4 on average | 57.3 to 59.4 | 46.1 to 48.7 ms |

- No difference beyond the runs' own spread. `h264_vaapi` in both, no import failure, no rebuild, a
  stream refused while the output is off. `stream.order` fails in all ten, 24 to 56 pictures of
  about 3554 older than the one before.
- Wrong turn: four of the old version's six runs were meant to be two of each; the old binary was
  bind-mounted, and a running Sunshine held the mount, which its sum showed.
