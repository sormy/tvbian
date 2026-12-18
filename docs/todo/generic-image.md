# A generic image

One SD image that boots a box we have never seen: U-Boot reads the box's stock tree, translates it
into the kernel's dialect, and boots one kernel for every family.

- [ ] GXL's `detect` marker for S905X and S905W vendor trees: `amlogic,meson-gxlx-periphs-pinctrl`
      marks the S905L only, and the S905X's vendor compatible is mainline's too.
- [ ] dtcx2 applies the target base's `fix` lines, as `fixes.py` does after a board's patch.
- [ ] A U-Boot command that finds the stock tree on the eMMC, translates it, and boots with it;
      `board.dtb` where the box is known.
- [ ] A box no rule covers boots degraded, never wrong: a vendor node without a proven rule is left
      out and reported, not guessed.
- [ ] One kernel for every family: mainline arm64, the families' drivers and patches as modules.
- [ ] The image saves an unknown box's stock trees and logs to the card, the start of its board
      directory.
- [ ] The boot before U-Boot, per SoC: each box's own DDR init, never one shipped for all.

## Appendix: what is known

**What a board adds beyond the translation.** Each board's `board.patch` changes 48 to 134 lines on
top of `translate.py`'s output: LED names, a front panel's digits, the recovery button, vendor nodes
disabled for doing harm. A generic box lacks all of it. Booting a known box on its translated tree
without its patch, by `kexec_once.py --tree`, measures that gap; the H313 is the first candidate.

**One card, three families.** Each family reaches the card its own way, and the places do not
collide, so one image can carry all three loaders:

| Family | How the box reaches the card                                    | On the card                  |
| ------ | --------------------------------------------------------------- | ---------------------------- |
| RK3528 | the eMMC's idbloader SPL loads the card's FIT before the eMMC's | U-Boot FIT at sector 16384   |
| H616   | the boot ROM tries the card first                               | SPL and U-Boot at sector 16  |
| GXL    | stock U-Boot runs `aml_autoscript` from the card's first FAT    | the script, our U-Boot after |

Sources: `docs/rockchip-maskrom.md` (the boot order), `docs/h96max-m20/worklog.md`
(`recovery_from_sdcard`). The H616's SPL is the open part: mainline's needs the board's DRAM
settings, which the stock `boot0` on the eMMC holds. Reading them there at boot is a probe, never
run.

**The translation in U-Boot.** `src/dtcx2` is `translate.py` in C on libfdt; `tools/dtcx/rules.py`
compiles each vendor dialect's conf and mainline's SoC tree into a rules blob U-Boot carries, one a
dialect (`src/dtcx2/README.md`). The decompiler, `canonical.py`, `semdiff.py` and `upstream.py` stay
host tools.

**Where the stock tree is.** In a Rockchip firmware image, `boot.img`'s `RSCE` resource,
`rk-kernel.dtb`; on the eMMC, the `boot` partition holds that image. On the Tanix TX1's eMMC, the
boot package at sectors 24576 and 32800 holds the `dtb` (`docs/tanix-tx1-v2/board.md`); Amlogic's is
not traced yet. Each needs a reader in U-Boot.

**Before U-Boot.** A box runs only its own factory DDR init. Allwinner's boot ROM tries the SD card
first, but mainline U-Boot's H616 DRAM settings are per board. Rockchip and Amlogic boot the eMMC
first, so the factory loader there would chain to the card.

**One kernel.** The vendor kernels, rk35xx 6.1 and 6.12, are Rockchip's alone. `meson64-next`,
`sunxi64-next` and `rk35xx-next2` all build kernel.org's stable 7.3, each with its own config and
patches: one config and every family's patches on one tree would make the generic kernel.
