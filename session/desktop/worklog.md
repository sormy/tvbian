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
