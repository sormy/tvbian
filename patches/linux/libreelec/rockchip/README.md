# LibreELEC's Rockchip patches

Imported unchanged from LibreELEC's `packages/linux/patches/rockchip` by `src/patch-sweep`, applied
after our own in `rk35xx-next2`. They cover the whole family, boards and SoCs we have no box for
included.

Status: LibreELEC's marker: FROMGIT is queued upstream, FROMLIST posted, LOCAL and WIP downstream.

| Patch                                                                      | Status        | Subject                                                                                    |
| -------------------------------------------------------------------------- | ------------- | ------------------------------------------------------------------------------------------ |
| `rockchip-0003-LOCAL-drm-rockchip-vop2-rk3588-change-Esmart-Cluster.patch` | LOCAL         | drm/rockchip: vop2: rk3588: change Esmart/Cluster ordering                                 |
| `rockchip-0004-LOCAL-drm-rockchip-vop2-rk3568-change-Esmart-Cluster.patch` | LOCAL         | drm/rockchip: vop2: rk3568: change Esmart/Cluster/Smart ordering                           |
| `rockchip-0035-FROMGIT-6.20-dt-bindings-display-rockchip-Add-no-hpd.patch` | FROMGIT(6.20) | dt-bindings: display: rockchip: Add no-hpd for dw-hdmi-qp controller                       |
| `rockchip-0070-FROMLIST-v1-arm64-dts-rockchip-use-MAC-TX-delay-for-.patch` | FROMLIST(v1)  | arm64: dts: rockchip: use MAC TX delay for ROCK 4D                                         |
| `rockchip-0071-FROMLIST-v2-arm64-dts-rockchip-Fix-sound-output-from.patch` | FROMLIST(v2)  | arm64: dts: rockchip: Fix sound output from the audio jack on OrangePI5 Plus               |
| `rockchip-0093-FROMLIST-v7-drm-rockchip-vop2-Fix-YUV444-output.patch`      | FROMLIST(v7)  | drm/rockchip: vop2: Fix YUV444 output                                                      |
| `rockchip-0099-FROMLIST-v7-drm-rockchip-dw_hdmi_qp-Set-supported_fo.patch` | FROMLIST(v7)  | drm/rockchip: dw_hdmi_qp: Set supported_formats platdata                                   |
| `rockchip-0106-FROMLIST-v1-drm-rockchip-vop-avoid-overflow-of-clock.patch` | FROMLIST(v1)  | drm/rockchip: vop: avoid overflow of clock rate in vop_crtc_mode_fixup()                   |
| `rockchip-0107-FROMLIST-v1-drm-rockchip-vop-avoid-overflow-of-clock.patch` | FROMLIST(v1)  | drm/rockchip: vop: avoid overflow of clock rate in vop_crtc_atomic_enable()                |
| `rockchip-0108-FROMLIST-v1-drm-rockchip-dw_hdmi-avoid-overflow-of-c.patch` | FROMLIST(v1)  | drm/rockchip: dw_hdmi: avoid overflow of clock rate in dw_hdmi_rockchip_encoder_mode_set() |
| `rockchip-0110-FROMLIST-v3-drm-bridge-Add-detect_ctx-hook-and-drm_b.patch` | FROMLIST(v3)  | drm/bridge: Add ->detect_ctx hook and drm_bridge_detect_ctx()                              |
| `rockchip-0114-FROMLIST-v1-drm-rockchip-gem-Fix-memory-leak-when-dr.patch` | FROMLIST(v1)  | drm/rockchip: gem: Fix memory leak when drm object init failed                             |
| `rockchip-0121-FROMLIST-v2-arm64-dts-rockchip-Fix-USB-Type-C-host-m.patch` | FROMLIST(v2)  | arm64: dts: rockchip: Fix USB Type-C host mode for Radxa ROCK 5 ITX                        |
| `rockchip-0122-FROMLIST-v1-arm64-dts-rockchip-Fix-audio-supply-for-.patch` | FROMLIST(v1)  | arm64: dts: rockchip: Fix audio-supply for ROCK Pi 4                                       |
| `rockchip-0123-FROMLIST-v7-arm64-dts-rockchip-Change-the-function-o.patch` | FROMLIST(v7)  | arm64: dts: rockchip: Change the function of the blue LED for Radxa ROCK 5C                |
| `rockchip-0124-FROMLIST-v7-arm64-dts-rockchip-Use-a-longer-PWM-peri.patch` | FROMLIST(v7)  | arm64: dts: rockchip: Use a longer PWM period for the fan on Radxa ROCK 5C                 |
| `rockchip-0126-FROMLIST-v7-arm64-dts-rockchip-Fix-pmic-properties-f.patch` | FROMLIST(v7)  | arm64: dts: rockchip: Fix pmic properties for Radxa ROCK 5C                                |
| `rockchip-0127-FROMLIST-v7-arm64-dts-rockchip-Add-missing-propertie.patch` | FROMLIST(v7)  | arm64: dts: rockchip: Add missing properties for sdhci for Radxa ROCK 5C                   |
| `rockchip-0128-FROMLIST-v7-arm64-dts-rockchip-Add-pinctrl-names-for.patch` | FROMLIST(v7)  | arm64: dts: rockchip: Add pinctrl-names for uart2 for Radxa ROCK 5C                        |
| `rockchip-0130-FROMLIST-v7-arm64-dts-rockchip-Fix-vcc_3v3_s0-vin-su.patch` | FROMLIST(v7)  | arm64: dts: rockchip: Fix vcc_3v3_s0 vin-supply for Radxa ROCK 5C                          |
| `rockchip-0131-FROMLIST-v7-arm64-dts-rockchip-Trivial-changes-for-R.patch` | FROMLIST(v7)  | arm64: dts: rockchip: Trivial changes for Radxa ROCK 5C                                    |
| `rockchip-0136-FROMLIST-v1-arm64-dts-rockchip-Change-gmac-phy-mode-.patch` | FROMLIST(v1)  | arm64: dts: rockchip: Change gmac phy-mode to rgmii-id for roc-rk3576-pc                   |
| `rockchip-0142-FROMLIST-v7-PCI-Configure-Root-Port-MPS-during-host-.patch` | FROMLIST(v7)  | PCI: Configure Root Port MPS during host probing                                           |
| `rockchip-0144-FROMLIST-v1-PCI-dw-rockchip-Add-phy_calibrate-to-che.patch` | FROMLIST(v1)  | PCI: dw-rockchip: Add phy_calibrate() to check PHY lock status                             |
| `rockchip-0147-FROMLIST-v1-phy-rockchip-snps-pcie3-Check-more-sram-.patch` | FROMLIST(v1)  | phy: rockchip-snps-pcie3: Check more sram init status for RK3588                           |
| `rockchip-0171-WIP-KWIBOO-media-cec-adap-add-debounce-support-when-.patch` | WIP-KWIBOO    | media: cec-adap: add debounce support when setting an invalid phys addr                    |
| `rockchip-0173-WIP-SREICHEL-arm64-dts-rockchip-add-missing-UFS-regu.patch` | WIP-SREICHEL  | arm64: dts: rockchip: add missing UFS regulators                                           |
| `rockchip-0174-WIP-ARMBIAN-arm64-dts-rockchip-add-pcie-wifi-support.patch` | WIP-ARMBIAN   | arm64: dts: rockchip: add pcie wifi support to OrangePi-5b                                 |
| `rockchip-0175-FROMLIST-v3-media-dt-bindings-rockchip-Add-RK3568-Vi.patch` | FROMLIST(v3)  | media: dt-bindings: rockchip: Add RK3568 Video Decoder bindings                            |
| `rockchip-0177-FROMLIST-v3-arm64-dts-rockchip-Add-the-vdpu346-Video.patch` | FROMLIST(v3)  | arm64: dts: rockchip: Add the vdpu346 Video Decoders on RK356X                             |
| `rockchip-0181-WIP-YUV420-drm-rockchip-dw_hdmi_qp-Enable-YUV420-out.patch` | WIP-YUV420    | drm/rockchip: dw_hdmi_qp: Enable YUV420 output format                                      |
| `rockchip-0183-WIP-YUV-drm-rockchip-dw_hdmi_qp-Handle-missing-YUV42.patch` | WIP-YUV       | drm/rockchip: dw_hdmi_qp: Handle missing YUV422 bus format                                 |
| `rockchip-0185-WIP-HDR-drm-rockchip_vop2-add-RK3588-plane-color-enc.patch` | WIP-HDR       | drm/rockchip_vop2: add RK3588 plane color encoding and range properties                    |
| `rockchip-0186-WIP-HDR-drm-rockchip_vop2-add-RK3576-plane-color-enc.patch` | WIP-HDR       | drm/rockchip_vop2: add RK3576 plane color encoding and range properties                    |
