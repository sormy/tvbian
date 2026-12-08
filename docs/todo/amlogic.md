# Amlogic boards: what is left

What spans the family's boards.

In order: bugs, a hang, a reset or a wrong picture first, those reproduced before those seen once;
then missing features, the most used first; then performance short of stock or the vendor's.

## Bugs

- [ ] **H.264 pictures handed out while still references, on `meson-vdec`**: the GXLX2 runs
      mainline's single-instance `codec_h264` with `gxl_h264.bin`, whose firmware keeps its
      references in the client's CAPTURE buffers and gives a picture back when its own order allows.
      A client that waits on each picture before sending more (mpv through VA, FFmpeg's
      `hwdownload`) stalls after a few, and the drain that would free them ends the session
      ("Missing L0 reference POC"). VP9 and HEVC keep their references apart and write the client's
      picture as a second copy, which is why they play. The way out, from Amlogic's own driver
      (media_modules `h264_multi/vmh264.c`): its MDEC double write before T7 only points a second
      canvas at the picture (`MDEC_DOUBLEW_CFG1`) and is meant for a scaled-down copy, its 1:1
      setting left out; what keeps H.264's references apart on G12A-class chips is its MMU mode,
      references compressed in the decoder's own memory and the client's picture written by the HEVC
      core's SAO stage (`hevc_sao_set_pic_buffer`), as our VP9 and HEVC already do. Chosen on 19
      November: that port. Amlogic's driver allows it on the GXLX2 (`0x2a`, at least TXLX and not
      GXLX), and the M20's factory `video_ucode.bin` carries its firmware, `g12a_h264_multi_mmu.bin`
      and `gxl_h264_multi_mmu.bin`, run on the HEVC core beside MDEC's H.264. Steps: unpack the
      firmware as the others are (done, from the factory file as its neighbours are); bring up the
      multi-instance decoder (`codec_h264_g12a`, the factory's `g12a_h264_multi.bin`) on the GXLX2,
      as Amlogic's driver runs it, which as it stands does not start there (19 November: its source
      restarts with `search_valid=0`, no picture decoded; the firmware is the right one, Amlogic's
      loader taking for the GXLX2 the newest at or below it, G12A's, so the parser, power or
      clocking our driver gives the GXLX2 is what to compare); bring up the HEVC core's MMU and SAO
      for H.264 from `codec_hevc_common.c`, references in its compressed buffers; then CAPTURE
      buffers as output only, so `codec_h264_multi_queue_frame` hands each picture out at the
      stream's reorder depth. The multi-instance firmware it needs, `gxlx2/g12a_h264_multi.bin` and
      `g12a_h264_multi_mmu.bin` from the M20's stock, ships in the firmware package since 23
      November, loaded by nothing until the port runs.
- [ ] **MJPEG 48x48 decodes every time on 6.18**: now and then no picture comes in 60 s, with or
      without `0049`; on 7.3.7 it passes, once after 65 s.
- [ ] **NV12 on the M20's overlay from the first commit after boot**: on a fresh boot, with the
      stand-in screen hot-plugged just before, the meson overlay refuses every NV12 commit (EINVAL)
      for a stretch, the decoder's dma-bufs and dumb buffers alike, then takes them (fuseamp, 19
      November). The refusal once taken for a CPU map of the picture was this one, the first display
      use after an idle. It needs the boot's first mode set followed at once by NV12: with the
      screen up 20 s first, a fresh boot's first NV12 play is taken whole, and a later re-plug and
      play is too. Something of the plane's or VPU's setup finishing after that first mode set.
      Traced: while every commit was refused the CRTC gave 2 vblank events in 30 s, and 58 a second
      once they were taken; the display was not scanning out yet after the first mode set.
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
- [ ] **VC-1 Advanced profile**: through `tvb-va-driver` 6 of 60 pictures arrive, the rest held or
      refused; `ffmpeg9`'s `vc1_v4l2m2m` decodes the same stream at 18.9 dB Y, `vc1-ap-slices`
      at 17.
- [ ] **VC-1 and interlaced MPEG-4 decode exact**: SMPTE's SA00040 (176×144) and SA00050 differ from
      software at the bottom of every picture, SA00040's first from row 120; SA10143 (interlaced
      fields) comes out one picture short; interlaced MPEG-4 at 44 dB.
- [ ] **Every VC-1 decode gives its pictures**: on 6.18.66 with `0055`, SA00040 once gave none, in
      the first `video.py` run after a kexec; not in 13 decodes since.
- [ ] **U-Boot's framebuffer handed over when `meson-drm` binds**: on the M20 a `simpledrm` card for
      U-Boot's `/chosen/framebuffer@7fe5b000` stays registered beside it, its `Unknown-1` connector
      read as connected. See the appendix.
- [ ] **`0040` changes VC-1 conformance nowhere**: on 7.3.7, built with it, VP9 to 3840x2160 and
      MPEG-4 at 1080p pass, as the module built outside the tree did not; VC-1's SMPTE streams have
      no run from before it to compare.
- [ ] **`video.py` on `meson-vdec` without a reset**, on 6.18 and 7.3 alike; the M20's pstore holds
      the record.
- [ ] **`meson-vdec` loads its firmware after a module reload**: on 7.3.7, the stock module reloaded
      after another, its first decode hours later logged "Firmware load fail (DMA hang?)", 55 times,
      every codec refused, until a reboot. Seen once.
- [ ] **No damaged stream hangs `meson-vdec`**: on the M20, with `meson-codecs/0043` the suite's
      damaged 10-bit HEVC still hung it once, about 2 h into a run, and not since in 175 tries; with
      `0045` on 7.3.7, `h264i422:sparse` once, not on its rerun.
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
      which the driver decides. H.264 on the GXLX2 runs the legacy microcode, whose DPB reorders by
      itself: it first needs the multi-instance one the factory `amvdec_mh264.ko` drove. Through
      `tvb-va-driver` today, GStreamer's `vah264dec` times out with no frame and `vah265dec` comes
      out at 6 to 9 dB: GStreamer maps each picture before it feeds the next packet, and each sync
      drains. FFmpeg reading 4K H.264 and HEVC back drains the same way, past its reorder delay, and
      ends after 1 to 9 pictures. MPEG-1/2 and MPEG-4 hold one picture back the same way,
      `low_delay` streams too: `video.py`'s `lockstep` suite shows each.
- [ ] **Keep an Amlogic board's Ethernet address, as `LAN_MAC` is kept on Rockchip.** It is the
      unifykey `mac` slot, encrypted, so only the vendor U-Boot reads it (`keyman read mac`); the
      stock env hands it to Android as `mac=`. Our `aml_autoscript` runs in that U-Boot: read it,
      then `env export -t` `ethaddr` to fixed RAM for `boot.scr` to `env import` in the chained
      U-Boot, which sets `local-mac-address`. ❓ `env export` in this U-Boot; a RAM address neither
      relocates over.
- [ ] **A TV remote's keys over HDMI CEC as input events.** `CONFIG_MEDIA_CEC_RC` cannot be set in
      `meson64` or `meson64-next`: it needs `RC_CORE` built in where `CEC_CORE` is.
- [ ] **Constrained baseline from `meson-venc`'s H.264**: it encodes with the CABAC microcode
      (`ga_h264_enc_cabac`), so Main only, and a WebKit call, which asks for constrained baseline,
      cannot use it. The tree also names a CAVLC microcode (`gxl_h264_enc`), untried on the GXLX2.
- [ ] **CBR from `meson-venc`'s H.264**: it lists VBR only, and lands 15 to 28% under its target at
      2 to 4 Mbit/s; WebKit's WebRTC asks `vah264enc` for CBR, which then fails to set on the M20.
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
- [ ] **A hardware cursor plane**: the second graphics layer, OSD2, as a cursor plane, if the S905L3
      has one usable; mainline `meson` drives OSD1 only.
- [ ] **A JPEG encoder on the S905L3**: the factory `video_ucode.bin` carries `gxl_jpeg_enc`.
- [ ] **GE2D, the 2D blit and scaling engine**, through V4L2 mem2mem: mainline's `meson-ge2d` drives
      the AXG's only.
- [ ] **The factory microcode our decoder does not drive**: the M20's `video_ucode.bin` also holds
      `gxl_h263` (an H.263 decoder), `gxl_xvid_multi`, `gxl_mjpeg_multi` and the AVS builds. Whether
      the multi-instance MPEG-4 decodes interlaced and quarter-pel MPEG-4 closer to software.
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
- [ ] **No kernel self-tests in meson64.** 146 of its 4433 modules are KUnit and test modules, from
      Armbian's config: off in `kernel/meson64.fragment` (`CONFIG_KUNIT`), then a boot on the M20.
      The rest of its breadth stays: USB Wi-Fi, tuners and cameras are why a box is general.

## Performance

- [ ] **7.3 decodes HEVC 4K as fast as 6.18**: `ffmpeg9`'s `v4l2m2m` on the M20 gets 51–52 fps on
      7.3.7 against 54–56 on 6.18.66; VP9 4K is alike, 59–62 and 58–60.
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

## Appendix: U-Boot's framebuffer

- Our chained U-Boot adds `/chosen/framebuffer@7fe5b000` (`amlogic,simple-framebuffer`), enabled.
  `meson-drm` is built in and removes conflicting framebuffers as it binds, at 3 s; `simpledrm` is a
  module (`CONFIG_DRM_SIMPLEDRM=m`, `meson64.defconfig`) and binds at 9 s, after the removal.
- A kexec with the live tree, U-Boot's node in it, does not reproduce it: stock 7.3.8 registers no
  `simpledrm` card then.
- `CONFIG_DRM_SIMPLEDRM=y` on 7.3.8, entered by kexec with that tree, did not come up: the watchdog
  reset the box to its default. Untested through U-Boot: the M20 has no serial console now.
