# Hardware video: what each chip plays, records and shows

Which video formats each chip handles in its video hardware, rather than on the CPU. Measured
through `ffmpeg9`, FFmpeg 9.0.2 with `patches/ffmpeg9/`, on TVBian's kernels; TVBian's `ffmpeg`,
Debian's 7.1 with the same series in `patches/ffmpeg/`, matched it on one board a chip. Each chip's
columns are `tools/validate/video.py`'s matrix from one board of it, run again after every kernel or
FFmpeg change:

| Chip             | Die    | Engine, as FFmpeg reaches it                   |
| ---------------- | ------ | ---------------------------------------------- |
| Allwinner H313   | H616   | Cedrus, `-hwaccel v4l2request`                 |
| Rockchip RK3518  | RK3528 | MPP, `-c:v h264_rkmpp` and the like            |
| Rockchip RK3528A | RK3528 | MPP, `-c:v h264_rkmpp` and the like            |
| Amlogic S905L3   | GXLX2  | `meson_vdec`, `-c:v h264_v4l2m2m` and the like |

The RK3528 rows are the vendor kernel's. On the mainline 7.x kernel its decoders are V4L2 stateless
instead, `rkvdec` and Hantro, reached by `-hwaccel v4l2request` as Cedrus is.

Sizes are the largest that worked here, from a ladder of 1920×1080, 2560×1440, 3840×2160, 4096×2160,
4096×2304, 4080×4080, 5120×2880, 6144×3456, 7680×4320, 8192×4320, 8192×8192 and 16384×8640. A file
larger than the size shown plays on the CPU where the decoder refuses it; the S905L3's, and the
H313's for JPEG, take it and decode it broken.

- ✅ works: the picture matches FFmpeg's own decoder, exactly or within the rounding the format
  allows
- 🟠 works, with issues
- 🟡 high confidence it works, not tried here
- ❓ not tried
- ❌ the hardware can, TVBian (kernel, FFmpeg) cannot yet
- ➖ the hardware cannot

A number points to the note under its table. What the hardware does not play, the player plays on
the CPU instead, on its own.

## Hardware decode

| Codec                  | H313           | RK3518          | RK3528A           | S905L3          |
| ---------------------- | -------------- | --------------- | ----------------- | --------------- |
| H.264 8-bit            | ✅ 4096×2304   | ✅ 8192×8192    | ✅ 8192×8192      | ✅ 3840×2160    |
| H.264 10-bit           | ➖             | ✅ 8192×8192    | ✅ 8192×8192      | ➖              |
| HEVC Main              | ✅ 8192×4320   | ✅ 8192×8192    | ✅ 8192×8192      | ✅ 4096×2304    |
| HEVC Main10            | ✅ 6144×3456   | ✅ 8192×8192    | ✅ 8192×8192      | 🟠 3840×2160 ⁶  |
| VP9 profile 0          | ✅ 8192×4320   | ✅ 8192×4320    | ✅ 8192×4320 ¹¹   | 🟠 3840×2160 ⁹  |
| VP9 profile 2 (10-bit) | ✅ 6144×3456   | ✅ 8192×4320    | 🟠 8192×4320 ⁶ ¹¹ | 🟠 3840×2160 ⁶  |
| VP8                    | ✅ 4096×2304   | ✅ 1920×1080    | ✅ 1920×1080      | ➖              |
| AV1                    | ➖             | ➖              | ➖                | ➖              |
| MPEG-1                 | ✅ 3840×2160   | ✅ 1920×1080    | ✅ 1920×1080      | ✅ 3840×2160    |
| MPEG-2                 | ✅ 4000×2250   | ✅ 1920×1080    | ✅ 1920×1080      | ✅ 4000×2250    |
| MPEG-4 (DivX, Xvid)    | 🟠 4080×2160 ¹ | ✅ 1920×1080    | ✅ 1920×1080      | 🟠 2560×1440 ⁷  |
| H.263                  | 🟠 1408×1152 ² | ✅ 1408×1152    | ✅ 1408×1152      | ❌ ⁸            |
| VC-1 Advanced          | ✅ 1920×1080   | ➖ ¹³           | ➖ ¹³             | 🟠 1920×1080 ¹⁰ |
| VC-1 Simple            | 🟡 ³           | ➖ ¹³           | ➖ ¹³             | ❌ ⁸            |
| VC-1 Main (WMV9)       | ✅ 720×576 ⁴   | ➖ ¹³           | ➖ ¹³             | ❌ ⁸            |
| JPEG, MJPEG            | ✅ 24 Mpixel   | ✅ 4096×4096 ¹² | ✅ 8192×8192 ¹²   | ✅ 1920×1080    |
| AVS, AVS+              | ❌             | ❌ ⁵            | ❌ ⁵              | ❌ ⁸            |
| RealVideo 8, 9         | ❓             | ➖ ¹³           | ➖ ¹³             | ❌ ⁸            |

1. Files using quarter-pixel or global motion show slight differences from the CPU's picture;
   interlaced files with B-frames play on the CPU.
2. Plain H.263 only; files using its later extensions play on the CPU.
3. Our driver takes it; no Simple profile file has been tried.
4. B pictures decode as SMPTE 421M has them; FFmpeg's own software decoder differs from it on some
   Main profile B pictures.
5. MPP decodes it; our FFmpeg's `rkmpp` decoders do not take it yet.
6. Plays as 8-bit, or at 10 bits as compressed frames for the display.
7. Files using quarter-pixel or global motion show slight differences from the CPU's picture.
8. The chip's microcode for it is on hand; our driver has no decoder for it yet.
9. At 3840×2160, decoding while a large file is written can freeze the box, and the first decode
   after a boot fails.
10. Some files come out wrong in their bottom rows.
11. MPP gives VP9 to the RK3528A alone: a board's tree names the chip `rockchip,rk3528a`.
12. 4:1:1 and 4:4:0 pictures are refused: neither DRM nor FFmpeg has a format to hand them out in.
13. MPP has no decoder for it; the RK3528's datasheet lists VC-1 as on hold and RealVideo not at
    all.

The S905L3's microcode decodes MJPEG into at most 4 pictures, the canvas registers it reads: a
player holding more pictures than that copies them out. Its VC-1 microcode keeps the last two
pictures it decoded until more of the stream arrives; only the stream's end lets them out, and ends
the decode. Its MPEG-4 microcode decodes at most 21760 macroblocks a picture, in any shape.

## Hardware decode speed at 3840×2160

Frames a second through the engine alone, on a synthetic clip, with nothing shown: a ceiling for
playback, not playback itself.

| Codec         | H313 | RK3518 | RK3528A | S905L3 |
| ------------- | ---- | ------ | ------- | ------ |
| H.264         | 31   | 61     | 62      | 30     |
| H.264 10-bit  | ➖   | 57     | 55      | ➖     |
| HEVC Main     | 61   | 117    | 116     | 47     |
| HEVC Main10   | 48 ² | 106    | 103     | 64 ¹   |
| VP9 profile 0 | 43   | 76     | 85      | 58     |
| VP9 profile 2 | 41 ² | 67     | ❓      | 75 ¹   |
| VP8           | 45   | ➖     | ➖      | ➖     |
| MPEG-4        | 32   | ➖     | ➖      | ➖     |
| JPEG          | 28   | 66     | 64      | ❓     |

1. Timed as 8-bit pictures, the S905L3's plain output for a 10-bit stream.
2. Written linear, as P010. In AFBC 74 HEVC Main10 and 78 VP9 profile 2 pictures (2026-12-24).

## Hardware encode

| Codec                      | H313         | RK3518       | RK3528A      | S905L3       |
| -------------------------- | ------------ | ------------ | ------------ | ------------ |
| H.264                      | ✅ 4096×4096 | ✅ 8192×8192 | ✅ 8192×8192 | ✅ 1920×1088 |
| HEVC                       | ➖           | ✅ 8192×8192 | ✅ 8192×8192 | ✅ 4096×2304 |
| JPEG, MJPEG                | ✅ 4096×4096 | ✅ 8192×8192 | ✅ 8192×8192 | ➖           |
| 10-bit input               | ➖           | ❓           | ❓           | ➖           |
| H.264 Constrained Baseline | ✅           | ✅           | 🟡 ¹         | ✅           |
| H.264 High                 | ✅           | ✅           | 🟡 ¹         | ➖           |

1. The RK3518's encoder and MPP; `video.py --suite profile` not run on this SoC.

## Hardware encode speed at 3840×2160

Frames a second through the engine alone, the pictures from memory.

| Codec | H313 | RK3518 | RK3528A | S905L3 |
| ----- | ---- | ------ | ------- | ------ |
| H.264 | 24   | 14     | 14      | ➖     |
| HEVC  | ➖   | 16     | 16      | 21     |
| JPEG  | 11   | 12     | 13      | ➖     |

## Hardware shrinking while decoding

A video larger than the screen can be shrunk by the decoder itself, which saves memory bandwidth.
Where it cannot, the picture comes at full size, correct, for the display to shrink.

| Codec       | H313    | RK3518 | RK3528A | S905L3  |
| ----------- | ------- | ------ | ------- | ------- |
| H.264       | ✅ ½, ¼ | ✅ ½ ² | ✅ ½ ²  | ❌      |
| HEVC        | ✅ ½, ¼ | ✅ ½   | ✅ ½    | ✅ ½, ¼ |
| HEVC Main10 | ✅ ½, ¼ | ❌ ²   | ❌ ²    | ✅ ½, ¼ |
| VP9         | ❌      | ✅ ½ ² | ✅ ½ ²  | ✅ ½, ¼ |
| VP8         | ❌      | ➖ ¹   | ➖ ¹    | ➖      |
| MPEG-2      | ❌      | ➖ ¹   | ➖ ¹    | ➖ ¹    |
| JPEG        | ❌      | ❌     | ❌      | ❓      |

1. The chip decodes it only to 1920×1080, with nothing to shrink.
2. 8-bit 4:2:0 only, as the datasheet lists; 4:2:2, 4:0:0 and 10-bit come full size.

## Compressed frames

A decoder can write its pictures compressed, for less memory traffic to the display, the only reader
that can take them.

| Codec        | H313     | RK3518   | RK3528A  | S905L3      |
| ------------ | -------- | -------- | -------- | ----------- |
| Format       | Arm AFBC | Arm AFBC | Arm AFBC | Amlogic FBC |
| H.264        | ❓       | 🟡 ¹     | 🟡 ¹     | ❓          |
| HEVC, Main10 | ✅       | 🟡 ¹     | 🟡 ¹     | 🟡 ¹        |
| VP9          | ✅       | 🟡 ¹     | ❓       | 🟡 ¹        |
| Other codecs | ❓       | ➖       | ➖       | ❓          |

1. The decoder writes them; nothing has been shown on a screen yet.

## Memory

Where a video engine has no IOMMU, its pictures come from CMA, a contiguous pool reserved at boot
that the rest of the system borrows back only for movable pages. The decoder's share at its peak,
with the clip already in memory:

| Case                                         | H313    | RK3518      | RK3528A        | S905L3      |
| -------------------------------------------- | ------- | ----------- | -------------- | ----------- |
| Pool, `cma=` in `BOARD_CMDLINE`              | 16 MiB  | 16 MiB      | 16 MiB         | 768 MiB     |
| Video and display IOMMU                      | yes     | yes         | yes            | no          |
| Idle use                                     | 1.5 MiB | 1.2-2.3 MiB | 3.0 MiB        | ≤ 42 MiB    |
| 4K H.264, HEVC, VP9                          | ❓      | ❓          | 0 MiB, 8K HEVC | 291-294 MiB |
| 4K HEVC Main10                               | ❓      | ❓          | 0 MiB, 8K      | 331 MiB     |
| 4K Main10, compressed frames                 | ❓      | ❓          | ❓             | 139 MiB     |
| 4K VP9, compressed frames                    | ❓      | ❓          | ❓             | 87 MiB      |
| Seek, 4K VP9                                 | ❓      | ❓          | ❓             | 311 MiB     |
| Resolution change, 720p, 1080p               | ❓      | ❓          | ❓             | 90-96 MiB   |
| A player's peak, the system's share included | 1.5 MiB | 2.3 MiB     | 3.0 MiB        | 642 MiB     |

A player's peak is a 4K60 screen with a 4K video plane and the interface, flipped at a player's
pace, while the engine decodes: on the H313 4K Main10 with AFBC frames and Wi-Fi busy, on the RK3518
8K HEVC with AFBC frames, on the RK3528A 8K HEVC 8- and 10-bit frames uncompressed, a seek and Wi-Fi
busy, on the S905L3 4K60 HEVC changing to compressed frames, when two decoders' buffers exist at
once, on a 2256x1504 desktop. A pool is that peak plus a margin, 20% on the S905L3 for
fragmentation. The H313's decoder allocates through its IOMMU from ordinary memory: a large pool
starves it, and on 512 MiB a 24 Mpixel JPEG exhausted the 1.5 GiB box. The S905L3's kernel has no
CMA debugfs or sysfs: its peak is from the `cma` trace events since boot, its other rows `CmaTotal`
less `CmaFree` from `/proc/meminfo`, which counts page cache in the pool too.

## Output and display

| Feature                            | H313 | RK3518 | RK3528A | S905L3 |
| ---------------------------------- | ---- | ------ | ------- | ------ |
| 10-bit pictures to the display     | ✅   | 🟡 ³   | 🟡 ³    | 🟡 ³   |
| Compressed pictures to the display | ✅   | 🟡 ³   | 🟡 ³    | 🟡 ³   |
| The display shrinks them           | 🟠 ¹ | ❓     | ❓      | ❓     |
| Shrunk while decoding, compressed  | ➖   | ❌ ²   | ❌ ²    | ➖     |
| HDR signalled to the TV            | ✅   | ❓     | ❓      | ❓     |
| 10-bit HDMI                        | ✅   | ✅     | ❓      | ❓     |
| Decoder to display with no copy    | ✅   | 🟡 ³   | 🟡 ³    | 🟡 ³   |

1. Refused today, the decoder shrinking the video instead; the hardware shrinks them cleanly to
   about 1.7×.
2. The shrunk picture is never compressed. The RK3528's decoder writes it beside a compressed one of
   full size (H.264, HEVC and VP9 in 8 bits, 2026-12-23), but our FFmpeg asks for one of them alone.
3. Decoded frames reach the display driver; nothing has been shown on a screen yet.

A video larger than the screen comes either shrunk while decoding, as plain frames, or compressed at
full size for the display to shrink. Photos with full colour detail (4:2:2, 4:4:4) come out at
video's usual 4:2:0. HDR and wide colour pass through to the display unchanged; no chip converts
them.
