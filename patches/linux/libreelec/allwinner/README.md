# LibreELEC's Allwinner patches

Imported unchanged from LibreELEC's `projects/Allwinner/patches/linux` by `src/patch-sweep`, applied
after our own in `sunxi64-next`. They cover the family's arm64 SoCs and boards, ones we have no box
for included.

Status: LibreELEC's marker: FROMGIT is queued upstream, FROMLIST posted, LOCAL and WIP downstream;
the rest are LibreELEC's own.

| Patch                                                                            | Status | Subject                                                                |
| -------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------- |
| `0034-Input-axp20x-pek-support-the-AXP313A-power-key.patch`                      |        | Input: axp20x-pek: support the AXP313A power key                       |
| `0273-drm-edid-Keep-the-HDMI-1.4-maximum-TMDS-clock.patch`                       |        | drm/edid: Keep the HDMI 1.4 maximum TMDS clock                         |
| `0278-clk-sunxi-ng-h6-Round-video-clocks-to-the-closest-rate.patch`              |        | clk: sunxi-ng: h6: Round video clocks to the closest rate              |
| `0281-drm-bridge-dw-hdmi-Optionally-prefer-deep-color-RGB.patch`                 |        | drm/bridge: dw-hdmi: Optionally prefer deep color RGB                  |
| `0285-drm-bridge-dw-hdmi-Prefer-10-bit-YUV-4-2-2-over-4-2-0.patch`               |        | drm/bridge: dw-hdmi: Prefer 10-bit YUV 4:2:2 over 4:2:0                |
| `0288-drm-bridge-dw-hdmi-Decimate-chroma-without-filtering.patch`                |        | drm/bridge: dw-hdmi: Decimate chroma without filtering                 |
| `0290-drm-sun4i-mixer-Run-the-H6-display-engine-at-696-MHz.patch`                |        | drm/sun4i: mixer: Run the H6 display engine at 696 MHz                 |
| `0291-drm-bridge-dw-hdmi-Signal-Default_Phase-only-for-aligned-timings.patch`    |        | drm/bridge: dw-hdmi: Signal Default_Phase only for aligned timings     |
| `0292-drm-bridge-dw-hdmi-scale-CSC-offsets-to-the-output-c.patch`                |        | drm/bridge: dw-hdmi: scale CSC offsets to the output color depth       |
| `0293-drm-edid-Fix-sync-polarity-of-DMT-1920x1080-60Hz.patch`                    |        | drm/edid: Fix sync polarity of DMT 1920x1080@60Hz                      |
| `0427-media-sun8i-di-Don-t-sleep-while-waiting-for-coefficient-access.patch`     |        | media: sun8i-di: Don't sleep while waiting for coefficient access      |
| `0430-media-Documentation-biblio-add-SMPTE-421M-VC-1.patch`                      |        | media: Documentation: biblio: add SMPTE 421M (VC-1)                    |
| `0522-ASoC-hdmi-codec-Notify-ELD-control-changes.patch`                          |        | ASoC: hdmi-codec: Notify ELD control changes                           |
| `0621-clk-sunxi-ng-h6-Keep-both-parents-running-while-switching-VP9-clock.patch` |        | clk: sunxi-ng: h6: Keep both parents running while switching VP9 clock |

## Not taken

| Patch                                                             | Why                                                   |
| ----------------------------------------------------------------- | ----------------------------------------------------- |
| `0035-ARM-dts-sun8i-r40-bananapi-m2-ultra-limit-eMMC-clock.patch` | 32-bit arch/arm only: nothing our arm64 kernel builds |

## Fails to build on 7.3

`src/patch-sweep` `check` on 7.3.9 with our series as it stood before 2026-12-18's additions, then
pruned: the file that failed once the patch was applied with the rest. A todo in
`docs/todo/allwinner.md`.

| Patch                                                               | Fails in                                                         |
| ------------------------------------------------------------------- | ---------------------------------------------------------------- |
| `0725-arm64-dts-allwinner-h616-Add-CPU-cooling-map.patch`           | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                   |
| `0726-arm64-dts-allwinner-orangepi-zero2w-Enable-HDMI.patch`        | arch/arm64/boot/dts/allwinner/sun50i-h618-orangepi-zero2w.dts    |
| `0727-arm64-dts-allwinner-yuzukihd-chameleon-Enable-the-GPU.patch`  | arch/arm64/boot/dts/allwinner/sun50i-h618-yuzukihd-chameleon.dts |
| `0277-clk-sunxi-ng-h3-Round-video-clocks-to-the-closest-rate.patch` | drivers/clk/sunxi-ng/ccu-sun8i-h3.c                              |
