# Hardware video: what is left

Every open item for hardware decode, encode, decoder scaling and compressed frames, by chip; then
FFmpeg's, and what no chip has measured yet.

## Allwinner H313

- [ ] MPEG-1: the engine's MPEG-1 mode (`VE_DEC_MPEG_TRIGGER_MPEG1`) needs a flag in the MPEG-2
      controls telling an MPEG-1 stream apart, and an `mpeg1_v4l2request` hwaccel.
- [ ] VC-1 Main: chroma drifts on the SMPTE conformance streams with B pictures, luma too with
      FASTUVMC; the vendor's register writes for Main against ours.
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
- [ ] Sizes not probed: MPEG-2 and MPEG-4 to the registers' 4096x4080, VP8 4096 wide past 2304
      lines, both encoders past 4096.
- [ ] Decoder scaling for VP9, VP8, MPEG-2 and JPEG: the register map below.
- [ ] AFBC for H.264 and the other codecs; HEVC and VP9 have it.
- [ ] AFBC and the scaled picture together: AFBC is the primary output's mode.
- [ ] Root-cause the flicker of a full-screen 3840x2160 `AR24` plane over a 3840x2160 `YU10` AFBC
      video, even at 30 Hz, where either plane alone is clean.
- [ ] HEVC encode: every width tried between 5120 and 8192 (6144, 7168, 7680, 7936) comes out at
      5–14 dB in most runs, at any height and with the memory clock pinned at its top; 5120 and 8192
      always encode clean. Until the cause is known, `hevc_rkmpp` should refuse them.
- [ ] MJPEG decode: MPP's JPEG decoder takes an output buffer with each packet, its task API.
- [ ] MJPEG encode: an `mjpeg_rkmpp` encoder.
- [ ] AVS, AVS+: a sample, then an `rkmpp` decoder for each.
- [ ] VC-1 and RealVideo: whether MPP decodes them on this chip.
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
- [ ] VP9 at 3840x2160 hangs the SoC while ~1.5 GB goes to eMMC, 5 s into the decode, nothing
      logged; either alone passes, HEVC and H.264 at 4K pass both, and the module before
      `meson-codecs/0021` hangs the same. The write's dirty pages were moving into CMA beside the
      decoder's: a VP9 DMA past its buffers is the suspect.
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
- [ ] VC-1: a skipped picture (a 1-byte P) yields none, the B-pictures after one at a stream's start
      come out ahead of their I and are dropped, and the last two stay in the microcode: 9 of 1451
      on a WMV clip.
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
- [ ] `rkmpp` scales 4:0:0 and 4:2:2 pictures right or refuses to: on the M2 Plus at 4K, a gray
      H.264 asked for 540 lines times the decoder out each frame (rkvdec2 reset, FFmpeg exits 69), a
      4:2:2 one comes out at 9.7 dB, and HEVC 10-bit HDR's scaled picture is never measured.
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
