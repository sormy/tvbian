# ffmpeg — V4L2 request, mem2mem and Rockchip MPP on Debian's FFmpeg 7.1

Debian's FFmpeg has no hwaccel for stateless V4L2 decoders such as Cedrus, and its `v4l2_m2m`
wrappers for stateful ones such as the Amlogic decoder stumble on raw streams, resolution changes
and draining; its `rkmpp` decoder lacks 10-bit, scaling, AFBC and an encoder. This series carries
all three onto trixie's source, applied in name order: `debian/rules` configuring them first, then
upstream's later `rkmpp` and HEVC work, then ours, then one patch for what 7.1's internals name
differently. They ship as the `ffmpeg` shadow, Debian's packages at a version above Debian's:
`./build.sh package packages/media/ffmpeg`. Each of ours has the same name and change as on FFmpeg
9.0.2, `0012` and `0014` in 7.1's names; the hunks are 7.1's, and apply without fuzz.

| Patch               | Adds                                                                                                                         | From      |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------- | --------- |
| `0000-00`           | `debian/`: V4L2 request, mem2mem and MPP in every build, under version 3                                                     | ours      |
| `0000-00a`          | `debian/`: the libraries no box uses left out, a program's start from 0.9 s to 0.12 s                                        | ours      |
| `0000-01`–`0000-06` | `rkmpp` from upstream since 7.1: decoder fixes, the encoders; `-04`, `-05` now in 7.1.6                                      | FFmpeg    |
| `0000-07`–`0000-10` | HEVC drops a picture whose reference is lost, unless `output_corrupt` or `showall` asks                                      | FFmpeg    |
| `0000-11`           | VP9: a hwaccel error ends the frame, never a frame thread waiting on it for ever                                             | FFmpeg    |
| `0000-12`           | HEVC: a seek near a group's end no longer hands out a picture from before it                                                 | FFmpeg    |
| `0001-01`–`0001-13` | `v4l2request`: MPEG-2, H.264, HEVC, VP8, VP9, AV1 hwaccels                                                                   | LibreELEC |
| `0002`              | `v4l2request` VC-1                                                                                                           | LibreELEC |
| `0003`              | raw elementary streams: unstamped packets came back all at pts 0                                                             | ours      |
| `0004`              | MPEG-1/2, MPEG-4 and VC-1 `extradata` sent ahead of the first one                                                            | ours      |
| `0005`              | `mjpeg_v4l2m2m`, which ffmpeg lacks                                                                                          | ours      |
| `0006`              | encoders fill `extradata` for Matroska and MP4                                                                               | ours      |
| `0007`              | the drain waits for a CAPTURE buffer before it reports end of file                                                           | ours      |
| `0008-01`–`0008-09` | DRM PRIME frames and a DRM hardware context                                                                                  | LibreELEC |
| `0009`              | a bounded wait for a picture                                                                                                 | ours      |
| `0010`              | `ftp`: the URL's path decoded                                                                                                | ours      |
| `0011`              | `-capture_max_width`, `-capture_max_height`: a scaled CAPTURE                                                                | ours      |
| `0012`              | a reinit no longer waits for the user to free its frames                                                                     | ours      |
| `0013`              | the frames before a resolution change are dequeued, not dropped                                                              | ours      |
| `0014`              | `deinterlace_v4l2m2m`, a V4L2 mem2mem deinterlacer filter                                                                    | LibreELEC |
| `0015`              | the deinterlacer's timestamps in its own, halved time base                                                                   | ours      |
| `0016`              | encoders copy a frame into the driver's stride, not the frame's                                                              | ours      |
| `0017`              | `v4l2request` device options `capture_max_width`, `_height`                                                                  | ours      |
| `0018`              | `v4l2request` device option `afbc`: AFBC frames by bit depth                                                                 | ours      |
| `0019`              | `v4l2request` MPEG-4 Part 2 and H.263                                                                                        | ours      |
| `0020`              | `rkmpp`: 10-bit frames as `DRM_FORMAT_NV15`                                                                                  | ours      |
| `0021`              | `hwcontext_drm` refuses a frame whose planes its format lacks                                                                | ours      |
| `0022`              | `rkmpp`: timestamps to MPP in microseconds                                                                                   | ours      |
| `0023`              | `mpeg2_rkmpp`, `mpeg4_rkmpp` decoders                                                                                        | ours      |
| `0024`              | `rkmpp`: `capture_max_width`, `_height`, a ½ picture                                                                         | ours      |
| `0025`              | `rkmpp`: option `afbc`, AFBC frames by bit depth                                                                             | ours      |
| `0026`              | `rkmpp` encoders: bitrate bounds around `-b:v`                                                                               | ours      |
| `0027`              | `mpeg4_v4l2m2m` unpacks packed B-frames: a picture per packet                                                                | ours      |
| `0028`              | `v4l2m2m` option `afbc`: Amlogic FBC frames by bit depth                                                                     | ours      |
| `0029`              | `extradata` sent again after a flush, for a decoder that restarts                                                            | ours      |
| `0030`              | the capture queue restarts after a resolution change on no packet                                                            | ours      |
| `0031`              | `rkmpp`: MPEG-2, MPEG-4, VP8 past 1920x1088 refused at open                                                                  | ours      |
| `0032`              | `v4l2m2m` encoders: a picture larger than the driver's refused                                                               | ours      |
| `0033`              | `mjpeg_v4l2m2m` encoder, quality from `-q:v`, full range                                                                     | ours      |
| `0034`              | `mpeg1_rkmpp`, `h263_rkmpp` decoders                                                                                         | ours      |
| `0035`              | `rkmpp`: the stream ends on MPP's end of stream; 8K, seeks after it                                                          | ours      |
| `0036`              | `rkmpp`: option `cacheable`, frames on the cached system heap                                                                | ours      |
| `0037`              | `v4l2request`: option `cacheable`, CAPTURE buffers non-coherent                                                              | ours      |
| `0038`              | `rkmpp`: every packet taken before EAGAIN; resolution changes                                                                | ours      |
| `0039`              | `h264`: option `decode_order`, pictures unreordered, off by default                                                          | ours      |
| `0040`              | `rkmpp`: option `immediate_out`, no reorder delay, off by default                                                            | ours      |
| `0041`              | `vc1`: `AV_CODEC_FLAG_LOW_DELAY` honoured, as MPEG-1/2/4 honour it                                                           | ours      |
| `0042`              | `v4l2request`: option `import_capture`, caller-owned dma-bufs                                                                | ours      |
| `0043`              | `v4l2request` VC-1: slice start codes and repeated headers                                                                   | ours      |
| `0044`              | `-hwaccel_output_delay`: decoded frames held back before passed on                                                           | ours      |
| `0045`              | `v4l2request`: NV15/NV20 where the headers lack them                                                                         | ours      |
| `0046`              | `v4l2m2m`: a codec's coded format is any it maps to, MJPEG's `JPEG`                                                          | ours      |
| `0047`              | `v4l2request`: MPEG-1, on the MPEG-2 controls with our flags                                                                 | ours      |
| `0048`              | `v4l2request`: MPEG-4 a VOP whole where the decoder holds no picture                                                         | ours      |
| `0049`              | `v4l2request`: OUTPUT capabilities read for the codec's format                                                               | ours      |
| `0050`              | `v4l2request`: non-split AFBC 16x16 mapped to its modifier                                                                   | ours      |
| `0051`              | `v4l2request`: the driver's compose top cropped off a frame                                                                  | ours      |
| `0052`              | a picture the driver could not decode comes out flagged as a decode error                                                    | ours      |
| `0053`              | NV16 and NV24 frames in one V4L2 plane: a JPEG decoder's 4:2:2, 4:4:4                                                        | ours      |
| `0054`              | 32-bit RGB as V4L2's unambiguous fourccs, and NV21: an encoder's inputs                                                      | ours      |
| `0055`              | GREY pictures from a V4L2 request decoder: H.264 4:0:0                                                                       | ours      |
| `0056`              | One thread for a V4L2 request decoder, left to choose: frame threads lose 3–7%                                               | ours      |
| `0057`              | A V4L2 request decoder's frames handed out one late: the hardware fed while the caller waits                                 | ours      |
| `0058`              | H.264's tables kept across a flush: a seek no longer rebuilds them                                                           | ours      |
| `0059`              | `-nosw_fallback`: a hwaccel that cannot be set up fails the decode, not the CPU's                                            | ours      |
| `0060`              | V4L2 request: a coded size the driver shrinks is refused, as one it does not list                                            | ours      |
| `0061`              | deinterlace_v4l2m2m: a deinterlacer reading the frames either side, drained at the end                                       | ours      |
| `0062`              | `rkmpp`: 4:2:2 and 4:0:0 frames as `NV16` and `R8`                                                                           | ours      |
| `0063`              | `rkmpp` encoders: the profile set, High for H.264; one MPP lacks refused                                                     | ours      |
| `0064`              | V4L2: NV42 and planar 4:4:4 frames, to feed an encoder                                                                       | ours      |
| `0065`              | V4L2: a multi-buffer frame copied by its planes; a one-buffer frame crashed it                                               | ours      |
| `0066`              | `v4l2request`: NV15 and NV20 frames downloaded as P010 and P210                                                              | ours      |
| `0067`              | `rkmpp` encoders: a frame past 8192x8192 refused at open; past it the encoder wedges                                         | ours      |
| `0068`              | deinterlace_v4l2m2m: `rate=frame`, a frame a frame by the driver's control                                                   | ours      |
| `0069`              | `v4l2request` HEVC: the SPS's reference picture sets, where the decoder takes them                                           | ours      |
| `0070`              | mem2mem decoders stop once the driver ends the session, not stream on a dead one                                             | ours      |
| `0071`              | `v4l2request`: a picture no OUTPUT buffer was free for is refused, not crashed on                                            | ours      |
| `0072`              | mem2mem decoders drain on past a resolution change, never answering EAGAIN to a flush                                        | ours      |
| `0073`              | a VA surface decoded with errors mapped and read, its frame flagged corrupt                                                  | ours      |
| `0074`              | mem2mem decoders take the stream's picture format, chosen once the codec is set                                              | ours      |
| `0075`              | planar 4:1:1 frames in one V4L2 plane: a JPEG decoder's 4:1:1                                                                | ours      |
| `0076`              | `mjpeg_rkmpp`: each packet in an MPP buffer, bringing the frame it decodes into                                              | ours      |
| `0077`              | `rkmpp`: 4:4:4 frames as `NV24`                                                                                              | ours      |
| `0078`              | `mjpeg_rkmpp` encoder: quality from `-q:v`, full range                                                                       | ours      |
| `0079`              | `h264_rkmpp`: H.264 4:2:2 in MBAFF refused on the RK3528, its chroma wrong                                                   | ours      |
| `0080`              | `rkmpp`: a full input waits for a frame only while the caller holds none                                                     | ours      |
| `0081`              | `rkmpp`: H.264 4:4:4 refused at open, which MPP drops without a word                                                         | ours      |
| `0082`              | mem2mem decoders queue the caller's packets, 64 deep, while the input queue is full                                          | ours      |
| `0083`              | mem2mem decoders keep the picture's visible size at a resolution change, not the coded one                                   | ours      |
| `0084`              | mem2mem drains end only when no size change is pending; one met in or just before the drain starts CAPTURE again             | ours      |
| `0085`              | mem2mem decoders take the picture's size from the format their buffers are allocated by, when it differs from the probed one | ours      |
| `0086`              | a hardware codec listed only where the box has its device: Kodi takes the first one                                          | ours      |
| `9999`              | the series' code on 7.1's internals: refstruct, hwaccel and filter types, decoder fields                                     | ours      |
