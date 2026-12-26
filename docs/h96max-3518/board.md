# H96 Max 3518 — board details

An H96 Max 3518 in the H96 Max H313's case: the label on the back says "H96 Max H313", the unit is
branded LEFFOT, and the board is RK3518. H96 sells the H313 case with an Allwinner H313 and with an
RK3518 inside. The LED tells the RK3518 models apart: in the middle on the 3518
(`https://h5.h96max.com/products-details/h96-max-rk3518-4k-android-streaming-box`), on the left on
the 3518B; this unit's is in the middle.

Formerly `h96max-h313`, a name the Allwinner H313 board now holds. A box still carrying
`tvb-h96max-h313` swaps it on the box: `apt install tvb-h96max-3518 tvb-h96max-h313-`. A box that
took the transition, an empty `tvb-h96max-h313` that depends on `tvb-h96max-3518`, drops it:
`apt purge tvb-h96max-h313`.

Runs TVBian, migrated in place from Armbian: Debian trixie, kernel `6.1.172-tvb-rk35xx`, U-Boot
`v2026.10`, NetworkManager, hostname `h96max-3518`. ✅ Wi-Fi, BT, IR, CEC, the VPU nodes, Ethernet
on the label MAC, which our U-Boot reads from vendor storage; deep suspend and IR wake, Wi-Fi and BT
back (✅ 2026-12-15); ❓ HDMI on this kernel.

<img src="board.jpg" alt="H96 Max PCB, serial header bottom-right" width="360">

## Identity — check yours matches before flashing

|               |                                                                                                                                                                                             |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Name          | **H96 Max H313** — the model name on the back of the case (LEFFOT). Case plate: `RAM 2GB · ROM 16GB · Input 5V⎓2A`                                                                          |
| Board         | silkscreen **`3518_ZX_V01 20250818`** — combined RAM+eMMC module, on-PCB Wi-Fi/BT antennas                                                                                                  |
| Also sold as  | **Leffot H313**, its case labelled "H96 Max H313", an Allwinner model's name: this unit, ✅ by the board's silkscreen                                                                       |
| SoC           | **RK3518** — `SoC: 35181001` (same ID as the R69)                                                                                                                                           |
| Label MAC     | **`00:EF:00:4A:43:A6`** ✅ — matches the case label, and held in eMMC vendor storage as `LAN_MAC` (live copy v74); serial `YT26050805378`                                                   |
| RAM / storage | 2 GB LPDDR3 (**a real 2 GB**) · 16 GB Micron eMMC `R1J96N` (14.7 GiB) · SD card slot                                                                                                        |
| Case          | box, passive cooling (owner)                                                                                                                                                                |
| Wi-Fi / BT    | **Seekwave SV6160LITE** (module **SWT6621S**) — SDIO Wi-Fi 6, BT muxed over the same SDIO link. **Known bug: TX latches at 6 Mbps** — see `research/seekwave-tx-latch-bug/wifi-tx-latch.md` |
| Ports         | HDMI · USB 3.0 · USB 2.0 · 10/100 Ethernet · SD slot · AV jack · IR receiver · toothpick button                                                                                             |
| Remote        | **dual-mode** — works over IR unpaired, and pairs over BLE for air-mouse + battery                                                                                                          |
| Stock         | Android 14, 32-bit, kernel 6.1.118                                                                                                                                                          |

Unlike the R69, all 2 GB of RAM is usable here.

**Wake-on-LAN 🟡 impossible here too, untested on this board.** Same integrated FEPHY as the R69
(`ethernet-phy-id0044.1400`, `phy-is-integrated`, no `phy-supply`), and WoL needs the PHY awake
while the MAC sleeps. Proven dead on the R69; 🟡 not ✅ because verification is per-board.

## Measured on our unit

Not a spec — one box, one kernel. If yours lands in the same ballpark, nothing is wrong.

| What               | Result                                                                  |
| ------------------ | ----------------------------------------------------------------------- |
| MIDR_EL1, CBAR_EL1 | `0x410fd034` (Cortex-A53 r0p4), `0xfed00000`; 2026-12-19                |
| Ethernet           | **87 Mbit/s goodput** — wire speed for 100FD, both directions           |
| Wi-Fi (5 GHz, ax)  | **414 Mbit/s down / 380 Mbit/s up** to a wired peer, −34 dBm            |
| Wi-Fi, Wi-Fi peer  | **210 up / 133 down**, −30 dBm; 6.1, 2026-12-13                         |
| eMMC sequential    | **91.6 MB/s read · 44.0 MB/s write** (read is the HS200 ceiling)        |
| RAM read           | **1124 / 2626 MB/s** on 1 / 4 cores, 786 MHz                            |
| PVTM bins, next2   | CPU **1568–1570, bin L5**, GPU **917–918, L6**: the vendor's bins       |
| 4K HEVC, next2     | **8439–8474 µs a frame** (118 fps), jobs linked; vendor MPP 8327        |
| eMMC random 4K     | **3,016 read / 3,783 write IOPS**                                       |
| SD, SDR104         | **60.0 MB/s** raw sequential read, 148.5 MHz, 1.8 V                     |
| SD, high speed     | **22.8 MB/s read · 19.7 write**, 1913/393 IOPS: the 50 MHz bus          |
| USB 3 sequential   | **389 MB/s read · 360 MB/s write** — SuperSpeed, UAS, ~18% of one core  |
| USB 3 random 4K    | **9,120 read / 8,380 write IOPS** (35.6 / 32.7 MB/s)                    |
| GPU                | **core on SCMI, 800 MHz**: a 1080p draw 36.4 ms, 98.6 on the CRU's 498  |
| GPU soak           | 10 min loaded, **48 °C** at most, no warning, 2026-12-15                |
| 4K read by the CPU | next2: **11.6 fps** uncached · **49 fps** with `cacheable=1`, bit-exact |
| 4K VP9 profile 2   | next2: **63.8 fps**, frame to frame 14.9 ms median, 17.8 ms worst       |
| 4K JPEG decode     | next2: **84 fps**, every frame bit-exact · vendor MPP 75.5 fps          |
| Thermals           | 49 °C idle · **60 °C peak** after 5 min 4-core load (95 °C trip)        |
| Boot               | **~12 s** from eMMC · **18.0 s** from SD (5.3 kernel + 12.7 userspace)  |

USB 3 is genuinely SuperSpeed: `5000` Mbps, `uas` not BOT, 389 MB/s sustained for 20 s with no
resets in `dmesg` — 9× what the 480 Mbps ports carry and **4× this box's own eMMC**, at
`usr=1.30%, sys=16.25%`. Same Lexar 128 GB drive as the R69, within 1-2% on every figure, so this is
**the board's ceiling, not the drive's**.

The drive is metal-bodied and **thermally throttles**: a read straight after ~2 GiB of writes plus
30 s of random-write load returned 327 MB/s, and 371 MB/s twice after a few seconds idle.

eMMC over a good SD card is **~6× on random 4K writes** (3,783 vs 623 IOPS) — that is what makes the
box feel quicker after migrating. Sequential gains are milder, and the R69's Samsung part is quicker
still on writes.

## Hardware video

RK3528-class VPU. On the vendor kernel, via `/dev/mpp_service`, **8K decode and 8K HEVC encode**,
past what the box is sold as; on next2 the decoders are V4L2, `rkvdec` and Hantro.

**This board needed a device-tree graft to get here.** The factory tree named the SoC only
`rockchip,rk3518`, which no MPP release contains, so the library fell through to "unknown SoC":
every encode died at `could not found coding type` and decode never left the A53s. With
`"rockchip,rk3528a"` appended, MPP reports `match chip name: rk3528a`, dec caps `0x00f0079c`, enc
`0x00100180`.

**Decode ✅ — fps, measured here, 30-frame runs as a normal user:**

| Format |        720p | 1080p |   4K |   8K |
| ------ | ----------: | ----: | ---: | ---: |
| H.264  |       329.5 | 152.8 | 39.7 |  9.6 |
| HEVC   |       605.8 | 326.1 | 85.3 | 20.7 |
| MJPEG  |       521.7 | 292.0 | 91.1 | 23.6 |
| VP9    |       634.2 | 326.7 | 84.8 |   ➖ |
| MPEG-2 |       175.4 |  82.8 |   ➖ |   ➖ |
| MPEG-4 |       197.3 |  93.5 |   ➖ |   ➖ |
| VP8    |       129.6 |  59.7 |   ➖ |   ➖ |
| H.263  | 831.1 (CIF) |    ➖ |   ➖ |   ➖ |

**Encode ✅ — fps:**

| Format |  720p | 1080p |   4K |   8K | Verdict                                        |
| ------ | ----: | ----: | ---: | ---: | ---------------------------------------------- |
| HEVC   | 125.9 |  60.6 | 15.9 |  4.0 | 4K/8K output confirmed real by `ffprobe`       |
| MJPEG  | 323.2 | 172.0 | 49.3 | 12.7 |                                                |
| H.264  | 115.3 |  54.9 | 14.4 |  3.6 | needs MPP >= `905020444`; older returns size 0 |

**AV1** is refused: `unable to create dec av1 for soc rk3528a unsupported`. **AVS / AVS+ / AVS2**
are claimed by the capability word but stay 🟡 — no encoder exists to make a sample clip.

> Two things here contradict MPP's own capability table, which marks this encoder `cap_4k = 0` and
> the decoder 4K: **8K decodes** on all three main codecs, and **HEVC encodes at 4K and 8K**, with
> `ffprobe` confirming genuine `7680x4320` bitstreams rather than downscaled ones.

The R69 measures within noise of every number above — same silicon, so neither box is an outlier.

**Through FFmpeg ✅** — 9.0.2 with `patches/ffmpeg9/` on MPP `1.1.0`, `-c:v h264_rkmpp` and the
like, DRM PRIME out; `tools/validate/video.py`, 2026-10-31, fps the engine's alone at 3840×2160:

| Codec         |   Largest | 4K fps | Against software                    |
| ------------- | --------: | -----: | ----------------------------------- |
| H.264         | 8192×8192 |     61 | identical                           |
| H.264 High 10 | 8192×8192 |     57 | frames counted, NV15                |
| HEVC          | 8192×8192 |    117 | identical                           |
| HEVC Main10   | 8192×8192 |    106 | frames counted, NV15                |
| VP9           | 8192×4320 |     76 | identical                           |
| VP9 profile 2 | 8192×4320 |     67 | frames counted, NV15                |
| VP8           | 1920×1080 |     ➖ | identical                           |
| MPEG-1, 2, 4  | 1920×1080 |     ➖ | 75–76 dB                            |
| H.263         | 1408×1152 |     ➖ | 78 dB                               |
| H.264 encode  | 8192×8192 |     14 | 41–46 dB at 40 Mbit/s               |
| HEVC encode   | 8192×8192 |     16 | 40–44 dB; 6144–7936 wide garbled 🟠 |

- `capture_max_height 1080`: 4K H.264 and HEVC as a ½ picture, 93 and 86 fps; 62.8 dB against a
  software decode scaled down.
- `afbc 1`: HEVC 4K 10-bit at 120 fps; the Cluster0 plane takes AFBC 8- and 10-bit at 4K in a
  test-only commit, the Esmart planes refuse it. Picture content on screen ❓.
- A frame MPP flags as damaged is dropped: one byte in 20,000 corrupted dropped every frame.
- A writeback commit oopses the vendor kernel's VOP2 (`vop2_crtc_atomic_flush`).

## Names on disk

Every installed path is `tvb-`, the same as every other board: the tree, loader and helpers under
`/usr/lib/tvb/` in `tvb-h96max-3518`, and systemd drop-ins under `/usr/lib/systemd/` named to sort
last — `logind.conf.d/zz-tvb-powerkey.conf` in `tvb-h96max-3518`,
`system.conf.d/zz-tvb-watchdog.conf` in `tvb-base`.

## LEDs

The two board LEDs are **`power`** (blue) and **`standby`** (red) — running is blue, "off" and
suspend are red, both independently controllable. Other entries in `/sys/class/leds/` come from the
kernel, not this board's tree.

```sh
echo 1 > /sys/class/leds/power/brightness           # on (0 = off)
echo heartbeat > /sys/class/leds/standby/trigger    # pulse (none = back to manual)
```

Early boot briefly shows both LEDs dimly lit, until the kernel driver takes the pins — cosmetic.

## Remote

**Over IR, with no pairing at all** — every button works out of the box. The receiver is input
device `ffa90030.pwm` at the stable path `/dev/input/ir-remote`; scancodes come from
`rockchip,usercode = <0xfb04>` in `boards/h96max-3518/board.dts`:

| Button                    | Key event                                        |
| ------------------------- | ------------------------------------------------ |
| Power                     | `KEY_POWER`                                      |
| OK (center)               | `KEY_OK`                                         |
| Up / Down / Left / Right  | `KEY_UP` / `KEY_DOWN` / `KEY_LEFT` / `KEY_RIGHT` |
| Back                      | `KEY_BACK`                                       |
| Home                      | `KEY_HOMEPAGE`                                   |
| Delete                    | `KEY_BACKSPACE`                                  |
| Hamburger (menu)          | `KEY_MENU`                                       |
| Cog (settings)            | `KEY_CONFIG`                                     |
| Voice                     | `KEY_SEARCH`                                     |
| Mouse                     | `KEY_TOUCHPAD_TOGGLE`                            |
| Volume up / down          | `KEY_VOLUMEUP` / `KEY_VOLUMEDOWN`                |
| Mute                      | `KEY_MUTE`                                       |
| P up / down               | `KEY_CHANNELUP` / `KEY_CHANNELDOWN`              |
| YouTube / Netflix         | `KEY_RED` / `KEY_YELLOW`                         |
| Prime Video / Google Play | `KEY_BLUE` / `KEY_GREEN`                         |

✅ The table gives the canonical keymap in `docs/remote-keymap.md`: for every button this remote
sends it is the H96 Max M2 Plus's, pressed button by button there.

**Over Bluetooth** (optional) adds the **air-mouse** and a battery reading. Pairing mode is **left +
right until the LED blinks** — steady glow first, then the blink; the glow ends once a host
connects. Pair in **one `bluetoothctl` session**: a separate `pair` fails with
`AuthenticationFailed`, as does `--agent` alone.

### Picking it out of a crowded scan

If the `Bluetooth remote` name doesn't show, these narrow it down:

- **Scan before and after** entering pairing mode — the entry that _appears_ is the remote. Never
  guesses wrong.
- **LE Public address.** Phones, watches and earbuds nearly all use rotating LE _Random_ addresses,
  so a public one stands out. `sudo btmgmt find` prints the type; `bluetoothctl` doesn't.
- **Strongest RSSI** with the remote held against the box (−30 dBm range vs −70/−90 across a room),
  and once found, HID `0x1812` + Battery `0x180f` services — nothing else in a living room
  advertises HID.

While BLE-connected the remote stops transmitting IR, so buttons never double-fire; it falls back to
IR when unpaired, which is why the power button still wakes the box from "off". BLE keycodes differ
from the IR ones (home is `KEY_HOMEPAGE`, not `KEY_HOME`), so a keybinding should handle both.

🟡 **BLE keys:** `tvb-base` ships the `hwdb` remap for `2B54:1600`, ✅ on the 3518D, which the same
remote drives over IR. Its scancodes have not been captured here; `docs/remote-keymap.md` has the
pass.

The **voice mic** is out of scope, not broken: the BLE link is up and the button reports
`KEY_SEARCH`, but the audio rides the proprietary Android-TV voice GATT service (`0xfeb3`) rather
than standard BLE audio, so it surfaces neither an ALSA capture device nor a BlueZ transport. That
needs a userspace client for the protocol, not an image builder.

## IR keys left unmapped

`remote-mapper` leaves these keys out of `rc-h96max-m2-plus` and keeps stock's key in the vendor
tree's `ir_keyN`. Stock names each by a generic key (`F5`, `CALL`, a raw code), which only the
printed label explains, or by a TV key the canonical keymap has no key for yet (`INFO`, `ZOOM_IN`).
The other keys of every stock remote are mapped: 55 of 264 left, read from stock firmware
2026-12-17. A key here is mapped from a report of the scancode `ir-keytable -t` prints and the
button's label.

| Table     | Usercode | Left     | Stock's names                                                                                                                                                       |
| --------- | -------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ir_key1` | `0x4040` | 4 of 22  | `MICMUTE`, `F15`, `CALCULATOR`, `MODE`                                                                                                                              |
| `ir_key2` | `0xff00` | 3 of 31  | `CALL`, `F15`, `CALCULATOR`                                                                                                                                         |
| `ir_key5` | `0xfeaa` | 4 of 29  | `CALCULATOR`, `PREVIOUS`, `A`, `NEXT`                                                                                                                               |
| `ir_key7` | `0xfe01` | 4 of 29  | `CALCULATOR`, `PREVIOUS`, `A`, `NEXT`                                                                                                                               |
| `ir_key8` | `0xdd22` | 13 of 41 | `BUTTON_1`, `HELP`, `BUTTON_2`, `BUTTON_4`, `EQUALS`, `F8`, 7 raw codes                                                                                             |
| `ir_key9` | `0x3bc4` | 27 of 54 | `BUTTON_5`, `BUTTON_9`, `BUTTON_1`, `BUTTON_10`, `HELP`, `BUTTON_2`, `BUTTON_3`, `BUTTON_4`, `MOVE_END`, `BUTTON_8`, `EQUALS`, `BUTTON_6`, `BUTTON_7`, 13 raw codes |

## Watchdog

✅ `/dev/watchdog` appears, systemd takes it, and a deliberate stop-petting test hard-reset this
box.

## Toothpick button

Recessed **inside the AV jack** — a toothpick reaches it through the socket. An `adc-keys` input:
`KEY_VENDOR` on its own event node, free to remap. Held at power-on it is the BootROM's maskrom
trigger.

## AV jack

- **Pinout**: tip left audio, ring 1 right audio, ring 2 video, sleeve ground.
- **The kit's AV cable**: through a CTIA-to-OMTP adapter, its red and yellow plugs swapped: red into
  the video input, yellow into the right audio.
- **Composite**: off by default; `echo on > /sys/class/drm/card0-Composite-1/status` turns it on,
  720x576i50 or 720x480i60, and `off` back.

## HDMI on a PC monitor

🟡 A monitor whose native mode needs a non-standard pixel clock, such as 2256x1504 at 235.7 MHz,
comes up native: the vendor PHY computes its PLL for any rate up to 600 MHz. ✅ on the R69,
2026-10-22.

## Warm reboot

✅ **Wi-Fi comes back.** A failed first SDIO init powers the card off for `power-off-delay-us`,
unset in the factory tree: about 1 ms, too short to restart the chip. 200 ms in `sdio-pwrseq`: 10
warm reboots of 10 with `wlan0`.

✅ **The SD slot runs UHS-I SDR104**: the JC1S5 card at 148.5 MHz, 4 bits, 1.80 V, reading 63.4 MB/s
(`dd … bs=4M count=128 iflag=direct`), a cold boot of the unified image (2026-12-23).

❌ **A card that fails the 1.8 V switch hangs the boot**, unsolved: nothing falls back to high
speed. The SH64G card shows it: after CMD11 it holds DAT0 low, on next2 7.3.10 and 7.3.11, released
6.1.172 and stock's Android 14, cold boot or `systemctl reboot` (2026-12-24: `Busy` at 2.13 s, then
silence). A host's USB reader runs it at 92.5 MB/s. `vcc_sd`'s GPIO does switch (PA1 reads high when
off), yet the card stays latched through 200 s off and an SoC reset; only a power cut clears it.
With `sd-uhs-*` removed it boots at high speed, 8 of 8. What was tried is in `docs/todo/rk35xx.md`,
logs in `worklog.md`.

| IO bank `VCCIOn_POC` (U-Boot, 2026-12-24) | Value   | VD  |
| ----------------------------------------- | ------- | --- |
| VCCIO0 `0xff560810`                       | `0x100` | 1   |
| VCCIO1 `0xff560820`                       | `0x0`   | 0   |
| VCCIO2, SD, `0xff570830`                  | `0x120` | 1   |
| VCCIO3 `0xff560840`                       | `0x0`   | 0   |
| VCCIO4 `0xff550850`                       | `0x120` | 1   |

VD reads clear on the two banks whose buses run 1.8 V here (eMMC HS200, Wi-Fi SDR104), so set reads
as the 3.3 V side, 🟡: no 3.3 V bank is measured here. VCCIO2 reads `0x120` through the kernel's
switch and in U-Boot with `vccio_sd`'s select, GPIO4 PB6, driven low and high and read back on the
pad (2026-12-24). VD is not live, 🟡: the JC1S5's SDR104 needs the pads at 1.8 V. Cutting `vcc_sd`
(GPIO4 PA1, the SoC's `SDMMC0_PWREN`) most likely leaves the socket powered, 🟡: 200 s off left the
SH64G latched.

## Serial console

- **Location**: three plated holes between the SD slot and the LEDs.
- **Pinout**: **RX · GND · TX**, RX the square pad.
- **Level**: 3.3 V.
- **Console**: `ttyFIQ0`, 1500000 8N1.

## Factory U-Boot

Read at its prompt on 2026-12-24 (`docs/generic-image/worklog.md`; the serial log was not kept).

| Fact          | Value                                                            |
| ------------- | ---------------------------------------------------------------- |
| version       | U-Boot 2017.09, built Dec 24 2025, `evb_rk3528`                  |
| env           | ✅ `saveenv` prints `Saving Environment to nowhere...`: RAM only |
| `bootcmd`     | `boot_android`, `boot_fit`, `bootrkp`, then `distro_bootcmd`     |
| `mmc` devices | 0 the eMMC (`mmc@ffbf0000`), 1 the SD (`mmc@ffc30000`)           |
| FIT check     | SPL `Verified-boot: 0`: hashes only, the signature not checked   |
| a disk's GPT  | rewrites the backup GPT, card or eMMC, when its CRC is wrong     |
| OP-TEE's RAM  | ✅ `0x08400000` to `0x08bfffff`; Linux dies on touching it       |

## Recovery

✅ **The recovery button reaches `Maskrom`**, held before power. It is an `adc-keys` entry read by
U-Boot, so it answers only on a FIT with the ADC enabled — which is why this board ships its own.
**The OTG port is the USB 3 port.** ✅ Everything past entry is proven — see the throughput table
below. It has an SD slot, so a bad DTB is still recoverable by booting an SD; otherwise the way in
is serial + `ctrl+b`. Procedure in `docs/rockchip-maskrom.md`.

**Measured over maskrom, 2026-09-12** — one pass each way, all 30777344 sectors, no degradation in
either direction:

| Direction    | Throughput | Full pass                                            |
| ------------ | ---------- | ---------------------------------------------------- |
| read (`rl`)  | 25.4 MB/s  | ✅ 15.76 GB, byte-identical to the 2026-08-07 backup |
| write (`wl`) | 14.6 MB/s  | ✅ 15.76 GB in 1083 s, spot-verified against it      |

The eMMC here is untouched factory Android — Armbian runs from the SD — so that write was a
restore-to-stock, and the box booted clean afterwards with no filesystem errors.

To rewrite the loader pair by hand, **find the eMMC first**: `mmcblk` numbering shifts between
images, and the eMMC is the disk with `boot0`/`boot1` companions.

```sh
EMMC=/dev/$(ls -d /sys/block/mmcblk*boot0 | head -1 | sed 's|.*/||;s|boot0||')
echo $EMMC    # sanity-check: ~16 GB, NOT your SD
```

```sh
for i in 0 1 2 3 4; do   # the BootROM scans five slots 1024 sectors apart
  sudo dd if=/usr/lib/tvb/idbloader.bin of=$EMMC bs=512 \
    seek=$((64 + i * 1024)) count=1024 conv=notrunc
done
sudo dd if=/usr/lib/tvb/u-boot.bin of=$EMMC seek=16384 conv=notrunc; sync
```
