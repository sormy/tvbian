# A generic image

One SD image that boots a box we have never seen: U-Boot reads the box's stock tree, translates it
into the kernel's dialect, and boots one kernel for every family.

Ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high, medium, low.

## What it becomes

Decided by the owner, 2026-12-25. Every per-board image goes; this is the only one.

- **Our board configs, mostly device-tree patches, become quirks in `tvb-config`**, which a user
  turns on or off: UHS off on the SD card, for one.
- **`tvb-install` installs it to the eMMC**, and writes beside the system: the box's facts as a
  file, its original device tree, the translated tree, and its family's U-Boot.
- **`tvb-config` can translate again**, from the facts file and the original tree, when `dtx` has
  gained rules.
- **`apt upgrade` leaves the tree and U-Boot alone.** A box that boots and works well keeps what it
  has; only its user asks for a new translation.

## Medium

- [ ] **One card boots any Rockchip, Allwinner or Amlogic box**: each family's loader where its boot
      path looks, each routing to its SoC's U-Boot. Nothing writes the eMMC's idbloader, boot
      package, vendor storage or secure storage; they are only read. Built 2026-12-24 and booted on
      no box; the Rockchip FIT's one-route version booted the 3518 (2026-12-20). The card's MBR
      holds the H616 SPL at sector 16, the FIT at 16384, a FAT at 32768 with `aml_autoscript` and
      the GXL U-Boot, the rootfs at 65536 (`src/u-boot-one/README.md`). Left: each family's first
      boot, below, and the `edge` kernel.
- [ ] 👤 **The H616 SPL's first run, on the H313**: `u-boot-one`'s SPL takes the DRAM settings from
      the eMMC's factory boot0 (`patches/u-boot` 0011), read before DRAM is up through an SRAM BSS.
      Built, never run. Serial on, the card in the slot; the H313's own system is on its card, so it
      needs a second card. Its `DRAM:` line and size against the board's own SPL.
- [ ] **The H616 SPL on a box whose eMMC holds TVBian**: the install writes mainline's SPL over
      boot0 at sector 16, and the card's SPL then stops. The install could keep stock's boot0 header
      where the card's SPL finds it, or the SPL could carry the settings it came up with.
- [ ] 👤 **The GXL U-Boot's first chain, on the M20**, in the same sitting as `tvb-usbboot`'s:
      `aml_autoscript` from a USB stick, run by the stock U-Boot, saves an env whose `bootcmd` tries
      the card and a stick before Android. The M20 has no SD slot fitted, so the card's image goes
      on a stick. `mmc 1` is the eMMC by U-Boot's bind order (`libretech-cc`'s tree has no `mmc`
      aliases; `sd_emmc_b` binds before `sd_emmc_c`), read from the source, not yet on a box.
- [ ] **The factory OP-TEE's memory reserved, where our U-Boot is chained from the factory one**:
      `0x08400000` to `0x08bfffff` on the RK3528 and RK3518. Without it Linux dies in its first
      second (the 3518, 2026-12-25). Read the range from the running OP-TEE or the loader's tags, in
      U-Boot's memory map and in the tree it hands on.
- [ ] 👤 **`tvb-usbboot` on a real box** (`docs/unified-image.md`, the design;
      `docs/unified-image-install.md`, the draft guide). It works on eMMC dumps and against
      stand-ins for `amlcmd`, `rkdeveloptool` and `sunxi-fel`. On the M20 first: factory Android
      restored to its eMMC, which holds TVBian now; then, on the OTG cable, `enable`, a boot from
      the stick, a boot without it, `undo`. Then the HK1.
- [ ] **`tvb-usbboot` for a 32-bit Rockchip box**: the stub and its loader out of scratch into
      `src/tvb-usbboot`, built with it; `enable` puts them in the first FIT's `uboot` image with the
      env that loads our U-Boot. The chain is proven on the 3518 from a card (worklog, 2026-12-25).
- [ ] 👤 **Android over the EL2 stub, on the 3518**: cold boots, sleep by its remote, a factory
      reset. Its eMMC asks for recovery with `--wipe_all`, so a first boot wipes Android's data: the
      owner's word first. Then the same FIT on the eMMC, once maskrom recovery is shown on that box.
- [ ] 👤 **`booti` into our U-Boot from a 64-bit factory U-Boot, on the HK1**, and a serial log of
      its stock boot: which exception level its kernel starts at.
- [ ] **The factory Allwinner U-Boot's commands, for `tvb-usbboot`**: `help` at its prompt on the
      H313 with its card out: are `itest` and `mw` there.
- [ ] **Amlogic routed by SoC**: the card has a GXL U-Boot only, and `aml_autoscript` starts it on
      any Amlogic box. The stock env names no SoC; a G12 or SM1 box needs its own U-Boot and a test
      the stock U-Boot can make safely, as a read of the chip ID at GXL's address faults elsewhere.
- [ ] **One U-Boot for every RK3528 box, `uboot/rk3528-dtx.conf`**: mainline's `generic-rk3528`, no
      board tree, no DDR blob. The eMMC's factory idbloader trains DRAM and loads the card's FIT; a
      step that needs the DDR init reads it from that idbloader, never from the image. First probed
      from an RK3528 box whose eMMC is still stock; the 3518's holds TVBian (worklog, 2026-12-20).
- [ ] **Boot the Rockchip router on the 3518**: `src/u-boot-one`, the FIT's only firmware, started
      by the box's own SPL as its BL31. It picks the SoC by what the boot core reads (`MIDR_EL1`,
      the GIC field of `ID_AA64PFR0_EL1`, an A53's `CBAR_EL1`, an A55's cluster core count), copies
      that SoC's BL31 and U-Boot out of its table, and starts that BL31; an unknown SoC parks it,
      and the box boots its eMMC once the card is out. Built and checked on the host. The RK3528's
      row was read on a box; the RK3328's, RK3399's, RK3568's and RK3588's are guessed from public
      data.
- [ ] **`u-boot-one` for the RK3576, and for boxes whose loader takes no FIT**: the RK3576's DRAM
      starts at `0x40000000`, where the router's one load address, `0x0a000000`, is not DRAM. RK3328
      and RK3399 boxes ship the miniloader, which loads `uboot.img` and `trust.img`, not a FIT. The
      RK32xx are out, 32-bit (the owner, 2026-12-23).
- [ ] **`./build.sh image unified`, a card for every RK3528 box**: no board's files; the
      `rk35xx-next2` kernel, every radio's firmware, `u-boot-one`'s loaders, the rules blobs in
      `/boot/dtx`, an extlinux entry with no tree line, so it boots the tree `dtx` left at
      `$fdt_addr`, and the RK3528 boards' command line. No idbloader: the eMMC's factory one runs
      first. The H616 and GXL boxes wait for the `edge` kernel and one command line.
- [ ] **A box with no board package names itself by what it has**, in the login banner where
      `board-name` goes:
      `Rockchip RK3528, 2 GB DDR3, 16 GB eMMC HS400, Wi-Fi AIC8800, Ethernet 100M`. Each value read
      on the box: the SoC from the tree's compatible, the RAM's size from the memory node, its type
      from the DDR init's report (where it leaves one: a probe), the eMMC's size and mode from the
      MMC core, the radio from its SDIO ID, the Ethernet's speed from the PHY. A value not found is
      left out, never guessed.
- [ ] **The download key on the stock firmware's channel and threshold**: the unified U-Boot reads
      SARADC channel 1 at mainline's threshold, so a box wired otherwise, or with channel 1 low,
      misses the key or enters the download mode on every boot. Decide where the channel and
      threshold come from and where the check runs; findings in the appendix.
- [ ] **`dtx`, a U-Boot command around `src/dtx`**: the stock tree from the eMMC (`dtx_stock`),
      `sys_config` where the boot package keeps it apart (`dtx_stock_config`), the facts stock's
      files state (`dtx_stock_facts`), translated by the rules blob `dtx_detect` picks into
      `fdt_addr`, which extlinux boots; `board.dtb` where the box is known. The facts pick the
      chip's defaults (`tools/dtxpy/bases/facts.defaults.conf`), as `BOARD_FACTS` does on the host.
- [ ] **The unified card's own defaults gone**: `image/unified.dtx.defaults.conf`, which only its
      rules blobs carry, sets the 3518's 200 ms `power-off-delay-us` on every box it boots; the M2
      Plus needs it too, the HK1 2 s. Gone once each delay is proved unneeded or its driver resets
      its chip (`swt6621s.md`, `aic8800.md`).
- [ ] **dtx takes any device tree and writes the variant TVBian boots**: a vendor's dialect,
      mainline's of any version, another distribution's. Today only the vendor dialects have rules,
      so a box whose eMMC holds a mainline tree matches none and `dtx` falls back to U-Boot's
      generic tree. Each input becomes a source dialect with its `detect` lines, every one ending in
      the target's defaults, fact defaults and fixes. Mainline's is one dialect for every version:
      identity rules, each node its counterpart and each property `same`. Bindings are a stable ABI,
      deprecated but never renamed, so an older tree only lacks the blocks added since (the RK3528's
      GPU in 6.17, its watchdog in 7.2), which the target's dtsi brings. Detection tells the
      vendor's tree from mainline's: `rockchip,pm-rk3528` in every RK3528 factory tree, never
      upstream; `rockchip,rk3528-qos` in every upstream release since 6.15, in no factory tree.

- [ ] **`tvb-config`, quirks and a new translation**: a user picks a fix, such as UHS off on the SD
      card's host (`no-1-8-v`), and it writes a device-tree overlay that U-Boot loads on top of the
      box's tree (`fdtoverlays` in `extlinux.conf`), kept across kernel upgrades. Its second job
      runs `dtx` again on the box's facts file and original tree, shows what changes, and keeps the
      old tree to go back to. Each quirk set is a finding for the translator's rules.
- [ ] **Every `board.patch` line sorted into a rule, a fact or a quirk**, from the appendix's table:
      what a box can't tell becomes a `tvb-config` quirk, with the boards that need it. The board
      directories' trees and `tvb-<board>` packages then go. Each board we have boots the unified
      image with its quirks and passes the regression first.

- [ ] **The stock tree found on a Linux install too, after Android's layouts**: a box running
      Armbian, LibreELEC, ophub's builds or TVBian itself keeps its tree as a file, named by its
      boot config. U-Boot finds and loads it, in `u-boot-one`'s preboot script; dtx gets the tree
      and its source as a fact, and translates it like any other. The script reads, at each
      partition's root and under `/boot/`: `extlinux/extlinux.conf` (`fdt`, `fdtoverlays`),
      `armbianEnv.txt` (`fdtfile`, `overlays`, `user_overlays`, `overlay_prefix`), `uEnv.txt`
      (`FDT=`), `uEnv.ini` (`dtb_name=`), the last three by `env import -t`; overlays by
      `fdt apply`, as the distribution's script applies them. Where no file names the tree (`FDTDIR`
      alone, or no `fdtfile`), there is none to take. The Android stock tree is the box's own; a
      Linux one is the distribution's pick, often a sibling's (ophub's H96 Max M2 boots
      `rk3528-mangopi-m28k.dtb`), so the source fact reaches the report. An installed TVBian box
      needs this most: its install replaces the Rockchip GPT and the Amlogic DTB, leaving
      `/usr/lib/tvb/board.dtb`.
- [ ] ⚡ **Nothing leaves the tree unreported.** Three removals write no report entry today: a
      defaults or facts line set to `none` (`defaults.c`'s `set()`: the RK3528's `bootargs` and
      `support-multi-area`, the M20's `cap-sdio-irq` while that rule was live), the LED rule's
      `linux,default-trigger` (`convert.c`), and the cooling maps of a device whose OPP table was
      withheld (`finish.c`'s `unthrottle()`). Each a `dropped` entry with what and where, in dtx and
      its Python twin alike; `tests/dtx_boards.py` keeps them equal.
- [ ] **`cap-sdio-irq` on the M20's SDIO host: a bug, fixed in the kernel.** The factory's caps ask
      for it, the translator writes it, and with it the box hangs at boot on 6.18.68, beyond the
      lockup detectors and the trial guard (2026-12-19, `docs/h96max-m20/worklog.md`). It hung with
      `mt7663s` and `btmtksdio` blacklisted too, twice in two: the host's side, `meson-gx-mmc`, not
      the MT7668 patches. Today the board's patch deletes it. The kernel takes the interrupt as the
      vendor's does, the tree keeps what the factory asks, and the board's line goes. Next: serial
      on the hang.
- [ ] GXL's `detect` marker for S905X and S905W vendor trees: `amlogic,meson-gxlx-periphs-pinctrl`
      marks the S905L only, and the S905X's vendor compatible is mainline's too.
- [ ] A box no rule covers boots degraded, never wrong: a vendor node without a proven rule is left
      out and reported, not guessed.
- [ ] **The image on `tvb-edge`**, once it lands (`README.md`, the four kernels): `image/unified.sh`
      still installs `rk35xx-next2`, and `UNIFIED_RULES` translates for 6.18 on GXL and the H616,
      where edge is 7.3.
- [ ] The image saves an unknown box's stock trees and logs to the card, the start of its board
      directory.
- [ ] GXL's first boot without the cable: the button held at power-on runs `update`, which runs a
      USB stick's `aml_autoscript` (`docs/amlogic-burning-mode.md`), not yet tried as a first boot.
      Today a GXL box first needs `amlcmd`'s recipe over the OTG cable, or the serial prompt.
- [ ] An H616 bank's voltage read by our U-Boot at boot: `PIO_POW_VAL` (`0x0300b348`), one bit a
      bank from PA, set at 1.8 V, into `dtx_input`'s `facts` as `vcc-p<bank>=<mV>` for each bank
      mainline's pin controller supplies. The translator already turns those facts into the banks'
      supplies and the wired hosts' `vqmmc-supply` (`tools/dtxpy/README.md`, Defaults), as the
      H313's and TX1's `BOARD_FACTS` do on the host.
- [ ] A block the box does not fit is turned off: stock leaves them on, and on the H96 Max 3518D the
      unfitted IR receiver costs a shared group-IRQ storm. U-Boot can read the Ethernet PHY's ID
      over MDIO; the IR receiver, SD slot, S/PDIF and analog audio have no probe yet.
- [ ] No patch line without a source on the box (appendix, every patch line): each kind of line
      becomes a target rule or a fact's default, or the box does without it. Those with no source
      need another answer: the name (a generic name; nothing keys on a board's compatible), a block
      not fitted with nothing to probe (left on unless it does harm, the harm then probed for), the
      R69-1's power LED, active-high in its factory tree and active-low on the board.
- [ ] LEDs found by what they do, not renamed per board: the shared LED hooks by `function`, or a
      target rule from the vendor's `label` and `linux,default-trigger`; the five boards' renames
      then go.
- [ ] A vendor node that fails on mainline is the target's rule, not a board's: the HK1's `dmc` and
      GPU supply, the M2 Plus's `pvtm`, the RK3528 UARTs' `dma-names`, the SoC compatible.
- [ ] `tvb-generic`, a package in `packages/`, not a board: every family's shared files, each used
      where `/proc/device-tree/compatible` names its family; every radio's firmware; `board-id` from
      the stock tree's `model`.
- [ ] One command line for every family: plain `earlycon` and no `cma=`. Every target's defaults now
      name the console (`stdout-path`) and carry the CMA pool `cma=` sets (16 MiB; GXL's 512 MiB,
      the M20's), which the kernel skips while `cma=` is given. With no board-level command line
      left, `/chosen`'s rule is revisited: the RK3528 vendor defaults drop its `bootargs` today
      because U-Boot writes them from `extlinux.conf`.
- [ ] **`tvb-install` installs the unified image to the eMMC.** It writes a facts file (what `dtx`
      found, and what Linux reads: the radio's SDIO ID, `PIO_POW_VAL`, the Ethernet PHY's ID), the
      original tree, the translated tree and the family's U-Boot. It saves stock's trees and boot
      package into the new system before it overwrites them. The card's FIT, 5.1 MiB, outgrows the
      eMMC's 4 MiB `uboot` partition, and the card's rootfs starts at 65536, past the FAT: the
      install writes each family's layout, not the card's sectors.
- [ ] **No package upgrade replaces an installed box's tree or U-Boot.** Today `tvb-<board>` ships
      `/usr/lib/tvb/board.dtb` and a kernel upgrade may bring another; the unified system's files
      belong to no package. Test: an upgrade over an install leaves both checksums as they were.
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
- [ ] **A vendor tree reaches mainline in a build step, not by hand**: `tools/dtxpy/translate.py`
      and a `.translate.conf` per vendor base, for the H616 and GXL boards. Left: the H616's open
      questions (ADC keys, the AC200, LCD) and its speed-grade bits but `0x5c00`'s; the GXL's (the
      virtual RTC, the vendor's SPI); the RK3528 stays vendor.
- [ ] A front panel from the vendor's node, as a conversion: `amediatech,yxt_vfd` (x98h),
      `rockchip,fd655_dev` (H96 Max RK3528), `amlogic, fd628_dev` (HK1); the segment map from
      stock's driver.

## Low

- [ ] **The 3518's factory SPL misreads the first FIT on an SD card**: the factory SPL read the FIT
      at SD sector `0x4000` with a bad sha256 on its `router` node and booted the copy at `0x5000`
      (one cold boot, the JC1S5 card, `tvbian-unified-trixie-2026-12-23`, 2026-12-23). The card's
      two copies, 1 MiB each, match each other and the image's sha256, so the SPL misread the first.
      Next: ten cold boots, counting how often it recurs.
- [ ] **The remote in U-Boot, once the image boots and installs**: nice to have, not required. A
      menu on HDMI, its trade-offs reviewed first; a held key on the remote that enters the boot
      ROM's loader (maskrom, FEL or Amlogic's burning mode) or boots from USB. Mainline U-Boot has
      no IR input: a NEC decoder per family's IR block, its map from `/boot/tvb/remote.conf`.
- [ ] The per-board images retired, once: every family ships a mainline kernel (RK3528's is the
      vendor's 6.1 today), H616's first stage reads the box's DRAM settings, and `tvb-install` and
      `tvb-config` do what the board packages did. A box installed from a per-board image needs a
      way over that keeps it booting.
- [ ] The import route deprecated (`docs/bring-up/import.md`, `docs/board-import.local.md`) once the
      generic image boots a box we have never seen; its loader and DRAM items go with it.
- [ ] A guideline in `AGENTS.md`'s Kernel and drivers, then each radio driver checked against it: a
      wireless driver is board-abstract. It never keys on the board's name or root compatible, and
      takes no per-board file; what differs between boards is a fact that can be read from the stock
      Android setup (its device tree, `sys_config`, its vendor files, the SDIO ID), carried as a
      tree property its driver reads, and written by dtx or the board's patch. Unset, the driver
      takes the choice safe on every board and logs that it did. The SWT6621S follows it: its NV
      file by `bt_antenna`. The AIC8800, ATBM6031 and MT7668 drivers to be checked the same way.
- [ ] **To consider: `board.dts` that includes the factory tree, in place of `board.patch`** (and
      `uboot.dts` for `uboot.patch`): `#include "factory_board_translated.dts"`, then the board's
      decisions as `&label { }` amendments, `/delete-property/` and `/delete-node/`. No context
      lines to break when the translation changes, and it reads like mainline's board files; a
      comment-only hunk has no place, the flat tree becomes a build output, and dtc's order makes
      the proof a sorted compare. Every board converts in one pass, each dtb proven
      sorted-identical. `upstream.py` already writes that view against the SoC dtsi, proven
      equivalent within semdiff's coverage.
- [ ] **`tools/dtxpy/bases/`: out of `tools/`.** Each `.conf` describes a kernel's or a U-Boot's
      trees, headers and vendor properties: data beside what it describes, not tool code. The
      boards' `BOARD_*_DTB_SOURCE` and `_TARGET` name them.
- [ ] The RK3528 translation's dropped xHCI quirks shown safe with a USB 3 device in the port; the
      boot logo, and `system-monitor`'s floors (PVTM's low-temperature item in
      `rk35xx-mainline.md`).
- [ ] The H616 banks' rails from stock's `power_sply`, beside `PIO_POW_VAL`: the X98H's PG on ALDO1
      and PF, PH, PI on DLDO1, as its `sys_config` names them. Its `0x5c` facts alone move the Wi-Fi
      host's `vqmmc` from ALDO1 to the fixed 1.8 V rail (2026-12-19). Proven by build and semdiff;
      untested on the X98H, which is not here.

## Appendix: what is known

**What a board adds beyond the translation.** The target's defaults (`tools/dtxpy/README.md`) give a
translated tree what every board on the target carries. What is left is each board's own, and its
factory tree does not say it: the name, the remote's keymap, the radio's chip, bank rails measured
on the box, blocks not fitted, a front panel. `canonical.py` counts it against each `board.dtb`,
2026-12-18, the name's two lines included:

| Target     | Translated alone | With defaults and fixes |
| ---------- | ---------------- | ----------------------- |
| H616 6.18  | 25 to 41         | 12 to 28                |
| RK3528 7.3 | 6 to 21          | 4 to 19                 |
| GXL 6.18   | 24               | 21                      |

**Every patch line by where a box could read it**, from each `board.patch` and `next2/board.patch`
and its comment, 2026-12-18. A line with no source on the box is one the generic image goes without:

| Patch line                                  | Boards                                    | Source on the box                        |
| ------------------------------------------- | ----------------------------------------- | ---------------------------------------- |
| `model`, the board's compatible             | all                                       | none: stock names the SoC's EVB          |
| a SoC compatible (`rk3528a`, the H616 last) | RK3528 boards, H616 boards, M20           | the SoC's ID: a target rule              |
| remote keymap (`rc-map-name`, `key_table`)  | all with IR                               | stock's key layouts, in its system image |
| front panel                                 | H96 Max RK3528, HK1, X98H                 | stock's panel driver and its config      |
| radio: BT compatible, power-off, enables    | all                                       | the SDIO ID: a fact's default            |
| block not fitted, turned off                | 3518D, M20, TX1, R69-1, M2 Plus           | the PHY's ID; none for IR, jacks, slots  |
| LED renamed `power`/`standby`               | 3518, 3518D, M2 Plus, R69-1, M20          | the vendor's label or trigger: a rule    |
| LED polarity the factory tree has wrong     | R69-1, M20                                | M20: its `sysled`; R69-1: none, measured |
| a vendor node that fails on mainline        | HK1 (`dmc`, GPU), M2 Plus (`pvtm`), UARTs | the SoC: a target rule                   |
| stock's runtime values (sample delay, USB)  | TX1, M20                                  | stock's runtime tree or its init         |
| the EPHY: AC300 by the SID, its clock       | H313, X98H                                | the SID; `tv_pwm_ch`                     |
| `ethernet0` on the Wi-Fi with no jack       | TX1                                       | follows a PHY not fitted                 |

Booting a known box on its translated tree without its patch, by `kexec_once.py --tree`, measures
what the rest costs. The H313, 2026-12-19: `dtx translate` with its `BOARD_FACTS`, no patch, differs
from its shipped tree in the compatible, the model and the IR map's name alone; every block came up
as on its default but the remote, whose receiver loads `rc-empty` and decodes nothing.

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

**The translation in U-Boot.** `src/dtx` is `translate.py` in C on libfdt; `tools/dtxpy/rules.py`
compiles each vendor dialect's conf and mainline's SoC tree into a rules blob U-Boot carries, one a
dialect (`src/dtx/README.md`). The decompiler, `canonical.py`, `semdiff.py` and `upstream.py` stay
host tools.

**Where the stock tree is.** `dtx_stock` reads it on each vendor's eMMC, by the layouts in
`src/dtx/README.md`: Allwinner's boot package, Rockchip's `boot` resource, Amlogic's multi-DTB in
`reserved`. ✅ equal to `factory_board.dtb` in all 8 `backup/` images and on the H313's eMMC
(`tests/dtx_stock.py`).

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

### The download key's channel and threshold (2026-12-20)

Both factory trees of every RK3528 board here carry an `adc-keys` node:

| Tree                | Channel       | Key                                    | Press threshold |
| ------------------- | ------------- | -------------------------------------- | --------------- |
| `factory_uboot.dts` | `<&saradc 1>` | `KEY_VOLUMEUP`, every board            | `9`             |
| `factory_board.dts` | `<&saradc 1>` | `KEY_VOLUMEUP`; `KEY_F11` on the 3518D | `1750` µV       |

- The stock U-Boot's tree is the source: it is the tree the vendor's U-Boot reads the key from. The
  kernel's tree is the fallback, and its key code can be remapped.
- Mainline calls `rockchip_dnl_key_pressed()` in `board_late_init()`, before `preboot`, where `dtx`
  runs. A check on a channel `dtx` found runs in the preboot script (`adc single`, then the
  `BOOT_BROM_DOWNLOAD` flag and `reset`), with mainline's own check left out.
- Unknown: the unit of the stock U-Boot tree's `9`, and whether the vendor's U-Boot picks the key by
  `KEY_VOLUMEUP`. Next probe: the vendor U-Boot's adc-key driver and its
  `rockchip_dnl_key_pressed()`.
- Allwinner states its key in `sys_config`'s `[key_boot_recovery]`; Amlogic's source is not looked
  at.

### USB boot over OTG, by family (2026-12-24)

The design and its state: `docs/unified-image.md`. What is open or was found, by family:

| Family    | USB ID      | Factory U-Boot (read from)                                  |
| --------- | ----------- | ----------------------------------------------------------- |
| Amlogic   | `1b8e:c003` | `aml_autoscript` from USB (`README_AMLOGIC.md`)             |
| Rockchip  | `2207`      | `usb`, `fatload`, `go`; `booti` on the 64-bit variant alone |
| Allwinner | `1f3a:efe8` | `fatload`, `go`; no USB host storage (`u-boot.bin` strings) |

- **Rockchip, the env.** The new default env has to fit the old one's bytes: dropping the `mtd`,
  `pxe` and `dhcp` targets made the room on the 3518. The probe's `bootcmd` used `booti`, which the
  32-bit variant lacks: there it is `go` on the stub's trampoline. Every `usb start` costs boot time
  with no stick in, not measured yet.
- **Rockchip, the stub.** The `uboot` image holds a small loader, the stub, the factory U-Boot and
  its tree; the loader puts each where it runs. The code is in scratch:
  `build/tmp/tvbian-packaging/`, `stub/` and `el2fit/`.
- **Rockchip, our U-Boot.** v2026.10's `rk3528.dtsi` has no USB controller nodes. Added in scratch
  from our kernel trees (`usb2phy@ffdf0000`, EHCI `ff100000`, OHCI `ff140000`, DWC3 `fe500000`):
  built, never run. It becomes a `patches/u-boot` patch once it reads a stick. The preboot loads the
  rules from the card only (`mmc 1:2`); a stick needs `usb 0:2` too, as GXL's has.
- **Allwinner.** The factory U-Boot cannot see a stick, so its env always chain-loads ours, kept on
  the eMMC; ours, with no stick, has to hand back to Android. A flag that survives a reset (an RTC
  general-purpose register), read by the factory env, is the candidate. Its `itest` and `mw` show
  only as names in the binary, no help text: next probe, `help` at its prompt. FEL's loader can be
  `sunxi-h616.bin`, which takes DRAM from the eMMC's boot0 (`patches/u-boot` 0011).
- **Any port.** `aml_autoscript`'s `tvb_boot` and the GXL preboot try `usb 0` only; each has to try
  every USB storage device in turn.
