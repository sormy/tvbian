# LibreELEC's Amlogic patches

Imported unchanged from LibreELEC's `projects/Amlogic/patches/linux` by `src/patch-sweep`, applied
after our own in `meson64-next`. They cover the whole family, boards and SoCs we have no box for
included.

Status: LibreELEC's marker: FROMGIT is queued upstream, FROMLIST posted, LOCAL and WIP downstream;
the rest are LibreELEC's own, unposted.

| Patch                                                                     | Status       | Subject                                                                        |
| ------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------ |
| `amlogic-0013-FROMGIT-7.5-ASoC-dt-bindings-add-amlogic-gxbb-audin.patch`  | FROMGIT(7.5) | ASoC: dt-bindings: add amlogic,gxbb-audin                                      |
| `amlogic-0014-FROMGIT-7.5-ASoC-meson-build-gx-formatter-as-a-separ.patch` | FROMGIT(7.5) | ASoC: meson: build gx-formatter as a separate module                           |
| `amlogic-0015-FROMGIT-7.5-ASoC-meson-aiu-encoder-i2s-ensure-clk-di.patch` | FROMGIT(7.5) | ASoC: meson: aiu-encoder-i2s: ensure clk divider gets disabled in hw_free      |
| `amlogic-0016-FROMGIT-7.5-ASoC-meson-add-AUDIN-driver.patch`              | FROMGIT(7.5) | ASoC: meson: add AUDIN driver                                                  |
| `amlogic-0017-FROMGIT-7.5-ASoC-meson-aiu-add-I2S-Capture-DAI.patch`       | FROMGIT(7.5) | ASoC: meson: aiu: add I2S Capture DAI                                          |
| `amlogic-0019-FROMGIT-7.5-dt-bindings-clock-meson-Add-audio-power-.patch` | FROMGIT(7.5) | dt-bindings: clock: meson: Add audio power domain for S4 soc                   |
| `amlogic-0020-FROMGIT-7.5-dt-bindings-Asoc-axg-audio-Add-S4-audio-.patch` | FROMGIT(7.5) | dt-bindings: Asoc: axg-audio: Add S4 audio tocodec                             |
| `amlogic-0021-FROMGIT-7.5-ASoC-meson-g12a-toacodec-Add-S4-tocodec-.patch` | FROMGIT(7.5) | ASoC: meson: g12a-toacodec: Add S4 tocodec driver                              |
| `amlogic-0022-FROMGIT-7.5-clk-meson-axg_audio-add-S4-support.patch`       | FROMGIT(7.5) | clk: meson: axg_audio: add S4 support                                          |
| `amlogic-0023-FROMGIT-7.5-clk-meson-gxbb-fix-ENCP-clock-selection.patch`  | FROMGIT(7.5) | clk: meson: gxbb: fix ENCP clock selection                                     |
| `amlogic-0026-FROMGIT-7.5-MAINTAINERS-cover-all-the-headers-in-ARM.patch` | FROMGIT(7.5) | MAINTAINERS: cover all the headers in ARM/Amlogic Meson SoC CLOCK FRAMEWORK    |
| `amlogic-0027-FROMGIT-7.5-clk-meson-g12a-fix-swapped-VID_PLL-and-V.patch` | FROMGIT(7.5) | clk: meson: g12a: fix swapped VID_PLL and VID_PLL_DIV clock ids                |
| `amlogic-0032-FROMGIT-7.5-dt-bindings-phy-amlogic-g12a-usb2-phy-ad.patch` | FROMGIT(7.5) | dt-bindings: phy: amlogic,g12a-usb2-phy: add S4 compatible                     |
| `amlogic-0034-FROMGIT-7.5-wifi-rtw88-sdio-copy-RX-status-after-upd.patch` | FROMGIT(7.5) | wifi: rtw88: sdio: copy RX status after updating the frequency                 |
| `amlogic-0035-FROMGIT-7.5-wifi-rtw88-sdio-reject-oversized-RX-pack.patch` | FROMGIT(7.5) | wifi: rtw88: sdio: reject oversized RX packets                                 |
| `amlogic-0036-FROMGIT-7.5-wifi-rtw88-sdio-Handle-allocation-and-re.patch` | FROMGIT(7.5) | wifi: rtw88: sdio: Handle allocation and read errors in rtw_sdio_rxfifo_recv   |
| `amlogic-0040-FROMGIT-7.5-wifi-rtw88-report-the-frames-purged-from.patch` | FROMGIT(7.5) | wifi: rtw88: report the frames purged from the TX report queue                 |
| `amlogic-0041-FROMLIST-v1-drm-meson-add-support-for-higher-bandwid.patch` | FROMLIST(v1) | drm/meson: add support for higher bandwidth DMT modes                          |
| `amlogic-0042-FROMLIST-v7-drm-bridge-dw_hdmi-Disable-scrambler-fea.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Disable scrambler feature when not supported             |
| `amlogic-0043-FROMLIST-v7-drm-bridge-dw_hdmi-Only-notify-connected.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Only notify connected status on HPD interrupt            |
| `amlogic-0044-FROMLIST-v7-drm-bridge-dw_hdmi-Free-IRQ-before-CEC-a.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Free IRQ before CEC adapter is unregistered              |
| `amlogic-0045-FROMLIST-v7-drm-bridge-dw_hdmi-Hold-bridge-ref-until.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Hold bridge ref until connector cleanup                  |
| `amlogic-0046-FROMLIST-v7-drm-bridge-dw_hdmi-Call-poweron-poweroff.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Call poweron/poweroff from atomic enable/disable         |
| `amlogic-0047-FROMLIST-v7-drm-bridge-dw_hdmi-Use-passed-mode-inste.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Use passed mode instead of stored previous_mode          |
| `amlogic-0048-FROMLIST-v7-drm-bridge-dw_hdmi-Fold-poweron-and-setu.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Fold poweron and setup functions                         |
| `amlogic-0049-FROMLIST-v7-drm-bridge-dw_hdmi-Remove-previous_mode-.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Remove previous_mode and mode_set                        |
| `amlogic-0050-FROMLIST-v7-drm-bridge-dw_hdmi-Unregister-CEC-notifi.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Unregister CEC notifier during connector cleanup         |
| `amlogic-0051-FROMLIST-v7-drm-bridge-dw_hdmi-Invalidate-CEC-phys-a.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Invalidate CEC phys addr from connector detect           |
| `amlogic-0052-FROMLIST-v7-drm-bridge-dw_hdmi-Remove-cec_notifier_m.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Remove cec_notifier_mutex                                |
| `amlogic-0053-FROMLIST-v7-drm-bridge-dw_hdmi-Extract-dw_hdmi_conne.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Extract dw_hdmi_connector_status_update()                |
| `amlogic-0054-FROMLIST-v7-drm-bridge-dw_hdmi-Use-dw_hdmi_connector.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Use dw_hdmi_connector_status_update()                    |
| `amlogic-0055-FROMLIST-v7-drm-bridge-dw_hdmi-Use-display_info-is_h.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Use display_info is_hdmi and has_audio                   |
| `amlogic-0056-FROMLIST-v7-drm-bridge-dw_hdmi-Use-generic-CEC-notif.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Use generic CEC notifier helpers                         |
| `amlogic-0057-FROMLIST-v7-drm-bridge-dw_hdmi-Update-EDID-and-CEC-p.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Update EDID and CEC phys addr in bridge detect()         |
| `amlogic-0058-FROMLIST-v7-drm-bridge-dw_hdmi-Declare-bridge-CEC-no.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Declare bridge CEC notifier support                      |
| `amlogic-0059-FROMLIST-v7-drm-bridge-dw_hdmi-Drop-call-to-drm_brid.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Drop call to drm_bridge_hpd_notify()                     |
| `amlogic-0060-FROMLIST-v7-drm-bridge-dw_hdmi-Use-delayed_work-to-d.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Use delayed_work to debounce hotplug event               |
| `amlogic-0061-FROMLIST-v7-drm-bridge-dw_hdmi-Rework-HDP-and-RXSENS.patch` | FROMLIST(v7) | drm: bridge: dw_hdmi: Rework HDP and RXSENSE interrupt handling                |
| `amlogic-0065-FROMLIST-v1-drm-meson-dw-hdmi-Report-connector-statu.patch` | FROMLIST(v1) | drm/meson: dw-hdmi: Report connector status based on HPD bit                   |
| `amlogic-0066-FROMLIST-v1-drm-meson-dw-hdmi-Protect-from-possible-.patch` | FROMLIST(v1) | drm/meson: dw-hdmi: Protect from possible NULL pointer dereference             |
| `amlogic-0067-FROMLIST-v1-drm-meson-dw-hdmi-Call-dw_hdmi_remove-co.patch` | FROMLIST(v1) | drm/meson: dw-hdmi: Call dw_hdmi_remove() consistently                         |
| `amlogic-0069-FROMLIST-v1-drm-meson-encoder_hdmi-Use-CEC-phys-addr.patch` | FROMLIST(v1) | drm/meson: encoder_hdmi: Use CEC phys addr from display_info                   |
| `amlogic-0072-FROMLIST-v1-drm-meson-dw-hdmi-Use-local-dev-variable.patch` | FROMLIST(v1) | drm/meson: dw-hdmi: Use local dev variable consistently in bind()              |
| `amlogic-0073-FROMLIST-v1-drm-meson-dw-hdmi-Use-devm_clk_get_enabl.patch` | FROMLIST(v1) | drm/meson: dw-hdmi: Use devm_clk_get_enabled() helper                          |
| `amlogic-0074-FROMLIST-v1-drm-meson-dw-hdmi-Use-dev_err_probe-to-r.patch` | FROMLIST(v1) | drm/meson: dw-hdmi: Use dev_err_probe() to report errors                       |
| `amlogic-0077-FROMLIST-v1-drm-meson-dw-hdmi-Use-suspend_late-resum.patch` | FROMLIST(v1) | drm/meson: dw-hdmi: Use suspend_late/resume_early/resume_noirq pm ops          |
| `amlogic-0085-FROMLIST-v5-arm64-dts-amlogic-gx-add-AUDIN-node.patch`      | FROMLIST(v5) | arm64: dts: amlogic: gx: add AUDIN node                                        |
| `amlogic-0087-FROMLIST-v7-arm64-dts-amlogic-Add-Amlogic-S4-Audio.patch`   | FROMLIST(v7) | arm64: dts: amlogic: Add Amlogic S4 Audio                                      |
| `amlogic-0088-FROMLIST-v4-dt-bindings-pwm-amlogic-Add-bus-clock-fo.patch` | FROMLIST(v4) | dt-bindings: pwm: amlogic: Add bus clock for S4 like                           |
| `amlogic-0089-FROMLIST-v4-pwm-meson-Add-optional-bus-clock-for-S4-.patch` | FROMLIST(v4) | pwm: meson: Add optional bus clock for S4 PWM                                  |
| `amlogic-0090-FROMLIST-v4-arm64-dts-amlogic-a1-c3-s4-t7-Add-bus-cl.patch` | FROMLIST(v4) | arm64: dts: amlogic: a1-c3-s4-t7: Add bus clock to PWM controller nodes        |
| `amlogic-0091-FROMLIST-v1-arm64-dts-amlogic-meson-s4-Set-stdout-pa.patch` | FROMLIST(v1) | arm64: dts: amlogic: meson-s4: Set stdout-path to uart_b                       |
| `amlogic-0092-FROMLIST-v3-wifi-rtw88-match-RTW_PWR_CUT_ALL_MSK-in-.patch` | FROMLIST(v3) | wifi: rtw88: match RTW_PWR_CUT_ALL_MSK in rtw_sub_pwr_seq_parser               |
| `amlogic-0093-FROMLIST-v3-wifi-rtw88-check-legacy-firmware-size-be.patch` | FROMLIST(v3) | wifi: rtw88: check legacy firmware size before reading header                  |
| `amlogic-0094-FROMLIST-v3-wifi-rtw88-preserve-upper-REG_RRSR-bits-.patch` | FROMLIST(v3) | wifi: rtw88: preserve upper REG_RRSR bits in rtw_phy_rrsr_update               |
| `amlogic-0095-FROMLIST-v3-mmc-sdio_ids-add-SmartChip-S9082C-SDIO-v.patch` | FROMLIST(v3) | mmc: sdio_ids: add SmartChip S9082C SDIO vendor and device IDs                 |
| `amlogic-0097-FROMLIST-v3-wifi-rtw88-add-chip-hooks-for-system-ini.patch` | FROMLIST(v3) | wifi: rtw88: add chip hooks for system init, firmware download, and TRX init   |
| `amlogic-0098-FROMLIST-v3-wifi-rtw88-allow-chip-specific-TX-RX-des.patch` | FROMLIST(v3) | wifi: rtw88: allow chip-specific TX/RX descriptors and report handling         |
| `amlogic-0100-FROMLIST-v3-wifi-rtw88-add-8189e-register-tables.patch`     | FROMLIST(v3) | wifi: rtw88: add 8189e register tables                                         |
| `amlogic-0101-FROMLIST-v3-wifi-rtw88-add-8189e-chip-core.patch`           | FROMLIST(v3) | wifi: rtw88: add 8189e chip core                                               |
| `amlogic-0102-FROMLIST-v3-wifi-rtw88-add-8189es-SDIO-driver.patch`        | FROMLIST(v3) | wifi: rtw88: add 8189es SDIO driver                                            |
| `amlogic-0103-WIP-wifi-rtw88-8189es-add-the-Realtek-RTL8189ES-SDIO.patch` | WIP          | wifi: rtw88: 8189es: add the Realtek RTL8189ES SDIO ID                         |
| `amlogic-0104-WIP-mmc-meson-gx-mmc-add-delay-during-poweroff.patch`       | WIP          | mmc: meson-gx-mmc: add delay during poweroff                                   |
| `amlogic-0108-WIP-arm64-dts-meson-gxl-s905w-tx3-mini-support-the-f.patch` | WIP          | arm64: dts: meson-gxl-s905w-tx3-mini: support the fd628 display                |
| `amlogic-0109-WIP-arm64-dts-meson-gxm-tx9-pro-support-the-fd628-di.patch` | WIP          | arm64: dts: meson-gxm-tx9-pro: support the fd628 display                       |
| `amlogic-0110-WIP-arm64-dts-meson-g12a-x96-max-support-the-fd628-d.patch` | WIP          | arm64: dts: meson-g12a-x96-max: support the fd628 display                      |
| `amlogic-0111-WIP-arm64-dts-amlogic-s905d-vero4k-plus-fix-ethernet.patch` | WIP          | arm64: dts: amlogic: s905d-vero4k-plus: fix ethernet configuration             |
| `amlogic-0115-drm-display-bridge_connector-restore-the-max-bpc-def.patch` |              | drm/display: bridge_connector: restore the max bpc default                     |
| `amlogic-0116-drm-bridge-dw-hdmi-honour-the-connector-colorspace-i.patch` |              | drm/bridge: dw-hdmi: honour the connector colorspace in the AVI infoframe      |
| `amlogic-0117-drm-bridge-dw-hdmi-list-deep-color-output-formats-be.patch` |              | drm/bridge: dw-hdmi: list deep color output formats before RGB888              |
| `amlogic-0118-drm-bridge-dw-hdmi-add-dw_hdmi_get_tmds_clock.patch`        |              | drm/bridge: dw-hdmi: add dw_hdmi_get_tmds_clock()                              |
| `amlogic-0120-drm-meson-venc-place-wide-DMT-modes-in-the-CEA-frame.patch` |              | drm/meson: venc: place wide DMT modes in the CEA frame phase                   |
| `amlogic-0121-drm-meson-vclk-bound-the-G12A-HDMI-PLL-lock-retries.patch`  |              | drm/meson: vclk: bound the G12A HDMI PLL lock retries                          |
| `amlogic-0122-drm-meson-vclk-add-G12A-HDMI-PLL-settings-for-the-de.patch` |              | drm/meson: vclk: add G12A HDMI PLL settings for the deep color VCOs            |
| `amlogic-0123-drm-meson-vclk-add-GXL-GXM-HDMI-PLL-settings-for-the.patch` |              | drm/meson: vclk: add GXL/GXM HDMI PLL settings for the deep color VCOs         |
| `amlogic-0124-drm-meson-vclk-add-deep-color-clock-entries.patch`          |              | drm/meson: vclk: add deep color clock entries                                  |
| `amlogic-0128-drm-meson-vclk-do-not-truncate-the-G12A-HDMI-PLL-fra.patch` |              | drm/meson: vclk: do not truncate the G12A HDMI PLL fraction                    |
| `amlogic-0129-drm-bridge-dw-hdmi-use-the-DDC-address-for-E-DDC-seg.patch` |              | drm/bridge: dw-hdmi: use the DDC address for E-DDC segment reads               |
| `amlogic-0130-drm-bridge-dw-hdmi-latch-the-bus-formats-at-enable.patch`   |              | drm/bridge: dw-hdmi: latch the bus formats at enable                           |
| `amlogic-0131-drm-bridge-dw-hdmi-scale-the-CSC-offsets-to-the-outp.patch` |              | drm/bridge: dw-hdmi: scale the CSC offsets to the output color depth           |
| `amlogic-0132-drm-bridge-dw-hdmi-signal-the-default-phase-only-whe.patch` |              | drm/bridge: dw-hdmi: signal the default phase only when it holds               |
| `amlogic-0133-drm-bridge-dw-hdmi-always-enable-the-HDCP-keep-out-w.patch` |              | drm/bridge: dw-hdmi: always enable the HDCP keep-out window                    |
| `amlogic-0134-drm-bridge-dw-hdmi-implement-the-HDR-DRM-infoframe-c.patch` |              | drm/bridge: dw-hdmi: implement the HDR DRM infoframe callbacks                 |
| `amlogic-0136-drm-meson-overlay-fix-the-Amlogic-FBC-memory-saving-.patch` |              | drm/meson: overlay: fix the Amlogic FBC memory saving mode check               |
| `amlogic-0137-drm-meson-plane-expose-the-pixel-blend-mode.patch`          |              | drm/meson: plane: expose the pixel blend mode                                  |
| `amlogic-0153-dt-bindings-media-amlogic-gx-vdec-update-maintainers.patch` |              | dt-bindings: media: amlogic,gx-vdec: update maintainers                        |
| `amlogic-0154-dt-bindings-media-amlogic-gx-vdec-VP9-is-not-availab.patch` |              | dt-bindings: media: amlogic,gx-vdec: VP9 is not available on GXBB and GXLX     |
| `amlogic-0157-ASoC-meson-card-expose-internal-PCM-controls-on-the-.patch` |              | ASoC: meson: card: expose internal PCM controls on the front-ends              |
| `amlogic-0158-VSETTI-ASoC-meson-gx-formatter-split-prepare-out-of-.patch` | VSETTI       | ASoC: meson: gx-formatter: split prepare out of gx_formatter_enable()          |
| `amlogic-0162-ASoC-meson-aiu-fifo-spdif-constrain-the-period-to-th.patch` |              | ASoC: meson: aiu: fifo-spdif: constrain the period to the FIFO burst           |
| `amlogic-0163-ASoC-meson-aiu-fifo-spdif-start-the-DCU-before-the-F.patch` |              | ASoC: meson: aiu: fifo-spdif: start the DCU before the FIFO                    |
| `amlogic-0164-ASoC-meson-aiu-put-the-channel-status-bytes-in-the-r.patch` |              | ASoC: meson: aiu: put the channel status bytes in the right order              |
| `amlogic-0165-ASoC-meson-aiu-signal-non-PCM-on-the-SPDIF-encoder.patch`   |              | ASoC: meson: aiu: signal non-PCM on the SPDIF encoder                          |
| `amlogic-0166-dt-bindings-sound-meson-aiu-add-the-HDMI-S-PDIF-outp.patch` |              | dt-bindings: sound: meson-aiu: add the HDMI S/PDIF output                      |
| `amlogic-0167-ASoC-meson-aiu-give-each-HDMI-source-its-own-output-.patch` |              | ASoC: meson: aiu: give each HDMI source its own output DAI                     |
| `amlogic-0168-ASoC-hdmi-codec-register-the-sink-controls-once-per-.patch` |              | ASoC: hdmi-codec: register the sink controls once per codec                    |
| `amlogic-0171-drm-bridge-dw-hdmi-program-the-audio-path-at-prepare.patch` |              | drm/bridge: dw-hdmi: program the audio path at prepare                         |
| `amlogic-0172-ASoC-meson-aiu-support-eight-channels-on-the-S-PDIF-.patch` |              | ASoC: meson: aiu: support eight channels on the S/PDIF encoder                 |
| `amlogic-0173-arm64-dts-meson-gx-index-the-HDMI-codec-DAI.patch`          |              | arm64: dts: meson: gx: index the HDMI codec DAI                                |
| `amlogic-0175-ASoC-meson-g12a-tohdmitx-do-not-let-the-core-invent-.patch` |              | ASoC: meson: g12a-tohdmitx: do not let the core invent a slot mask             |
| `amlogic-0176-ASoC-meson-g12a-tohdmitx-follow-the-streaming-input.patch`  |              | ASoC: meson: g12a-tohdmitx: follow the streaming input                         |
| `amlogic-0179-ASoC-meson-g12a-tohdmitx-carry-eight-channels-over-t.patch` |              | ASoC: meson: g12a-tohdmitx: carry eight channels over the S/PDIF legs          |
| `amlogic-0180-clk-meson-g12a-keep-the-video-decoder-off-the-audio-.patch` |              | clk: meson: g12a: keep the video decoder off the audio and GP0 PLLs            |
| `amlogic-0181-clk-meson-axg-audio-let-a-master-clock-retune-hifi_p.patch` |              | clk: meson: axg-audio: let a master clock retune hifi_pll for its rate         |
| `amlogic-0182-clk-meson-gxbb-keep-the-S-PDIF-master-clock-off-MPLL.patch` |              | clk: meson: gxbb: keep the S/PDIF master clock off MPLL0                       |
| `amlogic-0183-arm64-dts-meson-g12-index-the-HDMI-codec-DAI.patch`         |              | arm64: dts: meson: g12: index the HDMI codec DAI                               |
| `amlogic-0184-arm64-dts-meson-sm1-add-the-second-SPDIF-output.patch`      |              | arm64: dts: meson: sm1: add the second SPDIF output                            |
| `amlogic-0185-arm64-dts-meson-g12-carry-HDMI-audio-from-the-SPDIF-.patch` |              | arm64: dts: meson: g12: carry HDMI audio from the SPDIF encoder                |
| `amlogic-0187-dt-bindings-clock-g12a-clkc-add-VPU-clkb-clock-IDs.patch`   |              | dt-bindings: clock: g12a-clkc: add VPU clkb clock IDs                          |
| `amlogic-0188-clk-meson-g12a-add-the-VPU-clkb-clock.patch`                |              | clk: meson: g12a: add the VPU clkb clock                                       |
| `amlogic-0189-dt-bindings-media-add-the-Amlogic-G12A-video-deinter.patch` |              | dt-bindings: media: add the Amlogic G12A video deinterlacer                    |
| `amlogic-0191-ASoC-dt-bindings-amlogic-g12a-tohdmitx-add-S4-compat.patch` |              | ASoC: dt-bindings: amlogic,g12a-tohdmitx: add S4 compatible                    |
| `amlogic-0192-ASoC-meson-g12a-tohdmitx-add-S4-support.patch`              |              | ASoC: meson: g12a-tohdmitx: add S4 support                                     |
| `amlogic-0193-ASoC-dt-bindings-amlogic-axg-spdifout-add-the-S4-com.patch` |              | ASoC: dt-bindings: amlogic,axg-spdifout: add the S4 compatible                 |
| `amlogic-0195-clk-meson-pll-wait-before-taking-the-PLL-out-of-rese.patch` |              | clk: meson: pll: wait before taking the PLL out of reset                       |
| `amlogic-0196-clk-meson-s4-peripherals-keep-the-video-clocks-runni.patch` |              | clk: meson: s4-peripherals: keep the video clocks running                      |
| `amlogic-0197-clk-meson-s4-pll-make-the-HDMI-PLL-read-only.patch`         |              | clk: meson: s4-pll: make the HDMI PLL read-only                                |
| `amlogic-0198-dt-bindings-display-meson-add-S4-VPU-and-HDMI-compat.patch` |              | dt-bindings: display: meson: add S4 VPU and HDMI compatibles                   |
| `amlogic-0200-arm64-dts-amlogic-meson-s4-add-DRM-support.patch`           |              | arm64: dts: amlogic: meson-s4: add DRM support                                 |
| `amlogic-0201-arm64-dts-amlogic-g12-sm1-s4-add-the-video-deinterla.patch` |              | arm64: dts: amlogic: g12/sm1/s4: add the video deinterlacer                    |
| `amlogic-0202-phy-amlogic-meson-g12a-usb2-add-support-for-Meson-S4.patch` |              | phy: amlogic: meson-g12a-usb2: add support for Meson S4                        |
| `amlogic-0203-arm64-dts-amlogic-meson-s4-add-USB2-support.patch`          |              | arm64: dts: amlogic: meson-s4: add USB2 support                                |
| `amlogic-0204-dt-bindings-gpu-mali-bifrost-add-Amlogic-S4-compatib.patch` |              | dt-bindings: gpu: mali-bifrost: add Amlogic S4 compatible                      |
| `amlogic-0205-drm-panfrost-add-support-for-meson-s4.patch`                |              | drm/panfrost: add support for meson-s4                                         |
| `amlogic-0206-arm64-dts-amlogic-meson-s4-add-GPU-support.patch`           |              | arm64: dts: amlogic: meson-s4: add GPU support                                 |
| `amlogic-0207-arm64-dts-amlogic-meson-s4-use-the-S4-audio-glue-and.patch` |              | arm64: dts: amlogic: meson-s4: use the S4 audio glue and add VIM1S sound       |
| `amlogic-0208-dt-bindings-thermal-amlogic-add-S4-compatible.patch`        |              | dt-bindings: thermal: amlogic: add S4 compatible                               |
| `amlogic-0209-arm64-dts-amlogic-meson-s4-add-the-thermal-sensor.patch`    |              | arm64: dts: amlogic: meson-s4: add the thermal sensor                          |
| `amlogic-0210-rtc-hym8563-try-multiple-times-to-init-device.patch`        |              | rtc: hym8563: try multiple times to init device                                |
| `amlogic-0211-arm64-dts-amlogic-meson-s4-s905y4-khadas-vim1s-add-c.patch` |              | arm64: dts: amlogic: meson-s4-s905y4-khadas-vim1s: add chosen node             |
| `amlogic-0212-firmware-meson_sm-add-the-S4-clock-and-DVFS-services.patch` |              | firmware: meson_sm: add the S4 clock and DVFS services                         |
| `amlogic-0213-dt-bindings-clock-amlogic-s4-pll-clkc-add-the-CPU-cl.patch` |              | dt-bindings: clock: amlogic,s4-pll-clkc: add the CPU clocks                    |
| `amlogic-0214-clk-meson-s4-pll-add-the-CPU-clocks.patch`                  |              | clk: meson: s4-pll: add the CPU clocks                                         |
| `amlogic-0215-dt-bindings-opp-add-the-Amlogic-S4-CPU-OPP-table.patch`     |              | dt-bindings: opp: add the Amlogic S4 CPU OPP table                             |
| `amlogic-0216-cpufreq-add-a-driver-for-binned-Amlogic-CPUs.patch`         |              | cpufreq: add a driver for binned Amlogic CPUs                                  |
| `amlogic-0217-arm64-dts-amlogic-meson-s4-add-CPU-frequency-scaling.patch` |              | arm64: dts: amlogic: meson-s4: add CPU frequency scaling                       |
| `amlogic-0218-arm64-dts-amlogic-meson-s4-s905y4-khadas-vim1s-let-t.patch` |              | arm64: dts: amlogic: meson-s4-s905y4-khadas-vim1s: let the SD supply power off |
| `amlogic-0219-dt-bindings-mmc-amlogic-meson-gx-mmc-add-the-S4-comp.patch` |              | dt-bindings: mmc: amlogic,meson-gx-mmc: add the S4 compatible                  |
| `amlogic-0221-arm64-dts-amlogic-meson-s4-use-the-S4-MMC-compatible.patch` |              | arm64: dts: amlogic: meson-s4: use the S4 MMC compatible                       |
| `amlogic-0222-tee-optee-use-the-reserved-shared-memory-pool-on-Aml.patch` |              | tee: optee: use the reserved shared memory pool on Amlogic SoCs                |
| `amlogic-0223-tee-optee-send-the-Amlogic-boot-complete-notificatio.patch` |              | tee: optee: send the Amlogic boot complete notification                        |
| `amlogic-0224-tee-optee-ignore-unimplemented-device-enumeration-co.patch` |              | tee: optee: ignore unimplemented device enumeration commands                   |
| `amlogic-0225-arm64-dts-amlogic-meson-s4-add-the-OP-TEE-node.patch`       |              | arm64: dts: amlogic: meson-s4: add the OP-TEE node                             |
| `amlogic-0228-arm64-dts-amlogic-meson-s4-add-the-video-decoder.patch`     |              | arm64: dts: amlogic: meson-s4: add the video decoder                           |
| `amlogic-0231-media-cec-meson-ao-cec-g12a-don-t-report-OK-on-an-in.patch` |              | media: cec: meson: ao-cec-g12a: don't report OK on an initiator error          |
| `amlogic-0232-media-cec-meson-ao-cec-g12a-delay-reporting-an-initi.patch` |              | media: cec: meson: ao-cec-g12a: delay reporting an initiator error             |
