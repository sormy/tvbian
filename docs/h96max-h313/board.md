# H96 Max H313 — board details

## Identity

| Field           | Value                                  | Source                              |
| --------------- | -------------------------------------- | ----------------------------------- |
| Model           | H96 Max H313                           | Owner                               |
| SoC family      | Allwinner H616/H313                    | FEL `soc=00001823(H616)`            |
| Exact SoC       | H616 die, sold as H313                 | FEL; listing                        |
| RAM             | LPDDR3, 600 MHz, 2048 MiB configured   | Factory boot0                       |
| eMMC            | 15758000128 bytes                      | USB block device                    |
| PCB             | `BA979_627_V1.0`; code `24353`         | `pcb-top.jpeg`                      |
| Ports           | SD, 2 × USB-A, AV, HDMI, Ethernet, DC  | Owner                               |
| OTG             | USB-A nearest SD slot                  | Owner's port description            |
| Power           | 5 V / 2 A                              | Owner                               |
| LED             | Blue running; red asleep, off, booting | Owner                               |
| Buttons         | One, in the AV jack: PH9, active-low   | pin scan while pressed, 2026-11-22  |
| IR              | Bundled H96 Max remote, NEC 0x04       | Owner; stock wake list              |
| Serial          | RX / TX / GND beside AV                | `pcb-bottom.jpeg`                   |
| Wi-Fi / BT chip | AIC8800D40L                            | `pcb-wifi.jpeg`, sticker on the PCB |
| Ethernet PHY    | AC300 EPHY, co-packaged, 100 Mb/s      | SID word 0x2c = `0x0507`            |
| Photos          | Product, PCB top/bottom, radio         | JPEGs beside this file              |

Product pages: <https://h5.h96max.com/products-details/h96-max-h313-android-14-4k-wifi-6-tv-box>
(`BOARD_HOME`), and <https://www.h96tvbox.com/product/h96-max-h313-android-14-atv-tv-box/>. The
listing's Wi-Fi 6 and Mali-G31 hold; its Bluetooth 5.0 is 5.4 here (HCI version 13), LE only.

## Serial console

| Item          | Status                                   |
| ------------- | ---------------------------------------- |
| PCB labels    | RX / TX / GND, top to bottom as pictured |
| Voltage       | 3.3 V, as on every Allwinner board       |
| Baud          | 115200, the standard                     |
| Stock console | Not captured                             |

## Addresses

| Interface | Address             | Source                                                |
| --------- | ------------------- | ----------------------------------------------------- |
| Ethernet  | `90:0e:b3:d6:9a:ba` | sticker on the PCB; secure storage `mac`              |
| Wi-Fi     | `88:00:d4:d4:3a:b2` | secure storage `wifi_mac`, set by U-Boot; eFuse empty |
| Bluetooth | `88:00:d4:d4:3a:b3` | the Wi-Fi's plus one, set by U-Boot; eFuse empty      |

## Test report — 2026-11-09, 6.18.62 / 7.3.3

In the bring-up checklist's order, each kernel's mark side by side; numbers read 6.x / 7.x.

| Check                     | 6.x | 7.x | What shows it                                      |
| ------------------------- | :-: | :-: | -------------------------------------------------- |
| SoC                       | ✅  | ✅  | FEL `soc=00001823(H616)`; AC300 EPHY by SID        |
| PCB identity              | ✅  | ✅  | `BA979_627_V1.0`, owner and photos                 |
| backup                    | ✅  | ✅  | `backup/h96max-h313-stock.img.xz`, xz verified     |
| factory DRAM init         | ✅  | ✅  | factory-settings SPL; RAM readback                 |
| SD boot                   | ✅  | ✅  | root media SD; 6.18 the default                    |
| boot time                 | ✅  | ✅  | 16.0 s / 12.7 s                                    |
| failed units              | ✅  | ✅  | 0 / 0                                              |
| dmesg accounted           | ✅  | ✅  | dummy supplies, the GPIO base, the taint           |
| RAM                       | ✅  | ✅  | 1976 MiB; `stress-ng --vm --verify`, 0 failed      |
| ten warm reboots          | ✅  | ❓  | every device back each time                        |
| watchdog reset            | ✅  | ✅  | 30 s set: reset at 30 s, not 16 s                  |
| forced panic              | ✅  | ✅  | reboots; oops in pstore                            |
| lockup panic              | ✅  | ✅  | soft 5 s, hard 3 s, a record in pstore every time  |
| all-CPU lockup            | ✅  | ✅  | watchdog reset; no record, GICv2 has no NMI        |
| OPP table                 | ✅  | ✅  | stock's ladder: 480–1344 MHz, 1120 mV top          |
| crypto engine             | ✅  | ✅  | every mode Linux offers; AES CTR 250 MB/s at 4 KiB |
| 4-core heat               | 🟠  | 🟠  | 70 °C trip: 1200–1320 MHz, 73 °C peak              |
| 4K60 play heat            | ✅  | ❓  | 64–69 °C, under the trip; both governors alike     |
| Ethernet 10/100           | ✅  | ✅  | both rates link; AC300 EPHY driver                 |
| Ethernet rate             | ✅  | ✅  | 93.9 / 93.3 idle, 93.8 / 89.4 loaded               |
| Wi-Fi bands               | ✅  | ✅  | scan: 9 on 2.4 GHz, 20 on 5 GHz                    |
| Wi-Fi rate                | ✅  | ✅  | Wi-Fi 6 5 GHz: 113 / 93 idle and loaded            |
| Wi-Fi country             | ✅  | ✅  | `iw reg set DE`: the phy follows, link kept        |
| Bluetooth                 | ✅  | ✅  | `hci0` LE only, errors 0; scan finds 117           |
| addresses                 | ✅  | ✅  | sticker on the PCB; BT Wi-Fi + 1                   |
| eMMC read                 | ✅  | ✅  | HS200: 89 MB/s, 4.2k IOPS; write 36 / 43 MB/s      |
| MMC bus modes             | 🟠  | 🟠  | eMMC HS200 100 MHz; SDIO SDR104; SD high-speed     |
| SD card                   | ✅  | ✅  | 22.7 / 20.1 MB/s, 1826 IOPS; no UHS                |
| USB 1.1                   | ✅  | ✅  | 12M receiver enumerates                            |
| USB 2.0 480M              | ❓  | ❓  | 👤 a stick in each USB-A port; `fio`               |
| OTG port host             | ❓  | ❓  | 👤 a stick in the port nearest the SD slot         |
| input names               | ✅  | ✅  | `recovery-button`, `cec-remote`, `ir-remote`       |
| IR keymap                 | ✅  | 🟡  | `rc-h96max-h313`, 13 stock remotes, NEC            |
| s2idle 20 s               | ✅  | ✅  | RTC wake, same boot                                |
| s2idle 100 s              | ✅  | ✅  | RTC wake, same boot, Wi-Fi associated              |
| s2idle after Wi-Fi reload | ✅  | ✅  | 3 of 3 after a full reload, Wi-Fi back each time   |
| s2idle, remote wake       | ✅  | ❓  | power key, same boot, Wi-Fi back; awake after it   |
| deep suspend              | ❌  | ❌  | H616: no SCPI; s2idle only                         |
| RTC                       | ✅  | ✅  | `sun6i-rtc` keeps time                             |
| HDMI planes and compose   | ✅  | ✅  | display.py 35/35 with writeback                    |
| writeback formats         | ✅  | ✅  | all 15 listed; YCbCr BT.709 at 1080p               |
| writeback rate            | ✅  | ✅  | each frame: 59.7 and 59.8 a second at 1080p60      |
| planes at once            | ✅  | ✅  | 3 planes in one commit                             |
| two 4K ARGB planes, 4K60  | 🟡  | ❓  | 600 flips in 600 refreshes; underruns not counted  |
| HDMI rating               | ✅  | ✅  | 4K60 and 1080p120 sustained                        |
| HDR signalling            | ✅  | ✅  | PQ, HLG, HDR10+ InfoFrames                         |
| CEC                       | ❓  | ✅  | 6.18 reads no address                              |
| sound cards               | ✅  | ✅  | Codec and HDMI, each rate's 2 s in 2.000 ±0.004    |
| HDMI audio                | ✅  | ✅  | 8 ch at 192 kHz in real time; jack follows         |
| AV picture                | ✅  | ✅  | PAL bars on a TV                                   |
| AV sound                  | ✅  | ✅  | line out, heard; board swaps L/R                   |
| GPU correctness           | ✅  | ✅  | dEQP 1/20: 4980 pass, 0 unexpected                 |
| GPU speed                 | ✅  | ✅  | glmark2 on screen, 2256×1504: 122 / 122            |
| video decode              | ✅  | ✅  | Tanix's Cedrus profile, nothing worse              |
| AFBC decode               | ✅  | ✅  | HEVC, VP9 8- and 10-bit                            |
| deinterlace               | ✅  | ✅  | a frame per field, 27 dB to bwdif                  |
| encode                    | ✅  | ✅  | H.264 and MJPEG to 4096×4096                       |
| remote buttons            | ✅  | 🟡  | all 22 their keys; app keys checked by label       |
| BLE remote                | ❓  | ❓  | 👤 pair, keep across reboot                        |
| LED colours               | ✅  | ✅  | blue running; red asleep, off, booting             |
| SD hotplug                | ✅  | ❓  | in and out: `mmc0` adds and removes the card       |
| recovery button           | ✅  | ✅  | PH9 to FEL, stock's bootloader or ours             |
| eMMC install              | ✅  | ✅  | `tvb-install`, SD out: boots; U-Boot `0008`        |

## Measured

| Item                       | Value                      | Source                           |
| -------------------------- | -------------------------- | -------------------------------- |
| eMMC size                  | 15758000128 bytes          | USB disk, 2026-11-08             |
| DRAM configuration         | LPDDR3, 600 MHz, 2048 MiB  | Factory boot0                    |
| RAM bandwidth, 1 / 4 cores | 858 / 831 MB/s read        | `stress-ng --stream`, 2026-11-09 |
| RAM quick check            | 1400 MiB, 60 s, no errors  | `ram-first-60s.log`              |
| End-of-check sensor max    | 55.5 °C                    | `ram-first-60s.log`              |
| Ethernet, host to box      | 94.0 Mb/s, 10 s            | iperf3, 2026-11-08               |
| Ethernet, box to host      | 91.5 Mb/s, 10 s            | iperf3, 2026-11-08               |
| Wi-Fi 5 GHz, host to box   | 167–212 Mb/s, 30 s, SDR104 | iperf3 to `plex`, 2026-12-05     |
| Wi-Fi 5 GHz, box to host   | 184–204 Mb/s, 30 s, SDR104 | iperf3 to `plex`, 2026-12-05     |

## Backup

The full eMMC, per-unit data included; six independent readback windows match it.

## AV jack

- **The kit's AV cable**: through a CTIA-to-OMTP adapter, two swaps: red and yellow first, red into
  the video input; then white and yellow, for left and right audio.
- **Channels**: the codec's routing matches stock's; the swap is this board's jack wiring.
- **Composite**: off by default; `echo on > /sys/class/drm/card0-Composite-1/status` turns it on,
  720x576i50 with the connector's `TV mode` PAL, or 720x480i60 NTSC.
- **Sound**: line out and DAC are muted at boot:
  `amixer -c 0 sset "Line Out" 26 on; amixer -c 0 sset DAC 63 on`.

## IR keys left unmapped

`remote-mapper` leaves these keys out of `rc-h96max-h313`. Stock names each by a generic key (`F5`,
`CALL`, a raw code), which only the printed label explains, or by a TV key the canonical keymap has
no key for yet (`INFO`, `ZOOM_IN`). The other keys of every stock remote are mapped: 79 of 431 left,
read from stock firmware 2026-12-17. A key here is mapped from a report of the scancode
`ir-keytable -t` prints and the button's label.

| Table                 | Usercode | Left     | Stock's names                                                                                                                                       |
| --------------------- | -------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `customer_ir_0212.kl` | `0x0212` | 7 of 34  | `F4`, `F5`, `F3`, `F8`, `F9`, `F7`, `F6`                                                                                                            |
| `customer_ir_2992.kl` | `0x2992` | 1 of 36  | `TV_SYSTEM`                                                                                                                                         |
| `customer_ir_4cb3.kl` | `0x4cb3` | 6 of 39  | `EXPAND`, `AUDIO`, `FAVOURITE`, `POUND`, `LOOP`, `STAR`                                                                                             |
| `customer_ir_9f00.kl` | `0x9f00` | 13 of 48 | `TV_SYSTEM`, `HELP`, `LOOP`, `ZOOM_IN`, `INFO`, `EXPAND`, `FAVOURITE`, `BROWSER`, `AUDIO`, `SUBTITLE`, `MOVIE`, `ZOOM_OUT`, `APPS`                  |
| `customer_ir_bc00.kl` | `0xbc00` | 2 of 32  | `TV_SYSTEM`, `HISENSE_FAC_NEC_DMP`                                                                                                                  |
| `customer_ir_dd22.kl` | `0xdd22` | 9 of 42  | `FORWARD`, `AVR_POWER`, `PAGE_DOWN`, `MUSIC`, `MUTE`, `STAR`, `AVR_INPUT`, `POUND`, `PAGE_UP`                                                       |
| `customer_ir_f708.kl` | `0xf708` | 3 of 14  | `F3`, `F7`, `F8`                                                                                                                                    |
| `customer_ir_fb04.kl` | `0xfb04` | 2 of 34  | `F4`, `F5`                                                                                                                                          |
| `customer_ir_fc00.kl` | `0xfc00` | 11 of 12 | `HISENSE_FAC_NEC_M`, `HISENSE_FAC_NEC_MAC`, `HISENSE_FAC_NEC_AGING`, `F2`, `HISENSE_FAC_NEC_OK`, `F4`, `HISENSE_FAC_NEC_IP`, `F7`, `F5`, `F3`, `F1` |
| `customer_ir_fe01.kl` | `0xfe01` | 11 of 45 | `MUSIC`, `EXPLORER`, `F5`, `F9`, `F8`, `AT`, `F2`, `F1`, `F4`, `F6`, `F7`                                                                           |
| `customer_ir_feaa.kl` | `0xfeaa` | 13 of 44 | `MUSIC`, `EXPLORER`, `F5`, `F9`, `F3`, `F8`, `AT`, `F2`, `F1`, `F10`, `F4`, `F6`, `F7`                                                              |
| `customer_ir_ff00.kl` | `0xff00` | 1 of 27  | `TV`                                                                                                                                                |

## Known gaps

- SoC and memory markings hidden by heatsink.

## Recovery

FEL: press the button in the AV jack, PH9, with a toothpick, and hold it while the OTG cable goes in
with DC unplugged. The button is not wired to the chip: the bootloader on the eMMC reads it, stock's
or ours. If that bootloader is broken, boot from an SD card instead; the chip tries it first. In
Linux the button is `KEY_VENDOR` on `/dev/input/recovery-button`.
