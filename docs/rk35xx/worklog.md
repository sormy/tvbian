# RK35xx vendor kernel worklog

The vendor kernel, 6.1: its patches and fixes.

## 2026-11-25 — the watchdog at power-off

- next2's `watchdog-dw-wdt-stop-at-power-off.patch` ported to the vendor 6.1 `dw_wdt.c`, from
  `rockchip-linux/kernel` `develop-6.1`, as
  `patches/linux-vendor-rockchip/watchdog-dw-wdt-stop-at-power-off.patch` in `kernel/rk35xx.conf`:
  the same added lines; the vendor tree has the sys-off API and the optional `pclk`.
  `patch -p1 --dry-run -F0` against the fetched file: clean. Not yet built or tested on a box: the
  HK1's session was building vendor 6.1.
- Built in `kernel/rk35xx.conf` (12 patches) and installed on the 3518 with its own module packages:
  `systemctl poweroff`, then no answer for 328 s, where 6.1 answered again about 80 s after
  power-off before; the strip brought it back. lima loaded with no error and its devfreq present
  (`drm-lima-devfreq-rockchip-opp.patch`, until now tested on the HK1 alone).
- Installing the image reset the menu default to the newest kernel, next2: put back to 6.1 by hand.
- `display.py` reads each writeback format by its DRM layout: vendor 6.1 on the 3518 lists BGR888
  but writes RGB888's byte order, red and blue swapped; it failed before too, misread. next2 passes
  RGB888, ARGB8888, RGB565 and NV12, NV12 within a code of BT.601.
- `screen.py` at 4K on the 3518: vendor 6.1 captures 3840x2160 whole, and a capture now and then
  holds the frame before, the GPU's in one run, llvmpipe's in another (99.92 % of bytes the same
  over three frames that recolour every triangle). next2 captures at half and passes, twice.

## 2026-12-06 — warm reboots: the stranded box closed

- The todo's "a warm reboot strands a box" blamed a watchdog count carried over a reboot; no log
  shows one. The strands came from a box running its root from SD, the SD and SDIO cards failing
  their first init after a reboot, since fixed in the trees.
- The regression's reboot steps on the 3518, 3518D, M2 Plus, HK1 and R69, every kernel, 71 runs: 330
  warm reboots, 330 back.

## 2026-12-08 — the GPU after a kexec: Lima's MMU reset before its DTE test

- The HK1, 6.1.172 kexec'd into 6.12.69: `gpmmu dte write test fail`, error -5, no render node;
  binding again fails the same. `lima_mmu_init()` writes `DTE_ADDR` and reads it back before the
  MMU's first hard reset, in `lima_mmu_hw_init()`: the MMU is as the kernel before left it.
- `drm-lima-mmu-hard-reset-before-the-dte-test.patch`, on 6.1 and 6.12: the hard reset first. The
  same 6.12, the module rebuilt with it: Lima probes, `renderD128`, `glmark2-es2-drm` `build` 130
  fps on the Mali-450 by a synthetic screen. 6.1.172 kexec'd into 6.1.172: stock fails the same, the
  patched module probes, `renderD128`.
- The M2 Plus, next2 7.3.8 kexec'd into 6.1.172: stock fails the same, and so does the patched
  module: its hard reset reads `DTE_ADDR` 0, the test write still lost, as from an unpowered GPU.
  Not the power domain: the PMU reads it on and not idle. next2's tree gives the GPU `SRST_A_GPU`,
  which mainline Lima asserts on runtime suspend; 6.1's tree names no reset, so its Lima never
  releases it. Fixed on next2's side, below.

## 2026-12-08 — vendor writeback's 24-bit format as the byte order it writes

- The 3518, 6.1.172, `display.py --only writeback_formats`: `BG24` failed, red and blue exchanged;
  `AR24`, `RG16`, `NV12` passed. The engine's "BGR888" mode writes blue first in memory, DRM's
  `RGB888`, as mainline's table already lists it.
- `drm-rockchip-vop2-writeback-rgb888.patch`, on 6.1 and 6.12: `formats_wb` and the mode's mapping
  say `RGB888`. 6.1.172 and 6.12.69 rebuilt, each image entered by kexec: `RG24`, `AR24`, `RG16`,
  `NV12` pass.

## 2026-12-08 — a damaged VP8 header no longer hangs an MPP decode

- The 3518, 6.1.172: `video.py --suite corrupt` through MPP, `vp8:header` broken in 3 of 3 runs, one
  decode in 25 never ending; the kernel reset the VDPU2 cleanly each time. The process ignored
  SIGTERM: every thread waited on a condition variable, MPP's parser and HAL among them.
- MPP logged the damaged key frame's `decoder_frame_header err ret -1007` (its start code), zero
  strides set on a slot, then `mpp_buffer_get ... size 0`: the key frame counted as found before its
  header parsed, so the frames after it were set up at 0x0 and waited for a 0-byte buffer. A stream
  with its key frame dropped hung stock MPP too: the parser set a packet's end of stream only on a
  frame it decoded, so no EOS frame came.
- `patches/mpp/0003`: the key frame counts once it parses; the end of stream is set before parsing.
  `mpi_dec_test` from MPP 1.1.0 and with `0003`: the hanging file and the keyless one killed at 30
  s, then ending with their EOS frame; the clean clip's 3 frames both.
- FFmpeg rebuilt on the patched MPP (7.1.6-0+deb13u1~0+local), run beside the installed one by
  `LD_LIBRARY_PATH`: the hanging file exits at once (234, nothing decoded) where the installed one
  is killed; `corrupt` for VP8 passes 3 of 3; the 1080p VP8 decode passes, 59.8 fps.

## 2026-12-09 — H.264 Constrained Baseline through `rkmpp`

- `video.py --suite profile`, a new suite: H.264 encoded as Constrained Baseline, Main and High,
  each read back. The 3518 on 6.1, `rkmpp`: `-profile:v 578` refused, "Profile 578 is not one MPP
  encodes", our `0063`; asked Baseline (66), MPP wrote a stream read back as Constrained Baseline.
- `0063` in `patches/ffmpeg` and `patches/ffmpeg9` takes Constrained Baseline as MPP's Baseline. The
  3518, FFmpeg 7.1 rebuilt: 6.1 and 6.12.69 `rkmpp` pass all three, 45.6 dB; `vaapi` over MPP all
  three, 54.2 dB. 6.12.69 by kexec from 6.1 had no render node (`gpmmu dte write test fail`, the
  build before the Lima fix); booted once through U-Boot, `vaapi` passed.

## 2026-12-09 — HDMI writeback after composite: the test's teardown

- The 3518, 6.12.69: HDMI writeback passed, then after `display.py composite` every capture failed
  with EINVAL, at full size and half. DRM's debug:
  `[CRTC:117:video_port1] enabled/connectors mismatch`. The composite teardown set `ACTIVE` 0 but
  kept VP1's mode, so VP1 stayed enabled with the writeback connector alone; detaching the writeback
  after it failed, unchecked, and every later commit moving the writeback was refused.
- `display.py`'s composite teardown now turns the CRTC off whole, `MODE_ID` 0, and takes the
  writeback off in the same commit. The same box after it: `AR24`, `RG16`, `NV12` pass after
  composite (`BG24` waits for the RGB888 patch in this kernel). Not a kernel fault; its todo goes.

## 2026-12-10 — writeback as a stream's capture

- `display.py --only writeback_stream`, new: the video plane full screen, written back to NV12 each
  frame for 120 frames, each committed at the last flip while the one before is written back, a luma
  ramp checked at 64 points. M2 Plus, 6.1.172: 2256x1504 (the panel's EDID, RGB output) 59.6/s,
  every point right; 3840x2160 and 1920x1080 (the synthetic screen, YCbCr output) 59.6 and 59.4/s,
  every writeback done a frame later, 11 of 64 points off.
- The writeback takes the full screen at 3840x2160: Rockchip's `max_output` of 1920x1080 is held
  only against the writeback connector's own modes, not its framebuffer.
- Waiting for each writeback's fence before the next commit halves the rate: a writeback is done a
  frame after its commit.
- A decoder's 4K HEVC frame, AFBC (`0x800000000000041`, pitch 5760) and linear, each on the Cluster
  plane and written back to NV12: 60 of 64 points equal, 4 at the clip's centre differ, not
  explained. `display.py`'s synthetic AFBC picture of uncompressed superblocks comes back black, and
  MPP's AFBC headers do not hold plain body offsets.
- On YCbCr output (`overlay_mode[YUV]`), an NV12 video plane comes back as 16 + code × 219/255:
  limited range compressed again. RGB planes there are right (`writeback_formats` NV12 passes). The
  writeback copies the blended picture unconverted (`r2y`, `y2r` off), so the compression is in the
  blending; whether HDMI shows it too is not yet known.

## 2026-12-10 — writeback by format, size and scale

- `display.py`'s new writeback ladders on vendor 6.1.172 (the build of 2026-07-29), 3518D and HK1:
  `AR24`, `RG16` and `NV12` right at 720p to 1080p; `BG24` red and blue swapped at every size, which
  `drm-rockchip-vop2-writeback-rgb888.patch`, built since, offers as `RG24`. At 4K, `RG16` and
  `NV12` right, the 32- and 24-bit formats part black.
- Scale: any width at or below the mode's, height full or half; 3/4, 1/4 and 1/8 of both refused,
  twice the mode refused. Every `NV12` capture taken was right.

## 2026-12-11 — H.264 4K60 at 25 Mbit/s decodes past real time

- M2 Plus, a synthetic H.264 High 5.2 3840x2160 60 fps stream at 25.6 Mbit/s, 600 pictures,
  `ffmpeg -benchmark` to `null`, three runs each: 6.1.172, `h264_rkmpp` 89.6 fps, VA driver 88.7 to
  88.8; 7.3.8 next2, VA driver 82.3 to 85.4, `v4l2request` 85.4 to 85.6. The todo's 43 fps, from 21
  November with no measurement in a worklog, does not reproduce; the item is closed.

## 2026-12-12 — MJPEG through `mjpeg_rkmpp` (FFmpeg `0076`, `0077`)

- Our FFmpeg had no `mjpeg_rkmpp`; MPP decodes JPEG on `jpegd` (`/proc/mpp_service/jpegd` on the M2
  Plus and the 3518).
- First cut, MJPEG added to the decoder list alone: every clip hung to the 60 s kill. MPP's
  `mpi_dec_test` drives MJPEG through its advanced path: each packet brings the frame it decodes
  into, `KEY_OUTPUT_FRAME` in its meta.
- Second, with that frame: "Get no buffer from input packet". `mpp_put_packet` copies a packet
  without an MPP buffer into plain memory, which the JPEG path cannot read; a packet on an MPP
  buffer goes in as it is, held until its picture is done and handed back as `KEY_INPUT_PACKET`.
- Third, both: 3 pictures from each clip, but a 300-picture clip stopped at 8. MPP does not count
  the JPEG packets it holds in `MPP_DEC_GET_STREAM_COUNT`, so the send loop ran ahead and the
  16-buffer group ran dry, two buffers a picture. Capping JPEG packets in flight at
  `INPUT_MAX_PACKETS` fixed `-f null`; a PSNR filter holding hardware pictures for the slower
  software ones still lost 26 and 1 of 300 in two runs. The group's cap is left off for MJPEG, whose
  buffers are all ours: five runs after, 300 of 300, 76.74 dB each.
- MPP's YUV444SP was refused as an unsupported format; `0077` hands it out as `NV24`, the chroma
  pitch twice the luma's. MPP's YUV411SP (`0xe`) and YUV440SP (`0xd`) have no DRM format and stay
  refused. MPP also refuses FFmpeg's own 4:2:2 and 4:4:4 JPEGs, whose vertical sampling factors are
  doubled (2x2:1x2:1x2): "Unsupported YCbCr Format"; libjpeg's factors decode.
- M2 Plus, 6.1.172, against FFmpeg's software decoder: 48x48 65.9 dB, 1080p 76.8, 4K 77.5, 4096x4096
  79.6; libjpeg 4:2:2 76.4, 4:4:4 77.3, gray 82.2. `video.py --engine rkmpp --only '^mjpeg'`: decode
  passes 48x48 to 8192x8192, conceal and every corrupt case pass, 4:1:1 refused, scale `full`. 300
  pictures of 1080p: 224 fps and 0.5 s of CPU, software 59 fps and 5.3 s. 4K: 64 fps.
- 3518, 6.1.172: the same PSNR at every size and sampling, 300 of 300; 4K 66 fps. FFmpeg 9's build
  of both patches gives the same numbers there.

## 2026-12-12 — MJPEG encode through `mjpeg_rkmpp` (FFmpeg `0078`)

- MPP encodes JPEG at fixed quality, `jpeg:q_factor` 1 to 99. `0078` takes `-q:v` as FFmpeg's MJPEG
  does, `103 - 3q` as `mjpeg_v4l2m2m` (`0033`); no rate, no global header, full range only. Without
  `-q:v` MPP keeps its own start: 76 MB for 300 1080p pictures, 64.6 dB.
- The first build failed to apply: `0078` was written over `9999`, which the series applies after
  it. It is now written against the code before `9999`, and `9999`'s `rkmppenc.c` hunks after it.
- MPP warns `qf_min 0` and `qf_max 0` out of range when they are left unset; `0078` sets 1 and 99,
  as `mpi_enc_test` does.
- M2 Plus, 6.1.172, 300 pictures of 1080p decoded in software against the source: `-q:v 2` 52 MB
  51.7 dB, `10` 21 MB 37.4 dB, `31` 11 MB 29.7 dB. 600 pictures from memory: 166 fps and 2.2 s of
  CPU; FFmpeg's software MJPEG 53 fps and 43.7 s. `video.py --suite encode`: 1280x720 to 8192x8192
  pass at 49.5 to 51.8 dB, 16384x8640 refused; 4K 13.0 fps.
- 3518, 6.1.172: the same sizes and PSNR, 4K 11.9 fps; 16384x8640 skipped for memory. FFmpeg 9's
  build: the same sizes, 158 fps from memory. Its own PSNR run read a worst picture near 24 dB at
  every quality; the same files measured by FFmpeg 7.1 have none below 50.6.
- Pictures from `h264_rkmpp`, DRM PRIME at video range, are refused at the filter graph: FFmpeg
  cannot convert them to the full range the encoder takes.
- `video.py --suite input`'s gray read `broken` for every encoder on every box, chroma 9.7 dB. The
  colour source was encoded with `-pix_fmt gray`; no encoder takes gray, so FFmpeg converted the
  colour picture to NV12 and compared it with a gray reference. The input is now the picture in its
  own format: gray passes on `h264_rkmpp`, `hevc_rkmpp` and `mjpeg_rkmpp`, and every format's PSNR
  rose from about 35 to 43 to 49 dB.

## 2026-12-12 — VC-1 and RealVideo through MPP

- MPP 1.1.0, the pinned tag, has decoders for AV1, AVS, AVS2, H.263, H.264, HEVC, JPEG, MPEG-2,
  MPEG-4, VP8 and VP9 (`mpp/codec/dec/`); none for VC-1 or RealVideo. The RK3528's datasheet lists
  VC-1 SP/MP/AP as on hold and RealVideo not at all. `/proc/mpp_service/supports-device` on the M2
  Plus: VDPU2, VDPU2_PP, RKVDEC, AVSPLUS_DEC, RKJPEGD, RKVENC, IEP2, VDPP. Both are ➖ on the RK3518
  and RK3528A.

## 2026-12-12 — AVS and AVS+ through MPP: tried, not shipped

- A `cavs_rkmpp` decoder, FFmpeg's CAVS mapped to MPP's AVS+ where `mpp_check_support_format` finds
  it, AVS elsewhere. M2 Plus, FFmpeg's FATE `cavs/` samples: `avsplus-1080i-testcard.ts` 4 pictures,
  `avsplus-awq-qp-clip.ts` 2, `guangdian-aec-cif.avs` 8, `jizhun-wp-cesi.avs` 6, no decode errors
  and nothing in `dmesg`. FFmpeg's software CAVS decodes none of them, so no PSNR.
- `jizhun-lowdelay-broadcom.avs` stalled in 5 of 5 runs, the file repeated 20 times too: the AVS+
  engine decodes the first picture (`irq 0x00001100`, no parse or reference error), then MPP hands
  out nothing. `mpp_dec_debug` `0x1`, `0x2` or `0x40` let it decode 4 pictures; `0x10`, `0x20`,
  `0x80` do not.
- `cavs.mpg`: no slice start codes after its picture headers, an early test stream. MPP's parser
  marks a picture valid only at a slice, so it parses headers and never outputs; FFmpeg waits.
- Not shipped: a decoder that hangs on a conforming stream fails the never-hang rule. The engine
  stayed usable after each stall.

## 2026-12-12 — The scaled picture only for 8-bit 4:2:0 (MPP `0005`)

- M2 Plus, 6.1.172, `video.py --suite scale` at 3840x2160 before: `h264422` 9.7 dB; `h264gray`
  broken, `rk_iommu ff740800.iommu: Page fault ... of type write` then `mpp_rkvdec2 ... resetting`;
  `hevc10hdr` broken, an NV15 picture handed to a PSNR download it cannot take.
- MPP's `vdpu382_setup_down_scale` puts the scaled picture at 1.5 times the luma whatever the
  format; vdpu383 and vdpu384 size it per format. `0005` clears the thumbnail flag and the enable
  for anything but 8-bit 4:2:0, the datasheet's ½ downscale.
- After: `h264422`, `h264gray`, `hevc10`, `hevc10hdr` full size, no fault or reset in `dmesg`;
  `h264` 67.0, `hevc` 65.35, `vp9` 66.35 dB scaled. Gray and 4:2:2 asked for 1080 lines decode
  bit-exact against FFmpeg's software decoder. `video.py` checks `hevc10hdr` by frames, as `hevc10`.
- 3518, the same build: `h264` 67.0, `vp9` 66.35 dB scaled; `h264422`, `h264gray`, `hevc10hdr` full
  size; no fault or reset.

## 2026-12-12 — Wide HEVC encodes: MPP's extra line buffer short (MPP `0006`)

- Reproduced, 10-frame `hevc_rkmpp` encodes at 40 Mbit/s, worst frame's PSNR against the source.
  3518, 6.1.172: 6144x3456 garbled in 5 of 6 runs with FFmpeg 7.1 and 6 of 6 with FFmpeg 9,
  7680x4320 6 of 6, 5.5 to 16 dB. M2 Plus: 6144 clean, 7168 1 of 6 and 7680 2 of 6 garbled. No
  encoder error or reset in `dmesg`.
- MPP gives the vepu540c HEVC encoder an extra line buffer past 3072 wide, `(w / 32 - 91) * 26 * 16`
  bytes; vepu510 and vepu511 round theirs to 256 bytes. Upstream's `develop` is unchanged.
- Doubled, the 3518 encoded 6144 and 7680 clean in every run. Filled with a pattern and read back,
  the engine writes the buffer contiguously to whatever end it is given, so the write extent does
  not give its need; it uses none below 3840 wide.
- The need, by raising the size until three encodes came out clean: 6144 wide garbles at +192 bytes
  and is clean at +224; 7168 and 7936 garble at 101% and are clean at 102%. A round-up to 256 bytes
  fixed 6144 and 7680 and left 7168 and 7936 garbled. The engine's motion search splits a fixed RAM
  between search rows and width, in steps, which fits a need that jumps unevenly with width.
- `0006` doubles the buffer, at most 137 KiB at 8192 wide. 3518, FFmpeg 9: every width from 3328 to
  8192 in steps of 256, 16:9, three encodes each, all clean, worst frame 37.78 dB. M2 Plus, FFmpeg
  7.1: 6144, 7168, 7680, 7936 three each, all clean.

## 2026-12-12 — VDPU2's MPEG limit is 1920x1088

- MPP's MPEG-2 and MPEG-4 parsers refuse a picture past 1920x1088, and so does our FFmpeg's
  `rkmppdec` (`ffmpeg/0031`). Both lifted in an experiment build, the M2 Plus on 6.1.172, 10
  pictures of each, `mpeg2_rkmpp` and `mpeg4_rkmpp`: 1920x1088 no reset; 1936x1088, 1920x1104,
  2560x1440 and 3840x2160 a `mpp_vdpu2` reset on every picture, `reset done` each time, the box
  fine. The datasheet's 1080p is the engine's limit; nothing past it reaches the kernel today.
- Experiment patches removed, MPP and FFmpeg rebuilt without them.

## 2026-12-12 — VDPU2 refuses MPEG-2 and MPEG-4 past its size, in the kernel

- The M2 Plus, 6.1.172, MPP's and FFmpeg's 1080p checks lifted in a throwaway build, 10 pictures a
  clip against software: MPEG-2 and MPEG-4 at 1920x1088, 1360x1536 and 1024x2032 decode at 73.7 to
  74.7 dB; 1936x1088, 1024x2048, 1920x1104 and 1360x1552 reset the engine on every picture. The
  limits are VP8's: 120 macroblocks wide, 127 high, 8160 in all.
- `video-rockchip-mpp-vdpu2-rk3528-vp8-past-its-size-refused` extended to MPEG-2 and MPEG-4 and
  renamed `…-rk3528-past-its-size-refused`. Test `Image`s by `kexec_once.py --kernel=`, 6.1.172 and
  6.12.69, the same clips plus VP8 1920x1088 and 1936x1088: at the limit every picture as before;
  past it every picture refused (`past the engine's 120x127, 8160 in all`), no reset. MPEG-2 still
  hands out a garbage picture after a refused job, as MPP does for any failed one.
- The experiment patches removed, MPP and FFmpeg rebuilt without them.

## 2026-12-12 — a refused MPEG-2 job's picture marked: MPP `0007`

- The M2 Plus, 6.1.172 with the VDPU2 size refusal, by `kexec_once.py --kernel=`. MPP's and FFmpeg's
  1080p checks lifted in a throwaway build, `mpeg2_rkmpp` read back, 10 pictures a clip.
- Without `0007`: 1936x1088, 1920x1104, 1024x2048 and 1360x1552 each 10 pictures refused by the
  kernel and 10 handed out, `errinfo` 0; 1936x1088 at 5.1 dB against software.
- With `0007`, the same clips: none handed out, each picture marked and dropped by FFmpeg ("Received
  a errinfo frame"), no engine reset. 1920x1088, at the limit: 10 of 10 at 74.7 dB, as before.
- The experiment patches removed.

## 2026-12-12 — the USB2 PHY's deferred probe without the VBUS warning

- The M2 Plus, powered by DC, its network over SDIO. Each kernel entered by `kexec_once.py` from a
  cold boot with `fw_devlink=permissive`, which lets the PHY probe before its supplies; a kexec from
  a kernel itself entered by kexec hung, and the watchdog brought back the default.
- 6.12.69 installed: the probe deferred on its own at boot, on the host port's `phy-supply`, and
  warned at `core.c:2411 _regulator_put` from `devm_phy_consume`. With
  `phy-rockchip-inno-usb2-supplies-before-vbus`: the same deferral, no warning, `vcc5v0_otg` on with
  its one user, the USB receiver enumerated.
- 6.1.172 does not defer at boot. Forced, each step marked in the log: the PHY and `vcc5v0_host`
  unbound, the PHY bound alone. Installed: its deferral warns at `core.c:2439 _regulator_put`.
  Patched: it defers with no warning.
- Unbinding the PHY warns at `_regulator_put` on both, the OTG VBUS put still on: the removal path,
  another item. Unbinding a regulator in use warns too; only this forced test does that.

## 2026-12-12 — lima no longer wedged by a job timeout or a reload

- The M2 Plus, no desktop running. Timeouts forced with `lima`'s `sched_timeout_ms=10` and a heavy
  `glmark2-es2-drm` scene; recovery read by `glmark2 --validate` on `build` (its `shading` and
  `texture` fail validation on a healthy Mali-450 too).
- The installed 6.1.172-9 predates the tree's `lima` fixes: a reload fails
  `mmu gpmmu dte write test`, and two timeouts leave `mmu command 2` and `6 timeout`, `resume ip`
  failed and runtime PM in `error`, every render blank: the wedge seen twice in use.
- The tree's `lima` passes the DTE test on a reload, then fails `devfreq` init with `-EBUSY`
  (`opp/core.c:2580`): next2's OPP fix, missing from 6.1 and 6.12. With
  `opp-leave-a-table-outliving-its-user-as-new` on both, `lima` loads three times running, each
  rendering, no warning.
- The timeout wedge is the PP core hard-reset with its bus still busy. Upstream's `a9da58c86e3b`
  stops the bus first; 6.12 has it, 6.1 not. On the patched 6.1, a fresh boot each: without it the
  first burst of timeouts wedged the GPU; with it, five bursts, 60 timeouts, `build` validated after
  each. 6.12 recovered from 53 timeouts.
- 6.1 still lacks upstream's spurious-timeout check and 10 s job limit: a todo.

## 2026-12-14 — H.264 4:2:2 MBAFF refused through MPP

- On the R69-1, vendor 6.1, `video.py`'s `h264i422` at 1080p decoded `broken` through `h264_rkmpp`,
  chroma wrong as on next2 before its refusal.
- `ffmpeg/0079` and `ffmpeg9/0079`: `rkmppdec` reads the SPS in the extradata at init and refuses a
  stream with `chroma_format_idc` 2 and `mb_adaptive_frame_field_flag` on the RK3528, next2's own
  condition; FFmpeg then falls back to another decoder. A stream without extradata goes through.
- The H.264 cases again: `h264i422` at 1080p `refused`, the other 34 as before.

## 2026-12-14 — the vendor writeback refuses rows it cannot pack

- `display.py`'s new `writeback_unpacked`, an NV12 capture 1128 wide, on the R69-1, vendor 6.1:
  taken and sheared, the quadrant pattern wrong at both corners checked, with its pitch packed at
  1128: the RK3528's writeback writes 1120-pixel rows, 1128 rounded down to 16.
- `drm-rockchip-vop2-writeback-packed-rows`: on the RK3528, a width no multiple of 16, or a plane's
  pitch other than its packed row (`drm_format_info_min_pitch` of the plane's own width), refused.
  Its first form took the frame's width for NV12's chroma plane and refused every NV12 capture.
- 6.1.172 and 6.12.69 by `kexec_once.py --kernel=`: `writeback_unpacked` refused (errno 22), every
  writeback format and scale as before, 31 of 31. A first 6.1 run started from 6.12, whose kexec
  resets the box, and ran the default kernel instead.

## 2026-12-14 — a writeback whose FIFO filled fails

- The HK1, 6.1.172, `AR24` captures five times each at 3840x2160: right to 3456x2160 at 30 Hz, then
  1 to 2 of 5; at 60 Hz part black from 3072x2160. `RG16` and `NV12` right at every size. No size
  limit: the share grows with size and rate.
- `WB_UV_FIFO_FULL` and `WB_YRGB_FIFO_FULL` fired 24 times in that run; the driver only logged them.
- `drm-rockchip-vop2-writeback-overflow-fails`: a FIFO-full marks the capture, which completes with
  `-EIO`. `display.py` reads the fence's status and counts a capture failed so as refused.
- Its first form set the mark in `vop3_sys_isr` alone: 6.12 refused, 6.1 still wrong, as there
  `vop2_isr` completes the capture. A second set it after `vop2_wb_handler` ran: refused only a
  vblank late. The third sets it as `vop2_isr` reads the interrupts.
- The third, by `kexec_once.py --kernel=`: 6.12.69 none of 100 wrong; 6.1.172 one of 140 wrong.
  Writeback formats, scale and unpacked checks 33 of 33 on both.

## 2026-12-14 — vendor 6.12 reads the identity domain as a Rockchip one

- 6.12 parks a detached IOMMU in the static `rk_identity_domain`, a bare `iommu_domain`.
  `rk_iommu_shutdown`, `rockchip_iommu_enable` and `rockchip_iommu_disable` cast it to an
  `rk_iommu_domain` and read `opt_ops` 16 bytes before it. By the build's `System.map` that is the
  `missed` and `flags` of a printk ratelimit state, `_rs.2`: zero until it drops a message, then a
  pointer the call goes through.
- `6.12/iommu-rockchip-identity-domain-is-no-rk-domain`: the three skip the identity domain, as
  `rk_iommu_suspend` does.
- The HK1, 6.12.69 by `kexec_once.py --kernel=`: three 1080p H.264 decodes through `h264_rkmpp`, no
  IOMMU error, `dmesg` as the unpatched 6.12's. A kexec from it to 6.1 still resets the box, as
  before: not this.

## 2026-12-14 — 6.1's lima keeps a long GPU job

- Vendor 6.1's lima resets a job at 500 ms and lacks upstream's check for a job that finished while
  its timeout ran; 6.12 has both upstream changes.
- The HK1, 6.1.172, `glmark2-es2-drm`'s `effect2d` with a 9x9 kernel on a forced 1080p screen:
  `lima job timeout`, `pp task error` on both PPs, twice in 8 s.
- `6.1/drm-lima-spurious-timeouts` (upstream `53cb55b20208` and `d8100caf40a3`, on 6.1's handler,
  which masks the core's interrupts already) and `6.1/drm-lima-increase-default-job-timeout-to-10s`
  (`9e5690a16fc2`, as upstream wrote it).
- The built `lima.ko` loaded in place of the installed one: 9x9 at 2968 ms a frame, 13x13 at 15329
  ms, no lima line in `dmesg`.

## 2026-12-14 — a YUV plane starts at limited range

- The HK1, 6.1.172, `display.py --only writeback_stream`: 11 of 64 points off the NV12 ramp, code 58
  back as 66, 16 + 58 x 219/255. The plane's debugfs summary: `color-range[Full]`, `y2r[BT.709_F]`;
  the test sets no range.
- `vop2_atomic_plane_reset` resets the state to BT.709 full range, though `COLOR_RANGE` declares
  limited as its default. Through an RGB overlay a limited picture's luma goes unexpanded.
- `drm-rockchip-vop2-yuv-plane-limited-range-by-default` drops the full-range reset. 6.1.172 and
  6.12.69 by `kexec_once.py --kernel=`: `writeback_stream` 0 of 64 off, the compose, blend, planes
  and writeback checks 38 of 39, `blend: None` failing as on the unpatched 6.1.
- Through a YUV overlay, the HDMI output at `color_format` `ycbcr444` (`overlay_mode[YUV]`,
  `YUV8_1X24`), 3840x2160: the ramp exact, 0 of 64 off, on the unpatched 6.1.172 as on the patched
  one. The M2 Plus's YUV-overlay compression is not this.

## 2026-12-14 — VDPU2 refuses MPEG-1 past its size, in the kernel

- MPP 1.1.0's `mpi_dec_test` built with its MPEG-2 parser's 1920x1088 check lifted; MPEG-1 goes
  through that parser. The HK1, 6.1.172, ten pictures a clip from `ffmpeg -c:v mpeg1video`, read
  back against FFmpeg's software decode.
- 1920x1088, 1360x1536 and 1024x2032: 10 pictures, 72.3 to 72.5 dB, no reset. 1936x1088, 1920x1104
  and 1360x1552: 22 engine resets, 0 or 1 picture. 1024x2048: 10 pictures at 11.8 dB and no reset.
  The limits are VP8's: 120 macroblocks wide, 127 high, 8160 in all.
- `video-rockchip-mpp-vdpu2-rk3528-past-its-size-refused` takes `VDPU2_FMT_MPEG1D` too. 6.1.172 and
  6.12.69 by `kexec_once.py --kernel=`: at the limit as before; past it 11 refusals a clip
  (`past the engine's`), no reset. That MPP lacks our `0007`, so it still hands out the refused
  pictures.
- MPP's H.263 parser takes the standard sizes alone, 16CIF its largest: no H.263 picture past the
  engine's size comes through MPP.

## 2026-12-14 — the vendor writeback refuses composite

- The HK1, 6.1.172, `display.py composite`: PAL's capture black, NTSC's a constant `(0, 77, 0)`, as
  on the 3518: the engine writes nothing of VP1, the composite output.
- `drm-rockchip-vop2-writeback-composite-refused`: on the RK3528 a writeback of VP1 refused at its
  atomic check. 6.1.172 and 6.12.69 by `kexec_once.py --kernel=`: both standards' captures refused,
  composite's mode set as before; HDMI's writeback formats, scale and stream as before.

## 2026-12-14 — a "None" plane blended without its pixel alpha

- The HK1, 6.1.172 and 6.12.69, `display.py --only blend_check`: an interface plane of (200, 100, 0)
  at alpha 128 over the video came back (255, 112, 0) in the "None" pixel blend mode, pre-multiplied
  and coverage right. `vop3_setup_alpha` took the format's alpha in every mode, "None" read as
  pre-multiplied.
- `drm-rockchip-vop2-blend-none-ignores-pixel-alpha` leaves a "None" plane's pixel alpha out, the
  bottom layer's and the layers' above. 6.1.172 and 6.12.69 by `kexec_once.py --kernel=`: "None"
  (200, 100, 0), every blend, compose, planes, stream and cursor check passing, 11 of 11.

## 2026-12-14 — the vendor kernels bind crypto and the video tunnel; OP-TEE's node disabled

- The 3518, the 3518D and the HK1 on 6.1.172 alike: the GPU bound, crypto and `rkvtunnel` left
  unbound, OP-TEE's probe failing with "api uid mismatch", `mtd_vendor_storage` deferred.
- Crypto: the RK3528's `rockchip,crypto-v4` is the vendor v3 driver's, `CRYPTO_DEV_ROCKCHIP_V3`, off
  in our config. On, with the crypto self-tests: 30 algorithms registered on 6.1.172 and 6.12.69,
  every self-test passed, AES, DES, SM4, GCM, SHA-1, SHA-224, SHA-256, MD5, SM3, HMACs and RSA.
- `rkvtunnel`: `CONFIG_ROCKCHIP_VIDEO_TUNNEL` off; built as a module it binds on both kernels,
  `/dev/rkvtunnel`.
- OP-TEE: our U-Boot's FIT carries no OP-TEE, as next2's translation already says. A `fix` in the
  vendor base disables the node in every RK3528 tree; with it no OP-TEE probe runs on either kernel,
  and `drivers.unbound` no longer counts it.

## 2026-12-14 — vendor storage on the eMMC alone

- `mtd_vendor_storage` stayed deferred on every RK3528 box: the MTD backend waits for SPI flash no
  box has. `CONFIG_ROCKCHIP_MTD_VENDOR_STORAGE` off. The HK1, by `kexec_once.py --kernel=`: no
  deferred device on 6.1.172 or 6.12.69; 6.1's `/dev/vendor_storage` there and opening.
- 6.12.69, installed or built, has no `/dev/vendor_storage`: its series dropped the eMMC backend,
  `sdmmc_vendor_storage.c`, that 6.1 has. A todo.

## 2026-12-14 — the M2 Plus's YUV plane levels, rechecked

- The M2 Plus, installed 6.1.172, `display.py --only writeback_stream`: 11 of 64 points off, code 58
  back as 66, through an RGB overlay (`RGB888_1X24`) with the plane at full range: the full-range
  default `drm-rockchip-vop2-yuv-plane-limited-range-by-default` fixed.
- The patched 6.1.172 by `kexec_once.py --kernel=`: 0 of 64 off through the RGB overlay at 60 Hz and
  through a YUV overlay (`color_format` `ycbcr444`, `YUV8_1X24`) at 120 Hz.
- The installed 6.1.172 through that YUV overlay: 0 of 64 off as well. The earlier report of the
  compression on a YUV overlay does not reproduce; its numbers are the RGB overlay's.

## 2026-12-14 — vendor 6.12's GPU after a kexec, and `screen.py`

- The HK1 on the installed 6.12.69-9, entered by kexec: lima's probe fails, "gpmmu dte write test
  fail", `-5`; with no GPU, `screen.py` finds no XRGB8888 GBM config and stops.
- That package predates `drm-lima-mmu-hard-reset-before-the-dte-test`. Today's build's `lima.ko` in
  its place binds the GPU, and `screen.py`'s 1080p frames match llvmpipe's, 100%, 67.3 dB; its 4K
  frames do not, 0.7% alike, as on 6.1, on an image without the writeback overflow fix.

## 2026-12-15 — VDPU2's H.263 limit cannot be reached

- Aim: the H.263 size refusal in `video-rockchip-mpp-vdpu2-rk3528-past-its-size-refused`, measured
  first. The engine's H.263 mode is 2 under MPP and under next2's Hantro alike.
- MPP 1.1.0 takes baseline H.263 alone: no source format past 16CIF.
- The HK1, next2 7.3.9 by `kexec_once.py --kernel= --tree=`, with a debug patch lifting MPEG-4's
  1920 width box and 8160-macroblock area. First try: only the kernel's modules installed, not
  `tvb-aic8800-modules`; the box came up with no Wi-Fi, its only network, and needed a power cycle
  (strip port 0). With the radio's modules too it came up.
- Baseline H.263 at 352x288 decodes in hardware. FFmpeg's `h263p` at 352x288 and 1920x1088 fails the
  hwaccel's init: `-debug pict` shows slice-structured mode (`SS`) and `rnd:1` on every stream, and
  `0019`'s check refuses both. Even at 30000/1001 and all-intra.
- The HK1 back on 6.1.172 through U-Boot; no next2 files left on it.

## 2026-12-15 — vendor 6.12 reads vendor storage from the eMMC

- `develop-6.12` has neither `drivers/soc/rockchip/sdmmc_vendor_storage.c` nor
  `drivers/mmc/host/rk_sdmmc_ops.c`, nor `this_card` in `drivers/mmc/core/block.c`, which the second
  reads the eMMC through; its Kconfig lost `ROCKCHIP_MMC_VENDOR_STORAGE`. `develop-6.1` has all
  three.
- `6.12/soc-rockchip-mmc-vendor-storage`: the three from `develop-6.1` as written there, and
  `CONFIG_ROCKCHIP_MMC_VENDOR_STORAGE=y` in `rk35xx-next.fragment`.
- The 3518D, from 6.1.172-9 by `kexec_once.py --kernel=` into a local 6.12.69 with
  `tvb-swt6621s-modules`: `/dev/vendor_storage` present, "vendor storage:20190527 ret = 0"; items 1
  to 5 read through `VENDOR_READ_IO` byte for byte as on 6.1 (the serial, 14 bytes; the LAN item,
  12; Wi-Fi, Bluetooth and item 5 absent on both), `wlan0` `fe:fd:fc:c4:f3:27` on both.
- The 3518D back on 6.1.172 through U-Boot; no 6.12 files left on it.

## 2026-12-15: the RK3528's crypto engine given damaged input on next2

- 7.3's `AF_ALG` refuses every asynchronous driver (`AF_ALG_CRYPTOAPI_MASK` masks
  `CRYPTO_ALG_ASYNC`), whatever `crypto.af_alg_restrict` says; lifting that sysctl lets only the
  CPU's drivers bind. `box.py`'s `crypto.damaged` reports such a driver as not run.
- The keyring still reaches RSA: `rsa-rk2` refuses an operand past the modulus, a wrong digest
  length, a short output and a forged signature, then signs exactly.
- A `TVB_BUILD_DEBUG=1` next2 with `CRYPTO_SELFTESTS_FULL=y`, kexec'd on the HK1 from 6.1: all 27
  `rk2` drivers report `selftest: passed` after 100 fuzz iterations each against the generic
  drivers. `ccm-aes-rk2`'s comparison was skipped: `ccm_base(ctr(aes-lib),cbcmac-aes-lib)` is
  unavailable.
- A wrong turn: GNU `sed -i ''` on the host left the conf unedited, and the first debug build had no
  full self-tests; read the built `config-*` before booting one.

## 2026-12-15 — the cursor over an AFBC picture, by writeback

- The smear seen on the M2 Plus in Chromium, the cursor over a full-screen video, sought where
  writeback can see it: `display.py` `cursor_over_afbc` on the HK1, 6.1.172, a 1080p synthetic HDMI
  screen. An AFBC XRGB8888 quadrant picture scaled full screen on plane 124 (the one taking AFBC),
  the cursor plane at three places, inside two quadrants and at the top, opaque and transparent but
  for a band through its middle: the cursor and 34 samples along its row each side all right.
- A first run failed at x 952, 8 px from the quadrant border, where the scaled picture blends two
  colours; the samples now keep a step clear of each quadrant's edges.
- So the mixer's output holds no smear, AFBC under the cursor or not: what is left is the HDMI path
  or the screen.

## 2026-12-16 — An AFBC picture shrunk 8× on 6.1 holds without underrun

- The question (`docs/todo/desktop.md`, "A video at 160 px on 6.1 without a display underrun"): a
  1080p AFBC video on Cluster0 shrunk 8×, 1920x1080 to 240x135, underruns in some plays on the M2
  Plus.
- The vendor's `vop2_setup_scale` (`develop-6.1`): the RK3528's Cluster windows scale down bilinear,
  with the averaging pre-filter, since AFBC cannot skip lines (`gt2`/`gt4` are for linear buffers).
  At 1080 to 135 lines it sets `vsd_avg4`, so every source line is still fetched.
- The HK1, 6.1.172, forced to 2256x1504p60 with `edid-boe-2256x1504.bin`: a static 1920x1088 AFBC
  picture of uncompressed superblocks, the worst case for bandwidth, held 10 s on Cluster0 at the
  top left, shrunk 2× to 7× three times each and 8× (240x136) five times: no underrun in any. 1088
  to 135 lines, past 8×, is refused (`max_downscale_factor` 8).
- So the fetch rate alone is in reach. What a playing video adds: the decoder's writes beside the
  fetch, and a new AFBC picture each frame. A kernel refusal at 8× is not warranted.
- The M2 Plus's underruns go on past a pause (decoder idle, picture still); its desktop is a
  full-screen 2256x1504 ARGB layer on Esmart0 over the video; DDR held at 786 MHz (from the desktop
  session). On the HK1, the same layout, a transparent full-screen ARGB8888 plane over the 8× AFBC
  picture on Cluster0: 4×, 6× and 8×, three holds each, no underrun; 8× five more times with a GPU
  draw loop (`gpuprobe.py surface mesh`) beside it, no underrun. VOP clocks are the same on both
  boxes (`aclk_vop` 498 MHz, `dclk_vop0` 235.7 MHz at this mode).
- Not reproduced off the M2 Plus. What the HK1 hold lacks: the decoder's real, compressed AFBC
  frames, a 1080-line source crop (8.0×, where 1088 to 136 is the same ratio), and that board.
- The M2 Plus itself, 6.1.172 at 2256x1504, its session stopped: the 1920x1088 AFBC picture on
  Cluster0 at 8× alone five times, and under a transparent full-screen ARGB8888 plane at 8× (five),
  6× and 4× (three each): no underrun in 16 holds. The underrun needs what only the playing session
  has: the decoder's real AFBC frames or the compositor's commits around them.

## 2026-12-16 — 4K60 in 10 bits on 6.1 is behind the vendor's own properties

- `display.py --only deep_colour` on 6.1.172 failed at 4K60: max bpc 10 gave 8-bit RGB. The vendor's
  `dw_hdmi_rockchip_select_output` takes the format from its `color_format` property, RGB by
  default, and 10 bits only where that format fits; 10-bit RGB at 4K60 does not.
- With `color_format` `ycbcr420` (4:2:0 only past HDMI 1.4's rate) and `color_depth` 30-bit, the M2
  Plus and the HK1 send 4K60 as 10-bit 4:2:0 (`TX_INVID0` 0x0b, `VP_PR_CD` 0x50) and 1080p60 as
  10-bit RGB. The check now sets them where the connector has them; both cases pass on both boxes.

## 2026-12-16 — AFBC rotation by 90 and 270 on 6.1: the directions were swapped

- `display.py --only rotation` on the HK1, 6.1.172: Cluster0's `rotate-90` and `rotate-270` on an
  AFBC quadrant pattern were accepted and read back by writeback as the other one: rotate-90 showed
  rotate-270's picture and the reverse. DRM turns counter-clockwise; the window's bits clockwise.
- `drm-rockchip-vop2-rotation-counter-clockwise` sets each bit from the opposite DRM rotation; the
  AFBC transform offsets already follow the bit set. With it, by `kexec_once.py`: all 17 rotation
  cases pass, rotate-90 and rotate-270 AFBC whole and cropped included.
- BG24 writeback passes on this kernel (`writeback_formats`); 3D frame packing goes out as one 2D
  picture, 1080 active lines of 2205, no 3D payload.

## 2026-12-16 — Frame-packed 3D on 6.1

- The vendor VOP2 doubles a frame-packed mode's CRTC timings and the connector offers the modes, but
  the vendor dw-hdmi timed its output from the mode's own lines (1080 active of 2205 at 1080p24),
  and it drops the vendor InfoFrame for any HDMI 2.0 sink, the 3D structure with it (payload 0).
- `drm-bridge-dw-hdmi-frame-packing` (6.1) takes the vertical timings from the CRTC's for such a
  mode and sends the vendor InfoFrame for a 3D mode to any sink. The HK1 by `kexec_once.py`:
  1080p24, 720p60 and 720p50 frame packing 2205 and 1470 active lines, payload 64; rotation 16 of 16
  beside.

## 2026-12-17: next2's writeback refuses rows it cannot pack

- `drm-rk3528-vop2-writeback.patch` now refuses a width not a multiple of 16 and any plane's pitch
  other than its packed row, as 6.1's and 6.12's `drm-rockchip-vop2-writeback-packed-rows` do.
- The M2 Plus, 7.3.9 by `kexec_once.py` from 6.1.172: `writeback_unpacked` (1128 wide) refused,
  errno 22; `writeback_formats` takes AR24, RG24, RG16 and NV12 at 1920x1080, right.
- `writeback_stream` in the same boot, no session running: 4 of 4 runs 40 failed, 2.9 a second, as
  before this change.

## 2026-12-17: Armbian's fixes checked against our boxes

- Armbian's `rk-6.1-rkr7.2` turns off `hdmi-codec`'s capture (`fb1076328`), as an advertised HDMI
  capture made PulseAudio's playback mono. On the M2 Plus, 6.1.172: `arecord -l` lists no capture
  device on any card, `rockchip,hdmi` included. Nothing to take.
- next2 7.3.9, the M2 Plus by `kexec_once.py`: `rkvdec` took its clocks with
  `devm_clk_bulk_get_all_enabled()`, holding them from probe. Armbian's
  `media-rkvdec-clocks-runtime-pm.patch` (Igor Velkov) leaves them to runtime PM. With it,
  `clk_hevc_ca_rkvdec`, `aclk_rkvdec` and `hclk_rkvdec` still read enable count 1, prepare 2, idle:
  another consumer, named by the codec's node, holds them, while the `vdec` power domain reads
  `off-0`. HEVC 1280x720 through `v4l2request` with it: 60 of 60 frames identical to software.

## 2026-12-18 — the vendor 6.1 trees start from the target's defaults

- Six changes sat in every RK3528 board's `board.patch` for the vendor 6.1 kernel:
  - lima's interrupt names;
  - `esmart_lb_mode` `[02]`;
  - `support-multi-area` dropped;
  - the watchdog enabled;
  - the HDMI DDC as an `i2c-gpio` bus.
- Only translated trees took a target's defaults, so each patch carried these changes by hand.
- `build-dtb.sh` now runs `defaults.py` on a tree it keeps in its factory dialect, when the target
  has a defaults file. The patch applies to `factory_board_defaulted.dts`.
- The defaults now live in `kernel-rk3528-vendor-6.1.defaults.conf`. The DDC bus needed a labelled
  node, so the format gained `label:/path`, in dtx too.
- The six patches lost 4 or 5 hunks and 66 to 70 lines each. Each compiled tree equals the one
  before by semdiff, except a few vendor properties that hold raw phandles to a GPIO bank
  (`gpio_chip_en`, `WIFI,host_wake_irq`): they moved by one with dtc's numbering, still naming the
  same bank.
- `board.dts` lost the blank line after a property-less node's `{`, as dts.py writes it, along with
  the patches' comments for these changes; their reasons are in the conf.

## 2026-12-18 — three more vendor 6.1 defaults

- The recovery key as `KEY_VENDOR` was the same in all six patches. Two more became defaults on the
  rule that only a fitted block counts: `remote_support_psci` 1, where the 3518D's IR is unfitted
  and disabled, and `/chosen`'s `bootargs` dropped. Five boards had dropped the whole node and the
  HK1 only `bootargs`; all six now keep an empty `/chosen`, as the HK1 has booted with through the
  same vendor U-Boot.
- Left in the patches:
  - `mode-maskrom`: the HK1 leaves it out, its SPL untested.
  - The GPU's clocks: the RK3528 and R69-1 still run `core` on the CRU.
  - The radio's `power-off-delay-us`: Seekwave's alone.
  - Unfitted blocks disabled, as each board's own.
  - The LED renames and keymaps, which a default cannot write.
- Each patch lost 1 to 2 more hunks (16 to 31 lines). The compiled trees change only by the empty
  `/chosen`.
- `mode-maskrom` joined the vendor 6.1 defaults: the HK1 had left it out only as untested. Five
  patches lost a hunk; the HK1's tree gains the property, the rest compile unchanged.
- The GPU's `clocks` and `clock-names` joined the vendor 6.1 defaults: every factory tree has the
  core on `SCMI_CLK_GPU`. The H96 Max RK3528 and R69-1 patches still had both on `ACLK_GPU_MALI`,
  left from before the other four moved on 2026-12-15. Their trees now differ only in the core's
  clock (`semdiff.py`), untested on either box; the R69-1's soak is on `docs/todo/rk35xx.md`.
- What else the translator could take from the vendor trees: nothing. The next2 patches' radio hunks
  (the AIC8800's Bluetooth `compatible` and `max-speed`, the radio's `power-off-delay-us`) cannot
  key on `wlan-platdata`'s `wifi_chip_type`: it reads `ap6275s` on the three Seekwave boards and on
  the H96 Max RK3528, `rtl8822cs` on the HK1, both of which carry an AIC8800. They wait on the
  radio's SDIO ID as a fact.

## 2026-12-20 — 6.12.69 and a kexec into itself

- Measuring Bluetooth's setup across kernels, both 6.12 rounds died at their second boot, and the
  running kernel is the cause, not the target: a kexec out of a kexec'd 6.12.69 leaves the box on
  its menu default 6.1.172, into 6.12.69 three times and into 7.3.10 once. The same kernels entered
  from 6.1.172 come up in 20 s and serve, five consecutive kexecs into 7.3.10 on the R69-1 all came
  up, and four warm reboots out of a kexec'd 6.12.69 each reached the default.
- Every `kexec -l` reported success, and the box answered as the default about 20 s after the
  command — too soon for the 1min 20s watchdog or the trial guard's 300 s. `/sys/fs/pstore` stayed
  empty and no serial was attached, so which step fails is unknown. `docs/todo/rk35xx.md` holds it.
- The same tree carries the kernel it replaced into the new one's `dmesg`: 250 s, 271 s, 360 s and
  762 s for events the journal puts seconds into the boot, each by about the kernel it replaced.
  6.1's warm reboots and 7.3.10's kexecs read their own uptime.
- These boxes have no RTC, so the journal's wall time is the weaker of the two readings: `uptime -s`
  put one boot 20 s after its own first kernel line. Across a kexec here, only the delta between two
  printk timestamps means anything.
- A 6.12 round therefore cycles back through the default between its boots, which the reboots above
  make safe: all four reached it, and the R69-1's five cycled boots measured 0.545 to 0.559 s. A
  round started right after one leaves the box in that kernel, where the next kexec lands on the
  default: it cost two rounds tonight.

## 2026-12-23 — the RK3528 Cluster's read rate, and a hang by `/dev/mem`

On the M2 Plus, the vendor 6.1.172 with `drm-rockchip-vop2-rk3528-cluster-refuse-past-read-rate`,
each kernel entered by `kexec_once.py` from the released 6.1.172 with `drm.debug=0x4`.

- The first limit, 5692 source px per 1000 VOP clocks, came from two 4 to 6 s plays 0.3% apart. It
  was wrong: at 4K60, 704x396 (2,828 px/µs), which it allowed, underran 13 and 19 times a second.
  The 4K60 edge on a still page is 711x400 (2,799) clean against 709x399 (2,806) at 1 a second;
  2256x1504 played clean to 485x273 (2,824). Held 60 s with the page animating, 711x400 underran 7 a
  second and 720x405 (2,765) was clean.
- The first patch refused a linear Cluster picture too. The vendor's `vop2_setup_scale` pre-scales a
  linear source wider than 1920 by skipping lines (`rk3528_cluster0_win_scl`'s gt bits), where AFBC
  averages and reads every line; the check now covers AFBC alone.
- A refused AFBC video decoded 44 to 46 fps through the GPU. Linear from the start it decoded 58
  to 60. `labwc` gave no plane to linear 4K shown on less than an eighth of the screen; with
  `4ad862b0` it takes one, linear on Esmart0.
- `modetest`, no compositor: linear NV12 3840x2160 on Esmart2 is clean to 496x279 (7.74x) at 4K60
  and underruns at 491x276 (7.83x), 2,155 interrupts a second.
- `qos_vop` (0xff270500), read at the power-domain driver's offsets: PRIORITY 0x303, MODE 0x3,
  BANDWIDTH 0xcc, SATURATION 0x40, set before the kernel starts. The GPU's `qos_gpu_m0` and `_m1`
  read PRIORITY 0x0. With the 711x400 animated hold (7 a second untouched): the GPU at 0x101, 6 a
  second; the VOP's MODE at 2 (bypass), 30,860 a second. Each was put back within the hold.
- Wrong turn: a check after the bypass run read `qos_gpu_m0` (0xff220000) without first reading the
  GPU's `runtime_status`. The GPU was most likely suspended, its power domain off: the box locked up
  and reset. pstore's `dmesg-ramoops-0`:
  `Kernel panic - not syncing: Watchdog detected hard LOCKUP on cpu 0`. It came back on its default,
  the released 6.1.172, and its filesystem recovered on mount; the QoS values had been put back
  before.
- Two build traps: a `git archive` export fails `tvb-build` at once, as it lists the folder's
  tracked files, so the export needs `git init` and a commit; a lone `labwc` build pulls Debian's
  `libwlroots-0.18` and fails to compile `output-planes.c` without our wlroots beside it.
- The limit set at 5552 per 1000 VOP clocks, the animated edge: at 4K60, 720x405 held 60 s animated
  on Cluster0 with 0 extra interrupts and 59 fps; 718x404 and 711x400 refused 25 times each, then
  NV12 on Esmart0, clean. At 2256x1504, 496x279 taken and clean, 494x278 refused 28 times, then
  Esmart0. `drm.debug=0x4`, the build id checked after the kexec.
- YouTube's window on that kernel: 36 refusals, all at 700x394 while the page settled; the video
  then on Cluster0 AFBC at 767x431, underrunning 13 of 101 s and 6 of 76 s, against 37 of 111 and 33
  of 89 on the released kernel.
- The refused play over time, `sweept.py` taking several sizes in one play: from 1920x1080 AFBC to
  700x394, 46, 6, 0, 0, 0 decoded a second, then 56 to 61 linear on Esmart0. The 44 to 46 fps of the
  12 s plays was this stall. Moved on to 767x431, it stayed linear; straight to 767x431 from
  1920x1080, it stayed AFBC on Cluster0.
- A hard picture, on the released 6.1.172 at 4K60: `still4k.mp4`, one noise picture held, 99.5% of
  linear in AFBC by its headers' block offsets. Clean at 1280x720 and 1100x619 (1,809 px/µs);
  underruns from 960x540 (2,074), 42 to 284 a second, and 2,100 to 3,250 at 720x405, the easy clip's
  clean edge. It decoded 46 to 50 a second at every size, every sixth second about 33, the clean
  1080p included. Wrong turn: the first ratios, 188% and the easy clip's 37%, came from a tool that
  summed the headers' sub-block sizes; a block's size is the distance to the next one's offset, and
  no block exceeds its raw 384 bytes.

## 2026-12-23 — the VOP's stuck IOMMU on the 3518D

On the 3518D, tvbian-desktop's reproducer: an unshipped Chromium and VA driver bind-mounted,
`mix.py`, the first run faulting each time.

- The released 6.1.172 (#12): a fault at 0x0c6dfd40, 65,465 fault IRQs served, then none. IRQ 44,
  the IOMMU's and VOP's, at 97,230 a second. The IOMMU, read once at 0xff847e00 with the VOP, the
  IOMMU, `aclk_vop` and `hclk_vop` on: STATUS 0x10b (paging, page fault active, idle), INT_RAWSTAT
  0, INT_STATUS 0, INT_MASK 0x3. The fault is active and nothing pending: cleared unserved.
- 6.1.172 with `iommu-rockchip-clear-before-fault-done` (INT_CLEAR before PAGE_FAULT_DONE), by kexec
  from the released one: a fault at 0x10290f40, the faults served on, over 1.5 million in minutes,
  3,000 to 11,000 logged a second, IRQ 44 at about 50,000 a second, one POST_BUF_EMPTY. They went on
  with Chromium gone and only Esmart0 and Esmart2 on, at valid addresses.
- A session restart then timed out the stall and paging-disable requests (status 0x10b), and every
  attach failed with -16, 22 times: the planes off, the screen dark, a reboot needed. The reorder
  alone does not recover the VOP; its outstanding reads have to stop first.

- Recovery written, not built or run. The vendor RK3528 tree gives the VOP no `resets` and no
  `power-domains`, and `rockchip_vop2_reg.c` sets `dma_stop` for no VOP2: `vop2_disable`'s AXI
  reset, meant for an IOMMU fault, is a no-op here, and `rockchip_pmu_idle_request` has no domain. A
  dtxpy `fix` on `rockchip,rk3528-vop` adds `PD_VO` and `SRST_ARESETN_VOP`, `SRST_HRESETN_VOP` as
  `axi`, `ahb`; every RK3528 tree regenerated, each gaining only those three lines. The IOMMU stays
  out of the domain: `rockchip_pmu_set_idle_request` sets only the domain's PMU bit.
  `drm-rockchip-vop2-rk3528-reset-after-an-iommu-fault` (checkpatch `--strict` clean): on a fault a
  work, under `ovl_lock`, turns off the cluster windows with `afbc_enable`, waits a frame, then
  pulses the AXI reset inside the idle request. Both, with the reorder, are in the export
  `build/tmp/vop-f/fault`, a copy of `3658a768`: re-export from HEAD before building.
- On the way, `73381259` regenerated three upstream trees left stale by `fa3ce44e`.

## 2026-12-24 — lima: Chromium frozen by one GP error, page faults at a client's end

On the M2 Plus, the released 6.1.172, `lima.ko` alone swapped. Errors counted by kprobes on
`lima_pp_task_error` and `lima_gp_task_error`.

- `gp task error int_state=0 status=2a` on demand: a 3840x2160 frame of 300 full-screen quads, where
  280 draw. `lima_heap_alloc()` doubles the tile heap to 16 MB, Mesa's cap, then returns -28.
- After it every later frame of the client was lost, 0 of 5 small ones right. In Chromium, a local
  page with one such WebGL frame froze the whole window, 6 of 6 pictures alike. lima shares one
  `guilty` flag between a context's GP and PP entities, and the scheduler cancels all jobs of a
  guilty entity. The client learns of it only by its fence's `sync_file` status.
- With upstream's `e721d1cc8101`, 5 of 5 right, and Chromium goes on drawing. The failed frame's PP
  job fails too, recovered at once.
- The page faults: at a context's end its GP entity goes first, its killed jobs signal, and their PP
  jobs run on tile lists nobody wrote. The todo's suspicion, a closed handle's pages unmapped under
  a job, was wrong: a job holds its own references.

  | `lima.ko`                     | PP errors, 100 kills, 3 frames in flight | 10 kills, no bound | Exit, 3 frames | Exit, no bound |
  | ----------------------------- | ---------------------------------------- | ------------------ | -------------- | -------------- |
  | released                      | 1                                        | 10                 | 148 ms         | 0.2 s          |
  | upstream's two                | 0                                        | 11,363             | 216 ms         | 1.4 s          |
  | and the PP entity ended first | 0                                        | 0                  | 217 ms         | 11 s           |

- The 11 s: 6.1 waits for each queued job's dependencies while it kills an entity. Only a client
  that never waits for its frames meets it. Mainline's kill is asynchronous, by its source, not
  measured.
- Wrong turn: the errors were first counted in `dmesg` after a mark. A flood of faults pushed the
  mark out of the log, and the count read 0.
- With all three, `desktop.py` passes, its `h264-2160p60` skipped (43 fps decoded of 60), and
  `gpu.py --gpu lima --fraction 20`: 832 pass, 22 expected failures; no lima error in either.
- `drm-lima-end-a-context-s-PP-queue-before-its-GP-queue` builds on 6.1, 6.12, 6.18 and 7.3; it ran
  on 6.1 alone.

## 2026-12-24 — lima: YouTube's GP errors are Mesa's 16 MB tile heap

On the M2 Plus, the released 6.1.172 and its `lima.ko`, `youtube.py` at 2160p60 on 2256x1504 over
and over, a kprobe on `lima_heap_alloc` and on its return.

- With the bundle's Mesa, some 63 minutes: 6 GP errors. One's cause is on record: the heap at 16,384
  KB, -28 returned, `lima_gp_task_error` 0.1 ms later. The others' went with the trace buffer, which
  `youtube.py` clears; the next watch had a trace instance of its own.
- With Mesa's `0008`, 63 minutes: 0 GP errors. 8 of the 59 heaps used grew past 16 MB, none past 32.
- Shared memory held by a context after two frames at 3840x2160, at 16 and at 64 MB: 38 MB each
  after 1 quad, 70 each after 280; after 600, 169 at 64 MB, where at 16 the frame fails.
- 300 and 600 quads draw, 1100 fail. `gpu.py --gpu lima --fraction 20` and `desktop.py` pass as
  before it, 832 and 70 passes.

## 2026-12-24 — lima: a job dropped at a full clear, tried and not taken

Chromium redraws the glow behind YouTube's video in passes the page never reads, up to 137 in a row
(1080p, the M2 Plus, 6.1.172). A Mesa patch dropped lima's job where a clear covers every buffer it
stores.

- It works by itself: 200 hidden passes made 1 GP and 1 PP job, not 200 each, and 18 pixels with
  known answers were right, depth, stencil, scissor, mask and a target sampled before its clear
  among them.
- On YouTube it does nothing to speak of: 78 of 3,678 jobs dropped in a play. Three plays with it
  and three without, taken in turn: 1,288 to 1,459 Chromium jobs in the window's 25 s and 1,351 to
  1,371.
- The cause, by a count in Mesa's `st_Clear`: the glow's 2624x1472 target is cleared by a scissor
  box, 2072x874 at 32,102, which Mesa draws as a quad above the driver. The passes gather in one
  job, 243 draws at most.
- What dropping every one would save, from the three traces without it: 1.5 to 3.0 % of the time in
  the window, 3.4 to 6.9 % in full screen. Not worth a scissored clear in the driver.
- Not explained: single Chromium jobs of 0.7 to 1.06 s, after no more than one glow pass.

## 2026-12-24 — Chromium's GPU jobs of a second are passes nobody reads, piled up

On the M2 Plus, the released 6.1.172 and `lima.ko`, YouTube at 1080p. Mesa wrote a line a job, its
target, draws, pixels and age, matched by time to lima's submit, run and done.

- It takes back two claims of the entry above: the long jobs are the pile, and what a drop would
  save was too low. Both rested on counting the passes since Chromium's last submit, but lima keeps
  a job open per target while others are submitted.
- Work, not waiting: 222 draws, 686 Mpx, open for 1.5 s, took 839 ms at 818 Mpx/s and 800 MHz. The
  median of the jobs over 3 Mpx is 648 to 651.

  | Play | Jobs of 40 draws or more | Of Chromium's PP time | Longest |
  | ---- | ------------------------ | --------------------- | ------- |
  | 1    | 1                        | 4 %                   | 839 ms  |
  | 2    | 5                        | 12 %                  | 583 ms  |
  | 3    | 6                        | 17 %                  | 871 ms  |
  | 4    | 5                        | 11 %                  | 1615 ms |

- Outside the measured part one pile a play took 1.9 to 2.7 s, up to 615 draws, the tile heap at 64
  MB. 400 piled draws of 1024x512 overflow the installed Mesa's 16 MB: `gp task error`, a black
  picture. So a pile fills the heap as well.
- `DirectRenderer::DrawFrame` draws all other passes, then decides whether the root pass is drawn.
- Without `chromium-gles2`'s patch 15 YouTube piles as well, 3 to 5 jobs a play, up to 2,655 ms. The
  glow page in full screen does not, but draws its root all the time: 20 pictures a second, not 59.
- Tried in Mesa: the state tracker names the box of a scissored clear, and lima drops the job if all
  it drew lies inside. 27 pixels right, 200 scissored passes 1 job, and the 2,312 ms pile still
  there. Mesa's clear quad is booked as the whole target, which could be mended; on the 2304x1536
  target Chromium draws to 2257x1388 and clears to 2256x1387, which could not.
- Debian's own binary was no comparison: it uses no GPU on GLES 2.

The 3518D's page faults that day, 08:44:35, 08:50:35 and 08:51:44 EST: each within 0.2 s of two
Chromiums killed by SIGKILL, on the released `lima.ko`. That is the fault that
`drm-lima-end-a-context-s-PP-queue-before-its-GP-queue` ends on the M2 Plus; not tried on the 3518D.

## 2026-12-27 — the Esmart at exactly 8x down: one source line for the whole picture

On the M2 Plus, linear NV12 3840x2160 on Esmart2 over a full-screen background, a pattern that
changes down and across, read back by the VOP's writeback; `build/tmp/qwen2-esmart/`.

- The released 6.1.172 at 480x270, 4K60 and 1080p60: every line the same, 60 interrupts a second.
- `vop3_scale_factor()` gives `((src - 1) << 12) / (dst - 1)` after the pre-scale by 4: 8207
  (0x200f) down and 8200 (0x2008) across, the first past 13 bits. At 7.9x it gives 8146, and the
  picture is right.
- First repair, the factor held to 0x1fff: the picture whole, but 65,004 and 36,835 interrupts a
  second at 1080p60 on two builds, where 484x271 has 60. Dropped. The same clamp left the Cluster,
  its refusal lifted, reading back all zero at 8x.
- Second, kept: `drm-rockchip-vop2-rk3528-refuse-8x-down`, the Cluster's refusal widened to every
  window. 480x270 is refused with ERANGE in both modes, 484x271 taken; every other size as before
  (`build/tmp/k-esmart8/result.log`).
- A refusal by read rate, 2015 source pixels per 1000 VOP clocks: 491x276 and smaller and 1900x1090
  refused at 4K60, 496x279 and 1920x1200 taken. A first version compared the source's own width with
  1920, where `vop2_setup_scale()` compares the pre-scaled one, and let 1900x1090 through at 13,651
  interrupts a second. Held: what a refused window costs on the GPU is not measured.
- `display.py` whole on the build with the clamp and the rate refusal: 205 passed, 5 groups failed,
  the same 5 as on the installed kernel.

## 2026-12-27 — M2 Plus: every CRTC enable fails its IOMMU attach, -16, and the display goes black

After a test script crashed inside its display context and greetd restarted, from 21:07:47 UTC every
CRTC enable logged `rockchip_drm_dma_attach_device` failing "Failed to attach iommu device" and
`vp0 failed to attach dma mapping, -16` — 12,613 of them in the 12 minutes after, with
POST_BUF_EMPTY storming. Commits still reported success; scanout and writeback were black; audio
stayed fine; plane-check refusals kept their errnos. `display.py` whole on that boot ran 129 passed,
85 failed, every pixel check black (`display-build1-contaminated.log`). A warm reboot cleared it: 0
attach failures after, on the installed kernel and on both test builds.

The 2026-12-23 entry above is the same state on the 3518D: every attach -16, the screen dark, a
reboot needed, after the VOP's IOMMU was left with a fault active and unserved. What faulted first
here was not caught — the journal lives in RAM and the boot that saw it ended by reboot. Next: the
fault's own lines, from a serial capture or a flushed journal next time; the recovery the 12-23
entry wrote is not built or run yet.
