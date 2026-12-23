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
  `patches/linux/tvbian/rockchip/` uses `hci_set_quirk()`.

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

## 2026-12-20 — every controller waited for the same way, and sooner

The tree's `aicsemi,aic8800-bt` was a hint the driver read for its quirks, and it could not say
more: one board ships two radios and the stock tree names neither. The change is folded into the
serdev patch and the three bdaddr patches that carry it: every controller serdev binds is waited for
the same way, its address read from what it reports, and the node's string left carrying only what
serdev needs to bind on. The wait's beat went 500 ms to 100 ms.

Setup is the delta from `H4 registered` to `MGMT ver`. A kexec'd kernel's `dmesg` carries the kernel
it replaced and these boxes have no RTC, so no wall time orders two boots; the delta is what means
anything.

| Box   | Kernel  | Entry  | Boots | Setup         |
| ----- | ------- | ------ | ----- | ------------- |
| R69-1 | 6.1.172 | reboot | 10    | 0.564–0.579 s |
| HK1   | 6.1.172 | reboot | 10    | 0.554–0.569 s |
| R69-1 | 6.12.69 | kexec  | 6     | 0.545–0.559 s |
| HK1   | 6.12.69 | kexec  | 6     | 0.537–0.548 s |
| R69-1 | 7.3.10  | kexec  | 5     | 0.548–0.577 s |
| HK1   | 7.3.10  | kexec  | 5     | 0.538–0.595 s |
| H313  | 6.18.69 | kexec  | 5     | 0.562–0.818 s |
| H313  | 7.3.10  | kexec  | 5     | 0.727–0.762 s |

52 boots, every one `UP RUNNING` and powered, `syncing controller` once and `no steady answer`
never; the R69-1's 6.12.69 boot logged no command timeout at all. A 6.12 round cycles back through
the default between its boots, because a kexec'd 6.12.69 cannot kexec (`docs/todo/rk35xx.md`).

The unpatched beat on the same boxes: 2.547 and 2.584 s on the R69-1's 7.3.10 with the package's own
module, 2.550 and 2.584 s on the H313's own 6.18.68. 6.1 was measured patched only; its control is
the arithmetic, five beats of 500 ms against five of 100.

The H313 measures 0.1 to 0.2 s above the two Rockchip boxes on both of its kernels, and nothing here
says why.

Untested: the x98h and the H96 Max RK3528, the only other boards whose tree carries the compatible;
neither is here.

The folded patches re-measured it: three boots a row each, 0.539–0.570 s on the two Rockchip boxes'
6.1.172 and 6.12.69, 0.540–0.603 s on the HK1's 7.3.10, 0.615–0.632 s on the H313's 6.18.69 and
0.754–0.762 s on its 7.3.10 — 21 boots, every one `UP RUNNING`, inside the ranges above.

## 2026-12-20 — the tree names no radio

The node carried `aicsemi,aic8800-bt`, which the factory tree does not say: dtx wrote it from the
radio's SDIO ID and three boards' patches wrote it by hand. A board shipped with the other radio
would carry a node for a chip it does not have.

serdev would not create a device for a UART child that names no compatible, nor bind one to a driver
that did not match it — `of_serdev_register_devices()` and `serdev_device_match()` in
`drivers/tty/serdev/core.c`, the latter under its own `TODO: platform matching`. Mainline has no
generic binding to take: `Documentation/devicetree/bindings/net/bluetooth/` holds 21 chip-specific
bindings and `bluetooth-controller.yaml`, which fixes the node name and `local-bd-address` only, and
upstream `hci_h4.c` has no serdev driver at all.

So `tty-serdev-bind-a-port-with-no-compatible`, on every kernel line the serdev patch ships on: a
child mainline already names `bluetooth` gets its device whatever it says the chip is, and a driver
setting `probe_unnamed` claims one no table matches. `hci_h4`'s serdev driver is that driver, and
has no match table. Rockchip's 6.1 differs in three lines — `struct device_driver *drv` without
`const`, `of_get_property()` for the compatible, and no `shutdown` in the driver struct — so the
patch has a 6.1 and a 6.12-and-up variant, as `bluetooth-hci-h4-serdev` does.

The node keeps its reset and wake lines and its `max-speed`, and dtx still writes it from the stock
tree's own Bluetooth wiring. `max-speed` still comes from the radio's SDIO ID, and HCI reports no
baud to replace it with (`docs/todo/generic-image.md`).

## 2026-12-20 — the first kexec, and what it broke

The R69-1, which carries the radio: kexec'd into the new 6.1.172 image with its new tree, serdev
created `serial0-0` for the node that names no compatible — ✅ 2026-12-20, the live node carrying
only `max-speed` — and no driver claimed it. Two defects, both fixed before the second kexec:

- Rockchip's 6.1 sets `serdev->dev.of_node` directly where 6.12 and up call `device_set_node()`, so
  `dev->fwnode` is NULL there. The first cut read the fwnode on every kernel: the device appeared
  and stayed unbound. The 6.1 variant now reads `dev->of_node`.
- Nothing autoloaded `hci_uart`. Its alias came from the match table the tree no longer names, and
  the port's modalias is `of:NbluetoothT(null)`, so `hci_h4` carries that `MODULE_ALIAS`. It reaches
  `modules.alias` only through `depmod`, which the image's postinst runs; a hand-swapped `.ko` needs
  it by hand, as the test did.

The second kexec ✅ 2026-12-20: `hci_uart` resolved on the port's alias, `hci0` came up
`8A:00:33:65:64:B7`, powered, no command timeout, and setup was 0.559 s — the AIC8800's address
written by the driver, which keys on the address the controller reports and on no string. The box
went back to its default and its own module afterwards.

The 6.12-and-up variant proved itself on the HK1, ✅ 2026-12-20 on 6.12.69: `hci_uart` loaded by
itself on the port's alias, `serial0-0` bound to `hci_uart_h4`, `hci0` up with no command timeout
and setup 0.544 s. Its address stayed `68:8F:C9:E1:CF:00`, the eFUSE's, because that controller's
own has the I/G bit clear — the driver's test is what the controller reports, and the two boards
answer it differently.

And 7.3 on both families, ✅ 2026-12-20: the R69-1 on `7.3.10-tvb-rk35xx-next2`, 0.553 s and
`8A:00:33:65:64:B7`; the H313 on `7.3.10-tvb-sunxi64`, 0.761 s and `88:00:D4:D4:3A:B3`. The R69-1's
first 7.3 kexec reset the box to its default: the test handed a mainline kernel the vendor tree's
`board.dtb`, where that kernel boots `next2/`'s.

Not booted: 6.18, whose tip moved to 6.18.70 and so has no modules on any box; and the x98h and the
H96 Max RK3528, which are not here. All three boxes are back on their defaults with their own
modules.

## 2026-12-21 — the baud the tree does not name

`bluetooth-hci-h4-baud-ladder` joins the serdev and bdaddr patches on all five kernel lines, after
them: the bdaddr patch renames `h4_serdev_setup`, and the ladder walks the rates inside what it
leaves behind. When the tree names no `max-speed` it tries eight rates — 1500000, 921600, 3000000,
4000000, 1000000, 460800, 230400, 115200 — one short `HCI_RESET` each, and keeps the first that
answers; when none answers it syncs at 1500000, which is what happens today while the Wi-Fi driver
is still powering the chip up.

Every rung is on the tty layer's own table (`drivers/tty/tty_baudrate.c:21`), and each is one the
trees we sweep or mainline's serdev BT drivers use: NXP opens at 115200 and the chip then names 3M
or 4M (`btnxpuart.c:79-81`), QCA's table reaches 3500000 (`hci_qca.c:1306`), Armbian's RK3399 and
RK3588 trees and LibreELEC's Allwinner H6 carry 4000000 and 1500000. None of them probes: all three
families take the rate from the chip or from the tree.

The unified card is what needs it. It detects no radio, so its tree names no speed, and
`hci_uart_setup` then sets no rate at all and the controller never answers.

Two boots on the R69-1, ✅ 2026-12-21 on 6.1.172, the tree's `max-speed` deleted with `fdtput -d`:
`Bluetooth: hci0: no baud in the tree, running at 1500000`, on the first rung, `hci0` up
`8A:00:33:65:64:B7`, setup 0.571 s. Its own tree on the same build: no such line, setup 0.567 s —
inside the 0.539–0.762 s the earlier twenty-one boots measured. The box went back to its default and
its released module afterwards.

All five kernel lines build with it, ✅ 2026-12-21: the ladder's line is in each `hci_uart.ko` —
`6.1.172-tvb-rk35xx`, `6.12.69-tvb-rk35xx`, `7.3.10-tvb-rk35xx-next2`, `6.18.70-tvb-sunxi64` and
`7.3.10-tvb-sunxi64`. The boot that reaches it ran on the first alone.

The `sdio=` facts stay. The owner's call, 2026-12-21: a board's own tree keeps the rate measured for
its radio, and the unified card needs none — `dtx_stock_facts` reads only the SWT6621S's antenna, so
its tree names no baud and the ladder finds it. The two `max-speed` rules in
`tools/dtxpy/bases/facts.defaults.conf` are not dropped: on a board whose chip is not yet powered
when `hci_uart` probes, eight rungs would each cost their full 150 ms before the sync that succeeds
anyway, while the rule starts it at once. The item in `docs/todo/generic-image.md` that wanted the
radios' facts moved into their drivers is deleted with the decision.

Measured, ✅ 2026-12-21, the R69-1 on the released 6.1.172-12: **the chip answers at 1500000 and at
no other rate.** Each of the ladder's other seven rungs, written into the box's own tree as
`max-speed` and kexec'd with the installed kernel, gave `command 0x0c03 tx timeout` through the
whole loop and then `no steady answer from the controller`. The rungs past the first are therefore
speculation about a radio we do not have; they cost nothing while the first works, and about 1.2 s
when it does not, which is a Bluetooth that is down anyway.

The first attempt at this measured nothing, and the mistake is worth naming: a tree from this
working tree gives the Bluetooth node no compatible, and a released kernel's serdev core skips such
a child. Seven kexecs then produced no serdev device, no `hci_uart` and no verdict, and every rate
looked dead. A tree from here boots only on a kernel carrying
`tty-serdev-bind-a-port-with-no-compatible`; on a released one, measure with the box's own tree and
change only the property under test.

## 2026-12-21 — the line that announced a timeout that did not come

`syncing controller, a command timeout here is expected` is now `syncing controller`, in the two
serdev patches that add it and the three bdaddr patches that hold it as context — all five had to
change together. The clause was true while the chip was still powering up and false on a healthy
boot: the R69-1's 6.12.69 boot of 2026-12-20 logged no command timeout at all, its setup 0.559 s,
five beats and none of a timeout's two seconds. A timeout the core does log names itself,
`command 0x0c03 tx timeout`, so nothing is lost by dropping the promise.

All five kernel lines rebuilt with it, ✅ 2026-12-21: each `hci_uart.ko` carries
`%s: syncing controller` and no trace of the clause.

## 2026-12-22 — Bluetooth bound beside its SDIO radio; the ladder gone

The owner's call: no baud ladder, and the radio named in the kernel from its SDIO ID, not by U-Boot
(enumerating there needs the radio powered, and its reset line and 32 kHz pin are the board's).

- `linux/tvbian/common/mmc-sdio-find-the-entry-a-present-function-matches` (a `6.1/` copy, whose
  `sdio_func.h` context differs): `sdio_find_id()`, the first entry of an ID table an enumerated
  function matches. The SDIO bus is private to the mmc core, so a UART driver could not look.
- `bluetooth-hci-h4-rate-from-the-sdio-radio` replaces `bluetooth-hci-h4-baud-ladder`: `hci_h4`'s
  probe defers until a function in its table enumerates and runs at that entry's rate; the tree's
  `max-speed` is no longer read. The table holds `c8a1:0082` at 1500000, measured on the R69-1
  2026-12-21. The AIC8801, `5449:0145`, is left out: its Bluetooth was never seen working.
- Gone with it: the facts' two `max-speed` lines and the 6.1 board patches' `max-speed`; their
  `bluetooth` child stays, empty, for serdev to create.
- All five kernel lines apply at `-F0`, against Rockchip's `develop-6.1` and `develop-6.12` and
  stable's 6.18.y and 7.3.y as fetched today; `checkpatch.pl --strict` clean on all four new files.

The oops on the HK1's next2 7.3.10 today (`serdev_drv_probe` → `h4_serdev_remove`, NULL at `0x10`)
was a mixed stack, not these patches. The kexec swapped only the Image, so the released
`hci_uart.ko` ran on a serdev core whose `tty-serdev-bind-a-port-with-no-compatible` puts
`probe_unnamed` before `probe` in `struct serdev_device_driver`: the core read the module's `remove`
as its `probe`, with no drvdata yet, and `hu->hdev` sits at `0x10`. The released module loaded
because the kexec kept the installed tree, which still names `aicsemi,aic8800-bt`. A kernel whose
patches change a struct its modules use is tested with the new tree and the new modules.

On the H313, ✅ 2026-12-22, kexec'd by `kexec_once.py` from its default (released 6.18.70-1) with
the working tree's `board.dtb` and the build's `hci_uart.ko` inserted, on `sunxi64` 6.18.70 and on
`sunxi64-next` 7.3.10: `serial0-0` (`of:NbluetoothT(null)`) bound by `hci_uart_h4`, `hci0`
`UP RUNNING` 2 s after the insert at `88:00:D4:D4:3A:B3`, as on the released kernel, company
ID 2875. `hciconfig hci0 name` fails with an I/O error on the released kernel too. The deferral, on
7.3.10: with `aic8800_fdrv` and `aic8800_bsp` removed and the SDIO host (`4021000.mmc`) unbound, the
insert left `serial0-0` in `devices_deferred` as "no SDIO radio it knows"; rebinding the host bound
it at once, one `0x0c03` timeout while the chip was unpowered, then `UP RUNNING` once `aic8800_fdrv`
loaded. No oops on either kernel.

On the HK1, ✅ 2026-12-22, kexec'd from its default (released 6.1.172-12) the same way, on `rk35xx`
6.1.172, `rk35xx-next` 6.12.69 and `rk35xx-next2` 7.3.10, each with its own tree from here: no
`hci_uart` loaded until the insert, then `serial0-0` bound by `hci_uart_h4` and `hci0` `UP RUNNING`
2 s after it at `68:8F:C9:E1:CF:00`, as on the released kernel, company ID 2875; no oops. On 7.3.10
the insert needs `pwrseq-core` loaded first, as it needs `btrtl` and the rest on every line. All
five kernel lines are now proven on a box.

## 2026-12-23 — every AIC8800 and AIC8801 in `hci_h4`'s table

- The table now holds every ID radxa's `aicwf_sdio.c` (`d0b8883`) takes: `5449:0145` (AIC8801),
  `c8a1:c08d` (DC), `c8a1:0082` (D80, D40L), `c8a1:9081`–`9086` (D80N, D80LN, D80WN, D40N, D40LN,
  D40WN), `c8a1:2082` (D80X2). All at 1.5 Mbaud, `H4_AIC_BAUD`: the rate AIC's own tools open the
  port at (`bt_test.c`, `stack_example.c`: `BAUDRATE 1500000`), measured on the D80 only.
- The owner's call: the AIC8801 is assumed to work as the D80 does, its company ID 2875 included.
  The H96 Max RK3528 unit that carries it will not be seen again, so its todo is gone. Only the D80
  is ✅; the rest are 🟡 by the vendor's tools.
- ✅ On the H313, kexec'd from its default (released 6.18.70-1) to `sunxi64-next` 7.3.10 with the
  ten-entry `hci_uart`: `serial0-0` bound by `hci_uart_h4`, `hci0` `UP RUNNING` 2 s after the insert
  at `88:00:D4:D4:3A:B3`, company ID 2875, no oops. All five kernel lines' modules carry the ten
  IDs.
