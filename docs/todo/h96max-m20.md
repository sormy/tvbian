# H96 Max M20: what is left

The board's open items.

- [ ] 👤 **The root file system has room**: it filled to 100% on 2026-12-14, 62 MB free,
      `video.py`'s leftover scratch removed to reach 1.2 GB; `/root` holds 4.9 GB no session claims:
      `/root/aml-work` 3.6 GB, `/root/.debug` 867 MB.
- [ ] **The M20 on a kernel with simpledrm built in**: its installed 6.18 and 7.3 kernels predate
      `ebcee32`; simpledrm, a module, binds U-Boot's framebuffer after meson-drm, a second card
      whose 720x576 output labwc drives. 7.3.8 built 2026-12-12, by kexec, has one card.
- [ ] **Wi-Fi stays on 2.4 GHz.** Not mt76: both bands join, and `0013` reloads the firmware for a
      switch between the access point's two BSSIDs. The box's network pins `bssid=` to the 2.4 GHz
      radio, and with no `bgscan` nothing re-picks once joined. Next: the SSID alone plus `bgscan`,
      then time a band switch, which `0013` costs about 6 s.

- [ ] **A kexec into 7.3.8 comes up past SCPI's probe**: a pstore record of unknown date holds a
      7.3.8 boot's NULL dereference 2.6 s in, `scpi_handle_remote_msg` from
      `platform_mhu_rx_interrupt`: an SCP reply after SCPI's probe gave up. See the appendix.
- [ ] **System-wide `perf` leaves the box running**: on 6.18.68-1 the box reset twice during a
      `perf record -a` over a Sunshine stream, at about 00:00 and 00:05 UTC on 2026-12-15. The
      second left a soft lockup on CPU 0 (`kworker/0:2`, 22 s) and a panic in pstore, after two
      `thermal_zone0` reads failed with -110. Per-process `perf` ran fine. Not retried: the eMMC's
      restore is not proven.
- [ ] **Sluggish.** Idle, zram and CMA sat unused for 8 h 26 min, 2026-10-20, which says nothing
      about load. Play 4K and watch `vmstat 1` and `CmaFree` together.

- [ ] **Unbrick from the mask ROM.** Needed only once the eMMC's bootloader is gone; the factory
      U-Boot's burning gadget covers every other path. A USB-boot BL2 from
      `stock/h96max-m20/loader-stages/bl2.sign` and `acs.bin` (format v3), repacked with `gxlimg`
      and committed beside the board as Rockchip's `maskrom_loader.bin` is; then `amlcmd` loads it
      and U-Boot, which takes bulk writes and BL2's USB stage — `pyamlboot` has both. Safe to try:
      `amlcmd set_usb_boot 2` enters the ROM, a power cut leaves it.

- [ ] **The MT7668S's known gaps** in mainline mt76, as its patches list them.

- [ ] **Wake the H96 Max M20 from `s2idle` on its Bluetooth remote**, its only remote. The SDIO
      interrupt carries the wake but `meson-gx-mmc` never arms it as a wake source, and `btmtksdio`
      keeps the card powered only in runtime suspend. The other route is the combo chip's host-wake
      GPIO 100, which needs the chip-side pin for the low-power command. Until one works, the M20's
      keys ignore suspend and poweroff.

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
