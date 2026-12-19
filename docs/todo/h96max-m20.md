# H96 Max M20: what is left

The board's open items.

Ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high, medium, low.

## High

- [ ] **IPv4 lost after Wi-Fi rejoins**: Wi-Fi rejoins, but every DHCPv4 try then gets no lease
      while IPv6 keeps working; `nmcli con up` on the same connection gets a lease at once. Seen
      twice on 2026-12-19, by its journal: on 6.18.68 at 06:12:06 UTC after the access point's
      switch to 5260 MHz (DFS) cost the beacons, lost for 30 min; on 7.3.9 at 11:29:17 UTC after a
      disconnect the box made itself (reason 4), with no channel switch logged.
      `iw dev wlan0 disconnect` under NetworkManager kept IPv4 and drew no DHCP traffic, but the
      journal showed nothing of it either (7.3.10, 2026-12-19). Next: a drop long enough that
      NetworkManager restarts DHCPv4, with `tcpdump` (now installed) capturing it.

- [ ] **HDMI reports no phantom connects with nothing plugged in**: at boot the M20's HDMI-A-1 flips
      between connected and disconnected about every 0.27 s with no EDID, about 10 times per greeter
      run, then settles to disconnected (2026-12-18, 6.18.68 released and debug, cold boots and
      after a kexec; the owner confirms no sink is attached). After boot, 100 status reads 0.1 s
      apart all read disconnected; the kernel logs nothing about the hotplugs. It ends the greeter
      (`desktop.md`). Next: the HPD source's filter and pin setup in `meson_dw_hdmi`, set against
      the vendor 4.9 kernel's; then the same boot on the vendor kernel.

## Medium

- [ ] **The journal stops recording**: on the M20, 7.3.10 entered by kexec, the last entry was at
      14:03:10 UTC while the box ran on, NTP-synced, to 16:34 and later (2026-12-19). Next: whether
      journald runs and writes to its RAM journal, and `tvb-journal-spill`'s state.

- [ ] **A hang nothing recovers**: `cap-sdio-irq` on the MT7668's host (as the factory caps ask)
      hangs the box at boot, and neither the soft and hard lockup detectors nor `tvb-base`'s trial
      guard reset it; pstore stays empty (2026-12-19, its worklog). The tree ships without it; the
      hang itself breaks "nothing needs a reboot to recover". Next: the meson watchdog armed by
      systemd (`RuntimeWatchdogSec`) and the same kexec, then serial to see where it stops.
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
- [ ] 👤 **The LED asleep and off, against stock**: `power` lit while up matches stock's level
      (`dtb.md`). Asleep (`systemctl suspend`) and after `poweroff`, neither ours nor stock's was
      looked at; ours should go dark, with no LED hook and no `retain-state-shutdown`. Seen as
      wanted, nothing to do; else the board's LED hooks.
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
