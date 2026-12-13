# AIC8800 worklog

## 2026-11-21 — one Wi-Fi MAC on every kernel

- Vendor 6.1 derived the address from `system_serial`; next2 from a CRC of the OTP id named by a
  `soc-id` cell: two addresses for one box. `99-stable-mac.patch` now reads the root `serial-number`
  U-Boot writes, the fused SoC ID hashed, on every kernel; the `soc-id` cell left both RK3528
  AIC8800 boards' next2 patches.
- The H313's address comes from its tree's `local-mac-address` and does not change.

## 2026-11-21 — Bluetooth on next2, and what the translator dropped

- `bluetooth-hci-h4-aic8800-bdaddr.patch` derived the address from `system_serial`, empty on
  mainline. It now reads the root `serial-number`, as `99-stable-mac` does; a 7.x copy in
  `patches/linux-rockchip-mainline/` uses `hci_set_quirk()`.

## 2026-11-21 — AIC8800 `96` and `97` on the vendor kernels

- On the R69-1: `96` on 6.1.172, the phy following `iw reg set`; `97` on 6.12.69, two reloads where
  6.12 failed before. Each release logs `aicwf_sdio_release: reg:0 write failed!`; the next load is
  unaffected.

## 2026-11-22 — `wifi.reloads` on 6.1: the suite reloaded nothing

- The regression's 6.1 runs failed `wifi.reloads` (0 of 1) on the R69-1 and the HK1, 6.12 and next2
  passing. By hand, two reloads on 6.1 each had an address after 4 s.
- The suite reads the module from `/sys/class/net/wlan0/device/driver/module`. 6.1's
  `sdio_register_driver()` records no owner, 6.12's sets it, so on 6.1 `aicwf_sdio` had no module
  link and the suite ran `modprobe -r module`.
- `95` sets `.drv.owner` in `aic8800_fdrv`'s `aicwf_sdio` and `aic8800_bsp`'s two SDIO drivers. On
  the R69-1, 6.1: the link names `aic8800_fdrv`; the suite's own reload code, two of two back.

## 2026-11-24 — a host rebind under the loaded driver

- The HK1, 6.1: `ffc20000.mmc` unbound and bound with `aic8800_fdrv` loaded. The card enumerated
  `c8a1:0082`; `aicwf_sdio_probe` oopsed in `aicbsp_get_feature`, a NULL at `0xb4`, in
  `mmc_rescan`'s worker. The reboot after it waited 5 minutes on unkillable processes.
- With both modules unloaded around the rebind, five of five came back with an address.
- `94`: the Wi-Fi probe refuses a card the platform driver did not power up, `get_sdio_func()` NULL
  where the platform driver holds no card. Built for 6.1 and 6.12: the probe calls `get_sdio_func`
  before its first allocation, which tests for NULL (`llvm-objdump`).
- With `94` on the HK1, the host unbound and bound under the loaded driver: no oops, function 1
  unbound, function 2 on `aicbsp_sdio`, no `wlan0`; unloading `aic8800_fdrv` brought it back. Three
  of three on 6.1, three of three on 6.12.
- Unloading the Wi-Fi driver re-probes the host (`97`), and udev loads `aic8800_fdrv` back by the
  card's modalias: an `rmmod` of both modules finds the platform driver in use when udev wins.

## 2026-12-03 — s2idle after a reload (H313)

- The H313's regression `power` step reset the box on 6.18.66 and 7.3.7 since today's runs; alone,
  under systemd or after every phase but `network`, it sleeps and resumes. `network` then `power`
  resets it every time.
- Bisected on 6.18.66: `modprobe -r aic8800_fdrv; modprobe aic8800_fdrv`, its address back, then
  `rtcwake -m freeze -s 10` resets the box. Re-probing the empty SD host (`4020000.mmc` unbind and
  bind) then sleeping: same boot. The driver unloaded, the card re-enumerated by
  `97-power-cycle-through-the-mmc-host`, then sleeping: it slept and resumed, the same boot (its log
  read once Wi-Fi was back). So the fault is the driver's suspend or resume after its reload, on a
  card `97` re-enumerated. After a reload the SDIO functions bind as on a fresh boot, the host at 50
  MHz high speed as before.
- After a reload, `pm_test=devices` (every device suspended and resumed, no s2idle) returns, the
  same boot: the hang is in the late or noirq phases or in s2idle itself. The kernel threads are not
  leaked: a load runs two `aicwf_bustx`/`aicwf_busrx` pairs, replaced on each reload.
- The console's last words in ramoops, `printk` at 8: devices frozen, then "Suspending console(s)",
  then the watchdog reset about 80 s after the sleep began. With `no_console_suspend` (by kexec) the
  box hung and the watchdog did not reset it; the power cycle that brought it back cleared the
  record.
- Next: the H313's serial console through the hang. A test that unloads the driver loads it back on
  its own: the box's one link is its Wi-Fi.

## 2026-12-04: the s2idle reset after a reload, on serial

- H313, 6.18.66, serial at 115200 on the Mac. The reload and a 10 s `rtcwake -m freeze` run from a
  `systemd-run` unit, since the box's one link is the Wi-Fi.
- Reloading `aic8800_fdrv` alone (`rmmod`, `aic8800_bsp` left loaded): suspend and resume clean.
- Reloading both, `aic8800_fdrv` then `aic8800_bsp` (as `modprobe -r` does): resets on 4 of 4 runs,
  on a box up 4 min or 2 h. The suspend runs through the AIC8800's SDIO suspend, then 6 s later
  `cmd timed-out`; resume reaches the MMC hosts (last line
  `sunxi-mmc 40…: calling platform_pm_resume`, with `pm_print_times`) and stops; the watchdog resets
  55–70 s later.
- The timeout's own next lines (`cmd_dump`, a failed `wakeup_reg` write) never print: the timeout
  path writes `wakeup_reg` over SDIO on the suspended host, which never completes and keeps the host
  claimed, so the card's resume waits on it. A command sent across the suspend, then a bus access on
  a suspended host.
- Unloading `aic8800_bsp` re-probes the card's MMC host (`97-power-cycle-through-the-mmc-host`): the
  one difference between the reloads, so suspect that path's state, the host or the card's.
- `modprobe -r aic8800_fdrv` also removes `cfg80211`; once, a load racing that removal failed on
  `Unknown symbol cfg80211_*`, and the box came up without Wi-Fi until power-cycled.
- The capture loses about 5% of the console, in 100-byte runs: lines repeat across runs.
- The two commands at the suspend's start, from the Wi-Fi driver: `SM_DISCONNECT_REQ` (6147) and
  `MM_KEY_DEL_REQ` (38), cfg80211's disconnect for a box without WoWLAN. The plain `cmd timed-out`
  is the synchronous path's: the firmware never answers the key deletion.
- Waiting in the driver's SDIO suspend for every command to be answered, before anything suspends:
  the deletion still times out after 6 s with the bus and card awake, and the timeout's own
  `wakeup_reg` write never returns. The chip stops answering at the suspend's start, the bus aside.
  Dropped.
- The same disconnect without a suspend, by `nmcli device disconnect` after a full reload: answered,
  and the link comes back.
- A test reload must hold udev back (`udevadm control --stop-exec-queue`): unbinding the driver
  sends a uevent whose module load brings the installed `aic8800_fdrv` back within 40 ms, so
  `insmod` of a test build fails on `File exists` and `rmmod aic8800_bsp` on its user. A blacklist
  in `/run/modprobe.d` does not stop it.
- Bluetooth after a full reload: `aic8800_bsp` loads the BT patch again, and `hci0` still answers
  HCI commands. Not the cause.
- After a full reload, then a reconnect by `nmcli`, then a suspend 5 s later: reset. After a full
  reload and a suspend 120 s later: reset. One suspend resumed: about 500 s after a full reload that
  followed an `aic8800_fdrv`-only reload and a disconnect and reconnect. Neither the wait nor the
  reconnect alone explains it.
- The console record ramoops keeps across a warm reset holds the end of a hang, with
  `printk.console_suspend=N`: a trace of every SDIO access from the Wi-Fi driver, switched on before
  the freeze, ends with the driver's SDIO suspend, then a command sent and answered after it, then
  `cmd timed-out` and the timeout's `wakeup_reg` write, which never completes. cfg80211's disconnect
  goes on in commands the firmware's answers start, past the card's suspend; after a reload, the
  card's functions suspend right after the interface, with none of the 250 ms a boot leaves between
  them.
- `100`: the card's suspend closes the command queue, so a new command fails with `-EBUSY` without
  touching the bus, waits up to a command's timeout for the answers to those already sent, and
  refuses the suspend if one does not come; resume opens the queue. A full reload with it, then
  three 10 s `rtcwake -m freeze`: H313 6.18.66 6 of 6 (two reloads) and 7.3.7 3 of 3, Wi-Fi back
  each time; without it 13 of 15 reset. HK1, whose suspend needs its remote: on 6.1.172, 6.12.69 and
  7.3.7 next2 the patched driver loads after a full reload and associates, 5 pings of 5.

## 2026-12-09 — every chip's firmware packaged

- An H96 Max RK3528 unit carries `5449:0145`, the driver's `SDIO_DEVICE_ID_AIC8801`, where stock's
  log on another unit shows the D80. The driver asked for `aic8800/fw_patch_table_u03.bin`, absent,
  and powered the card off.
- That board's stock image ships the AIC8800, DC and D80 sets: the vendor fits any of them.
- `tvb-firmware-aic8800` now carries radxa's whole `fw/` tree at `fce8802`, one directory per chip,
  as patch 16 maps each chip ID: `aic8800`, `aic8800DC`, `aic8800D80`, `aic8800D80N`,
  `aic8800D80X2`. The D80 files equal those shipped before. Built, not run: no AIC8800, DC, D80N or
  D80X2 box here.
- No antenna setting in the driver: `ant_div` is diversity, `module0_`/`module1_` in the AIC8800's
  config follow `vendor_info`, an efuse byte the module maker burns, `module0` when unset. A board's
  antenna shows only as its image's `txpwr_loss` and `ofst_*` values.
- The H96 Max RK3528's stock image: its AIC8800 and DC userconfigs equal radxa's key for key; its
  D80 one is the older key layout, the same power levels, loss and offsets off. Nothing tuned for
  the board.

## 2026-12-12 — Bluetooth waits for the platform driver

- The H313's `hci_uart` probed before `aic8800_fdrv` powered the chip, so its first command timed
  out. `softdep hci_uart pre: aic8800_fdrv`, first in the H313's board package, then in
  `tvb-firmware-aic8800` as `firmware/aic8800/tvb-aic8800-bt.conf`: no timeout since. The other
  AIC8800 boards were not reachable to check.
