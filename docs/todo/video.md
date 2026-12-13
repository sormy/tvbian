# Hardware video: what is left

Every open item for hardware decode, encode, decoder scaling and compressed frames, by chip; then
FFmpeg's, and what no chip has measured yet.

## Allwinner H313

- [ ] FFmpeg's software VC-1 decoder pulls an anchor's vectors back before direct mode buffers them,
      in Main profile, as SMPTE 421M's figure 68 has it: in our FFmpeg, and sent upstream. Without
      it SMPTE's SMM0005 decodes 7 B pictures off.
- [ ] VC-1 Simple: a Simple profile file to decode.
- [ ] MPEG-4: interlaced B-VOPs are refused, their field direct mode wrong with every field-distance
      encoding tried at `0x120`. Quarter-sample luma sits 45–57 dB from FFmpeg's, Xvid's 3-point GMC
      38–42 dB on a large pan: a reference decoder would tell which side strays. A damaged stream
      leaves the picture past the error unwritten, where software conceals.
- [ ] An area no layer covers shows green on a YCbCr output (HDR10, 10-bit 4:2:2 or 4:2:0), and a
      half-transparent ARGB shadow comes out solid black. Not the background value: RGB black, 8-bit
      and 10-bit YUV black in `BKCOLOR` all show the same green.
- [ ] Consider: the HDMI colour format (Auto, RGB, 4:2:2) a kernel option changeable at runtime, as
      Apple TV's Chroma setting; the color-format property once upstream. Apps offering it is
      theirs.
- [ ] VP9 at 3840x2160 decodes at 43 fps; the datasheet gives 60.
- [ ] The H313's encoders between 4096x4096 and 7680x4320, which they refuse.
- [ ] Decoder scaling for VP9, VP8, MPEG-2 and JPEG: the register map below.
- [ ] AFBC for H.264 and the other codecs; HEVC and VP9 have it.
- [ ] AFBC and the scaled picture together: AFBC is the primary output's mode.
- [ ] Root-cause the flicker of a full-screen 3840x2160 `AR24` plane over a 3840x2160 `YU10` AFBC
      video, even at 30 Hz, where either plane alone is clean.
- [ ] next2's encoder takes HEVC past 5120x2880: its cap followed MPP's wide encodes garbling, which
      was MPP's line buffer sized short; whether the mainline driver sizes it the same way is
      unknown.
- [ ] AFBC and the ½ picture together: MPP stalls asked for both.
- [ ] The ½ picture against RGA2 scaling a full decode, at 4K HEVC.
- [ ] RGA in FFmpeg: `jellyfin-ffmpeg`'s `scale_rkrga`, `vpp_rkrga` and `overlay_rkrga` scale and
      convert on the RGA, not the CPU, for a player the decoder's ½ picture does not fit.
- [ ] Display: through `fbdev`, every frame a CPU copy, 4K60 HEVC decoded at 51 fps showed 27, CPU
      at 48%; frames handed to a VOP2 plane with no copy.

## Amlogic S905L3

- [ ] Decoding after a drain: `V4L2_DEC_CMD_START`, or a seek (OUTPUT off and on), decodes nothing
      more once a drain's end code has ended the microcode's session; START must restart the
      session, as streaming on does.
- [ ] `meson_vdec`'s MPEG-1/2/4, VC-1 and JPEG take their size from the client's format, clamped to
      1920x1080: a bigger picture decodes broken until the client refuses the clamp, below. H.264,
      VP9 and HEVC refuse past their size, `meson-codecs/0030`.
- [ ] H.264 decoder scaling: only through the multi-instance microcode, `MDEC_DOUBLEW_CFG0`.
      `codec_h264_g12a` with `g12a_h264_multi` or `gxl_h264_multi` from the factory
      `video_ucode.bin` takes the sequence (`CONFIG_REQUEST` twice, `CONFIG_DONE`), then raises no
      interrupt.
- [ ] JPEG decoder scaling.
- [ ] VC-1 Simple and Main, H.263, AVS, RealVideo: microcode in the factory `video_ucode.bin`, no
      codec in `meson_vdec`.
- [ ] H.264 changing resolution inside the final drain, a client that sends end of stream with the
      change still queued, gets the pictures before it only, 120 of 180, and ffmpeg's CLI trips
      `Assertion pkt failed`: the wrapper's reinit clears its drain. Fed at a player's pace it
      passes.
- [ ] One MPEG-4 ASP stream, ffmpeg's own rate-controlled encode, stalls the microcode at its 44th
      picture, `MREG_BUFFERIN` unconsumed with 425 KB in the VIFIFO. Re-encodes and real Xvid and
      DivX samples decode whole.
- [ ] VC-1: the B-pictures after a skipped picture at a stream's start come out ahead of their I and
      are dropped, and the last two stay in the microcode: 9 of 1451 on a WMV clip. A skipped
      picture itself now shows the one before it (`meson-codecs/0055`).
- [ ] FBC for H.264 and the other codecs; HEVC and VP9 have it.
- [ ] FBC body pages live as long as the decoder's CAPTURE buffers: a plane still showing the last
      frame after the decoder closes reads freed pages.
- [ ] The first HEVC 1080p decode after a 7.3.1 boot gave no frame in 60 s, nothing logged; three
      repeats passed.
- [ ] Every size past 3840x2160.

## Players

- [ ] **mpv's `drm` output tone-maps HDR on an RK3528's SDR screen:** the PQ to SDR color pipeline's
      "1D LUT Luminance" from `src/rkhdrvivid` per film, and per frame for HDR Vivid, from the side
      data our FFmpeg attaches to each frame. With its test, an HDR10 film played and read back by
      writeback.

## FFmpeg

- [ ] `ffmpeg9` follows the newest 9.x release, its signature checked, before its hold is lifted;
      held, it stays pinned.
- [ ] The patches sent upstream, from `patches/ffmpeg9/`.
- [ ] A program on our FFmpeg 7.1 starts in a fraction of a second: `ffmpeg -version` takes 1.2 s on
      the HK1 and `mpv --version` 1.7 s, against 0.12 s with the libraries no box uses left out. See
      the appendix.
- [ ] `*_v4l2m2m` decoders take a coded size the driver clamped: the H313's JPEG past 24 Mpixel
      fails every frame instead of refusing at open, and `mjpeg_v4l2m2m` then segfaults; the box is
      unharmed. `0032` refuses it for the encoders.
- [ ] `*_v4l2m2m` decoders decode nothing after an end of stream: a seek back from the end or a
      looped input gets no frames. The restart command goes out; the capture queue stays done.
- [ ] `hevc_v4l2m2m` at least as fast as VA through the same decoder: on the M20, HEVC 1080p decodes
      at 165 fps through it and 189 through `tvb-va-driver`, both by `ffmpeg9`, decode only.
- [ ] fuseamp asks for compressed frames: `afbc` on `v4l2request` and `*_rkmpp`, `-afbc` on
      `*_v4l2m2m`, where the plane takes the modifier.
- [ ] `0052` tested, if a player relies on it: a picture a stateless driver could not decode
      (`V4L2_BUF_FLAG_ERROR`) comes out flagged `FF_DECODE_ERROR_INVALID_BITSTREAM`, not as a blank
      decoded frame. Shipped untested; one `v4l2request` run with a stream the driver refuses
      mid-way (Cedrus on the H313, or `rkvdec` on `next2`) shows the flag and no change to clean
      streams.

## On hold

Not worked on until the owner says, like H.264 MVC: AVS and AVS+ through MPP, which stalls on a
conforming stream (appendix).

## Not measured yet

- [ ] Playback end to end, every chip: a real 4K60 stream per codec, at the datasheet's rate,
      decoded and shown with no dropped frames; the suite's rates are the decoder's alone.
- [ ] On a screen, Rockchip and Amlogic: 10-bit and compressed frames shown, the display shrinking
      them, decoder to display with no copy, HDR signalled. All three: 10-bit HDMI.
- [ ] Memory traffic: NV12, P010 and compressed frames at 4K60, by the memory controller's counters.
- [ ] Every chip: the ceiling past the largest size tested, where a table reads ≥.

## Decoder scaling: the interface

One for every family, so a player passes its screen size and never learns the ratios. The decoder
writes a scaled picture while its references stay full size; compressed frames go full size to the
display's scaler instead.

- **Kernel:** `VIDIOC_S_SELECTION`, `V4L2_SEL_TGT_COMPOSE` with `V4L2_SEL_FLAG_LE` on CAPTURE,
  before CAPTURE buffers exist; the driver takes the smallest power-of-two ratio whose picture fits,
  aspect kept. `G_FMT` reports the scaled size, `G_SELECTION` `CROP` the visible one.
- **FFmpeg:** `capture_max_width`, `capture_max_height` — decoder options on `*_v4l2m2m` (`0011`)
  and `*_rkmpp` (`0024`), `v4l2request` device options (`0017`).

## Cedrus scaling registers

On the H616 the HEVC ratio bits work; the `0xf00` block reads 0. ⅛ untested. From the linux-sunxi
wiki, mainline Cedrus, LibreELEC's `0412` and the Allwinner H713 port
(`github.com/well0nez/allwinner-h713-linux`, `mainline/patches/kernel/0271`–`0286`).

| Register       | Field                  | Use                                       |
| -------------- | ---------------------- | ----------------------------------------- |
| VE `0x0cc`     | `[31:16]` `[15:0]`     | secondary chroma, luma stride; chroma ½   |
| VE `0x0e8`     | `[31:30]`              | secondary format: 1, from `0x0ec`         |
| VE `0x0ec`     | `[2:0]`                | secondary format: 4, NV12                 |
| H.264 `0x220`  | bit 9                  | secondary output on                       |
| H.264 `0x240`  | `[9:8]` H, `[11:10]` V | ratio: 0 1/1, 1 ½, 2 ¼, 3 ⅛               |
| H.264 `0x244`  | address, not shifted   | secondary luma                            |
| H.264 `0x248`  | address, not shifted   | secondary chroma                          |
| HEVC `0x530`   | bit 9, bit 31          | secondary output on, DDR consistency      |
| HEVC `0x550`   | `[9:8]` H, `[11:10]` V | ratio, as H.264                           |
| HEVC `0x554`   | address >> 8           | secondary luma                            |
| HEVC `0x558`   | address >> 8           | secondary chroma; low bits `0x580[23:16]` |
| HEVC `0x58c`   | `[24:23]`              | secondary format: 0 8+2, 1 P010, 2 tiled  |
| MPEG-2 `0x1d4` | `[9:8]` H, `[11:10]` V | ratio; `0x1cc`, `0x1d0` addresses         |

VP9 shares the HEVC block, its own enable `VE_DEC_VP9_FUNC_CTRL` bit 9. Per picture, after the codec
setup has written `VE_MODE` (address writes to a stopped engine are dropped): strides, format,
addresses, the enable, the ratio, trigger. The primary output and every reference go to a hidden
full-size picture after the scaled one in the same CAPTURE buffer, as P010 does.

## Appendix: AVS through MPP

- MPP 1.1.0 sends AVS+ to the RK3528's AVS+ engine (`AVSPLUS_DEC`) and AVS to the VDPU2. A
  `cavs_rkmpp` asking for AVS+ where the chip has the engine decoded FFmpeg's FATE AVS+ samples,
  1080i and AEC, with no error. FFmpeg's software decoder fails on those samples, so nothing
  compares the pictures.
- `jizhun-lowdelay-broadcom.avs` stalls every run: the engine decodes the first picture, then MPP
  hands out nothing. With `mpp_dec_debug=0x1`, `0x2` or `0x40`, which only slow it, it decodes 4
  pictures. A race in MPP.
- `cavs.mpg` has no slice start codes, an early AVS stream; MPP's parser needs one to accept a
  picture and never outputs. `cavs_rkmpp` must end with an error there, not wait.

## Appendix: FFmpeg 7.1's start

- The HK1, 6.1: `ffmpeg` links 212 libraries, `mpv` 226. Loading them takes 0.18 s; the rest is
  41,000 symbol lookups that `-z now` does at start, then 1.07 s with no file opened.
- The lookups are the dependency tree's, not FFmpeg's: `libcrypto` 4709, `libstdc++` 4351,
  `libavfilter` 2209, `libdb` 1985, `liblapack` 1617, `libplacebo` 1613; FFmpeg's own about 4,000.
- Heavy libraries come in through few doors: `libcrypto` through `libssh` and `librabbitmq`, `libdb`
  through `libjack`, `liblapack` through `pocketsphinx`, `libgio` through `librsvg`, X11 through
  `sdl2`, `libGL`, `libpulse`, `librsvg` and `libva-x11`; `libstdc++` through 16, `libx265` and
  `libplacebo` among them.
- Keep: `dav1d` (no AV1 engine), `drm`, `udev`, `v4l2-request`, `v4l2-m2m`, `rkmpp`, `gnutls`,
  `libxml2` (DASH), `libass` and its font stack, `bluray`, `dvdnav`, `dvdread`, `zvbi`, `soxr`,
  `webp`, `openjpeg`, `speex`, `vpx` (no VP8 or VP9 encoder in hardware); the encoders `mp3lame`,
  `opus`, `vorbis`, `x265`, the VA driver's HEVC encoder on the CPU and its tests' clips, and
  `x264`, which links libc alone: H.264 past the S905L3's encoder, 1920x1088 and Constrained
  Baseline, and a program asking for it by name.
- Drop, no hardware for it: `jack`, `openal`, `sdl2`, `caca`, `opengl`, `pulse` (devices); `dc1394`,
  `iec61883` (FireWire); `cdio`; `opencl`, `libplacebo`, `glslang` (no OpenCL, and a software Vulkan
  filter on an A53).
- Drop, nothing on a box calls it: `frei0r`, `ladspa`, `lv2`, `pocketsphinx`, `flite`,
  `chromaprint`, `vidstab`, `zmq`, `rabbitmq`, `bs2b`, `mysofa`, `rubberband`, `zimg`, `rsvg`,
  `jxl`, `snappy`, `codec2`, `gme`, `openmpt`, `ssh`, `srt`, `rist`.
- Drop, too slow on four A53 cores beside the hardware encoders: `svtav1`, `rav1e`, `aom`, `xvid`,
  `theora`, `shine`, `twolame`.
- `0000-00a` leaves them out: on the R69-1, `ffmpeg -version` 913 ms on Debian's 7.1.5, 124 ms on
  it, 212 libraries to 85; `mpv --version` 1181 ms to 340, 226 to 140. Every hardware decoder kept.
- `ffmpeg9` carries Debian's list too: 195 libraries, 0.92 s on the HK1; the same cut before it
  ships.
- Each drop is checked against the box's programs (`mpv`, Kodi, GStreamer's `libav`, Sunshine)
  before it goes: the shadow replaces Debian's FFmpeg for every program. `mpv` links `libplacebo`,
  `libass` and `rubberband` itself, so its own start gains less than `ffmpeg`'s.
