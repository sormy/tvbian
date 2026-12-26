# Rockchip on mainline: what is left

What the RK3528 and RK3518 still need on mainline before it replaces the vendor kernel.

On hold until the owner says, like AVS: HDCP (no keys on any box here), VC-1 (no vendor code drives
it) and H.264 MVC (its second view is only for 3D).

Issues are ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high,
medium, low.

## Issues

### High

- [ ] **Two videos at once never hang the RK3528's decoder on next2**: an HEVC stream plays while
      VP9 ones open and close, and one VP9 job is never finished: its player and the HEVC one hang
      for good, and all of `rkvdec` with them until a restart. On the M2 Plus, 2026-12-25: the
      released 7.3.10-1 in round 3 of `video.py`'s `beside` case `1080-as-vp9-closes`, 7.3.11 in its
      first. Traced on 7.3.10-1: the VP9 job starts while an HEVC job is in the link ring, HEVC's
      interrupt is the last, 429 for 430 jobs, and the watchdog never runs. The hung players also
      hold up a `reboot` for minutes: `echo s`, `u`, `b` to `/proc/sysrq-trigger` from a shell held
      open. By the code `media-rkvdec-rk3528-link-queue` lets such a job start and HEVC's interrupt
      cancel the one watchdog both share. By the code two more faults go with it: a context refused
      while the ring was busy is not queued again when it empties, and a run that fails then ends
      HEVC's job, not its own. The repair, `build/tmp/qwen2-fix/out/`, four patches in place of
      ours, parks a job that cannot start, holds one lock over run, interrupt and watchdog, and lets
      STREAMOFF wait for its own jobs. On the HK1, a local 7.3.11, `closes.py hevc vp9`
      (2026-12-26): today's patch hangs within 2 rounds on 3 of 3 boots, the repair runs 60 of 60
      without a wrong picture or a time-out. **A second fault, in both**: an interrupt completes one
      job however many have ended, so with the handler held back 1 to 5 ms two end behind one status
      and the last waits for the 2 s watchdog, 14 to 18 pictures of 120 lost; without the delay none
      in 240 interrupts. Next: each job completed by the status the decoder writes into its own
      table, as the vendor's driver does; then a job made to time out, to stall and to fail, HEVC
      4K60 no slower than 119.6 a second with its pictures equal, 100 rounds, and the same on the M2
      Plus.

### Medium

- [ ] 👤 The 3518 on next2 wakes on its remote: `systemctl suspend`, then a key;
      `systemctl poweroff`, then the power key starts it.
- [ ] 👤 Bluetooth on next2 with a real device: audio streamed and a keyboard on the HK1 and the
      R69-1, now that UART2 has RTS; no H4 errors in the log.

### Low

- [ ] **Writeback on next2's 3518D**: the 3518D refuses every capture with
      `Writeback-1 driver     check failed`, on released 7.3.10 and on 7.3.11 (2026-12-23). The HK1
      on released 7.3.10, entered by `kexec_once.py` from 6.1.172, captures right: `display.py`'s
      `writeback_formats`, `writeback_scale` and `writeback_ladder` pass, 4K60 to 720p60 at the mode
      or 1920x1080, 3840x2160 refused (2026-12-25). Next: on the 3518D, after the release's push,
      `display.py --only writeback_formats` under `drm.debug=0x6`, to name the refusing condition.
- [ ] The H96 Max RK3528 booting with the VOP IOMMU on, which next2's `cma=16M` assumes; the box is
      away.
- [ ] **next2's cluster scale factor without the vendor's calibration**: `vop2_scale_factor` is a
      plain ratio, where the vendor's takes the filter mode, a bilinear-down formula and a 100-step
      calibration (`rockchip_drm_vop2.c`, vendor 6.1 `:3447`-`:3490`). Next: a scaled capture
      against a reference by PSNR at heavy downscales, before and after the vendor's math.
- [ ] **NV15 on the RK3399's RGA in tvb-edge**: the merged kernel keeps our RGA NV15 and leaves out
      megi's `0052`, which implements it too, with another workaround for unscaled 10-bit, and would
      override ours on the RK3528. That drops NV15 on the RK3399, a SoC we have no box for, and
      `0052`'s tolerance of imported buffers larger than the frame. Next: the RK3399's NV15 added to
      our patch, the size tolerance weighed against mainline's checks.
- [ ] **A kexec from 6.12 kills any 7.3 before its console**: on the HK1 (2026-12-20), 7.3.10-1 and
      7.3.9 entered by `kexec_once.py` from 6.12.69-12, from the released 6.12.69-11, and from
      6.12.69-12 built without MMC vendor storage leave no pstore record and the box resets about 90
      s later; from 6.1.172-12, cold or itself entered by kexec, 7.3.10 boots in 15–20 s. Keeping
      out `rk-crypto`, pl330, lima, TM16xx, `dw_wdt` or stmmac changes nothing. On 2026-11-27 the
      regression entered 7.3.6 from 6.12 on the HK1 and the R69-1, so what changed is on 7.3's side.
      It breaks the regression's way into next2, which follows 6.12; a box booting next2 through
      U-Boot never meets it. Next: bisect next2 between 7.3.6 and 7.3.9. The same on the R69-1, the
      3518, the 3518D and the M2 Plus, with 6.12's display unbound first too; its `earlycon` over
      serial would show where it dies.
- [ ] **The screen keeps moving while Chromium plays.** Seen once, 2026-12-17, the 3518D on next2
      7.3.9 by kexec: HEVC 4K60 at 160 px, 0 flips in the 10 s window while Chromium decoded 60.2 a
      second; the page's frame callback never ran. The plays before and after showed 59.5 to 60; no
      kernel or labwc message. Not in its 59 other 4K60 plays on that boot. Again 2026-12-18, the
      3518D on that day's next2 (imports and the Rocket NPU, by kexec), with patch 10's
      `chromium-gles2`: VP9 4K60 `full`, 0.0 shown and the page 0 frames while decoding 59.8 a
      second; Chromium's log clean; 1 of 30 plays. Not on 6.1 or 6.12 in 120 plays that day. Three
      more rounds on that next2: 1 of 90, VP9 `overlay`, the same: 0.0 shown, the media clock at
      0.00x, 59.8 decoded. Both of the day's have the video's clock stopped: the page shows nothing
      because the media time never moves. With Chromium's pipeline, audio and video renderer logs on
      (`browser.py`'s `--vmodule`), 30 more VP9 plays and 120 of every codec (2026-12-18, 23:00): no
      freeze. Low by the owner's call (hard to reproduce). Every play was on that day's next2 build,
      `0418`; next2 has been rebuilt since, and no newer build has been run. Next: those logs from a
      frozen play on the current next2.
- [ ] SDR104 working with the M2 Plus's SD card; the vendor uses `rockchip,use-v2-tuning`.
- [ ] 👤 Esmart regions on a screen: next2's `display.py` regions on the M2 Plus's HDMI show four
      strips, or black as on the vendor kernel; writeback is taken before HDMI's stages.
- [ ] 👤 The analog codec on next2 heard on the M2 Plus's AV jack at 12, 96 and 192 kHz: a clean
      tone, 192 being past the datasheet's 96.
- [ ] 👤 An Ethernet cable on the M2 Plus, on next2: `box.py` throughput with the checksum offloads
      and TSO on.
- [ ] 👤 The M2 Plus's SD card back in its slot, for next2's SDR104 tuning: the card that failed
      there, its root on the eMMC since.

## Features

- [ ] The TV's power key over CEC waking the box, as the vendor's `hdmi_cec_key` does.
- [ ] DDR rate changes that never hang the SoC, and a cooling device on them. BL31 v1.21, rkbin's
      newest, hangs within a few changes on both kernels, so the driver offers the loader's rate
      alone.
- [ ] HDMI audio's SAI clocks kept running between streams, as the vendor's are; whether a stream's
      start is clipped is untested.
- [ ] **next2's cluster windows never prescale chroma**: the vendor's RK3528 cluster table carries
      `vsd_cbcr_gt2` and `gt4` (`CTRL1` bits 30, 31); mainline's leaves them unmapped and writes the
      chroma block only for other windows. Next: a heavily downscaled NV12 picture on Cluster0, its
      chroma against the luma's.
- [ ] **next2's clock subunit built in, for the RK3562 GMAC**: `CONFIG_ROCKCHIP_CSU=m` with
      `CONFIG_DWMAC_ROCKCHIP=y` (`packages/kernel/rk35xx-next2/config/fragment`), so
      `rockchip_csu.h`'s `IS_REACHABLE` stubs the calls Armbian's `rk3562-0005` GMAC adds. Set it
      `=y`; no RK3562 box tests it, a build does.
- [ ] **`display.py`'s AFBC video checks the picture it scales**, a decoder's own AFBC frame of a
      known colour read back by writeback at each size: today it counts underruns and interrupts, on
      an all-zero picture writeback reads as black. See the appendix.
- [ ] A test kernel's boot through U-Boot checked unattended on every board, its default untouched;
      today only the HK1's, picked at U-Boot's menu over its serial console.
- [ ] Every mainline patch sendable upstream as it stands: `patches/linux/tvbian/rockchip`, the
      RK3528 dtsi changes among them, one change each, checkpatch `--strict` clean, each property in
      a binding. Not there yet: PVTM binning, vendor properties, and a cpufreq module that measures
      the GPU. Board trees stay downstream.
- [ ] The RK3528's decoder is reset after a time-out: today only its IOMMU is restored and nothing
      stops the core. Rockchip's node lists three resets, mainline's header has them
      (`SRST_A_RKVDEC`, `SRST_H_RKVDEC`, `SRST_HEVC_CA_RKVDEC`), our tree and driver use none.
      Pulsed only inside the PMU's idle request.
- [ ] No MPP once every Rockchip board runs mainline: video through `rkvdec` and Hantro by V4L2, and
      what exists only for MPP retired: `tvb-va-driver`'s MPP backend and its `libmpp`,
      `patches/mpp`, `patches/wpewebkit` `0001`, and our FFmpeg's `*_rkmpp` decoders.
- [ ] On hold: `regression.py` deploys `tvb-base` built fresh, never an older one over a box's.

## Findings

- `rkvdec`'s watchdog writes the RK3399's interrupt register, 0x004, on the RK3528 too, where our
  register map names nothing at that offset. By reading (2026-12-26); what it does there is not
  known.
- Composite cable detection through the VDAC, which the datasheet lists, low priority: ❌ `0x288`
  follows no cable with `CAB_EN`, or with `CAB_REF` too; the enable sequence is unknown.
- On hold: HEVC on VDPU381 and VDPU382 refused where the SPS carries reference picture sets the
  player did not send (`EXT_SPS_ST_RPS`/`LT_RPS`), as the VDPU383 does; today it runs and decodes
  wrong.
- **rocket keeps a core's slot across unbind and rebind**: `rocket_probe()` puts a core at
  `num_cores` and `rocket_remove()` only decrements it, so on a multi-core NPU (RK3588) unbinding
  core 0 and binding it again overwrites a live core's slot and a second unbind oopses in
  `drm_sched_fini` (Armbian's `rk3588-npu-dvfs-v2`, mail 1, which also stops `rocket_open()` using a
  stale `cores[0].dev`). In next2 since mainline's rocket; the fix rides on the NPU v18 port in
  `adoption.md`, or is ported alone onto v14.
- **Reading the VOP2's whole regmap hangs next2**: reading
  `/sys/kernel/debug/regmap/ff840000.vop-vop2/registers` on the M2 Plus, next2 7.3.10-1, hung the
  box until its watchdog reset it (2026-12-23, seen once). Which register hangs is not measured.
  Next: read the file in ranges to find it, then mark it unreadable in the driver's regmap config.
- **The eMMC host refuses a clock at or below 52 MHz in HS400 once a boot**: on the HK1, next2
  7.3.10 released and local (2026-12-22),
  `sdhci-dwcmshc ffbf0000.mmc: Can't reduce the clock below 52MHz in HS200/HS400 mode`, mainline's
  guard (3009738a855); the eMMC runs on. Its tree has HS400 with enhanced strobe, so which core step
  asks is unknown. Next probe: a stack dump at the guard.
- next2 commits a mode whose HDMI PHY power-on then fails, the link left as it was: dw-hdmi stops
  its setup silently. The encoder's atomic check calls `phy_validate`, but the inno PHY's validate
  only asks whether any pre-PLL row has the TMDS rate, while power-on needs the exact pixel and TMDS
  pair, and `phy_configure_opts_hdmi` carries no pixel clock. One such failure is left in
  `display.py`'s `color_format` run on the HK1 (2026-12-16), its rate not yet known.
- **A decode refused where its buffers would fill the memory**: only 8K on a box under 2 GB (4K
  takes about a quarter of 8K's 1.4 GB); no process is charged a decode's buffers, so the OOM killer
  cannot take the decoder; a stream whose buffers leave too little is refused at allocation instead.
  On the R69-1, next2 7.3.8, 1.4 GB, an 8K decode holding most of it left other processes'
  allocations to the killer, which took a systemd user instance, then `cncjs`'s `node`. Not
  reproduced on the 4 GB HK1, 2026-12-15, swap off: an 8K HEVC 10-bit decode beside a hog left
  `MemAvailable` at 113 MiB, yet a process growing 50 MiB at a time took 2 GiB with nobody killed,
  and a hog first made the decoder's own allocation fail (FFmpeg fell back to software). A refusal
  waits for the R69-1's case reproduced.
- A `TVB_BUILD_DEBUG=1` next2 boots through U-Boot: on the HK1, 2026-12-15, the debug kernel booted
  once by `boot_once.py` stayed dark before its initramfs, where kexec boots it.
- The encoder's ARGB1555 and ARGB4444 sources, as MPP sets them. Each so set stops the SoC's buses,
  the MMC hosts with them, past the watchdog, so both are refused.
- RSA on the engine faster than the CPU's: PKCS#1 SHA-256 signing at 2048 bits, 17.8 a second
  against generic's 36.8 on the HK1, next2 7.3.9 (`box.py`'s `crypto.rsa`, 2026-12-15); 24.1 against
  28.9 on the 3518 when the CRT patch landed. Nothing in next2 signs or verifies with RSA at boot
  (`MODULE_SIG` is off), so its rank costs nothing yet.
- AES CMAC on the engine. On 7.x nothing would reach it: `AF_ALG` binds no asynchronous driver, and
  Bluetooth's SMP asks for a synchronous one.
- PVTM's floor below 10 °C (900 mV). It changes nothing where the GPU shares `vdd_cpu`; on a board
  where the GPU has its own rail, the GPU runs at 875 mV.
- PVTM's per-chip floor (`mbist-vmin`) and OTP's voltage offset (`opp-info`) applied; both are
  no-ops on every chip read here.
- H.264 4:2:2 field pictures (PAFF) tested; no encoder at hand writes them.
- JPEG decode by region, as the datasheet lists; its register is unknown.
- What the GRF memory bits for VDPU2, RGA and VDPP that Android sets do; they stay unset. No open
  source reads them and no TRM is at hand.
- Idle temperature compared with the vendor beside an idle reference box; shelf drift hides the
  difference today.
- 4K HEVC as fast as the vendor's MPP: 8460 µs a frame against 8327 on the 3518, with jobs linked.
  Clocks, every non-address register, the decoder's QoS and the SRAM's choice are the vendor's; the
  buffers' placement in DDR and their IOMMU mapping are what remain.
- On hold: PVTM's GPU bin as the vendor's on the HK1: 813 for L4 against the vendor's 807 for bin 3,
  the boundary at 810, so next2 runs the GPU a step under the vendor's voltage; the CPU matches,
  1415 and 1413 for bin 4. The rail, the method, the moment and the clock are ruled out; the
  PVTPLL's ring setting at the read is not.

## Appendix: decoder link mode

The VDPU382 walks a list of jobs in memory, so a job starts the moment the last ends. Rockchip's
`mpp_rkvdec2_link.c`, its VDPU382 table:

| Table words | Holds                                                      |
| ----------- | ---------------------------------------------------------- |
| 0, 1        | the next table's address; the readback's                   |
| 4–181       | six slices of the register file: 8, 64, 128, 160, 224, 256 |
| 180–221     | what the hardware writes back: 224–235 and 258–287         |

A table is 222 words. The link block sits at the decoder's `link` registers (`0xff740000`):

| Offset | Register                                           |
| ------ | -------------------------------------------------- |
| `0x04` | the first table's address                          |
| `0x08` | the jobs given: a count, bit 31 adding to the list |
| `0x0c` | config done, bit 0                                 |
| `0x10` | jobs decoded; `0x14` jobs given                    |
| `0x18` | link enable, bit 0                                 |
| `0x1c` | the next table's address; `0x00` the interrupt     |

Rockchip's enqueue: an idle block takes count 0, config done, enable, the table's address, count 1,
config done; a running one count 1 with bit 31, then config done. Each table's word 0 already names
the next. The driver keeps one register set and one table buffer per context: a queued job needs its
own of each.

## Appendix: HDR Vivid

The HDR engine in the RK3528's VOP2 gets all its parameters from userspace, through the CRTC's
`HDR_EXT_DATA` blob (`struct hdrvivid_regs` in the vendor kernel's `rockchip_drm_vop.h`). On the
stock Android image the composer fills that blob; nothing on TVBian does.

next2 does SDR to PQ and HLG on every plane, and PQ to SDR on the bottom plane with the engine's
tone table and saturation at identity: a "PQ to SDR" colorop pipeline, the PQ 125 EOTF, a matrix, a
multiplier and the gamma 2.2 inverse. A bottom plane with no pipeline beneath planes mapped SDR to
HDR passes the engine's bypass unmapped.

| File                      | What it is                                                         |
| ------------------------- | ------------------------------------------------------------------ |
| `libhdr_params_parser.so` | version "RKHDRPARSER_0.0.1.0.202304241501", `rkvop_pq_hdrvivid_sw` |
| `hwcomposer.rk30board.so` | the stock composer, a `drm_hwcomposer` fork, which calls it        |

Both come from the 3518D's stock `vendor` partition, `lib/` and `lib/hw/` (aarch64). They are kept
out of the repo, in `build/vendor-blobs/rk3528-hdr/`.

### Known

- **No stored tables.** The library computes every curve at run time: CUVA's basic curve and its
  one- and three-spline segments, in PQ (SMPTE ST 2084) space, sampled into the engine's tables. An
  HDR10 film gets the same curves, their parameters made from its mastering peak, an average of 0.5
  and the display's range. Its only tables are BT.1886 inverse-gamma steps and gamut matrices.
- **Ported.** `src/rkhdrvivid/`'s `rkhdrvivid_regs()` is the library's `hdr_parser`, every mode, bit
  for bit, from the film's metadata (FFmpeg's `AVDynamicHDRVivid` for HDR Vivid), the display's and
  the user's, but for Delta mode 7: there the library uses a stale curve, the port the default.
- **The engine takes it.** On the vendor kernel the image as `HDR_EXT_DATA` and a plane's `EOTF` of
  2 tone-map HDR10 to SDR, read back by writeback; `rkhdrvivid-image` makes it.
- **Loadable on Linux.** glibc loads it given a shim `libc.so` and `libm.so` whose symbols carry
  bionic's version `LIBC`, and a copy whose `DT_INIT_ARRAYSZ` is 0: its one `.init_array` entry is
  an unrelocated null, which bionic skips. It then runs deterministically at log level 0; above
  that, its log formatting overruns a stack frame.
- **Its parameters**, `rk_hdr_parser_params_t`:

  | Offset | Holds                                                          |
  | ------ | -------------------------------------------------------------- |
  | `0x00` | codec metadata present                                         |
  | `0x08` | MPP's metadata chain                                           |
  | `0x14` | Android dataspace when there is none: 0 SDR, 2 HDR10, 3 HLG    |
  | `0x1c` | target display: type, EOTF, primaries, white, min, max         |
  | `0x4c` | user: log level `0x4d`, max Y mode, gamma, S2H ratios, colours |
  | `0x60` | `rk_hdr_reg_t`: type, size, then `struct hdrvivid_regs`        |

- **Its modes.** HDR10 to an SDR display (EOTF 0) is mode 7; to a PQ or HLG display, mode 6. HLG
  content takes mode 4 to a PQ display and mode 5 otherwise.
- **The tone table works on luminance** in linear light and keeps chroma, not per channel; no DRM
  colorop describes it.
- **A possible refusal.** The composer logs "RK3528 TV unsupport HDR2SDR" next to its `gIsRK3528`
  check, so the stock TV image may not do HDR to SDR in the VOP at all. That branch is not yet read.
- **Its input** is MPP's per-frame metadata (`inc/rk_hdr_meta_com.h`,
  `mpp/base/mpp_dec_hdr_meta.c`). Each message is a 32-byte `RkMetaHdrHeader` and a payload. The
  header holds magic 318 (`0x13e`), the size including the header, the message count and index, a
  version, `hdr_format` (5 for HDR Vivid), the payload type (0 static, 1 dynamic) and the codec (1
  for HEVC). The first payload is `HdrStaticMeta`, 19 words: colour space, primaries, transfer,
  mastering display, MaxCLL, MaxFALL. The dynamic metadata follows as the SEI carried it, parsed by
  the library itself (`ParsingDynamicMeta`).

### Plan

A colorop type for a luminance tone map, its curve and a saturation curve as 1D tables, added to
DRM's color pipeline API, then placed in the PQ to SDR pipeline before its EOTF. Its tables come
from the port in userspace, from FFmpeg's `AV_FRAME_DATA_DYNAMIC_HDR_VIVID` or an HDR10 film's
static metadata.

What mainline's drivers expose for HDR, 7.3: no tone-map interface of its own anywhere. AMD and
Intel give the compositor a plane colour pipeline with a 1D LUT (`DRM_COLOROP_1D_LUT`) and a 3D LUT,
and it computes the tone curve from each frame's metadata; Amlogic's meson and the dw-hdmi bridge
pass `HDR_OUTPUT_METADATA` to the sink only. The way in that mimics them: the HDR engine's curves as
a `DRM_COLOROP_1D_LUT` in the "PQ to SDR" pipeline, filled per frame by the player from
`rkhdrvivid_regs()`. Open: whether `HDR_TONE_SCA` scales by luminance, which a per-channel LUT does
not express.

## Appendix: what another Rockchip SoC inherits

No board here runs these SoCs, so nothing below is tested: a block is the datasheet's, in
`datasheets/` (gitignored), and a driver's reach is its match table in next2's 7.3 tree. A change
for one of them lands once a board is here to test it on.

Every Rockchip SoC takes the IOMMU recovery and attach-only, the videobuf2, mem2mem and AFBC format
work, devfreq's resume fix, the PWM regulator, the dw-wdt stop at power-off, BL31's sleep and
virtual power-off, and the DFI counting DDR3. VP1 and the TVE, the Esmart line buffers, cursor and
regions, SDR to PQ and HLG, the FE PHY, PVTM, the DMC, the eMMC taps and the RK3528's measured caps
stay the RK3528's, keyed by its compatible or variant data.

| Block                          | SoCs our patches miss                  | Size         |
| ------------------------------ | -------------------------------------- | ------------ |
| Crypto engine compatible       | RK3588 family, RK3576, RK3562, RK3506J | small        |
| IEP2 compatible                | RK3566, RK3568, RK3588 family          | small        |
| VDPP variant data              | RK3576, RK3572                         | small–medium |
| VOP2 and dw-hdmi opt-ins       | RK3566, RK3568                         | small each   |
| VDPU346, the 4K decoder        | RK3566, RK3568                         | large        |
| `dw-hdmi-qp` colour, depth, 3D | RK3576, RK3572, RK3588 family          | medium       |
| VEPU580 and VEPU510 encoders   | RK3588 family; RK3576                  | large each   |
| NPU                            | RK3566, RK3568, RK3562, RK3576, RK3572 | large        |
| A first bring-up               | RK3562, RK3572, RK3506J                | large        |

The RK3588 family is the RK3588, RK3588S and RK3582. What each takes as it stands, by the match
tables:

- **RK3566, RK3568**: Hantro VDPU2's MPEG-1, MPEG-4, H.263 and recovery; the RGA2 fixes; the VEPU540
  encoder's base; the JPEG decoder's fixes; the whole crypto series, written on its engine;
  dw-hdmi's deep colour, colour format and frame packing once it opts in; VOP2's generic fixes.
- **RK3588, RK3588S, RK3582**: the VDPU381 decoder work (AFBC, VP9, compressed colmv, the SRAM,
  run-next), VDPU381 being its decoder; the RGA2 fixes; the JPEG decoder; VOP2's generic fixes. Its
  NPU is mainline's own `rocket`, not ours.
- **RK3576**: rkvdec's generic patches, its VDPU383 having its own back end; the SAI patches, the
  driver being its; VOP2, the linear Y-mirror patch among them.
- **RK3572, RK3562, RK3506J**: no driver in next2 matches them. The RK3506J has no video, GPU or
  NPU; its SAI and crypto, an RSA PKA among it, need compatibles.

## Appendix: `display.py`'s AFBC picture

- `AfbcPicture` filled with 0x80, every sample alike (limited-range grey, 130): the 3518's Cluster
  plane reads (0, 0, 0) by writeback at every size, while a linear XRGB grey on the same plane
  reads 130. Its header (body after the 518400-byte header, every subblock size 1, uncompressed) is
  not a picture VOP2 shows: a decoder's AFBC frame is the source to use.
