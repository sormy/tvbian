# Adoption: other distributions' patches, every family

A selected theme (`AGENTS.md`): every item of adopting Armbian's, LibreELEC's, CoreELEC's and
ophub's kernel patches lives here, not on its family's page. Ranked as everywhere.

## Low

- [ ] **Every kernel retested on every board of its family, once adoption is done** (owner's call,
      2026-12-18): the last step of this page, after the conflicts, the build failures, the 6.x
      backports and the TM16xx switch. Each kernel by `kexec_once.py` on each of its family's boxes,
      its bring-up checks and suites, and every number set against its last run.

- [ ] **LibreELEC's `amvdec`, evaluated beside `meson-codecs`** (owner's call, 2026-12-18): build
      LibreELEC's new Amlogic decoder driver (~16 patches) beside ours on `meson64-next`, run the VA
      suite on the M20 against each, and compare what decodes, its pictures and its rates; the owner
      decides from that. Not posted upstream, so either way the evidence decides.
- [ ] **TM16xx by the upstream-posted driver, every kernel** (owner's call, 2026-12-18): adopt
      LibreELEC's `FROMLIST(v6)` auxdisplay TM16xx driver (4 patches) on every kernel and retire our
      out-of-tree `tvb-tm16xx`: each board's tree moved to its binding, and `tvb-front-panel` to its
      interfaces, each panel checked on its box. State (2026-12-18): 7.3 builds the posted series as
      it stands; 6.18 takes mainline's 7 `linedisp` commits (6.19's attribute attachment, two later
      fixes) before it, all applying clean; Rockchip's 6.1 and 6.12 miss more of `linedisp`'s
      history, so each takes one backport patch of Lessard's `tm16xx-display` at our pin (driver,
      7.3's `line-display`, `tm16xx_compat.h`), the same code `tvb-tm16xx` builds there today. It
      lands in one set with `tvb-tm16xx` as a `Transitional` module (tvb-build's, 0788a284) and
      Armbian's older in-tree copy in `next2` declined; my diff of the series and fragment lines
      waits outside the tree. Panel checked on the HK1 alone, fd650 digits.

- [ ] **Amlogic's 55 swept patches that conflict on 7.3, ported to meson64-next**: none is in
      mainline by subject (2026-12-18), so each is read beside ours. Two need the owner's call
      first, decided 2026-12-18 (below). Then: the dw-hdmi hotplug rework (`FROMLIST`, IRQ halves
      merged, a scheduled HPD worker) beside the M20's phantom hotplug (`h96max-m20.md`); Armbian's
      staging-decoder fixes (9) beside `meson-codecs`; the AIU, AUDIN and S/PDIF audio work (~7)
      beside our IEC958 patches; rtw88 SDIO (6), retried in order; socinfo and board trees (~7).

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

- [ ] **Rockchip's 34 swept patches that conflict on 7.3, ported to next2**: 20 touch a file our
      series changes and 14 need rebasing where upstream changed under them. Of the 109, 11 are
      adopted and 64 in 7.3 already: 42 found by their subjects in mainline's 6.18..7.3.9 history
      (2026-12-18, exact matches only), the rest by reading 7.3. LibreELEC's HDPTX PHY HDMI 2.1
      (FRL) series and its S/PDIF series are in 7.3 already in a later form (2026-12-18: 7.3.9's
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
