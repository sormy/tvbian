# swt6621s — driver patches

The SWT6621S Wi-Fi/BT driver from KickPi's Linux SDK, `rk356x-linux-2026092909`: the vendor's
`2.0.260303.eb237de` drop and KickPi's fixes on it, kept pristine in
[sormy/swt6621s](https://github.com/sormy/swt6621s), branch `kickpi-rk356x-linux-2026092909`.
`packages/modules/swt6621s` pins it, applies these patches in the order it lists them and builds it
for every Rockchip kernel. The vendor publishes no driver, so none has an upstream to go to.

The first five make the drop build here, the way our builds did before:

| Patch  | Source     | Change                                              |
| ------ | ---------- | --------------------------------------------------- |
| `0017` | retro98boy | Builds on 6.1                                       |
| `0018` | retro98boy | Bluetooth platform device always registered         |
| `0019` | retro98boy | No GPIO numbers hardcoded                           |
| `0020` | ours       | `Kbuild` beside the vendor's SDK `Makefile`         |
| `0021` | retro98boy | Firmware subdirectory, board-named file tried first |

retro98boy's are his commits to his archived import of the same drop, as he wrote them; `0021`
leaves out its `Makefile` hunk, which `0020` carries. The rest fix the driver:

- `0002` — uplink latching at 6 Mbit/s until re-association. Sent to retro98boy's import as
  [PR #1](https://github.com/retro98boy/swt6621s-archived/pull/1).
- `0003` — driver chatter filling the kernel error log. Sent to retro98boy's import as
  [PR #2](https://github.com/retro98boy/swt6621s-archived/pull/2).
- `0006` — the Bluetooth driver fails to build on 6.11 and later: `platform_driver.remove` returns
  void, and `class_create()` takes no module.
- `0007` — nothing can load the drivers on demand: the SDIO id table is never exported, and the
  Wi-Fi and Bluetooth drivers have no alias for the platform devices they bind. Exports the table
  and adds both aliases, so udev loads all three as the card and its devices appear.
- `0013` — a chip exception's recovery reloads the chip through the boot device; when that device
  failed to probe, it dereferenced NULL and the oops rebooted the box. Recovery is refused instead:
  the radio stays down, the box up.
- `0014` — with no address passed and none in the chip's eFUSE, the driver drew a random one each
  probe: a new host on every boot. It takes the SoC serial's low bytes under its own `fe:fd:fc`
  instead, random only without a serial.
- `0015` — the board-named firmware the driver tries first is optional, the generic file its
  fallback; asked for as any other, each absent one logged a load failure though the radio came up.
  It is asked for with `firmware_request_nowarn()`.
- `0016` — the firmware answers `SKW_CMD_GET_STA` with 172 bytes of the driver's 385, everything to
  the receive rate. The driver warned on each poll and reported the missing airtime and inactive
  time as zero; it now fills only what the reply carries and reports a short reply once. The reply's
  length comes back while the command lock is still held, so a later command cannot change it.
- `0022` — the vendor ships an NV file for each Bluetooth antenna layout, `_SHARE` (shared with
  Wi-Fi, TDD coexistence) and `_ALONE` (its own, FDD), and its driver picks one at build time. The
  tree's `bt_antenna` (1 shared, 2 standalone) picks it instead. Unset or unknown is shared, with a
  warning.
- `0023` — `struct skw_tlv` ends in a zero-length array, which `FORTIFY_SOURCE` sizes as 0 bytes:
  each `skw_tlv_add` warned of a field-spanning write and tainted the kernel at probe. A flexible
  array keeps the layout. Seen only where the kernel has `FORTIFY_SOURCE`.
- `0024` — a pure TCP ACK goes to the driver's fifth TX list, one index past the netdev's four
  queues; at the list's high threshold the transmit path stopped "that queue" through the netdev and
  wrote a stopped bit into memory beside the queue array. The list is internal — it drains with the
  BE pass — so the stop is skipped for it. An overflowing list keeps no bound, as before.

## Mainline

`0008`–`0012` port the driver to mainline 7.3 for `rk35xx-next2`, each change guarded by the release
that made it, so the one series builds for the vendor kernels too:

| Patch  | Mainline change                      |
| ------ | ------------------------------------ |
| `0008` | Namespace strings, padded copies     |
| `0009` | GPIO descriptors, module source path |
| `0010` | cfg80211, timer and wakeup APIs      |
| `0011` | No one-shot flag without a thread    |
| `0012` | Per-CPU TX workqueue named           |

The GPIO port reads a tree's mainline names (`reset`, `host-wake`, `chip-wake`) and, on a kernel
that still has `of_get_named_gpio`, a vendor tree's `gpio_chip_en`, `gpio_host_wake` and
`gpio_chip_wake`; a vendor tree's SDIO power sequence also holds the reset line, which both drive.
It keeps raw handshake levels and shares the active-low reset with MMC power sequencing. Numeric
GPIO and debug overrides are refused. From 7.3 cfg80211 supplies transmit cookies and the driver
keeps them through firmware commands; before it, the driver makes its own. A receive address it
cannot configure is refused.

On the H96 Max 3518, 3518D and M2 Plus, Wi-Fi associates and Bluetooth comes up on 6.1, 6.12 and
7.3.
