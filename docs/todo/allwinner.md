# Allwinner: what is left, every board

- [ ] **H616: deep suspend, parked.** The H616 has no SCPI core, so TF-A needs its own
      `SYSTEM_SUSPEND`: DRAM self-refresh and a wake path from EL3. Large; s2idle meanwhile.

- [ ] **Reboot into FEL from Linux, parked.** Stock writes "boot efex" to `misc` and its U-Boot
      jumps to the boot ROM's FEL; ours needs a flag Linux leaves and our U-Boot reads.

- [ ] **H616 display: no `RCQ sync timed out`.** `sun50i-planes` logs it on 7.3.7 now and then: at
      1080i60, the mode otherwise kept at pace (`display.py`'s `rating`), and on 2026-12-06 alone.
- [ ] **H616 on 7.3: every lockup panic keeps its record.** Hard and soft lockups panic and leave
      one; one soft-lockup run of seven, on the H313, reset with none, not seen again in four.

- [ ] **H616 on 6.18: CEC reads no physical address** where 7.3 reads `1.0.0.0` from the same
      monitor. 👤 a real screen: an EDID override reaches neither kernel's CEC.

- [ ] **H616: H.264 4K30 in real time**, as the datasheet lists ("HP@L4.2 up to 4K@30fps"): 29 fps
      with tiled references, a B picture 38.7 ms. The engine runs at stock's 624 MHz, above the
      manual's 600 MHz `PLL_VE` range; the factory boot0 sets the MBUS as stock.
- [ ] **VC-1 Main's B pictures on Cedrus** decode exact: SMPTE's SMM0005 gives them at 37 to 58 dB,
      I and P bit-exact, so `0815` refuses a Main sequence with B pictures. Its P pictures use 4MV.
- [ ] **SD and SDIO at SDR104**, 150 MHz at 1.8 V, as stock runs the H313's Wi-Fi: writes fail
      there, so the bus runs SDR50, which carries the Wi-Fi as fast. A board's own rail switching
      stays on its page.
- [ ] **`sunxi-mmc` recovers a bus whose stop command fails**: the SDIO card stays dead until a
      power cycle.
- [ ] **Cedrus ends a picture it stalls on in milliseconds, not the 2 s watchdog**: damaged HEVC,
      VP9, MPEG-2 and MPEG-4 slice data hang the engine, recovered by the reset, as stock does.
- [ ] **G2D, the 2D blit, rotation and format engine**, through V4L2 mem2mem: no mainline driver.
- [ ] **HDMI YCbCr 4:2:0 on request**: the connector offers no colour-format property.
- [ ] **AVS and AVS+, AVS2 and H.264 MVC decode**, as the datasheet lists: Linux has no stateless
      interface for them.
- [ ] **The display engine's SmartColor**: detail, colour and contrast enhancement and de-noise, as
      plane or CRTC properties.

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

## Appendix: Cedrus stalling on damaged data

- `video.py --suite corrupt` on the H313: per 25 damaged decodes, HEVC and VP9 at 8 and 10 bits 15
  to 44 timeouts, MPEG-4 22 to 99, MPEG-2 1; H.264, VP8 and JPEG none.
- MPEG-4 while stalled: `VE_DEC_MPEG_STATUS` `0x0001f000` (motion compensation and scale-down busy,
  no error), the current macroblock 1; its forward reference queued and decoded.
- No overtime limit is known: mainline's VE top registers hold resets only; the H.265 block has an
  `OVER_TIME` status bit, its limit register unknown. Stock's kernel driver is a shim: its library
  waits `IOCTL_WAIT_VE_DE` seconds, then `IOCTL_RESET_VE`.
- Short of a hardware limit, a watchdog scaled to the slowest real job per codec, measured at each
  codec's largest picture.
