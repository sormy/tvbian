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
