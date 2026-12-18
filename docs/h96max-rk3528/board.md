# H96 Max RK3528

> **No box here.** Imported from the box's stock firmware image; an owner runs TVBian on theirs.
> Every mark below rests on the image, an owner's photos, logs and reports, or a sister board that
> proves the same block. Ran it? Tell us in an issue.

## Identity

| Item          | Value                                                                          |
| ------------- | ------------------------------------------------------------------------------ |
| Board ID      | `h96max-rk3528`                                                                |
| PCB           | `RK3528_DDR3_8X4_V12`; no date on the silkscreen                               |
| SoC           | RK3528; factory tree, stock package chip `3528`                                |
| RAM marking   | 8× Samsung K4B4G0446B DDR3, 4 per side; an owner's photos                      |
| Storage       | Samsung `KLMCG2KETM-B041`, 64 GB; an owner's unit                              |
| Radio         | AIC8800, SDIO `5449:0145` (an owner's dmesg); BT on `uart2`                    |
| Radio marking | `SKYWB8800 / SG-WB800E` by its owner; the photo reads `WB8800D80`              |
| Ethernet      | 10/100, the SoC's internal PHY; H81601S magnetics                              |
| Ports         | HDMI, USB-A 3.0, USB-A 2.0, LAN, microSD, AV, SPDIF, IR, DC 5 V                |
| Buttons       | Recovery, behind the AV jack                                                   |
| Front panel   | A clock LCD on an FD655: digits, colon, wifi, network, play, pause, USB, timer |
| Case          | Round                                                                          |
| Stock         | Android 13; the import's image `H96 Max RK3528 20230630.1201`                  |
| Import        | BOXPUT's firmware page, 2026-11-07                                             |

![Box and remote](image1.jpg)

![In the box](image2.jpg)

![PCB top](board-top.jpg)

![PCB bottom](board-bottom.jpg)

Product: <https://h5.h96max.com/products-details/h96-max-rk3528-android-13-8k-uhd-tv-box>

## Sources

| Source                     | Holds                                             |
| -------------------------- | ------------------------------------------------- |
| [Armbian forum 59122][arm] | two owners' boards: photos, parts, boot notes     |
| [Daninet's repo][dan]      | this board's carved stock tree and stock boot log |
| [BOXPUT's firmware][box]   | the stock image this import is built from         |

[arm]: https://forum.armbian.com/topic/59122-h96-max-rk3528-cannot-boot-armbian-from-tfsd-card/
[dan]: https://github.com/Daninet/rk3528-h96max-armbian
[box]: https://boxput.notion.site/H96-Series-Frieware-b314bb2353ba4f08979edfca10db54fe

## Serial console

- **Location**: three holes marked `DEBUG`, beside the microSD slot.
- **Pinout**: ❓.
- **Console**: `ttyFIQ0`, 1500000 8N1, as stock's `/chosen` sets it.

## Test report

Imported; run on an owner's unit only. Sister by block: the H96 Max M2 Plus, an RK3528, for the
SoC's blocks. No board here carries the AIC8800.

### Contact

| Check            | Mark | Evidence                                             |
| ---------------- | ---- | ---------------------------------------------------- |
| Listing recorded | ✅   | H96's product page; its box and contents photos      |
| SoC identified   | ✅   | Factory tree `rockchip,rk3528`; the package's `3528` |
| Kind decided     | ✅   | Import: `rk35xx`, the AIC8800 family, both in repo   |
| Serial boot log  | ❓   | No box; an owner's stock log is the only one         |

### Backup

| Check                   | Mark | Evidence                                                |
| ----------------------- | ---- | ------------------------------------------------------- |
| Backup off the box      | ❓   | No box                                                  |
| Backup size             | ❓   | No box                                                  |
| Backup read-back        | ❓   | No box                                                  |
| Preserved ranges        | 🟡   | The family's `preserve-sectors.rk35xx`, as every RK3528 |
| DRAM-init blob          | ✅   | From the image's loader; the owner's boot log prints it |
| Stock recovery gestures | ❓   | The button exists; never tried                          |

### Identity

| Check          | Mark | Evidence                                             |
| -------------- | ---- | ---------------------------------------------------- |
| ID searched    | ✅   | H96's page; forum thread 59122                       |
| ID confirmed   | ✅   | By the human, the photos against H96's page          |
| PCB photos     | ✅   | `board-top.jpg`, `board-bottom.jpg`, an owner's      |
| Serial pads    | ❓   | Located, pins unnamed                                |
| Components     | 🟡   | RAM and eMMC read; the radio module's marking unsure |
| Doc sections   | ✅   | Every section this import can fill                   |
| PCB name, date | ✅   | `RK3528_DDR3_8X4_V12`; no date printed               |

### Dump

| Check                    | Mark | Evidence                                              |
| ------------------------ | ---- | ----------------------------------------------------- |
| Factory trees carved     | ✅   | `boot.img`'s `rk-kernel.dtb`; `uboot.img`'s FIT `fdt` |
| Nothing kept out in repo | ✅   | No per-unit data: the image carries none              |
| Bases named              | ✅   | Vendor 6.1 kernel, vendor U-Boot 2017.09              |
| Per-unit values          | ❓   | No unit                                               |
| Codec matrix, IR keymaps | 🟡   | Keymaps recorded; H96 lists no codec matrix           |

### Trees

| Check                  | Mark | Evidence                                              |
| ---------------------- | ---- | ----------------------------------------------------- |
| Factory trees, patches | ✅   | `factory_board.dts`, `board.patch`; U-Boot's likewise |
| Decompile named        | ✅   | 301 and 35 cells named, none left as numbers          |
| Changes justified      | ✅   | Each the factory's, or commented; `dtb.md`            |
| Disabled nodes marked  | ✅   | None disabled                                         |
| IOMMU quiet at idle    | ❓   | Not run                                               |
| `dtb.md` complete      | ✅   | Every change                                          |
| Suspend setup measured | ❓   | Not run                                               |
| Memory node            | ❓   | Not run                                               |

### Boot

| Check                           | Mark | Evidence                                               |
| ------------------------------- | ---- | ------------------------------------------------------ |
| Service-mode loader, bare       | ❓   | Built from the board's DDR init; not run               |
| `mtest` over RAM                | ❓   | Not run                                                |
| Boots from microSD              | ✅   | An owner's unit, by email                              |
| Boots from a USB stick          | ❓   | Not run                                                |
| Network and `ssh`               | ✅   | An owner's unit: Ethernet, `apt upgrade`               |
| Loaders at sectors 64 and 16384 | ✅   | The image's: the stock idblock, our U-Boot             |
| `board.dtb` installed as built  | ✅   | Byte-identical in the built image                      |
| Firmware packaged               | ✅   | `tvb-firmware-aic8800`; its calibration equals stock's |

### System

| Check                           | Mark | Evidence                                                 |
| ------------------------------- | ---- | -------------------------------------------------------- |
| Network with no serial          | ❓   | Not run                                                  |
| U-Boot, kernel, login on serial | ❓   | Not run                                                  |
| Boot on HDMI                    | ❓   | Not run                                                  |
| `dmesg` accounted for           | ❓   | Not run                                                  |
| Boot time explained, repeated   | ❓   | Not run                                                  |
| `board-{id,name,pcb}`           | ✅   | `h96max-rk3528`, `H96 Max RK3528`, `RK3528_DDR3_8X4_V12` |
| Modules loaded                  | ❓   | Not run                                                  |
| Ten warm reboots                | ❓   | Not run                                                  |
| RAM: size, `stress-ng --vm`     | ❓   | Not run                                                  |
| Watchdog: timeout, reset, panic | 🟡   | The M2 Plus's, the same SoC and node                     |
| No address or attach services   | ❓   | Not run                                                  |
| Image adds nothing extra        | ❓   | Not read from the built image yet                        |
| Factory OPP table               | ❓   | Not run                                                  |
| Heat under load, soak           | ❓   | Not run; a round case, its own heat                      |
| Lockup panic and recovery       | 🟡   | The M2 Plus's, the same SoC                              |

### Video

| Check                           | Mark | Evidence                                |
| ------------------------------- | ---- | --------------------------------------- |
| Decode per codec, largest size  | ❓   | The M2 Plus's is 🟠: VC-1, AVS, MVC not |
| Encoders round-trip             | 🟡   | The M2 Plus's                           |
| Decoder downscale               | 🟡   | The M2 Plus's                           |
| A 4K film plays                 | ❓   | Not run                                 |
| AFBC and scaled frames to plane | ❓   | Not run                                 |
| Past-limit clips                | 🟡   | The M2 Plus's                           |
| Codec matrix recorded           | 🟡   | The RK3528's, the M2 Plus's             |

### Display

| Check                       | Mark | Evidence                                    |
| --------------------------- | ---- | ------------------------------------------- |
| HDMI at the largest mode    | ❓   | Not run                                     |
| HDMI audio                  | 🟡   | The M2 Plus's, the same HDMI node           |
| CEC, DDC/CI                 | ❓   | Not run; the DDC bus is the M2 Plus's graft |
| AV jack, SPDIF              | ❓   | Not run                                     |
| GPU under lima              | 🟡   | The M2 Plus's, the same GPU node            |
| GPU core on SCMI, 800 MHz   | 🟡   | The 3518's and the M2 Plus's                |
| Planes, colour, pacing, HDR | ❓   | Not run                                     |
| Front clock LCD             | ❌   | No ACK at 0x24; lines swapped, untested     |

### Power

| Check                   | Mark | Evidence                       |
| ----------------------- | ---- | ------------------------------ |
| Sleep and wake          | ✅   | An owner's unit: power key, IR |
| `s2idle` or deep        | ✅   | Deep, an owner's dmesg         |
| Watchdog across suspend | ❓   | Not run                        |
| RTC                     | ❓   | Not run                        |

### Storage

| Check                        | Mark | Evidence                  |
| ---------------------------- | ---- | ------------------------- |
| eMMC and microSD under `fio` | ❓   | Not run                   |
| microSD hotplug              | ❓   | Not run                   |
| `tvb-install` to eMMC, boots | ✅   | An owner's unit, by email |
| Per-unit window preserved    | ❓   | Not run                   |
| Service mode on our U-Boot   | ❓   | Not run                   |

### Network

| Check                        | Mark | Evidence                                             |
| ---------------------------- | ---- | ---------------------------------------------------- |
| Ethernet speeds and rate     | 🟡   | Links at 100 Mbit on an owner's unit; rate not run   |
| Wi-Fi bands and throughput   | ❌   | An AIC8800 unit lacked its firmware; added, untested |
| Bluetooth up, scans          | ❌   | `0x0c03` timeouts, the radio unpowered; as Wi-Fi     |
| Remote pairs over Bluetooth  | ❓   | Not run                                              |
| Addresses stable, the unit's | ❓   | Not run                                              |
| Per-unit firmware named      | ✅   | Calibration equal to stock's in every enabled value  |
| AP mode, Wi-Fi Direct, modes | ❓   | Not run                                              |

### Input

| Check                  | Mark | Evidence                                         |
| ---------------------- | ---- | ------------------------------------------------ |
| USB 3.0 and 2.0 ports  | ❓   | Not run                                          |
| Bundled remote over IR | 🟡   | `0x7f80`'s table canonical; usercode not read    |
| Recovery button        | ❓   | `KEY_VENDOR` from the factory's ADC key; not run |
| Input device names     | 🟡   | `base/input-names.rules`, every board            |
| LEDs                   | ➖   | None on the board; the clock LCD instead         |

## IR keys left unmapped

`remote-mapper` leaves these keys out of `rc-h96max-rk3528` and keeps stock's key in the vendor
tree's `ir_keyN`. Stock names each by a generic key (`F5`, `CALL`, a raw code), which only the
printed label explains, or by a TV key the canonical keymap has no key for yet (`INFO`, `ZOOM_IN`).
The other keys of every stock remote are mapped: 12 of 130 left, read from stock firmware
2026-12-17. A key here is mapped from a report of the scancode `ir-keytable -t` prints and the
button's label.

| Table     | Usercode | Left    | Stock's names                          |
| --------- | -------- | ------- | -------------------------------------- |
| `ir_key1` | `0x4040` | 4 of 22 | `MICMUTE`, `F15`, `CALCULATOR`, `MODE` |
| `ir_key2` | `0xff00` | 3 of 31 | `CALL`, `F15`, `CALCULATOR`            |
| `ir_key5` | `0xfe01` | 4 of 29 | `CALCULATOR`, `PREVIOUS`, `A`, `NEXT`  |
| `ir_key6` | `0xfd01` | 1 of 12 | `F6`                                   |

## Known gaps

- Nothing here has run on the box: every ❓ above.
- The front clock LCD: clock on GPIO4 C4 and data on C3, by stock's driver code. The map is stock's
  (2023 image), read by `src/display-mapper`'s `rockchip-fd655` recipe: digits on grids 4 to 1,
  segments a–g on bits 0–6; the icons on grid 0 as stock's `FD655_Demo` sets them, USB 1, pause 2,
  play 3, colon 4, LAN 5, Wi-Fi 6. The product photo (`image2.jpg`) shows those icons and a timer,
  the tree's `alarm` on bit 0, which stock never lights. Unseen lit.
- The bundled remote: 12 buttons. `ir_key4` (`0x7f80`) is the one factory table holding exactly
  those buttons, and an owner's keys match it; every table's keys are canonical. Its usercode is not
  yet read. On next2, the kernel keymap `rc-h96max-rk3528` holds the same keys and every other
  remote stock knows.
- The U-Boot tree is the M2 Plus's conversion on this board's factory tree: never run.
- Gigabit Ethernet is an option on H96's listing; this PCB and its image carry 100 Mbit.
- The image is older than this board's own stock: its radio driver and calibration are from 2023,
  the board's from 2024.
