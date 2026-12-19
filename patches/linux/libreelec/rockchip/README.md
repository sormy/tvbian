# LibreELEC's Rockchip patches

Imported unchanged from LibreELEC's `packages/linux/patches/rockchip` by `src/patch-sweep`, applied
after our own in `rk35xx-next2`. They cover the whole family, boards and SoCs we have no box for
included.

Status: LibreELEC's marker: FROMGIT is queued upstream, FROMLIST posted, LOCAL and WIP downstream.

| Patch                                                                          | Status            | Subject                                                                                                               |
| ------------------------------------------------------------------------------ | ----------------- | --------------------------------------------------------------------------------------------------------------------- |
| `rockchip-0003-LOCAL-drm-rockchip-vop2-rk3588-change-Esmart-Cluster.patch`     | LOCAL             | drm/rockchip: vop2: rk3588: change Esmart/Cluster ordering                                                            |
| `rockchip-0004-LOCAL-drm-rockchip-vop2-rk3568-change-Esmart-Cluster.patch`     | LOCAL             | drm/rockchip: vop2: rk3568: change Esmart/Cluster/Smart ordering                                                      |
| `rockchip-0035-FROMGIT-6.20-dt-bindings-display-rockchip-Add-no-hpd.patch`     | FROMGIT(6.20)     | dt-bindings: display: rockchip: Add no-hpd for dw-hdmi-qp controller                                                  |
| `rockchip-0070-FROMLIST-v1-arm64-dts-rockchip-use-MAC-TX-delay-for-.patch`     | FROMLIST(v1)      | arm64: dts: rockchip: use MAC TX delay for ROCK 4D                                                                    |
| `rockchip-0071-FROMLIST-v2-arm64-dts-rockchip-Fix-sound-output-from.patch`     | FROMLIST(v2)      | arm64: dts: rockchip: Fix sound output from the audio jack on OrangePI5 Plus                                          |
| `rockchip-0093-FROMLIST-v7-drm-rockchip-vop2-Fix-YUV444-output.patch`          | FROMLIST(v7)      | drm/rockchip: vop2: Fix YUV444 output                                                                                 |
| `rockchip-0099-FROMLIST-v7-drm-rockchip-dw_hdmi_qp-Set-supported_fo.patch`     | FROMLIST(v7)      | drm/rockchip: dw_hdmi_qp: Set supported_formats platdata                                                              |
| `rockchip-0106-FROMLIST-v1-drm-rockchip-vop-avoid-overflow-of-clock.patch`     | FROMLIST(v1)      | drm/rockchip: vop: avoid overflow of clock rate in vop_crtc_mode_fixup()                                              |
| `rockchip-0107-FROMLIST-v1-drm-rockchip-vop-avoid-overflow-of-clock.patch`     | FROMLIST(v1)      | drm/rockchip: vop: avoid overflow of clock rate in vop_crtc_atomic_enable()                                           |
| `rockchip-0108-FROMLIST-v1-drm-rockchip-dw_hdmi-avoid-overflow-of-c.patch`     | FROMLIST(v1)      | drm/rockchip: dw_hdmi: avoid overflow of clock rate in dw_hdmi_rockchip_encoder_mode_set()                            |
| `rockchip-0110-FROMLIST-v3-drm-bridge-Add-detect_ctx-hook-and-drm_b.patch`     | FROMLIST(v3)      | drm/bridge: Add ->detect_ctx hook and drm_bridge_detect_ctx()                                                         |
| `rockchip-0114-FROMLIST-v1-drm-rockchip-gem-Fix-memory-leak-when-dr.patch`     | FROMLIST(v1)      | drm/rockchip: gem: Fix memory leak when drm object init failed                                                        |
| `rockchip-0121-FROMLIST-v2-arm64-dts-rockchip-Fix-USB-Type-C-host-m.patch`     | FROMLIST(v2)      | arm64: dts: rockchip: Fix USB Type-C host mode for Radxa ROCK 5 ITX                                                   |
| `rockchip-0122-FROMLIST-v1-arm64-dts-rockchip-Fix-audio-supply-for-.patch`     | FROMLIST(v1)      | arm64: dts: rockchip: Fix audio-supply for ROCK Pi 4                                                                  |
| `rockchip-0123-FROMLIST-v7-arm64-dts-rockchip-Change-the-function-o.patch`     | FROMLIST(v7)      | arm64: dts: rockchip: Change the function of the blue LED for Radxa ROCK 5C                                           |
| `rockchip-0124-FROMLIST-v7-arm64-dts-rockchip-Use-a-longer-PWM-peri.patch`     | FROMLIST(v7)      | arm64: dts: rockchip: Use a longer PWM period for the fan on Radxa ROCK 5C                                            |
| `rockchip-0126-FROMLIST-v7-arm64-dts-rockchip-Fix-pmic-properties-f.patch`     | FROMLIST(v7)      | arm64: dts: rockchip: Fix pmic properties for Radxa ROCK 5C                                                           |
| `rockchip-0127-FROMLIST-v7-arm64-dts-rockchip-Add-missing-propertie.patch`     | FROMLIST(v7)      | arm64: dts: rockchip: Add missing properties for sdhci for Radxa ROCK 5C                                              |
| `rockchip-0128-FROMLIST-v7-arm64-dts-rockchip-Add-pinctrl-names-for.patch`     | FROMLIST(v7)      | arm64: dts: rockchip: Add pinctrl-names for uart2 for Radxa ROCK 5C                                                   |
| `rockchip-0130-FROMLIST-v7-arm64-dts-rockchip-Fix-vcc_3v3_s0-vin-su.patch`     | FROMLIST(v7)      | arm64: dts: rockchip: Fix vcc_3v3_s0 vin-supply for Radxa ROCK 5C                                                     |
| `rockchip-0131-FROMLIST-v7-arm64-dts-rockchip-Trivial-changes-for-R.patch`     | FROMLIST(v7)      | arm64: dts: rockchip: Trivial changes for Radxa ROCK 5C                                                               |
| `rockchip-0136-FROMLIST-v1-arm64-dts-rockchip-Change-gmac-phy-mode-.patch`     | FROMLIST(v1)      | arm64: dts: rockchip: Change gmac phy-mode to rgmii-id for roc-rk3576-pc                                              |
| `rockchip-0142-FROMLIST-v7-PCI-Configure-Root-Port-MPS-during-host-.patch`     | FROMLIST(v7)      | PCI: Configure Root Port MPS during host probing                                                                      |
| `rockchip-0144-FROMLIST-v1-PCI-dw-rockchip-Add-phy_calibrate-to-che.patch`     | FROMLIST(v1)      | PCI: dw-rockchip: Add phy_calibrate() to check PHY lock status                                                        |
| `rockchip-0147-FROMLIST-v1-phy-rockchip-snps-pcie3-Check-more-sram-.patch`     | FROMLIST(v1)      | phy: rockchip-snps-pcie3: Check more sram init status for RK3588                                                      |
| `rockchip-0171-WIP-KWIBOO-media-cec-adap-add-debounce-support-when-.patch`     | WIP-KWIBOO        | media: cec-adap: add debounce support when setting an invalid phys addr                                               |
| `rockchip-0173-WIP-SREICHEL-arm64-dts-rockchip-add-missing-UFS-regu.patch`     | WIP-SREICHEL      | arm64: dts: rockchip: add missing UFS regulators                                                                      |
| `rockchip-0174-WIP-ARMBIAN-arm64-dts-rockchip-add-pcie-wifi-support.patch`     | WIP-ARMBIAN       | arm64: dts: rockchip: add pcie wifi support to OrangePi-5b                                                            |
| `rockchip-0175-FROMLIST-v3-media-dt-bindings-rockchip-Add-RK3568-Vi.patch`     | FROMLIST(v3)      | media: dt-bindings: rockchip: Add RK3568 Video Decoder bindings                                                       |
| `rockchip-0177-FROMLIST-v3-arm64-dts-rockchip-Add-the-vdpu346-Video.patch`     | FROMLIST(v3)      | arm64: dts: rockchip: Add the vdpu346 Video Decoders on RK356X                                                        |
| `rockchip-0181-WIP-YUV420-drm-rockchip-dw_hdmi_qp-Enable-YUV420-out.patch`     | WIP-YUV420        | drm/rockchip: dw_hdmi_qp: Enable YUV420 output format                                                                 |
| `rockchip-0183-WIP-YUV-drm-rockchip-dw_hdmi_qp-Handle-missing-YUV42.patch`     | WIP-YUV           | drm/rockchip: dw_hdmi_qp: Handle missing YUV422 bus format                                                            |
| `rockchip-0185-WIP-HDR-drm-rockchip_vop2-add-RK3588-plane-color-enc.patch`     | WIP-HDR           | drm/rockchip_vop2: add RK3588 plane color encoding and range properties                                               |
| `rockchip-0186-WIP-HDR-drm-rockchip_vop2-add-RK3576-plane-color-enc.patch`     | WIP-HDR           | drm/rockchip_vop2: add RK3576 plane color encoding and range properties                                               |
| `7.3/rockchip-0067-FROMLIST-v12-arm64-defconfig-enable-Verisilicon-IOMM.patch` | FROMLIST, adapted | FROMLIST(v12): arm64: defconfig: enable Verisilicon IOMMU for Rockchip RK3588: its line among our IOMMU options       |
| `7.3/rockchip-0095-FROMLIST-v7-drm-rockchip-vop2-Recognise-10-12-bit-YU.patch` | FROMLIST, adapted | FROMLIST(v7): drm/rockchip: vop2: Recognise 10/12-bit YUV422 as YUV formats: YUYV12 alone: our tree has the other two |
| `7.3/rockchip-0097-FROMLIST-v7-drm-bridge-dw-hdmi-qp-Implement-atomic_g.patch` | FROMLIST, adapted | FROMLIST(v7): drm/bridge: dw-hdmi-qp: Implement atomic_get_output_bus_fmts: its include and hook placed in our file   |
| `7.3/rockchip-0132-FROMLIST-v7-arm64-dts-rockchip-Sort-nodes-properties.patch` | FROMLIST, adapted | FROMLIST(v7): arm64: dts: rockchip: Sort nodes/properties for Radxa ROCK 5C: its pin group in our Rock 5C pinctrl     |

## Conflicts on 7.3

`src/patch-sweep` `check` on 7.3.9 with our series (2026-12-18): patches that do not apply. In 7.3
already where they apply in reverse to it; colliding with ours where they touch a file our series
changes; otherwise upstream changed under them. A todo in `docs/todo/rk35xx.md`.

| Patch                                                                      | Why                                                                       |
| -------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| `rockchip-0005-FROMGIT-6.20-phy-rockchip-samsung-hdptx-Pre-compute-.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0006-FROMGIT-6.20-phy-rockchip-samsung-hdptx-Cleanup-TMDS.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0008-FROMGIT-6.20-drm-rockchip-vop2-Switch-impossible-pos.patch` | in 7.3 already                                                            |
| `rockchip-0009-FROMGIT-6.20-drm-rockchip-vop2-Fix-Esmart-test-condi.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0010-FROMGIT-6.20-drm-rockchip-vop2-Enforce-scaling-worka.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0011-FROMGIT-6.20-drm-rockchip-vop2-Enforce-AFBC-source-a.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0012-FROMGIT-6.20-drm-rockchip-vop2-Enforce-AFBC-transfor.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0015-FROMGIT-6.20-arm64-dts-rockchip-Add-the-vdpu381-Vide.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0016-FROMGIT-6.20-arm64-dts-rockchip-Add-the-vdpu383-Vide.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0018-FROMGIT-6.20-media-v4l2-ctrls-Add-hevc_ext_sps_-ls-t.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0020-FROMGIT-6.20-media-rkvdec-Switch-to-using-structs-in.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0021-FROMGIT-6.20-media-rkvdec-Move-cabac-tables-to-their.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0022-FROMGIT-6.20-media-rkvdec-Use-structs-to-represent-t.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0023-FROMGIT-6.20-media-rkvdec-Move-h264-functions-to-com.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0024-FROMGIT-6.20-media-rkvdec-Move-hevc-functions-to-com.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0025-FROMGIT-6.20-media-rkvdec-Add-variant-specific-coded.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0026-FROMGIT-6.20-media-rkvdec-Add-RCB-and-SRAM-support.patch`   | in 7.3 already, its subject in mainline                                   |
| `rockchip-0027-FROMGIT-6.20-media-rkvdec-Support-per-variant-interr.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0028-FROMGIT-6.20-media-rkvdec-Enable-all-clocks-without-.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0030-FROMGIT-6.20-media-rkvdec-Add-H264-support-for-the-V.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0031-FROMGIT-6.20-media-rkvdec-Add-H264-support-for-the-V.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0032-FROMGIT-6.20-media-rkvdec-Add-HEVC-support-for-the-V.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0033-FROMGIT-6.20-media-rkvdec-Add-HEVC-support-for-the-V.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0034-FROMGIT-6.20-media-verisilicon-AV1-Fix-tile-info-buf.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0036-FROMGIT-6.20-drm-bridge-dw-hdmi-qp-Add-support-for-m.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0037-FROMGIT-6.20-drm-rockchip-inno-hdmi-Convert-to-drm-b.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0038-FROMGIT-6.20-drm-tests-hdmi-check-the-infoframes-beh.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0039-FROMGIT-6.20-drm-vc4-hdmi-implement-clear_infoframe.patch`  | in 7.3 already, its subject in mainline                                   |
| `rockchip-0040-FROMGIT-6.20-drm-sun4i-hdmi_enc-implement-clear_info.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0041-FROMGIT-6.20-drm-connector-make-clear_infoframe-call.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0042-FROMGIT-6.20-drm-bridge-refactor-HDMI-InfoFrame-call.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0043-FROMGIT-6.20-drm-display-hdmi_state_helper-split-Inf.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0046-FROMGIT-6.20-drm-display-bridge_connector-dynamicall.patch` | in 7.3 already                                                            |
| `rockchip-0048-FROMGIT-6.20-drm-rockchip-dw_hdmi_qp-Fix-RK3576-HPD-.patch` | in 7.3 already                                                            |
| `rockchip-0059-FROMGIT-6.20-PCI-dw-rockchip-Disable-BAR-0-and-BAR-1.patch` | upstream moved on                                                         |
| `rockchip-0062-FROMLIST-v12-dt-bindings-vendor-prefixes-Add-Verisil.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0064-FROMLIST-v12-iommu-Add-verisilicon-IOMMU-driver.patch`      | in 7.3 already, its subject in mainline                                   |
| `rockchip-0067-FROMLIST-v12-arm64-defconfig-enable-Verisilicon-IOMM.patch` | upstream moved on                                                         |
| `rockchip-0079-FROMLIST-v5-phy-rockchip-samsung-hdptx-Consistently-.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0080-FROMLIST-v5-phy-rockchip-samsung-hdptx-Enable-lane-o.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0082-FROMLIST-v5-phy-rockchip-samsung-hdptx-Compute-clk-r.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0083-FROMLIST-v5-phy-rockchip-samsung-hdptx-Drop-hw_rate-.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0084-FROMLIST-v5-phy-rockchip-samsung-hdptx-Switch-to-dri.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0085-FROMLIST-v5-phy-rockchip-samsung-hdptx-Extend-rk_hdp.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0086-FROMLIST-v5-phy-rockchip-samsung-hdptx-Add-HDMI-2.1-.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0087-FROMLIST-v7-drm-Add-new-general-DRM-property-color-f.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0089-FROMLIST-v7-drm-bridge-Act-on-the-DRM-color-format-p.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0090-FROMLIST-v7-drm-display-hdmi-state-helper-Act-on-col.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0091-FROMLIST-v7-drm-display-hdmi-state-helper-Try-subsam.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0095-FROMLIST-v7-drm-rockchip-vop2-Recognise-10-12-bit-YU.patch` | collides with ours: `drivers/gpu/drm/rockchip/rockchip_drm_vop2.c`        |
| `rockchip-0097-FROMLIST-v7-drm-bridge-dw-hdmi-qp-Implement-atomic_g.patch` | upstream moved on                                                         |
| `rockchip-0098-FROMLIST-v7-drm-rockchip-dw_hdmi_qp-Implement-color-.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0103-FROMLIST-v7-drm-Add-CRTC-background-color-property.patch`   | in 7.3 already, merged in a later form                                    |
| `rockchip-0105-FROMLIST-v7-drm-rockchip-vop2-Support-setting-custom.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0111-FROMLIST-v3-drm-bridge-connector-Switch-to-using-det.patch` | upstream moved on                                                         |
| `rockchip-0112-FROMLIST-v3-drm-bridge-dw-hdmi-qp-Add-high-TMDS-cloc.patch` | upstream moved on                                                         |
| `rockchip-0113-FROMLIST-v3-drm-rockchip-dw_hdmi_qp-Do-not-send-HPD-.patch` | upstream moved on                                                         |
| `rockchip-0115-FROMLIST-v1-drm-bridge-dw-hdmi-qp-fix-multi-channel-.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0116-FROMLIST-v1-pmdomain-rockchip-quiet-regulator-error-.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0119-FROMLIST-v3-soc-rockchip-grf-Support-multiple-grf-to.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0132-FROMLIST-v7-arm64-dts-rockchip-Sort-nodes-properties.patch` | upstream moved on                                                         |
| `rockchip-0141-FROMLIST-v2-PCI-dwc-Make-Link-Up-IRQ-logic-handle-al.patch` | upstream moved on                                                         |
| `rockchip-0145-FROMLIST-v1-phy-rockchip-snps-pcie3-Add-phy_calibrat.patch` | upstream moved on                                                         |
| `rockchip-0146-FROMLIST-v1-phy-rockchip-snps-pcie3-Increase-sram-in.patch` | upstream moved on                                                         |
| `rockchip-0148-FROMLIST-v1-phy-rockchip-snps-pcie3-Only-check-PHY1-.patch` | upstream moved on                                                         |
| `rockchip-0151-FROMLIST-v2-ASoC-rockchip-spdif-Move-DT-compatible-t.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0152-FROMLIST-v2-ASoC-rockchip-spdif-Fully-convert-to-dev.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0153-FROMLIST-v2-ASoC-rockchip-spdif-Use-dev_err_probe.patch`    | in 7.3 already, merged in a later form                                    |
| `rockchip-0155-FROMLIST-v2-ASoC-rockchip-spdif-Swap-PCM-and-DAI-com.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0156-FROMLIST-v2-ASoC-rockchip-spdif-Add-support-for-set-.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0157-FROMLIST-v2-ASoC-rockchip-spdif-Add-support-for-form.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0158-FROMLIST-v2-ASoC-rockchip-spdif-Fill-IEC958-CS-info-.patch` | in 7.3 already, merged in a later form                                    |
| `rockchip-0160-FROMLIST-v1-media-rkvdec-vp9-Fix-probs-struct-alignm.patch` | collides with ours: `drivers/media/platform/rockchip/rkvdec/rkvdec-vp9.c` |
| `rockchip-0162-FROMLIST-v1-media-rkvdec-reduce-excessive-stack-usag.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0167-FROMLIST-v1-drm-rockchip-dw_dp-Simplify-error-handli.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0169-FROMLIST-v1-drm-rockchip-dw_hdmi_qp-Switch-to-drmm_e.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0170-FROMLIST-v1-drm-rockchip-vop2-Use-drm_err_ratelimite.patch` | in 7.3 already, its subject in mainline                                   |
| `rockchip-0178-WIP-media-rkvdec-Add-VP9-support-for-the-VDPU381-var.patch` | collides with ours: `drivers/media/platform/rockchip/rkvdec/Makefile`     |
| `rockchip-0180-WIP-media-rkvdec-Add-VP9-Profile2-support-for-VDPU34.patch` | collides with ours: `drivers/media/platform/rockchip/rkvdec/rkvdec.c`     |
| `rockchip-0182-WIP-YUV420-drm-display-hdmi_state_helper-Allow-fallb.patch` | upstream moved on                                                         |
| `rockchip-0184-WIP-YUV-drm-bridge-dw-hdmi-qp-Improve-debug-message-.patch` | upstream moved on                                                         |
