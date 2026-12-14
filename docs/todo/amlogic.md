# Amlogic boards: what is left

What spans the family's boards.

In order: bugs, a hang, a reset or a wrong picture first, those reproduced before those seen once;
then missing features, the most used first; then performance short of stock or the vendor's.

## Bugs

- [ ] **H.264 on the multi-instance microcode as fast as the legacy one**: on the M20 (`0057`) 1080p
      decodes at 87 fps against the legacy microcode's 116 to 169, and 4K at 26.7 against 30, so a
      4K30 film drops pictures. See the appendix.
- [ ] **`meson-vdec`'s first HEVC decode after idle at its rate**: twice, 51 ms a picture for the
      first 20 seconds and normal after, not from the page cache; a clock or the firmware's load is
      to look at. On a fresh boot with `0041` (no abort) the first 1080p24 HEVC play still drops 230
      of 498, and the next clip, 1080p60, none. Not CMA: on a fresh boot the first two decodes to
      null make 82 CMA allocations each, 103 and 95 ms in all, none over 10 ms, and decode at 116
      and 142 frames a second, well above the clip's rate; the first play's drops come after the
      decoder, at the display's first use, as the overlay's refusal does. Traced on a fresh boot
      (V4L2 QBUF/DQBUF, 19 November): in a bad play the decoder holds most CAPTURE buffers yet gives
      out 7.5 pictures a second, a buffer's round trip 191 to 341 ms at the median, where a later
      play's is 30 ms: the decoder is slow then, not starved by the player, while decoding to null
      right after boot runs at 116 frames a second with its clocks at 500 MHz. The display at work
      beside it, early in a boot, is what differs. A later fresh boot: plays at 120 and 420 s ran 83
      and 41 ms a picture, then straight after one decode to null run to its end 7.3 ms, nothing
      dropped, the same 20 CAPTURE buffers each time. The decode to null ends drained at end of
      stream; the slow sessions came after boot or after plays stopped mid-stream, some leaving
      buffers active on stop (below): that leak, a stop leaving state the next session pays for, is
      fixed by `0042` and retested: not the cause. On the `0042` kernel a play beside the display at
      150 s still ran 61 ms a picture with every commit refused, after a decode to null run to its
      end at 100 s, so that warm-up does not reliably help either. In that play the decoder always
      had input queued (16 on average) and free CAPTURE buffers (25), and gave 6.5 pictures a
      second, with the display not scanning out (2 vblanks a second). No clock, power domain or
      devfreq rate differs before and after a warm-up. Sampled and traced further, the decoder is
      not slow but stalls: full speed for 1 to 3 s, then no interrupt for up to 3.3 s with input
      queued and no CAPTURE buffer free. The player collects pictures, and gives buffers back, only
      as the display shows them, and early in a boot the display gives no vblank. The "Missing L0
      reference" ending each stall is the player's: over 0.5 s behind it skips to the next CRA,
      whose RASL pictures reference what it skipped (fuseamp fixes that). So the decoder is sound
      here; the cause is the display not scanning out after its first mode set, the item below.
      2026-12-08, fresh boots, a 1080p HEVC clip of 960 pictures to null: 8.2 s first, 5.7 s next;
      FFmpeg and the clip read first, 6.1 s then 5.7. A minute idle later, cached: 5.7 s.
- [ ] **VC-1 Advanced profile**: through `tvb-va-driver` 6 of 60 pictures arrive, the rest held or
      refused; `ffmpeg9`'s `vc1_v4l2m2m` decodes the same stream at 18.9 dB Y, `vc1-ap-slices`
      at 17. The fix MPEG had, its picture ended by its own packet, needs multi-instance microcode
      in frame mode: `gxl_vc1_multi` is in CoreELEC's 2025 pack alone, and the vendor tree drives it
      nowhere: its `vvc1.c` is single-instance and stream-fed.
- [ ] **VC-1 and interlaced MPEG-4 decode exact**: SMPTE's SA00040 (176×144) and SA00050 differ from
      software at the bottom of every picture, SA00040's first from row 120; SA10143 (interlaced
      fields) comes out one picture short; interlaced MPEG-4 at 44 dB.
- [ ] **Every VC-1 decode gives its pictures**: on 6.18.66 with `0055`, SA00040 once gave none, in
      the first `video.py` run after a kexec; not in 13 decodes since.
- [ ] **`0040` changes VC-1 conformance nowhere**: on 7.3.7, built with it, VP9 to 3840x2160 and
      MPEG-4 at 1080p pass, as the module built outside the tree did not; VC-1's SMPTE streams have
      no run from before it to compare.
- [ ] **`video.py` on `meson-vdec` without a reset**, on 6.18 and 7.3 alike; the M20's pstore holds
      the record. On 7.3.8 with `0057`, twice: MPEG-2 lockstep, MJPEG drain, no record either time.
- [ ] **No damaged stream hangs `meson-vdec`**: on the M20, with `meson-codecs/0043` the suite's
      damaged 10-bit HEVC still hung it once, about 2 h into a run, and not since in 175 tries; with
      `0045` on 7.3.7, `h264i422:sparse` once, not on its rerun; on 7.3.8, `h264:header` at 1080p
      once, the box silent for about 15 minutes before its watchdog, then 600 damaged decodes
      without; on 6.18.67, `h264i422:dense` once of 25 past its 20 s, the box up; on 7.3.7,
      2026-12-12, `h264:header`, the suite's first case, twice in a row, each reset by systemd's
      watchdog; on 7.3.8 from 2026-12-14's tree, `h264i:dense` after 6 cases passed. With
      `meson-codecs/0067`, 20 rounds of `h264i` at 1080p, no hang; the whole corrupt suite next,
      then `known.conf`'s skip goes. See the appendix.
- [ ] **A clean HEVC decode is bit-exact after any damaged run on 6.18**: once on the M20, late in a
      full `video.py --suite corrupt`, clean HEVC failed 4 of 5 and MPEG-4 once; not reproduced
      since.
- [ ] **HEVC 4K wrong once, then never again**: `hevc_v4l2m2m` on `hevc-4k30.mp4` (Main, B-frames)
      gave 0 of 60 frames right with "Missing L0 reference POC 8, using POC 10/12", after a run of
      VA and native HEVC 4K decodes and speed tests; fresh, and after VP9 4K decodes, 60 of 60 with
      CMA near 400 MB free. When it shows again: the CMA free, the CAPTURE count and what ran
      before.

## Missing features

- [ ] **Pictures in decode order on request**, so GStreamer's va decoders run on the M20:
      `V4L2_CID_MPEG_VIDEO_DEC_DISPLAY_DELAY` 0 in `codec_hevc`'s and `codec_h264_g12a`'s output,
      which the driver decides. H.264 on the GXLX2 hands each picture out once decoded (`0057`).
      Through `tvb-va-driver` today, GStreamer's `vah264dec` times out with no frame and `vah265dec`
      comes out at 6 to 9 dB: GStreamer maps each picture before it feeds the next packet, and each
      sync drains. FFmpeg reading 4K H.264 and HEVC back drains the same way, past its reorder
      delay, and ends after 1 to 9 pictures.
- [ ] **MPEG-4 conceals a damaged picture**: `video.py`'s `conceal` gives 2 pictures of 3 on the
      M20, with the single-instance and the multi-instance microcode alike: a packet whose VOP
      decodes to nothing yields no picture. See the appendix.
- [ ] **MPEG-4 on the multi-instance microcode as fast as the single-instance one**: `0060` decodes
      1080p at 127 to 176 fps on the M20, the old codec 199; a run per packet.
- [ ] **VP9 on `meson-vdec` hands out every picture**: on the M20 a 1080p VP9 stream of 120 pictures
      comes out 119 in about 1 run in 6 through VA and 1 in 30 through `vp9_v4l2m2m`, on 6.18.67 and
      7.3.8, since `meson-codecs/0054`. The ucode misses a frame's header written while it searches
      the VIFIFO; a client that waits on each picture must not stall either. See the appendix.
- [ ] **Keep an Amlogic board's Ethernet address, as `LAN_MAC` is kept on Rockchip.** It is the
      unifykey `mac` slot, encrypted, so only the vendor U-Boot reads it (`keyman read mac`); the
      stock env hands it to Android as `mac=`. Our `aml_autoscript` runs in that U-Boot: read it,
      then `env export -t` `ethaddr` to fixed RAM for `boot.scr` to `env import` in the chained
      U-Boot, which sets `local-mac-address`. ❓ `env export` in this U-Boot; a RAM address neither
      relocates over.
- [ ] **A TV remote's keys over HDMI CEC as input events.** `CONFIG_MEDIA_CEC_RC` cannot be set in
      `meson64` or `meson64-next`: it needs `RC_CORE` built in where `CEC_CORE` is.
- [ ] **`meson-venc`'s H.264 reaches low bitrates**: past QP 45 its stream shrinks no further,
      `testsrc2` 1080p at QP 45 and 51 alike 2.6 to 2.9 Mbit/s, so 2 Mbit/s there comes out at 136
      to 166%. The per-MB QP table takes the value; what holds the size is open.
- [ ] **6-channel LPCM to HDMI**, as the vendor offers it: the I2S encoder takes 2 or 8 channels.
      See the appendix.
- [ ] **HDMI 4096x2160@60 and YCbCr 4:2:0 on request**: mainline `meson` refuses the DCI 4K mode,
      and offers no colour-format property, so a client cannot ask for 4:2:0 to reach 4K60 at 10
      bits.
- [ ] **An underrun count for the VPU.** Without one the rating's 4K60 is unmeasured, and 4K60 NV12
      video is known to glitch. `VIU_OSD1_FIFO_CTRL_STAT` bit 20 moves only when memory is starved,
      but it is no sticky flag: a screen, to tie it to what shows, or the register's documentation.
- [ ] **A DMA engine on the GXL**: `probe.py` finds no DMA channel on the M20; the SoC's DMA block,
      which the vendor's `aml-dma.c` (`amlogic,aml_gxl_dma`) drives, has no mainline driver.
- [ ] **Deep suspend, woken by a remote**: the GXLX2 offers `s2idle` only.
- [ ] **A DRM writeback connector on the VPU's VDIN1 loopback**, so a stream captures the whole
      screen, video planes included, with no GPU copy, as the Rockchip and Allwinner boxes do.
- [ ] **A hardware cursor plane**: the second graphics layer, OSD2, as a cursor plane, if the S905L3
      has one usable; mainline `meson` drives OSD1 only.
- [ ] **A JPEG encoder on the S905L3**: the factory `video_ucode.bin` carries `gxl_jpeg_enc`.
- [ ] **GE2D, the 2D blit and scaling engine**, through V4L2 mem2mem: mainline's `meson-ge2d` drives
      the AXG's only.
- [ ] **The factory microcode our decoder does not drive**: the M20's `video_ucode.bin` also holds
      `gxl_h263` (an H.263 decoder), `gxl_mjpeg_multi` and the AVS builds. Whether `0060`'s
      multi-instance MPEG-4 decodes interlaced and quarter-pel MPEG-4 closer to software.
- [ ] **The crypto engine in full, as the S905X's datasheet lists it**: mainline's `gxl-crypto`
      offers `ecb(aes)` and `cbc(aes)` only, of AES ECB/CBC/CTR, DES/TDES, HMAC
      SHA-1/SHA-224/SHA-256 and CRC. The S905L3 has no public datasheet, and its vendor kernel
      drives no crypto engine at all.
- [ ] **Every decoder the vendor drives on the GXLX2**: AVS and AVS+, AVS2, RealVideo 8/9/10, H.264
      MVC, and VC-1 Simple and Main have no V4L2 driver here. The vendor's chip table gives the
      GXLX2 AVS, MVC and AVS2, and the stock kernel loads `amvdec_real`.
- [ ] **Dolby Vision where the SoC renders it**: the M20's stock lists
      `ro.vendor.platform.support.dolbyvision` true and starts `amdolby_vision`, yet reports
      `vendor.system.support.dolbyvision` false; whether the GXLX2 has the composer and
      display-management cores is open, and Amlogic's driver wants Dolby's `dovi.ko`, which only a
      box's own firmware may supply. Meanwhile `video.py` checks Dolby Vision profile 8.1 as its
      HDR10 base layer and refuses or flags profile 5, whose base is IPTPQc2.

## Performance

- [ ] **The S905L3 decodes HEVC 4K60 for a CPU reader**: 62 fps when the reader skips the CAPTURE
      cache syncs (`V4L2_BUF_FLAG_NO_CACHE_INVALIDATE`, `_CLEAN`), 53 with them (`ffmpeg9`'s
      `v4l2m2m`): the 12 MB invalidate runs in the interrupt thread while the decoder waits. Moved
      to DQBUF it waits on the queue lock instead; completing pictures from a worker would hide it.
- [ ] **VP9 pictures lent in place by `meson-vdec`**: its VP9 CAPTURE queue grants only the 16
      buffers the decoder holds, so `tvb-va-driver` copies every picture out on the CPU. A few above
      its minimum, as its H.264 and HEVC queues take, would let it lend them; CPU only, VP9 4K
      through VA already plays at 99% of native.
- [ ] **The Mali's fragment jobs at full speed after a kexec**: on the M20 they take 4.9 ms against
      1.17 ms after a boot through U-Boot, either kernel, the GPU at 744 MHz both ways; something
      U-Boot sets for the GPU the kernel does not.

## Appendix: MPEG-4's damaged picture

- In `conceal`'s 1080p clip the zeroed 4096 bytes fall inside picture 2's data, its VOP start code
  intact (VOPs at 5816, 115158, 211862; damage 143959 to 148055). Software conceals it; the
  multi-instance ISR takes its `BUFFEROUT_DATA_EMPTY` as a packet with no picture.
- Showing the previous picture again is what VC-1 does for its skipped pictures, through
  `amvdec_mark_last_ts_repeat` and the out queue's spare CAPTURE buffers. It marks the repeat when
  the packet is queued, before the picture it copies leaves; a damaged VOP is known only at its
  interrupt, after that picture may have gone, and MPEG-4 keeps no spare buffer.

## Appendix: CoreELEC's vendor code as the reference

CoreELEC publishes Amlogic's kernel and drivers under GPL-2.0: `linux-amlogic` (`amlogic-4.9-20`,
the stock 4.9.113's generation, and 5.15), `common_drivers` and `media_modules-aml`. None applies to
our mainline drivers as a patch: each gives the register sequences, per-chip data and firmware a
port follows.

| Gap                         | Reference                                                         |
| --------------------------- | ----------------------------------------------------------------- |
| AES CTR, TDES, SHA and HMAC | `common_drivers` `drivers/crypto/aml-{aes,tdes,sha}-dma.c`        |
| The crypto engine's DMA     | `aml-dma.c`, `amlogic,aml_gxl_dma`                                |
| AVS and AVS+                | `media_modules-aml` `drivers/frame_provider/decoder/avs_multi/`   |
| AVS2                        | `.../decoder/avs2/`, on the HEVC core                             |
| H.264 MVC                   | `.../decoder/h264_mvc/`                                           |
| VC-1 Simple and Main        | `.../decoder/vc1/`                                                |
| RealVideo                   | the 4.9 branch, if anywhere; the stock kernel loads `amvdec_real` |
| HDMI 4:2:0, 4096x2160@60    | `common_drivers` `drivers/media/vout/hdmitx20/hw/hdmi_tx_hw.c`    |
| GE2D                        | `drivers/media/common/ge2d/`; `ge2d_reg.h` names the GXLX2        |
| JPEG encoder                | `media_modules-aml` `drivers/frame_sink/encoder/jpeg/`            |
| H.264 encode: CAVLC, CBR    | `.../encoder/h264/`                                               |

`media_modules-aml` `drivers/common/chips/decoder_cpu_ver_info.c` is the vendor's table of what each
chip decodes: the GXLX2, `0x2a`, takes `FMT_VDEC_ALL | FMT_HEVC_VP9_AVS2`, HEVC to level 5.1, 4K on
both cores at 667 MHz.

Deep suspend has no reference: the stock kernel fails it too, "gxbb_pm: get system suspend level
fail!".

## Appendix: what another Amlogic SoC inherits

No board here runs these SoCs, so nothing below is tested: a block is the datasheet's (the S905,
S905X and S905X3's are in `datasheets/`, gitignored), and a driver's reach is its match table in the
`meson64` tree. The family by mainline's names: GXBB (S905), GXL (S905X, S905W, S905D), GXM (S912),
GXLX2 (S905L3, ours), G12A (S905X2, S905Y2), G12B (S922X, A311D), SM1 (S905X3, S905D3). SC2 (S905X4)
matches no driver.

Every chip `vdec` matches (GXBB, GXL, GXLX, GXM, G12A, G12B, SM1) takes the decoder's flow fixes
(`meson-codecs` `0006`–`0042` outside the format tables): drains, seeks, source changes, canvases,
CMA bounds, the IDR and width fixes, the stop that gives buffers back. Every GX and G12 chip takes
HDMI's `Colorspace` (`linux-meson` `0006`, `0007`). The GXLX2's own stay its own: the G12A-class
setup (`0001`), HEVC to 4096x2304 (`0018`), the GXLX2 HDMI match and the encoders.

| Block                                    | SoCs our patches miss      | Size        |
| ---------------------------------------- | -------------------------- | ----------- |
| MPEG-4, MJPEG, VC-1, FBC capture entries | GXL, GXM                   | small       |
| The same with G12-class microcode        | G12A, G12B, SM1            | medium      |
| H.264 and HEVC encoders (`meson-venc`)   | every chip but the GXLX2   | medium each |
| `gxl-crypto`                             | G12A, G12B, SM1            | small       |
| GE2D                                     | every GX, G12 and SM1 chip | medium      |
| HDMI 2.1, Dolby Vision                   | SM1                        | large       |

The format tables hold our codec ports, `0009`, `0010`, `0012` and `0025`, in `vdec_formats_gxlx`
alone, on GXL microcode (`gxl_mpeg4_5.bin`, `gxl_mjpeg.bin`, `gxl_vc1.bin`). The GXL and GXM take
the same microcode; the G12 and SM1 cores need their own. The S905X3's datasheet lists an H.265
encoder to 1080p60 beside H.264's, VP9 Profile 2 to 8K24 and HDMI 2.1, no AV1.

## Appendix: 6-channel LPCM on the AIU

- `AIU_MEM_I2S_MASKS` holds which channels exist in memory and which are read, which could place 6
  channels in an 8-slot frame; the vendor's `audio_hw.c` notes that split mode, the interleaved
  layout mainline uses, has no mask control and needs `0xffff`.
- The vendor's `i2s.c` (CoreELEC `linux-amlogic` `amlogic-4.9-20`) copies 2 or 8 channels only, so
  its 6 channels are an upmix above the driver, in Android's audio HAL.

## Appendix: H.264 on the multi-instance microcode

- A 1080p picture takes the firmware about 8 ms from slice to picture done, against the legacy
  microcode's 5.9 ms a frame; the rest of the gap is a run per packet: the job's yield, the
  hardware's suspend and resume, the firmware's repeated sequence request.
- Traced on 7.3.8, a 60-picture 4K High stream through `h264_v4l2m2m`, a picture every 41 ms: the
  firmware's decode 32 ms (status 1 to 2), the slice set up 1.2 ms, the picture handed out 1.2 ms,
  and 5.7 ms median from a picture handed out to the next chunk in the VIFIFO. Of that, 4.5 ms is
  the yield's round trip through the m2m scheduler and back to the same session; the parser's copy
  0.6 ms, whatever the chunk's size.
- Not yielding while the session is alone on the hardware, the next search started in place, on
  7.3.8 with `0063`: 12, 52, 4 and 12 pictures of 60, each exact, then the watchdog. The resume the
  yield passes through sets up what the next run needs.
- The references stay in the client's CAPTURE buffers: a picture goes out while still one, and no
  picture is decoded into a buffer a DPB slot holds. Amlogic's MMU mode, references compressed in
  the decoder's own memory and the client's picture written by the HEVC core's SAO stage, would keep
  them apart; its firmware, `gxlx2/g12a_h264_multi_mmu.bin`, ships unused.

## Appendix: newer Amlogic microcode

- Builds of the GXL/G12A multi-instance microcode, by payload: the M20's factory pack and ours,
  `v0.2.287de0d` of 2021-01-27; AOSP's `amlogic-tv-modules/media_modules`, Android 12 and 13 TV,
  `v0.2.883bee5` of 2021-04-29; CoreELEC's `media_modules-aml` top-level pack (and its T962D4),
  `v0.4.de.Ifdcbb61.a808511` of 2025-10-15. `gxl_mpeg12_multi`, `gxl_xvid_multi` and
  `g12a_h264_multi` differ in each; the single-instance `gxl_mpeg12`, `gxl_xvid`, `gxl_vc1` and
  `g12a_hevc_mmu` are the same in all.
- The 2025 builds on the M20, 7.3.8, loaded through `firmware_class.path`: H.264 configures, then
  after the restart searches at `0x83` until the watchdog, `mpc` `0x84`, `0xa4` with the vendor's
  `M4_CONTROL_REG` bit 13; MPEG-1/2 lockstep gives 9 pictures of 10, each still late. Neither drops
  in: the 2025 interface is the vendor driver's of that date, not ours.
- The 2025 pack drops the single-instance `gxl_h264`, `gxl_mjpeg`, `gxl_xvid` and `g12a_hevc_mmu`
  for multi-instance and "swap" builds; its `gxlx3` builds are another chip (ID `0x3f`, ours
  `0x2a`). As drop-ins on the M20, 7.3.8, one boot against ours: `g12a_hevc_mmu_swap` for
  `g12a_hevc_mmu`, every HEVC decode, concealment, drain and lockstep verdict the same, rates within
  run-to-run spread; `g12a_hevc` breaks 8-bit HEVC (8.86 dB); `g12a_vp9` holds each lockstep
  picture, breaks DCI 4K, and the box reset once; `gxl_vc1`, the SMPTE results the same to the dB.
  No drop-in gains: what the pack offers comes through `gxl_xvid_multi` and `gxl_mjpeg_multi`, new
  codecs here.

## Appendix: the VPU's writeback

Mainline `meson-drm` exposes HDMI and composite only. The M20's stock system points at a loopback in
the hardware: its tree has a `vdin1` node, IRQ 85, disabled, with a 16 MiB `vdin1_cma` pool that
stock's kernel reserves; `vdin_drv_init` runs at boot, and Android's `screen_control` service, which
records the screen, runs. Which VIU output VDIN1 takes, and in what formats, is unread: the vendor
kernel's `vdin` driver is the next source.

## Appendix: VP9's lost picture

- Bisected by module swap on 7.3.8: through `0053` 0 of 30 each, with `0054` 2 to 7 of 30. A lost
  picture's run has one header interrupt fewer: the ucode never sees that frame's header.
- `0053` and before decode a frame only once the next one is in the VIFIFO: clean, but a client that
  waits on each picture stalls. `0054` decodes at once and hands the picture out on a status poll.
- Tried on 7.3.8, VA: 16 KiB of padding in place of 4 KiB, 3 of 60 lost; the hold restored with a 10
  ms limit, 6 of 60; the same without the early hand-out, 2 of 60. Any decode started before the
  next packet is written can lose it.
- Left: the ucode's frame mode, each frame's size given to the decoder (`HEVC_DECODE_SIZE`) so it
  never searches, as `0057` does for H.264 on the multi-instance microcode.

## Appendix: the damaged-H.264 bus stall

Reproduced on the M20, 7.3.8 of 2026-12-14: `--suite corrupt --only '^h264i-1920x1080$'` hangs it
once in two to ten rounds, always after an H.264 firmware timeout and its abort. `pstore` loses it
across the watchdog reset; `dmesg --follow` over SSH keeps all but the last milliseconds. Each debug
build below ran from `DEBUG_PATCHES`, never shipped.

- No CPU spins: no lockup detector fires, even with `watchdog_thresh=2`.
- The DMC port drains: `amvdec_dmc_close` on `DMC_VDEC_1_GX`, the GXLX2's own bit, never warns.
- No DOS register is touched once VDEC1 is off: a build skipping and reporting such accesses saw
  none in 10 rounds, the 10th hanging.
- The parser is idle at every power-off: 2,211 of them, none waiting.
- With a 100 ms pause after each teardown step, the last mark before a hang is "reset, isolating".
- The stalled path skipped the waits for the firmware CPUs' IMEM and LMEM DMA and their write
  responses, which the vendor's `amvdec_stop` makes in every case, before resetting the CPUs and
  isolating VDEC1. `0067` makes them there too: 20 rounds, 1,400 firmware timeouts and aborts, no
  hang, against one in two to ten rounds before; no wait ever ran out, so the DMA was idle within
  the bound each time.
