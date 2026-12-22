# Adoption: other distributions' patches, every family

A selected theme (`AGENTS.md`): every item of adopting Armbian's, LibreELEC's, CoreELEC's and
ophub's kernel patches lives here, not on its family's page. Ranked as everywhere.

Resumed 2026-12-22 (owner's call), after the release.

Where it stands, 2026-12-19:

| Family    | Conflicts left | Fail to build | Done                                                          |
| --------- | -------------- | ------------- | ------------------------------------------------------------- |
| Rockchip  | 17 of 34       | 36            | 16 adopted (2 since upstream in 7.3.10), 1 in our tree        |
| Amlogic   | 17 of 55       | 11            | 7 adapted, 30 declined or parked, the 4 TM16xx ours as posted |
| Allwinner | 80             | 136           | not started                                                   |

The 6.18 backports of the imports are not started. The regression on 7.3.9 (M20, H313, R69-1) found
two regressions, both traced: LibreELEC's `0137` (declined) and FFmpeg's deinterlace abort
(`video.md`). next2 does not build on 7.3.10 yet; `meson64-next` and `sunxi64-next` do.

## Low

- [ ] **Rockchip's 55 patches new in the 2026-12-22 sweep, on next2**: `patch-sweep check` on 7.3.10
      with next2's committed series (`build/patch-sweep/check-rockchip-7.3+6.18.tsv`): 19 apply (the
      RK3528 USB controller and PHY nodes, the RK3568 IOMMU and rocket NPU tables below 4 GiB,
      `gpio: rockchip` input direction on IRQ request, rkvdec's VDPU346 and RK3288 variants, boards
      we have no box for), 27 conflict (our own RK3528 thermal driver, dw_mmc v2 tuning, PWMv4 and
      mfpwm, rkvdec's HEVC v3, five Armbian `update to v6.18.x` bumps to decline), 8 upstream. Next:
      adopt the 19, build next2, kexec it on the HK1; then the 27.

- [ ] **ophub's two Rockchip vendor trees, first swept 2026-12-22**: 1,338 commits on
      `rockchip-linux/kernel` `develop-6.1` and `develop-6.12`, the base our vendor kernels build
      from. The USB Wi-Fi and Bluetooth dongle drivers wait (owner's call). Of 92 on core platform
      paths, take first: `mmc: dw_mmc-rockchip: add rk3528 compatible and fix f_min` (375 kHz ID
      clock, its own match entry, clock phases set at init) and the 14 `video: rockchip: mpp`
      memory-safety fixes (OOB, use-after-free, double free). Dry-run on our patched sources
      (2026-12-22): 8 MPP fixes apply on each of 6.1 and 6.12 (`mpp_check_req` OOB, `RESET_SESSION`
      use-after-free, fd type confusion, iep2 and rkvdec OOBs, overflows), and the `dw_mmc` patch on
      6.1; 6 (6.1) and 5 (6.12) more conflict, likely needing the first ones applied in order; 8 and
      5 are already in Rockchip's `develop`. Blast radius: the MPP fixes reach every Rockchip box's
      hardware video on both shipped vendor kernels, a media fix: test the video and VA suites on
      one RK3528 box per kernel. The `dw_mmc` patch reaches the RK3528's SD slot and SDIO Wi-Fi (the
      eMMC is SDHCI): test SD and Wi-Fi, cold and warm boots, on each RK3528 board kind on 6.1, then
      the 3518 with `sd-uhs-*` kept. Applied in ophub's order on copies of our sources: 6.1 takes 14
      with 2 conflicts, 6.12 takes 13 with 1. Next: export those into
      `patches/linux-vendor-rockchip/`, add them to both series, port the 3 conflicts, build, and
      test as above.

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

- [ ] **The 36 swept Rockchip patches that fail to build on 7.3, ported to next2**: Armbian's and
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
| `rk3576-pwm-v5-with-fix-for-v7.2.patch`                                    | no longer applies once others are dropped                       |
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
