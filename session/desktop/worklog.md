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
