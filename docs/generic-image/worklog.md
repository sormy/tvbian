# Generic image worklog

## 2026-12-18: a prototype tree, one box a family

The tree the generic image would boot, made as U-Boot would make it: `dtx translate` on the board's
own `factory_board.dtb` with the target's rules, defaults and fixes, and no `board.patch`. Entered
by `kexec_once.py --tree` beside the board's own tree on the same kernel, then compared by a device
inventory (links, Bluetooth, LEDs, inputs, connectors, sound, cpufreq, GPU, video engines,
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
  numbers and that order, the same by `semdiff.py`. `tests/dtx_boards.py`: all ten `same`.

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

## 2026-12-18 — `sys_config` into dtxpy and dtx

- `dtx_translate` takes a `struct dtx_input`: the stock tree, and `sys_config`'s tree where the boot
  package keeps it apart. `dtx_stock_config` finds that tree inside item `u-boot`. CLI:
  `dtx config <disk> <out>`, `dtx translate <rules> <vendor> <out> [<config>]`. Python:
  `translate.py --config`, `sys_config.py`; `build-dtb.sh` passes a board's `factory_config.dtb`.
- The merge does what the 4.9 U-Boot does: each section the kernel tree lacks goes under its `/soc`,
  its unit address dropped. A pin's first cell is a placeholder (0x54 on the X98H, no node in either
  tree); it becomes the bank's controller by the conf's `config-pins pio L r_pio`.
- Two bugs on the way. libfdt checks a tree only 8-byte aligned and the X98H's sits 4-aligned in
  U-Boot: the scan checks an aligned copy of each header. dtx wrote the recovery key's controller as
  a bare number: a `sys_config` pin has six cells where the 5.4 controller's `#gpio-cells` is 3, so
  `vendor_references` could not lay it out; the merge records the reference itself.
- The 4.9 rules now also drop `power_delay`, `charger0`, `fastboot_key`, `recovery_key` (U-Boot's)
  and `logical_start`. The H313 and TX1 translate unchanged.
- X98H: the patch loses the AXP voltages and the recovery key, 205 to 172 lines; `board.dtb` the
  same by `semdiff.py`. `tests/dtx_boards.py`: all ten `same`. `dtx config` on an eMMC image holding
  the X98H's boot package returns the tree byte for byte.
- The `sysconfig` name clashed with Python's standard module of that name: `sys_config.py`.

## 2026-12-18 — the radio's chip by its SDIO ID

- Defaults keyed by an SDIO ID, `tools/dtxpy/bases/sdio.defaults.conf`, read with every target's:
  the AIC8800 Bluetooth's compatible and 1.5 Mbaud for `c8a1:0082` (the D80, and the D40L, which
  enumerates as it) and `5449:0145` (the AIC8801, as the H96 Max RK3528's patch had it).
- A board's `sdio.conf` holds only IDs: the scan says the chip, never where it is wired. The node
  the default names is the `bluetooth` node the translation already writes from the vendor's rfkill,
  low-power or platform-data node.
- `translate.py` and `defaults.py` take `--sdio sdio.conf`; dtx takes `dtx_input.sdio`, its CLI
  `--sdio vendor:device`, and `translate` moved to options (`--config` too). The rules blob's
  defaults carry `sdio = <vendor device>`; format 3 to 4, as an older dtx would apply them all.
- Five patches lose their Bluetooth hunks: the H313's and X98H's, and the HK1's, R69-1's and H96 Max
  RK3528's next2. Each `board.dtb` the same by `semdiff.py`; `tests/dtx_boards.py` all ten `same`.
  dtx on the X98H: no compatible without an ID, both properties with either.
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
  carries the default's `fact` as a string; dtx's `dtx_input` takes fact strings, `--fact` on the
  CLI, in place of `struct dtx_sdio`. U-Boot writes the same strings for what it finds.
- `dtx_boards.py`: every board "same". `build-dtb.sh` rebuilds the six boards with facts with no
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
  unknown. The owner chose the drivers instead: a radio's quirks are its driver's. Linux keeps its
  SDIO bus private (`sdio_bus_type` is static), so a Bluetooth driver names its chip by what the
  controller reports, not by the SDIO ID. The `sdio=` facts were meant to go; 2026-12-21 the owner
  kept them — a board's tree holds the rate measured for its radio, and the unified card, which
  states no SDIO ID, lets the driver's baud ladder find it.
- **What each `sdio=` fact sets**: the AIC8800's Bluetooth `compatible` and `max-speed`; the
  SWT6621S's 200 ms `power-off-delay-us`. The AIC8800's reset and address quirks already key on the
  compatible in `hci_h4`; since 2026-12-22 the compatible is gone, every controller gets the reset
  wait, and the address step runs only on one that reports AIC's company ID, 2875. The same day the
  `max-speed` lines went too: `hci_h4` binds beside a radio its own SDIO table names, at that
  radio's rate, so no `sdio=` fact sets anything (`docs/aic8800/worklog.md`). The stock tree enables
  `wireless-bluetooth` only where Bluetooth is on a UART: `okay` on the R69-1 and HK1, `disabled` on
  the SWT6621S boxes.
- **The antenna is in stock's files.** Each factory image holds three NV files in `vendor`'s
  `/etc/firmware/`: `_ALONE`, `_SHARE`, and `SWT6621S_NV_SDIO.bin`, a byte copy of one. The copy is
  `_ALONE` on the 3518 and M2 Plus, `_SHARE` on the 3518D: each board's `BOARD_FACTS`. The two
  vendor files differ in bytes `0x20` and `0x24` alone, 1 in `_ALONE`, 0 in `_SHARE`.
- **Where**: `vendor` is a logical partition of the GPT's `super` (liblp metadata at `0x3000`), one
  129 MiB linear extent on the 3518, plain ext4: 4 KiB blocks, 32-byte group descriptors, extents of
  depth 0, `/etc/firmware` not hash-indexed (`debugfs` on the extracted partition).
- **`dtx_stock_facts`** reads it: GPT, liblp, ext4, the flags. `dtx facts` on the three factory
  images prints `alone`, `shared`, `alone`, each equal to `BOARD_FACTS`. `cmd/dtx` appends the facts
  to `$dtx_facts` and prints each; patch `0009` compiles clean with `-Werror` for the RK3528. Not
  yet booted.

## 2026-12-19 — the signs that tell a tree's vendor and kernel version

- **Compatibles in all six RK3528 factory trees, never in upstream 7.3's `rk3528.dtsi`**: 52, among
  them `rockchip,pm-rk3528` (the vendor dialect's `detect` today), `rockchip,fiq-debugger`,
  `rockchip,mpp-service`, `rockchip,rk3528-grf`.
- **In upstream, never in a factory tree**, by the release that added it (`rk3528.dtsi` at each tag
  from GitHub): `rockchip,rk3528-qos` 6.15, the SoC's first, so in every release; `-vo-grf`,
  `-vpu-grf`, `-gmac` 6.16; `-mali`, `-spi` 6.17; `-pipe-phy-grf` 6.18; `-wdt` 7.2.
- Our next2 trees add more (`rk3528-crypto`, `-rkvenc`, `-vdec`, `-ir-power-key`): our patches, not
  upstream's, so no sign of another distribution's tree.

## 2026-12-19 — how the M20's stock U-Boot picks its multi-DTB entry

- Its BL33, decrypted by `gxlimg -t bl3x -d` and LZ4-inflated, carries the names `gxlx2_p291_1g`,
  `_2g`, `_3g`, chosen by measured DDR size; any other size logs
  `DDR size: 0x%x, multi-dt doesn't support` and takes `gxlx2_p291_2g`. The stock environment
  (`factory-env.bin`) uses `aml_dt` and never sets it.
- So SoC and platform are compiled in, the variant is the RAM. The platform is also in stock
  Android's `vendor` partition (ext4, the MPT's `vendor` at 0x5d600000): `/build.prop` reads
  `ro.board.platform=p291` and `ro.product.vendor.device=p291`.
- Wrong turn: reading the partition with `dd bs=1M skip=` from `xz -dc` gave zeros: `dd` takes a
  pipe's short reads as blocks. `head -c` then `tail -c` reads it whole.

- dtx now picks by SoC, platform and RAM. On the M20 backup's first 1.8 GiB, through its `vendor`:
  `vendor_file` reads the 4135-byte `/build.prop`, `dtx stock … gxlx2 2g` gives entry 5, equal to
  `factory_board.dtb`, and `gxlx2 1g` gives `gxlx2_p291_1g`.
- `src/dtx/tests/test_backups.c` replays the reads `dtx_stock` and `dtx_stock_facts` made on five
  factory images (M20, 3518, 3518D, H313, TX1): 296 KB of fixtures, a read not recorded failing.
  `dtx_stock_config` is left out: on both Allwinner images it searches two 1 MiB `u-boot` items to
  find no packed `sys_config`, and no backup has one.

## 2026-12-19 — where Linux installs keep the device tree

Read from each distribution's image builder, not from an image (`armbian/build` main, `LibreELEC.tv`
master, `ophub/amlogic-s9xxx-armbian` main):

| Distribution         | Partition                         | Boot config                                       | Tree                                          |
| -------------------- | --------------------------------- | ------------------------------------------------- | --------------------------------------------- |
| Armbian, default     | ext4 root, `/boot/`; or boot part | `boot.scr` + `armbianEnv.txt`: `fdtfile=`         | `dtb/<fdtfile>`, then `overlays`, `fixup.scr` |
| Armbian, some boards | as above                          | `extlinux/extlinux.conf`: `fdt` or `fdtdir`       | that file, then `fdtoverlays`                 |
| LibreELEC, Amlogic   | FAT, first                        | `uEnv.ini`: `dtb_name=` (boxes); `extlinux` `FDT` | `/amlogic/<dtb>`                              |
| LibreELEC, Rockchip  | FAT, first                        | `extlinux/extlinux.conf`: `FDTDIR /`              | U-Boot's own `fdtfile`, in no file            |
| ophub, Amlogic       | FAT `BOOT`, first                 | `uEnv.txt`: `FDT=`                                | `/dtb/amlogic/<dtb>`                          |
| ophub, Rockchip      | first                             | `boot.scr` + `armbianEnv.txt`: `fdtfile=`         | `dtb/<fdtfile>`, then overlays                |

- Armbian writes `fdtfile` only when the board sets `BOOT_FDT_FILE`; without it the name is U-Boot's
  default, as with LibreELEC's Rockchip `FDTDIR`.
- ophub's H96 Max M2 (RK3528) boots `rockchip/rk3528-mangopi-m28k.dtb`: a Linux install's tree is
  the distribution's pick, not the box's own.
- Bindings are a stable ABI, so one mainline dialect reads every version's tree: an older one only
  lacks blocks added since (the RK3528's GPU in 6.17, its watchdog in 7.2).

## 2026-12-19 — the SWT6621S's `power-off-delay-us`, per board

`mmc-pwrseq-simple` holds the card in reset 200 ms when it powers it off, before an init retry. Each
box on 6.1.172-11, its installed tree with the delay removed (the `fdt/<kernel>/board.dtb` swapped,
the original kept beside it and restored after).

| Board   | Entered by           | Runs | Wi-Fi | First SDIO init |
| ------- | -------------------- | ---- | ----- | --------------- |
| 3518    | kexec                | 10   | 10    | 10              |
| 3518D   | kexec                | 10   | 10    | 10              |
| M2 Plus | kexec                | 3    | 2     | 2               |
| 3518D   | warm reboot (U-Boot) | 10   | 10    | 10              |

- Wrong turn: kexec proves nothing here. Its first init never failed, so the retry the delay serves
  never ran. Warm reboots through U-Boot do fail it: the 3518's worklog, the M2 Plus's 9 of 20
  without the delay on 6.12 (2026-11).
- The M2 Plus's third kexec came up without network and was not recovered by `tvb-base`'s trial
  guard: `docs/todo/h96max-m2-plus.md`. Restored by a power cycle.
- So the delay stays with the M2 Plus and the 3518, in their board patches, and goes from the
  3518D's tree.

## 2026-12-20 — the unified card on the 3518: the chain runs, no stock tree to read

The card (`tvbian-unified-trixie-2026-12-20.img.xz`) boots the 3518 to a login, on U-Boot's own
generic tree: no HDMI, Ethernet or Wi-Fi, so it looks dead without serial. Serial, from power-on:

| Stage                               | Seen                                                                     |
| ----------------------------------- | ------------------------------------------------------------------------ |
| eMMC's SPL, the vendor's            | `U-Boot SPL 2017.09 … fwver: v1.06`, `Trying fit image at 0x4000 sector` |
| the router, then BL31               | `Checking router … sha256(…) + OK`, BL31 v1.21, `RK3518 SoC`             |
| `u-boot-one`'s U-Boot               | `U-Boot 2026.10`, `Model: Generic RK3528`, `132544 bytes read`           |
| `dtx`                               | `no stock tree where its vendor keeps one`                               |
| extlinux, `7.3.10-tvb-rk35xx-next2` | `Machine model: Generic RK3528`, `tvbian login:` at ~4.5 s               |

- The 3518's eMMC holds a TVBian install (GPT, one ext4 `tvbian` partition, its own U-Boot at 16384)
  but still the vendor's idbloader at 64. Android's partitions, where `dtx` looks, are gone.
- Wrong turn: before serial was checked, the failure was put down to TVBian's SPL loading the eMMC's
  U-Boot. The vendor SPL loads the card's FIT first.

## 2026-12-20 — the unified card boots the 3518 on its stock tree

The 3518's eMMC restored from `backup/h96max-3518-stock.img.xz` over USB, the box put into Maskrom
from the card's U-Boot over serial (`mw.l 0xff370200 0xef08a53c; reset`). The `wl 0` stopped at 85%
(`Write LBA failed!`): every partition but `userdata` written, and the backup GPT still the old one.

| Stage                         | Seen on serial                                                               |
| ----------------------------- | ---------------------------------------------------------------------------- |
| `dtx`                         | `rules 0, 1 facts` (`swt6621s.bt_antenna=alone`), 459 notes                  |
| U-Boot                        | `Booting using the fdt blob at 0x12000000`                                   |
| `7.3.10-tvb-rk35xx-next2`     | `Machine model: Rockchip RK3518 EVB1 DDR4 V10 Board`                         |
| the SD card, the root         | ❌ CMD0 timeouts, `no support for card's volts`, waits for root              |
| UHS dropped at U-Boot's `fdt` | ✅ `new high speed SDXC card`, root mounted, `tvbian login:`, on the network |

- The fault is the next2 tree's UHS on a boot through U-Boot, not `dtx`: the translated tree equals
  the 3518's `next2/board.dtb` but for `model`, `compatible` and `rc-map-name`. Tracked in
  `docs/todo/rk35xx.md`; the 2026-12-20 deep dive is in `docs/h96max-3518/worklog.md`.

## 2026-12-20 — the card's first version swept, and the two gaps it found closed

Swept the staged change before review: 32 files, the card's build, `src/u-boot-one`, `u-boot-one`'s
package, the two U-Boot patches and their docs. What holds up, and how it was checked:

| Claim                                             | Evidence                                                                                                                             |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| the packer, the router's lookup, the router       | ✅ `make -C src/u-boot-one all test`: 54 checks, 0 failed, an AArch64 EXEC at `ROUTER_BASE`, its `.bss` and stack clear of the table |
| the card's rules over every RK3528 box            | ✅ `tests/dtx_boards.py` on the six: detection right, tree and report same                                                           |
| the stopgap reaches the blob, and only through it | ✅ `--defaults` writes `power-off-delay-us = <0x30d40>`; without it, absent                                                          |
| the repo's suite                                  | ✅ 562 tests OK, in a Linux container                                                                                                |

- `src/u-boot-one`'s tests cannot build on macOS: `<elf.h>` is not there. They run in the container.
- Closed: `docs/build.md` now says the card exists, where its debs come from and that its rules are
  the target's plus `image/unified.dtx.defaults.conf`; `tests/test_tools_dtxpy_rules.py` covers
  `--defaults`, and fails with the flag's append removed; `image/unified.sh` is executable, as
  `image/build.sh` is.
- `u-boot-one` is `Held`, so `plan_all` skips it (`src/tvb-build/tvb_build/__main__.py:48`) and the
  release makes nothing from it: the guard has no path of this change to check until the hold lifts.
- The RK3528 command line is written a fourth time in `image/unified.sh`: left so, 2026-12-20.
- `src/dtx/README.md` called the rules blob format 3, where both sides are 5: the Python translator
  was 3, went to 4 in `ac014963` and to 5, and the C port opened at 2. The doc's number was the
  stale thing, so the sentence now names the `dtx-rules` property instead of a value.

## 2026-12-23 — is CBAR enough to tell every Rockchip SoC apart: no

The router keys a SoC on the boot core's `MIDR_EL1` and `CBAR_EL1`. Read from Arm's TRMs:

| Core       | `CBAR_EL1`                                                                      |
| ---------- | ------------------------------------------------------------------------------- |
| Cortex-A53 | `PERIPHBASE[39:18]`, "the base address for the GIC registers", sampled at reset |
| Cortex-A55 | absent from r1p0 and r2p0; `S3_0_C15_C3_0` is the DSU's `CLUSTERCFR_EL1`        |

- An A55 has no CBAR: reading it at EL3 takes an exception. QEMU models one on the A55 and A76; the
  TRM does not. So the RK3566/RK3568 and the RK3588, both booting on an A55, share a key.
- An A53's CBAR is whatever the integrator wired, in 256 KiB steps. The RK3528 reads `0xfed00000`,
  its GIC-400's distributor less 4 KiB. That rule cannot hold on the RK3328 (`0xff810000`), RK3368
  (`0xffb70000`) or PX30 (`0xff130000`): none is a multiple of 256 KiB. It may on the RK3562
  (`0xfe900000`) and RK3576 (`0x2a700000`). The RK3399's GIC-500 leaves its value open. Each is read
  on a box; until then two A53 SoCs could read the same value, 0 included.
- No ID common to every Rockchip SoC exists to read instead: OTP and `GRF_CHIP_ID` sit at a
  different address on each, and `SMCCC_ARCH_SOC_ID` asks BL31, which the router starts.
- The L3's size (`CLIDR_EL1`, `CCSIDR_EL1`) is no key: the owner's call, 2026-12-23, as a cache can
  be configured or fused smaller than the datasheet's.
- An A55 sits in a DSU, whose `CLUSTERCFR_EL1` (`S3_0_C15_C3_0`, DSU TRM r4p0 B1.7) is read-only and
  "contains details of the hardware configuration of the cluster": the number of cores in [2:0],
  PEs, bus interface, ECC, L3 present. Mainline's trees put four cores in the RK3566/RK3568 cluster
  (`cpu@0`–`cpu@300`) and eight in the RK3588's (`cpu@0`–`cpu@700`, the A76s included), so [2:0]
  should read `0b011` and `0b111`; both are read on a box before a row goes in.
- The Cortex-A35 (PX30, RK3326, RK3308) was not checked: its TRM was not read.

## 2026-12-23 — each SoC's key guessed from public data

The owner has no box of most SoCs, so each route's values are inferred. A wrong guess only parks the
router (the box boots its eMMC once the card is out); routing to the wrong SoC needs one SoC to read
another's predicted value, and the packer refuses two equal keys.

- **The A53's GIC field** (`ID_AA64PFR0_EL1[27:24]`) is 1 only where its CPU interface talks to a
  GICv3 distributor: the A53 TRM says to assert `GICCDISABLE` otherwise, which reads 0. Linux prints
  "CPU features: detected: GIC system register CPU interface" when it is 1: KernelCI's RK3399 logs
  (Rock Pi 4B, ROC-RK3399-PC) do; a ROC-RK3328-CC log shows the GICv2 driver; the HK1 on 6.1.172
  prints neither line, only GICv2's "GIC: Using split EOI/Deactivate mode".
- **An A53's CBAR** follows the RK3528's one reading: its GIC-400 block's base, `0xfed00000`.
- **An A55's DSU core count** (`CLUSTERCFR_EL1[2:0]`) follows the tree's cores in one cluster; an
  RK3588 `lscpu` on OpenBenchmarking reports one cluster, one 3 MiB L3.

| SoC (generic U-Boot) | Core | GIC field | Third value                   | Confidence                     |
| -------------------- | ---- | --------- | ----------------------------- | ------------------------------ |
| RK3528               | A53  | 0         | CBAR `0xfed00000`             | ✅ read on the 3518            |
| RK3399               | A53  | 1         | —, the only GICv3 A53 SoC     | high: public boot logs         |
| RK3576               | A53  | 0         | CBAR `0x2a700000`             | medium: the RK3528's rule fits |
| RK3328               | A53  | 0         | CBAR `0xff800000`, if rounded | low: the rule cannot hold      |
| RK3566/RK3568        | A55  | 1         | `CLUSTERCFR[2:0]` `0b011`     | high: four cores, one cluster  |
| RK3588               | A55  | 1         | `CLUSTERCFR[2:0]` `0b111`     | high: eight cores, one cluster |

- The RK3328's GIC-400 block starts at `0xff810000`, which CBAR's 256 KiB steps cannot hold; the
  guess is its address rounded down. RK3368, RK3562 (A53) and PX30, RK3308 (A35) have no generic
  U-Boot, so no route.

## 2026-12-23 — the router keys on four values; four guessed rows

The owner's call: the key is MIDR, the GIC field, then CBAR on an A53 or the cluster's core count on
an A55, and the guessed rows go in. `src/u-boot-one` now reads:

| Value                         | Read on | Register                          |
| ----------------------------- | ------- | --------------------------------- |
| implementer and part          | every   | `MIDR_EL1`                        |
| GIC field `[27:24]`           | every   | `ID_AA64PFR0_EL1`, architectural  |
| GIC base                      | an A53  | `CBAR_EL1`, `S3_1_C15_C3_0`       |
| cores in the cluster, `[2:0]` | an A55  | `CLUSTERCFR_EL1`, `S3_0_C15_C3_0` |

- A row's `-` is not compared: the RK3399 is told by its GIC field alone, the A55 SoCs need no CBAR.
  The packer refuses two rows some chip would match both of, `-` included, and its test packs every
  row of `rockchip.conf` together.
- The RK3528's GIC field 0 now rests on two units: the HK1's 6.1.172 dmesg and the 3518's Armbian
  dmesg (`stock/h96max-3518/armbian-dmesg.txt`) list CPU features and no GIC system register line.
- **The RK3576 is out of this image**: its DRAM starts at `0x40000000` (U-Boot's `rk3576_common.h`;
  rkbin's BL31 links at `0x40060000`), and the FIT loads the router at `0x0a000000`, DRAM only where
  it starts at 0. One FIT has one load address. A todo.
- rkbin's BL31s fit the table: the RK3568's has 6 load segments, the most, under the 8 a route takes
  with U-Boot. The RK3328 takes `rk322xh_bl31_v1.49.elf`.
- **Five routes make a 5.1 MiB FIT, past its 2 MiB slot.** The build: `Data Size: 5245144 Bytes` for
  the router image. The vendor SPL tries a second copy `SPL_FIT_IMAGE_KB` (2048) after the first
  (`common/spl/spl_fit.c`, `spl_load_simple_fit`), and `image/unified.sh` writes the two copies 4096
  sectors apart with no size check: the second overwrites the first's tail. With RK3528 alone the
  FIT fit its slot.

## 2026-12-24 — the unified card writes its FIT once, and refuses one past the rootfs

The five-route FIT is 5,314,048 bytes. The vendor SPL tries a second copy 2 MiB after the first
(`SPL_FIT_IMAGE_KB`), so `image/unified.sh`'s second copy, at sector 20480, overwrote the first's
tail, breaking the first copy. Whether the SPL falls back to the second was never tested. Each route
compressed was the other way out; the owner chose one copy.

- `image/unified.sh` writes the FIT once, at sector 16384, and stops the build when it is larger
  than the 8 MiB before the rootfs at sector 32768.
- The guard, run with fake FITs (host): 8,388,608 bytes written, 8,388,609 refused, 5,245,144
  written.
- `./build.sh image unified` (host): the card's bytes at 8 MiB match the `u-boot-one` deb's
  `rockchip.itb`; the 3 MiB after it up to 16 MiB are zero; the GPT's rootfs starts at LBA 32768.
- Not yet booted on a box: the card goes in the 3518 with the router's boot test.

## 2026-12-24 — the card's loaders for the H616 and the GXL, and one layout for all three

The owner asked for every family's loader on the card, in any layout that boots them all. Built in a
scratch container, booted on no box.

| Image            | Built           | Started by                                       |
| ---------------- | --------------- | ------------------------------------------------ |
| `rockchip.itb`   | 5,314,560 bytes | the factory SPL, from sector 16384               |
| `sunxi-h616.bin` | 884,081 bytes   | the boot ROM, from sector 16; its SPL 42,024     |
| `meson-gxl.bin`  | 940,864 bytes   | the stock U-Boot, by `aml_autoscript` on the FAT |

- **The layout is an MBR**: the H616's boot ROM reads sector 16, inside a GPT's entries. The FIT at
  16384, a 16 MiB FAT at 32768, the rootfs at 65536, both partitions bootable. The stock Amlogic
  U-Boot's `fatload mmc 0` takes the first bootable partition, the FAT; mainline's bootstd finds
  nothing on the FAT and boots the rootfs's extlinux. Each family's U-Boot now loads its rules from
  partition 2 (`mmc 1:2` on Rockchip).
- **The H616's SPL takes the DRAM settings from the eMMC's boot0** (`patches/u-boot` 0011), where
  `uboot/build.sh` reads a board's `factory_boot0.bin` on the host. Read before DRAM is up, through
  mainline's MMC core, whose whole state is 0x1c0 bytes of BSS: the BSS moves to SRAM at 0x2c000,
  between the SPL's 48 KiB and its stack at 0x52a00, and is cleared before the read.
- boot0's checksum, every word with `check_sum` counted as `0x5f0a6c39`, holds on all three
  `factory_boot0.bin` (H313, TX1, X98H); byte 20 is `0x30` on each, where mainline's SPL has `SPL`.
- The SPL with every type's timings: 42,208 bytes against 38,576 for LPDDR3 alone. With the BSS left
  in DRAM, the build stops at the new `#error`.
- Wrong turn: setting `SPL_BSS_START_ADDR` as a Kconfig default did nothing, since a value already
  in `.config` stays; the build sets it.
- Wrong turn: the H616's `PREBOOT` came out mangled. The TX1 defconfig's own `PREBOOT` makes
  `scripts/config` rewrite the line with `sed`, which read each `&` of `&&` as the old line.
  `uboot.sh` now deletes the line first and checks the value landed.
- **GXL's `dtx` gets no SoC name**: the stock U-Boot knows `gxlx2`, ours does not. `dtx_stock` now
  matches any SoC where none is given, and the `dtx` command names the RAM U-Boot measured, rounded
  up to GiB (`2g`); the unit test fails with the old SoC check put back.
- `aml_autoscript` runs on any Amlogic box: GXL is the only Amlogic U-Boot, and the stock env names
  no SoC. Its first run saves an env whose `bootcmd` tries the card, then a stick, then Android.
- `tvb-install` is not on the card (a board package's), so no install copies its sectors.
- The rules blobs build on the host: `gxl.rules` 71,671 bytes, `h616-4.9.rules` 92,272,
  `h616-5.4.rules` 100,005. `build.sh`'s `UNIFIED_RULES` lists them, added once no build ran through
  it.
- The first `./build.sh package packages/boot/u-boot-one` failed at `bl31.elf`'s link: undefined
  `__stack_chk_guard`. TF-A appends the `CFLAGS` dpkg exports, with Debian's stack protector; the
  scratch build ran outside dpkg. `debian/rules` now unexports dpkg's flags; U-Boot's kbuild never
  read them.
- `./build.sh image unified` built `tvbian-unified-trixie-2026-12-24.img.xz`, 145 MiB. On the host:
  MBR p1 FAT16 at 32768 and p2 ext4 at 65536, both bootable; `sunxi-h616.bin` at 16 (ends 1743) and
  `rockchip.itb` at 16384 (ends 26764) match the deb byte for byte; the FAT holds `aml_autoscript`
  and `meson-gxl.bin`, the latter matching the deb; `/boot/dtx` holds the four rules blobs. The
  kernel is still rk35xx-next2's.
- `mmc 1` is the eMMC in the GXL U-Boot, by reading: `libretech-cc`'s tree has no `mmc` aliases, so
  `drivers/core/device.c` numbers each MMC host as it binds, and `sd_emmc_b` (SD, `0xd0072000`)
  comes before `sd_emmc_c` (eMMC, `0xd0074000`). The M20 has no SD slot fitted (its `board.md`): its
  test is the image on a stick, through the script's `fatload usb 0` and the preboot's
  `load usb 0:2`.

## 2026-12-24 — USB boot over OTG for a box with no SD slot

- The owner's rule: a stick is a preference, as an SD card is; without it Android boots, and the
  setting persists until `tvb-usbboot undo`. My first plan, our U-Boot written into each box's boot
  chain, booted nothing without the stick: dropped.
- Rockchip: the 3518D's factory FIT (sectors 16384–24575 of its backup) is U-Boot 2017.09 with
  `usb`, `distro_bootcmd` (`usb0` among its targets) and `saveenv`; `bootcmd` runs `boot_android`
  first. Its env drivers are `eMMC` and `nowhere`; sectors 7680–8191 are empty, so no env was ever
  saved there. Where `saveenv` writes is unknown.
- Allwinner: the TX1's factory U-Boot 2018.05 has `fatload` and `go`, and no `usb start`: its USB
  strings are all the burning gadget's. `itest` and `mw` appear only as names.
- The guide is `docs/unified-image-install.md`; the per-family table is the todo's appendix.
- The Rockchip env's offset, searched in the 3518D's factory U-Boot: no `0x3f8000` literal, no
  `movz`/`movk` pair building it (the three `movz #0x3f, lsl 16` write `0xff4a0280`, a GRF
  register), one word `0x1fc0` (its sector) at `0xbfac4` of slot A, unconfirmed. A `saveenv` on a
  box with serial answers it.
- No box to probe today: no serial adapter on this Mac; the M2 Plus's eMMC holds our U-Boot 2026.10,
  its factory one only in `backup/`.
- The 3518's eMMC keeps its factory U-Boot 2017.09 (`evb_rk3528`) at 16384; it runs 7.3.10 from an
  SD card that cannot be taken out, so the factory SPL takes the card's FIT. The serial adapter is
  on the M2 Plus (`/dev/ttyUSB0`, 1.5 Mbaud), wired to the 3518.
- The 3518's factory U-Boot (2017.09, Dec 24 2025), reached by clearing the card's FIT magic for one
  boot: `saveenv` prints `Saving Environment to nowhere...`. Its env lives in RAM only, so a
  Rockchip factory U-Boot cannot keep a USB-boot setting; `tvb-usbboot` needs another place there.
  Its `mmc dev 1` rewrote the card's backup GPT ("Repair the backup gpt table"); `sfdisk --verify`
  finds no errors after. The card's sectors were put back from a stash and match (`406e1df8…`); the
  eMMC's first 32 MiB match the snapshot. The serial log was not kept: its copy failed before the
  delete.
- The route left for Rockchip: patch the factory U-Boot's built-in default env, not its code. In the
  3518's factory FIT (`backup/h96max-3518-stock.img.xz`, sector 16384) the `uboot` image is
  `0xe3598` bytes at `0x1200`, checked by a sha256 in the FIT; the config's `sha256,rsa2048`
  signature (key `dev`) goes unchecked under `Verified-boot: 0`, as our unsigned card FIT shows. The
  default env is one block at `uboot+0x9bd03`, 3770 bytes, 44 variables, `mtd`, `pxe` and `dhcp`
  among them; the binary has `usb start`, `fatload` and `go`.
- Our U-Boot reads no USB stick on an RK3528: v2026.10's `rk3528.dtsi` has the USB QoS nodes only,
  `clk_rk3528.c` lacks `HCLK_USBHOST` and the USB PHY clocks, and U-Boot has no RK3528 power-domain
  driver; `phy-rockchip-inno-usb2.c` has `rk3528_phy_cfgs`. The 3518's USB ports are empty
  (`/sys/bus/usb/devices` lists only its four root hubs), so no stick read can be tested there.

## 2026-12-25 — the factory Rockchip U-Boot patched, on the 3518

- Our U-Boot gets RK3528 USB in scratch: the USB2 PHY, EHCI, OHCI and DWC3 nodes added to
  `rk3528-u-boot.dtsi`, enabled in the generic one; `generic-rk3528` with USB host and storage,
  `POSITION_INDEPENDENT`. Built, 856,056 bytes; never run (below).
- The factory FIT patched in its default env alone (3770 → 3618 bytes; `bootcmd` prefixed
  `run tvb_sd; run tvb_usb;`; the `mtd`, `pxe` and `dhcp` variables dropped) and the `uboot` sha256
  recomputed, both slots. On the 3518, written to sectors 16384–24575 and read back (`54e1d323…`):
  the SPL takes it (`Checking uboot … + OK`, `Verified-boot: 0`); `usb start` brings up its three
  controllers, finds no storage, `usb 0`–`7` fail, and Android boots as before. ✅
- The chain to our U-Boot fails: the factory U-Boot is 32-bit (`Mode SVC_32`; its FIT says
  `arch = "arm"`). It has no `booti`; `bootm` of an arm64 uImage says
  `Unsupported Architecture 0x16`; `bootz` of an arm64 Image returns silently; an Android boot image
  wrapping ours, given `${fdtcontroladdr}`, is taken as an XIP kernel at `0x01fff000` and then
  data-aborts (NULL) before any jump. ❌ Next: read how its Android path enters arm64 (the switch to
  AArch64 through BL31), and give it what that path reads.
- Restored and read back: the eMMC's slots `4f39d58c…`, its first 32 MiB identical to the snapshot;
  the card's FIT sectors `406e1df8…`; the stash zeroed. Every boot reached a prompt. Log:
  `build/logs/h96max-3518/20261225-factory-uboot-usb-chain.log`.
- The factory U-Boot rewrites a card's backup GPT ("Repair the backup gpt table") at its first card
  access, every boot, though `sfdisk --verify` finds no errors: the two read the table differently.

## 2026-12-25 — from the 32-bit factory stack to an AArch64 U-Boot

- The whole factory stack on the 3518 runs in AArch32, not U-Boot alone: BL31 logs `CPU: AArch32`,
  and the Android kernel is `ARMv7 Processor [410fd034]`. Rockchip's 32-bit `boot_jump_linux`
  (`rockchip-linux/u-boot` `next-dev`, `arch/arm/lib/bootm.c`) has no AArch64 path, so neither
  `bootm`, `bootz` nor the Android path can start one.
- No code below EL3 can change a core's execution state. Rockchip's BL31 can: its AMP call
  (`SIP_AMP_CFG` 0x82000022, `AMP_PE_STATE`) sets the state a core is started in, and PSCI `CPU_ON`
  then starts it. The vendor U-Boot's `drivers/cpu/rockchip_amp.c` does so, then switches the boot
  core off with `CPU_OFF`.
- So the chain image is a 4 KiB AArch32 trampoline (in scratch, `tramp.S`) before our U-Boot. `go`
  runs it. It cleans the payload to the point of coherency, sets core 1 (MPIDR 1) to AArch64 EL2
  non-secure (0x16), starts it at the payload, then turns itself off. The factory env needs only
  `fatload` and `go`, which every Rockchip U-Boot has. Untested; whether this BL31 (v2.3, fwver
  v1.20) implements the AMP call is the first probe.
- Tried on the 3518 (log `build/logs/h96max-3518/20261225-amp-chain-probe.log`; the eMMC never
  written, the card's FIT sectors stashed, restored and read back):
  - The factory `go` enters Thumb: it jumps with bit 0 set (`r3 : 02000101` in the fault dump), so
    an ARM-encoded stub is an undefined instruction. The trampoline is Thumb-2, started with
    `go <address + 1>`, which enters Thumb whether or not a U-Boot adds the bit itself.
  - An MPIDR probe returns `0x80000000`: U-Boot runs on core 0. ✅
  - `SIP_AMP_CFG(AMP_PE_STATE, 1, 0x16)` returns -2, `SIP_RET_NOT_SUPPORTED`, on the factory BL31
    (v2.3-912, fwver v1.20). ❌ This BL31 cannot start a core in another state, so the chain stops
    here on it. Rockchip's 64-bit U-Boot boots a 32-bit kernel with the same call
    (`arm64_switch_aarch32`), so a 64-bit U-Boot in front of this Android fails the same way: PSCI
    `CPU_ON` starts each secondary core in the caller's state.
  - My first load named the rootfs as partition 2 (this card's is 1), so `go` ran stale RAM; two
    power cuts on port 3, both recovered through the factory prompt.
- Next probe: rkbin's BL31 v1.21, which our card's FIT carries and which boots the 3518, asked the
  same from our own U-Boot by a 7-instruction AArch64 stub. If it answers 0, the factory FIT gets
  v1.21 as well as the env patch.
- rkbin's BL31 v1.21 (v2.3-958, in our card's FIT), asked the same from our U-Boot by `go` of an
  AArch64 stub: -2, `SIP_RET_NOT_SUPPORTED`, too. ❌ Neither rk3528 BL31 changes a core's start
  state. Log: `build/logs/h96max-3518/20261225-amp-probe-bl31-v1.21.log`. No writes; one reboot.

## 2026-12-25 — an EL2 stub under the factory 32-bit U-Boot, probed on the 3518

- The owner's ask: a way that keeps the factory U-Boot and Android, probed before a decision. The
  stub (scratch, `stub/shim.S`, 8144 bytes): an AArch64 EL2 resident that enters the factory U-Boot
  at AArch32 EL1, traps SMC (`HCR_EL2.TSC`) to rewrite the entry of PSCI `CPU_ON`, `CPU_SUSPEND` and
  `SYSTEM_SUSPEND` so cores start and resume in AArch32, opens the A53's IMPLEMENTATION DEFINED
  registers to EL1 (`ACTLR_EL2` 0x73), and takes an HVC (0x86000000) as "start this AArch64 image at
  EL2".
- Probed from our card's U-Boot, no writes (log
  `build/logs/h96max-3518/20261225-el2-stub-probe.log`): the factory U-Boot read from the eMMC FIT
  (crc32 `5bbefd81`, as the backup), its `fdt` (`21d6e380`) placed at its `_end` (0x2e3598), as the
  SPL places it; the stub at 0x1f0000.
  - Our U-Boot refuses to load or `booti` at 0x1f0000 (its memory map reserves it): loaded at
    0x02000000 and copied, then started through a two-instruction relocator `booti`ed at 0x03000000.
  - Without the `fdt` the factory U-Boot stops: "No valid device tree binary found".
  - With it: `U-Boot 2017.09`, `MPIDR: 0x0`, `CPU: AArch32`, the console up. ✅ The stub runs it.
  - It then stops at `optee api revision is too low`: our card's FIT loads no OP-TEE, and only BL31
    starts OP-TEE, at power-on. ❓ Android's SMP and the HVC path wait for a FIT with OP-TEE.

## 2026-12-25 — who uses EL2 in the factory Rockchip images

- Read: every Rockchip dump in `backup/`, 14 images (five eMMC dumps, nine vendor firmwares), all
  RK3528 or RK3518; none of another Rockchip SoC is held. The X98H images are Allwinner's
  (`IMAGEWTY`).
- 32-bit, 6 images: the 3518, 3518D, M2 Plus and R69-1 dumps, the two RK3518 A001 firmwares. The
  FIT's `uboot` is `arm`, BL31 v1.20 and OP-TEE are byte-identical in all, the kernel is ARMv7
  6.1.118 with `kvm-arm.mode=none`, no KVM and no hypervisor node. The 3518's and 3518D's boot logs
  say `CPU: All CPU(s) started in SVC mode`. ✅ on those two, 🟡 on the others: no log held.
- 64-bit, 8 images: the HK1 dump, the H96 Max RK3528 and six X88 Pro 13 firmwares. The FIT's `uboot`
  is `arm64` and has `booti`. EL2 is not free there: U-Boot has code that sets `HCR_EL2`, `VBAR_EL2`
  and the EL2 MMU for itself. The kernel, arm64 5.10.157, has `CONFIG_VIRTUALIZATION` off, so it
  keeps only its hyp stub there. 🟡 from the binaries: no stock 64-bit boot log is held.
- So the stub is for the 32-bit variant alone; the 64-bit one starts ours with `booti`. ❓ on a box.
- All 14 have the same `bootcmd` and two equal FIT slots.

## 2026-12-25 — `src/tvb-usbboot`, on dumps

- The owner asked for one interactive C++ tool that detects the box; agreed: the existing USB tools
  do the USB side, and detection, patching and undo come first, on dumps only.
- Enable, then undo, gives back the same bytes on the M20 and HK1 dumps and on seven RK3528 firmware
  images (H96 Max RK3528, six X88 Pro 13; the HK1's idbloader stood in for theirs). Refused: the
  3518, 3518D, M2 Plus and R69-1 dumps and two RK3518 images (32-bit), the H313 and TX1 (Allwinner).
- The five Rockchip dumps' SPL trees have no `/signature` node, so none checks U-Boot's signature;
  the tool refuses a box whose SPL has one.
- Wrong turn: I looked for the M20's multi-DTB uncompressed at `0x2800000`; it is gzipped there. The
  made-up disk had the same mistake, and only the real dump showed it.
- Allwinner, read only: `bootm` in the factory U-Boot starts Android's arm64 kernel, its `env` is a
  partition, and the 16 MB `empty` partition is all zeros on the H313 and TX1. The plan built on
  that, our U-Boot as a boot image in `empty`, has not been probed.
- `undo` needs no backup now, as the owner agreed: Rockchip's comes from the second FIT, so `enable`
  refuses two that differ; Amlogic's old `try_auto_burn` is kept as `tvb_try_auto_burn`, by
  `aml_autoscript` too. The backup stays for a box that lost them.

## 2026-12-25 — the EL2 stub under the whole factory stack, on the 3518

The owner asked for the test. Log `build/logs/h96max-3518/20261225-el2-stub-factory-stack.log`,
through the M2 Plus's serial adapter; code in `build/tmp/tvbian-packaging/{stub,el2test,el2fit}`.

- **A hang must not need hands**, so both test images start the factory stack once, when
  `0xff370230` (`OS_REG12`) holds `0x54564254`, and clear it first; else our own U-Boot starts. The
  register keeps its value over U-Boot's `reset`. Every power cut came back to our prompt.
- First image, our EL3 router starting the factory BL31 v1.20, OP-TEE and the stub:
  `U-Boot 2017.09`, `CPU: AArch32`, `optee api revision: 2.0`. ✅ Past the check that stopped the
  last try.
- `go 0x02000001` on the trampoline: the stub took the HVC and started our `U-Boot 2026.10` at EL2,
  its XHCI, EHCI and OHCI up, no stick in. ✅ Linux 7.3.10 from there: `Brought up 1 node, 4 CPUs`,
  `CPU: All CPU(s) started at EL2`. ✅
- **Android was not booted.** The eMMC's `misc` asks for recovery with `--wipe_all`
  (`init_user0_failed`, older than this test), so a boot would have wiped its data. Instead: the
  factory boot image's kernel and tree, both MMC hosts off, with a busybox initramfs.
  - `6.1.118 armv7l`, 4 CPUs, `CPU: All CPU(s) started in SVC mode`, as in the stock log. ✅
  - 50 rounds of cores 1 to 3 off and on, the same checksum from each core after. ✅
  - RAM starts at `0x00200000`: the kernel cannot reach the stub. ✅
  - `echo mem`, woken by `RKPM_TIME_OUT_WKUP_EN` set in the tree: six sleeps, four cores each time.
    ✅ Stock's own wake sources were not tried. No cpuidle driver binds, so `CPU_SUSPEND` never ran.
- Second image, the factory FIT with only its `uboot` image replaced, started by the factory SPL:
  every sha256 `OK`, BL31 `Entry point address = 0xa000000`, then the same kernel, cores and one
  sleep. ✅ The image loads at `0x0a000000` and copies the factory U-Boot to `0x200000`, the tree
  the SPL appended to its end, and the stub to `0x1f0000`; loading at `0x1f0000` would overwrite the
  loader's tags at `0x1fe000`.
- One start of that image could not read the card in the factory U-Boot (`-110`), after it had read
  `extlinux.conf`; the next power cut's could. Cause unknown; this card misreads in the SPL too.
- **Found: Linux needs OP-TEE's memory reserved.** Two of three Linux boots through the chain died,
  one with an SError at `0x08604000`, one in `memset`. The factory OP-TEE stays resident and owns
  `0x08400000` to `0x08bfffff`, which our U-Boot and `dtx`'s tree call free. With a `no-map` node
  added by hand it booted from the card. ✅ The 64-bit boxes run the same OP-TEE.
- The factory U-Boot rewrites the backup GPT of a disk it opens, as the stock log shows
  (`Repair the backup gpt table OK!`): the card's at each start, and the eMMC's twice, by my
  `mmc dev 0` and `boot_android mmc 0`. Nothing else was written to the eMMC.
- The card's boot area was restored and read back (`dfe78a68…`), the test files deleted.

## 2026-12-25 — `tvb-usbboot` over USB, and as a conversation

- It drives `amlcmd`, `rkdeveloptool` and `sunxi-fel` itself, and with no command it guides: how to
  enter the loader, what it found, a question, where the backup went, each setting from and to, the
  write, what to do next. Settings a pulled cable left half-written are seen as damaged and
  repaired.
- 28 tests pass on macOS, seven of them the USB side against stand-ins for the three tools
  (`tests/fake_tool.py`). No box has been on the cable.

## 2026-12-25 — the owner's decisions on where the image goes

Board configs become `tvb-config` quirks; every per-board image goes; `tvb-install` installs, and
writes the facts, the original and translated trees and the family's U-Boot; `tvb-config` can
translate again; an upgrade leaves a working box's tree and U-Boot alone
(`docs/todo/generic-image.md`).
