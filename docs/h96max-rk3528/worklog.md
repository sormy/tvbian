# H96 Max RK3528 worklog

## 2026-11-07 — import from a stock image

- Source: BOXPUT's `H96 Max RK3528 20230630.1201.img`. Identity: H96's product page and Armbian
  forum #59122's board photos (`RK3528_DDR3_8X4_V12`), read by the human.
- Wrong turn: the image was first imported as the H96 Max M2's, from ophub #2404's recovery link,
  then taken for the M1's; the board was built as `h96max-m2` before the image was checked against
  any photo. It is neither: the M2's board carries an RTL8211F on `gmac1`, which this image does not
  describe.
- The image is this board's: its DDR init and kernel DTB are byte-identical to what #59122's owner
  carved from this board; their stock boot log prints the same DDR banner and brings up the 100 Mbit
  `gmac0`.
- The image: `RKFW` built 2023-06-30; an `LDR ` loader; an `RKAF` archive, model `H96_Max_RK3528`,
  GPT; `super.img` sparse, ext4 inside.
- The DDR init, V1.05 (`2eef4a672d`, 23/04/14), is rkbin's `rk3528_ddr_1056MHz_4BIT_PCB_v1.05.bin`
  byte for byte.
- The idblock: the loader's FlashHead, FlashData and FlashBoot, RC4 per 512 bytes, padded to 2 MiB.
  Whole-buffer RC4 also yields `RKNS`, with a wrong DDR init.
- The trees: the kernel's from `boot.img`'s `rk-kernel.dtb` (`rk3528-evb2-ddr3-v10`), U-Boot's from
  `uboot.img`'s FIT `fdt`. Both decompile with every cell named. `board.patch` is the `rk35xx`
  recipe; `uboot.patch` the M2 Plus's conversion, its board values checked against this stock tree.
- Stock's remote: six `ir_key` tables and `ffa90030_pwm.kl`; nothing marks the bundled one.
- The front LCD: `fd655_dev` on GPIO4 19 and 20; stock's log names clock and data the other way
  round. No driver packaged; jefflessard/tm16xx-display lists `fdhisi,fd655`.

## 2026-11-08 — the radio, a U-Boot fix, the release

- Bluetooth runs on `uart2`, as stock does: `bt_vendor.conf` sets `/dev/ttyS2`, AIC's library speaks
  H4 over it. Wi-Fi on SDIO. The R69-1's split and serdev node.
- The radio, from this board's stock boot log: AIC8800D80, `chip rev: 7`, `chip_sub_id=2`, the
  R69-1's. Radxa's driver picks the R69-1's firmware set for it. Radxa ships no U01 set;
  `firmware/aic8800/README.md` corrected.
- The calibration: this image's, the R69-1's stock and radxa's `aic_userconfig_8800d80.txt` apply
  the same values, AIC's template; they differ in key layout alone.
- The image lags the board's own stock: a 2023 radio driver and calibration against 2024's, over the
  same DTB and DDR init.
- `uboot.patch` fix: the console's `stdout-path` stayed on `uart2`, the radio's UART; set to UART0,
  the debug header, as stock's `fiq-debugger`.
- Renamed `h96max-rk3528`. Built: trees, loader, U-Boot, `tvb-h96max-rk3528`, the image. Read off
  the image: the idblock at sector 64, our U-Boot at 16384, `board.dtb` byte-identical,
  `board-{id,name,pcb}` right. `./build.sh test` passes.

## 2026-11-14 — every public "M2" source is this image

- d5stick's `01_dtbdump_rockchip,rk3528-evb2-ddr3-v10.dtb` (ophub #2404) is byte-identical to
  `factory_board.dtb`: carved from this image, not read off an M2.
- ophub's `android_tv_h96-max-m2_rk3528.tar.xz` holds this image (2,446,783,050 bytes) and a photo
  of a board's back; its `…_ota_rk3528-20230630.1201.zip` is the same build.
- The M2 itself, from #2404's stock dmesg: an RTL8211F at 1 Gbps on `gmac1`, an AIC8800 module.
  Importing it needs a tree read off an M2.

## 2026-11-17 — a next2 tree, built, never booted

- `next2/`: the mainline kernel's tree, translated from this factory tree with the M2 Plus's choices
  and this board's own ports: TVE, the analog codec, S/PDIF, USB 3, IR without a keymap (the bundled
  remote's `0xfd01` table is inferred, not pressed), the logic and GPU rails held at the factory's
  900 mV. Built and proven; the box is not here.

## 2026-11-19 — an owner's unit runs it

- An owner's 4 GB / 32 GB unit, by email: booted the image from a microSD, `tvb-install` to the
  eMMC, and it boots from there; `apt update && apt upgrade` ran. Writing the image to the eMMC
  directly did not work for them; how is asked. Their PCB marking is asked too.
- `BOARD_SUPPORT=tested_by_user`, 👤 in README; `board.md` marks the microSD boot and the eMMC
  install ✅ by that report.

## 2026-11-22 — the front panel, blind

- The factory's `fd655_dev` drives the panel on GPIO4 C3 (clock) and C4 (data). The owner reads its
  symbols: wifi, network, colon, pause, play, USB, timer.
- tm16xx-display's `devices/h96-max.dtso` and `rk3566-h96-max-v56.dtso` carry one map with those
  seven symbols: an FD6551 at `0x24`, digits on grids 4 to 1, segments `3 1 2 6 4 5 0`, the symbols
  on grid 0. The vendor tree's patch adds the bus and disables `fd655_dev`; on next2 the translation
  makes the bus from `fd655_dev`, and the patch puts the panel on it.
- No other enabled node holds the two pins: `i2c0m0`, `pwm0m0` and `pwm1m0` stay disabled; the PWM
  regulators use PWM2, 4 and 7. Untested on the box.

## 2026-12-08 — next2: the decoder IOMMU's reset and its CABAC clock

- `boards/h96max-rk3528/next2/board.dts` regenerated: `vdec_mmu` without
  `rockchip,disable-mmu-reset`, `CLK_HEVC_CA_RKVDEC` its third clock, as on every RK3528 next2 tree.
  Untested on this box; the 3518, 3518D, R69-1 and HK1 carry it.

## 2026-12-09 — an owner's report: the radio is an AIC8800, not the D80

The owner's unit, installed to the eMMC and upgraded, on the vendor 6.1.172 kernel: Ethernet up at
100 Mbit, suspend from the remote's power key and IR wake work (`PM: suspend entry (deep)`, then
resume, in their dmesg). Wi-Fi and Bluetooth down.

- Its card reads `vid:0x5449 did:0x0145`, `SDIO_DEVICE_ID_AIC8801` in the driver; stock's log
  (Daninet's) shows `0xC8A1:0x0082`, the D80. One PCB, two radios.
- The driver asked for `aic8800/fw_patch_table_u03.bin`, which `tvb-firmware-aic8800` lacked, and
  powered the card off; Bluetooth's `0x0c03` timeouts follow from that.
- The stock image ships the AIC8800, DC and D80 sets. Fix: the package carries every chip's set.
  Built, not run.

## 2026-12-09 — the front panel's clock on C4

- The owner's unit: `tm16xx-i2c 8-0024: -ENXIO`, no acknowledge, with SCL on line 147 (GPIO4 C3), as
  the factory node's `clk_pin` names it.
- Stock's own driver logs `leds_clk = 148`, `leds_dat = 147`: clock on C4. Swapped in `board.patch`
  and in the dtxpy rule that builds next2's bus. Both trees rebuilt, not run.
- Its code confirms it: `objdump` on the stock `boot.img`'s kernel finds the probe by the address of
  its `leds_clk = %d` string. The probe never reads `clk_pin` or `dat_pin`; it stores 148 and 147.
  The byte writer puts each bit on 147 and pulses 148, MSB first.

## 2026-12-09 — the bundled remote is not `0xfd01`

- The owner's `evtest`: OK arrives `KEY_REPLY`, home `KEY_HOME`, mouse `KEY_TEXT`, menu `KEY_MENU`:
  factory codes, and `0xfd01`'s remap did not fire.
- The twelve keys pressed match `ir_key4` (`0x7f80`) exactly, and fit `0x4040`, `0x1dcc` and
  `0xfe01` as well. Its usercode, from `code_print`, settles which table to remap.
- `0xfd01`'s remap, a guess by elimination, dropped.
- `ir_key4` (`0x7f80`) onto the canonical keymap: of the six tables, only its keys are exactly the
  photo's twelve buttons. OK `KEY_OK`, home `KEY_HOMEPAGE`, mouse `KEY_TOUCHPAD_TOGGLE`; the others
  stay the factory's. Tree rebuilt, not run.

## 2026-12-09 — import rules from this board

`docs/bring-up/import.md`'s bites: a unit's radio is not the board's, a vendor property's name is
not its wiring where its driver's log or code disagrees, and a remote's table is picked by its keys,
never by elimination. A built-in vendor driver is read in the stock kernel itself, with `objdump`.

## 2026-12-10 — the bundled remote on next2

- `media-rc-keymaps-h96max-rk3528.patch`: `rc-h96max-rk3528`, NEC address 0x80, its twelve keys from
  `ir_key4`, each the vendor code inverted as the HK1's keymap reads its own. next2's receiver names
  it.

## 2026-12-11 — the encoder in its power domain, not run here

- `board.dtb` gains the RK3528 base's `fix` lines: the encoder and its IOMMU in `PD_RKVENC`. Not
  booted on this box; the same lines passed on the HK1, the H96 Max 3518 and 3518D, the R69-1 and
  the M2 Plus, the same encoder node on each.

## 2026-12-12 — the encoder's bus interface reset, not run here

- `board.dtb` gains the base's BIU `fix` lines; not booted on this box. The same lines passed on the
  HK1 and its four siblings.

## 2026-12-17 — the front panel's map from stock's driver

- Stock's 2023 kernel, symbols rebuilt by `vmlinux-to-elf`: `LedShow` looks each character up in a
  (character, byte) table, `0` as `0x3f`, and `FD655_Disp` writes characters 0 to 3 to commands
  `0x6e` to `0x68`, grids 4 to 1. Segments a–g are bits 0–6, not tm16xx-display's `3 1 2 6 4 5 0`.
- `/system/bin/FD655_Demo` writes the icon byte to grid 0: USB disk 1, pause 2, play 3, colon 4
  (always on), `eth0` up 5, `wlan0` up 6. Bit 0, the timer the owner names, it never sets; the tree
  keeps it as `alarm`.
- `src/display-mapper`'s `rockchip-fd655` recipe maps the kernel to the same node. Both trees take
  its segments; the panel is still unseen lit.

## 2026-12-18 — the PHY's LED pin state dropped, untested here

- The vendor tree enables PWM4 on `pwm4m0_pins`, GPIO4 B7. Mainline's `rmii0_phy` takes
  `fephym0_led_spd` on the same pin, and the next2 tree carried both.
- The translation now drops a pin state it takes from mainline when an enabled node's own state
  muxes one of its pins, so the next2 tree has no PHY LED pins, as on the HK1. Untested on this
  board, which is not here; the HK1's tree is the same as before, its patch now without that hunk.

## 2026-12-18 — the GPU's core on SCMI

- The vendor 6.1 tree takes the GPU's clocks from the target's defaults: the core on `SCMI_CLK_GPU`,
  up to 800 MHz, where the patch had held it on the CRU's 498 MHz. Untested on this board, ✅ on the
  3518 and the M2 Plus.
