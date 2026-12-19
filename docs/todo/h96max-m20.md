# H96 Max M20: what is left

The board's open items.

Ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high, medium, low.

## High

- [ ] **HDMI reports no phantom connects with nothing plugged in**: at boot the M20's HDMI-A-1 flips
      between connected and disconnected about every 0.27 s with no EDID, about 10 times per greeter
      run, then settles to disconnected (2026-12-18, 6.18.68 released and debug, cold boots and
      after a kexec; the owner confirms no sink is attached). After boot, 100 status reads 0.1 s
      apart all read disconnected; the kernel logs nothing about the hotplugs. It ends the greeter
      (`desktop.md`). Next: the HPD source's filter and pin setup in `meson_dw_hdmi`, set against
      the vendor 4.9 kernel's; then the same boot on the vendor kernel.

## Medium

- [ ] **Wi-Fi stays on 2.4 GHz.** Not mt76: both bands join, and `0013` reloads the firmware for a
      switch between the access point's two BSSIDs. The box's network pins `bssid=` to the 2.4 GHz
      radio, and with no `bgscan` nothing re-picks once joined. Next: the SSID alone plus `bgscan`,
      then time a band switch, which `0013` costs about 6 s.
- [ ] **Sluggish.** Idle, zram and CMA sat unused for 8 h 26 min, 2026-10-20, which says nothing
      about load. Play 4K and watch `vmstat 1` and `CmaFree` together.
- [ ] **Wake the H96 Max M20 from `s2idle` on its Bluetooth remote**, its only remote. The SDIO
      interrupt carries the wake but `meson-gx-mmc` never arms it as a wake source, and `btmtksdio`
      keeps the card powered only in runtime suspend. The other route is the combo chip's host-wake
      GPIO 100, which needs the chip-side pin for the low-power command. Until one works, the M20's
      keys ignore suspend and poweroff. For the GPIO route, `irq-meson-gpio` now lets a GPIO
      interrupt wake (`linux/tvbian/amlogic/general-irqchip-meson-gpio-allow-wakeup`, in `meson64`).

## Low

- [ ] 👤 **A sink that answers DDC on the HDMI port**, to read the EDID and DDC/CI through `i2c-ddc`
      now that it has no pin group of its own: on 2026-12-18 the attached sink answered neither at
      0x50 nor at 0x37, on the old tree or the new.
- [ ] **Unbrick from the mask ROM.** Needed only once the eMMC's bootloader is gone; the factory
      U-Boot's burning gadget covers every other path. A USB-boot BL2 from
      `stock/h96max-m20/loader-stages/bl2.sign` and `acs.bin` (format v3), repacked with `gxlimg`
      and committed beside the board as Rockchip's `maskrom_loader.bin` is; then `amlcmd` loads it
      and U-Boot, which takes bulk writes and BL2's USB stage — `pyamlboot` has both. Safe to try:
      `amlcmd set_usb_boot 2` enters the ROM, a power cut leaves it.
- [ ] ⚡ **The tree's `memory@0` `reg` of 2 GiB**, which `board.patch` writes against the tree's own
      design (worklog 2026-11-12: no size, U-Boot writes `reg` at boot). It came with the
      translation (2026-11-13), unexplained; a kexec, with no U-Boot to write it, is the likely
      reason. Probe: the tree without it by `kexec_once.py --tree`; if the kexec then finds no
      memory, `kexec_once.py` copies the running `reg` into the tree, and the line goes.
- [ ] 👤 **The LED asleep and off, against stock**: `power` lit while up matches stock's level
      (`dtb.md`). Asleep (`systemctl suspend`) and after `poweroff`, neither ours nor stock's was
      looked at; ours should go dark, with no LED hook and no `retain-state-shutdown`. Seen as
      wanted, nothing to do; else the board's LED hooks.
- [ ] ⚡ **Is GPIOX_17 in `sdio_pwrseq` needed?** The factory's `bt-dev` `gpio_en` was folded into
      the Wi-Fi's power sequence as a second reset, read from the tree, never measured. Probe: a
      tree with GPIOX_6 alone, by `kexec_once.py --tree`; Wi-Fi and `hci0` up, then again after a
      warm reboot. Kept if either fails, and its comment then says which.
- [ ] **The MT7668S's known gaps** in mainline mt76, as its patches list them.

## Appendix: SCPI after a kexec

- The record: SCPI's version request timed out (-110, "incorrect or no SCP firmware found"), and an
  SCP reply landed after `scpi_probe` had set `scpi_info` to NULL but before its devm action freed
  the channels: `scpi_handle_remote_msg` reads `scpi_info->is_legacy`, the NULL at 0x8.
- Candidate fix, not staged, the bug not reproduced:
  `devm_release_action(dev, scpi_free_channels, scpi_drvinfo)` before `scpi_info = NULL` in that
  error path.
- Not reproduced: 12 kexecs into 7.3.8 from 7.3.8, SCPI up each time; test kernels failing the probe
  and sending a request left to time out just before clearing `scpi_info`, then sleeping 50 ms, got
  no late reply and no crash.
- Closed 2026-12-15: six kexecs from 6.18.68-1 into 7.3.9 that day came up past SCPI's probe, on the
  network each time.
