# H96 Max M2 Plus worklog

## 2026-11-05 — First contact

- Owner supplied the purchase URL, listing title, specifications and both PCB photos.
- Listing advertises RK3528, Android 14, Wi-Fi 6 and Bluetooth 5.4; hardware confirmation pending.
- PCB reads `M2_P_ZX_20250328`; SoC covered by heatsink.
- Owner accepted board ID `h96max-m2-plus` and has an OTG cable.
- No board writes performed; stock backup pending.
- Owner confirmed the date suffix is part of the PCB name: `BOARD_PCB=M2_P_ZX_20250328`.

## 2026-11-05 — Listing access

- Web tool could not open the AliExpress listing; item-number search returned no results.
- Owner supplied the title and specification image instead.

## 2026-11-05 — USB access and stock extraction

- With DC disconnected, holding the PCB button while attaching USB-A OTG entered factory Loader.
- `rkdeveloptool ld`: `2207:350c`, Loader. `rci`: `38 32 35 33`, RK3528.
- `rfi`: 61,079,552 sectors; expected image size 31,272,730,624 bytes.
- Sandboxed rkdeveloptool saw no device; host I/O Registry showed the Rockchip download gadget. USB
  access outside the sandbox enumerated it successfully.
- Two `rl 64 4096` reads each returned 2,097,152 bytes, byte-identical. SHA-256:
  `5ef455a92bc425d4fb5ac9f296927f9526f6f0306e3718c4298d22cc387f5d4d`.
- IDB header `RKNS`; DDR entry sector 4, 120 sectors. DDR banner: `ddr-v1.11 4bit PCB-56f70fd2ad`.
- `./build.sh loader h96max-m2-plus` packed the board's own DDR init.
- `rd 3` entered Maskrom; `db boards/h96max-m2-plus/maskrom_loader.bin` succeeded.
- Recovery-loader boot-block read matched both factory reads, including byte count.
- Full `rl 0 61079552` started with a 2400-second cap; log:
  `build/logs/h96max-m2-plus/stock-backup.log`. No eMMC writes performed.
- GPT, kernel and U-Boot trees extracted from completed host-image ranges during backup.
- Android logical partition geometry, metadata header and table checksums passed; vendor and
  vendor_dlkm extracted from their linear extents.
- `e2cp` extracted `vendor:/etc/firmware/SWT6621S_NV_SDIO.bin`; 220 bytes, matching the packaged
  `SWT6621S_NV_SDIO_STANDALONE_FDD.bin` exactly. Both SHA-256:
  `8a3875ca90672ae87a28c5a629a218a98cbf3377a09757525601e3fb279b1693`.
- Packaged shared NV differs: SHA-256
  `13e120659acd80066ea71db418cf8518e47086fa4c08cde2b28e63d41672f6ae`.
- IRAM, DRAM and combined radio firmware also match the packaged SWT6621S files exactly.
- Static build properties: `H96_Max_M2PLUS`, `RZX.V01.20251231.1026`, Android 14 `userdebug`.
- Embedded kernel banner and IKCONFIG: 6.1.118 build 315, ARMv7. U-Boot banner: 2017.09 build s401.

## 2026-11-05 — Artifacts prepared

- `./build.sh board-dtb h96max-m2-plus`: 302 cells named, none unnamed.
- `./build.sh uboot-dtb h96max-m2-plus`: 45 cells named, none unnamed.
- U-Boot factory tree differs from H96 Max 3518 only in `fixed-emmc-driver-type`: 4, retained.
- `./build.sh uboot h96max-m2-plus`: v2026.10, 734,208-byte FIT; host artifact only.
- U-Boot build retained factory-tree warnings about raw references, interrupts and SPI numbering;
  log: `build/logs/h96max-m2-plus/uboot-build.log`.
- `./build.sh board h96max-m2-plus`: board package built; log:
  `build/logs/h96max-m2-plus/board-build.log`.
- Image build started; log: `build/logs/h96max-m2-plus/image-build.log`.
- No TVBian boot attempted; prepared tree changes remain unverified on this board.

## 2026-11-05 — Backup complete and boot route corrected

- Full stock read exited 0; image size exactly 31,272,730,624 bytes.
- Independent reads of the boot block, super header and final 33 sectors match the image.
- Primary GPT points to the final sector's valid backup GPT header. Verification summary:
  `build/logs/h96max-m2-plus/backup-verification.txt`.
- Test image built: `tvbian-h96max-m2-plus-trixie-2026-11-06.img.xz`.
- Image root extracted and checked against the board's tree and full PCB name; extlinux selects
  kernel 6.1.172 and `/usr/lib/tvb/board.dtb`. Installed radio NV matches the stock dump.
- Separate private bring-up image prepared with the owner's public key and password age cleared;
  filesystem check passed. No credentials added to repo payloads.
- Owner wrote 1,074,807,808 bytes to the selected SD card; no card readback performed here.
- Owner checked the box: no SD slot. SD route abandoned before any box write.
- No reboot or eMMC write performed; USB-console investigation changed no U-Boot source or config.

## 2026-11-05 — Direct eMMC risk assessment

- `diff -u boards/h96max-3518/factory_uboot.dts boards/h96max-m2-plus/factory_uboot.dts`: only
  factory `fixed-emmc-driver-type`, 1 versus 4.
- Equivalent comparison of prepared `uboot.dts`: only model/comment and that retained driver type.
- Same `uboot/rk3528.conf`: U-Boot v2026.10, vendor-storage patch, BL31 v1.21, ADC enabled.
- Factory DDR-init and SPL remain in protected sectors; no replacement DDR tuning proposed.
- Existing family board reports record eMMC boots and button-to-Maskrom recovery, but this board has
  not booted the prepared FIT or tested that button path under it.
- Main unresolved risk: a failure before U-Boot can read the recovery button leaves no tested
  cable-only recovery route. A second U-Boot copy does not rescue a valid FIT that hangs after
  handoff. Serial or a hardware Maskrom entry may then be needed.

## 2026-11-05 — eMMC commands prepared

- Owner has serial available and chose a direct eMMC attempt; requested commands to run by hand.
- Prepared `backup/h96max-m2-plus-bringup-preserved.img`, 1,074,807,808 bytes, from the private
  bring-up image with every `preserve-sectors.rk35xx` range restored from this unit's stock image.
- All protected ranges compared byte-for-byte; U-Boot FIT also matched its build artifact.
- Image SHA-256: `7474ac7dee5e7af47bd7ff10c5251822d6526f6cca317412c83582ba52cb471d`.
- Current OTG session: Maskrom with usbplug resident; flash query still succeeds, 61,079,552
  sectors.
- Commands supplied for write, complete image-sized readback, comparison and reboot only after
  success. No flash command run by the agent.

## 2026-11-05 — First TVBian runtime checks

- Owner supplied SSH access after direct eMMC installation; both Ethernet and Wi-Fi connected.
- Full image-sized flash readback matches the preserved bring-up image with `cmp`.
- Running `6.1.172-tvb-rk35xx`; installed board identity and DTB hash match the repo artifacts.
- Boot evidence: `build/logs/h96max-m2-plus/first-live-system.log`; no failed systemd services.
- `stress-ng --vm 1 --vm-bytes 2800M --vm-keep --verify --timeout 60s --metrics-brief`: exit 0; log:
  `build/logs/h96max-m2-plus/ram-stress.log`.
- Bounded Bluetooth discovery found LE and BR/EDR devices; controller reports no RX/TX errors.
- Initial `iperf3` tests used `plex`, explicitly bound to each interface. These overlapped RAM
  verification and Bluetooth discovery; not the quiet three-run median required for comparison.
- Network evidence: `build/logs/h96max-m2-plus/network-baseline.log`.
- One watched warm reboot returned both interfaces and all three addresses unchanged; log:
  `build/logs/h96max-m2-plus/warm-boot-01.log`.
- Stock vendor-storage copies decoded from the backup: newest valid copy version 5, Ethernet matches
  LAN_MAC. No Wi-Fi or Bluetooth address item in that copy; their chip source not verified.
- Wi-Fi's vendor-address lookup failure is not proof of a missing Ethernet address. The radio
  remains usable; station-info length warnings and TXBA renegotiation remain findings.
- eMMC partition verification passes after first-boot growth; initial GPT warnings preceded it.
- Watchdog clock readback is 24 MHz; systemd grants the 89-second hardware step.
- Owner requested saved scripts fed to `ssh 'sh -s'`; scripts kept under
  `build/logs/h96max-m2-plus/scripts/`.
- Changing Codex configuration did not alter the running session's restricted network sandbox.
- Watchdog test: released PID 1's device over D-Bus, opened `/dev/watchdog0`, requested 600 then 10
  seconds; ioctl returned 600 then 11, final GETTIMEOUT 11. Pinged once and stopped.
- Board returned with a new boot ID, both networks and unchanged addresses; exact reset latency was
  not captured. Above-hardware timeout accepted by the watchdog core, not clamped at ioctl.
- Saved reset script: `build/logs/h96max-m2-plus/scripts/watchdog.sh`; further timing verification
  remains before closing the watchdog reset check.
- Forced `echo c > /proc/sysrq-trigger`: board returned on both networks; archived `dmesg-ramoops-0`
  contains `Kernel panic - not syncing: sysrq triggered crash`. Evidence:
  `build/logs/h96max-m2-plus/panic-recovery.log`.
- Five-minute `stress-ng --cpu 4 --verify` started, temperature, policy clocks and cooling states
  sampled every five seconds; saved script `build/logs/h96max-m2-plus/scripts/cpu-thermal.sh`.
- Five-minute four-core CPU verify completed with exit 0; policy stayed at the highest factory OPP,
  all cooling states zero. Complete log: `build/logs/h96max-m2-plus/cpu-thermal-complete.log`. No
  new MMC or IOMMU fault observed.
- Live inventory reports HDMI disconnected, three ALSA cards, MPP/RGA/DRM/CEC nodes and input
  symlinks. Media userspace tools are not installed. Display connection requested while the
  remaining unattended system checks continue.
- Warm-cycle preflight initially stopped before any reboot: `ping` missing. Installed `iputils-ping`
  as a test utility. A second preflight rejected `IOMMU binding ... default mapping` because its
  fault regex matched `default`; narrowed the regex before proceeding. Neither failure indicates a
  board fault.

## 2026-11-05 — Session restart and intermittent Wi-Fi probes

- Server restart interrupted the host runner after four recorded warm boots. Current boot ID matches
  the fourth log; no runner remained. Closed one orphaned SSH client by its exact PID.
- Resume preflight failed Wi-Fi-bound gateway pings: one probe, then all three probes in a separate
  diagnostic. Ethernet passed; Wi-Fi stayed associated; no disconnect in the network journal.
- A later ICMP packet trace received all three replies through `wlan0`, without reassociation or
  configuration changes. Reverse-path filtering is zero on both interfaces. Cause unverified.
- Evidence: `build/logs/h96max-m2-plus/network-ping-failure.log` and
  `build/logs/h96max-m2-plus/network-icmp-trace.log`.
- Kept the failure; changed subsequent health probes from one packet to three. No driver, firmware,
  tree, routing or sysctl change made.
- Dual-interface capture explains the failed probes: ICMP requests left `wlan0`, while replies to
  its IPv4 address arrived on `eth0`. The interface-bound ping discarded them.
- Temporary `arp_ignore=1`, `arp_announce=2` and a Wi-Fi neighbour refresh passed two rounds on both
  interfaces; original sysctls restored on exit. Warm-cycle checks use the same temporary isolation.
  Evidence: `build/logs/h96max-m2-plus/network-dual-interface-trace.log` and
  `build/logs/h96max-m2-plus/network-arp-isolation.log`. No production network policy changed.
- Owner supplied the product and store URLs; updated `BOARD_HOME`, `BOARD_STORE` and board identity
  links. Earlier listing screenshots remain factory evidence.
- `./build.sh board h96max-m2-plus` rebuilt successfully after the URL update; board configuration
  passes `bash -n`.
- Existing host FFmpeg CLI checked: 9.0.2, but built without Rockchip MPP. Not copied or used for
  codec claims; Rockchip-capable CLI still required. No Debian FFmpeg installed; nothing built on
  the box.
- Warm-cycle runner recorded successful boots through cycle nine. Before the tenth, Wi-Fi-bound
  gateway pings again lost all replies despite temporary ARP isolation; Ethernet passed. No tenth
  reboot triggered. Logs: `build/logs/h96max-m2-plus/warm-boot-01.log` through
  `build/logs/h96max-m2-plus/warm-boot-09.log`.
- Stopped the reset loop under the procedure's repeated-failure rule. The earlier trace proves one
  reply-path failure; the latest failure was not captured and is not assigned to the radio.
- Storage stress, protected-range runtime hashes and quiet network medians were prepared but not
  run. Full system validation, the next kernel and physical checks remain open.
- Final readback: same ninth boot, kernel `6.1.172-tvb-rk35xx`, both interfaces addressed, no failed
  services, original ARP sysctls both zero. HDMI remains disconnected. Evidence:
  `build/logs/h96max-m2-plus/session-final-state.log`.

## 2026-11-05 — Continued unattended validation

- Owner requested continuing through the full bring-up after the partial stop.
- Refreshing the router's legitimate Wi-Fi mapping with gratuitous ARP passed two rounds of Ethernet
  and Wi-Fi probes. Added the refresh to the temporary test isolation; tenth warm boot completed. No
  persistent network policy change. Evidence: `build/logs/h96max-m2-plus/network-gratuitous-arp.log`
  and `warm-boot-10.log`.
- Four prescribed fio modes, then CRC32C verification of a temporary file, completed with exit 0;
  temporary data removed. Log: `build/logs/h96max-m2-plus/storage.log`.
- Every live protected eMMC range matches the stock backup in size and SHA-256. Read device selected
  by its boot0 companion. Evidence: `build/logs/h96max-m2-plus/preserve-runtime.jsonl`.
- Added shared `validate-build` steps to `build.sh`: patched FFmpeg and the configured kernel's
  lockup module. Lockup module builds against 6.1.172; FFmpeg download initially reset, then
  configure exposed missing pkg-config in the build environment; explicit dependency added.
- Idle Ethernet and Wi-Fi medians completed with each socket bound to its interface, three runs each
  direction. World-domain scan succeeds; both global and self-managed PHY accept US and return
  to 00. Log: `build/logs/h96max-m2-plus/network-idle.log`.
- Patched FFmpeg 9.0.2 and MPP built successfully on the host; private binaries and libraries copied
  to `/var/tmp/tvb-validation`. No system media packages replaced.
- Single-CPU hard lockup reset the board and returned a new boot within the recovery limit; detailed
  record: `build/logs/h96max-m2-plus/hard-lockup-recovery.log`.
- Idle network results and storage measurements added to the board's measured table.
- Hard-lockup health readback confirms
  `Kernel panic - not syncing: Watchdog detected hard LOCKUP on cpu 0`, both networks and the fitted
  drivers returned. Log: `build/logs/h96max-m2-plus/hard-lockup-health.log`.
- Video runner now creates a private disk-backed directory under `/var/tmp` and cleans it on exit;
  its box-side temporary paths use the supplied directory. Shared tool build procedure documented.
- Soft-lockup readback confirms `Kernel panic - not syncing: softlockup: hung tasks`, archived after
  recovery. Evidence: `build/logs/h96max-m2-plus/soft-lockup-health.log`.
- Repository tests pass after the shared validation-tool additions; log:
  `build/logs/h96max-m2-plus/build-tests.log`.
- All-CPU interrupt-disabled hang test started with a three-minute host recovery cap. No kernel
  image or tree replacement involved.
- All-CPU interrupt-disabled hang returned a new boot within the host recovery cap; hardware
  watchdog recovered the box with no CPU available to run a lockup detector. Evidence:
  `build/logs/h96max-m2-plus/all-cpu-lockup-recovery.log` and `all-cpu-lockup-health.log`.

## 2026-11-06 — System lines, dmesg accounting, the USB 3 port

- Short watchdog test: requested 10 s, driver granted 11 s; the box went quiet, reset and returned a
  new boot 34 s after the trigger began, kernel uptime 17 s at readback. Not the 89 s maximum. Log:
  `build/logs/h96max-m2-plus/watchdog-short-recovery.log`.
- `dmesg`, `systemd-analyze` and package audit: `system-audit.log`, `dmesg-boot.log`. Boot lines
  diffed against the H96 Max 3518 and R69 on the same `6.1.172-tvb-rk35xx`; lines only this box
  prints: the USB 3 root port's `config error` (6.7 s, 9.1 s, 201 s) and the `gpu-bus` OPP chain.
- `gpu-bus` is `okay` in this factory tree, `disabled` in both sisters'. It fails on a missing
  `pvtm` regulator, so `vdd_logic` does not track the GPU clock. DMC OPPs floor `vdd_logic` at 850
  mV; `gpu-bus` asks 850 mV at 700 MHz and up to 875 mV at 800 MHz. Idle read: 900 mV. Scoped in
  Known gaps; no change made.
- USB: the archived listing image says USB 2.0; the H96 Max M2 product text says USB 3.0. The PCB's
  receptacle has nine leads: USB 3.0. A `NOT FITTED` comment copied from the 3518D was written, then
  reverted on the owner's correction; DTB unchanged throughout (`cmp` against the installed one).
  The 3518D's graft removing `usb3-phy` broke suspend; this tree stays as the factory wired it.
- Image audit: apt history shows only bring-up installs
  (`stress-ng fio ethtool iperf3 rfkill evtest`, `iputils-ping`, `htop`). Log: `image-audit.log`.

## 2026-11-06 — Video engine

- `video.py run --engine rkmpp` with the host-built FFmpeg 9.0.2 and MPP 1.1.0 in
  `/var/tmp/tvb-validation`. Results: `build/validate/video/h96max-m2-plus-6.1.172-tvb-rk35xx.json`,
  log `video-run.log`.
- VP9 came out `broken` with zero frames. FFmpeg's stderr shows MPP refusing at open:
  `unable to create dec vp9 for soc rk3528 unsupported` (`vp9-probe.log`). MPP 1.1.0's `mpp_soc.c`
  gives the RK3528 `vdpu382` (H.264, HEVC, AVS2) and the RK3528A, the RK3518 boxes' die, `vdpu381`
  (adds VP9). The refusal is right; `video.py`'s rkmpp fallback pattern knew only
  `unsupported by MPP`. Widened to the per-SoC message, and the scale case checks it too: VP9 re-run
  reads `refused` (`video-vp9-recheck.log`), merged into the run's JSON.
- 16384×8640 H.264 and HEVC: the HEVC parser rejects the stream (`invalid pps id 0`), no frame,
  FFmpeg exits with an error; the next decode passes (`oversize-probe.log`). The 16K encode resets
  `rkvenc` and recovers.
- Idle CMA 3.0 MiB of 512 MiB, console framebuffer up. RK3528 column added to
  `docs/video-support.md`.

## 2026-11-06 — Display, audio, CEC, DDC, GPU

- `display.py` on the attached BOE 2256x1504 monitor: 10 passed, 9 failed. Its EDID lists HDR, so it
  was used as is; the output went YCbCr 4:4:4 and the writeback refused it
  (`YUV2RGB is not supported by writeback`), failing `sdr2hdr`, `scope` and `sinks`; HLG was not
  sent, the monitor listing PQ only (`Not support EOTF 3`). Log: `display-run.log`.
- With `off` written to the connector's `status`: synthetic screens, RGB output, 19 passed, 0
  failed; `detect` restored, monitor back at its native mode. Log: `display-headless.log`.
- Three sound cards, each 3 s of silence at 44.1 and 48 kHz in 3.03–3.16 s; CEC physical address
  1.0.0.0 (`display-io.log`). glmark2 43 at 1080p, GPU devfreq at 800 MHz (`glmark2.log`).
- DDC/CI: the owner's monitor has it. `i2cdetect -r` on the dw-hdmi bus answers every address but
  0x37; `ddcutil` write-read fails `EOPNOTSUPP` (`ddc-probe.log`). Scoped in `docs/todo/rk35xx.md`.
- Installed for testing: `alsa-utils`, `v4l-utils`, `ddcutil`, `glmark2-es2-drm`.

## 2026-11-06 — Network bands, load, addresses

- 2.4 GHz: the connection pinned to `bg` for the run, then restored: channel 6, 40 MHz HE-MCS 9,
  medians 131.4 up / 168.1 down Mbit/s (`wifi-24.log`).
- Under `stress-ng --cpu 4 --hdd 1`: Ethernet 93.2 / 94.0, 5 GHz 208.5 / 215.1 Mbit/s, the idle
  numbers; no RX or TX error; 71.4 °C (`network-load.log`).
- Wi-Fi address: the driver takes the module parameter, then `chip.mac`, then a random tail under
  `FE:FD:FC`. A patch deriving that tail from the SoC id was built and loaded: the address stayed
  `fe:fd:fc:53:fe:66`, as it did over a plain reload with the RNG long seeded. The address is the
  chip's, not random; the patch was dropped and the original module restored (`mac-0008.log`).
- IOMMU interrupts unchanged over 30 s idle (`iommu-idle.log`).

## 2026-11-06 — Input names, the RTC

- `base/input-names.rules` had two rules for `input/cec-remote`: Rockchip's on `hdmi_cec_key`,
  Allwinner's on `dw_hdmi`. Rockchip's 6.1 kernel registers both, so they raced; `dw_hdmi` won and
  `hdmi_cec_key` had no link. Rockchip's `dw-hdmi-cec.c` reports only `KEY_POWER` on `hdmi_cec_key`,
  on a CEC wake; a TV remote's keys come through the CEC adapter's `rc0`, `dw_hdmi`, on both
  families. `cec-remote` is now `dw_hdmi` for every family, `hdmi_cec_key` is `cec-powerkey`.
  Rebuilt `tvb-base` installed: all five event nodes linked (`input-audit.log`).
- No `/dev/rtc*`: suspend waits for the remote as a wake source.

## 2026-11-06 — `rk35xx-next`, 6.12.69: the SDIO card after a warm reboot

- 6.12.69 installed beside 6.1 (`install-next.log`): menu `l0` 6.12, `l1` 6.1. First boot clean:
  both networks, the Seekwave and Lima modules, no failed unit.
- Warm reboots: on the third boot `wlan0` was missing,
  `mmc1: Failed to initialize a non-removable card` after 400, 300, 200 and 187.5 kHz. Unbind and
  bind of `ffc20000.mmc`: the card at SDR104, `wlan0` associated (`wifi-missing-next.log`).
  `clk_32k` enabled: not the sleep clock.
- Counted with a check that waits for the host's verdict and finds the host by its controller
  (`sdio-cycles-next-*.log`): factory 200 ms 11 of 20 boots without the card, 1000 ms 3 of 16;
  toggled 200, 1000, 200, 1000. The delay is a lever, not the cause: factory tree restored, the
  numbers in `docs/todo/rk35xx-sd-uhs-warm-reset.md`.

## 2026-11-06 — `rk35xx-next`, 6.12.69: the pass

- `next-pass.sh` ran every unattended check on 6.12 (logs `*-next*`). Same as 6.1: RAM verify,
  storage within noise (random read 5760 against 6619 IOPS), every preserved eMMC range's hash,
  Ethernet, 5 GHz, under load, the decode and encode matrix within 4% (`video.py compare`: only HEVC
  encode past 7680×4320, erratic on both), audio, CEC, input links. glmark2 50 against 43. Boot
  11.0–11.5 s against 10.3 s, the kernel's 5.7 s against 3.9 s.
- `display.py` failed 8 on 6.12, then rated 720p60. Two tool faults, not the board: 6.12 re-reads an
  `edid_override` only across a status change (`edid-override-next.log`), and its console does not
  follow a new screen, leaving the CRTC at a mode the screen no longer lists. `display.py` now goes
  through `off` before an override and before the restore, and sets the preferred mode when the
  CRTC's is not offered: 19 passed on 6.12 (`display-headless-next3.log`).
- Hard lockup: on 6.12 a single CPU with interrupts off was caught by the soft-lockup detector;
  `nmi_watchdog` 0, the detector built on perf's NMI, which the RK3528's GICv2 lacks. 6.1 uses the
  other-CPU detector. `CONFIG_HARDLOCKUP_DETECTOR_PREFER_BUDDY=y` in `kernel/rk35xx-next.fragment`:
  `nmi_watchdog` 1, `Watchdog detected hard LOCKUP on cpu 3`, its NMI backtrace unanswered, the
  soft-lockup panic 8 s later, the box back in 74 s (`hard-lockup-next-*`).
- `dmc` stays in deferred probe on 6.12: the DDR at 786 MHz, no scaling.
- `wlan0` was missing after three of the five resets: the SDIO first init, as on warm reboots.

## 2026-11-06 — Back on 6.1; 10 Mbit/s; the rating's noise

- 6.12: `CONFIG_AUTOFS_FS=y` in `kernel/rk35xx-next.fragment`: systemd had logged
  `Failed to find module 'autofs4'` and left `binfmt_misc` unmounted; now an autofs mount, no failed
  unit.
- `U_BOOT_DEFAULT="l1"` in `/etc/default/u-boot`: the box boots 6.1, 6.12 kept as `l0`.
- `display.py` on 6.1 after both fixes: 19 passed, but 1080p120 not sustained over one
  `usb usb4-port1: config error` line in its window, no late flip, no underrun. The rating now
  leaves out lines from USB ports, the radios and MMC hosts (`OFF_PATH_NOISE`): 19 passed, 4K60 and
  1080p120 (`display-headless-6.1-final.log`).
- 10 Mbit/s forced with autonegotiation off: 7.72 up, 1.57 down, the switch at half duplex by
  parallel detection. Advertising 10BASE-T full alone: 9.29 / 9.30 (`eth-10-autoneg.log`).

## 2026-11-06 — The 30-minute combined soak, and the thermal zone

- 6.1, `soak.sh`: `stress-ng` 2 CPU and 1 GiB VM with verify, glmark2 on screen, a looping 4K HEVC
  decode, `iperf3` over 5 GHz, `fio` random 64 KiB with CRC32C verify, at once (`soak-6.1.log`).
  Stress passed; `fio` 24.9 GiB each way, `err=0`; Wi-Fi 200 Mbit/s, no disconnect; no new MMC
  error. 95 °C at 5.7 min, 100–105 °C from 8 min on, peak 105.0 °C; the CPU held 2016 MHz.
- At 21 min, 06:43:03: `lima ... mmu page fault` on `ppmmu0` and `ppmmu1`, `pp task error`,
  `mmu resume`; glmark2 ran on.
- No throttle at 105 °C: the zone's `step_wise` binds the CPU and GPU cooling to trip 1, 110 °C;
  trip 0, 95 °C, has none (`thermal-config.log`). Every RK3528 factory tree here sets 95 / 110 / 120
  and `sustainable-power = 638`, the shape of `power_allocator`, which switches on at trip 0 and
  holds trip 1; our kernel defaults to `step_wise`. Either way the factory design runs to 110 °C.

## 2026-11-06 — GPU alone; two hours of Wi-Fi traffic

- glmark2 `--run-forever` alone, 25 min: peak 81.1 °C, no `lima` fault (`gpu-soak-6.1.log`). The
  soak's fault came only with the SoC past 100 °C under every load at once; once, not yet toggled.
- `iperf3 -b 50M` over 5 GHz for 2 h: no `CTRL-EVENT-DISCONNECTED` (`wifi-soak-6.1.log`). After it,
  about half the `iperf3` runs over `wlan0` hung at `Connecting to host plex`; Ethernet 6 of 6;
  `ping` over `wlan0` clean; `plex` has no IPv6 address; with ARP isolation and a gratuitous ARP,
  still 3 of 6; reassociation 4 of 6 hung, a driver reload 3 of 6 (`wifi-recheck*.log`,
  `wifi-latch.log`, `wifi-family.log`).
- Rebinding `ffc20000.mmc` with the Seekwave drivers loaded fails the chip's boot
  (`skw_check_cp_ready: CP-ready timeout`, `skw_boot_loader ... ret=-62`): rebind only a host whose
  card never came up. Rebooted: 8 of 8 Wi-Fi runs (`wifi-after-reboot.log`).

## 2026-11-06 — The SDIO cause, and the DDR scaler on 6.12

- `pwrseq_simple.c` is the same on both vendor kernels: reset held from its probe to the host's
  power-up, and on `power_off` for `power-off-delay-us`. Both kernels' `mmc_rescan_try_freq()` power
  the card off after each failed attempt, so each retry got about 1 ms of reset.
- A runtime check (unbind, a timed gap, bind) was abandoned: the Seekwave SDIO driver could not be
  unloaded (`modprobe -r` hung), each rebind leaked an `skw_sdio_rx_thread`; rebooted.
- `power-off-delay-us = <200000>` in `sdio-pwrseq`: 20 of 20 warm reboots on 6.12 with the card, 19
  at the second clock, 300 kHz, one at the first (`sdio-cycles-next-poweroff200.log`); without it 11
  of 20 failed.
- 6.12's `rockchip-dfi` has no RK3528 entry, so the DMC waited on its devfreq event forever. Ported
  as `patches/linux-vendor-rockchip/6.12/devfreq-event-rockchip-dfi-rk3528.patch`: `dmc` probes as
  on 6.1. It stays at 786 MHz with no transition, as on 6.1: the factory's `auto-freq-en = <0>`.
- DDR at idle, 6.12 with the DFI port, `max_freq` capped through sysfs: 48.1 °C averaged over 5 min
  at 786 MHz after 5 min settling, 46.3 °C over the next 5 min at 324 MHz (`ddr-idle-next.log`). The
  factory's `auto-freq-en = <0>` pins 786 MHz on both kernels.

## 2026-11-06 — The thermal governor, and throttling at 95 °C

- `power_allocator` cannot bind: `devfreq-ff700000.gpu is not a power actor`, Lima's devfreq having
  no power model; writing it to the zone's `policy` fails `EIO`. `step_wise` is the governor here.
- A second soak, `step_wise`: 105.5 °C peak, 102.6 °C mean over the last 20 min, CPU 2013 MHz on
  average; no Lima fault this time (`soak-6.1-power-allocator.log`, policy unchanged).
- `trip_point_1_temp` written 95000 for the run, the cooling bound there: peak 95.1 °C, mean 94.8
  °C, CPU 1676 MHz on average (low 1416), GPU 606 MHz, Wi-Fi 190 Mbit/s, `fio` 25.6 GiB verified,
  stress passed, no kernel warning. Restored to 110000 (`soak-6.1-trip95.log`).
- Rockchip's own `rk3528.dtsi` (`develop-6.1`) has the same zone: trips 95 / 110 / 120 °C,
  `sustainable-power = <638>`, both cooling maps on the 110 °C `target`. Up to 110 °C is the SoC's
  design; nothing failed at 103–105 °C. The trees keep the factory's trips.

## 2026-11-06 — DDR scaling: the factory's `<0>` stands

- 6.1, `auto-freq-en = <1>` in a test DTB: the DMC moved 29 times in an idle minute, mostly at 528
  MHz. The display suite passed 4K60 with no underrun, then the box went silent mid-rating; the next
  boot stopped about 13.6 s in, during systemd's start; the third stayed up. No panic, no lockup
  record: resets by the hardware watchdog alone (`display-ddr-auto.log`, console ramoops).
- Known-good `board.dtb` back, rebooted: DMC at 786 MHz, no transition. Load-based DDR scaling hangs
  this board; the factory's `<0>` is why. The 2 °C at idle is not available.
- Ethernet: `gmac0` runs RMII on the SoC's 100 Mbit/s PHY; `gmac1`, the RGMII MAC, is disabled in
  the factory tree and no external PHY is fitted. 100 Mbit/s is the board's, as its spec sheet says.

## 2026-11-06 — USB 3

- The box went dark when a stick went in: a wrong outlet, the box unpowered, not the stick.
- Lexar USB 3.2 (`21c4:0809`) in at power-on: `4-1` at 5000M on the SuperSpeed root port, no hub,
  `uas`. Under `stress-ng --cpu 4`: 1 GiB raw read 291 MiB/s, 1 GiB write 199 MiB/s with CRC32C read
  back at 254, random 4K 2982 IOPS; no error, the link at 5000M after (`usb-fio.log`).
- Hotplug: pulled, back 2.2 s later as SuperSpeed on `xhci-hcd`, `uas`, `sda1` and `sda2` read.
- USB 2 side: a Logitech receiver (`046d:c52b`) on `usb 1-1` at 12M, four HID inputs. No 480M device
  yet.
- USB 2 at 480M: PNY USB 2.0 stick (`154b:007a`) on `usb-storage`, under `stress-ng --cpu 4`: 256 MB
  read 19.5 MiB/s, 128 MB write 7.5 MiB/s with CRC32C read back at 23.6; no error, 480M after. The
  stick's own speeds.
- The recovery button, inside the AV jack: `adc-keys`, `KEY_VOLUMEUP` press and release, the factory
  code, as on the 3518 and R69; `input/recovery-button` points at it.
- Recovery button to `KEY_VENDOR`, the project's code for it (`docs/todo/README.md`), from the
  factory `KEY_VOLUMEUP`: the DTB differs by `linux,code` alone; a press gives code 360 on
  `input/recovery-button`.

## 2026-11-06 — The Bluetooth remote

- `tvb-pair-remote` failed once with `Device … not available`: it removed the remote it had just
  found, paired or not, then waited for it to advertise again. Second run paired but never saw a
  key: its test was `ServicesResolved: yes`, a line this BlueZ does not print for the remote, and
  `ls /dev/input/event*`, always true. Fixed in `base/pair-remote`: the remove only for a remote
  paired before; done once an input device's `uniq` is the remote's address. `tvb-base` rebuilt.
- Keys under `evtest /dev/input/bt-remote` showed nothing: every key of this handset arrives on the
  Consumer Control node, `bt-remote-consumer`, the raw HID reports consumer usages (`01 42 00`, Menu
  Up). 20 keys, each the canonical keymap's. The 3518D's `board.md` says keys on `bt-remote`;
  recheck there before `remote-keymap.md` changes.
- `event8`, "Bluetooth remote", declares no `EV_KEY` and reports nothing: no link, rightly.

## 2026-11-06 — The IR remote onto the canonical keymap

- `code_print` on `rockchip_pwm_remotectl`, Bluetooth blocked so the remote falls back to IR:
  usercode `0xfb04`, table `ir_key6`. Nine keys off the canonical map (cog `KEY_F13`, voice
  `KEY_F14`, mouse `KEY_TEXT`, OK `KEY_REPLY`, home `KEY_HOME`, the app keys `KEY_F6`–`F9`).
- Remapped in `board.patch`; two guesses wrong on the first build (cog and mouse, Netflix and Prime
  Video), settled by presses named by the owner: `4d` cog, `d0` mouse, `04` YouTube, `14` Netflix,
  `4c` Prime Video, `4b` Google Play, as the R69's labelled table has them under `0xfb05`. Final
  pass: every button the canonical key.
- The same remap in the 3518's `0xfb04` and the R69's `0xfb05` tables; unpressed there.
- Bluetooth: the Mouse button sends no key, the handset switching to pointer mode itself.

## 2026-11-06 — Suspend and wake

- `deep`, `HandlePowerKey=suspend`. BLE: power key, `PM: suspend entry (deep)`, a press about 8 s on
  woke it, same `boot_id`; logind logged the waking press and did not act on it. With Bluetooth
  blocked, IR only: the same. `suspend_stats` 2 success, 0 fail.
- Resume logs `skw_sdio_suspend_adma_cmd: timeout`, `SKW_CMD_RESUME expect len: 149, recv len: 0`
  and `xHC error in resume ... Reinit`. Ethernet, Wi-Fi association, Bluetooth and USB all back;
  Wi-Fi 3.9 Mbit/s at once, 43.8 a minute later, 217 after the second resume.
- A sleep past the watchdog's 89 s left to the sisters' result, the owner's call: same SoC, watchdog
  and remote.
- A third sleep, 153 s in `deep` (15:55:18 to 15:57:51), past the watchdog's 89 s maximum: woken by
  the remote, same `boot_id`, `suspend_stats` 3 success, 0 fail.
- LEDs, the owner watching: running blue (`power`), asleep red (`standby`), blue again on wake; red
  then green while booting, before the kernel sets them.
- Off and on: a 5 s hold over BLE, logind `Power key pressed long`, `Powering off`, the LED red; a
  short press about 30 s later booted a new `boot_id`.
- `base/input-names.rules`: `bt-remote` now the Consumer Control node, where this handset sends
  every key; the keyboard interface is `bt-remote-keyboard`. The 3518D's 2026-09-07 note had keys on
  the keyboard node; same handset model, so the swap stands for every box unless a unit shows
  otherwise. `tvb-base` rebuilt and installed, links read back.
- Pointer mode over BLE: the d-pad as accelerating `REL_X`/`REL_Y`, OK as `BTN_LEFT` (`90001`), on
  the Mouse node, `bt-remote-mouse`, the only one declaring them.
- `tvb-pair-remote` with both fixes: the owner paired the remote with it, keys arriving; the run
  completes.

## 2026-11-06 — `s2idle`

- `s2idle` set for one sleep: the power key slept it; neither the remote's power key nor anything
  else woke it, and the watchdog, past its 89 s, did not reset it: its driver stops it on suspend.
  The owner power-cycled it; `deep` is the default again. `deep` covers the box; the `s2idle` check
  now asks for `s2idle` only where `deep` is missing.
- Why `s2idle` does not wake: with `remote_support_psci = <1>` the driver hands the IR interrupt and
  the power key to ATF (`sip_smc_remotectl_config`), which listens only in PSCI suspend and after
  power-off; `s2idle` never enters it. Psci off would likely give `s2idle` IR wake but lose wake
  from off. Parked: `deep` covers sleep.
- Fuseamp, deployed by its session, with our patched FFmpeg: the owner played 4K HEVC 10-bit
  smoothly on the 2256x1504 monitor, audio heard over HDMI. `rkvdec` took 2037 interrupts; playback
  had ended before the CPU was read.
- The boot on HDMI: the screen starts with the kernel, the owner watching;
  `generic-rk3528_defconfig` has no display driver, so U-Boot shows nothing.
- Seven more sleeps and wakes by the owner on one boot: `suspend_stats` 7 success, 0 fail; Ethernet,
  Wi-Fi at 206 Mbit/s and the remote back after. Ten of ten in all.
- Draw, the owner metering: 1.3 W idle after boot, 0.7 W in `deep`.

## 2026-11-06 — The codecs with no FFmpeg path

MPP 1.1.0's `osal/mpp_soc.c`, the `rk3528` entry, against `patches/ffmpeg/`; not implemented.

| Codec | MPP on the RK3528                  | FFmpeg                                  |
| ----- | ---------------------------------- | --------------------------------------- |
| AVS   | `vdpu2`, `HAVE_AVS`                | `cavs`, `cavsvideo` demuxer; no `rkmpp` |
| AVS+  | `avspd`, `MPP_VIDEO_CodingAVSPLUS` | `cavs` too; no `rkmpp`                  |
| AVS2  | `vdpu382`: AVC, HEVC, AVS2         | `avs2`, raw demuxer; no `rkmpp`         |
| VC-1  | none, on any SoC                   | —                                       |
| MVC   | `h264d` decodes both views         | no second-view output                   |

- AVS, AVS+ and AVS2 are reachable by one patch of ours beside `0034`: `cavs_rkmpp` and
  `avs2_rkmpp`. One FFmpeg ID covers AVS and AVS+; the sequence header's profile picks MPP's coding,
  `0x20` AVS, `0x48` AVS+. Synthetic streams: `libxavs`, `libxavs2`; whether `libxavs` writes AVS+
  is unchecked.
- VC-1: the listing's claim has no decoder behind it in MPP.
- MVC: the base view plays as H.264; the second is lost.
- No published `rkmpp` AVS patch found.
- The 3518D's `board.md`: FFmpeg's FATE `cavs.mpg`, as an elementary stream, made MPP spin under
  both `vdpu2` codings, no frame.

## 2026-11-06 — DDC/CI over `i2c-gpio`

- `ddcutil detect` saw no display: the connector stood forced `off` from a `display.py` stand-in
  run; `echo detect` to its `status` brought the BOE monitor back, EDID 256 bytes. Over dw-hdmi's
  bus 0x37 still failed `EOPNOTSUPP`.
- Graft, as the M20's: `hdmi_pins` keeps the CEC pin, `gpio0 RK_PA4` SCL and `RK_PA5` SDA as GPIO,
  an `i2c-gpio` node, `ddc-i2c-bus` on the HDMI node. DTB `ef3fa760`, the old kept as
  `board.dtb.preddc`.
- After the reboot: `i2c-hdmi-ddc` on `/dev/i2c-8`, EDID 256 bytes, `ddcutil detect` Display 1, MCCS
  2.2; brightness 100, set 80 and read 80, set back 100.
- `i2c-gpio` is a module: HDMI binds at 7.6 s, 6.3 s before; left so.
- The same graft built into the H96 Max 3518, the 3518D and the R69 trees. Installed on the 3518D
  (`7ac1ea3d`) and the R69 (`88aa00b6`, with its canonical IR table): `i2c-hdmi-ddc` probes, HDMI
  binds after it near 8.5 s, no screen attached to either; the 3518D logged no `ddc read failed`.
  The 3518 the same (`54681668`), renamed from `h96max-h313` to its `BOARD_HOSTNAME`.

## 2026-11-06 — AFBC to the plane

- A player's check counting the pictures committed to the plane with a non-zero modifier, through
  `hevc_rkmpp`, synthetic 3840×2160 HEVC and AAC from `libx265`, onto the 2256×1504 monitor, 8 s
  each: Main 181 of 181, Main10 233 of 233. Dropped 0, late 0, commits refused 0; the VOP2 log
  clean.

## 2026-11-06 — CMA, 16 MiB

- The allocator's count, `/sys/kernel/debug/cma/reserved/used`, sampled every 20 ms. On `cma=512M`:
  idle 772 pages, 3.0 MiB; `display.py` 19 passed, its synthetic screens and rating ladder, while
  `hevc_rkmpp` decoded 8K HEVC 8- and 10-bit frames uncompressed, a seek, and a 1080p, 8K, 1080p
  stream, 13 rounds, Wi-Fi at 195 Mbit/s: peak 772 pages. Every engine is behind an IOMMU.
- `cma=16M`: pool 4096 pages, idle 772; the same load bar the seek, the stream and Wi-Fi: peak 772,
  `display.py` 19 passed. `BOARD_CMA=16M` on every RK3528 board.
- Under the rating's large modes a few 8K decodes failed, on 512M as on 16M; alone they pass. The
  1080p, 8K, 1080p stream failed every round: `Internal bug, should not have happened` from
  `hevc_rkmpp`.

## 2026-11-06 — `hevc_rkmpp` across a resolution change

- `ffmpeg` called it an internal bug: `avcodec_send_packet()` gave EAGAIN. With MPP's input full, a
  refused packet stayed in `in_pkt`; written later, the decoder returned EAGAIN with the caller's
  next packet still held, which libavcodec takes as consumed. A first fix, waiting for a frame while
  the queue was full, missed it.
- `patches/ffmpeg/0038`: `receive_frame` takes packets until libavcodec has none or MPP is full,
  then waits for a frame while full.
- 1080p, 8K, 1080p HEVC: 210 frames of 210, both changes, no error, three runs. 1080p alone 13.3x,
  8K 0.826x, as before. Under `display.py` 19 passed with 8K 8- and 10-bit, a seek and that stream
  in 10 rounds: no decode failed, against about 1 in 10 before: the same EAGAIN, MPP slower under
  the display's load.

## 2026-11-07 — Serial

- The owner found the console: three plated holes near the SoC heatsink's corner, beside the LED, TX
  · GND · RX, RX the square pad, 3.3 V. At 1500000 8N1, hooks resting in the holes gave noise
  between clean lines, and the adapter dropped off USB every few seconds; held firm, a clean log
  from U-Boot's menu to the `ttyFIQ0` login, the command line the board's then the distro's
  (`build/logs/h96max-m2-plus/2026-11-07-serial-boot.log`).

## 2026-11-07 — Composite off by default, `Composite-1`

- `drm-rockchip-tve-composite-connector.patch`: the TV encoder registers its connector as Composite,
  `Composite-1`, as on every other SoC; `BOARD_CMDLINE` carries `video=Composite-1:d`. With HDMI
  unplugged at boot: `Composite-1` `disconnected`, no console until a screen is plugged.

## 2026-11-08 — AV out

- The kit's 3.5 mm AV cable on the jack, measured through the CTIA-to-OMTP adapter: tip white, ring
  1 yellow, ring 2 red, sleeve ground. `Composite-1` turned on: video port 1 at 720x576i50, BT.656
  to the TV encoder. The yellow plug in the converter's video input gave no picture and a buzz on
  the audio; the red plug gave colour bars, the right colours, the framebuffer's top-left corner.
- The jack: tip left audio, ring 1 right audio, ring 2 video, sleeve ground. A picture needs the
  adapter and the cable's red and yellow plugs swapped.
- Audio: a left-only tone on the white plug, a right-only one on the yellow, each alone.
- `kmscube` on composite fills the screen at 720x576i. Only the console was cut to its top-left
  corner: it was made at 2256x1504 with HDMI in, and a framebuffer keeps its size.

## 2026-11-09 — RAM bandwidth

- `stress-ng --stream`, 15 s, read / write MB/s: 1267 / 844 on one core, 2833 / 1889 on four; DMC
  786 MHz.

## 2026-11-12 — regression, both kernels; RAM type; the upstream view

- `PMUGRF_OS_REG18` `0x100064c1`: type 3, DDR3, as the K4B4G0446B marking; DMC 786 MHz. The factory
  tree still names the DDR4 EVB1: a template, not the memory.
- `board-upstream.dts` on EVB1, proven: 379 lines. The model reads
  `H96 Max M2 Plus (M2_P_ZX_20250328)`.
- `validate.sh` and `reboots.sh` 5 on 6.1.172 and 6.12.69, tree `bfcbf934`: 51 lines each. Wi-Fi
  209/219 and 207/204 Mbit/s at 40 MHz HE; BLE scan 29 on both; 3921 MiB; no MMC error, failed unit
  or IOMMU fault; every reboot back. `mmc1`/`mmc2` swap numbers between the kernels.

## 2026-11-16 — the desktop: browsers, render nodes, video

- Firefox 153 and Chromium 156 paint in software: both need GLES 3.0, Lima has 2.0. Chromium's
  `--disable-es3-gl-context` no longer falls back.
- `cog` (WPE WebKit 2.48) died on `DRM_IOCTL_MODE_CREATE_DUMB` = EACCES. `strace`: the web process
  took `renderD128`, the vendor `rockchip-drm`'s render node (`DRIVER_RENDER`, absent on mainline),
  and Mesa's kmsro allocated scanout there. `drm-rockchip-no-render-node` on 6.1.172: Lima is
  `renderD128`, `cog` renders through it, 3 % CPU at rest.
- In `cog`, YouTube picked AV1 on `dav1d`: 157 % CPU. With software AV1 and VP9 ranked `NONE` the VA
  plugin still did not load: MPP in the sandbox cannot open `/proc/device-tree/compatible`.
- mpv, YouTube H.264 1080p60, `hwdec=vaapi`: `vo=gpu` dropped 1256 in 30 s, `--profile=fast` 1043,
  `vo=dmabuf-wayland` 0. HEVC 4K30 3 of 600, 4K60 914 of 1200. The suite's `mpv.vaapi` fails with
  labwc holding DRM master: `--gpu-context=drm` cannot take the display.
- VP9: MPP gives `vdpu382` (plain RK3528) no VP9, `vdpu382a` (RK3528A) has it; this board is
  `rockchip,rk3528`. YouTube 4K is VP9 or AV1 only.
- VP9 decodes in hardware with `rockchip,rk3528a` appended to the root `compatible`: the vendor
  kernel still sets `ROCKCHIP_SOC_RK3528`, checking `rk3528` first, and nothing in it reads the A
  ID; MPP scans its table from the end and takes `rk3528a`. Factory tree, OTP (`35 28`, version 1)
  and U-Boot name no variant. VA suite: `vp9-p0`, `-odd`, `-tools` identical, `-p2` 61.4 dB as NV12;
  4K60 VP9 decodes at 85 fps. YouTube VP9 in mpv, output drops in 30 s: 1080p60 0, 1440p60 21,
  2160p60 1428.
- VP9 sizes through `tvb-va-driver`, 10 frames each: profile 0 at 8192×4320 identical to software;
  profile 2 at 1920×1080, 3840×2160, 4096×2304 and 8192×4320, 64, 65, 62 and 58 dB as NV12.

## 2026-11-17 — next2, the mainline kernel, moves here

- Scope: next2 is tested on this box first; its tree is `next2/`, translated from this factory tree.
  The 3518's next2 folder is retired.
- The translation kept each CPU OPP's default voltage, below every bin's: 825 mV for 408–1200 MHz
  where L0 asks 875–900 mV. `voltage_bins` now folds each row into its highest bin. This chip is bin
  L2 (`pvtm-volt-sel=2`, vendor 6.1); the folded table is at or above its every voltage.
- First boot: `mmc1: Failed to initialize a non-removable card`, the 3518's SAI0-pin failure. With
  the `i2s0m0` groups in `sdio-pwrseq` and the vendor tree's 200 ms power-off delay: SDR104 at 1.27
  s, `wlan0` up. No Ethernet cable here (carrier 0 on vendor too); the FEPHY driver binds.
- `vdd_logic` and `vdd_gpu` read 1006 and 1148 mV, each regulator's maximum, against 849 and 873 mV
  on vendor: mainline has no consumer for them and ignores `regulator-init-microvolt`. Pinned at its
  900 mV; both read 900 mV after.
- Under `stress-ng --cpu 4`: 2016 MHz at 1100.9 mV, 60 °C.
- Keymap renamed `rc-h96max-m2-plus`: this box's factory IR tables equal the 3518's.
- glmark2 on next2: the suite's 51 against the 3518's 116 was the forced HDMI connector's fallback
  mode, not the GPU. With no EDID the connector takes whatever mode the driver picks (2048x1152
  here) and scans it out through the run. At a synthetic 1080p60 through `edid_override`: 39 here,
  38 on the 3518D (RK3518, same kernel); GPU core 300 MHz and bus 297 MHz on both. The two GPU paths
  are identical in the trees. `box.py`'s `screen()` now presents that synthetic screen when nothing
  is plugged in.
- greetd fails on every next2 boot with no screen attached: cage exits, and after five restarts
  systemd stops. With the synthetic screen it starts and stays.
- va-api on next2: FFmpeg's `v4l2request` decodes H.264 1080p at 370 fps and 4K at 98–102, HEVC
  1080p at 351 and 4K at 93–94, at MPP's level. `tvb-va-driver` needs the multi-planar V4L2 API for
  rkvdec and Hantro; that is the driver's.
- `rk_iommu ff740800.iommu: FORCE_RESET command timed out` at boot: the decoder's IOMMU. Mainline's
  RK3576 tree sets `rockchip,disable-mmu-reset` on the same IOMMU beside its VDPU383; added to the
  RK3528 dtsi patch. Untested on the box yet.
- The translation dropped the factory's 600 MHz CPU OPP: a row with no unit address met any mainline
  node of its name, and mainline's GPU table has `opp-600000000`; the two vendor rows then
  conflicted. An OPP row now meets only a row of its own table. The next2 ladder has all nine of the
  vendor kernel's frequencies, 600 MHz at 875 mV.

## 2026-11-17 — the M2 Plus on the new kernel (va-api's run)

- VP9 through rkvdec: bit-exact against libvpx at 1080p and 4K, 60 of 60 frames each, through
  FFmpeg's `v4l2request` and through `tvb-va-driver`; native/VA 1080p60 329/319 fps, 4K30 85/83,
  4K60 89/87.
- VP8 at 4K on Hantro: refused at setup, no broken frames.
- `rk_iommu ff740800.iommu: FORCE_RESET command timed out`: gone with `rockchip,disable-mmu-reset`.
- H.264 through `tvb-va-driver`: bit-exact at 1080p and 4K, 91–97% of native (driver fix, va-api's).
- PVTM read 1486, bin L6, where vendor reads 1362, bin L2: 2016 MHz ran at 1025 mV against
  vendor's 1075. Back to vendor on a tree without `rockchip,pvtm-offset` (`fbf40e65`, every OPP at
  its highest bin).
- Wrong turn: the rail's settling. Mainline starts it near 1.1 V and a lightly loaded PWM rail falls
  slowly, so 1.1 ms after the request it might still be above 900 mV. The settled read: 1480, still
  L6. The safe tree stays.
- Node numbers move between boots: rkvdec and Hantro swapped `video2` and `video3`.

## 2026-11-17 — PVTM matches vendor on the R69-1

- The PVTM driver asked for 900 mV with a range up to `INT_MAX`, which the boot voltage already met,
  so the regulator core left the rail where it was.

## 2026-11-18 — next2: PVTM with bins applied, and back

- Rebuilt next2 (bins applied by default, 128 MiB pool) installed beside vendor 6.1.172 and booted
  once: `pvtm 1482 at 1608000 kHz, 900700 uV`, bin L6; 2016 MHz at 1025 mV (`vdd_cpu` 1023.55 mV).
  Vendor reads 1362, bin L2. Not accepted: rebooted to vendor within a minute, idle.
- The RK3518 boxes read what vendor does at their own point (R69-1 1553 against 1552); the RK3528's
  count is high at 1608 MHz and 900 mV. `apply` defaults off again until it is understood.
- Vendor 6.1.172, read-only: `pvtm=1364`, `pvtm-volt-sel=2`, measured 6.2 s into boot. Its driver
  asks `regulator_set_voltage(volt, INT_MAX)` and reads one count `sample-time` after; ours sets 900
  mV exactly and waits for the count to settle.
- Vendor runs `vdd_logic` at 849 mV and `vdd_gpu` at 873 mV (`regulator_summary`), where next2 holds
  both at the 900 mV boot voltage. The M2 Plus is the one box here with its own logic rail, and the
  one whose count reads high: a PVTPLL fed from the logic rail would read about this much higher at
  900 mV.
- Not so: a next2 boot with `vdd_logic` held at 849 mV still read `pvtm 1484`, bin L6, at 51 °C.
  That boot ran the bins-applied kernel still installed here, so 2016 MHz at 1025 mV for a minute,
  idle; back on vendor at once. The report-only kernel goes on before the next next2 boot.

## 2026-11-18 — next2 report-only kernel for VA work

- Installed the report-only next2 build (PVTM reads, applies nothing) with the current next2 tree
  and `cma=128M`. One idle boot: `PVTM bin 6 not applied: OPPs at their defaults`; the 2016 MHz OPP
  targets 1100 mV, not L6's 1025 mV; no failed units. Back on vendor 6.1.172, default `l1`.
- The VA driver (`tvb-va-driver`, uncommitted) on this kernel: H.264, HEVC and HEVC Main 10
  (frame-based, NV15), VP9 and JPEG (`rockchip-jpegd`, listed as `JPEG`) match software on every
  suite clip. Speed against FFmpeg's v4l2request: HEVC 97–100%, H.264 91–97%, VP9 97–98%; MJPEG
  1080p 280 fps. HEVC's short-term RPS goes inline in each slice header with the SPS's count at 0;
  rkvdec parses it. Box back on vendor 6.1.172, default `l1`.

## 2026-11-18 — next2 candidate with the VOP IOMMU

- `modprobe rockchipdrm` by hand with `vop_mmu` on first: the box lives; then a normal boot.
- `video.py` (`h96max-m2-plus-next2-candidate`): decode H.264 to 4080x4080, HEVC to 8192x4320, HEVC
  10-bit, VP9 and VP9 profile 2 to 7680x4320, VP8, MPEG-1, MPEG-2, MPEG-4 to 1080p, H.263 to
  1408x1152, MJPEG to 6144x6144; encode H.264, HEVC and JPEG to 1080p.
- `display.py`: 16 passed, 0 failed, composite writeback with the bars, the ladder to 4K60 and the
  broadcast modes sustained; the HDMI writeback checks skip at the 4K screen. Three
  `POST_BUF_EMPTY irq err at vp1` after the composite checks.
- `greetd` fails on next2 (`start-limit-hit`: the greeter exits without a session, HDMI
  `disconnected`, no screen attached); on the vendor boot before it the greeter ran 9 hours.
- WebKit's sandbox fails on next2 (`bwrap: Creating new namespace failed`, tvbian): the fragment's
  `CONFIG_EXPERT=y`, which `CFG80211_CERTIFICATION_ONUS` needs, defaults `NAMESPACES` off
  (`default !EXPERT`), so no next2 build from it had user, PID, net, IPC or UTS namespaces. The
  fragment sets `CONFIG_NAMESPACES=y`; the rebuilt `.config` has them all.
- `video.py` encode past the 3518D's memory (`m2-encode-big`): 8192x8192 passes, HEVC at 48.2 dB but
  H.264 at 30.6 dB against 47.5 at 8192x4320. 16384x8640 fails in `start_streaming` for both, before
  the core runs, and the driver leaves its queued buffers to vb2
  (`WARNING ... vb2_start_streaming`).
- Falkon on next2 with namespaces and va-api's export fix (tvbian): H.264 files 1.00x at 1080p60,
  0.99x at 4K30, 1.00x at 4K60; HEVC 1.00x at 4K30 and 4K60, 1080p60 once showing nothing; VP9 files
  1.00x; MSE 0.83–0.98x.
- H.264 at 8192x8192 and 8192x4320 now and then scored 30 dB in `video.py`: the decoded picture is
  clean, one frame off. The suite wrote the encode back to raw frames at a constant rate, which
  repeats a frame when the MKV's millisecond timestamps round off 30 fps; it now writes them as
  decoded.
- The encoder capped at 8192x8192, HEVC at 5120x2880, the size checked again when buffers are
  allocated, since FFmpeg sets the raw size before the codec: two `video.py` encode runs, H.264
  47.3–48.4 dB to 8192x8192, HEVC 46.7–48.2 dB to 4096x2304, JPEG to 3840x2160; HEVC 4096x4096 and
  7680x4320 and both codecs at 16384x8640 refused (`REQBUFS` `-EINVAL`); no kernel lines.
- The latest next2 installed: AFBC, the collocated MVs compressed (frames only for H.264), cache
  hints on rkvdec and Hantro, the dma-buf sync. `video.py --suite afbc,decode`, H.264, HEVC 10-bit
  and VP9 at 1080p and 2160p pass, linear and AFBC; MPEG-2 passes 1080p and refuses 2160p; no kernel
  lines.

## 2026-11-19 — GPU scaling; the PVTM mismatch is not the rail

- GPU scaling (the 300 MHz `opp-suspend` row and the GPU's table, 300–800 MHz): glmark2 149, 139,
  140 over three rounds, suspending between them, 18 rate changes, no lima error.
- The CPU rail's PWM duty per voltage is the same on both kernels (`/sys/kernel/debug/pwm`): next2
  1014 mV at 2950 ns and 1100 mV at 3900 ns of 5000; vendor 6.1 873 mV at 1400, 1000 mV at 2800 and
  1073 mV at 3600. vendor 6.1 reads `pvtm=1364`, `pvtm-volt-sel=2`; next2 1486, L6. The factory
  tree's PVTM table and measuring point match Rockchip's 6.1 SDK `rk3528.dtsi`.
- Vendor 6.1 runs `vdd_logic` at 849 mV and `vdd_gpu` at 873 mV; next2 holds `vdd_logic` at 900.
- The DMC driver at its default, the performance governor (vendor 6.1 and 6.12 hold the DDR at their
  top trained rate too): DDR at 786 MHz, `vdd_logic` at 849 mV, vendor's, where next2 held 900; no
  rate change through 30 s idle and 60 s of `stress-ng --stream 2 --cpu 2 --verify`, which passed;
  the screen lit, no kernel error. Its first version, simple_ondemand told no display by BL31's
  parameters, reset the box 8 s into boot once the DFI counted DDR3.
- The final next2 (the DMC's vote a floor, not a range: a trained rate added between rows pinned the
  rail, and the 3518's CPU at bin L4, 912.5 mV at 1416 MHz, could not rise past it): DDR held at its
  top rate, no change; `video.py --suite afbc,decode` H.264, HEVC 10-bit, VP9 at 1080p and 2160p
  pass, MPEG-2 refuses 2160p; no kernel error.

## 2026-11-19 — the CPU clock is not its request on next2

- `perf stat` on a pinned busy loop, next2: 408 and 600 MHz as asked, 816 runs 1043, 1008 runs 1282,
  1200 and 1416 run 1419, 1608 to 2016 run 1478. Vendor 6.1: 1200 runs 1219, 1608 1589, 2016 1742.
- `SIP_PVTPLL_CFG` `GET_INFO` and `VOLT_SEL` from next2's PVTM driver changed nothing.
- Same BL31, the CPU pinned: `core_grf` 0x04, the ring setting, is 8 at 1200 MHz and 7 at 1608 and
  2016 on both kernels; 0x08 and 0x0c match. The PVTPLL's rate (0x14): next2 1424 at 900 mV, 1485 at
  1014 mV, 1486 at 1100 mV; vendor 1215 at 873 mV, 1591 at 1000 mV, 1753 at 1073 mV. next2 runs
  slower at one ring setting while it claims the higher rail, and does not speed up from 1014 to
  1100 mV: the rail likely did not reach what the regulator reported above about 1 V.
- The rail's PWM (`ffa90010`, `rockchip,rk3528-pwm` on both) reads back 1667, 2917 and 3875 ns of
  5000 on next2 (`/sys/kernel/debug/pwm`); vendor's registers: period 0x78, duty 0x22, 0x43, 0x56
  (1400, 2800, 3600 ns), control 0x13. A raw read on next2 gave 0x13 at every offset; not repeated,
  the block possibly clock-gated.
- With the PWM pins muxed: PVTM 1352, bin L2, as vendor 6.1 reads 1364 (L2); the earlier 1486 (L6)
  was the stuck rail. `BOARD_PVTM=off` removed. At 2016 MHz the CPU measures 1738 at 1073 mV; CPU
  and GPU stress 5 min pass at 78 °C.
- `hpd-gpios`: without it, GPIO0 `DR_L` bit 2 clear, the pin reading 0, HDMI-A-1 `disconnected` with
  a screen on it, greetd `failed` at its start limit. With it: `connected`, the screen's modes read,
  the `hdmi-hpd` interrupt registered, greetd active. Earlier "hotplug works" came from forced
  connectors, never a cable.
- HDMI audio silent on next2, heard on vendor 6.1. The controller's CTS measured 471400 on next2,
  twice the 235700 vendor writes by hand (`rockchip,cts-manual`); writing it by hand on next2 did
  not bring sound, nor did `HDCP_KEEPOUT`. With the SAI's slots 32 bits wide: sound on the panel,
  the controller's own CTS 235700.
- Unexplained: a reset during a next2 boot, minutes after audio and DDC/CI tests, with no pstore
  record: the `console-ramoops-0` of 05:02 UTC, `reboot: Restarting system`, is the deploy script's
  own reboot of the boot before. A reset with no record is the watchdog's or a hang's. Not the
  rollback guard (the boot was accepted), nor the tvbian or va-api sessions. The same tests,
  repeated on later boots, reset nothing.

## 2026-11-20 — next2: the manual checks on the owner's 3:2 panel

- HDMI picture: the panel's native 2256x1504 at 235.7 MHz on the desktop, seen. The console, and a
  screen plugged in after a headless boot: not yet.
- HDMI sound: a stereo tone, left then right, and a synthetic melody, heard through the panel's
  speakers. Multichannel and a receiver: not yet.
- HDMI DDC/CI: the volume (VCP 0x62) read, 55, and set to 60, 5, 6 and 10, each read back;
  brightness read, 100. Brightness set: not yet.
- Recovery button: a toothpick press reaches the kernel as `KEY_VENDOR`. Held through power-up: not
  yet.

## 2026-11-20 — the GPU's clock and throttling, vendor against next2

- The next2 soak resets with `GLB_RST_ST` 0x0, a power-on reset, where a soft reboot reads 0x1. The
  vitals at the reset: 99 °C, CPU 2016 MHz, GPU 800 MHz.
- Under glmark2 plus `stress-ng --cpu 4`:

| Under load           | vendor 6.1 (our tree)       | next2                  |
| -------------------- | --------------------------- | ---------------------- |
| devfreq              | 800 MHz                     | 800 MHz                |
| the GPU's core clock | `aclk_gpu_mali` 498 MHz max | `scmi_clk_gpu` 800 MHz |
| `vdd_gpu`            | 873 mV                      | 851 mV                 |
| glmark2 score        | 36                          | 50                     |

- Wrong turn: the 300 MHz `scmi_clk_gpu` on vendor 6.1 first read as vendor clamping the GPU. Its
  enable count is 0: our vendor tree runs the GPU on `aclk_gpu_mali`.
- next2's 850 mV at 800 MHz is the L8 row: GPU PVTM 1175 and 1170 on two boots, past the table's 891
  top. The read matches the vendor's: SCMI to 800 MHz, 900 mV, 1100 µs, offset 0x18 in `gpu_grf`
  (0x10018 in the vendor's GRF). The CPU's 1351 against vendor's 1361 bins L2 on both. OTP byte 0x09
  is 0x29: `mbist-vmin` index 1 for the CPU, GPU and logic, floors 825, 825 and 850 mV, none above
  their L-row here. `opp-info` at 0x32, 0x38 and 0x3e is zero.
- Thermal on next2, idle: `power_allocator`, sustainable 638 mW, cooling bound to the 110 °C
  `target` trip. The soak spent 123 samples of 254 at ≥95 °C at 2016 MHz and 800 MHz: below the
  target, so no throttling. `/sys/kernel/debug/energy_model/` lists only `cpu0`.
- With `drm-lima-devfreq-cooling-energy-model.patch`: `energy_model/` lists `ff700000.gpu`, 148 mW
  at 300 MHz to 418 mW at 800 MHz. With the trips lowered to 60 and 70 °C under glmark2 and
  `stress-ng --cpu 4`, the GPU's cooling went to state 4 (300 MHz) and the CPU's to 2 (1608 MHz),
  holding 63 °C; both back to 0 once the load stopped.

## 2026-11-21 — the patched next2 under the soak

- The energy-model patch and the GPU's coefficient in: the 1800 s soak completes with no reset (55
  min up), peak 105.5 °C; ping loss 0.43 %; its only failure is the Seekwave `SKW_CMD_GET_STA`
  length warning `known.conf` already lists. From 95 °C the allocator holds the GPU at 300 MHz
  (state 4) and the CPU at 1608-1800 MHz (state 2), around 103 °C.
- glmark2's default suite, off-screen: 49 cold at 64 °C; 34 at 98-100 °C with `stress-ng --cpu 4`
  running, the GPU at 300 MHz. Vendor 6.1, its GPU capped at 498 MHz by our tree, scored 36 in the
  regression's GPU step.

## 2026-11-21 — next2 on the boards' own `cma=16M`

- The full regression on next2, the VOP behind its IOMMU: CMA peak 2.8 MiB.

## 2026-11-20 — next2: a panic's restart stayed dark (recorded 2026-11-23)

- The regression's panic step on 7.3.4-tvb-rk35xx-next2 (`build/validate/regression/2026-11-20/`)
  crashed the box by `sysrq`; it did not come back on its own and stayed dark until the owner pulled
  the power.
- Back at 20:03 box time, its pstore held `dmesg-ramoops-0` (71,266 B, ending in the panic) and
  `console-ramoops-0`; the run then finished, the default kernel restored.

## 2026-11-24 — next2 7.3.6: composite through Esmart2, and the SD card

- Booted once with `tools/validate/boot_once.py`: the menu back on vendor 3.4 s in.
- `display.py composite`, line buffer split `02`: PAL and NTSC keep the colour bars by writeback
  (234,234,234, then yellow, cyan, green, red, blue), VP1 scanning out of Esmart2.
- The SD card the box runs from, at UHS SDR104: `mmc0: cache flush error -84`, then `-110` and
  `-74`, `tried to HW reset card, got error -110`, read and write I/O errors at sectors 0 and
  61079513, and root forced read-only (`emergency_ro`) 3 s in. Vendor 6.1 after: no error, the
  filesystem clean after an orphan cleanup.
- The SD node, factory against next2: `max-frequency` 150 MHz and `rockchip,default-sample-phase` 90
  are the mainline dtsi's own; `rockchip,use-v2-tuning` the translator drops (`none`). The vendor
  tunes SDR104 that way, mainline its own way. Not retried here: this box's root is on that card.

## 2026-11-24 — next2 7.3.6, final testing on the RK3528A

- The next2 regression: `system` (`units.failed` greetd), `screen` (frame 1 of 3 against llvmpipe
  25.6% alike, 6.0 dB; frames 0 and 2 at 67.3 dB) and `display-full` failed. In `display-full` the
  rotation check's `Cluster0-win0` `reflect-y` timed out on its writeback (errno 110), and every
  commit after it failed: `sdr2pq`, pacing (122239 of 122239), `hdmi`, `sinks`.
- greetd: its greeter, `agreety`, exits without a session on vendor 6.1 too, the panel's HDMI
  reading `disconnected` on both kernels: the panel, not next2.
- `display.py` alone on next2: 67 passed, 0 failed; its rotation check 20 times over: 320 passed.
  The timeout needs what ran before it; next, `screen.py` then the rotation check, in order.
- The rotation timeout: `screen.py` then the rotation check, on next2, timed out once on
  `Cluster0-win0` `reflect-y AFBC`, a second run clean. A writeback job's completion counts its
  port's vsyncs; a port disabled with a job pending, or the writeback moved to another port, left
  the job pending for good, and a new job then took its slot, so each later completion signalled the
  one before: `drm-rk3528-vop2-writeback-jobs.patch` ends such jobs and refuses a writeback while
  every slot is pending. No timeout since.
- Still open: `screen.py`, its 6 frames rendered, then the whole display suite: `sdr2pq`'s first
  commit refused (-22) and every commit after it in that process, 35 passed and 9 failed; the suite
  alone, and `sdr2pq` alone after `screen.py`, pass. Not seen on the 3518 or the 3518D.

## 2026-11-25 — random write, vendor against next2 in one hour

- The SD slot (`ffc30000.mmc`) empty, root on the eMMC (`mmcblk2p1`, HS200 at 100 MHz): SDR104
  cannot be retried without the card.
- Regression `fio.rand.write` on next2 today 3.7–8.2 MB/s, against vendor's 9.8–12.4 of 2026-11-20.
  The regression's job (4K, `iodepth=32`, direct, 512 MiB, 30 s), five runs each:
  - vendor 6.1: 5.0 4.1 5.4 4.5 4.4
  - next2 7.3.6, booted once: 8.1 6.7 6.7 6.4 6.9
  - vendor 6.1 after: 5.3 4.8 5.2 4.6 5.6
- The eMMC's random write drifts with its own state, both kernels alike; next2 ahead within the
  hour. Sequential and random read match vendor (88.3, 76.5, 22.4 against 87.6, 76.4, 23.6 MB/s).

## 2026-11-25 — the greeter on next2, with a screen

- next2 7.3.6, booted once; the panel's HDMI `disconnected`, greetd disabled at boot as
  `tvb-desktop` now installs it. Under `display.py`'s synthetic screen (`hdr_sink`, HDMI
  `connected`), `systemctl start greetd`: after 25 s greetd active, labwc and gtkgreet running, 0
  restarts. The greeter's exits needed a disconnected screen, on vendor 6.1 as on next2.

## 2026-12-04 — Debian's FFmpeg 7.1 with our patches

- The `ffmpeg` shadow (`packages/media/ffmpeg`, `patches/ffmpeg/`) installed over Debian's: `ffmpeg`
  and the runtime libraries, `libavcodec-extra61` in place of `libavcodec61`. 18 `rkmpp` and
  `v4l2m2m` decoders, `v4l2request` among the hwaccels.
- `video.py --engine rkmpp --ffmpeg ffmpeg` against the 7.1 trial build's run: equal but for gray
  H.264 4K scaling, `full` before, `broken` now. By hand: both builds and `ffmpeg9` alike, asked for
  540 lines, MPP times the decoder out each frame (`mpp_rkvdec2 … timeout`, `resetting`,
  `reset done`) and FFmpeg exits 69. `full` was the scale check reading the stream's declared size
  from a run that failed; it now reads the exit code. Asked for 2160 lines, it decodes in full.
- 4:2:2 H.264 scaled (9.7 dB) and HEVC 10-bit HDR scaled (no PSNR) read `broken` in every run since
  the first, every build. Onto `docs/todo/video.md`.
- VA suite, `vaapi_test.py` with Debian's `ffmpeg` now the shadow, against the trial build: no
  failure either way, no client slower.
- MPP moved from the extra build into every build, under version 3, so a box gets it with any
  program pulling `libavcodec61`. Installed over `libavcodec-extra61`, which apt removed: 222 cases,
  every verdict as before. The M20's and H313's 1080p cases unchanged.

## 2026-12-08 — the Wi-Fi holes are the Mac's

- 7.3.8, a steady 20 Mbit/s UDP stream (1400-byte datagrams, 60 bursts a second) from the box, 90 s
  a run. To the Mac on Wi-Fi: 4 and 6 holes of 120–179 packets (80–100 ms each), irregular, not
  every 8.5 s as on 2026-12-08's first runs. The 3518 to the Mac: 2 holes of 134–148.
- `iw event -t` on both boxes during the runs: nothing, no scan or roam.
- To the H96 Max M20 instead, on Wi-Fi too: the M2 Plus lost 30 and 65 of 162,000, one to four
  packets at a time; the 3518 none. The large holes are the Mac receiving; its `awdl0` is active.
- The box still links at 40 MHz, 286.7 Mbit/s, where the 3518 links at 80 MHz, 600.4 Mbit/s: same AP
  (74:90:bc:12:33:91, 5200 MHz), country `00`, power save off on both, the same VHT and HE
  capabilities in `iw phy`.
- A fresh association (`nmcli dev disconnect`, `connect`): 40 MHz again, rx 258.0 and tx 286.7
  Mbit/s. Both boxes probe an SV6160LITE and load the same `SWT6621S_NV_SDIO_STANDALONE_FDD.bin`;
  the 3518 on next2 7.3.7, the same driver, links at 80 MHz. Left: the board's antenna or its place.

## 2026-12-08 — an EDID override's reset

- Sought: 2026-12-06's lost EDID, the connector left with fallback modes after an override's reset.
  Not reproduced on next2 7.3.8, the panel attached, in three sequences: the panel's own EDID with
  `on` into `force`, then `reset` and `unspecified`; `display.py`'s `hdr_sink`, a synthetic HDR EDID
  across `status` `off` and `on`, restored with `reset` and `off` then `detect`; and the synthetic
  EDID applied by `status`, undone with `reset` and `unspecified`. Each time the panel's 256-byte
  EDID and its 23 modes came back, within 10 s for the last.
- With the panel attached, `on` into `force` does not read a new override: the connector kept the
  panel's 2256x1504 list. `off` then `on` into `status` did, 1920x1080 and 5 modes.
- Again on the release 7.3.8 with the pre-scale patch, the desktop up: `hdr_sink` gave 1920x1080,
  and its reset gave back the panel's own 256-byte EDID and 2256x1504. Not reproduced.

## 2026-12-11 — the encoder in its power domain

- `board.dtb` with the RK3528 base's `fix` lines, entered by kexec on 6.1.172: `pm_genpd_summary`
  lists the encoder and its IOMMU under `pd_rkvenc`; `mpi_enc_test` encodes 1080p and 8192x8192, no
  reset.

## 2026-12-11 — a Lima hang while streaming, and 105 °C with YouTube and Sunshine

- 6.1.172, the owner playing YouTube in Chromium, jumping between videos, while Sunshine streamed
  the desktop to Moonlight; the VA suite's damaged-stream checks ran beside it. 22:11:59
  `lima job timeout`, `pp task error` on both PPs, then 22:13:08 `mmu command 6 timeout`,
  `resume ip 3 fail`. labwc stayed up drawing black, a new session black too; a reboot brought the
  desktop back. No CPU hotplug in that boot: the SoC stayed under 105 °C.
- The VA suite alone under a full-screen `glmark2-es2-wayland` loop, 25 minutes, its 14
  damaged-stream checks and their rkvdec resets: lima quiet.
- Chromium jumping between four YouTube videos every 8 s, 94 jumps in 1006 s, with Sunshine
  streaming to Moonlight on the Mac: lima quiet, but from 23:07 the system monitor took CPUs 2 and 3
  offline 31 times (`rockchip,temp-offline-cpus = "2-3"` at `offline-cpu-temp = <105000>`). The
  stream alone after: 90 °C; idle, 79 °C two minutes later.

## 2026-12-12 — the encoder's bus interface reset in the tree

- `board.dtb` with the RK3528 base's BIU `fix` lines, by kexec on 6.1.172: the encoder's
  `reset-names` read `video_a video_h video_core niu_a niu_h`; 1080p encodes, no reset.

## 2026-12-12 — The factory `/chosen` dropped from the tree

- The factory `bootargs` never reached the kernel: the live `/chosen/bootargs` is `extlinux.conf`'s
  append alone. Its `driver_async_probe=dwmmc_rockchip,rockchip-drm`, timed by kexec into 6.1.172,
  `systemd-analyze` kernel time: with it 4.00, 4.02, 4.08 and once 5.17 s; without 4.02, 4.04, 4.05,
  4.06 and once 5.29 s. No saving, so it stays out of `BOARD_CMDLINE`, as does
  `drm_kms_helper.fbdev_emulation=0`, which would blank the HDMI console.
- `board.patch` drops `chosen`, as the 3518, 3518d, RK3528 and R69's do. By kexec with `--tree=`,
  then installed and rebooted through U-Boot: `/chosen/bootargs` the extlinux append, `running`,
  HDMI connected, Wi-Fi up, kernel 3.50 s. The box runs this tree; the one before is
  `/var/tmp/board-prev.dtb` on it.

## 2026-12-12 — The USB 3 port's `config error`, rechecked

- 6.1.172, the four boots `journalctl` keeps (15:14 to 19:16 UTC, the last 3 h 53 min up): no
  `config error` line, where it showed at 6.7, 9.1 and 201 s before. A HID receiver sits in the port
  now (`lsusb -t`: bus 1 port 1, `usbhid`, 12M), so the empty port is not rechecked.

## 2026-12-12 — Four combined soaks, no Lima fault

- 6.1.172, `box.py --suite soak --soak 1800`, four runs back to back: Lima MMU faults and job
  timeouts in `dmesg` 0 in each, peak 106.1, 106.1, 105.5 and 105.5 °C. The first three had no Wi-Fi
  load: the box resolves no `.local` name, so `--iperf h96max-3518d.local` never answered and the
  ping stream did not run. The fourth pinged the 3518D by address: 0.0006% lost.
- Against the one fault in three soaks before, four clean runs are about a one-in-five chance, so
  the item stays open.

## 2026-12-13 — 40 MHz on the driver from KickPi's SDK

- Every run on the new driver, chip code `20260307` and either RF table, on 6.1, 6.12 and 7.3.8,
  joined at 40 MHz; the 3518 and 3518D at 80 MHz beside it.
- `iw dev wlan0 scan dump`: the access point offers 80 MHz to both boxes alike (`channel width: 1`,
  centre segment 42, primary 40), the M2 Plus at −33 dBm and the 3518 at −31.
- The driver's boot log matches the 3518's line for line but addresses: SV6160LITE, chip version
  `0x5302`. The NetworkManager profiles differ only in `auth-alg`. The chip picks 40 MHz itself.
- The radio's tree against the 3518's: SDIO at SDR104, 198 MHz, 4 bits, 1.8 V on both; the Wi-Fi,
  Bluetooth and power-sequence nodes alike but for the SDIO pins' drive, `pcfg_pull_up_drv_level_3`
  here and `_level_2` on the 3518, as each factory tree has it. The installed tree with the SDIO
  pins at level 2, entered once on 6.1 by `kexec_once.py --tree`: the pins read as the 3518's (pull
  up, 12 mA, Schmitt) and the link stayed at 40 MHz, −33 dBm. Not the tree.

## 2026-12-14 — 40 MHz beside the 3518

- Both boxes on the baseline, 6.1.172-11, set side by side by the owner: the M2 Plus at 40 MHz, −35
  dBm, rx 258.0 tx 286.7 Mbit/s; the 3518 at 80 MHz, −31 dBm, rx 540.3 tx 600.4. Same access point,
  5200 MHz. Not the placement.
- `iw phy`'s 5 GHz capabilities and `iw reg get` (world domain, 80 MHz allowed at 5170–5250) match
  line for line.
- Both boxes load the same `SWT6621S_NV_SDIO_STANDALONE_FDD.bin`, the stock file byte for byte: the
  RF table is not per board. Left: the M2 Plus's PCB antenna, about 4 dB below the 3518, if the
  chip's firmware picks the width by what it measures. Unproven.
- Closed by the owner: 286.7 Mbit/s is enough for this box.

## 2026-12-15 — the IR keymap on next2

- `rc-h96max-m2-plus`, the next2 keymap the 3518 and 3518D share, held the vendor `ir_key6` bytes as
  they are: each command inverted (power `0xf7` for NEC `0x08`). `rockchip_pwm_remotectl` reads them
  so on 6.1; next2's `gpio-ir-receiver` and the NEC decoder report the command itself, so no button
  could give its key. Found on the H313, whose `rc-h96max-h313` was the same table.
- The 22 inverted back: the table is now the H313's, entry for entry.
- A local 7.3.9 next2 by `kexec_once.py`, Bluetooth blocked so the remote falls back to IR: every
  button its key, power included. Purged after; cold booted to 6.1.172.

## 2026-12-15 — four more combined soaks, the Lima fault closed

- 6.1.172, `box.py --suite soak --soak 1800 --iperf plex`, four runs back to back: Lima MMU faults
  and job timeouts, and IOMMU faults, 0 in each; peaks 105.5, 106.1, 105.5 and 105.5 °C.
- Eight clean soaks since the one fault in three: at that rate, about a 4% chance. The item is
  closed.

## 2026-12-15 — the GPU's core on SCMI

- `board.patch`: the GPU's `core` on `SCMI_CLK_GPU`, `bus` on `ACLK_GPU_MALI`, as the factory tree
  names them; both were on `ACLK_GPU_MALI`, which stops at 498 MHz. The factory table runs 300 to
  800 MHz on `vdd_gpu`; 800 MHz is its own top rate.
- 6.1.172 by `kexec_once.py --tree=`: `gpuprobe.py`'s 1080p draw 28.9 ms, 59.1 on the committed
  tree.
- `box.py --suite soak --soak 1800 --iperf plex`, sampled every 10 s: 108.9 °C at most (106.1 at 498
  MHz), 4 of 182 samples at or past 105 °C, none at the 110 °C passive trip; the GPU at 800 MHz
  throughout, no cooling state raised; no warning, no lima or IOMMU fault, no ping lost.
- `devfreq-ff700000.gpu` is `soc-thermal`'s cooling device on that trip, beside `cpufreq-cpu0`;
  critical at 120 °C. By hand, its states 2, 3 and 4 took the GPU to 600, 500 and 300 MHz (draws
  45.6, 54.1, 68.6 ms); state 1 left it at 800, not 700. The unloaded draw then read 40.2 ms, not
  28.9.

## 2026-12-15 — the Mac's Wi-Fi holes end on channel 149

- The same 20 Mbit/s UDP stream from a wired desktop to the Mac on Wi-Fi, 90 s a run: on the old
  channel (the boxes at 5200 MHz) 3 and 29 holes, 150 packets lost every 12.8 s; so the holes were
  the Mac's receiving, not the boxes' sending.
- The owner moved the router and the Mac to channel 149: two runs, 162,000 of 162,000 each, no hole.
  Every box followed: `iw dev wlan0 info` shows channel 153 (5765 MHz), 80 MHz wide.
- Corrected, the box cool (48 °C), the SCMI tree again: cooling states 1 and 2 give 700 and 600 MHz
  (draws 41.7, 45.5 ms); the earlier "state 1 left 800" was the governor racing the write. The real
  oddity: 800 MHz draws 28.9 ms fresh from boot and 40.0 ms after any lower rate, pinned back to 800
  or not, devfreq and `scmi_clk_gpu` reading 800.

## 2026-12-17 — every remote's keys canonical, on both kernels

- 6.1.172, the normalized `board.dtb` by `kexec_once.py --tree=`: all nine `ir_keyN` tables keep
  their sizes, eight change digest (`0xfb04` was canonical already). The remote's capabilities lose
  `KEY_HOME`, `KEY_PAGEUP`, `KEY_PAGEDOWN`, `KEY_SETUP`, `KEY_F13`, `KEY_REPLY`, `KEY_TEXT` and gain
  nothing: their canonical keys were there already.
- next2 7.3.9 by `kexec_once.py --kernel=`, the next2 tree: `rc0` loads `rc-h96max-m2-plus`, 246
  keys, NEC.
- Wrong turn: the first next2 entry unpacked only `linux-image`'s modules, not the `tvb-*-modules`
  packages. No Wi-Fi driver, so no network, and the released `tvb-base` has no trial guard: the box
  sat unreachable until a power cycle. With the module packages it came up at once.

## 2026-12-24 — a commit refused on purpose: the screen stood, and with labwc `0010` loses a frame

6.1.172. `drmModeAtomicCommit` preloaded into labwc answers `EBUSY` to a real commit, tests left
alone. A window of ours shows an `NV12` video on a plane over a page that draws nothing, a picture
on each frame callback; the kernel's flip events are counted.

| labwc            | Longest gap, none refused | One refused, 10 times | 300 refused in a row       |
| ---------------- | ------------------------- | --------------------- | -------------------------- |
| main, to `0009`  | 17 ms                     | 1506 to 1509 ms       | one try, then none in 15 s |
| the same, `0010` | 17 ms                     | 33 ms, each time      | 54 tries a second          |

- The 1.5 s is where the test stops waiting. In a first run, where it changed one pixel of the page
  in place of taking the video away, the screen did not come back at all in 41 s.
- 300 refused in a row cost labwc 11 % of a core, the video alone 13 %. It plays on after them.
- By reading: `wlr_output_update_needs_frame()` returns at once while `needs_frame` is set, and only
  a commit that succeeds clears it. A video's commit, a capture and the cursor all ask through it.

## 2026-12-25: the next release's packages and 6.1 kernel, whole

6.1.172-0+local by kexec with its own modules, lima `EA4F1AEB`; 31 packages of `4a36d1ae`, FFmpeg of
`f298e50a`, `tvb-va-driver` of `622028fc`, every file by its sum. The screen forced on at 2256x1504.
In 2 h 11 min the kernel logged no GPU error, warning, oops or lack of memory, and 10 times the
Wi-Fi driver's `setup TXBA failed`.

| Check                                  | Result                                                                      |
| -------------------------------------- | --------------------------------------------------------------------------- |
| 30 browsers killed while drawing       | 0 GPU errors; released kernel 30 of 30                                      |
| GPU jobs a second, two pages           | 20 and 43 on both kernels                                                   |
| `gpu.py --gpu lima`                    | pass                                                                        |
| `desktop.py`                           | 80 pass, 1 skipped                                                          |
| `browser.py`, 111 cases                | 107 pass, 4 fail                                                            |
| Browser plays without a break, 31 min  | no fault; in the first 19, all 4K60, 74 to 84 °C, no cooling, memory steady |
| YouTube, longest GPU job, 3 plays each | 1080p under 100 ms; 4K 147, 164, 155 ms                                     |
| Wi-Fi up, 3 rounds                     | 184 to 211 Mbit/s; released 213 to 215                                      |
| Wi-Fi down, 3 rounds                   | 310 to 346 Mbit/s; released 209 to 220                                      |

- The four failures: 10-bit 4K60 at 160 px, HEVC and VP9, 4 to 5 of 60. Filed before, in
  `docs/todo/desktop.md`.
- Skipped: mpv's H.264 4K60, as the engine decodes 43 a second there. Chromium shows the same clip
  at 59 to 60.
- Wi-Fi: one build of the driver on both kernels. The link was 80 MHz wide in the bundle's rounds,
  40 in the released ones, so the two say nothing of the kernels but that neither is slow.
- YouTube in full screen on this 3:2 screen, no trace: 22 of 60 at 1080p, 12 at 4K, by its glow in
  the black bars; hidden, 57 to 60 and 52 to 56. In either order of the two at 1080p.
- The memory held at 666 MHz in place of 786, H.264 4K60 in Chromium: 56.9 to 59.7 of 60 from a
  file, 58.7 to 60.0 at 786; by MSE 59.0 to 60.0 and 59.9 to 60.0. One round each.
- `chromium-gles2` was replaced by `eaaee652`'s near the end: after it the call and H.264 1080p60
  alone ran.
- Wrong turn: a kill test with a light page passed 30 of 30 on the released kernel as well. Only
  with the GPU behind, by three blurred full-screen layers, does a kill leave jobs waiting, and the
  released kernel an error each time.
- Wrong turn: the first kexec ran the released `lima.ko`, as the initrd's `mount` knows `-o bind`,
  not `--bind`. The two kernels share a version string, so only the module's `srcversion` told.
- This ran on the released tree, `a85b13df`. With main's, `e22688a6`, on the same kernel, briefly:
  the desktop, Wi-Fi, mpv's HEVC 4K60 0 of 600 dropped, Chromium's H.264 4K60 30 of 30 cases, 68 to
  75 °C, no fault.
- Not tested: a boot through U-Boot with this kernel, and a real screen.

## 2026-12-25: 4K60 on a 3840x2160 screen

The bundle's packages and 6.1.172 by kexec with main's tree `e22688a6`, the screen forced on by
`edid-qemu-3840x2160.bin`. At rest 60 °C, CPU and GPU idle. No display underrun in 20 minutes of
Chromium's plays.

- mpv, in a window and full screen: H.264, HEVC and VP9, HEVC in 10 bits without a drop in 8 s each;
  VP9 in 10 bits so in a window, full screen not counted. Full screen the video alone is on a plane.
- Chromium, `browser.py --only 4k60`, on screen of 60, from a file and by MSE:

  | Clip         | Full width | Control bar | Full screen | Page       | 160 px     |
  | ------------ | ---------- | ----------- | ----------- | ---------- | ---------- |
  | HEVC         | 59.6, 60.0 | 59.1, 59.8  | 57.0, 59.4  | 58.5, 59.8 | 40.8, 32.7 |
  | HEVC 10 bits | 59.5, 59.9 | 58.2, 58.7  | 56.5, 59.6  | 57.9, 59.8 | 3.4, 2.3   |
  | VP9          | 59.7, 60.0 | 59.1, 59.0  | 56.3, 57.9  | 59.0, 59.4 | 42.5, 46.4 |
  | VP9 10 bits  | 59.3, 59.7 | 57.0, 58.2  | 55.7, 56.1  | 57.2, 58.2 | 3.3, 3.2   |
  | H.264        | 37.6, 34.0 | 31.8, 26.2  | 30.4, 31.2  | 29.5, 28.3 | 59.8, 59.6 |

- H.264 lies on its plane as linear NV12, the others and mpv's H.264 in AFBC. It decodes 50 to 54 a
  second, the CPU 72 % busy against 54 to 59. That the layout is the cause is not proved.
- YouTube 2160p60 full screen, two plays: 28.9 and 24.8 on screen, 56 decoded, the clock at 0.94 and
  0.91, the CPU 89 and 93 % busy, no GPU work to speak of. The film covers the screen.
- Heat: 82 to 92 °C in the plays, up to 101 in YouTube, the CPU at 2016 MHz. The zone's trips are
  the factory tree's, 95, 110 and 120 °C, and CPU and GPU cooling are bound to the 110 one, so
  nothing is to throttle yet.

## 2026-12-25: the next release's regression, and FFmpeg's `0080` and `0081`

- The bundle's 6.1.172 and main's tree, installed: booted by U-Boot 2026.10, no failed unit, lima
  `EA4F1AEB`. `regression.py`, `default`, 57 min: no failure new against 2026-12-20, nine of the
  cursor's gone. Its `rating` line names one mode fewer.
- Warmer: 53.9 °C idle and 77.7 under load, 45.5 and 68.9 then, the box in use all night before it,
  its wait to cool run out at 280 s. The 3518D, too, 52.7 and 68.9 against 45.5 and 61.1. Open.
- FFmpeg 7.1 of `5baf8c68`, linked with our MPP's `0008`, against `f298e50a` with the released MPP,
  on synthetic 1080p clips of 300 pictures:

  | Case                                        | Before                | After                  |
  | ------------------------------------------- | --------------------- | ---------------------- |
  | A client keeping every picture, H.264       | hung with 15 kept     | let go at 15, all 300  |
  | The same, HEVC                              | hung with 15 kept     | let go at 15, all 300  |
  | H.264 4:4:4 160x90, MP4 and raw             | hung in `send_packet` | refused at open, 0.1 s |
  | H.264 and HEVC whole, against software      | alike                 | alike                  |
  | 40 seeks in each, 3 pictures                | not run               | 40 of 40, 40 of 40     |
  | mpv's five 4K60 clips by `rkmpp`, no screen | none lost by decoding | none lost by decoding  |

- Two starts of the regression failed first: FFmpeg's released `-dev` packages pinned the released
  libraries, and the bundle's modules were still mounted, read-only, over the installed ones, so
  `dpkg` stopped half-way. Such a kernel's box is rebooted before a package goes on.

## 2026-12-25: H.264 in AFBC in Chromium, tried

The bundle's packages and kernel, Chromium's 4K60 H.264 clip by `browser.py`. The trial is the VA
driver without its rule that keeps H.264 linear, built with the released MPP; not in.

- On screen of 60, the lowest and the highest of the eight cases larger than 160 px:

  | Screen    | Linear, as shipped | AFBC         |
  | --------- | ------------------ | ------------ |
  | 3840x2160 | 23.5 to 38.8       | 57.9 to 60.0 |
  | 1920x1080 | 59.6 to 60.0       | 59.8 to 60.0 |

- On the 4K screen the CPU is 44 % busy in AFBC, 72 linear.
- The lines, by the writeback, in mpv and in Chromium's page, on both screens: coded 2160, 2176,
  1440 and 1600 lines, cropped below, above and both, 0.0 lines off and none of the cropped ones in
  sight. 2560x1432 on 1920x1080 read 1.3 low by its colours, with a grey first line, and 0.1 by
  luma: the capture's NV12 has one colour for two lines, and the film began at line 3. 1080 and 1088
  stay linear, at most 1 off. The fault of 2026-12-23, a picture lines low, is gone since a surface
  tells its first line.
- Worse: a 160 px player from a file, on no plane, stands from 2.2 s of the clip to 4.0, as the
  driver gives AFBC up at the key frame at 2.0 and H.264 goes on only at the one after. HEVC goes on
  at once. In the ten seconds counted 50 to 52 of 60, linear 60, in four runs. By MSE 60.
- The stand's cause, by the driver's log and Chromium's source, 156.0.8078.129: a file's H.264 has
  its parameter sets put before its first packet alone, so the held key frame has none and the next
  decoder drops it. The converter that patch 12 renews then drops each packet up to a key frame, as
  it never read the file's configuration. H.265 and MSE have them at each key frame.
- Tried: the sets at each key frame, two instructions, and no converter renewed. The small player
  decodes 59.8 a second, no stand, two of two; not in either.
- On the 3840x2160 screen, with both trials: 10 of 10 H.264 4K60 cases, 58.4 to 60.0 of 60.
- Whole, with both trials, at 2256x1504: `desktop.py` 82 pass; `browser.py` all 30 H.264 cases, and
  as before the 10-bit 4K60 at 160 px and the call fail.
- `video.py --suite beside` passes, 24 of 24 with `rkmpp` and with `vaapi`. Its first run called all
  48 broken: it compared no picture where the engine hands out hardware frames, repaired since.

## 2026-12-25: something new over a film alone on the screen, against the last release

6.1.172 of the next release, a 4K60 HEVC film alone in full screen. The bundle's labwc `991e95a7`,
and Debian's 0.8.3-1, which the last release ran, both on the bundle's wlroots and libliftoff.

By the longest gap between labwc's atomic commits in the second after mpv's volume display, by
`strace`, 30 each:

| Screen    | Bundle, median and worst | Debian's, median and worst |
| --------- | ------------------------ | -------------------------- |
| 3840x2160 | 65, 133 ms               | 208, 458 ms                |
| 1920x1080 | 26, 71 ms                | 53, 113 ms                 |

By the display's planes, read from debugfs 82 times a second, the bundle: how long the new thing is
hidden after its first frame in the client's Wayland log, and how often the film's plane goes above
the desktop's:

| Screen    | Film     | New over it            | Counted | Median | Worst  | Film above |
| --------- | -------- | ---------------------- | ------- | ------ | ------ | ---------- |
| 3840x2160 | mpv      | the volume display     | 50      | 49 ms  | 183 ms | 1          |
| 3840x2160 | Chromium | the page's controls    | 35      | 0 ms   | 307 ms | 2          |
| 1920x1080 | mpv      | the volume display     | 50      | 24 ms  | 97 ms  | 1          |
| 1920x1080 | Chromium | the page's controls    | 37      | 12 ms  | 86 ms  | 5          |
| both      | both     | a notification, window | 400     | 12 ms  | 28 ms  | 0          |

- With mpv's own display 2 of 100, both real. The cause was found on the H313: libliftoff's search
  for planes cut short at 16 ms, taken for a refusal.
- Chromium's 2 and 5 are not proven: the test's page hid its bar after 1.5 s, at the end of the time
  watched, and the film then goes back on top rightly. Two such cases traced on the H313 were that.
- The gap counts a commit, not what it shows: a film above the new thing is not in it.
- The planes say whether something lies behind the film, not whether its frame came late.
- For the notification mako ran with `--layer=overlay`: in the session it uses `top`, which labwc
  keeps under a full-screen window, and nothing showed in 1.5 s.
- A trial counts only where the film was alone before: 13 and 15 of Chromium's 50 were not.
- Not measured: Chromium's controls in the last release.

## 2026-12-25: H.264 in AFBC again, on the repaired VA driver

6.1.172, the bundle with `tvb-va-driver` of `c74c77da`. The trial: that driver without its rule that
keeps H.264 linear, and `chromium-gles2` with patch 20, Chromium `c15cd880` for `e4bf2931`, both by
bind mounts.

- 3840x2160, H.264 4K60 in `browser.py`, on screen of 60, the ten cases: 57.6 to 60.0 with the
  trial. As shipped 29.3 to 44.0 in the larger layouts, about 52 decoded.
- 40 seeks each in H.264 clips whose grey names the picture, at 3840x2160: closed groups 40 right,
  open groups 38, at 1080p and 4K. At 1080p the same as shipped, the same two wrong: 357 shows 360
  and 118 shows 120, the next key frame. A seek takes 0.23 s at 1080p and 0.93 at 4K; as shipped
  0.23, and 4K was cut off at 120 s with as many pictures decoded by then.
- (In AFBC, later that day: `docs/va-driver/worklog.md`, "4K jumps in Chromium showed another
  picture".) These seeks ran linear at 4K too: my script started Chromium without the session's
  `LABWC_PID`, by which its settings ask for AFBC. So they test the parameter sets, not a seek in
  AFBC; `desktop.py`'s `seek-at-layout-change` does, but in HEVC.
- 2256x1504: all 30 H.264 cases and the call pass, `desktop.py` 82 pass, none failed.

## 2026-12-27 — the GPU's 800 MHz, short from the first draw

- The todo item reproduced on 6.1.172-tvb-rk35xx — today's build, 6.1.172-0+local, dated by its deb
  and dpkg's log, not by the kernel's timestamp, which carries the source commit's — with the Dec 25
  board.dtb, soc-thermal 48.3–49.5 °C throughout, gpuprobe.py on card1, five draws each: clamped to
  700, 41.76–41.82 ms — the item's 41.7 — and back at 800, 40.02–40.10 — its 40.0.
- The fresh baseline did not come back: from a warm reboot, the first draws read 40.02–40.50 at 800.
  trans_stat shows one transition, 300→800 from the first draw — and that is itself a rate change:
  the boot rate 300, then up, the item's trigger shape. What differs from December may be only that
  the first draw then ran before devfreq had ever lowered the clock. A GPU domain power-cycle (lima
  unbind/bind, pd_gpu off and on) does not clear it: 40.04–40.11.
- Voltage is out: the OPP bins at 800 run 950 mV (default) to 850 (L8), at 700 900 to 825; today's
  PVTM — 1033 at the boot probe, 947 after the cycle, both bin 8 — puts every rate at L8, and
  vdd_gpu measures 851 mV at 800, the same the item read fresh on Dec 15. Same bin, same volts,
  different times. The PVTM sample itself moved by 86 within one bin; if a cold boot restores 28.9,
  that shift is worth a second look, since BL31's PLL tuning is PVT-fed and its measurement timing
  is not the kernel's.
- The rate path, down and up alike — one request each way: devfreq sets only while the GPU is
  runtime-in-use (our patch's guard); scmi_clk_set_rate sends one SCMI CLOCK_RATE_SET carrying the
  rate; the probe-time measurement (SCMI to pvtm-freq, regulator to pvtm-volt, 1.1 ms, one read at
  GRF 0x10018, restore) picks the volt bin; calibrate_opp is skipped, the factory table carries no
  pvtpll-avg-offset. The vendor's clk-pvtpll.c and rockchip_opp_select.c carry nothing for the
  RK3528: the PVTPLL is BL31's. The kernel asks it for the rate and nothing else — the suspicion is
  what BL31 delivers, not yet shown.
- The probe before any patch, on both warm entries — kexec and a plain reboot, lima blacklisted at
  boot, the clk trace on, min_freq held at 800 for the draws: 40 from the first draw on both, the
  item's fresh 28.9 on no boot today. Kexec: the clock inherited 300, the PVTM pair 800 then 300 at
  probe (@183.250, @183.252), the performance governor never triggering an update (every draw 98.6
  ms at 300) until ondemand with min_freq held at 800 raised it (@367.098); the first true-800 draws
  40.03–40.09, 700's 41.77–41.85, back at 800's 40.00–40.09. Plain reboot: the boot clock 498
  deviceless — what firmware leaves, where kexec inherits the last kernel's 300 — the bind's three
  asks 300→800→300 (@252.238–252.243: the node's dts assigns 300 MHz at bind, then the probe
  measures at 800 and restores; the inherited 300 made the first a no-op in the kexec run), a
  further 800 at @255.705 from kworker, the draws 39.92–40.08, then 41.75–41.80 at 700 and
  40.03–40.10 back; pvtm=1040 and volt-sel=8 as Dec 15, temps 47.2–50.1 °C against its 48 — the
  temperature is not what changed. What asked what first is only partly named: the probe's own log
  lines run at 257.19–257.20, after the asks and after the kworker's 800.
- Both runs asked lower rates before the first 800 draw — devfreq starting from 498 or the inherited
  300, then the probe's restore — so neither is the 800-alone run the item's cause needs: what is
  measured is 40.0 from the first draw after lower asks, on both warm entries. What December
  differed in is history: its 28.9 was the first kexec into a tree with the GPU's core on SCMI, and
  no kernel of that power-on had asked SCMI for any GPU rate before it (2026-12-15, "the GPU's core
  on SCMI"); the tree before had the core on ACLK_GPU_MALI. A suspicion, not a shown cause. Next
  probe, without hands: a test tree whose GPU OPP table holds the 800 MHz entry only, so neither
  devfreq's start nor the probe's restore can ask less; plain reboot blacklisted, kexec into it,
  lima loaded by hand, the trace watched for 800 and nothing lower. 28.9 would say a lower rate
  asked through SCMI is what costs the speed; 40 would say the state is older than this boot.
- By-hand notes: a cooling-state write did not move cur_freq until a draw raced it; the min/max
  clamp did. The rebind moved the GPU node from card1 to card2; a boot puts it back.
- The 800-alone run, built as the coordinator specified with one adaptation the criterion forced:
  the gpu node's `assigned-clock-rates` (300 MHz in the tree) asks 300 at bind, so the test tree
  sets that one property to 800 as well — with it, no lower ask has a source. Flagged before the run
  and consented by silence, and the cut's wrong turn to remember: raising the clock at bind before
  voltage had any say is what the coordinator read as the hang's path, theirs as well; the second
  cut leaves PVTM's same-rate ask as the other candidate. The tree from the box's own decompiled
  tree: the table holds opp-800000000 only, the dtc round-trip a fixed point, the diff against
  board.dts exactly the two changes. Plain reboot verified (498 deviceless, no ask), menu restored,
  kexec'd in with the trial word: the test kernel live — single OPP, assigned 800 read from
  /proc/device-tree, clock 498, 0 asks.
- `modprobe lima` at kernel ~60 s: the bind never completed; the box hard-reset at ~130 s with no
  console record — a hang into the watchdog, not the guard (the route was up, its 300 s never
  reached, no guard message anywhere). No last line came out of the kernel and its cause is unknown;
  the trace and the journal tail died with the reset. What the run adds: the direct 498→800 retune
  and PVTM's same-rate 800 ask are paths no earlier run took — every run went 498→300 at bind, then
  300→800 at the probe. Either could be where BL31 wedges; the bind path with one OPP entry is the
  other candidate. Netconsole before the load is the next probe: the last line before silence names
  the stage.
- pstore after the reset held an oops from an earlier kernel today — not the test kernel: in that
  boot lima had been unbound and bound by hand, as a user never does, the manual load at 309 s
  leaving it on minor 2 with a desktop session up. Xwayland at 884.5 s and labwc at 885.1 s, the
  same fault — a paging request at `0003201faa1e03e9`, `dma_release_from_dev_coherent` from
  `dma_free_attrs` — during the reboot sequence, on the local build 6.1.172-0+local. The box
  rebooted fine; seen once; on the rk35xx page as a finding. `console-ramoops-0` of the same reading
  holds four lines — pstore archival at 11.4 s, "watchdog did not stop" at 58.2 s, the Wi-Fi chip's
  power reset at 58.96–59.17 s — reset artefacts only, no bind-stage line in them; whose boot they
  belong to the content cannot say, the kexec transition and a ~58 s death fitting alike.
- The second cut, keeping the normal order: the gpu node's assigned-clocks and assigned-clock-rates
  deleted, the table's pvtm properties deleted so the plain 950 mV applies, the table at 800 alone.
  Built and verified the same way. The run with the captures: journalctl flushed and synced, dmesg
  -n 8, netconsole up and seen on the host before the load; tp_printk is not in this kernel's trace
  options at all, so the asks came through the trace buffer and a cp-plus-sync snapshot loop
  instead. Plain reboot verified as before; kexec in; the test kernel live — single OPP, no
  assigned, clock 498, 0 asks.
- The bind at test time +82 s: one ask, and nothing lower in the whole boot — 82.660756 clk_set_rate
  scmi_clk_gpu 800000000, complete 124 µs later; the log's mod rate = 498000000, the core still at
  the firmware's 498 with no assigned. vdd_gpu measured 948650 µV — the entry's plain 950, nothing
  above. The draws at cur_freq 800000000, temps 51.4–52.0 °C: 39.79, 39.70, 39.76, 39.61, 39.66 ms.
  The 40 branch, not the 28.9, with no lower rate ever asked before the first draw: the sacrificed
  speed was in the state before this boot's one ask. The 0.3 ms under the usual 40.0–40.1 fits the
  voltage — those runs drew at 851 mV's bin, this one at 948–950.
- Two facts the run leaves, and one narrowing. kexec continues the printk clock — the test kernel's
  "Booting Linux" is stamped 163.311569, where the plain reboot left off — while trace timestamps
  start fresh, so the ask at 82.660756 and the bind log at 245.88 are one instant two ways. The
  first cut's hang keeps its unnamed cause, narrowed: this cut kept the single-OPP bind path and did
  not hang, so what is left of the two differences is the assigned-clock raising 498→800 at bind
  before voltage has any say, and PVTM's same-rate path. And the hard reset lost unsynced page-cache
  writes — the probe script scp'd in the first test kernel's era was gone at the rerun; /var/tmp is
  eMMC-persistent, and the gpu800 trees survived because clean-boot eras had synced them.
  Re-uploaded with sync.
- The box is back on the default kernel, verified: five OPPs, no trial or blacklist words, board-id
  h96max-m2-plus. The cold start is a 👤 step on the todo page.
