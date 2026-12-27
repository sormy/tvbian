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

## 2026-12-13 — the driver from KickPi's SDK, chip code 20260307

- `modules/swt6621s.conf` pins `sormy/swt6621s` `13cf6dff`. retro98boy's build commits on his
  import, `0017`–`0019` and `0021`, apply to it as they stand but for `0021`'s `Makefile` hunk: the
  SDK's top `Makefile` drives its own kernel and toolchain. `0020`, a `Kbuild` beside it, builds the
  drop with `M=`. Our patches applied with no fuzz.
- 6.12 and 7.3 warn of 74–77 functions with no prototype (`skw_set_ip`, `btseekwave_exit`, …). The
  old base defined the same ones the same way; the kernel turns `-Wmissing-prototypes` on from 6.8.
- RF tables, decoded: ours is the SDK's `SWT6621S_SEEKWAVE_R00000.bin` byte for byte, and the 3518's
  stock `.ini` is the SDK's `R00000.ini` line for line: Seekwave's generic `XW_SDIO_V3.0` table
  under the `R00001` name, not one tuned per board. The SDK's driver `RF_BIN/` table
  (`SWT6621S_V1.1`, 2025-11-06) sets `CAL_RESULT_INFO_EN=1` where ours sets 0, 2–4 dB less target
  power at low rates and 1–2 dB more at 5 GHz MCS 10–11. The SDK also carries a second `R00001`
  (`XW_SDIO_V3.0`, 134 lines from ours), `R04000` and `R04001`. On the 3518D, 6.1, factory chip
  code, 5 runs of 10 s, median:

  | RF table | Up Mbit/s | Down Mbit/s |
  | -------- | --------- | ----------- |
  | factory  | 200       | 130         |
  | V1.1     | 196       | 115         |

- The SDK's NV files are our two variants byte for byte (`ALONE` the 3518's, `SHARE` the 3518D's).
  Wi-Fi throughput during a Bluetooth scan, 3 runs, median up/down Mbit/s:

  | Box   | Own variant | Other variant |
  | ----- | ----------- | ------------- |
  | 3518  | 204 / 130   | 148 / 113     |
  | 3518D | 203 / 131   | 202 / 122     |

  The 3518's on the other variant ranged 81–203 up: a scan loads the radios too little to tell.

- Chip code `20260307` (IRAM and DRAM matching the SDK's `md5.txt`) answers the HCI codec reads.
  3518D, 6.1, `skwbt.skip_codec_reads=0`: the factory build gives `BSPASSERT:hci_tl.c-386`, Wi-Fi on
  2.4 GHz and `hci0` DOWN; `20260307` gives no assert and `hci0` UP RUNNING. `0005` and
  `firmware/swt6621s/skwbt-options.conf` removed.
- Network suite (`box.py --suite network,throughput`), new driver and `20260307`, idle up/down
  Mbit/s; every run with `hci0` up, devices found, a reload back and no assert:

  | Box     | Old driver, 6.1 | 6.1       | 6.12      | 7.3.8     |
  | ------- | --------------- | --------- | --------- | --------- |
  | 3518D   | 222 / 160       | 214 / 103 | 215 / 107 | 231 / 155 |
  | 3518    | 211 / 179       | 228 / 119 | 223 / 107 | 205 / 127 |
  | M2 Plus | 147 / 91        | 149 / 93  | 140 / 104 | 157 / 88  |

  Downlink single runs spread 90–180 on the same box and build; 5-run medians, old driver against
  new on factory chip code: 3518 93 against 125, M2 Plus 103 against 105.

- One 3518D run on `20260307` associated at 40 MHz and measured 79 up; the next association was at
  80 MHz and measured 207.
- `kexec_once.py` from 6.12 into 7.3.8 printed the image loaded, and the box came up on the menu's
  default, 6.1, a second after `systemctl kexec`, on all three boxes. From 6.1 into 7.3.8 it worked.
- Rebuilt without `0005`, the packaged `20260307` installed: on each box, 6.1 by reboot, 6.12 and
  7.3.8 by kexec from 6.1, `hci0` UP RUNNING, 18–29 devices found in a 10 s scan, no assert, no
  unknown module parameter; one 10 s run each way, 148–210 up, 100–128 down.
- The RF table replaced by the SDK's newest, `RF_BIN/SWT6621S_SEEKWAVE_R00001.bin` (`SWT6621S_V1.1`,
  `b7066a26`): the factory one was the SDK's own older `R00000`, so every file in
  `firmware/swt6621s/` is now the SDK's. Network suite, idle up/down Mbit/s, every run with `hci0`
  up, devices found, a reload back:

  | Box     | 6.1       | 6.12      | 7.3.8     |
  | ------- | --------- | --------- | --------- |
  | 3518D   | 201 / 80  | 172 / 119 | 220 / 137 |
  | 3518    | 210 / 133 | 211 / 141 | 218 / 124 |
  | M2 Plus | 154 / 108 | 152 / 101 | 147 / 112 |

  The 3518's first 6.1 run, beside the 3518D's on the one `iperf3` server, failed one idle upload;
  run alone it passed.

## 2026-12-15 — suspend and wake on the 3518

- The baseline 6.1.172-11, the driver from KickPi's SDK (`2.0.260303`, chip code `20260307`).
  `systemctl suspend`: `deep` at 22:52:09; the remote's power woke it at 23:00:32, the same
  `boot_id`. Within 5 s: `wlan0` associated at 80 MHz, 600.4 Mbit/s; `hci0` UP RUNNING, a 10 s scan
  found 42 devices.
- Logged once during the suspend: `skw_sdio_suspend_adma_cmd: timeout gpioin value=1`; nothing after
  resume showed harm.
- The owner's first presses went to the R69-1 beside it, which suspended and resumed on the same
  remote's power: one remote reaches every box in sight (`docs/todo/README.md`).

## 2026-12-15 — a 3-hour traffic soak on the M2 Plus

- The stall seen once before 2026-11-07, connects failing after 2 h until a reboot, retested on the
  H96 Max M2 Plus: 6.1.172-11 and `tvb-swt6621s-modules` 6.1.172-11, firmware package 4, up 10 h
  from a cold boot, 2.4 GHz HE-MCS 11 at 40 MHz.
- `iperf3` to the 3518 over Wi-Fi in 2-minute rounds, alternating direction, each round followed by
  a fresh TCP connect and a ping: 15:50 to 18:51, 89 rounds, 120.3 to 148.3 Mbit/s, no failed
  transfer, connect or ping; no driver line in `dmesg` after boot. The item is closed.

## 2026-12-18 — the NV file by the tree's `bt_antenna`

- The vendor's driver reads `bt_antenna` from its `seekwave,sv6160lite` node (1 shared, 2
  standalone; our `0009` kept the read) but only a debug command uses it. The NV file decides: the
  `_SHARE` and `_ALONE` files differ in `CMCFG` bytes 0 (antenna bit) and 4 (coexistence, TDD or
  FDD), and each board linked its own by its root compatible.
- First try: the driver writing the tree's mode into those two bytes of whatever file loaded. It
  worked (the CMCFG sent to the chip, dumped from the IRAM image, was `ALONE`'s exactly from the
  `SHARE` file), but taught the driver the file's layout. Replaced by `0022`: `bt_antenna` picks the
  vendor's own file, `_ALONE` for 2, `_SHARE` for 1, unset or unknown (with a warning).
- Reloading the modules to test failed on the shipped modules too: the chip never answers the next
  download (todo). Each case was instead a fresh boot by `kexec_once.py`, a `swt.test` word letting
  a oneshot unit `insmod` the modules under test, `modprobe.blacklist=` keeping the shipped ones
  out.
- ✅ measured 2026-12-18, each with Wi-Fi up and `hci0` `UP RUNNING`:

  | Box (old file)    | Kernel | `bt_antenna` | NV file loaded              |
  | ----------------- | ------ | ------------ | --------------------------- |
  | 3518D (`SHARE`)   | 6.1    | unset        | `_SHARE`, warning           |
  | 3518D             | 6.1    | 1            | `_SHARE`                    |
  | 3518D             | 6.1    | 2            | `_ALONE`                    |
  | 3518D             | 6.1    | 3            | `_SHARE`, warning (unknown) |
  | 3518D             | 7.3    | unset        | `_SHARE`, warning           |
  | 3518D             | 7.3    | 2            | `_ALONE`                    |
  | M2 Plus (`ALONE`) | 6.1    | unset        | `_SHARE`, warning           |
  | M2 Plus           | 6.1    | 2            | `_ALONE`                    |
  | M2 Plus           | 6.12   | unset        | `_SHARE`, warning           |
  | M2 Plus           | 6.12   | 2            | `_ALONE`                    |

- The boards' antenna is now a fact, `BOARD_FACTS="swt6621s.bt_antenna=alone"` (the 3518, the M2
  Plus) or `=shared` (the 3518D), from the file each one's stock ran; `facts.defaults.conf` writes
  `bt_antenna` `<2>` or `<1>`. The per-board NV links are gone; `tvb-firmware-swt6621s` installs
  both files under their own names. The 3518 is untested here: same chip and file as the M2 Plus.

## 2026-12-24 — The lockup beside a chip reset was not Wi-Fi's

- The M2 Plus's record of 2026-12-23, 23:45 UTC: a Wi-Fi command timed out, the chip was power
  cycled, 15 s later `Watchdog detected hard LOCKUP on cpu 0`. It was filed as the reset's fault.
- The same record says otherwise. CPUs 0 and 1 did not stop at the panic. CPU 1 stood in user code
  at `0x5d972c`; in Debian's `python3.13`, linked at a fixed address, the next instruction reads one
  32-bit word from a buffer. CPU 0 stood in `ptep_set_access_flags`, which flushes the TLB and waits
  for every CPU.
- That is the read of `qos_gpu_m0` through `/dev/mem` with the GPU suspended, which
  `docs/rk35xx/worklog.md` has under 2026-12-23. The record also holds that run's flood of VOP
  underruns: over 200,000 messages held back in 5 to 8 s.
- The timed-out command was never sent: its `xmit` time is 0. Likely the driver's transmit worker
  hung with one of those CPUs, so the timeout and the reset came of the hang. By reading.
- The reset path, read: it sleeps throughout, takes no spinlock, and the chip's GPIO interrupt is an
  edge one, which cannot hold a CPU. The driver's `assert` file in debugfs forces a reset.

## 2026-12-24: the chip's own reset, forced ten times

- The 3518D, 6.1.172 as the next release builds it, entered by kexec, on its own Wi-Fi with no
  Ethernet. Each round wrote 1 to the driver's `assert` file in debugfs: the firmware asserts, the
  driver dumps it, power cycles the card and loads the firmware again.
- Wi-Fi was back in 10 of 10, 6 to 7 s after the assert, by a ping through the chip to the gateway.
  Bluetooth in 10 of 10 as well, by a scan the chip answers, in 4 s more.
- The kernel's log has no oops or warning. Each round logs `register rx callback failed, ret: -16`
  once and `skw_remove_key: failed, ret: -3` twice.
- Forced by command: a firmware that stops answering by itself takes the same path by the driver's
  source, and was not seen here.

## 2026-12-25: the hunt for the silent gaps

What the driver's source says, chip code 20260307 with our patches:

- `skw_set_power_mgmt` is empty, its comment `firmware trigger legacy ps automatically`:
  `iw dev wlan0 get power_save` says `off` and proves nothing about the chip's sleep.
- The driver hands the box's IPv4 and IPv6 addresses to the firmware (`SKW_CMD_SET_IP`), at each new
  address and each association, never at an address's removal. What the firmware does with them,
  such as answering ARP itself, is unknown.
- The driver's replay check skips every broadcast and multicast frame: a group key gone wrong is the
  firmware's to drop, and the driver logs nothing.
- `setup TXBA failed` clears the session's bit, and the next frame asks again.

Candidates, and what would prove each wrong in a gap:

| Candidate                    | Proved wrong by                                                     |
| ---------------------------- | ------------------------------------------------------------------- |
| the air, or the access point | a second box beside it answering all through the gap                |
| the chip's sleep             | a gap under full traffic, when the chip has no idle time to doze    |
| a scan or a roam             | no scan, channel change or association line within the gap          |
| TXBA failures                | a gap without the line, or the line without a gap                   |
| the SDIO bus or the credits  | credits above 0 and the ring's `avail` and `used` moving in the gap |
| lost broadcasts, so no ARP   | broadcasts counted on the box in the gap                            |

- The run: the 3518D, 6.1.172 as the next release builds it, main's tree, entered by kexec, 5 GHz 80
  MHz at -42 dBm. `iperf3` with a server on the network, a minute each way with 15 s of rest. From
  the box five pings a second to the router, the server and the M2 Plus, the driver's counters every
  second, ARP and EAPOL frames counted from the wire. From a host two pings a second to both boxes
  and the router; the host is itself on Wi-Fi, so its silence counts only while the router answers
  it.
- Under traffic of 323 to 424 Mbit/s, 05:26 to 05:49 UTC, the 3518D never waited over 0.4 s for the
  router or the server.
- The M2 Plus, playing H.264 4K60 from its own disk, fell silent to the 3518D at 05:30:19.8 for 3.8
  s, 05:30:24.6 for 1.3 s and 05:30:41.0 for 1.1 s; the host lost it at the first as well. The
  router and the server answered the 3518D throughout: that box, not the air. Its own log had no
  driver line then; the monitor ran there only from 05:38:57.
- Tried as the cause of those three; how often each passed without a silence over 0.5 s:

  | Tried                                                      | Times          |
  | ---------------------------------------------------------- | -------------- |
  | the 3518D sending at full rate                             | 8 of 9 minutes |
  | a scan forced on the 3518D in traffic                      | 3 of 3         |
  | Chromium started on the 3518D, in traffic and without      | 5 of 5, twice  |
  | Chromium started on the M2 Plus                            | 5 of 5         |
  | the M2 Plus's round of 05:30 again, CPU and memory as slow | 1 of 1         |

- `icmp: detected local route for <box> during ICMP sending, src X` is the box's own ARP for X gone
  unanswered: ✅ a ping to an address nobody holds writes it, X being that address. So in the M2
  Plus's gap of 2026-12-24 the box and the router did not reach each other; which of them failed is
  unknown. In the 3518D's gap of 2026-12-23 X was the host, and on 2026-12-19 the router answered
  the box all along: those two may have been the host's Wi-Fi, which today lost the router itself
  for 2.5 s at a time.
- The band is not what sets the M2 Plus's gap of 2026-12-24 apart: it was on this 5 GHz access
  point.
- Wrong turn: five pings a second keep the chip awake, so a gap that comes of its sleep could not
  show. The long run takes turns on the 3518D: 15 minutes of traffic, 5 quiet with those pings, 20
  quiet with a ping every 5 s. The M2 Plus pings every 2 s beside its own work.
- The long run's first 88 minutes, 05:51 to 07:19 UTC: neither box had a silence. The longest wait
  for the router or the server was 2.0 s on the M2 Plus, a ping every 2 s, and 5.0 s on the 3518D, a
  ping every 5 s in its quiet turns: no ping lost for longer than one interval.
- `setup TXBA failed` came 7 times on the M2 Plus and once on the 3518D in it, none with a silence:
  not the cause.
- The host's side is no witness. In the same minutes it lost the router 5 times and the M2 Plus 3
  times, for 20 to 45 s each, while that box answered the router, the server and the 3518D. At
  05:50:57 the box's `icmp` line named the host's address, as the 3518D's did on 2026-12-23. The
  host's own Wi-Fi stands at -69 dBm, the boxes at -34 to -43, the channel 82 % busy in the traffic.
- The M2 Plus's run to its end, 05:51 to 10:34 UTC, beside a morning of Chromium's tests: no silence
  in 4 h 43 min, 5.0 s the longest wait at a ping every 2 s, 12 `setup TXBA failed`.
- The 3518D's run to its end, 05:51 to 10:45 UTC: no silence of the router or the server in 4 h 54
  min, 102 minutes of `iperf3` in it, 288 to 429 Mbit/s, 390 on average, none failed. Quiet turns
  with a ping every 5 s passed as well, so the chip's sleep did not cost an answer either.
- So the gap of 2026-12-24 did not come back in 9 h 37 min over the two boxes, nor the short
  silences of 05:30. The M2 Plus was on the released kernel in the first, on the next release's in
  the others.

## 2026-12-27: a silence of two hours on the M2 Plus, read from inside

- Released modules on 6.1.172, 5 GHz channel 52: six `iperf3` runs of 60 s, from the box 58 Mbit/s,
  to the box 5.9 to 8.4. On 2026-12-19 it gave 100 to 256.
- `0024` loaded in place of the released module at 07:23 UTC; one run to the box at 9.7, then at
  07:24 one from the box, and it was silent. From 09:04 it answered 7 of 20 pings by IPv6, 1 of 20
  by IPv4; the HK1 and the H313 got 0 and 1 of 16.
- An SSH login got in at the 14th try, at 09:33. The driver: associated, -35 dBm, sending at HE-MCS
  11 with no failure, receiving at HE-MCS 0 to 1; all four queues empty, none stopped. The kernel's
  log: `setup TXBA failed` 19 and 104 minutes after the load, nothing else.
- What fails is the way to the box. `0024` touches the box's own ACK list alone and can't show
  there; it still wants its runs on a sound link.
- The rates above are against the Mac, whose own Wi-Fi is weak: they say nothing of the box. The
  partner is Plex, on a cable.
- On the released module, 30 minutes after a boot, the host lost the box again, about 10:04 to
  10:35; at 10:35:58 the router answered 20 pings of 20. Whether the box lost the router in between
  is not known.
- After a reboot, on the same access point and channel: 286 Mbit/s both ways by the driver, 10 pings
  of 10.
- The host's part ends here: against Plex the released module receives 402 and 444 Mbit/s and sends
  215 to 225, in rounds of 60 s without a lost ping. One round fell to 32, 25 router pings of 37
  lost.
- `0024` with a counter in its branch, 6.1.172: at the real limit, 768, never reached in six rounds,
  218 to 390 and 221 to 223 Mbit/s; the longest list in two hours was 160. At a limit of 4, a round
  of 60 s reached it 84528 times and ran on, 228 Mbit/s.
- Six pairs, 1 and 15 minutes idle, then 30 s of receiving: one fell, a 15-minute one, 10.6 Mbit/s.
  So the pause alone is not the cause.
- That round, second by second: 40 MHz and HE-MCS 0, up to MCS 4 in bursts of 4000 packets a second
  and down again, pings lost from its first seconds, the signal at -31 to -35 dBm throughout; at its
  end 80 MHz, and every later round there, 336 to 430 Mbit/s without a loss.
- The box itself sends at 40 MHz, 286.7 Mbit/s, also while it receives at 80 MHz, 600.4. 40 MHz both
  ways is what it has always joined at (`docs/h96max-m2-plus/worklog.md`, 2026-12-13 and 14), so
  receiving at 80 is what is new, and 40 is no fault by itself.
- An hour of 60 s of receiving and 60 s of rest, the HK1 beside it pinging the router: 30 rounds,
  336 to 422 Mbit/s, 391 on average, not a ping lost in 3172 on the M2 Plus nor 3224 on the HK1.
- Twenty fresh joins, each at 40 MHz, each followed at once by 30 s of receiving: 173 to 371 Mbit/s,
  2 pings lost in one round, no silence. The hunt ends here. If it comes back, the driver's events
  under `/sys/kernel/tracing/events/skwifi/` need no build.
