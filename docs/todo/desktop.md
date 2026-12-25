# The desk: `tvb-desktop`

One suggested setup, light enough for a Mali-450:

| Part            | Choice                                                                         | Why                                                |
| --------------- | ------------------------------------------------------------------------------ | -------------------------------------------------- |
| Compositor      | `labwc`                                                                        | stacking, no animations; Raspberry Pi OS's         |
| Top bar         | `waybar`                                                                       | a macOS-like menu bar                              |
| Dock            | `waybar`                                                                       | a macOS-like dock                                  |
| Theme           | WhiteSur, dark or light                                                        | the macOS look; `packages/desktop/whitesur`        |
| Font            | Inter                                                                          | close to the macOS system font                     |
| Login           | `greetd` with a graphical greeter                                              | Wayland-native                                     |
| Audio           | PipeWire                                                                       | Debian's default                                   |
| 3D              | our Mesa (`packages/display/mesa`)                                             | Debian's is a third of Panfrost's speed            |
| Video in apps   | our VA-API driver (`tvb-va-driver`)                                            | browsers and players decode in hardware            |
| Browser, player | Chromium, mpv, with VA-API on                                                  | Chromium patched for GLES 2 where the GPU has no 3 |
| Apps            | foot, pcmanfm, featherpad, lximage-qt, qpdfview, xarchiver, galculator, lxtask | light; Qt ones share Falkon's Qt                   |
| Settings        | pavucontrol-qt, wdisplays, blueman, nm-applet, from the bar                    | audio, screens, Bluetooth, Wi-Fi                   |

Two toolkits, each by role: GTK 3 for the shell, which waybar and gtkgreet are, and Qt 6 for apps,
which Falkon brings and the rest share nearly free; no GTK 4 and no Python but blueman's.
`apt install --install-recommends tvb-desktop` installs it: the session's own parts are its depends,
its apps recommends, each removable alone. Apps leave hardware decode off by default, so
`tvb-va-driver`, one of its depends, ships the system-wide defaults that send each one's video
through VA-API:

| App       | Where               | What                                            |
| --------- | ------------------- | ----------------------------------------------- |
| mpv       | `/etc/mpv/mpv.conf` | `hwdec=vaapi`, `vo=dmabuf-wayland`, H.264 sites |
| GStreamer | `tvb-va-driver`     | `GST_VA_ALL_DRIVERS=1` everywhere but meson     |

The GPU and decoder of each SoC:

| SoC family  | GPU, Mesa driver     | Decoder            | VA-API backend |
| ----------- | -------------------- | ------------------ | -------------- |
| RK3528      | Mali-450, `lima`     | rkvdec through MPP | MPP            |
| H616, H313  | Mali-G31, `panfrost` | Cedrus, stateless  | V4L2 request   |
| GXLX2 (M20) | Mali-450, `lima`     | Amlogic, stateful  | V4L2 stateful  |

The order to a desk worth announcing, each step done before the next:

1. Chromium on `rk35xx`'s next2: smooth video in every layout, YouTube, calls.
2. The same on `rk35xx`'s vendor kernel, 6.1.
3. The same on Amlogic and Allwinner; Allwinner's Mali-G31 runs GLES 3, the unpatched path.
4. Sunshine on every family, the box's encoder streaming and its decoder playing in one loop: the VA
   driver's encode side tested with its decode.

- [ ] **`tvb-desktop` on every family**: it installs onto the minimal image and logs in.
- [ ] **The greeter outlives a screen gone in its first instant** (Low): on the M20 (6.18.70,
      2026-12-22), with HDMI flapping at boot and nothing plugged in, `packages/desktop/gtkgreet`
      exits 1 or 2 times a boot before it holds, in 6 boots (2 by power cycle), greetd restarting it
      each time; Debian's 0.8-1+b1 exits 5 times and greetd gives up, in 2 of 2. Under a headless
      labwc on the M2 Plus, `wlr-randr --output HEADLESS-1 --off` within 0.5 s of gtkgreet's start
      crashes it in `layer_surface_set_monitor` (SIGSEGV): 3 of 3 with the hold patch on Debian's
      gtk-layer-shell 0.9.0, 2 of 3 without it on 0.9.1's monitor fixes (2026-12-19). Next:
      gtkgreet's frames with its debug symbols, to name the monitor it passes.
- [ ] **A screen in standby costs the desktop nothing** (Low): each drop and return of the connector
      costs 1.9 s of CPU on the 3518D (6.1.172, 2026-12-22, simulated by forcing it off for 0.5 s),
      18 % of a core at one every 10 s; 5.0 s before the small wallpaper. Left: `scale-outputs`
      about 0.5 s, labwc and waybar 0.35 s each. Next: measured on the M20 with its real sink.
- [ ] **The desktop runs at 1080p on every family**, idle CPU under 5 %, no dropped frames moving a
      window; 4K output only where the GPU holds it.
- [ ] **3D in hardware**: `glmark2-es2-wayland` runs on the GPU, not `llvmpipe`, on both kernels.
- [ ] **Video in hardware in the desk's apps**: Falkon and mpv play H.264 and HEVC 1080p through
      VA-API, CPU under 30 %, on each family.
- [ ] **Encode in hardware** where the SoC has an encoder: `ffmpeg -c:v h264_v4l2m2m` or the MPP
      encoder from a webcam, measured.
- [ ] **Our VA-API driver is published** in the repo, so `apt` picks ours over Debian's.
- [ ] **Hardware video in WebKit on `rk35xx`'s vendor kernel**: its sandbox hides `/dev/mpp_service`
      and the device tree that MPP reads, so `cog` decodes in software.
- [ ] **YouTube in mpv out of the box**: Debian's `yt-dlp` is too old for YouTube.
- [ ] **A greeter without the session chooser**: one session installed, nothing to choose; the login
      screen in the desktop's own look.
- [ ] **The dock's window icons sharp after the screen's scale changes** (Low): launchers redraw on
      a waybar signal, which nothing sends yet; waybar 0.12.0's taskbar has no redraw, so open
      windows' icons stay blurred without a waybar patch or a dock restart.
- [ ] **The top bar kept through a switch of the colour scheme** (Low): `tvb-appearance` starts it
      anew, a blink, as waybar 0.12.0 keeps tray icons of the old theme. The same waybar patch could
      redraw these and the dock's icons above; whether to carry waybar is the owner's call.
- [ ] **The bar's status as icons**: display, Bluetooth and volume drawn as icons; Wi-Fi as its
      signal, without the network's name.
- [ ] **The desktop fluid at the screen's own resolution on Mali-450**: at 4K, `wdisplays` and a
      moved window are a slideshow on the M2 Plus.
- [ ] **Lean on the M2 Plus**: only what the desk needs started at login, measured against the 1080p
      row above.
- [ ] **Falkon's first window sooner** (Low): 10 s.
- [ ] **The 3518D holds through 10-bit video** (Low): it went silent once for 11 minutes, on the
      fourth 10-bit clip in a row (6.1.172, builds of ours unshipped, 2026-12-23); 70 more plays,
      750 times the plane on and off a size and four boots were clean. The cause is not known. Two
      resets that day under a test build were its own memory leak, 230 MB a second, never committed;
      one more, about 11:13 with nothing playing, is not explained. Closed by a night of the same
      rounds.
- [ ] **A stream's or a player's first question answered in 10 bits on mainline** (Low): `rkvdec`
      still names P010 for a surface with no picture yet, so mpv would narrow 10-bit video there.
- [ ] **A 10-bit 4K video that went linear is back in full rate within a few seconds** (Medium): on
      the 3518D it is in AFBC again 7.5 to 16 s after a plane has it, at about 20 a second until
      then (6.1.172, 2026-12-24). So plays a busy box's first 10-bit video in a fresh browser. The
      time: the plane is noticed within 0.05 s, 3 s are waited on it, the rest is the next key
      frame, 5 s of the film away and three times that at 22 decoded a second. Next: the restart
      from the pictures Chromium holds since the last key frame, as the way to linear has it. A
      first try, `build/tmp/desktop/ten-bit-back.patch`, was back after 3.6 to 10.8 s, 6.6 on
      average, against 7.0 to 11.1 and 9.8, six plays each (the 3518D, 2026-12-25): better, not
      enough.
- [ ] **A drawn 10-bit 4K video is in sight within a second** (Medium): turned, filtered or half
      opaque from its start it is black for 1.2 to 2.0 s on the 3518D, narrowed to 8 bits it was for
      0.4 to 0.8 (6.1.172, 2026-12-24). Of that some 0.6 s are the 36 pictures decoded before it
      counts as drawn, the rest decoding them again, at 22 a second. Next: an earlier sign, as
      Chromium's own failure to draw it, or a faster narrowing.
- [ ] **A small 10-bit 4K60 video plays at its rate** (Medium): 160 pixels wide it shows 3 of 60 a
      second at a quarter of its speed on the 3518D, as a file and by MSE, HEVC (6.1.172,
      2026-12-24), and 4 to 5 on the M2 Plus, HEVC and VP9 (2026-12-25). It lies on no plane, so the
      GPU draws it and the RGA narrows each picture to 8 bits first. Next: where a picture's time
      goes, the narrowing timed alone.
- [ ] **A Chromium page keeps getting frames however its window is switched** (Low): switched
      between normal and full screen several times a second just after its start, a page may get
      none at all while its video decodes on: 3 of 5 starts on the M2 Plus, none of 20 started any
      ordinary way. The blank 10-bit starts on the 3518D, 1 of 20 with the bundle's set, came with
      the same quick switches; none in 16 ordinary starts there (6.1.172, 2026-12-23). Next: whether
      Chromium or labwc drops the frame callback. Perhaps the same, on the 3518D: H.264 4K60 at 160
      pixels, started the ordinary way, showed 0 of 60 while 59.9 a second were decoded, once in 22
      plays, none in 21 with the packages before (2026-12-24).
- [ ] **4K60 in Chromium at 60 on the 3518D** (Medium): H.264 shows 52.9 to 57.9 of 60 from a file
      and 54.5 to 59.3 by MSE in the four larger layouts, all decoded, some pictures too late; HEVC
      and VP9 38 to 49 at 160 pixels; 10-bit from a file down to 55.6 (6.1.172, 2026-12-24). The M2
      Plus shows 59 to 60 in 8 bits with the same kernel and packages, 160 pixels too. In a play
      here something waits for a CPU 10 to 16 of 50 s. Ruled out: the packages, throttling, swap.
      The clocks explain a part: the M2 Plus held at this box's 1416 MHz CPU and 666 MHz memory
      falls short by up to 2.6. Next: the same count of CPU waits on the M2 Plus so held, then what
      else differs between the RK3518 and the RK3528: caches, bus and decoder clocks, 2 GB against
      4, the DDR firmware's settings (`docs/h96max-3518d/worklog.md`).
- [ ] **A video no plane takes is not tried again and again** (Medium): the H313's display refuses
      to shrink a 4K picture to 160 pixels, and labwc asks anew after 0.25 to 5 s for as long as it
      plays, over the desktop and under it, each time with a search of 3 to 30 ms and the video off
      its place: 87 refusals in 20 HEVC 4K plays, 52 of them in the 4 plays of a 160 pixel video
      (6.18.71, 2026-12-24). A refusal remembered while size, place and layout stay alike would end
      it, and may give small videos back some of the pictures they lack: 24 to 28 of 60 a second.
- [ ] **A video that Chromium begins to draw stays in sight** (Medium): its place is empty until the
      next key frame, 1.5 to 3 s on a clip with one a second, up to 5 on YouTube (the 3518D,
      2026-12-23). The RK3528's decoder can write a half-size linear copy beside each AFBC picture,
      switched on in mid-play from the next picture on, in VP9, HEVC and H.264, without a cost while
      it's off (`82b8f296`, a probe). MPP's part is in (`e032aa77`), used by nothing yet.
- [ ] **`picture.ten-bit` judges the H313's own writeback** (Low): it stretches the range, a plain
      grey of 20 reads 4 (2026-12-24). The check should compare with greys captured the same way.
- [ ] **YouTube at 4K on the H313 without stops** (High): on the hardware decoder a play stands
      still for 8 to 29 s of 59 to 76 and shows 11 to 35 pictures a second (6.18.71, 2026-12-24).
      The four cores are full: 363 to 395 % of 400 beside YouTube's page, where our own page needs
      313 to decode 4K60 at its rate. The largest block to spare is V8's garbage collection, an item
      of its own below; `--memory-pressure-off` changes nothing. Not the cause by itself, by turns:
      the decoder's restarts, the governor, the glow, Chromium's 30 MB of buffer. With 80 MB YouTube
      stays at 2160 lines in four of four, where it goes down to 1440 or 1080 without, but shows
      fewer pictures, so the higher limit waits for a CPU with room. In a window it is worse, the
      next item. Numbers: `docs/h96max-h313/worklog.md`.
- [ ] **YouTube's 4K in Chromium with a larger old space in V8** (Medium): on the H313 V8's
      collections take 13 % of all CPU time in YouTube's page, every 2 to 10 s through the whole
      heap to free 1.8 of 55 MB. With `--js-flags=--initial-old-space-size=256` two plays showed
      15.6 and 18.6 pictures a second for 11.5 and 14.0, one full collection for 8 to 10, and left
      405 MB of RAM for 571 (6.18.71, 2026-12-24). Next: what that limit does to three tabs on a 2
      GB box, the H313 and the M20; only if none is lost or swaps does
      `src/chromium-gles2/chromium-flags` get it.
- [ ] **4K60 in a web page at its rate on the H313** (High): `browser.py`'s watch page, the video
      two thirds of a 1080p screen wide under a control bar, shows 11.9 to 14.6 of 60 a second in
      HEVC, 8.9 and 9.0 in VP9, 3.9 to 7.7 in 10 bits; full width shows 41 to 57 (6.18.71,
      2026-12-25). YouTube at 2160 in a window shows 4 to 5 by the same fault. The video is on its
      plane, but linear, and the decoder alone writes linear 4K at 62 pictures a second in HEVC, 55
      in VP9, 50 and 40 in 10 bits, against 72 to 79 in AFBC. AFBC is refused because the display
      cannot shrink it to 713 lines in a line's time, 113 % of it (`linux/tvbian/allwinner/0096`):
      with the limit lifted the page shows 41 to 49, and the display underruns at every refresh. The
      G31 cannot read AFBC (`AFBC_FEATURES` 0x10001). The bus priorities are stock's already. A
      half-size picture from the decoder, its reference kept in AFBC, comes at 74 a second in HEVC,
      75 in VP9, 67 and 65 in 10 bits (a trial module, 2026-12-25). On a 1080p screen it is closer
      to the exact picture than today's path, in luma and colour, still and moving, and the engine
      writes it into the top left of the client's full-size buffer as well. How the compositor is
      told is the owner's to decide. On a 4K60 screen the page is linear too, by the shorter line,
      and too large for half size. Two trials of the driver, each alone for `git apply` in a tree of
      `packages/kernel/sunxi64/series` at `64e3cf73`: `half-size.diff` and `corner.diff` in
      `build/tmp/desktop/ytf/after-push/half-size/`, measured by `half.py` and `corner.py` in
      `tests/` beside it. Neither is to be sent: the corner one is switched by a module parameter.
- [ ] **YouTube at 4K60 gets its second piece in time on the H313** (Medium): a play stops at 13.2 s
      of film, where the first piece of video ends. The next one, 22.8 MB for 6.9 s, joins it
      without a gap, but came 15 to 51 s after the one before in four plays of four (6.18.71,
      2026-12-25). Two of thirteen other plays never got it. Unknown whether the network, Chromium's
      network process or the page's script is late. Next: the requests' own times beside the
      appends.
- [ ] **4K60 in the browser and in a window on a 4K screen on the H313** (High): on a 3840x2160
      screen at 60 Hz mpv plays 4K60 full screen without a drop once it runs, in HEVC and VP9, 8 and
      10 bits; in a window it drops 303 of 477, and Chromium shows 12 to 18 of 60 with the video as
      wide as the screen (6.18.71, a synthetic EDID, 2026-12-25). The memory runs out: a 3840x2160
      desktop plane takes the decoder from 83 HEVC pictures a second to 52, a 1920x1080 one scaled
      up by its plane to 76. Under mpv labwc takes the desktop's plane off; Chromium's page stays
      above its video, transparent. With the desktop's plane forced off, Chromium shows 53 to 59 in
      all four formats. Small things on the page keep that plane on: YouTube's 40x40 watermark (27 a
      second with it, 56 without, at 720 lines), Chromium's 48x48 cast button, which each new
      `playing` event keeps in sight, and the pointer, for which `patches/labwc/0006` keeps the
      composition. Without button and pointer HEVC shows 51 to 60 from the third second on, with
      either of them 4 to 24. A prototype of labwc shows only the drawn part of a page at rest on a
      plane: 45 to 60 a second with a mark on the page, no picture without the page's things in 2709
      captures. Next: its cost where nothing is gained, and YouTube with its watermark. Appendix "A
      film under a page on a 4K screen".
- [ ] **What appears over a film is never put under it** (Low): on the H313 at 3840x2160, a film
      alone on the screen in mpv, labwc showed the film above a new window or mpv's volume display
      in 2 of 150 trials, the thing seen 0.2 and 0.5 s late (6.18.71, labwc 991e95a7, 2026-12-25).
      The M2 Plus shows it with a player's own controls. The cause in mpv is libliftoff's search for
      planes, cut short at 16 ms, which leaves the film without one: with a deadline of 1 ms it is
      58 of 60. A repair is written, not in: with it 0 of 260 in mpv. In Chromium 4 of 232 are left,
      cause unknown; the two traced were not by that search. Next: the repair committed, then the
      probe for those 4. Appendix "A film under a page on a 4K screen".
- [ ] **Chromium's controls over a film seen at once with busy cores** (Low): on the H313 at
      3840x2160 a page's bar over a 4K60 film came more than 1.5 s after its first buffer in 1 of 29
      trials beside four busy loops, 0.23 s at worst in the other 28; idle never in 154 (6.18.71,
      2026-12-25). Cause unknown. Next: `hidden.py chromium controls` beside the loops with labwc's
      debug log on, until it comes again. Appendix as above.
- [ ] **mpv's volume display at once on a 4K screen** (Medium): on the H313 at 3840x2160 labwc shows
      nothing new for 226 ms after it appears, median of 12, 318 at worst; with Debian's labwc 665
      and 986 (2026-12-25). mpv hands it over as a picture of the whole screen in ordinary memory,
      which costs labwc 320 to 730 ms of CPU. Next: whether mpv can hand over the drawn part alone,
      or a dmabuf. The measure: `gap.py` in `build/tmp/desktop/ytf/after-push/tests/`.
- [ ] **A stream of open groups plays through Chromium's buffer on a 2 GB box** (Low): there
      Chromium holds about 30 MB of a page's streamed video and refuses more. A refusal at a key
      frame of an open group loses the three pictures shown before it, at 30 a second a hole of 0.1
      s, and the play stops for up to 4 s. Seen in `browser.py`'s HEVC 4K30 by MSE, 30 Mbit/s: all
      five layouts stall on the H313 and the 3518D, none on the M2 Plus with 4 GB; with
      `--mse-video-buffer-size-limit-mb=80` the clip plays whole on the 3518D (2026-12-24). A site
      sends less a second and smaller pieces: none was seen to stall so. In closed groups the clip
      plays whole on the H313, five of five layouts. The higher limit costs RAM and is the owner's
      choice.
- [ ] **A second video of the same size shows in Chromium** (Low): at 4K it stays blank while the
      first is on a plane (the 3518D, 2026-12-23).
- [ ] **A drawn 4K video on the M20 is with its clock within 2 s** (Medium): 7 of 36 starts take
      longer, up to 5 s, filtered or half opaque, none ordinary or turned (6.18.71, 2026-12-24).
- [ ] **A rotated video whole at a change of depth on the H313** (Medium): pictures of the earlier
      part come back, 8 and 10 bits alternating 7 to 9 times for the 5 wanted, and one showed the
      8-bit part on its left half, the 10-bit one on its right. On 1080p, 3 of 3 before `afef68b5`,
      1 of 3 with it, 2 of 3 with `44f737de` on top; on its plane, in 4K too, right (6.18.71,
      2026-12-24). Cause unknown. Next: whether a frame is drawn before its new picture is in, as
      Chromium waits for none: each one's submit, arrival and first showing.
- [ ] **A drawn video shows from its first picture** (Low): drawn from its start it is black for the
      first 0.8 to 3.3 s at 4K60, and may run up to 3 s behind its sound, once 5 (the 3518D,
      6.1.172, 2026-12-24), 1.4 to 6.4 s on the H313 (6.18.71, 2026-12-24); a paused one is black
      until it plays.
- [ ] **A 4K60 video on a canvas at more than 3 to 4 pictures a second on the 3518D** (Low): the
      Mali-450 draws the page 5 to 8 times a second with it, HEVC, the canvas 960x540 (6.1.172,
      2026-12-24). Next: what a draw costs, the 4K picture read or the canvas's copy.
- [ ] ⚡ **The picture test on the M20** (Low): `desktop.py` reads a video on its plane by the
      display's writeback, right on the 3518D; the M20 has no writeback yet.
- [ ] **4K60 on the M20 in the decoder's own compression** (High): in mpv in the desktop none
      dropped after the first 3 s in HEVC and VP9, a hard clip too, and no wrong picture through
      seeks, size switches and closing, on a 6.18.71 whose decoder keeps a picture's memory in its
      buffer (`meson-codecs/0091`, 2026-12-23); 143 of the readings were wrong on 6.18.70. All of it
      is in the tree, `cma=768M` with it: a play takes 642 MB at most, on either desktop. Left: a
      release that carries it whole (`README.md`).
- [ ] **A screenshot holds a video in the M20's own compression** (Low): the GPU cannot read it; it
      waits on the display's writeback (`amlogic.md`).
- [ ] **YouTube on the M20 is fluent, and its page answers in seconds** (High): in a profile that
      knows the page the film plays after 21 to 24 s, but mute and pause are answered after 87 to 96
      s, when the page is whole; 50 to 52 with the film paused at once (6.18.71, bundle of 74da65a0,
      2026-12-24). The main thread stands 89 s in all, 78 of it YouTube's script; neither the
      cooling, a hot start nor memory. The film, 720p60 by YouTube's choice, half its pictures
      dropped, costs the page 37 s: one thread of Chromium's GPU process takes 32 CPU seconds, 3
      with the film paused. Two thirds of that thread is our VA driver copying each picture into the
      memory Chromium holds, some 4 of 6.3 ms a picture, on a bare page too. The kernel's half is in
      for VP9: meson-vdec starts with one CAPTURE buffer queued and keeps the client's order
      (`meson-codecs/0106`, `0107`, `0109`; a client with its own buffers decoded 600 of 600 in each
      order, 6.18.71, 2026-12-24); for H.264 and HEVC it is under test. V4L2 directly, without that
      copy, is no faster: with a new profile the page is whole after 118 and 126 s, by the VA driver
      after 123 and 142 s; the film drops 43 to 44 % of its pictures at 480p by either, 56 % at
      720p, which one load by the VA driver got (two loads each, 2026-12-24). The CPU is 89 to 93 %
      busy until the page is whole: the renderer's main thread 89 to 101 CPU seconds, its worker
      pool 48 to 58. Next: the film's codec and decoder from `chrome://media-internals` or the log,
      whether part of it is decoded in software, and what that worker pool runs; then the VA driver
      decoding into Chromium's memory.
- [ ] **A box keeps its name on the network after a reboot** (Low): the M20 called itself
      `h96max-m20-2.local` once, until avahi was started anew (2026-12-24); not after the next
      reboot.
- [ ] **H.264 4K30 on the M20 without a drop** (Medium): the decoder is short of memory bandwidth. A
      picture takes its firmware 31.6 ms with the desktop stopped and 39.2 on screen, where the
      plane reads 746 MB/s; there are 33.3 (6.18.71, 2026-12-24). So 22.6 to 24.3 a second are
      decoded in mpv, and no picture waits for a buffer. References tiled as the stock decoder's
      gain 2 to 3 a second, not enough. Next: the compressed mode HEVC and VP9 use, whether its
      firmware runs on this chip at all.
- [ ] **Composited BT.709 video in its own colours on the M20** (Low): drawn by the GPU, pure red
      comes out as 231, on the video plane as 253 (2026-12-23), as if by BT.601's coefficients.
- [ ] **Chromium's HEVC back on its plane after a screenshot on the M20** (Low): it stays drawn by
      the GPU (2026-12-23); the cause is not looked into.
- [ ] 👤 **The M20's 1080p video on its plane, seen once** (Low): with a TV on it,
      `Videos/test-1080p60.mp4` of `art` in mpv in a window and full screen: smooth and not black,
      the pointer and another window over it. The display's pixel probe reads it right.
- [ ] 👤 **The desk's look chosen** (Low): WhiteSur, macOS's, as now, or a neutral one from Debian,
      Adwaita with Papirus icons: dark and light either way, title bars and dock with it. The owner
      does not need macOS copied (2026-12-22). For Adwaita: no theme package of ours, icons of 187
      MB; on the 3518D GTK and Qt apps draw alike in both.
- [ ] **An H.264 file's picture back sooner after its decoder starts anew** (Low): as its player
      shrinks to or grows from a tiny one, the picture stands for 2.0 to 3.8 s on the M2 Plus
      (2026-12-22, a key frame every 2 s), HEVC and VP9 for up to 2.0. Likely the packets queued
      before the switch, about 2 s of them, which carry no parameter sets; not measured.
- [ ] **Chromium's page kept when its decoder starts anew** (Low): one page crashed as HEVC 4K60
      went from linear to AFBC in mid-play (the H313, 2026-12-22, a throwaway VA driver), not again
      in 25 more by hand nor in the 60 plays of `browser.py` after. Closed by a week of use without
      it.
- [ ] 👤 **mpv's 4K in AFBC seen by a person on the H313** (Medium): full screen, to a small window
      and back: the picture whole, gone for no more than about 2 s as it shrinks.
- [ ] **Chromium's 1080p60 on the H313 on every refresh**: H.264 shows 48 to 51 of 60 in each of
      `browser.py`'s ten layouts (6.18.70, 2026-12-22), all 60 decoded, where mpv shows 59.8 on the
      same screen. About 7 frames a second come one refresh late, with 31 % of the CPU idle.
      Chromium has the frame but does not draw it: two are in flight already (`Swap throttled`,
      `max_pending_swaps` 2), each taking about 25 ms from draw to acknowledged, in one of ten far
      longer. Three in flight crash its GPU process and give 52. Not the sound (52.7 without its
      track), the CPU's governor, its display threads' priority, nor a copied picture. No step of
      its own is longer in linear than in AFBC (52 against 57 for HEVC): the slow tenth of all of
      them is, as memory runs short, and a smaller screen helps: at 1920x1080 H.264 shows 52, HEVC
      54, VP9 56, and HEVC 4K60 50 where 2256x1504 gives 34. By MSE, as sites stream, HEVC 1080p60
      shows 58 to 60 there in all five layouts where the file shows 51 to 54, unexplained. Next:
      whether Chromium can draw earlier in the refresh, its draw now ending a few ms before it.
- [ ] **HEVC 4K60 on the H313 without drops**: on a plane, `desktop.py` drops 388 of 600; the engine
      decodes it at 60 fps to null, Cedrus's H616 rate of 624 MHz, Allwinner's own for this engine
      and past the manual's 600 MHz PLL range: no headroom in the clock. What else each frame costs
      on its way to the plane, unprofiled. In Chromium on 6.18.68, 2026-12-17, one round: HEVC and
      VP9 4K60 decode 52.3 to 59.6 a second and show 23.9 to 54.2; H.264 4K60 decodes 23.9 to 31.2
      and shows 6.7 to 17.0. On 7.3.9 (entered by kexec from 6.18.68) the same: HEVC 22.9 to 48.7 on
      screen and VP9 28.2 to 51.7, decoding 52.2 to 60.2; H.264 6.1 to 15.1, decoding 24.9 to 30.6.
      In Chromium the video is on a plane too: in a full-screen HEVC play on 7.3.9 (29.6 on screen,
      58.3 decoded) labwc's debug log keeps the video's layer on plane 35 for most of the play, the
      GPU unable to sample it (386 buffers "left to scan-out"): the loss is not the GPU's. The CPU
      is: during a full-screen HEVC play (27.5 to 29.7 on screen) the four cores are 3.1 % idle
      (62.8 % user, 33.8 % system) at their top 1344 MHz, 56 °C; Chromium's `Media` 50 %, GPU main
      37 %, `VizCompositor` 36 %, labwc 26 % of a core. `perf` finds no hotspot: the kernel's share
      is the threads' wakeups (`finish_task_switch` 7.5 %, `_raw_spin_unlock_irqrestore` 5.4 %),
      `memcpy` 3.8 %. That `memcpy` is the bitstream's: HEVC's conversion to Annex B, a decoder
      buffer's copy and the pipe to the GPU process, not pictures. With `chromium-gles2`'s patches
      10 and 11 (6.18.68, 2026-12-18, one round) the same: HEVC and VP9 decode 51.7 to 60.3 and show
      22.0 to 51.4, H.264 decodes 22.6 to 31.9 and shows 5.2 to 11.4; 0 of 30 pass. `perf` with
      `chromium-dbgsym` over 8 s of a HEVC `full` play (22.2 shown): idle 1.7 %, Chromium's code
      49.5 %, the kernel 36.4 %, `tvb_drv_video.so` 0.4 %; no hot function, the time in messages
      between processes: the decoder thread's `H265Decoder::Decode` 8.6 % and its mojo sends 6.4 %,
      the busiest main thread's message dispatch 14.8 %, `Media`'s sends 7 %, the kernel's thread
      switches 7.8 %. `--in-process-gpu` made it worse: 11.1 to 27.2 shown. On 6.18.70 (2026-12-22)
      Chromium's picture is on its plane in AFBC and `full` still shows 22.2. mpv decodes linear,
      which is short of memory bandwidth: to null 57.8 fps, 46.4 beside one core copying memory,
      against 73.1 and 57.1 in AFBC. mpv now takes AFBC where a plane shows it: HEVC and VP9 4K60
      drop 0 of 600 after the first 3 s (2026-12-22). In Chromium a bare page shows 36 to 38 of 60
      where `browser.py`'s page shows 27: its `requestVideoFrameCallback` costs the rest. Without
      the audio track, 47; with `--audio-buffer-size=4096`, 42, at 85 ms of sound latency, which
      games and calls would feel: the owner's choice. Next: what holds the silent clip at 47 with 21
      % of the CPU idle.
- [ ] **mpv's `--vo=gpu` on the H313 without a GPU fault**: linear HEVC 4K60, Panfrost logged
      `TRANSLATION_FAULT_3`, then `js fault, JOB_BUS_FAULT`, once in one play (6.18.70, 2026-12-22),
      and twice earlier that day, untied to a play. None in the AFBC plays on the plane.
- [ ] 👤 **A Moonlight stream with the TV off, then the TV on** (Low): the sound comes from the TV,
      and in a stream after it. Sunshine `0011` leaves the output alone at a stream's end, tested
      with Sunshine's own audio code and no client (the 3518D, 2026-12-23).
- [ ] **Measured on a `lima` box and a `panfrost` box**: frame rate of the desktop, a 1080p video in
      Falkon, memory after login.
- [ ] **Every window's buttons as Chromium draws them**: its three title buttons, on the left, in
      labwc's frames, in place of our hand-drawn `session/desktop/labwc-theme/*.svg`.

## Chromium

- [ ] **Chromium plays VP9, H.264 and HEVC at 4K60 on every family's boards and kernels, stably**:
      `browser.py --only '4k60$'`, rounds in a row, on several boards a family: RK35xx on `rk35xx`,
      `rk35xx-next` and `rk35xx-next2` first, then `sunxi64` and `meson64`, each on both its
      kernels. On 6.1.172 (2026-12-17, 2256x1504 test EDID): H.264 and HEVC 4K60 hold 59.7 to 60.0
      in every layout on the M2 Plus, the HK1 and the 3518D, 232 plays (the 3518D 57.6 to 59.7). On
      6.12.69 (2026-12-17, entered by kexec from 6.1) the HK1 and the 3518D pass all 60 plays of one
      round, VP9 included, 59.0 to 60.1. On 6.1.172 VP9 falls short: in 188 plays, 10 under 57, the
      worst 41.8, each decoding 59.7 to 60 and dropping 3.3 to 19.2 a second, at `page`, `overlay`
      and MSE. Through the VA driver alone (FFmpeg, the HK1) VP9 decodes a frame in 11.4 ms median
      but takes 29 ms 5 to 7 times in 600 frames; HEVC and H.264 never pass 15.1. The slow frames
      are the packets after each keyframe (frames 121, 241, 361, 481): superframes carrying a hidden
      reference frame of about 246 KB beside the shown one, two decodes for one picture (1200
      packets, 1212 frames); next2's V4L2 decoder alike (5 over 16.7 ms, max 29.5). A passing VP9
      play drops 0.1 to 1.0 a second, one superframe every 2 s: as if Chromium holds no decoded
      frame ahead to cover one slow decode. The short plays are not the superframes': a clip encoded
      without them (`-auto-alt-ref 0 -lag-in-frames 0`, 1200 packets, 1200 frames) fell to 40.3 and
      54.3 as well. Nor WebM's: the same stream remuxed into MP4 (`vp09`) fell to 46.3 and 44.7 in
      60 plays. In a failing play's trace the renderer's `MojoVideoDecoder::OnVideoFrameDecoded`
      (`Media`) and `VideoFrameSubmitter::OnBeginFrame` (`VideoFrameCompositor`) stall 50 to 241 ms,
      often starting and ending at the same instant: one lock. No watched thread of the GPU process
      or renderer waits in the kernel. Nor are they starved of a core: `perf sched`'s worst wait for
      one is no longer in a failing play than in a clean one. The frames reach labwc late: in a
      clean play labwc commits 0.6 ms after each flip (median), in a failing one 7.5 ms after when
      the frame makes the next vblank and 24.2 ms when it misses it, idle in its event loop
      meanwhile; the video stays on its plane, DDR at 786 MHz and the GPU at 500 MHz throughout. Nor
      is the box short of CPU: the four cores 54.2 % busy in a failing play, 55.6 % in clean ones,
      each Chromium thread alike. `--disable-gpu-vsync` leaves it as it is: 3 of 50 plays under 57.
      Chromium is the late one: from labwc's frame callback to its next commit, median 4.9 ms in a
      clean play, 15.2 and 16.1 ms in failing ones (its video buffers back from labwc 41 to 44 ms
      after attach, reused after 290 to 340 ms: no shortage).
      `--enable-features=WaylandExternalBeginFrameSource` makes every play 20.3 to 20.5 on screen.
      Nor a thread busy on the CPU: `perf record -a -g` through a round on the HK1 (2026-12-17,
      6.1.172, one of 10 plays failed, `mse.full` 49.0) finds no unbroken run of 25 ms or more by
      `Media`, `VideoFrameCompositor` or `VizCompositorThread` in the failing play, only in each
      play's first 2 s of page start. Nor do they block: with `chromium-dbgsym`, `sched_switch` and
      call graphs over four rounds (one play failed, `mse.full` 44.2), `Media` and `VideoFrameCompo`
      never wait 20 to 300 ms outside their message loop, and the failing play's renderer waits idle
      40 to 300 ms as often as a clean play's (2 and 2, against 0 to 6): the renderer keeps its
      pace. Nor does the GPU process: its main, `VizCompositorTh` and workers wait over 20 ms only
      idle or at page start, and MPP's `mpp_dec_parser` and `mpp_dec_hal` wait 40 ms or more 7.0 to
      7.4 times a second in every play, failing or clean. A failing play (`mse.fullscreen` 54.6) is
      a steady shortfall, not stalls: labwc's page flips run 51 to 58 a second through the whole
      play, 3 to 7 refreshes missed every second, against 60 and 0 to 3 in clean plays, and labwc
      never runs 12 ms unbroken in it. In clean plays labwc composites 0 to 1 ms after each flip,
      and Chromium's GPU main thread commits 6 to 10 ms after it in 65% of frames but 13 to 16 ms in
      11%: its frame barely fits the 16.7 ms refresh. That thread blocks on nothing a frame: 60 to
      63% of its switches out are its idle message loop, the rest IPC writes, locks, fences, draws
      and a few buffer allocations a second, none over 5%. Chromium's own trace (`viz`, `gpu`,
      `media`) shows its BeginFrames come from its own 16.7 ms timer, steady in every play, and a
      failing play skips the draw at more of them: draw gaps of 29 ms or more are 4 and 11% of
      frames in two failing plays, 1% in two clean ones. Its swaps are throttled, waiting on labwc's
      acknowledgement, in most frames of every play. The timer is locked to labwc's flips (81 to 93%
      of ticks 0 to 2 ms after one), and the deadline, swap and presentation fall alike in failing
      and clean plays; decode submits too (median 1.6 to 1.9 ms). Before a missed draw the renderer
      had submitted a new video frame in all but 0 to 9 of 14 to 67 a trace, after an early swap as
      often as a late one: the frame comes late in the gap, not held by viz: in failing plays it
      reaches viz 25 to 28 ms after the draw before (median) and is drawn 4.6 to 6 ms later,
      throttled in 3 to 10%. The renderer sends it 0.7 ms after its own BeginFrame, those 16.6 ms
      apart: at the BeginFrame before, it had no new frame ready. Not for want of frames: each waits
      224 to 233 ms in `Pre-submit buffering`, about 13 decoded ahead, failing or clean; the AFBC
      switch and `chromium-gles2`'s nine patches are on. The picks are the fault: a failing play
      repeats a frame and then skips one, 8 to 38 times (clean plays: no skip, 0 to 4 repeats), at
      deadlines a steady 16.7 ms apart. Muted playback drives them: browser.py's page plays muted,
      and Chromium then renders the audio into a null sink, its clock a timer. Unmuted (no label),
      30 plays, 59.8 to 60.0; without an audio track, 30, 59.6 to 60.1; muted, 22 of 80 under 59.6
      (2026-12-17). PipeWire's quantum at 256 left 4 of 30 under. `chromium-gles2`'s patch 10 keeps
      a muted video on its real sink: 30 muted plays 58.7 to 60.0, all passing. The package built
      with patches 10 and 11 (its binary byte-identical to `patch.py`'s), on 6.1.172 on screen
      (2256x1504 forced, 2026-12-18): the M2 Plus passes 30 of 30 4K60 plays, then VP9 30 of 30
      more, 59.5 to 60.0; the 3518D 30 of 30, then VP9 30 of 30 more, 57.3 to 60.0. On that day's
      `rk35xx-next` (6.12.69, the M2 Plus, by kexec) 30 of 30, 59.1 to 60.1. On that day's next2
      (7.3.9, the 3518D) 28 of 30, 57.5 to 60.0: HEVC full screen 56.5 shown, dropping 4.2 a second,
      and a VP9 play with a frozen screen (`rk35xx-mainline.md`). The frozen play did not recur in
      150 more and is Low. HEVC 4K60 on the 3518D on the current next2 ✅ passes 20 of 20 plays,
      every placement in both rounds, full screen 58.2 to 59.7 of 60 on screen (2026-12-19). Next:
      Allwinner and Amlogic. On next2 on 2026-12-17 (the HK1, the 3518D): VP9 under 57 in 3 of 50
      plays, before patch 10. The M2 Plus on 6.1.172 passes 10 of 10 layouts in each codec, one
      round (2026-12-22). VP9 passes 30 of 30 more, 59.6 to 60.0.
- [ ] **A 4K60 video keeps 60 under a page element that changes**: browser.py's `--label`, a text
      updated each second over the player, holds VP9 4K60 at 55.9 to 57.2 in `overlay`,
      `fullscreen`, `page` and MSE on the HK1 (6.1.172, 2026-12-17), 3 to 4 dropped a second, where
      without it they reach 59.6 to 60; a player's controls do the same on a site. Until then
      `--label` numbers measure the label: its plays are no baseline.
- [ ] **Chromium starts in a few seconds**: what it loads (`ldd`, `LD_DEBUG=statistics`) and what it
      does at start on a box, network calls, a first run, component updates and services nothing on
      a TV box uses, measured and cut. Appendix below.

Debian's Chromium, patched by `chromium-gles2`, plays video through `tvb-va-driver` onto a display
plane. Each item was seen in Chromium; its cause may lie below it, in the kernel's display or
decoder driver or in the VA driver.

- [ ] **Chromium's own settings in a package of their own**: `--disable-quic`, a browser policy, out
      of `tvb-va-driver`'s Chromium file into a `chromium-prefs` package.
- [ ] **The patched Chromium as a desk browser**: `chromium-gles2` out of held.
- [ ] **mpv plays `--hwdec=rkmpp` in the desktop** (Low): on the 3518D, 6.1.172 (2026-12-25), it
      gives up with `vaExportSurfaceHandle() failed`, no video: `vo_dmabuf_wayland` asks the VA
      driver for a picture `rkmppdec` made. No setting of ours uses it, VA-API plays the same clips.
      Next: the output's choice between VA-API and DRM PRIME by the picture's own type.
- [ ] **`chromium-gles2` installs in seconds** (Low): its postinst patches Debian's binary on the
      box, about 5 minutes on the H313 (2026-12-25), one core full and 0.97 of its 2 GB taken, and
      again at each of Debian's Chromium updates, while `apt` says nothing. Next: what `patch.py`
      spends it on, by `cProfile` on the host, and the time and memory on each box.
- [ ] **Consider renaming `chromium-gles2` to `chromium-tvb-prefs`**: it carries flags and settings
      for Chromium on a TV box as much as its GLES 2 patches.
- [ ] **Each of `chromium-gles2`'s binary patches with its source form**: patches 1, 2 and 4 to 7
      have none in `src/chromium-gles2/patches/`.
- [ ] 👤 On the M2 Plus on 6.1, a YouTube video left for another page, as you left it before:
      whether its picture stays on screen. Leaving by a page load or by YouTube's logo clears it.
- [ ] **labwc tries a video's import into the GPU once, not each frame** (Low): with an AFBC video
      on its plane on the M2 Plus it logs two `eglCreateImageKHR failed` lines a frame, about 120 a
      second (6.12.69, 2026-12-23). Its CPU cost is not measured.
- [ ] **Chromium's first 4K play after a boot on 6.12** (Low): one HEVC or VP9 play about 40 s after
      a boot of a test 6.12.69 on the M2 Plus decoded nothing, six repeats and 42 other plays fine
      (2026-12-23).
- [ ] **A 4K60 video in a small window at 60 on the M2 Plus** (Low): past the plane's 8× down it is
      drawn by the GPU, at 47 to 58 of 60 a second at 318 and 320 px (6.1.172, 2026-12-22).
- [ ] **The desktop keeps moving while a video plays**: on the M2 Plus on next2, labwc's frames wait
      up to 200 ms behind a page's GPU jobs on the Mali-450, the cursor with them; on 6.1 glmark2's
      `refract` full screen showed no stall: it hides the pointer. Appendix below.
- [ ] **The patched Chromium plays hardware video on Amlogic**: on the M20 H.264 1080p60 decodes 55
      to 61 a second but shows 17 to 24 at 2256x1504, composited: meson's display refuses the VA
      driver's surfaces, from `/dev/dma_heap/system` (`drmPrimeFDToHandle` fails). Allocated from
      `default_cma_region` the video goes on `meson_overlay_plane` (libliftoff forced on): 53.0 to
      55.5 on screen at full size, 46.4 to 48.7 full screen. On 2026-12-17 the VA suite gave the
      same verdict on every check both heaps reached, on one module each: 49 on the released module,
      15 on tvbian-kernel's `0082`. All four runs reset the box: the system heap's in the damage
      stage (after `damage.jpeg`), the contiguous heap's within 3 min (after `decode.h264-mbaff`,
      and before the first damage clip). The reset is fixed in `0083` (meson64 `d11f7b9`): next,
      more runs with each heap on it. At 4K60 (6.18.68, `0083`'s module, the system heap) H.264,
      HEVC and VP9 decode 22.5 to 32.7 a second and show 5.9 to 11.6, one HEVC play nothing: the
      S905L3 decodes 4K to NV12 at about 28 a second; its FBC output decodes 58 to 60 in Chromium,
      but the stateful VA backend cannot hand it on: Chromium exports each surface before decoding
      into it, and this backend copies NV12 from CAPTURE into that export on the CPU, which FBC
      cannot be. 4K60 here needs the surfaces Chromium exports to be the decoder's own CAPTURE
      buffers, as the request and MPP backends decode into the surface's memory: an FBC CAPTURE
      buffer is the picture, its header with body pages the decoder keeps. A stateful decoder picks
      its buffer itself: HEVC, VP9 and H.264 each the oldest free one queued, and meson-vdec sets
      its canvases from every buffer queued at the start. Queueing only the target's buffer before
      its packet does not steer it: HEVC, 64 pictures, none in its buffer, each in one queued 4 to 8
      packets before. Following mainline and FFmpeg practice, no binding of a packet to a buffer
      goes into `meson-codecs` (the owner, 2026-12-17), and VA's `VaapiVideoDecoder` exports each
      surface once. Debian's arm64 Chromium carries its own V4L2 decoder, stateful included, picked
      by `PreferV4L2VideoAcceleration`; it keeps the picture to buffer map, in the decoder's own
      buffers where CAPTURE's format is one the renderer takes. On the M20 with single-buffer `NV12`
      (meson-codecs 0085 to 0089) and CAPTURE up to the codec's maximum (0039), on screen (2256x1504
      forced, 6.18.68 debug, 2026-12-18): HEVC and VP9 1080p60 pass 10 of 10 each, 59.2 to 60.0 of
      60 shown. At 4K60 all 20 fail: 16.8 to 40.9 shown, 47 to 59.8 decoded, 7 to 24 dropped a
      second; one HEVC MSE full-screen play decoded nothing. Next: 4K60 as Amlogic FBC. The M20's
      `meson_overlay_plane` takes `AMLOGIC_FBC` (basic and scatter, with and without memory saving)
      for `YUV420_8BIT` and `YUV420_10BIT` (`drm_info`, 6.18.68, 2026-12-18). Chromium (156) handles
      a compressed format only for Qualcomm's: `QC08C` on the path where its client brings a frame
      pool with `DRM_FORMAT_MOD_QCOM_COMPRESSED` (`v4l2_stateful_video_decoder.cc`,
      `v4l2_queue.cc`); on ours, the driver's buffers, a CAPTURE format must be in its `Fourcc`
      table, which lacks `AMF8`. The path: Chromium taking `AMF8` as `YUV420_8BIT` with Amlogic's
      modifier, and labwc putting it on the overlay plane, as lima cannot sample it. Debian's binary
      carries no `QC08C` or `QC10C` constant (its `NV12` shows 53 sites by the same search), so
      there is no branch to repoint: this is a source change, rebuilt. The gate is labwc (0.8.3,
      wlroots 0.18.2): its `zwp_linux_dmabuf_v1` offers one tranche, lima's formats, with neither
      `YUV420_8BIT` nor `AMLOGIC_FBC`, and the primary plane takes no FBC (`drm_info`, 2026-12-18).
      So a client's FBC buffer needs labwc to place it on the overlay plane first; Chromium's change
      comes after. Appendix below.
- [ ] **H.264 4K60 in Chromium at 60 on a 4K screen on the RK3528** (High): on the M2 Plus, a
      3840x2160 screen at 60 Hz, 24 to 39 of 60 are on screen, HEVC and VP9 56 to 60 (6.1.172 of the
      next release, 2026-12-25). Done and not in: two patches in
      `build/tmp/desktop/lima/next-bundle/`, for `git apply` on `7f9dd3d0`.
      `tvb-va-driver-h264-afbc.patch` has the VA driver no longer keep H.264 linear in Chromium;
      alone it makes a small player on no plane stand for 3.8 s. `chromium-gles2-20.patch` ends
      that: a file's H.264 has its parameter sets at each key frame, not once, so a decoder started
      in mid-play finds them; with it `patch.py` gives a Chromium of md5 `c15cd880` from
      156.0.8078.129. Both together show 58 to 60, every line in its place, and pass `desktop.py`
      and `browser.py` whole on the M2 Plus. Next: the second on the M20, whose V4L2 decoder is
      given those sets too, some 20 minutes of `browser.py`'s H.264 cases and a seek in an H.264
      file; then both committed, one each. Numbers: `docs/h96max-m2-plus/worklog.md`, 2026-12-25.
- [ ] **YouTube 4K60 at 60 on the M2 Plus on a 4K screen and in a window** (High): full screen on a
      1920x1080 screen passes `youtube.py`, 57.5 to 59.1 of 60 (6.1.172, 2026-12-23), since Chromium
      leaves out what an opaque video hides (`chromium-gles2` 15) and labwc shows the page's own
      buffer (`0005`). At 3840x2160 it shows 28.5 and 40.1, under 5 before, the CPU at 86 to 97 %.
      In a window, 27 to 30, and on a 3:2 panel the glow behind the video is in sight and still
      costs its redraws, and the window's rounded corners keep the video off its plane. At 3840x2160
      the first 25 s of a play show 26 to 53, with 3.5 to 3.9 of the 4 cores busy in the slow
      patches, by the page's script or by the video arriving over Wi-Fi; one dip to 26 to 28 at the
      same moment of each play is not explained. It is neither heat nor the network: YouTube sends
      at 90 to 115 Mbit/s and seconds are buffered; nor the VA driver, whose build of the night
      before was as slow in a second play. With nothing changed plays show 31 to 52, the slow ones
      with the clock at 0.85 to 0.95, where a local clip runs at 59. The next release's packages and
      kernel show 28.9 and 24.8 full screen at 3840x2160, the CPU 89 and 93 % busy (2026-12-25).
      Next: the desktop's priorities, as the CPU is nearly full.
- [ ] **YouTube in full screen at its rate where its glow shows beside the film** (Medium): since
      `chromium-gles2` 19 and labwc `0012` a film keeps 59 of 60 beside its glow, 40 before, where
      the glow and its film lie on whole pixels (the M2 Plus, a local page, 2026-12-25). Else the
      glow is still drawn twice: 2.35:1 and 2.39:1 films on 1920x1080, 53 of 60, and 16:9 ones on
      the 3:2 screen, 45; YouTube there showed 36 at 1080p. Its page must look the same, so the
      looser rule, up to 3 of 255 off, is not in. labwc copies the page still where the scale does
      not divide the screen, as 1504 lines at 1.5. YouTube at 4K was not measured with this rule.
      Next: the first picture kept, but only as large as the canvases need.
- [ ] **YouTube's 2160p60 in its window at 60 on a 4K screen on the RK3528** (Medium, as it takes a
      quality set by hand: left alone YouTube plays 480p30 there without a drop to speak of, in the
      window and full screen): 8.0 to 12.8 on screen a second, some 60 decoded, with the day's whole
      set on the M2 Plus (6.1.172, 2026-12-23). Each redraw of the page's glow, 976x592 of the
      screen, holds the video's picture back, and is dear only there: labwc's copy takes 36 ms
      beside YouTube's play, 3.9 on a like page without a decoder and 4.4 beside a local 4K60 clip.
      The glow is the cause: with its two canvases taken out of the page 36.4 are on screen, without
      an underrun, and Chromium's pixel jobs are busy 4 % in place of 52 to 61. The same redraw
      takes 7.4 ms beside a 2256x1504 desktop, with 21.1 on screen and no underrun. The glow is two
      110x75 canvases stretched, 15 redraws a second, each three pictures: the canvases into one of
      their own, as Chromium does for any scaled element with two layers, that into the page's, and
      labwc's copy. Beside a local 4K60 film 24 to 27 are shown with the glow, 32 without the first
      picture, 52 to 55 without the glow; the first stays, as the page looks slightly different
      without it. The video waits for the page: another program keeping the GPU as busy, with as
      much memory traffic, leaves it at 52. labwc draws the page's new buffer before Chromium's jobs
      on it are done, and commits no video picture until its own job is. Letting the video pass the
      redraw, in labwc or in Chromium, gains only where the glow lands later or in fewer steps, by
      five builds (three plays each, 2026-12-24; `build/tmp/desktop/ytf/HANDOVER.md`), so none is
      in. Next: the redraw's own cost.
- [ ] **The 4K60 tests play a clip as hard as a film** (Medium): decoded on the RK3528, a picture of
      our synthetic clip takes 13 % of its linear size in AFBC, a 27 Mbit/s film's 42 % (one place
      each, by the headers' offsets and by the bytes written, 2026-12-23), still noise 99.5 %. On a
      4K60 screen the display is clean to 2,765 px/µs with the easy clip and not at 2,074 with still
      noise, so a check of rate, window size or bandwidth can pass where a film fails. Next: a
      synthetic clip that compresses as the film does, in 8 and 10 bits, HEVC and VP9, and the
      checks that judge bandwidth run with it on every box.
- [ ] **A 4K video shrunk past the display's limit goes on on the RK3528** (Medium): with the
      kernel's refusal its place is black until the next key frame, 1.9 s with one a second, 4.5
      with one in five (the 3518D, 6.1.172 with `1e494c83`, 2026-12-23), so the refusal stays off.
      Weighed, and neither right for a viewer. labwc showing the picture's middle: moving, but
      wrongly framed until the key frame, up to 6 s. A new decoder at once, from the frames Chromium
      holds since the key frame: they are whole for 104 of them, a third of the time at 60 a second
      with a key frame every 5 s; decoding them again cost 0.4 to 1.2 s of standing and a lag of up
      to 3 s at a video's start (2026-12-24); it works once a group; and a false sign would stop a
      good video, where the wait for a key frame costs nothing. Next: a change of layout that needs
      no key frame, as the half-size linear copy the decoder can write beside AFBC (`82b8f296`).
- [ ] 👤 On the M2 Plus with a 4K60 screen (Medium): whether the display's underrun shows. On the
      box, `python3     /var/tmp/ytl/sweep.py hevc-2160p60.mp4 60 500x281`, then `960x540` for a
      clean one. Three writeback captures during 5,300 underruns a second were right, so only the
      screen can tell (6.1.172, 2026-12-23).
- [ ] **The desktop's video and sound run ahead of a page's scripts** (High): no process of the
      session may raise its priority, so labwc, PipeWire and what Chromium would put ahead run at
      nice 0 beside the page's threads. YouTube 1080p60 on the H313, Chromium in the session's own
      group (2026-12-23): as shipped 30.5 to 35.9 shown a second, with the limits raised and labwc
      at -8 38.3 to 43.5. With PipeWire in real time, which its kernel allows from the next release,
      sound errors in 0 of 14 runs against 5 of 10, and labwc answers in half the time. Open: with
      all four cores loaded beside it the video's clock falls to 0.84 to 0.98, as shipped 0.98 to
      1.00. Then a limits file and one line in `session.sh`, for the owner to see.
- [ ] **The browser tests start a browser as the dock does** (High): `browser.py`, `youtube.py` and
      `desktop.py` start it over ssh or from a unit, outside the session's control group, so labwc
      and PipeWire had a group's share of the CPU against it. Every shown rate of a YouTube play up
      to 2026-12-23 was taken so; two settings compared the same way still compare. Then the H313's
      and the M2 Plus's rates anew.
- [ ] **A 4K60 play on the H313 keeps to AFBC from its start** (Medium): in 2 of 5 HEVC plays, each
      the first after a session's start, single pictures came in NV12 every tenth of a second or so
      (6.18.70, 2026-12-23). The cause is unknown.
- [ ] **YouTube in Chromium shows a right picture on the M20** (High): smeared colour and scattered
      blocks, on the released 6.18.70 (2026-12-23). Two faults of the kernel's decoder, both cured
      in one not released yet: it skipped a frame's header now and then (`meson-codecs/0097`: 40
      runs of 40 right, 7 of 14 before), and it adapted VP9's probabilities wrong, which YouTube's
      360p and 480p use (`0099`: every captured stream right, all broken before). Left: the page
      itself, five times by picture.
- [ ] 👤 On the M20 (Medium): 10-bit video by eye, a grey ramp smooth without steps and its colours
      as on another screen. On the box, in the desktop's terminal:
      `mpv --fs --loop hevc10-ramp.mkv`, the clip from `build/validate/desktop/clips/`. By the
      numbers 10-bit 4K60 drops none there since 2026-12-23.
- [ ] **10-bit 1080p in mpv on the M20 without drops, in 10 bits** (Medium): 30 to 78 frames lost in
      the first 3 s, none after, and shown in 8 bits (6.18.71, 2026-12-23): labwc offers the
      compressed layouts above 1080p alone, the only way to 10 bits there. Next: offered to 10-bit
      video at any size.
- [ ] **4096x2304 video on a plane on the M20** (Medium): meson DRM takes no framebuffer over
      3840x2160, so mpv draws it and drops heavily (6.18.71, 2026-12-23); the kernel's side is on
      `amlogic.md`.
- [ ] **YouTube at 60 a second on the M20** (High): 720p60 in its page dropped 1926 of 3272 frames
      in 55 s, with nothing beside it (6.18.70, 2026-12-23), about 25 shown; the box is at 88 °C
      within two minutes. 2160p60 gave 27 frames in 25 s, once, with screenshots beside it (6.18.71
      with the VP9 fixes). It was started outside the desktop's control group, where no user has it,
      and that Chromium was patched to `chromium-gles2` 11 alone, so not 15, which spares full
      screen what the video hides. Next: a quiet play with the day's packages, by thread and by GPU
      job, against a bare page with the same clip.
- [ ] **4K60 in the M20's Chromium at its rate** (High): by V4L2, the desktop's path, a hard HEVC
      clip decodes 30 a second and shows 9, VP9 42 and 16; by the VA driver 20 and 11, 23 and 14
      (6.18.71, undisturbed, 2026-12-24). The memory is what is short: the decoder writes linear
      NV12 all the time it runs, and a plain copy on a CPU falls from 1085 to 395 MiB/s beside it.
      mpv, in the decoder's own compression, drops 1 picture in 34 s. By VA one thread also copies
      each picture, 34 ms. Ruled out: heat, the clock, more CAPTURE buffers. On a screen of
      3840x2160 full screen it shows 8 to 10, where mpv drops none (2026-12-25). Next: Chromium's
      pictures compressed, decoded by the VA driver into buffers lent to it; the kernel's part is
      proven, 120 of 120 pictures each in its buffer. It is a new way for the VA driver, so it waits
      for the owner's yes: the two ways side by side in the appendix "4K60 in Chromium on the M20".
- [ ] **VP9 1080p60 by V4L2 in the M20's Chromium at 59 to 60** (Low): it passes `browser.py` 10 of
      10 at 57.0 to 58.9 (6.18.71 without `meson-codecs/0108`, 2026-12-25), and showed 59.2 to 60.0
      on 2026-12-18 on 6.18.68. Next: the decoder's jobs and queues traced in a VP9 play and in an
      HEVC one, for what VP9 waits for and HEVC does not.
- [ ] **Every 4K60 play in mpv starts and ends on the M20** (Low): one never started and the next
      stopped at 3.5 s, once, 2 of 31 plays (6.18.71 with the VP9 patches, the driver at `3104e8bd`
      with the 10-bit work, 2026-12-23); the same run twice again and 16 more plays were good. In
      the first no layouts were offered and no plane was taken. Every play's log is kept since.
- [ ] **A 4K60 decoder on the M20 gets its buffers every time** (Low): at `cma=768M` 1 of 34 plays
      was refused 12.8 MB, `EBUSY`, some 570 MB in use (6.18.71, 2026-12-23). When it shows again,
      `func     alloc_contig_dump_pages +p` in dynamic debug names the page that would not move; one
      seen in the way, without a refusal, was a dirty page of the root file system's metadata.
- [ ] **A 4K60 play on the M20 without a stall of a second** (Medium): two were logged, 810 and 1264
      ms (6.18.71, 2026-12-23). Whether the decoder gives nothing or labwc shows nothing is not
      known.
- [ ] 👤 **The M2 Plus's desktop with a hardware pointer** (Low): `art`'s
      `~/.config/labwc/environment` there, a copy of our settings of 2026-11-23, still has
      `WLR_NO_HARDWARE_CURSORS=1`, so labwc draws the pointer and composes while it shows. If nobody
      wants it so, the file can go: the package sets the rest.
- [ ] **An animation begun while a page loads runs in Chromium** (Low): it stayed frozen in 11 of 16
      starts on the M2 Plus (2026-12-23); Debian's own build not tried.
- [ ] **YouTube on the H313 without GPU jobs of half a second** (High): each of nine 1080p plays had
      one past 500 ms, the longest 1088 ms, a normal one taking 10 to 20: in the window up to 801
      ms, as the play enters full screen up to 1027, and just after (6.18.71, 2026-12-24). The page
      stands still meanwhile. The GPU does not hang, and the kernel no longer cuts such a job:
      Panfrost's limit is 5 s (`1471a0aa`, to send upstream), with 0 timeouts in 5 h 19 min. Such a
      job is the glow behind the video, drawn over and over for nobody: Chromium draws it first and
      only then decides whether the page that shows it is drawn, and Mesa keeps the draws in one
      batch until something reads them. Decoded in three more plays, all six jobs past 200 ms were
      this: 786 ms held 114 passes, 748 ms 124, 219 ms 46. Dropping all but the last would save
      about a third of Chromium's GPU time there. The GPU's clock, 504 to 600 MHz, is not the cause.
      A patch in Panfrost's driver that drops draws before a clear (built, tried) caught 15 and 24
      small ones a play and none of these, as the driver is not asked for the clear between them.
      Next: Chromium skips the glow's pass where it skips its page, which serves `lima` too.
- [ ] **`grim` sees the video of a full-screen page** (Low): on the RK3528 its image is black where
      an AFBC video is, the page's text there; right on the H313, whose video was linear
      (2026-12-23). mpv's AFBC video is solid white in it, in a window too (the M2 Plus,
      2026-12-23).
- [ ] **labwc answers a window wholly under its own video when the GPU draws that video** (Low): it
      does so only while the video is on a plane; else 5 of 5 commits go unanswered (the M20,
      2026-12-24).
- [ ] **Chromium answers a frame before the next one's flip** (Low): `WaylandFrameManager`
      acknowledges a frame once the one before has its buffer released, so not before a flip, and
      two frames in flight leave about one refresh of slack (`MaybeProcessSubmittedFrames`,
      156.0.8078.159). Not the M2 Plus's limit on YouTube; to check on the H313.
- [ ] **YouTube's script within the CPU**: on the M2 Plus on next2 a 1080p60 play keeps the
      renderer's main thread at 82 to 87% of a core and its `ServiceWorker` thread at 78 to 88%, the
      CPU at 2016 MHz 96% of the time; to try: an ad blocker. YouTube's TV interface serves this
      video only at 720p30 and takes no quality from a script.
- [ ] **YouTube at 4K60 on the H313, in a window and full screen** (High): its engine and display do
      4K60; the CPU is what runs out. `youtube.py` on 6.18.70 (2026-12-22): 1080p60 shows 28 to 31
      of 60 at 0.79 to 0.84× speed and 96 % CPU, decoded in hardware with 23 s buffered; 2160p60
      full screen stalls. Of four cores at 1080p60 the page's main thread takes 65 to 86 % of one
      and its workers 29 to 67, but Chromium's browser process 39 to 51, its GPU process's main 47
      to 49, `VizCompositorTh` 21 and labwc 17: work a frame, to be found by `perf` and cut. A 240p
      play at 30 in a window keeps the box above 90 % as well (2026-12-23): the page and its drawing
      cost it, not the video. In work. At 1080p60 a frame takes 34 ms (median) from its draw to the
      display's answer, with two in flight at most: too long for 60, and mostly spent waiting for a
      CPU, the draw itself 3.4 ms. In YouTube's real full screen (2026-12-23), the video on its
      plane, 1080p60 shows 12 to 21 of 60 at 98 % CPU, with the glow hidden 27 to 36: the glow costs
      half, then the CPU. With `chromium-gles2` 15 it shows 34 on a 1920x1080 screen, 27 before, at
      95 % CPU. labwc `0005` is not used here and would gain little: its copy takes at most 13 % of
      the GPU. Of the CPU's busy time 37 % is Chromium passing a frame along, over nine threads in
      three processes, 20 % the page's compiling and garbage, 16 % its script, 11 % the decoder's
      thread, 5 % labwc. A frame costs 35 wakeups and 61 thread switches. No gain, one play each,
      against 37 of 60: `--disable-low-end-device-mode`, IPC straight to the compositor,
      `NoCompositorFrameAcks`. The CPU runs at stock's top for its bin, 1344 MHz. Nor V8's heap
      flags: 35.7 and 38.8 against 37.7 twice. Of the 61 switches 35 hand work over and 24 are
      threads pushed off a busy core. The costliest hops outside the page's script, a decoded frame:
      the decoder's thread 4.6 ms, the browser process to labwc 2.1, Chromium's compositor to the
      page's 1.8. Of the decoder's thread 1.4 ms is the floor, a bare VA loop's; about 0.7 is our VA
      driver's to save (its flag file opened every frame, its buffers freed and allocated again),
      0.4 tells the GPU's thread of each picture, and a second thread takes 2.7 to pass messages. A
      bare page shows the same clip at 58.4 of 60, full screen with sound off, the box 49 % busy
      (2026-12-23): Chromium has room, YouTube's page takes it. Ours to cut there, in per cent of a
      core: sound 27, labwc 19, of it about 5 to bind and unbind the GL context a buffer, the VA
      driver 4. The GL context's part is gone (wlroots `0014`) and the driver's is written, both
      measured in the bare page; in YouTube they show no gain: 35.4, 23.3, 35.3, 33.7 and 35.4
      against 34.3, 35.1 and 34.4. A larger sound buffer is no way: at 2048 samples the sound trails
      the picture by 36 to 56 ms and a pause takes 208 ms, against 6 to 28 and 93 to 110. Next: why
      one sound period costs eight wakeups, then what makes the page's script dear.
- [ ] **YouTube's full screen takes its full-screen layout**: on the M2 Plus on next2 its button
      fills the screen with the watch page, sidebar beside the video, and Chromium composites the
      video, 25 a second for 1080p60. 👤 Whether a person's click shows the same. Its button pressed
      before YouTube's own page has come does that on the M2 Plus on 6.1 and the H313 too
      (2026-12-23); pressed after, the M2 Plus takes the real layout. So the first press may have
      been early here.
- [ ] **YouTube plays past a minute signed out on the M2 Plus**: the player stalls at 60 s and shows
      "Something went wrong", in the patched Chromium and in Firefox ESR alike.
- [ ] **An EDID override's reset gives the screen its own EDID back**: on the M2 Plus on next2 the
      connector kept no EDID after `reset`, ran 1024x768 under a 2256x1504 desktop, and stayed dark.
- [ ] **Chromium's full-screen bubble whole over the video**: a video whose plane starts after the
      bubble shows covers the bubble's lower part. Appendix below.
- [ ] 👤 On the M2 Plus on next2, Big Buck Bunny's VP9 4K60 in Chromium, inline and full screen:
      whether the screen still goes black at times, as the owner once saw.

## Falkon on WPE WebKit: the desk's browser on GLES 2

- [ ] **Falkon on WPE dropped if the patched Chromium plays well**: a 1080p video watchable and the
      desk moving beside it, on `lima` and `panfrost`. Then `falkon`, `qtwpewebkit`, `wpewebkit` and
      this section go, and the work below with them.

Falkon on WPE WebKit through `qtwpewebkit` is a browser that draws on a GLES 2 GPU, `lima`'s, where
Firefox and Debian's own Chromium paint on the CPU. It is worth shipping only as a browser that
decodes video, and encodes a call's, in hardware on every family. What it still lacks.

- [ ] **Falkon on WPE as the desk's `falkon`**: Debian's, on Qt WebEngine, draws on Lima yet decodes
      video on the CPU.

### Video

- [ ] **Hardware decoding in Falkon on every family, for every codec a site sends**: H.264, HEVC and
      VP9, as a file and through Media Source Extensions as video sites stream it.
      `tools/validate/browser.py` plays each clip both ways and names the decoder WebKit made. The
      M20, first run, files only: all nine clips decoded on the engine, presented at 0.63 to 0.90 of
      their rate at 1080p60, under 1 fps at 4K60. The H313 and the M2 Plus are still to run.
- [ ] **Falkon showing what it decodes on the H313**: H.264 1080p60 as a file decodes 34 frames a
      second and shows 12, where Chromium shows every frame at 1.00x; WPE's MiniBrowser never
      reports. On 18 November, with WPE 2.54.3: VP9 1080p60 as a file decodes 49 a second and shows
      0.1.
- [ ] **WebKit picking `tvb-va-driver`'s decoders**: on the M20 it takes GStreamer's stateful
      `v4l2vp9dec`, ranked as `vavp9dec`, which stalls; the driver's profile demotes only the
      stateless `v4l2sl*` ones. On 18 November, through GStreamer's V4L2 decoders: H.264 presents
      nothing, HEVC as a file fails with "Could not read from resource", and only VP9 1080p plays,
      0.88x as a file, 0.76x through MSE.
- [ ] **YouTube at 2160p60 for a whole video**: on the M2 Plus, chosen in the player's menu, it
      plays VP9 3840x2160@60 (itag 315) through `vavp9dec`, the web process at 38% of a core, then
      after about a minute stops with "Something went wrong" and an empty buffer while the box
      downloads at 178 Mbit/s. On the H313, with Panfrost's alignment fixed, Falkon decodes and gets
      the same cut-off (403s on itag 18) while Chromium plays the same video two minutes through.
      Not the user agent: a genuine Chrome one played once and was cut off the next run, as was
      WebKit's own Chrome quirk. Tallied on 19 November, eight runs a box: a run plays its three
      minutes or stops about 33 seconds after play, half and half, AdBlock on (5 of 8) or off (4 of
      8), with the 403s on itag 18 in full plays and stopped ones alike. In a stopped run the page
      itself closes its MediaSource, no WebKit or GStreamer error before it: YouTube's script ends
      it, at the same point each time, as a check it makes of the viewer would. Untried: a person's
      session on a screen, which a headless one with a synthetic click may not pass for.
- [ ] **YouTube playing in Falkon, every time and on every family**: on 19 November it plays on the
      M2 Plus, VP9 through `vavp9dec` across six size switches, played by the check's click
      (`wlrctl`) with the page's console on (`FALKON_ENABLE_JS_OUTPUT`). Earlier runs there and on
      the H313 ended in "Something went wrong" after a 403 on the player's fallback stream (itag
      18); on the H313 the page also takes a minute, its web process at 160% of a core. On the H313
      `vavp9dec` decodes, but Panfrost rejects its pictures ("unsupported offset or stride
      alignment") at YouTube's small sizes, and the player gives up.
- [ ] **YouTube on the M20**: its VP9 through MSE stops after a few frames on `v4l2vp9dec`; with the
      V4L2 decoders demoted, WebKit makes no decoder at all. Meson's VP9 hands a picture over a
      packet late. And the box has 2 GB with 512 MB of CMA: Falkon and its web process swap. On 18
      November the video never starts: 0:00 after the play key, the web process at 80% of a core. On
      19 November, clicked: `v4l2vp9dec` decodes (2639 interrupts in two minutes), then its CAPTURE
      pool fails to allocate at the player's size switch, with CMA 390 of 512 MB free and nothing in
      the kernel log; the player shows "Something went wrong".
- [ ] **A file that sometimes shows nothing**: Falkon played HEVC 1080p60 at 0 frames once on the M2
      Plus, where every other H.264 and HEVC file plays at 1.00x at 1080p and 4K, and VP9 1080p60 at
      0 once on the H313, 0.92x the next run.
- [ ] **Falkon losing its compositor on the M20**: an HEVC 1080p60 MSE play on 20 November ended
      "Error reading events from display: Broken pipe", the file play before it fine. Once; watch
      whether it repeats, and what labwc logged.
- [ ] **The check's file numbers that do not add up**: VP9 4K60 as a file on the H313 reported a
      media rate of 1.04x to 1.14x from 16 to 40 pictures decoded a second, and H.264 1080p60
      "failed" at 54 fps shown with 60 decoded and the clock at 1.00x. Find what
      `requestVideoFrameCallback` counts on WebKit's file player, and judge a play on the clock and
      the frames decoded and shown together.
- [ ] **YouTube above 480p on `rk35xx`**: its player switches VP9 size mid-stream, which MPP fails;
      the player stops with an error.
- [ ] **YouTube's first minute at full quality**: the page's start-up load holds its bandwidth
      estimate near 1 Mbit/s for about 70 s, then 25 to 35.
- [ ] **VP9 4K60 at its rate on `rk35xx`**: 44 fps presented with the sandbox on.
- [ ] **Every clip at its rate**: 1080p60 and 4K presented at 91 to 93% of the clip's rate on the M2
      Plus, at 30 fps as at 60.
- [ ] **4K30 on `sunxi-h616`**: VP9 and HEVC stall at about 2 fps where `gst-launch` keeps up; 4K24
      plays. On 18 November Falkon plays H.264, HEVC and VP9 4K at 0 to 0.3x on the H313, files and
      MSE, where Chromium plays 4K30 at 0.9 to 1.0x. On 19 November GStreamer alone keeps up at 4K30
      there: VA into DMABuf decodes HEVC at 66, VP9 at 69 and H.264 at 41 frames a second, and into
      `glimagesink` HEVC presents 37 and VP9 56, into `waylandsink` 51 and 53. So the decoder,
      Panfrost's import and the display keep 4K; the stall is in WebKit's or `qtwpewebkit`'s
      presentation, holding pictures the decoder then waits for. Falkon's own HEVC 4K30 there runs
      0.28x, 0.54x and 0.84x from one run to the next, and Chromium's 0.75x to 1.00x, with
      `avahi-daemon` at a fifth of the box in one: a 4K verdict wants repeated runs on a quiet box.
      With AdBlock's cache warm, three runs: HEVC 4K30 as a file 0.41x, 0.15x, 0.15x, through MSE
      0.77x, 0.82x, 0.72x (Chromium's file 1.00x, MSE 0.74x to 0.78x). The file player pauses for
      buffering again and again ("Pausing stream for buffering"), on a clip of 30 Mbit/s that HEVC
      1080p60 has too and plays: WebKit's HTTP source, which hands its data over on the web
      process's main thread, falling behind at 4K, is the suspect. It was its download's pause: 2%
      of the clip, resumed at 80 ms of media. With `0009` (no pause below 32 MiB) HEVC and VP9 4K30
      files play at 1.00x there, twice over. H.264 4K30 plays at 0 to 0.35x, 12.6 decoded a second,
      where GStreamer alone presents it at 33 (`glimagesink`) and 34 (`waylandsink`): the Cedrus
      engine's own edge, H.264 4K at 30 being the H616's stated limit, with WebKit's cost on top.
- [ ] **The media download's floor found, not fixed at 32 MiB**: WebKit pauses a file's download at
      2% of its size and resumes below 1%, which for a small 4K file left the decoder starving on
      the H313; `0009` sets a floor of 32 MiB under both. Fixed bytes are wrong at both ends: a
      high-bitrate stream can drain 32 MiB in seconds, a low one holds minutes. Find it instead:
      from the stream's bitrate (its size over its duration, or the demuxer's), keep some seconds of
      media ahead, bounded by the box's memory; then send that, not the constant, upstream.

### Calls

- [ ] **A call in Chromium stays on the box's encoder** (Low): 2 of 46 calls on the M2 Plus were
      encoded by OpenH264, 1 of 22 on the 3518D, 1 of 6 on the M2 Plus on 2026-12-10, though the
      driver offers the encode (6.1.172 of the next release, 2026-12-25). The earlier one began
      below 360p, where WebRTC goes to software by its own rule, and stayed there; the three of
      today were not looked at for it. Next: the call's first frame sizes, from
      `chrome://webrtc-internals`' statistics, in a call that falls back.
- [ ] **A 720p30 call shows each picture it decodes on the RK3528** (Low): Chromium decodes 29.7 to
      30.2 a second on the M2 Plus and shows 28.8 in the median, 23.9 at worst, so `browser.py`'s
      call fails in 16 of 42 at its mark of 28.5; on the 3518D 28.0 and 24.3, 15 of 18 (2026-12-25).
      Not Chromium's or labwc's patches: by turns with those of a day before it fails as often. Nor
      the GPU's clock or a full thread (2026-12-10). Pictures come in bursts, two in one frame of
      the screen, is the suspicion. Next: their times at the decoder and at the page, in one call.
- [ ] **A camera in a call**: with `vivid` on the M20 as a camera (1280x720, GStreamer captures it),
      WebKit lists no device: its web process enumerates inside the sandbox, which binds
      `/dev/video*` but not `/sys/class` or `/run/udev`, so GStreamer's V4L2 provider finds none.
      WebKit expects cameras through the camera portal and PipeWire, which the test's session does
      not run: `browser.py`'s `call-camera` to run in a session with PipeWire and the portal.
- [ ] **A canvas captured at 30 frames a second in WebKit**: a 720p30 call from a canvas sends 15 to
      19 frames a second on the H313 and the M2 Plus, in Falkon and MiniBrowser alike, where
      Chromium sends 29 on the H313. Every frame captured is encoded, and the encoder makes 53 a
      second. The capture is the cap: WebKit reads the whole canvas back on the main thread, 14 ms
      at 720p, in a zero-delay timer that waits behind the page's own rendering, so it runs about 19
      times a second while the page paints 54. A camera's frames come through GStreamer and miss it;
      untried without a camera.
- [ ] **A constrained-baseline H.264 encoder on the M20**: see the Amlogic list; until then a WebKit
      call there has no hardware H.264.
- [ ] **Firefox's calls in hardware**: Firefox ESR 153 encodes WebRTC's H.264 with libx264 even when
      hardware encoding is forced, so its calls stay on the CPU.
- [ ] **Firefox's media sandbox, off for hardware decoding**: Firefox ESR 153 decodes through VA
      only with `MOZ_DISABLE_RDD_SANDBOX=1`, which `tvb-va-driver`'s generator now sets where the
      engine is MPP, Cedrus, rkvdec or Hantro: a sandbox around untrusted media given up. Decide:
      keep it, or find what the sandbox blocks (a device node, an ioctl) and allow only that.
- [ ] **A webcam's MJPEG decoded in hardware in a call**: a USB camera sends MJPEG at 720p and up,
      and WebKit captures through GStreamer, so `vajpegdec` through `tvb-va-driver` takes it where
      its JPEG decode works; Chromium and Firefox decode it on the CPU.

### Page start-up

YouTube's home page on the M2 Plus settles 22 s after Enter cold and 13 to 18 s warm (22 November):
9 s to the server's skeleton, then 13 s booting about 10 MB of script on one Cortex-A53 core,
parsing and running it while three cores sit mostly idle. Measured and ruled out, each within a
second of the baseline: JSC's JIT sooner (`JSC_thresholdForJITAfterWarmUp=100`), one compiler thread
each, the `performance` governor, Falkon's ad-blocker off, `-mtune=cortex-a53`, a Safari user agent.
JSC obeys the options: with its JIT off the cold load takes 31 s.

The public suites on the M2 Plus (23 November), each browser in a fresh profile on a headless
2256x1504 output at scale 1.5, Speedometer 10 iterations:

| Browser                    | Speedometer 3.1 | JetStream 2.2 |
| -------------------------- | --------------- | ------------- |
| Falkon                     | 0.778           | 22.40         |
| MiniBrowser, WPE WebKit    | 0.845           | 22.62         |
| Chromium 156, V8 and Blink | 1.02            | 25.46         |

Falkon's own cost is the ad-blocker (0.72 with it, 0.78 without, at 3 iterations); JetStream 3.0
runs in both WebKits (14.16 and 14.23) but not in Chromium, whose preload of its 466 MB fails. Ideas
to probe:

- [ ] **Chromium's time on the same box, as the target**: YouTube cold and warm in Debian's Chromium
      or in Falkon on QtWebEngine, so the gap to V8 is a number, and how much of it its code cache
      closes.
- [ ] **A bytecode cache for a page's scripts**: V8 keeps a script's compiled bytecode with the HTTP
      cache from about its second load, so a warm start skips most parsing and compiling; JSC
      compiles every script anew each visit. It has the machinery (Apple's `JSScript` caches
      bytecode), not the plumbing into the network cache. Parsing and bytecode generation were about
      a seventh of the main thread's time on YouTube's boot.
- [ ] **A script parsed off the main thread**: V8 streams a large script's parse and compile to
      other cores as it downloads; JSC parses on the main thread once it has it all.
- [ ] **WebKit built with profile-guided and link-time optimization**: an instrumented build run on
      YouTube and other heavy sites on a box, then a rebuild with the profile, as browsers ship;
      worth perhaps a tenth to a fifth on the engine's own code: parser, runtime, DOM, style.
- [ ] **YouTube kept resident**: a page already booted, throttled in the background, opens at once;
      a preload at idle after login would hide even the first boot. Costs a few hundred MB of the 4
      GB and a design for where the page lives.

### Falkon

- [ ] **The ad-blocker's generic hiding at its cost**: EasyList's 13,636 `##selector` rules become
      `css-display-none` on every page and frame, one stylesheet each style recalculation checks;
      Speedometer 3.1 on the M2 Plus scores 0.72 with it and 0.79 without, plain WebKit 0.82. To
      choose: drop generic hiding (network and site rules stay), or apply only the selectors whose
      classes and ids the page has, as uBlock Origin does.
- [ ] **A page's screen wake lock**: `navigator.wakeLock.request("screen")` is refused with
      `NotAllowedError` (seen in Speedometer), so a video site cannot keep the screen from blanking
      while it plays; QtWebEngine grants it, and `swayidle` would need the inhibit passed on.
- [ ] **Inspect Element at the clicked node**: Falkon's panel holds WebKit's own Web Inspector,
      Safari's: `setInspectedPage` shows it in the devtools page's view
      (`webkit_web_view_toggle_inspector`, the view WebKit makes taken into a `WebWidget`), tested
      against QtWebEngine and seen in Falkon on the H313 (Ctrl+Shift+I). Inspect Element opens the
      panel; selecting the clicked node has no call in WebKit's API.
- [ ] **Chrome extensions**: WPE 2.54's API reads an extension's manifest, permissions and icons
      only; running one needs WebKit's extension controller in its GLib API.
- [ ] **Printing**, built on nested event loops WebKit's API does not run.
- [ ] **Downloads paused and resumed, and Save Page's complete HTML**: WebKit's downloads do
      neither, and it saves a page as MHTML only.
- [ ] **Speed-dial thumbnails**, rendered through QtWebEngineQuick's QML today.
- [ ] **PyFalkon's plugins**, bound to PySide's WebEngine types.

### `qtwpewebkit`

- [ ] **A page frame on screen without a copy of its own**: `WebWidget` is a `QOpenGLWidget`, so
      each frame WebKit composited is drawn again into the widget's framebuffer, and Qt composes
      that into the window: a full-size pass on the GPU per frame that MiniBrowser does not make.
      WPE keeps each buffer's EGLImage (`WPEBufferDMABuf.cpp`); only the texture is rebound per
      frame.
- [ ] **AFBC for the page's buffers**: `qtwpewebkit` offers WebKit no formats or modifiers, so its
      buffers are linear; on Panfrost, AFBC would cut the bandwidth of each pass after.
- [ ] **Video on its own plane**: decoded pictures go through `glupload` and `glcolorconvert` (NV12
      to RGBA), WebKit's compositing, `qtwpewebkit`'s pass and the compositor's; WPE's hole-punch
      would put them on a display plane and spare every pass. In progress: `tvbvideoplanesink` hands
      the decoder's dma-buf to a subsurface under the page, labwc puts it on a plane; 4K60 at 48 to
      55 fps on the M2 Plus, and about one start in five freezes the video.
- [ ] **Video in AFBC on its plane**: `tvb-va-driver` can offer each decoder's own AFBC
      (`research/va-driver/afbc-detect.patch`), but GStreamer's `va` offers downstream only the
      linear modifier a plain surface exports (`sys/va/gstvacaps.c`); then `tvbvideoplanesink`
      taking `DMA_DRM` caps with it, and labwc putting it on the one plane that reads it (Cluster0
      on the RK3528). Less memory traffic at 4K60;
- [ ] **A texture per page buffer**: `WebWidget::paintGL` binds each frame's EGLImage to its one
      texture with `glEGLImageTargetTexture2DOES`; WPE keeps the EGLImage per buffer already, so a
      texture per buffer would leave nothing to rebind.
- [ ] **A scheme handler's reply read as it arrives**: `QWebEngineUrlRequestJob::reply()` reads its
      device once with `readAll()`; QtWebEngine reads as data comes, so a `QNetworkReply`, a process
      or a pipe not yet complete is cut short. Hand WebKit a stream fed by the device's `readyRead`
      instead.
- [ ] **A redirected main frame told on plain HTTP**: without fetch metadata a request is the main
      frame when its URL is the page's, which a redirect's target is not yet; a block on it then
      neither shows as the main frame's nor fails the load. Tell it by the navigation in flight.
- [ ] **The faster colour conversion, per board**: WebKit's GL sink turns each NV12 picture into an
      RGBA texture on the GPU (`glupload`, `glcolorconvert`); `WEBKIT_GST_DISABLE_GL_SINK=1` gives
      its fallback sink, `videoconvert` on the CPU with ORC's NEON. A weak GPU (Mali-450 on the M20)
      may lose to NEON, if the decoder's buffers are cached. Measure both on each board, 1080p60 and
      4K60, file and MSE, and set the faster in the session's environment. The CPU's cost is the
      read: fuseamp's NEON pass over Cedrus's uncached CAPTURE on the H313 takes 127 ms a 1080p
      picture, so the CPU path needs the decoder's buffers cacheable (its FFmpeg `0036`, `0037`; for
      WebKit, `tvb-va-driver`'s), and then a NEON NV12-to-RGB loop of its own if `videoconvert` is
      short. On the GPU, one full-frame pass is dear: fuseamp's measures 11.8 ms a 1080p picture on
      the H313's Mali-G31, 17.8 ms on the M20's Mali-450, so at 4K a second pass alone outruns a 60
      Hz frame. First find whether WebKit's `glcolorconvert` converts or passes NV12 through to its
      compositor's YUV shader; if it converts, fold the conversion into the compositor's draw, each
      plane imported as its own image (fuseamp's `GpuPictures.cpp`: luma and chroma at their own
      offsets and pitches in bytes, YUV to RGB in the shader), one pass. H313, 20 November, MSE: the
      GL sink shows 56.4 of 57.5 decoded at H.264 1080p60 and 47.2 of 60 at VP9 4K60; `videoconvert`
      13.1 and 0.6, its reads of the uncached CAPTURE: the H313 keeps the GPU.
- [ ] **AdBlock's first compile off the critical path**: on a profile without its cache, WebKit
      compiles Falkon's filter lists into content rules on one core for 40 seconds on the H313, from
      about 25 seconds after start (`ListStore Queue`); cached after, in
      `~/.cache/falkon/qtwpewebkit-content-filters`. Every list update pays it again.
      `qtwpewebkit`'s conversion now writes its JSON directly instead of through Qt's JSON objects:
      EasyList, 77,464 rules, in 2.4 s instead of 9.2 s on the M20, the same rules; WebKit's own
      compile after it remains.
- [ ] **AdBlock compiled per subscription, kept until it changes**: `qtwpewebkit` hashes all of
      Falkon's lists into one identifier and keeps only the latest compiled list, so any change, a
      custom rule even, recompiles EasyList's 77,000 rules, and a profile that applies its small
      lists before EasyList arrives deletes EasyList's compiled list. One compiled list per
      subscription, each kept until its text changes, compiles only what changed.
- [ ] **Shorter patterns for WebKit's content-rule compile**: every `||` rule starts with
      `^[a-z][a-z0-9+.-]*://([^/]*\.)?`, and `^` becomes a character class; WebKit builds its state
      machines from these, about 40 s of a core for EasyList on the H313. Measure the compile with
      simpler equivalent prefixes, as Safari's converters write them, before changing any.
- [ ] **A console message's line**: `javaScriptConsoleMessage` gets a page's messages with
      QtWebEngine's levels and texts, through the web process's `console-message-sent`, but line 0:
      without an inspector attached WebKit finds no caller frame for `console.log`. An
      off-the-record profile's page sends none, by WebKit's design.
- [ ] **Falkon rebuilt when `qtwpewebkit`'s ABI changes**: a member added to `QWebEnginePage` left
      the Falkon built before it unable to start against the new library, at the same `0.1.0`. Until
      1.0, Falkon needs an exact `libqtwpewebkit0` and a rebuild with it.
- [ ] **A stable ABI on QtWebEngine's Qt 6 API, as 1.0**: each public class's state behind a
      d-pointer, as Qt keeps it, so a fix never changes a class's size; soname 1 frozen, and the
      tests checking the exported symbols and class sizes against it.

### Release

- [ ] **Sunshine built from a tag that stays** (Low): the recipe takes upstream's newest tag, a
      daily prerelease that upstream deletes later, and a tag gone stops the whole plan. Its last
      full release is `2026.914.233613` (2026-09-14). Next: whether our patches fit that one; else
      one tag named in the recipe, moved by hand after `tools/validate/stream.py`, from a copy of
      the repository that keeps it, as `swt6621s` has one.
- [ ] **Packages**: `packages/desktop/qtwpewebkit` and `packages/desktop/falkon` build
      `libqtwpewebkit0`, `libqtwpewebkit-dev` and Falkon as Debian's `falkon` on them; shipped once
      YouTube plays on every family, before the desktop that recommends Falkon.
- [ ] **`patches/wpewebkit` upstream, first of all**: each one carried is a WebKit build ours to
      keep; the recipe retires with the last. `0001` and `0003` to `0009`, so it retires once Debian
      ships them; `0002` is WebKit 2.56's already. Each first checked against WebKit's main branch,
      then sent as a bug with a layout or API test. Likely taken: `0001` (MPP's devices bound as the
      sandbox binds `/dev/mali`), `0005` and `0006` (they tighten security), `0007` and `0008` (one
      window per user activation, as the spec and Chromium). A new API needs its use: `0004`.
      Doubtful: `0003`, a script's DOM node as an empty object, QtWebEngine's behaviour rather than
      a bug. `0009` goes as a bug report, its fix the floor found from the stream (above), not 32
      MiB. Falkon's own (`patches/falkon`: the `FALKON_WPE` build switch, AdBlock through content
      blockers) go to KDE next, so Debian's Falkon builds on qtwpewebkit without ours. Against
      WebKit's main, 20 November 2026: `0009` is fixed upstream another way, pause at 20 MiB and
      resume at 2 MiB (bug 322499, PR 72408): drop ours, backport it, check the H313's 4K. `0008` is
      half fixed by PR 75999 (a forced gesture no longer revokes the user's): backport it, then see
      whether ours is still needed. `0001` goes as a follow-up to bug 311007 (V4L2 in the sandbox),
      rebased. `0004` as "is-popup too late in create", after bug 325290, with a `TestUIClient.cpp`
      test. `0007` with a layout test on bug 248767. `0003`, `0005`, `0006` reverse upstream choices
      (JS handles; bug 271345; Apple's reverted CORS enforcement): opt-in API, or kept in
      qtwpewebkit instead.

- [ ] **`browser.py` plays Chromium in a window**, the panel's bar visible, as a person uses it;
      `--kiosk` stays for the full-screen layouts.
- [ ] **`browser.py` reads the screen back and fails a broken picture**: black, a whole frame of
      noise or blocks in the video's rectangle, through the display controller's writeback, where
      flip counts pass all three.

- [ ] **`browser.py`'s page plays as YouTube does**: MSE switching resolution mid-play (1080p to 4K
      and back), controls fading over the video, the page scrolled, theatre mode and full screen, at
      YouTube's codecs and bitrates; the owner's YouTube shows faults the page does not.
- [ ] **`browser.py` fails a play whose buffer comes back while shown**: Chromium's `WAYLAND_DEBUG`
      read for a release before the next commit, as wlroots `0005` once allowed.
- [ ] **The cursor smooth while a video stutters**: the owner sees both at once.
- [ ] **Chromium shows the H313's 4K60 at 60**: VP9 4K60 decodes at 60 a second, 28 to 51 reach the
      screen, the page layout the lowest; the CPU is the limit, 86 % busy at its top 1344 MHz with
      the video on a plane. H.264 is decoded to 4K30 only, as the H616 is specified. Measured
      2026-12-14 on 7.3.9. On 6.18.68 (2026-12-16): 28.3 to 54.7 on screen across the 10 cases, 59
      to 60 decoded. `perf record -a -g` over 8 s inside a full-screen play's measured window: 2.8 %
      idle, Chromium's code 53.2 %, the kernel 35.6 %, labwc 8.5 %. The kernel's share is Chromium's
      system calls (futex 5.6 %, ioctl 4.5 %, its IPC's socket sends 4.2 %) and thread switches (7.8
      %), no single hot spot; by thread, its main threads 22.5 %, `ThreadPoolSingleThread` 13.2 %,
      `Media` 10.8 %, `VizCompositorThread` 10.7 %. With Debian's `chromium-dbgsym` its own time is
      flat: the allocator's two top functions 2.45 %, task scheduling's and Mojo IPC's each under 1
      %, no function a fix. `--in-process-gpu` is worse: 16.7 to 18.3 on screen. The factory tree's
      top CPU point is 1344 MHz too (`opp-1344000000`, `factory_board_translated.dts`): no clock to
      add. By reading, not measured: Chromium lets two frames be on their way at once and one is
      done only when the display has turned to it, so 35 ms or more from draw to done rules 60 out
      whatever the CPU does (appendix, two frames in flight). In AFBC 10-bit 4K60 shows 40 to 49
      (2026-12-24). Next: one traced play of it, and the same with one frame allowed.
- [ ] **Chromium's 4K60 on the H313 holds its rate through a boot**: on 6.18.68, VP9 4K60 full
      screen showed 35 to 42 on screen early in a boot, then 24.6 to 27.9 in each of six later
      rounds (2026-12-16, some under `perf` or a `/proc` sampler), decoding 55 to 60 and the video
      on its plane throughout; seen in that boot only. After a reboot 18 rounds held 39.4 to 41.4
      (MSE 40.8 to 42.5), across a session restart, the VA suite and a lock, and after a round under
      `perf` (36.0 itself); the dma-buf count, unreclaimable slab and labwc's files flat.
- [ ] **A 4K60 desktop streams 60 new pictures a second** (Low, the owner's call 2026-12-18: 40 at
      4K is acceptable; the stock firmware caps its capture at 1080p, by the owner): the M2 Plus on
      6.1.172, forced to 3840x2160@60 (`tools/validate/edid-qemu-3840x2160.bin`), Sunshine capturing
      NV12 at 1920x1080 through the display's writeback, `hevc_vaapi`: 53 to 59 received (0 to 6.8 %
      of frames lost to the network, not the box: its socket, queue and driver drop 0.03 %), 42.8 to
      50.1 new pictures a second, while the box's `mpv` drops 12 in 30 s (`stream.py`, 2026-12-18).
      The writeback is the limit: `research/writeback-capture-rate`'s `wbcopy`, NV12 1920x1080 from
      the 4K screen, 39.3 to 40.1 captures a second, 15.7 ms a copy, one or two in flight; the whole
      3840x2160 the same, 40.0, 13.0 ms a copy, so the rate is not bandwidth; 960x540 and 2560x1440
      are refused. A copy fits one refresh, so the rate may be a commit taking two refreshes, as on
      the H313 before `0836`, rather than the hardware: labwc's flips during a capture would show
      it.
- [ ] **Sunshine streams the M20's desktop at full rate**: on 6.18.68-1, 2256x1504 (test EDID), HEVC
      by VA, mpv playing a 1080p60 clip, Sunshine with `0009`: 11.0 to 11.4 received a second, 5.6
      to 6.3 new pictures, host latency 229 to 241 ms. lima's fragment pipe 98 % busy, but not its
      clock: pinned at 285 MHz 9.8 received and 5.0 new pictures, at 500 MHz 11.0 to 11.4 and 5.5 to
      5.8, at 744 MHz 11.3 and 6.4. Over 4 s of a stream Sunshine's capture thread waits 2.97 s on
      lima's fragment interrupt and its encode thread 2.23 s: both wait on the GPU's jobs. A capture
      without the GPU needs the VPU's VDIN1 loopback as a writeback connector (`amlogic.md`).
- [ ] **A stream from the H313 reaches 60 a second**: the released 6.18.68-1 lacks
      `linux/tvbian/allwinner/0836` (built before it was committed), so its writeback captures every
      other refresh, 30 a second. A kernel with it captures 60 a second, every picture new and in
      order (`research/writeback-capture-rate`). On it a Sunshine `0009` stream receives 34.6 to
      36.1 a second (2026-12-16, kexec of a local build): the box is 82 % busy, and Sunshine's audio
      of a silent desktop takes about 1.2 cores (perf, 2026-12-16): PipeWire's data loop 12.5 % of
      the box, Sunshine's Opus encode 6.8 %, its audio sends 5.7 %, `pipewire-pulse` 3.6 %; 5 ms
      packets, Moonlight's choice. Opus at Sunshine's settings takes 5.9 % of a core for silence. A
      5.3 ms period (`tvb-desktop`) cuts its missed cycles from 192 to 15 in 10 s. With
      `stream_audio = disabled`: 54.2 to 55.5 received, 57 % idle. On the released kernel
      (2026-12-17, each stream in a fresh session) the audio threads take about one core, 37.5 to
      38.2 received; a 240-frame quantum, Sunshine's own 5 ms read, changes neither. Its audio
      sender makes 296 `sendmsg` calls a second, one a packet (200 Opus, about 100 parity), against
      the video sender's 70, and spends about 60 % of its time in the kernel's UDP send; encryption
      4 %. Batching is no lever: a Python program sending the same pattern (2026-12-17) costs 3.5 %
      of a core idle and 20 % during a stream, and a block's last packet and its parity in one
      `sendmmsg` 19 %: sends cost more on the busy box, not more of them. The H313's streams so far
      went over Wi-Fi, its Ethernet unplugged. PipeWire's quantum forced to 1024 (2026-12-17,
      6.18.68 with `0836` by kexec, two streams each): received 49.0 and 49.1 against 38.8 and 39.2
      at 256, but new pictures 18.8 and 18.9 against 39.1 and 38.8, 9 and 16 frames older than the
      one before; the extra encodes take the video engine from the H.264 clip's decodes (mpv dropped
      578 in 19 s at 1024, 4 in 20 s at 256; labwc flips 60 a second at both). With a VP9 clip: 45.3
      to 45.5 received, 43.9 to 45.1 new at 256; 48.4 to 49.0 and 47.0 to 47.5 at 1024, every frame
      in order: 8 % for four times the audio latency.
- [ ] **The H313 plays 1080p60 without drops while it streams**: its H.264 decoder and encoder share
      one video engine. mpv playing a 1080p60 H.264 clip drops 0 frames in 10 s while idle or while
      `wbcopy` captures 40 a second; while FFmpeg encodes 1616x1080 through VA at 55 a second, 112
      (at 35 a second, 96); during a Sunshine stream without audio, 450, so the stream shows 12 to
      23 new pictures a second at 55 received (2026-12-16). Capacity, not order: a 1080p60 decode
      takes 9.5 ms of the engine a frame, so 60 decodes and 55 encodes ask for more than a second
      each second; the decoder first would move the drops into the stream (`allwinner.md`, the
      encoder's time a frame). Untried: a lower stream rate or size while a video plays.
- [ ] **A stream stays live after its output is turned off and on**: on the H313 (6.18.68-1, local
      wlroots, labwc, Sunshine), the first stream after HDMI was turned off and on was black (Y 16)
      or nearly, 4 of 4, each with one refused commit
      (`[PLANE:54:plane-3] busy with a previous     commit`). On 6.18.68 with `0831`, by kexec,
      `wlr-randr` off and on before each stream: 17 of 18 live at 23.5 to 35.4 new pictures a
      second, one at 0.2, no commit refused in any. Left: that one stream, and `0831` in an
      installed kernel.
- [ ] **A new session starts without waiting on the last one** (Low): on the M20 (6.18.68-1) a
      session restart came up 92 s late, the old user manager waiting 90 s on BlueZ's `mpris-proxy`.
      It loses a SIGTERM sent before its main loop runs, 3 of 20 at 10 to 20 ms after its start (the
      3518D, 2026-12-22); whether that was the M20's case is not shown. Waits on the owner: a BlueZ
      of ours with that fix, or none.
- [ ] **The desktop names the libliftoff it needs**: `tvb-desktop` forces libliftoff on VOP2 and
      DE3, where only ours (`0014`) writes a plane's zpos. With Debian's, a video meant over the
      desktop goes on a plane under it, hidden on the screen and in Sunshine's stream. At the
      desktop stack's release, `tvb-desktop` depends on `libliftoff0 (>= 0.5.0-1.1+tvb1)`. Until
      then, a local install of the stack takes our libliftoff with it: a local build sorts below
      Debian's.
- [ ] **Panfrost refuses a dma-buf it cannot import**: given a `memfd`, `panfrost_bo_import` gets no
      GEM handle and dereferences the missing buffer (`pan_bo.c:494`): Sunshine crashed on the H313,
      where lima returns `EGL_BAD_ALLOC`. A Mesa patch upstream can take.
- [ ] **Sunshine streams the H313's desktop at 60**: with Sunshine `0010` keeping the NV12 capture
      buffers, 58.3 to 58.6 received a second, 55.9 to 57.1 new pictures, 46 ms host latency, none
      older (2026-12-17, 6.18.68 with `0836` by kexec, a VP9 1080p60 clip, 1616x1080 from the
      2256x1504 test screen); the same Sunshine without it 45.3 to 45.5. Left: the last few frames a
      second, measured as before (the encoder's time, the capture thread's waits). An H.264 clip
      takes the video engine from the encoder: its own item below.
- [ ] **Moonlight shows a writeback stream's black as black**: its Vulkan renderer shows every
      stream as full range, so the writeback writes full range for a stream (`Broadcast RGB` on its
      connector, asked by wlroots `0010`) and Sunshine `0004` labels it so. On the H313 with
      `linux/tvbian/allwinner` `0839` black reads 0 (was 28); the RK3528's writeback waits for its
      own.
- [ ] **A stream from an HDR screen shown right in SDR**: streams are SDR only, as no encoder takes
      10-bit (MPP refuses HEVC Main 10 on the M2 Plus, VA on the M20). labwc 0.20's `<core><hdr>`
      puts a screen in HDR on wlroots 0.20's Vulkan renderer; once a desktop does, its writeback
      captures PQ, which the stream needs mapped to SDR.
- [ ] **Sunshine's GPU copy without its NV12 conversion**, where the display driver has no
      writeback: the capture converted on a 2D engine or taken by the encoder as RGB, the GPU
      drawing it once. Appendix below.
- [ ] **The writeback capture on `ext-image-copy-capture-v1`, sendable upstream**: wlroots `0010`
      extends `wlr-screencopy`, and takes a buffer smaller than the frame it announced. Durable: the
      backend's writeback and its capture split, one change each, the sizes a writeback takes
      announced by the compositor; Sunshine `0004` on the same protocol. Appendix below.
- [ ] **Sunshine on our FFmpeg**: its package links LizardByte's prebuilt static FFmpeg 9.1,
      downloaded unverified at configure; reevaluate building it on ours, `ffmpeg9` with `libcbs`.
- [ ] **wayvnc for using the desk remotely**: Debian's, reachable only through SSH, in
      `docs/sunshine.md` beside Sunshine.
- [ ] **Sunshine's keyboard and mouse work right after it is installed** where `uinput` is a module,
      `sunxi64` and `rk35xx-next2`: the postinst loads it now, checked only where it is built in.
- [ ] **A frame of more than 64 MB of tile lists on lima** (Low): Mesa's `0008` lets the heap grow
      to 64 MB, and at 3840x2160 a frame of 600 full-screen quads draws, one of 1100 loses its GP
      job and shows nothing (the M2 Plus, 6.1.172, 2026-12-24). No program seen to need it. Next:
      the frame split in two jobs where its lists near the limit.
- [ ] **A program killed with many jobs waiting ends at once on lima** (Low): a test client that
      never waits for its frames took 11 s to go on 6.1 (the M2 Plus, 2026-12-24), whose kill waits
      for each queued job's dependencies, and 2 s on 6.18.71 (the M20, 2026-12-25), not looked into;
      with three frames in flight 0.2 s on both. Both with
      `drm-lima-end-a-context-s-PP-queue-before-its-GP-queue`. Next: mainline's asynchronous kill of
      an entity, for 6.1.
- [ ] **Our lima repairs offered upstream** (Low, sending is the owner's): Mesa `0005`, a render
      target overrunning its buffer, and `0008`, the tile heap up to 64 MB; the kernel's
      `drm-lima-end-a-context-s-PP-queue-before-its-GP-queue`, a PP job run after its GP job was
      killed. Each is written to be sent. Next: rebased on `drm-misc-next` and Mesa's `main`,
      `checkpatch.pl --strict`, then the owner.
- [ ] **labwc draws again after another client's GPU fault**: after Sunshine's jobs faulted lima,
      labwc stayed up but completed no capture, and the screen stayed black until restarted.
- [ ] **A captured screen shows the video on a plane**: labwc composites while a capture holds the
      output, as wlroots' scene does, and an AFBC video, which it cannot composite, reaches the
      capture through VOP2's writeback, or leaves AFBC while a capture runs.
- [ ] **Falkon on Qt WebEngine against Chromium on the M2 Plus**: frames shown and decoder, file and
      MSE, with Qt WebEngine's VA-API on and off.
- [ ] **Debian's Falkon on Qt WebEngine decoding through our VA driver**: its Qt WebEngine 6.8.2 is
      built without VA-API, so only a rebuild of `qt6-webengine` with it brings the driver in.
- [ ] **Chromium's 4K video in a window on a plane**, never drawn green by the GPU.

## Appendix: YouTube 4K60 on the M2 Plus

- The plane path needs labwc's libliftoff (`tvb-desktop`'s environment now sets it), Chromium's
  `WaylandOverlayDelegation` (`chromium-gles2`'s Chromium file) and Mesa `0003`.
- 4K60 needs AFBC: linear is more than the memory carries, and has no plane while the desktop holds
  Esmart0, the one 4K Esmart line buffer. AFBC reaches Cluster0 with the VA driver's `TVB_VA_AFBC=1`
  and Mesa `0004`.
- Full screen, the video on Cluster0 at first, then off it, composited: at 1080p60 and 1440p60 the
  decoder keeps up (56 to 60 a second, clock 1.00×), the CPU has room, and 13 to 21 reach the
  screen. Hiding YouTube's controls and gradients keeps it off the plane. Windowed plays show 19 to
  26 a second as well, and leave the plane too.
- Off the plane, the GPU composites the video: Lima's `gp` interrupt at 100 to 300 a second, 0 with
  the video on Cluster0, 0 to 2 for a local page. Chromium's trace: one overlay candidate a frame,
  the root's damage the video's rectangle, so the candidate is refused. Not the cause: ambient mode
  (hidden, or the light theme), GPU rasterisation, a clip half a pixel short of the video (patch 3
  given a whole pixel of slack).
- Chromium places YouTube's video subsurface below the page's (`place_below`, `WAYLAND_DEBUG`), the
  underlay strategy; a local page's stays on top, but its in-page layout's once as well. Removing
  the player's clip and rounded corners and hiding all it draws over the video keeps it below.
- A view transition's snapshots lay over the player; without view transitions it stays below.
- labwc does put the underlay on Cluster0 below the desktop's plane. The cost is the damage:
  Chromium keeps an underlay's damage when its quad has no surface damage index, so each new picture
  redraws the page's hole and labwc's desktop plane on the GPU. Hiding `.ytp-overlays-container`,
  the one layer found over the video, kept it below.
- A local MSE play switching from 360p to 1080p mid-stream, as YouTube's player does, keeps 60.
- Not the decoder: YouTube's own VP9 4K60 (format 315, 16.4 Mbit/s), 30 s of it, decodes through the
  VA driver alone on 6.1 at 76 fps linear and 102 in AFBC; in the watch page 33 to 38 a second.
- YouTube's embedded player opened alone refuses to play (Error 153): it needs a hosting page.
- YouTube's TV interface (`/tv`, a TV's user agent, "Watch as guest"): on the M2 Plus it served this
  video at 1280x720 and 30 fps, none dropped, the CPU 23% busy; its page has no `movie_player`, and
  it saw the screen as 1504x1002 whatever `--force-device-scale-factor` said.
- At 4K60 the CPU is the limit besides: the renderer's main thread 72 to 91% of a core, YouTube's
  service worker 77%, 5 to 14% idle over four cores. Bypassing the service worker frees its share;
  the plays still fail, 15 to 38 on screen.
- Over QUIC the network service's IO thread takes 80% of a core and the buffer runs dry;
  `tvb-va-driver` turns QUIC off. Windowed plays still run dry at times, the decoder keeping up.

## Appendix: Chromium's full-screen bubble under the video

- Chromium makes the bubble a desync subsurface of its window's root surface (`WaylandBubble`, for
  any bubble with a parent window; no flag picks a popup).
- A video's overlay subsurface, also a child of the root surface, is added on top of the stack when
  first made (`WaylandSubsurface`), and restacked only against other overlays, never the bubble.
- So a video whose subsurface is made after the bubble sits above it. Wayland's stacking says so,
  and labwc shows it as asked: on the M2 Plus, the bubble at (500, 45), 503×52 logical pixels, and
  the video from y 78 lose the bubble's lower third.
- The fix is in Chromium's source: overlay subsurfaces stacked below the window's bubbles.

## Appendix: a stream's frames out of order

Sunshine 2026.1210.14002 on the M2 Plus, capturing through labwc's `wlr-screencopy`
(`capture = wlr`, paced at 60 Hz) and encoding `hevc_vaapi` on `/dev/dri/va`. mpv plays a 60 fps
clip full screen on the 2256x1504 output, each frame's number in bars across its top; Moonlight
streams 1920x1080 at 60.

| Measure, Sunshine's own packets   | Found                             |
| --------------------------------- | --------------------------------- |
| frames encoded                    | 335 in about 14 s                 |
| each picture                      | encoded twice                     |
| clip frames between new pictures  | 5: about 12 new pictures a second |
| a frame older than the one before | 8 of 335, 1 or 2 clip frames back |
| torn: two numbers in one frame    | 5 of 335                          |

FFmpeg's `hevc_vaapi` and `h264_vaapi` through the driver on the same clip keep all 300 frames in
order, so the old frames come from the capture, the compositor's or Sunshine's handling of it.
`grim`, the same protocol into shared memory, 300 captures of the bars 185 ms apart: none older than
the one before. What Sunshine adds is left: the copy into a dmabuf, at 60 Hz, and its GPU conversion
to NV12 before the encoder reads it. `stream.py`'s counts miss all three: it reads Moonlight's
received frames, the repeats among them.

Sunshine's conversion ends in `glFlush`, and the encoder reads the VA surface at once. With
`glFinish` there instead (a scratch build), 124 frames: none torn, no picture encoded twice, 6 clip
frames between pictures, steady after the first 60. Those first 60 hold 9 swaps of neighbouring
pictures (255, 248, 271, 259). So the encoder reads a surface the GPU is still drawing: the driver
does not wait for the dmabuf's write fence. The swaps at the start are a second fault.

The driver waiting for an input surface's write fence before encoding (`surface_wait_writes`),
upstream's `glFlush` kept: 331 frames, none torn. Each picture is still encoded twice: Sunshine's
pacing, with about 12 new pictures a second. 5 steps back remain, each after a picture from ahead
(250, 266, 260; 124, 139, 128): a video buffer shown on screen rewritten by a newer decode while the
capture still reads it.

With the driver also waiting for a decode's target to be idle (`surface_wait_idle`), mpv on it: 334
frames clean; then 580 frames, 3 torn and 2 back, every one within 8 frames of the clip's loop,
where mpv seeks to its start. Left: the loop's seek, and Sunshine's 12 new pictures a second.

`stream.py`'s `order` check reads the numbers from Moonlight's window, recorded on the Mac: 1800
frames a run. The installed driver: 97 older than the one before, 10 torn, 11.5 new pictures a
second. The driver with both waits: none older, none torn, but 8.8 new pictures a second,
Moonlight's host latency 183 ms against 29: a wait takes far longer than the GPU's work.

The waits themselves take under a millisecond (`strace`), yet removing only those two calls brings
back 23 frames a second and 30 ms, and the disorder: the cost follows the synchronisation, not the
wait. Next: each wait alone.

Each alone: the decode wait is free (22.8 frames a second, 30 ms) and leaves 5 older; the encode
wait carries the slowdown (9.2, 179 ms), as Sunshine's own `glFinish` did. The GPU's conversion of a
2256x1504 capture to 1080p NV12 is what a correct stream waits for: next, its cost on the Mali-450.

The GPU scheduler's trace during a stream: the Mali-450's fragment processor busy 96% of the time,
labwc's screen copies 60% (47.7 jobs a second), Sunshine's NV12 conversion 35% (47.6). Each captured
picture is drawn twice by the GPU: the whole 2256x1504 output, the video included, then converted. A
stream at the video's rate needs that work off the GPU, the conversion on a 2D engine or the
encoder, or the capture cheaper.

## Appendix: the display's writeback

Measured on the M2 Plus, 6.1.172, by `display.py --only writeback_stream`: an NV12 capture of the
whole screen, every plane blended, AFBC video included, each frame at 60 Hz, at 3840x2160 as at
1920x1080 and 2256x1504. Rockchip's table gives 1920x1080 as the largest, held only against the
writeback connector's modes. A writeback is done a frame after its commit: the capture runs a frame
behind. On a YCbCr output the video plane's levels come back compressed twice, an item on `rk35xx`'s
page. Only the display's master commits a writeback job, so Sunshine cannot take one alone while
labwc holds the screen.

Known here, by connector on the box, 2026-12-10: the RK3528 and RK3518 on the vendor 6.1 have
`Writeback-1`; the H616 on mainline 7.3 has it through our DE33 writeback, NV12 at most 2048 wide,
so a 4K screen is captured at half size; the GXLX2 on mainline 7.3 has none, mainline `meson-drm`
having no driver for the VPU's VDIN loopback. Mainline VOP2 on next2 is unchecked.

## Appendix: Chromium's video on the M20

- 7.3.8 with `linux/tvbian/amlogic/0014`, a 2256x1504 EDID forced, a test login,
  `browser.py --only h264-1080p60`: the GPU on `simple_ondemand` or held at 744 MHz, the same 16 to
  24 on screen for a window or full screen; the composited frame, not the GPU's clock, is the limit.
- `WLR_DRM_FORCE_LIBLIFTOFF=1` changes nothing: the overlay plane (NV12, YU12 and others) has an
  immutable zpos 0 under the primary's 1, and wlroots places planes only above its composition. An
  underlay needs the primary in `AR24` with the video's rectangle transparent.
- 6.18.68-1, `browser.py --only h264-1080p60` with `WAYLAND_DEBUG`, 2026-12-16, a fresh session:
  Chromium hands labwc the video as NV12 subsurface buffers in every case, 8 to 26 a case, with
  `WLR_DRM_FORCE_LIBLIFTOFF=1` or without; 13 to 32 on screen at full size, 25.6 to 59.8 at 160 px.
  `meson_overlay_plane` stays at `fb=0`, so labwc composites the video on the GPU: the cost is that
  composition, not Chromium. A first trace that day showed no NV12 buffers; not reproduced. Not a
  factor either, the same on the M2 Plus whose video keeps its plane: Chromium's GPU state
  (`SystemInfo.getInfo`), labwc's globals and dmabuf formats (`wayland-info`), AFBC, two objects a
  frame.
- 2026-12-16, why the plane stayed empty: wlroots' debug log showed
  `drmPrimeFDToHandle failed: Invalid argument` and the video's layer as forced composition with no
  framebuffer: meson's display refuses the VA driver's surfaces, which since `b3b12f5` have their
  own memory from `/dev/dma_heap/system`. From `default_cma_region` (root-only, opened to `video`
  for the probe) the layer goes on plane 40 as NV12, mpv's and Chromium's.
- meson-vdec's H.264 trace at each source resume, about 28 lines a second and a fifth of a core in
  journald, is `dev_dbg` in `linux/tvbian/amlogic/0002` since; plays not measured again.

## Appendix: Chromium's start

- The M2 Plus, 6.1, Chromium 156, headless to `about:blank` with a used profile: 2.5 s through
  `/usr/bin/chromium`, 3.0 s through the binary alone, whose missing flags load the address bar's
  WebUI popup and parse 1.1 s of its scripts. A new profile: 3.4 to 6.0 s.
- CPU-bound: 8.75 s of CPU on 2.8 cores in 3.2 s, 61,600 page faults. The loader's symbol lookups
  (`do_lookup_x`) take 8% of it; 102 libraries, 21,800 relocations.
- Its trace: the browser's setup before its message loop about 0.9 s, the profile's creation 370 ms
  of it (`chrome::RegisterProfilePrefs` 210 ms); the renderer's `RenderThreadImpl::Init` 730 ms.
- At start it calls `accounts.google.com/ListAccounts`, `update.googleapis.com` and a component
  download from `edgedl.me.gvt1.com`. `--disable-background-networking`,
  `--disable-component-update`, extensions and sync off: no faster headless.
- A window to a loaded page, a used profile, in the desktop: 3.4 to 3.8 s. Its trace adds what
  headless skips: `ChromeBrowserMainParts::ToolkitInitialized` 925 ms, the GPU process's
  `ui::CreateGbmDevice` 424 ms and GL init 493 ms, the first raster flush 431 ms.
- `ToolkitInitialized` is Chromium's own code: GTK takes 2% of the browser's CPU, and
  `--gtk-version=4` or `--ui-toolkit=qt` start no faster. Naming it needs Debian's debug symbols.
- The loader takes 12.5% of a windowed start's CPU, half of it in `gbm_create_device`'s `dlopen`:
  Mesa's `libgallium` (35 MB) links `libLLVM` (123 MB), loaded in three processes. `mesa/0000`
  builds it without LLVM and the drivers no box uses: `gbm_create_device` 145 to 60 ms on the M20,
  and Chromium's windowed start to a loaded page 4.45 to 4.03 s there.
- Loaded at start besides: GTK 3 twice and GTK 4 once, `liboptimization_guide_internal.so`
  (on-device machine learning), `libva` with the VA driver, NSS's soft token.

## Appendix: mpv's 4K60 on the RK3528

- Every drop is mpv's output's (`frame-drop-count`); `decoder-frame-drop-count` stays 0.
- H.264, VP9 and HEVC 4K60 all reach the same plane, `Esmart0-win0`, linear NV12 at 3840x2160 scaled
  to the 2256x1504 panel: HEVC passes on that path.
- H.264 drops more full screen than in a window, 414–417 of 600 against 249; VP9 the other way, 76
  against 110, and 38 in `desktop.py`'s run. Runs vary widely.
- `desktop.py`'s clips, `testsrc2` at 3840x2160 60 fps: H.264 25.6 Mb/s, VP9 67.2, HEVC 16.0. To
  null through VA, the session idle: H.264 43 fps, VP9 73, HEVC 91; with a paused 4K frame on the
  plane 41, 69 and 85. `h264_rkmpp` reads the same 43, so neither VA nor FFmpeg holds H.264 back:
  this clip is past the engine at 60 fps. VP9 has 9 fps of headroom with the plane busy.

## Appendix: Chromium's two frames in flight, by reading

Chromium 156.0.8078.159, wlroots 0.18.2, labwc 0.8.3; read on 2026-12-24, nothing here is measured.

- **The limit** is a constant: `number_of_buffers = 3`, `max_pending_swaps` one less, in
  `components/viz/service/display_embedder/skia_output_device_buffer_queue.cc`.
  `DisplayScheduler::DesiredBeginFrameDeadlineMode()` skips a frame at the limit, which a trace
  shows as `Swap throttled`.
- **No switch raises it.** `--double-buffer-compositing` lowers it to one. Five buffers and
  deadlines that move the limit are Android's alone. Neither the compositor nor the GPU's driver is
  asked. Raising it means a patch of the binary, one instruction.
- **When a frame is done:** `WaylandFrameManager::MaybeProcessSubmittedFrames()` answers for a frame
  once every buffer of the frame before it is released: not at `wp_presentation`, not at the frame
  callback. Each frame also waits for the callback of the one before it to be sent at all.
- **When labwc releases:** wlroots gives a plane's old buffer back in its page flip handler, so a
  frame is done as the display turns to it. A frame that comes while a flip is pending waits for
  that flip, then for its own at the next refresh: 17 to 33 ms from its commit at 60 Hz, before the
  time Chromium takes to draw and send it.
- **What could shorten it without a patch of Chromium:** `wp_linux_drm_syncobj_v1`. Offered it,
  Chromium takes a release as soon as its fence exists (`DRM_SYNCOBJ_WAIT_FLAGS_WAIT_AVAILABLE`),
  not when it has signalled, so a compositor that hands out the flip's fence at its commit answers
  up to a refresh sooner. labwc 0.8.3 does not offer it; wlroots 0.18 has the protocol and leaves
  the release to the compositor.
- **What a third frame would cost:** a page buffer, 8 MB at 1920x1080 or 32 MB at 3840x2160, and a
  video picture held longer, 17 MB in AFBC of 10-bit 4K, 20 MB in HEVC. A redraw waits one refresh
  more where the GPU is behind: with five buffers beside YouTube's glow on the M2 Plus the slowest
  tenth of redraws took 233 ms, for 78 (`docs/chromium-gles2/worklog.md`). Three in flight once
  crashed the H313's GPU process at 1080p60.
- **The test:** a 10-bit 4K60 play with `--double-buffer-compositing` beside a plain one. If the
  limit is what holds it, one frame in flight shows about half as many; if not, about the same.

## Appendix: the cursor behind a client's GPU jobs

- Measured with a uinput mouse moved at 60 Hz, labwc's `DRM_IOCTL_MODE_ATOMIC` traced
  (`syscalls:sys_enter_ioctl` filtered on its PID), 20 s each.
- The M2 Plus on 6.1.172, glmark2-es2-wayland `refract` full screen: idle 2366 commits, no gap over
  50 ms, the longest 19 ms. Under `refract`, stock `lima`: 186 and 184 commits, 92 and 91 gaps over
  50 ms, the longest 1446 and 1456 ms.
- Not a stall: glmark2 hides the pointer over its full-screen surface, and with no cursor to draw
  labwc commits only for `refract`'s frames. In a stalled run (2026-12-14) the cursor plane
  `Esmart2` held no fb, the composited layer on `Cluster0` kept one fb, and labwc submitted 4 GPU
  jobs in 10 s against glmark2's 23494. A test of this needs a client that keeps the pointer shown.
- The stall comes and goes, with `refract` full screen only: some runs make 136 to 186 commits with
  67 to 92 gaps, the longest 1.4 s; others about 2110 commits and one gap, at `refract`'s scene
  change. What picks the state is not known: not the GPU's clock, not the plane (the composited
  layer on `Esmart2`, the cursor-type plane, or `Cluster0` in good runs alike), not labwc's age.
- Composition does not wait behind the client's jobs: `refract` in a 1280x720 or a 2200x1400 window,
  the pointer visible and drawn by the GPU, gives 2400 commits, the longest gap 35 ms.
- Full screen, glmark2's 3008x2004 buffer goes on `Esmart0` (labwc `0001`), so a stalled commit most
  likely waits for that buffer's frame, 9 commits a second against its 5 to 6 frames. Not shown yet:
  a trace of the commit against the buffer's fence.
- glmark2 hides the pointer over its full-screen surface: in a good run the composited layer's fb
  never changes.
- Context priority does not change it: Lima contexts at a priority (a kernel patch after Panfrost's
  JM contexts, Mesa offering `EGL_IMG_context_priority`, labwc given `CAP_SYS_NICE`) gave the same
  numbers with and without, stalled runs and good ones alike. Not kept.
- The M20 cannot show it: its HDMI's hotplugs every 10 s make gaps of 177 ms idle as under load.

## Appendix: A film under a page on a 4K screen

The H313 at 3840x2160 and 60 Hz, 6.18.71, 2026-12-25. Measurements: `docs/h96max-h313/worklog.md`.
All files are in `build/tmp/desktop/ytf/after-push/`, on the host that builds, not in git. The
patches apply to the sources as `64e3cf73` patches them, in this order:

| File                                                                       | Goes to                                          |
| -------------------------------------------------------------------------- | ------------------------------------------------ |
| `0017-alloc-try-the-layout-there-was-before-searching.patch`               | `patches/libliftoff`, after `0016`               |
| `0006-output-a-video-alone-on-the-display-the-composition-off.patch`       | `patches/labwc`, in place of `0006`              |
| `0012-output-a-page-s-own-buffer-beside-bars-too.patch`                    | `patches/labwc`, in place of `0012`, with `0006` |
| `0013-output-PROTOTYPE-the-drawn-part-of-a-still-page-alon.patch`          | on the two above, never as it stands             |
| `upstream/0001-media-controls-Do-not-restart-the-hide-timer-on-ever.patch` | Chromium's source, for upstream                  |

**libliftoff's repair, `0017`.** Before its search it tries each layer on the plane it had last, a
new layer on any, without the composition layer. Where all fit there is nothing better, and the
deadline cannot end that try before its first answer. Its test, `underlay-deadline`, fails without
it.

- Film put above the new thing: with a deadline of 1 ms 0 of 203 trials in mpv and Chromium, where
  the released one has 58 of 60; with 16 ms 0 of 80 in mpv with busy cores.
- A search: 3.5 ms median idle, 64 worst; 2.0 and 89 with busy cores under Chromium; 0.8 and 15
  under mpv. At most 3 tests; one test commit alone took up to 58.
- **Open:** in Chromium with 16 ms, 2 of 49 and 2 of 39 trials, 0 of 144 in the other four runs. The
  second run was traced: libliftoff gave every layer a plane in all its 285 searches, so its search
  is not the cause there; the first is not traced. Next: `hidden.py` printing each trial's time, and
  labwc's `take_refusal()`, `refused_buffer()` and each real commit's return code in the same clock.
- Not measured: a film the display really refuses. labwc asks again after 0.25 to 5 s as before.

**The pointer, `0006` and `0012`.** The composition goes off with the pointer in sight, on its own
plane: 4K60 shows 45 to 60 from the fourth second on, 6 to 25 before. Not tried: the pointer moving.

**The drawn part alone, `0013`.** The page of Chromium is a transparent buffer of the whole screen
in a layout no plane of the H313 reads. After 250 ms without a change labwc looks where it is drawn,
in strips of 128 lines on the GPU, copies that part into a linear buffer for a plane and takes the
composition off. Any change brings the whole page back in the same commit, by `0017`'s way back.

- Captures by the writeback at each change without the page's things: 0 of 865 with a deadline of 1
  ms, 0 of 1844 with 16. Before `0017`: 11 of 808.
- Shown a second: a still mark of 40x40 50 to 60, longest wait 0.53 s; a bar every 5 s 46 to 60, 6
  to 15 in the second after each change; a glow that never rests 0 to 16, as without it.
- Decoder beside a plane, HEVC and VP9 a second: 40x40 83.2 and 84.0, the bar 81.8 and 83.1, the
  whole page 51.0 and 55.6.

Missing:

- what the look costs a film that is not short of memory, on a 1920x1080 screen; it holds up labwc's
  one thread, 22 ms a step in one log and 168 at most;
- YouTube with its watermark on this version: 48 to 58 a second at 720 lines on an earlier one, 27
  without it;
- the M2 Plus: its GPU's look missed 5 of 44 single pixels in 19 ms, its samples need to overlap;
- the M20: its driver refuses a page's plane smaller than the screen (`EINVAL`, 6.18.70);
- the debug log to `/tmp/look.log` and the settings read from `/tmp` taken out, a test, then the
  owner's review.

**Chromium's cast button.** Each `playing` event starts its hide timer anew, so a film that runs
short keeps it. The patch is neither compiled nor run; it has a unit test.

**Tests**, `tests/` in the same folder; most run on the box from `/var/tmp/ae66frame/hid`, beside
`tests/session_check.py` of this repo:

| File                                            | Does                                                                                                         |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `uselab.sh`, `screen.sh`, `autologin.sh`        | the labwc under test mounted, the screen forced, a login                                                     |
| `hidden.py`                                     | something new over a film: how long hidden, put behind or not                                                |
| `load5.sh`, `probe.sh`, `libliftoff-probe.diff` | its runs; the trace of each search, on `0017`; `lift.log` is its last                                        |
| `gap.py`                                        | labwc's pause after mpv's volume display                                                                     |
| `phase2.py`, `switch.py`, `cutrun.sh`           | the prototype: captures at each change, the rates                                                            |
| `drmcut.py`, `look.py`, `faint.py`              | which cut-outs a plane takes, the look's time, single pixels                                                 |
| `ytcut.py`, `ytover.py`, `ytlayers.py`          | YouTube with its watermark                                                                                   |
| `liftoff-test.sh`, `bl.sh`, `mk.sh`             | libliftoff's tests; both packages built, from the clones `lo`, `lw`, `repo-lo`, `repo-cut` beside the folder |
| `grey-2160p60.mp4`, `tv1080.bin`                | the film, the EDID at 1920x1080                                                                              |

The EDID at 3840x2160 is `tools/validate/edid-qemu-3840x2160.bin`, `tv2160.bin` to the scripts.

## Appendix: 4K60 in Chromium on the M20

By reading, 2026-12-25 (Chromium 156.0.8078.129); nothing built. Amlogic's FBC, which the display's
video plane alone reads, can reach Chromium by two ways:

| Part                         | V4L2 directly                                           | The VA driver, decoding in place                     |
| ---------------------------- | ------------------------------------------------------- | ---------------------------------------------------- |
| Kernel                       | CAPTURE `AMF8`, `AMFA` (`meson-codecs` `0025`), in tree | the same                                             |
| Chromium                     | the format, its modifier and a second plane, patched    | nothing                                              |
| VA driver                    | –                                                       | a CAPTURE buffer lent to a surface before its decode |
| Mesa (lima), wlroots         | take Arm's AFBC from Chromium alone; Amlogic's too      | the same                                             |
| A video no plane shows       | a rule to write, in Chromium                            | the VA driver's rule for AFBC                        |
| Who asks for our own formats | the VA driver, FFmpeg and Chromium                      | the VA driver and FFmpeg, as today                   |

- V4L2 fits the buffers as they are: they are the decoder's own, exported once.
- Lending works on Cedrus (`backend_request.c`). It needs a decoder that writes into the buffers in
  the client's order, as meson-vdec does since `0106` to `0116`, that takes VP9 with few CAPTURE
  buffers queued (`amlogic.md`), and a session with CAPTURE set up before its first packet.
- A linear picture decoded in place saves the copy alone, not the memory traffic.
- The kernel is ready for lending (6.18.71, HEVC and VP9, 8 and 10 bits, 1080p and 2160p,
  2026-12-25): CAPTURE takes `AMF8` or `AMFA` before the first packet, and the decoder goes on
  without a size event. With one buffer lent a packet, in an order of the client's own, 120 of 120
  pictures each landed in the buffer lent for them. The compressed pictures are an ordinary
  session's to the byte, but for the addresses of their own pages.
- VP9 needs its buffers three packets ahead, or its reserve of three repaired (`amlogic.md`), and
  either codec a spare one at a drain, for the empty buffer with LAST.
- What both ways need outside, three small changes, each beside the one for Arm's AFBC:
  - Mesa `0004`: lima imports `DRM_FORMAT_MOD_AMLOGIC_FBC` in the scatter layout, for a plane alone;
    never the basic layout, which hangs the S905L3.
  - Mesa `0009`: P010 in it as well, asked for by that modifier.
  - wlroots `0006`: NV12 with it taken as `YUV420_8BIT`, P010 as `YUV420_10BIT`.
- Mesa `0007`, which tells the decoder that its picture is drawn, then works as it is, and labwc
  knows the layout already, for mpv.
- `AMF8` and `AMFA` are ours. Mainline has the display's modifier only; for a decoder it takes one
  format code a layout, as Qualcomm's `QC08C`.
