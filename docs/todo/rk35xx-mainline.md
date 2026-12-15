# Rockchip on mainline: what is left

What the RK3528 and RK3518 still need on mainline before it replaces the vendor kernel.

In order: bugs, a hang, a reset or a wrong picture first, those reproduced before those seen once;
then missing features, the most used first; then performance short of stock or the vendor's.

## Bugs

- [ ] **A decode that fills the memory has the OOM killer take the decoder, not a bystander**: a
      decode's buffers are charged to no process, so on the R69-1, next2 7.3.8, 1.4 GB, an 8K decode
      holding most of it left other processes' allocations to the killer, which took a systemd user
      instance, then `cncjs`'s `node`.
- [ ] **`display.py`'s AFBC video checks the picture it scales**, a decoder's own AFBC frame of a
      known colour read back by writeback at each size: today it counts underruns and interrupts, on
      an all-zero picture writeback reads as black. See the appendix.
- [ ] DDR rate changes that never hang the SoC, and a cooling device on them. BL31 v1.21, rkbin's
      newest, hangs within a few changes on both kernels, so the driver offers the loader's rate
      alone.
- [ ] The encoder recovers from a timeout or fault on next2 7.3.9: on the HK1, 2026-12-15, a debug
      build kexec'd from vendor 6.1, `video.py`'s `failure` left the next H.264 and HEVC encodes
      broken, and the HEVC timeout case hung the box. Not yet seen on a boot through U-Boot; the
      3518 passed them on 2026-11-24.
- [ ] A `TVB_BUILD_DEBUG=1` next2 boots through U-Boot: on the HK1, 2026-12-15, the debug kernel
      booted once by `boot_once.py` stayed dark before its initramfs, where kexec boots it.
- [ ] A decoder timeout during `stop_streaming` recovered without a kernel warning. On the RK3528
      link mode's `stop_streaming` waits 2 s for its ring, whose two jobs a watchdog may take 4 s to
      end; no stream found stalls the current series that long. See the appendix.
- [ ] A test kernel's boot through U-Boot checked unattended on every board, its default untouched;
      today only the HK1's, picked at U-Boot's menu over its serial console.
- [ ] next2 entered by kexec from vendor 6.12: today the box resets to its menu's default, on the
      R69-1, the 3518, the 3518D and the M2 Plus; from vendor 6.1 and from next2 it boots. 6.12
      hands over cleanly, its `pstore` console ending at the watchdog's close, no oops; with its
      display unbound first, next2 still resets. next2 dies before its own `pstore`: its `earlycon`
      over serial is the next look.
- [ ] The RK3528 translation's dropped xHCI quirks shown safe with a USB 3 device in the port; the
      boot logo, and `system-monitor`'s floors (PVTM's low-temperature item above).
- [ ] The H96 Max RK3528 booting with the VOP IOMMU on, which next2's `cma=16M` assumes; the box is
      away.
- [ ] HDMI passthrough on next2: the M2 Plus's HDMI card takes IEC958 subframes and plays them in
      real time, yet dw-hdmi sends them as LPCM (`AUD_CONF1` 0x18, `AUD_CONF2` 0x4, not BPCUV with
      NLPCM or HBR): `linux-sunxi/0500` and the I2S side, as the H313 has them; `display.py`'s
      `hdmi audio` checks each transport.
- [ ] SDR104 working with the M2 Plus's SD card; the vendor uses `rockchip,use-v2-tuning`.
- [ ] The TV's power key over CEC waking the box, as the vendor's `hdmi_cec_key` does.
- [ ] A Bluetooth remote's key waking the box, as the vendor's `bt-powerkey` does.
- [ ] HDMI audio's SAI clocks kept running between streams, as the vendor's are; whether a stream's
      start is clipped is untested.
- [ ] The encoder's ARGB1555 and ARGB4444 sources, as MPP sets them. Each so set stops the SoC's
      buses, the MMC hosts with them, past the watchdog, so both are refused.
- [ ] Composite cable detection through the VDAC, which the datasheet lists, low priority: ❌
      `0x288` follows no cable with `CAB_EN`, or with `CAB_REF` too; the enable sequence is unknown.
- [ ] RSA on the engine faster than the CPU's: PKCS#1 SHA-256 signing at 2048 bits, 17.8 a second
      against generic's 36.8 on the HK1, next2 7.3.9 (`box.py`'s `crypto.rsa`, 2026-12-15); 24.1
      against 28.9 on the 3518 when the CRT patch landed. Nothing in next2 signs or verifies with
      RSA at boot (`MODULE_SIG` is off), so its rank costs nothing yet.
- [ ] AES CMAC on the engine. On 7.x nothing would reach it: `AF_ALG` binds no asynchronous driver,
      and Bluetooth's SMP asks for a synchronous one.
- [ ] PVTM's floor below 10 °C (900 mV). It changes nothing where the GPU shares `vdd_cpu`; on a
      board where the GPU has its own rail, the GPU runs at 875 mV.
- [ ] PVTM's per-chip floor (`mbist-vmin`) and OTP's voltage offset (`opp-info`) applied; both are
      no-ops on every chip read here.
- [ ] Every mainline patch sendable upstream as it stands: `patches/linux-rockchip-mainline`, the
      RK3528 dtsi changes among them, one change each, checkpatch `--strict` clean, each property in
      a binding. Not there yet: PVTM binning, vendor properties, and a cpufreq module that measures
      the GPU. Board trees stay downstream.
- [ ] No MPP once every Rockchip board runs mainline: video through `rkvdec` and Hantro by V4L2, and
      what exists only for MPP retired: `tvb-va-driver`'s MPP backend and its `libmpp`,
      `patches/mpp`, `patches/wpewebkit` `0001`, and our FFmpeg's `*_rkmpp` decoders.
- [ ] H.264 4:2:2 field pictures (PAFF) tested; no encoder at hand writes them.
- [ ] Esmart regions seen on a screen; so far only by writeback.
- [ ] JPEG decode by region, as the datasheet lists; its register is unknown.
- [ ] What the GRF memory bits for VDPU2, RGA and VDPP that Android sets do; they stay unset. No
      open source reads them and no TRM is at hand.
- [ ] Idle temperature compared with the vendor beside an idle reference box; shelf drift hides the
      difference today.

## Performance

- [ ] 4K HEVC as fast as the vendor's MPP: 8460 µs a frame against 8327 on the 3518, with jobs
      linked. Clocks, every non-address register, the decoder's QoS and the SRAM's choice are the
      vendor's; the buffers' placement in DDR and their IOMMU mapping are what remain.

## On hold

Not worked on until the owner says, like AVS: HDCP (no keys on any box here), VC-1 (no vendor code
drives it) and H.264 MVC (its second view is only for 3D).

- [ ] HEVC on VDPU381 and VDPU382 refused where the SPS carries reference picture sets the player
      did not send (`EXT_SPS_ST_RPS`/`LT_RPS`), as the VDPU383 does; today it runs and decodes
      wrong.

- [ ] PVTM's GPU bin as the vendor's on the HK1: 813 for L4 against the vendor's 807 for bin 3, the
      boundary at 810, so next2 runs the GPU a step under the vendor's voltage; the CPU matches,
      1415 and 1413 for bin 4. The rail, the method, the moment and the clock are ruled out; the
      PVTPLL's ring setting at the read is not.
- [ ] `regression.py` deploys `tvb-base` built fresh, never an older one over a box's.

## 👤 By hand

- [ ] The FTDI serial adapter on the 3518's console (`/dev/cu.usbserial-BG00WUDY` on the Mac), for
      next2's `earlycon` after a kexec from vendor 6.12, which resets the box before next2's
      `pstore`.
- [ ] The 3518 on next2 wakes on its remote: `systemctl suspend`, then a key; `systemctl poweroff`,
      then the power key starts it.
- [ ] Esmart regions on a screen: on the M2 Plus's panel, next2's `display.py` regions show four
      strips, or black as on the vendor kernel.
- [ ] The analog codec on next2 heard on the M2 Plus's AV jack at 12, 96 and 192 kHz: a clean tone,
      192 being past the datasheet's 96.
- [ ] An Ethernet cable on the M2 Plus, on next2: Wake-on-LAN from deep sleep by a magic packet, and
      `box.py` throughput with the checksum offloads and TSO on.
- [ ] The IR remote on next2, on the M2 Plus: `ir-keytable -t` while every button is pressed, each
      key the canonical one, as on the vendor kernel.
- [ ] The M2 Plus's SD card back in its slot, for next2's SDR104 tuning: the card that failed there,
      its root on the eMMC since.
- [ ] Bluetooth on next2 with a real device: audio streamed and a keyboard on the HK1 and the R69-1,
      now that UART2 has RTS; no H4 errors in the log.
- [ ] The FE PHY's long-cable tuning on a long or poor cable, on next2: a 50 m or worse cable on the
      HK1's Ethernet, then `dmesg | grep "ADC set"` and `iperf3` both ways against 6.1's.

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

## Appendix: a decoder timeout during `stop_streaming`

- 7.3.7 next2 of 2026-11-30, before link mode, on the 3518: a damaged HEVC decode killed at a random
  moment while the decoder stalled, `vb2_buffer_done` warned from `rkvdec_watchdog_func` in 38
  of 150.
- 7.3.8 next2, link mode and H.265 stream errors raised: the same 150 kills, 0 stalls, 0 warnings.
  `fail_next_job` ends a job by the core's own timeout interrupt, not the watchdog, so it cannot
  stall one either.
