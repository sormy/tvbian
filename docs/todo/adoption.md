# Adoption: other distributions' patches, every family

A selected theme (`AGENTS.md`): every item of adopting Armbian's, LibreELEC's, CoreELEC's and
ophub's kernel patches lives here, not on its family's page. Ranked as everywhere.

Resumed 2026-12-22 (owner's call), after the release.

Where it stands, 2026-12-19:

| Family    | Conflicts left | Fail to build | Done                                                                              |
| --------- | -------------- | ------------- | --------------------------------------------------------------------------------- |
| Rockchip  | 17 of 34       | 35            | 16 adopted (2 since upstream in 7.3.10), 1 in our tree; PWM v5 carried 2026-12-22 |
| Amlogic   | 17 of 55       | 11            | 7 adapted, 30 declined or parked, the 4 TM16xx ours as posted                     |
| Allwinner | 80             | 136           | not started                                                                       |

The 6.18 backports of the imports are not started. The regression on 7.3.9 (M20, H313, R69-1) found
two regressions, both traced: LibreELEC's `0137` (declined) and FFmpeg's deinterlace abort
(`video.md`). next2 does not build on 7.3.10 yet; `meson64-next` and `sunxi64-next` do.

## Low

- [ ] **Armbian's RK3576 NPU v18 and power-domain v17, in place of next2's v14**: Armbian's 7.3 line
      replaced `rk3576-npu-v14` with `rk3576-npu-v18`, `rk3576-pmdomain-v17` and the node patch
      `rk3576-npu-15`. On next2's tree (2026-12-22) our adapted v14 does not reverse cleanly and v18
      rejects in `rocket_core.c`, `rocket_drv.c`, `pm-domains.c` and the IOMMU binding: a port onto
      7.3.10's `rocket`, beside the `rocket-rk356x` chain's.
- [ ] **`patch-sweep check` takes a newer version of a multi-mail patch for the one we carry**: it
      matches a patch by its first subject, and `rk3576-npu-v18` opens with the same mail as our
      v14, so it was never compared. Compare every mail's subject, or the patch's body.

- [ ] **ophub's two Rockchip vendor trees, first swept 2026-12-22**: 1,338 commits on
      `rockchip-linux/kernel` `develop-6.1` and `develop-6.12`, the base our vendor kernels build
      from. The USB Wi-Fi and Bluetooth dongle drivers wait (owner's call). Adopted: 19 MPP fixes on
      both kernels and the RK3528 `dw_mmc` patch on 6.1 (`patches/linux-vendor-rockchip/ophub/`); 13
      more are in `develop` already, and so is `rkvenc2: Fix u32 overflow` in another form. All 92
      commits on core platform paths are read. Of the five read closer, four are in `develop`
      already (the `sdhci-of-dwcmshc` clock guard, S/PDIF `maxburst` 4, the `phy-rockchip-inno-usb2`
      sync, the 2101010 cluster formats); the fifth, 6.12's fbdev as a `drm_client` with a hotplug
      callback, is adopted.

- [ ] **`tvb-tm16xx`'s stub recipe kept while an upgrade from before it is supported**: a box on a
      release before 6.1.172-12 still has the real `tvb-tm16xx-modules`, pinned to its kernel; the
      empty stub of the same name is what lets `apt upgrade` move its kernel on. Deleting it holds
      such a box's kernel back. A stub stays at least six months after the release that ships it:
      this one from 2026-12-21, so not before 2027-06-21.

- [ ] **next2 on 7.3.10**: kernel.org's stable branch moved to 7.3.10 (2026-12-19); `meson64-next`
      and `sunxi64-next` build on it, three of ours and one of LibreELEC's now upstream. next2's
      RK3576 power-domain fixes are upstream too and `v9-06` (PCIe) is adapted; `7.3/rk3576-npu-v14`
      is rebased mail by mail, its first four mails upstream; `rk3588-npu-dvfs-v2` and the
      `rocket-rk356x` chain (12) are out of next2's series until ported onto 7.3.10's `rocket`
      (their files kept): `-01`, `-03`, `-04` and the DVFS patch fail there, and the rest build on
      `-01`.

- [ ] **Every kernel retested on every board of its family, once adoption is done** (owner's call,
      2026-12-18): the last step of this page, after the conflicts, the build failures, the 6.x
      backports and the TM16xx switch. Each kernel by `kexec_once.py` on each of its family's boxes,
      its bring-up checks and suites, and every number set against its last run.

- [ ] **Amlogic's 17 swept patches that conflict on 7.3, ported to meson64-next**: of the 55, the
      four TM16xx are ours as posted, 13 of LibreELEC's `amvdec` stack wait on its Low item and
      Armbian's 9 staging-decoder fixes are superseded by `meson-codecs` (`declined.toml`), and 7
      are in meson64-next, adapted where only their added lines' place had moved (2026-12-19); none
      of the 55 is in mainline by subject (2026-12-18), so each is read beside ours. Two need the
      owner's call first, decided 2026-12-18 (below). The dw-hdmi HPD rework (`0064`, `0068`,
      `0075`, `0076`) is declined: ported, it made the M20's boot flap worse. Left: the AIU, AUDIN
      and S/PDIF audio work (~7) beside our IEC958 patches; rtw88 SDIO (6), retried in order;
      socinfo and board trees (~7).

- [ ] **The mainline kernels carry every patch the other trees have for their family** (Armbian,
      LibreELEC, CoreELEC, ophub); Armbian first: every patch in its `patch/kernel/archive/`
      `rockchip64`, `meson64` and `sunxi` lines that our `rk35xx-next2`, `meson64(-next)` and
      `sunxi64(-next)` lack, SoCs and boards included (2026-12-17: about 225 Rockchip, 53 Amlogic
      and 490 Allwinner arm64 patches by subject), each backported to the 6.x line, or its reason
      here. The bug fixes among them first, then SoC support, then boards. On 7.3 (2026-12-18),
      unchanged, under `patches/linux/armbian/<family>/` and `libreelec/<family>/`: Rockchip's 270
      in `rk35xx-next2`, Amlogic's 199 in `meson64-next`, Allwinner's 451 in `sunxi64-next`; those
      that fail to build are each family's todo page's. Left: those that conflict (Rockchip's 109,
      Rocket's NPU among them; Amlogic's 55; Allwinner's 81), then the 6.x backports.

- [ ] **`patch-sweep` does the whole adoption, not just `check`**: since 2026-12-18 its `report`
      marks a patch mainline has merged (by subject) `upstream` and one `patches/declined.toml`
      names `declined`, and never offers either; today pruning a family's applying patches to a set
      that builds, and sorting its conflicts, ran from helpers outside the repo
      (`build/patch-sweep/prune.py`, `classify.py`, `upstream-check.sh`). Move them into
      `src/patch-sweep` as commands, with tests, and their lessons into its README: a dry run
      misjudges a patch that edits one file twice, so apply for real and reset; a patch that fails
      only because an earlier one did looks like a conflict, so retry it after; the build volume's
      `linux` trees can lag the series, so check against a tree made from today's. Also read each
      source's `dts-directories` from its `0000.patching_config.yaml` in place of the hard-coded
      `dt_64`.

- [ ] **What the imports fix, measured**: for each open Amlogic, Allwinner and Rockchip todo, the
      imported patches that touch its code, then its own probe before and after on the same box.
      None measured yet (2026-12-18).

- [ ] **Rockchip's 17 swept patches that conflict on 7.3, ported to next2 by hand**: of the 34 open,
      16 are in next2 since 2026-12-19, 13 of them adapted where only their added lines' place had
      moved, and `0059` (PCI BARs) is in our tree. Left, each changing lines our tree has otherwise:
      `rk3562-0030` (rkvdec VDPU382, our `rkvdec_device_run()` reworked), the dw-hdmi-qp postings
      `0111`–`0113`, `0182`, `0184`, PCIe `0141`, `0145`, `0146`, `0148`, rkvdec VP9 `0160`, `0178`,
      `0180`, the RK3576/RK3562 sdhci DLL `0013`, `0014`, RGA2e `0032` and `media-0003`. Of the 109,
      11 are adopted and 64 in 7.3 already: 42 found by their subjects in mainline's 6.18..7.3.9
      history (2026-12-18, exact matches only), the rest by reading 7.3. LibreELEC's HDPTX PHY HDMI
      2.1 (FRL) series and its S/PDIF series are in 7.3 already in a later form (2026-12-18: 7.3.9's
      `phy-rockchip-samsung-hdptx.c` has FRL and no `hw_rate`; its `rockchip_spdif.c` has
      `dev_err_probe`, `S32_LE`, IEC958 status and `set_sysclk`). "Touches ours" says nothing of
      purpose: read each beside ours. Of those read (2026-12-18): LibreELEC's colour-format and
      background-colour postings (`0087`, `0103`, `0105`) are in 7.3 already in a later form, found
      by reading 7.3, where the reverse check misses a patch changed in review; Armbian's
      `general-pmdomain-rockchip-put-only-the-     clocks-that-were-got` fixes the bug ours
      (`pmdomain-clear-failed-clock`) does and also quiets the deferred-probe error the HK1 logs
      each boot, which now replaces ours in `next2`; LibreELEC's RK3576 gamma LUT port select
      (`rk3576-0010`) and ours (`drm-rockchip-vop2-lut-port-sel-fields`) fix different faults on one
      line and are merged in `next2`, its masked write on the RK3576 after ours; `general-dw-wdt-3`,
      skipped on 6.x for its helper, is in `next2` with Armbian's 7.3 `-6`. A patch that fails only
      because an earlier one did shows as moved: retry it after that one. Listed in
      `patches/linux/armbian/rockchip/README.md` and `libreelec/rockchip/`'s.

- [ ] **Armbian's 36 Allwinner patches new in the 2026-12-22 sweep, the rest of them**:
      `patch-sweep check` on sunxi64-next (`build/patch-sweep/check-allwinner-7.3.tsv`): 18 adopted,
      3 declined (32-bit board trees). Left: 12 conflict, and
      `tcon-top: keep the port selection across system suspend`, which builds only on the
      conflicting `gate the display pipeline across system suspend`. Seven are fixes to Armbian's
      copy of the cedrus H.264 encoder: the VUI timing and the references out of the OUTPUT buffers
      are ours already (0080, 0082); the A10/A20 variant, the H3 enable, the A10/A20 VE-window
      refusal (decoders and encoder) and the restart after a failed job need porting onto ours, and
      the last could reach the H313's encoder. The others: sun8i thermal's shared reset and two-cell
      calibration, sun4i DRM's suspend gating and async flips, `sun4i-usb` VBUS after unbind. Also
      the two Anbernic RG40XX V board trees, `dt_64` files that need a patch adding the file and its
      Makefile line.

- [ ] **The 35 swept Rockchip patches that fail to build on 7.3, ported to next2**: Armbian's and
      LibreELEC's patches that apply to 7.3.9 but break its build. Each is ported or its line below
      says why not. The RK3568's VDPU346 decoder (LibreELEC `rockchip-0176`, posted upstream) needs
      today's `rkvdec.c`; the RK3562 series lacks an early dependency.

- [ ] **The 11 swept Amlogic patches that fail to build on 7.3, ported to meson64-next**: Armbian's
      and LibreELEC's patches that apply to 7.3.9 but break its build. Each is ported or its line
      below says why not. Most are LibreELEC's HDMI deep colour and 8-channel S/PDIF work; why each
      fails is not yet read.

- [ ] **The 136 swept Allwinner patches that fail to build on 7.3, ported to sunxi64-next**:
      Armbian's and LibreELEC's patches that apply to 7.3.9 but break its build, listed with the
      failing file in `patches/linux/armbian/allwinner/README.md` and `libreelec/README.md`. Each is
      ported or its line there says why not.

## Appendix: swept Rockchip patches that fail to build on 7.3

`src/patch-sweep` `check` on 7.3.9 with our series, then pruned (2026-12-18): each line is the file
that failed once the patch was applied with the rest.

| Patch                                                                      | Fails in                                                        |
| -------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `rk3588-1301-drm-dw-hdmi-qp-HDMI-2.0-scrambling.patch`                     | no longer applies once others are dropped                       |
| `board-rk3328-roc-cc-dts-ram-profile.patch`                                | arch/arm64/boot/dts/rockchip/rk3328-dram-renegade-timing.dtsi   |
| `board-nanopi-r2s.patch`                                                   | arch/arm64/boot/dts/rockchip/rk3328-nanopi-r2.dtsi              |
| `board-nanopi-r2c-plus.patch`                                              | arch/arm64/boot/dts/rockchip/rk3328-nanopi-r2c-plus.dts         |
| `board-orangepi-r1-plus.patch`                                             | arch/arm64/boot/dts/rockchip/rk3328-orangepi-r1-plus.dtsi       |
| `board-rk3328-roc-pc-dts-ram-profile.patch`                                | arch/arm64/boot/dts/rockchip/rk3328-roc-pc-dram-timing.dtsi     |
| `board-rk3328-roc-pc.patch`                                                | arch/arm64/boot/dts/rockchip/rk3328-roc-pc.dts                  |
| `board-rockpi3-enable-dmc.patch`                                           | arch/arm64/boot/dts/rockchip/rk3328-rock-pi-e.dts               |
| `rk3562-0033-arm64-dts-add-RGA2e.patch`                                    | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `board-armsom-cm5-io-03-bluetooth.patch`                                   | arch/arm64/boot/dts/rockchip/rk3576-armsom-cm5.dtsi             |
| `board-lckfb-tspi-3m-01-onboard-hardware.patch`                            | arch/arm64/boot/dts/rockchip/rk3576-lckfb-tspi-3m.dts           |
| `rockchip-0187-WIP-HDR-gpu-hdmi-Always-install-colorspace-connector.patch` | drivers/gpu/drm/drm_connector.c                                 |
| `rockchip-0179-WIP-media-rkvdec-Add-VP9-support-for-the-VDPU346-var.patch` | drivers/media/platform/rockchip/rkvdec/rkvdec.c                 |
| `rockchip-0065-FROMLIST-v12-media-verisilicon-AV1-Restore-IOMMU-con.patch` | drivers/media/platform/verisilicon/rockchip_vpu981_hw_av1_dec.c |
| `rk3562-0005-net-stmmac-dwmac-rk-add-RK3562-GMAC-support.patch`            | drivers/net/ethernet/stmicro/stmmac/dwmac-rk.c                  |
| `rk3562-0019-thermal-rockchip-add-calibrated-TSADC-support.patch`          | drivers/thermal/rockchip_thermal.c                              |
| `rockchip-0088-FROMLIST-v7-drm-Add-enum-conversions-between-DRM_COL.patch` | include/drm/drm_connector.h                                     |
| `rk3328-roc-cc-add-missing-nodes.patch`                                    | arch/arm64/boot/dts/rockchip/rk3328-roc.dtsi                    |
| `rk3562-0031-arm64-dts-add-VDPU382-decoder.patch`                          | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `board-armsom-cm5-io-02-npu.patch`                                         | arch/arm64/boot/dts/rockchip/rk3576-armsom-cm5.dtsi             |
| `rockchip-0100-FROMLIST-v7-drm-connector-Register-color-format-prop.patch` | drivers/gpu/drm/drm_connector.c                                 |
| `rockchip-0176-FROMLIST-v3-media-rkvdec-Add-support-for-the-VDPU346.patch` | drivers/media/platform/rockchip/rkvdec/rkvdec.c                 |
| `rk3528-thermal.patch`                                                     | drivers/thermal/rockchip_thermal.c                              |
| `board-rk3328-roc-cc-dts-enable-dmc.patch`                                 | arch/arm64/boot/dts/rockchip/rk3328-roc.dtsi                    |
| `rk3562-0027-arm64-dts-add-JPEG-decoder.patch`                             | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rockchip-0029-FROMGIT-6.20-media-rkvdec-Disable-multicore-support.patch`  | drivers/media/platform/rockchip/rkvdec/rkvdec.c                 |
| `rk3562-0025-arm64-dts-add-DDR-memory-controller.patch`                    | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0023-arm64-dts-add-watchdog.patch`                                 | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0022-arm64-dts-add-DFI-monitoring.patch`                           | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0020-arm64-dts-rockchip-add-TSADC-and-thermal-zones.patch`         | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0017-arm64-dts-rockchip-mark-the-RK3562-GPU-power-domain-.patch`   | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0013-arm64-dts-rockchip-add-SAI-nodes-for-RK3562.patch`            | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0012-arm64-dts-rockchip-add-RK3562-display-nodes.patch`            | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0006-arm64-dts-rockchip-add-RK3562-GMAC-nodes.patch`               | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |
| `rk3562-0004-arm64-dts-rockchip-add-RK3562-CSU-node.patch`                 | arch/arm64/boot/dts/rockchip/rk3562.dtsi                        |

## Appendix: swept Amlogic patches that fail to build on 7.3

`src/patch-sweep` `check` on 7.3.9 with our series, then pruned (2026-12-18): each line is the file
that failed once the patch was applied with the rest.

| Patch                                                                     | Fails in                                                        |
| ------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `board-t95z-add-rc-remote-keymap.patch`                                   | no longer applies once others are dropped                       |
| `general-driver-tm16xx-v6.patch`                                          | no longer applies once others are dropped                       |
| `amlogic-0174-arm64-dts-meson-gx-carry-HDMI-audio-from-the-SPDIF-e.patch` | arch/arm64/boot/dts/amlogic/meson-gxbb-odroidc2-hifishield.dts  |
| `amlogic-0174-arm64-dts-meson-gx-carry-HDMI-audio-from-the-SPDIF-e.patch` | arch/arm64/boot/dts/amlogic/meson-gxbb-odroidc2-hifishield2.dts |
| `amlogic-0127-drm-meson-encoder_hdmi-offer-10-bit-deep-color-on-GX.patch` | drivers/gpu/drm/meson/meson_encoder_hdmi.c                      |
| `amlogic-0178-ASoC-meson-axg-spdifout-support-eight-channels.patch`       | sound/soc/meson/axg-spdifout.c                                  |
| `amlogic-0159-VSETTI-ASoC-meson-gx-add-gx_stream_prepare.patch`           | sound/soc/meson/gx-formatter.c                                  |
| `amlogic-0113-WIP-arm64-dts-amlogic-add-Odroid-C2-HiFi-Shield-boar.patch` | arch/arm64/boot/dts/amlogic/meson-gxbb-odroidc2-hifishield.dts  |
| `amlogic-0114-WIP-arm64-dts-amlogic-add-Odroid-C2-HiFi-Shield2-boa.patch` | arch/arm64/boot/dts/amlogic/meson-gxbb-odroidc2-hifishield2.dts |
| `amlogic-0126-drm-meson-encoder_hdmi-add-deep-color-output.patch`         | drivers/gpu/drm/meson/meson_encoder_hdmi.c                      |
| `amlogic-0071-FROMLIST-v1-drm-meson-encoder_hdmi-Report-ycbcr_420_.patch` | drivers/gpu/drm/meson/meson_encoder_hdmi.c                      |
| `amlogic-0070-FROMLIST-v1-drm-meson-encoder_hdmi-Use-bridge-connec.patch` | drivers/gpu/drm/meson/meson_encoder_hdmi.c                      |
