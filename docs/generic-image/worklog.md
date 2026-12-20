# Generic image worklog

## 2026-12-18: a prototype tree, one box a family

The tree the generic image would boot, made as U-Boot would make it: `dtcx2 translate` on the
board's own `factory_board.dtb` with the target's rules, defaults and fixes, and no `board.patch`.
Entered by `kexec_once.py --tree` beside the board's own tree on the same kernel, then compared by a
device inventory (links, Bluetooth, LEDs, inputs, connectors, sound, cpufreq, GPU, video engines,
regulators, kernel errors) and `probe.py`.

First pass, H313: the translated root had no `compatible`, as the vendor's `sun50iw9` has no
mainline name. `sun50i-cpufreq-nvmem` keys on `allwinner,sun50i-h616`, so the H616 defaults now name
the SoC at the root (930d7e2).

### H96 Max H313: `6.18.68-tvb-sunxi64`

Its own tree as the default booted it, up 10 hours; then a kexec into the prototype from it.

| Block                  | Own tree           | Prototype                |
| ---------------------- | ------------------ | ------------------------ |
| model                  | the board's        | `sun50iw9`               |
| Wi-Fi                  | up                 | up                       |
| Bluetooth              | `hci0`             | none: the radio's chip   |
| LEDs                   | `power`, `standby` | the same                 |
| IR keymap              | `rc-h96max-h313`   | `rc-empty`               |
| sound, connectors, GPU | all present        | the same                 |
| cpufreq                | to 1344 MHz        | the same                 |
| regulators             | AXP1530's five     | the same                 |
| kernel errors          | 0                  | 0                        |
| `probe.py`, 48 options | —                  | the same, IR's NEC aside |

The writeback connector read `unknown` on the prototype until probed, then `connected`: runtime
state, not the tree. The bank supplies of PF, PH and PI and the eMMC's `vqmmc` are absent, the
voltages the same (`PIO_POW_VAL`).

### HK1 RBOX K8S: `7.3.9-tvb-rk35xx-next2`, build of 2026-12-18 07:16

Both trees entered by kexec from the 6.1 default, the kernel `/var/tmp/vmlinuz-test`. `probe.py` did
not run: it needs `v4l2_request.py` beside it, not copied.

| Block         | Own `next2` tree                          | Prototype                       |
| ------------- | ----------------------------------------- | ------------------------------- |
| model         | the board's                               | `Rockchip RK3528 Box Board`     |
| Wi-Fi         | up                                        | up                              |
| Bluetooth     | `hci0`                                    | none: the radio's chip          |
| LEDs          | `display`, `display::colon`, `pwr-*`, mmc | no `display`: the front panel   |
| IR keymap     | `rc-hk1-rbox-k8s`                         | `rc-empty`                      |
| Ethernet PHY  | probes                                    | probes; its LED pins refused    |
| kernel errors | 10                                        | 14: the PHY LED pins on UART3's |

The four new errors are mainline's `fephym0-led-*` groups on pins the vendor gives to UART3. Since
then (b72c571e), a pin state taken from mainline is dropped where an enabled node's own state muxes
one of its pins, so the prototype no longer has these groups.

### H96 Max M20: `6.18.68-tvb-meson64`

The prototype was translated after the GXL defaults gained the critical trip and the CMA pool, and
after `hdmi-connector` gained the DDC. Against the board's own tree, it still differs in:

- the model and `compatible`;
- Ethernet, its MDIO mux and IR enabled, though this box fits none of them;
- the two vendor LEDs in place of `power`;
- `cap-sdio-irq` kept;
- the radio's Bluetooth enable missing from the power sequence;
- USB `dr_mode` `otg`.

The own tree's inventory read normally (Wi-Fi, `hci0`, the `power` LED, HDMI, sound, cpufreq, the
video engines, 5 kernel errors). `probe.py` was not run: this kernel can hang under decode load.

The prototype, entered by kexec from the default, hung the box: no network or SSH for 15 minutes,
and no trial-guard reboot, so the kernel likely stopped before userspace or with it. A power cycle
brought it back on the default. pstore was empty. The cause is not measured; the todo names the next
probes.

## 2026-12-18 — patches stop restating the confs

- Ten kernel patches commented or moved a value the translator's conf or the target's defaults
  already write, with its reason there: the RK3528 next2 `esmart_lb_mode` and the HK1's watchdog,
  the M20's critical trip and `stdout-path`, and the H313, TX1 and X98H nodes the Allwinner
  translation enables. Those hunks are gone, 1 to 6 a patch; the X98H also lost three that only
  reordered properties.
- Nine compiled trees are byte-identical to the last commit. The X98H's differs in two phandle
  numbers and that order, the same by `semdiff.py`. `tests/dtcx2_boards.py`: all ten `same`.

## 2026-12-18 — where a 5.4 image keeps `sys_config`

- The X98H's flashing image, `backup/internet/`: its boot package (`sunxi-package`, at byte
  0x135800) holds `u-boot`, `monitor`, `dtbo`, `optee` and `dtb`. Item `dtb` is the kernel's tree,
  with no `sys_config` section; it does carry `hdmi_power0 = "aldo1"`.
- `sys_config` is a tree inside item `u-boot`, 0xd1a4c into it, 18558 bytes: under `/soc@29000000`,
  `power_sply@4500000c` (ALDO1 1.8 V, DLDO1 3.3 V), `key_boot_recovery@45000028` (`recovery_key` on
  PH9, by U-Boot's own phandle for the pin controller), an empty `gpio_bias`, and the U-Boot-only
  sections (`platform`, `target`, `card_boot`). The 4.9 U-Boot's merge writes the same sections
  without the unit address.
- The image also carries `sys_config.fex` as text, at byte 0xbe13.

## 2026-12-18 — `sys_config` into dtcx and dtcx2

- `dtcx2_translate` takes a `struct dtcx2_input`: the stock tree, and `sys_config`'s tree where the
  boot package keeps it apart. `dtcx2_stock_config` finds that tree inside item `u-boot`. CLI:
  `dtcx2 config <disk> <out>`, `dtcx2 translate <rules> <vendor> <out> [<config>]`. Python:
  `translate.py --config`, `sys_config.py`; `build-dtb.sh` passes a board's `factory_config.dtb`.
- The merge does what the 4.9 U-Boot does: each section the kernel tree lacks goes under its `/soc`,
  its unit address dropped. A pin's first cell is a placeholder (0x54 on the X98H, no node in either
  tree); it becomes the bank's controller by the conf's `config-pins pio L r_pio`.
- Two bugs on the way. libfdt checks a tree only 8-byte aligned and the X98H's sits 4-aligned in
  U-Boot: the scan checks an aligned copy of each header. dtcx2 wrote the recovery key's controller
  as a bare number: a `sys_config` pin has six cells where the 5.4 controller's `#gpio-cells` is 3,
  so `vendor_references` could not lay it out; the merge records the reference itself.
- The 4.9 rules now also drop `power_delay`, `charger0`, `fastboot_key`, `recovery_key` (U-Boot's)
  and `logical_start`. The H313 and TX1 translate unchanged.
- X98H: the patch loses the AXP voltages and the recovery key, 205 to 172 lines; `board.dtb` the
  same by `semdiff.py`. `tests/dtcx2_boards.py`: all ten `same`. `dtcx2 config` on an eMMC image
  holding the X98H's boot package returns the tree byte for byte.
- The `sysconfig` name clashed with Python's standard module of that name: `sys_config.py`.

## 2026-12-18 — the radio's chip by its SDIO ID

- Defaults keyed by an SDIO ID, `tools/dtcx/bases/sdio.defaults.conf`, read with every target's: the
  AIC8800 Bluetooth's compatible and 1.5 Mbaud for `c8a1:0082` (the D80, and the D40L, which
  enumerates as it) and `5449:0145` (the AIC8801, as the H96 Max RK3528's patch had it).
- A board's `sdio.conf` holds only IDs: the scan says the chip, never where it is wired. The node
  the default names is the `bluetooth` node the translation already writes from the vendor's rfkill,
  low-power or platform-data node.
- `translate.py` and `defaults.py` take `--sdio sdio.conf`; dtcx2 takes `dtcx2_input.sdio`, its CLI
  `--sdio vendor:device`, and `translate` moved to options (`--config` too). The rules blob's
  defaults carry `sdio = <vendor device>`; format 3 to 4, as an older dtcx2 would apply them all.
- Five patches lose their Bluetooth hunks: the H313's and X98H's, and the HK1's, R69-1's and H96 Max
  RK3528's next2. Each `board.dtb` the same by `semdiff.py`; `tests/dtcx2_boards.py` all ten `same`.
  dtcx2 on the X98H: no compatible without an ID, both properties with either.
- Left by hand: the vendor 6.1 trees' Bluetooth nodes, which their patches create whole, the factory
  tree having none to default into; and the power sequences' delays, which differ between boards
  with the same ID (200 ms after power-on on the H313, none on the X98H), so they are not the
  chip's.
- `sdio.conf` IDs are each from a box's `SDIO_ID` or a worklog of one, except the X98H's: its
  module's marking, the D80's ID.

## 2026-12-18 — facts in place of SDIO IDs

- `sdio.conf` folds into `board.conf` as `BOARD_FACTS`, space-separated `key=value` items:
  `sdio=c8a1:0082` today, a stock file's reading (`swt6621s.antenna=…`) next. `=` and not `:`, as an
  SDIO ID holds a colon itself.
- `bases/sdio.defaults.conf` is `facts.defaults.conf`, its lines keyed `<key=value>`. The rules blob
  carries the default's `fact` as a string; dtcx2's `dtcx2_input` takes fact strings, `--fact` on
  the CLI, in place of `struct dtcx2_sdio`. U-Boot writes the same strings for what it finds.
- `dtcx2_boards.py`: every board "same". `build-dtb.sh` rebuilds the six boards with facts with no
  drift from their committed trees.

## 2026-12-19 — every shipped tree's change since 2026-12-18, swept

`semdiff.py` of each `board.dtb` and `next2/board.dtb` at `02188393^` against today's; the memory
node's `reg`, which semdiff leaves to U-Boot, added by hand. Each change tested on its box, or on a
box of its family where the board is not here:

| Board (family)                    | Change                         | Tested                                   |
| --------------------------------- | ------------------------------ | ---------------------------------------- |
| 3518D, M2 Plus (RK3528)           | SWT6621S `bt_antenna`          | 3518D 6.1, 7.3; M2 Plus 6.1, 6.12        |
| 3518, M2 Plus next2 (RK3528)      | the same                       | the M2 Plus's, same chip and value       |
| H313 (H616)                       | no 200 ms Wi-Fi delay          | 10 kexecs, 3 reboots, 2 cold boots       |
| H313 (H616)                       | LED `color` dropped            | its translated tree booted, both LEDs    |
| TX1 (H616), not here              | LED `color` dropped            | the H313's, same SoC and LED driver      |
| M20 (GXL)                         | GPIOX_17 out of the power seq. | 10 kexecs, 2 cold boots, a U-Boot reboot |
| M20 (GXL)                         | no 2 GiB `reg`                 | U-Boot boots, 20 min of `stress-ng`      |
| M20 (GXL)                         | sound card `HDMI`              | booted, the source held at I2S           |
| R69-1, H96 Max RK3528 next2, X98H | bytes only                     | no change in meaning                     |

## 2026-12-19 — Rockchip: how a card could pick its SoC's U-Boot

Read in `rockchip-linux/u-boot` `next-dev` (1c535d6), the source the vendor SPLs come from:

- **The vendor SPL takes the first FIT configuration.** `fit_find_config_node()` returns the first
  configuration `board_fit_config_name_match()` accepts, and Rockchip's
  (`arch/arm/mach-rockchip/spl.c`) accepts every one: "Just empty function now - can't decide what
  to choose". A FIT with a configuration per SoC therefore always boots the first: routing needs
  code of our own, run where the SPL would start BL31.
- **ATAGs are left in DRAM at 2 MiB - 8 KiB** (`ATAGS_OFFSET` in `rk_atags.h`), a chain from
  `ATAG_CORE` (`0x54410001`). The SPL reads `ATAG_SERIAL` (`0x54410050`) from the stage before it,
  the DDR init: its `addr` is the debug UART's base, which differs by SoC (RK3528's `0xff9f0000`).
  DRAM starts at 0 on every Rockchip arm64 SoC, so a router can read the chain on any of them
  without touching a register the SoC may lack.
- **`ATAG_SOC_INFO` (`0x54410057`, `name` the SoC in hex, `0x3528`) is written in source only by
  RV1126's DDR driver.** Whether the closed DDR blobs of other SoCs write it is unknown. Next: dump
  the ATAG chain on the 3518 at its first boot of `u-boot-tvb-rockchip` (`md 0x1fe000`).

## 2026-12-19 — which ATAGs the RK3528 boxes' own loaders write, read from their idbloaders

Each `boards/<board>/factory_idbloader.bin` split by its header (the DDR init at the `0x78` entry,
the SPL after it) and its AArch64 code scanned for each ATAG magic built by `movz`/`movk` (none is a
literal):

| Board          | DDR init                 | Its tags                           | SPL's tags            |
| -------------- | ------------------------ | ---------------------------------- | --------------------- |
| 3518, 3518D    | `ddr-v1.11 … 56f70fd2ad` | CORE, SERIAL, BOOT1_PARAM          | CORE, SERIAL, BOOTDEV |
| M2 Plus, R69-1 | `ddr-v1.11 … 56f70fd2ad` | CORE, SERIAL, BOOT1_PARAM          | CORE, SERIAL, BOOTDEV |
| H96 Max RK3528 | `DDR V1.05 … 2eef4a672d` | CORE, SERIAL, DDR_MEM, BOOT1_PARAM | CORE, SERIAL, BOOTDEV |
| HK1            | `DDR V1.07 … 4fe5906c9d` | CORE, SERIAL, DDR_MEM, BOOT1_PARAM | CORE, SERIAL, BOOTDEV |

- No DDR init or SPL here builds `ATAG_SOC_INFO` (`0x54410057`): a router cannot count on it.
- Every DDR init writes `ATAG_SERIAL`, and the 3518's builds `0xff9f0000`, UART0's base, and
  `0xffa0xxxx` with `movz`/`movk`: the tag's `addr` is a per-SoC fingerprint. A code scan shows what
  the code can write, not what it left: the chain read at a first boot (`md 0x1fe000`) confirms it.

## 2026-12-19 — the Rockchip router: the SoC from MIDR_EL1 and CBAR_EL1

The owner chose hardware alone for the SoC: an ATAG is the loader's word, a register the chip's.

- **`MIDR_EL1` names the core, not the SoC**: the RK3528, RK3328 and RK3399 boot on a Cortex-A53. On
  the A53, `CBAR_EL1` holds the GIC's base, fixed per SoC: the pair names one.
- **Read on the 3518**, all four cores, by a module built against its 6.1.172 headers that prints
  both and refuses to load: `midr 0x410fd034 cbar 0xfed00000`. The base matches the tree's GIC
  distributor at `0xfed01000`.
- **The router builds its own BL31 handoff**, TF-A's version 1 as mainline's SPL fills it, and
  passes U-Boot's tree as the platform argument. The vendor SPL's own parameters may sit in SRAM,
  which the RK3528's BL31 overwrites (`0xfe48d000`, `0xfe490000`).
- **It runs uncached**: the vendor SPL turns the caches and MMU off before it jumps
  (`spl_cleanup_before_jump`), so the router copies with aligned accesses only, then invalidates the
  I-cache.
- **Built**: `u-boot-tvb-rockchip`'s FIT holds only the router, at `0x0a000000` (576 B of code, its
  table 64 KiB on), and a tree for the SPL. Each BL31 segment in its table is byte-identical to
  binman's FIT at the same address; U-Boot loads at `0x800000` with its tree right after it,
  identical to binman's. Not yet booted.
- **The same on four more boxes**, all four cores each, on 6.1.172: the 3518D and the R69-1
  (RK3518), the M2 Plus and the HK1 (RK3528) read `midr 0x410fd034 cbar 0xfed00000`, as the 3518.
  The two chips are one SoC to the router. The H96 Max RK3528 was off the network. The row is in
  `src/u-boot-one/rockchip.conf`.

## 2026-12-19 — the wireless facts: SDIO in U-Boot dropped, the antenna read from stock's files

- **SDIO identification in U-Boot, written and dropped.** Two patches passed `checkpatch --strict`:
  the RK3528's SDIO clocks, and CMD5, CMD3, CMD7 and CMD52 reading each function's IDs from its CIS.
  Untried on a box: whether the radio answers before its reset line and 32 kHz clock are driven is
  unknown. The owner chose the drivers instead: a radio's quirks are its driver's, so `sdio=` facts
  go (todo). Linux keeps its SDIO bus private (`sdio_bus_type` is static), so a Bluetooth driver
  names its chip by what the controller reports, not by the SDIO ID.
- **What each `sdio=` fact sets**: the AIC8800's Bluetooth `compatible` and `max-speed`; the
  SWT6621S's 200 ms `power-off-delay-us`. The AIC8800's reset and address quirks already key on the
  compatible in `hci_h4`. The stock tree enables `wireless-bluetooth` only where Bluetooth is on a
  UART: `okay` on the R69-1 and HK1, `disabled` on the SWT6621S boxes.
- **The antenna is in stock's files.** Each factory image holds three NV files in `vendor`'s
  `/etc/firmware/`: `_ALONE`, `_SHARE`, and `SWT6621S_NV_SDIO.bin`, a byte copy of one. The copy is
  `_ALONE` on the 3518 and M2 Plus, `_SHARE` on the 3518D: each board's `BOARD_FACTS`. The two
  vendor files differ in bytes `0x20` and `0x24` alone, 1 in `_ALONE`, 0 in `_SHARE`.
- **Where**: `vendor` is a logical partition of the GPT's `super` (liblp metadata at `0x3000`), one
  129 MiB linear extent on the 3518, plain ext4: 4 KiB blocks, 32-byte group descriptors, extents of
  depth 0, `/etc/firmware` not hash-indexed (`debugfs` on the extracted partition).
- **`dtcx2_stock_facts`** reads it: GPT, liblp, ext4, the flags. `dtcx2 facts` on the three factory
  images prints `alone`, `shared`, `alone`, each equal to `BOARD_FACTS`. `cmd/dtcx` appends the
  facts to `$dtcx_facts` and prints each; patch `0009` compiles clean with `-Werror` for the RK3528.
  Not yet booted.
