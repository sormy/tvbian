# Rockchip on mainline

Experimental RK3528 patches for `rk35xx-next2`, the mainline kernel tested on the H96 Max M2 Plus.

A row naming Armbian's or LibreELEC's patch points at `../../armbian/rockchip/` or
`../../libreelec/rockchip/`, where it lives; the rest are ours, here.

| Patch                                                      | Adds                                                                                                            |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `dt-bindings-rk3528.patch`                                 | Media, PHY, thermal bindings                                                                                    |
| `dt-bindings-rk3528-audio.patch`                           | SAI/PDM fallback bindings                                                                                       |
| `dt-bindings-rk3528-core-grf.patch`                        | The GRF block holding the CPU PVTPLL                                                                            |
| `dt-bindings-vendor-prefixes-seekwave.patch`               | The `seekwave` vendor prefix                                                                                    |
| `dt-bindings-seekwave.patch`                               | The Seekwave SV6160 Lite loader's GPIOs                                                                         |
| `dt-bindings-rk3528-rga.patch`                             | The RGA2E, on the RK3288's interface                                                                            |
| `dt-bindings-rockchip-iep2.patch`                          | The IEP2 deinterlacer                                                                                           |
| `dt-bindings-rockchip-vdpp.patch`                          | The VDPP scaler                                                                                                 |
| `dt-bindings-rockchip-vop2-resets.patch`                   | VOP2 resets in the binding                                                                                      |
| `dt-bindings-rockchip-iommu-dlr.patch`                     | The IOMMU's attach-only flag                                                                                    |
| `dt-bindings-rockchip-iommu-master-clock.patch`            | The IOMMU's third clock, one of its master's                                                                    |
| `dt-bindings-rockchip-grf-rk3528-pmu.patch`                | RK3528 PMU GRF compatible                                                                                       |
| `dt-bindings-rk3528-gpu-grf.patch`                         | RK3528 GPU GRF compatible                                                                                       |
| `dt-bindings-devfreq-rockchip-dfi-rk3528.patch`            | RK3528 DDR monitor compatible                                                                                   |
| `dt-bindings-rockchip-rk3528-dmc.patch`                    | RK3528 DMC binding                                                                                              |
| `arm64-dts-rk3528-media-display.patch`                     | SoC block descriptions                                                                                          |
| `arm64-dts-rk3528-dfi.patch`                               | PMU GRF and DDR monitor nodes                                                                                   |
| `arm64-dts-rk3528-reboot-mode.patch`                       | The PMU GRF's reboot-mode child, with mainline's modes                                                          |
| `arm64-dts-rk3528-reboot-mode-ours.patch`                  | Downstream: `reboot maskrom`                                                                                    |
| `arm64-dts-rk3528-gpu-grf.patch`                           | The GPU GRF node                                                                                                |
| `arm64-dts-rk3528-gpu-bus-clock.patch`                     | GPU bus at 498 MHz                                                                                              |
| `arm64-dts-rk3528-dmc.patch`                               | The DMC node and its table                                                                                      |
| `media-v4l2-afbc-formats.patch`                            | AFBC formats, Gaignard's RFC v2                                                                                 |
| `media-v4l2-afbc-nonsplit-formats.patch`                   | Non-split AFBC 16x16 formats                                                                                    |
| `media-rkvdec-rk3528.patch`                                | VDPU382 decoder match                                                                                           |
| `media-rkvdec-rk3528-refuse-mbaff-422.patch`               | rkvdec: 4:2:2 H.264 in MBAFF refused on the RK3528 until its chroma decodes right                               |
| `media-rkvdec-rk3528-scale-down.patch`                     | rkvdec: the RK3528's picture scaled down by half through COMPOSE                                                |
| `media-v4l2-mem2mem-job-queued.patch`                      | mem2mem: a driver ends a job it queued in hardware, its next prepared meanwhile                                 |
| `media-rkvdec-rk3528-link-queue.patch`                     | RK3528 HEVC jobs queued in the decoder's link mode: no idle between jobs                                        |
| `media-rkvdec-rk3528-hevc-stream-errors.patch`             | rkvdec: the RK3528 raises H.265 stream errors and MPP's timeout, not a stall                                    |
| `media-rkvdec-rk3528-vp9-stream-errors.patch`              | rkvdec: the RK3528 raises VP9 stream errors at MPP's timeout, not its own                                       |
| `drm-colorop-1d-lut-luminance.patch`                       | DRM colorop: a 1D LUT on luminance, chromaticity kept: a tone map                                               |
| `drm-rockchip-vop2-rk3528-tone-map.patch`                  | RK3528 PQ to SDR: the HDR engine's tone table as that colorop                                                   |
| `media-rkvdec-vdpu381-hevc-afbc.patch`                     | HEVC AFBC output, 8-bit and 10-bit                                                                              |
| `media-rkvdec-vdpu381-h264-vp9-afbc.patch`                 | H.264 and VP9 AFBC output                                                                                       |
| `media-rkvdec-vdpu381-colmv-compress.patch`                | Collocated MVs compressed                                                                                       |
| `media-videobuf2-dma-contig-noncoherent-attrs.patch`       | Non-coherent alloc, attrs it takes                                                                              |
| `media-videobuf2-dma-contig-fail-not-oom.patch`            | A buffer the memory cannot hold fails, no OOM kill                                                              |
| `media-rkvdec-cache-hints.patch`                           | Cache hints on the capture queue                                                                                |
| `media-rkvdec-vp9-rename-get-ref-buf.patch`                | VP9 for VDPU381, 1/3                                                                                            |
| `media-rkvdec-vp9-common.patch`                            | VP9 for VDPU381, 2/3                                                                                            |
| `media-rkvdec-vdpu381-vp9.patch`                           | VP9 for VDPU381, 3/3                                                                                            |
| `media-hantro-rk3528-bindings.patch`                       | The RK3528 VPU's compatible                                                                                     |
| `media-hantro-rk3528.patch`                                | Hantro VP8 refused past 1080p                                                                                   |
| `media-hantro-vdpu2-mpeg1.patch`                           | MPEG-1 on VDPU2, by MPEG-2's controls                                                                           |
| `media-hantro-vdpu2-mpeg4.patch`                           | MPEG-4 Part 2 and H.263 on VDPU2                                                                                |
| `media-hantro-cache-hints.patch`                           | Cache hints on decoder capture                                                                                  |
| `media-hantro-recover-timeout.patch`                       | the core and its IOMMU reset after a timed out or failed job                                                    |
| `media-hantro-vdpu2-test-failure.patch`                    | Hantro: `fail_next_job`, a test parameter: the next VDPU2 decode times out (1) or faults (2), debug builds only |
| `media-verisilicon-vdpu2-done-only-when-ready.patch`       | VDPU2: a job done only on the ready bit, not on any interrupt                                                   |
| `media-hantro-rk3528-vdpu2-area-limit.patch`               | RK3528 VDPU2: 8160 macroblocks, either side to 1920; H.264 kept at 1920x1088                                    |
| `media-rga-shared-irq.patch`                               | A shared IRQ left alone while asleep                                                                            |
| `media-rga-rk3528.patch`                                   | The RGA2E through its own IOMMU                                                                                 |
| `media-rga-mirror-axes.patch`                              | RGA flips along the axis named                                                                                  |
| `media-rga-recover-timeout.patch`                          | RGA: a job that never ends is reset and failed, no reboot                                                       |
| `media-rga-rk3528-formats.patch`                           | RK3528 RGA2E: XRGB8888, NV15/NV20 sources, a 4096 destination                                                   |
| `media-rga-csc-quantization.patch`                         | RGA: RGB and YUV converted by the frames' matrix and range                                                      |
| `media-rockchip-iep2.patch`                                | IEP2 deinterlacer, V4L2 mem2mem                                                                                 |
| `media-rockchip-iep2-frame-per-frame.patch`                | IEP2: a frame per input frame, its first field's, by a driver control                                           |
| `media-rockchip-vdpp.patch`                                | VDPP scaler, V4L2 mem2mem                                                                                       |
| `thermal-rk3528.patch`                                     | TSADC                                                                                                           |
| `cpufreq-rockchip-pvtm.patch`                              | CPU OPPs at the chip's PVTM bin                                                                                 |
| `opp-leave-a-table-outliving-its-user-as-new.patch`        | OPP: a table outliving its user keeps no current OPP nor enabled supply; Lima loads again                       |
| `bluetooth-hci-h4-aic8800-bdaddr.patch`                    | The AIC8800's BT at Wi-Fi's + 1                                                                                 |
| `drm-lima-devfreq-cooling-energy-model.patch`              | GPU throttled by the power allocator                                                                            |
| `drm-lima-leave-the-gpu-out-of-reset-at-shutdown.patch`    | Lima: the GPU out of reset at shutdown, for a kernel kexec'd into that knows no GPU reset                       |
| `drm-rk3528.patch`                                         | VOP2, HDMI, PHY                                                                                                 |
| `drm-dw-hdmi-dblclk.patch`                                 | dw-hdmi takes 480i/576i on opt-in                                                                               |
| `drm-rk3528-hdmi-dblclk.patch`                             | RK3528 HDMI opts in                                                                                             |
| `drm-bridge-dw-hdmi-select-bus-format.patch`               | dw-hdmi alone picks deep colour, 4:2:0                                                                          |
| `drm-rockchip-dw-hdmi-rk3528-deep-colour.patch`            | RK3528 HDMI 10-bit and 4:2:0                                                                                    |
| `drm-bridge-dw-hdmi-colorspace.patch`                      | HDMI Colorspace: BT.2020 for HDR                                                                                |
| `drm-bridge-dw-hdmi-color-format.patch`                    | HDMI color format: YCbCr 4:4:4 and 4:2:2 on request                                                             |
| `phy-inno-hdmi-27027khz.patch`                             | 480p/480i at 60.00 Hz                                                                                           |
| `phy-rockchip-inno-hdmi-rk3528-scaled-pre-pll.patch`       | Any pixel clock near the table                                                                                  |
| `phy-rockchip-inno-hdmi-1080p-ycbcr420.patch`              | 1080p60 as YCbCr 4:2:0: 148.5 MHz pixel, 74.25 MHz TMDS                                                         |
| `drm-rk3528-vop2-vp1.patch`                                | VP1 and Esmart3                                                                                                 |
| `drm-rk3528-vop2-bt656.patch`                              | VP1 to the TV encoder                                                                                           |
| `drm-rk3528-tve.patch`                                     | Composite PAL/NTSC encoder                                                                                      |
| `drm-rk3528-vop2-writeback.patch`                          | VOP2 writeback connector                                                                                        |
| `drm-rockchip-vop2-reset.patch`                            | VOP reset at bind, before its IOMMU                                                                             |
| `drm-rockchip-vop2-rk3528-aclk-gating.patch`               | aclk pre auto gating off                                                                                        |
| `drm-rockchip-vop2-scanout.patch`                          | Lit output for DDR rate changes                                                                                 |
| `drm-rk3528-vop2-afbc.patch`                               | AFBC scanout on Cluster0                                                                                        |
| `drm-rk3528-vop2-esmart-lb-mode.patch`                     | Esmart line buffers: tree, cmdline                                                                              |
| `drm-rk3528-vop2-cursor-plane.patch`                       | Esmart2 as HDMI's cursor plane                                                                                  |
| `drm-rockchip-vop2-cluster-mirror-afbc-only.patch`         | Cluster mirroring: AFBC buffers only                                                                            |
| `dt-bindings-rk3528-vop-gamma-lut.patch`                   | binding: the VOP's gamma LUT window                                                                             |
| `arm64-dts-rk3528-vop-gamma-lut.patch`                     | the VOP's gamma LUT window                                                                                      |
| `drm-rockchip-vop2-rk3528-gamma-lut.patch`                 | VP0's gamma LUT                                                                                                 |
| `drm-rockchip-vop2-lut-port-sel-fields.patch`              | gamma port select keeps the line-buffer split                                                                   |
| `drm-rockchip-vop2-rk3528-cluster-rotate.patch`            | Cluster0 rotates AFBC by 90 and 270                                                                             |
| `drm-rockchip-vop2-rk3528-cluster-prescale.patch`          | Cluster0 pre-scales a wide source, as its scaler needs                                                          |
| `media-rkvenc-rk3528-source-formats.patch`                 | rkvenc: YUV and RGB sources on the RK3528; grey refused                                                         |
| `media-rkvenc-rk3528-more-sources.patch`                   | rkvenc: 4:4:4 sources; its 16-bit RGB hangs, refused                                                            |
| `media-rkvenc-h264-constrained-baseline.patch`             | rkvenc: H.264 Constrained Baseline offered, the stream its Baseline already is                                  |
| `media-rkvenc-rk3528-grey.patch`                           | rkvenc: grey, H.264 4:0:0, HEVC and JPEG 4:2:0 from mid-grey chroma                                             |
| `media-rkvenc-signal-type.patch`                           | rkvenc: every stream's video signal: its range, and its colour where the format names one                       |
| `media-rkvenc-rgb-bt709.patch`                             | rkvenc: an RGB source converted by BT.709's matrix where its format asks                                        |
| `media-rockchip-vdpp-formats.patch`                        | VDPP: NV21 in and out, NV24 and NV42 out                                                                        |
| `drm-bridge-dw-hdmi-frame-packing.patch`                   | dw-hdmi: frame-packed 3D modes                                                                                  |
| `drm-rockchip-dw-hdmi-rk3528-frame-packing.patch`          | RK3528: 3D frame packing                                                                                        |
| `media-rkvdec-h264-grey.patch`                             | rkvdec: H.264 4:0:0 as GREY                                                                                     |
| `media-rkvdec-vdpu381-rcb-sram-priority.patch`             | rkvdec: the SRAM mapped once, packed with the busiest row buffers, sized for the stream; outgrown, `-EBUSY`     |
| `media-v4l2-mem2mem-run-next.patch`                        | mem2mem: a driver runs the next job at once, from a context that can sleep                                      |
| `media-rkvdec-run-next-from-irq-thread.patch`              | rkvdec: the next job started from the interrupt thread, not a worker                                            |
| `media-rkvdec-vdpu381-start-before-request-complete.patch` | rkvdec: the VDPU381 started before its request's controls complete                                              |
| `media-rkvdec-test-failure.patch`                          | rkvdec: `fail_next_job`, a test parameter: a job times out (1), faults (2) or stalls (3), debug builds only     |
| `media-rkvdec-grow-row-buffers-a-stream-outgrows.patch`    | an H.264 SPS turning MBAFF mid-stream taken, its row buffers given again                                        |
| `media-rkvdec-clocks-runtime-pm.patch`                     | rkvdec's clocks gated by runtime PM, not held from probe; from Armbian                                          |
| `dt-bindings-crypto-rockchip-rk3568.patch`                 | crypto engine binding: Dawid Olesinski's v3, 2026-08-16, in review                                              |
| `crypto-rockchip-rk3568-offloader.patch`                   | crypto engine driver: the same series, patch 2/4                                                                |
| `crypto-rockchip-rk2-sm3-mode.patch`                       | crypto v2: SM3's hash mode 6, as Rockchip's driver; the base had 4                                              |
| `dt-bindings-crypto-rockchip-rk3528.patch`                 | the RK3528's crypto engine in the binding                                                                       |
| `crypto-rockchip-rk3528.patch`                             | the RK3528's engine: only what its version registers flag                                                       |
| `crypto-rockchip-rk2-more-ciphers.patch`                   | crypto: CTR AES, SM4, DES/3DES, where the engine reports them                                                   |
| `crypto-rockchip-rk2-hmac.patch`                           | crypto: HMAC MD5/SHA1/SHA256/SHA512 in the engine                                                               |
| `crypto-rockchip-rk2-hmac-sm3.patch`                       | crypto v2: HMAC over SM3 in the engine, by HMAC_VERSION's bit 4                                                 |
| `crypto-rockchip-rk2-recover-timeout.patch`                | crypto: a failed job resets the engine itself, not by the CRU                                                   |
| `crypto-rockchip-rk2-hash-fallback-flags.patch`            | crypto: the hash fallback no longer reads past the caller's stack                                               |
| `crypto-rockchip-rk2-priority.patch`                       | crypto: every algorithm ranks over the CPU's drivers, as other offload engines                                  |
| `arm64-dts-rk3528-crypto.patch`                            | the RK3528's crypto engine node                                                                                 |
| `drm-rockchip-vop2-cluster-linear-ymirror.patch`           | Cluster Y mirror for linear buffers, RK3528/RK3576                                                              |
| `media-rockchip-vdpp-dmsr.patch`                           | VDPP: DMSR as the sharpness control                                                                             |
| `media-rockchip-vdpp-recover.patch`                        | VDPP: a failed or stalled job recovered, IOMMU then core, no reboot                                             |
| `media-rockchip-vdpp-test-failure.patch`                   | VDPP: `fail_next_job`, a test parameter, debug builds only                                                      |
| `media-rkvenc-vepu540c-test-failure.patch`                 | rkvenc: `fail_next_job`, a test parameter, debug builds only                                                    |
| `media-rkjpegd-test-failure.patch`                         | rkjpegd: `fail_next_job`, a test parameter, debug builds only                                                   |
| `crypto-rockchip-rk2-test-failure.patch`                   | debug: the next hash times out or wedges the engine                                                             |
| `mmc-sdhci-of-dwcmshc-test-taps.patch`                     | debug: HS400 delay-line taps set while the card runs, for a sweep                                               |
| `drm-rockchip-vop2-rk3528-esmart-regions.patch`            | Esmart regions 1–3 as overlay planes                                                                            |
| `asoc-rockchip-sai-12k-24k.patch`                          | SAI: 12 and 24 kHz                                                                                              |
| `asoc-rk3528-codec-12k-24k.patch`                          | RK3528 codec: 12 and 24 kHz                                                                                     |
| `arm64-dts-rk3528-sai0-sai1.patch`                         | SAI0 and SAI1 nodes                                                                                             |
| `arm64-dts-rk3528-emmc-txclk-tapnum.patch`                 | the eMMC's HS200 transmit tap as Rockchip sets it                                                               |
| `mmc-sdhci-of-dwcmshc-rk3528-taps.patch`                   | eMMC: the RK3528's delay-line taps, set against the DLL's lock value as Rockchip's kernel sets them             |
| `regulator-pwm-reach-the-requested-minimum.patch`          | pwm-regulator: the PWM's rounded duty never under the requested minimum; the voltage it runs reported           |
| `crypto-rockchip-rk2-gcm.patch`                            | crypto v2: GCM for AES and SM4, the engine computing the tag                                                    |
| `crypto-rockchip-rk2-xts-sm4-cts.patch`                    | crypto v2: XTS for SM4 and CTS for AES, as the engine's version registers offer                                 |
| `crypto-rockchip-rk2-rsa.patch`                            | crypto v2: raw RSA on the public key accelerator, under generic RSA's priority                                  |
| `crypto-rockchip-rk2-rsa-crt.patch`                        | crypto v2: RSA private keys by the CRT on the PKA; ranked over generic RSA                                      |
| `crypto-rockchip-rk2-ccm.patch`                            | CCM for AES: whole blocks to the engine, a decryption's tag by a second pass                                    |
| `dt-bindings-rockchip-pm-config.patch`                     | The board's sleep configuration node                                                                            |
| `soc-rockchip-pm-config.patch`                             | BL31's sleep mode, wake sources and PWM regulators from the tree                                                |
| `dt-bindings-rockchip-pm-config-virtual-poweroff.patch`    | `rockchip,virtual-poweroff` in that node                                                                        |
| `soc-rockchip-pm-config-virtual-poweroff.patch`            | power-off as a sleep the remote ends, as Rockchip's kernel                                                      |
| `watchdog-dw-wdt-stop-at-power-off.patch`                  | the watchdog's counter stopped at power-off, which a firmware sleep keeps powered                               |
| `dt-bindings-rockchip-ir-power-key.patch`                  | the IR power key at power-off: the PWM block, its interrupt, the pin's two states                               |
| `soc-rockchip-ir-power-key.patch`                          | power-off ends on the remote's power key alone: the PWM channel's NEC matcher, not the GPIO                     |
| `drm-rockchip-vop2-rk3528-sdr2hdr-colorop.patch`           | RK3528: SDR planes to PQ, a colorop pipeline                                                                    |
| `drm-colorop-hlg-inv-eotf.patch`                           | DRM colorops: BT.2100's HLG inverse EOTF as a fixed curve                                                       |
| `drm-rockchip-vop2-rk3528-sdr2hlg.patch`                   | RK3528 VP0: SDR to HLG, the HLG curve beside PQ's                                                               |
| `drm-rockchip-vop2-rk3528-pq2sdr.patch`                    | RK3528 VP0: the bottom plane from PQ to SDR, a colorop pipeline                                                 |
| `drm-rockchip-vop2-rk3528-vp1-p2i-resync.patch`            | RK3528 VP1: P2I re-synced after an underflow, as the vendor does                                                |
| `drm-rockchip-vop2-post-buf-empty-with-a-plane.patch`      | POST_BUF_EMPTY on from a port's first plane: no storm while VP1's encoder settles                               |
| `iommu-rockchip-attach-only.patch`                         | An IOMMU only its master enables, disabled at shutdown for the next kernel                                      |
| `iommu-rockchip-reset-a-bank-stuck-on-a-fault.patch`       | IOMMU: an idle bank stuck on a replayed fault reset unstalled, not left wedged                                  |
| `media-rc-keymaps-h96max-m2-plus.patch`                    | The M2 Plus's IR remote keymap, every stock remote                                                              |
| `media-rc-keymaps-r69-1.patch`                             | The R69-1's IR remote keymap, every stock remote                                                                |
| `media-rc-keymaps-hk1-rbox-k8s.patch`                      | The HK1's IR remote keymap, every stock remote                                                                  |
| `media-rc-keymaps-h96max-rk3528.patch`                     | The H96 Max RK3528's IR remote keymap, every stock remote                                                       |
| `asoc-rk3528-codec.patch`                                  | Internal audio codec driver                                                                                     |
| `asoc-hdmi-codec-jack-type.patch`                          | HDMI codec reports a line-out jack                                                                              |
| `asoc-simple-card-link-jacks.patch`                        | simple-card: jacks for link codecs                                                                              |
| `asoc-rockchip-sai-tdm-lanes.patch`                        | SAI TDM: the lanes the channels need; 8-ch HDMI                                                                 |
| `net-phy-rockchip-rk3528-fephy.patch`                      | Integrated Ethernet PHY tuning                                                                                  |
| `net-phy-rockchip-rk3528-fephy-long-cable.patch`           | The long-cable ADC setting tried from link and CRC counts, as Rockchip's driver                                 |
| `net-phy-rockchip-rk3528-fephy-test-hot.patch`             | test hook: the FEPHY's 85 °C threshold as `hot_mc`, debug builds only                                           |
| `media-rkjpegd-v7-bindings.patch`                          | JPEG decoder binding, posted v7                                                                                 |
| `media-rkjpegd-v7-driver.patch`                            | JPEG decoder driver, posted v7                                                                                  |
| `media-rkjpegd-queue-memory.patch`                         | A queue takes at most 1/8 of RAM                                                                                |
| `media-rkjpegd-native-422-444.patch`                       | 4:2:2 and 4:4:4 to NV16 and NV24                                                                                |
| `media-rkvenc-rfc-bindings.patch`                          | Encoder binding, Golle's RFC                                                                                    |
| `media-rkvenc-rfc-driver.patch`                            | Encoder front end, Golle's RFC                                                                                  |
| `media-rkvenc-recover-timeout.patch`                       | rkvenc: a failed job, timed out or faulted, resets the encoder and its IOMMU                                    |
| `media-rkvenc-rk3528-bindings.patch`                       | RK3528 encoder compatible                                                                                       |
| `media-rkvenc-rk3528-vepu540c.patch`                       | VEPU540C H.264 back end                                                                                         |
| `media-rkvenc-rk3528-vepu540c-hevc.patch`                  | VEPU540C HEVC back end, 32x32 CTUs                                                                              |
| `media-rkvenc-rk3528-vepu540c-jpeg.patch`                  | VEPU540C JPEG encode                                                                                            |
| `media-rkvenc-header-after-start.patch`                    | Parameter sets after start_streaming                                                                            |
| `pmdomain-rockchip-skip-qos-idle-only.patch`               | Idle-only domains: no QoS, posted                                                                               |
| `devfreq-rockchip-dfi-rk3528.patch`                        | RK3528 DDR monitor                                                                                              |
| `devfreq-rockchip-dfi-ddr3.patch`                          | The DFI counts DDR3                                                                                             |
| `devfreq-skip-suspended-device.patch`                      | No rate change while suspended; the chosen one set at resume                                                    |
| `devfreq-rk3528-dmc.patch`                                 | RK3528 DDR scaling                                                                                              |
| `devfreq-rk3528-dmc-hold-rate.patch`                       | Downstream: the loader's DDR rate alone, until a BL31 changes it safely                                         |

The media, thermal, display and original binding patches were imported from
[W132D Linux](https://github.com/zte-cloud-computer/w132d-linux-mainline), commit
`d9bfd153f813b7f35280db6d356ca35106d37577`, `userpatches/kernel/w132d/`. The source pins Linux
7.2.10; these patches apply to the 7.3 stable kernel `rk35xx-next2` follows. No upstream submission
is recorded here.

HDMI output is RGB, at 8 and 10 bits a channel, with HDR's InfoFrame; YCbCr output is not done. The
decoder patch selects VDPU381 operations for VDPU382; the video matrix checks it.

`cpufreq-rockchip-pvtm.patch` is ours and not sendable as it stands: it reads the vendor's
`rockchip,pvtm-*` properties, which no mainline binding has, from the CPU OPP table the translation
keeps them in. It sets the CPU, then the GPU, to the measuring rate and voltage, reads each PVTPLL
count from the GRF, the highest of brief measurements across 200 ms, as other cores' load lowers it,
the GPU left out of reset after, and runs each at the bin it maps to; `apply=0` only logs it. It
reads what the vendor kernel does: the R69-1's CPU 1553 against 1552, bin 5; the M2 Plus's 1351
against 1361, bin L2. The M2 Plus's GPU reads 1170-1175, bin L8.

`media-hantro-vdpu2-mpeg1.patch` is ours: VDPU2 decodes MPEG-1 in a mode of its own, as MPP drives
it. A sequence flag selects it and two picture flags carry MPEG-1's full-pel vectors; these extend
the stateless MPEG-2 controls, so they are our interface, read by our FFmpeg, until upstream has one
for MPEG-1.

`media-hantro-vdpu2-mpeg4.patch` is ours: VDPU2 decodes an MPEG-4 VOP or H.263 picture whole, with
the registers MPP gives it, on the private MPEG-4 controls of `patches/linux/tvbian/allwinner/0805`,
which come with the VC-1 ones of `0422` they build on.

The three VP9 patches are a posted series, imported as written: patchwork series 1134753,
`<20260726-b4-add-rkvdec2-vp9-vdpu381-v1-0-180fb2d1f10c@gmail.com>`, by Venkata Atchuta Bheemeswara
Sarma Darbha. Its fourth patch, a stride alignment its reviewers agreed to drop, is not carried.
RK3528 takes VP9 through the VDPU381 variant like H.264 and HEVC; whether the VDPU382 decodes VP9 by
the same registers is the video matrix's to show.

`pmdomain-rockchip-skip-qos-idle-only.patch`, posted, keeps QoS saves and idle requests off RK3528's
idle-only domains (VPU, VO, RKVENC), which have no power switch. Without it, powering one off
faulted at the PMU acknowledgement offset `0x1120`. Its companion, skipping a deferring domain, is
not carried: RK3528's GPU domain defers on the CRU, and skipped it never registers.

Armbian's `general-pmdomain-rockchip-put-only-the-clocks-that-were-got` replaced ours
(`pmdomain-clear-failed-clock`): the same fix, an error pointer kept from `clk_bulk_put()`, plus
`dev_err_probe()`, so the HK1 no longer logs "failed to get clk" each boot (2026-12-18).

`7.3/watchdog-dw-wdt-stop-at-power-off.patch` is ours on top of Armbian's 7.3 `dw-wdt` series, which
takes the reset into devres: probe returns where the 6.x copy unwinds to `out_assert_rst`.

`media-v4l2-afbc-formats.patch` is Benjamin Gaignard's "[RFC v2] media: Add AFBC pixel formats"
(linux-media, 2026-04-17), rebased to 7.3.4: the fill hook sits in `v4l2_fill_pixfmt_mp_aligned`,
which 7.3.4's `v4l2_fill_pixfmt_mp` wraps. Its split 16x16 formats are Cedrus's; reviewing it,
Nicolas Dufresne left the plain 16x16 names to RK35xx rkvdec's non-split output, which
`media-v4l2-afbc-nonsplit-formats.patch` adds.

## Upstream

Every patch in `packages/kernel/rk35xx-next2`, by what stands between it and a mailing list, read
2026-12-01. Fed to `checkpatch.pl --strict` on stdin, 120 of the 162 are clean; the rest want a
`MAINTAINERS` entry for a new file or a lore link, bar the imports named below. A dependency is read
from the series order and confirmed when the patch is prepared.

**Send now**: ours, one change each, on mainline alone.

- videobuf2 and mem2mem: `media-videobuf2-dma-contig-noncoherent-attrs`,
  `media-videobuf2-dma-contig-dmabuf-cpu-access-sync`, `media-videobuf2-dma-contig-fail-not-oom`,
  `media-v4l2-mem2mem-run-next` with `media-rkvdec-run-next-from-irq-thread`
- rkvdec on the VDPU381: `media-rkvdec-cache-hints`, `media-rkvdec-vdpu381-colmv-compress`,
  `media-rkvdec-vdpu381-rcb-sram-priority`, `media-rkvdec-vdpu381-start-before-request-complete`,
  `media-rkvdec-h264-grey`
- Hantro: `media-hantro-cache-hints`, `media-hantro-recover-timeout`,
  `media-verisilicon-vdpu2-done-only-when-ready`, `media-hantro-vdpu2-mpeg1`
- RGA: `media-rga-shared-irq`, `media-rga-mirror-axes`, `media-rga-recover-timeout`,
  `media-rga-csc-quantization`
- dw-hdmi and its PHY: `drm-dw-hdmi-dblclk`, `drm-bridge-dw-hdmi-select-bus-format`,
  `drm-bridge-dw-hdmi-colorspace`, `drm-bridge-dw-hdmi-color-format`,
  `drm-bridge-dw-hdmi-frame-packing`, `phy-inno-hdmi-27027khz`
- VOP2 on the SoCs mainline has: `drm-rockchip-vop2-reset` with `dt-bindings-rockchip-vop2-resets`,
  `drm-rockchip-vop2-cluster-mirror-afbc-only`, `drm-rockchip-vop2-cluster-linear-ymirror` (its
  RK3576 half)
- IOMMU: `iommu-rockchip-reset-a-bank-stuck-on-a-fault`, `iommu-rockchip-attach-only` with
  `dt-bindings-rockchip-iommu-dlr`
- Power, clocks, devfreq: `devfreq-skip-suspended-device`, `devfreq-rockchip-dfi-ddr3`,
  `drm-lima-devfreq-cooling-energy-model`, `regulator-pwm-reach-the-requested-minimum`
- Sound: `asoc-hdmi-codec-jack-type`, `asoc-simple-card-link-jacks`, `asoc-rockchip-sai-tdm-lanes`,
  `asoc-rockchip-sai-12k-24k`
- RK3528 blocks mainline already describes: `arm64-dts-rk3528-reboot-mode`,
  `mmc-sdhci-of-dwcmshc-rk3528-taps`, `arm64-dts-rk3528-emmc-txclk-tapnum`,
  `net-phy-rockchip-rk3528-fephy`, `devfreq-rockchip-dfi-rk3528` with
  `dt-bindings-devfreq-rockchip-dfi-rk3528`, `dt-bindings-rockchip-grf-rk3528-pmu` and
  `arm64-dts-rk3528-dfi`
- Bluetooth: `bluetooth-hci-h4-serdev` (a generic H:4 serdev binding, likely questioned)

**After the RK3528 display base**: ours, on W132D's `drm-rk3528`, which has no `Signed-off-by` and
was never posted, so it cannot be sent for them. The base is ours to write (VOP2's RK3528 data, its
HDMI and PHY), or W132D's to post; until then everything on it waits:

- `drm-rk3528-vop2-vp1`, `-bt656`, `drm-rk3528-tve`, `drm-rk3528-vop2-writeback`, `-afbc`,
  `-esmart-lb-mode`, `-cursor-plane`
- `drm-rockchip-vop2-rk3528-aclk-gating`, `-gamma-lut` (with its binding and node),
  `drm-rockchip-vop2-lut-port-sel-fields`, `-cluster-rotate`, `-esmart-regions`, `-sdr2hdr-colorop`,
  `-sdr2hlg` with `drm-colorop-hlg-inv-eotf` (DRM takes a curve with its user), `-pq2sdr`,
  `-vp1-p2i-resync`, `-cluster-prescale`
- `drm-rk3528-hdmi-dblclk`, `drm-rockchip-dw-hdmi-rk3528-deep-colour`, `-frame-packing`,
  `phy-rockchip-inno-hdmi-rk3528-scaled-pre-pll`

**After the RK3528 media, codec and thermal base**: W132D's `dt-bindings-rk3528`, `-audio`,
`media-rkvdec-rk3528`, `thermal-rk3528`, `asoc-rk3528-codec` and `arm64-dts-rk3528-media-display`,
unsigned as above, and missing from them `checkpatch`'s sign-off, commit separator and SPDX tags. On
them: `media-rkvdec-rk3528-refuse-mbaff-422`, `media-hantro-rk3528` with its binding,
`media-hantro-rk3528-vdpu2-area-limit`, `media-rga-rk3528`, `-formats`, `dt-bindings-rk3528-rga`,
`asoc-rk3528-codec-12k-24k`, `arm64-dts-rk3528-sai0-sai1`, `dt-bindings-rk3528-gpu-grf` with
`arm64-dts-rk3528-gpu-grf`, `dt-bindings-rk3528-core-grf`.

**After another author's series**: ours, on a posting still in review; each goes to its thread as a
follow-up, and a fix to the base as a review comment.

| Base                                            | Ours on it                                                             |
| ----------------------------------------------- | ---------------------------------------------------------------------- |
| Olesinski's crypto v2 offloader (v3, in review) | `crypto-rockchip-rk3528` and the `rk2` ones, its binding, node         |
| Hauer's `rkjpegd` (posted v7)                   | `media-rkjpegd-queue-memory`, `-native-422-444`                        |
| Golle's rkvenc RFC                              | `media-rkvenc-*`: VEPU540C, its HEVC and JPEG, sources, grey, recovery |
| Darbha's VP9 for the VDPU381 (posted 2026-07)   | `media-rkvdec-vdpu381-h264-vp9-afbc`                                   |
| Gaignard's AFBC formats (RFC v2)                | `media-v4l2-afbc-nonsplit-formats`, `media-rkvdec-vdpu381-hevc-afbc`   |
| Bozeman's QoS skip (posted)                     | none: carried as posted                                                |

The bases are carried as their authors posted them, not ours to send:
`dt-bindings-crypto-rockchip-rk3568` and `crypto-rockchip-rk3568-offloader`, `media-rkjpegd-v7-*`,
`media-rkvenc-rfc-*`, `media-rkvdec-vp9-rename-get-ref-buf`, `media-rkvdec-vp9-common`,
`media-rkvdec-vdpu381-vp9`, `media-v4l2-afbc-formats`, `pmdomain-rockchip-skip-qos-idle-only`.

`crypto-rockchip-rk2-hash-fallback-flags` fixes the base's own fallback reading past the caller's
stack, and `crypto-rockchip-rk2-sm3-mode` its SM3 mode, 4 for 6: review comments on Olesinski's
series first.

**New uAPI or a new driver**: an RFC with its userspace, and a binding review.

- `0805-media-Add-MPEG-4-Part-2-parsed-slice` with `media-hantro-vdpu2-mpeg4`: new stateless
  controls, FFmpeg's patch the user
- `0422-media-Add-VC-1-parsed-slice`: Skrabec's, carried; not ours to send
- `media-rockchip-iep2` with its binding and `-frame-per-frame` (a driver control)
- `media-rockchip-vdpp` with its binding, `-formats`, `-dmsr`, `-recover`
- `media-rkvdec-rk3528-scale-down`: scaling through `COMPOSE` on a decoder, a semantic to agree

**Needs rework first**:

- `cpufreq-rockchip-pvtm`: reads the vendor's OPP-table properties, which no binding has; mainline
  bins by `opp-supported-hw` from nvmem, and its bins are one off the vendor's (the todo's)
- `soc-rockchip-pm-config`, `-virtual-poweroff` and their bindings: BL31's vendor SIP sleep
  interface, which mainline has not taken; `watchdog-dw-wdt-stop-at-power-off` and
  `soc-rockchip-ir-power-key` rest on it
- `devfreq-rk3528-dmc` with its binding and node, and `drm-rockchip-vop2-scanout` for it: a DDR rate
  change can hang the SoC
- `arm64-dts-rk3528-gpu-bus-clock`: a rate set in the tree, to be argued from the datasheet
- `bluetooth-hci-h4-aic8800-bdaddr`: for a chip whose driver is out of tree

**Stays downstream**: `arm64-dts-rk3528-reboot-mode-ours`, codes mainline does not name;
`devfreq-rk3528-dmc-hold-rate`, a firmware fault's workaround; boards stay downstream (`AGENTS.md`):
`media-rc-keymaps-h96max-m2-plus`, `-r69-1`, `-hk1-rbox-k8s`, `-h96max-rk3528`; and
`dt-bindings-vendor-prefixes-seekwave` with `dt-bindings-seekwave`, a binding for an out-of-tree
driver.

**Never**: test hooks, tagged `@debug` in the series (`*-test-failure`,
`mmc-sdhci-of-dwcmshc-test-taps`, `net-phy-rockchip-rk3528-fephy-test-hot`).

## Imported

`../../armbian/rockchip/` and `../../libreelec/rockchip/` hold the family's patches from those
distributions, unchanged, after ours in the series; each folder's README gives every patch's status.
`src/patch-sweep` finds new ones. The ones that fail to build on 7.3 are a todo in
`docs/todo/rk35xx.md`.

Not taken:

| Patch                                                               | Why                                                                                            |
| ------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `rk356x-add-rkvdec2-support.patch`                                  | the same sram node as LibreELEC rockchip-0177, the upstream vdpu346 series for mainline rkvdec |
| `913-debug-tcpm-fusb302.patch`                                      | debug console tracing, marked do-not-merge by its source                                       |
| `kernel-6.8-tools-cgroup-makefile.patch`                            | tools/ only: nothing the package builds                                                        |
| `general-fortify-disable-colored-diagnostics-in-test_fortify.patch` | a test script only: nothing the package builds                                                 |
| `general-add-overlay-compilation-support.patch`                     | Armbian's overlay packaging in Kbuild; our build installs trees itself                         |
| `general-rockchip-overlays.patch`                                   | Armbian's overlay packaging in Kbuild; our build installs trees itself                         |
| `general-add-overlay-configfs.patch`                                | a configfs overlay uAPI never merged upstream: no private uAPI                                 |
| `rk3308-acodec-vendor-driver.patch`                                 | replaces mainline's RK3308 codec driver with the vendor's                                      |
| `general-increasing_DMA_block_memory_allocation_to_2048.patch`      | fixes every box's atomic pool at 2 MiB; coherent_pool= already sets it                         |
| `temporary-workaround-dma-reset.patch`                              | stmmac carries on after a failed DMA reset: hides the fault                                    |
| `general-workaround-broadcom-bt-serdev.patch`                       | drops the invalid-address quirk for every Broadcom Bluetooth chip                              |
