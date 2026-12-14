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
