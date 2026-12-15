# A generic image

One SD image that boots a box we have never seen: U-Boot reads the box's stock tree, translates it
into the kernel's dialect, and boots one kernel for every family.

- [ ] dtcx's translation in C: the same tree as `translate.py` from every board's factory tree, byte
      for byte, built with libfdt alone.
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

**The size of the port.** `translate.py` is 783 lines, `conversions.py` 916, with `dts.py`,
`vocabulary.py`, `mainline.py` and `references.py` beside them; a base's `.translate.conf` is 175 to
577 lines. The translation reads mainline's SoC dtsi as a target; U-Boot would carry it compiled,
one blob a SoC. The decompiler, `canonical.py`, `semdiff.py` and `upstream.py` stay host tools.

**Where the stock tree is.** In a Rockchip firmware image, `boot.img`'s `RSCE` resource,
`rk-kernel.dtb`; on the eMMC, the `boot` partition holds that image. In an Allwinner image,
`sunxi.fex`; where it sits on the eMMC is not traced yet, nor Amlogic's. Each needs a reader in
U-Boot.

**Before U-Boot.** A box runs only its own factory DDR init. Allwinner's boot ROM tries the SD card
first, but mainline U-Boot's H616 DRAM settings are per board. Rockchip and Amlogic boot the eMMC
first, so the factory loader there would chain to the card.

**One kernel.** The vendor kernels, rk35xx 6.1 and 6.12, are Rockchip's alone. `meson64-next`,
`sunxi64-next` and `rk35xx-next2` all build kernel.org's stable 7.3, each with its own config and
patches: one config and every family's patches on one tree would make the generic kernel.
