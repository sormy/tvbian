# Allwinner: what is left, every board

Ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high, medium, low.

## High

Nothing is open.

## Medium

- [ ] **FFmpeg says when the kernel refused a picture**: Cedrus refused every picture of an HEVC
      stream with -22, and FFmpeg through the VA driver counted them all as decoded and exited with
      0 (the H313, 6.18.71, 2026-12-25). A refused picture is to be an error or marked damaged. By
      the code the VA driver returns success for it and tells only the client that syncs the
      surface, which FFmpeg decoding to nothing never does. A second case: the driver gives a
      compressed picture 4 MiB, and a 4K HEVC stream whose key frames are larger loses all its
      pictures as silently. Next: the driver's answer at the picture's end, and the buffer sized by
      the picture or grown.
- [ ] **7.3's Cedrus decodes streams side by side**: `0843`, `0844` and `0845`, which keep one
      stream from spoiling another on the shared engine, are in `sunxi64` (6.18) alone; they apply
      to 7.3's Cedrus as they are. With them `0842` below, and `0279`, whose absence from
      `sunxi64-next` has no reason on record. Closed by a build of it and `video.py`'s `beside`
      suite on 7.3.
- [ ] **7.3 shows an H.265 AFBC picture where it begins**: `0842`, Cedrus reporting that the engine
      writes an H.265 AFBC picture 4 lines down its buffer, is in `sunxi64` (6.18) alone; it applies
      to 7.3.11 but has not been built or run there. It goes into `sunxi64-next`, or the kernel that
      replaces it, with a 4K HEVC play on the H313 at 8 and 10 bits.
- [ ] **The H616 boards' trees lag their generator by four device-tree patches of Armbian's**: the
      translator takes the SoC tree from `sunxi64-next`'s series, so `d79f8ed3`'s adoption reaches
      every H616 board's tree when it is next made: about 30 pin groups (`/omit-if-no-ref/`), the
      vendor's `dump_reg`, `sunxi-info` and `addr-mgt` nodes, BL31's reserve raised to 512 KiB, and
      a GPU passive trip at 85 °C with its map. The committed trees carry none (2026-12-23). Each is
      kept or declined on the H313 first. The reserve can be declined: our TF-A v2.14 links BL31
      into the 256 KiB the trees reserve, as `BL31_LIMIT` is DRAM base + `0x40000` and `bl31.ld.S`
      fails the link past it, `.bss` and translation tables included; its image in the H313's
      `u-boot.bin` is 45,164 bytes. The trip only adds cooling, slowly: `cpu-thermal` already cools
      the GPU from 70 °C; in `gpu-thermal` a single passive trip leaves `power_allocator` no
      switch-on, so its gains come from 85,000 m°C and only the integral term cuts the GPU's 1100 mW
      above 85 °C, and a device takes the deepest state its zones ask. The vendor nodes, which no
      mainline driver binds, are still to judge.
- [ ] **A 1080p60 video in mpv without drops on the shipped 6.18**: on the H313, 6.18.68-1, mpv
      playing a 1080p60 H.264 clip full screen on an idle box drops about 7.5 frames a second (52 in
      each of three 7 s), none in the decoder; a local build with `linux/tvbian/allwinner/0836` and
      `0296`, by kexec, drops 0 (2026-12-16). Closed by the next sunxi64 release, checked on it.
- [ ] **H616 on 6.18: CEC reads no physical address** where 7.3 reads `1.0.0.0` from the same
      monitor. 👤 a real screen: an EDID override reaches neither kernel's CEC. The code that sets
      it is the same on both: `0103`'s `sun8i_hdmi_enc_hpd_notify`, the bridge connector's hotplug
      path and `dw-hdmi-cec.c` (read 2026-12-17). Next: on the screen, whether 6.18 calls
      `hpd_notify` with the screen connected (`/sys/kernel/debug/cec/cec0/status` after a replug).
- [ ] **HDMI YCbCr 4:2:0 on request on 6.18**: its connector offers no colour-format property. 7.3
      offers RGB, 4:2:2 and 4:2:0 with `linux/tvbian/allwinner/0299`, each sent as asked
      (`display.py`'s `color_format` on the H313, 2026-12-16). 6.18's DRM core lacks the property
      itself (`drm_connector_attach_color_format_property`, its atomic state and the bridges' format
      choice from it, in `drm_connector.c`, `drm_atomic_uapi.c`, `drm_atomic_helper.c`,
      `drm_bridge.c` and `drm_edid.c` on 7.3): a core backport, for the owner's review.
- [ ] **H616: deep suspend, parked.** The H616 has no SCPI core, so TF-A needs its own
      `SYSTEM_SUSPEND`: DRAM self-refresh and a wake path from EL3. Large; s2idle meanwhile.

## Low

- [ ] **A damaged stream on Cedrus leaves the kernel quiet and costs no wait**: the VA suite's
      damage cases of `hevc-main`, `hevc-main10`, `vp9-p0`, `vp9-p2`, `mpeg2` and `mpeg4-sp` fail on
      `frame processing timed out!`, `mpeg4-sp` also past its 3.4 s in all ten sparse and dense
      damages (the H313, 6.18.71, `tvb-va-driver` of `350eda45`, 2026-12-25; 119 other checks pass).
      HEVC and VP9 have done so in `video.py`'s `corrupt` since 2026-12-07, MPEG-2 then under dense
      damage alone, MPEG-4 not at all; on 2026-12-18 and 22 seven damage cases of the VA suite
      failed here, their names not kept. Next: `mpeg4-sp` on 6.18.70, whether its timeouts are new;
      then which syntax error leaves the engine without an interrupt, and the job ended by it
      instead of the watchdog.
- [ ] **A sound 4K film starts without Cedrus timing out on the H313**: once, at 23:13:31 UTC on
      2026-12-25, as Chromium began `grey-2160p60.mp4`, HEVC 4K60, full screen under a page with a
      bar that comes and goes, on a 3840x2160 screen: ten read faults of IOMMU master 0, the
      display, in one second, then `frame processing timed out!` seven times in 3 s, the 0.4 s
      watchdog of one 4K picture after the other. No seek, no damage, the player before it closed
      some 9 s earlier. The test looks at the page alone, so what the film showed is unknown.
      6.18.71, `tvb-va-driver` `f1efc7d6`, and labwc and libliftoff of the held set (`desktop.md`,
      "A film under a page on a 4K screen"), so whether the bundle does it is unknown. Two other
      whole runs of the page and dozens of film starts in the same boot logged none. Cause unknown.
      Next: the same start 50 times each with the bundle's labwc and the set's, the kernel log with
      microseconds and the display's buffers beside it: whose address the display read after it was
      unmapped. Clip and page: `build/tmp/desktop/ytf/after-push/tests/`, `phase2.py`; the log:
      `build/tmp/desktop/regress/h313-before-night.log`.
- [ ] **A plane test does not wait 23 to 32 ms as Chromium starts**: on the H313 a test-only atomic
      commit, 0.5 ms as a rule, took so long before each search libliftoff cut short (6.18.71,
      2026-12-24). Unknown whether it waits for a lock, for memory or for the CPU. Next: the ioctl's
      time with `sched_switch` beside it, over a few starts.
- [ ] **`linux/tvbian/allwinner/0021-mmc-sunxi-Unwind-probe-failures.patch`, in a series or gone**:
      neither Allwinner series names it, though the folder README says it "stays out of `-next`",
      implying 6.18 takes it. `patch-sweep ours` lists it unused (2026-12-18). Next: whether
      6.18.68's stable branch carries the same unwinding, as 7.3.7's does.

- [ ] **H616: H.264 4K30 in real time**, as the H616 manual lists ("HP@L4.2 up to 4K@30fps"; H313
      boxes' listings say the same, no H313 datasheet found), about 35 fps for headroom: 29 fps, so
      a 4K24 film plays in real time and only 4K30 H.264 falls short; with tiled references, a B
      picture 38.7 ms. The engine runs at stock's 624 MHz, above the manual's 600 MHz `PLL_VE`
      range; the factory boot0 sets the MBUS as stock.
- [ ] **H616 display: no `RCQ sync timed out`.** `sun50i-planes` logs it on 7.3.7 now and then at
      1080i60, the mode otherwise kept at pace (`display.py`'s `rating`), and on 2026-12-06 alone.
      The self-timed case is fixed by `linux/tvbian/allwinner/0297`. See the appendix.
- [ ] **H616 writeback each frame, at the refresh rate**: `linux/tvbian/allwinner/0836` writes 59.8
      captures a second at 1080p60 on 7.3.8 and 59.7 on 6.18.67, every `display.py` writeback check
      passing; done once `fuseamp`'s suite passes on it. See the appendix.
- [ ] **MJPEG at 4:0:0 on Cedrus**, refused at QBUF today: the engine has a 4:0:0 mode, which ends
      after one MCU without reading the picture's data. See the appendix.
- [ ] **Reboot into FEL from Linux, parked.** Stock writes "boot efex" to `misc` and its U-Boot
      jumps to the boot ROM's FEL; ours needs a flag Linux leaves and our U-Boot reads.
- [ ] **G2D, the 2D blit, rotation and format engine**, through V4L2 mem2mem: no mainline driver.
- [ ] **AVS and AVS+, AVS2 and H.264 MVC decode**, as the datasheet lists: Linux has no stateless
      interface for them.
- [ ] **The display engine's SmartColor**: detail, colour and contrast enhancement and de-noise, as
      plane or CRTC properties.

## Appendix: Allwinner's BSP as the reference

Allwinner's H616 BSP (`sun50iw9`) is in Orange Pi's `orangepi-xunlong/linux-orangepi`, branches
`orange-pi-4.9-sun50iw9`, `-5.4-sun50iw9` and `-6.1-sun50iw9`. None applies to mainline's drivers as
a patch: each gives the register sequences a port follows. Paths are on the 5.4 branch at
`3a4a29414d558664847202f4d8919b8ab8bcf4a8`, the commit
`tools/dtxpy/bases/kernel-h616-vendor-5.4.conf` pins.

| Gap                    | Reference                                                            |
| ---------------------- | -------------------------------------------------------------------- |
| Crypto modes, RSA, ECC | `drivers/crypto/sunxi-ce/sunxi_ce.c`, `v3/`, which `sun50iw9` builds |
| HDMI audio, 8 channels | `sound/soc/sunxi_v2/snd_sunxi_hdmi.c`, `ahub/`                       |
| SD and SDIO tuning     | `drivers/mmc/host/sunxi-mmc*.c`, the tuning mainline lacks           |
| G2D                    | `drivers/char/sunxi_g2d/g2d_bsp_v2.c`, `g2d_rcq/`                    |
| HDMI 4:2:0             | `drivers/video/fbdev/sunxi/disp2/hdmi2/hdmi_core/`                   |
| SmartColor             | `drivers/video/fbdev/sunxi/disp2/disp/de/lowlevel_v2x/de_enhance.c`  |
| SmartColor's stages    | `de_fce.c`, `de_ase.c`, `de_lti.c`, `de_bws.c`, `de_fcc.c`           |
| AVS, AVS2, MVC         | none in the kernel: the BSP decodes in userspace, `libcedarc`        |

## Appendix: H616 writeback each frame

Traced with `trace_printk` and `drm_vblank_event` on 7.3.8 with `0831`, a capture committed on each
flip:

| Step                           | Cost                                       |
| ------------------------------ | ------------------------------------------ |
| the writeback's RCQ submitted  | fetched only at the next vblank: one frame |
| `RTWB_START` after that vblank | the frame already started is missed: one   |
| the capture                    | one frame, its interrupt at the vblank     |

50 ms a capture, 20 a second. Tried, none kept:

- Every writeback register written directly, no RCQ: 31 a second, each capture right, all 40 format
  and scale checks pass. But a self-timed capture (no screen on the CRTC) breaks every capture after
  it, 110: the self-timed path needs its RCQ.
- Direct writes with a screen, RCQ self-timed: kept as `0834`, 30 a second. Its first form broke the
  next screen-timed capture after a self-timed one, the RCQ left running and applying its image over
  the direct writes; `0834` stops the RCQ before writing directly and keeps it for a modeset, which
  also broke on 6.18; `display.py`'s `writeback_self_timed` checks that sequence.
- The next capture prepared in the shadow and started by the interrupt ending the one before: 30.3 a
  second, unchanged. Traced on 7.3.8: the writeback's interrupt comes 0.44 ms after the vblank, and
  a capture started there still ends two frames later; the frame has begun by then.
- The engine left running after its interrupt (no soft reset): no interrupt without a commit, and
  `GCTRL` reads `0x10000000` at each, START cleared. START is one-shot, a frame a START.
- START written during a running capture, its addresses in group B at `0x20` to `0x2c` and
  `ADDR_SWITCH` bit 20 selecting B (bit 0 reads it back): an interrupt each frame, status `0x111`
  (BUSY already set by the next), `writeback_stream` 59.6 a second and `writeback_order` 120 whole
  as shown, 0 torn, on 7.3.8. Kept as `0836`.
- Group B and `ADDR_SWITCH` (`cur_group` bit 0, `auto_switch` bit 16, `manual_group` bit 20) come
  from the BSP's `de_wb_type.h`; the BSP itself uses group A only.

## Appendix: Cedrus and a 4:0:0 JPEG

- Allwinner's `libawmjpeg.so` (`/vendor/lib`, the H313's stock dump), `SetJpegFormat`: sampling
  factors `0x110000`, one component, are format 5; `InitJpegHw` writes the trigger's top byte as
  `format << 3 | 3`, so `0x2b`. 4:2:0 is 0, 4:1:1 1, 4:2:2 2, 4:4:4 3, 4:2:2 vertical 4; any other,
  refused.
- The vendor forces 4:2:0 for 4:2:2 and 4:4:4 alone, and writes the same registers for 4:0:0 as for
  the rest: the size in 8x8 MCUs, both Huffman sets from the one component's tables, the control
  `0x180` with the interrupts.
- Cedrus with format 5, the H313 on 6.18.66, a 1920x1080 gray JPEG: status `0xc001`, done; the MCU
  position `0x00000001`, the VLD offset still the scan's start, bit 2624; the picture untouched. The
  same with the vendor's `MC_NO_WRITEBACK` and `ROTATE_SCALE_OUT_EN`.
- Varied one at a time and together, on 6.18.66: the size in 16x16 MCUs, force-4:2:0 on, the VLD
  length past the headers alone, the second Huffman set from tables 1 and 3, the vendor's control
  bits. Every one ends the same: done, MCU 1, the VLD offset unmoved.

## Appendix: `RCQ sync timed out`

- `sun8i_rdma_sync()` polls the queue's FINISH bit for 40 ms (`SUN8I_RCQ_FINISH_TIMEOUT_US`); the
  queue is fetched at a vblank.
- Not it, on the H313, 7.3.8, a synthetic screen: 400 blocking plane commits back to back at
  1080p24, 1080p60, 1080i60 and 1080i50 (each waits out its frame or field, 41.7 ms at 24 Hz); 60
  non-blocking plane commits each followed at once by a mode change, 1080p60 and 1080p50. No RCQ
  line in any.
- Drawn once each by full `display.py` runs with `linux/tvbian/allwinner/0833` on 7.3.8 (writeback
  ladders, compose, blend, rotation, cursor). Not it alone: 180 captures at 1080p60, 1080p24 and
  4K24 on 6.18.66, and five runs of the writeback ladders on 7.3.8, drew none, though a 24 Hz frame,
  41.7 ms, outlasts the 40 ms poll.
- Reproduced on 7.3.8 and 6.18.67: `display.py --only writeback_self_timed` draws it once a run, at
  the modeset back to the screen after the two self-timed captures, the mixer's queue armed by the
  last self-timed commit never consumed. Not the shared fetch engine's order: arming the mixer's
  queue before the writeback's changes nothing. Nor a picture lost: the check's second self-timed
  capture, of another picture, comes out right 3 of 3, so the mixer's queue is fetched without a
  screen; its FINISH bit alone is not seen. Nor the writeback's write-1-to-clear of its queue's
  status at each submit: left out for self-timed captures, the warning comes as before.
- Fixed for that case by `0297`: the CRTC's disable writes the queue with the CPU when the old state
  was self-timed, the queue then never fetched. On the H313, 6.18.68: the released kernel 1 RCQ line
  a `writeback_self_timed` run, 2 of 2; with `0297` none, 3 of 3, and `display.py`'s writeback,
  compose and cursor checks 53 passed.

## Appendix: what another Allwinner SoC inherits

No board here runs these SoCs, so nothing below is tested: a driver's reach is its match table in
the `sunxi64` tree. The H618, H700 and T507 are the H616's die and take all of it; the X98H is an
H618.

| Driver            | Matches, beside the H616                          | What ours gives them                                   |
| ----------------- | ------------------------------------------------- | ------------------------------------------------------ |
| Cedrus            | A10, A13, A20, A33, H3, H5, A64, R40, V3s, H6, D1 | MPEG-4, H.263, VC-1, VP8, JPEG, H.264 encode, pitches  |
| Cedrus, H6        | H6                                                | also VP9, P010, scaled CAPTURE, HEVC 10-bit            |
| dw-hdmi           | H6                                                | HDR in 10 bits, 4:2:2, HDR10+, HDMI or DVI             |
| dw-hdmi, HDMI 1.4 | H3, H5, A64, through A83T's                       | HDMI or DVI from the connector                         |
| mixer             | H3, H5, A64, A83T, R40, V3s, H6, D1               | the planes' AFBC check, the VI scaler's edge mode      |
| `sunxi-mmc`       | A10, A13, A20, A64, A83T, A100, H5, D1            | the vendor's DDR output phase, the tree's sample delay |
| IOMMU             | H6                                                | a master's port reset, page sizes to 1 MiB             |
| TV encoder        | A10, H3, H5                                       | none: `0089` is the H616's                             |
| `sunxi_wdt`       | A10, A23, A31, D1, A523                           | timeouts past 16 s, armed through sleep                |

Cedrus gates each feature on its variant's capabilities, so an older engine takes only what it has:
VP9, 10-bit and AFBC are the H6 and H616 engines'. Ours stay the H616's where the block is: the
DI300 (the H3, H5 and A64 have `sun8i-di`), DE33's CDC LUT, 10-bit output and line-buffer limit (the
H6's display engine is DE3), the TV encoder, the audio hub and its HDMI rewinds, the clock rounding
and the H616 PHY.

The A523, A527 and T527 (`sun55i`) match only the watchdog: a first bring-up.
