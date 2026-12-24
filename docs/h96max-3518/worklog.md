# Armbian on the H96 Max (the "H313" one) — bring-up worklog

The second box to get the R69 treatment: the LEFFOT **H96 Max H313** TV box — board name **H96
Max**; despite the "H313" in the retail name, the silicon is another **RK3518**. Same method, new
board: keep the factory idbloader, reuse our u-boot, re-derive the device tree from the box's own
dumps.

This file is the **running worklog** — entries in the order they happen, same spirit as
`docs/r69/worklog.md` but written _while_ it happens, not after. When the port is done, this is the
raw material for the polished writeup.

---

## The box

|               |                                                                                                                                                                              |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Name          | **H96 Max** (LEFFOT; retail listing "H96 Max H313") — the "H313" is branding, not the Allwinner chip: the SoC reports RK3518. Case plate: `RAM 2GB · ROM 16GB · Input 5V⎓2A` |
| Board         | silkscreen **`3518_ZX_V01 20250818`** — combined RAM+eMMC module, **SWT6621** Wi-Fi/BT module with on-PCB antennas, 5 V barrel power                                         |
| SoC           | **RK3518** — BL31 says `RK3518 SoC`, cpuinfo `SoC: 35181001` (same ID as the R69)                                                                                            |
| RAM / storage | 2 GB LPDDR3-786 (**real 2 GB** — see below) · 16 GB eMMC `R1J96N` (14.7 GiB, `mmcblk0`) · SD card slot                                                                       |
| Wi-Fi / BT    | **Seekwave SV6160LITE** (module **SWT6621S**) — SDIO Wi-Fi, BT muxed over the same SDIO link. _Not_ an AIC8800                                                               |
| Ports         | HDMI · USB 3.0 · USB 2.0 · 10/100 Ethernet · SD slot · AV jack (+ recessed toothpick button) · IR receiver · red/blue LEDs                                                   |
| Remote        | dual-mode, **one mode at a time**: IR while unpaired, BLE once paired — not both at once (full keymap in the 2026-08-08 remote entry)                                        |
| Serial header | 3 plated holes between the SD slot and the LEDs — **square = RX · GND · TX** (pinout confirmed), `0xff9f0000` @ **1500000** baud — **works both directions**                 |
| Bootloader    | factory **DDR `huan.he` v1.11** (`56f70fd2ad`, 25/02/26) · SPL v1.06 · **BL31 v2.3 fwver v1.20** · OP-TEE BL32 v1.06 · vendor U-Boot 2017.09 (Dec 2025)                      |
| Stock         | **Android 14, 32-bit** (`ro.product.device=rk3518_box_32`, abilist `armeabi-v7a` only), kernel 6.1.118 armv7, SELinux permissive                                             |
| Stock DTB     | `Rockchip RK3518 EVB1 DDR4 V10 Board` — the EVB1 family again (and "DDR4" in the name while LPDDR3 is fitted)                                                                |

---

## Bring-up checklist

Every component the board has, with the test that would have caught the matching R69 failure (see
the trap table). "Works on the desk" is not a pass — several R69 failures only showed under load, on
specific media, or across reboots.

**Boot chain & core**

- [x] Boots to Armbian with our `u-boot.itb` + R69 DTB from the SD — but via the **eMMC's own
      factory idbloader**, whose SPL prefers SD (see the boot2.log worklog entry): the SD's
      sector-64 loader never actually ran
- [ ] True SD boot chain: put **this box's own** `factory_idbloader.bin` (from the eMMC dump) on the
      SD and prove it boots with the eMMC chain out of the picture — the R69 loader currently at the
      SD's sector 64 is untested dead weight; golden rule: never ship another board's sector 64
- [x] RAM: full ~2 GB visible under Armbian — `MemTotal: 2015176 kB` (~1.92 GiB; the R69 caps at
      1.43) — this box's advertised RAM is real
- [x] RAM smoke: `stress-ng --vm --verify` (2 workers, 1 GB, all methods, 60 s) — **passed**; a full
      multi-hour soak remains optional
- [x] Serial console on `ttyS0` under Armbian: **bidirectional serial confirmed working** after a
      wiring recheck (input included); `verbosity=7` verified to stream the full kernel boot log to
      **both** serial and HDMI (image default stays quiet — see the dual-console entry)
- [x] CPU: 4 cores, stress smoke passed, thermal 43 → 54 °C. Factory OPPs are **1.2/1.416 GHz only**
      — the "2016 MHz" seen under the rock-2f DTB was its `rk3528a` table **overclocking** this die;
      1.416 GHz is the spec (and matches the marketing)

**Storage**

- [x] eMMC full backup taken + verified — `backup/h96max/emmc-full.img`, **15,758,000,128 bytes =
      exactly 30,777,344 sectors × 512** (sysfs size), GPT header in place; `boot0`/`boot1` dumped
      too (both all-zeros; RPMB not dumpable, fine). Factory idbloader carved from sector 64 →
      `backup/h96max/factory_idbloader.bin`, banner matches the live boots byte-for-byte
      (`huan.he 25/02/26 v1.11` + `SPL v1.06 #lxh`)
- [x] SD card boots a **UHS-capable** card at a UHS rate — the rootfs runs **SDR104 @ 148.5 MHz /
      1.8 V** under the v2 DTB; the factory `vccio_sd` switch (gpio4.14) works. (The R69's UHS-strip
      is confirmed wrong for this board)
- [ ] SD card: also boots a plain non-UHS card (both classes must pass — the R69 trap's real lesson
      is media diversity)
- [x] eMMC **sustained write** test — **3 GiB written across two passes, CRC32C read-back verified,
      zero errors** (fio, direct I/O, in userdata's free tail; region then restored byte-exact from
      the backup). Perf at HS200/100 MHz: **91.6 MB/s read / 45–48 MB/s write, 3.4k/4k random-4K
      IOPS r/w** — the R69's write-corruption failure class does not reproduce
- [x] eMMC capacity honesty: the write+verify region sits at device offset ~13.6 GB (near the end) —
      patterns held, tail samples match backup: no drop-fake (wrap-fake ruled out only by
      full-surface f3, same low-priority caveat as the R69)
- [ ] SD slot still usable as plain storage when booted from eMMC (open on the R69 too)
- [x] `armbian-install` override ships **this box's** loader pair — migration done 2026-08-09 and
      the loaders on eMMC verified byte-identical to `/usr/local/share/rk35xx/` (issue #6 closed on
      both boards)

**Ethernet (10/100)**

- [x] Links at **100 Mb/s full duplex** — sysfs confirms `speed=100 duplex=full`, and the 16 GB eMMC
      pull sustained **92 Mbit/s (11 MB/s ≈ the 100BASE-TX TCP ceiling) with 0 TX
      errors/drops/collisions**. Driver half proven too: same PHY id `0x00441400`, **`RK630 PHY`
      holds it** (the R69 payload's DKMS built + live-handed-over on first boot)
- [x] Load smoke both directions: TX = the 16 GB pull at 92 Mbit/s, 0 errors; RX = 300 MB inbound at
      **87 Mbit/s goodput** (wire speed for the path). The RX drop counter ticks ~0.5% under load
      without hurting goodput — noted as a curiosity, not a defect
- [x] `end0` MAC stable across reboots: `c4:2a:fe:7e:2f:33` × 3 boots (mac-pin from cpuid works on
      this board); `wlan0` re-check after module autoload lands in the payload

**Wi-Fi (SWT6621S / SV6160LITE)**

- [x] **GPIO-vs-SDIO-data-line audit** — done the hard way: five stray-pin bugs found in the
      rock-2f-based v1 (32k pin, vcc_wifibt, vccio_sd, uart2m0, USB host enable — see the stage-1
      hunt entry); the factory-based v2 has no strays by construction
- [x] SDIO enumerates: **`1FFE:6621` at SDR104 / 198 MHz / 1.8 V** under the v2 (factory-based) DTB
      — driver-ready
- [x] Seekwave driver builds against the vendor headers **clean on the first try** (all three
      modules; GPLv2 throughout) — DKMS packaging + offline-at-boot install still to do
- [x] Firmware from **this box's** vendor partition installed under the generic names — and the
      driver's board-suffix fallback keys off our DTB compatible (`…h96max,rk3518-tvbox.bin` tried
      first): the per-board firmware mechanism comes free
- [x] `wlan0` associates and **auto-reconnects across a warm reboot unattended** (NetworkManager
      managing wlan0 only — `end0` stays with networkd; modules autoload via
      `modules-load.d/seekwave.conf`)
- [x] Wi-Fi smoke: **Wi-Fi 6 negotiated** (HE, 5 GHz ch 40, 540 Mbit/s PHY, signal 100), ping 3.6
      ms, throughput **173 Mbit/s down / 76 Mbit/s up** through SSH encryption — far beyond the
      R69's radio. Long soak optional
- [x] `wlan0` MAC pinned per-unit at boot (`88:00:33:xx:xx:xx` from cpuid — stable lease from here
      on); the OUI is R69-flavored — pick a per-board OUI policy in the payload phase

**Bluetooth**

- [x] Transport identified: **the Seekwave SDIO mux** — stock disables `wireless-bluetooth` entirely
      (the `uart2m1` pinctrl is an unused leftover) and runs BT over the SDIO transport
      (`skw_ucom`/`BTREADY` in the boot log). Armbian path: the `skwbt` DKMS module, no `hciattach`.
      (If a UART mode is ever tried: `fuser` the tty first — the R69's lesson)
- [x] BT controller **UP and scanning: 181 device-found events** (`btmgmt find`) — required the
      **K3B chip firmware** (see the BT worklog entry); BD addr `FE:FD:FC:xx:xx:xx` is
      chip-generated — pin per-unit later via `skwbt`'s `bd_addr` module param
- [x] Bundled remote **pairs over BLE** (`18:24:39:xx:xx:xx` "Bluetooth remote") — bonded, trusted,
      auto-connects; four HID nodes incl. a working **air-mouse** and a battery readout. Pairing
      mode = hold left+right until the remote's LED blinks (2026-08-08 BLE entry)
- [x] BT nvbin: the vendor partition ships none — `sv6160lite.nvbin` comes from the driver repo, and
      the NV-download path works (board-suffixed lookup first, then generic)
- [~] _(optional)_ Remote voice/mic button — the **key** works (`KEY_SEARCH` over BLE), but the mic
  audio is **not** exposed: no ALSA capture device, no BlueZ audio transport. It rides the vendor
  `0xfeb3` Android-TV voice GATT service, so it needs custom userspace to decode

**Video / audio / GPU**

- [x] HDMI video out — console visible and stable at 1920×1080p60 (fbcon + `getty@tty1`). Caveat
      found on the way: PC monitors with non-standard-clock native modes need a `video=` pin (see
      the 2026-08-08 HDMI entry); real-TV negotiation still worth a spot check
- [x] HDMI audio **audible** — `speaker-test` front-left, then front-right, then a 440/660 Hz
      two-tone stereo clip via `aplay`, all heard on the display's speakers. Channel mapping correct
- [x] GPU: `lima` binds after graft #5, headless GLES contexts create on real hardware (`eglinfo`:
      `renderer: Mali450`, GBM + Surfaceless, no software fallback) — **and now drawn frames on a
      real display**: `glmark2-es2-drm` renders its textured-cube and cat-model scenes on HDMI
- [ ] AV jack analog audio and composite video — untested on both boards
- [ ] HDMI-CEC — untested on both boards (the `hdmi_cec_key` input node does appear)
- [ ] _(optional, headless use)_ VPU hardware video decode (rkvdec/mpp) — never exercised on the R69
      either; note as untested rather than working

**Input / indicators / sensors**

- [x] IR receiver + bundled remote **fully working, unpaired** — the IRQ-28 conflict reproduced and
      the patched `remotectl` DKMS fixed it; every remote button decodes over IR via the factory
      usercode table (`0xfb04`). Full `evtest` keymap in the 2026-08-08 remote entry
- [x] Toothpick/ADC button works — 10 clean `KEY_VOLUMEUP` press/release pairs captured via `evtest`
      on `adc-keys` (factory node identical to the R69's; a free remappable button, and the
      BootROM's maskrom trigger at power-on)
- [x] LEDs: both diodes independently drivable via sysfs, polarity correct (1 = on) — **`power` =
      blue, `standby` = red** (the factory `work-green` node name lied about green; details in the
      2026-08-08 LED entry)
- [x] LED states across the full power cycle: running = pure blue; "off" = red; **suspend = red**
      too (confirmed by eye) — the shutdown/sleep hooks plus `retain-state-shutdown` /
      `retain-state-suspended` all hold. Early boot shows a dim both-lit state until the kernel
      driver binds (cosmetic)
- [x] Thermal: `tsadc` reports; **60 °C peak** under 5 min of 4-core `stress-ng` (49 °C idle, 56 °C
      after), sustained 1.416 GHz with **no throttling** — first trip point is 95 °C (then 110/120),
      so ~35 °C of headroom (mind the case's thermal-pad orientation on reassembly)

**USB**

- [x] USB 2.0: HID enumerates and **works end to end** — a Logitech Unifying receiver bound as
      keyboard (`event3`, `kbd` handler) + mouse (`event4`); 45 key events and mouse motion captured
      via `evtest`, and typing drives the HDMI console login prompt (headless-free operation proven)
- [~] USB 3.0: port is the `fe500000.dwc3` host, root hub advertises **5000 Mbps**, and HID on that
  port works (12 M full-speed, as any USB 1.1 receiver would) with a clean error log. A real
  SuperSpeed device + throughput measurement is still the missing half
- [ ] _(optional, unbrick path)_ Maskrom/loader mode reachable: toothpick held at power-on + USB
      A-to-A, `rkdeveloptool ld` sees the device — OTG is dead under stock Android (no UDC bound)
      but the BootROM drives the controller directly; untested on the R69 too

**Power**

- [x] Power model confirmed: **no PMIC → BL31 virtual poweroff**, same as the R69 — remote
      `KEY_POWER` shut the box down cleanly and the ATF trace printed `virtual poweroff` ("off"
      still sips power; unplug is the only true off)
- [x] Wake from "off": **the remote's power button wakes the box over IR** — the
      `remote_support_psci = <1>` graft armed the ATF wake (`IRQ_EN: 86` at poweroff; wake trace
      `pwm_key: f708fb04` = the `0xfb04` usercode table). Suspend/WoL wake still open (items below)
- [x] Suspend-to-RAM: deep `mem` works — 2m42s asleep, **IR remote wakes it**, resume clean with
      Wi-Fi still associated (same IP/lease), USB re-enumerated, no reboot. Details + the two benign
      resume warnings in the 2026-08-08 suspend entry
- [x] Warm `reboot` reliable — 2 clean measured cycles plus ~a dozen debug reboots today, all
      recovered without intervention
- [x] Power-key / wake press doesn't double-fire — the IR wake press resumed the box and it **stayed
      up** (no logind `KEY_POWER` re-shutdown, unlike the R69's trap)
- [ ] **Wake-on-LAN** — first attempt was invalid (cable unplugged, magic packets aimed at wlan0's
      MAC); needs a retest with Ethernet linked and `end0`'s `86:33:37:fc:84:74`. Kernel does arm it
      (`stmmac: wakeup enable`, `ethtool wol g` sticks)
- [ ] _(optional)_ Power draw measured idle / load / "off" (the R69's trickle was never quantified)

**System plumbing (R69 regressions that must not return)**

- [x] OTP/nvmem readable: SoC serial `6a97e688…` reads fine (mac-pin already derived and pinned
      `end0` from it), and `rk630phy` bound — which implies its `bgs` calibration cell read too
- [x] Timekeeping: NTP synchronized at boot (`timedatectl`), `fake-hwclock` active — no battery RTC,
      works as designed
- [~] _(optional, 24/7 duty)_ hardware watchdog: silicon + driver are there (`snps,dw-wdt` @
  `ffac0000`, `CONFIG_DW_WATCHDOG=y`) but the factory DTB ships the node
  **`status =     "disabled"`**, so there is no `/dev/watchdog`. Needs a DTB graft **and** a
  `RuntimeWatchdogSec` consumer before it's worth enabling
- [ ] DKMS survives a **combined** kernel image+headers upgrade (`00-*-kernel-prepare` hook)
- [ ] DTB persists across kernel updates (`dtb-persist` hook re-installs into new `/boot/dtb-*`)
- [x] `linux-u-boot-*` package apt-held (`apt-mark showhold` confirms it, on both boards)
- [x] Identity survives upgrades — `BOARD_NAME` still "R69"/"H96 Max" after a 28-package
      `apt full-upgrade` on the R69 (the apt boardname hook re-asserts it)

---

## Worklog

### 2026-08-06 — first contact: full stock boot captured over serial

Wired the debug UART the R69 way (GND/TX/RX, no VCC, 1.5 Mbaud) and captured a complete stock
Android boot: **`stock/h96max/boot.log`** (~21k lines — from the DDR banner through Android fully
up). No shell interaction yet; everything below is read straight out of that capture.

**What matches the R69** — the method should transfer largely as-is:

- **Same SoC** (`35181001`) and **same debug UART** (`0xff9f0000` @ 1.5 M; the kernel console is the
  `fiq-debugger`'s `ttyFIQ0` on it, and the fiq-debugger fails its FIQ/NMI setup here too — expect
  the same uart0 → `ttyS0` console conversion).
- **Same DDR blob family** — `huan.he` fwver v1.11, like the R69's. The factory-idbloader-at-
  sector-64 rule applies unchanged.
- **BL31 fwver v1.20** in the factory chain — RK3518-aware, so our existing `u-boot.itb` (mainline +
  BL31 v1.21) should drop in at sector 16384 without a rebuild.
- **Same eMMC controller** (`ffbf0000.mmc`) and **same Ethernet**: `gmac` @ `ffbd0000`, RMII to the
  **integrated FEPHY** — expect to need the `rk630phy` calibration DKMS again.
- **Same IR receiver** (`pwm3` @ `ffa90030`). On stock the in-kernel `remotectl-pwm` v2.0 binds and
  reports "Controller support pwrkey capture"; on the Armbian vendor kernel expect the R69's IRQ-28
  sharing conflict again → reuse the patched DKMS. The H96 remote's usercode/keymap will differ —
  recon it from the stock DTB.
- **BT UART present**: `ttyS2` @ `ffa00000` registers — but see the Seekwave section; BT may not
  ride it at all.
- **USB layout identical** (xHCI @ `fe500000` with SuperSpeed, EHCI/OHCI @ `ff100000`/`ff140000`),
  and **no usable OTG**: stock adbd loops forever on `UDC core: g1: couldn't find an available UDC`
  — so ADB will again be bootstrapped over the network from the serial shell, not USB.

**What's different:**

- **The RAM is real 2 GB.** TPL banner: `LPDDR3 … CS=2 Row=15+15 Size=2048MB`; the stock kernel sees
  `Memory: 2026652K/2086912K`. Unlike the R69 (2 GB advertised, 1.5 GB real, faked in software),
  this box's full 2 GB reaches the OS — so the TPL's memory banks must cover it all. Verify under
  our u-boot + Armbian before celebrating.
- **Stock Android is 32-bit** — armeabi-only userspace on an armv7 kernel (`highmem` in the memory
  line is the tell), device name `rk3518_box_32`. A cost-cutting build, not a hardware limit: the
  SoC is the same quad-A53, so arm64 Armbian is unaffected.
- **Android 14 / kernel 6.1.118** — newer vendor chain than the R69's (SPL v1.06, vendor U-Boot
  built Dec 2025, OP-TEE present).
- **Wi-Fi/BT is a different chip entirely** — the headline risk, below.

**Wi-Fi/BT — Seekwave SV6160LITE (SWT6621S), the hard part.** From the boot log:

- Vendor driver stack logs as `[SKWBOOT]`/`[SKWSDIO]`/`[SWT6621S]`; chip id **`SV6160LITE`**.
- SDIO on `mmc1` (dwmmc @ `ffc20000`), enumerates as an **SDR104** SDIO card at 198 MHz.
- Firmware it loads: `SWT6621S_DRAM_SDIO.bin`, `SWT6621S_IRAM_SDIO.bin`, `SWT6621S_NV_SDIO.bin`,
  calibration `SWT6621S_SEEKWAVE_R00001.bin` (pull all of these from `/vendor` during recon).
- Control GPIOs from the driver's DT parse: `chipen=106`, `gpio_in=107`, `gpio_out=108` — likely
  gpio3 pins 10/11/12, i.e. nearly the R69's Wi-Fi wiring (REG_ON gpio3.10, host-wake gpio3.11).
  Confirm against the stock DTB.
- **Bluetooth does not use plain UART H4.** The vendor stack binds a BT driver over the _SDIO_ link
  (`skw_sdio_bind_BT_driver`, a `BTREADY` channel, and `skw_ucom` char devices `BTCMD`/`BTDATA`
  bridged to Android's HAL). The R69's `hciattach`-on-ttyS2 recipe will not transfer.
- **No existing Linux driver on our side**: the pinned `armbian/linux-rockchip` commit has no
  seekwave driver (`drivers/net/wireless/` — checked; `rockchip_wlan/` holds only `rkwifi`), and
  there's no Armbian package. The driver will have to come from a vendor SDK source drop and ship as
  a DKMS module like the IR/PHY drivers — finding a buildable, licensable source for the SWT6621S
  stack is the open problem of this port.

**Next steps** (the HOW-IT-WAS-DONE §"another RK3518 box" sequence):

1. Get a **root shell on serial** (unverified that Android 14 still runs a console service — SELinux
   is permissive, which is promising) and bootstrap ADB over the network.
2. **Back up the eMMC first** — full 16 GB dump + carve `factory_idbloader.bin` from sector 64,
   verify the `huan.he` DDR banner in it. Irreplaceable, before anything else.
3. **Recon dumps** into a per-box stock dir (decompiled live DTB, gpio, pinmux, dmesg, sdio uevent,
   firmware list, cmdline, iomem…) — plus the Seekwave firmware blobs and, if present, the vendor
   driver sources/`.ko`s from `/vendor`.
4. Derive the DTB from the vendor rock-2f base (console, PCIe off, gmac, Seekwave SDIO node with the
   real GPIOs, the GPIO-vs-SDIO-data-line audit), assemble a test image, iterate over serial + SSH.
5. Decide the repo shape for a second board — the tree is `r69-`-hardcoded throughout
   (`firmware/payload.list`, service names, `build-image.sh`); parameterize or split per-board
   before the payload work starts.

**Open questions:**

- Does the serial console give a root shell on this Android 14 build? _(same-day answer: **no** —
  next entry.)_
- Where do the Seekwave driver sources live, and under what license? (Vendor SDK dumps of
  `skwifi`/SWT6621S exist for other SoCs' BSPs — need one that builds against Armbian's vendor 6.1.)
- How does BT reach BlueZ with this chip — is there any H4-over-UART mode, or only the vendor SDIO
  mux + userspace bridge?
- Physical recon still pending: LEDs, AV jack, recovery button, SD slot, remote (button count, IR
  usercode), case/serial-header location. _(done same day — next entry.)_

### 2026-08-06 — hands on the board: the serial door is closed here

Case opened, board on the desk, serial wired. The physical recon answers most of entry 1's tail —
and closes the R69's easiest door.

**The hardware.** Silkscreen **`3518_ZX_V01 20250818`**: RK3518 SoC, one combined RAM+eMMC module,
the Wi-Fi/BT is a **SWT6621** module (matching the boot log's SWT6621S firmware) with its **antennas
printed on the PCB** (nothing to unplug or knock loose), 10/100 Ethernet, HDMI, AV jack with the
recessed toothpick button behind it, USB 3.0 + USB 2.0, SD card slot, IR receiver, red + blue LEDs,
5 V barrel power. Case plate: `H96 Max H313 · RAM 2GB · ROM 16GB · Input 5V⎓2A`.

**Serial: three plated holes** between the SD slot and the LEDs — **square = RX, then GND, then TX**
(named from the box's side, so cross to the adapter: box RX ← adapter TX, box TX → adapter RX). No
3V3 pad to avoid this time. The gear, both cheap and both fine at 1.5 Mbaud:

- [Waveshare Industrial USB-to-TTL cable, FT232RNL](https://www.amazon.com/dp/B0CX55K4RG) (~$14) —
  an FT232, per the R69 rule (CH340/FT232 do 1.5 Mbaud; CP2102 tops out short of it).
- [DIYhz test-hook grabbers](https://www.amazon.com/DIYhz-Colors-Grabbers-Electronic-Experiment/dp/B07BCZSNGS)
  (~$10) — they grip the plated holes fine; soldering wires works too, but isn't needed.

The same `tio` invocation as the R69 worked straight away (it produced entry 1's `boot.log`):

```bash
tio -b 1500000 -L --log-file boot.log /dev/cu.usbserial-XXXX
```

**First boot on HDMI: Android 14 comes up and asks to pair the remote** — so the bundled remote
leads with **Bluetooth**. (The R69's remote is likely dual-mode too — its voice button implies a BLE
half that was never dived into; that port simply drives all 22 buttons over IR.) This board still
carries an IR receiver and stock still binds the IR driver. **The remote is one mode at a time** —
IR while unpaired, BLE once paired — so a paired remote stops driving the IR receiver (established
2026-08-14).

**The bad news: the serial console is output-only.** The R69's console dropped straight into a root
shell; this one echoes nothing back — no login, no shell (an Android 14 build without a console
service). The whole R69 entry path — serial shell → network ADB → dumps — is closed. Revised ways
in, in the order to try:

1. **Android Settings** — it's a full Android 14 with a launcher: unlock Developer options (tap the
   build number) → debugging. Note the boot log's endless adbd
   `UDC … couldn't find an available UDC` loop — USB gadget mode looks broken on this build, so
   **wireless debugging / ADB-over-TCP is the likelier winner** (some of these boxes even ship with
   it already listening — a blind `adb connect <box-ip>:5555` once it's on the LAN costs nothing).
2. **Maskrom + `rkdeveloptool`** — hold the toothpick button while applying power, USB-A-to-A into
   (probably) the USB 2.0 port. Needs no Android cooperation, and one `rkdeveloptool rl` dump of the
   eMMC yields the **backup**, the **factory idbloader**, _and_ the **stock DTB** (carve the boot
   partition for the `d00dfeed` FDT magic, the way the R69's stock DTB was extracted from its eMMC
   dump). Combined with the verbose `boot.log` we already hold, that covers most of the recon a
   shell would have provided.
3. Odd doors last: a preinstalled file-manager / app-store that can sideload an APK (a terminal
   app + local ADB), USB-keyboard tricks in the launcher.

### 2026-08-06 — the better door: just boot the R69 image from SD

Rethink: the safest way in isn't through Android at all. **Flash the existing R69 image to an SD and
boot it.** The probe is zero-risk — the image never writes to eMMC (BootROM prefers SD; first boot
only touches the SD rootfs), so worst case is a hang on serial and you pull the card, factory
Android untouched.

And the payoff is bigger than "safest": the **output-only console was Android's limitation, not the
UART's**. The R69 image runs a `serial-getty` on `ttyS0` — if this boots at all, serial becomes an
interactive **root login** again, Ethernet or not. Ethernet working is the comfort upgrade, not the
prerequisite. Either way, a shell on Armbian dissolves the whole entry problem: the eMMC shows up as
a plain block device, so the **backup**, the **factory idbloader**, the **stock DTB** (carved from
the boot partition), and the **Seekwave firmware + vendor `.ko`s** (mount the Android vendor
partition read-only) can all be pulled from Linux — no ADB, no maskrom.

Why the odds are decent:

- **DDR blob match** — the R69's `factory_idbloader.bin` carries `DDR 56f70fd2ad huan.he … v1.11`,
  the **same version and source hash** as this box's factory banner (only the vendor build dates
  differ: 25/09/03 vs 25/02/26). Same training code, and the banner shows full auto-training — good
  odds it brings up this LPDDR3 too.
- **Our u-boot.itb** is generic rk3528 with BL31 v1.21 — same SoC ID, nothing R69-specific.
- **The DTB peripherals sit at the same addresses** on both boxes (console, eMMC, SD, gmac/FEPHY,
  USB, HDMI, thermal, pwm3) — expected to carry over. Expected broken/wrong: **Wi-Fi/BT** (the DTB
  wires an AIC8800; here the R69 pwrseq's REG_ON on gpio3.10 likely just toggles the Seekwave's
  chipen — harmless, nothing binds), **LEDs** (H96 wiring unknown), **IR keymap** (R69 usercode).
  The aic8800 first-boot fixups run and find no chip — harmless; the IR + `rk630phy` DKMS builds are
  actively wanted here.

What to do: flash `images/…minimal-r69.img` (or rebuild via `build-image.sh`), keep `tio` attached,
power on, and read the serial trace against the trap table — DDR banner → mainline U-Boot banner →
`Starting kernel` → Armbian login on `ttyS0`. If it boots: **dump the eMMC first**, then recon. **Do
not run `armbian-install`** on this box — the R69 image would write the _R69's_ loaders to _this_
box's eMMC; eMMC anything waits until an H96-specific loader pair + DTB exist. If it doesn't boot,
the trace pinpoints the failing stage, and the maskrom door from the previous entry remains.

### 2026-08-06 — it boots: the R69 image comes up with a console and Ethernet

**The R69 image boots on the H96 Max on the first try** — console login works, and `end0` is
present. The R69's factory idbloader trained this box's DRAM, our u-boot + BL31 v1.21 took it from
there, and the R69 DTB is close enough to bring the core up. We're in — no ADB, no maskrom, no
Android cooperation needed.

Immediate next moves, in strict order (the backup outranks everything):

1. **Sanity + identity** on the console: `free -h` (does the full 2 GB arrive, vs the R69's 1.4
   GiB?), `lsblk` (expect SD = `mmcblk0` with the rootfs, eMMC = `mmcblk1`, 14.7 G with
   `boot0`/`boot1` siblings — verify before any `dd`), `ip -br addr` for the `end0` lease, and stash
   `dmesg` from this first boot.
2. **Back up the eMMC over Ethernet** — the SD may be too small to hold it, so pull from the Mac:
   `ssh root@<box-ip> 'dd if=/dev/mmcblk1 bs=4M' > h96-emmc-full.img` (~16 GB at 100 Mb/s ≈ 25 min),
   then verify the byte count against `blockdev --getsize64 /dev/mmcblk1` on the box.
3. **Carve + verify the factory idbloader**:
   `dd if=h96-emmc-full.img of=h96-factory_idbloader.bin bs=512 skip=64 count=4096` — `strings` must
   show the `huan.he … 25/02/26` v1.11 banner.
4. **Recon from the dump + the mounted Android partitions** (read-only): the stock DTB (carve the
   boot partition for the `d00dfeed` FDT magic, as done for the R69), and the Seekwave payload —
   firmware from the vendor partition's `etc/firmware` (`SWT6621S_*`), the vendor `.ko`s from
   `lib/modules` (`modinfo` on them names the driver version — the search key for a source drop).

### 2026-08-06 — desk research: the overused name, and a Seekwave driver already exists

**"H96 Max" is a branding umbrella, not a board.** The same name has shipped over RK3318, RK3328,
RK3528 (H96 Max M1/M2), RK3566, RK3588 (V58), Amlogic S905X3/X4, Allwinner H313/H618 — entirely
different silicon per suffix. And there **is** a distinct, current
"[H96 Max RK3518](https://androidpctv.com/h96-max-rk3518-box/)" model (2025): quad A53 @ 1.42 GHz,
Mali-450, 1/2 GB DDR3, 8/16 GB eMMC, **Wi-Fi 6 with internal antenna, BT 5.4**, 10/100 Ethernet, USB
2.0 + USB 3.0, remote with IR + microphone — matching our board line for line. So our unit is the
LEFFOT **H96 Max H313 is that same RK3518 board under its retail name** — the "H313" suffix is
branding noise, and only the SoC report is identity. No community Armbian port exists for it (the
RK3518 groundwork remains
[juliovendramini/rk3518_armbian](https://github.com/juliovendramini/rk3518_armbian), the R69's
method source).

**The Seekwave problem may already be solved.** The
[retro98boy/seekwave-swt6621s](https://github.com/retro98boy/seekwave-swt6621s) repo (active,
updated 2026-07) is the vendor "lite" BSP stack packaged for **DKMS**, three modules:

- `skw_sdio_lite` — the transport/boot layer (SDIO and USB variants);
- `swt6621s_wifi` — the cfg80211 WLAN driver;
- `skwbt` (`drivers/swtbt4l`) — the **Bluetooth** driver, shipping `sv6160lite.nvbin` — our exact
  chip id.

It targets the **KICKPI K3B** (RK3562 — the same Armbian rockchip **vendor 6.1 kernel family** our
image runs, which is exactly what a clean DKMS build needs), and Armbian has already merged its
firmware upstream: [armbian/firmware PR #134](https://github.com/armbian/firmware/pull/134) adds the
K3B set with board-suffixed names (`SWT6621S_DRAM_SDIO.<board>.bin` …) and a **generic-name fallback
matching exactly the filenames our stock Android loads** (`SWT6621S_DRAM_SDIO.bin`, `_IRAM_`,
`_NV_`, `SWT6621S_SEEKWAVE_R00001.bin`).

To verify when we get there: the repo carries no LICENSE file (check `MODULE_LICENSE` tags before
shipping); the default branch is named `kickpi-k3b-sdio-uart` — Wi-Fi over SDIO with BT possibly
over **UART** rather than the SDIO mux stock Android uses (whatever it is, a real `hci0` is the
goal); and whether it builds against our pinned `rk-6.1-rkr5.1` commit. Our own box's firmware from
the vendor partition stays preferable to the K3B's (calibration data is per-design).

### 2026-08-06 — repo decision: one repo, generic builder, per-board prefix

**No fork.** The two boards share the bulk of the repo — the same `u-boot.itb` (proven by the H96
boot), the payload/update mechanism, the kernel hooks (`kernel-prepare`, `dtb-persist`, the
`platform_install.sh` override), the `rk630phy` + IR DKMS drivers, console/power/LED/MAC-pin
plumbing. Only the DTB, the factory idbloader, the Wi-Fi/BT stack (AIC8800 vs Seekwave), and
identity/branding are per-board. A fork would duplicate the shared layer and let it drift — the
disease `payload.list` exists to prevent.

**Naming rule: the prefix is the board name, by default.** Every board's on-box artifacts (services,
DKMS packages, `/usr/local/share/<prefix>/`, the updater) carry that board's own prefix — `r69-` for
the R69, `h96-` for this box. That makes the deployed R69 fleet need **zero migration** (its prefix
was always the rule, not an exception), keeps names on a box self-describing, and the scripts stay
generic with the prefix as a `board.conf` value. Target shape:

```
build-image.sh <base.img> <board>          # reads boards/<board>/
boards/r69/                board.dtb · factory_idbloader.bin · board.conf · payload.list · stock/
boards/h96-max-rk3518/     (same layout)
firmware/                  shared payload + wifi-aic8800/ · wifi-swt6621s/ fragments
```

**Timing:** decided now, restructured later — first bring the H96 up dirty (parallel DTB + hacked
payload on the live box), and generalize once its real payload shape is known from recon. No
abstraction before the second data point is in hand.

### 2026-08-07 — reading `boot2.log`: whose idbloader actually ran (surprise: the eMMC's)

**`stock/h96max/armbian-first-boot-serial.log`** (captured as `boot2.log`) is the full serial
capture of the Armbian boot — DDR banner to login prompt. Healthy end to end, and it settles a
question we didn't know we had.

**The discovery: the SD's sector-64 idbloader never ran.** The DDR banner in this boot is
`huan.he … 25/02/26-10:00:31` — the **H96's own factory blob** (the R69 loader on the SD stamps
`25/09/03-10:05.55`), and the SPL banner (`2017.09 … #lxh, fwver v1.06`) is byte-identical to the
stock Android boot. The chain that actually ran:

1. **BootROM**: probes SPI NOR (none fitted — `unrecognized JEDEC id bytes: 00, 00, 00`), then boots
   the **eMMC's** idbloader — its TPL trains the DDR (786 MHz, `Size=2048MB`).
2. **The factory vendor SPL prefers SD**: `Trying to boot from MMC2` (that's the SD — the stock log
   shows the same attempt failing `no card present` and falling back to `MMC1`/eMMC). On our SD it
   finds no Android `misc` partition, falls back to a raw FIT at sector `0x4000` = 16384 — **our
   `u-boot.itb`** — verifies its sha256es and jumps in.
3. **Our chain from there**: BL31 v1.21 → mainline U-Boot 2026.04 (`SoC: RK3518A`, **`DRAM: 2 GiB`**
   — the full 2 GB reaches U-Boot, vs the R69's 1.5) → `boot.scr` → kernel → Armbian.

So "SD boots first" on these boxes is (at least here) a property of the **factory SPL's boot order,
not the BootROM's** — the BootROM went to eMMC first. Implications:

- The R69's DDR blob was never actually tested on this DRAM — the box trained on **its own** tuning.
  The golden rule was honored by accident. (Also a nuance to back-port to the R69 docs someday: what
  we attributed to the BootROM was likely its SPL too.)
- Armbian-from-SD currently **depends on the eMMC's factory SPL staying intact** — fine for now, and
  the eject-SD→Android story is unchanged (SPL falls back to eMMC). But eMMC migration later must
  write loaders proven to boot from the BootROM directly, and the SD image should carry this box's
  own idbloader — both already on the checklist.

**Healthy signals**: fsck clean; `serial-getty@ttyS0` up with the first-run **automatic root login
on serial** — the "output-only console" era is officially over; SD reads ~11.5 MiB/s in U-Boot; SSH
starts.

**Expected R69-payload noise on this board** (all harmless, all future generic-builder work):

- `r69-mac-pin` ran ~20 s: its `pin wlan0` waits 10 s for an interface that can't exist here (no
  AIC8800), then pins `end0` — with the **R69's** vendor OUI. Per-board interface list + OUI later.
- `r69-bt` "succeeds" trivially — wrong chip, and bluez isn't installed on the minimal image.
- `r69-firstboot` still building the IR + `rk630phy` DKMS modules at capture end — both wanted on
  this board.
- `serial-getty@ttyFIQ0` waits 90 s and times out (`Dependency failed`) — something orders a getty
  on a `ttyFIQ0` our DTB never creates (no fiq-debugger). Cosmetic; find who asks for it (likely
  Armbian's rk35xx `boot.cmd` console defaults) and drop it.
- Mainline U-Boot noise: `fs uses incompatible features: 00020000` (ext4 casefold — ignored, reads
  fine) and a failed `efi_mgr` bootflow before the script bootflow wins. Benign, same class as on
  the R69.

### 2026-08-07 — in over SSH: backup running, `stock/` split per board, first hardware recon

SSH access is up (`art@r69`, 192.168.1.216 — and `art` is in the `disk` group, so the raw eMMC reads
need no sudo at all). **The full eMMC backup is pulling over Ethernet at wire speed** (~12 MB/s)
into `backup/h96max/emmc-full.img`; the hardware boot partitions came first — `emmc-boot0/1.img`,
both **all zeros** (factory boots from user-area sector 64, like the R69). Incidentally the 16 GB
pull is the checklist's first Ethernet load test.

Meanwhile the repo's stock evidence went per-board: **`stock/` → `stock/r69/` + `stock/h96max/`**
(docs' references updated). `stock/h96max/` now holds the stock Android serial capture (`boot.log`,
moved from the repo root) plus a fresh hardware-identity harvest taken over SSH — see its
`README.md` for per-file provenance. The notable finds:

- **`MemTotal: 2015176 kB`** — the full 2 GB is real and usable under Armbian. ✔ checklist.
- **Ethernet PHY is the same RK630-class FEPHY** (`phy_id 0x00441400`) — and **`RK630 PHY` already
  holds it**: the R69 payload's DKMS built on first boot and did the live handover, unprompted. The
  R69's Ethernet recipe transfers wholesale.
- **cpufreq spans 408–2016 MHz** — the marketing "1.42 GHz" undersold it; currently clocking 2.016
  GHz on the ondemand governor, 48 °C at idle. (Stability under sustained load still on the
  checklist.)
- SoC serial readable (`6a97e688…`, matches the stock boot log) — mac-pin derived + pinned `end0`
  from it. ✔ the OTP/nvmem dependency.
- eMMC identity: `R1J96N`, manfid `0x13`, 30,777,344 sectors — same sector count as the R69's part,
  different vendor; the storage-caps re-derivation still stands.

Still Android-only and pending from the dump: the stock DTB (carve `boot`, p7) and the Seekwave
firmware + vendor `.ko`s (`lpunpack` the `super`, p13 — Android 14 dynamic partitions, a wrinkle the
R69's flat layout didn't have).

**Phase 1 closed the same day.** The dump completed in ~25 min at wire speed:
`backup/h96max/emmc-full.img`, **15,758,000,128 bytes = exactly 30,777,344 × 512** (matches sysfs),
GPT header verified. The **factory idbloader is carved** (`backup/h96max/factory_idbloader.bin`, 2
MB) and its banner matches the live boot captures byte-for-byte — the box's undo button and its
future sector-64 loader are both in hand. Ethernet vindicated along the way: the transfer held **92
Mbit/s with zero TX errors** — 100BASE-TX's practical ceiling (an earlier "half speed" reading was
measurement error) — with only a minor note to re-check RX drops (~0.3% of background chatter) under
a real inbound `iperf3`. Next: carve the stock DTB from `boot` (p7) and `lpunpack` the `super` (p13)
for the Seekwave firmware + vendor modules.

### 2026-08-07 — recon complete: stock DTB + the whole Seekwave payload, out of the dump

All offline, from `emmc-full.img` — no box access needed. Parsed the GPT in Python, carved `dtbo`
(p5), `boot` (p7), `super` (p13), and got everything `stock/h96max/` was still missing:

- **The stock DTB**: `boot` holds two identical FDT copies (`d00dfeed` scan → md5-equal);
  `stock/h96max/board.dtb` + decompiled `board.dts` (4641 lines, `rockchip,rk3518-evb1-ddr4-v10`).
  First reads: the Wi-Fi node is **`compatible = "seekwave,sv6160lite"`**, and `wireless-bluetooth`
  carries **`uart2m1_gpios` — BT rides UART2**, exactly like the R69's AIC8800 and matching the
  driver repo's `sdio-uart` branch name. A standard BlueZ path looks plausible after all.
- **The firmware**: `super` unpacked with `lpunpack` (all images plain ext4, no EROFS wrinkle) →
  `vendor:/etc/firmware` → `stock/h96max/firmware/`: the complete 10-file `SWT6621S_*` set — the 4
  files the stock boot actually loads, plus NV variants and the `.ini` calibration configs.
- **The vendor modules**: `vendor_dlkm:/lib/modules` → `stock/h96max/vendor-modules/`: `skw*.ko` +
  `swt6621s_wifi.ko` (+ `modules.{load,dep,alias,softdep}`). vermagic `6.1.118 … ARMv7` — 32-bit, so
  evidence only — but `version=1.0.0` and the module names match the **retro98boy DKMS exactly**:
  same driver lineage. `modules.load` shows stock ships **both** the full
  (`skw_sdio`+`skw_bootcoms`+`skw`) and **lite** (`skw_sdio_lite`+`swt6621s_wifi`) stacks and lets
  probing pick; the community DKMS builds the lite one.
- Small flag for the driver phase: the DTS names `seekwave_nv_name = "SEEKWAVE_NV_SWT6652.bin"` — a
  file that doesn't exist in the firmware dir; the driver evidently falls back to
  `SWT6621S_NV_SDIO.bin`. Also amusing: the vendor image carries drivers for half the TV-box Wi-Fi
  universe (aic8800, bcmdhd, rtl 8822cs/8852bs…) — BOM insurance; the DTB selects.

With this, `stock/h96max/` is as complete as the R69's evidence dir — richer in places (full serial
boot capture, firmware blobs, vendor modules). What remains Android-only (live gpio/pinmux/full
getprop) is covered well enough by the DTB + boot log. **Recon done; next phase: derive the H96 DTB
from the vendor rock-2f base** — console, storage caps from this DTS, gmac, the Seekwave SDIO node
with the real GPIOs, and the GPIO-vs-SDIO audit.

### 2026-08-07 — stock-vs-stock DTB diff: the definitive per-board delta list

Compared the two boxes' **factory** DTBs head-to-head (`stock/r69/board.dts` ↔
`stock/h96max/board.dts`) — same EVB1 vendor lineage, so after filtering ~230 phandle-renumbering
false positives (a structural comparator, not plain `diff`), what remains is the true hardware
delta. This is the work list for the H96 DTB derivation:

**Must change (vs the R69's Armbian DTB as the base):**

1. **Wi-Fi: replace the node model entirely.** H96 stock **disables** `wireless-wlan` (a stale
   `wifi_chip_type = "ap6275s"` leftover!) and `wireless-bluetooth`; the radio hangs off a dedicated
   **`/seekwcn_boot`** node instead: `compatible = "seekwave,sv6160lite"`, `dma_type = <1>`,
   `seekwave_nv_name`, **chip_en = gpio3.10, host_wake = gpio3.11, chip_wake = gpio3.12** (bank 0xa6
   = gpio@ffb10000; matches the boot-log parse 106/107/108). The factory `sdio_pwrseq` stays (reset
   = gpio3.10 active-low, 200 ms post-power-on). SDIO controller: factory runs
   `max-frequency = 200 MHz` (R69 base: 100) and drops `rockchip,use-v2-tuning`.
2. **Correction to the earlier entry: BT is on the SDIO mux, not UART2.** The `uart2m1-gpios`
   pinctrl exists but nothing enabled references it — stock BT runs through the Seekwave SDIO
   transport (`skw_ucom`/`BTREADY` in the boot log). Port plan: `skwbt` DKMS, no `hciattach`.
3. **SD card: the R69's UHS-strip must NOT be applied — this board has the 1.8 V switch.** Factory
   sdmmc carries full `sd-uhs-sdr12/25/50/104`, `rockchip,default-sample-phase = <90>`, and a real
   **`vccio_sd` `regulator-gpio`** (1.8 ↔ 3.3 V, states table, switch on gpio4.14) plus a
   gpio-switched `vcc_sd` (gpio4.1). Restore all of it — the R69 trap applies in reverse here (its
   DTB would needlessly cap this box's SD at HS50).
4. **IR: full keymap re-derivation.** Primary usercode **`0x4040`** (R69: `0xfb05`) and every
   `ir_key*` table differs. The receiver, driver, and the IRQ-28 sharing situation are unchanged
   (the PWM block regulators are still active) — the patched remotectl DKMS carries over; only the
   keymap is new.
5. **PWM housekeeping:** factory disables `pwm@ffa98000/10/30` (the R69 tree leaves them okay) —
   match factory.
6. **`sai@ffb80000` is enabled** in factory (disabled on the R69) — an audio interface; find what it
   feeds during the audio checklist item.

**Confirmed no-change (factory agrees with the R69 base):**

- **eMMC: identical caps** — `mmc-hs200-1_8v` + `max-frequency = 100 MHz` from the factory, minus
  the bogus enhanced-strobe prop. The R69's hard-won HS200 setting is this box's factory setting.
- **LEDs: same pins, recipe pre-applied** — blue ("work-green") gpio4.17 + red gpio4.11, **both
  active-low, with `retain-state-shutdown/suspended` already in the factory tree**. The R69's entire
  LED battle (polarity fix + retain-state) ships from the factory here.
- `adc-keys` (toothpick), thermal, USB, gmac0 (RMII, integrated FEPHY) — not in the delta; carry
  over as-is. H96 stock has no `gmac1` node and no hardwired `local-mac-address` (mac-pin covers
  it).
- Cosmetics/no-action: root compatible `rk3518` vs `rk3528a`, logo modes, per-die `mbist-vmin`, and
  the memory/serial-number nodes (live-DT artifacts of the R69's dump, not board deltas).

Open question flagged for derivation: the R69's Wi-Fi 32 kHz clock line (gpio3.19) has no
counterpart in `/seekwcn_boot` — verify whether the SWT6621S needs an external 32k at all.

### 2026-08-07 — `firmware/h96max/`: the stage-1 DTB, built on the R69's proven tree

**Base decision:** derive from the **R69's Armbian DTS**, not from vanilla-anything. The R69 tree
_is_ the Radxa vendor base plus every generic fix (console→`ttyS0`, fiq-debugger off, PCIe off, USB3
host, storage sanity) — and it **already boots this box** (boot2.log). Sanitizing the 4,600
Android-ism lines of the stock H96 DTS instead would re-derive all of that blind, with no serial
attached. The stock DTS serves as the **source of truth for values**, never as the base document.

**Staged for testability without serial:**

- **Stage 1** (built now, `firmware/h96max/board.dts` + `.dtb`) — only deltas that can't break the
  rootfs path: identity (`model = "H96 Max RK3518 TV box"`, `h96max,rk3518-tvbox` + kept
  `rockchip,rk3528a`), the **`seekwcn_boot`** node verbatim from factory (chip_en/host_wake/
  chip_wake = `&gpio3` 10/11/12 with factory flags), sdio1 at factory **200 MHz** minus
  `use-v2-tuning`, the AIC `wireless-wlan` node deleted, `wireless-bluetooth` **disabled** (BT is on
  the SDIO mux), and the full factory **9-table IR keymap** (primary usercode `0x4040`). Kept
  deliberately: `remote_support_psci = <1>` (factory says 0; we want wake-on-IR armed, proven with
  our BL31 on the R69) and the R69 sdio_pwrseq (it was already byte-identical to factory: gpio3.10
  active-low, 200 ms). LEDs/eMMC/USB/gmac untouched — factory agrees with the base.
- **Stage 2** (after stage 1 boots + Wi-Fi enumerates) — the SD **UHS restore**: `sd-uhs-*`,
  `default-sample-phase=90`, `vccio_sd` regulator-gpio (gpio4.14) + switched `vcc_sd` (gpio4.1).
  Deferred because it touches the **rootfs device**; isolating it means a hang would have exactly
  one suspect.

Compile: `dtc -@`, usual benign decompile warnings; verified in the **binary** dtb: seekwcn GPIOs
resolve to gpio3's phandle, usercode `0x4040`, 200 MHz, no `wlan-platdata`, BT node disabled.

**Test plan:** install as `/boot/dtb-*/rockchip/board-h96.dtb` + flip `fdtfile` in `armbianEnv.txt`,
reboot, expect SSH back with the new model string and — the stage-1 success criterion — the **SDIO
card enumerating** (`mmc: new … SDIO card`, driver-independent, exactly what stock printed).
Recovery if it doesn't come back: pull the SD, revert the one `fdtfile` line in `armbianEnv.txt` on
the Mac, reinsert — the R69 DTB is untouched on the card.

### 2026-08-07 — stage 1, the hunt: five stray-pin bugs, a dead end, and a pivot that fixed it all

The stage-1 DTB **booted but the Seekwave stayed silent** — no SDIO response at any clock, with
`chip_en` correct, the pwrseq firing, and `clk_32k` running. What followed was the deepest debug of
this port so far, worth recording move by move:

**Round 1 — static hunts, five real bugs, each a GPIO-audit classic** (all found by structural
DTB-vs-DTB comparison and live-state reads, all fixed, none sufficient):

1. **The 32 kHz LPO on the wrong ball, twice over.** The R69 tree muxes `wifi_32k` as gpio3.19 func
   1; a first "fix" moved it to func 3 (matching a `clkm0_32k_out` definition) — but the pin factory
   actually references is **gpio1.19 func 1 = `clkm1_32k_out`**. A grep `-B` context had pointed at
   the wrong of two 32k pin definitions.
2. **`vcc_wifibt` doesn't exist on this board** — the R69 node drives gpio4.4 as a Wi-Fi power
   enable; the H96 powers the module from always-on `vcc_3v3_s3`. Stray drive, removed.
3. **The rock-2f `vccio_sd` regulator drives gpio1.17 high** — two pins from the 32k line, not the
   H96's SD-voltage switch (that's gpio4.14). Stray drive, removed.
4. **`uart2` muxed as `uart2m0` = gpio3.0/3.1/3.3** — module-adjacent pins, actively written by the
   leftover `r69-bt` hciattach. Factory muxes `uart2m1` (gpio1.8/9/11). Switched.
5. **USB host power on the wrong pin** — ours enabled gpio0.1; the H96's `vcc5v0_host` switch is
   gpio4.13 (found in the same sweep; USB-relevant, not Wi-Fi).

**Round 2 — the isolation test that broke the stalemate.** Booting the **factory DTB verbatim**
under our kernel + u-boot enumerated the chip instantly (`SDIO_ID 1FFE:6621`, SDR104/198 MHz) —
proving the environment innocent and our derived tree still wrong somewhere beyond the diffs. Live
A/B state captures (clk_summary, pinmux, gpio, regulators) between the working factory boot and ours
showed the remaining deltas were **a dozen subsystems deep**: audio cards (`bt-sound`, an always-on
6.144 MHz `sai` mclk), i2c topology, LED/OPP/DMC tables for the different die…

**The pivot — and the method lesson of this port:** _"edit the vendor DTB" means the board's own
vendor DTB._ For the R69, the rock-2f tree happened to be near-identical to its board; for the H96
it diverges in a dozen subsystems, and dragging it into factory shape was a war of attrition.
**Stage-1 v2 = the factory H96 tree + exactly four grafts**: `uart0` enabled as the `ttyS0` console
(the R69 recipe), `fiq-debugger` disabled, H96 identity strings, and `remote_support_psci = <1>` for
wake-on-IR. Factory `dwc3` was already host-mode with the full quirk set — the USB graft came free.

**Result — stage 1 and stage 2 both done in one stroke:**

- **Wi-Fi SDIO enumerates: `1FFE:6621` at SDR104 / 198 MHz / 1.8 V** — driver-ready.
- **SD rootfs runs UHS: SDR104 @ 148.5 MHz** — the `vccio_sd` 1.8 V switch works; the planned "stage
  2" UHS restore became moot (vs HS50 under the R69 tree — a real rootfs speed upgrade).
- eMMC at HS200/100 MHz (the proven cap), RAM 1.9 Gi, `serial-getty@ttyS0` active, only
  stock-identical benign errors in dmesg.
- Bonus corrections by construction: factory-correct rk3518 OPP/DMC voltage tables (the rock-2f
  rk3528a tables undervolt this die and its DMC opps overclock this LPDDR3), LED wiring, IR keymap,
  USB host power pin.

Back-port note for the R69: its `wifi_32k` func-1 mux deserves a second look (probably a silent
no-op the AIC never needed), and the five-bug list above is the GPIO-audit cautionary tale in its
most concentrated form. The rock-2f-based v1 attempt is preserved in the session scratch only; its
value — the bugs — lives here. **Next: the Seekwave DKMS build on the box.**

### 2026-08-07 — the Seekwave driver: `wlan0` scanning and `hci0` registered, same evening

With the chip enumerated, the driver phase collapsed into an hour. The box has no internet, so:
cloned [retro98boy/seekwave-swt6621s](https://github.com/retro98boy/seekwave-swt6621s) on the Mac
(licensing checked first: **GPLv2 across all modules**, Seekwave copyright headers intact —
shippable as DKMS like the IR/PHY drivers), pushed it over SSH, and built with the `dkms.conf` flags
against the shipped `linux-headers-6.1.115-vendor-rk35xx`: **all three modules compiled clean on the
first attempt** (`skw_sdio_lite`, `swt6621s_wifi`, `skwbt`).

Firmware: the 10-file `SWT6621S_*` set from this box's own vendor partition into `/lib/firmware`,
plus the repo's `sv6160lite.nvbin` for BT. A nice discovery: the driver requests board-suffixed
firmware first, keyed off the DTB root compatible —
`SWT6621S_SEEKWAVE_R00001.h96max,rk3518-tvbox.bin`, then falls back to the generic name. Our
identity string became the per-board firmware namespace for free.

**Results on `insmod`:**

- `skw_sdio_lite` + `swt6621s_wifi`: chip firmware downloads, `WIFIREADY`, calibration loads, `phy0`
  registers, **`wlan0` scans 32 networks** — the radio is fully alive.
- `skwbt`: **`hci0` registers** over the SDIO transport — with one flag: the CP fires
  `BSPASSERT:hci_tl.c-386` on BT service start and the driver reports a hardware-error recovery
  before `hci0` appears. BT needs a debug pass (NV variant — the `_SHARE`/`_ALONE` split looks
  antenna-config-related — and the start sequence) plus `bluez` before `bluetoothctl` can prove it
  end-to-end.

Still open for this phase: `wlan0` **association** (needs Wi-Fi credentials — deferred), then
packaging everything as the `h96-` DKMS + payload so it builds offline on first boot like the R69's
drivers.

### 2026-08-07 — Bluetooth: a btmon trace, an advertised-but-broken opcode, and newer firmware

Two ghosts and one real bug, all now understood:

**Ghost:** a phantom `hci0 (UART)` kept appearing — the R69 payload's `r69-bt` service
`hciattach`-ing `ttyS2` at every boot. `systemctl disable` didn't stop it because the R69 image
enables its oneshots via a `multi-user.target.d` **`Wants=` drop-in, which `disable` does not
override** — it needs `mask` (or removing the unit). Removed on this box; payload lesson recorded:
per-board service sets, and the drop-in must be per-board too.

**The real bug, caught by `btmon`:** the Seekwave answers ~80 HCI init commands perfectly — a full
BT 5.3 controller (name `SEEKWAVETECH`, LE 2M/Coded PHY, ISO, extended advertising) — then dies at
exactly **`Read Local Supported Codec Capabilities (0x100e)` → `Hardware Error`**: the chip firmware
**asserts (`BSPASSERT:hci_tl.c-386`) on an opcode its own command bitmap advertises**. Classic
advertised-but-broken firmware defect; the kernel is blameless.

**The fix — newer chip firmware, not driver hacks:** swapped in the **KICKPI K3B build of the
chip-code images** (`SWT6621S_DRAM_SDIO/IRAM` from `armbian/firmware`'s `seekwave/` dir — merged
upstream), keeping **this box's own NV + RF calibration**. Result: no assert, BT service boots
(`BTREADY`), and the **nvbin download path activates** (it never ran on the old firmware) — with the
board-suffixed lookup tried first (`sv6160lite.h96max,rk3518-tvbox.nvbin`), chip version `0x5302`
confirmed, controller **UP RUNNING**, `btmgmt find` returning **181 device-found events**. Wi-Fi
re-verified on the new firmware: 31-network scan.

Packaging decision recorded: ship the K3B `DRAM`/`IRAM` as the generic chip-code, this box's
`NV_SDIO` + `SEEKWAVE_R00001` as the board calibration. Remaining BT items: pair the bundled remote
(physical test), pin the BD address per-unit (`bd_addr` param — the BT analog of mac-pin), and the
optional voice path.

### 2026-08-07 — smoke-test sweep: five ticks and one genuine catch

Quick unattended pass over the remaining remotely-testable items (smoke depth, not soaks): RAM
verified-pattern stress **pass**; CPU stress pass with thermal 43 → 54 °C; Ethernet RX smoke at **87
Mbit/s goodput** (both directions now wire-speed); `end0` MAC identical across three boots; NTP +
`fake-hwclock` fine; `linux-u-boot-*` confirmed apt-held.

Two truths surfaced:

- **CPU spec honesty**: factory OPPs are 1.2/1.416 GHz. The 2.016 GHz this box "ran at" under the
  rock-2f DTB was that tree's `rk3528a` table silently **overclocking** the die — one more entry in
  the wrong-base hazard list.
- **GPU regression found**: `lima` doesn't bind against the factory GPU node (vendor Mali clock
  names/`clocks`) — `get bus clk failed`. Needs a rock-2f-style gpu-node graft (DTB graft #5).
  Headless use unaffected.

### 2026-08-07 — Wi-Fi end-to-end: Wi-Fi 6 at 173 Mbit/s, self-assembling after reboot

NetworkManager installed **scoped to wlan0 only** (`unmanaged-devices=*,except:interface-name:wlan0`
— `end0`/SSH stays on networkd), modules autoloading via `modules-load.d`. Credentials entered by
hand on the box (`nmcli --ask` — nothing in logs). Results:

- Association immediate; link negotiates **Wi-Fi 6** (HE, 5 GHz, 540 Mbit/s PHY, signal 100).
- Throughput smoke through SSH: **173 Mbit/s down / 76 Mbit/s up**; ping 3.6 ms.
- **Warm reboot: everything self-assembles** — modules autoload, NM reconnects, and `hci0` (the
  Seekwave, now the only controller) registers. Zero manual steps.
- `r69-mac-pin` picked up `wlan0` on the autoload boot and pinned the cpuid-derived MAC — per-unit
  stable Wi-Fi lease from here on (OUI policy per board is a payload-phase decision).

Radio scorecard: **Wi-Fi associated and fast, Bluetooth scanning** — the "hard part" of this port is
functionally done. What remains is packaging, the hands-on test batch, and the eMMC decisions.

### 2026-08-07 — is MAC pinning even needed here? Mostly no

Challenged the inherited R69 assumption; verified with `ethtool -P`:

- **Wi-Fi: no pin needed** — the Seekwave's permanent MAC (`fe:fd:fc:99:08:5f`) is chip-derived and
  stable across boots _and_ reflashes. The R69's pin exists because the AIC8800 randomizes every
  boot while claiming permanence — a bug this chip doesn't have.
- **BT: no pin needed** — BD addr (permanent+1) equally stable, chip-derived.
- **Ethernet: no pin needed for stability** — systemd's persistent policy yields a stable machine-id
  MAC. cpuid-pinning's only real value is **reflash survival** (machine-id regenerates with a fresh
  image; the SoC serial doesn't), which matters iff you rely on router DHCP reservations across
  reflashes.

Payload decision: **drop wlan0 + BT pinning for the H96; keep at most a one-line `end0` pin** for
reflash-stable reservations. A true per-board difference — the R69 keeps its Wi-Fi pin out of
necessity.

### 2026-08-07 — pinning removed for good: two-reboot observation + OUI registry check

Removed `r69-mac-pin` from the box (unit + `Wants=` drop-in entry) and observed across **two
reboots** — all three addresses identical both times, with the kernel flagging eth and Wi-Fi as
`addr_assign_type 0` (permanent):

| Interface | Address             | Source                                                     |
| --------- | ------------------- | ---------------------------------------------------------- |
| `end0`    | `86:33:37:fc:84:74` | u-boot derives it from the SoC serial — reflash-stable too |
| `wlan0`   | `fe:fd:fc:99:08:5f` | chip-fused (Seekwave efuse)                                |
| BT        | `FE:FD:FC:xx:xx:xx` | chip-fused (Wi-Fi + 1)                                     |

Registry check ([maclookup.app](https://maclookup.app/) API): none of the prefixes are
IEEE-registered — `FE:FD:FC` and `86:33:37` carry the locally-administered bit by construction (the
API flags them `isRand`), which is fine: stable, unique per box, collision-free with real vendors.
The punchline: **the R69 payload's "vendor OUIs" aren't registered either** — `C4:2A:FE` (the stock
Android hardcode it inherited) and `88:00:33` (the AIC's prefix) are both absent from the registry.
Nobody in this ecosystem uses real OUIs.

**Final decision: the H96 payload ships no MAC pinning at all.** u-boot's cpuid-derived eth MAC
already survives reflashes, and the radio addresses are silicon-fused.

### 2026-08-07 — the R69-workaround audit: what the H96 payload gets to drop

Full inventory of R69 "fuckery" vs H96 reality — the payload design in one table.

**Dead on the H96 (drop entirely):**

| R69 workaround                                                                                    | Why it's unnecessary here                                                                        |
| ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| The whole AIC8800 dance (apt-remove usb-dkms war, firmware symlink farm, blacklist, modules-load) | different chip; the Seekwave driver even solves firmware naming properly (board-suffix fallback) |
| `r69-bt` hciattach + ttyS2-getty masking                                                          | BT is SDIO-native via `skwbt` — no UART, no getty war                                            |
| `r69-mac-pin` (whole service)                                                                     | all three MACs silicon/cpuid-stable, reflash-proof (verified, 2 reboots)                         |
| SD UHS strip                                                                                      | actively wrong here — board has the 1.8 V switch, UHS kept                                       |
| eMMC HS200 cap as a fix                                                                           | factory tree already ships exactly that cap                                                      |
| PCIe disable                                                                                      | factory tree has no PCIe node at all                                                             |
| gmac0 enable                                                                                      | factory-enabled                                                                                  |
| USB3 dwc3 host-mode surgery                                                                       | factory already host-mode with the full quirk set                                                |
| Wi-Fi DTB bring-up (sdio node, pwrseq, platdata, 32k, GPIO audit)                                 | factory-correct by construction                                                                  |
| LED polarity + retain-state DTB battle                                                            | factory ships the R69's hard-won ending pre-applied                                              |
| fake-RAM investigation                                                                            | no fake — the 2 GB is real                                                                       |
| **the rock-2f DTB base itself**                                                                   | the meta-workaround; replaced by the factory tree                                                |

**Still needed (same disease, verified where possible):**

- **IR remotectl patched DKMS** — the IRQ-28 `Flags mismatch` probe failure reproduces on the H96
  (seen in today's dmesg, built-in fails `-16`, our DKMS binds after) — only the keymap differs
- **rk630-phy DKMS** — same integrated FEPHY + OTP calibration (bound and working here)
- **u-boot apt-hold**, **`platform_install.sh` override** (with the H96 loader pair),
  **`00-kernel-prepare`** and **dtb-persist** postinst hooks — board-independent hazards
- Console→`ttyS0` conversion, identity/boardname hook, bluez `AutoEnable`
- The core method: factory idbloader @64 + our `u-boot.itb` @16384

**Changed shape:** LED hooks survive but rename (`work-green`/`work-red`); power-key/suspend
drop-ins pending the wake-path investigation (BT-first remote → WoL is a candidate primary wake);
new H96-only pieces: Seekwave DKMS + firmware payload, NM-wifi-only config, and the pending GPU node
graft.

Net effect: the H96 payload is **dramatically smaller** than the R69's — most of the R69's hard-won
machinery existed to fight problems this board's factory tree and saner Wi-Fi chip simply don't
have.

### 2026-08-07 — confidence-gap session: hooks exercised, a landmine defused, Wi-Fi vindicated

Remote-reachable gaps closed in one pass:

- **Landmine found and defused**: the box's `dtb-persist` master copy was still the **R69 DTB** — a
  kernel update would have silently clobbered `board-h96.dtb`. Master replaced, then the hook
  **exercised for real** (re-install → byte-identical md5). `00-kernel-prepare` also runs clean.
  Both hooks: inherited-confidence → tested-on-H96.
- **CPU sustained load**: 5-minute all-core + VM stress — zero throttling (1.416 GHz held), peak 57
  °C. Passive cooling is comfortable.
- **Wi-Fi reliability, properly root-caused**: idle pings from the box showed 16–35% "loss" — but
  inbound pings showed 0%, TCP held 175 Mbit/s, and NM logged zero disconnects. The cause is the
  **bring-up rig's dual-homing** (end0 + wlan0 on one subnet → ARP flux + rp_filter drops), not the
  radio: with `end0` downed (self-reverting experiment), **120/120 pings, 0% loss, 6 ms avg** over
  pure Wi-Fi. Deployment note: single-homed boxes never see this; dual-homed setups need
  `arp_ignore`/`arp_filter` or split subnets. Secondary note: NM powersave adds ~80–300 ms inbound
  wake latency — a payload decision (off for server duty vs on for power).
- **WoL capability confirmed**: `end0` supports `ug` (magic packet included), currently disarmed —
  the wake experiment itself needs a human near the power plug.
- **BT mgmt path**: controller powered and manageable (full settings incl. LE, secure-conn, CIS);
  pairing still needs the physical remote.

### 2026-08-07 — the restructure: `firmware/{common,r69,h96}` + one parameterized builder

The repo grew its second board properly:

- **`firmware/common/`** — byte-shared: `u-boot.itb`, the IR + RK630-PHY DKMS dirs and setup scripts
  (r69-named packages kept intact — both boards run them today), `fetch-dkms-src.sh`, the
  kernel-prepare hook, the power drop-ins.
- **`firmware/r69/`** — everything R69, content intact (only `payload.list` src paths remapped);
  `board.conf` extracted (vars + two hooks) reproducing the old build behavior exactly.
- **`firmware/h96max/`** — the new payload, dramatically smaller per the audit: `h96-firstboot`
  (u-boot hold + three DKMS builds, no AIC dance, no mac-pin, no BT attach),
  `seekwave-swt6621s-setup` + pinned-source fetch (`b1b15016`), the five-file firmware set with a
  provenance README (K3B chip code + this box's calibration), module autoload, NM-wifi-only conf,
  renamed LED hooks, `h96-{dtb-persist,platform-install,boardname,motd}`.
- **`build-image.sh` is now generic**: `build-image.sh <base> [board] [out]`, board specifics
  sourced from `firmware/<board>/board.conf` (r69 stays the default — old invocations unchanged).
  `r69-update`/`build-uboot.sh` re-pathed; all scripts `bash -n` clean; both payload manifests
  verified complete; the Seekwave fetch tested live.
- Doc move: `HOW-IT-WAS-DONE.md` → **`docs/r69/worklog.md`** (references updated repo-wide).

Next: build the H96 image from a clean base and reflash — the from-zero integration test.

### 2026-08-07 — BT needs nothing: no start script, no MOTD, no config

Challenged the inherited assumption that BT needs boot-time help. Verified on the box: bluez 5.82
with a **completely stock `main.conf`** powers `hci0` automatically (`AutoEnable=true` has been the
bluez default since 5.65), and `skwbt` registers the controller at module load — no attach, no
rfkill, no config. The R69's `r69-bt` machinery existed for a UART chip behind a stolen console;
none of that maps here. Dropped from the H96 payload: the bluez block in `h96-firstboot` and the
`h96-motd-bluetooth` hint (a "apt install bluez" line in the README replaces it). The payload
shrinks again.

### 2026-08-07 — near-twin scripts: kept per-board, narratives trimmed

`led-shutdown`, `led-sleep`, `dtb-persist`, `platform-install` exist for both boards differing in
one real detail each (LED sysfs names; the `/usr/local/share/<board>/` path). Decision: **keep them
per-board** rather than absorbing the differences behind self-skipping writes and globs — explicit
beats clever for four ten-line files — but strip the narrative comments down to one-line whys (the
stories live in `docs/`, not in scripts). Applied to both boards' copies.

### 2026-08-07 — naming settles: `rk35xx-` for the mechanism, boards ship data

The insight that ended the naming debate: **scripts fork on kernel-family boundaries, not board
boundaries** — a new rk35xx box should cost a DTB + idbloader, nothing else. Implemented:

- `common/` mechanism is now family-named: `rk35xx-firstboot` (**data-driven** — holds u-boot, then
  builds _every_ staged `/usr/src/*/dkms.conf`, so boards choose drivers by what their payload
  stages, and already-installed packages like Armbian's v4l2loopback are skipped),
  `rk35xx-{dtb-persist,platform-install,boardname,led-shutdown,led-sleep,kernel-prepare}` + the
  power drop-ins. Identity became data: `/usr/local/share/rk35xx/` holds `board-name`, `board.dtb`,
  and the loader pair.
- The H96 DTB got one more graft: LED node names normalized to `power`/`standby`, so
  `/sys/class/leds` means the same thing family-wide and the LED hooks are genuinely shared.
- The H96 payload is now almost pure data: firmware blobs, autoload list, NM conf, DKMS build files,
  board-name — plus family-script references. Its per-chip setup script dissolved into the generic
  firstboot loop.
- R69: **destinations untouched** (deployed boxes unaffected); its manifest now sources the
  family-named common files where content is identical (LED hooks, kernel-prepare, power confs).

### 2026-08-08 — eMMC write path: 3 GiB CRC-verified, then the bytes put back

The user green-lit surgical eMMC testing. Method: the free 2 GiB tail of `userdata` (not actually
zero — f2fs scatters metadata — so the plan upgraded to **restore-from-backup** afterward), fio with
direct I/O and CRC32C verification. Results: sequential **read 91.6 MB/s** (the HS200/100 MHz
ceiling in practice), sequential **write 45–48 MB/s sustained**, random 4K **3.4k/4.0k IOPS**
read/write, and — the number that matters after the R69's HS400ES saga — **3 GiB written across two
passes with zero verify errors**. The region was then restored from `emmc-full.img` over SSH and
md5-verified at three windows including the device tail. Net effect on Android: none. Checklist:
eMMC writes ✔, capacity honesty ✔ (point-test grade).

### 2026-08-08 — SD vs eMMC benchmark: the migration question answered with numbers

Same fio battery as the eMMC session, file-based on the SD rootfs (Samsung `JC1S5` 64 GB at SDR104).
Side by side:

| Metric           | SD (SDR104)  | eMMC (HS200)   | eMMC advantage |
| ---------------- | ------------ | -------------- | -------------- |
| Sequential read  | 70.3 MB/s    | 91.6 MB/s      | +30%           |
| Sequential write | 30.2 MB/s    | 45–48 MB/s     | +55%           |
| Random 4K read   | 3,666 IOPS   | 3,373 IOPS     | wash           |
| Random 4K write  | **623 IOPS** | **3,983 IOPS** | **6.4×**       |

(Methodology skew: SD measured through an ext4 file, eMMC on the raw partition — irrelevant at the
size of the 4K-write gap.) The R69 doc's rule was "migrate only if the eMMC actually beats _your_
SD" — here it does, exactly where a root filesystem lives (apt, journals, databases are random-write
workloads). **Verdict: this box is worth migrating to eMMC** whenever the trade (losing on-device
back-to-stock; the off-device backup covers restore) is acceptable — and the write path +
`armbian-install` override are already proven/shipped.

### 2026-08-08 — catch-up: items that had landed outside the worklog

- **GPU, one level deeper**: headless EGL contexts create on real hardware — `eglinfo` reports
  `renderer: Mali450` on the GBM and Surfaceless platforms (no llvmpipe fallback). Drawn frames
  still pending the HDMI session.
- **`r69-update`/`r69-deploy` audited against the restructure**: functionally unaffected (all
  destinations unchanged, the script travels with the layout). One self-healing edge: an old on-box
  script running `--pull` aborts cleanly at its manifest check, and the already-refreshed clone
  succeeds on rerun. Fixed along the way: a stale error-message path, and `r69-deploy`'s tar
  shipping `uboot-build/` + `backup*/` (now excluded).
- **Doc moves**: `firmware/*/DTB.md` → `docs/r69/dtb.md` + `docs/h96max/dtb.md`; references updated.
- **DTB policy**: cosmetic edits reverted (factory `model` string restored) and the rule codified in
  `docs/h96max/dtb.md` — every DTB edit must have a functional consumer. Display identity lives in
  the payload (`board-name`), the only identity edit in the DTB is the `compatible` prepend that
  keys Seekwave's board-specific firmware lookup.
- **Naming settled**: board name **H96 Max** (LEFFOT) in all configs; the confusing "H313" retail
  suffix lives in docs only.

Repo-rename readiness: GitHub renames redirect old URLs, so deployed `r69-update --pull` survives a
rename; to end the redirect dependency, the updater now re-points its clone's origin at `REPO_URL`
before pulling — after a rename (+ `REPO_URL` bump in the same commit), boxes converge onto the new
URL within two update runs. The old repo name must never be reused.

### 2026-08-08 — rename-readiness executed: redirects verified, sources debranded

The four-point plan: **(1)** git redirect behavior confirmed empirically — `ls-remote`/`clone`/
`pull` all follow GitHub rename redirects (tested on `docker/fig` and
`rust-analyzer/rust-analyzer`), so deployed updaters survive a rename; **(2)** the re-point-origin
one-liner documented in `docs/r69/worklog.md` (with the one-time layout-abort note); **(3)** `r69-`
branding removed from repo _sources_ — `firmware/r69/` files renamed (`firstboot`, `bt`, `mac-pin`,
…), `ir/r69.patch` → `ir/shared-irq.patch`, comment scrubs in the family files — while the manifest
keeps every _destination_ name identical, so images built by the previous and new repo versions are
byte-equivalent; the surviving `-r69` strings are the on-box/DKMS contract (package names, service
dests, `/usr/local/share/r69/`), which byte-identity requires; **(4)** no quick-fix link in the
primary README — the redirect makes it unnecessary.

### 2026-08-08 — the last r69 leaves the H96: neutral DKMS sources, legacy names generated on the fly

The final naming requirement: **an installed H96 must contain no `r69` in any service, package, or
driver name** — while the R69 image keeps every legacy name for its deployed fleet. Done by
inverting the source of truth:

- `common/ir/*` and `common/ethphy/*` are now **neutral** (`rockchip-pwm-remotectl-rk35xx`,
  `rk630-phy-rk35xx`, driver `remotectl-pwm-rk35xx`, patch renamed `shared-irq.patch`); the H96
  payload stages them under rk35xx names, plus a family `modules-load.d/rk35xx.conf` (IR + PHY
  autoload; the R69-style live PHY handover is a first-boot nicety gap, noted).
- The **R69 build generates its legacy names on the fly** — `board_stage_dkms` and `r69-update` both
  sed the fetched driver + build files (`s/rk35xx/r69/g`, driver-name included) into the historical
  `-r69` identities. **Byte-identity proven**: all five generated files diff clean against the
  pre-change originals from git HEAD, so old-repo and new-repo R69 images are equivalent.
- Verified: `grep -c r69 firmware/h96max/payload.list` → **0**. (The live test box still carries
  hand-installed r69-named DKMS from bring-up — the clean reflash erases that.)

Decision, deferred: the repo will be renamed **`rk35xx-tvbox-armbian`** (one-word "tvbox", matching
the DT compatibles). All rename-day prep is in place; execution parked.

Dropped from the payload on second look: `nm-wifi-only.conf`. The image ships no NetworkManager, so
a config for it is opinion, not board data — the wired-stays-networkd / Wi-Fi-via-NM convention (and
the dual-manager footgun it guarded) moves to documentation. For the record, the conf that worked on
the test box: `[keyfile] unmanaged-devices=*,except:interface-name:wlan0` in
`/etc/NetworkManager/conf.d/`, then `sudo nmcli --ask device wifi connect "<SSID>"`.

Correction (2026-08-08): the source-filename debranding inside `firmware/r69/` overshot the request
and is reverted — the principle is **repo filenames mirror the names installed on disk**.
`firmware/r69/` files carry their `r69-` prefixes again (incl. the full
`rockchip-pwm-remotectl-r69-setup` / `rk630-phy-r69-setup` names, now board-local); abstraction
(`rk35xx-`, neutral DKMS sources, on-the-fly legacy generation) applies to `common/` and new boards
only.

### 2026-08-08 — correction: "output-only console" was probably our wiring, not their software

Serial input has never worked on this box — but crucially **not even under Armbian**, where a
`serial-getty` on `ttyS0` was provably listening, and the U-Boot `Hit any key` countdown in our own
capture ran to zero. Input dying identically across three software layers (BootROM-era U-Boot,
Armbian getty, stock Android) points at the **physical RX path**, not a missing Android console
service — the earlier "Android 14 build without a console service" claim is downgraded to
unverified. Prime suspects: test-hook contact on the small plated holes, or the classic TV-box
unpopulated series resistor in the RX path (console talks, you can't talk back).

Diagnosis plan for the next serial session: adapter TX↔RX loopback first; measure both pads vs GND
at idle (UART lines idle **high** ~3.3 V — TX solid; an RX pad at ~0 V/floating indicates a missing
pull/DNP resistor or wrong pad); with the adapter connected its idle TX should drive the RX pad to
3.3 V; and the login-free input test is interrupting the U-Boot autoboot countdown.

### 2026-08-08 — serial resolved: it was the wiring — both directions work

A recheck of the pins settled the serial-input mystery: **the console works in both directions.**
The whole "output-only console" narrative — including the "Android 14 without a console service"
claim — traced back to a wiring/contact issue on the rig, exactly as the diagnosis entry suspected.
Consequences:

- The `ttyS0` Armbian console is fully usable (login incl.) — checklist ticked.
- U-Boot console access (autoboot interrupt) is now available for future boot-level debugging.
- Reopened historical question, optional: stock Android might have offered a root/fiq shell all
  along — testable any time by ejecting the SD (the eMMC Android is intact) if the curiosity ever
  itches. The port no longer needs it.

### 2026-08-08 — toothpick button: works, first hands-on item ticked

`evtest` on the `adc-keys` device (factory node, identical to the R69's — SARADC ch1) captured 10
clean `KEY_VOLUMEUP` press/release pairs. Same story as the R69: nothing in Armbian consumes
`KEY_VOLUMEUP` headless, so it's a **free remappable button** (rebind `linux,code` in the DTB or
handle `event*` in userspace) — and, independently at the firmware level, the BootROM reads it at
power-on for maskrom/recovery.

### 2026-08-08 — bundled remote: full keymap over IR, no pairing — and its power button wakes the box

Stock Android insists the remote "pairs over Bluetooth", so the plan treated it as BT-first. Testing
said otherwise: with the patched `remotectl` DKMS bound (`/dev/input/event8`, the `ffa90030.pwm`
device), **every button on the remote decodes over plain IR, unpaired** — the factory DTB's usercode
table (`0xfb04`) covers the whole layout. BT pairing drops from "primary input, must-do" to an
optional voice-mic-only item.

The full keymap, captured via `evtest` (README-ready):

| Button            | Keycode                                          |
| ----------------- | ------------------------------------------------ |
| Power             | `KEY_POWER`                                      |
| Hamburger (menu)  | `KEY_MENU`                                       |
| Voice (mic)       | `KEY_F14`                                        |
| Cog (settings)    | `KEY_F13`                                        |
| D-pad             | `KEY_UP` / `KEY_DOWN` / `KEY_LEFT` / `KEY_RIGHT` |
| OK (d-pad center) | `KEY_REPLY`                                      |
| Back              | `KEY_BACK`                                       |
| Home              | `KEY_HOME`                                       |
| Backspace         | `KEY_BACKSPACE`                                  |
| Volume +/−        | `KEY_VOLUMEUP` / `KEY_VOLUMEDOWN`                |
| Mute              | `KEY_MUTE`                                       |
| P +/− (channel)   | `KEY_CHANNELUP` / `KEY_CHANNELDOWN`              |
| YT / NF / PV / GP | `KEY_F6` / `KEY_F7` / `KEY_F8` / `KEY_F9`        |
| Mouse             | `KEY_TEXT`                                       |

**Power button pressed → the box powers off**, and the serial trace settles the whole power model in
one shot. The path is exactly the shipped design: logind's `HandlePowerKey=poweroff` (the
`zz-rk35xx-powerkey.conf` default) runs a clean shutdown, then BL31 prints `virtual poweroff` with
the GPIO interrupt-enable masks and `IRQ_EN: 86` — the textbook no-PMIC "off", byte-for-byte the
R69's behavior: the SoC parks in ATF with wake sources armed, "off" still sips power, unplug is the
only true off. The trace looked alarming but is healthy.

**Pressed again, the power button boots the box back up.** Wake trace: `pmu_int_st: 00000001`,
`irq_st: 64-00400000`, `pwm_key: f708fb04` — key `0xf7` under usercode `0xfb04`, i.e. exactly the
power scancode from the factory IR table. That closes the loop on the `remote_support_psci = <1>`
DTB graft (factory shipped 0): ATF-armed IR wake works end to end — off → remote press → full cold
boot (~10–15 s).

One blemish in the shutdown log: `r69-led failed with exit status 2`. Stale mid-bring-up state on
the test box, not a recipe bug — the hand-installed shutdown hook writes the renamed
`power`/`standby` LEDs, but the box was still running a DTB from before the LED-rename graft (LEDs
named `work-green`/`work-red`), so both redirections miss and the shell's redirection-failure status
(2) becomes the hook's exit code. The clean H96 image build + reflash erases it. Hardening
candidate, noted but not applied: end the LED hooks with `exit 0` so absent LED names can never fail
a shutdown/sleep unit.

Still open on the power checklist: suspend-to-RAM (deep `mem`) with IR/WoL resume, and the R69's
double-fire trap — verify the wake press doesn't also reach logind as `KEY_POWER` once the system is
up (a cold boot outlives the press, so the risk is really about suspend resume).

### 2026-08-08 — LEDs hands-on: power = blue, standby = red; full power-cycle choreography verified

Prep first: the test box was still booting an **intermediate hand-migration DTB** — `fdtfile`
pointed at `rockchip/board-h96.dtb` (an Aug 7 build predating the LED rename, LEDs still
`work-green`/`work-red`), which is also why the earlier poweroff logged
`r69-led failed with exit status 2`. Synced the final `firmware/h96max/board.dtb` everywhere it
matters (`/boot`'s `board.dtb`, the stale `board-h96.dtb`, the dtb-persist master), aligned
`fdtfile=rockchip/board.dtb` to the shipped-image contract, and rebooted onto it: `/sys/class/leds/`
now shows `power`/`standby`. (Debug detour for the record: a first fix attempt silently did nothing
because a reboot had emptied `/tmp` under the staged copy and the `&&` chain died on the missing
file — the "revert" was never a revert, just a command that never ran. Second attempt sourced the
on-box persist master instead.)

Hands-on results, all by eye:

- Both diodes **independently drivable** via `sysfs`, polarity correct (`1` = on, `0` = off) — the
  factory `gpio-leds` pins survive the rename graft untouched.
- **Color map: `power` = blue, `standby` = red.** The factory node names (`work-green`/`work-red`)
  were half-wrong — there is no green LED on this box.
- **Power-cycle choreography works end to end**: running = pure blue; remote power press → clean
  shutdown → **red while "off"** (the shutdown hook's writes stick, `retain-state-shutdown` holding
  them through the kernel's device shutdown); remote press again → boot → pure blue once the driver
  binds. The `r69-led` exit-2 error is gone with the matching LED names.
- One cosmetic quirk: **early boot shows both LEDs dimly lit** (slightly blue + slightly red,
  drifting red-ish) until the kernel `gpio-leds` driver probes and `default-state` snaps it to pure
  blue. Expected physics — nothing drives the pins between BootROM and driver bind, so they float
  high-impedance and both LEDs leak. Fixing it would mean driving the pins in u-boot; not worth it.

Remaining LED item: red-in-standby over suspend (`retain-state-suspended` + the sleep hook), folded
into the suspend batch.

### 2026-08-08 — HDMI hands-on: display works; PC-monitor pixel-clock quirk diagnosed

First plug-in was on a **BOE 13.5″-class 3:2 portable monitor** (native 2256×1504), and it looked
broken: no boot log, a "white dotted fence" band across the right ~10% of the screen, the monitor
reporting ~37 Hz. The console was actually there all along (fbcon + `getty@tty1` active on
`/dev/fb0`) — the _mode_ was broken, not the console plumbing.

Diagnosis from `dmesg`: the kernel honored the EDID-preferred 2256×1504@60, which needs a
**non-standard 235.7 MHz pixel clock** — and the vendor clock driver can only synthesize the
standard HDMI TV rates (`set dclk_vop0 to 235700000, get 148500000`, plus
`rockchip_drm_dclk_round_rate: clk_hw … may be NULL` and dw-hdmi's `Rate 235700000 missing`).
Result: 2256×1504 timings driven at the 1080p clock → 60 × (148.5 / 235.7) ≈ **37.8 Hz**, exactly
what the monitor OSD showed, with the starved sync painting the dot fence. `modetest` at
1920×1080-60 got its clock **bit-exact** (`get 148500000`), confirming the theory (the visual blip
was short — `modetest` exits when its stdin closes over non-interactive SSH).

Fix on the test box: append **`video=HDMI-A-1:1920x1080@60`** to `extraargs` in `armbianEnv.txt` →
clean, stable 1080p60 console, login prompt visible, no artifacts.

Decision — **not baked into the image**: TVs (the native habitat of these boxes) negotiate standard
rates (25.2/74.25/148.5/297/594 MHz) and should be unaffected, while a baked-in pin would silently
cap 4K TVs at 1080p. Documented instead as a family-wide known quirk (symptom: garbage/dotted image

- odd refresh on a PC monitor; fix: the one-line `video=` pin). Revisit if a real-TV test ever
  surprises. "The R69 never had this" is expected — the R69 only ever met TVs; same silicon, same
  kernel, same limitation if given this monitor.

Also for the record: five `ddc read failed` EDID re-read warnings during connect — harmless here
(the EDID parsed; identified the panel as BOE model 8577), noted in case a flaky-EDID display ever
needs `drm.edid_firmware`.

### 2026-08-08 — GPU on screen (glmark2 score 41) and HDMI audio, both confirmed by eye and ear

**3D on a real display, finally.** `glmark2-es2-drm` (the DRM/KMS flavor — the plain `glmark2-es2`
package wants X11) ran the full suite straight to HDMI: textured cubes, the cat model, jellyfish,
desktop-effect scenes. **Score: 41** on Mali-450 at 1080p. Representative scenes: `pulsar` 59 FPS,
`conditionals` 60–61, `buffer`/`ideas` ~44, `shadow` 28, `jellyfish` 18, and the heavy ones crawl —
`refract` (the glass bunny) 8 FPS, 5×5-kernel `effect2d` 4 FPS. That profile is exactly right for
this GPU class: fill-rate-bound compositing is fine, heavy per-fragment shader work is not. One
scene is unsupported by the hardware, not broken: `terrain` needs vertex texture fetch and Mali-450
reports `GL_MAX_VERTEX_TEXTURE_IMAGE_UNITS = 0`.

Verdict: **lima is genuinely usable for a desktop/kiosk workload** on this box — good enough for
compositing, UI, and video overlay; not for shader-heavy 3D.

**HDMI audio works, channel mapping correct.** `speaker-test -D plughw:0,0` front-left then
front-right, each heard from the correct side, followed by a synthesized 440 Hz / 660 Hz two-tone
stereo clip through `aplay` — audible and clean. Then a real **MP3 played end to end**
(`mpg123 -a plughw:0,0`), which also exercises decode + rate conversion rather than just raw PCM
tones. The R69's "no ELD" caveat holds here too: absent ELD data doesn't stop audio.

Remaining in this batch: HDMI-CEC (needs a real TV — portable monitors don't speak it) and the AV
jack. VPU decode stays untested-by-choice.

### 2026-08-08 — boot logs on both consoles: what's possible, and what isn't

Question raised while the HDMI was hooked up: can the whole boot log land on serial **and** screen?
Answer: mostly yes, and the image already had the plumbing — what hid it was verbosity, not routing.

`console=display` in `armbianEnv.txt` makes `boot.cmd` emit `console=tty1`, and our `extraargs`
appends `console=ttyS0,1500000`, so **both consoles are registered and kernel printk goes to both**.
The image ships Armbian's `verbosity=1` (= `loglevel=1`, emergencies only), so the screen looked
empty. `verbosity=7` verified live: full kernel boot log on both, ending at a login prompt on each
(`getty@tty1` + `serial-getty@ttyS0` both active).

| Boot stage                      | Serial | HDMI | Why                                                      |
| ------------------------------- | ------ | ---- | -------------------------------------------------------- |
| BootROM / TPL / SPL / U-Boot    | yes    | no   | no video driver in `generic-rk3528_defconfig`            |
| Kernel `earlycon` (first ~1 s)  | yes    | no   | `earlycon=uart8250` is a UART driver by definition       |
| Kernel printk, DRM probe onward | yes    | yes  | both `console=` devices get printk (needs verbosity ≥ 4) |
| systemd unit status             | yes    | no   | userspace writes `/dev/console` = one device (last wins) |
| Login prompt                    | yes    | yes  | separate gettys, not console routing                     |

Two structural limits, both accepted: U-Boot would need `CONFIG_VIDEO` + a VOP/HDMI driver to paint
anything (not worth it), and `/dev/console` is inherently a single device — systemd status could be
moved to HDMI by ordering `console=tty1` last, but that would take it off serial, the channel that
matters when things are broken. **Decision: keep `/dev/console` on serial; leave the image's quiet
`verbosity=1` default.** `verbosity=7` is the documented debug knob (one line in `armbianEnv.txt`,
no rebuild) — proven to work when needed.

### 2026-08-08 — USB HID + HDMI console = the box is usable with no serial cable at all

A Logitech Unifying receiver on the USB 2.0 port enumerated cleanly (`046d:c52b` on the
`ff140000.usb` controller) and `hid-generic` bound all four of its interfaces: keyboard (`event3`,
`kbd` handler), mouse (`event4`, `mouse0`), plus Consumer/System Control. `evtest` captured 45 key
events and mouse motion, and — the part that actually matters — **typing reaches the HDMI console
login prompt**. Together with the working display, that makes this box fully operable as a normal
computer: keyboard + screen, no serial, no SSH.

Still open in this batch: a real SuperSpeed device on the USB 3.0 port with a throughput measurement
(the R69 only ever verified the root hub existed), and the optional maskrom/USB-A-to-A unbrick path.

Port map, established by moving the same receiver between ports:

| Physical port | Controller      | Buses / root-hub speeds                      |
| ------------- | --------------- | -------------------------------------------- |
| USB 2.0       | `ff140000.usb`  | OHCI 12 M (bus 1) + EHCI 480 M (bus 3)       |
| USB 3.0       | `fe500000.dwc3` | xHCI 480 M (bus 2) + xHCI **5000 M** (bus 4) |

Kernel log is clean on both: no resets, no `-71`/`-110` transaction errors, no over-current, and the
only `USB disconnect` is the deliberate unplug. Two boot-time messages are benign and **inherited,
not ours** — `rockchip-usb2phy ffdf0000.usb2-phy: error -ENXIO: IRQ index 0 not found` appears
verbatim in the stock Android dmesg, and `phy-supply … otg-port failed` just means no
software-switched VBUS regulator on the OTG port (consistent with OTG/UDC being unused here).

### 2026-08-08 — thermals: 60 °C peak under full load, 35 °C below the first trip

`stress-ng --cpu 4` for 5 minutes, closed case: **49 °C idle → 60 °C peak → 56 °C shortly after**,
holding the top OPP (1.416 GHz) the whole time with **no throttling events**. Trip points are 95 /
110 / 120 °C, so the box runs with a huge margin — unsurprising given the modest 4×A53 at 1.4 GHz,
but it does confirm the thermal pad landed correctly on reassembly and that a passive TV box case is
enough for sustained CPU work.

### 2026-08-08 — suspend-to-RAM works, IR wakes it, no double-fire; the WoL attempt was invalid

`systemctl suspend` → **`PM: suspend entry (deep)`**, box off the network, LED red in standby; 2m42s
later a press of the remote's power button resumed it. Everything came back intact:

- **Wi-Fi survived** — `wlan0` still associated on the same lease, no reconnect needed.
- **USB re-enumerated** — the Logitech receiver is back with all interfaces bound.
- **No double-fire.** The R69's trap (wake press also reaching logind as `KEY_POWER` → instant
  re-shutdown) does **not** happen here: the box resumed and stayed up.
- Two benign resume warnings, noted so they aren't re-investigated later:
  `xhci-hcd … xHC error in resume, USBSTS 0x411, Reinit` (controller reinitializes itself and the
  device works) and `[SKWSDIO INFO] skw_sdio_suspend_adma_cmd: timeout gpioin value=1` from the
  Seekwave driver (Wi-Fi still resumed fine).

**The Wake-on-LAN test was invalid and must be redone.** `ethtool -s end0 wol g` applied cleanly
(`Wake-on: g`, kernel logged `stmmac: wakeup enable`, and `ffbd0000.ethernet/power/wakeup` shows
enabled), but the magic packets went nowhere useful: the Ethernet cable was **unplugged** (`end0`
`NO-CARRIER`) and the box was on Wi-Fi, so the address I targeted — `fe:fd:fc:99:08:5f`, the one in
the Mac's ARP table — is **wlan0's** MAC, not `end0`'s (`86:33:37:fc:84:74`). Retest needs the cable
in and the correct MAC. (Timeline also rules out an accidental WoL success: the bursts were at ~30 s
and ~60 s into the sleep, the resume happened at 162 s, right when the remote was pressed.)

Also visible in this cycle: `rockchip-suspend not set wakeup-config for mem-ultra` — the factory
DTB's `rockchip-suspend` node is what tells ATF which wake sources to arm for the deepest sleep
state. Worth a look if WoL-from-suspend turns out not to work with the cable in.

### 2026-08-08 — the remote is dual-mode: BLE pairing works, and IR/BLE arbitrate cleanly

Paired the bundled remote over Bluetooth after all (it was parked as optional once IR proved
sufficient). **Pairing mode: hold left + right until the remote's LED blinks** — a steady red glow
comes first, the blink is the pairing state, and the glow ends the moment a host connects.

It advertises as **`18:24:39:xx:xx:xx` "Bluetooth remote"** (BLE, vendor `2b54:1600`) and bonds
cleanly: `Paired: yes / Trusted: yes / Connected: yes`, services GAP/GATT, Device Information,
**Battery**, **HID**, Scan Parameters, plus a vendor `0xfeb3` ("Taobao") service. One procedural
gotcha worth remembering: pairing fails with `org.bluez.Error.AuthenticationFailed` if the agent is
registered in a _different_ `bluetoothctl` invocation than the `pair` command — do
`agent NoInputNoOutput` → `default-agent` → `pair` in **one** session.

The bond registers **four HID input nodes** over uhid, and the split matters:

| Node               | What arrives                                        |
| ------------------ | --------------------------------------------------- |
| `Consumer Control` | every button (192 events captured)                  |
| `Mouse`            | **air-mouse motion** — `REL_X`/`REL_Y` (106 events) |
| `Keyboard`         | idle in practice (capability list only)             |
| `Bluetooth remote` | vendor node, idle                                   |

**BLE keycodes differ from the IR ones** — same buttons, different mapping, so anything binding keys
must handle both: OK is `KEY_SELECT` (IR: `KEY_REPLY`), home is `KEY_HOMEPAGE` (IR: `KEY_HOME`),
d-pad/volume/mute/channel keep their names, and the app row lands on `KEY_GAMES` / `KEY_SEARCH` /
`KEY_UNKNOWN` rather than the IR table's `KEY_F6`–`F9`.

**Arbitration is clean — no double-fire.** A 20 s simultaneous capture on the IR node (`event8`) and
the BLE node (`event9`) while pressing buttons: **50 BLE events, 0 IR events.** The remote
suppresses its IR transmitter while a BLE host is connected and falls back to IR when unpaired or
out of range. That's the ideal outcome: one press is always exactly one event.

Bonus the IR path can't offer: **battery level** (`Battery Percentage: 0x64` = 100%) via the BLE
Battery Service.

**Voice/mic button, answered the same session:** the key itself works (`KEY_SEARCH` over BLE), but
the microphone is **not usable out of the box** — `arecord -l` shows no capture device and BlueZ
exposes no audio transport for the remote. The audio rides that vendor `0xfeb3` GATT service (the
Android-TV voice-search protocol), i.e. a proprietary stream rather than BLE-audio/HFP, so it would
take custom userspace to decode. Closing this as "key yes, mic needs software" rather than leaving
it open research — the same answer almost certainly applies to the R69's voice TODO.

### 2026-08-08 — clean H96 image built and verified offline (pre-flash)

First real exercise of the restructured builder: `./build-image.sh <rock-2f base> h96max`. It
completed with no errors, and every check that can be made without booting passes:

- **Loader region byte-identical** to the repo: idbloader @64 and `u-boot.itb` @16384 both md5-match
  `firmware/h96max/factory_idbloader.bin` and `firmware/common/u-boot.itb`.
- **DTB** in `/boot/dtb-*/rockchip/board.dtb` md5-matches `firmware/h96max/board.dtb`, and
  `armbianEnv.txt` carries `fdtfile=rockchip/board.dtb` + our `ttyS0` console args.
- **Identity**: hostname `h96`, `BOARD_NAME="H96 Max"`, and `/usr/local/share/rk35xx/` holding all
  four files (`board-name`, `board.dtb`, `factory_idbloader.bin`, `u-boot.itb`).
- **The zero-r69 contract holds**: no `r69`-named file anywhere in the image. The installed set is
  `rk35xx-firstboot` / `rk35xx-boardname` in `/usr/local/sbin`, `rk35xx-led` in both
  `system-shutdown` and `system-sleep`, `00-rk35xx-kernel-prepare` + `rk35xx-dtb-persist` in
  `/etc/kernel/postinst.d`, `zz-rk35xx-{powerkey,suspend}.conf`, `99-rk35xx-boardname`, DKMS trees
  `rockchip-pwm-remotectl-rk35xx-1.0` + `rk630-phy-rk35xx-1.0`, and the seekwave tree.

What only a flash can prove (and what the reflash is really for): offline first-boot DKMS builds,
the identity/apt hooks under a real upgrade, `dtb-persist` across a kernel update, and the
`linux-u-boot-*` apt hold.

### 2026-08-08 — what else did the vendor disable? (and a failed experiment that cost the boot)

Question worth asking once the obvious peripherals work: the factory DTB disables a lot of nodes —
is that silicon that doesn't exist, or silicon the vendor didn't use? **Almost always the latter.**
Rockchip's SoC-level `.dtsi` declares every IP block `status = "disabled"` and each board's `.dts`
enables what's wired. We had already proven this ourselves: `uart0` ships disabled, and enabling it
is one of our grafts — the console works on the three pads.

Sorting the factory tree's disabled nodes:

- **Nothing wired on this PCB** (enabling is pointless): `i2c0`–`i2c7`, `spi0`/`spi1`,
  `uart1`/`uart3`–`uart7`, `pwm4`–`pwm7`, `sdio0`, and the audio side (`sai1`, `pdm`,
  `es7243_sound`, `bt_sco`/`bt_sound`, mic array). The controllers exist; the components and pins
  don't.
- **Not useful even though internal**: `hdcp2` (no HDCP userspace on Linux), `mailbox`,
  `hwspinlock`, `secure-otp`, `gpu_bus` (QoS tuning, risk without measurable gain), the disabled
  1.184 GHz OPP (redundant next to 1.2 GHz), and `wireless-wlan`/`wireless-bluetooth` (vendor rfkill
  plumbing the Seekwave driver replaces).
- **Genuinely interesting, no wiring needed**: the **watchdog** and **CPU idle**.

The cpuidle finding was the striking one. The box has **no CPU idle states at all** —
`cpuidle/current_driver` reads `none`, cores only ever spin in WFI, which fits the warm ~49 °C idle
(the board's cooling is one aluminum slab glued across eMMC, RAM **and** the SoC — passive and
mediocre). Cause: the factory tree defines two idle states with **byte-identical parameters**
(`psci-suspend-param = 0x10000`, 120/250 µs latencies), yet `CPU_SLEEP0` (referenced by cpu0/cpu1)
is `disabled` while `CPU_SLEEP1` (cpu2/cpu3) is `okay`. The PSCI cpuidle driver requires valid
states on _every_ CPU, so that single disabled node disables idle **system-wide**.

**The experiment failed: flipping both to `okay` left the box unbootable** (no network, no SSH). The
repo was reverted immediately and verified — the restored `board.dts` recompiles **bit-identical**
to the shipped `board.dtb`, so nothing bricking persists in the tree.

Two mistakes worth naming: **both nodes were changed in one DTB**, so the failure can't be pinned on
either; and the deploy overwrote the on-box `dtb-persist` master as well as `/boot`, so a partial
revert wouldn't have been enough.

Reading the evidence afterwards, the watchdog is the unlikely culprit — enabling it only creates
`/dev/watchdog` with the timer **stopped** (a dw_wdt starts counting when userspace opens and pings
it, and `RuntimeWatchdogSec` is `off`). Cpuidle is the plausible one: flipping that node didn't just
add idle for two cores, it activated CPU idle on this box **for the first time ever**, exercising a
PSCI `CPU_SUSPEND` path our BL31 v1.21 had never run. If that call doesn't return, the box hangs the
moment the scheduler idles — milliseconds into boot, which is what we observed. And the
interpretation flips on one detail: the **R69's factory DTB carries the identical asymmetry**. Two
different boards with the same "one of two identical states disabled" pattern is not copy-paste
sloppiness — it reads as a deliberate BSP kill switch for a feature that doesn't work with
Rockchip's ATF.

Not a dead end, just a bisect away — retry method (one change per DTB, serial attached, known-good
DTB ready for _both_ copies). Serial also discriminates the two failure modes cleanly: a cpuidle
hang stops printing and stays silent, while a watchdog reset loops with the U-Boot banner
reappearing.

### 2026-08-08 — docs restructured per-board, mirroring `firmware/`

`docs/` now uses the same per-board layout as `firmware/` and `stock/`, so a board's code, evidence,
and prose all live under the same name:

| Was                    | Now                      |
| ---------------------- | ------------------------ |
| `HOW-IT-WAS-DONE.md`   | `docs/r69/worklog.md`    |
| `docs/r69_dtb.md`      | `docs/r69/dtb.md`        |
| `docs/h96-max-h313.md` | `docs/h96max/worklog.md` |
| `docs/h96_dtb.md`      | `docs/h96max/dtb.md`     |

References were updated repo-wide (`README.md`, `build-image.sh`'s `docs/<board>/dtb.md` pointer,
`build-uboot.sh`, `TODO.md`, `firmware/r69/r69-mac-pin`, and the docs' own cross-links, which are
now relative — `docs/r69/worklog.md` from the H96 side). Swept up on the way: two `.md`
double-suffixes left by a rename pass, one historical line mangled into "`r69-worklog.md` →
`r69-worklog.md`" (it was always `HOW-IT-WAS-DONE.md` → the R69 worklog), and stale `stock/h96/` +
`firmware/h96/` paths that predated the `h96max` naming decision.

Same treatment for the eMMC dumps: `backup-r69/` + `backup-h96max/` → **`backup/r69/` +
`backup/h96max/`**, so all four per-board trees now share one layout — `docs/<board>/`,
`firmware/<board>/`, `stock/<board>/`, `backup/<board>/`. The R69 docs' generic
`backup/emmc-full.img` references became board-scoped `backup/r69/emmc-full.img` (they predate there
being a second box), and `.gitignore`'s loose `/backup*` tightened to `/backup/`.

### 2026-08-08 — in-place update generalized: `rk35xx-update` / `rk35xx-deploy`

The R69 had `r69-update` (apply the repo to a running box, no reflash) and `r69-deploy` (push the
repo over SSH and run it); the H96 had nothing, and `r69-update` was hardcoded to R69 in seven
places. Generalized, and the rename groundwork made it small: every board except the R69 shares the
same on-disk names, so the generic updater needs **one** knob.

- **`BOARD_PREFIX` in `board.conf`** (`r69` / `rk35xx`) drives every path the updater touches:
  `/usr/local/share/$P`, `/usr/src/rockchip-pwm-remotectl-$P-1.0`, `/usr/src/rk630-phy-$P-1.0`,
  `/etc/kernel/postinst.d/$P-dtb-persist`, `/usr/local/sbin/$P-boardname`. Service restarts come
  from `BOARD_UPDATE_RESTART` / `BOARD_UPDATE_TRY_RESTART` (the R69's `mac-pin` + `bt`; empty
  elsewhere — the `try-` distinction preserves the ghost-hci0 lesson).
- **The legacy sed became free.** The DKMS sources are rk35xx-named, so rewriting them with
  `s/rk35xx/$P/g` is the R69's legacy rename **and a no-op on every other board** — one code path,
  no special case.
- **DKMS rebuild**: boards shipping per-driver setup scripts (only the R69) go through them,
  preserving exact behavior; others get an inline `dkms remove --all` → `add`/`build`/`install` (the
  H96 has no setup scripts — `rk35xx-firstboot` skips already-installed modules, so it can't be
  reused for updates).
- **Board auto-detection**: a new one-line `board-id` file in the identity dir
  (`/usr/local/share/rk35xx/board-id` = the `firmware/<board>/` key). Falls back to `r69` when only
  the pre-`board-id` layout is present, so the R69 image is unchanged. `--board` overrides.
- **`r69-update` / `r69-deploy` are now 5-line shims** that `exec` the generic ones with
  `--board r69`. The historical path deployed boxes invoke (`/usr/local/share/r69/repo/r69-update`)
  keeps working.

**Regression-tested by rebuilding the R69 image and comparing every payload file against the
pre-restructure build**: loader regions byte-identical, and all 33 payload files functionally
identical — the only remaining textual diffs are whitespace and comments. That closes the last
**functional** R69 delta, the `kernel-prepare` log path: the hook is now self-naming
(`me=$(basename "$0" | sed 's/^00-//')`), which resolves to `/var/log/r69-kernel-prepare.log` on the
R69 — its historical path — and `/var/log/rk35xx-kernel-prepare.log` on the H96.

One upgrade hazard worth knowing: an R69 box running the **old** `r69-update --pull` will replace
that script (86 lines → 5) mid-execution. Small scripts are usually read in one buffer so it should
pass, but if it aborts, just re-run `r69-update` — the shim then completes normally, and the updater
is idempotent.

### 2026-08-08 — serial log convicts cpuidle, clears the watchdog

The serial capture of the failed experiment (3 boots, not kept in the repo) settles what the bisect
would have shown.

**Boot 1 — good DTB**: a full 37-minute session ending in a clean `systemd-shutdown: Rebooting.`
(the reboot that loaded the test DTB). **Boots 2 and 3 — test DTB**: both die at **~19 s**, in the
MMC/SDHCI init window (boot 2 at `sdhci-pltfm: SDHCI platform and OF driver helper`, boot 3 four
messages later at `mmc_host mmc1: card is non-removable`), **before any card enumerates** — no
`mmcblk0`, no rootfs, no userspace.

The failure mode is a **silent hang**, and that's the whole verdict:

- **No kernel panic, no oops, no reset.** After boot 3 hangs the box just sits there — there is no
  fourth SPL/DDR banner in the capture. The reset between boots 2 and 3 was a manual power cycle
  (full DDR retraining), not an automatic one.
- **The watchdog is exonerated.** `dw_wdt` never prints, never registers, and nothing ever resets
  the box on a timer. A watchdog failure would look like the exact opposite: a _loop_, with the
  U-Boot banner reappearing on a fixed period. (The three `watchdog` hits in the log are the GMAC's
  unrelated "RX Mitigation via HW Watchdog Timer".)
- **CPU idle fits perfectly.** Hanging during MMC probe is the signature: card power-up and
  enumeration are the first place the kernel does substantial sleeping, so the first deep-idle entry
  through PSCI `CPU_SUSPEND` happens right there. The CPU never returns. The slight variance between
  the two boots (18.98 s vs 19.15 s) is the expected race over which core idles first.

**Red herring, worth writing down:** the `------------[ cut here ]------------` /
`WARNING … gpiolib-devres.c:327 devm_gpiod_put` traceback in `stmmac_mdio_reset` looks alarming and
appears right before the hang — but it is present in **all three boots, including the healthy
37-minute one** (only the reporting CPU differs). It is a pre-existing, benign warning in the
Ethernet PHY reset-GPIO path, unrelated to the DTB change and to the hang.

So the retry plan sharpens: **the watchdog can be enabled on its own with reasonable confidence**
(it needs a `RuntimeWatchdogSec` consumer to do anything at all), while `CPU_SLEEP0` needs a
different approach than flipping the status — a shallower `arm,psci-suspend-param`, or a newer BL31,
since the vendor's identical-but-disabled twin now looks like a deliberate kill switch for a PSCI
suspend path this firmware can't return from.

### 2026-08-09 — clean image boots, and the watchdog works (bisected, tested, shipped)

**The from-scratch install passed**, which is the integration test the whole restructure was waiting
on: all three DKMS trees built **offline** on first boot and loaded
(`rockchip_pwm_remotectl_rk35xx`, `rk630phy`, `skw_sdio_lite`/`swt6621s_wifi`/`skwbt`), the IR node
`ffa90030.pwm` came up, `linux-u-boot-rock-2f-vendor` is held, the loader override is in place, and
`find /etc /usr/local /usr/lib/systemd /usr/src -iname '*r69*'` returns **nothing** — the zero-r69
contract holds on a real filesystem, not just in an image. Hostname `h96max`,
`BOARD_NAME="H96 Max"`.

**Watchdog: retested alone, and it works.** One property changed, nothing else, exactly as the
post-mortem prescribed. `/dev/watchdog` + `/dev/watchdog0` appear, the box boots normally, and
`wdctl` reports a Synopsys DesignWare watchdog with a **fixed 44 s timeout** (`SETTIMEOUT`
unsupported, no magic-close — once opened it cannot be disarmed). A deliberate stop-petting test
**hard-reset the box**, so it bites for real. Now shipped on both boards, with
`RuntimeWatchdogSec=30` in `/etc/systemd/system.conf.d/` as the functional consumer; systemd takes
it at boot (`Watchdog running with a hardware timeout of 44s`) and `wdctl` then reports the device
busy because PID 1 holds it. That closes the cpuidle post-mortem's open question: **cpuidle was the
sole cause of the hang, the watchdog was innocent all along.**

Three things this session's testing shook loose, all fixed:

- **`e2rm` corrupts the image.** Deleting the stale `serial-getty@ttyFIQ0` symlink with `e2rm`
  produced a **multiply-claimed block** — `rockchip_pwm_remotectl.c` was handed block 101, already
  owned by filesystem metadata — so the kernel remounted the rootfs read-only and
  `armbian-firstlogin` failed on every write. `fsck` on the previous build passes cleanly, so the
  one added line was the cause. Replaced with a written file: an `/etc` unit carrying
  `ConditionPathExists=/dev/ttyFIQ0` and a no-op `ExecStart`, which outranks the template instance
  the wants-symlink points at and skips instantly instead of waiting 90 s. **`build-image.sh` now
  runs `fsck.ext4 -fn` before finishing and refuses to emit a corrupt image** (it also looks in
  Homebrew's keg-only prefix, and says so out loud when it can't verify).
- **Rebuilding the R69 DTB from its DTS is lossy.** `dtc -@` reproduces the H96 DTB byte-exactly,
  but the R69's shipped DTB was never produced by dtc from its DTS — a rebuild drops `__symbols__`
  labels and reorders properties (16 diff lines). Use **`fdtput`** for single-property edits there.
- **`mmcblk` numbering is not stable.** On this image the eMMC is **`mmcblk2`** and the SD is
  `mmcblk1`; on the previous one the eMMC was `mmcblk1`. Docs now tell you to identify the eMMC by
  its **`boot0`/`boot1` companions**, which SD cards never have, rather than by a remembered number.
- **The updater wasn't installed.** `rk35xx-update` lived only in a deployed checkout, so the
  README's "run it on the box" instruction had nothing to run. It now ships in the payload at
  `/usr/local/sbin/` on both boards (plus the `r69-update` shim on the R69).

### 2026-08-09 — running from eMMC, and the soft-brick guard is proven

`armbian-install` → "Boot from eMMC — System on eMMC" → ext4. Worked first time, and the box now
boots with **no SD card at all**: root is `/dev/mmcblk2p1`, 14.5 GB of the eMMC as a single
partition (the 14 factory Android partitions are gone — `backup/h96max/emmc-full.img` is the only
way back now), 12 GB free, boot in **18 s** (9.9 kernel + 8.2 userspace).

**The issue-#6 guard did its job — first real proof on hardware.** The loaders `armbian-install`
wrote to the eMMC are byte-identical to this board's own pair: idbloader `7c11da6f…` at sector 64
and `u-boot.itb` `c13ca928…` at 16384, both matching `/usr/local/share/rk35xx/`. Without the
`write_uboot_platform` override it would have written the ROCK 2F loaders, whose DDR config this
DRAM die can't run, and the box would boot nothing.

Everything survived the migration intact: hostname `h96max`, all five DKMS modules installed and
loaded, Wi-Fi up on the same lease, and the **watchdog still armed** — DT node `okay`,
`/dev/watchdog` present, `zz-rk35xx-watchdog.conf` carried across, and systemd holding it
(`Using hardware watchdog 'Synopsys DesignWare Watchdog'`, `wdctl` reports the device busy).

Note for anyone reading `armbian-install`'s menu: it does **not** show device names or sizes when
listing targets, only afterwards at the confirmation prompt — and on this image the eMMC is
`mmcblk2` while the SD is `mmcblk1`. Read that confirmation carefully.

### 2026-08-09 — the VPU was never reachable, and the reason was one string

Symptom, found while trying to use the box as a video edge node: **hardware encode fails on
everything**. Every coding type dies at `mpp_enc_hal_init could not found coding type`, and stock
ffmpeg quietly decodes on the four A53s — `-hwaccels` lists no rkmpp, `-c:v h264_v4l2m2m` returns
`-22`, and `/dev/video0..3` are all `uvcvideo`. The vendor kernel doesn't do V4L2 M2M at all: the
VPU is behind `/dev/mpp_service`, the MPP library ABI.

The instinct is to blame the chip or the DTB. Both are innocent. `rkvenc@ff780000` probes, its power
domain is on, its clocks are sane, and IRQ 67 increments once per encoded frame.

**It is `librockchip_mpp` failing to recognise the SoC.** `read_soc_name()` reads the whole of
`/proc/device-tree/compatible` and `check_soc_info()` substring-matches it against a hardcoded table
(`osal/mpp_soc.c`). Our factory tree says `rockchip,rk3518` — and **no MPP release has ever
contained an `rk3518` entry**. So it falls to `mpp_soc_default`, "unknown SoC", which assumes
`vdpu1`/`vdpu2` decoders and `vepu1`/`vepu2` encoders. This silicon has none of those encoders,
hence the error, and its real RKVDEC and JPEG decoders are never touched. There is no env override.

What settles the identity, all of it local evidence:

- our own `rkvdec`/`rkvenc` nodes are `rockchip,rkv-{de,en}coder-rk3528`
- stock Android boots `init.rk3528.rc` and binds an `rk3528-acodec` (`stock/h96max/dmesg.txt`)
- the R69 — same `35181001` SoC ID — has `rockchip,rk3528a` in _its_ factory root compatible, and
  Android there reports `ro.soc.model = RK3528`

So the box is an RK3528 badged RK3518, and the fix is to say so: **append `"rockchip,rk3528a"` to
the root compatible**, last, so every existing `rk3518` match still wins and the kernel merely gains
a fallback it already understands. The rebuilt DTB differs from the old one by that line alone.

The payoff is bigger than our own tooling: **no fork of MPP is needed any more.** Prebuilt rkmpp
stacks — Armbian's `rockchip-multimedia`, `jellyfin-ffmpeg-rockchip`, Kodi builds — go from
"impossible on this box" to "works", without a patch. Before this, the only route was hand-adding an
`rk3518` entry to `mpp_soc.c` and rebuilding the whole stack.

**Measured earlier on this box with that hand-patched MPP** (same table entry the DTB now selects,
so it should reproduce): MJPEG 720p decode in **7 ms** (131 fps), HEVC encode **1080p @ 52 fps**
validated by decoding the output back — and **H.264 encode returns size 0**
(`hal_h264e_vepu540c_status_check enc not done hw_status: 0x00000000`). That last one is an MPP HAL
bug on this encoder revision, not silicon: the same `vepu540c` block does HEVC at 52 fps.

Second gap, same area: `/dev/mpp_service`, `/dev/rga` and `/dev/dma_heap/*` are created root-only
`0600`, so any non-root player dies at `os_allocator_dma_heap_open ... failed` and no group
membership can rescue it. Shipping `firmware/common/rk35xx-vpu.rules` to give them to group `video`
— **verified on the R69** (`udevadm test` names that rule as the one setting `GROUP 44`,
`MODE 0660`), still to be re-checked here.

Two DT defects are real but **factory behaviour, not ours** — stock Android's dmesg prints the same
lines: no `venc-opp-table`, so the encoder runs at a fixed 297 MHz with no devfreq
(`rkvenc_init: failed to add venc devfreq`), and `rkvdec2_init: failed on clk_get clk_core` /
`No core reset resource define`. Nothing has been shown to block on either, so neither was grafted.

Open, and deliberately not guessed at: `rk3528a` vs `rk3528` differ in MPP by exactly one
capability, **VP9 decode**. We claim `rk3528a` because that is what the sibling board's factory tree
claims for this silicon; the format matrix is what will confirm or refute it, and if VP9 comes back
❌ the correction is that one string.

Untried idea worth recording: a compatible change can probably be tested **without flashing** by
bind-mounting a doctored file over `/proc/device-tree/compatible` inside a private mount namespace
(`unshare -m`) and running MPP there. Not attempted yet — if it works it turns a reflash-and-reboot
cycle into seconds.

### 2026-08-09 — H.264 encode: fixed upstream-side, pending re-test here

The `size 0` H.264 encode failure recorded above is **not** specific to this box and not a HAL
revision limit — it is a plumbing bug in MPP that affects every SoC using `hal_h264e_vepu540c`. The
H.264 path never reads the hardware status register back; it checks the zero it wrote itself, while
the encoder happily completes each frame (the `rkvenc` IRQ fires once per submitted frame). The
H.265 HAL on the same block does read it, which is the whole difference.

Diagnosed and fixed on the R69, since this box was busy: `mpp/` (patch + README), twelve lines,
giving 116 / 55 / 14.4 / 3.6 fps at 720p / 1080p / 4K / 8K there. Expect the same here — the encoder
block is identical — but that stays 🟡 until this box runs it.

Also settled from that R69 session: the open question above — `rk3528a` or `rk3528`? — is answered
**`rk3528a`**. VP9 is the only capability separating the two entries in MPP, and the R69 decodes it
at 635 / 325 / 85 fps (720p / 1080p / 4K) on the same silicon. The graft in `board.dts` stands as
written; no correction needed.

### 2026-08-09 — deployed, rebooted, and the graft proved out

`rk35xx-deploy art@h96max --no-reboot`, then an explicit reboot. The updater reported _"device tree
changed — a reboot is required"_, which is exactly the signal it should give: both copies
(`/usr/local/share/rk35xx/board.dtb` and `/boot/dtb/rockchip/board.dtb`) md5-matched the repo before
the restart.

Back up in **~24 s**, boot 12.8 s (4.1 kernel + 8.7 userspace), no failed units, all five DKMS
modules installed with IR and PHY loaded, `/dev/watchdog` present, Ethernet still on the vendor
`RK630` driver. Nothing regressed.

The line that mattered:

```
chip name: h96max,rk3518-tvbox rockchip,rk3518-evb1-ddr4-v10 rockchip,rk3518 rockchip,rk3528a
match chip name: rk3528a
coding caps: dec 00f0079c enc 00100180
```

Same caps word as the R69. **This board could not do hardware video at all before that string**, and
the entire matrix now runs on it — as `art`, not root, which is the udev rule doing its job. Decode
to 8K on H.264 / HEVC / MJPEG, VP9 at 634 / 327 / 85 fps, and HEVC encode at 4K (15.9) and 8K (4.0)
despite MPP's table claiming a 1080p ceiling. With our patch, H.264 encodes at 115 / 55 / 14.4 / 3.6
fps and `ffprobe` confirms genuine `h264,7680,4320`. Numbers in board.md.

Byte-for-byte, the encoder output on both boards is **identical** at every resolution (e.g. 663,470
bytes for 1080p HEVC) — same silicon, deterministic encoder, and a neat cross-check that neither box
is an outlier.

**Consequence for anyone who patched MPP's SoC table to work around this:** the patch is now
redundant — drop it and stay on upstream.

I first wrote here that such a patch would _win_ over `rk3528a` and cost VP9, and that was wrong;
measuring it settled the matter. `check_soc_info()` walks the table in reverse, so the **last**
matching entry wins, and a hand-added `rk3518` entry placed next to the `rk3528` ones sits _before_
`rk3528a` and never matches at all. A box carrying exactly that patch reports
`match chip name: rk3528a`, with the full `0x00f0079c` decode caps — VP9 included. The hazard only
appears if the entry is appended _after_ `rk3528a`. `mpp_debug=0x10` prints which entry matched;
trust that over reasoning about the file.

### 2026-08-15 — Seekwave scan timeout: 15 clean warm reboots, and the Wi-Fi MAC is not efuse-derived

`patch/misc/seekwave-swt6621s-scan-timeout.patch` (1 s → 10 s wait for the SDIO card) validated over
**15 consecutive warm reboots** in two runs, 5 then 10. Every iteration a fresh `boot_id`, `wlan0`
up, `wait scan card time out` count zero. The module on the box is byte-identical to the patched
build (`swt6621s_wifi.ko` md5 `fb31b232…`), so the result is about this patch and nothing else.

**Correction to the 2026-08-07 entry: `wlan0`'s address is not chip-fused.**
`skw_setup_mac_address()` (`skw_core.c`) tries three sources and this box lands on the third:

```c
if (user_mac && is_valid_ether_addr(user_mac))          /* skw_mac module param */
else if (hw_mac && is_valid_ether_addr(hw_mac))         /* chip.mac, from firmware */
else { eth_random_addr(addr); addr[0]=0xFE; addr[1]=0xFD; addr[2]=0xFC; }
```

`FE:FD:FC` is a **driver constant marking the fallback**, not an OUI, and the remaining three octets
come from `eth_random_addr()`. This is not the `CONFIG_PLATFORM_*` trap AGENTS.md warns about — the
driver's own Makefile does `ccflags-y += -DCONFIG_PLATFORM_ROCKCHIP`, so `rockchip_wifi_mac_addr()`
is compiled in and did run; it simply returned nothing valid, and the firmware's `chip.mac` was
invalid too.

The **observation** still holds: `fe:fd:fc:99:08:5f` was identical on two boots seven reboots apart
today, as it was across two boots on 2026-08-07. So the payload's no-pinning decision stands. But it
rests on an unexplained stability, not on silicon — most likely the kernel RNG being unseeded and
deterministic at probe time on a SoC with no hardware RNG and no RTC. That is a thinner margin than
"efuse" implied: anything changing entropy or probe order could move the address. **Re-check the
address after any kernel bump**, and treat a change as expected-if-unwelcome rather than a mystery.
Not yet checked across a reflash, which is the case that would settle it.

### 2026-08-17 — the submission tree wired ethernet to the PHY

Found on the R69 and true here for the same reason. `snps,axi-config`, `snps,mtl-rx-config` and
`snps,mtl-tx-config` reach the controller's own queue-config subnodes by bare phandle, dtxpy's
property table did not list them, and the numbers were copied into the include-based tree, which
allocates its own:

| property             | factory tree             | submission tree |
| -------------------- | ------------------------ | --------------- |
| `snps,axi-config`    | `gmac0_stmmac_axi_setup` | `spdifm0_pins`  |
| `snps,mtl-rx-config` | `gmac0_mtl_rx_setup`     | `rmii0_phy`     |
| `snps,mtl-tx-config` | `gmac0_mtl_tx_setup`     | `macphy_bgs`    |

The gate stripped every `phandle = <` line before diffing, so it compared the literals — identical
text in both trees — and reported `VERIFIED`. `firmware/h96max/board.dtb` was never affected; it
carries the factory numbering, where `0x71` is the queue-config node.

The whole `&gmac0` override was those three properties and nothing else, so it is gone. `board.dtb`
is byte-identical before and after. The tooling fix and the mirror-image error in
`rockchip,taskqueue-node` are in the R69 worklog and in `dtxpy/README.md`.

### 2026-08-17 — annotated submission file dropped

The per-block comments in `armbian-native-annotated.dts` were audited on the R69 and most were wrong
or restated the code; the overrides describe the vendor's board, which ships no reasons, so asking
for one comment per block produced invented ones. The file existed only to hold them and is gone —
`build.sh` emits `armbian-native.dts` as `header.dts` plus generated overrides and compiles that.
This board's departures from its factory tree are now listed in its `header.dts`, checked against
`armbian.patch`: the compatible ordering the Seekwave firmware naming depends on, the lima clock and
interrupt names, ttyS0, the IR wake source, the watchdog, the sd-uhs-\* removal, the LED rename, and
the dropped chosen/fiq-debugger.

### 2026-08-17 — same broken submission, same box, no ethernet

Running the upstreamable Armbian from SD, so the tree comes from `linux-dtb-vendor-rk35xx` rather
than `firmware/`. The booted blob carried the same corruption as the R69 — `snps,axi-config` at
`&spdifm0_pins`, `snps,mtl-rx-config` at `&rmii0_phy`, `snps,mtl-tx-config` at `&macphy_bgs` — and
the box had no ethernet interface.

Installed the rebuilt `upstream/h96max-zx/armbian-native.dtb` (md5 `430fb814`) over the packaged
one, original kept beside it as `.known-good`, and rebooted.

| check        | result                                                          |
| ------------ | --------------------------------------------------------------- |
| stmmac probe | ✅ clean, `end0` with `PHY [stmmac-0:02] driver [RK630 PHY]`    |
| Bluetooth    | ✅ `hci0`, SDIO                                                 |
| LEDs         | ✅ `power`, `standby`                                           |
| VPU          | ✅ `/dev/mpp_service`, `/dev/rga`, `renderD128/129`             |
| IR           | ✅ `rc0`                                                        |
| link traffic | 🟡 no cable attached — probe and PHY bind verified, not traffic |

The DTB is package-owned: an `apt` upgrade restores the broken one until the fix is upstream. This
board has no PR of its own yet.

### 2026-08-17 — the `e2rm` corruption, root-caused and fixed

The 2026-08-09 entry recorded that `e2rm` produced a multiply-claimed block and left the rootfs
read-only, and the rule became "never delete, write an overriding file instead". Read the source
this time.

`delete_file()` in e2tools `src/util.c` hands every word of `i_block[]` to
`ext2fs_block_alloc_stats(..., -1)`. A **fast symlink** stores its target path inline in that array,
so the target's own bytes are freed as blocks. For the link that started this,
`/lib/systemd/system/serial-getty@.service`, `i_block[10]` is the trailing `e\0\0\0` of `.service` —
**101**. That is the same block the worklog recorded. Words that land out of range print
`Illegal block number`; one that lands in range is cleared with no message at all.

`debugfs`, which this code is derived from, guards the call with `ext2fs_inode_has_valid_blocks2()`.
e2tools dropped it. Reproduced on a fresh 16 MB image, fixed, verified.

A second bug fell out while testing: `e2rm -r` unlinks a directory but never frees it — a
directory's link count starts at 2, `rm_file()` decrements once, so it never reaches zero. Orphan
inode, stale `..`, parent link count too high, leaked block. And `e2ln -s` had never been
implemented, so the image could not gain a symlink either.

| Fix                                   | Where                    |
| ------------------------------------- | ------------------------ |
| symlink delete frees the target bytes | `patches/e2tools/0001-*` |
| `-r` leaks the directory inode        | `patches/e2tools/0002-*` |
| `e2ln -s` "Not implemented yet"       | `patches/e2tools/0003-*` |

`./build-e2tools.sh` builds them into `tools/e2tools/`; `build-image.sh` puts that ahead of `PATH`
and refuses to run without it. The gate asserts every delete leaves the filesystem on the same block
count as an untouched one, because upstream's suite is a single test that never deletes anything.

The workaround is retired: deletion from an image is a supported operation now.

### 2026-08-17 — MAC pinning back on, and the box has a factory LAN_MAC after all

The 2026-08-07 table dropped `mac-pin` here on "all three MACs silicon/cpuid-stable". The 2026-08-15
entry already corrected half of that — `wlan0` lands on `eth_random_addr()` behind the `FE:FD:FC`
driver constant, and its stability is unexplained rather than fused. Pinning is back for `wlan0` on
that basis: a derived address costs nothing and removes a dependency on RNG determinism at probe.

The other half was wrong too. This box's vendor storage is populated — read out of
`backup/h96max/emmc-full.img`, sectors 7168–7679, live copy **version 74**:

| item      | value                      |
| --------- | -------------------------- |
| `LAN_MAC` | `00:ef:00:4a:43:a6`        |
| `SN`      | `YT26050805378`            |
| id20      | `HCYRK3518_c4f3b92e48c6e2` |

`WIFI_MAC` and `BT_MAC` are absent, as on the R69. So `end0` has a factory address that neither the
old `mac-pin` nor the no-pinning decision ever used — the recorded `c4:2a:fe:7e:2f:33` was the
cpuid-derived one.

`firmware/h96max/mac-oui` lists `end0 02:ef:00` and `wlan0 fe:fd:fc`. These are the derivation
fallback only: `rk35xx-mac-pin` prefers the vendor-storage address per interface, so `end0` takes
`00:ef:00:4a:43:a6` and `wlan0` derives. Both prefixes are locally administered, closing the "pick a
per-board OUI policy" item left open on 2026-08-04 — `88:00:33` was the AIC8800's prefix and had no
business on a Seekwave radio, and neither it nor `C4:2A:FE` is registered. `FE:FD:FC` is what the
Seekwave driver itself falls back to; this just makes the tail deterministic.

✅ Confirmed against the box: `00:ef:00:4a:43:a6` is the address printed on the case label. So
`end0` now comes up on its assigned address rather than the cpuid-derived `c4:2a:fe:7e:2f:33` it had
been using since the pinning was dropped.

### 2026-08-25 — two Seekwave driver patches folded into the h96max profile

`research/seekwave-tx-latch-bug/patches/` had three; two ship.

| Patch  | Does                                                         | Ships |
| ------ | ------------------------------------------------------------ | ----- |
| `0001` | re-arms TX BA on a blind timer                               | no    |
| `0002` | detects a silently dropped TX BA session and renegotiates it | yes   |
| `0003` | stops five per-packet `skw_hex_dump()` sites forcing a dump  | yes   |

`0001` is superseded by its own header: it acts without evidence and would renegotiate a healthy
link against an AP that holds a BA session for minutes. It is the only cover for HT-only and legacy
peers — `0002` needs an HE downlink to confirm — but whether the fault occurs there is untested, so
carrying it would ship dead code for an unproven case.

**`0002` moves the root cause out of the firmware.** `skw_setup_txba()` gates on
`peer->txba.bitmap`, set when `ADD_TX_BA` is queued and cleared only on send failure, error status
or `DEL_TX_BA`. A session the firmware drops silently leaves the bit set, so the TID never
renegotiates, loses A-MPDU, loses HE, and the ladder bottoms out at 6.0 Mbit/s. That supersedes the
firmware rate-ladder theory (`cfg[0x25]` probe attempts, the `ctx[0x1a9]` backoff wrap) as _the_
cause — that analysis now only explains why the rate cannot climb back once aggregation is gone. On
by default, `txba_stale_sec=10`.

**`0003`** is the dmesg flood: `skw_hex_dump()`'s `force` flag skips the `SKW_DUMP` check and five
per-packet sites passed `true`, so 1659 of 1678 driver lines over two days were `short skb` while
`/proc/skwifid/log_level` said `dump log: disable`.

Wiring: `firmware/h96max/seekwave-swt6621s/` holds the patches, mirroring the IR driver's
`firmware/common/rockchip-pwm-remotectl-rk35xx/`, and `fetch-seekwave-src.sh` applies every
`*.patch` after the tarball unpacks. h96max-only by construction — that script is called from this
board's `board_stage_dkms` and nothing else.

Both dry-ran and then applied clean against the pinned `b1b15016`; `skw_txba_stale_sec = 10` and the
four `force`-flag sites are present in the fetched tree, `dkms.conf` untouched. 🟡 Neither is
confirmed on a built image yet — next h96max build should show an idle box no longer accumulating
`short skb`, and the latch reproducer recovering on its own.

### 2026-08-25 — deployed the two Seekwave patches, two clean reboots

`rk35xx-deploy art@h96max --no-reboot`, verified, then two reboots.

**A gap surfaced first: `rk35xx-update` could not deliver them.** It hardcoded `$DKMS_IR` and
rebuilt only the IR driver; the Seekwave source was staged solely at image-build time by
`board_stage_dkms`, so a deploy would have installed nothing and the verification would have passed
on the _old_ hand-staged driver. Fixed as data rather than per-board code, since the script already
sources `board.conf`:

```
BOARD_DKMS_FETCH="seekwave-swt6621s-1.0.0:h96max/fetch-seekwave-src.sh"
```

`rk35xx-update` loops those `<pkg>-<ver>:<script>` pairs, refetches into `/usr/src/<pkg>` and
rebuilds. `dkms_rebuild()` stopped hardcoding version `1.0` — name and version now come from the
directory, so `1.0` and `1.0.0` both work. The R69 declares nothing, so the loop is a no-op there.

**Deploy.** All ten file hunks applied, all three modules rebuilt and installed. Checked _before_
rebooting, because this box is Wi-Fi only (`end0` DOWN) and a bad module would have taken the only
link: `txba_stale_sec` present in the freshly built `swt6621s_wifi.ko`, five `force=false` sites in
the built tree, `dkms status` installed.

**Two reboots, both clean.**

|                  | boot 1 (post-DKMS) | boot 2                                   |
| ---------------- | ------------------ | ---------------------------------------- |
| boot time        | 23.0 s             | **18.0 s** (5.3 kernel + 12.7 userspace) |
| `wlan0`          | up, 192.168.1.236  | up, same lease                           |
| `txba_stale_sec` | 10                 | 10                                       |
| `short skb`      | 0                  | 0                                        |
| watchdog         | 1min 29s           | 1min 29s                                 |
| failed units     | 0                  | 0                                        |

Both came back on the rebuilt Wi-Fi driver with the same DHCP lease. Two is not the ten
`board-validation.md` asks for, but it is two more than the open "warm reboot can come up without
`wlan0`" defect predicts.

**This box was already running the patches** — staged by hand during the research work, with one
`stale TXBA` recovery already in its log. The deploy's value was making it reproducible from the
repo instead of from a hand-edited `/usr/src`.

**Also: it runs from SD, not eMMC.** Root is `/dev/mmcblk0p1` on a 56.4 G card; the eMMC is
`mmcblk2` (it owns the `boot0` companion). The board doc's "~12 s" was an eMMC measurement, so 18.0
s is the SD figure, not a regression — `board.md` now carries both. `rk35xx-mac-pin.service` costs
2.4 s of that, which is the interface poll.

The watchdog also went 44 s → 89 s here, which had been pending since the R69 got it on 2026-08-21.

### 2026-08-26 — the full noise patch verified, and the TX-rate diagnostic caught lying

`0003` deployed and rebooted with all three parts live: severity routing, the category masks
(`skw_log()`/`skw_sdio_log()` → `pr_info`), and the two source-level demotions.

|                                   | before  | after, 15 min uptime            |
| --------------------------------- | ------- | ------------------------------- |
| `cp fifo status`                  | ~198/h  | **0** (old rate predicts 50)    |
| `the ---debug---`                 | present | **0**                           |
| skw lines at err/warn             | 18      | 4                               |
| `[SKWIFI6621S STATE]` at err/warn | 15      | 0 — moved to info, not silenced |
| total err/warn                    | 509     | 494                             |

The total barely moves because the `devm_gpiod_put` WARN is ~416 lines of it and is untouched by
this. The skw contribution is what went to near zero.

**`0002` fired on a real latch, unprompted.** Four TIDs renegotiated within a minute
(`stale TXBA, tid: 1/0/4/6`). The four `setup TXBA failed, ret: -1` lines are earlier, during
association churn at 22:44–22:47, not failures of the renegotiation.

**Nearly filed a false alarm off a bad diagnostic.** `/proc/skwifid/chip1.sdio/wlan0` reported
`TX: legacy_rate: 60, nss:1, legacy` for ten consecutive samples over 3.5 minutes, which reads
exactly like the latch. Measured throughput instead: **78.3 Mbit/s uplink** (26 MB in 2.7 s, python
socket to the host — `nc` is not on the box). 78 Mbit/s cannot happen on a 6 Mbit/s PHY rate, so the
field is stale, not live; `data: 0` beside it says the same. It refreshes only when the driver polls
`GET_STA`. `wifi-tx-latch.md` had called that node "better" than `iw` — corrected to say a `legacy`
reading is a prompt to measure, never proof.

### 2026-09-05 — this board's U-Boot is now its own build

> **Held back on 2026-09-06 — this board is still on the shared loader.** What follows is what was
> built, not what ships. See the 2026-09-06 entry below.

Family-wide change made during the H96 Max 3518D bring-up; `docs/uboot.md` has the detail and
`docs/h96max-3518d/worklog.md` the reasoning. `firmware/h96max/uboot.dts` →
`firmware/h96max/uboot.itb` was built and wired through `BOARD_UBOOT` in `board.conf`. The installed
path also changed, from `u-boot.itb` to `uboot.itb` — that half did stick, and `rk35xx-update` drops
the stale name.

Two things it buys here: the eMMC timing now comes from this box's own factory U-Boot DT rather than
`rk3528-generic.dts`, and `CONFIG_ADC` + a correctly-named `saradc` node should make the recovery
button drop U-Boot into Maskrom. 🟡 Neither is tested on this box — the image was rebuilt and
verified offline only, and **nothing was flashed here**.

### 2026-09-06 — held on the shared loader

The per-board U-Boot built yesterday is **not shipped on this board**. `BOARD_UBOOT` points back at
`firmware/common/uboot.itb` — byte-identical (`c13ca928…`) to what this box boots today.

Reason: it would have swapped a known-good, running bootloader for one that had never been booted on
this hardware. The same class of change bricked the H96 Max 3518D twice during its bring-up — first
a missing `dmc` node (`dram_init()` fails), then a missing `otp` node (`misc_init_r()` fails), both
from dropping what `rk3528-u-boot.dtsi` had been supplying. That box has no SD slot and needed
`ctrl+b` at the vendor SPL to come back.

What stays: `firmware/h96max/uboot.dts` and `uboot.patch` remain in the repo as the reviewed source,
and `./build-uboot.sh h96max` still builds it on demand. What changed is only which loader ships.
`build-uboot.sh` with no arguments now builds just the boards whose `board.conf` names their own
`uboot.itb`, so no unused FIT is produced.

**To enable it here**: flash on the R69 first with serial attached, confirm it boots and that the
recovery button reaches Maskrom, then set `BOARD_UBOOT=h96max/uboot.itb` and the `payload.list`
line.

### 2026-09-12 — the hold is lifted, `mode-maskrom` added, FIT built on the host

The 2026-09-06 entry no longer describes the repo. `BOARD_UBOOT=h96max/uboot.itb`, and
`firmware/common/uboot.itb` is deleted — there is no shared loader left to fall back to.

`board.patch` now declares `mode-maskrom = <0xef08a53c>` in the `syscon-reboot-mode` node. ✅ Live
here: `/proc/device-tree/syscon@ff300000/reboot-mode/mode-maskrom` reads `ef 08 a5 3c`, `offset`
`0x70200` (= `0xff370200`). The factory SPL does the handoff — `CONFIG_ROCKCHIP_BROM_HELPER` is
unset in our build and the SPL it produces is discarded, so no U-Boot SPL runs here.

`uboot.itb` is rebuilt by the native macOS toolchain. ✅ Booted twice from the SD at sector 16384.
Measured against the container build on the same box, writing each and rebooting:

|                    | native (`aarch64-elf-gcc` 16.2) | container (bookworm gcc 12) |
| ------------------ | ------------------------------- | --------------------------- |
| dark phase         | 27 s                            | 35 s                        |
| total to SSH       | 46 s                            | 53 s                        |
| kernel + userspace | 15.99 s                         | 15.96 s                     |

Only the `u-boot` image differs (608520 vs 614344 bytes); `atf-1/2/3` and `fdt-1` are
byte-identical. An earlier "96 s" reading was mDNS name resolution going stale across the reboot,
not the box.

**Open gap:** `/usr/local/share/rk35xx/board.dtb` here predates `mode-maskrom`, so the dtb-persist
hook would reinstate a tree without it on the next kernel update. A deploy closes it.

## 2026-09-14 — factory chip images replace the KICKPI K3B build

`SWT6621S_DRAM_SDIO.bin` and `_IRAM_` switch from the KICKPI K3B build to the factory images. The NV
and the RF table were always factory; only the chip code came from another product, adopted because
the factory images assert on the HCI codec reads (`BSPASSERT:hci_tl.c-386`). `0005` answers those
opcodes locally, which removes the reason.

`skw_boot.c` loads this pair for the whole chip, so it is the Wi-Fi firmware too, and `0002` — the
TX BA renegotiation fix — was developed against K3B on this board. Measured after the swap, three
sustained 150 MB uplinks: 64.2, 68.8, 70.1 Mbit/s against a 63.8 Mbit/s K3B baseline. No latch; a 6
Mbit/s latch reads ~1.2. `hci0` comes up with zero `BSPASSERT`.

Reverting is the two blobs; git history holds the K3B build.

## 2026-09-20 — 0005 confirmed load-bearing on this board, and 0x100e is what kills it

Reloaded `skwbt` with `skip_codec_reads=0` to check the patch is still earning its place. It is.
`hci0` stalls at `DOWN INIT RUNNING` and never completes init:

    [SKWSDIO ERROR] skw_sdio2_handle_packet:  bsp assert !!!
    [SKWBT_INFO] btseekwave_hci_hardware_error enter
    Bluetooth: hci0: command 0x100e tx timeout
    Bluetooth: hci0: Failed to read codec capabilities (-110)

repeating, with every subsequent TX failing `-5`. Reloading without the override brings it back to
`UP RUNNING`, `errors:0`.

The assert is on **`0x100e`**, Read Local Supported Codec Capabilities — not on the codec list. With
the override on, `0x100d` is answered locally, the core logs
`Failed to read local supported codecs (-56)` and never proceeds to `0x100e`, which is why the log
shows only `0x100d` intercepted. Cutting at `0x100d` is the cheaper of the two stops; `0x100b` is
the legacy path and defensive.

6.1.115 has no narrower route: there is no codec quirk in `hci.h`, and the one candidate,
`HCI_QUIRK_BROKEN_LOCAL_COMMANDS`, zeroes the whole supported-commands bitmap.

## 2026-10-20 — TVBian: our kernel, our packages, Armbian gone

- `kernel/rk35xx.conf`: `rockchip-linux/kernel` `develop-6.1` at `b79032684247` (v6.1.172), this
  box's Armbian 6.1.115 config as a defconfig. Two `linux-rockchip` patches no longer applied:
  Rockchip had since fixed the remotectl IRQ choice and one of the two stmmac `devm_gpiod_put()`
  sites; rebased to what remains. The Seekwave tree imported under `drivers/net/wireless/seekwave/`,
  its `.nvbin` blobs left out (`patch` takes no git binary diffs). Three build stops, each a
  fragment line: `WERROR` (Seekwave's `SKW_ZALLOC` trips `int-in-bool-context`), `TOUCHSCREEN_FTS`
  (still calls `set_fs()`), `SENSOR_DEVICE` (its `ak8975.ko` clashes with IIO's).
- One-shot boot through a hand-written `extlinux.conf`: our U-Boot's bootstd takes `extlinux` before
  Armbian's `boot.scr`, and the `.tried` rename sent the next boot back to it. 44 s, Wi-Fi −31 dBm
  HE-MCS 11, BT, IR, CEC, VPU nodes; `eth0` (`net.ifnames=0`, was `end0`) `00:ef:00:4a:43:a6` from
  vendor storage by `dwmac-rk`; no stmmac WARN. HDMI `disconnected`: ❓ whether a screen was on.
- The Seekwave chip has its own address: the factory log's `efuse mac: fe:fd:fc:99:08:5f, valid`,
  `phy0`'s permanent address on Armbian too. `mac-pin` had overridden it with `fe:fd:fc:28:fc:8e`;
  retired, `wlan0` came up as the factory's and DHCP moved the box from `.236` to `.217`. Bluetooth
  `FE:FD:FC:99:08:60`, the chip's +1.
- netplan's generator runs its own `netplan-wpa-wlan0.service`, a second supplicant on `wlan0`, so
  masking networkd would not have been enough: its YAML moved aside instead, NetworkManager behind
  the 5-minute fallback; same AP, same address.
- Armbian purged as on the M20, `base-files` back to Debian's, hostname `h96max-h313`. Kept: the
  `aic8800-usb` and `v4l2loopback` DKMS packages, installed by apt and marked manual, not the
  overlay's; they build only once our kernel's headers are installed. Boot 19.8 s to userspace done.
- The `ttyS0` graft reverted on this board and the R69, uart0 and `fiq-debugger` back to stock:
  `console=ttyFIQ0` is now the family default and the 3518D's override is gone. After a reboot
  `/proc/consoles` lists `ttyFIQ0`, `serial-getty@ttyFIQ0` runs, `Registered FIQ tty driver` with
  the stock `-ENXIO` lines; ❓ output on the header, no serial cable on.
- The Seekwave driver asks for each blob by `<name>.<compatible>` first, then the plain name. The RF
  NV variants now ship in `tvb-firmware-swt6621s`, and the board package links
  `SWT6621S_NV_SDIO.h96max-zx,rk3518-tvbox.bin` to `STANDALONE_FDD`: `loaded board firmware`. The
  other blobs still log one `Direct firmware load … failed` each before the plain name loads.
- `kernel/rk35xx-next.conf`: `develop-6.12`'s tip `470f9dccbdc4`, 6.12.69. Per-series copies of
  `bluetooth-hci-h4-serdev` (`asm/unaligned.h` is `linux/unaligned.h`) and
  `net-dwmac-rk-prefer-vendor-storage-mac` (`plat_dat` is devm-managed: nothing to remove); off in
  `rk35xx-next.fragment`, broken on 6.12 and needless here: the vendor's HDMI-input bridges, the
  camera sensors and the `nvp6158` CCTV decoder. Seekwave `0006` for 6.11's void `remove` and 6.4's
  `class_create`; the rkr5.1 AIC8800 does not build on 6.12's cfg80211, Radxa's is the source.
- Booted on 6.12 once, back to 6.1 by `U_BOOT_DEFAULT`: Wi-Fi, BT, IR, CEC, the VPU nodes, nothing
  failed. ❌ `eth0` `86:33:37:fc:84:74`, not vendor storage's; OP-TEE's `-22`, `api uid mismatch`,
  is 6.1's too: our FIT carries no OP-TEE. cpufreq works: `failed to init cpufreq` is a deferral
  before SCMI's clock is up, then `policy0` offers 1200/1416 MHz under `ondemand`, the factory
  table. Not a missing OPP: the `dtbo` partition holds only a `reboot_mode` overlay, and Armbian's
  R69 tree deletes the same seven RK3528 rates.
- Removing the 6.12 kernel failed in the drivers' `postrm`: `depmod` on a kernel already gone. It
  runs only while that kernel's modules remain.
- The 6.12 `eth0` address: 6.12 dropped `sdmmc_vendor_storage`, so `is_rk_vendor_ready()` never
  turns true, the `dwmac-rk` patch's 2 s wait expires and U-Boot's `local-mac-address`,
  `86:33:37:fc:84:74` from the `cpuid` hash, stays. 6.12's RAM backend needs a reserved region only
  Rockchip's U-Boot fills. Fixed a layer down instead: `patches/u-boot/0003` reads `LAN_MAC` from
  `mmc0`'s newest intact `DVKR` copy into `ethaddr`. On the three backups it picks
  `00:ef:00:4a:43:a6`, the R69's `c4:2a:fe:10:51:77` past a stale copy 0, and the 3518D's
  `00:ef:01:1a:be:a0`. The `dwmac-rk` patch is dropped from both kernels.
- Both U-Boot slots written, the old pair kept in `backup/`. The first boot still carried the hash
  address, cause not found; the slots then read back as neither saved build. Rewritten from a clean
  build and checked from the host: `local-mac-address` and `eth0` `00:ef:00:4a:43:a6` on two boots,
  three more on a build that encodes the reader's failing step into `ethaddr`, nothing failed.

## 2026-10-21 — the board id in the tree, and the board's firmware directory

- `firmware_class.path=/usr/lib/tvb/firmware` on the command line; the NV link moved there from
  `updates/`. After a reboot the driver loaded it from there and `wlan0` connected.
- The root compatible was `h96max-zx,rk3518-tvbox`, not the `board-id`. Now
  `h96max-h313,rk3518-tvbox`; the NV link follows, since the Seekwave driver builds its board
  firmware names from it. After a reboot: `board_id from DT compatible: h96max-h313,rk3518-tvbox`,
  `SWT6621S_NV_SDIO.h96max-h313,rk3518-tvbox.bin` loaded, `wlan0` connected, nothing failed.
- The rootfs, an SD card, relabelled `tvbian`, so `tvb-install` takes it as a source; it reached its
  prompt with the eMMC as target, and wrote nothing on `n`.

## 2026-10-22 — U-Boot from the container, then v2026.10

The FIT is now built by `./build.sh uboot h96max-h313` in the build container, no longer on the Mac
and no longer committed. Against the committed `uboot.itb`, the ATF segments and the control tree
came out byte-identical; only U-Boot proper differs, a different compiler's code.

- `v2026.10` (`b6c0e0a8…`) in slot A on its SD card, `mmcblk0`, rebooted: `u-boot,version`
  `2026.10`, back in under a minute; nothing failed, `eth0` on `00:EF:00:4A:43:A6`, the label MAC.
  Slot B then copied from slot A; both read back `b6c0e0a8…`.

## 2026-10-22 — the RK630 PHY driver loads by alias

`tvb-rk630phy.conf` was an overlay leftover: `rk630phy` declares the PHY's ID `0x00441400`, so udev
loads it as the device is replayed. Moved aside and rebooted: the PHY bound to `RK630 PHY` at 12.8
s. The Seekwave modules still need `tvb-seekwave.conf`: none of the three declares an alias.

## 2026-10-22 — the Seekwave drivers load by alias

The three Seekwave modules declared no alias, so `tvb-seekwave.conf` in `/usr/lib/modules-load.d/`
was what loaded them. `patches/seekwave-swt6621s/0007` exports the SDIO id table and adds
`platform:sv6621s_wireless1` and `platform:btseekwave`: the card, present on the SDIO bus before any
driver loads, brings in `skw_sdio_lite`, and the devices it creates bring in the other two.

- Before the patch, with the conf moved aside: `mmc1:0001:1` `sdio:c00v1FFEd6621` on the bus and no
  Seekwave module loaded at 45 s.
- With `tvb-swt6621s-modules` and `tvb-firmware-swt6621s` built locally with `0007` and without the
  conf: `systemd-modules-load` inserted nothing, `wlan0` at 12.8 s, `hci0` up, nothing failed; a
  fallback unit found all three loaded at 60 s.

## 2026-10-31 — FFmpeg's rkmpp on MPP 1.1.0

- MPP `1.1.0` built on the box, `match chip name: rk3528a`; `mpi_dec_test` H.264 1080p 305 fps,
  HEVC 434. FFmpeg 9.0.2's own `rkmppdec`/`rkmppenc` extended rather than nyanmisaka's fork, which
  brings its own device type, NV15 format and RGA filters.
- Unpatched: the first 10-bit frame was a NULL dereference in the filter setup; MPEG-2 frames came
  out of order, MPP's parser taking timestamps in microseconds; `-b:v 8M` encoded at 2.5 Mbit/s,
  MPP's default bounds. `patches/ffmpeg/0020`–`0026`.
- vdpu382 writes no thumbnail alone: the ½ picture follows the full one in the same buffer. AFBC
  with it timed out HEVC and gave no H.264 frames, so scaled frames stay linear.
- A writeback commit to check AFBC content oopsed `vop2_crtc_atomic_flush`, NULL, on a linear NV12
  frame; the process stayed a zombie holding the DRM device until a reboot.
- VP9 profile 2 at 3840x2160, 30 frames from libvpx: the NV15 frames identical to software's
  yuv420p10le, every byte.
- H.264 High 10 at 1920x1080, 30 frames from libx264: NV15 frames identical to software's.
- Resolution probe through FFmpeg, 3-frame clips 1920x1080 to 8192x4320: H.264 8- and 10-bit, VP9
  and profile 2 to 5120x2880, nothing at 7680x4320; HEVC and Main10 to 7680x4320, 8192x4320 wrong
  (34 dB). VP8 right at 1920x1080 only: 2560 and up decode to 6 dB pictures with kernel errors, not
  refused. MPEG-2 and MPEG-4 to 1920x1080, nothing past it. `capture_max_height 1080`: H.264, HEVC
  and VP9 at 4K give 1920x1080, 61–64 dB against software's area scale; 8K HEVC gives 3840x2160, by
  eye identical, 35 dB as the hardware decimates. H.264 and HEVC encode to 8192x4320.
- `ffmpeg/0031`: `mpeg2_rkmpp`, `mpeg4_rkmpp` and `vp8_rkmpp` refuse a stream past 1920x1088 at
  open, "larger than the hardware decodes"; VP8 2560x1440 and MPEG-2/4 above 1080p now fail there,
  1920x1080 decodes as before.
- `ffmpeg/0034`: `mpeg1_rkmpp` and `h263_rkmpp`, MPEG-1 through MPP's MPEG-2 parser: MPEG-1
  1920x1080 75.6 dB, H.263 128x96 to 704x576 70–76 dB, 1408x1152 refused (1152 lines). An
  `mjpeg_rkmpp` built the same way decoded nothing: MPP's JPEG decoder wants an output buffer with
  each packet, its task API, as `mpi_dec_test` drives it; left out.
- 8K H.264 through `rkmppdec`: MPP reports 7680x4320, then ends the stream with no frame; MPP's
  `mpi_dec_test` decodes the same stream. `CmaAllocated` stays at 2.3 MiB in either: MPP allocates
  from the system heap, so the 256 MiB CMA is not the limit. Holding the end of stream until the
  format report, and 24 frame buffers in place of 16, changed nothing; both reverted.

## 2026-10-31 — `rkmppdec` ends the stream early; 8K decodes

- The 8K failure was `rkmppdec`: it set `eos_reached` when it sent the end of stream, so a receive
  that found no frame yet returned EOF. At 7680x4320 MPP is still allocating after the info change.
  With the end of stream 60 frames away, 8K VP9 decoded all 60 and 8K H.264 58: the last picture,
  carried on MPP's end-of-stream frame, was dropped. A flush also left the flag set, so a looped
  input or a seek after the end decoded nothing. `ffmpeg/0035` keeps sent and reached apart.
- With it: H.264 8- and 10-bit and HEVC Main and Main10 to 8192x8192, VP9 profiles 0 and 2 to
  8192x4320; 16384x8640 broken, VP9 8192x8192 broken.
- VP9 first timed at 14 fps at 3840x2160 against `mpi_dec_test`'s 75: the suite's concat input
  probed each copy of the clip, decoding a 4K VP9 frame in software every time. Remuxed into one
  file first: H.264 61, 10-bit 57, HEVC 117, Main10 106, VP9 76, profile 2 67.
- HEVC encode garbles every width tried between 5120 and 8192, at any height: 6144, 7168, 7680 and
  7936 come out at 5–14 dB in most runs; 5120 and 8192 always encode clean. Not the memory clock:
  `dmc` pinned at 786 MHz, 7680 still fails 6 runs in 10; no kernel message. H.264 encode 4K 14 fps
  against libx264 9.8.
- Debian's `ffmpeg` installed for a software reference pulled in 58 packages; removed. The test
  FFmpeg is built on the host with libx264 and libx265, MPP 1.1.0 linked static.

## 2026-11-02 — rename `h96max-h313` to `h96max-3518`

The `h313` id was the Leffot retail label on the case, not the SoC, and it misled: the box is an
RK3518, so the TVBian name now matches. `BOARD_ID`, `BOARD_HOSTNAME` and the package, directory and
build key are `h96max-3518`; `boards/`, `docs/` and `stock/` moved with it, `board.dtb` regenerated.
The DTB `compatible` is `h96max-3518,rk3518-tvbox`, so the Seekwave NV link and `model` follow it in
the same package, and Wi-Fi still loads on a fresh flash.

A box already on `tvb-h96max-h313` migrates rather than being stranded: `board.conf` names
`BOARD_RENAMED_FROM=h96max-h313`, so `board.sh` stamps the new package with `Replaces`/`Breaks` to
overwrite the old one's files, and a last `tvb-h96max-h313` — `package/retire.sh`, versioned past
the old package — only `Depends` on the new, which `apt upgrade` pulls in. The rename is the only
input to that transition, so it publishes once and then fetches. `inputs.sh`, `plan.sh`, `repo.sh`
and `build.sh` learn the `retire` step; `guard.sh` already exempted the move through the shared
`tvb-board` virtual.

"H96 Max H313" survives only as the name on the case (the board's `Name` row and `Leffot H313` alt
name); the Allwinner H313, a different chip, is untouched.

**The same day, finished.** Two parts of the above were not yet true, and one did not work:

- The directories had not moved, and `board.dtb` still said `h96max-h313`: `package/board.sh`
  refuses a `BOARD_ID` that is not its directory, and the transition would have been
  `tvb-h96max-h313` depending on itself. `boards/`, `docs/` and `stock/` moved; `board.dtb` and
  `uboot.dts` regenerated, U-Boot's `model` too; the board's todo, only this rename, dropped.
- An unversioned `Breaks: tvb-h96max-h313` matches the transition too. In a trixie container, old
  board at version 2, new board and transition in a local repo, `apt full-upgrade` kept
  `tvb-h96max-h313` back and never installed the new board. With the transition in epoch 1
  (`plan.sh` numbers it `1:<n>`) and `Replaces`/`Breaks: tvb-h96max-h313 (<< 1:0)`, the same upgrade
  installs `tvb-h96max-3518`, takes the transition to `1:1` and moves the files, the `tvb-board`
  conflict included. The deb's file name drops the epoch.

**On the box, the same day.** The board package at version 3 and the transition at `1:1`, built from
this tree, went on with `dpkg`: `apt` refuses any install while a local kernel, `6.1.172-0~local`,
sits under the release's exact pins. `dpkg -i` took the transition first only on a second run: it
processes the archives in order and refused the board while the old package still matched `Breaks`;
`apt` orders it itself. After the reboot, 42 s: compatible `h96max-3518,rk3518-tvbox`, model
`H96 Max 3518 3518_ZX_V01`, `board-id` `h96max-3518`, hostname still `h96max-h313`, and `wlan0` up
through the renamed Seekwave NV link, the only one left. The previous tree is kept at
`/root/board.dtb.known-good`.

## 2026-11-03 — an install keeps what TVBian does not replace

`preserve-sectors` now lists, one block a line, the idbloader (64–5183), `DVKR`, `SSKR`, `trust` and
the unused stretches; `tvb-install` skips them on the eMMC only. From the SD card, with dumps of
sectors 0–32767 before and after: every window byte-identical, only the GPT (0–5) and both FIT slots
written, the FIT equal to the card's; the eMMC's idbloader is the factory one in all five slots. 6.2
GB in 8 min.

The boot order, measured: the eMMC's FIT set back to the previous build, U-Boot 2026.04, and a
reboot with the card in. The kernel's `/chosen/u-boot,version` read 2026.10, the card's: the SPL
loads the card's FIT before the eMMC's. That the BootROM runs the eMMC's idbloader first follows
from the R69 of issue #6, which booted Armbian's card with ROCK 2F loaders and stopped booting any
card once the same DDR blob was on its eMMC. The eMMC's FIT is 2026.10 again.

## 2026-11-03 — SDR to HDR on the VOP2, `drm-rockchip-vop2-hdr-ext-data-size`

- The RK3528's HDR engine takes its whole register image from the CRTC's `HDR_EXT_DATA`
  (`struct hdr_extend`). Rockchip builds it in `libhdr_params_parser.so`; its SDR to HDR10 and SDR
  to HLG generators, disassembled, are fixed tables plus three numbers: the BT.709 inverse-gamma
  segments, a Q13 matrix per SDR gamut (BT.2087's for BT.709), a uniform saturation gain, and
  `s_fix = −round(k × log10(white))`, white 0.0203 of PQ's 10000 nits (k 1020) or 0.203 of HLG's
  1000 (k 850). Ratios outside 0.5–1.5 fall back to 1.0.
- A generator rebuilt from that, against the library itself on arm64 glibc: 14044 inputs (both
  targets, three gamuts, each ratio 0.5–1.5 by 0.001, 2000 random pairs, out-of-range values),
  byte-identical.
- By writeback, seven colours: gamma 2.2 (not 2.4), BT.709 to BT.2020, SDR white at 203 nits, then
  PQ, or BT.2100's inverse OOTF and HLG. Within one 8-bit code of that model; white 148 PQ, 191 HLG.
- HDR to SDR is not offered for the RK3528: Rockchip's composer logs it unsupported, and the stage
  gives black.
- `HDR_EXT_DATA` had no size check, while the commit reads whichever union member `hdr_type` names
  (DOVI LUTs, the dynamic metadata past Rockchip's own 3108-byte blobs). The patch requires the
  whole 12428-byte struct, as `ACM_LUT_DATA` and `POST_CSC_DATA` already do; it applies to
  `develop-6.12`, and refuses Rockchip's own 3108-byte blobs. Built; not run: `DRM_ROCKCHIP` is
  built in, so it lands with the smoke test.
- `display.py` `sdr2hdr` builds the blob itself: PQ and HLG pass at max 1; the short-blob check
  fails until the patched kernel. Its HDMI PQ and HLG cases need an HDR screen: Rockchip's dw-hdmi
  sends the DRM InfoFrame only for an EOTF the sink's EDID lists.
- The SDR to HDR modes map every plane, a PQ- or HLG-tagged one too. The mixed mode Rockchip's
  library emits for HDR10 to HDR10 (`hdr_type` 1 or 2, `hdrvivid_ctrl` `0x233`, `HDR_BYPASS`) takes
  the bottom plane as the HDR film and maps the SDR planes above it, exact by writeback; the film
  itself comes out black, Rockchip's own blob too, with `POST_BUF_EMPTY`, on this screenless SDR
  output. Open until an HDR screen.

## 2026-11-03 — `display.py` unattended, a synthetic HDR screen

- Headless, `display.py` writes a synthetic EDID to debugfs `edid_override` and forces the connector
  on: 1080p60, RGB only, BT.2020, HDR static metadata for SDR, PQ and HLG. With YCbCr in the EDID
  the output went YCbCr, which the writeback refuses ("YUV2RGB is not supported").
- With no hot-plug signal Rockchip's dw-hdmi skips its InfoFrame update on an HDR change
  (`dw_hdmi_connector_atomic_check` returns at `HDMI_PHY_STAT0 & HDMI_PHY_HPD`); a CRTC cycle after
  each change sets them. Then PQ and HLG at 8 and 10 bits read back EOTF 2 and 3, EC 6; SDR none.
- The four synthetic screens: HDR sent for exactly the EOTFs each lists, nothing for the rest.
- Planes 59 and 75 compose exactly, the video scaled 3x; 3601 paced nonblocking commits in 60 s,
  none refused; SDR to PQ maps the whole output, a PQ video plane included. 16 passed, the
  short-blob case failing until the patched kernel.
- The mixed mode with a real HDR output, the InfoFrame on and BT.2020 RGB: the SDR planes map
  exactly, the PQ film plane still comes out black with `POST_BUF_EMPTY`, under Rockchip's own blob
  too; with no stage the film passes unchanged. The register image, not the screen. After it the VOP
  stays underrunning until a reboot: the black run earlier today was that, not leftover properties.

## 2026-11-03 — the patched kernel, and the display's rating

- `rk35xx` with `drm-rockchip-vop2-hdr-ext-data-size` installed: a short `HDR_EXT_DATA` refused
  `EINVAL`; Rockchip's SDR to PQ and HLG unchanged. Wi-Fi back on the matching module packages.
- `display.py` `rating`, a synthetic HDMI 2.0 screen: 4K60, 4K30, 4K24, 1080p120, 1080p60, 1080p24,
  720p120 and 720p60 sustained, 10 s each with the video at the mode's size, no `POST_BUF_EMPTY`, no
  kernel warning. 4K120 pruned by VP0's 600 MHz dclk, 8K by its 4096 width. Largest 4K60, fastest
  1080p120; 18 passed.
- The kernel ignores an HDMI Forum VSDB under 7 payload bytes: with 6 it kept HDMI 1.4's 340 MHz and
  pruned 4K60 as `BAD` in `dw_hdmi_rockchip_mode_valid`.

## 2026-11-03 — `PREEMPT`, and real-time priority

- `kernel/rk35xx.fragment`: `PREEMPT` from `PREEMPT_VOLUNTARY`, `HZ` 300 as it was, and no
  `RT_GROUP_SCHED`: with it, `cyclictest -p 80` in an ssh session was refused ("Unable to change
  scheduling policy") even as root, the session's cgroup holding no real-time budget, as an audio
  server's threads would be.
- `cyclictest` under `stress-ng --cpu 4 --io 2 --vm 1`, 60 s, every CPU: an ordinary thread's worst
  wakeup 13.3 ms voluntary, 5.3 ms preemptible, the average 94 and 90 µs; a real-time thread's worst
  625 and 409 µs.
- Seekwave `swt6621s`, standalone FDD, under `stress-ng`: `iperf3` to `plex` 4 streams, five rounds
  of 60 s each way, 251–353 Mbit/s up and 242–283 down; five `wlan0` down/up cycles, the link up and
  the gateway answering in 2–5 s; no `scheduling while atomic`, `BUG`, `WARNING` or lockup. The
  driver's `SKW_CMD_GET_STA expect len: 385, recv len: 172` warning, three on the voluntary boot,
  rose with the cycles; its errors held at 3. `display.py` 18 passed.

## 2026-11-04 — lockups panic, a whole-box hang the watchdog resets

- `lib/test_lockup.c` built out of tree against the 6.1.172 tree. `disable_preempt=1` on one CPU, 30
  s, `softlockup_panic` 0: `BUG: soft lockup - CPU#0 stuck for 22s!` 22.7 s in; at 1 the box was
  back 75 s after the trigger, reset about 49 s in.
- `disable_irq=1` on one CPU: `Watchdog detected hard LOCKUP on cpu 2` 23.5 s in, though
  `nmi_watchdog` reads 0 and refuses 1: the other-CPU detector runs from the softlockup timer, the
  sysctl names the perf one. With `hardlockup_panic` 1 the box reset 44 s in; ramoops kept
  `Kernel panic - not syncing: Watchdog detected hard LOCKUP on cpu 0`.
- `disable_irq=1 all_cpus=1`: no CPU left to detect it; the hardware watchdog reset the box 86 s in.

## 2026-11-04 — GBM buffers exported read-only, `mesa/0002`

- A scanout `gbm_bo` (1920x1080 XRGB8888, `SCANOUT | RENDERING`, lima through kmsro): its
  `gbm_bo_get_fd` refused `mmap(PROT_WRITE)` with `EACCES` on Debian's Mesa 25.0.7; Mesa exported
  the dumb buffer without `DRM_RDWR`.
- With `libegl-mesa0`, `libgbm1` and `mesa-libgallium` rebuilt with `0002`: the map takes
  `PROT_WRITE`, and a written word reads back through a second mapping.

## 2026-11-04 — CMA from `BOARD_CMA`, 16 MiB

- In use, `CmaTotal` less `CmaFree` every 50 ms, on `cma=256M`: a 4K60 synthetic screen with a 4K
  NV12 video plane and the interface over it, flipped at a player's pace, while the engine decoded
  8K HEVC with AFBC frames through `hevc_rkmpp`, iperf3 from plex on Wi-Fi: 2.3 MiB, flat at idle;
  1764 commits, 0 refused. A 4K HEVC encode the same. MPP's buffers come from the system heap, and
  every engine has an IOMMU.
- `cma=16M`: pool 16 MiB, idle 2.3 MiB, both loads 2.3 MiB, 1779 commits, none refused; `display.py`
  18 passed. `node cma compatible matching fail` is logged at 256M too.

## 2026-11-06 — UHS back on the SD; the SDIO reset

- DTBs built from the box's own `board.dtb`, `board.dtb.good` kept. `sd-uhs-sdr12/25/50/104`
  restored, nothing else: 30 of 30 warm reboots with the SD root at SDR104, first attempt, no
  `-110`. The repo tree, with them and `power-off-delay-us = <200000>` in `sdio-pwrseq` (from the M2
  Plus): 10 of 10, the SD at SDR104 and the SDIO card at the second clock. 60.0 MB/s raw read at
  148.5 MHz, 1.8 V. Kernel unchanged: the TVE test build of 6.1.172.

## 2026-11-06 — DDC/CI over `i2c-gpio`

- The M2 Plus's graft: the HDMI DDC pins as an `i2c-gpio` bus, `ddc-i2c-bus` on the HDMI node, with
  the canonical `ir_key6` table. DTB `54681668`, the old kept as `board.dtb.preddc`. Hostname set to
  `h96max-3518`, its `BOARD_HOSTNAME`, from `h96max-h313`.
- BOE monitor attached: EDID 256 bytes, `ddcutil detect` Display 1, MCCS 2.2 on `i2c-hdmi-ddc`;
  brightness 100, set 80 and read 80, set back 100. No `ddc read failed` at boot.

## 2026-11-06 — The console in the small font on HDMI

- The console 90x36 on the 2256x1504 monitor: the TV encoder's `TV-1`, sensing nothing, reported
  `connected`, and fbcon sized itself and its font to its 720x576.
- `drm-rockchip-tve-unknown-connector.patch`: `TV-1` reports `unknown`. Kernel rebuilt and installed
  with HDMI unplugged: `TV-1` `unknown`, the console on it at 90x36, as it should be; 141x47 on HDMI
  unchecked here.

## 2026-11-07 — The case label is wrong

- The Leffot unit's case label, "H96 Max H313", names the wrong box. Photos of its board, from the
  owner, show this board's silkscreen, `3518_ZX_V01`: inside is the H96 Max 3518, an RK3518, not the
  Allwinner H313 model. `boards/leffot-h313/alias.conf` lists it, on this board's image.

## 2026-11-07 — Composite off by default, `Composite-1`

- `drm-rockchip-tve-composite-connector.patch`: the TV encoder registers its connector as Composite,
  `Composite-1`, as on every other SoC; `BOARD_CMDLINE` carries `video=Composite-1:d`. With HDMI
  unplugged at boot: `Composite-1` `disconnected`, no console until a screen is plugged.
- `echo on` to its `status`: connected, 720x576i, the console on it at 90x36; `echo off`:
  disconnected again.

## 2026-11-08 — AV out

- The kit's AV cable through the CTIA-to-OMTP adapter, its red and yellow plugs swapped, as the R69
  and H96 Max M2 Plus need: `Composite-1` turned on, the console at 720x576 filling the screen, then
  colour bars with a moving square. A 1 kHz tone on the left and a 440 Hz one on the right, each on
  its own plug.

## 2026-11-09 — RAM type and bandwidth

- `PMUGRF_OS_REG18` `0x1000caa0`: LPDDR3, one channel; DMC 786 MHz. `stress-ng --stream`, 15 s, read
  / write MB/s: 1124 / 749 on one core, 2626 / 1750 on four.

## 2026-11-12 — regression, both kernels; the upstream view

- The model reads `H96 Max 3518 (3518_ZX_V01)`. `board-upstream.dts`, `upstream.py`'s view on
  Rockchip's EVB1, the template the factory tree names, is proven against `board.dtb`: 461 lines.
- `validate.sh` and `reboots.sh` 5 on 6.1.172 and 6.12.69, one tree `a5da3ed3`: the same 51 lines
  each. Wi-Fi 400/402 and 399/401 Mbit/s up/down at 80 MHz HE; BLE scan 32 and 22; no MMC error,
  failed unit or IOMMU fault; every reboot back. The kernels number the SD and SDIO hosts
  differently (`mmc1`/`mmc2` swap); both run SDR104.

## 2026-11-15 — mainline next2 preparation

- Owner requested mainline 7.x exploration on this box; no commits or pushes.
- Added the separate `board-next2.*` factory translation for a first network boot.
- Mainline 7.3.4 and the three ported Seekwave radio modules build.
- The tree compiles; its upstream-view proof reports zero differences. Binding validation reports
  only the board-compatible tuple.
- Kept the proven watchdog, recovery key, LED names and radio reset delay. Display/media and voltage
  scaling are disabled for the first boot.
- Readback: the box runs vendor 6.12.69 from SD, reaches SSH over Wi-Fi only, and has no kexec.
- `build/rebase/h96max-3518-power-baseline.log` records PWM, regulator and GPIO state. MMC owns
  GPIO3_B2 as reset; the vendor radio accesses it after an unsuccessful duplicate request.
- The mainline radio uses a nonexclusive descriptor with the same polarity and raw pin operations.
- Fixed the translation toolkit's early-alias and macro-unit matching; 165 tests pass. Existing
  converted-board output stays byte-identical.
- Preparing installation beside the vendor kernel and tree, with a saved boot menu and rollback
  guard. No mainline boot or regression result yet.

- Installed the new image and radio modules beside the vendor kernels. The vendor DTB hash and boot
  menu are unchanged. Log: `build/rebase/h96max-3518-next2-install.log`.
- Prepared a separate next2 boot entry, initramfs menu restoration and a 180-second guard. Recovery
  access is still required for a pre-root-mount hang; asked before selecting the entry.

## 2026-11-15 — next2 preparation: readback

- 6.1.172 is installed beside the running 6.12.69; both extlinux entries use
  `/usr/lib/tvb/board.dtb`, the vendor tree.
- `board-next2.*` translated from `boards/h96max-3518/factory_board.dts`; no sibling board's
  settings copied. Semantic diff: `build/rebase/h96max-3518-next2-semdiff.txt`; boot options:
  `build/rebase/h96max-3518-boot-options.log`.
- `board-next2.patch` applies with zero fuzz; the rebuilt DTB compares canonically identical.
- The `tvb-next2` entry takes its arguments from the saved vendor entry, plus `ttyS0,1500000n8`,
  `keep_bootcon` and `clk_ignore_unused` for the first headless boot.

## 2026-11-16 — first next2 boot attempt

- Owner confirmed the 3518 boots from SD; proceeded with the prepared headless test entry.
- Before reboot: vendor 6.12.69 running, original boot menu and DTB hash intact, rollback guard
  enabled. The next2 image and initramfs were present.
- Selected the separate next2 entry and issued an explicit reboot.
- SSH has not returned under the normal hostname, its mDNS name or the avahi collision name.
- No boot log is available yet; an early boot failure and a radio failure remain distinct
  possibilities. Do not count the kernel as booted.
- Host monitoring: `build/rebase/h96max-3518-next2-boot-watch.log`; reboot command:
  `build/rebase/h96max-3518-next2-reboot.log`.

- The 260-second monitor expired without a confirmed next2 boot or vendor fallback. Asked for one
  power cycle before an SD recovery. No further reboot has been scheduled.
- Checked the built configuration: SCMI SMC, pinctrl/GPIO, DW MMC, regulators, ext4, UART and
  watchdog are built in. RK3528's pinctrl driver accepts the factory drive-level encoding.

- Owner power-cycled the box. SSH still did not return. Requested the SD card on the host to restore
  `/var/lib/tvb-next2/extlinux.before` and inspect persistent logs.
- No external disk is attached to the host yet. No further kernel or tree change was made.

## 2026-11-16 — SD recovery completed

- Identified the built-in reader's 62.2 GB card as `/dev/disk14`, partition UUID
  `2f63de46-cb7c-4252-86bc-5e9881db7666`; its board ID is `h96max-3518`.
- macOS denied this app raw-device access even through the administrator helper. The owner ran the
  scoped recovery script in Terminal. Journal and pstore copies are in
  `build/rebase/3518-sd-recovery/`.
- The failed menu still selected `tvb-next2`; the initramfs restoration hook had not completed.
- The first e2cp reported failure on `/dev/rdisk14s1`. Readback through `/dev/disk14s1` found the
  vendor menu already restored. The buffered-device pass verified it byte-for-byte, checked the
  filesystem clean and ejected the card. No filesystem-repair finding.
- The journal contains no recorded 7.3 boot. The saved panic dump contains vendor MPP activity and
  is historical; it does not diagnose this attempt.
- Owner reinserted the card and powered on. SSH confirms `6.12.69-tvb-rk35xx`, original vendor DTB
  hash, preserved boot menu and no failed systemd units. Recovery is complete.
- Installed next2 image marker and test-tree hash match the intended files. No further reboot.
- Requested availability of a 3.3 V UART adapter for the next diagnostic boot.

## 2026-11-16 — First serial mainline boot

- Captured `build/rebase/h96max-3518-next2-serial-01.log` at 1500000 baud.
- Vendor remains the menu default; selected next2 once over serial.
- Linux 7.3.4 panicked at 0.47 seconds in deferred probing, with `clk_gate_endisable` in the trace
  and a synchronous external abort followed by an asynchronous SError.
- Earlier output reports a duplicate `fe480000.sram` device and a power-domain clock acquisition
  returning `-EPROBE_DEFER`; clock cleanup also warns in `__clk_put`.
- Owner power-cycled; SSH confirms vendor 6.12.69 and no failed services.
- Added the imported SRAM node's label so the translator merges the factory SRAM there.
- First-boot policy now keeps decoder power-domain 5 disabled, as mainline describes it.

- Corrected DTB SHA256: `8f42926c8b6c576ea8b08d57eb1d9e90e851ac15a8c949f5484662cff75cd653`.
- Single-CPU retry removes the duplicate SRAM warning but still panics at 0.74 seconds.
- The first abort is now visible: `regmap_mmio_read32le` reads PMU offset `0x1120` from
  `rockchip_pmu_set_idle_request`, called by `genpd_power_off_work_fn`. A subsequent deferred-probe
  clock operation raises SError.
- Cleaned trace: `build/rebase/next2-single-cpu-clean.log`. The board needs a power cycle; vendor
  remains the default. Power-domain shutdown is the next diagnostic target.

## 2026-11-16 — Post-mortem

- Wrote `research/rk3528-mainline/postmortem.md`: observed failures, recovery limits, agent
  omissions and proposed bring-up procedure changes.
- Root cause remains open; the PMU access trace identifies a failure site, not its cause.
- No reboot, deployment or bring-up guide rewrite in this pass.

## 2026-11-16 — Power-domain policy diagnostic

- Vendor 6.12.69 recovered after the owner’s power cycle.
- Compared cached vendor 6.12 and mainline power-domain sources. Both use PMU ack offset `0x1120`;
  the vendor marks all RK3528 domains always-on, mainline does not.
- Added only `pd_ignore_unused` to the corrected single-CPU test. It still aborts in
  `genpd_power_off_work_fn` and panics at 0.73 seconds. The parameter skips the generic late-init
  unused-domain pass, not every runtime shutdown.
- Serial evidence: `build/logs/h96max-3518/20261116-pd-ignore-unused.log`.
- Added a diagnostic patch applying `GENPD_FLAG_ALWAYS_ON` to RK3528 domains; build pending.
- Owner power-cycled during the build; left vendor as default.

- Diagnostic kernel build passed; installed Image SHA256 matches build output:
  `63c6ccd75ee56db027d7432ad70f6b7958fedf607f7de357f33931870c3deffa`.
- Preserved the previous experimental image/initrd under `/var/lib/tvb-next2/`.
- Verified the menu byte-for-byte against the pre-install menu, vendor default `l0`, and the
  root-mounted rollback hook in the rebuilt initramfs.
- Rebooted for one-time serial selection, with unchanged DTB and diagnostic arguments.

- The always-on diagnostic reaches systemd and a `ttyS0` login prompt. Root is the SD filesystem,
  mounted at 4.02 seconds. Serial SysRq remains responsive past 250 seconds.
- SDIO controller `ffc20000.mmc` fails to initialize its non-removable card; no SSH. SysRq task
  output shows NetworkManager, wpa_supplicant and sshd running.
- This establishes a boot outcome difference with the domain policy, not the underlying PMU fault’s
  cause or a complete boot/network regression pass.
- The guard had not returned the box by 250 seconds. Used serial SysRq sync, verified completion,
  remount read-only, verified completion, then reset. No human power cycle.
- Log: `build/logs/h96max-3518/20261116-domains-keep-on.log`.

- Vendor 6.12.69 is back over SSH, with no failed units. Saved the mainline journal to
  `build/rebase/next2-first-userspace-journal.log` (boot `bc56a856d4864ee1b83b71fd1783e997`).
- Journal correction: the guard starts at 96.18 seconds, after a missing `zram0` device times out.
  Its reboot deadline was about 276 seconds; serial reset was at 267.66 seconds. This run does not
  show the guard failing its timer.
- Radio module aliases cover SDIO IDs only. The platform boot driver is registered after SDIO
  discovery, so exporting its OF table alone would not fix the missing card.
- Next blocker: SDIO enumeration; collect mainline GPIO, clock and MMC state before changing it.

## 2026-11-16 — Regression goal and SDIO diagnostics

- Owner set the goal to get next2 passing the regression suite; no commits or pushes. Post-mortem
  procedure changes remain deferred.
- A one-boot `systemd.debug_shell=ttyS0` with the regular serial getty masked provides early root
  access. Verified mainline release and vendor menu default before accepting the boot over serial.
- Mainline `ffc20000.mmc` rebind repeats the missing-card failure. Manual `modprobe skw_sdio_lite`
  returns `ENODEV`, waiting for a card rather than loading firmware.
- Pinmux readback matches this board’s factory SDIO1 bus and GPIO3_B2 reset routing. Captured GPIO
  and clock state under `/var/lib/tvb-next2/`, copied to `build/rebase/`.
- Kernel lacks tracefs and dynamic debug. Added tracing and dynamic debug for the next MMC command
  trace, plus the missing font, lockup detectors and zram baseline.
- First config check caught mainline’s integer `CONFIG_BOOTPARAM_SOFTLOCKUP_PANIC`; corrected `y` to
  `1`. Config now matches; compilation continues.
- Returned to vendor with `systemctl reboot` from the mainline shell. No human action.
- Staged unchanged `tools/validate/box.py` for a serial-driven system regression run.
- Working-vendor GPIO/clock baseline: `build/rebase/next2-vendor-sdio-comparison.log`.
  CPU/voltage/MMC baseline: `build/rebase/next2-vendor-cpu-mmc-baseline.log`.

- Prepared `pmdomain-clear-failed-clock.patch`: clear the failed `of_clk_get` entry before
  `clk_bulk_put` sees it. Mainline’s deferred clock probe currently taints the kernel, which fails
  the system suite. Patch is not selected yet.
- Linux 7.3.4 `checkpatch.pl --strict --no-tree`, with its spelling and const-struct tables, reports
  zero errors, warnings or checks. Runtime verification remains open.
- The tracing kernel build remains live; no build restart or input change was made.

## 2026-11-16 — First mainline regression output

- Tracing kernel build and install passed. Image hash:
  `f94ec4a517b4b33e98cccaecfe5f476abb692010f77b24fd14774171996da790`.
- `CONFIG_ZRAM=m` removes the missing-device startup wait; the system suite reports no failed units
  and no missing baseline configuration.
- Ran unchanged `box.py --profile short --suite system,storage,input` through serial. RAM
  verification, fio, USB errors, recovery key and LED driving complete.
- Failures: warning taint 512, unbound OP-TEE/radio/SPDIF nodes, missing radio modules, and failed
  SDIO enumeration. Output remains on the SD at `/var/lib/tvb-next2/tracing-regression.txt`, pending
  host collection.
- MMC trace shows CMD5 and CMD52 returning `-ETIMEDOUT` without a response at every initialization
  frequency. Data transfer and firmware loading have not begun.
- GPIO stack traces identify the reset-controller path: `pre_power_on` calls
  `reset_control_deassert` then `reset_control_assert`, followed about 12 ms later by
  `post_power_on` deassert. This creates an enable pulse during the intended off sequence. It is a
  candidate cause, not yet a verified fix.
- `CONFIG_RESET_GPIO=m` selects that path. Source inspection shows disabling it makes the optional
  reset request return NULL and selects the legacy GPIO array.
- Added the checked clock-cleanup patch to next2; its build passes. Runtime check next, followed by
  a separate legacy-GPIO reset test.
- Reset traces are `/var/lib/tvb-next2/sdio-trace.txt`, `sdio-gpio-trace.txt` and
  `sdio-gpio-stacks.txt`. Serial log: `build/logs/h96max-3518/20261116-sdio-tracing.log`.

## 2026-11-16 — Clock cleanup verified, four CPUs online

- Clock-cleanup Image hash: `0c327380419f4c710e2db326bf363ece84aec09451396b565aad7f236afd588a`.
- Booted with `CONFIG_RESET_GPIO=m`, unchanged DTB and command line. The same clock acquisition
  defers, but `/proc/sys/kernel/tainted` is `0` and no `__clk_put` warning appears. SDIO enumeration
  still fails.
- Mainline reports no cpuidle driver. Brought CPUs 1, 2 and 3 online separately; each returns and
  `/sys/devices/system/cpu/online` becomes `0-3`. CPU clock is 408 MHz. This is hotplug evidence,
  not a four-CPU cold-boot or DVFS result.
- Started unchanged short `system,cpu` suites; results pending.
- Prepared a separate `CONFIG_RESET_GPIO=n` diagnostic build. Source confirms the optional reset
  request returns NULL, selecting MMC’s existing GPIO-array fallback.
- The first tracing regression and reset traces have been collected into `build/rebase/`.

- Four-CPU short `system,cpu` run completes: no taint, no missing baseline config, no failed units;
  RAM verification passes. The CPU load reports 50 C maximum over 15 seconds. The frequency ladder
  is absent, as expected with DVFS still disabled.
- `CONFIG_RESET_GPIO=n` diagnostic builds successfully. Image hash:
  `964960f50667230f1e246d3925ea10b0af77395c3dbfa8eaf8e25a1e39cfb84b`.
- Returned to vendor for installation. The upcoming test changes only the reset controller selection
  relative to the warning-free kernel.

## 2026-11-16 — Legacy reset and chip-wake ruled out

- The first legacy-reset boot never ran: the serial session ended before the menu choice, and the
  menu timed out into vendor. Serial log: `build/logs/h96max-3518/20261116-legacy-reset-2.log`.
- The menu prints `5:<TAB>TVBian…`; a selector must match the entry text, not `5:TVBian`.
- `CONFIG_RESET_GPIO=n` (Image `964960f5…`) boots to the debug shell. `mmc1` still reports
  `Failed to initialize a non-removable card` at 4.75 seconds. The reset-pulse hypothesis is wrong.
- Vendor holds GPIO3_B4 (`HOST_WAKE_WL`) high; mainline leaves it low. Holding it high with
  `gpioset` and rebinding `ffc20000.mmc` gives the same failure at 400, 300, 200 and 187.5 kHz.
- Mainline muxes GPIO1_C3 to `clkm1-32k-out` with `clk_32k` enabled. SDIO1 pin pull and drive match
  the factory tree. Neither tree has I/O-domain nodes.
- Still open: the factory host takes `ciu-drive`/`ciu-sample` from `grf_cru`, mainline from `cru`;
  and whether the radio is powered at all during CMD5. A scope or multimeter reading on GPIO3_B2
  during the mainline attempt would settle the second.
- The boot guard returned the box to vendor at 194 seconds; no human action.

## 2026-11-16 — SDIO: pins, clocks and enable timing match vendor

- The SD slot runs SDR104 on mainline with the same `cru` phase clocks, so the factory `grf_cru`
  clock source is not the SDIO difference.
- Vendor's second `clk_32k` user is HDMI CEC, not the radio. Vendor and mainline `pwrseq_simple` run
  the same GPIO sequence; `dw_mmc-rockchip` differs only in tuning.
- Pin configuration of GPIO3_A4–B5 and GPIO1_C3 matches vendor: pull, 12 mA drive, mux. Captures:
  `build/rebase/vendor-sdio1-pinconf.txt`, `build/rebase/next2-sdio1-pinconf.txt`.
- Sampling GPIO3_B2 during a rebind shows the enable high about 250 ms per attempt, low between.
- `post-power-on-delay-ms = 1000` (DTB `7b40c3b5…`, test copy only) stretches each attempt to 1.45
  seconds; CMD5 still gets no response. Original next2 DTB `8f42926c…` restored.
- Reading GPIO1_C3's input register on vendor gives a constant high, so it cannot show whether 32
  kHz is on the pad. A scope on GPIO1_C3 and GPIO3_B2 during a mainline attempt is next.

## 2026-11-16 — SDIO found: the radio's PCM pins

- Raw IOMUX readback (`build/rebase/vendor-iomux.txt`, `next2-iomux.txt`) differs only at
  GPIO3_B5–B7: vendor function 1, mainline GPIO. The SDIO bus, reset and 32 kHz pins match.
- Those pins are `i2s0m0`, SAI0's pins; the factory SAI0 feeds `bt_sco`, the radio's PCM. Mainline
  has no SAI0 node, so the translation dropped it and the pins kept their pull-downs.
- Adding the four `i2s0m0` groups (bias off, as factory) to `sdio-pwrseq`'s `pinctrl-0`:
  `mmc1: new UHS-I speed SDR104 SDIO card` at 2.52 seconds, on two boots. `skw_sdio_lite` and
  `skwbt` load; `wlan0` associates and takes an address.
- The change lives in `build/rebase/prepare-next2-tree.py`; `board-next2.dtb` is `f1478272…`. The
  upstream proof reports zero differences.
- Ruled out on the way: pin pull and drive, the SDIO phase registers (`vendor-mmc-grf.txt`,
  `next2-mmc-grf.txt`), the MMC core's rescan path and `dw_mmc` power handling.

## 2026-11-16 — next2: reloads, taint, first full suite

- Wi-Fi reloads failed because `cfg80211` was a module: `modprobe -r` dropped it with the driver,
  and the running `wpa_supplicant` fell back to wext. `CONFIG_CFG80211=y` and `CONFIG_RFKILL=y`, as
  vendor: `wifi.reloads 1/1 back`.
- Seekwave `0011` (no `IRQF_ONESHOT` without a thread) and `0012` (`WQ_PERCPU`): `tainted 0`.
- Full `default` profile (`build/rebase/next2-full-1.txt`): new against vendor are `spdif-out`
  unbound (`CONFIG_SND_SOC_SPDIF=m` staged, not built), Generic PHY on the integrated PHY (todo),
  GPU disabled (`glmark2.score failed`), no RTC to wake s2idle, and `soak.jobs 0 1 0`.
- `soak.warnings` is the known short `SKW_CMD_GET_STA` reply, 179 times in 30 minutes.

## 2026-11-16 — next2: GPU, display, and a one-shot boot that works

- The serial-free one-shot never restored the vendor menu: klibc `mount` needs a device and a
  directory, and the initramfs has no `cp`. The hook now remounts with `"$ROOT" "$rootmnt"` and
  copies with `cat`; a next2 boot came up with `default l0` already restored.
- GPU, VOP2, HDMI and its PHY enabled; the GPU without its OPP table, at the assigned 300 MHz.
- `rockchip-drm` bound nothing: the translation drops the factory `display-subsystem` (no base
  node). Folded the node into `arm64-dts-rk3528-media-display.patch`, as upstream SoC dtsi files
  carry it. `card0` with `HDMI-A-1`; no sink attached.
- `glmark2.score` 111 (vendor 57, 91). Two planes against vendor's four; no Writeback or Composite
  connector. `build/rebase/next2-display-gpu-1.txt`. next2 DTB `5b403ee6…`.

## 2026-11-17 — glmark2: next2 against vendor

- Same suite, same rootfs, both on `lima`: next2 111, vendor 57 (`build` 169 against 92).
- Vendor devfreq asks 700 or 800 MHz; pinned at either, `build` gives 93 FPS both times. The
  requests do not reach the core. Clock readback says 300 MHz on both kernels, cached; the real
  vendor rate is unmeasured. next2 assigns 300 MHz and has no devfreq.

## 2026-11-17 — dEQP: next2 renders as vendor does

- `build/out/validate/deqp_3.2.11.0+tvb2` (Nov 8) depended on `libegl-dev`, which pulls Debian's GLX
  against our Mesa: it cannot install. Rebuilt from the current recipe: `deqp_3.2.11.0+tvb0~local`,
  runtime depends only.
- `gpu.py --gpu lima --fraction 20`: next2 and vendor both 832 pass, 22 expected fails, 18 skips, no
  unexpected failure. The glmark2 lead is real. `build/rebase/next2-deqp.txt`, `vendor-deqp.txt`.
- next2 took 2:34 against 1:04; its CPU-bound cases run 2.5–3× slower, and the 3D-texture
  combination timed out once at 60 s (a flake): the CPU sits at 408 MHz with no DVFS.
- `spdif-out` binds to `spdif-dit` with `CONFIG_SND_SOC_SPDIF=m`.

## 2026-11-17 — next2: CPU DVFS on the shared rail

- Vendor exposes 1200 and 1416 MHz only (`build/rebase/vendor-cpu-rail.txt`): 900.70 and 914.35 mV,
  PWM 1700 and 1850 of 5000 ns, inverse. The factory bins 1416 MHz L0–L4 by PVTM; this unit is L4.
- The translation merged mainline's RK3528 table: next2 offered 1608–2016 MHz, which an RK3518 must
  not run, and 1416 MHz at 900 mV, under this unit's vendor voltage.
- next2 keeps the factory's two OPPs, 1416 MHz at L0 (962.5 mV) for any bin. Mainline's
  `pwm-regulator` duty, in whole percent, matches vendor at 1200 MHz to the nanosecond.
- Readback (`next2-cpu-rail.txt`): 900.70 mV at 1200, 964.40 mV at 1416, as computed. The `cpu`
  suite: ladder `1200@900 1416@964`, 52.5 C over 60 s on four CPUs, no throttling, no warning.
- `maxcpus=1` dropped from the next2 entry: four CPUs boot cold. next2 DTB `075bdb0e…`.

## 2026-11-17 — next2: hardware decode through rkvdec

- `vdec` and `vdec_mmu` enabled; no power domain, as the dtsi patch describes. `video0: rkvdec`
  offers `S264` and `S265`. next2 DTB `7186bb1d…`.
- The proof flagged `sram` renumbering as a difference: `tools/dtxpy/references.py` now knows `sram`
  as a bare phandle. 169 dtxpy tests pass; other boards' translations byte-identical.
- `video.py` had no mainline Rockchip engine: borrowing `sunxi` counted Cedrus interrupts, so every
  hardware decode read `software`, and its `VP9F` format query crashed the box script, read as a
  hang. New `rkvdec` engine: `video-codec` interrupts, H.264/HEVC formats, no JPEG, no MPEG-1.
- Decode, clean (`build/validate/video/h96max-3518-next2-7.3.4.json`): H.264 ≥ 4080x4080, 24 fps to
  5120x2880; interlaced H.264 1080p at 222 fps; HEVC ≥ 8192x4320, 24 fps to 7680x4320. 10-bit H.264
  and HEVC refused; VP9, VP8, MPEG-2, MPEG-4 and H.263 refused, Hantro not enabled.

## 2026-11-17 — next2: Hantro, GPU clocks, throughput

- Hantro VDPU2 (`rockchip,rk3568-vpu` at `0xff7c0000`, PD_VPU) folded into the dtsi patch: MPEG-2
  1080p at 73.8 fps, VP8 1080p at 59.9 fps; the vendor's GRF write is not needed. VP8 past 1080p
  decodes broken instead of refused.
- SCMI advertises the GPU core at 200–800 MHz but holds it at 300 MHz on both kernels; asking 500 or
  600 MHz changes nothing, and pinning 700/800 MHz hung the box (watchdog back to vendor). GPU DVFS
  is out again.
- `ACLK_GPU_MALI` at the vendor kernel's 498 MHz instead of 297: glmark2 116 (from 111); dEQP still
  832 pass, 22 expected fails, in 59 s. CPU cooling map restored; next2 DTB `49151b97…`.
- DDR runs at 786 MHz on both kernels, fixed by firmware; rkvdec at the factory's 340/600 MHz.
- Wi-Fi down/up 236/243 Mbit/s at 1416 MHz, 229/223 under schedutil; vendor 233/225 the same hour.
  The SDIO bus matches vendor (SDR104, 198 MHz, phase 263); the limit is the iperf path.

## 2026-11-17 — next2: feature parity, first batch

- Baseline (`build/rebase/next2-full-2.txt`): beyond known issues, only the PHY, untestable link (no
  cable) and suspend (no RTC, as vendor).
- USB3: `usb@fe500000` was disabled (the factory names it `dwc3@`, so its status never mapped); host
  mode as factory. xHCI SuperSpeed root hub at 5000M.
- Audio: SAI2 + codec (`asoc-rk3528-codec.patch`, W132D's import; `pa-ctl-gpios` restored), SAI3 +
  HDMI, S/PDIF (`rk3568-spdif` fallback node), each card named as vendor's. Every card plays 3 s in
  3.01–3.07 s at 44.1 and 48 kHz; HDMI multichannel needs a sink.
- IR: the 3518's remote is the H313's, button for button; keymap `rc-h96max-3518`
  (`media-rc-keymaps-h96max-3518.patch`), `gpio-ir-recv` on GPIO4_C6, `/dev/input/ir-remote` by a
  new rule. Decoding needs `CONFIG_IR_NEC_DECODER`, built next.
- RNG (`rk3576-rng` fallback, SCMI clock): `rockchip-rng` current. DDC moved to `i2c2` for DDC/CI:
  `/dev/i2c-2`; untested without a sink. CEC adapter present, no sink.
- Ethernet: `net-phy-rockchip-rk3528-fephy.patch`, vendor's T22 tuning with a fixed threshold and
  OTP `txlevel`; binds as `Rockchip RK3528 integrated FEPHY`. Link untested without a cable.
- JPEG: Hauer's posted v7 driver; `rockchip-jpegd` registers.
- 10-bit: rkvdec offers NV15, but Debian's 6.12 headers lack `V4L2_PIX_FMT_NV15`, so ffmpeg9's
  `v4l2request` never knew it. `patches/ffmpeg/0045` defines it; build pending.

## 2026-11-17 — next2: power domains, boot arguments, 10-bit, planes

- `pmdomain-rockchip-skip-qos-idle-only.patch` (Daniel Bozeman, posted) replaces the keep-on
  diagnostic: idle-only domains get no QoS save or idle request, where the PMU faulted. Its
  companion, skipping a deferring domain, left `PD_GPU` unregistered (lima `-110`); not carried.
  With the fix alone the controller defers once, every domain registers, lima probes.
- `pd_ignore_unused`, `clk_ignore_unused`, `keep_bootcon`, the debug shell and the masked getty are
  off the next2 line: genpd and the clock framework disable what is unused at 1.0 s; Wi-Fi, GPU,
  audio, video and USB3 all come up.
- VOP2 Esmart1/Esmart2 on VP0 from vendor's data, folded into `drm-rk3528.patch`: four planes.
- 10-bit: with `patches/ffmpeg/0045` rkvdec decodes H.264 10-bit to 6144x3456 (61 fps at 4K) and
  HEVC Main10 to 7680x4320 (93 fps at 4K), NV15 kept as DRM frames; `video.py`'s `rkvdec` engine
  checks them by frame count, as `rkmpp`'s.
- IR: NEC decoder built; `rc0` enables `nec`.
- next2 pinned to v7.3.4's commit on the GitHub mirror: a stable bump to 7.3.5 renamed the release.

## 2026-11-17 — next2: encoder, composite, writeback

- Encoder: Golle's posted RKVENC front end with a new VEPU540C H.264 back end (`media-rkvenc-*`),
  register images matching MPP's over 1,073 cases. `rkvenc` registers; `h264_v4l2m2m` passes 720p
  and 1080p at 47.3 and 47.5 dB, refuses past 1920x1088. No HEVC; MPP encodes past 1080p.
- VP1 with Esmart3, BT.656 routing, a TVE driver and a VOP2 writeback connector
  (`drm-rk3528-vop2-vp1`, `-bt656`, `drm-rk3528-tve`, `-vop2-writeback`). VOP, HDMI and TVE bind
  into one card: Composite-1, HDMI-A-1, Writeback-1, as vendor.
- `display.py`: composite PAL and NTSC modes set on a CRTC (vendor: no CRTC takes them); PAL
  writeback reads back black, the known RK3528 limit; NTSC writeback refuses every format. HDMI
  sections skip for no active CRTC, on vendor too.

## 2026-11-17 — the mainline tree beside the vendor one; per-SoC values out of shared code

- Upstream offers no newer base: torvalds master and linux-next carry 7.3.4's `rk3528.dtsi`
  unchanged; Kwiboo's RK3528 branch adds only VDPU2, tsadc and SFC.
- The next2 tree moved to `boards/h96max-3518/next2/` (`board.conf` with only the DTB bases, a link
  to the factory DTB). `build-dtb.sh` builds it like any board: the result is byte-identical to the
  hand-generated tree (`3d58dd4a`), and every other board's tree unchanged.
- The vocabulary is now `kernel-rk3528-vendor-6.1.translate.conf`, named by its source;
  `build-dtb.sh` and `upstream.py` apply a translation only where the target differs from the
  source, so the vendor tree stays untranslated.
- Display patches: the writeback AXI ids, the TVE's GRF register, standards, luma filter and DAC
  defaults move into per-SoC data; the RK3528 overlay routing is a table, not a switch. The Esmart3
  case had landed in RK3568's function by patch fuzz; the stack now applies at fuzz 0.
- The display suite's compose check failed with ENOMEM on a dumb buffer: next2's VOP had no IOMMU,
  so it allocated from the 16 MiB CMA pool. The factory tree has one, `iommu@ff847e00` (v2, SPI 109
  shared with the VOP); added to `arm64-dts-rk3528-media-display.patch` and enabled in
  `next2/board.patch` (tree `e955fe2e`). The box booted it and never came back: no SSH, ping or mDNS
  for 15 minutes. Serial detached, so the hang's point is unknown. The tree before it, `3d58dd4a`,
  is saved on the box as `/var/lib/tvb-next2/board-next2.3d58dd4a.dtb`.

## 2026-11-17 — glmark2 off a headless box: void

- Every `glmark2` score taken with no screen plugged in is void: next2 111 and 116, vendor 57 and 91
  beside them. The suite forced HDMI on without an EDID, so the mode scanned out through the run was
  whatever each kernel fell back to, and next2 likely scanned nothing at all. The near-doubling was
  memory bandwidth, not the GPU. dEQP stands: 832 passes on both kernels say next2 renders
  correctly, not faster.
- Like for like, a synthetic 1080p60 screen through `edid_override` on next2: M2 Plus 39, 3518D 38.
  Vendor on a real 1080p screen: 43–50. The `ACLK_GPU_MALI` 498 MHz choice rested on the void
  numbers.
- The power cycle did not bring it back: the menu still read `default tvb-next2`. The IOMMU tree's
  boot hung before root mounted, so the initramfs hook never restored the vendor menu, and every
  reset re-entered the same boot. Recovered from the SD on the host with `e2cp`: the saved
  `extlinux.before` (`default l0`) back as the menu, `board-next2.3d58dd4a.dtb` back as
  `board-next2.dtb`; both read back identical, `fsck.ext4 -n` clean. The journal on the card ends at
  08:19, before the hung boot.
- Ethernet on next2, with a cable now: the RK3528 FEPHY driver binds,
  `Link is Up - 100Mbps/Full - flow control rx/tx`, iperf3 93.8 Mbit/s each way against the host,
  vendor's wire speed. Tree `3d58dd4a`, the encoder/TVE kernel.

## 2026-11-18 — next2: its own tree again

- `boards/h96max-3518/next2/` back, generated from this board's factory tree like the others; it
  replaces the hand-built `3d58dd4a`. Against that one: PVTM data and the trim cell, the GPU held at
  300 MHz, `vop_mmu` still disabled, and the keymap `rc-h96max-m2-plus`: this remote's NEC address,
  `0x4040` in the factory tree, is the M2 Plus's and the 3518D's.
- Back on vendor 6.12.69 for the install; the next2 boot waits for the kernel with PVTM report-only.
- Installed from vendor (the live menu held an old `tvb-next2` entry: the saved vendor menu is the
  live one without it) and booted once: `pvtm 1520 at 1416000 kHz, 950750 uV`, bin 4, reported, not
  applied. Root mounted, the vendor menu restored; `power_allocator` with a cooling device; the
  analog, S/PDIF and HDMI cards; USB3 at 5 Gbit/s; the IR receiver on NEC; Ethernet and Wi-Fi up; no
  failed unit.

## 2026-11-18 — next2: the VOP IOMMU hang, on serial

- Serial on the UART0 header at 1500000 baud. Test boots run from an extra menu entry chosen at
  U-Boot's prompt (`prompt 1`, `timeout 300`), the default left on vendor.
- The tree with `vop_mmu` enabled hangs silently: no line after `rockchip_drm_init` starts
  (`initcall_debug`, `ignore_loglevel`, `drm.debug=0x1e`, IOMMU and VOP2 `dyndbg` all quiet).
  `rockchip,disable-mmu-reset`, which mainline already reads as the vendor does (skip the forced
  reset), changes nothing. The vendor's `vop_mmu` carries `rockchip,disable-device-link-resume` and
  `rockchip,shootdown-entire` instead, neither in mainline; the VOP and its IOMMU share SPI 109.
- No watchdog reset followed any hang, though vendor's systemd arms it (80 s, 89 s in hardware) and
  it counts across a soft reboot: either it never fired or the reset stranded the box. The SD card
  runs SDR104 at 1.8 V, which a watchdog reset does not undo; `no-1-8-v` is not read by dw_mmc, so
  the next test tree drops the `sd-uhs-*` modes to keep the card at 3.3 V.

## 2026-11-18 — next2: the VOP's IOMMU, test 4

- The IOMMU tree with `rockchip,disable-mmu-reset`, the SD's UHS modes dropped, and
  `watchdog.handle_boot_enabled=0`: the IOMMUs probe, the SD comes up at high speed, and the boot
  stops at 1.96 s in the DRM modules' init, as before. The console stays silent and no watchdog
  reset follows: the watchdog is not running at boot, so the kernel has none to hand over. The box
  waits for a power cycle.

## 2026-11-18 — next2 with the VOP IOMMU

- `modprobe rockchipdrm` by hand with `vop_mmu` on first, the serial console logging: the box lives,
  where the earlier IOMMU attach hung it; then a normal boot, no failed units.
- `video.py` (`h96max-3518-next2-candidate`): decode H.264 to 4080x4080, HEVC to 8192x4320, VP9 and
  the 10-bit ones to 7680x4320, VP8, MPEG-1, MPEG-2, MPEG-4 to 1080p, H.263 to 1408x1152, MJPEG to
  6144x5120; encode H.264 and HEVC to 8192x4320, JPEG to 3840x2160.
- `display.py`: 16 passed, 0 failed. Three `POST_BUF_EMPTY irq err at vp1` after the composite
  checks.
- The latest next2 installed: AFBC, the collocated MVs compressed (frames only for H.264), cache
  hints on rkvdec and Hantro, the dma-buf sync. `video.py --suite afbc,decode`, H.264, HEVC 10-bit
  and VP9 at 1080p and 2160p pass, linear and AFBC; MPEG-2 passes 1080p and refuses 2160p; no kernel
  lines.

## 2026-11-19 — GPU scaling and the CPU's PVTM bin on next2

- GPU scaling (the 300 MHz `opp-suspend` row and the GPU's table): glmark2 150, 134, 136 over three
  rounds, suspending between them, 18 rate changes, no lima error.
- The stock firmware's log (`stock/h96max-3518/dmesg.txt`): CPU `pvtm=1539`, `pvtm-volt-sel=4`; GPU
  `pvtm=916`, `pvtm-volt-sel=6`. next2 reads the CPU at 1522, bin L4, and with
  `rockchip_cpufreq_pvtm.apply=1` runs 1416 MHz at 912.5 mV, the stock firmware's; stress-ng
  `--cpu 4 --verify` 5 min passes at 914 mV and 51 °C, and with glmark2 beside it at 964 mV and 63
  °C. Vendor 6.12 logs no PVTM and runs 1416 MHz at 900 mV, below the stock firmware's.
- The GPU's PVTPLL count at 0xff310018 read 896 at 800 MHz and 964 mV, and 895 at 300 MHz and 914
  mV, with the GPU active: it does not follow rate or rail as the CPU's does.
- GPU PVTM, CPU and GPU bins applied by default, GPU bus at 498 MHz: CPU 1519, bin L4, 1416 MHz at
  912.5 mV; GPU 897, bin L5 (stock 916, 6), 700 and 800 MHz at 900 mV. glmark2 at 800 MHz 150;
  stress-ng CPU at 914 mV and 55 °C, CPU and GPU at 914 mV and 62 °C, both passed; the GPU suspended
  at idle, 75 rate changes, no kernel error.
- The final next2 (the DMC's vote a floor, not a range: a trained rate added between rows pinned the
  rail, and the 3518's CPU at bin L4, 912.5 mV at 1416 MHz, could not rise past it): DDR held at its
  top rate, no change; `video.py --suite afbc,decode` H.264, HEVC 10-bit, VP9 at 1080p and 2160p
  pass, MPEG-2 refuses 2160p; no kernel error.
- rkvenc's recovery without the CRU pulse (the variant's clears, then the empty IOMMU domain; a core
  the clears leave busy is reset at power-down): `video.py --suite encode` H.264 to 8192x4320, HEVC
  to 4096x2304 (4096x4096 refused), JPEG to 3840x2160 pass; H.264 8192x8192 is the OOM killer on
  FFmpeg at `rkvenc_ref_alloc`, 2 GB; no kernel error.

## 2026-11-19 — the CPU clock is not its request on next2

- With the PWM pins muxed: `pwm1m0-pins` claimed, PVTM bins L5 (CPU) and L6 (GPU), CPU and GPU
  stress 5 min pass at 55 °C.
- 7% under the 3518D at one ring and duty: CPU ring 0x7 on 900 mV gives 1354 MHz against 1454, at
  every GPU step, though their PVTMs at 950 mV differ by 1% (1561 against 1577-1588). Vendor 6.12:
  1398 on 914 mV. The chip, or its regulator, is the slower. On next2 it cannot reach 1416 MHz (ring
  0x7 is the shortest the firmware picks) and runs 1200 on ring 0x7 too, at 1350.
- The next2 release package installed, the hand installer's guard and restore hook removed: next2
  (default once installed), vendor 6.12 and 6.1 each boot their own tree through the link
  (`opp-table-cpu` against `cpu0-opp-table`), CMA 128 MiB, no failed unit.

## 2026-11-21 — next2 on the boards' own `cma=16M`

- The full regression on next2, the VOP behind its IOMMU: CMA peak 2.3 MiB.

## 2026-11-21 — one Seekwave conf for every kernel

- A stray `tvb-h96max-h313` board package had renamed the box `h96max-h313`; removed, the name
  restored.

## 2026-11-21 — the Seekwave address: the chip's, else the SoC serial

- `0014`'s SoC-serial fallback would give `fe:fd:fc:e6:88:4d`; with `0014` on 6.1, 6.12 and 7.3.5
  the box kept `fe:fd:fc:99:08:5f`, BT `FE:FD:FC:99:08:60`, no oops: the chip's eFUSE address.
- The retired `tvb-swt6621s-mainline-modules` package was still installed beside the new one:
  purged. The next2 module loaded is `tvb-swt6621s-modules`', byte for byte.

## 2026-11-24 — next2 7.3.6's Wi-Fi was its missing modules

- 7.3.6 booted with no `wlan0` and, the cable out, no network: the 7.3.6 module packages were never
  installed here. With `tvb-swt6621s-modules-7.3.6` in, the SDIO radio's alias loads
  `skw_sdio_lite`, `swt6621s_wifi` and `skwbt` at boot: `wlan0` at 192.168.1.217, as on 6.1.

## 2026-11-24 — next2 7.3.6, the first `box.py` pass

- Fails on next2 alone: `crypto.selftests`, `rk2-sha1` "Hash result not valid" on test vector 2,
  `HASH_VALID` not set within the driver's 1 ms after the DMA completed (-110); with it `tainted`
  512, the self-test's warning. The 3518D passed all 8 at its boot: a race, not a missing hash.
- Fails on every kernel, 6.1, 6.12 and next2, here and on the 3518D (the 2026-11-22 regression):
  `firmware.failed`, the Seekwave's board-named files before its generic ones load; `soak.warnings`,
  `SKW_CMD_GET_STA expect len: 385, recv len: 172`; `drivers.unbound`, `firmware:optee`, no OP-TEE
  behind the tree's node.
- Not run: `throughput`, no `iperf3` server named; `suspend`, no RTC to wake by.

## 2026-12-11 — the encoder in its power domain

- `board.dtb` with the RK3528 base's `fix` lines, entered by kexec on 6.1.172: `pm_genpd_summary`
  lists the encoder and its IOMMU under `pd_rkvenc`; `mpi_enc_test` encodes 1080p and 8192x8192, no
  reset.

## 2026-12-11 — VDPU2's VP8 size, as the RK3528's

- `mpi_dec_test` on 6.1.172 against FFmpeg's software decode: 1920x1088, 1088x1920, 1360x1536 and
  1024x2032 exact; 1920x1104 wrong with no fault; 1936x1072 and 960x2048 faulting on every picture:
  the HK1's three limits. Its tree names it `rockchip,rk3518` and `rockchip,rk3528a`.
- `video-rockchip-mpp-vdpu2-rk3528-vp8-past-its-size-refused`, matching by `cpu_is_rk3528()` or
  `cpu_is_rk3518()`, packaged 6.1.172 and 6.12.69 by kexec: the four exact, the three refused on
  every picture with no reset, 1920x1088 exact after them.

## 2026-12-12 — the encoder's bus interface reset in the tree

- `board.dtb` with the RK3528 base's BIU `fix` lines, by kexec on 6.1.172: the encoder's
  `reset-names` read `video_a video_h video_core niu_a niu_h`; 1080p encodes, no reset.

## 2026-12-12 — the CPU's PVTM bin on 6.12, as on 6.1

- 6.1.172 reads `pvtm=1556`, bin 5; 6.1.172 and 6.12.69 both run 1200 and 1416 MHz at 900 mV, the
  RK3518 table's bin-5 value. Stock's 912.5 mV was bin 4, from its reading of 1539.

## 2026-12-15 — the GPU's core on SCMI

- `board.patch`: the GPU's `core` on `SCMI_CLK_GPU` and `bus` on `ACLK_GPU_MALI`, as the HK1's; it
  had both on `ACLK_GPU_MALI`, which stops at 498 MHz. `mali-supply` stays the factory's `vdd_cpu`.
- 6.1.172 by `kexec_once.py --tree=`: `gpuprobe.py`'s fragment-heavy 1080p draw 36.4 ms, 98.6 on the
  committed tree; devfreq 800 MHz; `vdd_cpu` 914 mV.
- 10 min of mesh draws, 94 runs, the GPU suspended between them: 48 °C at most, the draw still 36.4
  ms, no lima, SCMI or thermal line in `dmesg`.

## 2026-12-20 — UHS voltage switch with the SH64G card

- On the unified card's 3518 boot, next2 7.3.10 with an MMC-core diagnostic patch: Wi-Fi SDIO
  released DAT0 within 1 µs after the 1.8 V switch; the SH64G SD card still held DAT0 low 100 ms
  after the clock restarted. The card did not complete CMD11's voltage switch.
- The MMC core's UHS-switch function and DesignWare `dw_mci_switch_voltage` in 7.3.6 match the
  vendor 6.1 code in the relevant path. This does not establish whether 7.3.10 differs.
- The v7.3.6-to-v7.3.10 stable diff has no changes in `mmc_set_uhs_voltage` or
  `dw_mci_switch_voltage`. It moves clock-phase parsing earlier in `dw_mmc.c` for a SoCFPGA init
  ordering bug; whether that affects this Rockchip host remains untested.
- Mainline 7.3.6 has no RK3528 I/O-domain driver or RK3528 I/O-domain node. This is a candidate
  cause, not yet established by a voltage measurement.
- Diagnostic log: `mmc1` SDIO released DAT0 after 1 µs; `mmc2` SD remained busy after 100170 µs,
  then timed out on CMD0. See `build/logs/h96max-3518/20261220-uhs-dat-probe.log`.
- U-Boot identified `E1` as GPIO4 PA1, the board's active-low `vcc_sd` enable. It began as input
  low; `gpio set E1` drove it high, `gpio clear E1` drove it low, with one second between them. The
  7.3.10 kernel still failed SD initialization (`-110`, then `no support for card's volts`):
  `build/logs/h96max-3518/20261220-uhs-vcc-cut.log`.
- With the four `sd-uhs-*` properties removed from the U-Boot tree, the same kernel booted the card
  as high-speed SDXC and reached `tvbian login:`:
  `build/logs/h96max-3518/20261220-uhs-high-speed-recovery.log`.
- A stale card state from the prior boot does not explain the switch failure: it remains after a
  one-second card-supply cutoff. Next probe: measure the SD pad supply and DAT/CMD levels during
  CMD11, then compare them with a working UHS switch.

## 2026-12-20 — toggling the rail GPIOs in u-boot changes nothing the card shows

- Recovery over serial, twice: `fdt rm /soc/mmc@ffc30000 sd-uhs-*` (×4) in u-boot, menu choice 1
  (l0, the shipped Dec-19 7.3.10). Clean boot, no switch attempt in `dmesg`, SH64G at HS 49.8 MHz /
  3.30 V, root on SD; the Wi-Fi SDIO sits at SDR104 198 MHz, its CMD11 needing no regulator. This
  entry first read the 0x7cebc000 handoff as extlinux loading a card DTB file that never reached the
  kernel's tree; both halves were wrong — the conf carries no FDT line, and the handoff is U-Boot
  relocating the translated tree, edits included. The next entry shows it.
- In u-boot with the card enumerated (SH64G, HS 50 MHz, 4-bit, SD 3.0): `gpio clear E14` (gpio 142,
  the `vccio_sd` select) → `mmc rescan` → the card enumerates identically; `gpio set E14` →
  identical; a one-second `vcc_sd` cutoff via E1 → identical. The toggles have no _observable_
  electrical effect on the card. Two readings survive: E14 does not drive the card's rail at all, or
  the rail moves the card VDD and the SoC's SD pads together and 50 MHz keeps working at 1.8 V. A
  running card whose one side alone moved would lose 3.3 V-signalling comms.
- The topology that makes the question sharp: the SoC's SD pads are GPIO2 bank (RK_PA0–PA5,
  `pcfg_pull_up_drv_level_2` in factory and mainline pinctrl alike); both rail GPIOs are GPIO4 — E14
  (RK_PB6) drives `vccio_sd` (regulator-gpio, ACTIVE_HIGH, 1.8 V state → 0, 3.3 V → 1, vin
  `vcc5v0_sys`), E1 (RK_PA1) enables `vcc_sd` (ACTIVE LOW, vin `vcc_3v3_s3`). Which rail powers the
  GPIO2 bank's VCCIO is board hardware that no tree describes.
- The live tree is dtx-translated to the mainline layout: `/soc/mmc@ffbf0000` (eMMC,
  `mmc-hs200-1_8v`), `/soc/mmc@ffc20000` (Wi-Fi SDIO, `sd-uhs-sdr104`, `mmc-pwrseq`, no vqmmc),
  `/soc/mmc@ffc30000` (SD); regulators top-level with hyphenated names (`vcc-sd`, `vccio-sd`).
  u-boot `fdt rm` works on those paths.
- Serial log: `build/logs/h96max-3518/20261220-uboot-gpio-toggle.log`.

## 2026-12-20 — the cold-boot trace, and the card DTB that never existed

- First clean cold-boot capture (probe10: a 150 s listener on the M2 Plus serial, the box
  strip-cycled at 20:49; its 10 s kicks missed the 2–3 s autoboot countdown, extlinux auto-selected
  the trace entry, and the box hung on the same SD death). The switch attempt at kernel time: card
  identified at 400 kHz; at 1.622 s `request=1` →
  `regulator-ret=0 vqmmc-now=1800000 UHS_REG-after=0x1` — the regulator-gpio toggled to the 1.8 V
  state and the pad register was set, everything the tree asks for. At 1.636 s (14 ms later) the
  core fell back to `request=0`. "Busy; trying anyway" at 2.17 s, a command timeout at 2.90 s,
  `-110 whilst initialising SD card` at 2.93 s; the retry ladder died the same way (300 kHz, then
  200 kHz: "Card stuck being busy!", `-22`), and the last kernel line is at 13.07 s — silence after,
  the root device never appearing under `rootwait`. Log:
  `build/logs/h96max-3518/20261220-uhs-cold-boot-trace.log`.
- `regulator-ret=1` means "already at the target voltage, no switch happened" (7.3.6
  `drivers/mmc/core/regulator.c`) — benign, on every `request=0` probe at 3.3 V. The Wi-Fi SDIO
  completed SDR104 in the same boot with its vqmmc IS_ERR (`-19`): that slot's pad bank is 1.8 V in
  hardware and needs no rail switch.
- The two probes before it failed on the serial side, not the box: the port opened after the box had
  already booted and hung (probe8), and the FTDI adapter re-enumerated at 20:49–20:50 — back-power
  through the UART pin during the strip-off is the likely cause, unproven (probe9).
- probe11 recovered the box and settled the tree question. At the u-boot prompt: the dtx tree's
  `/vccio-sd` is E14 (gpio4, pin 14), states `<1800000 0 3300000 1>` — identical to the factory and
  repo trees; the card's extlinux.conf carries no FDT line in any entry. `fdt rm` of the four
  properties the tree carries (ddr50 absent: `FDT_ERR_NOTFOUND`), `booti` on `${fdt_addr}`: login in
  13 s, SD at HS 49.8 MHz / 3.30 V, the live tree without the properties. Log:
  `build/logs/h96max-3518/20261220-uhs-recovery-probe11.log`.
- The "card's own DTB, 97,857 B, provenance unknown" was a misread of U-Boot's handoff.
  `Loading Device Tree to 7cebc000` (extlinux flow) and `to 7bd3e000` (manual `booti`) relocate the
  same dtx-translated tree — 0x17E41 = 97,857 B in both — to the top of DRAM for the kernel handoff.
  The kernel's machine model ("Rockchip RK3518 EVB1 DDR4 V10 Board") is the factory tree's, carried
  through the translation. No DTB file is loaded on this chain; the repo's 99,023 B `board.dtb` is
  not involved.
- The failure is now fully deterministic and the card-marginal theory is dead: all 7 boots without
  the rm attempted the switch and died `-110` (dat-probe, vcc-cut, 100 ms ×2, trace ×2,
  uhsreg-first); all 8 with it enumerated HS and logged in. The card always asserts UHS. What
  remains is physical, and November sharpens it: the JC1S5 completed this same switch on vendor
  6.1.172 (SDR104, 40/40 warm, 60.0 MB/s), while the SH64G does not complete it on 7.3.10 or on
  released 6.1.172. Next probes, both hands-on: this box cold with the JC1S5/SA64G card (swaps the
  one variable that differed from November), and the socket's VDD measured during u-boot's E14
  toggle (whether E14 moves the rail at all on this PCB).

## 2026-12-20 — the fallback patch: the card does not come back through power cycling

- The patch under test, `mmc: recover a card that fails the UHS voltage switch`: `mmc_power_cycle`
  holds the card off 10 ms instead of the spec's 1 ms floor, and `mmc_sd_get_cid` power cycles and
  retries a card that goes silent after a switch attempt, once warned, until the retries run out —
  then the S18R bit drops and the card initialises at high speed instead of the attach failing.
  checkpatch --strict clean; applies to vendor 6.1 (develop-6.1) as it stands, and 6.18.44's copy of
  both functions is identical to 7.3.10's. Wired into the rk35xx-next2, rk35xx and rk35xx-next
  series; built `-0+local` and verified on the box.
- The first test run never reached the kernel: the scp'd test kernel was invisible to u-boot. The
  power cut came ~10 s after the copy, with the file still in the page cache — u-boot reads raw ext4
  and does not replay the journal, so the file existed only to the running kernel. probe13 recovered
  the box from the u-boot prompt it was already at (rm the properties, booti the shipped kernel,
  login in 14 s), the file survived the journal replay, two `sync`s with a commit window between,
  and probe12 re-ran. probe12 now checks "bytes read" after each load; sync before any power cut.
- The second run (cold boot, `/boot/vmlinuz-uhs-fallback-test`, `#0+local`): the card healthy under
  u-boot — SH64G, SD High Speed 50 MHz, SD 3.0, 59.5 GiB — and the switch attempt identical to the
  trace boot: `request=1` at 1.576 s (ret=0, 1800000, UHS_REG 0x1), back to 3.3 V at 1.590 s.
- Then the patch's loop ran exactly as written: "Busy; trying anyway" and command timeouts every
  ~1.2 s; the one-shot warning **"Card silent after a failed voltage switch, power cycling"** at
  6.249 s; power cycles every iteration (the request=0 probes on each power-up) — and the card never
  answered again. Retries ran out: "Skipping voltage switch" at 26.872 s, the clean attempt failing
  8 ms later (faster than the ~1.6 s an iteration had taken; mechanism not examined),
  `-110 whilst initialising SD card` at 26.880 s, then the ladder: 300 kHz at 28.02 s,
  `-22 whilst initialising SDIO card` at 32.58 s, "Card stuck being busy!" at 33.65 s, repeating to
  ~39.2 s, then silence under `rootwait`. Log:
  `build/logs/h96max-3518/20261220-uhs-fallback-test.log`.
- The reading: the SH64G latches after a failed switch in a way more than ten 10 ms `vcc_sd` cycles
  do not release. Either E1 does not electrically drive the socket, or the card latches regardless
  of its supply. The patch does what it says — warns, retries, degrades the negotiation, hands a
  dead card to the ladder instead of dying silently — but on this board and card no software path
  reaches a mounted root. The two 👤 probes decide: a JC1S5/SA64G card in this box (a completed
  switch indicts the SH64G), and the socket's VDD measured through the u-boot E1/E14 toggles (an
  unmoving VDD indicts the wiring).
- The box recovered with probe11 (login 21:18:59) and the test kernel was removed from the card's
  /boot afterwards.

## 2026-12-20 — the warm reboot dies like the cold one; the fast -110 is vanilla code

The owner's questions: could only a cold start init the card well? Could u-boot init the SD and
leave it in a bad state? Does u-boot run the SD at HS400?

Test: `sysrq-b` from a running box — the card supply never cut (warm) — with a passive serial
listener (probe14), autoboot left at the default `lprobe` entry, compared against the same day's
cold trace boot (probe10). Both ran the same kernel, `/boot/vmlinuz-uhs-trace` (built 2026-12-20
20:12; trace patches, no recovery patch). The shipped `vmlinuz-7.3.10-tvb-rk35xx-next2` is vanilla
(built 2026-12-19; neither the trace strings nor the recovery warning are in the image).

| Event                                     | Cold (probe10) | Warm (probe14) |
| ----------------------------------------- | -------------- | -------------- |
| `request=1` (CMD11 switch attempt)        | 1.622 s        | 1.569 s        |
| back to 3.3 V                             | 1.636 s        | 1.583 s        |
| first command timeout                     | 2.897 s        | 2.854 s        |
| `error -110 whilst initialising SD card`  | 2.934 s        | 2.891 s        |
| `error -22 whilst initialising SDIO card` | 7.528 s        | 7.355 s        |

Both die within ~40 ms of each other on the same kernel: cold-versus-warm power continuity is not
the factor. The card dies whether or not its supply was cut between boots.

- The fast -110 — against the fallback-test kernel's ~25 s loop — is vanilla `mmc_sd_get_cid`: after
  the switch's -EAGAIN, `try_again` re-runs `mmc_send_app_op_cond`, and the silent card hits
  `return err` (sd.c:880): no retry, no warning. The recovery patch was never in this kernel; the
  `request=0` lines ~2 ms after each timeout are the host driver's `set_ios` at 3.3 V, not the
  loop's power cycles.
- The recurring `Timeout sending command (cmd 0x202000 arg 0x0)` is dw_mci's own CMD0 —
  `dw_mci_setup_bus`'s clock-off send (`SDMMC_CMD_UPD_CLK | SDMMC_CMD_PRV_DAT_WAIT`, dw_mmc.c:1119)
  — timing out while the card holds DAT0, each preceded by `Busy; trying anyway`. The core's CMD8
  and ACMD41 response timeouts print nothing here, so the failing app_op_cond leaves no driver-side
  trace of its own.
- u-boot runs the SD at high speed 50 MHz, 3.3 V — it never attempts the UHS switch — and the same
  u-boot precedes both the cold and the warm boot, so its card state cannot explain any difference.
  (HS400 and HS200 are eMMC modes; the eMMC runs HS200 fine. The SD card's top mode is SDR104 via
  the 1.8 V switch.)
- The earlier one-second `vcc_sd` cutoffs (u-boot side) were on an unlatched card — before the
  kernel boot, or on a healthy card enumerated in u-boot. The latched card has never been given a
  full second.
- Next probe (unattended): the recovery patch's off-time 10 ms → 1 s (`mmc_delay(1000)`), checkpatch
  clean, rebuilt as `vmlinuz-uhs-por1s`; probe15 cold-boots it with no `fdt rm`. A login at high
  speed about a minute in ⇒ the 1 s power-off revives the latched card ⇒ the fallback works as
  designed. No login ⇒ the off-time hypothesis is dead and the wiring/meter probe decides. If the
  card does come back, the shipping version can skip the switch earlier than burning all ten
  retries.
- The box was left hung by the warm test (rootwait) and recovered with a strip cycle plus probe11
  (login 22:05:46): card at high speed, clean boot, no switch attempted.
- Card observations: the card carries the unified image's signatures — hostname `tvbian`
  (unified.sh's), `/boot/dtx/rk3528.rules`, extlinux entries with no tree line, no
  `/usr/lib/tvb/board-id` — so it is likely a unified-card install with the investigation's
  additions on top, which the cleanup pass removed.

Logs: `build/logs/h96max-3518/20261220-uhs-cold-boot-trace.log` (probe10, cold),
`20261220-uhs-warm-reboot.log` (probe14, warm).

## 2026-12-20 — a one-second power-off does not revive the latched card; the wiring reading leads

Test: the recovery patch with the off-time raised 10 ms → 1 s (`mmc_delay(1000)`), rebuilt as
`/boot/vmlinuz-uhs-por1s`. The deb (`linux-image-7.3.10-tvb-rk35xx-next2_7.3.10-0+local`) carries
both patches' strings and differs from the pre-edit image; ccache is content-keyed, so `core.o` and
`sd.o` recompiled from the edited patch. The embedded banner date still reads 2026-12-19 12:51:56
UTC — the version-string object never changed, so its cached date label persists across builds; the
file mtimes inside the deb are likewise unreliable (container-VM clock). probe15 cold-booted the
test kernel with no `fdt rm`: the switch is attempted, the card latches, the loop power-cycles.

- The 1 s is visible in the trace: each cycle's power-up `set_ios` print follows a Timeout print
  ~1.00–1.02 s later (5.077→6.079, 7.263→8.266, 9.440→10.452, 20.657→21.679) — the off-delay between
  power-off and power-up.
- The switch died identically (`request=1` @1.609, back to 3.3 V @1.623). The loop's one-shot
  warning fired @3.926 ("Card silent after a failed voltage switch, power cycling").
- The card never answered again — through every 1 s cycle: 20 Busy/Timeout pairs, retries ran out,
  "Skipping voltage switch" @30.451, the clean attempt -110 8 ms later (the same fast failure the 10
  ms run showed; mechanism still not examined), then the ladder and silence under `rootwait`.
  probe15 exited RC 7 at 240 s. Log: `build/logs/h96max-3518/20261220-uhs-por1s.log`.

The verdict: a full second of off-time does not reset the latch, so the discharge-timing hypothesis
is dead for any plausible socket capacitance. What leads now: E1/`vcc_sd` does not electrically cut
the socket's power — every tree is EVB-reference wiring (`vcc_sd` = fixed regulator on E1 from
`vcc_3v3_s3`; `vccio_sd` = gpio regulator on E14 from `vcc5v0_sys`) and no tree describes what the
board's PCB actually routes to the socket — or SH64G latches deeper than power-on-reset, which no
card should survive a true POR. The 👤 meter probe on socket VDD through the E1/E14 toggles is now
the decider; the JC1S5 cold card swap remains the other half of the comparison.

The 1 s edit was reverted after the test; the committed patch stands as the review unit (the
off-time value it carries is now measured against nothing on this card — the owner may trim the
`core.c` hunk at review if the loop alone is preferred). The box recovered with probe11 (login
22:18:08). A cleanup pass afterwards restored the card to the unified image's own files: the
hand-appended `lprobe` entry removed with `default l0` restored, its trace kernel, the probe-era
kernels, the 6.1 remnants and the test kernel gone; `/boot/dtx` and the installed kernel stayed.

## 2026-12-21 — the UHS-switch fallback patch removed

- `mmc: recover a card that fails the UHS voltage switch` is out of the rk35xx, rk35xx-next and
  next2 series: on the SH64G it degraded the negotiation as written, but the card never answered
  again, so the boot hung as before, about 24 s later. It would help only a card that fails the 1.8
  V switch without latching, which no box here has shown.
- Every UHS mode needs the 1.8 V switch (`sd-uhs-sdr12` alone failed too), so there is no lower UHS
  mode to fall back to. Next: stock Android on this board with the SH64G, to see whether the board
  can switch at all.

## 2026-12-22 — ophub's `dw_mmc` RK3528 patch against the SH64G

- Each boot from a cold power-on (strip port off 8 s), stopped in U-Boot over the M2 Plus's serial,
  `load mmc 1:1` of the kernel and `boards/h96max-3518/board.dtb` (the 6.1 tree, `sd-uhs-*` kept)
  from the card's root, `booti` with no initramfs and `root=PARTUUID=`. Nothing in the menu.
- Released 6.1.172-12: the card is busy from the first check after 400 kHz (`Busy; trying anyway`
  0.58 s in), then `error -110 whilst initialising SD card` and the 300, 200 and 187.5 kHz retries;
  no `login:`. Log: `/var/tmp/sd61-released.log` on the M2 Plus.
- 6.1.172 with `mmc-dw-mmc-rockchip-add-rk3528-compatible-and-fix-f-min`: the same, ending
  `no support for card's volts` and `Card stuck being busy!`. The patch is in effect: the SDIO host
  starts at 375 kHz and reaches SDR104 at 198 MHz. In this boot the SD host was `mmc1` and the SDIO
  host `mmc2`, the reverse of the released boot; the 3518's tree has no `mmc` aliases, so the
  numbers follow probe order, which the patch's init can shift; roots mount by UUID and nothing in
  the repo names a host by number. Log: `/var/tmp/sd61-ophub.log`.
- The default `next2` 7.3.10 boot after them died the same way from cold: the unified image's tree
  keeps `sd-uhs-*` too. Recovered by the U-Boot `fdt rm` of the four modes; the card at high speed.

## 2026-12-23 — UHS dropped from both trees

- The owner's decision: the factory's `sd-uhs-sdr12/25/50/104` go from the SD node of both trees
  (`board.patch`, `next2/board.patch`), as the slot fails the 1.8 V switch on our kernels and on
  stock's Android alike. `./build.sh board-dtb h96max-3518 h96max-3518/next2`:
  `0 differences from board.dtb` on both.
- Not yet booted: the 3518 is out on another job. The U-Boot edit of the same four properties booted
  next2 7.3.10 in 8 of 8 (2026-12-20); the 6.1 tree without them is untested.
- Still open: a second card to tell the board from the card, and a recovery from a failed switch
  (`docs/todo/rk35xx.md`).

## 2026-12-23 — the JC1S5 card runs SDR104 on the unified image

A cold boot by the strip, the Samsung JC1S5 (64 GB) written with `tvbian-unified-trixie-2026-12-23`,
whose tree keeps the factory's `sd-uhs-*`; console through the FTDI on the M2 Plus.

- The factory SPL read the card's FIT at sector `0x4000` with a bad `router` hash, then booted the
  copy at `0x5000`; the card's two copies match the image's sha256 (1 MiB each, read back from the
  box), so the SPL misread the first. The first write of the day never reached the card: its GPT was
  not the image's and sector 16384 read zeros, so that boot fell back to the eMMC's Android.
- 7.3.10-tvb-rk35xx-next2 came up from `mmcblk2p1`:
  `mmc2: new UHS-I speed SDR104 SDXC card at address 59b4`; debugfs `ios` reads 148.5 MHz, 4 bits,
  1.80 V.
- `dd if=/dev/mmcblk2 bs=4M count=128 iflag=direct`: 512 MiB in 8.46 s, **63.4 MB/s**.

So the slot does the 1.8 V switch; the SH64G's hang after CMD11 is that card in this slot, as
stock's Android fails it too.

The drop of `sd-uhs-*` from both trees, held until this test, is undone: the trees keep the
factory's UHS modes, and the SH64G's hang is a todo of its own.

## 2026-12-23 — the SD pins parked while the card is off, against the SH64G

The hypothesis, unmeasured: with `vcc_sd` off, the SD pins' pull-ups still run on `vccio_sd`, which
`dw_mmc` leaves at 3.3 V, and feed the SH64G through its I/O pins, so a failed switch never resets.
Under test: `mmc-dw-mmc-park-the-pins-while-the-card-is-off.patch` (the pins' `sleep` state at power
off, `default` at power up) and, in `next2/board.patch`, a `sleep` state pulling clk, cmd and d0–d3
down as GPIOs plus `off-on-delay-us = <100000>` on `vcc_sd`. Built as 7.3.11-tvb-rk35xx-next2
`7.3.11-0+local` from an export (not in the checkout yet).

- The SH64G with its unified image, cold boot by the strip, console through the FTDI on the M2 Plus
  (`/var/tmp/g3518.log` there). U-Boot stopped; dtx's tree at `0x12000000` has `/soc/mmc@ffc30000`
  with the four `sd-uhs-*`; `fdt rm` of each, one line at a time (five lines sent at once lost
  characters), then `bootflow scan -lb`: 7.3.10 came up,
  `mmc2: new high speed SDXC card at address aaaa`, `tvbian login:`.
- Box: the Mac's key already logged in; model `Rockchip RK3518 EVB1 DDR4 V10 Board`, `mmcblk2` is
  `SH64G`. `dpkg -i` the 7.3.11 kernel, its metapackage and the three module packages; the next2
  `board.dtb` as `/boot/dtb-sdtest.dtb` (sha256 `56269c79…`, the export's). `extlinux.conf`
  rewritten: `old` (7.3.10, dtx's tree) stays the default, `sdtest` (7.3.11, next2 tree) and
  `sdtree` (7.3.10, next2 tree) are picked at the menu. The generated menu is in
  `/var/tmp/extlinux.conf.before`.
- `sdtest`, cold boot by the strip with UHS in, `2` at the menu: U-Boot loaded 7.3.11 and
  `/boot/dtb-sdtest.dtb`. `mmc2` probed at 400 kHz at 1.575 s; 0.73 s later
  `ffc30000.mmc: Busy; trying anyway` (2.305 s), then CMD0 timeouts and `error -110` at 400, 300,
  200 and 187.5 kHz; no `Skipping voltage switch`, no root. ❌
- `old` (control), the same cold boot, the menu's default: 400 kHz at 1.473 s, `Busy` at 2.189 s
  (0.72 s later), the same CMD0 timeouts. ❌ as before.
- So parking the pins and a 100 ms off time on `vcc_sd` change nothing seen at the default log
  level. Not shown by this log: whether the switch was tried (the core logs its failure only at
  debug level), and whether `vcc_sd` went off at all (2026-12-21: the core's first power cycle after
  the failure never disabled it, and a parked bus cannot reset a card whose supply stays on). The
  next probe: `sdtest` with `dyndbg` on `drivers/mmc/core/core.c` and the regulator core, to see
  CMD11, the power cycle and `vcc_sd`'s disable with times.
- Recovered with step 1's `fdt rm` boot: 7.3.10 at high speed, login over ssh. The box stays on
  `default old`, with `sdtest` and `sdtree` in its menu, and 7.3.11 `0+local` installed.
- Read before the debug boot, both trees (next2's `board.dts`, dtx's live `/proc/device-tree`): vmmc
  is `vcc_sd`, a `regulator-fixed` on GPIO4 PA1 active low from `vcc_3v3_s3`, neither always-on nor
  boot-on, so `fixed.c` drives it off at probe and the core can disable it; vqmmc is `vccio_sd`, a
  `regulator-gpio` select on GPIO4 PB6 (high 3.3 V) from `vcc5v0_sys` with no enable, so nothing
  turns it off. U-Boot hands over at 3.3 V (it never switches), and `gpio-regulator` drives PB6 high
  at probe (no `gpios-states`). Live under `old`: `vcc_sd` enabled, 1 user, PA1 driven low (on); PB6
  high.
- The debug boot: `sdtest` with `ignore_loglevel`, `dyndbg` on
  `drivers/mmc/core/{core,sd,regulator}.c`, `drivers/mmc/host/dw_mmc.c`, `drivers/regulator/core.c`
  and `drivers/pinctrl/pinmux.c`, plus `trace_event=regulator:* tp_printk`; cold boot by the strip,
  UHS in. Log: `build/logs/h96max-3518/20261223-sdpark-dyndbg.log` (eMMC traffic made printk drop
  3381 times).
  - The switch is tried: ACMD41 answers `c1ff8000` (S18A), CMD11 answers at 1.718 s, `vccio_sd` to
    1.8 V at 1.719 s, `Signal voltage switch failed, power cycling card` at 1.733 s, `vccio_sd` back
    to 3.3 V.
  - The power-off waits on the card: `set_ios` power-off at 1.746 s, `dw_mci_setup_bus`'s clock-off
    command meets DAT0 low (`Busy; trying anyway` 2.391 s) and times out before vmmc is cut. The
    disable itself was among the dropped lines; the power-up at 3.212 s waited 101 ms for `vcc_sd`
    (the off-on delay, which runs only within 100 ms of a disable) and the sleep state's pin
    requests show at 3.209 s.
  - The ladder's four cycles are clean (4.470, 5.740, 7.017, 8.295 s): `regulator_disable` of
    `vcc_sd`, the sleep state's pin requests, `regulator_enable` 1.5 ms later completing 100 ms
    after the disable, the default state, CMD0, then CMD8 `-110` and `Busy` again.
- So in software the card is off: `vcc_sd`'s GPIO released for 100 ms (1 s on 2026-12-20) with the
  bus pulled down, and the card still holds DAT0 low after it. Neither the driver nor the tree can
  do more. Whether the socket's VDD falls when PA1 is released is unmeasured: the next probe is 👤 a
  meter on the socket's VDD (pin 4) while U-Boot toggles `gpio set E1` / `gpio clear E1`, with the
  SH64G latched (a kernel boot with UHS first, then `fdt rm` only after the measurement). If VDD
  stays up, the board feeds the socket past `vcc_sd`, and the slot can't power-cycle a card.
- The pin-parking patch helped nothing measurable here; it stays out of the series, in the export
  only. Recovered by the `fdt rm` boot: 7.3.10, the SH64G at high speed, ssh. The box keeps
  `default old`, `sdtest` (now with the debug line) and `sdtree` in its menu, and 7.3.11 `0+local`.

## 2026-12-23 — the latched SH64G keeps its state with `vcc_sd` off for minutes

The owner declined the meter, so the question of whether the socket loses power is asked of the box
alone. Box: the SH64G with the unified image, 7.3.10 (dtx's tree) and 7.3.11 `0+local` (next2 tree);
every boot cold by the strip, console through the FTDI on the M2 Plus.

- The pad, read under `old` by `/dev/mem` at the drivers' own offsets (`/var/tmp/pads.py` on the
  box): GPIO4 `DR_L` `0x00007800`, `DDR_L` `0x00007802`, `EXT_PORT` `0x01c1f800`. PA1 is an output
  driven 0 and reads back 0 at the pad (`vcc_sd` on); PB6 is driven and reads 1 (`vccio_sd` at 3.3
  V). IOC: GPIO4 A IOMUX `0x00000001` (PA1 function 0, GPIO), pull `0x0000aaa8` (PA1 pull-down),
  drive `0x00000101`; GPIO2 A IOMUX `0x00001111`/`0x00000111` (A0–A6 function 1, sdmmc), pull
  `0x00001555` (A0–A6 pull-up). With PA1 an input (reset, or U-Boot not claiming it) the pull-down
  holds the active-low switch on.
- The factory tree's `vcc_sd` and `vccio_sd` are ours exactly: the same GPIOs and levels, no
  `startup-delay-us`, no `off-on-delay-us`, `vqmmc` the select regulator, no io-domain node, no
  separate LDO named for the slot.
- A menu entry `sdshell` (7.3.10, dtx's tree, `console=tty1` dropped so the initramfs shell reaches
  `ttyS0`) cold-booted with UHS in: the card latched, the ladder gave up about 13 s in and powered
  the slot off, and `Dropping to a shell!`. There `vcc_sd` read `disabled` and debugfs `gpio`
  (`rockchip_gpio_get` reads `EXT_PORT`) `gpio-1 (vcc-sd) out hi ACTIVE LOW`: the pad high, switch
  off. Unbind and bind of `ffc30000.mmc` at 134.5 s, after about 120 s off: `Busy; trying anyway`
  0.55 s after power-up, then the same timeouts down to 187.5 kHz.
- `sdshell2` (7.3.11, the next2 tree: pins parked while off, 100 ms off-on delay): the same boot; in
  the shell the SD bus pins read `group sdmmc-sleep` and PA1 `out hi`. Bind at 212.6 s, after about
  200 s with no supply and no pull-ups: `Busy` 0.55 s after power-up, the same ladder.
- `sysrq-b` from that shell with the card latched: the SoC resets and PA1's pull-down keeps the card
  supplied. SPL: CMD0 `-110`, `Card did not respond to voltage select!`, boot from the eMMC; U-Boot:
  CMD8 and CMD55 `-110`. The state survives an SoC reset, so it lives in the card.
- So the card keeps its latched state through 200 s with PA1's pad high and the bus pulled down, and
  loses it only at the strip's power cut; cutting `vcc_sd` does not recover it. Unsolved: our
  `dw_mmc` path leaves the SH64G latched after a failed UHS switch, and the Mac reads the card, so
  the path is ours to make work. Next: the switch itself, starting with the clock the card gets at
  1.8 V.
- Recovered by the `fdt rm` boot (7.3.10, high speed, ssh at 23:10:42). Logs:
  `build/logs/h96max-3518/20261223-sd-latch-probe{1,2,3}.log`. The menu keeps `default old`, plus
  `sdtest`, `sdtree`, `sdshell` and `sdshell2`.

## 2026-12-23 — hand-over: the clock at 1.8 V, untested

- The lead, by reading only: `dw_mci_setup_bus()` restarts SDCLK mid-switch with
  `SDMMC_CLKEN_LOW_PWR` set (`dw_mmc.c:1176`, while `host->state` is `STATE_WAITING_CMD11_DONE`), so
  the controller gates the clock as soon as the bus is idle, and the card may never get the ≥1 ms of
  clock at 1.8 V it needs to release DAT[3:0]. The dyndbg trace fits: the clock comes back at
  1.731561 s and the core finds DAT0 still low 1.35 ms later (1.732913 s).
- The fix, written, built nowhere yet:
  `mmc-dw-mmc-keep-the-clock-running-through-the-voltage-switch.patch` in the export
  `build/tmp/mmc-g` (uncommitted there; `checkpatch --strict` clean, applies to 7.3.11). It keeps
  low power off while the switch is in progress. The export's series carries it alone: the
  pin-parking patch and its tree changes are out.
- Probe 1, a continuous clock at 1.8 V on the latched card from U-Boot, did not run: `sysrq-b` from
  the `sdshell` initramfs left the card latched (SPL and U-Boot CMD0, CMD8, CMD55 `-110`), but the
  capture missed autoboot and U-Boot booted the eMMC's Android. Logs on the M2 Plus:
  `/var/tmp/g3518-shell-4.log`, `-5.log`.
- Next, host: `cd build/tmp/mmc-g && ./build.sh kernel rk35xx-next2` once a build slot is free; box:
  install it and cold-boot it with UHS in (dtx's tree, no `fdt rm`). Pass: the SH64G as
  `new UHS-I speed SDR104`, and the JC1S5 still at SDR104.

## 2026-12-24 — the clock-gating fix built for the SH64G

- `./build.sh kernel rk35xx-next2` in the export `build/tmp/mmc-g`, its series carrying
  `mmc-dw-mmc-keep-the-clock-running-through-the-voltage-switch.patch` alone (pin parking and its
  tree changes out). The export's commit of it was blocked, so the build reads the working tree
  (`tvb-build` lists cached and untracked files).
- Built (exit 0, `7.3.11-0+local`; the box's `vmlinuz` matches the deb, sha256 `c39c47ea…`),
  installed with its three module packages; `extlinux.conf`: `default old`, `sdfix` (7.3.11, dtx's
  tree, UHS in), `sdshell`; the pin-parking tree `dtb-sdtest.dtb` removed.
- ❌ `sdfix`, cold boot by the strip: `Busy; trying anyway` at 2.192 s, CMD0 timeouts and
  `error -110` at 400, 300, 200 and 187.5 kHz, as without the fix.
- The switch trace, a second cold boot with `dyndbg` on `mmc_set_ios`, the switch and `sd.c`: clock
  0 at 1.622016 s, `vccio_sd` 1.8 V at 1.622153 s, clock 400 kHz at 1.634691 s,
  `Signal voltage switch failed` at 1.636039 s, the same timing as without the fix. Keeping
  `SDMMC_CLKEN_LOW_PWR` off through the restart does not make the card release DAT0 within the
  core's 1 ms; whether the clock actually runs then (CLKENA, the pad) is unmeasured. The patch stays
  in the export only.
- Recovered by the `fdt rm` boot: 7.3.10, the SH64G at high speed, ssh at 01:26:45, `default old`;
  capture stopped. Logs: `build/logs/h96max-3518/20261224-sd-clock-fix-{1,2}.log`.
- Still unsolved, ours. Next: read CLKENA and STATUS during the switch (a debug print in
  `dw_mci_setup_bus()` and in the core's 1 ms wait), then a longer wait than the core's 1 ms before
  the busy check (the spec's 1 ms is the card's limit, the Mac's wait is unknown).

## 2026-12-24 — the switch's registers and a longer wait, prepared

- Read in the source: our 7.3 tree switches only vqmmc (`vccio_sd`) and UHS_REG's 1.8 V bit. The
  rockchip io-domain driver has no RK3528 entry, the tree no io-domain node, and `dw_mmc-rockchip.c`
  no `switch_voltage`, so no GRF pad-voltage select is written. The vendor's 6.1
  (`armbian/linux-rockchip` `rk-6.1-rkr7.2`) is the same: no RK3528 io-domain, no voltage handling
  in `dw_mmc-rockchip.c`, and its `dw_mmc.c` restarts the clock with low power on (lines 1313–1314)
  with no extra delay or clock toggle; its one extra is a `power_off_delay` `msleep` at power-off.
  That fits stock's Android failing the SH64G alike.
- Prepared in the export `build/tmp/mmc-g` (uncommitted, scratch):
  `mmc-uhs-switch-trace.patch @debug` after the clock-gating fix. `dw_mmc` prints CLKENA, CLKDIV,
  STATUS (busy), RINTSTS (VOLT_SWITCH) and UHS_REG at CMD11's clock-off, `vqmmc set`, `clock on` and
  every busy check; the core's wait after the 1.8 V clock restart becomes `mmc_core.uhs_release_ms`
  (default 1), checked every 1 ms. `checkpatch --strict` clean; both patches apply to 7.3.11. Build:
  `TVB_BUILD_DEBUG=1 ./build.sh kernel rk35xx-next2`, kernel `7.3.11-tvb-rk35xx-next2-debug`.
- Plan once built: install beside the default; four menu entries, `mmc_core.uhs_release_ms=` 1, 5,
  20, 100; one strip cold boot each with UHS in (the cycle unlatches the card between tries).
- The pad-voltage lead, read: the RK3528 has no software IO voltage select. Rockchip's RK3528 HAL
  (`lib/CMSIS/Device/RK3528/Include/rk3528.h`, e.g. `khadas/external_hal`) and the vendor U-Boot's
  `ioc_rk3528.h` give each bank one `VCCIOn_POC` register, the SD pins' bank `VCCIO2_POC` at GPIO2
  IOC + `0x830` (`0xff570830`), with only `FORCE_JTAG` (bit 5) and `VCCIO2_VD` (bit 8); no bank has
  a select field, and no vendor driver writes one. So no GRF write can be the fix. The probe left is
  reading `VCCIO2_VD` at each step of the switch, through the IOC syscon's regmap in the debug patch
  (a rebuild), to see whether the bank detects 1.8 V.
- Built (`TVB_BUILD_DEBUG=1`, exit 0, `7.3.11-tvb-rk35xx-next2-debug`). The first install stalled
  (the box dropped off the network during the copy at 02:23; the ssh hung for four hours, nothing
  installed); recovered by the strip and `fdt rm`, then copied in 5 s and installed by a detached
  `dpkg` (`rc=0`). Menu: `default old`, `sdw1`, `sdw5`, `sdw20`, `sdw100`, `sdshell`. A first batch
  of runs started with garbled arguments (zsh does not split an unquoted word) and was stopped; its
  boots showed nothing.
- ❌ All four cold boots, UHS in, the card unlatched by the strip before each:

  | `mmc_core.uhs_release_ms` | SH64G (`mmc2`)         | busy checks | Wi-Fi (`mmc1`, same boot) |
  | ------------------------- | ---------------------- | ----------- | ------------------------- |
  | 1                         | still low after 1 ms   | 2           | released after 1 ms       |
  | 5                         | still low after 5 ms   | 6           | released after 1 ms       |
  | 20                        | still low after 20 ms  | 21          | released after 1 ms       |
  | 100                       | still low after 100 ms | 101         | released after 1 ms       |

- The registers, the same on every run: the busy check after CMD11 reads busy (the card drives DAT
  low, as the spec says); `clock off` CLKENA `0x0`; `vqmmc set` UHS_REG `0x1`; `clock on` CLKENA
  `0x1` (no low-power gating, CLKDIV `0x0`, the CIU clock set to the bus rate); then STATUS `0x5a06`
  (busy) at every check. RINTSTS shows no pending VOLT_SWITCH. The Wi-Fi's identical sequence reads
  STATUS `0x5906` (released) at its first check.
- So the card has a running clock and the host's 1.8 V setting for 100 ms and never releases DAT0;
  the wait and the clock gating are ruled out. Left unmeasured: whether the SD pins' bank reaches
  1.8 V at all. On 2026-12-20 toggling `vccio_sd`'s select (E14) under a 3.3 V card at 50 MHz
  changed nothing the card showed, which a bank falling to 1.8 V should have broken. Next: read
  `VCCIO2_VD` (GPIO2 IOC `0x830` bit 8) at each step, through the IOC syscon in the debug patch (a
  rebuild); then the bank's voltage under `vccio_sd`'s two states from the box, e.g. the SoC's ADC
  if one is wired to it.
- Recovered by the `fdt rm` boot: 7.3.10, the SH64G at high speed, ssh at 06:36:16, `default old`;
  capture stopped; the box is free. Logs:
  `build/logs/h96max-3518/20261224-sd-wait-{1,5,20,100}.log`.

## 2026-12-24 — a plain reboot hangs on the SH64G; the SD bank's voltage-detect bit never moves

- Fork J's `systemctl reboot` at 06:42:50 (warm, through U-Boot to `old`) left the box silent on
  serial: an Enter got no echo and no getty. A strip cold boot of the default with UHS in, captured,
  shows where it stops: `Busy; trying anyway` at 2.131 s, CMD0 timeouts, `error -110`, the ladder,
  and silence from 12.85 s. So with the SH64G in, every boot of the default hangs; the todo item is
  now Critical. Recovered by the `fdt rm` boot (06:52:28).
- The debug kernel rebuilt with `VCCIO2_POC` read through the IOC syscon by regmap
  (`rockchip,rk3528-ioc-grf`, offset `0x30830`; Rockchip's RK3528 HAL `rk3528.h`:
  `GPIO2_IOC_VCCIO2_POC` at GPIO2 IOC `0x830`, `VCCIO2_VD` bit 8, `FORCE_JTAG` bit 5), installed
  (`rc=0`), `sdw20` cold-booted: ❌ DAT0 still low after 20 ms, and `VCCIO2_POC` reads `0x120` (VD
  set, `FORCE_JTAG` set) at every step: the busy check after CMD11, clock off, `vqmmc set` (UHS_REG
  `0x1`), clock on, and all 20 busy checks.
- In U-Boot (strip cold boot, stopped at the prompt), `md.l` of each bank's POC: `VCCIO0`
  `0xff560810` `0x100`, `VCCIO1` `0xff560820` `0x0`, `VCCIO2` `0xff570830` `0x120`, `VCCIO3`
  `0xff560840` `0x0`, `VCCIO4` `0xff550850` `0x120`. `gpio clear E14` (`vccio_sd`'s 1.8 V state)
  then `md.l 0xff570830`: `0x120`; `gpio set E14`: `0x120`. VD differs between banks but does not
  follow `vccio_sd` on the SD bank.
- Unknown: which voltage VD reports, and whether VD tracks the bank's supply live at all. Next: VD
  against a bank of known voltage (the eMMC's runs HS200 at 1.8 V); then whether `vccio_sd` reaches
  the SD bank. The vendor U-Boot and our pinctrl never touch `FORCE_JTAG`, and the slot runs high
  speed and the JC1S5's SDR104 with it set.
- Recovered: 7.3.10, the SH64G at high speed, ssh at 06:59:26, `default old`; capture stopped; the
  box is free. Logs: `build/logs/h96max-3518/20261224-sd-{default,vd-1,poc}.log`.

## 2026-12-24 — VD calibrated on the 1.8 V banks; `vccio_sd`'s select pin moves, the SD bank's VD does not

- The banks' pins, from Radxa's E20C schematic (RK3528A; the pin-to-domain map is the SoC's): VCCIO0
  SDIO0, I2S0_M1, SPI1; VCCIO1 eMMC, FSPI; VCCIO2 SDMMC, UART0, JTAG_M0 ("Operating
  Voltage=1.8V/3.3V", fed by `VCCIO_SD`); VCCIO3 RGMII, SDIO1; VCCIO4 I2S1, PWM, I2C0/1. The E20C
  runs VCCIO0 and VCCIO4 at `VCC_3V3`, VCCIO1 and VCCIO3 at `VCC_1V8`, `VCCIO_SD` from an
  SGM2036-ADJ LDO off `VCC5V0_SYS`. Here the factory tree puts the eMMC on GPIO1 PC4–PD5 (VCCIO1),
  the Wi-Fi's `sdio1` on GPIO3 PA4–PB1 (VCCIO3), the SD on GPIO2 PA0–PA6 (VCCIO2).
- The box's own 1.8 V buses (`/sys/kernel/debug/mmc*/ios`, 7.3.10): the eMMC HS200 at 99 MHz, 1.80
  V; the Wi-Fi SDR104 at 198 MHz, 1.80 V. Their banks read VD clear (VCCIO1 `0x0`, VCCIO3 `0x0`). So
  VD set reads as the 3.3 V side, 🟡: banks 0 and 4 read VD set, 3.3 V on the E20C, not measured
  here. The SD bank reads VD set before, during and after the kernel's 1.8 V switch.
- `vccio_sd`'s select, GPIO4 PB6, read at the GPIO and IOC drivers' offsets on the running box (SD
  at 3.3 V): iomux `0xff55008c` bits 8–11 `0` (GPIO), DDR bit 14 set (output), DR and EXT_PORT bit
  14 set: driven high and reading high.
- In U-Boot after a strip cold boot (`20261224-sd-pb6.log`): reset leaves PB6 an input reading high
  (DDR `0x0`, EXT_PORT `0x00d04800`), VCCIO2 `0x120`. `gpio clear E14`, 1 s: DDR `0x4000`, EXT_PORT
  `0x00d00800`, the pad low; VCCIO2 `0x120`. `gpio set E14`, 1 s: EXT_PORT `0x00d04800`; VCCIO2
  `0x120`. The select pin follows; the SD bank's VD does not.
- The vendor's switch path is the one we run: 6.1's `dw_mmc-rockchip` sets no IO voltage, RK3528 has
  no io-domain, and the factory tree's `vccio_sd` is the same `regulator-gpio`; Android 14 hangs on
  the SH64G too.
- Unknown, three readings software here cannot tell apart: `vccio_sd`'s output does not follow PB6;
  `vccio_sd` does not feed VCCIO2; or VD is sampled once and not live. Next: VCCIO2's VD while the
  JC1S5 runs SDR104 (👤 a card swap): clear means VD is live and the SH64G's switch leaves the bank
  at 3.3 V; set means VD is not live, or the slot never sees 1.8 V for any card.
- Recovered: 7.3.10, the SH64G at high speed, booted 07:09:24, `default old`; capture stopped; the
  box is free.

## 2026-12-24 — the voltage lead dropped; the socket's VDD most likely not switched

- VD's meaning: no source says. Rockchip's RK3528 HAL and U-Boot's `ioc_rk3528.h` give only the bit;
  no vendor kernel or U-Boot code reads any `VCCIOn_POC`; no TRM found. At every reset PB6 is an
  input reading high (pull-up), so `vccio_sd` starts at 3.3 V and VD set fits either a live detector
  or one sampled at power-on.
- The voltage lead dropped, 🟡 by inference: the JC1S5 reads at SDR104 (63.4 MB/s, 148.5 MHz), so
  the host's pads take the card's 1.8 V highs, and the bank follows PB6 for it; the SH64G's switch
  drives PB6 the same way, read back on the pad, while VD stays set. So VD does not track the bank
  live, and says nothing about the switch.
- The socket's VDD: on Radxa's E20C (an RK3528A sibling) `3V3_SD` comes from `VCC_3V3` through R2314
  (0 Ω), no switch, and mainline's `rk3528-radxa-e20c.dts` says so (`vmmc-supply = <&vcc_3v3>`,
  `sd-uhs-sdr104`, the same `vccio_sd` on GPIO4 PB6). The 3518's `vcc_sd` is GPIO4 PA1, the SoC's
  `SDMMC0_PWREN` (unconnected on the E20C); 200 s with PA1 off left the SH64G latched. So this
  board's switch most likely does not cut the socket, 🟡; the board photo does not resolve the parts
  by the slot.
- The vendor's failed switch: 6.1's `mmc_sd_get_cid` is mainline's (only SDUC's `SD_OCR_2T`
  differs): `mmc_set_uhs_voltage` power-cycles and returns `-EAGAIN`, ten retries, then
  `Skipping voltage switch` at 3.3 V. Android 14 hung on the SH64G (2026-12-20), as ours does.
- The host's USB reader runs the SH64G in UHS: 1 GiB at 92.5 MB/s (2026-12-21), past 3.3 V high
  speed's ~25 MB/s.
- So a failed switch cannot be undone on this board; the fix is a switch that succeeds. What the
  card sees from us and not from the reader is unknown. Next: the card clock's rate around the
  switch, in the debug trace (a rebuild).

## 2026-12-24 — one trace for every way our switch could differ from the reader's

What the host's reader gives the SH64G that we may not, each read by the rebuilt `@debug` trace
(`mmc-uhs-switch-trace`, rk35xx-next2 7.3.11 with the clock-gating fix), from the printk stamps and
one line a step:

| Difference                                | Read as                                                                   |
| ----------------------------------------- | ------------------------------------------------------------------------- |
| the card clock during CMD11               | `cmd11 sent`: CLKDIV and `bus_hz`, so the card clock                      |
| CMD11's response to the clock stop        | stamps of `volt_switch irq`, `cmd11 done`, `clock off`                    |
| the clock gated as long as the spec says  | stamps of `clock off` to `clock on` (the core gates 10 ms)                |
| vqmmc's settle time                       | `vqmmc start` to `vqmmc set` stamps; the regulator's `settle` time        |
| vqmmc's voltage when the clock restarts   | `vqmmc` at `clock on`, the regulator's view                               |
| the restart rate: 400 kHz or the old rate | `clock on`: the clock framework's source rate, `bus_hz`, CLKDIV, the card |
| how soon DAT0 is first checked            | `clock on` to the first `busy check`                                      |

Not readable by a trace: the pads' and VDD's analog levels and edges (a meter, declined).

Run (`sdw20`, the debug kernel sha256 `fc49b298…`, strip cold boot, `20261224-sd-clk.log`): ❌, DAT0
still low after 20 ms, then `error -110` at 2.94 s. Every step reads as the spec asks:

| Step              | Stamp (s) | Read                                                     |
| ----------------- | --------- | -------------------------------------------------------- |
| `cmd11 sent`      | 1.620649  | card clock 400 kHz (ciu 800 kHz, `bus_hz` 400 kHz), idle |
| `volt_switch irq` | 1.620926  | 277 µs later; DAT busy                                   |
| `cmd11 done`      | 1.620964  | busy                                                     |
| `clock off`       | 1.622346  | 1.38 ms after CMD11's end; vqmmc 3.3 V                   |
| `vqmmc set`       | 1.622472  | 126 µs for the switch; 1.8 V; the regulator's settle 0   |
| `clock on`        | 1.635101  | gated 12.75 ms; back at 400 kHz, the rate before         |
| first busy check  | 1.636433  | 1.33 ms after the restart; busy, and at all 20 checks    |

So the clock rate, its restart rate, the gate's length and CMD11's timing are ours as the spec says.
The regulator-gpio declares no settling time, so the core's 10 ms gate is all the LDO gets, and
whether `vccio_sd` reaches 1.8 V inside it is analog: unknown. Recovered by the `fdt rm` boot
(07:32:49); the box is free.

## 2026-12-24 — a longer clock gate does not release the SH64G

- The gate made a knob: `mmc_core.uhs_gate_ms` replaces the core's fixed 10 ms in
  `mmc_host_set_uhs_voltage` (the `@debug` trace patch; debug kernel sha256 `fa8f4506…`). The
  factory tree gives `vccio_sd` no settling time (its one `regulator-settling-time-up-us`, 250, is
  `vdd_cpu`'s), so there was no vendor value to start from.
- One strip cold boot per gate, `uhs_release_ms=20`, logs `20261224-sd-gate-{10,50,200}.log`:

  | `uhs_gate_ms` | Clock off → on | DAT0 after 20 ms | SD result    |
  | ------------- | -------------- | ---------------- | ------------ |
  | 10 (control)  | 12.76 ms       | still low ❌     | `error -95`  |
  | 50            | 51.02 ms       | still low ❌     | `error -110` |
  | 200           | 200.45 ms      | still low ❌     | `error -110` |

- vqmmc reads 1.8 V 126 µs after the clock stops in each. So the LDO's settling is not the
  difference, and no `regulator-settling-time-us` goes in the tree. The 10 ms run's `-95` came with
  the SD as `mmc1` that boot; its cause is unread.
- Not yet varied: the 1.38 ms between CMD11's end and the clock stop (the core's busy check and
  `set_ios`), and the 400 kHz clock CMD11 runs at. Recovered by the `fdt rm` boot (07:52:00); the
  box is free.

## 2026-12-24 — the last knobs: CMD11's clock, its stop, the restart rate; the item on hold

- The control run's `error -95` read: after the failed switch, CMD0 times out four times ("Busy;
  trying anyway"), then a CMD55 is answered without `R1_APP_CMD`, which `mmc_app_cmd` returns as
  `-EOPNOTSUPP`; "Card stuck being busy" follows. The same latch, not a second fault. The SD was
  `mmc1` that boot by the two dw_mmc hosts' probe order.
- Three more knobs in the `@debug` patch (debug kernel sha256 `32f98bdd…`): `mmc_core.uhs_stop_ms`
  (CMD11's response to the clock stop, default 1), `uhs_cmd11_hz` (CMD11's clock), `uhs_restart_hz`
  (the clock after the gate). 100 kHz is below the controller's `f_min`, so the core clamps it:
  187.5 kHz is the floor. One strip cold boot each, `uhs_release_ms=20`, each kernel cmdline
  checked, logs `20261224-sd-knob-*.log`:

  | Run                     | CMD11 clock | CMD11 end → clock stop | Restart   | SD result |
  | ----------------------- | ----------- | ---------------------- | --------- | --------- |
  | `uhs_stop_ms=0`         | 400 kHz     | 0.12 ms                | 400 kHz   | ❌ `-110` |
  | `uhs_stop_ms=5`         | 400 kHz     | 5.26 ms                | 400 kHz   | ❌ `-95`  |
  | `uhs_cmd11_hz=187500`   | 187.5 kHz   | 5.42 ms                | 187.5 kHz | ❌ `-110` |
  | the same, `stop_ms=0`   | 187.5 kHz   | 0.14 ms                | 187.5 kHz | ❌ `-95`  |
  | `uhs_restart_hz=187500` | 400 kHz     | 1.39 ms                | 187.5 kHz | ❌ `-110` |

- DAT0 still low after 20 ms in all five; CMD11's interrupt 279 µs after it at 400 kHz, 606 µs at
  187.5 kHz; the Wi-Fi's SDIO came up SDR104 in each.
- Everything a trace can read or vary in our switch is now ruled out. The item is rewritten as on
  hold with two analog questions: the level `vccio_sd` really reaches at the switch, and the card's
  VDD under it; an oscilloscope on both, triggered on CMD11, answers them. The owner keeps hands off
  this one, so it is not asked for.
- Recovered by the `fdt rm` boot (08:12:16): 7.3.10, the SH64G at high speed, `default old`; the
  menu keeps the debug entries; capture stopped; the box is free.
