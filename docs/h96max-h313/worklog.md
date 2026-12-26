# H96 Max H313 worklog

## 2026-11-08 — first contact

- Owner supplied the manufacturer listing URL and specification text; browser fetch failed.
- Owner reports 2 GB RAM, 16 GB eMMC, SD, two USB-A ports, AV, HDMI, Ethernet, 5 V / 2 A, a bicolor
  LED and an IR receiver. USB-A nearest SD understood as the connected OTG port.
- Owner reports serial marked on the PCB; labels, pinout and voltage not yet supplied.
- Host `build/bin/sunxi-fel version`, outside sandbox:

  ```text
  AWUSBFEX soc=00001823(H616) 00000001 ver=0001 44 08 scratchpad=00027e00 00000000 00000000
  ```

- Confirms Allwinner H616/H313 family; does not distinguish exact SoC or PCB.
- Host `adb devices -l`, outside sandbox: empty device list while box was in FEL.
- No payload uploaded and no eMMC writes. Existing loader needs this board's factory boot0.
- Stock Android boot requested to check ADB; completion not reported.
- `board.md` created at owner's request. Documentation key provisional; no board package created.
- Initial contact notes: `build/logs/new-board/contact.txt`.

## 2026-11-08 — USB check after reconnect

- Host queries outside sandbox: `sunxi-fel version` reports no FEL device; `adb devices -l` empty.
- `ioreg -p IOUSB -w 0`: host controllers only, no USB device enumerated.
- `/dev/cu.*`: Bluetooth and debug-console only; no USB serial adapter.
- Cannot determine whether stock Android or U-Boot is running without serial or another visible
  interface.

## 2026-11-08 — OTG-only candidate DRAM initialization

- Owner authorized guessed DRAM settings and specified OTG-only bring-up.
- FEL present again before trial.
- Candidate: existing `boards/tanix-tx1-v2/fel_loader.bin`, LPDDR3 at 600 MHz, built from that
  boards factory settings; not this units factory data.
- `build/bin/sunxi-fel spl boards/tanix-tx1-v2/fel_loader.bin` returned 0; main U-Boot not executed.
- Subsequent FEL version query responded.
- Saved 4096 bytes at RAM address `0x48000000`, wrote a deterministic pattern, read it back and
  restored original bytes.
- Both pattern and readback exactly 4096 bytes, byte-identical; SHA-256
  `67556a1ca3c142f9c4e2eb172a0f660bdb500c48e2b91336875b56e0187fb411`.
- Artifacts: `build/logs/new-board/dram-{original,pattern,readback}.bin`.
- Small RAM window works with candidate settings; full capacity and stability remain untested. No
  eMMC access or writes.

## 2026-11-08 — factory boot0 read pending

- Owner requested reading disk start using the candidate RAM initialization.
- Factory boot0 expected at sector 16, 128 sectors; first MiB capture planned.
- Existing FEL loader exports a writable USB disk; its command help has no read-only option.
- Automatic approval review rejected starting it because host automount could modify eMMC. U-Boot
  launch did not execute.
- `diskutil list external physical` showed no external disk before the attempted launch.
- No retained read-only UMS patch found in local git history. Build runtime available, no active
  build using work volume shown.

## 2026-11-08 — factory boot0 captured over OTG

- Owner explicitly approved writable USB export with immediate unmount and prefix reads.
- `sunxi-fel uboot boards/tanix-tx1-v2/fel_loader.bin` completed; USB gadget `1f3a:1010` appeared.
- `diskutil info /dev/disk15`: UMS disk 0, USB, 15758000128 bytes, 30777344 sectors. Disk unmounted
  successfully before reads; host automount modifications were not checked.
- Two `/bin/dd` reads, each `bs=1048576 count=1`, exactly 1048576 bytes and byte-identical.
  Administrator authentication through macOS dialog.
- Prefix SHA-256: `553249c3398e2933f095bbe6299d6d04feab56a51da1fab2ec773eb8204706cb`.
- Sector 16: `eGON.BT0`, length 65536, header checksum verified. Saved as
  `boards/h96max-h313/factory_boot0.bin`.
- boot0 SHA-256: `804a420ff65e24f9e049a9b7d60f8aef2ce80f5cfd2dbba85ba9b638edca8d78`.
- Factory DRAM parameters: LPDDR3, 600 MHz, para2 `0x08001000` (2048 MiB). Capacity not
  independently stress-tested.
- Versus candidate, parameter indices 5, 7, 26–30 differ: ODT_EN, size, TPR6, TPR10–14.
- Raw DRAM words and prefix copies remain in `build/logs/new-board/`; full eMMC backup pending. No
  host raw writes issued.

## 2026-11-08 — factory-settings loader and firmware extraction

- Added minimal `board.conf` for the FEL loader; PCB identity and final board ID remain pending.
- `./build.sh loader h96max-h313`: U-Boot v2026.10, TF-A v2.14, LPDDR3 600 MHz; 848769 bytes. Log:
  `build/logs/new-board/loader-build.log`. Hardware trial pending.
- Full disk read started from the unmounted candidate U-Boot export, piped through `xz -T2 -1` into
  `backup/h96max-h313-stock.img.xz`; completion and verification pending.
- Decompressed first 40 MiB while backup runs; `sunxi-package` at sectors 24576 and 32800.
- Matching 124389-byte FDTs at disk offsets 13725696 and 17936384. Saved
  `boards/h96max-h313/factory_board.dtb`; SHA-256
  `7288e0ed6f6ae677f610a4f98af0ea6e86b8cea5c4010f2c8a4efbf120c2e13f`.
- `dtxpy.py -n kernel-h616-vendor-4.9` produced `factory_board.dts`; round-trip check passed.
- Tree configures AXP1530, EMAC1 RMII and AC200 on TWI3/PWM5. Wi-Fi SDIO1 reset PG18; Bluetooth
  reset PG19. Chip identity still unknown.
- LED policy in tree: PH6 power, PH7 standby; colors and polarity require checking.

## 2026-11-08 — radio marking

- Owner reports AIC8800 marked on PCB; full suffix not supplied.
- Existing `modules/aic8800.conf` selects rk35xx kernels only. Driver has an Allwinner compatibility
  patch; sunxi64 build and hardware validation pending.
- Existing firmware package holds D80 variants; fitted revision must be identified before choosing
  firmware.

## 2026-11-08 — PCB photos and kernel builds

- Owner supplied `image1.jpeg`–`image3.jpeg`, `pcb-top.jpeg`, `pcb-bottom.jpeg`, `pcb-wifi.jpeg`.
- Top silkscreen: `BA979_627_V1.0 24353`; date code not interpreted as a calendar date.
- Radio marking and bottom sticker: AIC8800D40L. Serial holes beside AV: RX, TX, GND from top to
  bottom in bottom photo; voltage unmeasured.
- SoC and memory markings under heatsink; no identification from those markings yet.
- `pcb-bottom.jpeg` includes unit address/serial stickers; redact before staging the photo.
- Provisional ID collision found: `boards/h96max-3518/board.conf` retires the old `h96max-h313`
  package. Proposed `h96max-h313-ba979`; confirmation pending.
- AIC8800 selected for `sunxi64` and `sunxi64-next` in its module config.
- Kernel builds pass on 6.18.62 and 7.3.3, including AIC8800 modules; logs
  `build/logs/new-board/kernel{,-next}-build.log`. No hardware validation yet.
- Candidate mainline tree compiles through `./build.sh board-dtb h96max-h313`. Based on the existing
  H616 conversion, checked against this unit's factory differences in
  `build/logs/new-board/factory-differences.json`.
- Candidate enables SD with PF6 detect, separates Wi-Fi PG18 from Bluetooth PG19, sets power LED
  active-low, removes sibling eMMC sample delay and remote map, and adds EMAC1/AC200 wiring. No boot
  test yet.

- Owner confirmed PCB name exactly `BA979_627_V1.0`; `BOARD_PCB` already matches. Printed `24353`
  remains separate, not `BOARD_DATE`.

- First super extraction attempted before the streamed backup contained the whole partition:
  1789633142 of 2147483648 bytes. Repeated after more data arrived; full super extracted and LP
  metadata header/table SHA-256 checks pass.
- Extracted system, vendor and product logical partitions under `backup/h96max-h313-extracted/`; no
  per-unit data copied into the public tree.
- Boot partition banner: Linux 4.9.170, build 424, 2026-06-22; Android boot header v2. System/vendor
  properties report release 14 and SDK 29.
- PCB-name search found the same silkscreen in the H96 Max H313 discussion:
  https://4pda.to/forum/index.php?showtopic=1098233&st=180 . Runtime claims from other units are not
  used as this unit's evidence.

## 2026-11-08 — firmware available before full backup completes

- Read AIC firmware directly from extracted vendor filesystem while disk backup continues.
- Saved both `aic8800d80/` and `aic8800dc/` sets and stock AIC modules under
  `backup/h96max-h313-extracted/`.
- D80 set has seven files. `fw_adid_8800d80_u02.bin` matches the shipped file; the other six differ.
  Hashes and sizes: `backup/h96max-h313-extracted/firmware-comparison.tsv`.
- Stock userconfig differs in line endings and disabled loss/offset settings; no firmware
  replacement chosen before hardware validation.
- Stock BSP module names the D80 firmware paths and `aicbsp_8800d80_fw_init`; this alone does not
  prove which path runs on the fitted D40L.
- Built driver has D40/D80 compatibility code and D40N/LN/WN SDIO IDs. This unit's SDIO ID and
  revision remain unread.
- Normal U-Boot also builds against the candidate board tree: 810817 bytes,
  `build/out/uboot/h96max-h313/u-boot.bin`; log `build/logs/new-board/uboot-build.log`.

## 2026-11-08 — full factory backup verified

- `backup/h96max-h313-stock.img.xz` complete; disk read returned 0 and exactly 15758000128 bytes,
  matching exported media size.
- Full xz decompression passes integrity checks and returns exactly 15758000128 bytes.
- Raw SHA-256: `9faf1761f0a2e5d21168e378a231cab22e792f276d057f063e5bf5b40d5715fe`.
- Initial MiB and boot0 match the earlier independently captured prefix.
- Verification: `build/logs/new-board/backup-verification.txt`; six window hashes retained privately
  in `backup/h96max-h313-stock-verification.json` for the next loader's readback.
- Export ejected after verification. Next hardware step: re-enter FEL, test the factory-settings
  loader and read back the recorded windows.

## 2026-11-08 — OTG-only diagnostic payload prepared

- Previous turn made progress: full backup verified and export ejected.
- FEL recheck reports no device; no user readiness confirmation yet. Hardware loader trial remains
  pending.
- Added `validate-build ramboot` to build a diagnostic initramfs through the standard build
  container.
- Build for 7.3.3 succeeds; archive includes matching kernel/modules, firmware, BusyBox, kmod,
  stress-ng and network tools.
- Offline dependency check found `/lib` missing after extracted packages; fixed merged-/usr links,
  then verified kmod resolves the sunxi USB controller dependency chain and stress-ng runs in the
  extracted root.
- Build log: `build/logs/new-board/ramboot-build.log`; outputs
  `build/out/validate/7.3.3-tvb-sunxi64/{Image,ramboot.cpio.gz}`. Hardware boot not tested.
- Prepared `build/logs/new-board/ramboot.env` and `ramboot-loader.bin`: factory-settings SPL with
  uEnv address/length seeded before execution and checksum recomputed. This avoids depending on
  post-SPL header updates reaching U-Boot; the path remains an untested candidate.
- Payload selects USB0 peripheral mode only in the RAM copy of the kernel tree, disables its
  competing host controllers, and starts the diagnostic initramfs. No storage write commands or disk
  mounts.

## 2026-11-08 — waiting for a fresh FEL entry

- Previous goal turn made progress: diagnostic initramfs and boot payload prepared and checked
  offline.
- Third consecutive goal turn requiring FEL re-entry: `sunxi-fel version` still reports no device.
- USB tree shows host controllers only; no USB serial adapter is present.
- No live build or backup remains to wait on. Hardware tests require reconnecting USB with recovery
  held, DC unplugged, and readiness confirmation.
- Goal blocked on that physical action. Factory-settings loader, Linux RAM boot, RAM stress and
  component validation remain untested.

## 2026-11-08 — SD image requested

- Owner re-entered FEL. `sunxi-fel version` responded; this unit's factory-settings SPL ran and a
  4096-byte RAM pattern matched on readback.
- Tried uploading a 32 MiB Image, candidate DTB, 147868932-byte diagnostic initramfs and uEnv data.
  Host cap killed the upload after 180 seconds; log `build/logs/new-board/ramboot-upload.log`.
- Subsequent FEL version query returned USB overflow. No kernel boot was observed; no eMMC write
  command issued.
- Owner directed SD-first kernel bring-up whenever SD is available, and requested the SD image.
  Cancelled the RAM-boot route; no upload process remains live.
- Qualified candidate package/directory as `h96max-h313-ba979` to avoid the legacy RK3518 transition
  package. Model remains H96 Max H313; PCB is `BA979_627_V1.0`.
- First SD candidate selects 7.3.3 (`sunxi64-next`), whose carried patches include EMAC1 and
  AC200/PWM support. 6.18 Ethernet path remains pending.
- Regenerated DTB with qualified compatible and model `H96 Max H313 (BA979_627_V1.0)`; added the
  board package list using common scripts.

## 2026-11-08 — SD candidate built and checked

- Built board package and `tvb-base`; image step completed through
  `./build.sh image h96max-h313-ba979`.
- Image: `build/out/images/tvbian-h96max-h313-ba979-trixie-2026-11-08.img.xz`, 970 MiB raw; root
  starts at sector 32768.
- Raw image SHA-256: `5f5cc99654f5541762de73f27d6f1a41e1f3be0645d90e58c50cc8fe5faa26dc`.
- Image checks pass: MBR/root range, packaged bootloader, kernel Image, DTB, board ID, PCB name,
  root UUID and read-only e2fsck.
- Extlinux selects 7.3.3, the packaged board DTB and root by UUID; no eMMC install performed.
- SD card is `/dev/disk14`, Built In SDXC Reader, protocol Secure Digital, 63864569856 bytes. It is
  classed internal by macOS, so `diskutil list external physical` missed it.
- Started guarded write with metadata/size checks and complete image readback; result pending.

- SD flash process is waiting on the macOS administrator-password dialog; no card write has started
  yet.

## 2026-11-08 — SD flashed; owner reports boot

- SD write and full readback passed: 1017118720 bytes on disk14; readback SHA-256
  `5f5cc99654f5541762de73f27d6f1a41e1f3be0645d90e58c50cc8fe5faa26dc`.
- Cleared stale backup GPT at the card end. Evidence:
  `build/logs/new-board/sd-flash-verification.json` and `sd-flash.log`.
- Owner reports the box appears booted. Initial SSH query for `h96max-h313.local` failed hostname
  resolution; runtime identity and root device not yet read.

## 2026-11-08 — first live validation over Wi-Fi

- Owner reports HDMI boot without visible errors, working USB keyboard, root password changed, SSH
  key added and Wi-Fi configured.
- SSH succeeds as `root@h96max-h313`; kernel 7.3.3, model `H96 Max H313 (BA979_627_V1.0)`.
- Root is the SD card: root block device reports type SD; separate 14.7 GiB MMC has boot0/boot1
  companions and remains unmounted. Evidence: `build/logs/new-board/ethernet-deferred.log`.
- Kernel maps 2048 MiB; systemd holds the watchdog at 80 seconds. Neither RAM stress nor watchdog
  reset has been tested.
- Current Ethernet probe is deferred: AC200 clock unavailable, then MDIO registration deferred; no
  eth0 registered. `CONFIG_PWM_SUN20I` and `CONFIG_MFD_AC200_EPHY_CTL` are disabled. Evidence:
  `ethernet-deferred.log`, `pwm-config.log`.
- Owner reports an earlier brief Ethernet connection and later loss; its initial cause is not
  established by the current boot's deferral.
- Building experimental modules on the host for a live dependency test before committing a
  kernel-config fix.
- AIC8800D40L enumerates as SDIO `c8a1:0082` / `c8a1:0182`, loads the shipped D80 firmware, and
  carries the working SSH link. Driver reports MAC source random; stable fallback remains to fix.

- Experimental build first stopped on 7.3 integer panic options; second stopped because NTFS3
  ACL/compression were requested while NTFS3 itself was off. Read Kconfig and compared all fragment
  values together; experimental overrides use hung-task panic 0, soft-lockup panic 1 and enable
  NTFS3 as a module. No running kernel change.

- Third experimental build failed because modular AC200 core and PHY shared a module name. Root
  cause of all three failures: the experimental FRAGMENT override omitted the existing
  `kernel/sunxi64-next.fragment`, which already handles the integer panic options, NTFS3 parent and
  built-in AC200 core.
- Stopped after three failed attempts. Corrected the experimental manifest to retain both existing
  fragments and add only PWM_SUN20I and MFD_AC200_EPHY_CTL. No fourth build started.

- Initial RAM check passes: stress-ng verified 1400 MiB for 60 seconds, exit 0, no failed workers.
  Readback log: `build/logs/new-board/ram-first-60s.log`. Longer RAM/thermal validation remains
  pending.
- Six independent Linux eMMC readback windows match the factory backup, including primary/secondary
  boot packages and the end of disk; log `build/logs/new-board/emmc-readback.log`. No eMMC data
  write.
- Installed packaged test tools on the SD root: ethtool, stress-ng, iperf3, fio and evtest; no
  package upgrades or kernel change.

## 2026-11-08 — steering and resume state

| Item               | Current state                                   | Evidence                                         |
| ------------------ | ----------------------------------------------- | ------------------------------------------------ |
| Access             | Wi-Fi SSH, `root@h96max-h313`                   | Live command capture                             |
| System             | 7.3.3, correct PCB model, SD root               | `first-wifi-system.log`, `ethernet-deferred.log` |
| HDMI, keyboard     | Owner verified login                            | Owner report; USB HID log                        |
| RAM                | Initial verified test passed                    | `ram-first-60s.log`                              |
| Ethernet now       | No eth0; clock/PHY probe deferred               | `ethernet-deferred.log`, `pwm-config.log`        |
| Earlier Ethernet   | Brief connection reported; cause unknown        | Owner report                                     |
| Wi-Fi MAC          | Driver reports random fallback                  | `first-wifi-system.log`                          |
| Factory data       | Full backup verified; six Linux readbacks match | `emmc-readback.log`                              |
| Experimental build | Stopped after three failures                    | `ethernet-module-build*.log`                     |

Log paths in this table are under `build/logs/new-board/`.

- Steering: use SD for kernel bring-up when the slot is available; FEL remains for identification,
  backup and recovery. The untested RAM-boot helper was removed.
- Build steering: the experimental FRAGMENT override omitted the existing next-kernel fragment. The
  corrected manifest retains `kernel/sunxi64.fragment`, `kernel/sunxi64-next.fragment` and the
  experimental fragment, which now adds only `CONFIG_PWM_SUN20I=m` and
  `CONFIG_MFD_AC200_EPHY_CTL=m`.
- Diagnostic steering: missing providers explain the current deferred probe, but do not establish
  why the owner could connect through Ethernet earlier. Prior-boot kernel and NetworkManager records
  still need examination; inherited bootloader clock state is not a proven explanation.
- No fourth build, live module load, reboot or eMMC install has been performed.
- Next: reconcile the earlier Ethernet connection, then resume the corrected build after the owner's
  go-ahead. Longer RAM validation, watchdog reset, Bluetooth, remote, LEDs, video/audio and the
  other kernel remain pending.
- Detailed corrections were recorded in `steering.md`, since folded into the section below; current
  hardware claims remain in `board.md`.

## 2026-11-08 — Ethernet: AC300, not AC200

- Earlier Ethernet connection: unreconstructable. The previous boot's journal holds its first six
  seconds only; the journal lives in RAM until shutdown.
- `kernel/sunxi64.defconfig` names `PWM_SUNXI_ENHANCE`, `AC200_PHY_CTL` and `AC300_PHY`, which no
  carried patch defines. 7.3's patches define `PWM_SUN20I`, `MFD_AC200_EPHY_CTL` and
  `XPOWERS_ACX00_PHY`; none was enabled. 6.18 carries none of the EMAC1, EPHY or PWM patches.
- Added `PWM_SUN20I` and `MFD_AC200_EPHY_CTL` to `kernel/sunxi64-next.fragment`; build passed. Live
  `insmod` of both: `ac200-clock` resolved, then the AC200 core's first read at TWI3 0x10 timed out,
  `mv64xxx: I2C bus locked`.
- Trace (`pwm`, `i2c` events) across a rebind: PWM5 applied enabled, 21/42 ns, `err=0`; the two-byte
  read at 0x10 returned -110 after 2 s. Rails `aldo1` 1.8 V and `dldo1` 3.3 V always on.
- Factory tree agrees on TWI3 PA10/PA11, 0x10, PWM5 bypass; its `gmac1` names no EPHY. Stock kernel
  carries both `acx00_i2c_probe` and AC300 EPHY calibration code.
- SID `sunxi-sid0` bytes 0x2c–0x2d: `07 05`, word `0x0507`. Bit 8 set: AC300 package; calibration 7;
  low-calibration bit clear. No AC200 to answer on TWI3.
- Our U-Boot has no SID-based AC300 switch, which the carried H616 tree relies on. Tree now
  describes a fixed `x-powers,ac300-ephy-package` at MDIO address 0, clocked from PWM5, with the SID
  `ephy-config` cell; TWI3, AC200 and its EPHY control removed. EPHY and EMAC1 supplies moved from
  1.8 V `aldo1` to 3.3 V `dldo1`.
- Fragment now `PWM_SUN20I=m`, `XPOWERS_ACX00_PHY=m`; `MFD_AC200_EPHY_CTL` dropped.
- Tree audit against the factory tree: SD detect PF6 gains the factory's pull-up; stale comments
  copied from the Tanix TX1 corrected (remote count, keymap, PMIC rail sources). Port G voltage, CPU
  OPPs and Bluetooth stay pending in `dtb.md`.
- On the box: new `board.dtb` installed, the previous kept as `/usr/lib/tvb/board.dtb.known-good`;
  `pwm-sun20i.ko` and `xpowers-acx00.ko` copied into the running kernel's tree, `depmod`.
- First reboot: `EMAC reset timeout`, probe -110. The initramfs, built before the modules existed,
  lacked `xpowers-acx00`. `modprobe` and a rebind brought `eth0` up at 100 Mb/s full duplex.
- `update-initramfs -u`, reboot: PHY `X-Powers AC200/AC300 EPHY` attached at 12.4 s, link up at 14.5
  s, DHCP lease unchanged, nothing deferred.
- iperf3 over `eth0`, 10 s each way: host to box 94.0 Mb/s, box to host 91.5 Mb/s. Interface
  counters confirm the traffic on `eth0`, not `wlan0`; zero errors, drops or misses.
- Files: `kernel/sunxi64-next.fragment`, `boards/h96max-h313-ba979/board.{patch,dts,dtb}`,
  `docs/h96max-h313-ba979/{board,dtb}.md`, `docs/todo/allwinner.md`.

## 2026-11-08 — the H96 remote, and the ID `h96max-h313`

- Owner: the box ships the remote the other H96 Max models do. Stock's IR wake list holds NEC
  address `0xfb04` (power 0x08), the 3518's and M2 Plus's bundled remote.
- `0049`–`0050` add `rc-h96max`: the 3518's 22 `0xfb04` keys as NEC scancodes `0x04cc`, every one
  canonical; the M2 Plus's tree carries 12 more stock entries no button sends.
  `checkpatch.pl --strict` clean; both apply with `-F0` on 6.18.62 and 7.3.3. Tree:
  `linux,rc-map-name = "rc-h96max"`.
- On the box after a reboot: `Registered IR keymap rc-h96max`, `sunxi-ir` on `rc1`, NEC selected.
  Button presses pending.
- Owner chose the ID `h96max-h313`, which the 3518 carried until its rename. The live index holds
  RK3518 `tvb-h96max-h313` 1–3 and the transition `1:1`. `boards/`, `docs/` moved; compatible
  `h96max-h313,h313-tvbox`; `BOARD_EPOCH=2` so its versions sort above both; `plan.sh` versions a
  board in its epoch. The 3518 keeps `BOARD_RENAMED_FROM` for its `Replaces`/`Breaks`; no transition
  is built for a name a board now holds.
- `board-check` refusing `tvb-h96max-h313` on an rk35xx loader names `tvb-h96max-3518` and one
  command: `apt install tvb-h96max-3518 tvb-h96max-h313-`. Run on this box against a dummy rk35xx
  deb: refused, exit 1.
- A trixie container, stand-in debs with the live index's relations. Old `3`: `apt upgrade` takes
  `2:1` (no hook there; on an rk35xx eMMC the hook refuses it); the swap removes it and installs the
  3518 with no overwrite. 3518 with the transition `1:1`: `apt upgrade` holds `2:1` back; the swap
  removes the transition.
- Wi-Fi took a new DHCP lease after the reboot (`.252`): the random fallback MAC.

## 2026-11-08 — AV out, Ethernet at every boot, a stable Wi-Fi address

- Ethernet backported to 6.18: `0708`, `0712`–`0715`, `0720`–`0721` on `sunxi64`. `0712`'s Makefile
  context and `0721`'s autonomous-EEE hook differ on 6.18: the 7.3 forms moved to `next/`. 6.18
  builds; not yet booted.
- A reboot lost Ethernet: `EMAC reset timeout`, probe -110. The EMAC's RMII reset needs the AC300's
  clock, which the PHY driver sets up; as modules, the PHY driver loaded after the MAC probed.
  `PWM_SUN20I` and `XPOWERS_ACX00_PHY` now built in: Ethernet up at boot, the PHY attached at 12.4
  s.
- Composite, forced on, 7.3: `vblank wait timed out`, TCON TV1 zero interrupts, as on the Tanix TX1.
  Live, during a mode set: TCON-TOP `0x020` bit 21 alone started TCON TV1 at 50 interrupts/s; bit 4
  alone nothing; both doubled the rate. Mainline gates TV1 at bit 24, R40's. Allwinner's
  `lowlevel_v33x/tcon/de_lcd_type.h`: TV0 gate 20, TV1 gate 21; `tv1_clk_src` bit 4, from the TVE.
- The owner, through the CTIA-to-OMTP adapter: no signal with the gate alone; colour bars, greenish,
  once TVE `0x004` bit 16 (composite enable) was set too. PAL as well as NTSC: greenish, so RGB into
  a YCbCr encoder; `sun4i_tv`'s color correction is a no-op on DE3.3.
- Wrong turn: a PAL frame into an NTSC encoder. The connector's "TV mode" property, NTSC by default,
  picks the encoder's standard, not the display mode; PAL needs `TV mode` set to PAL.
- With the gate, composite enable and YCbCr out in the driver: colour bars, every other line black,
  slight flicker. Allwinner's `drv_tv.c` drives composite progressive: 720x576 of 864x625 and
  720x480 of 858x525 at 27 MHz, `b_interlace = 0`, TV1 clocked by the TVE; only YPbPr is interlaced.
- `0098`: the H616's TV1 gate at bit 21, its clock from the TVE. `0089`: composite enable in the
  tables, YCbCr from the CRTC's format, and Allwinner's progressive timing as the adjusted mode. The
  owner: a full picture, good colours, PAL 576i.
- Sound on the jack: line out and DAC were muted at boot. Unmuted, `speaker-test` heard on the TV.
- Wi-Fi address: the driver's eFuse read is empty. `99-stable-mac.patch` now takes the tree's
  `local-mac-address` after the eFuse: `12:00:c9:bf:a2:74 from device tree`, stable.
- Allwinner's secure storage, sector 12288: an index of `name:size`, CRC32 at 4092; 4 KiB slots from
  sector 12304, primary then backup, magic `0x17253948`, data at 0x64, CRC32 of 3172 bytes at 3172.
  Items `wifi_mac`, `mac` and `snum`. The owner: `mac` is the label's Ethernet address, with
  Amediatech's registered OUI. The Tanix TX1 holds its label address as `mac` too.

## 2026-11-08 — AV audio channel order

- `speaker-test -c 2 -t wav` on the codec: the owner hears left and right swapped through the
  CTIA-to-OMTP adapter. The same cable on the H96 Max M2 Plus: channels right, red and yellow
  swapped.
- Stock's driver, Allwinner's `sound/soc/sunxi_v2/snd_sun50iw9_codec.c`: left mixer from
  `LMIX_LDAC`, right from `RMIX_RDAC`; `LINEOUTL_SEL`/`LINEOUTR_SEL` pick each side's own mixer at
  0, their reset value, which init leaves alone; stock's audio XML names no H616 control. Mainline
  programs the same: "DAC Playback" on, "DAC Reversed" off, "Line Out Source" 0. The swap is the
  board's jack wiring.

## 2026-11-08 — factory addresses from secure storage

- U-Boot boots from the SD: the boot ROM tries it before the eMMC; the card's boot area reads
  `U-Boot 2026.10`. Mainline derives each `ethernetN` alias's address from the SID; it has no
  secure-storage reader.
- `0005`: U-Boot reads secure storage's index and items, CRC-checked, and sets `ethaddr` from `mac`
  and `eth1addr` from `wifi_mac`. Built, written to the SD's boot area over SSH, read back equal.
- After a reboot: Ethernet on the label's address, Wi-Fi on `wifi_mac`, the AIC8800 logging
  `from device tree`; both new DHCP leases.
- Bring-up: the chip's eFuse first, then the label or its factory store; check N21 added. The Tanix
  TX1's ATBM eFuse address carries AltoBeam's registered OUI and stays.

## 2026-11-08 — Bluetooth

- Stock: UART1 PG6–PG9 with RTS/CTS, `bt_rst_n` PG19 driven high by the vendor rfkill, `bt_wake`
  PG17 high, host wake PG16. The board tree had no UART1.
- Tree: UART1 enabled, `aicsemi,aic8800-bt` at 1.5 Mbaud, as on the R69-1; gpio-hogs hold PG19 and
  PG17 high. Kernel: `linux-vendor-rockchip/6.12/bluetooth-hci-h4-serdev.patch` on both sunxi
  kernels.
- First boot: no `hci0`. The conf edit had asserted on 6.18's conf, missing the anchor, and written
  nothing; the build carried 267 patches as before. Fixed per conf.
- The hogs landed on PA6, an EMAC1 RMII pin, and the second failed: 7.x's `gpiochip_add_hog()` hogs
  the first cell as the line, after running the cells through of_xlate only for flags. On sunxi's
  three cells that is the bank. `next/0039` hogs the line of_xlate names; PG19 and PG17 now held.
- `hci0` `UP RUNNING`, errors 0; LE only. An LE scan: 123 reports in 12 s. The controller's address
  `0B:3B:22:AC:88:20` has the I/G bit set: no eFuse address.
- `0040`: an AIC8800 whose address is made up takes the tree's `local-bd-address`; an eFuse address
  stays. U-Boot's `0005` sets `bdaddr` one above `eth1addr`, and `CONFIG_BLUETOOTH_DT_DEVICE_FIXUP`
  writes it on the node. After a reboot: `88:00:D4:D4:3A:B3`, the Wi-Fi's plus one; a scan, 117
  reports in 10 s.

## 2026-11-08 — 6.18

- 6.18.62 with every fix, booted once as the default: Ethernet on the label address, the AC300 PHY
  attached at boot; Wi-Fi `from device tree`; `hci0` `UP RUNNING`, errors 0, the Wi-Fi's address
  plus one; hogs on PG17 and PG19 through 6.18's own hog code; `rc-h96max` registered.
- Composite, PAL on connector 74 (76 on 7.3): TCON-TOP bits 4 and 21, TCON TV1 progressive 720x576
  of 625 lines at 27 MHz, TVE `0x07070001`, no vblank timeout: 7.3's working state. Picture not
  watched; a todo. Default back to 7.3.3.
- Owner: 6.18 is the board's kernel, 7.3 the `-next` one. `BOARD_KERNEL=sunxi64`; on the box,
  `U_BOOT_DEFAULT="l1"` in `/etc/default/u-boot` boots 6.18 first.

## 2026-11-09 — the unattended bring-up pass, 6.18.62 and 7.3.3

- Tools: `display.py` gained every plane at once by writeback; `video.py` AFBC and deinterlace
  suites and an interlaced clip; `gpu.py` runs dEQP from a `deqp` package (VK-GL-CTS
  `opengl-es-cts-3.2.11.0`, `deqp-runner` 0.20.3, as Mesa 25.0.7's CI) against Mesa's G52
  expectations. glmark2's `--validate` dropped: on DRM its surface is fullscreen, llvmpipe fails the
  same scenes.
- Tree: the CPU table is now the factory's, every bin: SID speed `0x5c00`, bin 4, 480–1416 MHz to
  1150 mV, DCDC2 capped at 1160 mV. The Tanix TX1's table it replaced topped at 1344 MHz. The
  writeback node added; the phantom PH9 recovery key removed.
- 7.3's `next/0276` and `next/0281` passed their blob size as 7.x's new `max_size`: short LUT and
  HDR10+ blobs were taken. Fixed; display.py 35/35 on both kernels.
- Results in the Test report. Failures and gaps: Wi-Fi country ignored, USB input unnamed, 100 s
  `s2idle` resets, 7.3's lockup only by watchdog, 6.18's CEC address missing, heat throttles at 70
  °C. Each is a todo.
- dEQP, every 20th case: 4980 pass, 0 unexpected, on both kernels with our Mesa.

## 2026-11-09 — glmark2 on our Mesa

- `glmark2-es2-drm`, full suite on screen, 2256×1504, 6.18.62, Mesa `25.0.7-2+deb13u1+tvb0`: 122.
  The 41–42 before was Debian's Mesa, pulled in by `glmark2-es2-drm`; the published repo has no
  Mesa.

## 2026-11-09 — eMMC at HS200

- Tree: `max-frequency` 100 MHz and `mmc-hs200-1_8v`, stock's; was DDR52 at 50 MHz.
- 6.18.62: `mmc0: new HS200 MMC card`, tuned at 100 MHz. `fio` read-only on the eMMC: 88.9 MB/s
  sequential, 3815 IOPS random 4k; was 75.5 MB/s, 2966 IOPS. Two warm reboots, HS200 each, no eMMC
  CRC or timeout in dmesg.
- SD: stock claims UHS to SDR104 at 150 MHz, I/O switched between DLDO1 and ALDO1 by two `vqmmc*sw`
  supplies; left at high-speed, in the board's todo.

## 2026-11-09 — Bluetooth address through the `bluetooth0` alias

- U-Boot `0006`: `local-bd-address` on the node `bluetooth0` names, the compatible as fallback;
  `CONFIG_BLUETOOTH_DT_DEVICE_FIXUP` dropped from `uboot/sunxi-h616.conf`. Tree: `bt:` label,
  `bluetooth0 = &bt`.
- Written to the SD's boot area at 8 KiB over SSH, read back equal. After a reboot, 6.18.62: `hci0`
  `88:00:D4:D4:3A:B3`, Wi-Fi `88:00:d4:d4:3a:b2` plus one.

## 2026-11-09 — `BOARD_EPOCH` dropped

- The plan continues a board's versions in the newest epoch published: `tvb-h96max-h313` holds
  `1`–`3` and the transition `1:1`, so the H313's next is `1:2`. No key in `board.conf`.
- The 3518's `Breaks: tvb-h96max-h313` is unversioned now that a board holds the name: a migrated
  box drops the empty `1:1` and is never offered the H313's package.

## 2026-11-09 — the printed address is on the PCB

- `pcb-bottom.jpeg`: a sticker reads `MAC:900EB3D69ABA`, beside
  `BA979 V1.0 AIC8800D40L HCY3802 2+16 BSK260910001`; the top's silkscreen has an empty `MAC:` box.
  Not on the enclosure, as the entries above say.

## 2026-11-09 — RAM bandwidth

- `stress-ng --stream`, 15 s, read / write MB/s, one instance then four: H313 858/572, 831/554; M2
  Plus (DDR3) 1267/844, 2833/1889; M20 (LPDDR3) 954/636, 2087/1392. One core saturates the H313's
  bus; the Tanix was offline.

- The flat ceiling is the H616's: the Tanix TX1 V2.0 shows the same, 861 / 841 MB/s on one and four
  cores, and both run their factory boot0's DRAM settings. 4K reaches the screen only as AFBC.

## 2026-11-09 — LED colours

- The owner: blue while running, red asleep, off and booting. `power` (PH6) is blue, `standby` (PH7)
  red: `color` added to both nodes.

## 2026-11-09 — LEDs keep their state

- `retain-state-suspended` and `retain-state-shutdown` on both LED nodes, as the trees phase's graft
  asks: the sleep and shutdown hooks set the colour, and the LED core no longer turns it off after.
- `systemctl suspend`, 21 s of s2idle with an RTC wake: red asleep, blue on resume, watched by the
  owner. `rtcwake -m freeze` alone bypasses systemd's sleep hooks and leaves it blue.

## 2026-11-10 — the CPU ran rows stock never gave this chip

- Found comparing the two H616 trees' conversions of one factory property: the Tanix renumbers
  `opp-supported-hw`, this tree passed the factory's masks through. Stock selects SID `0x5c00`'s
  rows by bit 2 (the Tanix's worklog, 1344 MHz as `0x04`); mainline's `sun50i-cpufreq-nvmem` maps
  `0x5c00` to bin 4 and selects bit 4. So 6.18 ran another grade's rows: 480–1416 MHz, 1416 at 1150
  mV, and 1008 and 1200 MHz 70 and 50 mV under stock's 1020 and 1100.
- Each mask renumbered: bit 4 now marks the rows bit 2 marked, the factory's frequencies and
  voltages as they are. The other grades' mapping is unknown, said so in the tree.
- On the box, 6.18.62: 480, 600, 792, 1008, 1200, 1344 MHz, stock's ladder.
  `stress-ng --cpu 4 --cpu-method all --verify` 90 s: 0 failed, 1344 MHz at `vdd-cpu` 1120000 µV,
  63–66 °C. The previous tree kept as `/usr/lib/tvb/board.dtb.opp-before`. 7.3 not yet booted on it.

## 2026-11-11 — the tree is the translation and its board facts

- `boards/h96max-h313/board.patch` now applies to `translate.py`'s tree, not the factory's: 52
  changed lines, board identity, fitted and not-fitted blocks with their reasons, the AC300 EPHY.
- What the old patch copied from the X96 Mate, Orange Pi Zero3 and X96Q went: rail names, DCDC1
  810–990 mV, DCDC3 fixed at 1.2 V, `mali-supply` on DCDC1, `psci-1.0`, `vqmmc` at 3.3 V. DCDC1 and
  DCDC3 keep the vendor's span, so their boot voltages stand; DCDC2 is held to the CPU's OPPs,
  900–1120 mV, stock's own.
- Port G at 1.8 V, as stock's `sdio-used-1v8`. The CPU table in mainline's form, one row a
  frequency, `opp-microvolt-speed4`: the same ladder. Vendor pin groups by mainline's names, with
  `emac1` for EMAC1's pins, which mainline's pinctrl knows and `gmac1` it did not.
- Kernel: `0046` is upstream's H616 SRAM series, so the tree names the video engine's SRAM as
  upstream does; `0707` gives mixer 0 the IOMMU; `0725` adds the TV encoder; mixer 1 keeps the
  display series' `CLK_BUS_MIXER0`, where the retired `0041` had `CLK_BUS_MIXER1`, under which
  composite was tested. Both kernels now apply the same H616 dts patches, 6.18 with `0436`–`0439`
  backported first, so their dtsi are one file. Not yet built or booted.

## 2026-11-12 — regression, both kernels; bank supplies, the Bluetooth node

- Each pin bank's supply as measured: `PIO_POW_VAL` (`0x0300b348`) reads `0x5c`, the mode the tree
  sets, on both kernels.
- The AIC8800's Bluetooth is a `bluetooth` node under its UART with `reset-gpios` and
  `device-wakeup-gpios`, for the serdev driver patch, in place of GPIO hogs. The keymap is
  `rc-h96max-h313`, after the board.
- `validate.sh` and `reboots.sh` 5 on 6.18.63 and 7.3.4, tree `51c67e84`: 49 lines each. Wi-Fi
  128/154 and 122/153 Mbit/s at 40 MHz HE; BLE scan 21 and 16; HDMI connected, CEC `1.0.0.0`; both
  cards play at both rates; no MMC error, failed unit or IOMMU fault; every reboot back.

## 2026-11-14 — s2idle: devices resuming in parallel hang the box

- Since the tree changes after `d3bb7be`, an RTC-timed s2idle on 6.18.63 sleeps and never comes
  back: resume runs through the USB devices, then nothing, the box hung until power-cycled. The
  11-09 tree wakes on the same kernel, so the cause is a tree change. Ruled out one at a time: the
  0092 watchdog patch, `timer@3009000`, Ethernet, Bluetooth and the whole SDIO host, the old
  Bluetooth hogs, the CPU pinned at 480 MHz, the RTC; debug printing makes it wake 2 of 3.
- `pm_async=0` wakes 8 of 8; back to `1` on the same boot, the first sleep hangs. A resume ordering
  race: some device resumes before one it needs, a dependency the tree no longer gives.
- Unbinding to find it: `i2c@5002c00` alone, then sound, Cedrus, the deinterlacer, Panfrost and the
  EHCI/OHCI hosts together, still hang. Per-device `power/async` needs `PM_ADVANCED_DEBUG`, not set.
  Left: display, eMMC, the timers. Unbinding the display engine deadlocks in
  `drm_connector_free_work_fn`, `musb-sunxi` oopses, `sun8i-ce` warns in `crypto_unregister_alg`.
- `pm_async=off` on the board's command line: 5 of 5 wake on the installed package.

## 2026-11-22 — a user's box does not boot from its eMMC

- A user's box, same PCB, boots from the SD but not from the eMMC, whether installed with
  `tvb-install` or over FEL: red LED, no picture. Its AV button never entered FEL either.
- First guess, wrong: U-Boot leaves the eMMC's supplies on the AXP313A off. It does not: the SPL
  sets only the CPU and DRAM rails, and U-Boot already reads this eMMC when started from the SD.
- Also ruled out: the eMMC's slot is enabled, its pins match stock's, and U-Boot fits the 1 MiB
  `tvb-install` writes.
- The AV button is stock's `recovery_key`, PH9, which the factory loader reads, not the boot ROM.
  With our loader on the eMMC nothing read it: what the user saw.

## 2026-11-22 — the cause: two names for the eMMC

- Since the dtxpy translation (`c748986`, 2026-11-13) the tree names the eMMC `mmc2`, as stock's
  does. U-Boot adds its own name, `mmc1`, and takes whichever comes first, so the eMMC became
  U-Boot's device 2. Booting from the eMMC looks for device 1 and finds nothing.
- It showed from the SD too: a U-Boot built today came up with the SID's MACs instead of stock's,
  because the MAC lookup (`0005`) checks devices 0 and 1 only.
- U-Boot `0008` drops the tree's `mmc2` name. Booted from the SD: back in 44 s, stock's MACs.
- U-Boot `0007`: PH9 held at power-on makes our SPL hand over to the boot ROM's FEL, set for the
  whole H616 family. Released, the box boots as before.

## 2026-11-22 — the AV button in Linux

- All 85 free pins watched while the owner pressed the button: only PH9 moved, low when pressed.
- The tree already had the button as `KEY_VENDOR`, disabled. Enabled: on 6.18.64
  `/dev/input/recovery-button` appears.
- The owner's first `evtest` after the reboot saw nothing; the next presses showed, with nothing
  changed in between. Press and release each time, also after a fresh boot.

## 2026-11-23 — the eMMC boots

- `tvb-install` from the SD, with `0007` and `0008`: 9.7 GB in about 8 minutes, limited by the SD's
  21 MB/s. Secure storage unchanged.
- SD out: the box boots from the eMMC with stock's MACs.
- SD hotplug both ways: the card added at 207 s, removed at 244 s, no errors.
- The button held, SD out, our SPL on the eMMC: `sunxi-fel version` answers. The user's problem is
  fixed.
- 7.3.5 from the eMMC: the button sends `KEY_VENDOR` too.

## Corrections, 2026-11-08 to 11-09 (from the retired steering file)

Each lesson is now a rule in `docs/bring-up/` or `AGENTS.md`; this is what happened.

- The board record was started late, after the owner asked; facts now go in as they arrive.
- An extracted root had no merged-`/usr` links; the dependency check failed before any boot.
- The first kernel went over FEL while the box had an SD slot; the FEL upload timed out. Kernels now
  boot from SD first.
- Ethernet's clock and reset providers were not in the kernel; the owner found no network.
- An experimental build manifest dropped `kernel/sunxi64-next.fragment`; three builds failed.
- The first boot's Ethernet worked and then dropped; the cause was never pinned down.
- The tree described an AC200 because the factory tree names one; the SID said AC300. One build and
  a module test were spent on the wrong chip.
- A defconfig symbol no patch defines left the EPHY chain without a driver on the first image.
- The tree carried the Tanix TX1's values: the EPHY on the 1.8 V rail, the SD detect without its
  pull-up, the TX1's remote and rails.
- The EPHY drivers as modules lost the boot race once: `EMAC reset timeout`.
- Composite ran Allwinner's tables on mainline's timing; black lines between picture lines, a dozen
  live register tests with the owner watching.
- The owner was asked to boot stock Android to hear a channel order the driver source shows.
- The first images used SID-derived MAC addresses while the label's were in secure storage.
- A conf edit failed inside a background build; `hci0` never appeared.
- Three reboot tests were misread by waiting on uptime or ping; boot ID is the check now.
- Input names were marked ❌ for USB devices, which already have stable names.
- USB 2.0 was marked ✅ from a 12M receiver.
- glmark2 at 41–42 was marked 🟠 and left; it ran on Debian's Mesa, not ours (121).
- The trees phase said to start from the closest board's patch; the TX1's OPPs, rails, remote and
  recovery key came along.
- The eMMC was left at DDR52 (75.5 MB/s) without trying stock's HS200; SD and SDIO alike.

## 2026-11-29 — the H616 against its user manual and BSP

- The H616 User Manual V1.0, §2.2, from
  `https://www.scs.stanford.edu/~zyedidia/docs/allwinner/h616.pdf`, in `datasheets/` (gitignored);
  linux-sunxi.org, which hosts the datasheet, returned 521.
- `probe.py` on 6.18.65: Cedrus decode (`JPEG MG2S MG4S MJPG S264 S265 SVC1 VP8F VP9F`) and encode
  (H.264, JPEG), DI300, 4096x2160@60 taken, the CDC 3D LUT on plane 0, `HDR10PLUS_VSIF`, writeback,
  composite, 100 DMA channels, `sunxi-ir`, the CE's TRNG, `sunxi-wdt`, three I2C buses, Ethernet
  10/100 with its offloads. HDMI audio 2 channels at 32 to 48 kHz; no colour-format property, no
  HDCP; `mem_sleep` `s2idle` only.
- On the box: `sun8i-ce` serves `ecb`/`cbc` AES and TDES, MD5 and SHA-1 to SHA-512, so `probe.py`'s
  "crypto engine: does not work" is the probe's error. Four thermal zones (GPU, VE, CPU, DDR),
  `30f0000.iommu`, one PWM chip, the eMMC at HS200 100 MHz, the SD at high speed 50 MHz; no G2D
  device; no `vulkaninfo` or `clinfo` installed.
- The BSP's crypto driver builds `v3` for `sun50iw9`. The gaps went to `docs/todo/allwinner.md`.

## 2026-12-05 — Debian's FFmpeg 7.1 with our patches

- The `ffmpeg` shadow (`patches/ffmpeg/`) installed over Debian's, `libavcodec-extra61` in place of
  `libavcodec61`; its first build depended on `libplacebo387`, a sid build left in
  `build/out/debs/`, and apt refused it here. Rebuilt on trixie's `libplacebo349`.
- `video.py --engine sunxi` on 6.18.66, `ffmpeg9` then the shadow: every VP9 and VP9 profile 2 case
  broken, the first segfaulting in `ff_vpx_init_range_decoder` (gdb, the unstripped trial build).
  7.1's VP9 calls the hwaccel's `start_frame` with no buffer and hands the frame to `decode_slice`;
  ours read the compressed header in `start_frame`. Read in `decode_slice` (`9999`): VP9 1080p frame
  for frame as `ffmpeg9`, and the 98 VP9 and HEVC cases as `ffmpeg9`'s but two.
- Those two, damaged HEVC 8- and 10-bit: 7.1's software decoder gets 2 frames, 9's 1; through Cedrus
  7.1 hands the broken picture on, Cedrus times out and recovers, 1 frame. Onto
  `docs/todo/video.md`.
- The rebuilt package, the whole suite against `ffmpeg9`'s run: 256 cases, every verdict the same
  but damaged HEVC 8- and 10-bit; no reset.
- 7.1 lacks upstream's `output_corrupt` handling for HEVC: a picture whose reference is lost was
  decoded against a generated one, a buffer Cedrus never wrote. Upstream's four commits backported
  (`0000-07`–`0000-10`): damaged HEVC 8- and 10-bit pass, 1 frame through Cedrus as in software, no
  Cedrus line; the whole suite, 256 cases, every verdict as `ffmpeg9`'s. Software HEVC drops such a
  picture now, as FFmpeg 8 and 9 do; `-flags output_corrupt` keeps it.

## 2026-12-05 — FFmpeg's crash on damaged H.264 and MPEG-4; the s2idle hang is the SDIO card

- With the `corrupt` suite counting a crash as a signal (exit `-11`): H.264 and interlaced H.264 1
  to 5 SIGSEGV in 25 damaged decodes, MPEG-4 22 to 25; software none; ffmpeg9 the same on the MPEG-4
  clips. A `TVB_BUILD_DEBUG=1` build's backtrace: after an engine stall no OUTPUT buffer frees up,
  `ff_v4l2_request_reset_picture` leaves the picture without one, and the frame's end queues it,
  `v4l2_request_wait_on_request(output=NULL)`. `0071` in both FFmpeg trees refuses such a picture: 0
  crashes in 300 damaged decodes, every H.264 case passing.
- s2idle with async resume, on a kernel with `CONFIG_PM_ADVANCED_DEBUG`: of the 60 devices that
  resume async, neither half alone hangs and all 60 hang only sometimes, so it is a race, not a
  fixed order. With `pm_print_times`, `console_suspend=N` and the pstore console, three hangs each
  stop in the same callback: `mmc mmc3:390b: PM: calling mmc_bus_resume`, the AIC8800's SDIO card,
  never returning; every other device resumed. Taken out of async, either the MMC hosts or the
  PMIC's `i2c-0` and `0-0036` woke.
- Ruled out: `hstimer@3005000`, new in the translated tree, disabled, still hangs. The tree's device
  links differ from `d3bb7be`'s: no consumer links to the PMIC (`0-0036`), and HDMI's supply is the
  dummy, not `vcc1v8`.
- The hung-task detector prints nothing: its thread stays frozen until resume ends. Tracepoints
  printed to the console (`tp_printk`, MMC and regulator events) made the next sleep hang with no
  watchdog reset, the box dead until power-cycled; five plain hangs before it reset in about 2
  minutes.

## 2026-12-05 — s2idle with async resume: cfg80211's disconnect held the SDIO host

- A test kernel with `CONFIG_DPM_WATCHDOG` (a stack at 10 s, a panic at 30 s): the first sleep hung,
  and pstore held `mmc mmc3:390b: PM: **** DPM device timeout ****`, the card's resume in
  `mmc_sdio_resume` → `__mmc_claim_host`.
- A debug print of the claim's holder after 5 s: `cfg80211_event_work` → `__cfg80211_disconnected` →
  `rwnx_cfg80211_del_key` → `cmd_mgr_queue` → `aicwf_sdio_writeb` → `mmc_wait_for_req_done`. The
  disconnect, run from cfg80211's workqueue during resume, wrote to a card and host still suspended,
  held the claim, and the card's resume waited on it. Not the PMIC: the earlier exclusions were
  single runs of a race.
- `aic8800/100` closes the driver's commands from suspend to resume, but the box ran the 2026-12-04
  03:31 module, built before it. With the package built with `100`: 25 of 25 sleeps wake on 6.18.66
  and on 7.3.7 by kexec, `pm_async=1`, Wi-Fi associated throughout, 189 disconnects and reconnects;
  still connected, pinging.
- `pm_async=off` dropped from `BOARD_CMDLINE`: the board package installed, a normal boot, 10 of 10
  sleeps wake.

## 2026-12-05 — the DPM watchdog: a stuck suspend or resume callback panics with its stack

- `CONFIG_DPM_WATCHDOG` times each device's suspend and resume callback, not the noirq, late or
  early ones, and panics past its limit with the callback's stack in pstore. Its default, 120 s,
  never fires here: `base/watchdog.conf` arms the hardware watchdog at 80 s, and a box hung in
  resume has a frozen systemd that stops pinging it. Every family's fragment now sets 60 s.
- A test hook stalling 200 s in its suspend callback, on 6.18.66: the stall at 238.1 s,
  `PM: **** DPM device timeout ****` with `sleep_stall_suspend` on the stack at 298.25 s, the panic
  in pstore, the box back 99 s after the sleep began, by ping.
- The AIC8800 module from before `aic8800/100` loaded by hand on the same kernel: one sleep hung and
  the box came back after 203 s with no new pstore record: the hardware watchdog's reset, a hang
  outside the callbacks the DPM watchdog times.
- Not this todo item: a device stuck in its noirq suspend is outside the DPM watchdog, and
  `tools/validate/sleep-stall` still needs the hardware watchdog to end it.

## 2026-12-04 — HMAC on the crypto engine

- Probes at the driver's probe, on 6.18.66. Plain SHA-1 with bit 15 and a length word: the engine
  pads to that length, in bits; SHA-1 of "Hi There" exact. HMAC: given the key at the counter's
  address, it returns H((K ^ opad) || H(data)), the inner hash over the data alone; the IV field is
  not read. All four digests of the earlier probe fit that; the vendor's layout, the message as the
  data, is no HMAC.
- `0314`: the data led by K ^ ipad, the length counting it. Its length is 64 bits: a 32-bit word
  with stale bytes after it gave a wrong digest until written as 64. Both kernels: 19 algorithms
  pass the self-tests; on 6.18.66 by AF_ALG, HMAC-SHA1 and HMAC-SHA256 at keys of 16, 20, 64 and 100
  bytes and messages of 4 to 4096 bytes, none wrong, the 100-byte keys on the fallback.

## 2026-12-04 — CBC-MAC on the crypto engine

- Probe: AES-128, mode 6, the MAC's length in bits at common control bits 24:17, a zero IV, a
  16-byte destination: the last block of the CBC encryption, as `openssl enc` gives it. A 32-byte
  destination fails the task (`-14`) and leaves the engine wedged until a reset.
- `0315`: `cbcmac(aes)`, `cbcmac(des)`, `cbcmac(des3_ede)` on the H616; a partial last block to the
  fallback. The DES and TDES ones failed their first tfm with `-EINVAL`: the ahash core asks the
  `cbcmac` template for its fallback as an ahash taking virtual addresses, and `cbcmac_create`
  refused both bits; AES escaped because `ccm(aes)`'s self-test had made the instance. `0316` checks
  only the hash type bits. `ccm` is a module: a `--kernel` test loads the build's `ccm.ko`.
- 6.18.66, by AF_ALG against `cbc(<cipher>-generic)`'s last block: AES with 16, 24 and 32-byte keys
  21 cases, DES 7, TDES 7, none wrong, first use included. 7.3.7: 22 algorithms pass the self-tests,
  but its self-test requests take virtual addresses and go to the core's fallback, and AF_ALG
  reaches no async driver there: the engine path is checked on 6.18.66 only.

## 2026-12-04 — RSA on the crypto engine

- Probe, 512 bits, 3 to the power 2 modulo all ones: method `0x20`, the asymmetric control's width
  in words, one source of the exponent, the modulus and the base, little-endian and in that order,
  as the manual has it: 8. The vendor's layout, the exponent at the key's address and the modulus at
  the IV's, fails the task.
- `0317`: `rsa`, the key parsed and the payload refused as `rsa-generic` does, 512, 1024, 2048 and
  4096-bit moduli on the engine, any other on the fallback; `next/0317` for 7.3's `sun8i-ce`
  context. A tfm holds the engine's runtime PM, as the cipher and hash tfms do: without it a key
  used on an idle engine timed out on 7.3.7.
- Both kernels: 24 algorithms pass the self-tests, 17 RSA vectors on the engine. Through the
  keyring, an X.509 certificate and a PKCS#8 key from `openssl` at 1024, 2048, 3072 and 4096 bits:
  the kernel verifies `openssl`'s PKCS#1 SHA-256 signature, rejects a tampered one, and signs byte
  for byte as `openssl` does; 3072 on the fallback.

## 2026-12-04 — ECDH on the crypto engine

- Probe on P-256: method `0x21`, point multiplication (`2 << 16`) with the width in words, one
  source of p, the scalar, a and the point, little-endian: 2G exact, x then y in the destination.
  Point verification (`3 << 16`) on p, a, G and b returns 1.
- `0318`: `ecdh-nist-p192`, `-p256`, `-p384`; the key generated, checked and the peer's point
  validated by the generic ECC code, the two multiplications on the engine. P-192 runs too, though
  the manual lists 160, 224, 256, 384 and 521 bits. `next/0318` for 7.3.
- Both kernels: 27 algorithms pass the self-tests, the ECDH vectors on the engine (7.3.7: 2, 5 and 2
  requests). No userspace interface reaches ECDH.

## 2026-12-04 — ECDSA verification on the crypto engine

- Probe on P-256 with a signature made in Python: method `0x21`, signature verification (`7 << 16`),
  one source of n, s, e, r, p, a, G, the public key, n and r, little-endian: a word of 1 across a
  destination of the width when it holds, 0 for another e; a shorter destination fails the task.
- `0319`: `ecdsa-nist-p192` to `-p521`. `crypto_sig` is synchronous: the check reaches the crypto
  engines through an internal akcipher carrying the operands, the verifier waiting on it. Its first
  build failed P-256 to P-521's fourth self-test with `-ENOSPC`, an engine queue full while the
  self-tests run at once: the request now backlogs. `next/0319` for 7.3.
- Both kernels: 32 algorithms pass the self-tests, the four curves among them, 19 checks on the
  engine. On 6.18.66 through the keyring, certificates and signatures from `openssl` on P-192,
  P-256, P-384 and P-521 verify, and each is rejected against another digest.
- Every mode the manual lists that Linux has an interface for now runs on the engine. Linux has none
  for AES OFB and CFB, removed from its crypto API, nor for the engine's ECC encryption, decryption
  and signing.

## 2026-12-04 — the crypto engine recovers from a failed task

- A task the engine refuses, or one that never ends, wedged it: every later task timed out until the
  next reboot. `0320` pulses its reset after either, as Allwinner's driver does on a timeout.
- A probe at the driver's probe, 6.18.66: a CBC-MAC with too long a destination
  (`data length error`), then a good CBC-MAC, `d31723d8…` exact; an HMAC without its last flag
  (timeout), then a good CBC-MAC, exact again. Both kernels: 32 algorithms pass the self-tests.

## 2026-12-04 — the Wi-Fi's SDIO bus at SDR50

- Port G and the Wi-Fi host's `vqmmc` were already on ALDO1, 1.8 V; the bus ran high-speed at 50
  MHz: the 4.9 translation rules dropped every `sd-uhs-*`. Stock lists SDR50, DDR50 and SDR104 at
  150 MHz.
- `sd-uhs-sdr50` by kexec `--tree`: `mmc3: new UHS-I speed SDR50 SDIO card`, 100 MHz. iperf3 on 5
  GHz, 286.7 Mbit/s HE: 130/117 Mbit/s at high speed, 147/141 at SDR50 over 60 s, no SDIO error; on
  7.3.7 147/142. A 10 s s2idle on each kernel resumes at SDR50, the link back.
- The translator keeps `sd-uhs-sdr50` where the vendor node has `sdio-used-1v8` (`same-with`, new):
  only the H313 changes; the X98H's and the Tanix's trees build the same.

## 2026-12-04 — the Wi-Fi's SDIO bus at SDR104

- LibreELEC's `0033` tunes the A523 in the 1x mode, scanning the delay chain. Given to the H616
  (`can_tune`, the vendor's phase table): the card enumerates at SDR104, 150 MHz, but box to host
  falls to 11 Mbit/s, and a resume left the box dead; data driven at 180° there, it never came up.
  Reads tune, writes do not: the 1x mode's output timing is not the registers'.
- Stock stays in the 2x mode, data driven and both lines sampled at 180° (`sunxi-dly-208M`): fixed
  so, 148/149 Mbit/s.
- `0107`: the 2x mode, the BSP's drive phases past 50 MHz, the sample phase tuned over its three
  settings, 20 reads of the tuning block each; to 50 MHz the phases are unchanged. `NTSR`
  `0x81710110`: phase 1, 180°, chosen. 6.18 takes LibreELEC's `sunxi-mmc` series with it.
- By kexec, the SDR104 tree: 6.18.66 148/153 Mbit/s, 7.3.7 144/140, each with a 10 s s2idle back at
  SDR104 and the eMMC at HS200, 256 MB written and read back equal, no MMC error. Once, on 7.3.7 at
  boot, `aicbsp: Interrupt but no data`; not on the default boot nor on 6.18.66.
- The translator keeps `sd-uhs-sdr104` beside `sd-uhs-sdr50` where `sdio-used-1v8` is set; DDR50
  stays out. Only the H313's tree changes.

## 2026-12-05 — SDR104 fails writes; the Wi-Fi bus at SDR50

- The SDR104 tree installed, 6.18.66 up 3 h: the first 20 s box-to-host iperf3 never ended and the
  box left the network, Wi-Fi its only link. The serial console still gave a login prompt; SysRq
  over serial was not taken. The RAM journal lost the boot; no pstore record.
- After a power cycle, the serial console recording, the first box-to-host run again:
  `sunxi-mmc 4021000.mmc: data error, sending stop command`, `send stop command failed`,
  `aicwf_sdio_send_pkt fail-110`, the bus dead until a power cycle.
- The tree without `sd-uhs-sdr104`, by kexec `--tree`, SDR50 at 100 MHz, 20 s runs:

  | Kernel             | Box to host, Mb/s       | Host to box, Mb/s       | CPU    |
  | ------------------ | ----------------------- | ----------------------- | ------ |
  | 6.18.66            | 138, 142, 147, 159, 151 | 106, 113, 112, 113, 103 | 11–15% |
  | 7.3.7              | 130, 134, 121, 130, 121 | 81, 81, 75, 82, 83      | 6–15%  |
  | 7.3.7, performance | 134, 133                | 81, 82                  | 4–10%  |
  | 6.18.66, again     | 138, 142                | 77, 77                  | 9–16%  |

  No SDIO error. The same link throughout (HE-MCS 10–11, −31 dBm), the same TCP and queue settings
  on both kernels, the same SDIO interrupts per megabit: the 7.3 gap was the radio, 6.18 at 77 Mb/s
  host to box half an hour after 113.

- The translator keeps `sd-uhs-sdr50` alone where `sdio-used-1v8` is set; `0107` and 6.18's
  `sunxi-mmc` series stay out of the confs. The SDR50 tree installed on the box.
- Booted through U-Boot by a power cycle: `mmc3: new UHS-I speed SDR50 SDIO card`. A 30 min soak, 60
  s iperf3 runs alternating: box to host 116–149 Mbit/s, host to box 74–98, no SDIO error.

## 2026-12-03 — the codec's rate

- The codec plays at its rate; `box.py` mismeasured it. Its 3 s play less a 1 s one assumed aplay's
  padding of the last period the same in both, true only where a second is whole periods: 8000 and
  16000 Hz. The clocks read nominal (`pll-audio-1x` 24.576 and 22.5792 MHz).
- `rate_seconds` now fits a line through the hardware pointer's moves over a 2 s window, each move
  stamped when seen, as 7.3's codec reports the pointer only at a period's end. Two runs a kernel:
  every rate of the codec and HDMI 1.999 to 2.004 s on 6.18.66 and 7.3.7; the 3518 on 6.1 and the
  M20 on 7.3.7 at 1.999 to 2.000.

## 2026-12-03 — HDMI audio at 8 channels and 192 kHz, the jack

- Against the synthetic 8-channel screen: 2 channels at 192 kHz and 8 at 48 kHz played in real time,
  8 at 192 kHz at half speed (369112 frames in 3.88 s). The hub's I2S dividers read right (CLKD
  `0x132` at 96 kHz); its module clock, 24.576 MHz, carries every channel through the hub. The
  vendor runs it at 98.304 or 90.3168 MHz. `0522` searches the multiples from the highest.
- The `sunxihdmi` card had no jack. `0523` hands `hdmi-codec` an "HDMI Jack".
- 6.18.66 by `kexec_once.py --kernel=` (its release the default's, so not installed) and 7.3.7 by
  kexec: `hdmi audio` 2, 6 and 8 channels at 48 kHz and 8 at 192 kHz in 3.03 to 3.05 s, lanes,
  channel count and layout right; `hdmi-jack.follows` "on with a screen, off without"; every codec
  and HDMI rate 2.000 s.
- A wrong turn: a grid of rates first showed 96 kHz at half speed too. My script's nested
  `hdr_sink()` had put a stereo, 48 kHz screen back, and `aplay -q` hid the rate it was given.

## 2026-12-03 — port supplies and USB0's VBUS

- `vcc-pl-supply = <&reg_dldo1>` on the R_PIO, installed through the board package then entered by
  kexec: no boot. The PMIC sits on port L's I2C, so port L waits on a regulator that waits on port
  L. The installed tree is what a reset boots, so recovery went by FEL: `e2cp` of the committed
  `board.dtb` beside the bad one, read back, `e2mv` over it. A tree under test now enters by
  `kexec_once.py --tree=<file>`.
- Neither port A nor port L has a supply pin on the H616: the manual's PIO power registers list
  VCC-PC, VCC-PG, VCC-PI and VCC-IO for PF and PH; port A goes to the co-packaged AC200/AC300.
  Mainline's H616, H618 and H313 boards name neither. The dummy regulators stay.
- `usb_phy_generic`'s "dummy supplies not allowed (id=vbus)" is the MUSB glue's own PHY, registered
  without a tree node; its `vbus` is the gadget's charging draw, not USB0's VBUS, and `-ENODEV`
  leaves it unset. `musb-sunxi` binds `5100000.usb`. No tree change reaches it.

## 2026-12-03 — writeback of every format

- The writeback's failures were `display.py`'s: it read every format but four as XRGB8888. Decoded
  by each format's DRM layout, and NV21 and YU12 given their planes, all 15 formats the connector
  lists pass at 1920x1080 on 6.18.66 and 7.3.7, the RGB ones exact.
- The engine's Y'CbCr is BT.709 limited at 1080p, the vendor's choice above 736x576 (BT.601 at or
  below); its R2Y table is the vendor's word for word. AYUV's codes are the ideal cut to 8 bits,
  NV12's rounded: both within a code. A Y'CbCr capture is now judged in its codes, within one.

## 2026-12-03 — Bluetooth on 7.3 by kexec

- `hci0` DOWN RAW on 7.3 with the firmware's made-up address (`0B:3B:22:AC:88:20`, the I/G bit set),
  UP on 6.18: the 6.18 boots were cold, the 7.3 ones by kexec. U-Boot writes `local-bd-address` on
  the `bluetooth0` node (`patches/u-boot` `0006`), `0040` takes it over the made-up one, and
  `kexec_once.py` copied the Ethernet addresses alone: without the property the core leaves the
  controller unconfigured.
- `kexec_once.py` now copies `local-bd-address` as it does `local-mac-address`. 7.3.7 by kexec:
  `bt.hci0` `88:00:D4:D4:3A:B3 UP RUNNING`, `bt.find` 54.
- A wrong turn first: the platform driver loads the BT patch after `hci_uart` starts on 7.3, so a
  `softdep hci_uart pre: aic8800_bsp` was tried; it orders the modules but not the download, and a
  re-bind long after still read the made-up address. Dropped.

## 2026-12-03 — 7.3's lockups and OPPs

- One CPU locked with interrupts off (`test_lockup disable_irq=1`), 7.3.7 by kexec: CPU1 reports
  CPU2's hard lockup 14 s in, "Kernel panic - not syncing: Hard LOCKUP", the record in pstore, the
  box back on its own.
- Every CPU locked (`all_cpus=1`): the watchdog resets the box about 30 s in, no record. The GIC is
  a GICv2, with no pseudo-NMI: the buddy detector runs from a CPU's timer interrupt, and none runs.
- 7.3.7's OPPs are 6.18's: 480–1344 MHz at 900–1120 mV, `cpufreq-dt`.
- A soft lockup (`test_lockup disable_preempt=1`) on 7.3.7, three runs: at `watchdog_thresh` 10,
  "soft lockup - CPU#2 stuck for 26s", a panic and its record; again at 10, a reset 32 s in with no
  record; at 6, "stuck for 15s", a panic and its record. The hardware's 16 s never fired before a
  panic was due: the watchdog core's pings ran on.
- `probe.py` reads the H616 right: `sun8i-ce` no longer taken for the CPU's Crypto Extensions (its
  `-ce` suffix), VC-1 found by Cedrus's `SVC1`, and the PLLs by `pll-` as well as `pll_`. On
  6.18.66: the engine's AES, TDES, MD5 and SHA, `codec VC-1: works (cedrus-dec)`, every PLL listed.
- The H616 codec's line out on at first boot: `boards/common/alsa-h616-codec.conf`, an
  `alsa-restore` drop-in each H616 board's package carries, sets the DAC to 0 dB and Line Out to
  −7.5 dB, unmuted, only where no mixer state is stored. On the H313: muted, the state removed, the
  service started, both on at those levels; a stored mute then restored stays muted.
- CEC's physical address under the synthetic EDID (HDMI VSDB 1.0.0.0, forced on): `f.f.f.f` on
  6.18.66 and 7.3.7 alike. dw-hdmi sets it from the EDID it reads over DDC; an override never takes
  that path, so the 6.18 gap seen with a monitor needs a monitor.
- `RCQ sync timed out` is gone: none in the kernel journal's 57 boots since 2026-11-19, 6.18 and
  7.3, cold and by kexec, nor in a cold 6.18.66 boot and a kexec'd 7.3.7 boot today.
- `dt-validate` on 6.18's bindings: upstream's H616 SRAM bindings backported (`0039` `775c75e4ae2b`,
  `0041` `5b7f39687b17`, Chen-Yu Tsai, as 7.3.6 has them), and the `allwinner,sample-delay` binding
  7.3 already carried (`next/0043`) added to 6.18's conf. The H313, the Tanix TX1 and the X98H now
  report their own board compatible alone.
- `screen.py` renders on a synthetic 1080p screen, then a 4K one, setting the mode itself: the 4K
  EDID alone leaves the console's 1080p. H313 on 6.18.66: both pass, the 4K frames at 3840x2160
  captured at half, identical to llvmpipe, no GPU fault. The 3518 on next2 passes both; on vendor
  6.1, which captures 4K whole, a capture now and then holds the frame before
  (`docs/todo/rk35xx.md`).

## 2026-12-04 — 4K video on the screen

- 10 s of 4K30 `testsrc2`, H.264 High 25 Mbit/s and VP8, by GStreamer: `v4l2sl*dec`, `kmssink` on
  the NV12 video plane, `fpsdisplaysink` counting. `kmssink force-modesetting` cannot take 4K: it
  sets the mode with an NV12 buffer on the primary plane, a UI plane without NV12, `EINVAL`. With
  `video=HDMI-A-1:3840x2160@60D` and no EDID the connector offers up to 1024x768, so the frames are
  scaled down onto that mode.
- VP8: 286 shown, 0 dropped, 30.04 fps, no underrun. H.264: decoding alone 290 frames at 27.98 fps
  (`fakesink`); shown synced, 8 of 300, the sink dropping late frames. The buffers import without a
  copy (`gst_kms_sink_import_dmabuf`). So H.264 at 4K30 falls short in decoding, by 7 %.
- Where H.264 4K's 36 ms a picture goes, by kprobes on Cedrus's job path (6.18.66, our FFmpeg at
  27-28 fps, the CPU idle): setup 0.2 ms, the gap to the next job 0.08 ms, the engine the rest. The
  engine by picture type, 10 Mbit/s: I 19.6 ms, P 24.7 ms, B 40.3 ms; 10 or 40 Mbit/s decode alike.
  Motion compensation's reference reads are the cost. `0810` measured 38.5 ms linear against 33 ms
  tiled on a scaled picture; a full-size one still references its linear output.
- `0822`: full-size 8-bit H.264 reconstructed and referenced in hidden 32x32 tiles behind the linear
  picture the secondary output writes. 6.18.66 by `--kernel`: I 19.6 → 22.0 ms (the extra write,
  nothing to gain), P 24.7 → 23.7, B 40.3 → 38.7; the 4K30 clip 27 → 29 fps, toggling
  `tiled_reference` at run time. Bit-exact to software both ways, 40 frames of two clips.
- DRAM at stock's 600 MHz, MBUS at 400 MHz; the H616's tree has no MBUS node (`0900` disables the
  H3's and R40's only).
- `0822` on 7.3.7 by `--kernel`: I 22.0, P 23.8, B 38.6 ms; 28 → 29 fps; 40/40 bit-exact.
  `video.py run --only '^h264'` against the morning's run on the released 7.3.7: nothing worse;
  H.264 to 4096x2304, interlaced H.264, and 4K scaled to 540 and 270 lines all pass.
- The last 3 % for H.264 4K30, two leads closed: the manual gives `PLL_VE` 192-600 MHz and stock
  already runs the engine at 624 MHz (`0817`), so no higher clock; the DRAM and MBUS are set by the
  factory boot0, as on stock.
- IEC 61937 passthrough at dw-hdmi: IEC958 subframes, the card's channel status set non-audio by
  `iecset`, give `AUD_CONF1` 0x15 (BPCUV) and `AUD_CONF2` NLPCM in stereo, HBR at 8 channels and 192
  kHz with all four lanes (`0500`); marked audio, 0. Now `display.py`'s `hdmi audio` checks both, in
  real time. The local 6.18.66 with `0522`: all six cases pass; the installed one plays 8 channels
  at 192 kHz in 6.1 s, PCM and HBR alike, `0522` not in it. The 3518 on vendor 6.1 passes all six.
- `0294`: a DE33 mixer of three or more channels types its last UI channel the cursor plane, the
  CRTC's cursor. The H313's mixers: planes 45 and 63 (47 on 7.3). `display.py`'s new `cursor` check,
  64x64 ARGB over a desktop by writeback, on the screen and half past each corner: passes on 6.18.66
  and 7.3.7 by `--kernel`, with the plane and writeback checks, 21 passed, 0 failed. The 3518's
  vendor 6.1 already has a cursor plane and passes it.
- Four more soft lockups on 7.3.7 by kexec: each panics at 26 s and keeps its record; six of seven
  in all. The one lost record has not come back.
- `0310`: `ctr(aes)` on the H616's crypto engine, mode `0010` with the 128-bit counter, from the
  manual's task descriptor; other variants mark CTR unsupported. Its first version left the
  descriptor's counter address at zero: the engine writes the next counter there, and `tcrypt` at
  256 bytes and up hit `DMA timeout`, error -14. Fixed as the vendor's driver does: a coherent
  counter buffer per flow, the next IV read from it.
- The sunxi kernels built neither `tcrypt` nor the crypto self-tests: the bench never timed an
  Allwinner engine, and `/proc/crypto`'s "selftest: passed" was given unrun. Both fragments now set
  `CONFIG_CRYPTO_BENCHMARK=m` and `CONFIG_CRYPTO_SELFTESTS=y`, as next2's does; `box.py` reports a
  kernel with no `tcrypt`. 7.3 masks async drivers from AF_ALG (`AF_ALG_CRYPTOAPI_MASK`).
- `0310` fixed, both kernels by `--kernel`: every `sun8i-ce` algorithm passes the self-tests run;
  `ctr(aes)` 250-255 MB/s at 4 KiB, the preferred default, no DMA timeout; dm-crypt
  `aes-ctr-plain64` with 4 KiB sectors, 1024 sectors against `openssl enc`, none differ; on 6.18
  AF_ALG, one request and three chained, match.
- `0311`: `ecb(des)`, `cbc(des)`, `ctr(des)` and `ctr(des3_ede)` on the H616, single DES marked
  unsupported elsewhere; CTR's counter the whole block, 64 bits for DES. Both kernels by `--kernel`:
  the 15 `sun8i-ce` algorithms pass the self-tests. Their DES vectors, 8 or 24 bytes, fall back, and
  `cbc(des)` and `ctr(des)` reached the engine in none; so dm-crypt with 4 KiB sectors, each mode by
  the engine's driver against the kernel's generic C on 1 MiB: DES ECB, CBC, CTR, TDES CBC, CTR, and
  AES CTR, CBC all the same, about 280 engine requests each.
- `box.py`'s `crypto.dmcrypt.<algorithm>`: each block-cipher mode an engine serves, zeros through
  dm-crypt in 4 KiB sectors by its driver and by the CPU's best, the same bytes or a failure. The
  H313's installed 6.18.66: AES and TDES ECB and CBC the same. The 3518 on next2: all twelve `rk2`
  modes, XTS and SM4 included, the same. The vendor 6.1 kernels register no engine.
- `0312`: `xts(aes)` on the H616, as the vendor's driver runs it: RAES (`0x30`), the key size field
  from each half, each request its sequence's first and last block; two AES-192 keys fall back. Both
  kernels by `--kernel`: 16 algorithms pass the self-tests; `crypto.dmcrypt` all ten modes the same
  as the CPU's, XTS against `xts-aes-ce`, with 32 and 64-byte keys; the engine served 906 XTS
  requests.
- `0313`: `cts(cbc(aes))` on the H616, each request its message's last package; past one block any
  length goes to the engine. The engine's CTS is Linux's CS3: 6.18.66 by AF_ALG, lengths 20 to 4100,
  whole and partial last blocks, against CBC by `openssl enc` with the last two blocks swapped and
  cut, and decrypted back: none wrong, 20 engine requests. Both kernels: 17 algorithms pass the
  self-tests; `crypto.dmcrypt` now takes CTS, the same as `cts-cbc-aes-ce` on 7.3.7.
- HMAC-SHA1 and HMAC-SHA256 on the engine, as the vendor's driver lays the task out: 6.18.66's
  self-tests fail, HMAC-SHA1 on its first vector and HMAC-SHA256 on its second. A probe at the
  driver's probe ran HMAC-SHA1's first vector in 18 layouts: the digest is deterministic and changes
  with the key, the length word and the message, but is no HMAC or hash of them searched for. The
  patch is dropped; the todo's appendix has the layout. After one task timed out, every later one on
  the flow timed out too, until the reboot.

## 2026-12-04 — an H.265 reference with no picture stalled Cedrus

- A damaged 1080p HEVC clip through `v4l2request`: FFmpeg 7.1 stood in a picture for the one lost
  and handed Cedrus its buffer, never decoded into; the job timed out
  (`frame processing timed out!`), no IOMMU fault. The same with a packet dropped cleanly
  (`noise=drop=eq(n\,1)`) and `-flags output_corrupt`.
- Wrong turn: that buffer has no motion vectors yet, allocated at a picture's first decode, so it
  looked like a read of address 0. Pointing such a reference at the picture being decoded, as `0820`
  does for one not queued, timed out the same: the engine stalls on any reference it reads that
  holds no picture.
- `0823`: a slice whose L0 or L1 list names a reference not queued or never decoded is refused
  before the engine starts (`failed to configure engine job: -61`), its picture an error at once. An
  entry no list reads keeps `0820`'s fallback.
- Both kernels: either clip with `output_corrupt` gives 2 frames, as software, no timeout; by
  default 1 frame, no kernel line; the clean clip's 3 frames match software; 25 HEVC decode and
  concealment cases pass, `compare` against the day's full run: nothing worse.

## 2026-12-05 — Cedrus kept reading after a picture it failed

- A damaged 1080p HEVC clip, decoded in a loop on 6.18.66:
  `sun50i-iommu: Page fault for 0x...f01000 (master 3, dir rd)` about once in a hundred decodes,
  master 3 the video engine.
- A `trace_printk` of each job's buffers put the address one page into the context's neighbour
  information, 794 KiB and still allocated when the job ran. A function trace timed it: the job's
  interrupt at 3 ms, its status an error (a kretprobe on `cedrus_dec_h265_irq_status`: every damaged
  decode 1, the clean clip's 3 pictures 2); 190 ms later FFmpeg stops streaming, the cleanup frees
  the buffer, and the fault follows 88 µs after. The engine read on after its error interrupt, and
  only the watchdog reset it.
- `0824`: an error interrupt resets the engine and its IOMMU master, as the watchdog does.
- 500 decodes of the damaged 8- and 10-bit clips: 0 faults, 0 timeouts on 6.18.66 and on 7.3.7; the
  clean clip's 3 frames match software; 25 HEVC decode and concealment cases pass, nothing worse.

## 2026-12-06 — `RCQ sync timed out` again

- 7.3.7, 03:11, the boot's only display line, nothing else failing:
  `sun50i-planes 1100000.planes: RCQ sync timed out`. Not gone: rare, on 7.3.

## 2026-12-05 — damaged media on every codec: a JPEG oops, engine stalls

- `video.py`'s new `corrupt` suite on 7.3.7 with `0823` and `0824`: each codec's 1080p clip damaged
  four ways by FFmpeg's `noise` filter (the first packet, 1 byte in 5000, 1 in 50, a packet
  dropped), 25 decodes each, then the clean clip.
- JPEG, 1 byte in 50: `Unable to handle kernel NULL pointer dereference` in
  `cedrus_dec_jpeg_job_configure`, the decoder's thread stuck after it. The scan header's DC and AC
  table selectors, 0 to 15, index Cedrus's four Huffman tables unchecked. A valid JPEG with its
  first DC selector set to 5 oopses 6.18.66 the same way.
- `0825`: `v4l2-jpeg` refuses a scan selecting a table past 1, the only tables it parses. 6.18.66:
  that JPEG refused at once (`failed to configure engine job: -22`), a valid one decoded before and
  after.
- `0825` on 7.3.7 by `--kernel`: the suite's 20 JPEG damage cases, 25 decodes each, pass; 292 scans
  refused with `-22`, no oops.
- HEVC 8- and 10-bit, VP9 profiles 0 and 2: 15 to 44 Cedrus timeouts in 25 decodes of each byte
  damage, the watchdog recovering every one; a dropped packet none. MPEG-2 dense 1, MPEG-4 sparse
  and dense 34 and 28. VP8 none. Stock waits as long: its library hands `IOCTL_WAIT_VE_DE` a timeout
  in seconds, then `IOCTL_RESET_VE`.
- Wrong turn: the suite first counted an exit code past 128 as a crash, but FFmpeg runs without a
  shell and exits 254 or 255 on its own errors; a crash is a negative code. Its H.264 "crashes" are
  being rerun.

## 2026-12-05 — SDR104 on 7.3 with the controller reset

- Allwinner's driver keeps SDR104 by recovering, not by never failing: `ctl-spec-caps = <0x08>`
  (`SUNXI_SC_EN_RETRY`) resets the controller after a data error and resends the request, stepping
  the drive and sample phases (`sunxi_mmc_judge_retry_v4p1x`). Drive strength matches ours, 40 mA.
- `0108`: a stop the card does not answer resets and reinitialises the controller and resyncs the
  card clock. 7.3.7 with `0107` and `0108` by kexec `--kernel` and `--tree`, SDR104 at 150 MHz: 20
  runs of 60 s alternating, box to host 114–132 Mbit/s, host to box 71–82, no SDIO error, so no
  reset taken.
- Against `plex`, wired, not this Mac, which moves about the house: every Wi-Fi rate above taken
  against the Mac measured the Mac's place as much as the box. SDR104, `0107` and `0108`, 30 s
  iperf3 runs, the kernels alternated by kexec: 6.18.66 box to host 189–201 Mbit/s, host to box
  167–205; 7.3.7 on one boot 135–142 and 138, on the next 184–196 and 179–196.
- Six more 7.3.7 boots by kexec, 20 s runs: box to host 186–204, host to box 175–212; the SDIO
  interrupt on CPU 0 each time, the AIC8800 threads on varying CPUs, 1008 or 1344 MHz, HE-MCS 286.7
  Mbit/s: 7.3 as fast as 6.18. The slow boot was not seen again. No MMC data error in any run, so
  `0108` was not exercised.
- SDR50, the installed kernels and tree, against `plex`, the kernels alternated: a boot whose link
  holds HE-MCS 11, 286.7 Mbit/s each way, gives box to host 178–190, host to box 177–212, as SDR104
  does: at this link rate the bus is not the limit. One boot of each kernel linked at HE-MCS 7–10,
  signal −24 dBm, and gave 128–143 both ways; the next boot, either kernel, linked at full rate
  again.

## 2026-12-06 — `0108` shown needed: a bus error forced, without it and with it

- The fault on demand: the Wi-Fi host's data drive phase (`DRV_DL` bit 17) flipped for 1 s under
  box-to-`plex` iperf3, at SDR104 by `--tree`. `box.py`'s `wifi.sdio-fault` does it unattended.
- 7.3.8 with `0107`, without `0108`, twice: `data error, sending stop command`,
  `send stop command failed`, `aicwf_sdio_send_pkt fail-84`, and the bus dead until a power cycle, 2
  min later. After the failed stop the host took no write: `DRV_DL` stayed flipped.
- 7.3.8 with `0108`, 3 of 3: the same lines, about 2 s of failed retunes, then the bus back, 180–193
  Mbit/s over the run, 201–207 after it. The reset keeps the phase registers.
- 6.18.66 with LibreELEC's `sunxi-mmc` series, `0107` and `0108`, 3 of 3: 186–198 Mbit/s over the
  run, 204–210 after. `box.py --suite throughput`:
  `wifi.sdio-fault 2 stops unanswered, phase restored True`, then 201 up and 209 down.
- 7.3.8 floated in meanwhile; both sides of the comparison were built from it.

## 2026-12-06 — the Tanix's bus modes on the new `sunxi-mmc`

- The Tanix TX1 is not here; the H313, the same SoC and host nodes, ran its modes: a tree with the
  eMMC at DDR52 (HS200 dropped, 50 MHz) and the Wi-Fi at 50 MHz high speed (UHS dropped), entered by
  kexec `--tree` on 6.18.66 without LibreELEC's series and `0107`, then with them.
- Both: eMMC `DRV_DL` `0x00030000`, `NTSR` `0x00000000`; Wi-Fi `DRV_DL` `0x00010000`, `NTSR`
  `0x81710000`; DDR52 and high speed taken, no MMC error. `0107`'s table leaves the phases to 50 MHz
  as they were.

## 2026-12-07 — Cedrus's watchdog sized to the picture

- `video.py --suite corrupt` on 6.18.66: damaged HEVC, 10-bit HEVC, VP9 and VP9 Profile 2 at 1080p,
  29 to 48 "frame processing timed out!" per 25 decodes, each the watchdog's 2 s; 465 in the run.
  MPEG-4 none, MPEG-2 one under dense damage.
- The slowest job, instrumented, over the clean decode suite: H.264 about 5 ns a pixel (44 ms at
  4096x2160), HEVC 2.3 (70 ms at 8192x4320), VP9 3 (87 ms at 8192x4320). MPEG-1/2/4, VC-1 and JPEG
  not reached: the log's 32 slots filled first.
- `0826`: a decoding job's watchdog at 50 ns a pixel, 100 ms to 2 s; 104 ms at 1080p.
- 6.18.66: damaged HEVC, VP9 and MPEG-2, 786 s for what took about twice that, 182 timeouts at some
  100 ms each. The clean decode suite twice, on a fresh boot and after 111 damaged-HEVC timeouts: no
  timeout, the verdicts as without it.
- Once, the clean suite run straight after the damaged HEVC, VP9 and MPEG-2 logged 5 timeouts; run
  again, and its five broken cases alone, none. Not reproduced.
- 7.3.8, damaged HEVC: 111 timeouts, 494 s without `0826`, 279 s with it.
- IOMMU faults, damaged HEVC and VP9 at 1080p, 6.18.66: 21 page faults in 200 decodes without
  `0826`, none in 600 with it; the stalled engine read unmapped memory while the 2 s ran.
- 7.3.8 with `0826`, the clean decode suite: no timeout; broken only MPEG-1 and MJPEG at 4:0:0 and
  4:1:1, as without it.
- Broken on 6.18.66 without `0826` as with it: MPEG-1 at 720p and 1080p, MJPEG at 4:0:0 and 4:1:1, 5
  to 6 dB; on the todo, with the IOMMU faults damaged HEVC and VP9 raise.

## 2026-12-07 — MPEG-1 on Cedrus

- MPEG-1 came out at 5 to 6 dB on both kernels: our FFmpeg sends it through the MPEG-2 controls with
  the sequence flag and full-pel picture flags VDPU2 takes, and Cedrus decoded it as MPEG-2.
- `0827`: the MPEG-1 trigger mode for that flag, the full-pel vector bits in `MP12HDR`, and the
  three flags in the UAPI header, as the Rockchip patch defines them.
- 6.18.66 and 7.3.8: MPEG-1 1280x720 to 3840x2160 pass, 74.8 to 76.4 dB; MPEG-2 as before.

## 2026-12-07 — FFmpeg's MPEG-4 hwaccel on damaged packets

- `mpeg4:dense` crashed FFmpeg 2 of 25 times, the same two damages each run (`noise=amount=55` and
  `66`), in 7.1.6 and 9.0.2 alike: SIGSEGV in `memcpy` from `ff_v4l2_request_append_output`, called
  by our MPEG-4 hwaccel's `decode_slice` (an unstripped `ffmpeg_g` under `gdb`).
- A resync marker in damaged data put a run's start past its end: the negative length, unsigned,
  wrapped the OUTPUT buffer's room check. `0019`, in both series, refuses such a run as invalid
  data.
- FFmpeg 9.0.2 rebuilt with it: none of the 25 crashes, the clean 1080p clip's frames as before.
- FFmpeg 7.1.6, `./build.sh package packages/media/ffmpeg`, on the H313: none of the 25 crashes, the
  clean clip's frames as before; `video.py`'s four MPEG-4 damages pass, `dense` broken before, and
  its decode cases pass 1920x1080 to 4080x2160.

## 2026-12-07 — a JPEG Cedrus cannot decode, refused at QBUF

- MJPEG at 4:0:0 and 4:1:1 came out at 5 dB: Cedrus refused the job only once it ran ("failed to
  configure engine job: -22"), and the CAPTURE buffer came back flagged with what it held.
- The engine's 4:1:1 mode, with the forced 4:2:0 output, timed out and faulted the IOMMU.
- `0828`: the header checked at QBUF, as coda's JPEG decoder does. FFmpeg's `mjpeg_v4l2m2m` gets
  "Error submitting packet to decoder: Invalid argument" and no picture; `video.py`'s sunxi fallback
  takes that line as a refusal.
- 6.18.66 and 7.3.8: 4:0:0 and 4:1:1 refused, 4:2:0, 4:2:2 and 4:4:4 at 1080p pass as before.

## 2026-12-08 — a 4:1:1 JPEG on Cedrus (`0829`)

- Allwinner's JPEG library in the stock dump, `libawmjpeg.so`, disassembled: its formats, the
  trigger's top byte `format << 3 | 3`, force-4:2:0 for 4:2:2 and 4:4:4 alone.
- 4:1:1 in its own mode, no force, into NV12: luma exact to row 540, then an IOMMU read fault past
  the buffer and a timeout. The engine writes chroma as coded, a quarter wide and full height.
- With room for it, in the secondary output's planar mode at a quarter of the luma stride: Y 79.2
  dB, Cb 77.1, Cr 77.0 against software's `yuv411p`, no fault, the whole picture. Cr starts where
  the chroma length set says, one plane on.
- `0829` offers `YUV411P` to JPEG and MJPEG. 6.18.66 and 7.3.8: 4:1:1 into it as above; 4:1:1 into
  NV12 and 4:2:0 into `YUV411P` refused at QBUF; NV12 75.7 dB chroma, as before.
- FFmpeg chose the capture format while probing, before the coded format was set, so NV12 for
  everything. `ffmpeg9/0074` chooses it once JPEG is set, trying the stream's own format, `yuvj411p`
  as `yuv411p`; `0075` maps planar 4:1:1 in one plane. FFmpeg 9.0.2 built with both, the MJPEG suite
  on 6.18.66: `mjpeg411` passes 79.0 dB, the rest as before, 4:0:0 refused.
- `./build.sh package` for both series, each applying both patches. FFmpeg 7.1.6 on 7.3.8 with
  `0829`, no option given: the MJPEG suite as with 9.0.2, `mjpeg411` 79.0 dB.
- Tested on the way, and false: NV21, YU12 and YV12 for JPEG. The JPEG engines offer NV12 alone;
  `S_FMT` answered NV12, which the test script did not check.
- 4:0:0 in its mode, format 5: done after one MCU, nothing read or written. Left refused; the todo's
  appendix holds the registers.

## 2026-12-08 — the November failures again: noirq hang, s2idle, Wi-Fi country

- `tools/validate/sleep-stall`, 200 s in its noirq suspend, in an RTC-timed s2idle; the watchdog
  armed at 80 s by systemd. 6.18.66, from a normal boot: the box rebooted by itself, the next boot 2
  min 3 s after the stalled one began, no power cycle. 7.3.8 by kexec: back after 100 s, in the
  default 6.18.66. On 6.18.63 the same stall had left the box dead until power-cycled.
- s2idle with an RTC wake, the same boot after: 6.18.66 100 s; 7.3.8 20 s and 100 s; Wi-Fi
  associated on waking each time. The 100 s reset on 6.18 was the AIC8800's resume, fixed by
  `aic8800/100` on 2026-12-05.
- The regulatory domain, 6.18.66 and 7.3.8: `custregd` `N`, `iw reg set DE` moves the global domain
  and `phy#0` to DE, `US` back, Wi-Fi associated throughout; `aic8800/96`.

## 2026-12-08 — the 7.3 column: the eMMC under `fio`, the GPU's score

- The box runs from its eMMC, `/dev/mmcblk2p1`, HS200 at 100 MHz; the SD slot is empty.
- The bring-up's `fio`, the device read-only, a 1 GB file for writes: 6.18.66 88.8 MB/s and 4243
  IOPS read, 36.4 MB/s and 3444 IOPS write; 7.3.8 89.0 MB/s, 4188 IOPS, 42.7 MB/s, 3623 IOPS. No MMC
  CRC or timeout.
- `glmark2-es2-drm`, full suite, on the forced 2256×1504 EDID, 7.3.8, Mesa `25.0.7-2+deb13u1+tvb3`:
  122, as 6.18 scored. The connector's sysfs `status` still read `disconnected` 2 s after `force`;
  the surface was the EDID's 2256×1504.

## 2026-12-08 — a lockup on the watchdog pinger's CPU kept no record

- The bring-up's `modprobe test_lockup disable_preempt=1` locks nothing: without `time_secs` it lets
  go in 10 µs. Four runs that way never reset; with `time_secs=60` they do.
- Soft lockups on 7.3.8 by kexec, `watchdog_thresh` 10: 3 of 10 reset with no record, each back
  about 20 s sooner than the seven that panicked at 26 s.
- `sunxi_wdt`'s hardware stops at 16 s, so the watchdog core pings it every 8 s from `watchdogd`, a
  FIFO thread its timer wakes on its own CPU. Pinned there by `taskset`, the lockup lost its record
  4 of 4 times; pinned to another CPU, 0 of 4. The pings stop, and the hardware resets the box 8 to
  16 s in, before the detector's panic.
- `boards/common/watchdog-thresh.sunxi-h616`, `kernel.watchdog_thresh = 2`, in each H616 board's
  package. Installed as the package puts it, after a reboot, on `watchdogd`'s CPU: 6.18.66 3 of 3
  and 7.3.8 3 of 3 panicked at 5 to 6 s with their record. 7.3.8 at 2: soft lockups on another CPU
  at 5 s, hard lockups at 3 s, every record kept.
- At 2 on 6.18.66: 120 s of `stress-ng` on four CPUs, I/O and 256 MiB of memory, then the 1080p and
  4K decode suite, 35 cases: no lockup or RCU stall reported.
- The M20's `meson_gxbb_wdt` stops at 65.5 s, pinged every 32 s, past the default detector's 26 s;
  the 3518's `dw_wdt` covers its 89 s timeout itself.

## 2026-12-08 — the AIC8800's progress at info (`aic8800/101`)

- A boot's `dmesg -l warn,err`, 6.18.66: 77 lines, some 70 of them the AIC8800's bare `printk()`s,
  742 in its source. `101` gives a bare one the info level through a header every file includes; one
  that names its level keeps it.
- Built from each kernel's own driver tree, installed over the packaged modules: 6.18.66 9 lines,
  dummy supplies, the GPIO base and the taint; the driver's 57 lines at info; Wi-Fi associated.
  7.3.8 by kexec: 18 lines, the driver's gone; six are `sun4i-drm`'s "pixel format with alpha
  exposed but blend mode not setup", one a plane.
- `Bluetooth: hci0: command 0x0c03 tx timeout` on every boot through U-Boot today, with the packaged
  module as with `101`, and on no boot by kexec; the controller comes up powered all the same.

## 2026-12-08 — the planes' pixel blend mode (`0295`)

- 7.3's DRM core warns of each plane showing a format with alpha and no "pixel blend mode": six on
  the H313. Without the property KMS assumes premultiplied pixels; the mixer blended every plane as
  straight alpha.
- `display.py`'s new `blend` check, the interface at alpha 128 over the video plane by writeback,
  unpatched, no property: premultiplied (200, 100, 0) came out (177, 37, 0) against source-over's
  (227, 62, 0), on 6.18.66 and 7.3.8.
- `0295` exposes None, Pre-multiplied and Coverage on the UI planes and DE3's VI planes; the layer's
  premultiplied mode and the blender's premultiply bit per pipe, the registers Roman Stratiienko's
  2022 patch set. Both kernels: Pre-multiplied and Coverage (227, 62, 0), None (200, 100, 0), the
  compose check as before; 7.3.8's six warnings gone.
- The full `display.py` after `blend`: `compose` and `scope` showed the video plane black. DRM keeps
  a plane's properties across programs, and `blend` ended on None, the interface's transparent half
  opaque. `compose()` now sets Pre-multiplied unless a layer sets the mode, as it resets EOTF and
  rotation.
- 6.18.66, unpatched: 44 checks pass, `blend` fails. With `0295`: 50 pass in two full runs; one run
  before them failed `planes-all`, each plane's colour in another's cell, passing alone 3 of 3 and
  after `gamma`, `compose` and `blend` 2 of 2.
- 7.3.8 with `0295`: 50 pass in two full runs.

## 2026-12-09 — Cedrus lists only what the coded format can produce (`0830`)

- 7.3.8: after `S_FMT` OUTPUT to `S264`, `S265`, `VP9F` or `MG2S`, `--list-formats` gave the same
  ten entries: `P010 AS01 NV12 ST12 NV21 YU12 YV12 AS12 AS01 AS12`. `cedrus_proc_enum_fmt()`
  filtered by type alone; `S_FMT` matches coded format, bit depth and engine, so `AS12` for H.264
  came back NV12 and the VA driver refused the context.
- `0830`: the enumeration uses the same match. 7.3.8 by kexec: `S264`, `VP8F`, `MG2S` list
  `NV12 ST12 NV21 YU12 YV12`; `S265` and `VP9F` add `AS12`. With `TVB_VA_AFBC=1` through VA-API, an
  H.264 1080p60 clip negotiates NV12 and a VP9 1080p clip `AS12`, both decoded, exit 0.
- 6.18.67 with `0830`, by kexec: the same lists, and the same NV12 and `AS12` negotiated and
  decoded.

## 2026-12-09 — H.264 profiles on Cedrus's encoder

- `video.py --suite profile`, `sunxi`: 7.3.8 and 6.18.67 by kexec pass Constrained Baseline, Main
  and High, each read back as asked, 46.7 dB.

## 2026-12-10 — VC-1 Main's B pictures, narrowed

- 7.3.8 with `0815`'s Main refusal lifted, by `--kernel`: SMPTE's SMM0005 gives every I and P
  picture and B 2 to 8 bit-exact, B 10 to 22 at 37 to 59 dB, first at the right edge.
- FFmpeg 9.0.2's VC-1 decoder rebuilt with one rule changed at a time, against the hardware's
  pictures: B rounding, the B pullback grid and the 4MV direct-mode vector each break B 2 to 8 and
  fix nothing. Not the cause. `0815` keeps refusing.

## 2026-12-10 — VC-1 Main's B pictures are right; FFmpeg's software decoder is not

- The hardware's vectors measured: an FFmpeg build adding an offset to one macroblock's vector,
  every offset tried until the macroblock matched the hardware's picture. Each error chain started
  at column 42 of 45, its prediction off by -5 to +5 quarter pels.
- SMPTE 421M, figure 68: in Main profile an anchor's vectors are pulled back before direct mode
  buffers them. FFmpeg 9.0.2 skips it. With it added, its software decode of SMM0005 matches the
  hardware's on all 24 pictures; the host's FFmpeg differs on 7 B pictures.
- `0815` now decodes all of Main. `video.py`'s conformance suite takes SMM0005, against the
  standard's pictures pinned in `tools/validate/reference/`, and SMM0015.
- Conformance by `--kernel`: 6.18.67 and 7.3.8 pass all 8 VC-1 streams; the installed 6.18.66, with
  the old `0815`, refuses SMM0005.

## 2026-12-10 — writeback by format, size and scale

- 6.18.66: all 15 listed formats right at 1080p; `AR30`, `XB30`, `AB30` and `RG16`, unlisted,
  refused. Each 4K mode refused at full size, taken at 1920x1080 in every format but `XR30`, which
  the driver takes at the mode's size only. 720p and 1080p right in all 15.
- Scale at 1080p: 3/4 to 1/8, one axis or both, 2/3 by 3/5, right in `RG24` and `NV12`; twice the
  mode refused.
- The full `display.py` run this came from also failed `blend` (no property: 177, 37, 0 for 227,
  62, 0) and `writeback-stream` (60 of 60 commits failed) on 6.18.66: not looked at yet.

## 2026-12-10 — a nonblocking commit refused after its flip while capturing (`linux/tvbian/allwinner/0831`)

- `writeback-stream` on 6.18.67 and 7.3.8: every second commit -EBUSY,
  `[PLANE:43:plane-1] busy with a previous commit` with `drm.debug=0x10`. Reproduced with a probe:
  after each flip event, 5 ms or 20 ms on gave EBUSY now and then, 40 ms or the capture's fence
  never, no capture never.
- The plane was off before and after: its commit is the state's fake one, whose `flip_done` the
  helpers complete at `hw_done`; the commit tail reaches `hw_done` only after
  `sun50i_wb_atomic_commit` has waited for the capture before, a frame on.
- `0831` completes the fake commit's `flip_done` once the planes are committed, as
  `drm_atomic_helper_wait_for_flip_done()` does. 6.18.67 and 7.3.8 by `--kernel`: the probe takes
  every commit in each pattern; 135 display checks pass (compose, blend, rotation, cursor, the three
  writeback ladders), and a 7.3.8 run of pacing, LUT, scope and underruns too.
- `writeback-stream` now fails on pace alone: 20 captures a second at 60 Hz, each armed once the one
  before is written, `writeback RCQ sync timed out` in the log. On the todo.

## 2026-12-10 — writeback each frame: where the time goes

- Traced on 7.3.8 with `0831`: each capture costs three frames, its RCQ fetched at the next vblank
  and its start a frame late; 20 a second. Direct register writes instead of the RCQ: 31 a second,
  right, but a self-timed capture breaks every capture after it. Mixed direct and RCQ: wrong
  pictures, RCQ timeouts. Neither kept; the todo's appendix has the numbers.
- The writeback's 2048-wide cap measured on 7.3.8, lifted to 4096, at 4K60: 2048 right, 2064 and
  past wrong in XRGB8888 and NV12. NV12's matches the BSP's 4:2:0 line buffer; XRGB8888's does not,
  the BSP allowing 4096. On the todo.

## 2026-12-11 — writeback past 2048 wide, and its RCQ wait (`linux/tvbian/allwinner/0832`, `0833`)

- The capture lifted past 2048, at 4K30, a row's colour changes found: at width W, its first and
  last W - 2048 pixels swapped, from 2064 to 3584. The fine scaler's line buffer, 2048 pixels.
- Unscaled XRGB8888 at 3840x2160 skips it: right at 24 and 30 Hz (297 MHz), bottom rows black at 60
  (594 MHz). `0832` takes an unscaled RGB capture past 2048 up to 297 MHz: RG24, XR24 and XR30 at
  4K24 and 4K30 right, 4K60 refused at full size and taken at 1920x1080.
- `writeback RCQ sync timed out` on every capture below 50 Hz: 10 of 10 at 1080p24 and 4K30, none at
  1080p60; the RCQ is fetched at the next frame, the poll gave 20 ms. `0833` waits two frames: 0 of
  10 at each.
- Both kernels, 6.18.67 and 7.3.8, packaged, by `--kernel`: 137 display checks pass each. One
  `sun50i-planes: RCQ sync timed out` on 7.3.8 remains, the mixer's: on the todo.

## 2026-12-12 — the remote armed as a wake source

- The factory tree's IR node carries `wakeup-source`; the H616 4.9 translation dropped it, written
  before `linux/tvbian/allwinner/0083` taught `sunxi-cir` to read it. The rule keeps it now.
- `board.dtb` with it, by kexec, 6.18.66 and 7.3.8: `rc1`'s `power/wakeup` reads `enabled`, so
  `wake.remote` counts it armed; `rtcwake -m freeze -s 10` sleeps and resumes as before. The remote
  pressed during sleep is the 👤 item.

## 2026-12-12 — The factory tree's VP9 node: no driver on the stock image

- Looked for a faster VP9 path than Cedrus's 43 fps at 3840x2160. The factory tree carries
  `vp9@01c00000`, `allwinner,sunxi-google-vp9`, `clocks = <&clk_pll_ve>`, IOMMU master 2: the H6's
  Hantro G2, which mainline drives as `sun50i-h6-vpu-g2` (`CONFIG_VIDEO_HANTRO_SUNXI=y` here).
- `backup/h96max-h313-stock.img.xz`: the boot image's kernel (`ANDROID!` at 88080384, 18.4 MB arm64
  `Image`) has `cedar_ve` and no G2 code; the image holds `/dev/googlevp9_dev` only in an init file
  and in the media library that opens it, and no module creating it. So stock never ran the G2; the
  node is most likely the H6 tree's, carried over.
- `clk_summary` on 6.18.66: `pll-ve` and `ve` 624 MHz, `mbus-ve` 400 MHz.

## 2026-12-12 — Sizes past 4096, decode and encode

- `video.py --engine sunxi --suite decode,encode` on 6.18.66, sizes from 4000 up. HEVC decodes every
  size to 8192x4320 (18.3 fps at 7680x4320). H.264, VP8 and MPEG-2 pass at 4096x2304 and the driver
  lists nothing larger; MPEG-4 passes 4080x2160 and refuses 4080x4080. H.264 and JPEG encode
  4096x4096 clean (47.7 and 56.4 dB) and refuse 7680x4320. What the registers take past these is
  untested: the driver's caps stop it first.

## 2026-12-12 — Cedrus past 2304 lines: broken, the caps hold

- A 6.18.67 `Image` with MPEG-2's and VP8's `max_height`, `CEDRUS_MPEG4_MAX_HEIGHT` and
  `CEDRUS_HEIGHT_MAX` raised from 2304 to 4080, by `kexec_once.py --kernel=`;
  `video.py --suite decode`: VP8 4096x2304 41.7 fps, 4080x4080 broken; MPEG-2 4000x2250 34.6 fps
  75.6 dB, 4000x3000 5.37 dB, 4080x4080 5.36 dB; MPEG-4 4080x2160 32.8 fps, 4080x4080 broken,
  `frame processing timed out!` on each picture, Cedrus decoding on after. The registers take 4080
  lines; the engine does not, so the 2304-line caps stay. Between 2304 and 3000 is not measured.

## 2026-12-12 — Bluetooth's first command: `hci_uart` after `aic8800_fdrv`

- On a boot through U-Boot, `hci_uart` sent its HCI reset at 11.5 s and `aicbsp` powered the chip at
  11.8 s: `hci0: command 0x0c03 tx timeout` at 13.7 s, every boot.
- `softdep hci_uart pre: aic8800_fdrv` in modprobe.d: power-on at 11.85 s, the reset after it, no
  timeout in three boots by hand, then from the board package (`boards/common/aic8800-bt.conf`) one
  boot on 6.18.67 and one on 6.18.66, `hci0` powered.
- `box.py --suite network` prints `bt.hci0.timeouts 0`, and fails on any other count.
- Moved from the board package to `tvb-firmware-aic8800` (`firmware/aic8800/tvb-aic8800-bt.conf`):
  the race is the chip's, on any board whose AIC8800 Bluetooth is on a UART. From there, two boots
  through U-Boot on 6.18.66: no timeout, `hci0` powered.

## 2026-12-12 — damaged media with each limit scaled from the clean decode, 6.18.66

- `video.py --engine sunxi --suite corrupt`, our FFmpeg 7.1.6 with `0000-00a`: 80 cases in 1289 s,
  44 pass, 20 refused, 16 broken. Each decode's limit, ten times the clean clip's, 2.9 to 5.4 s.
- Every broken case logged "frame processing timed out!", HEVC, 10-bit HEVC, VP9 and VP9 Profile 2
  under every damage but a lost packet, as before. Eight also ran past the limit, two 2 s watchdog
  timeouts in one decode, and stopped there.
- New: MPEG-1 under dense damage, three timeouts in 25 decodes, then the clean clip decoded wrong
  (`after: broken`). The reload that clears it is not yet tried.
- Corrected: the clean MPEG-1 clip decodes `broken` before the damage as after it, at 720p and
  1080p, in every run since 2026-12-04. The default 6.18.66 is a build of 2026-11-30, without
  `0827`, which fixed MPEG-1 on 2026-12-07; damage changes nothing.

## 2026-12-13 — a decode past the memory: not reachable here

- H.264 at 16384x8640 through `v4l2request` on 6.18.66, the size `video.py`'s estimate skips as past
  the box's 1.8 GB free: "Device /dev/video1 is missing support for frame size 16384x8640" at setup,
  no buffer allocated, the box unharmed. Every size Cedrus takes, 8192x8192 the largest, fits. The
  next2 fix for a decode past the memory, `media-videobuf2-dma-contig-fail-not-oom`, has nothing to
  fix here.

## 2026-12-14 — writeback under a screen's timing, two frames a capture

- Today's 7.3.8 as it was: `display.py`'s `writeback_stream` 20.0 captures a second at 60 Hz, each
  right; a new `writeback_self_timed` check, two captures with no screen on the CRTC then one under
  the screen again, passes.
- `0834`, the registers written directly under a screen's timing: 30.9 a second, every format and
  scale as before. Its first form failed `writeback_self_timed`: the capture under the screen after
  the self-timed ones never completed (errno 110), the RCQ left on and applying its image over the
  direct writes. Stopping the RCQ before a direct write fixed it.
- 6.18.67 with that `0834`: 31.3 a second, but `writeback_self_timed` failed, the capture under the
  screen after the self-timed ones never completing (errno 110), every capture after it timed out
  until a reboot. 6.18.67 without `0834` passes it 3 of 3, 20 a second.
- The failing capture is a modeset, HDMI attached again. `0834` now writes directly only outside a
  modeset: on 6.18.67 and 7.3.8 alike, `writeback_self_timed` 3 of 3, 30.0 a second, every format
  and scale passing.
- 60 a second needs the next capture armed while one is written: open.
- `0835`: the self-timed writeback fetches its RCQ only at its own start, after the commit's poll.
  Timed in a debug build: under a screen the fetch finished in 7 to 11 ms, before a self-timed start
  never within 200 ms. Polling only under a screen, on 6.18.67 and 7.3.8: no "writeback RCQ sync
  timed out" left, `writeback_self_timed` 3 of 3, 30 a second, every format and scale passing.
- The one warning left per `writeback_self_timed` run is the mixer's,
  `sun50i-planes: RCQ sync timed out`, at the modeset back to the screen after the self-timed
  captures.

## 2026-12-15 — the SD card's `fio` on both kernels

- The owner put a 64 GB card in the slot (`JC1S5`, SDXC), an HK1 image on it: its Rockchip loader at
  32 KiB (`RKNS`) and everything up to the partition at 16 MiB zeroed, so no box boots it.
- `box.py`'s four `fio` jobs on a file on the card, 512 MB, 10 s each, queue depth 32, direct:

  | Kernel                   | Read MB/s | Write MB/s | 4k read IOPS | 4k write IOPS |
  | ------------------------ | --------: | ---------: | -----------: | ------------: |
  | 6.18.68, the baseline    |      22.7 |       20.1 |         1826 |           309 |
  | 7.3.9 by `kexec_once.py` |      22.7 |       19.4 |         1884 |           307 |

- Both at SD high speed, 50 MHz, 3.3 V; no MMC error. 7.3.9 from apt, purged after; the box cold
  booted back to 6.18.68.

## 2026-12-15 — the remote's keys and wake

- The owner pressed every button of the box's IR remote, the one the other H96 Max boxes ship, on
  6.18.68: `evtest` on `sunxi-ir` read 20 scancodes at NEC address `0x04` and no key.
- `rc-h96max-h313` was the 3518's vendor table, `ir_key6`, whose command bytes are inverted: power
  `0xf7` for NEC `0x08`, mute `0xf6` for `0x09`. The vendor's Rockchip driver reads them so; the NEC
  decoder reports the command itself. Every one of the 22 is the inverse of a press.
- The stock image (`backup/h96max-h313-stock.img.xz`) agrees: one of its `customer_ir_<usercode>.kl`
  keylayouts holds every code pressed, `8` power, `9` mute, `0x45`–`0x48` the D-pad, `0xa4` voice
  search.
- `0050` now holds the 22 inverted back, every key as before. Loaded by `ir-keytable -w` first:
  every button, power included, gave its one key.
- The rebuilt 6.18.68's own `rc-h96max-h313.ko`, loaded in place of the installed one: 22 keys.
  Pressed by label: YouTube `KEY_RED`, Netflix `KEY_YELLOW`, Prime Video `KEY_BLUE`, Google Play
  `KEY_GREEN`, as the M2 Plus's presses named them; OK and voice search their keys.
- `0050` builds on 7.3.9 too; not pressed there.
- Wake: `systemctl suspend` (s2idle) with an RTC alarm 600 s out as the fallback; the remote's power
  woke the box 25 s later, the same boot, Wi-Fi back.

## 2026-12-15 — composite watched on 6.18

- The kit's AV cable through the CTIA-to-OMTP adapter, red into the TV's video input. Session
  stopped; `echo on > /sys/class/drm/card0-Composite-1/status`, then
  `modetest -M sun4i-drm -w "80:TV mode:3" -s 80@73:720x576i`: connector 80, TVDAC encoder 79,
  CRTC 73.
- On the desktop session's local 6.18.68 (`0831`, `0838`), entered by kexec: the commit succeeded,
  `TV mode` PAL, CRTC active, and the TV blank.
- On the released 6.18.68 (`#1`, 2026-12-14), booted through U-Boot: the owner saw the colour bars.
  Then `kexec_once.py` into the same kernel, the same steps: the bars again. Kexec alone is not it.
- TCON TV1's interrupt count is no picture test: 0 in 4 s while the bars were on screen, the vblank
  interrupt being on only while something waits for a frame.
- The desktop session's kernel with the folded `0831` alone, by kexec from the released 6.18.68: the
  bars on the TV. `0831` is not it.
- The blank run was likely the setup: its first `modetest` failed to set `TV mode` (a property
  number where `-w` wants the name), so the encoder ran NTSC on a 576-line mode until the restart
  with PAL. Every clean run showed the bars; closed by the owner.

## 2026-12-15 — a writeback capture with no modeset

- `display.py` `writeback_no_modeset`: the writeback connector detached, then a capture committed
  without `DRM_MODE_ATOMIC_ALLOW_MODESET`, then the connector detached the same way. On 6.18.68-1
  the capture is refused (`EINVAL`): adding the connector set `connectors_changed`, a modeset.
- `0296` clears `connectors_changed` in `sun4i_crtc_atomic_check` when every connector joining or
  leaving the active CRTC is a writeback connector and neither the mode nor the activity changes:
  the writeback encoder has no enable or disable hook, and its job is issued every commit. On 6.18
  it sits before `0036`, which renames its `drm_atomic_commit` parameter with the rest.
- The local 6.18.68 build with it, entered by `kexec_once.py --kernel=`: the capture joins and
  leaves with errno 0; `display.py`'s compose, writeback formats, scale, stream, order, self-timed,
  unpacked, range and cursor checks, 53 passes, none failing or skipped, no kernel warning.

## 2026-12-16 — no RCQ warning after self-timed captures

- `display.py --only writeback_self_timed` on the released 6.18.68-1: `RCQ sync timed out` once a
  run, 2 of 2. The CRTC's disable committed the planes-off image to the mixer's queue and waited for
  FINISH, which a self-timed engine never sets; the image was never applied.
- `0297`: when the CRTC being disabled was self-timed, its armed queue is written with the CPU, the
  apply path's fallback for an unconsumed queue, now shared. Its build by `kexec_once.py --kernel=`:
  no RCQ line, 3 of 3; 53 writeback, compose and cursor checks passed.
- Both kernels draw two `WARNING`s from `drm_atomic_helper_wait_for_vblanks` each run, 3 of 3 on the
  released kernel: older than `0297`, filed apart.

## 2026-12-16 — a decode and a stream's encode on the one VE

- Cedrus's decoder and encoder contexts share one `v4l2_m2m_dev`: one job queue, first come first
  served, no priority.
- Alone, 6.18.68-1: a 1080p60 H.264 clip decodes at 105 fps (`v4l2request`, frames left in DRM), 9.5
  ms each; `h264_vaapi` encodes 1616x1080 from memory at 55.6 fps, upload included. During Sunshine
  streams the desktop session measured 8.9 ms an encode (median, QBUF to DQBUF, the writeback's
  dma-buf, no upload): about 10.5 ms at 1080p, past the 1080p60 the H616 lists.
- 60 decodes and 55 encodes a second need about 1.06 s of the engine: full, each side at its rate.
  No kernel gap; the stream's size or rate while a video plays is `desktop.md`'s item.

## 2026-12-16 — no vblank wait after self-timed captures

- `drm_atomic_helper_wait_for_vblanks` took a vblank reference on the self-timed CRTC, whose enable
  had turned vblanks on, and waited 1 s for one that never comes: two `vblank wait timed out`
  warnings and 2 s of stalled commits a `writeback_self_timed` run, the released 6.18.68-1 3 of 3.
- `0298`: vblanks on only for a CRTC with a screen; the helper then skips the self-timed one, its
  events already fake vblanks. Its build by `kexec_once.py --kernel=`: no warning, 3 of 3, the run
  2-3 s; 53 writeback, compose and cursor checks passed, no kernel warning or RCQ line.

## 2026-12-16 — The color format property on 7.3

- The connector had no colour-format property: `drm_bridge_connector` attaches it only for an HDMI
  bridge, and dw-hdmi is not one. 7.3's bridge chain already filters its bus formats by the
  property's request. `linux/tvbian/allwinner/0299` attaches it in `sun8i_dw_hdmi_bind` with RGB,
  4:2:2 and, where the controller allows it, 4:2:0: the mixer has no YUV 4:4:4 bus format.
- `display.py --only color_format`, 7.3.9 `sunxi64-next` with `0299` by `kexec_once.py` over the
  6.18 entry: 4:2:0 at 1080p and 4K60 at 8 bits, 4:2:2 at both, RGB at 4K all sent as asked; 4:4:4
  not offered. The check now skips a format the connector does not offer and asks for 4:2:0.
- The first entry hung out of reach: 7.3.9's `aic8800` modules were missing, so no Wi-Fi, and this
  box's `tvb-base` 9 has no trial guard. The journal, in RAM after 8 s, kept nothing past it. Back
  by a power cycle on the strip's port 5.

## 2026-12-17 — Wi-Fi rate across 8 boots

- 6.18.68-1, 8 reboots, each followed by 10 s of `iperf3` each way to a Mac on the same Wi-Fi
  (channel 100, 40 MHz, signal −35 to −36 dBm). Seven boots: 157 to 175 Mbit/s up and 162 to 172
  down, HE-MCS 11 both ways. Boot 6: up 157 at MCS 11, down 102 at HE-MCS 8.
- The short side is the download, whose rate the access point picks; the Mac's own link is in the
  path. One sample a boot says nothing of whether it lasts the boot. Next: on a short boot, the
  download repeated for minutes, and the Mac's link read alongside.

## 2026-12-18 — the power key suspends, and the wake press stays a wake

- The H313's `package.list` lacked `common/powerkey.conf`: `logind`'s default powered it off on any
  power key, and another box's remote, sharing the table, powered it off from across the room. With
  the file, a short press suspends (`s2idle`) and a long press powers off, as on its siblings.
- Then each wake suspended again: the waking NEC frame was decoded ~77 ms after `PM: suspend exit`
  and `logind` read `Power key pressed short`; 7 suspends a boot, 1–2 s awake each.
- `linux/tvbian/allwinner/0840` drops what the receiver takes in while `pm_suspend_in_progress()`:
  the frame loses its leader, and its repeats find no key to repeat. 6.18.68 debug by
  `kexec_once.py`, 👤 the remote's power key twice: 2 suspends, 2 resumes, no
  `Power key pressed short` after either.

## 2026-12-18 — every stock remote's keymap, on both kernels

- sunxi64 6.18.68 and sunxi64-next 7.3.9 at HEAD (`138d6df` with `b12f81b`), each by
  `kexec_once.py --kernel=` from the released default, its `tvb-*-modules` packages beside: `rc1`
  loads `rc-h96max-h313`, 352 keys, NEC; Wi-Fi up. `0x002c`/`0x0040`, the `0xff00` remote's
  `CHANNELDOWN`/`CHANNELUP`, read `KEY_CHANNELDOWN`/`KEY_CHANNELUP`.
- The build's release names the installed kernel's: the installed `/lib/modules/6.18.68-tvb-sunxi64`
  was renamed aside for the run and back after, so a reset in between would have booted the default
  against the build's modules.

## 2026-12-18 — the Wi-Fi power sequence's 200 ms, probed

- Baseline: 6.18.68-tvb-sunxi64, the box's installed tree; the probe that tree without
  `post-power-on-delay-ms`. Ten kexecs into it, three reboots through U-Boot and two cold boots from
  strip port 5 with it installed: Wi-Fi associated at HE-MCS 11 and `hci0` `UP RUNNING` each time,
  no MMC error. The delay, copied from a port and never measured, goes.

## 2026-12-19 — the translated tree with no patch

- `tools/dtxpy/rules.py kernel-h616-vendor-4.9 kernel-h616-mainline-6.18`, then `dtx translate` with
  the board's six `BOARD_FACTS` on `factory_board.dtb`. `semdiff.py` against `board.dtb`: the root
  compatible, the model and `linux,rc-map-name` on `ir@7040000`; nothing else.
- Baseline: 6.18.68-tvb-sunxi64, its default boot. `kexec_once.py --tree` into the translated tree:
  Wi-Fi associated, `hci0` `UP RUNNING`, HDMI and Composite connectors, both sound cards, the
  `power` and `standby` LEDs, three video devices, four thermal zones and six CPU speeds, no failed
  unit and no probe failure, as on the default. The model reads `sun50iw9`. The IR receiver loads
  `rc-empty`, its decoders off: the remote does nothing.

## 2026-12-23 — the cedrus encoder's restart after a failed job, and a reboot that hung

- Probe (host-written `enc_restart.py`, single-planar V4L2 on `cedrus-enc`): 1280x720 NV12, grey,
  grey, noise, grey, grey, the coded buffer 4 KiB, 64 KiB, 1 MiB. The coded format must be set
  before the raw one, or `S_FMT` on the raw queue returns `EINVAL`.
- Released 7.3.10 `#1`: 4 KiB fails every job, a 2743-byte IDR included. 64 KiB fails the noise
  picture, and the next grey comes back as a P slice (NAL types `[1]`, 4079 bytes): a decoder
  joining there has no reference. 1 MiB fails nothing.
- Local 7.3.10 with `next/0088`, same steps: after the failed noise picture the next grey is
  `[7, 8, 5]`, SPS, PPS and IDR, 2743 bytes.
- Wrong turn: every reboot out of the local kernel hung after `systemd-shutdown`'s "Journal
  stopped", with or without the encode jobs, and took a power cycle (port 5), four times over the
  day. The boot log shows why: `serdev_drv_probe` called `h4_serdev_remove`, a NULL oops at 0x10. A
  kernel entered by `kexec_once.py --kernel=` runs the release's modules, and `936a1894` added a
  field before `probe` in `struct serdev_device_driver`, so the released `hci_uart.ko`'s pointers
  sit one slot off. Not a bug of the tree; the HK1 did the same on next2. A todo filed for the hang
  is deleted; `AGENTS.md` now says to keep such a module out by `module_blacklist=`.

## 2026-12-23 — Panfrost's fragment timeout: a page-table flush under the running fragment job ruled out

Box: H313, 6.18.71-tvb-sunxi64-debug entered by kexec, with the debug patch
`drm-panfrost-test-job-timeout` (`@debug` in `packages/kernel/sunxi64/series`). Load:
`ownpage.py 12 C`, the page in kiosk mode at 1920x1080, the playing video's box stretched by CSS and
back.

- The suspect: a LOCK + FLUSH_PT issued while slot 0, the fragment slot, has a job. Four timeouts on
  the MMU-ring kernel showed the last MMU commands within 9–34 ms of the hung job's start, and in
  one run 250 ms into it.
- The probe: `panfrost.test_flush_hold_us`, a page-table flush waits while slot 0 has a job, up to
  that many µs, each wait a ring line.
- With 600000 µs, past the 500 ms job timeout: every run hung, five of five.

| Runs              | Timeouts | Waits held | MMU commands inside the hung job |
| ----------------- | -------- | ---------- | -------------------------------- |
| hold 600000 µs, 5 | 5        | 2          | 0 in each                        |
| hold 0, 4         | 4        | 0          | 2, 2, 10, 0                      |

- The two waits: `hold-600000-3` at 0xa004000, 10.6 ms, 2,253 ms before the dump; `hold-600000-5` at
  0xa1fe000, 5.1 ms, 581 ms before it. Each time the flush went out as slot 0's job ended, no slot
  busy.
- So the hold works, and six of the nine hung with no MMU command inside the hung job, all five
  hold-on runs among them: a flush under the running fragment job isn't needed for the hang.
- Common to all nine: one geometry job with 2–11 flushes inside, 61–85 ms long, right before the
  hung fragment job.
- Wrong turn: the first dump printed every ring entry with a code from 0x101 up as a job line, so a
  hold printed as `js 0 done`. Checked on all nine blocks: each `js 0 done` has its submit with the
  same head, apart from the two waits above.
- What every hang has instead, over a whole run (165 s, 4,575 fragment jobs, 3 timeouts), by the
  geometry job before each fragment job:

| Geometry job before it | Fragment jobs | Hung | Its median length |
| ---------------------- | ------------- | ---- | ----------------- |
| a page fault inside    | 11            | 3    | 51.5 ms           |
| a buffer map, no fault | 30            | 0    | 1.7 ms            |
| neither                | 4,534         | 0    | 0.4 ms            |

- The next probe: a fault on a 2 MiB heap chunk already mapped returns at `out:` in
  `panfrost_mmu_map_fault_addr()` with no AS command, no flush and no UNLOCK (6.18.71 and 7.3
  alike). The next debug kernel logs each fault, each such bail-out and each fault served. Its
  `test_fault_flush` flushes in that path, and `test_heap_whole` maps a heap whole at its first
  fault.

## 2026-12-23 — Panfrost's fragment "hang" is a long job cut at 500 ms

Box: H313, 6.18.71-tvb-sunxi64-debug entered by kexec, with only `panfrost.ko` swapped for one with
`test_job_timeout_ms` (the scheduler's timeout, read at probe).

- The trace (24 timeouts) overturned the page-fault reading of its first 165 s: 16 of the 24
  timeouts had no fault in the geometry job before them.
- What predicts a timeout is the length of the geometry job before the fragment job:

| Geometry job | Fragment jobs | Timed out |
| ------------ | ------------- | --------- |
| 0–5 ms       | 22,182        | 0         |
| 50–60 ms     | 21            | 3         |
| 60–70 ms     | 15            | 8         |
| 70–80 ms     | 12            | 10        |
| over 80 ms   | 3             | 3         |

- The timed-out jobs were stopped 503–524 ms after they began, by `JOB_TIMEOUT_MS` = 500.

| Timeout | Runs | Fragment jobs | Timeouts | Over 500 ms         |
| ------- | ---- | ------------- | -------- | ------------------- |
| 5000 ms | 2    | 4,468         | 0        | 12, from 582 to 767 |
| 500 ms  | 1    | 2,217         | 9        | none ended past 456 |

- Sixteen more runs, by `tvbian-desktop`: one 1080p page, the GPU at 61–63 °C under the shipped
  governor.

| Timeout | Runs | Fragment jobs | Timeouts               | 500 ms or more | Longest that ended |
| ------- | ---- | ------------- | ---------------------- | -------------- | ------------------ |
| 5000 ms | 8    | 17,940        | 0                      | 51             | 785, 767, 755 ms   |
| 500 ms  | 8    |               | 62, from 3 to 10 a run |                | 511 ms             |

- No job came near 1 s. 785 ms is no upper bound: a 4K screen and a throttled GPU are not measured.

- So it is no hang: a job let run ends. Every earlier reading fits a busy job killed mid-work: no
  fault, the L2 ready, no cache, clock or flush setting mattering.
- By reading (7.3 `drivers/gpu/drm/scheduler/sched_main.c`): the timer is re-armed whenever a job
  begins (`drm_sched_job_begin()`, before `run_job()`) or ends on the slot, so the timeout is the
  longest a slot may go without a job starting or ending. Panfrost's only user of `JOB_TIMEOUT_MS`
  is that timeout.
- Panfrost's reset soft-stops each slot for at most 10 ms; a job that reports STOPPED resumes from
  its tail, one still running is hard-stopped and lost.
- Panthor allows 5000 ms (`panthor_sched.c:93`). Arm's Bifrost kbase (Rockchip's `g25p0-00eac0`,
  `mali_kbase_config_defaults.h:117-155`) soft-stops for time slicing after one or two 100 ms ticks,
  hard-stops after 5 s and resets after 5.5 s.
- The fix, `drm-panfrost-raise-the-job-timeout-to-5-seconds`, raises the limit to 5 s, kbase's and
  Panthor's. Its cost: a true hang holds the GPU 5 s before the reset, not 0.5 s.
- The debug patch and its test parameters leave the series with it.
- The fix on the H313, by `tvbian-desktop` (2026-12-24): kernel `6.18.71-tvb-sunxi64` `0+local`,
  built `2026-12-23 09:42:46 UTC` by its version line, from HEAD `6b2e123f` plus the patch and the
  governors, entered by kexec. In 5 h 19 min, counted from a journal holding the boot's first line:

| Check                                  | Result                      |
| -------------------------------------- | --------------------------- |
| `gpu sched timeout`                    | 0                           |
| 1080p YouTube plays, a job past 500 ms | 9 of 9, the longest 1088 ms |
| 4K plays measured, a job past 500 ms   | 0 of 4                      |
| 4K plays stalled before measured       | 5                           |
| oops, other GPU fault                  | none                        |
| Cedrus IOMMU page faults               | 2, 09:21 and 10:01 UTC      |

- Every long job ended by itself. The Cedrus faults are its shortage of memory for 42 MB pictures, a
  known matter by `tvbian-desktop`. Committed as `1471a0aa`; it builds in `meson64` too (rc 0, 1500
  jiffies at `HZ=300` in `panfrost_job_init`).

## 2026-12-24 — 10-bit 4K in Chromium: memory ran out, not the display

6.18.71 `0+local`, entered by kexec, a forced 1920x1080 screen. Synthetic clips, one play each.
Before is main at `c672f502`; after is Mesa `0003` and `0006`, wlroots `0006` and `0013` and the VA
driver of the same day. Debian's libdrm in both.

| Clip      | Chromium shown a second, before | After | Its layout, before and after |
| --------- | ------------------------------- | ----- | ---------------------------- |
| HEVC 4K60 | 4.8                             | 41.2  | `P010`, then `YU10` in AFBC  |
| VP9 4K60  | 17.1                            | 40.2  | `P010`, then `YU10` in AFBC  |
| VP9 4K30  | 9.9                             | 29.9  | `P010`, then `YU10` in AFBC  |

- Earlier runs of the day: 2.5 to 10.5 before; after, 42.6 to 49.1 at 4K60 and 29.6 to 30.0 at 4K30.
- 8 bits, two plays each: HEVC 4K60 53.9 and 54.8 before, 46.3 and 54.7 after; VP9 45.8 and 43.4,
  then 41.7 and 48.0. In an earlier run, three each, no difference either.
- The wrong turn: linear scan-out was thought to starve the display, as on the Tanix. The TCON's
  underrun count stayed 0 in every play, before too.
- The cause: Cedrus's `P010` buffer is 42,119,168 bytes, the hidden AFBC reference in it. A run of
  linear plays logged 44 and 208 failed allocations of that size, `failed to map scatterlist`,
  timeouts and Cedrus page faults, with `kswapd0` the busiest thread. In AFBC the log is quiet.
- The engine alone, to null, pictures a second: HEVC 47 to 49 linear and 73 to 75 in AFBC, VP9 41 to
  42 and 78 to 79.
- Chromium had linear pictures because Panfrost refused `P010` in AFBC with "rejecting image due to
  invalid row stride" and its GPU process died, so the driver kept 10 bits linear.
- After the change: quadrants right on the page and turned, HEVC and VP9; a change between 8 and 10
  bits right four times of four, at 4K and 1080p.
- `layouts.py`: Panfrost imports each layout of NV12 and P010 it says it takes, and draws no
  compressed one. On Mesa's `drm-shim`, a pretended Mali-450 gives no false yes either.
- mpv keeps linear `P010`: libdrm's `drmModeFormatModifierBlobIterNext()` shifts an `int` over a
  64-bit mask, and `YUV420_10BIT` is format 43 of plane 33's 45. With one line changed there its
  list is the kernel's on all six planes.

## 2026-12-24 — a capture that never answers: not reproduced, no commit refused

6.18.71 `0+local`, a forced 1920x1080 screen, labwc to `0009`. The check that hung three times in
about ten starts earlier in the day is the 4K HEVC bands clip in Chromium, one capture once it is on
its plane.

- 6 starts of that check: right each time, no commit of labwc's refused, by a kprobe on
  `drm_mode_atomic_ioctl`.
- A capture every 50 ms while the video goes on and off its plane twice a second: 599 of 599
  answered with a window of ours, 2,171 of 2,171 in four Chromium starts, no ioctl of labwc's
  refused as busy.
- What stops the capture is unknown. A refused commit would (`patches/labwc/0010`), but none was
  seen here.

## 2026-12-24 — the standing screen: the pointer had no plane

A uprobe on wlroots' log function, with labwc `0010` running, beside Chromium plays and a session
start. Each frame given up said "Failed to scan-out cursor plane"; the kernel refused no commit.

| At (UTC) | Frames lost in a row | For    | Before it                                         |
| -------- | -------------------- | ------ | ------------------------------------------------- |
| 18:45:44 | 12                   | 0.23 s | a pause of 52 ms in the search                    |
| 18:52:41 | 54                   | 1.5 s  | one test of 32 ms, the search cut short           |
| 18:56:48 | 7                    | 0.16 s | one test of 23 ms, the search cut short           |
| 19:09:46 | 75                   | 1.8 s  | the search cut short                              |
| 19:11:21 | 13                   | 0.24 s | a whole search: "incompatible properties", zpos 3 |
| 19:16:28 | 1                    |        | the same                                          |

- libliftoff's search has 16 ms on our desktop. Cut short before the pointer, its answer was reused
  while the layers stayed alike. A search not held up took 2 to 3 ms.
- The other cause is ours: `patches/libliftoff/0014` ranked a page's buffer that no plane takes, so
  the pointer asked for a zpos of 3 where the planes take 0 to 2.
- Wrong turn: labwc's last ioctl before a freeze was a test that returned 0. That is a test passed,
  not refused.

## 2026-12-24 — step_wise against power_allocator in a 4K60 play

The bundle's 6.18.71 (image `4ecf248c…`), entered by `kexec_once.py`, both governors built, switched
at runtime on `cpu-thermal` alone. Load: `rates.py 5 hevc-2160p60.mp4 vp9-2160p60.mp4`, Chromium
full screen at 1920x1080, each turn from the zone at 60 °C or below.

- The shipped tree refuses `power_allocator`: writing it to `cpu-thermal`'s `policy` fails, the zone
  stays `step_wise`, and dmesg says `power_allocator: devfreq-1800000.gpu is not a power actor`,
  then `binding failed`. Panfrost has no energy model: the translator dropped the factory GPU's
  `arm,mali-simple-power-model`, whose `dynamic-coefficient` is 750.
- A probe tree, the installed one plus `dynamic-power-coefficient = <750>` on `gpu@1800000` (md5
  `a5c743eb…`), entered by `--tree=`: `energy_model` lists `1800000.gpu` at 341, 366, 390 and 406 mW
  from 504 to 600 MHz, and `power_allocator` binds both actors, its own gains `k_po` 102, `k_pu`
  204, `k_i` 20 (the factory's are 20, 40, 0).

| Turn                               | HEVC shown a second | VP9 shown a second | Hottest |
| ---------------------------------- | ------------------- | ------------------ | ------- |
| step_wise                          | 57.3                | 52.4               | 67 °C   |
| `power_allocator`                  | 57.5                | 52.5               | 67 °C   |
| step_wise                          | 57.9                | 52.9               | 69 °C   |
| `power_allocator`                  | 57.3                | 52.4               | 68 °C   |
| `power_allocator`, factory's gains | 57.3                | 52.7               | 69 °C   |

Medians of five plays; the GPU at 504 MHz throughout, every turn.

- No turn reaches the 70 °C trip, so step_wise never cools. `power_allocator`'s trace grants 1078
  mW, or at least 1055 with the factory's gains, against at most 802 asked: it cuts nothing either.
  The CPU's dips to 600 and 792 MHz come in every turn alike, its cooling state 0 at each start:
  ondemand's own choices, not cooling.
- So the default stays step_wise: `power_allocator` shows no more pictures at this load. The
  coefficient lands anyway, the vendor's own number translated, inert under step_wise.
- The translator: `gpu-power` looked for the GPU by the power model's parent name, `gpu@0x01800000`
  in the vendor's spelling, which no translated node has; it now takes the GPU's label. The trees
  are not regenerated whole: on today's generator they also take Armbian's and LibreELEC's
  device-tree changes, still being judged. The coefficient line is grafted where the generator puts
  it, and `board.dtb` compiled by `build-dtb.sh`'s own steps, which give the committed `board.dtb`
  back byte for byte from the committed `board.dts`.
- Back after the runs: the installed tree by `kexec_once.py`, the session restarted, nothing left in
  `/var/tmp`.
- Wrong turns. The first export regenerated nothing new: `git apply` in a folder not yet a
  repository applied nothing, silently, and the trees came out without the coefficient.

## 2026-12-24 — mpv's 10-bit 4K in AFBC: no frame dropped

6.18.71 `0+local`, a 1080p screen, three rounds by turns: as installed, and with labwc `0007` and
our own libdrm by mounts. Frames dropped once playing, of 600 at 4K60 and 300 at 4K30.

| Clip               | As installed, linear `P010` | With both, `YU10` in AFBC |
| ------------------ | --------------------------- | ------------------------- |
| HEVC 10 bits, 4K60 | 232, 307, 248               | 0, 0, 0                   |
| HEVC 10 bits, 4K30 | 0, 0, 0                     | 0, 0, 0                   |
| VP9 10 bits, 4K60  | 322, 316, 315               | 0, 0, 0                   |
| VP9 10 bits, 4K30  | 25, 99, 0                   | 0, 0, 0                   |
| VP9 8 bits, 4K60   | 0, 0, 0                     | 0, 0, 0 (AFBC in both)    |

- Going full screen cost 14 to 137 more in linear, 0 to 23 in AFBC.
- Chromium's 10-bit 4K60, one play each: HEVC 45.7 shown as installed and 46.3 with both, VP9 35.7
  and 44.7. It has had AFBC on its own.
- `display.py`'s `plane_layouts`: Debian's libdrm reads 23 of plane 33's 68 pairs wrong, ours none.

The standing screen, after `patches/libliftoff` `0014` and `0016` and `patches/wlroots/0015`: 20
HEVC 4K plays, 9 minutes, no frame given up and the pointer never without a plane; with labwc `0010`
alone 12 frames and 20 times.

## 2026-12-24 — YouTube at 4K60: the four cores are full

6.18.71 `0+local`, a 1080p screen, full screen by YouTube's own button, a 4K60 film in VP9 at 18.5
Mbit/s, played to 50 s. Chromium's hardware decoder throughout, but in the release's plays.

| Side, two plays each             | Stood still, s | Shown a second | Lines at the end |
| -------------------------------- | -------------- | -------------- | ---------------- |
| `TVB_VA_RESTARTS=0`              | 8.0, 11.1      | 17.7, 18.1     | 1440, 1440       |
| as committed in `b0992e12`       | 18.5, 19.9     | 20.1, 18.9     | 1440, 1080       |
| the same, `performance`          | 13.1, 13.0     | 22.4, 27.1     | 1080, 1440       |
| the same, no way back to AFBC    | 12.8, 10.8     | 21.4, 18.2     | 1080, 1080       |
| the same, 80 MB of stream buffer | 11.7, 26.1     | 12.3, 11.1     | 2160, 2160       |
| 80 MB, `performance`, patch 17   | 8.0, 11.7      | 14.8, 12.3     | 2160, 2160       |
| as released: software, by dav1d  | 60.0, 61.1     | 0, 0           | 2160, 2160       |

- The first four rows are worse than a user would see: the logger took 42 to 60 % of a core, and
  swap was off. The others had swap, and a logger of 16 to 19 %.
- As released means Debian's Chromium, labwc, wlroots and libliftoff, our Mesa `+tvb4` and no VA
  driver, by bind mounts, on this kernel.
- Without the 80 MB, three appends are refused at 31 to 33 MB in every play, and YouTube goes on at
  fewer lines. With them none is refused; 599 MB or more stayed available.

CPU in % of one core, beside a play at 2160 lines with 80 MB and patch 17; the last column is a page
of our own that feeds a 4K60 VP9 clip by MSE:

| Process         | 4K60, full screen | 4K60, window | 4K30, full screen | Our page                |
| --------------- | ----------------- | ------------ | ----------------- | ----------------------- |
| all of 400      | 395               | 363          | 378               | 313                     |
| page            | 184               | 134          | 173               | 90                      |
| its workers     | 72                | 41           | 58                | 0                       |
| its main thread | 45                | 56           | 63                | 19                      |
| GPU process     | 77                | 64           | 64                | 107                     |
| browser process | 19                | 43           | 47                | 76                      |
| labwc           | 7                 | 7            | 12                | 22                      |
| shown a second  | 12.6              | 4.3          | 15.2              | not counted, 60 decoded |

- By `perf`, with Debian's debug symbols: garbage collection is 13, 9 and 11 % of all busy time
  beside YouTube, 0 on our page. The VA driver is 0.2 to 0.8 %, the kernel 30 to 37 %, mostly thread
  switches.
- By `--js-flags=--trace-gc`: 14 full collections in 78 s, each in V8's memory-saving mode, asked
  for by the old space's limit, each freeing 1.8 MB of 55. Marking was on for 48 % of the time, the
  main thread stopped for 9 %, once for 0.86 s. This play and the 4K30 one of the table ran with
  ambient mode off, which YouTube had kept from an earlier play; the two at 4K60 had it on.
- Not measured: the glow's cost in a window. With ambient mode turned off in the player's menu one
  play never moved, in the other Chromium stopped answering.
- `perf`'s idle share says nothing of the load: it counts cycles, and an idle core has none.

## 2026-12-25 — 4K60 in a page: the linear picture

6.18.71 `0+local` by kexec, the tree of `19c85f08`, a 1080p60 screen. HEVC 4K60 in Chromium by
`browser.py`, pictures shown a second from a file and by MSE, `sun8i_mixer.afbc_shrink_margin` as
shipped and lifted, by turns:

| Margin | Page       | Clock      | Full width | Underruns in the page |
| ------ | ---------- | ---------- | ---------- | --------------------- |
| 98     | 12.9, 13.0 | 0.76, 0.78 | 47.0, 56.6 | 0                     |
| 120    | 42.1, 48.7 | 1.00, 1.00 | 46.7, 55.9 | 1805                  |
| 120    | 41.4, 46.9 | 1.00, 1.00 | 47.5, 55.3 | 1791                  |
| 98     | 12.2, 11.9 | 0.78, 0.73 | 46.7, 52.9 | 0                     |

- At 98 the plane has linear NV12, 3840x2160 onto 1267x713; at 120 AFBC, 113 % of a line's time at
  the engine's 696 MHz.
- YouTube at 2160 in a window, the same turns: 4.6, 10.7, 8.4 and 4.0 shown a second, about 4300
  underruns a play when lifted.
- `cat /sys/kernel/debug/dri/0/crtc-0/underruns` counts them.

Decoding alone, FFmpeg through the VA driver to a null sink, pictures a second, two runs each:

| 4K60 clip    | AFBC, screen idle | Linear, idle | AFBC, linear 4K on a plane | Linear, the same |
| ------------ | ----------------- | ------------ | -------------------------- | ---------------- |
| HEVC         | 72, 77            | 62, 62       | 67, 67                     | 52, 52           |
| VP9          | 79, 79            | 55, 56       | 69, 70                     | 47, 47           |
| HEVC 10 bits | 72, 72            | 50, 50       | refused                    | refused          |
| VP9 10 bits  | 73, 72            | 41, 40       | 64, 63                     | 35, 35           |

- Refused: beside the paused HEVC video every 10-bit HEVC job failed with
  `failed to configure engine job: -22`, and FFmpeg counted the pictures all the same.
- Read on the box: `pll-ve` 624 MHz, `mbus` 400, `dram` 1200, `de` 696.
- YouTube's stops at 13.2 s are no gap in its stream: the next video append, 22.8 MB in one piece,
  comes 15 to 51 s after the one before.

## 2026-12-25 — the desktop stack's verdict

The bundle of `4a36d1ae`, its FFmpeg from `f298e50a`, on the same kernel and tree.

| Check                                     | Before             | With the bundle |
| ----------------------------------------- | ------------------ | --------------- |
| `desktop.py`                              | 71 pass, 5 fail    | 74 pass, 4 fail |
| `browser.py`, its 90 shared cases         | 11 pass, 12 frozen | 26 pass, none   |
| `browser.py`, 20 new 10-bit cases         | -                  | none passes     |
| 4K60 shown a second, HEVC and VP9         | 56.4, 51.6         | 57.4, 52.6      |
| the same in 10 bits                       | 56.1, 50.5         | 56.5, 49.9      |
| the longest GPU job beside YouTube's glow | 1088 ms            | 26 ms           |

- All 64 failures the 90 cases still have were there before; every one is a rate short of the
  clip's.
- 30 minutes of YouTube with its glow, then 4 hours up: no GPU timeout.

## 2026-12-25 — Cedrus: streams that spoil each other

6.18.71 `0+local`, Cedrus as a trial module in the built-in one's place.

- Found by the bare decode loop: beside a paused video every 10-bit HEVC picture was refused,
  `failed to configure engine job: -22`. The 10 bits were not it: VP9 had decoded just before.
  Beside a held VP9 stream every HEVC one is refused, 67 pictures of 67.
- VP9 runs on the H.265 engine. Its enable bit, bit 31 of `0x504`, stays set, and the byte H.265
  reads back before it writes that register reads as zero.
- Wrong turn: clearing that bit alone. It was tested with AFBC out and passed; to NV12 every 8-bit
  HEVC picture then timed out. `0844` resets the whole engine instead, as after the encoder.
- That missed HEVC right after a VP9 stream had closed: VP9's cleanup wrote `VE_MODE_DEC_DISABLED`,
  which hid that VP9 ran last. The same write switched the engine off under other streams: HEVC
  beside 77 VP9 streams opening and closing had 287 pictures of 300 wrong, 0 beside 78 without it
  (`0843`).
- `video.py`'s new `beside` suite then found 8-bit HEVC and VP9 wrong beside 10-bit HEVC: the 10-bit
  output settings, `0x584` and `0x58c`, were never cleared (`0845`).
- The suite: 24 of 24 with the three. The shipped driver fails 8, the ones above, and so does the
  released 6.18.70: the faults are old.
- What the reset costs, 4K60 in AFBC, three rounds: HEVC and VP9 side by side 80.8 to 81.0 pictures
  a second together, two of either kind 78.3 and 81.7. 200 streams opened and closed beside a long
  one: 10,200 pictures, no kernel line.

`0842`'s kernel through U-Boot 2026.10, with the tree of `19c85f08`: on the network within 50 s, the
menu restored by `boot_once.py`'s hook, no error line but `cma=`'s.

Half size, the reference kept in AFBC, by a trial module: 4K60 decoded a second, screen idle, two
runs each, full linear and half: HEVC 63, 62 and 74, 74; VP9 55, 55 and 75, 75; HEVC 10 bits 50, 50
and 67, 67; VP9 10 bits 40, 41 and 65, 65. `docs/video-support.md` says VP9 cannot be shrunk: the
driver never asked.

Its quality: the decoder's half against FFmpeg's decode shrunk by area, 30 pictures: HEVC 63.3 dB,
VP9 64.3, HEVC 10 bits 74.8, VP9 10 bits 75.8. On the screen at 1265x712, luma by the writeback
against the 4K still shrunk exactly:

| Still            | Full linear, as today | Half size            |
| ---------------- | --------------------- | -------------------- |
| text and texture | 27.4 dB, 95 % detail  | 30.4 dB, 96 % detail |
| fine rings       | 19.8 dB, 73 % detail  | 22.5 dB, 76 % detail |

The finest rings keep about 58 % of their contrast in half size; as today they keep it, with false
patterns. Beside a linear 4K picture on a plane half size decodes at 64, 65, 58 and 56 a second,
full linear at 53, 47, 42 and 35.

Half size into the corner: a trial module sets the engine's scale bits alone, with the addresses and
the pitch of the full 3840x2160 picture. The picture lands in the buffer's top left quarter, luma
and chroma each where a full-size NV12 or P010 has them. 4K60 decoded a second, full and corner, and
the corner against the exact half: HEVC 62, 69 and 77, 79, 63.3 dB; VP9 60, 61 and 79, 79, 64.4 dB;
HEVC 10 bits 55, 55 and 72, 71, 74.9 dB; VP9 10 bits 45, 45 and 68, 68, 75.9 dB.

A coloured picture passing by, six of its frames on the screen at 1265x712 against the exact shrink:
luma 26.0 dB full linear and 26.9 half size, Cb 35.8 and 38.9, Cr 35.4 and 39.4.

A 3840x2160 screen at 60 Hz, by `edid-qemu-3840x2160.bin`, Chromium's 4K60 shown a second, from a
file and by MSE:

| Clip | Full width | Page     |
| ---- | ---------- | -------- |
| HEVC | 5.8, 5.3   | 6.3, 6.8 |
| VP9  | 9.3, 8.0   | 3.9, 3.6 |

- Full width the video is in AFBC at 1:1; in the page linear NV12, about 60 underruns a second. A
  line lasts half as long as at 1080p60, so the display shrinks AFBC 1.3 times at most and the page
  needs 1.5.
- `desktop.py`'s decoder rate for HEVC 4K60 with the 4K desktop idle: 39 a second, 64 on the 1080p
  screen.

## 2026-12-25 — a 4K screen: the memory's budget

6.18.71 `0+local`, 3840x2160 at 60 Hz by a synthetic EDID; `mbus` 400 MHz, `dram` 1200, `pll-ve`
624, `de` 696, as stock. The bare decoder to AFBC, pictures a second, each side's one plane set by
`modetest`, no session running:

| On the display                          | HEVC | VP9 | HEVC 10 bits | VP9 10 bits |
| --------------------------------------- | ---- | --- | ------------ | ----------- |
| 64x64                                   | 83   | 84  | 80           | 80          |
| 3840x2160 XR24, the desktop's           | 52   | 55  | 48           | 51          |
| 1920x1080 XR24, scaled up to the screen | 76   | 77  | 72           | 73          |
| 3840x2160 NV12                          | 64   | 66  | 59           | 60          |
| 64x64, at 30 Hz                         | 82   | 84  | 80           | 80          |
| 3840x2160 XR24, at 30 Hz                | 72   | 73  | 67           | 68          |

- mpv full screen, each clip twice from 2 s of film: 0 of about 470 dropped, labwc having taken the
  desktop's plane off. In a window, HEVC 303 of 477 dropped, VP9 278 of 453.
- Wrong turn: that mpv could not keep it either, concluded from the decoder's rate beside the
  desktop.
- Chromium, the video as wide as the screen: 13.6 to 21.6 shown a second with the desktop's
  3840x2160 plane above it, 52.5 to 58.9 with a throwaway labwc that leaves it off, by turns in one
  play, all four formats. `chromium-gles2` was not the release's build.
- Chromium's Wayland requests: its page lies above the video, drawn once and not again. It takes the
  page off by itself 2.7 to 4.2 s after the start: 4K60 at 1920x1080 and at 3840x2160 30 Hz, 1080p60
  and 4K30 at 3840x2160 60 Hz. With 4K60 at 3840x2160 60 Hz it never did, in 31 s of VP9 and 17 s of
  HEVC. Why is unknown.
- Without the pointer's condition of `patches/labwc/0006` the desktop's plane stays while the page
  lies above. Once the page is gone, at 1920x1080, it stayed too, the pointer showing; not tried
  without it.
- Stock's tree gives its interface a 1280x720 buffer (`fb0_width`) and names the bus controller,
  `mbus0`. Allwinner's `sunxi_mbus.c` sets nothing at start, and `cedar_ve.c`'s priority for port 26
  is commented out (BSP 5.4).

## 2026-12-25 — the next release's regression, and the eMMC untrimmed

- 6.18.71 of `c0fe92d1` with main's tree, `default`, by `regression.py`: 1081 checks in 63 min, 26
  failed, 27 untested, none new against 6.18.69 of 2026-12-19; `cpu.load.cooling` and the bench of
  `cts(cbc(aes))` pass now. 7.3.11 of `4ede1c27`, `short`: none new but the audio step, cut off by
  the suite's 120 s where this box needs 131, since raised.
- Wi-Fi 207 to 224 Mbit/s, 164 to 167 then; the slowest CPU clock under load 1344 MHz, 1008 then.
- The eMMC's writes read 10.8 MB/s and 3.5 at random, 32.2 and 12.1 then. Not the kernel but flash
  not trimmed since Monday, after gigabytes of packages and clips; the regression's own `fio` job:

  | Kernel, in this order       | Sequential, MB/s | Random, MB/s |
  | --------------------------- | ---------------- | ------------ |
  | released 6.18.70, as it was | 6.9              | 4.1          |
  | the same, 3.8 GiB trimmed   | 48.3, 39.1       | 16.3, 11.0   |
  | 6.18.71 of this release     | 31.3, 22.2       | 12.3, 10.1   |
  | released 6.18.70 again      | 31.8, 29.7       | 10.7, 9.8    |
  | the same, trimmed again     | 47.4             | 15.9         |

- Nine decode sizes read 11 to 82 % slower than on 2026-12-19. Three times each on both kernels, and
  HEVC, VP9 and H.263 with the released FFmpeg too, they are alike: HEVC 1080p 268 to 278 a second,
  332 then. So nothing in this release; what differed then is unknown.

## 2026-12-25 — 4K HEVC lines on a 2256x1504 screen: the check was off, not the picture

6.18.71 `0+local` (`vmlinuz` c2eea339), labwc 991e95a7, Chromium e4bf2931. `desktop.py`'s
`picture.lines.2160p` read the borders 2.0 and 1.4 film lines low in mpv, 0.3 and 4.8 in Chromium's
page.

- The plane is right: `src-pos` 3840x2160 from line 4, where the decoder's picture begins,
  `crtc-pos` 2256x1269.
- The writeback captures this screen in 1616x1080: a captured row is 2.4 film lines, a row of colour
  4.7. The check looked for pure red and blue.
- A still drawn by the GPU, no video plane on, has its borders on the same rows, 136 and 1368.
- The same Chromium page two rows lower: 3.7 and 3.1 by that check, 0.5 and 0.5 by luma.

The check now reads the borders by luma, between the rows. Film lines low, top and bottom border:

| Picture                            | 2256x1504   | 1920x1080   |
| ---------------------------------- | ----------- | ----------- |
| 2160p in AFBC, mpv and Chromium    | 1.0 and 0.8 | 0.4 and 0.4 |
| 1080p, mpv and Chromium            | 0.2 and 0.3 | 0.0 and 0.2 |
| 2160p, its bands drawn 4 lines low | 4.5 and 4.8 | 4.4 and 4.4 |

On 1920x1080, captured row by row, 35 black and white borders over the height sit 0.44 lines low
full screen, AFBC and software alike, and 0.56 in AFBC at 1600x900: a quarter of a screen row, no
drift.

## 2026-12-25 — 4K60 on a 4K screen: what keeps the desktop's plane on in Chromium

6.18.71 `0+local`, labwc 991e95a7, Chromium e4bf2931, 3840x2160 at 60 Hz by a synthetic EDID, a page
with the video alone, as wide as the screen. HEVC 4K60, shown a second from the third second of play
on:

| The page's style                          | Shown    | Planes                  |
| ----------------------------------------- | -------- | ----------------------- |
| as it is                                  | 5 to 21  | video, desktop, pointer |
| `video::-webkit-media-controls` not shown | 4 to 24  | video, desktop, pointer |
| `cursor: none`                            | 5 to 20  | video, desktop          |
| both                                      | 51 to 60 | video                   |

- Chromium's trace (`viz.quads`, layer snapshots) names the layer over the video: its own controls'
  `DIV class='phase-pre-ready state-no-source'`, transparent, the video's size, though the element
  has no `controls`. While it is drawn Chromium cannot hand out the video alone.
- With 1080p60 the layer went 2.6 s after the video's first picture, with 4K60 it never did in 14 s.
  What takes it away is not known; the 4K60 video stood at `readyState` 2, waiting for pictures,
  most of the time.
- Taking the pointer's condition out of `patches/labwc/0006` alone did nothing earlier because this
  layer was still there.

## 2026-12-25 — something new over a film alone on a 4K screen

6.18.71 `0+local`, 3840x2160 at 60 Hz by a synthetic EDID, a grey 4K60 HEVC film full screen in mpv,
the only plane on. Hidden: from the client's first buffer until the display's state shows a
whole-screen plane over the film's. labwc 991e95a7, 50 trials each:

| New thing                   | Hidden, median | Worst  | Film put above it |
| --------------------------- | -------------- | ------ | ----------------- |
| notification, layer overlay | 13 ms          | 50 ms  | 0                 |
| window                      | 13 ms          | 212 ms | 1                 |
| mpv's volume display        | 224 ms         | 461 ms | 1                 |

- The film above: libliftoff's search has 16 ms (`WLR_DRM_LIBLIFTOFF_TIMEOUT_MS`), one test commit
  took 12, "Deadline exceeded" left the film without a plane, and labwc's `take_refusal` put it over
  the output. Seen in labwc's debug log with a labwc under test that takes the desktop's plane off
  more often.
- The volume display: the longest gap between labwc's atomic commits in the second after it, 12
  trials: 226 ms median, 318 worst; Debian's labwc 0.8.3 with its own wlroots and libliftoff 665
  and 986. labwc's CPU time in that second: 320 to 730 ms.
- Wrong turn: the display's state cannot judge Debian's labwc, which puts no film on a plane and so
  always reads as seen.
- The layer Chromium keeps over a video (the entry "what keeps the desktop's plane on") is its cast
  button, 48x48 at (8, 8), not an empty layer: `hide_media_controls_timer_`, 2.5 s, starts anew at
  each `playing`.
- The proof of the cause, a window over the film, `WLR_DRM_LIBLIFTOFF_TIMEOUT_MS=1`: the film above
  it in 58 of 60. With wlroots under test that lets only the search at the desktop's return run to
  its end: 8 of 60, so later searches are cut short too.
- That search's length with all four cores busy: test commits 1.8 ms median, 22 worst, real ones 1.2
  and 9.7, 162 each.

## 2026-12-25 — a page's drawn part alone over a film, and libliftoff's way back

6.18.71 `0+local`, 3840x2160 at 60 Hz by a synthetic EDID, a 4K60 film. The design, what is missing
and the files: `docs/todo/desktop.md`, appendix "A film under a page on a 4K screen".

- Three planes, 33 (also NV12), 42 and 47, take any cut-out of a screen-sized AR24 or AB24 buffer,
  by test commits from 1x1 up; the M2 Plus's three, too. The M20's one refuses anything smaller than
  the screen.
- The bare decoder beside a plane, HEVC and VP9 a second: a 64x64 buffer 83.2 and 84.1, the whole
  page 51.0 and 55.6, two boxes on two planes 83.3 and 84.0, the lower half 67.1 and 68.8.
- Where a page is drawn, found on the G31: 48 ms the whole page, 69 beside a 4K60 decode, 3.1 for
  128 lines. `glReadPixels` waits 30 to 60 ms on Panfrost; a linear target read by the CPU 4 to 10.
- The prototype without libliftoff's repair: 11 of 808 captures without the page's things. A test
  before each commit: 1 of 1247. With the repair: 0 of 865 at a deadline of 1 ms, 0 of 1844 at 16.
- Wrong turns, for the film put above a new thing: labwc trying again; wlroots' search at the
  composition's return without a deadline, 8 of 60 at 1 ms; wlroots searching again to the end where
  a layer lost its plane, 51 of 60, as the reuse check answers first.
- libliftoff's repair at 1 ms: 0 of 203. At 16 ms: mpv with busy cores 0 of 80. Chromium's bar,
  trials counted and film above it: idle 49 and 2, 38 and 0, 38 and 0, 39 and 2, 39 and 0; busy 29
  and 0.
- The last three runs, and an mpv run ended early, traced each search: every layer had a plane in
  all 1218, so the two of 39 are not a search cut short, as was thought before. In the busy run one
  bar was not seen for 1.5 s.
- The searches' length, median and worst: Chromium idle 3.6 and 60, then 3.4 and 65; busy 2.0 and
  89; mpv busy, 415 searches before the run was ended, 0.8 and 15.

## 2026-12-25 — the page's drawn part alone, finished; Chromium's bar was never under its film

A build under test, not in: labwc 05a146b2, libliftoff with a repair of its search, both in the
patch set that `docs/todo/desktop.md` names; the bundle is labwc 991e95a7 with its own libliftoff.
Both with tvb-va-driver f1efc7d6, otherwise as above. Shown a second in Chromium at 3840x2160,
median from the sixth second of a play of about 30 on, bundle and build:

| Page over the film              | 4K60 film            | 1080p60 film         |
| ------------------------------- | -------------------- | -------------------- |
| a still mark of 40x40           | 15, 57               | 33, 59               |
| a bar every 5 s                 | 36, 55               | 37, 59               |
| a clock with seconds, two plays | 11 and 14, 13 and 14 | 29 and 35, 33 and 33 |
| a glow, 15 changes a second     | 6, 7                 | 15, 15               |
| YouTube's watermark, 720 lines  |                      | 26, 52               |

- On a 1920x1080 screen nothing changes: a mark and a bar over 4K60 52 and 52, 51 and 52.
- Captures at changes that lacked the page's things: 0 of 707 with a deadline of 1 ms, 0 of 1193 and
  0 of 930 at 16.
- `desktop.py` whole on the 1920x1080 screen, build and bundle by turns: 75 pass on both. Both fail
  the ten-bit greys, the rotated depth change, H.264 4K30 (120 and 118 of 300 dropped) and swayidle,
  which the screen's script had ended; the bundle once `4k.half-opaque`, too.
- **Corrects the entry before:** the film above Chromium's bar, 4 of 232, was the test's. Its page
  hid the bar after 1.5 s, as the test stopped watching, and the film then rightly returned on top:
  in three traced runs it was under the bar at all 127 showings, and above it only as the bar went.
  Two of the four are traced to that; the others are of an untraced run by the same script.
- The one bar "not seen for 1.5 s" was most likely the test's as well: it read its log, up to 40 MB,
  within that time and took no samples, and took any buffer of the page for the bar. With the page
  telling when it shows the bar: 0 behind and none lost, 50 of 50 idle, 40 of 40 busy, 32 of 40 with
  the bundle's labwc on the repair. On the screen at most 528, 298 and 318 ms after the page's next
  buffer, 127, 192 and 142 in the median. The bundle whole: 1 of 30 counted, no word on it.
- A clock with seconds first lost pictures to the look, 31 a second for the bundle's 35 of a 1080p60
  film; since then a page that changes soon after a look waits longer for the next.
- Wrong turn: the first rates in linear pictures, as an old copy of `session_check.py` gave Chromium
  no `LABWC_PID`, by which `tvb-va-driver` now knows our labwc.

## 2026-12-25 — YouTube on the next release's packages

6.18.71 `0+local` by kexec, the bundle (Chromium e4bf2931, labwc 991e95a7) with `tvb-va-driver` of
`c74c77da`, 1920x1080 by EDID. Big Buck Bunny in 4K60, a new profile each round, `VaapiVideoDecoder`
in every play. `youtube.py`, which waits for 10 s of buffer and measures 15 s, four rounds, shown a
second of 60:

| Asked | In a window            | Full screen           | YouTube played                           |
| ----- | ---------------------- | --------------------- | ---------------------------------------- |
| 1080  | 20.5, 22.4, 23.6, 21.9 | 33.4, -, 36.8, 36.0   | 1080p60                                  |
| 2160  | 33.3, 40.4, 22.3, 22.6 | 41.8, 37.5, 8.5, 40.5 | 720p60 or 1080p60; the 8.5 in 2160 lines |

- The clock keeps 1.00 and all 60 are decoded but in the 8.5, at 0.46 with an empty buffer. The CPU
  is 82 to 97 % busy. The missing one: YouTube ended the play.
- 1080p60 full screen was 34.1 and 33.9 with `chromium-gles2` 15 (2026-12-23): no gain by 16 to 19
  or labwc `0012`.
- From the play's start, full screen, 2160 asked, about 60 s each, five plays: it stands still for
  12.9, 16.4, 13.7, 28.2 and 13.1 s, shows 30.3, 29.8, 27.4, 23.3 and 27.0 a second, and YouTube
  goes from 2160 lines to 1080 in each, once then to 1440. On 2026-12-24: 8.0 to 19.9 s and 17.7 to
  27.1, by another script.
- The kernel's log: no GPU timeout; once the notice that Panfrost's shrinker freed memory.
