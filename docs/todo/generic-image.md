# A generic image

One SD image that boots a box we have never seen: U-Boot reads the box's stock tree, translates it
into the kernel's dialect, and boots one kernel for every family.

Once it boots every board we have, it replaces the per-board images; board directories and their
`tvb-<board>` packages stay, installed on the boxes it knows.

- [ ] The per-board images retired, once: every family ships a mainline kernel (RK3528's is the
      vendor's 6.1 today), H616's first stage reads the box's DRAM settings, and known boxes switch
      to their own package. Until then `./build.sh image <board>` is the generic image with that
      board's package installed.
- [ ] The import route deprecated (`docs/bring-up/import.md`, `docs/board-import.local.md`) once the
      generic image boots a box we have never seen; its loader and DRAM items go with it.
- [ ] GXL's `detect` marker for S905X and S905W vendor trees: `amlogic,meson-gxlx-periphs-pinctrl`
      marks the S905L only, and the S905X's vendor compatible is mainline's too.
- [ ] A U-Boot command that finds the stock tree on the eMMC, translates it, and boots with it;
      `board.dtb` where the box is known.
- [ ] A box no rule covers boots degraded, never wrong: a vendor node without a proven rule is left
      out and reported, not guessed.
- [ ] One kernel for every family: mainline arm64, the families' drivers and patches as modules.
- [ ] The image saves an unknown box's stock trees and logs to the card, the start of its board
      directory.
- [ ] GXL's first boot without the cable: the button held at power-on runs `update`, which runs a
      USB stick's `aml_autoscript` (`docs/amlogic-burning-mode.md`), not yet tried as a first boot.
      Today a GXL box first needs `amlcmd`'s recipe over the OTG cable, or the serial prompt.
- [ ] The boot before U-Boot, per SoC: each box's own DDR init, never one shipped for all.
- [ ] The radio's SDIO ID read by our U-Boot at boot into `dtcx2_input`'s `facts` as
      `sdio=<vendor:device>`, which picks the chip's defaults
      (`tools/dtcx/bases/facts.defaults.conf`), as a board's `BOARD_FACTS` does on the host. The
      factory tree cannot say the chip (appendix); `tvb-install` reads it from Linux, so this is
      only for the first boot's Bluetooth.
- [ ] An H616 bank's rail from `PIO_POW_VAL`, read by U-Boot at boot: the bank's voltage, and the
      PMIC regulator `[power_sply]` sets to it. The factory's `gpio_bias` cannot say it (appendix).
- [ ] A 5.4 box's `sys_config` into dtcx2 from our U-Boot: `dtcx2_stock_config`, then
      `dtcx2_translate` with it, as the X98H's tree is built from `factory_config.dtb`.
- [ ] A block the box does not fit is turned off: stock leaves them on, and on the H96 Max 3518D the
      unfitted IR receiver costs a shared group-IRQ storm. U-Boot can read the Ethernet PHY's ID
      over MDIO; the IR receiver, SD slot, S/PDIF and analog audio have no probe yet.
- [ ] A front panel from the vendor's node, as a conversion: `amediatech,yxt_vfd` (x98h),
      `rockchip,fd655_dev` (H96 Max RK3528), `amlogic, fd628_dev` (HK1); the segment map from
      stock's driver.
- [ ] The M20's prototype tree hung it, seen once (2026-12-18): a kexec into it on
      `6.18.68-tvb-meson64` from the default, then no network and no trial-guard reboot in 15
      minutes. Its own tree booted the same way. Next probe: `/sys/fs/pstore` after the power cycle,
      then the prototype with one difference from the board's tree put back at a time: Ethernet and
      IR enabled though not fitted, `cap-sdio-irq`, the radio's Bluetooth enable.
- [ ] `tvb-generic`, a package in `packages/`, not a board: every family's shared files, each used
      where `/proc/device-tree/compatible` names its family; every radio's firmware; `board-id` from
      the stock tree's `model`. On a box U-Boot knows, a first boot installs `tvb-<board>` in its
      place, by the board ID U-Boot leaves in the tree.
- [ ] One command line for every family: plain `earlycon` and no `cma=`. Every target's defaults now
      name the console (`stdout-path`) and carry the CMA pool `cma=` sets (16 MiB; GXL's 512 MiB,
      the M20's), which the kernel skips while `cma=` is given. With no board-level command line
      left, `/chosen`'s rule is revisited: the RK3528 vendor defaults drop its `bootargs` today
      because U-Boot writes them from `extlinux.conf`.
- [ ] `tvb-install` from the generic image writes the box's whole tree: `dtcx2 stock` on the eMMC,
      with the facts Linux reads (the radio's SDIO ID, `PIO_POW_VAL`, the Ethernet PHY's ID); a
      known box gets `tvb-<board>`. It saves stock's trees and boot package into the new system
      before it overwrites them.
- [ ] A guideline in `AGENTS.md`'s Kernel and drivers, then each radio driver checked against it: a
      wireless driver is board-abstract. It never keys on the board's name or root compatible, and
      takes no per-board file; what differs between boards is a fact that can be read from the stock
      Android setup (its device tree, `sys_config`, its vendor files, the SDIO ID), carried as a
      tree property its driver reads, and written by dtcx2 or the board's patch. Unset, the driver
      takes the choice safe on every board and logs that it did. Today the SWT6621S breaks it: its
      NV variant comes from the root compatible, through each board's `package.list` link
      (`bt_antenna` in `swt6621s.md` is the fix). The AIC8800, ATBM6031 and MT7668 drivers to be
      checked the same way.
- [ ] ⚡ The SWT6621S's plain NV name: with no board compatible, the driver's
      `SWT6621S_NV_SDIO.<compatible>.bin` is unmatched and it falls back to `SWT6621S_NV_SDIO.bin`,
      which nothing installs. `tvb-firmware-swt6621s` installs `SHARE`'s bytes under that name, a
      file, not a link. Once the driver writes the mode from `bt_antenna` (`swt6621s.md`), the
      file's mode no longer matters: the `ALONE` and `SHARE` copies and the boards' links go, and
      that file is the only NV file.
- [ ] Remote keymaps out of the kernel, as mainline's rc-core loads them: every tree's
      `linux,rc-map-name` is `rc-tvbian`, a default; `src/remote-mapper` writes each board's map as
      an `ir-keytable` TOML, which `tvb-<board>` installs with its `rc_maps.cfg` line; the keymap
      patches leave the kernel. One map cannot serve every box: the boards' maps disagree on 41 of
      711 NEC scancodes, mostly at the addresses 0x0000, 0x0004 and 0x0022 (appendix). A box with no
      board directory gets the boards' maps merged, the contested codes left out, until its own
      remote tables are read from its stock image.
- [ ] `tvb-remote-select` pairs a remote: "press every key you have", the input device grabbed and
      raw scancodes read; each per-remote map from `src/remote-mapper` (every stock's tables,
      v4l-utils' keymaps) ranked by the pressed codes it holds; the remotes holding all listed; a
      tie asks for a key they differ on. Maps are stored pristine, each key as stock's table names
      it; normalization, on by default, gives each key its canonical key (`docs/remote-keymap.md`)
      at the pick, from the shared rules and the remote's own label decisions stored beside its map.
      The pick goes in one file on the boot partition (`/boot/tvb/remote.conf`: the remote, whether
      normalized, its POWER and the codes U-Boot needs), which every layer reads; Linux applies it
      at boot (`ir-keytable`, rc-core's wake filter) and at once after the pick. A remote no map
      knows is learned, each key pressed once. Unpaired, the box loads the maps of the remotes its
      stock tree names (Rockchip's key tables; H616's `ir_power_key_code` list, each POWER code
      naming a remote), normalized, with their wake list; a box whose tree names none loads all maps
      merged without their contested codes (appendix), and the first login suggests pairing.
- [ ] The paired remote wakes the box from sleep and off: its POWER code into rc-core's
      `wakeup_protocols` and `wakeup_filter`, which the wake hardware's driver arms; unpaired, the
      tree's list. The known remotes hold 29 POWER codes, past every wake list's room (RK3528 PWM
      10, 16 on v4; H616's `ir_power_key_code` 9), so none can wake on all. RK3528: our
      `soc-rockchip-ir-power-key` takes its codes from the tree, not from the receiver's
      `gpio-ir-recv`, whose filter it would have to follow: the first probe. H616 and Amlogic: the
      code handed to the firmware that waits, once their deep suspend exists. `s2idle` wakes through
      the kernel's decoder and follows the pairing already.
- [ ] 👤 Decide: the remote in U-Boot, from `/boot/tvb/remote.conf`: a menu on HDMI (normal, boot
      from USB or SD, the loader), entered only by a held key (OK for 3 s) so a stray press cannot
      reach the loader. Mainline U-Boot has no IR input: a NEC decoder per family's IR block.

## Appendix: what is known

**What a board adds beyond the translation.** The target's defaults (`tools/dtcx/README.md`) give a
translated tree what every board on the target carries. What is left is each board's own, and its
factory tree does not say it: the name, the remote's keymap, the radio's chip, bank rails measured
on the box, blocks not fitted, a front panel. LED colours count too, but change nothing: every LED
has its `label`. `canonical.py` counts it against each `board.dtb`, 2026-12-18, the name's two lines
included:

| Target     | Translated alone | With defaults and fixes |
| ---------- | ---------------- | ----------------------- |
| H616 6.18  | 25 to 41         | 12 to 28                |
| RK3528 7.3 | 6 to 21          | 4 to 19                 |
| GXL 6.18   | 24               | 21                      |

Booting a known box on its translated tree without its patch, by `kexec_once.py --tree`, measures
what the rest costs; the H313 is the first candidate.

**What the factory tree says of the radio and the banks**, read from each `factory_board.dts`:

| Fact         | The tree's word                        | Wrong on                                      |
| ------------ | -------------------------------------- | --------------------------------------------- |
| radio chip   | Rockchip `wifi_chip_type`; H616 none   | HK1 (`rtl8822cs`), H96 Max RK3528 (`ap6275s`) |
| H616 PC bank | `gpio_bias { pc_bias = <1800>; }`      | Tanix TX1: `PIO_POW_VAL` `0x18`, PC at 3.3 V  |
| H616 rails   | `power_sply`: ALDO1 1.8 V, DLDO1 3.3 V | none seen                                     |

**`sys_config` in the stock boot package**, the `sunxi-package` at eMMC sectors 24576 and 32800
(items `u-boot`, `monitor`, `dtbo`, `dtb`, and `optee` on 5.4), read 2026-12-18:

| Image                                         | Kernel | `sys_config` in             |
| --------------------------------------------- | ------ | --------------------------- |
| Tanix TX1's eMMC, `backup/`                   | 4.9    | U-Boot's `dtb`              |
| X98H's `boot_package.fex`, `backup/internet/` | 5.4    | a tree inside item `u-boot` |

Both hold `power_sply`: ALDO1 1.8 V, DLDO1 3.3 V. X98H's also holds `key_boot_recovery` (PH9), and
its `dtb` `hdmi_power0 = "aldo1"`. Neither names the radio's chip, and x98h's `gpio_bias` is empty.
X98H's is the image's package, the one a flash writes; its eMMC copy is not read.

**One image, three families.** Each family reaches the image its own way, and the places do not
collide, so one image can carry all three loaders. It goes on a USB stick for a box with no card
slot, as the M20:

| Family | How the box reaches the image                                   | On the image                 |
| ------ | --------------------------------------------------------------- | ---------------------------- |
| RK3528 | the eMMC's idbloader SPL loads the card's FIT before the eMMC's | U-Boot FIT at sector 16384   |
| H616   | the boot ROM tries the card first                               | SPL and U-Boot at sector 16  |
| GXL    | stock U-Boot, its environment changed once: `aml_autoscript`    | the script, our U-Boot after |

Sources: `docs/rockchip-maskrom.md` (the boot order), `docs/h96max-m20/worklog.md`
(`recovery_from_sdcard`). GXL's environment change is `amlcmd`'s recipe over the OTG cable, setting
`bootcmd` to `run usb_on recovery_from_udisk storeboot` (`docs/amlcmd/worklog.md`), or the serial
prompt; the first boot's `aml_autoscript` then keeps it, and every later power-on boots the image.
The H616's SPL is the open part: mainline's needs the board's DRAM settings, which the stock `boot0`
on the eMMC holds. Reading them there at boot is a probe, never run.

**The translation in U-Boot.** `src/dtcx2` is `translate.py` in C on libfdt; `tools/dtcx/rules.py`
compiles each vendor dialect's conf and mainline's SoC tree into a rules blob U-Boot carries, one a
dialect (`src/dtcx2/README.md`). The decompiler, `canonical.py`, `semdiff.py` and `upstream.py` stay
host tools.

**Where the stock tree is.** `dtcx2_stock` reads it on each vendor's eMMC, by the layouts in
`src/dtcx2/README.md`: Allwinner's boot package, Rockchip's `boot` resource, Amlogic's multi-DTB in
`reserved`. ✅ equal to `factory_board.dtb` in all 8 `backup/` images and on the H313's eMMC
(`tests/dtcx2_stock.py`).

**Before U-Boot.** A box runs only its own factory DDR init. Allwinner's boot ROM tries the SD card
first, but mainline U-Boot's H616 DRAM settings are per board. Rockchip and Amlogic boot the eMMC
first, so the factory loader there would chain to the card.

**One kernel.** The vendor kernels, rk35xx 6.1 and 6.12, are Rockchip's alone. `meson64-next`,
`sunxi64-next` and `rk35xx-next2` all build kernel.org's stable 7.3, each with its own config and
patches: one config and every family's patches on one tree would make the generic kernel.

### Remote keymaps, merged (2026-12-18)

The seven mainline keymaps in `patches/linux/tvbian/` (each the merge of every remote its stock
knows) hold 711 NEC scancodes; 41 have different keys on different boards. The M2 Plus, H96 Max
RK3528 and HK1 agree with each other, as do the TX1 and X98H; the H313 and R69-1 differ from all.
Conflicting pairs, by address: 0x0000 107, 0x0004 32, 0x0022 27, 0x4040 12, 0x0080 12, 0x0001 6,
0x00b3 6, 0x00bf 1.

Each board's map merged with all others', its own key winning a clash, reads all 711 codes; the
other boards' codes it reads as its own key instead: H313 31, M2 Plus 34, H96 Max RK3528 23, HK1 26,
R69-1 4, TX1 36, X98H 33.
