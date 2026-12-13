# SWT6621S worklog

## 2026-11-15 — first mainline build and translation

- The vendor Seekwave driver fails on 7.3: removed OF integer-GPIO lookup, unquoted namespace,
  `strncpy`, changed cfg80211 callbacks, wakeup-source and timer APIs, vendor `rfkill-wlan.h`.
- A separate `swt6621s-mainline` module variant; the vendor variant unchanged.
- GPIO consumers use descriptors and raw levels; numeric GPIO/debug overrides are refused.
- GPIO3_B2 belongs to MMC reset; the vendor driver accesses it without ownership after its GPIO
  request fails. The mainline variant requests it nonexclusively, with MMC reset's active-low
  polarity.
- Kbuild: external `src` is relative to the module root, not the kernel root. Corrected the
  version-header generator path.
- cfg80211 owns management and remain-on-channel cookies on 7.3. The port preserves those values
  through firmware commands; it refuses a remain-on-channel receive address it cannot configure.
- All three radio modules compile.
- The first combined build failed: the module conf sourced its base relative to the kernel build
  directory. The mainline variant is an independent pin/config.

## 2026-11-15 — ready for the first boot

- A binding for the radio GPIO consumers and the Seekwave vendor prefix.
- The reset consumer is `reset-gpios`; MMC and the loader share its active-low descriptor.
- Build log: `build/out/logs/rk35xx-next2/module-swt6621s-mainline.log`.

## 2026-11-16 — Power-domain policy diagnostic

- Module aliases cover SDIO IDs only. The platform boot driver registers after SDIO discovery, so
  exporting its OF table alone would not fix a missing card.

## 2026-11-16 — SDIO found: the radio's PCM pins

- The chip answers CMD5 on mainline once SAI0's `i2s0m0` pins, its PCM, are muxed as the factory
  tree has them; `skw_sdio_lite` and `skwbt` then load and `wlan0` associates.

## 2026-11-21 — one Seekwave conf for every kernel

- `modules/swt6621s-mainline.conf` folded into `modules/swt6621s.conf`: `0008`–`0012` guard each
  mainline change by the release that made it (assoc response struct 6.7, `hrtimer_setup` 6.13,
  `set_monitor_channel` 6.13, `radio_idx` 6.17, `WQ_PERCPU` 6.17, wdev key and station ops and the
  action frame 7.1, `beacon.ht_required` 7.2, value cookies and `probe_client` gone 7.3).
- `0009` reads the vendor tree's `gpio_*` names where `of_gpio.h` still exists; the vendor tree's
  SDIO power sequence holds the reset line, so a busy request there drives it shared, as next2's
  `NONEXCLUSIVE` does.
- Wrong turn: module packages built against today's 6.1 rebuild were installed over the boxes' 31
  October 6.1 kernel of the same version string; 14,442 exported symbols' CRCs differ and the Wi-Fi
  module did not load. A kernel and its modules go on together, from one build.

## 2026-11-21 — the Seekwave address: the chip's, else the SoC serial

- The driver took its address from the `mac` parameter, the vendor kernel's `WIFI_MAC`, then the
  chip's eFUSE, else `eth_random_addr` under `fe:fd:fc`: a new host every boot. The 3518, 3518D and
  M2 Plus store no `WIFI_MAC` or `BT_MAC`, yet kept one address across boots and kernels: the chip's
  eFUSE.
- `0014` replaces the random draw with the SoC serial's low bytes. The fallback itself is not
  exercised on these boxes.
- The retired `tvb-swt6621s-mainline-modules` debs were still in `build/out/debs/`: deleted.

## 2026-11-24 — the board firmware's misses and `GET_STA`'s short reply

- `0015`: the board-named firmware the helper tries first is optional; asked with
  `firmware_request_nowarn()`, three boots of the H96 Max 3518 on next2 7.3.6 log no "Direct
  firmware load", where each boot logged four, and the radio comes up as before.
- `0016`: the firmware answers `SKW_CMD_GET_STA` with 172 bytes of the driver's 385, the struct
  without `tx_percent`, `rx_percent` and `sinfo`; the driver warned on each poll (11–22 in a soak)
  and reported those as zero. It records the reply's length, fills only what it carries and reports
  a short reply once. The 3518 on next2: 20 polls, no warning, one "replies 172 of 385 bytes";
  `iw dev wlan0 link` −27 dBm. `iw station dump` is empty on every kernel: the driver has no
  `dump_station`.

## 2026-11-28 — `0016`'s reply length under the command lock

- `0016` read the station reply's length from `skw->cmd` after `skw_msg_xmit_timeout` had released
  the command lock, so a command in between could change it. `skw_msg_xmit_reply()` now hands the
  length back before the unlock, `skw_msg_xmit_timeout` a wrapper passing none, and GET_STA asks
  through `skw_send_msg_reply`. Both bounds are `offsetofend`; the once-only bitmap moved below the
  includes.
- The H96 Max 3518, each kernel with its own build's module packages, 20 `iw station get` polls:
  next2 7.3.6 by kexec from 6.1, vendor 6.1 by reboot, vendor 6.12 by kexec from 6.1. On each: no
  "expect len" warning, one "GET_STA replies 172 of 385 bytes", no inactive time reported, no
  firmware load failure, no kernel warning; a scan (29 to 36 networks) and a reconnect clean.
- Before the fix, the 6.1 module built for the watchdog test already carried `0015` and the first
  `0016`: the same counts, the first run of either on a vendor kernel.

## 2026-12-08 — which vendor drop to pin

- Seekwave publishes no driver; every copy is a drop lifted from a board SDK. `genver.pl` stamps
  each: `$skw_branch`, and `$skw_version` as `2.0.<yymmdd>.<hash>`.
- `swt6621s_dev` drops found on GitHub:

  | Drop                         | Stamp                | Copies                                    |
  | ---------------------------- | -------------------- | ----------------------------------------- |
  | KickPi K3B, Android 13       | `2.0.260303.eb237de` | `retro98boy/swt6621s-archived` `0b06dbbc` |
  | Amlogic Android U, KickPi K2 | `2.0.250824.7fbb3de` | CoreELEC, Novice-PG, WLTB-Gino, others    |

- `skw6160_mp` (EA6621Q) and `skw6316_dev` trees are other chips' drivers.
- Our pin `b1b15016` is the 260303 drop plus 7 build commits. The 250824 drop is older: 45 files
  differ in the Wi-Fi driver; it lacks the APF interpreter, the Bluetooth driver (`swtbt4l`) and the
  2025-10-07 regulatory table (it has 2024-10-07), but carries a per-chip index (`skw->idx`, 632
  uses) the 260303 drop does not.
- `retro98boy/seekwave-swt6621s` was archived on 2026-10-31 and renamed; its author now works on
  `Novice-PG/swt6621s`, which Armbian and Batocera pull, built on the older 250824 drop.
- The H96 Max 3518D's factory image stamps only `skw6160_mp` `2.0.240304.e998adb`; the stamp of the
  `swt6621s_dev` driver it loaded (`skw_sdio_lite`) was not found in plain text.
- Neither drop has `dump_station`; both log the same TXBA setup failure.
- KickPi publishes its Android 13 and Linux SDKs (`rk356x-linux-*.tar.gz`, kernel 5.10) only as
  tarballs on Baidu Cloud and OneDrive, linked from its book (`tan-zhihao1/kickpi-book`, the
  RK356x-RK3588 image page) or given by its sales channel. No git host of KickPi's carries them:
  `github.com/KICKPI` holds only `docs`. Whether the Linux SDK's kernel carries the driver is ❓.
- No first-party public source of the `swt6621s_dev` driver was found:
  - Seekwave's GitHub accounts (`SeekWave`, `seekwavetech6160`) hold no public repository.
  - Rockchip's Android `external/wifi_driver` (ASUS's mirror,
    `TinkerBoard-Android/rockchip-android-external-wifi_driver`, `ea6621q/`, committed by Rockchip
    in 2024) carries only the `skw6160_mp` `2.0.240304` driver: `SV6160LITE` on USB alone, no SDIO
    lite platform, no SWT6621S firmware names. The 3518D's factory image carries the same stamp.
  - Amlogic's open-source wiki sends SDK requests to its sales channel.
  - `rockchip-linux/kernel`'s `rockchip_wlan` holds only `rkwifi`.
- KickPi's K3B product page (`https://www.kickpi.com/product/k3b/`) links its SDKs as a public
  OneDrive share, "Source Code":
  `https://1drv.ms/f/c/d832352de0858a2e/IgAdsPnemh5uTpHWbxmkF0nWAVZrTQnTJWipgZ023A4ZHBo`.

## 2026-12-10 — KickPi's Linux SDK carries the driver

- `rk356x-linux-2026092909.tar.gz`, from KickPi's
  ["Source Code" OneDrive folder](https://1drv.ms/f/c/d832352de0858a2e/IgAdsPnemh5uTpHWbxmkF0nWAVZrTQnTJWipgZ023A4ZHBo?e=IzMQEN),
  linked from its [K3B page](https://www.kickpi.com/product/k3b/): MD5
  `d4afc991e1c5eb79ce9735c593f8e664`, matching KickPi's `.md5sum`. It holds only the SDK's `.git`,
  with its history.
- The driver is `external/rkwifibt/drivers/ea6x21qx/`, in three KickPi commits:

  | Commit       | Date       | Change                                                    |
  | ------------ | ---------- | --------------------------------------------------------- |
  | `b9adaf98f3` | 2025-07-07 | added, `2.0.250611.022f652`                               |
  | `cc60083f50` | 2026-04-02 | updated to `2.0.260303.eb237de`                           |
  | `cd0b876808` | 2026-08-27 | suspend despite a busy chip; Bluetooth reopened on resume |

- `retro98boy/swt6621s-archived` `0b06dbbc` is `cc60083f50`'s tree, with CRLF stripped, readmes
  added, firmware binaries left out, `swtbt4l` dropped from `drivers/Makefile` and one allocation in
  `skw_vendor.c` refactored.
- `vs6621s-usb/` beside it is the USB driver, `2.0.251211.017b08c`.
- The SDK's `SWT6621S_DRAM_SDIO.bin`, `SWT6621S_IRAM_SDIO.bin` and `SWT6621S_SEEKWAVE_R00001.bin`
  differ from `firmware/swt6621s/`'s.
- Published pristine as `sormy/swt6621s`, branch `kickpi-rk356x-linux-2026092909`: the driver and
  `external/rkwifibt/firmware/seekwave/ea6x21qx/` at their SDK paths, one commit per SDK commit with
  its author, date and message, then a README. Its tree is identical to the SDK's.
