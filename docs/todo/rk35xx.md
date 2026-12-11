# Rockchip: what is left, every board

In order: bugs, a hang, a reset or a wrong picture first, those reproduced before those seen once;
then missing features, the most used first; then performance short of stock or the vendor's.

## Bugs

- [ ] **The encoder recovers from a job it cannot finish, without a reboot.** On the HK1, vendor
      6.1, after its CRU reset the encoder never encodes again: every job empty, until a reboot;
      once the box itself went off the network until a power cut. See the appendix.
- [ ] **H.264 frames past 73 Mpx encode on the RK3528**: MPP's VEPU540C H.264 HAL sets the encoder's
      watchdog (`vs_load_thd`, 24 bits) to `0x5ffff`, its HEVC HAL `0x1fffff`, and the kernel times
      a job out at 500 ms; 16384x4400 encodes, 16384x4480 sometimes, 16384x4640 and 8704x8704 never.
- [ ] **The film plane in the mixed mode is black.** An HDR film at zpos 0 under SDR planes
      (`HDR_BYPASS`): the SDR planes map exactly, but the film comes out black with
      `POST_BUF_EMPTY`, with Rockchip's own blob too. The register image is at fault, not the
      screen. The VOP then underruns until a reboot.
- [ ] **The hardware cursor over a full-screen video leaves the picture whole.** On the M2 Plus, 6.1
      and next2, in Chromium on YouTube, the cursor over the picture smears its right side
      horizontally; at the top of the screen it does not.
- [ ] **6.12: the chip's PVTM bin applied.** Every chip runs 900 mV today, below stock's for bins
      0-4.
- [ ] **An off-table HDMI mode at its own pixel clock.** 2256x1504 (235.7 MHz) runs the PHY at
      1080p60's 148.5 MHz; it should be computed, as on next2, or refused.
- [ ] Vendor 6.1 on the 3518d binds the GPU, crypto, OP-TEE and `rkvtunnel`, which it leaves unbound
      today, and `mtd_vendor_storage`, deferred; 6.12's `screen.py` finds an XRGB8888 GBM config.
- [ ] **6.1: writeback at 4K captures the frame shown, or refuses the capture.** On the 3518 at
      3840x2160p30 the capture's size decides it: see the appendix.
- [ ] **Composite writeback captures the picture, or is refused.** On the RK3528 it signals each
      capture done but leaves the buffer unwritten, at a field's height or a frame's. See the
      appendix.
- [ ] **6.12: no `_regulator_put` WARNING in the USB2 PHY's deferred probe**, seen now and then on
      the 3518D and the R69. The probe fails `IRQ index 0 not found` after
      `vcc5v0_host: could not add device link ... -ENOENT`, and its cleanup puts the regulator. The
      warning taints the kernel (512).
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
      cold the decoder keeps 60 a second, but now and then fewer are shown: VP9 43.4 and 56.8, H.264
      54.8 to 55.9; no kernel message, the DDR at 786 MHz.

## Missing features

- [ ] **MJPEG decodes in hardware through our FFmpeg.**
- [ ] **AIC8800 Bluetooth address as on sunxi**: the chip's eFuse first, then the Wi-Fi's own
      address plus one, wherever that came from. Today a tree address beats the eFuse, and the
      fallback is derived from the SoC serial.
- [ ] **DDC/CI on `rk35xx-next`**, on one RK3528 box for them all.
- [ ] **The display features `display.py` finds missing**: 4K60 at max bpc 10 as YCbCr 4:2:0, AFBC
      rotation by 90 and 270, 3D frame packing, BG24 writeback; on the HK1.
- [ ] **The factory `/chosen/bootargs` dropped from every Rockchip tree**: U-Boot replaces it, so it
      never reaches the kernel. Its `drm_kms_helper.fbdev_emulation=0` would blank the HDMI console
      and stays out; `driver_async_probe=dwmmc_rockchip,rockchip-drm` joins `BOARD_CMDLINE` only if
      it saves boot time.
- [ ] **Name the DDR parameters a vendor tunes.** The H96 Max 3518's factory DDR init is rkbin's
      `rk3528_ddr_1056MHz_4BIT_PCB_v1.11.bin` with three bytes changed in its parameter table. Read
      which fields they are with `ddrbin_tool`, and whether rkbin's blob with them set equals a
      factory loader, so an imported board's DRAM need not wait for its dump.
- [ ] **Optional: every codec the hardware decodes or encodes reaches our FFmpeg**, AVS, AVS+, AVS2
      and VC-1 included where the chip has them. For completeness more than use.

## Performance

- [ ] **4K60 video on a display plane in the desktop.** The GPU composites 4K at about 46 fps, so
      mpv drops frames wherever `labwc` composites the video.
- [ ] **H.264 at 3840x2160 60 fps.** MPP decodes a 25 Mbit/s High 5.2 stream at 43 fps.
- [ ] **The GPU on stock's SCMI clock**, 800 MHz instead of the CRU's 498 MHz cap, on every board as
      on the HK1, each soaked; and `gpu-bus` scaling `vdd_logic` with it, once `rockchip_bus.c` asks
      for its `bus` regulator, not `pvtm`.
- [ ] **8K in real time on the DDR3 boxes**: decode and display together at 8K, fps and dropped
      frames, against an LPDDR3 box. The 8K line today is the engine alone; bandwidth is what DDR3
      lacks.

## 👤 By hand

- [ ] A sibling booted on 6.1 with a screen attached: does HDMI find it.

## Appendix: the encoder after a job it cannot finish

- `mpi_enc_test` from the build's MPP on the HK1, vendor 6.1.172-9, 2-frame jobs, each followed by a
  1080p one: a job past about 73 Mpx ends by the hardware watchdog (status `0x100`) or the 500 ms
  job timeout, and the encoder is reset. Five such jobs leave 1080p encoding; the sixth's reset
  fails its safe clear, falls back to the CRU reset, and from then on every job is empty (40 bytes),
  each reset a CRU one. The first wedging timeout's reset also failed the IOMMU's stall and paging
  disable (status `0x11`).
- With `rkvenc_reset` doing the CRU reset always, 1080p is empty after the first failed job: the CRU
  reset itself leaves the encoder unusable. What it clears that the driver does not set again is
  open; `rkvenc_clk_on` only enables clocks, and `mpp_dev_reset` refreshes the IOMMU after it.
- Once, six 16384x6144 jobs took the box off the network; a power cycle of the strip brought it
  back, no pstore record.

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
