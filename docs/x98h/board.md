# X98H — board details

Built from the stock firmware. No one has booted TVBian on this box yet, so it is
`BOARD_SUPPORT=not_tested` until an owner reports back.

## Identity

| Field           | Value                                   | Source                               |
| --------------- | --------------------------------------- | ------------------------------------ |
| Model           | X98H, 4 + 32 GB, 100 Mb/s Ethernet      | listing photos; PCB sticker          |
| SoC             | Allwinner H618 (sun50iw9)               | owners' mainline boots; factory tree |
| RAM             | DDR3, 648 MHz, four Micron D9QBQ        | factory boot0; `pcb-top.webp`        |
| eMMC            | Kioxia THGBMFG8C4LBAIR, 32 GB, HS200    | `pcb-bottom.webp`; owner's dmesg     |
| SD              | a TF slot; high speed, no UHS           | `pcb-top.webp`; factory tree         |
| PCB             | `YB927_141_V1.1`; code `23253`          | `pcb-top.webp`                       |
| Ports           | DC, S/PDIF, HDMI, RJ45, AV, 3 USB-A, TF | `pcb-top.webp`; `image2.webp`        |
| PMIC            | AXP1530, mainline's AXP313A             | factory tree; owner's BOOT0 banner   |
| Wi-Fi / BT chip | AIC8800D80; Bluetooth classic or LE ❓  | module marking, in the issue below   |
| Ethernet PHY    | AC300 EPHY, co-packaged, MDIO address 0 | owner's MDIO scan, ID `0x00441400`   |
| Front panel     | AiP1628, 4 digits; PC2, PC7, PC12       | `pcb-bottom.webp`; `aw_vfd`          |
| LEDs            | PH6 power, PH7 standby; colours ❓      | factory `gpio_para`                  |
| IR receiver     | PH10, behind the front panel ❓         | factory tree                         |
| Buttons         | recovery, a toothpick hole; PH9 ❓      | owner; `sys_config.fex`              |
| Remote          | 30 keys, NEC address `0xfe01`           | `image3.webp`; factory wake list     |

`image1.webp` to `image3.webp` are the seller's photos: the box, its ports and size, and the package
with the remote. `pcb-top.webp` shows the SoC side, `pcb-bottom.webp` the eMMC and panel side. There
is also an X98H with gigabit Ethernet; it is a different PCB and not this board.

### The stock image

Three PhoenixSuit images, from the Google Drive the GitHub issue
<https://github.com/ophub/amlogic-s9xxx-armbian/issues/3717> links: `X98H_20221020-1143.img`,
`X98H_20230704-1632.img` and `X98H_20240524-1344.img`, Android 12, Linux 5.4.125.

| Image      | Kernel tree         | boot0 DRAM              | U-Boot  |
| ---------- | ------------------- | ----------------------- | ------- |
| 2022-10-20 | fewer CPU OPPs      | as below                | 2018.05 |
| 2023-07-04 | = 2024's            | as below; one table 648 | 2018.07 |
| 2024-05-24 | `factory_board.dtb` | as below; one table 600 | 2018.07 |

- `factory_board.dtb` is the 2024 image's `sunxi.fex`. An owner's copy from the box's eMMC is the
  same, apart from two values U-Boot writes at boot.
- `factory_boot0.bin` is the 2024 image's `boot0_sdcard.fex`. The DRAM settings our U-Boot uses are
  the same in all three images and on the owner's box: DDR3 at 648 MHz.
- The Wi-Fi calibration file in `tvb-firmware-aic8800` matches the image's in every setting that is
  turned on.

## Serial console

| Item     | Value                                                                 |
| -------- | --------------------------------------------------------------------- |
| Location | three holes in the corner between the back USB-A and the side's first |
| Pinout   | GND, TX, RX from the corner; labelled RX TX GND on the eMMC side      |
| Level    | 3.3 V, the family's                                                   |
| Console  | `ttyS0`, UART0 on PH0/PH1, 115200                                     |

Which pad is square, and the pads marked on a photo, are still to come from an owner.

## Addresses

Each box has its own Ethernet, Wi-Fi and Bluetooth addresses. Our U-Boot reads them from the SoC's
secure storage and sets them through the tree's `ethernet0`, `ethernet1` and `bluetooth0` aliases.
No box's addresses are known here.

## Test report — 2026-11-26, import

Marks show what the files prove. Anything that needs a running box stays ❓ until an owner reports.

| Check                   | Mark | What shows it                                                                |
| ----------------------- | :--: | ---------------------------------------------------------------------------- |
| board identified        |  ✅  | PCB and listing photos; the issue's case and PCB                             |
| image tied to the board |  ✅  | owner's eMMC carve equals 2024's tree                                        |
| DRAM init classified    |  ✅  | vendor's: `sys_config` tables, no public counterpart                         |
| factory tree decompiles |  ✅  | 220 cells named, none a number; round trip exact                             |
| per-board rows sourced  |  ✅  | each row in `dtb.md` names its source                                        |
| loader, U-Boot, package |  ✅  | `./build.sh loader`, `uboot`, `board x98h`                                   |
| image                   |  ✅  | `./build.sh image x98h`, 129 MiB                                             |
| SD boot                 |  ✅  | a user's unit, 2026-12-17: 0 failed units, root grown to 29.1 G              |
| CPU frequency scaling   |  🟡  | stock's OPPs for bins 0–4; the H313's AXP313A ramp                           |
| eMMC                    |  🟡  | the H313's HS200 on the same host                                            |
| Ethernet                |  🟡  | the H313's AC300 on EMAC1, 91–94 Mb/s                                        |
| Wi-Fi                   |  🟡  | the AIC8800D80 on the R69-1 and HK1                                          |
| Bluetooth               |  🟡  | the AIC8800D80 at 1.5 Mbaud on the R69-1 and HK1                             |
| HDMI and its audio      |  🟡  | the H313's DE33, HDMI and audio hub                                          |
| AV jack                 |  🟡  | the H313's TV encoder                                                        |
| USB host                |  ❓  | one VBUS switch, PH8, for every port                                         |
| S/PDIF                  |  ❓  | the controller only; no card yet                                             |
| remote                  |  ✅  | a user's unit, 2026-12-17: 23 buttons, each its own key; APP, KD, cog unseen |
| front panel             |  ❓  | the node and `tm16xx` in since a user's unit was dark, 2026-12-17            |
| LEDs                    |  ❓  | PH6 power, PH7 standby, colours unknown                                      |
| recovery button         |  ❓  | PH9, stock's `sys_config` `recovery_key`; FEL in U-Boot                      |

## Measured

One user's unit, on the 2026-11-30 image booted from SD (the pull request's report, 2026-12-17):

| Reading                         | Value                                                    |
| ------------------------------- | -------------------------------------------------------- |
| SID's first word, the speed bin | `0x2000`: bin 0 in `sun50i-cpufreq-nvmem`                |
| `PIO_POW_VAL` (`0x0300b348`)    | `0x5c`: bits 2, 3, 4, 6                                  |
| DRAM straps PI14–PI16           | no lines in `/sys/kernel/debug/gpio`                     |
| IR receiver                     | `sunxi-ir`, NEC address `0x01`, as stock's `fe01` layout |

## Front panel

An AiP1628 bit-banged on three wires: PC2 data, PC7 clock, PC12 strobe, least significant bit first.
Display address 2n is grid n, bit b is segment b; the odd addresses stay 0. Decoded from stock's
vmlinux, where the font is code, not a table (`Led_Time_Display`, one switch per icon,
`MDrv_TM1623_ShowBoot` writing "boot" as a check):

| Element               | Grid, segment (address, bit)           |
| --------------------- | -------------------------------------- |
| segments a–g          | grids 0–6 (addresses 0, 2, …, 12)      |
| digits, left to right | segments 7, 6, 5, 4                    |
| USB icon              | grid 0, segment 3                      |
| card icon             | grid 1, segment 3                      |
| Wi-Fi icon            | grids 2 and 3, segment 3, both         |
| colon                 | grid 4, segment 3; the clock blinks it |
| APPS icon             | grid 5, segment 3                      |
| Ethernet icon         | grid 6, segment 3                      |

| Chip command | Stock sends                                    |
| ------------ | ---------------------------------------------- |
| mode         | `0x03`: 7 grids, 10 segments                   |
| data         | `0x44`: fixed address, one byte at `0xc0`+addr |
| display      | `0x8f`: on, brightness 7 of 7                  |

The clock is hours and minutes, local time; standby shows `----`. One owner lit the USB and card
icons at grids 2 and 3, against the driver's 0 and 1; the tree follows the driver. The product photo
(`image3.webp`) shows `USB` over `CARD` left of a two-arc Wi-Fi, the order of grids 0 to 3.

Stock's Android switches the icons itself: its framework writes `wlanled`, `ethernetled`, `usbled`,
`cardled` and `appled` under the driver's `aw_vfd` node, which a vendor init script opens
(`ro.has.vfd=true`). Here each icon is an LED: `tvb-base`'s panel service lights Wi-Fi and Ethernet
on their link and USB on a device plugged in; the card and APPS icons stay dark.

## Remote

`rc-x98h` maps 27 of the 30 keys, taken from stock's `customer_ir_fe01.kl` (NEC address 0x01). The
APP, KD and cog keys send some of stock's F1–F11, MUSIC and EXPLORER codes. Which ones needs a press
on a real remote. The keymap also holds the 11 other remotes stock knows, each key as its layout
reads.

## IR keys left unmapped

`remote-mapper` leaves these keys out of `rc-x98h`. Stock names each by a generic key (`F5`, `CALL`,
a raw code), which only the printed label explains, or by a TV key the canonical keymap has no key
for yet (`INFO`, `ZOOM_IN`). The other keys of every stock remote are mapped: 72 of 414 left, read
from stock firmware 2026-12-17. A key here is mapped from a report of the scancode `ir-keytable -t`
prints and the button's label.

| Table                 | Usercode | Left     | Stock's names                                                                                                                                       |
| --------------------- | -------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `customer_ir_2992.kl` | `0x2992` | 1 of 36  | `TV_SYSTEM`                                                                                                                                         |
| `customer_ir_4cb3.kl` | `0x4cb3` | 6 of 39  | `EXPAND`, `AUDIO`, `FAVOURITE`, `POUND`, `LOOP`, `STAR`                                                                                             |
| `customer_ir_7f00.kl` | `0x7f00` | 2 of 27  | `TV_INPUT`, `INFO`                                                                                                                                  |
| `customer_ir_9f00.kl` | `0x9f00` | 13 of 48 | `TV_SYSTEM`, `HELP`, `LOOP`, `ZOOM_IN`, `INFO`, `EXPAND`, `FAVOURITE`, `BROWSER`, `AUDIO`, `SUBTITLE`, `MOVIE`, `ZOOM_OUT`, `APPS`                  |
| `customer_ir_bc00.kl` | `0xbc00` | 2 of 32  | `TV_SYSTEM`, `HISENSE_FAC_NEC_DMP`                                                                                                                  |
| `customer_ir_bf00.kl` | `0xbf00` | 2 of 36  | `TV_INPUT`, `INFO`                                                                                                                                  |
| `customer_ir_dd22.kl` | `0xdd22` | 9 of 42  | `FORWARD`, `AVR_POWER`, `PAGE_DOWN`, `MUSIC`, `MUTE`, `STAR`, `AVR_INPUT`, `POUND`, `PAGE_UP`                                                       |
| `customer_ir_fb04.kl` | `0xfb04` | 9 of 39  | `TV_SYSTEM`, `HELP`, `EXPAND`, `FAVOURITE`, `BROWSER`, `SUBTITLE`, `MOVIE`, `ZOOM_OUT`, `APPS`                                                      |
| `customer_ir_fc00.kl` | `0xfc00` | 11 of 12 | `HISENSE_FAC_NEC_M`, `HISENSE_FAC_NEC_MAC`, `HISENSE_FAC_NEC_AGING`, `F2`, `HISENSE_FAC_NEC_OK`, `F4`, `HISENSE_FAC_NEC_IP`, `F7`, `F5`, `F3`, `F1` |
| `customer_ir_fe01.kl` | `0xfe01` | 12 of 44 | `F4`, `MUSIC`, `EXPLORER`, `F7`, `F9`, `F3`, `F8`, `F6`, `F2`, `F1`, `F11`, `F5`                                                                    |
| `customer_ir_ff00.kl` | `0xff00` | 5 of 35  | `ENTER`, `APPS`, `MOVIE`, `FAVOURITE`, `TV`                                                                                                         |

## Known gaps

- The CPU's speed bin is per chip. The one unit read is `0x2000`, bin 0. On newer chips, stock
  splits speed bin `0x5c00` into two bins, 5 and 6, that mainline treats as bin 4. Bin 5 needs
  higher voltages, and the tree does not have them.
- Which DRAM table the strap pins (PI14–PI16) pick is unknown. The 2024 image lowered table 7 to 600
  MHz; the owner's box trained at 648 MHz with the default table.
- The pin bank voltages: one unit reads `PIO_POW_VAL` `0x5c`. If bit n is bank n from PA, then PC
  and PG read 1.8 V as the tree has them, PF (the SD card) 3.3 V, and PD and PE 1.8 V with no supply
  in the tree.

## Recovery

The boot ROM tries an SD card before the eMMC. Run TVBian from a card and the eMMC stays untouched;
pull the card and Android boots again. Once our U-Boot is on the eMMC, holding PH9 at power-on
enters FEL, and `boards/x98h/fel_loader.bin` then shares the eMMC over USB for a backup or restore.
The box has a recovery button behind a toothpick hole and an OTG port, so it can also be backed up
and installed over FEL. That the button is PH9, and which USB-A socket is the OTG one, are still to
confirm; the side sockets are printed `USB2` and `USB3`, which points at the back one.
