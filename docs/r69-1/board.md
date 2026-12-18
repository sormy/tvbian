# R69-1 — board details

Sold as the "R69". Its SoC reports `rk3528` — RK3518 is a variant in that family, which is what
makes a stock ROCK 2F image the right base.

Formerly `r69`. A box still carrying `tvb-r69` swaps it on the box:
`apt install tvb-r69-1 tvb-r69-`; it keeps its hostname, while an image built now names the box
`r69-1`.

Runs TVBian, migrated in place from Armbian: Debian trixie, kernel `6.1.172-tvb-rk35xx`, U-Boot
`v2026.10`, `tvb-r69`, NetworkManager, hostname `cnc`. ✅ Wi-Fi on the out-of-tree AIC8800,
Bluetooth bound through serdev with no `hciattach`, Ethernet on the label MAC from our U-Boot,
console `ttyFIQ0`, the VPU nodes, LEDs at boot; HDMI on a real screen, deep suspend and the remote's
power waking it, every remote button over IR (✅ 2026-12-15).

<img src="image1.jpg" alt="The R69 RK3518 Android TV box" width="320">

## Identity — check yours matches before flashing

|               |                                                                                                                                                                      |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Name          | **"R69"** (stock `ro.product.name=R69-1`), Android 14                                                                                                                |
| Sold as       | [amazon.com/dp/B0GK8P5YFT](https://www.amazon.com/dp/B0GK8P5YFT) — ~$35 complete with PSU                                                                            |
| SoC           | **RK3518A** — `SoC: 35181001`, reports `rk3528` (RK3518 is a variant in the RK3528 family)                                                                           |
| RAM / storage | 2 GB LPDDR3 at 780 MHz (**~1.5 GB usable** — boot-chain ceiling) · 16 GB Samsung eMMC 5.x (HS200) · microSD                                                          |
| Case          | box, passive cooling (owner)                                                                                                                                         |
| Runs from     | eMMC since 2026-08-09 (`mmcblk2p1`); factory Android overwritten — backup in `backup/r69-1-stock.img.xz`                                                             |
| Label MAC     | **`C4:2A:FE:10:51:77`** — assigned, and held in eMMC vendor storage as `LAN_MAC`                                                                                     |
| Wi-Fi / BT    | **AIC8800D80** — SDIO Wi-Fi + UART Bluetooth                                                                                                                         |
| Ports         | HDMI · USB 2.0 · USB 3.0 · 10/100 Ethernet · microSD · AV jack · IR-extender jack                                                                                    |
| Remote        | bundled 22-button remote — **dual-mode**: IR unpaired, BLE when paired                                                                                               |
| Serial header | 4 pads by the SD slot, **1500000** baud                                                                                                                              |
| PCB marking   | `XR821_V1.1` over `BY-XH 2540` — match the **first** line; the second looks like a fab + YYWW date code and will differ between production runs                      |
| Also sold as  | **T8S**, its board the same to the eye but marked `R69MAX V1.1`, sold with 2 GB RAM and 8 GB eMMC: reported to boot this image; ❓ untested here, its usable RAM too |

## Serial console

- **Location**: four plated holes by the SD slot, no header.
- **Pinout**: **GND · TX · RX · 3V3**, GND the square pad.
- **Level**: 3.3 V.
- **Console**: `ttyFIQ0`, 1500000 8N1.

## Measured on our unit — not a spec, one box and one kernel

| What             | Result                                                                                                |
| ---------------- | ----------------------------------------------------------------------------------------------------- |
| Ethernet         | **100 Mb/s full duplex** — the hardware ceiling (no gigabit PHY)                                      |
| Ethernet goodput | **94 Mbit/s both ways**, idle and under 4-core load — wire speed, no dip                              |
| RAM bandwidth    | **1129 / 2604 MB/s read** on 1 / 4 cores, `stress-ng --stream`, 2026-11-09                            |
| eMMC sequential  | **91.6 MB/s read · 74.6 MB/s write** (read is the HS200/100 MHz ceiling)                              |
| eMMC random 4K   | **4,542 read / 4,620 write IOPS**                                                                     |
| SD card read     | **23.4 MB/s** (the card in this box, not a board limit)                                               |
| USB 3 sequential | **389 MB/s read · 360 MB/s write** — SuperSpeed link, UAS, ~22% of one core                           |
| USB 2 sequential | **38.5 MB/s read · 35.6 MB/s write** — 480 Mbps link, usb-storage, 2.4% of a core                     |
| USB 3 random 4K  | **9,185 read / 8,489 write IOPS** (37.6 / 34.8 MB/s)                                                  |
| USB 2 random 4K  | **1,372 read / 1,699 write IOPS** (5.6 / 7.0 MB/s)                                                    |
| CPU thermals     | 44 °C idle · **58 °C** after 5 min 4-core load, no throttling (95 °C trip)                            |
| Boot to login    | **~17 s** from eMMC (~20 s from SD)                                                                   |
| TVBian: boot     | **16.4 s** — 4.7 s kernel + 11.7 s userspace; reboot to SSH 32 s, 2026-10-20                          |
| Wi-Fi            | **5 GHz** ch 40, Wi-Fi 6, WPA3-SAE, −51 dBm · also 2.4 GHz (HE, 143/129 PHY); goodput not benchmarked |
| GPU              | **glmark2 score 41** at 2048x1152 — Mali-450 via lima, rendered on a TV                               |

**USB 3 ceiling is the board's, not the drive's.** Same Lexar D50E, blue port, `5000` Mbps, `uas`
not BOT, `sys=19.82%`. Against x86 on the same link: **85 %** of sequential read, **88 %** write,
**76 %** random 4K write — but **98 %** random 4K read, which is latency-bound and therefore the
drive's figure. H96 Max within 1-2 % throughout.

**Ethernet holds wire speed under load** — GMAC runs its NAPI softirqs on four small cores, so this
is the case that usually breaks. `iperf3` on `end0`, idle vs 4-core `stress-ng`: upload 93.9 → 93.7
Mbit/s, download 94.0 both times, no latch, no GMAC errors, 52 °C. Use a **wired** peer: an early
run against a Wi-Fi laptop read 66 Mbit/s and was measuring its radio.

eMMC capped at **HS200/100 MHz** on purpose: HS400ES read ~290 MB/s but corrupted sustained writes,
and the factory caps it the same way. The Samsung part beats the H96 Max's Micron by **70% on
sequential write, ~50% on random-4K read IOPS**; reads match, both on the ceiling.

## GPU

✅ **Renders on screen** — mainline **lima**, `GL_RENDERER: Mali450`, Mesa 25.0.7, OpenGL ES 2.0.

🟡 **The vendor 6.1 tree runs the core on SCMI, up to 800 MHz**, as the 3518's ✅ and the M2 Plus's
✅; not yet run or soaked here.

| Scene class                          | FPS                            |
| ------------------------------------ | ------------------------------ |
| texture, bump, gouraud/blinn shading | **61** (vsync-capped at 60 Hz) |
| buffer, ideas, function-low, loop    | 44-49                          |
| phong, conditionals-fragment, shadow | 28-36                          |
| jellyfish, loop-uniform              | 17-19                          |
| effect2d, desktop-blur, refract      | **4-12**                       |
| terrain                              | ➖ unsupported                 |

61 FPS is the 60 Hz panel, not the GPU. `terrain` is silicon:
`GL_MAX_VERTEX_TEXTURE_IMAGE_UNITS is 0`, Mali-400/450 has no vertex texture fetch. Fragment-heavy
scenes are what fall over.

## Hardware video

RK3528-class VPU. On the vendor kernel, via `/dev/mpp_service`, **8K decode** and **8K HEVC encode**
both work; on next2 the decoders are V4L2, `rkvdec` and Hantro. No device-tree work needed: the
factory tree already says `rockchip,rk3528a`, which `librockchip_mpp` matches.

**Decode ✅ — fps, measured here, 30-frame runs as a normal user:**

| Format |        720p | 1080p |   4K |   8K |
| ------ | ----------: | ----: | ---: | ---: |
| H.264  |       324.3 | 148.9 | 37.3 |  8.1 |
| HEVC   |       602.8 | 319.3 | 84.8 | 20.0 |
| MJPEG  |       530.9 | 296.8 | 88.9 | 23.7 |
| VP9    |       635.1 | 324.9 | 84.8 |   ➖ |
| MPEG-2 |       177.0 |  83.0 |   ➖ |   ➖ |
| MPEG-4 |       198.7 |  93.5 |   ➖ |   ➖ |
| VP8    |       128.2 |  59.3 |   ➖ |   ➖ |
| H.263  | 801.8 (CIF) |    ➖ |   ➖ |   ➖ |

**Encode — fps:**

| Format |  720p | 1080p |   4K |   8K | Verdict                              |
| ------ | ----: | ----: | ---: | ---: | ------------------------------------ |
| HEVC   | 126.3 |  61.0 | 15.9 |  4.0 | ✅ real 4K/8K confirmed by `ffprobe` |
| MJPEG  | 329.3 | 173.3 | 49.9 | 12.9 | ✅                                   |
| H.264  | 116.3 |  55.0 | 14.4 |  3.6 | needs MPP >= `905020444`             |

**H.264 encode needed an MPP fix, now upstream.** Older MPP never reads the H.264 status register
back, so it sees "not done" and discards a frame the encoder did produce — the `rkvenc` IRQ fires
once per frame throughout. Fixed in `rockchip-linux/mpp` `905020444` (2026-08-10).

**AV1** is refused with `unable to create dec av1 for soc rk3528a unsupported`. **AVS / AVS+ /
AVS2** are claimed by the capability word but stay 🟡 — no encoder exists to make a sample clip.

> The 1080p encode "ceiling" in MPP's own table is wrong for this silicon: `vepu540c` is marked
> `cap_4k = 0`, yet 4K and 8K HEVC both encode and `ffprobe` confirms the real frame size.

**Device nodes ✅.** `/dev/mpp_service`, `/dev/rga` and every `/dev/dma_heap/*` ship root-only
`0600`. `99-tvb-vpu.rules` hands them to group `video` — `udevadm test` confirms that rule sets
`GROUP 44`, `MODE 0660` — which is what lets a normal user's player reach the VPU.

## Names on disk

Every installed path is `tvb-`, the same as every other board: the tree, loader and helpers under
`/usr/lib/tvb/` in `tvb-r69-1`, and systemd drop-ins under `/usr/lib/systemd/` named to sort last —
`logind.conf.d/zz-tvb-powerkey.conf` in `tvb-r69-1`, `system.conf.d/zz-tvb-watchdog.conf` in
`tvb-base`.

## Front LED

The two board LEDs are **`power`** (blue) and **`standby`** (red). A third entry, `mmc2::`, is
registered by the eMMC host (`ffbf0000.mmc`) and is not wired to anything — it is not in our tree.

```sh
echo 1 > /sys/class/leds/power/brightness           # on (0 = off)
echo heartbeat > /sys/class/leds/standby/trigger    # pulse (none = back to manual)
```

## Toothpick button

An `adc-keys` input: `KEY_VENDOR` on `/dev/input/recovery-button`, free to remap. Held at power-on
it is the BootROM's **maskrom trigger**.

## AV jack

- **Pinout**: tip left audio, ring 1 right audio, ring 2 video, sleeve ground.
- **The kit's AV cable**: through a CTIA-to-OMTP adapter, its red and yellow plugs swapped: red into
  the video input, yellow into the right audio.
- **Composite**: off by default; `echo on > /sys/class/drm/card0-Composite-1/status` turns it on,
  720x576i50 or 720x480i60, and `off` back.

## IR remote

The receiver is input device **`ffa90030.pwm`**, reachable at the stable path
**`/dev/input/ir-remote`**; scancodes come from `rockchip,usercode = <0xfb05>` in
`boards/r69-1/board.dts`. The kernel builds the driver in, with the shared-IRQ fix from
`packages/kernel/rk35xx`.

✅ The table gives the canonical keymap in `docs/remote-keymap.md`: for every button this remote
sends it is the H96 Max M2 Plus's, pressed button by button there.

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

**Voice** and **mouse** emit plain key events; their special functions (voice capture, on-screen
cursor) are not wired up over IR.

**Power key: tap suspends, hold powers off — but hold only works over BLE.** The BSP ships
`HandlePowerKey=suspend` + `HandlePowerKeyLongPress=poweroff`, because suspend is both cheaper and
quicker here: 0.3 W and instant, against 0.4-0.5 W and a 17 s cold boot.

| Mode              | Release arrives            | 5 s long press |
| ----------------- | -------------------------- | -------------- |
| **BLE** (paired)  | when you let go            | ✅ works       |
| **IR** (unpaired) | ~2 s in, however long held | ❌ never fires |

Over IR the remote stops repeating after ~2 s; the driver's 130 ms post-repeat timer reports release
and logind runs the short action. Nothing on our side reaches 5 s — `logind.conf` has no duration
setting (systemd hardcodes it) and the driver has no cap. `systemctl poweroff` always works.

**Waking is always IR.** Bluetooth is dead in suspend and off, so only the IR receiver is armed as
an ATF wake source, and the remote falls back to IR when the BLE link drops. Waking therefore needs
line of sight; driving a running box does not.

**BLE pairing ✅.** Hold **left + right** until the LED blinks. Bonds as **`Bluetooth remote`**,
reports battery (97% here), creates `Bluetooth remote Consumer Control`, `Bluetooth remote Mouse`
and a vendor node. BLE keycodes are **not** the IR ones above. Same BLE HID model as the H96 Max's
remote (`usb:v2B54p1600`) despite the different IR usercodes. ❓ **BLE keys:** `tvb-base` ships the
`hwdb` remap for that id, ✅ on the 3518D and the M20; this handset's IR usercodes differ from
theirs, and its scancodes have not been captured here. `docs/remote-keymap.md` has the pass.

## IR keys left unmapped

`remote-mapper` leaves these keys out of `rc-r69-1` and keeps stock's key in the vendor tree's
`ir_keyN`. Stock names each by a generic key (`F5`, `CALL`, a raw code), which only the printed
label explains, or by a TV key the canonical keymap has no key for yet (`INFO`, `ZOOM_IN`). The
other keys of every stock remote are mapped: 94 of 256 left, read from stock firmware 2026-12-17. A
key here is mapped from a report of the scancode `ir-keytable -t` prints and the button's label.

| Table     | Usercode | Left     | Stock's names                                                                                                                                                                                     |
| --------- | -------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ir_key2` | `0xfe02` | 7 of 32  | `ENVELOPE`, `TV_INPUT_VGA_1`, `TV_INPUT_COMPONENT_2`, `TV`, `TV_INPUT_COMPOSITE_1`, `TV_INPUT_COMPOSITE_2`, `TV_INPUT_COMPONENT_1`                                                                |
| `ir_key3` | `0xfe01` | 3 of 5   | `TV`, `TV_INPUT_COMPONENT_1`, `TV_INPUT_COMPOSITE_1`                                                                                                                                              |
| `ir_key4` | `0x4db2` | 16 of 37 | `PAGE_DOWN`, `PAGE_UP`, `F9`, `BUTTON_1`, `BUTTON_2`, `BUTTON_3`, `BUTTON_4`, `BUTTON_5`, `EQUALS`, 7 raw codes                                                                                   |
| `ir_key5` | `0x1608` | 6 of 28  | `EQUALS`, `F9`, `BUTTON_1`, 3 raw codes                                                                                                                                                           |
| `ir_key7` | `0x4cb3` | 16 of 37 | `PAGE_DOWN`, `PAGE_UP`, `F9`, `BUTTON_1`, `BUTTON_2`, `BUTTON_3`, `BUTTON_4`, `BUTTON_5`, `EQUALS`, 7 raw codes                                                                                   |
| `ir_key8` | `0xdd22` | 16 of 41 | `PAGE_DOWN`, `PAGE_UP`, `F9`, `BUTTON_1`, `HELP`, `BUTTON_2`, `BUTTON_4`, `EQUALS`, `F8`, 7 raw codes                                                                                             |
| `ir_key9` | `0x3bc4` | 30 of 54 | `PAGE_DOWN`, `PAGE_UP`, `F9`, `BUTTON_5`, `BUTTON_9`, `BUTTON_1`, `BUTTON_10`, `HELP`, `BUTTON_2`, `BUTTON_3`, `BUTTON_4`, `MOVE_END`, `BUTTON_8`, `EQUALS`, `BUTTON_6`, `BUTTON_7`, 13 raw codes |

## Bluetooth

`tvb-r69-1` depends on `bluez`. The controller binds through serdev, so no unit of ours starts it.

**The radio starts soft-blocked without a udev rule.** Rockchip's `rfkill-bt` hardcodes `BT_BLOCKED`
true — the Android model. Nothing else here does it: Wi-Fi on the same chip comes up unblocked, no
in-tree `drivers/bluetooth` driver blocks itself, and the only other callers of
`rfkill_init_sw_state()` are x86 laptop drivers mirroring a physical switch. Symptom: `bluetoothctl`
finds a dead adapter, nothing says why. The BSP's `60-rfkill-bt.rules` fixes it, device-triggered so
it needs no ordering:

```
SUBSYSTEM=="rfkill", ATTR{type}=="bluetooth", ATTR{soft}="0"
```

✅ Simulated a fresh image twice — clear `/var/lib/systemd/rfkill/` (it persists a manual unblock
and hides the problem), `rfkill block bluetooth`, reboot. Both times `bt_default` and `hci0` came up
`soft=0`, `hci0` `UP RUNNING`, `errors:0`, `Powered: yes`, `btmgmt find` 233 devices.

## Ethernet PHY

The integrated RK630 PHY needs OTP calibration — bound to Generic PHY instead, some units drop to 10
Mb/s. The vendor kernel ships `rk630phy`, and udev loads it by the PHY's ID before `eth0` opens.

```sh
readlink /sys/class/net/eth0/phydev/driver   # want "RK630 PHY", not "Generic PHY"
```

## Watchdog

✅ `/dev/watchdog` appears and the journal says `Using hardware watchdog`. Not stop-petting tested
on this box — that was done on the H96 Max.

## Known gaps

**Wake-on-LAN is impossible here — hardware, not configuration.** WoL needs the PHY awake while the
MAC sleeps. This PHY is **inside the SoC** (`phy-is-integrated`, `ethernet-phy-id0044.1400`, no
`phy-supply`), so deep suspend powers it down and nothing is left listening.

Every software layer was armed anyway: `ethtool end0` → `Wake-on: g`, `power/wakeup` `enabled`,
`stmmac: wakeup enable` at suspend, `eth_wake_irq` already in the MAC node, `RKPM_GMAC_WKUP_EN` bit
8 in the wake matrix. ~10 magic packets, unicast and broadcast, no wake. The
`rockchip,wakeup-config` graft went back to the factory `0x11` — it changed nothing, and a graft
needs a functional consumer. No other board in this BSP sets that bit; the ones where WoL works use
**external** PHYs with their own regulator.

Still open:

- **Never exercised**: **HDMI-CEC**, **HDMI 4K60**, honest **Wi-Fi throughput** on either band, **SD
  hotplug removal**, **the IR-extender jack**, and **A2DP** to a speaker. Each needs a screen or
  hands on the box.
- **Back-to-stock is unverified.** `backup/r69-1-stock.img.xz` (15,758,000,128 B unpacked) is the
  only route back to Android, and a full restore has never been tested — either `dd` to the eMMC
  node from an SD rescue boot, or maskrom + `rkdeveloptool wl 0`. A **partial** restore is proven:
  on 2026-08-18 sectors 7168–16383 were written back from that image after `armbian-install` zeroed
  them, and `DVKR`/`SSKR`/`LAN_MAC` all came back. Identify the eMMC by its `boot0`/`boot1`
  companions, not a remembered number.
- **Wi-Fi and BT addresses are derived, since the eFuse holds neither.** ✅ 2026-10-20.
  - `wlan0` is `8a:00:33:65:64:b6`: AIC's `88:00:33` prefix (not a registered OUI) marked locally
    administered, then the low bytes of the SoC serial.
  - Bluetooth is the Wi-Fi address plus one, `8A:00:33:65:64:B7`. It is written at setup with AIC's
    vendor command `0xFC70`, replacing the firmware's own `0B:3B:22:AC:88:20`, which has the I/G bit
    set.
  - A `local-bd-address` in the tree would take precedence. `btmgmt public-addr` works while the
    controller is powered off.
- **A dark window during cold boot** (cosmetic). The power cycle reads off → red, booting → dark,
  running → blue; the SoC reset clears the GPIOs and `leds-gpio` only re-drives blue when it probes
  ~10–15 s in. Filling it would mean driving an LED from U-Boot, which we do build ourselves.

## Recovery

✅ **Maskrom is proven end to end** (2026-09-12), on this board's own U-Boot FIT. The **recessed
button inside the AV jack**, held _before_ power reaches the box, lands in `Maskrom` directly:
U-Boot's `adc-keys` sees it and resets into BootROM download. `db` with its maskrom loader, then
`rfi` (30777344 sectors) and `rl` — a read of sector 64 came back byte-identical to
`boards/r69-1/factory_idbloader.bin`, and slot A read over USB matched the FIT written over ssh.

The button is only as alive as the U-Boot in slot A: it needs a FIT with the ADC enabled, which is
why this board ships its own.

**The OTG port is the USB 3 port.** Use an **A male-to-male** cable; this box has only USB-A ports,
so add an A-female→C adapter at the host end if that host is USB-C only. Modes and the restore
commands are in `docs/rockchip-maskrom.md`.

**Measured over maskrom, 2026-09-12** — one pass each way, all 30777344 sectors, rate flat
throughout:

| Direction    | Throughput | Full pass                            |
| ------------ | ---------- | ------------------------------------ |
| read (`rl`)  | 27 MB/s    | ✅ 15.76 GB, no degradation          |
| write (`wl`) | 18.4 MB/s  | ✅ 15.76 GB in 858 s, no degradation |

The box booted normally afterwards, with no filesystem errors. Neither direction throttles here;
`docs/rockchip-maskrom.md` has the pre-flight signal for boards that do.

✅ **The A-to-A cable alone powers the box** — no PSU, through a full 15.76 GB read and write. The
button must still be held **before** power reaches it, whatever supplies it.

To rewrite the loader pair by hand, **find the eMMC first**: `mmcblk` numbering shifts between
images, and the eMMC is the disk with `boot0`/`boot1` companions.

```sh
EMMC=/dev/$(ls -d /sys/block/mmcblk*boot0 | head -1 | sed 's|.*/||;s|boot0||')
echo $EMMC    # sanity-check: ~16 GB, NOT your SD

for i in 0 1 2 3 4; do   # the BootROM scans five slots 1024 sectors apart
  sudo dd if=/usr/lib/tvb/idbloader.bin of=$EMMC bs=512 \
    seek=$((64 + i * 1024)) count=1024 conv=notrunc
done
for s in 16384 20480; do sudo dd if=/usr/lib/tvb/u-boot.bin of=$EMMC bs=512 seek=$s conv=fsync; done
```
