# Rockchip: what is left, every board

In order: bugs, a hang, a reset or a wrong picture first, those reproduced before those seen once;
then missing features, the most used first; then performance short of stock or the vendor's.

## Bugs

- [ ] **Vendor 6.12's IOMMU shutdown skips a detached IOMMU**: `rk_iommu_shutdown` tests
      `iommu->domain` for `NULL`, as 6.1 did, but 6.12 parks a detached IOMMU in
      `rk_identity_domain`, so it reads that static domain as a Rockchip one and calls its
      `opt_ops->shutdown`; `rk_iommu_suspend` beside it tests `&rk_identity_domain`. It does not
      crash a kexec: 6.12's `pstore` console ends cleanly.
- [ ] **H.264 4:2:2 MBAFF decodes right on the RK3528**: luma exact, chroma wrong, U 17 and V 9 dB,
      on both drivers. next2 refuses it, and FFmpeg's `h264_rkmpp` on vendor 6.1 (`0079`).
- [ ] **Sunshine refuses a stream while the output is off, on the writeback path.** `stream.py`'s
      output-off check failed on the M2 Plus with capture through the writeback: no refusal in 20 s.
- [ ] **A full-range client gets full-range pictures from the writeback.** It writes limited-range
      YUV and Sunshine marks the stream full range when Moonlight asks: black shows as `#101010`.
- [ ] **VDPU2 refuses an H.263 picture past its size, in the kernel.** MPP's parser takes the
      standard sizes alone, to 1408x1152, inside the engine's 120 by 127 macroblocks; a custom-size
      picture sent past MPP reaches the engine unchecked, its limit unmeasured. VP8, MPEG-1, MPEG-2
      and MPEG-4 are refused past it.
- [ ] **MPP and FFmpeg leave VDPU2's size to the kernel**: MPP's MPEG-2 parser, which takes MPEG-1
      too, its MPEG-4 parser and FFmpeg's `0031` refuse past 1920x1088, though the engine decodes
      1360x1536 and 1024x2032 and the kernel refuses past its size. Then `video.py`'s decode suite
      reaches the kernel's refusal.
- [ ] **VDPU2 and rkvdec in their power domains**, `PD_VPU` and `PD_RKVDEC`, as the encoder is:
      their CRU reset is unfenced too, though no soft reset has failed on them yet. `PD_RKVDEC` is
      an idle-only domain, as `PD_RKVENC`; `PD_VPU` also holds the eMMC, SD, Ethernet and UARTs,
      whose bus an idle request would stall.
- [ ] **The encoder recovers from a job it cannot finish, without a reboot.** With its bus interface
      reset too it recovers from each reset its safe clear failed; but frames cut short by the job
      timeout dozens of times in a row hang the SoC, on 6.1 and 6.12. See the appendix.
- [ ] **The film plane in the mixed mode is black.** An HDR film at zpos 0 under SDR planes
      (`HDR_BYPASS`): the SDR planes map exactly, but the film comes out black with
      `POST_BUF_EMPTY`, with Rockchip's own blob too. The register image is at fault, not the
      screen. The VOP then underruns until a reboot.
- [ ] **The hardware cursor over a full-screen video leaves the picture whole.** On the M2 Plus, 6.1
      and next2, in Chromium on YouTube, the cursor over the picture smears its right side
      horizontally; at the top of the screen it does not.
- [ ] Vendor 6.1 on the 3518d binds the GPU, crypto, OP-TEE and `rkvtunnel`, which it leaves unbound
      today, and `mtd_vendor_storage`, deferred; 6.12's `screen.py` finds an XRGB8888 GBM config.
- [ ] **A YUV video plane keeps its levels on a YCbCr output.** On the M2 Plus, 6.1.172, with
      `overlay_mode[YUV]` an NV12 plane's limited codes come back by writeback as 16 + code ×
      219/255, compressed again; RGB planes are right. `display.py --only writeback_stream` shows
      it. The HK1 through a YUV overlay at 3840x2160 (`color_format` `ycbcr444`) is exact.
- [ ] **The pixel blend mode "None" shows a plane opaque.** The HK1, 6.1.172 and 6.12.69: an
      interface plane of (200, 100, 0) at alpha 128 over the video comes back (255, 112, 0);
      pre-multiplied and coverage are right. `display.py --only blend_check` shows it.
- [ ] **6.1: writeback at 4K captures the frame shown, or refuses the capture.** A capture whose
      FIFO filled is refused now; 1 large 32-bit capture of 140 on 6.1 still came back part black,
      no FIFO-full seen for it. See the appendix.
- [ ] **Composite writeback captures the picture on the vendor kernels.** The RK3528's engine writes
      nothing of VP1 there, at a field's height or a frame's, so they refuse it; next2 captures it.
      See the appendix.
- [ ] **No `_regulator_put` WARNING when the USB2 PHY is unbound**: its removal puts the OTG port's
      VBUS still enabled, on 6.1 with the probe's fix too. Its power must stay on where a board is
      fed through that socket.
- [ ] **AFBC through a size change.** Only Cluster0 takes AFBC; check whether it refuses an AFBC
      frame mid-play when the stream changes size.
- [ ] **A 4K display on the R69 and the 3518.** Every RK3528 `board.dts` sets
      `esmart_lb_mode = [02]`, a 4K line buffer for Esmart0; the factory's `[03]` corrupts the right
      third of a 4K frame. ✅ on the 3518D only. Check `3840x2160p60` full-screen with no fringe on
      the right, then that a 1080p display still comes up clean.
- [ ] **HDR on a real HDR screen**, the picture checked by eye.
- [ ] **`display.py` passes with a real screen attached**, HDR or not.
- [ ] **Check the `ttyFIQ0` login on a serial header.** Every Rockchip board's console is `ttyFIQ0`,
      seen in `/proc/consoles` with its getty running, but never tried on a cable.
- [ ] **6.1: every decoded picture of a 1080p60 video reaches the screen.** On the M2 Plus booted
      cold the decoder keeps 60 a second, but VP9 at 1080p shows fewer: in Chromium, 2026-12-11, an
      idle box 2 h up, 41.9 at 160 px and 46.1 in the MSE overlay; VP9, H.264 and HEVC at 4K60 and
      H.264 and HEVC at 1080p60 every picture; the DDR at 786 MHz. The short plays move from run to
      run; the 8 times shrink at 160 px holds on its own.

## Missing features

- [ ] **4:1:1 and 4:4:0 JPEGs decode in hardware through our FFmpeg.** MPP decodes them; neither DRM
      nor FFmpeg has a semi-planar format to hand them out in, so `mjpeg_rkmpp` refuses them.
- [ ] **AIC8800 Bluetooth address as on sunxi**: the chip's eFuse first, then the Wi-Fi's own
      address plus one, wherever that came from. Today a tree address beats the eFuse, and the
      fallback is derived from the SoC serial.
- [ ] **DDC/CI on `rk35xx-next`**, on one RK3528 box for them all.
- [ ] **The display features `display.py` finds missing**: 4K60 at max bpc 10 as YCbCr 4:2:0, AFBC
      rotation by 90 and 270, 3D frame packing, BG24 writeback; on the HK1.
- [ ] **Name the DDR parameters a vendor tunes.** The H96 Max 3518's factory DDR init is rkbin's
      `rk3528_ddr_1056MHz_4BIT_PCB_v1.11.bin` with three bytes changed in its parameter table. Read
      which fields they are with `ddrbin_tool`, and whether rkbin's blob with them set equals a
      factory loader, so an imported board's DRAM need not wait for its dump.
- [ ] **Optional: every codec the hardware decodes or encodes reaches our FFmpeg**, AVS, AVS+ and
      AVS2 included where the chip has them. For completeness more than use.
- [ ] **`display.py`'s AFBC check holds a 1080p picture, to the plane's largest shrink**: it holds a
      4K one down to a quarter of the screen's width, where Chromium's 160 px asks 8 times.

## Performance

- [ ] **4K60 video on a display plane in the desktop.** The GPU composites 4K at about 46 fps, so
      mpv drops frames wherever `labwc` composites the video.
- [ ] **The GPU on stock's SCMI clock**, 800 MHz instead of the CRU's 498 MHz cap, on every board as
      on the HK1, each soaked; and `gpu-bus` scaling `vdd_logic` with it, once `rockchip_bus.c` asks
      for its `bus` regulator, not `pvtm`.
- [ ] **8K in real time on the DDR3 boxes**: decode and display together at 8K, fps and dropped
      frames, against an LPDDR3 box. The 8K line today is the engine alone; bandwidth is what DDR3
      lacks.

## 👤 By hand

- [ ] A sibling booted on 6.1 with a screen attached: does HDMI find it.
- [ ] The M2 Plus on next2: a 4K video scaled 2.58 times down in Chromium's watch page, whole on
      screen, with no stripes or garbage.

## Appendix: the encoder after a job it cannot finish

- `mpi_enc_test` from the build's MPP on the HK1, vendor 6.1.172-9, 2-frame jobs, each followed by a
  1080p one. Past about 73 Mpx the job ran into the kernel's 500 ms job timeout, the frame taking
  longer (8192x8192 478 ms, 15360x8640 946 ms at 297 MHz), and the encoder was reset mid-frame.
  `video-rockchip-mpp-rkvenc2-job-timeout-past-the-frame` gives a job its frame's time: every size
  to 16384x16384 encodes.
- The RK3528's trees put the encoder in no power domain, so `mpp_pmu_idle_request` returned -22 and
  the CRU reset ran unfenced: the first left the encoder dead, the second hung the SoC until its
  watchdog reset it. In `PD_RKVENC` (the base's `fix` lines) the CRU reset revives the encoder after
  a reset mid-frame 4 times of 6, with 1080p encoding after it.
- Once the safe clear had timed out (-110), the fenced CRU reset did not revive it.
  `video-rockchip-mpp-rkvenc2-niu-reset` pulses the encoder's BIU resets as `niu_a` and `niu_h`,
  named in every tree by the base's `fix` lines: each such reset then revives it.
- Left: a test kernel timing every frame past 8192x8192 out at 50 ms, a reset mid-frame each time,
  hangs the SoC after 38 to 60 resets, the last one logged complete; always taking the CRU reset
  does not change it.

## Appendix: 6.1's writeback at 4K

- `screen.py` on the 3518, 6.1.172: the 4K screen fails in each run, frames 0.7% to 75% alike to
  llvmpipe's, or one equal to the frame before.
- The RK3528 shares the RK3568's writeback data: `max_output` 1920x1080, which checks connector
  modes alone; a capture of any size the scalers allow is accepted.
- A four-colour 3840x2160p30 screen on plane 59, `ARGB8888` captures, each quadrant read back:
  1920x1080, 2560x1080 to 3712x1080 and 1920x2160 right every time (20 of 20, 5 for 1920x2160);
  3776x1080 19 of 20, 3840x1080 13 of 20; 3520x2160 12 of 20; 3840x2160 never, all black. Not width
  alone nor pixels alone: 3840x1080, unscaled across, fails where 1920x2160 of the same pixels
  passes.
- `display.py --only writeback_ladder`, 2026-12-10, 3518D and HK1: at 4K60, 4K30 and 4K24 the 32-bit
  `AR24` and 24-bit captures come back part black; `RG16` and `NV12` are right at all three. The
  bytes a line takes, not the size.
- The HK1, 6.1.172, 2026-12-14, each size five times at 3840x2160: `RG16` and `NV12` right at every
  width 1920 to 3840 and height 1080 or 2160, at 30 and 60 Hz. `AR24` right to 3456x2160 at 30 Hz,
  then 2 of 5 to 1 of 5; at 60 Hz 4 of 5 already at 3072x2160, 1 of 5 at 3840x2160; 3840x1080 3 of 5
  at 30 Hz. No size limit: a share of large captures fails, more at 60 Hz, as bandwidth runs out
  (the HK1's DDR held at 786 MHz).
- `WB_UV_FIFO_FULL` and `WB_YRGB_FIFO_FULL` fire meanwhile ("irq err", 24 in the run, rate-limited);
  the vendor driver logged them and completed the job with 0.
- `drm-rockchip-vop2-writeback-overflow-fails`, 2026-12-14, the HK1, `AR24` at 2560 to 3840 wide,
  1080 and 2160 high, 30 and 60 Hz: 6.12.69 none of 100 wrong, the large ones refused; 6.1.172 one
  of 140 wrong, 3712x2160 at 30 Hz.
- Open: how that one capture was spoiled without a FIFO-full the handler saw before it completed.

## Appendix: composite writeback on 6.1

- The 3518, 6.1.172, `display.py composite`: PAL 720x288 black, NTSC 720x240 a constant
  `(0, 77, 0)`. next2 7.3.8 on the same box keeps the colour bars in both, at a field's height.
- Not the field: the source taken as a field's height for an interlaced mode, so a field-high
  capture enables no vertical scaler, as next2 sizes it. Still black, and HDMI's writeback after it
  came back black in every format, where stock 6.1 keeps it. Reverted.
- 6.12.69 refuses an RGB capture of composite outright: `YUV2RGB is not supported by writeback`,
  BT.656 being a YCbCr output.
- An NV12 capture on 6.1, no conversion asked: unwritten too, every bar `(0, 77, 0)`. The engine
  writes nothing on VP1 there in any format. Not a `LUT_PORT_SEL` clobber of the writeback's port:
  vendor writes its fields masked.
- Read back during an NV12 capture (vendor by debugfs, next2 by `/dev/mem` at the writeback's
  registers, the VOP active): `LUT_PORT_SEL` `0x08000100` on both, the writeback on VP1. Vendor sets
  `WB_CTRL` bit 8 (the 1/2 vertical scaler, `0x70680108`) and a horizontal factor `0x0fff` with that
  scaler off; next2 neither (`0x70680008`, factor 0).
- Vendor built to program as next2 does (the field's height as the source, the factor 0 unscaled):
  its composite capture faulted on the IOMMU and oopsed in `rk_pagefault_done`, a panic; the box
  came back on 6.1. The engine writes past a field-high buffer under vendor's other settings.
  Reverted.
- Stock 6.1 asked a frame's height (720x576, 720x480), so no vertical scaling: unwritten too. Vendor
  writes nothing of VP1 at a field's height or a frame's, RGB or NV12.
