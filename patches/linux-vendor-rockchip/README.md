# linux-vendor-rockchip — kernel patches

Board-independent fixes for Rockchip's vendor kernel. TVBian's `packages/kernel/rk35xx` applies them
to `rockchip-linux/kernel` `develop-6.1`; `packages/kernel/rk35xx-next` applies those it lists to
6.12. At the branch tip Rockchip has fixed part of two, so those carry only the rest.

| Patch                                                          | Fixes                                                                                     |
| -------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `input-remotectl-share-pwm-irq`                                | the IR power key as a wake source; Rockchip fixed the IRQ choice                          |
| `net-stmmac-skip-absent-mdio-reset-gpio`                       | a WARN + ~416 lines of trace at every boot; Rockchip fixed one call site                  |
| `bluetooth-hci-h4-serdev`                                      | serdev `hci_h4`: BT with no `hciattach`; the wait the same for every controller           |
| `bluetooth-hci-h4-aic8800-bdaddr`                              | the AIC8800's BT on a made-up address: Wi-Fi's + 1 instead                                |
| `bluetooth-hci-h4-rate-from-the-sdio-radio`                    | binds beside an AIC8800 or AIC8801, at 1.5 Mbaud; after `common/mmc-sdio-find-…`          |
| `tty-serdev-bind-a-port-with-no-compatible`, `6.12/…`          | serdev creates and binds a port the tree gives no compatible, so a board names no radio   |
| `auxdisplay-tm16xx-in-tree`, `6.12/…`                          | the front panel by the kernel's TM16xx driver, not `tvb-tm16xx`                           |
| `device-property-add-scoped-fwnode-child-node-iterators`       | mainline's `448097bbd383`, for the TM16xx driver                                          |
| `lib-bitmap-add-bitmap-read-write`                             | 6.1 only: mainline's `63c15822b8dd`, for the TM16xx driver                                |
| `drm-rockchip-vop2-writeback-rgb888`                           | writeback's 24-bit format offered as RGB888, the byte order it writes                     |
| `drm-rockchip-vop2-writeback-packed-rows`                      | RK3528 writeback: a width or pitch its packed rows cannot fill refused                    |
| `drm-rockchip-vop2-writeback-overflow-fails`                   | RK3528 writeback: a capture whose FIFO filled fails, not handed out part black            |
| `drm-rockchip-vop2-yuv-plane-limited-range-by-default`         | a YUV plane that sets no range read as full range, its levels wrong                       |
| `drm-rockchip-vop2-writeback-composite-refused`                | RK3528 writeback of the composite output refused: the engine writes none of it            |
| `drm-rockchip-vop2-blend-none-ignores-pixel-alpha`             | a plane in the "None" blend mode blended by its pixels' alpha                             |
| `drm-rockchip-vop2-rk3528-refuse-8x-down`                      | RK3528: exactly 8x down refused: the cluster underruns, an esmart repeats one line        |
| `drm-rockchip-vop2-rk3528-cluster-refuse-past-read-rate`       | `@debug`: RK3528 cluster past its read rate refused; held, a refused 4K stalls 4 s        |
| `drm-rockchip-vop2-rk3528-esmart-refuse-past-read-rate`        | `@debug`: RK3528 esmart past 2015 px per 1000 VOP clocks refused; held as the cluster's   |
| `drm-rockchip-vop2-rotation-counter-clockwise`                 | rotate-90 and rotate-270 swapped on Cluster windows                                       |
| `drm-bridge-dw-hdmi-frame-packing`                             | frame-packed 3D: both views' lines, and the 3D InfoFrame to HDMI 2.0 sinks                |
| `drm-rockchip-tve-unknown-connector`                           | the AV jack, never sensed, seen as connected: the console 720x576 on HDMI                 |
| `phy-rockchip-inno-usb2-supplies-before-vbus`                  | a WARN at the USB2 PHY's deferred probe, its OTG VBUS put still on                        |
| `drm-rockchip-tve-composite-connector`                         | the AV jack as `TV-1`, not `Composite-1` as on every other SoC                            |
| `drm-rockchip-vop2-esmart-lb-mode-param`                       | the Esmart line buffers' split from the command line, over the tree's                     |
| `drm-rockchip-vop2-refuse-a-layer-past-its-line-buffer`        | a layer wider than its Esmart window's share of the line buffer refused, not cut at 2048  |
| `drm-rockchip-dw-hdmi-rk3528-hpd-at-detect`                    | the RK3528's hot-plug read again at each detect, not only at probe                        |
| `drm-rockchip-dw-hdmi-max-bpc-deep-colour`                     | a player's max bpc 10 gets 10-bit HDMI, BT.2020 as YCbCr                                  |
| `drm-lima-devfreq-rockchip-opp`                                | the GPU on SCMI: no rate set while it is off, which resets the SoC                        |
| `drm-lima-mmu-hard-reset-before-the-dte-test`                  | the GPU after a kexec: the MMU reset before its DTE write test                            |
| `opp-leave-a-table-outliving-its-user-as-new`                  | lima loaded again: its OPP table left with no current OPP, `-EBUSY` otherwise             |
| `drm-lima-set-pp-bus-stop-bit-before-hard-reset`               | 6.1 only, upstream `a9da58c86e3b`: no GPU wedged by a job timeout's reset                 |
| `drm-rockchip-no-render-node`                                  | the display on `renderD128`: Mesa's scanout buffers refused, WebKit dies                  |
| `drm-rockchip-vop2-hdr-ext-data-size`                          | a short `HDR_EXT_DATA` blob read past its end; Rockchip's 3108-byte refused               |
| `watchdog-dw-wdt-stop-at-power-off`                            | the watchdog stopped at power-off: the box not back on its own ~80 s later                |
| `video-rockchip-mpp-rkvenc2-job-timeout-past-the-frame`        | an encode past 73 Mpx reset mid-frame, the encoder dead until a reboot                    |
| `video-rockchip-mpp-vdpu2-rk3528-past-its-size-refused`        | an RK3528 VP8, MPEG-1, MPEG-2 or MPEG-4 picture past 120x127 macroblocks or 8160, refused |
| `video-rockchip-mpp-rkvenc2-niu-reset`                         | the encoder dead until a reboot after a reset its safe clear failed                       |
| `crypto-rockchip-unregister-only-the-registered-algorithms`    | the crypto engine's unbind oopsed; AEAD left registered                                   |
| `6.12/devfreq-event-rockchip-dfi-rk3528`                       | 6.12 only: no RK3528 DFI, so the DDR never scales                                         |
| `6.12/regulator-pwm-init-voltage-over-boot-on-duty`            | a PWM rail starts at its init voltage, not its maximum                                    |
| `6.12/iommu-rockchip-identity-domain-is-no-rk-domain`          | a detached IOMMU's identity domain read as a Rockchip one: a stray pointer called         |
| `6.12/soc-rockchip-mmc-vendor-storage`                         | 6.12 only: vendor storage on the eMMC, as 6.1 reads it                                    |
| `6.1/drm-lima-spurious-timeouts`                               | 6.1 only: upstream's check for a GPU job done while its timeout ran                       |
| `6.1/drm-lima-increase-default-job-timeout-to-10s`             | 6.1 only: upstream's 10 s job limit, not 500 ms; imported as upstream wrote it            |
| `6.1/drm-lima-remove-guilty-drm-sched-context-handling`        | 6.1 only, upstream `e721d1cc8101`: one GPU error ended all of a client's drawing          |
| `6.1/drm-lima-fix-sched-context-destroy`                       | 6.1 only, upstream `6eea63c7090b`: a closed context's queued jobs run, not killed         |
| `mmc-dw-mmc-rockchip-per-host-inherit`                         | `static bool inherit` in `dw_mci_v2_execute_tuning()` — **not needed here**               |
| `drm-dw-hdmi-guard-optional-cec-adapter-in-hpd-worker`         | the hotplug worker with no CEC adapter; Armbian `rk-6.1-rkr7.2`                           |
| `net-stmmac-don-t-claim-iff-unicast-flt-without-address-regis` | a core without extra address registers falls back to promiscuous; Armbian                 |

The sunxi kernels apply `6.12/bluetooth-hci-h4-serdev` too, against mainline's `hci_h4`.
`bluetooth-hci-h4-rate-from-the-sdio-radio` follows the bdaddr patch on all five kernel lines, and
`linux/tvbian/common/mmc-sdio-find-the-entry-a-present-function-matches` before it (`6.1/` on 6.1).

**`net-stmmac-skip-absent-mdio-reset-gpio` is worth more than the rest combined for log hygiene.**
One WARN at probe emits its call trace and register dump — ~416 lines, 78% of all err/warn on the
R69 and 82% on the H96 Max.

**`mmc-dw-mmc-rockchip-per-host-inherit` is not applied: neither board can trigger the bug, and
neither can be made to.** It needs two enabled `dw_mci` controllers both taking the v2 tuning path,
contending over a function-scope static.

|         | `mmc@ffc20000` SDIO             | `mmc@ffc30000` SD                     |
| ------- | ------------------------------- | ------------------------------------- |
| R69     | v2-tuning, UHS — **tunes**      | v2-tuning, UHS stripped — never tunes |
| H96 Max | no v2-tuning, UHS — non-v2 path | v2-tuning, UHS stripped — never tunes |

One v2 consumer each, so no contention. Restoring `sd-uhs-*` would not change it either: the R69's
SD has no `vqmmc-supply` and so no 1.8 V switch to run UHS with at all, and the H96 Max's SDIO does
not declare `use-v2-tuning`, so it stays on the non-v2 path however its SD is configured. The bug is
real — a per-host decision in a static is wrong regardless — but we cannot make it fire, and
carrying it unverified would ship a change nothing here has run.

## Armbian's patches Rockchip never took

Candidates from Armbian's `rkr7.2` tree, which is based on `develop-6.1`'s tip, that `git apply`
cleanly and that these boxes would use. Each is validated on a box before it joins
`packages/kernel/rk35xx`.

| Commit              | Change                                       | Matters for             |
| ------------------- | -------------------------------------------- | ----------------------- |
| `7a45090`+`5ec5131` | stmmac: no unicast filter without registers  | RK3528, by name         |
| `6d8125e`           | dw-hdmi CEC: EDID read again on replug       | CEC after a TV cycle    |
| `78c67d9`           | hdmi-codec: no capture on HDMI-TX            | mono HDMI in PulseAudio |
| `6a0a08d`+`8c6bb40` | stmmac and phylink resume order              | Ethernet after suspend  |
| `2aa67a0`           | mmc core: NULL `vqmmc` in the voltage switch | one line                |
| `f16cb5f`           | sdhci: request size per the spec             | eMMC speed, to measure  |

❓ whether the RK3528's FEPHY is the v1 that `develop-6.1`'s `rockchip-fephy` fixes key on: the
driver reads it from register `0xfc`.

The TM16xx patch is the driver as posted upstream (v6) with mainline 7.3's `line-display`, adapted
only where the vendor kernel's interfaces differ; `line-display`'s old-API users here (`ht16k33`,
`img-ascii-lcd`, on 6.12 also `max6959`, `seg-led-gpio`) are not built and would need porting.

## Upstream

Sent to `armbian/linux-rockchip`, all closed without merging:

| Patch                                    | PR     |
| ---------------------------------------- | ------ |
| `input-remotectl-share-pwm-irq`          | `#523` |
| `net-stmmac-skip-absent-mdio-reset-gpio` | `#524` |
| `bluetooth-hci-h4-serdev`                | `#526` |

`bluetooth-hci-h4-aic8800-bdaddr`, `mmc-dw-mmc-rockchip-per-host-inherit` and
`crypto-rockchip-unregister-only-the-registered-algorithms` (a vendor-kernel bug fix): not
submitted. TVBian only: `tty-serdev-bind-a-port-with-no-compatible`, as serdev binds on what the
tree names and this binds on a node's name; `bluetooth-hci-h4-rate-from-the-sdio-radio`, as a UART's
chip is the tree's to name, not the SDIO bus's.

## From ophub's trees

`ophub/` holds fixes from ophub's `unifreq/linux-6.1.y-rockchip` and `-6.12.y-rockchip`, as their
authors wrote them, in those trees' order; both kernels take them, and `ophub/6.12/` holds those
that differ on 6.12. The `video-rockchip-mpp-*` fixes are Rockchip's own, not yet in its public
`develop` branches: each is dropped once `develop` carries it. ✅ 2026-12-22 on the M2 Plus, 6.1 and
6.12: `video.py run --suite decode` finds nothing worse than the released kernels.

| Patch                                                                            | Fixes                                                                   |
| -------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| `video-rockchip-mpp-fix-oob-access-in-mpp-check-req`                             | an out-of-bounds access checking a request                              |
| `video-rockchip-mpp-fix-oob-in-mpp-extract-reg-offset-info`                      | an out-of-bounds access reading register offsets                        |
| `video-rockchip-mpp-iep2-fix-unbounded-copy-of-user-requests`                    | IEP2 copying requests unbounded                                         |
| `video-rockchip-mpp-fix-32-bit-wrap-in-av1dec-rkvenc2-class-ranges`              | a 32-bit wrap in AV1-decoder and encoder ranges                         |
| `video-rockchip-mpp-fix-w-reqs-r-reqs-overflow-in-av1dec-rkvenc2`                | a request-count overflow in the AV1 decoder and encoder                 |
| `video-rockchip-mpp-av1dec-fix-trans-class-loop-and-class-bound`                 | the AV1 decoder's class loop past its bound                             |
| `video-rockchip-mpp-fix-uaf-of-dma-session-on-reset-session`                     | a use-after-free of a DMA session on reset                              |
| `video-rockchip-mpp-fix-type-confusion-on-session-fd-switch`                     | a type confusion switching a session's fd; `6.12/…`                     |
| `video-rockchip-mpp-iep2-fix-oob-access-of-osd-area-config`                      | an out-of-bounds access in IEP2's OSD areas                             |
| `video-rockchip-mpp-rkvdec-fix-oob-access-when-filling-scaling-list`             | an out-of-bounds access filling rkvdec's scaling list                   |
| `video-rockchip-mpp-fix-buffer-bound-checks-in-fd-translate`                     | buffer bounds unchecked translating fds                                 |
| `video-rockchip-mpp-fix-double-free-on-concurrent-get-result`                    | a double free on concurrent results                                     |
| `video-rockchip-mpp-fix-over-strict-offset-bound-check-in-fd-translate`          | the previous fix's bound one too strict                                 |
| `video-rockchip-mpp-validate-rcb-elements-from-userspace`                        | a heap write past `task->reg` through a user's RCB index                |
| `video-rockchip-mpp-remove-session-trans-table-override`                         | a user's own translation table, unchecked: the ioctl refused            |
| `video-rockchip-mpp-remove-unvalidated-grf-write-of-init-driver-data`            | any user's write to GRF 0x5d8: the ioctl refused                        |
| `video-rockchip-mpp-allow-unlimited-segment-size-for-dma-mapping`                | an import over 64 KiB split, its size under-recorded                    |
| `video-rockchip-mpp-fix-oob-read-of-trans-table-on-invalid-fmt`                  | a table read past its end on a bad format; `6.12/…`                     |
| `video-rockchip-mpp-restrict-session-info-procfs-nodes-to-root`                  | IOVA layout readable by any user in procfs                              |
| `mmc-dw-mmc-rockchip-add-rk3528-compatible-and-fix-f-min`                        | an RK3528 ID clock under 375 kHz; phases stale after warm reboot (6.1)  |
| `drm-rockchip-register-the-fbdev-helper-as-a-drm-client-with-a-hotplug-callback` | a screen connected after boot never gets the console; `6.12/…` only     |
| `drm-rockchip-commit-the-modeset-after-a-deferred-fbdev-setup`                   | the console's mode never committed after that late setup; `6.12/…` only |

`mmc-dw-mmc-rockchip-add-rk3528-compatible-and-fix-f-min` is ophub's own. ✅ 2026-12-22 on the M2
Plus, 6.1: Wi-Fi joins over the patched host (`rockchip,rk3528-dw-mshc` at `ffc20000`).

The fbdev pair is ophub's own, for 6.12, whose fbdev helper lost `output_poll_changed`. ✅
2026-12-22 on the HK1, 6.12.69, HDMI disconnected at boot then forced on: released, no `fb0` and no
CRTC active after 10 s (`Cannot find any crtc or sizes`); with the pair, `fb0` and an active CRTC at
once.
