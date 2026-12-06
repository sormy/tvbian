# Allwinner: what is left, every board

- [ ] **A hardware cursor plane on the H616**: a spare UI channel typed cursor, if the mixer has one
      beyond the desktop's and the video's; mainline types every channel primary or overlay.
- [ ] **H616: deep suspend, parked.** The H616 has no SCPI core, so TF-A needs its own
      `SYSTEM_SUSPEND`: DRAM self-refresh and a wake path from EL3. Large; s2idle meanwhile.

- [ ] **Reboot into FEL from Linux, parked.** Stock writes "boot efex" to `misc` and its U-Boot
      jumps to the boot ROM's FEL; ours needs a flag Linux leaves and our U-Boot reads.

- [ ] **H616 SRAM bindings.** `dt-validate` rejects the SRAM sections' compatibles
      (`allwinner,sun50i-h616-ve-sram`, `sun50i-h616-sram-c`) on every H616 board; they need a
      `dt-bindings:` patch.

- [ ] **H616 analog audio on by default.** Line out and the DAC boot muted; the AV jack plays
      nothing until set by hand.

- [ ] **H616 display: `RCQ sync timed out`.** `sun50i-planes` logs it at boot; find the commit that
      misses its window.

- [ ] **H616 display: no `RCQ sync timed out`.** `sun50i-planes` logged it once at 1080i60 on 7.3.7,
      the mode otherwise kept at pace (`display.py`'s `rating`).
- [ ] **H616 on 7.3: a one-CPU lockup resets by the hardware watchdog**, at 16 s, with no lockup
      panic or pstore record; 6.18's soft-lockup detector panics first and keeps the oops.

- [ ] **H616 on 6.18: CEC reads no physical address** where 7.3 reads `1.0.0.0` from the same
      monitor.

- [ ] **`screen.py` at 1080p and 4K whatever the panel**: an EDID override pins the mode, so the
      on-screen GPU check reaches the framebuffer sizes the tiler bug needs.

- [ ] **H616: 4K H.264 and VP8 on the screen**, linear frames as their decoder writes them: count
      underflows and frames shown, then settle the READMEs' "to 4K" mark.
- [ ] **H616: H.264 4K60**: the engine takes 24 ms a 4K picture, a 41 fps ceiling, with linear
      references; stock's `libawh264` has no compressed ones to follow, as H.265 and VP9 had.
- [ ] **VC-1 Main's B pictures on Cedrus** decode exact: SMPTE's SMM0005 gives them at 37 to 58 dB,
      I and P bit-exact, so `0815` refuses a Main sequence with B pictures. Its P pictures use 4MV.
- [ ] **HDMI audio as the datasheet lists it**: 8 channels of L-PCM to 192 kHz and IEC 61937
      passthrough; the H313's HDMI card offers 2 channels at 32 to 48 kHz.
- [ ] **SD and SDIO at SDR104**, 150 MHz at 1.8 V, as stock runs the H313's Wi-Fi: writes fail
      there, so the bus runs SDR50, which carries the Wi-Fi as fast. A board's own rail switching
      stays on its page.
- [ ] **`sunxi-mmc` recovers a bus whose stop command fails**: the SDIO card stays dead until a
      power cycle.
- [ ] **G2D, the 2D blit, rotation and format engine**, through V4L2 mem2mem: no mainline driver.
- [ ] **HDMI YCbCr 4:2:0 on request**: the connector offers no colour-format property.
- [ ] **AVS and AVS+, AVS2 and H.264 MVC decode**, as the datasheet lists: Linux has no stateless
      interface for them.
- [ ] **The display engine's SmartColor**: detail, colour and contrast enhancement and de-noise, as
      plane or CRTC properties.
- [ ] **`probe.py` reads the H616 right**: its crypto line takes `sun8i-ce` for the CPU's own
      instructions, its VC-1 line misses Cedrus's `SVC1`, and its PLL line looks for Rockchip's
      names.

## Appendix: Allwinner's BSP as the reference

Allwinner's H616 BSP (`sun50iw9`) is in Orange Pi's `orangepi-xunlong/linux-orangepi`, branches
`orange-pi-4.9-sun50iw9`, `-5.4-sun50iw9` and `-6.1-sun50iw9`. None applies to mainline's drivers as
a patch: each gives the register sequences a port follows. Paths are on the 5.4 branch at
`3a4a29414d558664847202f4d8919b8ab8bcf4a8`, the commit
`tools/dtcx/bases/kernel-h616-vendor-5.4.conf` pins.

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

## Appendix: SDR104 on the H616

- Tried, a `sunxi-mmc` patch: the 2x mode, the BSP's drive phases past 50 MHz, the sample phase
  tuned over its three settings. Reads tune; writes have no tuning. On 6.18 it needs LibreELEC's
  `sunxi-mmc` series (`0014`, `0019`–`0033`, `next/0043`, `next/0044`), which 7.3 already runs.
- The H313 at SDR104 on 6.18.66: a 20 s box-to-host iperf3 passed once, then failed twice, the
  second time on the first run after boot: `data error, sending stop command`,
  `send stop command failed`, the AIC8800's `aicwf_sdio_send_pkt fail-110`, and the bus dead.
- Stock runs SDR104 with data driven and sampled at 180° in the 2x mode (`sunxi-dly-208M`).
- SDR50, 100 MHz, the same load: box to host 121–159 Mb/s, host to box 77–113 Mb/s, on both kernels,
  no SDIO error; host to box varies 30% between runs minutes apart, on one kernel.
