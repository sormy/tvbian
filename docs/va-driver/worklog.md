# tvb-va-driver worklog

## 2026-11-15: from `research/vaapi` to a package, first runs on boxes

Moved to `va-driver/`, one conf per `BOARD_FAMILY`, built by `./build.sh va-driver <family>` into
`tvb-va-driver-<family>` and planned by the release like the other groups. librga and MPP pinned by
commit. Host check passes throughout. Then the first runs on a box of each family, through
`tools/validate/va_driver.py`.

**All families:**

- Engines were probed by `/sys/module/<driver>`, absent where the driver is built in: Cedrus on
  sunxi64 was. Probed now by `/sys/bus/platform/drivers/<driver>`.
- Sync found its engine through one global, the last decoder opened: two contexts broke it. A
  surface now names the context its picture is due from, cleared when that context closes.
- Suite fixes: mpv takes `--vaapi-device=<node>` as one argument; GStreamer's `va` plugin loads only
  drivers it knows unless `GST_VA_ALL_DRIVERS=1`; `decode.export` dropped, FFmpeg 7.1's CLI cannot
  map VA to DRM for download (`hwmap` stays `vaapi -> vaapi`); no display connected leaves
  `mpv.vaapi` untested, not failed.

**`sunxi-h616` (`tanix-tx1-v2`; `h96max-h313` first):**

- Surfaces' own dma-bufs from the system heap, imported as `V4L2_MEMORY_DMABUF` CAPTURE: the first
  picture decoded, every later one timed out on a `sun50i-iommu` read fault as Cedrus read its
  references. vb2 on 6.18 does not unmap on DQBUF, so not that; `ffmpeg9`'s `v4l2request`, MMAP
  buffers, decoded the same clips bit-exact. Rewritten to MMAP buffers exported, bound late.
- A request that timed out was reused while still queued: `MEDIA_REQUEST_IOC_REINIT` failed `EBUSY`
  and every later one failed with it. Any failed request now restarts both queues.
- VP9: inter frames sent bit depth 0 and no subsampling, which the kernel's frame validation
  refuses; the 10-bit announcement lacked subsampling too.
- JPEG's stateful node has no source-change event; CAPTURE comes up after the first packet.

**`rk35xx` (`r69-1`):**

- The external buffer group held client surfaces + 4 buffers; FFmpeg passes no render targets, so 4.
  Surfaces held all four and MPP refused every packet, the put loop spinning forever. MPP now
  allocates its own; the loop is capped.
- Encode: the RK3528's encoder faulted reading past the input, MPP's preprocessing strides not the
  surface's. Set from the surface on the first frame.
- VP9 profile 2 came out at 8 dB: its NV15 stride, a whole number of pixels, went to the RGA, which
  produced garbage; HEVC Main 10's did not and went to the CPU. NV15 goes to the CPU always.
- `renderD128` is `rockchip-drm`'s on the vendor kernel: the driver is installed as
  `rockchip_drv_video.so`, Lima's name linked to it.
- MPEG-2 and MPEG-4 with matrices decode at 27 and 45 dB through the rebuild, 73 and 68 through
  `ffmpeg9`'s `mpeg2_rkmpp` and `mpeg4_rkmpp` on the original stream. Matched frame by frame, the
  output is both permuted and imperfect. MPP's parser split mode off and MPEG-2 not low delay did
  not fix it. Open.

**`meson-gxl` (`h96max-m20`):**

- The decoder holds pictures 4–6 packets deep, whatever the SPS's reorder depth, and no padding
  changes that. A client's sync on a held picture waited forever: a sync now drains with
  `V4L2_DEC_CMD_STOP`.
- After a drain, `DEC_CMD_START` left CAPTURE returning `EPIPE`: meson's `vdec_decoder_cmd` never
  calls `vb2_clear_last_buffer_dequeued()`. One line fixes it, tested as a swapped module only.
- With that, a drain at the end of a stream works; one mid-stream leaves the decoder unable to go
  on. Decoding H.264, HEVC and MPEG through VA needs a decoder that hands pictures out once decoded.
- A full suite run hung the box off the network, the module still swapped; no log survived.

## 2026-11-15: the ffmpeg9 trace, and meson's held pictures again

Each of ffmpeg9's 42 patches checked against the driver. Taken over: per-engine size refusals (0001,
0031, 0032), headers sent again after a drain or reset (0029), pictures of the old size before a
source change (0013), a VC-1 skipped picture repeating its reference with no request (0002), a
packed B-VOP not sent twice (0023, 0027), H.263 GOB checks and interlaced MPEG-4 refused on Cedrus
(0019), CQP alone on Cedrus's H.264 encoder.

**`meson-gxl`:** a kernel patch taking `V4L2_CID_MPEG_VIDEO_DEC_DISPLAY_DELAY` in place of the
reorder depth, in G12A's H.264 path and HEVC's, set to 0 by the driver: H.264 and HEVC still stopped
at about 21 of 30, a drain at a sync still breaking the decoder. GXLX's H.264 is `codec_h264_ops`,
the microcode's own DPB, not the G12A path; HEVC's hold is not that reorder depth. An access unit
delimiter after each packet, the next start code at once, did not help either. Patch dropped.

## 2026-11-15: meson decodes every codec it has, VC-1 on Cedrus, offers read from the engine

**`meson-gxl` (`h96max-m20`):**

- MJPEG's CAPTURE is three planes (`YUV420M`) whatever is asked: a picture now carries up to three
  planes, interleaved when read. Frames 1–4 of the JPEG clip came out at 71 dB, the 5th not.
- MPEG-1/2/4 and MJPEG lack `V4L2_FMT_FLAG_DYN_RESOLUTION`: the driver subscribed to source changes,
  which succeeds, and waited for one that never comes; the decoder starts only once CAPTURE streams.
  MPEG-2: 0 frames, then 30 of 30 at 69 dB.
- The kernel grants MJPEG 4 CAPTURE buffers and MPEG-4 8, asked for 20 and 24: surfaces held them
  all. Where it grants fewer, each picture is now copied into its surface at once.
- Short 1080p MPEG-4 and MJPEG streams lost their last pictures: `STOP` gave an empty LAST in 1 ms.
  The kernel's `vdec_wait_inactive` takes 50 ms without an interrupt for done, so a drain begun
  after the sync's 1.2 s of waiting ends before the end-of-stream sequence is decoded. A build
  draining at once got MJPEG whole; the driver now drains after 20 ms of quiet. MPEG-4 1080p 3 of 3
  at 72.5 dB, though one cold run still gave 1 of 3. The kernel should start that wait at the
  sequence: todo.
- HEVC Main 10 and VP9 profile 2 come out as 8-bit NV12, as through `ffmpeg9`: now offered, widened
  into P010. Widened at bind time they ran at 7–42 fps; widened only when read, VP9 profile 2 at 185
  fps at 1080p.
- Wrong turn: `cmp.sh` downloaded P010 for any clip named with "10", so SA10143 and SA10091 read as
  0 frames.

**`sunxi-h616` (`h96max-h313`):** a VC-1 slice repeating the picture header (PIC_HEADER_FLAG) goes
to Cedrus without the repeat, its macroblocks from VA's `macroblock_offset`, escaped again, as
`patches/ffmpeg/` `0043`: SA20021 60 of 60 identical to `ffmpeg9`. VA numbers MV modes 1MV,
half-pel, half-pel bilinear; Cedrus takes the bitstream's order, half-pel bilinear first: interlaced
`ilaced_twomv` went from 50 dB luma to identical.

**Offers:** read from the engine, not a table per family. V4L2: `ENUM_FMT`, the profile menu,
`ENUM_FRAMESIZES` (meson) or `TRY_FMT`'s clamp (Cedrus). MPP: its SoC table, linked statically. What
changed against the old tables: meson encodes H.264 Main alone, its menu's last item; Cedrus's clamp
gives HEVC Main 10 and VP9 profile 2 8192×4320 (table 6144×3456), VC-1 4096×2304 (1920×1088); MPP's
RK3528 encoder is 1080p (table up to 8192), its 8K class 8192×4320 (table 8192×8192).

**Cedrus's limits, measured by `tvbian`:** 8-bit HEVC and VP9 decode at 8192×4320, the clamp; 10-bit
stops at 6144×3456, checked when the SPS or VP9 frame control is validated, which `TRY_FMT` cannot
see. The driver now searches each side with `VIDIOC_TRY_EXT_CTRLS` on a context it opens for it, the
codec's format set first: a context set to another codec takes any header, and VP9's needs its
subsampling flags or the core refuses every size. HEVC Main 10 and VP9 profile 2: 6144×3456, a
640×360 clip of each still identical. After `linux-sunxi` `0814` all six FATE VC-1 clips decode
identical through VA-API on `h96max-h313`.

**`meson-gxl`, from `tvbian` on a built 6.18.63:** `meson-codecs` `0033` ends the `EPIPE`, but the
microcode's session is over after a drain's end code: pictures sent after `V4L2_DEC_CMD_START` come
out missing or late. A sync's drain now closes the session and opens another, its headers sent
again, so the driver needs neither `0033` nor `START`. Untested on the box yet.

**`meson-gxl` on 6.18.63 with `0033` and `0034`, the session reopened after each drain:** H.264,
HEVC and VP9 bit-exact, MPEG-2 and MPEG-4 SP by hand 30 of 30 at 69.2 and 68.6 dB, repeatable. In
the suite, back to back, MPEG-2's second decode gave no frames, MPEG-4 SP once 30 dB, VC-1 timed
out: open. H.264 encode had gone with detection, the encoder's menu ending at Main and FFmpeg asking
High first; High is offered on Main again, 30 frames out.

**`sunxi-h616` (`tanix-tx1-v2`, 6.18.63 with `linux-sunxi` `0814`):** the suite exits 0, every VC-1
Advanced clip identical; offers as detected. mpv and GStreamer not installed this run.

**`meson-gxl` on 6.18.63 with `0033`–`0036`:** HEVC and VP9 at 642×362 bit-exact, VC-1 AP interlaced
13 of 13, H.264 and HEVC encode pass. A skipped VC-1 picture still goes to the decoder, for the B
pictures predicting from it, and the surface gets its reference's picture copied at sync, on meson
alone: copied on the host's libavcodec too it gave 22 dB, unexplained.

The suite's MPEG-2 "flakes" are one fault: its PSNR pass decodes beside a software input, which
throttles the VA decode, so FFmpeg syncs a picture before sending the next packet. The MPEG
microcode holds a picture until the next start code; the drain that frees it ends the session, and a
session opened after has no references: 15.8 dB in 4 of 5 runs. The sync's patience counted its own
sleeps only, so each drain's 1 s wait stretched it to about 200 s; it is on the clock now. The fix
is a picture handed out without the next packet, in the kernel.

**`meson-gxl`, the held pictures settled:** `tvbian` found no start code that frees a held MPEG or
VC-1 picture without ending the session; MPEG-4 holds two. FFmpeg's command line syncs each picture
before sending the next, so with MPEG-4 every picture drained, and each new session lacked
references: 1 of 30 once the driver refused predicted pictures; the earlier 30 of 30 runs were
FFmpeg queueing ahead by chance. The owner chose: keep offering them, refuse predicted pictures
after a mid-stream drain until an intra one. The suite checks those cases by timestamp, every
picture out against software's at the same pts.

The owner asked for a switch: `VAAPI_HELD_PICTURES` or `held-pictures` in `/etc/tvb-va-driver.conf`,
`refuse` (default), `off` or `decoded`, read by the stateful backend. Not a kernel parameter: the
kernel serves `ffmpeg9`'s decoders too, which feed ahead and decode these codecs right.

**`meson-gxl`, the suite with the held-pictures check:** MPEG-2 30 of 30 out in all three clips,
every one right; MPEG-4 1 of 30, the rest refused after a drain per picture, as FFmpeg's command
line syncs each; H.264 encode with CBR passes. The skipped-picture copy put a wrong picture out in
`vc1-ap`, as it had on the host: removed, and `vc1-ap` came out 6 of 60, every one right.
`vc1-ap-slices` still lets one wrong picture through after a drain (17 dB): open.

**`meson-gxl` H.264's hold, from `tvbian`:** 3 of 12 pictures held for Baseline, 6 of 12 for High,
500 ms after the last packet. The microcode's reorder depth (`AV_SCRATCH_0` bits 8–15) at 0 frees at
most one more and breaks High and multi-reference clips; even at 0 two stay. VA does not give the
stream's reorder depth, so the driver cannot set it either: the hold is the microcode's design.

**`ffmpeg9` with VA-API and `patches/ffmpeg/` `0044` on `h96max-m20`:** `-hwaccel_output_delay N`
holds N frames back before they are downloaded. H.264 High 4 of 30 and wrong at 0, 30 of 30
bit-exact from 1; HEVC Main 6 dB at 0, bit-exact from 1; 1080p MPEG-4 3 of 3 from 1; MPEG-4 with
matrices 30 of 30 at 63 dB at 4. The 640×360 MPEG-2 and MPEG-4 clips lose their last 2 pictures at
every N, a sync failing at the end of the stream, where Debian's FFmpeg 7.1 gave MPEG-2 30 of 30:
open.

The display nodes' names, `meson` and `sun4i-drm`, are dropped from the packages: `vainfo` opened
the driver through `meson` on `h96max-m20`, mpv's DRM output still did not, so they served nothing.
The render nodes' names stay: `panfrost`, `lima`, and `rockchip` where the display holds
`renderD128`.

**Nothing per engine without a reason:** the backend is the first whose probe finds offers, not the
one whose kernel driver name exists; Cedrus's 24 Mpixel JPEG cap is read from `TRY_FMT`, which
`linux-sunxi` `0803` makes trim by area (6000×4000 and 4000×6000 decode, 6000×6000 refused, on
`h96max-h313`); encode rate controls are the bitrate menu's. Meson's encoders list VBR alone: the
CBR that passed there was the kernel encoding VBR. Kept, each for a reason the engine cannot be
asked: MPP's interlaced MPEG refusal, Cedrus's interlaced MPEG-4, meson's scaled codecs, MPP's size
classes, the 20 ms a sync waits before taking a picture for held.

**Every box on its current kernel** (`h96max-m20` and `tanix-tx1-v2` on 6.18.63 from `main`, `r69-1`
on 6.12.69): `rk35xx` and `sunxi-h616` pass the suite whole, Cedrus's H.264 encoder taking the
bitrate menu's VBR and CBR, GStreamer's `va` elements passing. `meson-gxl` with `meson-codecs`
`0037`: every MPEG-4 clip but the interlaced one 30 of 30 through FFmpeg's command line, 1 of 30
before; HEVC and VP9 at 642×362 identical. Interlaced MPEG-4 at 38.7 dB and one wrong picture in
`vc1-ap-slices` remain.

## 2026-11-16: Cedrus decodes into the surfaces' memory

`h96max-h313` (H616, 6.18.63): GStreamer's `vah264dec` decoded 1080p at 18–22 fps with one thread
near 85%, 79–89% of the samples `__memcpy_generic` in `surface_bind_picture`'s copy. GStreamer
exports every surface at pool setup, or derives it for a crop copy, so every surface had memory of
its own and every picture was copied in, read from Cedrus's write-combined buffer.

**Surfaces' dma-bufs as `V4L2_MEMORY_DMABUF` CAPTURE, again:** the first picture already faulted,
`sun50i-iommu` read fault at row 13 of the picture (640×368 at 0x2080): Cedrus's deblocking reads
back what it wrote. vb2 maps an imported CAPTURE buffer `DMA_FROM_DEVICE` unless the driver sets
`vb2_queue.bidirectional`, Cedrus does not, and the IOMMU maps it write-only. The CMA heap faulted
the same. `V4L2_MEMORY_FLAG_NON_COHERENT` MMAP buffers are allocated for the same direction, so not
those either. The worklog's reference faults of 2026-11-15 were this, not the references.

**Done instead:** the other way round. Each surface decoded into gets a CAPTURE buffer of its own
for the context's life, and a surface with no memory of its own takes that buffer's export as its
memory: at its first picture, or at the export or derive GStreamer does first, from a decode context
of its size and format. Pictures decode in place; references are vb2's timestamps on the surface's
buffer, which is queued again only when its surface is decoded into. A surface with memory of its
own (Chromium's import) or another layout (an 8-bit surface of a 10-bit stream), and AFBC, keep the
bound picture and copy.

Throughput, 288 frames each, `sync=false`, old → new:

| Clip            | DMABuf export (WebKit's) | VAMemory  | system memory |
| --------------- | ------------------------ | --------- | ------------- |
| H.264 1080p     | 22.7 → 95.5 fps          | 96 → 95   | 21.4 → 23.8   |
| H.264 4K        | 5.9 → 24.8               | 25 → 25   | 25 → 25       |
| VP9 4K          | 6.2 → 34.5               | 34 → 34   | 35 → 35       |
| HEVC 1080p      | 25.2 → 140               | 142 → 140 | 23.5 → 26.0   |
| HEVC 4K         | 6.6 → 48.9               | 49 → 49   | 49 → 50       |
| HEVC Main 10 4K | 3.3 → 28.0               | 28 → 28   | 28 → 28       |

CPU on the export path from 78–91% to 12–56%. System memory at 1080p stays CPU-bound: GStreamer
crops 1088 to 1080 for a sink without crop meta, `gst_video_frame_copy` reading Cedrus's uncached
memory; no copy is the driver's.

**WebKit, sandbox on:** the earlier attempt played nothing because the old driver's surface memory
for GStreamer's export came from `/dev/dma_heap/system`, which is root's alone and absent from
WebKit's bubblewrap sandbox: a memfd, which is no dma-buf, and the web process died at the pool's
setup. The lent buffers need no heap: 1080p H.264 and 4K VP9 play at 24 fps. 4K H.264 cannot keep
real time on Cedrus whatever the driver: about 25 fps flat out, 180 of 288 frames late through
`gst-launch` with the old driver as with the new.

## 2026-11-16 — one build, GStreamer as a client, speed

- GStreamer's `va` elements as a second client on every clip: VP8 failed `vaRenderPicture` with
  invalid parameter, GStreamer sizing the slice as the whole frame and offsetting it past the frame
  header; the slice is now what the buffer holds past its offset. 10-bit failed negotiation:
  GStreamer takes only a 10-bit format for a 10-bit stream, `rk35xx` lists NV12;
  `patches/gst-plugins-bad` `0001` lets it narrow. Wrong turn: MPEG-2 read 23 dB until `psnr` paired
  pictures by one timebase; MBAFF read 1 frame until raw frames replaced `y4menc`'s, which tags each
  interlaced frame.
- Refusals judged by pictures out, not the engine's interrupts: other work on a shared box moved
  them, and `mpeg4-interlaced` read "not refused" twice.
- Speed: 4K clips of 600 frames, the best of three, start-up taken off by a one-picture run. 120
  frames and one run gave FFmpeg HEVC 160 fps, then 48, on the same driver.
- One build: every backend, libmpp linked in, the driver under `lima`, `panfrost`, `panthor`,
  `etnaviv`, `v3d` and `msm`. Devices listed from `/sys`, the numbered nodes the fallback. Cedrus's
  AFBC kept where CAPTURE lists it and the client listed the modifier, in place of
  `gpu_is_panfrost()` and HEVC and VP9 by name; the stateless backend is `v4l2-request`.

## 2026-11-17 — `meson-gxl` on the single driver

- The single driver offered no H.264, HEVC or VP9 on the M20: `v4l2-request` went first and took the
  box on meson's stateful nodes alone, its MJPEG decoder and H.264 encoder. It now takes a box only
  with a stateless decoder; the M20 gets `v4l2m2m` and its 13 decode profiles, the H313 and the M2
  Plus their backends as before.
- `meson-gxl` HEVC ran at a quarter of `ffmpeg9`'s own `v4l2m2m`: tracing the decoder's interrupts
  showed it idle 200 ms at a time, 12 s of a 16 s run, with every input slot queued and its CAPTURE
  buffers free. `vaEndPicture`, waiting for a free OUTPUT buffer, polled on after one freed until a
  picture came or the 200 ms ran out, and the decoder makes none without the next packet. It now
  returns once one frees: HEVC 1080p 38 to 149 fps, HEVC 4K 19 to 34, against `ffmpeg9`'s 156 and
  32; the suite fails nothing it did not before.

## 2026-11-17 — mainline `rkvdec`, and what the desktop shows

- The M2 Plus on `rk35xx-next2`: the stateless backend handled single-planar nodes alone, and
  `rkvdec` is multi-planar; it now takes either, the node with the largest size. H.264 P frames
  still broke. An ioctl trace beside `ffmpeg9`'s own request path found it: `rkvdec` lays its
  pictures out from the device's current SPS, and refuses a new one with `EBUSY` while it has
  buffers, streaming or not. The SPS is now set before a picture's buffer is chosen, the session
  rebuilt once if refused. H.264 and VP9, 1080p and 4K, decode bit-exact at 91 to 98% of `ffmpeg9`'s
  rate; Cedrus decodes as before.
- The desktop check on the M2 Plus dropped frames at 4K60 in mpv: H.264 270 of 600, HEVC 54, VP9
  363, and as many on the real 2256x1504 screen. Not the driver: MPP decodes the 25 Mbit/s H.264
  clip at 43 fps natively, VA at 42; HEVC and VP9 reach 88 and 71 fps through VA, mpv 46 untimed
  with the Mali-450 at 95% load and its top clock, whatever mpv's pool or output.
- The M20's CAPTURE budget is 288 MiB, two dozen 4K pictures, as the kernel now grants what CMA
  holds; 192 MiB left 4K at the decoder's minimum, copying every picture.
- The M20 checked at 4K on 7.3.5 gave VA pictures unlike software's, every codec, and as many on
  6.18.64 and on the committed backend; `ffmpeg9`'s own decoders were exact, and the suite's short
  clips passed. Two faults. A sync drained the decoder 40 ms into a session, as the 20 ms quiet was
  counted from before the 80 ms CAPTURE setup, and the pictures after the drain lost their
  references: the quiet now starts with CAPTURE, and scales with the picture, as a 4K one takes
  longer than 20 ms; without the scaling 4K failed again. And a hidden VP9 frame, its own packet
  once FFmpeg splits the superframe, took a CAPTURE buffer as a picture: the decoder dropped the
  next shown one, every 12 frames. It now goes out with the next in one superframe; a show-existing
  header after it instead stopped the decode. Six clips, H.264, HEVC and VP9 at 1080p and 4K, four
  runs each: every picture exact.
- On the H313 as a desktop user, mpv showed no 4K clip: `/dev/dma_heap/system` is root's, so a
  surface's own memory fell back to a memfd, which is no dma-buf, and the compositor refused it. The
  suite runs as root. The package's udev rule opens the heap to `video`; both 4K clips now play to
  their end.
- `rk35xx` VP9 1080p ran at 185 fps against MPP's 349: MPP pads a VP9 row to an odd multiple of 256
  bytes, so no picture landed in a surface's memory and each was copied. Memory laid out again as
  MPP decodes reached 336, but broke GStreamer's odd-size H.264, then its VP9 at 9 dB: GStreamer
  exports one surface at the start and takes its layout for every surface's, so a surface derived
  and let go was not enough to keep. Re-laid now for VP9 alone, and never once a surface was
  exported; FFmpeg only derives one to test. VP9 1080p 326 fps, the suite as before.
- `vp9-switch` lost the last picture before each size change through FFmpeg on `rk35xx`: FFmpeg
  closes the context at a change, and the MPP decoder went with that picture still in it, so its
  sync failed. A context now drains every picture its surfaces wait for before it closes. The suite
  gained `h264-switch` and `hevc-switch`, as a site's player switches on every codec; all three
  decode 90 of 90 identical on `rk35xx` and `sunxi-h616`.
- A browser switches size on every codec, so the suite gained `h264-switch` and `hevc-switch`, and
  every switch clip went to 360p, 720p, 360p: at 854 wide GStreamer pads its rows, and its checksums
  could not meet FFmpeg's. FFmpeg scales every picture to the first one's size unless told
  `-noautoscale`, so 30 frames read as wrong on every codec. Through GStreamer on `sunxi-h616`, VP9
  back down to 360p came out as garbage or stopped: GStreamer keeps one context through a VP9 size
  change, and the session set up again in place broke on the way down. It is now closed and opened
  anew, as a new context's is: all three switch clips 90 of 90 identical through FFmpeg and
  GStreamer, three runs each.
- GStreamer's JPEG on `sunxi-h616` read 28.7 dB, and FFmpeg's pictures through the driver were the
  same bytes: the suite read GStreamer's raw frames as limited range against a full-range JPEG. Read
  as full range, 77 dB, as FFmpeg's.
- FFmpeg through the driver on `sunxi-h616` fell to 55% of the engine's rate, 1080p and 4K alike,
  with twice the CPU; GStreamer kept its rate. Not heat and not the kernel: 6.18.63 and 6.18.64 both
  read 16.3 s, cool. FFmpeg derives one surface's image at start, to see whether it can, and a
  surface derived once had become seen for good, so that one kept its own memory and each picture
  decoded into it was copied. A surface is seen again while its derived images are open; GStreamer
  keeps the layout of an export, which the driver-wide flag covers. HEVC 1080p 127 to 173 fps,
  `rk35xx` VP9 1080p still 335.
- On `rk35xx`, GStreamer's VP9 switch gave 65 of 90 pictures: it keeps one context through a size
  change, and MPP's own resize lost some on the way. A VP9 key frame of another size now gets a
  decoder anew, as the stateless backend's does: all three switch clips 90 of 90 identical through
  FFmpeg and GStreamer.

- GStreamer through the driver on `meson-gxl` stalled after 9 to 131 of 600 pictures: GStreamer
  syncs a picture before sending the next packet, and meson's decoder hands one out only after later
  packets, so the driver drains, and a drain ends meson's session and its references. The microcode
  has no low-latency mode. GStreamer's own `v4l2h264dec`, `v4l2h265dec` and `v4l2vp9dec` decode all
  600, so the package's generator no longer tells GStreamer to load the driver where the meson
  decoder is.
- `sunxi-h616` VP9 ran at 71% of the engine's rate at 1080p and 81% at 4K, a fixed cost a picture,
  with 1.9 ms more kernel time a frame than `ffmpeg9`'s own path. Counting the syscalls through an
  `LD_PRELOAD` shim found it: fewer ioctls than FFmpeg's own, but an `mmap` and `munmap` a frame,
  each surface's memory mapped whole as an engine buffer was lent to it, which no client read. A
  surface's memory is now mapped on first use: VP9 1080p 98%, 4K 100%, HEVC 1080p 100% of
  `ffmpeg9`'s rate.
- `rk35xx` offered no JPEG. MPP's JPEG decoder runs only through its task API: an output buffer
  handed with each packet, and the packet itself in an MPP buffer; plain memory failed every picture
  with "check buffer found NULL pointer". The suite's engine count missed `jpegd`'s interrupt. JPEG
  now decodes through VA at 76 dB, FFmpeg and GStreamer, and 1080p MJPEG at 145 fps against
  software's 61 on four threads.
- `rk35xx` JPEG encode through MPP's JPEG encoder, offered on `VAEntrypointEncPicture` beside the
  slice encoders: 40 dB at the default quality, H.264 and HEVC encodes unchanged. GStreamer's
  `vajpegenc` does not preroll here either, as on `sunxi-h616`.
- GStreamer's `vajpegenc` never prerolled, on `sunxi-h616` and `rk35xx` alike: it reads
  `VAConfigAttribEncJPEG` for how many Huffman tables it may send, and the driver answered nothing.
  It now reports baseline JPEG as its writer makes it, three components in one scan, two of each
  table: GStreamer's JPEG encode 36 dB on `rk35xx`, 39 dB on `sunxi-h616`.

- HEVC on `rk35xx-next2`: `rkvdec` decodes a frame at a time and parses each slice header itself,
  reading the SPS's short-term sets from controls VA has nothing to fill. The stateful path's
  rebuild already writes each set inline against an SPS that names none, so `rkvdec` takes those
  slices, parameter sets left out, as FFmpeg's own path sends them. Every picture failed until the
  SPS was set as the device's own value before buffers, as with H.264. The suite's engine count
  missed mainline's `video-codec` interrupts. HEVC 1080p 97%, 4K 99 to 100% of `ffmpeg9`'s rate;
  every HEVC, H.264 and VP9 clip identical.
- JPEG on `rk35xx-next2`: `rockchip-jpegd` lists its coded format as `JPEG`, Cedrus's as `MJPG`, and
  the driver looked for `MJPG` alone. Either is taken now, and a profile two candidates match is
  offered once: 76 dB, 1080p MJPEG at 280 fps; the H313's and M20's offers unchanged.
- HEVC Main 10 on `rk35xx-next2`: `rkvdec` writes NV15, and lists it only once the device's SPS says
  10 bits, so the probe tells it first, and CAPTURE takes NV15 where P010 is not listed; the picture
  is unpacked by the CPU when read. Main 10 identical; Cedrus's P010 as before. Every decoder the
  RK3528 has now runs through the driver on mainline.
- GStreamer into system memory on `sunxi-h616` ran 1080p60 at 28 fps, `va` and GStreamer's own
  `v4l2sl` decoders alike, 33 ms of CPU a frame: Cedrus's pictures were uncached, and each was read
  out by the CPU. Its CAPTURE queue takes cache hints, so its buffers are now asked for
  non-coherent, with V4L2's own cache upkeep skipped as a CPU read syncs the dma-buf: H.264 130 fps,
  VP9 112; FFmpeg on the GPU path as before, the suite unchanged.
- WebKit's WebRTC encodes through `vah264enc` alone. Its settings, CBR, `target-usage=1`, a GOP, no
  B frames, AVC out of `h264parse`, hold on every family: key frames exactly at `key-int-max` 15 and
  60, no B frames. CBR holds within 10% a second on `rk35xx`; `sunxi-h616` overshoots its first
  second 2.7 times; `meson-gxl` offers no CBR. A key frame asked for mid-stream, as on a peer's PLI,
  came at once, but Cedrus-enc kept its own GOP count beside the client's, giving extra key frames
  on the old cadence: the V4L2 encoders now take the longest GOP the device allows, and every IDR
  the client marks is forced.
- GStreamer finds the `va` encoders on `meson-gxl` too: the generator loads the driver everywhere
  and ranks only the `va` decoders out there.
- GStreamer into system memory through MPP runs at 45% of its rate in `VAMemory`: GStreamer's own
  copy of each frame, for a sink taking no `GstVideoMeta`; WebKit takes it.
- GStreamer's VP9 through MPP ran 1080p at 138 fps, 60% of it in the driver's copy: GStreamer
  exports its surfaces before the first picture, so they kept the plain layout and MPP's padded rows
  could not land in them. A surface made after a VP9 decode config, as FFmpeg and GStreamer make
  theirs, is now laid out as MPP writes VP9 from the start, the rule read from MPP at five sizes:
  GStreamer 264 fps, FFmpeg 283; 4K, whose rows MPP does not pad, as before. Every VP9 clip
  identical through both, switch clips included.
- A call in the browsers, on `sunxi-h616`: GStreamer ranks its `va` encoders out, so WebKit picked
  `openh264enc`; the generator ranks them first now, and WebKit builds `vah264enc`. Chromium 156
  takes the encoder with `AcceleratedVideoEncoder`: its VA encoder initializes and encodes at 360p
  and 540p, but the call's canvas gives it 3.5 fps, WebRTC drops below 360p, and Chromium encodes
  that in software. Firefox ESR 153 has no VA encoder: its FFmpeg encoder opens `libx264`, so its
  encode prefs are not shipped.
- WebKit's call on `sunxi-h616` failed `not-negotiated`: it asks for Constrained Baseline, and
  Cedrus-enc wrote Main, its default, as the V4L2 encoders never set the profile control. The
  client's profile is set now: the stream says Constrained Baseline, Main or Main for High, as
  asked; the suite's encodes unchanged. `meson-gxl`'s encoder lists no Constrained Baseline.
- MJPEG through MPP spent half its time copying each picture out of MPP's buffer into the surface. A
  surface made after a JPEG config is now laid out as `jpegd` writes NV12, and decoded into in
  place: FFmpeg 1080p from 154 to 189 fps, a third of the CPU; GStreamer as before, at 134; JPEG
  still 76 dB through both.
- 10-bit through MPP ran at half its native rate, every picture narrowed from NV15 to NV12 by the
  CPU a sample at a time, staged at 16 bits: MPP's HEVC decoder takes its pixel format from the
  stream alone, so the engine cannot narrow it. Four 8-bit samples now come straight from each
  five-byte group: HEVC Main 10 1080p from 152 to 225 fps, 4K from 36 to 69 against MPP's 79; the
  10-bit clips as before, through FFmpeg and GStreamer. `tests/unit/test_pixels.c` checks the
  narrowing against the packed samples.
- The narrowing split across two cores, the luma's top half on a helper thread: HEVC Main 10 1080p
  from 228 to 258 fps, 86% of MPP's rate; 4K 70 fps, as before, bound elsewhere.

- `meson-gxl`'s suite with the cached-capture, GOP and profile changes: 52 pass as before. Two
  checks flip run to run on either build, `mpeg4-sp` and GStreamer's `hevc-odd`.
- `rk35xx` against `ffmpeg9`'s MPP decoders, the current build: H.264 98%, VP9 96 to 97%, HEVC 92 to
  94%, HEVC Main 10 86 to 88%. HEVC's remainder is the stream parsed twice, by FFmpeg for VA and by
  MPP again; no copy of the driver's stands out.
- `meson-gxl` against `ffmpeg9`'s V4L2 decoders, frames left on the GPU: H.264 1080p 100%, HEVC
  1080p 134%, VP9 1080p 92%, 4K 99%. Read back, 4K H.264 and HEVC stop after 1 and 9 pictures, on
  today's builds and the installed one alike: FFmpeg syncs a picture meson's DPB still holds, and
  the drain ends the session.
- The V4L2 encoders copied each input picture into their own buffer. Where the device takes dma-bufs
  on a single-plane OUTPUT, as Cedrus-enc behind the IOMMU does, a surface laid out as it reads now
  goes in as it is, and one laid out otherwise is copied into memory of ours. Cedrus-enc asks a row
  past the picture, which the heap's whole pages hold, so a surface's memory is now counted as those
  pages. 720p `vah264enc` on `sunxi-h616`: 8% less CPU, 52 to 55 fps; the encodes byte for byte as
  before, the suite unchanged.
- The narrowing on four cores, a band each: HEVC Main 10 1080p 253 fps against two cores' 246, 4K 69
  as before. Bound by memory, not the cores: two kept.
- `rk35xx-next2`'s candidate with the VOP IOMMU on: H.264 98 to 99%, HEVC 97 to 99%, VP9 98 to 100%,
  HEVC Main 10 93% at 1080p and 100% at 4K, of `ffmpeg9`'s `v4l2request` rate. The kernel adds
  `rockchip,rk3528-vpu-dec`, so VP8, MPEG-2, MPEG-4 and H.263 are offered; MPEG-4 and H.263 give no
  picture through the driver and leave the VPU stalled
  (`rk_iommu ... Enable stall request timed out`), VP8 and MPEG-2 dead after them through
  `ffmpeg9`'s own path too, which decodes MPEG-4 on a fresh boot. No `/dev/dma_heap/system`.
  GStreamer's `vp9-switch` differs from the first size change on.
- MPEG-4 on `rk3528-vpu-dec` hung the VPU: `linux-sunxi` `0805`'s VOP control gained the VOL's
  `vop_time_increment_resolution` and the latest reference's coding type in its reserved bytes, and
  the driver's copy of the header still sent zeros. VDPU2 parses video packet headers by that
  resolution; Cedrus ignores both. The driver fills them now; the host's checks pass.
- On a clean boot of the next build, MPEG-4 through the driver with the resolution filled still
  stalls `rk3528-vpu-dec` at its first picture (`rk_iommu ... Disable paging request timed out`),
  and the VPU stays dead after; interlaced MPEG-2 alone is refused. VP8 and progressive MPEG-2
  decode identical before it, through FFmpeg and GStreamer. Something else in the request differs
  from `ffmpeg9`'s own.
- The RGA for the 10-bit narrowing, dropped untried: RGA2-enhance reads NV15, but librga upstream
  ships binaries alone, and nothing shows RGA2 beats two cores where memory already bounds 4K. The
  narrowing in NEON instead, 16 samples a step from four groups by one table lookup and two per-lane
  shifts; `tests/unit/test_pixels.c` covers rows long enough for several steps.
- The MPEG-4 stall on `rk3528-vpu-dec` was the zero resolution alone: on a clean boot every MPEG-4
  and H.263 clip decodes at 68 to 73 dB, VP8 and MPEG-2 after them. Hantro holds CAPTURE across
  requests, so it gets the per-packet requests Cedrus does; a queue that does not advertise
  `V4L2_BUF_CAP_SUPPORTS_M2M_HOLD_CAPTURE_BUF` gets the whole VOP in one request, and no request is
  marked to hold where the queue cannot.
- A 10-bit readback on `rk35xx-next2` ran at 3 fps: the CAPTURE memory is uncached, and the
  narrowing's overlapping loads read it several times over. Each row is copied whole into cached
  memory first: 1080p 38 fps, 4K 10.5, an 8-bit readback 42 fps for the same uncached reason.
- `rk35xx-next2` with Hantro beside `rkvdec`: GStreamer names a second node's stateless decoders for
  the node, `v4l2slvideo6h264dec`, which the generator did not rank out, so WebKit took it over
  `vah264dec`. The generator now ranks out every node's. HEVC through `vah265dec` outside WebKit:
  1080p 298 fps, the suite exact; FFmpeg 97% of `ffmpeg9`'s own.
- H.264 and HEVC in WebKit on `rk35xx-next2` decoded at 3 to 9 a second, VP9 at full rate.
  GStreamer's DMABuf path names no render targets and exports every surface first, each lent a
  CAPTURE buffer; at the first picture `rkvdec` refused the SPS with buffers allocated, the session
  was set up again, and the exported surfaces kept the freed buffers' memory, so each picture was
  copied, uncached. The stream's size and depth are now the device's SPS before its buffers, for
  H.264 and HEVC at any depth: GStreamer into DMABuf H.264 1080p 47 to 342 fps, HEVC 46 to 344, 4K
  93; every H.264 and HEVC clip identical.
- Falkon on `rk35xx-next2` with the SPS set before buffers: H.264 files at the clip's rate at
  1080p60, 4K30 and 4K60, HEVC at 4K30 and 4K60, from 0.9 times at best. One HEVC 1080p60 run
  decoded nothing.
- GStreamer's `vp9-switch` on `rk35xx-next2`: luma is identical in every picture, chroma wrong from
  the first size change on. In GStreamer's 720p NV12 the right chroma sits at row 768, `rkvdec`'s
  64-aligned height, where 720 is read; the buffer is the size of a surface's own memory at the
  plain layout. CAPTURE reports 1280x768 on a reopen as on a fresh open, so the stale offset is the
  surface's, not the session's.
- GStreamer's `vp9-switch` on `rk35xx-next2`: GStreamer reads one fresh surface's layout at each new
  size and takes it for all, before the decoder reopens there, and `rkvdec` writes 720p at 768 rows.
  A new surface is now laid out as the decoder writes its size, asked of the device on a handle of
  its own with OUTPUT at that size (`TRY_FMT`), once a profile and size: all three switch clips 90
  of 90 identical through FFmpeg and GStreamer, DMABuf decode at full rate.
- The NEON narrowing on `rk35xx`'s vendor kernel, on the R69-1: HEVC Main 10 1080p 274 fps against
  MPP's 312 (88%), 4K 72 against 81 (89%), two points over the C loop's on the M2 Plus: memory
  bounds it there; it earns its place on `next2`'s readback. GStreamer's HEVC 1080p60 into DMABuf on
  `next2`, 20 runs: every one whole in 3.5 s, no kernel line.

## 2026-11-19 — the GPU's alignment, and mpv on Wayland

- YouTube in Falkon on `sunxi-h616` failed at its small sizes: Panfrost logged "rejecting image due
  to unsupported offset or stride alignment" for each picture. Cedrus pads an NV12 row to 32 bytes,
  854 wide to 864, and Panfrost imports a linear plane only at whole 64 bytes; the decoder's buffer
  was lent, planned and exported at its own pitch. It now is only where pitch and plane offsets are
  64-byte aligned; elsewhere the surface keeps its own aligned memory and gets each picture copied
  in. mpv on a headless `labwc`, VP9 854x480, 426x240 and 642x362, H.264 854x480: 61 pictures
  refused before, none now.
- `mpv --hwdec=vaapi` failed in every suite run: its DRM output finds "no primary DRM device" where
  the display and the GPU are two devices, as on the H313; the driver was never reached. Through
  Wayland, as on the desktop, H.264, VP9 and HEVC decode through VA and import with no copy. The
  suite's `mpv.vaapi` now plays the odd-size clip on a headless `labwc` and fails on a refused
  picture.
- An FFmpeg on an RK3518 had sat two days in a futex decoding VP9 through MPP, every thread asleep.
  Three waits on MPP had no bound: the loops taking whatever MPP hands out in decode and sync, which
  a size change MPP announced again and again would keep in MPP's own waits, and both polls of the
  JPEG task API. Each is bounded now, 64 takes a call and 2 s a JPEG, and fails rather than waits.
  The hang's own cause is not known. The R69-1's suite passes as before but for GStreamer's 10-bit
  clips, which need `gst-plugins-bad`'s `0001`, not installed there.
- `rk35xx-next2` with cache hints on `rkvdec`'s and Hantro's CAPTURE and `vb2-dma-contig` syncing a
  non-coherent buffer, on the 3518D: the driver's non-coherent CAPTURE takes effect unchanged.
  Readback: HEVC 1080p 42 to 91 fps, 4K 25, HEVC Main 10 1080p 38 to 73, 4K 10.5 to 22; every clip
  right through FFmpeg and GStreamer. H.264 MBAFF was wrong first, the kernel compressing collocated
  motion vectors on a stream with field macroblocks, and identical once fixed. Interlaced MPEG-2
  decodes on Hantro, 73 dB, where the suite expected every `rk35xx` to refuse it as MPP does: a clip
  `REFUSED` lists now passes refused or right.
- Firefox ESR 153 on the H313, `browser.py`, 1080p60: with its decoder sandbox on, the engine's
  interrupts never move and every clip decodes on the CPU; with `MOZ_DISABLE_RDD_SANDBOX=1` FFmpeg
  asks for `VAAPI_VLD` and decodes about 60 a second, H.264, HEVC and VP9. Shown, 3 to 8 a second
  either way: Firefox's drawing, not decode. The generator now sets the variable where the engine is
  MPP or `cedrus`, `rkvdec` or `hantro-vpu`; on the M20 it stays unset. `MOZ_ENABLE_WAYLAND` is not
  needed: ESR 153 takes Wayland by itself. Only the H313's GPU runs Firefox here; `lima` lacks
  GLES 3.
- mpv on the M2 Plus's own screen, `rk35xx-next2`, in labwc on HDMI, flips counted by
  `drm_vblank_event_delivered` over 10 s, 1080p60 clips. `--vo=dmabuf-wayland` with the output at
  1920x1080: H.264, HEVC and VP9 600 flips, 0 dropped, the decoded NV12 on the primary plane, no GPU
  and no copy. At the panel's 2256x1504 the picture is scaled, labwc draws it on the Mali-450 and
  flips 30 a second. `--vo=gpu`: `lima` refuses the import (`EGL_BAD_ALLOC`), mpv decodes on the CPU
  and drops 654 of 958. HEVC Main 10 does not play: the P010 surface goes to `scale_vaapi` for NV12,
  and the driver has no `VideoProc`.
- `VideoProc`, `src/vpp.c`: NV12 or P010 into the output surface's format at its size, on the CPU; a
  source region at the top left is taken, as FFmpeg's HEVC surfaces are taller than the picture. The
  suite's `vpp.*` turns HEVC Main 10 and VP9 profile 2 to NV12 by `scale_vaapi`: 53.7 and 58.8 dB on
  the host, HEVC Main 10 53.7 on the M2 Plus. mpv `--vo=dmabuf-wayland` on the M2 Plus, output
  1920x1080, HEVC Main 10 at 30 fps: 301 flips in 10 s, VA decode, mpv at 39% of a core. A first try
  narrowed rkvdec's 10-bit to NV12 surfaces instead; its box runs used an old package, so they
  showed nothing, and the conversion serves every client that asks, so it went.
- MPP no longer narrows 10-bit on its own (`narrows_ten_bit` gone): every 10-bit config lists P010
  first and NV12 second, a P010 surface exports MPP's NV15 as it is, and a client that shows 8-bit
  only asks `VideoProc`. The R69-1, vendor 6.12: 83 pass, 76 before. HEVC Main 10 and VP9 profile 2
  30 of 30 identical, 56 and 61 dB narrowed; `vpp.*` 53.7 and 58.8 dB; GStreamer's own
  `gst-plugins-bad`, without `0001`, decodes both at 63 dB, where it failed with NV12 alone. WebKit
  taking P010 from MPP is not tested: no WebKit browser on the R69-1.
- `pixels.c` narrows P010 by NEON (`vld2q_u8`, the high bytes) on two cores, as it does NV15, and
  unpacks NV15 to P010 by NEON, two groups a step through one table lookup. 1080p HEVC Main 10, 300
  pictures, on the R69-1 by `ffmpeg -benchmark`: decode alone 2.7 ms of CPU a picture; `VideoProc`
  to NV12 9 ms more, about 3 of them the kernel's cache upkeep; a P010 download 47 ms a picture in
  C, which since MPP lists P010 every reading client paid, and 17 ms by NEON, identical to software.
  mpv on HEVC Main 10 on the M2 Plus stayed at 39 to 40% of a core, its source there not read back.
- `VideoProc` crashed GStreamer's `va` plugin on the request backend: registering `vapostproc`, it
  exports a surface with only a `VideoProc` context open, and `request_lend_backing` took that
  context for a decoder and read its codec. A crashed plugin is blacklisted, so every `va` element
  went: the suite said only "lists a driver only on a DRM render node". Lending now looks at decode
  contexts alone, a `VideoProc` context takes its pipeline buffer alone, and the suite's
  `gstreamer.va-plugin` fails on a crash or a blacklist. GStreamer gets a registry of its own. The
  H313 then 90 pass, none failing; the M20 as the driver before this change on every check.
- NV15 narrowing read each row into a buffer of its own first, against uncached decoder memory;
  MPP's buffers are allocated cacheable and `rkvdec`'s CAPTURE takes cache hints since this week, so
  the copy only cost. The R69-1 on next2, 1080p HEVC Main 10, 300 pictures to NV12 by `VideoProc`:
  2.7 s of user time with the copy, 1.9 s without, every picture identical between the two.
- 2026-11-20: next2 on the RK3528 and RK3518 runs the GPU at 800 MHz on 22 mV less than vendor, and
  is suspected of the M2 Plus's power-on resets; every next2 result on them is void until that is
  fixed, the entries above included. Measured again on the R69-1 under vendor 6.1: NV15 narrowed to
  NV12 by `VideoProc` without the row copy, 300 pictures identical to the build with it, 2.5 s of
  user time against 3.2; the suite 89 pass, none failing, 10-bit 30 of 30 identical, `vpp.*` 53.7
  and 58.8 dB, GStreamer 10-bit 63 dB.
- `extras/gst-plugins-bad` and its `0001` dropped: `0001` let GStreamer narrow where a driver listed
  no 10-bit format, and every 10-bit config lists P010 since MPP's narrowing went. Debian's own
  `gst-plugins-bad`, unpatched, decodes 10-bit through the driver at 63 dB on the R69-1.
- `vaEndPicture` on MPP's surfaces waited for MPP to take the target before it returned: one picture
  in flight, MPP's start passed to the client's decode thread. Chromium's trace on the M2 Plus,
  YouTube 4K60 VP9, showed decode calls at a median 6.8 ms and a p99 66 ms, 81% of the slow ones
  that wait. The wait moved to the next call's start, and the hold is taken again as soon as the
  picture comes out; one buffer is still free at a time, which MPP takes first in, first out. With
  AFBC on: median 2.8 ms, p99 23 ms, 56.8 of 60 pictures a second shown. The R69-1 under vendor 6.1:
  the suite 89 pass, every picture identical, VP9 with alt-refs and the size switches included.
- AFBC by the decoder's own variant, and a box-wide switch for clients that list no modifier.
  `rkvdec` on next2 7.3.5, the R69-1, 4K60 decode only, linear then AFBC: VP9 5.47 to 4.47 s, HEVC
  2.88 to 2.20 s, H.264 2.59 to 2.34 s. MPP on vendor 6.1, AFBC into the surfaces Chromium makes:
  the layout planned from `mpp_buf_slot.c`'s sizing matched MPP's own on all three codecs (pitch
  5760 at 4K, 4 rows down for H.264 and HEVC, 0 for VP9), and 4K decodes at 112, 115 and 97 fps.
  Chromium on the M2 Plus, YouTube 4K60 VP9, its video on Cluster0 as `YU08`: 56.8 of 60 pictures a
  second shown. The switch read `TVB_VA_AFBC=0` as on at first; a value is on only for `1` now.
- With the AFBC code in and its switch off, the suite: the H313 on 7.3.5 90 pass, the R69-1 on next2
  7.3.5 80 pass, none failing on either; every clip identical or within its PSNR as before. No clip
  asks for AFBC, so Cedrus's probed AFBC is not exercised by it.
- The GStreamer DMA "hang" on MPP was GStreamer's latency tracer: the same 4K VP9 alt-ref pipeline
  to `DMA_DRM` caps plays in 4.2 s without it and never ends with it; HEVC 4K too. Played in real
  time into `fakevideosink` with QoS, neither the build before the stall fix nor after shows a late
  picture: GStreamer decodes ahead of its sink, so a slow call hides in its queue.

## 2026-12-04 — MPP probing on first use

- MPP's `0001` rewritten so no caller changes: the SoC, platform, runtime and server services start
  from their getters under `pthread_once`, and the HAL registries keep every HAL and match the SoC
  at lookup. The old `0001` made `mpp_singleton_init()` the caller's, which FFmpeg's `rkmpp` codecs
  never call. A container off Rockchip loading MPP, static or shared, logs nothing; vanilla logged
  the SoC and platform probes. The M20: `ffmpeg9 -version` printed "can not found match soc name"
  before, nothing from MPP after. The M2 Plus: H.264 and HEVC decode through `h264_rkmpp` and
  `hevc_rkmpp`, 30 of 30 frames each; `vainfo` names the `rkmpp` backend; a VA decode of H.264 runs
  all 30 frames. The driver's host check passes.

## 2026-12-05 — `src/va-driver` and a recipe

- The driver is a project of its own, `src/va-driver`, with a Makefile: libva, libdrm and MPP by
  `pkg-config`, MPP from the `rkmpp` recipe's `librockchip-mpp-dev` (1.1.0, the commit pinned
  before, with `0002` added). The host check's engine is our FFmpeg 7.1.6, its `0039` the
  `decode_order` the old FFmpeg 9.0.2 build was patched for. `packages/media/tvb-va-driver` packages
  it, held as before; the probe ships in it, `/usr/libexec/tvb-va-driver/va_probe`.
- The package's build runs `make check`: 133 pass, 0 FAIL, the 33 UNTESTED GStreamer and VC-1
  mapping lines as before. Its files are the old step's plus the probe.
- FFmpeg 9.0.2 on the Mac refused `-top 1` for `mpeg2-interlaced`, an option it no longer has;
  `setfield=tff` marks the field order instead, on 7.1 and 9.0. The clip probes `tt`.
- The M2 Plus, vendor 6.1.172, the new package installed, `tools/validate/va_driver.py`: 95 pass, 0
  FAIL; `va.mpv.vaapi` UNTESTED, no labwc there, as on 2026-12-04; no speed line slower.

## 2026-12-05 — damaged streams

- The suite gains `damage.*`: one clip a codec and profile, each damaged five times in each of four
  ways by FFmpeg's `noise` filter (the first packet hit hard, bytes flipped thin or thick, a packet
  dropped), decoded through VA with a 20 s limit; then the kernel log and the clean clip's decode
  are checked.
- The host, the CPU engine: every clip passes but `vp9-p2`, past 20 s on dense damage, repeat 3, on
  both runs; its cause is not known yet.
- The 3518D, vendor 6.1.172, `rkmpp`: `h264-high`, `hevc-main` and `hevc-main10` past 20 s on most
  of their 20 decodes, `vp9-p0` and `vp9-p2` on 3 and 6 with an `mpp_rkvdec2` line in the kernel
  log, `mpeg2` and `mpeg4-sp` on one each; VP8, H.263 and JPEG pass. The clean clip decodes
  identically after every one. Without the limit, header-damaged H.264 ends in 25.3 s and HEVC in
  23.1 s: not hung, about 0.8 s a picture, the backend's 200 ms waits for pictures MPP never
  returns. FFmpeg's own `rkmpp` path, the same damage, 25 times each, on the 3518 and the M2 Plus:
  no hang and no task timeout, as it stops at the first errors.
- The host's hang is FFmpeg's: with frame threads, its VP9 decoder returns on a hwaccel error
  without reporting the frame's progress, and a frame thread waiting on that frame waits for ever.
  One thread or slice threads end at once. 7.1.6 and 9.0.2 have it, master has `goto fail`.
- A failed picture reported at `vaSyncSurface`, `vaEndPicture` returning success, ended the hang
  (0.05 s), and broke every client that downloads: FFmpeg's `hwdownload` fails, and FFmpeg stops the
  decode there. A VP9 clip with a key frame every 10 pictures, its first packet damaged: 1 picture
  of 21; the committed driver, its error at `vaEndPicture`, 21 of 21 identical to software, FFmpeg
  dropping the damaged picture and recovering at the key frame. Reverted: the hang is FFmpeg's to
  fix.
- The MPP backend's 0.8 s a picture, traced: a stream whose header MPP cannot parse never gives a
  layout, and each packet waited 200 ms for one; each surface's drain at the end waited 2 s, past
  MPP's end-of-stream frame. A drain now ends at that frame. Waiting for a layout once a context,
  tried first, took header-damaged H.264 on the 3518D to 1.3 s from 25.3, and broke recovery: a clip
  with a key frame every 10 pictures, its first packet damaged, came out 77 of 80 pictures, 30
  identical to software, against 80 identical with the committed driver, its first good picture sent
  to MPP before the memory it lands in. Dropped: the never-recovering clip takes 7.1 s, every
  recovering picture identical. The suite gains that case, `damage.*-recover`.
- The 3518D's kernel line was `timeout 0 abort 0 force_dequeue 1`: the vendor `rkvdec2` link stopped
  at a bad task and reset, its recovery, also seen through FFmpeg's `rkmpp`; the box logged no real
  MPP timeout. The suite's fault pattern no longer takes a 0 flag for one.
- With both, the once-only wait still in: the host's suite, all 12 `damage.*` pass. The 3518D,
  `tools/validate/va_driver.py`: 105 pass, 0 FAIL, `va.mpv.vaapi` UNTESTED as before; every offered
  damage case passes; no speed line slower. The M20, 6.18.66 with `meson-codecs` 0043–0045, before
  the fixes: every offered damage case passes.
- FFmpeg's VP9 hang, backported: master's `goto fail` on a hwaccel error, `bcce32320166`, as
  `ffmpeg/0000-11` and `ffmpeg9/0000-01`. On the host, our FFmpeg 7.1.6 with it and the committed
  driver: all 15 `damage.*` pass, `vp9-recover` included.
- The 3518D on our FFmpeg, the committed driver's error handling: 106 pass, 2 FAIL, `hevc-recover`
  and `vp9-recover`, no picture out. The committed driver fails them the same way. MPP decodes the
  damaged first HEVC or VP9 picture and hands it out with `errinfo`; the backend dropped it,
  `vaSyncSurface` failed, and FFmpeg's `hwdownload` ends the decode. H.264 passed only because MPP
  skips its damaged picture, `discard`. Failing the picture at `vaEndPicture` when no layout came in
  200 ms changed nothing: MPP had given one.
- A picture MPP decoded with errors is now handed out, marked: its surface's `vaSyncSurface` returns
  `VA_STATUS_ERROR_DECODING_ERROR`. Handed out unmarked, the three recovery clips ran to the end,
  every picture from the second key frame identical to software, HEVC and VP9's damaged ones MPP's
  concealment. FFmpeg's `hwcontext_vaapi` took any failed sync as fatal: `0073`, in both series,
  maps a surface whose sync says `DECODING_ERROR`, flags the frame corrupt and warns. With both: the
  same, 10 warnings each for HEVC and VP9, the damaged picture and the 9 that depend on it.
- The 3518D, `tools/validate/va_driver.py`, our FFmpeg 7.1.6 and this driver: 108 pass, 0 FAIL,
  `va.mpv.vaapi` UNTESTED as before; all 15 offered damage cases pass, the three recoveries
  included; no speed line slower.

## 2026-12-06 — the request backend's damaged pictures; mpv, Firefox and Kodi

- R69-1, vendor 6.1.172, MPP, our FFmpeg 7.1.6: 108 pass, 0 FAIL, `va.mpv.vaapi` UNTESTED; the three
  recoveries pass.
- The M2 Plus, next2 7.3.7, `v4l2-request`: 95 pass. FAIL `h264-mbaff`, decode and GStreamer, 29 of
  30 pictures; `vp9-recover`, 12 of 20 out, none identical; GStreamer's VP9 36.2 fps against
  FFmpeg's 81.6. FFmpeg's own `-hwaccel v4l2request` recovered the damaged VP9 clip, 20 of 20
  identical: ours failed it, 13 `Failed to end picture decode issue: 23`. A buffer `rkvdec` dequeues
  with `V4L2_BUF_FLAG_ERROR` failed its request, and `reset_queues` cancelled the requests behind
  it.
- The backend now delivers that picture marked damaged, `vaSyncSurface` returning
  `VA_STATUS_ERROR_DECODING_ERROR`, and resets the queues only on an ioctl's failure. The M2 Plus:
  the three recoveries 20 of 20 identical, VP9 with 9 marked; the suite 96 pass, FAIL only
  `h264-mbaff`, decode and GStreamer.
- `mpv.conf` moved from the desktop session to `clients/`: `tvb-va-driver` ships `/etc/mpv/mpv.conf`
  byte for byte as `tvb-desktop` did.
- Firefox on the H313, `browser.py`, the test's own VA prefs dropped, `tvb-va-driver.js` alone: the
  video engine's interrupts move in every playback case; UNTESTED for no screen. The call FAIL is
  November's, the same log.
- trixie's Kodi 21.2 on the 3518D, on GBM, a forced HDMI output: software decode. Kodi gives libva
  the display's device, `card0`, the VOP having no render node: libva looks for `rockchip`, and
  cannot authenticate a primary node Kodi holds as master; `vainfo` on `card0` fails while Kodi
  runs. libva gives up in `vaGetDriverNames`, before any driver loads. `patches/libva` `0001` goes
  on there; the driver is linked under `rockchip`, `sun4i-drm` and `meson` too. With both, Kodi's
  codec reads `ff-h264-vaapi`, its EGL interop test passes, `rkvdec` takes 432 interrupts in 30 s.
  The shadow is held until a person has watched it.

## 2026-12-06 — VP9 profile 2 on next2

- The M2 Plus, next2 7.3.7: `rkvdec`'s VP9 profile menu lists 2, and `tvb-va-driver` offered only
  profile 0. The 10-bit probe set a 10-bit header for HEVC alone; set for VP9 too, still not
  offered. `strace` of `vainfo`: the frame header taken, CAPTURE still NV12 and `AN68`. The probe's
  context was never set to its coded format, so `rkvdec` read the header as HEVC's, its default, and
  kept 8 bits. HEVC Main 10 was offered only because HEVC is the default.
- The probe now sets the coded format first, through `v4l2_set_coded`, which the request backend's
  context setup shares. VP9 profile 2 offered; a 1080p 10-bit clip 90 of 90 pictures identical to
  software. The suite: 100 pass, the four `vp9-p2` cases among them; FAIL only `h264-mbaff`, decode
  and GStreamer.

## 2026-12-06 — a stopped run's leftovers

- `tools/validate/va_driver.py` deleted the suite's directory on the box when a run ended early, and
  left the suite and its running FFmpeg going there until their next write failed. It now kills the
  suite's process group first, the remote shell's PID written beside the suite, while that leader's
  command line still names the run's directory. R69-1, a run interrupted at 60 s: no directory, no
  process left. The committed runner, interrupted twice, left nothing at once either: the window is
  the case running when the run ends.

## 2026-12-06 — MPP's layout wait at a headerless packet

- The MPP backend waited up to 200 ms after each packet for MPP's layout, so a stream MPP cannot
  parse waited at every packet. A wait once a context, tried on 2026-12-05, broke recovery. MPP lays
  a stream out from its sequence header alone: a packet now says whether it carries one
  (`packet_info.headerless`), and a headerless packet, no layout known yet, is not waited for. H.264
  and HEVC set it where the front end leaves its SPS out, MPEG-2 and MPEG-4 where they leave the
  sequence header or VOL out, VP8 at any frame but a key frame, VP9 at an inter frame. VC-1 keeps
  the wait: its headers hang on field pairs and its profile's container.
- The 3518D, the suite's header damage, five seeds, before and after: H.264's worst 7.5 s to 1.5 s,
  HEVC's 4.2 s to 2.5 s; 1.5 s is a clean run's floor there. Software decodes none of these streams
  either: the damage breaks the first packet's NAL length. VP9, VP8 and MPEG-4, three seeds of
  first-packet damage: within 0.1 s of a clean decode.
- The suite on the 3518D, Debian's FFmpeg 7.1.5: 106 pass, FAIL `hevc-recover` and `vp9-recover`, no
  picture out. Debian's `hwdownload` ends the decode at the first picture marked damaged. Our FFmpeg
  7.1.6 with `0073`, the four codecs marked too: 108 pass, the three recoveries 20 of 20 identical.

## 2026-12-06 — the suite in modules

- `tests/vaapi_test.py`, 1842 lines, split a module a concern by a script that moves each
  definition's text: 147 definitions before and after, each unchanged as parsed. The host's run: 244
  lines, each key and verdict as the build before; the M2 Plus's run each key and verdict as its
  last. `rebuild_case` and `gstreamer_decode_case`, 72 and 57 lines, are now a verdict over shorter
  steps: the host's run again as before, 38 rebuilds passing.

## 2026-12-06 — damaged pictures out marked, not frozen or ended

- The 3518D, MPEG-2 with its first packet damaged: 32 s for 30 pictures, against 2.2 s clean, the
  same without this day's MPP wait change. A libva trace: each `vaSyncSurface` 1.0 s, returning
  `DECODING_ERROR`. MPP lost the damaged picture; the sync's patience ran out, it drained and reset
  MPP, and MPP's MPEG-2 parser drops every P and B picture after a reset until an I (`resetFlag`),
  and a B until it holds two references: each cost the next second and the next reset, until the
  stream's next I.
- A picture MPP would so drop is not sent: the backend counts the references since its reset, and
  MPEG-2 marks its B pictures (`packet_info.bidirectional`). Failing it at `vaEndPicture`, the first
  try, ended FFmpeg's decode after seven. It now comes out black, marked damaged, as does any other
  picture an engine fails or a reset loses: `vaEndPicture` fails only a feature the driver does not
  take. A reset at a lost picture gives up every picture still pending in the context: FFmpeg's
  MPEG-4 frame threads had five in flight, each then waiting its own second (7.3 s).
- A picture handed out with nothing behind it could not be read:
  `Failed to read image from surface`, and FFmpeg ended the decode. The black picture is the
  surface's own memory, painted; a surface a client reads undecoded, as FFmpeg after its own parser
  drops a picture, reads black too.
- The 3518D, five seeds of first-packet damage: MPEG-2 at most 3.4 s, MPEG-4 3.3 s, each as many
  pictures as software; the black pictures read Y 16.
- The damage case missed all of it: it decoded with `-f null`, so no picture was ever synced. It now
  reads every picture back, as a player does, and fails a decode more than 3 s past the clean clip
  or with fewer pictures than FFmpeg's software decode of the same damage. An exit status is no
  measure: FFmpeg ends with no picture written whenever its `hwdownload` never saw one, software
  too.
- A size change in GStreamer's VP9, one context throughout, synced with no picture named: the first
  give-up painted the target picture of the new size black, `gstreamer.vp9-switch` 2 frames off.
  Only a sync for a lost picture gives the others up now.
- The 3518D, H.264 with thin damage: every case of the new test over its limit, 4.6 s against 2.2 s
  clean. A trace: each sync 0.2 s, the first 1.0 s, waiting for a picture MPP had dropped while it
  handed out later ones. The driver numbers each picture as it is sent, and MPP hands them out in
  that order: one sent before a picture already out, and not out itself, is lost at once. 2.1 s, 30
  pictures as software's 30.
- The host, the lavc engine: MPEG-2 over 3.1 s, each picture FFmpeg's decoder dropped waiting out
  its second, although the CPU's sync drains everything at once. Its sync now says the picture lost:
  0.1 s, as clean.
- MPEG-4, a damaged picture coded as a sprite (`S`) in a sequence without sprites: refused as
  unsupported, so FFmpeg lost it. It is damage, so it comes out black and marked; a sequence that
  enables sprites is still refused.
- The 3518D, MPEG-2 dense damage: 4.2 s in five runs of six, against 1.1 s clean. Each picture timed
  as it came out: one 3.0 s gap before the last three, black. The lost picture's sync waited its
  second, then told MPP the stream ended and waited ten times 200 ms for a word MPP never sent. A
  drain now ends at the first wait that brings nothing: 2.4 to 2.5 s in six runs of six, 12 pictures
  as software's 12.
- Debian's own FFmpeg 7.1 ends a decode at `VA_STATUS_ERROR_DECODING_ERROR`, the mark libva
  documents for a damaged picture and Intel's driver sends; our `ffmpeg` shadow reads it (`0073`).
  Nothing more is needed to keep the two paired: `tvb-base` pins our repository at 990 against
  Debian's 500, so apt keeps the shadow's `+tvb` build even once Debian's own version is newer.
- The full suite on the 3518D after the give-up by send order: clean MPEG-2 and MPEG-4 ASP at 21 dB,
  their last picture black. MPP's MPEG-2 and MPEG-4 parsers show a B picture before the reference
  sent ahead of it, so at a clip's end the held P was taken for lost. Draining at once instead
  brought it back, but cost H.264 4.7 to 6.1 s on thin damage, each drain resetting MPP. The backend
  now places each picture in MPP's own output order, a B picture between the two references it is
  shown between, and MPEG-4 marks its B pictures: every clean picture as software's, H.264 thin
  damage 2.1 s, MPEG-2 dense 2.4 s.
- WebKit's empty HEVC 1080p60 run on `rk35xx-next2`, outside WebKit: a 10 s 1080p60 HEVC clip
  through `vah265dec` into DMA-BUF caps, as WebKit takes it, 30 runs on the M2 Plus, each 600
  pictures of 600 in 1.6 s. Not GStreamer's VA path alone.
- The first pictures on `rk35xx`: a 10 s 1080p60 HEVC clip, each of its first 30 pictures timed as
  FFmpeg hands it out, three runs a path. The 3518D: VA first at 1.0 s, worst gap 17 to 22 ms;
  `hevc_rkmpp` first at 0.94 to 0.98 s, worst 7 ms. The M2 Plus on next2: VA first at 1.9 s on the
  boot's first run, then 0.84 to 0.88 s, worst 10 ms; `v4l2request` 0.79 to 0.80 s, worst 6 ms. The
  decoder keeps pace from the first picture; a stutter seen by eye lies past it.
- GStreamer's VP9 at half FFmpeg's rate on next2 was the speed test's sink: `fakesink` takes no
  video meta, so `vavp9dec` copied each picture to system memory, 40% of its time in
  `gst_video_frame_copy_plane`; FFmpeg's side keeps its pictures in VA surfaces. Into
  `fakevideosink`, pictures left as `VAMemory`, 4K, GStreamer against FFmpeg: the M2 Plus H.264
  48.4/48.6 fps, HEVC 104.0/101.5, VP9 80.8/80.3; the 3518D 45.0/45.9, 94.1/91.5, 76.3/75.1;
  GStreamer's CPU a frame below FFmpeg's on every one.
- The speed runs time our `ffmpeg`'s own decoder beside VA, `speed.native.<codec>`: MPP's
  `<codec>_rkmpp`, `v4l2request` on a stateless driver, `<codec>_v4l2m2m` on `meson-vdec`. 4K, VA's
  share of it: the M2 Plus on next2 H.264 100%, HEVC 98%, VP9 99%; the 3518D 100%, 96%, 98%. HEVC
  Main 10 on the 3518D, 4K60, 240 pictures: VA 51.0 fps against `hevc_rkmpp`'s 58.1, the M2 Plus
  67.8 against 69.2. On the 3518D, `perf` and `perf probe` with a symbolized build: 9 of 60 pictures
  unpacked from NV15 into the one surface FFmpeg derives at start, and every picture's
  `mpp_get_frame` syncing MPP's cached buffer for the CPU, 9% of the samples. MPP's group uncached
  instead: 25.4 fps on the GPU, 3.0 read by the CPU, against the cached 50.7 and 16.0; kept cached.
- A 10-bit picture, which MPP decodes into its own buffer, was copied into a surface that had memory
  of its own: the one FFmpeg derives at start kept it, and each picture after landed there unpacked
  from NV15. Held where MPP put it now, that memory dropped while no client has seen it; a reader
  converts the picture then. The 3518D, 4K60 Main 10: 50.8 to 54.8 fps on the GPU, 15.9 to 16.8 read
  by the CPU, the first 60 pictures' MD5 unchanged; the suite 111 pass, none failing or slower.
- MPP syncs every picture it hands out of a cacheable group for the CPU (`mpp.c`'s
  `mpp_buffer_sync_ro_begin`, skipped only on an uncached buffer), and the 10-bit path decoded into
  MPP's own cached group: 12.2% of the 3518D's samples in `dcache_inval_poc` under `mpp_get_frame`,
  on pictures no CPU read. Every codec but JPEG now decodes into memory the driver allocates and
  commits to an external group, as 8-bit already did; MPP takes it for uncached and leaves it alone,
  and the driver syncs before its own reads. A 4K60 Main 10 clip, 240 pictures: CPU a frame 6.59 to
  5.22 ms (`hevc_rkmpp` 2.55), the GPU's rate unchanged at 72.0 against 72.4 fps (`hevc_rkmpp`
  75.8), 18.3 read by the CPU against 18.2, the MD5 software's; `dcache_inval_poc` gone from the
  profile. The suite 111 pass, none failing.

## 2026-12-08 — a GPU's render into an exported surface ran past it

- Sunshine streaming 4K from the M2 Plus: lima's MMU faulted reading `0x80808080` and both fragment
  processors timed out, the screen black until the GPU recovered. Sunshine clears the chroma plane
  to 0.5, 0x80, and the Mali-450 writes whole 16-row tiles: an NV12 surface's chroma, half its
  luma's 16-aligned rows, is a whole tile only when the height is a multiple of 32.
- `va_probe`'s `export-render-<W>x<H>`, a surface exported write-only with separate layers as
  Sunshine does, each plane's last tile row against its buffer: before, 1280x720 short by 8,192
  bytes, 3840x2160 by 28,672 and 640x360 by 2,048; 1920x1080 and 2256x1504 whole. The chroma rows
  now sized to whole tiles: every size passes, the probe's other checks too, and an H.264 720p
  encode decodes through VA and in software.

## 2026-12-08 — AFBC off while the screen is captured

- A stream showed Chromium's AFBC video as noise: the GPU composites a capture and cannot read AFBC.
  `afbc_chosen()`: the AFBC setting, unless `$XDG_RUNTIME_DIR/tvb-screen-captured` exists; with the
  setting off the flag changes nothing. Chromium's GPU process on the box has no seccomp filter and
  the system's mount namespace, so it sees the file. Unit tests pass, the flag's two cases included.
- On the M2 Plus, Sunshine's Desktop app creates the flag as a stream starts: present during one. A
  decoder chooses its layout as it starts, so a playing video changes at its next decoder.

## 2026-12-08 — an IDR a client forced came without its headers

- Moonlight over Sunshine on the M2 Plus froze after a Wi-Fi loss and gave up: it asked for an IDR,
  Sunshine had one encoded, and Moonlight logged `Waiting for IDR frame` for 5–11 s, then
  `Reached consecutive drop limit`. Moonlight takes a frame as an IDR only from the SPS opening it.
- The stream from `h264_vaapi` on the V4L2 encoder (rkvenc, next2): `7 8 5 1×59 5 1×59 5 1×59`, the
  first IDR alone with SPS and PPS, for a GOP's IDRs and forced ones alike. rkvenc lists
  `prepend_sps_and_pps_to_idr`, default 0; `backend_v4l2m2m` never set it.
- Set at open: `7 8 5 1×59 7 8 5 1×59 7 8 5 1×59`. The same stream, 90 s with a clip playing, four
  Wi-Fi losses: each cost Moonlight 1–2 frames before the IDR it asked for.
- `encode.<codec>.idr-headers` in the suite: an IDR forced every 10 frames, each checked for its
  parameter sets. On the M2 Plus: `pass: 3 IDRs of 3 forced, 0 without headers`.

## 2026-12-08 — H.264 MBAFF through `rkvdec`: row caches sized for progressive

- The VA suite's `h264-mbaff` on the M2 Plus, next2 7.3.8: 30 pictures through `tvb-va-driver`, none
  bit-exact with software, luma PSNR 6 to 10 dB; the first macroblock-pair row whole, the rest
  striped. FFmpeg's `v4l2request` on the same kernel: 30 of 30 exact. On the RK3518 the same clip
  stops at its second picture with `EIO` (reported by the kernel session).
- Not the size: FFmpeg creates context and surfaces at 640x384, VA's height 24 macroblocks.
- Every `VIDIOC_S_EXT_CTRLS` and queued OUTPUT buffer logged through an `LD_PRELOAD` shim, both
  paths, three pictures: SPS, PPS, scaling matrix and decode parameters equal but `level_idc` (VA
  carries none; 51 against the stream's 30); the slice bytes equal to the NAL's end.
- The VA path set two SPS more than pictures: `announce_format`'s, `FRAME_MBS_ONLY`, before
  streaming. `rkvdec` allocates its row caches at OUTPUT `STREAMON` from the current SPS
  (`rkvdec_h264_rcb_bits`: intra row `width * 44` for MBAFF against `width * 11 * planes`, deblock
  `2 + 12 * depth` against `2 + 6 * depth`), so an MBAFF picture overran them.
- The session now announces the stream's interlacing and starts again when a picture's SPS differs
  from it. `h264-mbaff` on the M2 Plus: 30 of 30 exact.
- The RK3518 (`h96max-3518`), 7.3.8 next2 by kexec, a debug build with `fail_next_job` at 0: with
  the driver before the change one picture, then `internal decoding error`; with it, 30 of 30 exact,
  the kernel quiet.

## 2026-12-08 — a refused stream's surfaces: black, and the suite's refusal check made real

- The suite on `rk35xx-next2` (M2 Plus): `mpeg4-interlaced` 1 of 30 pictures. All 30 `vaEndPicture`
  return `VA_STATUS_ERROR_UNIMPLEMENTED`; FFmpeg's flush still hands out one surface it began, at
  the last timestamp. The H313 does the same; there the surface held a capture buffer lent before
  MPEG-4's refusal, mostly zeros, where the M2 Plus's read black.
- The refusal of an interlaced VOL moves into MPEG-4's `prepare`, before a buffer is lent; `prepare`
  runs in dump mode too, where H.264's touches no device. The flushed surface then reads black on
  both: H313 16/128 through the new driver from `/var/tmp`, the installed one mostly 0.
- The suite's refusal check counted pictures without downloading them, so none ever came out of it:
  it now downloads them, and passes a refusal whose pictures are all black. `rk35xx-next2` joins
  `REFUSED` for `mpeg4-interlaced`.

## 2026-12-08 — MBAFF under the kernel's row-cache refusal

- The M2 Plus, a release next2 7.3.8 with `media-rkvdec-vdpu381-rcb-sram-priority.patch`, which
  refuses a mid-stream SPS needing larger row caches with -EBUSY. The installed driver: `h264-mbaff`
  30 of 30 and `h264-switch` 90 of 90 identical, through FFmpeg and GStreamer, no rkvdec error in
  `dmesg`. The restart on an interlaced SPS sets it before buffers, so the refusal never reaches it.

## 2026-12-09: AFBC listed for a codec Cedrus does not compress

- On the H313 (7.3.8) Chromium got no context: `vaCreateContext failed`, the clip decoded on the
  CPU, the video engine's interrupts still. Chromium's file sets `TVB_VA_AFBC=1`; with it FFmpeg's
  VA decode of H.264 1080p60 fails the same way, without it decodes at 139 a second. Cedrus lists
  `AS12` for an H.264 stream and `VIDIOC_S_FMT` keeps NV12 (its AFBC covers VP9 and H.265); the
  request backend refused the format it did not ask for.
- The backend now drops compression where the engine keeps its plain format: H.264 at 139 a second
  with the switch on, VP9 still `AS12`.

## 2026-12-09: H.264 High encode written as Main on `rkvenc`

- `video.py --engine vaapi --suite profile` on the 3518 (7.3.8 next2, `rkvenc`): High `broken`, its
  stream read back as Main; Constrained Baseline and Main pass at 53.6 dB. The v4l2m2m backend set
  the encoder's Main for VA's High on every engine, for `meson-gxl`, whose menu ends at Main;
  `rkvenc`'s lists High.
- High is offered on the encoder's High where its menu lists it, on Main where not; the profile set
  is the first the device takes. The same suite: High passes at 53.6 dB, the other two unchanged.
- The M20 (7.3.7, `meson-venc-h264`, menu Main alone), the same suite: High written as Main, as
  designed, which the suite counts `broken`; Main `software`, the encoder's interrupt not among
  `/proc/interrupts`' lines at rest, so the suite sees no hardware; both as before the change, whose
  only Main candidate is unchanged.
- Tried: High not offered where the menu ends at Main. On the M20 (7.3.7) FFmpeg 7.1's `h264_vaapi`
  with no `-profile` then fails, "No usable encoding entrypoint found for profile
  VAProfileH264High": it asks High and takes no other. Main's fallback for High is back.
- With the fallback back, the M20 (7.3.7): `h264_vaapi` with no `-profile` writes 30 frames, Main;
  the suite's Main passes at 50.4 dB, High is `broken`, a Main stream where High was asked.
- `video.py`'s profile check now counts a stream of a lower profile that the asked one's decoder
  plays (Constrained Baseline, Main, High) as `unoffered`: High on the M20 (7.3.8, `meson-venc` with
  Constrained Baseline and Main) reads `unoffered`, Main written, 50.4 dB.

## 2026-12-09: a call's encoder handed surfaces laid out for a decoder

- Chromium's call on the M2 Plus (6.1, MPP, `TVB_VA_AFBC=1`) left the hardware encoder for OpenH264
  in 3 runs of 5. At each resolution change MPP refused the input:
  `invalid set w:h [960:540] stride [1440:0]`. The surfaces were the driver's own, in the AFBC
  layout (pitch 12 bits a pixel, no chroma offset): new surfaces took the newest decode config's
  layout, and the call's receiving decoder shares Chromium's VA display with its encoder. With AFBC
  off, 3 runs of 3 kept the hardware.
- A config that does not decode now clears that profile. The same call, AFBC on: hardware in 5 runs
  of 5, 29.7 to 30.0 sent, no stride error. 4K60 H.264 and VP9 in Chromium, every layout: 57.5 to
  60.0 on screen.

## 2026-12-09 — AFBC off while captured, on MPP

- The M2 Plus on 6.1.172, MPP, H.264 High 1080p with `TVB_VA_AFBC=1`, FFmpeg reading back 30
  pictures: without `tvb-screen-captured` the decoder writes AFBC and the readback is refused
  (`Invalid argument`); with it, linear, md5 `7753dfcc`, the same as with `TVB_VA_AFBC=0`.
- `session.headless.capture-flag` on the box: the flag raised by a `grim` capture, cleared 3.0 s
  after.

## 2026-12-10 — a surface's fences

- Sunshine on the M2 Plus streams a 60 fps clip numbered in bars, its packets dumped: 5 of 335
  frames torn, 8 a step back. The engines ignore a dma-buf's fences: Sunshine's NV12 conversion ends
  in `glFlush`, and the encoder read the surface the GPU still drew; mpv's surfaces, shown by the
  compositor, were decoded into while its capture still read them.
- `surface_wait_writes` before an encode (the fences a reader waits for, `DMA_BUF_SYNC_READ`),
  `surface_wait_idle` before a decode (all, `DMA_BUF_SYNC_WRITE`), each bounded by
  `SYNC_PATIENCE_MS`. Encode wait alone: 331 frames, none torn, 5 steps back, each after a picture
  from ahead. Both: 334 frames clean; 580 frames with 3 torn and 2 back, all at the clip's loop,
  where mpv seeks to its start.
- `stream.py`'s `order` check, both waits in: none older, none torn in 1800 frames, but Sunshine's
  stream falls from 23 to 8.8 frames a second and its host latency from 29 to 183 ms. Which wait,
  and on which fence, is next.
- The same working tree with and without the two calls, bind-mounted over the installed driver for
  `stream.py` on the M2 Plus. Without: 23.4 frames a second received, 11.5 new, host latency 30 ms,
  103 older than the one before, 13 torn. With: 8.7 received, 8.2 new, 184 ms, 1 older, none torn.
  `strace` on the waits themselves: Sunshine's 72 in 8 s at most 0.5 ms, mpv's 480 together 0.19 s,
  every `DMA_BUF_IOCTL_EXPORT_SYNC_FILE` succeeding on 6.1.172. The cost is not in the waits.
- Each wait alone, the same way. Decode wait only: 22.8 received, 10.6 new, 30 ms, 5 older, 7 torn.
  Encode wait only: 9.2 received, 9.0 new, 179 ms, 57 older, 7 torn. The decode wait is free and
  removes nearly every step back; the encode wait carries the whole slowdown, as Sunshine's own
  `glFinish` did (about 10 new pictures a second): waiting for Sunshine's GPU conversion is slow,
  and the stream was fast only by encoding surfaces the GPU had not finished.
- The M20's readback failure, traced by the kernel side: two `meson-codecs` 0057 bugs (the replay
  after `CONFIG_DONE` starting past an SPS-first chunk; a drain with no picture held ending without
  a LAST buffer), and ours: the multi-instance H.264 microcode takes about 190 ms on a session's
  first picture, past `QUIET_MS` (20 ms), so `m2m_sync` drained after picture 5 and reopened the
  session on picture 6, a P picture no decoder can start from. Change, untested: a session's first
  picture gets `FIRST_PICTURE_QUIET_MS` (250 ms) before it counts as held.
- Reverted, never needed: on the M20's 7.3.8 with the fixed 0057, the H.264 1080p60 clip read back
  through the installed driver and through the one with `FIRST_PICTURE_QUIET_MS` alike: 2137 of 2137
  pictures bit-exact against software, 26.1 s each, no session aborted. The kernel's two fixes were
  the whole bug.
- The suite on the host (`./build.sh package-test packages/media/tvb-va-driver`) failed
  `encode.{h264,hevc}.idr-headers`. Two causes, neither the box encoders': the check wanted the
  parameter sets right before an IDR, where x264 writes an SEI between (SPS, PPS, SEI, IDR); and the
  CPU engine's libx265 makes a forced IDR a CRA inside its open GOP (`-forced-idr 1` alone: 20, 21,
  21; with `open-gop=0`: 20, 20, 20). The check now takes the parameter sets anywhere since the
  picture before, with unit tests; the engine sets `open-gop=0`. 154 checks pass, none failing.
- `request.h`: `request_restart`'s declaration had split `request_set_compound` from its comment.
  `test_vaapi_test.py`'s `unittest.main()` moved below its last test class.
- The box suite on the M2 Plus (6.1.172), the polished driver bind-mounted over the installed one:
  118 pass, 22 unoffered, none failing; `va.speed` flags FFmpeg's and GStreamer's H.264 and
  GStreamer's VP9 against 2026-12-08's CPU a frame (2.53 to 4.63 ms, 1.19 to 3.47, 2.03 to 4.26).
  The installed driver, run straight after as the control: 4.51, 3.34 and 4.14 ms, the same frame
  rates. The waits cost about 0.12 ms a frame (3 to 4%); the rest is the box's since then.
- Cedrus reports `bytesperline` 0 for its AFBC formats, and the request backend exported that as the
  pitch: a GPU import refuses it (Panfrost: `invalid row stride`), so Chromium on the H313 lost its
  GPU process on every AFBC picture. The backend now exports the AFBC header row's pitch, as the MPP
  backend does, `afbc_pitch` in `driver.h` shared by both; MPP's value is unchanged.
- Both of a surface's waits kept, the encode's and the decode's: the established practice, which a
  GPU's kernel driver gives a Mesa VA driver by itself. Sunshine's stream on the M2 Plus is then in
  order at 8.7 fps, the Mali-450's own rate once its draws are waited on; a faster stream needs the
  conversion off the GPU, an item on the desktop's todo page.

## 2026-12-11 — MPP's size classes dropped

Sunshine at the M2 Plus's 2256x1504 fell back to `libx264`: the driver offered H.264 encode only to
1920x1088, MPP's "1080P encoder" class for the RK3528's VEPU540C. MPP never reads its `cap_4k` and
`cap_8k` flags itself. Through `h264_rkmpp` and `hevc_rkmpp`, testsrc2 looped from memory at 20
Mbit/s, PSNR against the source:

| Size      | H.264 fps | HEVC fps | PSNR, dB  |
| --------- | --------- | -------- | --------- |
| 1920x1088 | 50        | 56       | 32.5      |
| 2256x1504 | 31        | 35       | 32.4      |
| 2560x1600 | 26        | 30       | 32.4      |
| 3840x2160 | 13        | 15       | 32.5–32.6 |
| 4096x2304 | 12        | 13       | 32.7      |

The MPP backend now offers a codec wherever a client runs it, with no size of its own: a limit is
the kernel's to enforce, and a fixed one would hold later chips to these. VDPU2, rated 1080p, is not
yet tried past it.

## 2026-12-11 — the suite on MPP, 6.1 and 6.12

- M2 Plus, `vaapi_test.py box` with the installed driver and the host's clips. 6.1.172: 118 pass,
  none failed or untested; `encode.h264` and `encode.hevc.idr-headers` 3 IDRs of 3 with headers,
  `probe.export-render` at 1280x720 to 3840x2160, every `damage.*-recover` exact.
- 6.12.69, booted once through U-Boot (by kexec from 6.1, lima fails its probe and there is no
  render node): the same, but `damage.mpeg2` once over its 4.9 s limit on `dense`, 1 of 120 decodes;
  the case alone, five runs: all pass, the slowest 3.3 s against 2.0 s clean, as on 6.1.
- The todo item narrows to Moonlight's recovery from a loss, which the suite does not reach.

## 2026-12-11 — `meson-gxl` read back by the CPU, on the installed kernels

- The M20, `browser.py`'s H.264 1080p60 clip, FFmpeg 7.1 `-hwaccel vaapi` read back by the CPU,
  `framemd5` in `yuv420p` against software. 7.3.7: 944 of 2137 pictures, then it stops. 7.3.8 by
  kexec, twice: 2137 of 2137 in 24.1–24.3 s, every picture bit-exact, PSNR infinite. The todo item
  closes with the multi-instance H.264 patch in 7.3.8; the installed 7.3.7 is the build before.
- Chromium's rate on 7.3.8 (2026-12-11, `browser.py --only h264-1080p60`): 51.2 to 61.1 decoded a
  second, where the item said 34 to 38.

## 2026-12-12 — No VC-1 through MPP, so no VC-1 wait

- The todo's "a VC-1 stream MPP cannot parse waits 200 ms a packet" cannot happen: MPP 1.1.0 has no
  VC-1 decoder, `backend_mpp.c` offers no VC-1 profile, and `vainfo` on the M2 Plus and the 3518D
  (6.1.172) lists none. Every codec MPP is offered marks a packet without a sequence header
  `headerless`, and waits for a layout only at one that has it. Item removed.

## 2026-12-14 — an export refused where the system heap does not open

- `dmabuf_alloc` fell back to a `memfd` whenever `/dev/dma_heap/system` did not open, and the
  surface went out as DRM PRIME: lima refused it, panfrost crashed on it. Now a memfd only where
  there is no heap (`ENOENT`), as on the host; a heap that does not open fails the allocation.
- Nobody loses a working path: the engines' nodes and the heap are all group `video`.
- `./build.sh package-test packages/media/tvb-va-driver`: OK. On the H313 (6.18.68-1, cold boot),
  the heap `root` 0600: Sunshine's VA export refused ("resource allocation failed"), its encoder
  falls to software, same PID, no fault. The heap back to `video` 0660: `h264_vaapi`, 25.2 new
  pictures a second.

## 2026-12-15 — meson's last pictures lost at a drain

- On the M20 (6.18.68-1) every H.264 decode check failed: `h264-high` 25 of 30 frames identical to
  software, the 5 out at the end-of-stream drain flat luma 16. HEAD's driver and builds just before
  `2c5ea2e`, `f1e4f04` and `b3b12f5` gave the same pictures; `h264_v4l2m2m` gives all 30.
- ftrace and the v4l2 tracepoints: 24 pictures out, then STOP, then nothing for `SYNC_WAIT_MS`.
  `meson-vdec` logged "H.264 picture waits for capture": every CAPTURE buffer it can write was bound
  to a surface the client held, and the ones queued were its references'.
- Giving back one held picture's buffer before STOP: the waiting picture still waited (the stock
  module resumes one only with two free; kernel `0079`), and the next waits in turn.
- Giving back every held picture's buffer before STOP, on the stock module: `h264-high` and
  `h264-baseline` 30 of 30, `vc1-ap` 60 of 60, MPEG-2 unchanged at 68 dB or better.
  `vc1-ap-interlaced` still wrong, lowest frame 14.5 dB.

## 2026-12-22: `mpv --hwdec=vaapi` on lima in the wrong colours

On a host-made H.264 High 1080p60 clip with B frames (`testsrc2`, 1800 frames), the held stack of
2026-12-22, 2256x1504 test EDID, a frame paused at 5 s by grim against software decode:

| Box                    | `--vo=gpu --hwdec=vaapi` | `vaapi-copy` |
| ---------------------- | ------------------------ | ------------ |
| M2 Plus, lima, MPP     | 9.0 dB                   | 46.1 dB      |
| M20, lima, meson-vdec  | 8.8 dB                   | 46.1 dB      |
| H313, panfrost, Cedrus | 64.3 dB                  | 64.3 dB      |

The bars showed Cr at maximum: green and yellow orange, blue magenta, cyan pink. Wrong turns, then
the cause:

- Not the decode: `vaapi-copy` matches. Not the export: an `LD_PRELOAD` shim on `eglCreateImageKHR`
  read the imported planes' centres, `R8` 1920x1080 and `GR88` 960x540 at offset 1920x1088, pitch
  1920, byte for byte the software frame's (`29…`, `f0 6e…`).
- Not lima's import: a probe filling a `GR88` dma-buf with U 0x40, V 0xC0 samples R=40 G=c0 on lima
  and panfrost, at 64x64 and 960x540, at an offset, by `glEGLImageTargetTexture2DOES` and on desktop
  GL by `glEGLImageTargetTexStorageEXT` too. On lima's GLES 2 the storage call is refused (0x502),
  as Mesa wants ES 3.0 or `ARB_texture_storage`, but lima does not list the extension there and mpv
  uses it only on desktop GL.
- `--opengl-es=yes` the same 9.0 dB; software decode through `--vo=gpu`, NV12 included, right.
- mpv: on lima's desktop GL 2.1 with `ARB_texture_rg` and no float textures its format table has
  `l8` and `la8`, no `r8` or `rg8` (`F_GL2F` wants float textures and FBOs too), and samples a
  two-component plane's second component from alpha. Its interop asks for `ARB_texture_rg` alone and
  imports the chroma as `GR88`, whose alpha is 1.

`patches/mpv/0001` offers `r8` and `rg8` there, sampled, not rendered. With it: the M2 Plus 46.1 dB,
as `vaapi-copy`; the M20 in the clip's colours, at frame 294 where `vaapi-copy` shows 300; the H313
64.3 dB, unchanged.

## 2026-12-22: a seek on the M20 showed a picture six frames old

The M20 (6.18.70, the held stack of 2026-12-22, our mpv), an H.264 High 1080p60 clip with B frames
and a keyframe every 120: `mpv --vo=gpu --hwdec=vaapi --pause --start=<t>`, grim, against
`vaapi-copy` and software shots at nearby frames.

| Start    | Frames decoded past the keyframe | `vaapi` against `vaapi-copy`       |
| -------- | -------------------------------- | ---------------------------------- |
| 2 s, 8 s | 0                                | identical                          |
| 3.5 s    | 90                               | 17.6 dB                            |
| 5 s      | 60                               | 20.3 dB; 46.1 dB against frame 294 |

The cause: mpv drops the frames a seek decodes past without waiting on them, and FFmpeg hands a
dropped frame's surface out again while meson's stateful decoder still holds its picture, stamped
with that surface's id alone. That picture comes out later, lands on the reused surface, marks the
new picture delivered, and the wait returns it. The fix stamps each packet with the surface's count
of pictures begun as well: a picture from before a reuse goes back to the decoder. Built once with a
print on each such drop: 42 at 5 s, 61 at 3.5 s, and both seeks then identical to `vaapi-copy`.

FFmpeg's own decoder in the lavc backend stamps by the surface id alone too; not tried.

The suite on the M20 with the fix: `mpv.export-order` passes, 60 frames each shown as stepped; the
13 failures are the 13 of 2026-12-18. Its HEVC and VP9 speed cases timed out after the damage cases,
`hevc_v4l2m2m` too; run alone, HEVC is at speed and VP9 takes 122 s, with this change and without
(`amlogic.md`).

The suite again from a fresh boot of 6.18.70, with the fix: the same 13 failures, `export-order`
passing, and every speed case at its 2026-12-18 rate or better (HEVC 79.3 fps, VP9 77.3 through
FFmpeg). The VP9 slowness of the first run was a decoder state a reboot clears (`amlogic.md`).

## 2026-12-22: a client's AFBC request lost through FFmpeg

A throwaway mpv listing Cedrus's AFBC modifier in `AVVAAPIFramesContext.attributes` still got linear
pictures on the H313 (6.18.70). FFmpeg 7.1 sets `initial_pool_size` to 0 on VA-API 1 and makes each
surface as it is needed, so `vaCreateContext` gets no targets, and the driver read none as none
asking. It now looks at the first picture's surface too and opens the session anew. With that, HEVC
4K60 switched between linear and AFBC in mid-play, by `hwdec` set again, four times full screen and
four in a half-size window: the plane `NV12` or `YU08` as asked, in the small window none for AFBC.
Each switch froze the picture 0.2 to 3.0 s, mpv decoding again from the last key frame.

The suite on the H313: 112 passes, and the 7 failures of 2026-12-18, all damage cases. Its speed
cases are 10 to 15 % under that day's, FFmpeg's own V4L2 path as much: the screen, forced on at
2256x1504, takes the memory's time. HEVC 4K to null: 57.1 fps with it on, 67.3 off, 55.8 on again.

## 2026-12-22: AFBC for a client that lists it, on MPP

The M2 Plus on 6.1.172, mpv `0002` and labwc `0003`. The MPP backend named no compressed modifier,
so `vaCreateSurfaces` refused mpv's list and mpv stayed linear. It now names MPP's AFBC where
`mpp_get_soc_info()` gives a decoder `cap_fbc`, opens MPP in AFBC where the targets or, with none
given, the first picture's surface list it, and lays unseen surface memory out as MPP then says.

mpv then switched in some sessions and not in others: labwc's test passed over Cluster0, the one
plane that takes AFBC, where the desktop's own buffer was on it. A labwc built apart, whose test has
the two planes trade places, offered AFBC in 5 of 5 fresh sessions, 4 with the desktop on Cluster0;
the packaged one in 0 of 5. Two false leads: a kprobe count of 0 atomic calls, and a pitch of 1.5
times the width for the scratch framebuffer, which only met sessions of the second kind.

4K60, full screen at 2256x1504, frames dropped of 600, six plays each, interleaved by session:

| Clip | Linear, packaged labwc                     | AFBC, the labwc built apart |
| ---- | ------------------------------------------ | --------------------------- |
| VP9  | 104 to 224; after 3 s 0, 0, 12, 25, 55, 67 | 51 to 65; none after 3 s    |
| HEVC | 38 to 47; none after 3 s                   | 28 to 48; none after 3 s    |

HEVC 4K60 and H.264 4K30 switched too, full screen and at 1152x648, and in a 384x216 window all
three came back to linear with the picture there, by grim.

The todo "a seek through the lavc backend" had no box behind it: `HAVE_LAVC` is the host's test
library alone, and the M2 Plus's driver holds nothing of it.

`desktop.py` with that labwc: every case passes, VP9 4K60 0 of 600 and 66 in the first 3 s. The
suite: 118 pass and `va.damage.mpeg2` fails, as on 2026-12-17; its speeds are 3 to 10 % under that
day's, MPP's own through FFmpeg as much, with a screen forced on at 2256x1504 now.

## 2026-12-22: surfaces the M20's display can show

meson's display has no IOMMU and its planes refuse the system heap's scattered memory, so every
video was drawn by the Mali-450. Beside `meson-drm` a surface of up to 1080p now comes from
`default_cma_region`. A 4K play leaves 64 MB of the 512 MB CMA free on the old driver already, so 4K
surfaces stay in the system heap. 6.18.70, 2256x1504, mpv through `dmabuf-wayland`, 12 s plays,
frames dropped after the first 3 s:

| Clip          | Planes off, system heap | Planes off, CMA   | Planes on, system heap | Planes on, CMA |
| ------------- | ----------------------- | ----------------- | ---------------------- | -------------- |
| H.264 1080p60 | 187, 74, 126, 142       | 84, 251, 123, 204 | 55                     | 0, 0           |
| HEVC 1080p60  | 36, 36, 50, 114         | 10, 26, 48, 107   | 52                     | 0, 0           |
| VP9 1080p60   | 60, 174, 111, 147       | 69, 42, 139, 133  | 116                    | 0              |
| HEVC 4K60     | 378                     | 382, system       | 374                    | 376, system    |

Planes on is `WLR_DRM_FORCE_LIBLIFTOFF=1` for labwc, off on this box by default. Chromium takes its
own V4L2 decoder there with planes on alone: `browser.py`, ten layouts a clip, H.264 10 of 10, VP9
10 of 10, HEVC 8 of 10 (`fullscreen` 54.8 and `page` 54.1 as a file), against 6 of 30 as shipped.

The heap was tied to resets of the box before kernel `0083`. From CMA, MBAFF H.264 and a JPEG, the
cases before, decoded three times whole and three times damaged, twice over, and H.264, HEVC, VP9
and MPEG-2 once over: no reset, every whole decode ending well.

The suite's `va.decode.mpeg4-interlaced` and `va.damage.h264-high` fail on the M20 with or without
the CMA heap, and did in its reports before it. The driver from before against this one, by hand,
twice each:

| Check                            | System heap     | CMA             |
| -------------------------------- | --------------- | --------------- |
| `mpeg4-interlaced`, worst Y PSNR | 38.7, 38.7 dB   | 38.7, 38.7 dB   |
| `h264-high`, clean               | 0.46, 0.45 s    | 0.44, 0.42 s    |
| `h264-high`, `header` 0 to 4     | 4.7 to 16.7 s   | 4.7 to 16.7 s   |
| `h264-high`, `sparse` 0 to 4     | 14.9 to 16.7 s  | 10.0 to 16.7 s  |
| a 1080p buffer read by the CPU   | 1195, 1291 MB/s | 1193, 1208 MB/s |
| H.264 1080p through `hwdownload` | 86.2, 86.8 fps  | 86.5, 86.4 fps  |
| VP9 1080p through `hwdownload`   | 92.2, 95.4 fps  | 92.0, 95.2 fps  |

A kernel probe on each heap's allocator showed the surfaces come from the one named.

The whole suite on the M20 with `aed62997` (6.18.70, 2026-12-22): 13 FAILs, each one of the 13 of
the run before it that day, none new.

## 2026-12-23: the M20's 4K pictures and the copy

6.18.70, mpv `dmabuf-wayland` full screen, a 4K60 clip, by kexec with `cma=768M` beside the default
512 MB:

- `V4L2_CID_MIN_BUFFERS_FOR_CAPTURE` is 16 for VP9 and 7 for HEVC, 24 and 23 buffers granted, so
  `copies_out` is off; the 8 surfaces of 11.9 MB from the system heap are the backings of exported
  surfaces, each picture copied into them by `surface_bind_picture`, as mpv keeps a surface's
  `wl_buffer` by its id.
- At 512 MB a VP9 play fills the CMA: 2295 pages of 131072 free, `dma alloc of size 8355840 failed`.
  At 768 MB a play leaves 170 to 200 MB free and nothing fails; the video is composited all the
  same.
- With those backings from the CMA heap too (a throwaway build), 82 to 118 MB free and the video on
  `meson_overlay_plane`. Drops after the first 3 s: VP9 331 and 322 by 9 s, HEVC 168 and 146 by 6 s,
  as many as composited, 412 and 148. The copy, 746 MB a second at 60, is what is left.

## 2026-12-23: the decoder's own buffer for a client that exports each picture

The M20 on 6.18.70. Importing each surface on CAPTURE (`V4L2_MEMORY_DMABUF`) was dropped on reading
the decoder: VP9 requeues a hidden frame's buffer at the tail, skips one still referenced, and takes
no packet with three or fewer buffers ready, so the order queued is not the order written. Instead a
surface exported again for a later picture marks a client that reads each export, and its pictures
go out uncopied; mpv does so with `patches/mpv/0003`. Drops after the first 3 s at 2256x1504, a clip
whose centre steps by a grey a frame, the 60 fps clips at half speed for 30:

| Clip                    | Before       | After         |
| ----------------------- | ------------ | ------------- |
| HEVC 4K30               | 264          | 0, 0, 0       |
| VP9 4K30, hidden frames | 162          | 0, 0, 0       |
| H.264, VP9 1080p60      | 0            | 0             |
| HEVC 4K60               | 280          | 348           |
| VP9 4K60                | 335          | 363           |
| H.264 4K30              | 52, 103, 114 | 143, 150, 145 |
| H.264 4K at 24 fps      | 141, 115     | 139, 73       |

At 4K30 the CPU is 82 to 86 % idle, 65 to 67 % before. On its plane every picture came in order,
read by the VPP's pixel probe, across a pause, seeks, and VP9 going from 1080p to 4K and back. A
grey the GPU draws reads lower there than on the plane (a paused 15 as 13), so that probe judges the
plane alone.

The copy was not 4K60's limit, as the entry above has it: memory is. The decoder with no display of
its video does 64 to 69 fps with the screen off, 57 to 60 with a 1080p desktop, 52 to 56 at
2256x1504, and the plane then reads 746 MB/s more. H.264 4K decodes at 25 fps, short of 30 either
way, and the plane's reads cost it a little more.

The suite's decode cases: 32 pass with the damage ones, `mpeg4-interlaced` and two VC-1 fail as
before. `va.damage.vp9-p0` and `h264-high` run past their limit as before, VP9's times the same on
both.

## 2026-12-23: Amlogic FBC holds 4K60 on the M20's plane

6.18.70 at 2256x1504, no desktop running: a KMS client on FFmpeg's `v4l2m2m` puts each decoded frame
on VD1, one a refresh, none dropped; `afbc=8,10` gives `YUV420_8BIT` with Amlogic's scatter layout
and memory saving (`0xa00000000000102`), a 288 KiB header a picture. The primary plane, transparent,
is scanned out or off. Frames shown a second:

| Clip                        | FBC, primary on | FBC, primary off | NV12, primary on | NV12, primary off |
| --------------------------- | --------------- | ---------------- | ---------------- | ----------------- |
| HEVC 4K60, `testsrc2`       | 60.0            | 60.0             | 49.1             | 60.0              |
| VP9 4K60, `testsrc2`        | 60.0            | 60.0             | not run          | 57.3              |
| HEVC 4K60, noise, 45 Mbit/s | 53.5            | 60.0             | not run          | 44.1              |

Decode alone, with no display of the video: HEVC 82 in FBC and 58 in NV12, VP9 95 and 77, the noise
73 in FBC. The greys stepped in order by the pixel probe; one backward read in a VP9 play, none when
run again, and one in each FBC play of the noise, not looked into. Not tried: 10-bit, H.264, which
has no FBC output, and a 4K screen.

## 2026-12-23: a video its client draws, told from one on a plane

The 3518D (6.1.172), Chromium, 1080p in AFBC:

- Mesa refuses each AFBC picture's memory once as a texture, two refusals for each of some 20
  pictures within a second and none after, so a video that is drawn and one that fades in look
  alike: 28 refusals for a 4K60 one that then took its plane.
- The planes tell them apart: a client reads each one's framebuffer by `drmModeGetFB2` in about 1
  ms. No plane with a video of that size for 1 s after a refusal, and the decoder goes on linear;
  one with it for 3 s, and it is back in AFBC.
- Rotated, filtered, half opaque and canvas videos show 1.3 to 4.5 s after their page. YouTube at
  2160p stayed in AFBC from its start through full screen; a fade of 2 s goes linear and is back
  some seconds later.

## 2026-12-23: a 4K decoder drained before its first picture

HEVC 4K60 in mpv on the M20 (6.18.70) now and then lost its references about a second into a play,
the kernel's `Missing L0 reference`, and showed a dark or broken picture for up to half a second.
Suspected first: `5c3aec25`, whose release of a picture waits for the GPU. Not so: the drivers
before and after it fail alike, and that wait comes to 24 to 139 ms in a whole 10 s play, 37 ms the
longest.

By the kernel's `v4l2_qbuf` and `v4l2_dqbuf` events the driver sent `V4L2_DEC_CMD_STOP` 242 ms after
CAPTURE started, its limit for a quiet decoder at 4K, and the first picture came 101 ms after that.
From CAPTURE queued to the first picture, through FFmpeg, six plays each:

| Clip        | Idle          | Every core and the GPU busy |
| ----------- | ------------- | --------------------------- |
| HEVC 4K     | 219 to 234 ms | 237 to 285 ms               |
| VP9 4K      | 193 to 216 ms | 203 to 349 ms               |
| VP9 1080p   | 62 to 74 ms   | not run                     |
| H.264 1080p | 12 to 17 ms   | not run                     |

Until a session's first picture the limit is now three times as long: 720 ms at 4K, 180 at 1080p.
Plays of 2.5 s that lost references:

| mpv, limit                     | Without it | With it |
| ------------------------------ | ---------- | ------- |
| mpv with `0003`, set to 160 ms | 5 of 5     | 0 of 5  |
| mpv without `0003`, as shipped | 3 of 20    | 0 of 20 |

Seen once and not explained: references lost 10 s into a play with no new session, the picture dark
for 0.5 s.

10-bit VP9 on the 3518D (6.1.172), 2026-12-23: Chromium's hardware path shows 15.9 a second at
1080p60, all black, its own decoder 7.3 at 1080p60, 8.2 at 1080p30, 1.8 at 4K60 and 3.1 at 4K30, all
white, an 8-bit clip by the same decoder right; so keeping the 10-bit profiles from it only trades
black for white. mpv through the driver's narrowing by the CPU drops 86 of 480 at 1080p60, 116 of
240 at 4K30, 260 of 480 at 4K60.

## 2026-12-23: 4K60 in Amlogic's compression, in the desktop

The M20 (6.18.70, 2256x1504), builds in review: the VA driver taking `AMF8` from the decoder for a
client that lists the modifier, labwc offering it to a video that has held its plane for a second,
mpv full screen. Dropped after the switch, two plays each:

| 4K60 clip                | The desktop's plane off | On       |
| ------------------------ | ----------------------- | -------- |
| HEVC and VP9, `testsrc2` | 0, 0                    | 0, 0     |
| HEVC, noise, 45 Mbit/s   | 0, 0                    | 250, 255 |

Before the switch 68 to 140 are dropped in the first 3 s. With the decoder given 720 ms for its
first 4K picture and labwc asking again after 250 ms, 8 of 8 4K plays are on their plane within 3.2
s, half took 7 before. Not tried: seeks and size changes, unsafe until a picture's memory outlives
its decoder.

The RK3528's RGA from `NV15` to NV12, on the 3518D (6.1.172), exact: 200 pictures a second at 1080p,
114 at 1440p, 51 at 4K, under 5 % of the CPU.

## 2026-12-23: VP9 with several hidden frames in a row

A two-pass libvpx encode with `-auto-alt-ref 6` has up to 4 hidden frames in a row, and shows many
of them later by a show-existing header. mpv shows it wrong on the M20 (6.18.70). Three faults:

- The driver kept one hidden frame for the next shown one, so of two in a row the first was lost.
  All go out now, in one superframe.
- meson-vdec forgets a hidden frame when the next one comes, still referenced or not:
  `couldn't find VP9 ref`. Its own decoder alone, by FFmpeg's `vp9_v4l2m2m`, fed the encoder's
  packets without the show-existing ones, gives 89 of 90 pictures wrong, as many as through the
  driver; an ordinary clip 0 of 90. So the driver's half shows nothing until the kernel's is fixed.
- meson-vdec does not carry out show-existing, and VA does not tell a driver of it: a hidden frame's
  surface is never written.

For the last, the driver could send a show-existing header after each hidden frame: 300 of 300
pictures stay exact in libvpx's and FFmpeg's decoders. Rewriting the hidden frame as shown was tried
in both and dropped: the picture after it is wrong, as VP9 borrows motion vectors only from a shown
one.

An ordinary 4K clip, each picture synced before the next, sometimes goes wrong too: two of five runs
from the 17th picture on, after a drain, as the decoder held a picture back for 340 ms and more;
some for 15 pictures from the 112th on, with no drain, the old driver's included. Neither is
explained.

## 2026-12-23: Amlogic's compression in the VA driver

On 6.18.71 with meson-codecs `0091`, which keeps a compressed picture's body in its CAPTURE buffer,
the M20's decoder writes `AMF8` for a client whose surfaces list the modifier: 8-bit HEVC and VP9,
scaled or 10-bit ones stay NV12. HEVC and VP9 4K60 in the desktop drop 23 to 45 frames in the first
3 s, then none. With free memory overwritten all the time, seeks, closes, kills and pauses showed no
wrong picture in 3275 reads on 6.18.71, 143 on 6.18.70, whose decoder frees the body at a stop. The
driver does not check for it: driver and kernel ship together.

The body needs CMA in one piece, 12.8 MB at 4K. At `cma=640M` one of 22 was refused with 99 MB free,
the largest run 12.0. The change from NV12 to compressed holds both decoders' buffers for a moment.
Lowest free, in MB, one play each:

| Desktop, 4K60 clip     | `cma=512M` | `cma=640M` |
| ---------------------- | ---------- | ---------- |
| 2256x1504, HEVC        | 78         | 125        |
| 2256x1504, HEVC 10-bit | 120        | 147        |
| 2256x1504, VP9         | 81         | 90         |

In a second set at 512 HEVC got 10 of its 22 buffers. Chromium with YouTube at 4K60 and four more
tabs had 517 MB available at the least at 512, 496 at 640, no swap to speak of and no kill.

## 2026-12-23: YouTube's broken pictures on the M20

YouTube's page in Chromium shows smeared pictures for seconds on 6.18.70, some plays and not others,
at 1280x720 as well. The driver's own packets, dumped as it queued them, decode right in libvpx and
FFmpeg: 1914 of 1914.

- The kernel's decoder alone breaks them, by FFmpeg's `vp9_v4l2m2m`: 6 of 18 runs of 900 pictures,
  and 11 of 28 in a second set. A right run raises 997 frame headers, a wrong one 996 or 995: the
  firmware skips one. A shown frame skipped is a picture lost; a hidden one breaks what follows up
  to the next key frame. The cure is the kernel's.
- The driver made it worse: after 60 ms without a picture it drained the decoder, whose references
  go with it. VP8 and VP9 give each picture as it is decoded, so a drain brings back nothing: it is
  gone in mid-stream. Six replays had 3 drains, each after a full second in which the decoder gave
  nothing.
- With every 300th packet dropped on purpose mpv and Chromium play on in hardware. The pictures
  after it are smeared up to the next key frame, with edges at 25, 50 and 75 % of the width, VP9's
  tile columns.
- The driver threw away pictures the decoder marks with an error. They are shown now, marked
  damaged, as the other backends do: with 3 of every 50 marked, mpv, Chromium and FFmpeg play on.

## 2026-12-23: what a picture costs the client's decoder thread

1080p60 VP9 in Chromium on the H313 (6.18.70, clock held at 1344 MHz) takes its decoder thread 4.6
ms of CPU a picture; a bare FFmpeg VA loop takes 1.4. By stacks, 0.5 ms of it was the driver's own:

- `tvb-video-drawn` was opened for each picture though it is hardly ever there. A failed open costs
  0.2 ms, `access` a third of it.
- Slice data was allocated and freed for each picture. Chromium's allocator gives such memory back
  to the kernel at once and it is faulted in again. The last one is kept for the next picture.
- A VP9 picture was gathered into memory of its own before the copy into the V4L2 buffer. It is one
  slice already, and goes there as it is.

4.55 and 4.57 ms before, 4.07 and 4.02 after, the plays alternating. The rest of the excess is
Chromium's: its message passing between page and decoder, and telling its GPU thread of each
picture. YouTube shows no more frames for it: its page takes what is freed.

## 2026-12-23: 10-bit video on the M20's plane

mpv, 4K60, 6.18.71 with the VP9 fixes, `cma=768M`, a 2256x1504 desktop. Dropped frames by 3 s and
after it, of 600:

| Clip        | Before   | Compressed, 10-bit |
| ----------- | -------- | ------------------ |
| HEVC 10-bit | 84 + 204 | 0 + 0              |
| VP9 10-bit  | 33 + 14  | 0 + 0              |
| HEVC, 8-bit | 45 + 0   | 0 or 1, + 0        |
| VP9, 8-bit  | 33 + 0   | 0 + 0              |

- Before, a 10-bit picture was narrowed to NV12 in memory no plane can scan out, so Lima drew it.
  Now the plane shows the decoder's own, as `YU10`.
- The 8-bit gain is the memory of the first pictures: a 4K NV12 surface came from `system` memory,
  which meson's planes refuse, until the compressed layouts were offered. It is contiguous now.
- The contiguous memory pays for it: Chromium with YouTube's 4K60 page leaves 506 MB available at
  the least, 559 before. No buffer was refused.
- Some 10-bit VP9 plays drop 16 to 40 frames in their first 3 s; most drop none.
- 2 of 31 plays went wrong, both in one run: one never started, one stopped at 3.5 s. Neither came
  back in 27 more, the same run repeated among them. The cause is unknown.
- The grey steps on the plane are on their level by the display's pixel probe.

## 2026-12-23: "linear" in Chromium was AFBC

- Chromium's client file exported `TVB_VA_AFBC=1` over whatever its caller had set, since 2026-12-12
  (`598a2d50`). A run started with 0 decoded in AFBC all the same: on the M2 Plus its 4K60 video was
  `YU08` on Cluster0. A value given is kept now: 0 gives `NV12`, 1 `YU08`, none AFBC.
- So the linear runs of `tools/validate/youtube.py` from that day on measured AFBC twice. The two
  linear YouTube figures in `docs/chromium-gles2/worklog.md`, 4.5 flips a second and 20.2 on screen,
  were written down on 2026-12-07 and 2026-12-09, before it.

## 2026-12-23: a linear picture in compressed memory wedged the display

The 3518D, released 6.1.172, Chromium in a layout change under test: one `rk_iommu` page fault of
the display, then `POST_BUF_EMPTY` 90,000 times a second with the browser closed too, until labwc
was started anew; its IOMMU could not be attached again (-16) until a reboot. A surface was laid out
as AFBC, its decoder wrote linear, and `copy_picture_to_backing()` copied the pixels in: they lay
where an AFBC header holds its blocks' offsets, and the RK3528's cluster follows those anywhere. The
copy now refuses memory that is not linear, and the client's decode fails. The layout switched back
while a decoder starts: a fault in the one run before, none in 12 with the refusal; with the
Chromium of today 0 of 12 before, 0 of 6 after.

## 2026-12-24: a hidden VP9 frame is sent with the header that shows it

- A stream may show a hidden frame later by naming its slot. A VA client answers that by itself: it
  shows the surface and sends the driver nothing. The surface of a frame sent as hidden never got
  its picture on V4L2's stateful decoder, which hands out shown frames alone.
- Each hidden frame now goes in one packet with a one-byte header that shows it: one picture for
  each frame the client sends. It needs `meson-codecs` 0091 to 0103; on the M20's released kernel,
  6.18.70, it was not tried.
- M20, 6.18.71 test build, through FFmpeg's VA path, every picture as software's: three clips with
  287 hidden frames each (313, 600, 600), three times each; one with frame-parallel decoding off
  (200); three captured streams (634, 813, 1914); one HEVC and one H.264 clip (600 each). After the
  merge with `059f176f`, once more: two of the three, a 1080p60 clip with 63 hidden frames (900),
  the HEVC and the H.264 clip.
- mpv plays that 1080p60 clip without a drop after its first 3 s. Chromium, sent to 25 places of it,
  shows the picture asked for each time.
- Reading pictures while Chromium plays tells little: the reading slows it, and 12 of 132 looks read
  another picture, 5 with this driver and 7 with the one before.

## 2026-12-24: linear 4K60 on the 3518D

Released 6.1.172, main's packages (`50f4b015`), LPDDR3 at 666 MHz. The engine alone, FFmpeg to null
with nothing shown, 500 pictures of 3840x2160 at 60 a second, pictures a second:

| Desktop    | HEVC linear | HEVC AFBC | VP9 linear | VP9 AFBC |
| ---------- | ----------- | --------- | ---------- | -------- |
| 3840x2160  | 55          | 104       | 44         | 82       |
| 2256x1504  | 85          | 107       | 60         | 84       |
| no session | not run     | not run   | 60         | 83       |

Chromium in one layout from its start on the 3840x2160 desktop, 14 s, shown a second (decoded):

| Clip                      | Width | Linear  | AFBC    |
| ------------------------- | ----- | ------- | ------- |
| HEVC, key frames 1 s      | full  | 23 (37) | 49 (61) |
| HEVC, key frames 5 s      | full  | 26 (39) | 47 (60) |
| VP9                       | full  | 19 (31) | 41 (54) |
| HEVC, key frames 1 s      | 1920  | 26 (39) | 52 (60) |
| HEVC, key frames 5 s      | 1920  | 33 (38) | 50 (60) |
| VP9                       | 1920  | 20 (32) | 39 (57) |
| HEVC, key frames 1 s      | 640   | 40 (43) | 46 (57) |
| HEVC, key frames 5 s      | 640   | 36 (39) | 49 (59) |
| VP9                       | 640   | 39 (39) | 40 (58) |
| HEVC 10-bit, linear alone | full  | 12 (19) | none    |
| VP9 10-bit, linear alone  | full  | 12 (16) | none    |

- Memory is the limit: the 4K desktop's scan-out takes a third of what the engine writes linear, and
  no session at all gives no more than the smaller desktop.
- On 2256x1504 linear HEVC shows 55 to 61 a second after some 7 s, VP9 about 50.
- On the 4K desktop the linear video was drawn by the GPU, all of it busy, for the first 2 to 12 s,
  then on a plane, where more pictures come too late.
- At 640 wide AFBC underruns 5,300 to 6,700 times a second, as this kernel lacks the read-rate
  limit; otherwise neither layout underran.

## 2026-12-24: old pictures after a change of depth or codec

- The 3518D (6.1.172), one element whose stream goes HEVC 8, 10, 8, 10, 8 bits at 4K: after 10 to 8
  bits single 10-bit pictures came back, seconds later still. HEVC to VP9: the last HEVC picture
  twice, for 1 to 2.5 s. Turned, and so drawn by the GPU in linear, none.
- Logged per surface: Chromium keeps its frames across the change and hands their memory to the new
  decoder as imported buffers, 6 of 10-bit linear into HEVC, 12 of HEVC's AFBC into VP9, told as
  linear. A decoder that writes AFBC did so into spare memory, and the driver reported the picture
  done: the frame shown never got it.
- Such a target is refused now. Chromium goes on with another decoder and frames of its own, from
  the ones it saved: 8, 10, 8, 10, 8 and one change to VP9, 3 of 3 each, each 8-bit part on its
  plane in AFBC again. Turned, neither part shows for 0.8 to 1.4 s at a change back to 8 bits.
- The check at 1080p never met it, as 1080p is linear there. In 4K60 it fails 3 of 3 without this
  and shows no old picture with it, yet passed 1 of 3: dark green moments, seen before too, are
  another fault (`docs/todo/desktop.md`).

## 2026-12-24: the copy into a client's own memory, a tenth cheaper

- Chromium keeps the first export of a surface, so on the M20 each decoded picture is copied into
  it. On YouTube's page that thread of the GPU process took 32 CPU seconds a load, two thirds of it
  this copy.
- A 720p picture, by `perf` on 6.18.71: the reads of the decoder's uncached buffer 34 %, the caches
  of the client's memory cleaned and invalidated 15 %, the decoder's buffer mapped and unmapped each
  time about 14 %.
- The decoder's own mapping is read now, and memory that is overwritten whole is no longer
  invalidated first: 5.24 ms a picture against 5.79, three pairs of 30 s in Chromium. Merged with
  `afef68b5`: 4.98 against 5.93, one pair.
- Every picture as software's: three VP9 clips, HEVC 4K and H.264 1080p (313 to 900 each). Chromium
  sent to 25 places: VP9 right 25 times, H.264 24, the last place wrong with the driver before too.
- Tried and dropped: the decoder's buffers mapped cached (`V4L2_MEMORY_FLAG_NON_COHERENT`), 1 to 2
  %.
- Left: the copy itself, by decoding into the client's memory.

## 2026-12-24: frames shown before their picture is in

- The M2 Plus (6.1.172, Chromium in full screen), one clock over three logs by the buffer's inode:
  the driver at a decode's submit and as its picture is in the buffer, labwc at the commit that
  first shows the buffer.

| Case                               | Shown | Before its picture | By at most |
| ---------------------------------- | ----- | ------------------ | ---------- |
| 4K60 HEVC, the 10-bit parts        | 1,332 | 609                | 108 ms     |
| the same, the 8-bit parts, AFBC    | 1,946 | 0                  |            |
| 10-bit 4K30 HEVC, 5 starts         | 395   | 8                  | 28 ms      |
| the same, 6 seeks                  | 78    | 5                  | 105 ms     |
| 4K60 HEVC and VP9, AFBC, 10 starts | 1,583 | 0                  |            |
| the same, 12 seeks                 | 565   | 12                 | 27 ms      |

- 588 of the 609 by more than a refresh. 596 were in buffers used before, so an older picture was
  shown; 13 in new ones, and the check read dark green in 2 of 4 runs.
- From submit to the buffer: 10 bits 131 ms median, 220 at most, as MPP's picture is taken and
  narrowed at a later decode; 8-bit HEVC 19 and 137. In AFBC MPP writes in place, so those are the
  driver's knowledge of it, not the write itself, and the 12 at seeks may have been whole.

## 2026-12-24: a client's seek into an open group

- VA has no call for a client's flush, and a decoder that parses the stream itself keeps its
  references and its order count past it. The driver sees the jump now: an I or CRA picture whose
  client lists no reference it was sent. HEVC goes on with the CRA picture sent as a BLA one,
  meson's H.264 in a new session, MPP's after a reset.
- 40 paused seeks a run, places that end on a wrong picture, before and after:

| Box and kernel                  | Clip        | Chromium | mpv     |
| ------------------------------- | ----------- | -------- | ------- |
| M20, 6.18.71 with `0110`–`0120` | open H.264  | 4 → 2    | 2 → 0   |
| the same                        | open HEVC   | 7 → 0    | 12 → 0  |
| the same                        | closed HEVC | 0 → 0    | 2 → 2   |
| 3518D, 6.1.172                  | open H.264  | 4 → 0    | 19 → 10 |

- Chromium's two are pictures shown before they are in, mpv's two in closed groups its own path's,
  mpv's ten on MPP two older faults in our MPP backend; each filed.
- A first rule, by the order count alone, missed FFmpeg's jumps: after a flush it makes stand-ins,
  whose count can go on from the old place's.
- Plays without a seek: no jump taken, on the 3518D in seven, on the M20 as many sessions as before.
- A seek into an open H.264 group on the M20 takes about 145 ms longer, for the new session. Filed.

## 2026-12-24: 10-bit 4K in Chromium in AFBC on the RK3528

- 10-bit HEVC and VP9 past 1080p now go out as the decoder writes them, `YU10` in AFBC, to a plane.
  Before, each picture was narrowed to 8 bits by the RGA, at a later decode.
- What it took: Mesa `0009` (Lima imports P010 in AFBC for scan-out alone), labwc `0011` (P010
  listed in a plane's AFBC layouts) and AFBC for 10 bits in the MPP backend. Without the second
  Chromium decoded 58 a second and never tried a plane.
- The 3518D, 6.1.172, 2256x1504, 4K60 clips of 25 Mbit/s HEVC and 5 VP9, three starts each:

| Case                                      | Narrowed          | In AFBC      |
| ----------------------------------------- | ----------------- | ------------ |
| Decoded a second                          | 21 to 23          | 58 to 59     |
| New pictures on the plane a second        | 19 to 23          | 51 to 57     |
| Shown before their picture, depth changes | 179 of 399        | 0 of 1,356   |
| Shown before their picture, starts        | 188 of 1,035      | 11 of 2,569  |
| `live.picture.depth-change.4k`            | fails, dark green | 3 of 3       |
| Drawn from the start, longest stand still | 0.4 to 0.8 s      | 1.2 to 2.0 s |

- The 11 came by 2 to 77 ms. In AFBC MPP writes in place and the driver learns of it at a later
  decode, so whether they were early is not known.
- Drawn, turned, filtered or half opaque, such a video goes linear as an 8-bit one does, but nobody
  refuses it: Chromium's Skia fails at "create the promise sk image", before Mesa. The sign is
  pictures decoded with none on a plane.
- That count, plane by plane, with 0, 4 and 8 busy processes: 2 to 33 where the browser had shown a
  video before, 5 to 214 for its first. The limits are 36 and 100, the last by the 104 pictures a
  new decoder can take over.
- Wrong turns: 1.5 s of waiting left 2.8 to 3.7 s of black; 24 pictures sent ordinary starts linear,
  as did 36, until the driver's timer was found: it was to read labwc's file each 50 ms and began
  anew at every picture, so at 30 or 60 a second it read only when decoding paused. In since
  `afef68b5`, for 8 bits too.
- Linear for one of these reasons, and then on a plane, it is in AFBC again after 7.5 to 16 s, 6 of
  6, and decodes 60 a second: the 3 s wait, then a key frame, which comes late at 22 decoded a
  second.
- mpv, the same clips: `YU10` in AFBC before and after, none dropped in 15 s.

## 2026-12-24: a decoder gave way before its first picture, and Chromium went to software

- The H313, YouTube at 4K: 4 of 4 plays stuck at 7 to 9 s of film, none of 2 with
  `TVB_VA_RESTARTS=0`. Chromium's log: `VaapiVideoDecoder` selected, "video decoder fallback after
  initial decode error", `VpxVideoDecoder` selected, 9 to 10 pictures a second from then on. A
  decode error after a picture is out starts another decoder, one before it ends the hardware's use.
- The cause: Mesa told only that the process was refused a picture, and when. A decoder took any
  refusal since its own first picture for its own. YouTube's earlier player, held in pause, is drawn
  first just as the next one starts.
- Forced on the 3518D (6.1.172): a 1440p video on its plane gets a filter 0 to 400 ms after an
  ordinary 4K one began beside it. The ordinary one was restarted in 12 of 18 plays, always with a
  picture out by then, so never in software there.
- Mesa writes the refused picture's dma-buf now, by its inode, and a decoder gives way at once for
  one of its own alone. At a key frame it does after 16 pictures, the most a codec holds back.
- With it 0 of 18 restarted. A video drawn from its start, held and sought: 9 of 9 linear and back
  in AFBC, `VaapiVideoDecoder` throughout, no stop of a second.
- The H313 (6.18.71), YouTube at 4K with both: `VaapiVideoDecoder` to the end in 4 of 4 plays, no
  fallback. The plays still stand still for 14 to 29 s of 59 to 75, and YouTube gives 4K up: filed.
  Their second restart, in three of four, is the way back to AFBC, 3 s after a linear video is on a
  plane.
- `live.picture.4k.beside-a-refused` writes another picture's refusal while an ordinary video
  starts: 1 of 3 before, the others on no plane, 6 of 6 now.
- Wrong turns: linear 4K left by the restart was thought too slow, yet it plays from its plane on
  the H313. A standing picture was thought refused at each repaint; Mesa's file is written once, as
  it is first drawn. The restart alone, by MSE and held in pause, sticks in none of 24 plays.
- By reading, not seen: a decoder begun while labwc says `unseen` gave way at its first picture, a
  key frame. The 16 pictures end that too.

## 2026-12-24: a video goes on after the kernel ended its session

- On 6.18.70 the kernel ends an H.264 session at an open group begun anew. The driver opened a new
  one 64 ms later, by strace, and nothing came out of it: 39 of 40 seeks black in Chromium and mpv.
- By reading: pictures refused until the next I picture counted their SPS and PPS as sent, so an I
  picture that is no IDR one went out without them, and the decoder's job never ended. Refused
  pictures send their headers again now.
- 40 seeks in open H.264 groups on 6.18.71 without `0120`, which ends sessions alike: mpv 39 right
  against 1, 1,440 decoder interrupts. Chromium stays at 1: the kernel ends each of its sessions at
  the next open group, 44 in the run. With `0120` it ends none there.
- Clips with one packet left out, played through, came back alike with and without the change: an
  IDR picture carries its headers, and in the one clip with plain I pictures nothing was aborted.

## 2026-12-24: mpv kept its old picture after a seek: FFmpeg's flush

- In HEVC with closed groups mpv, sent from 177 to 76, stood at 179, and from 147 to 46 at 149, on
  the M20 and on the 3518D. mpv's own clock said 179 too, so it had been given an old frame.
- An IDR picture makes every earlier frame due. FFmpeg's HEVC decoder moves them all into a queue at
  once, and its flush emptied the picture list alone. The frames left came out first after the seek.
- A small program shows it without a box, on 7.1.6 and 9.0.2, by software in one thread: 178 taken,
  flush, seek to 76, and out come 179, 60, 61. With four threads it does not, which hid it in mpv's
  software decoding.
- FFmpeg fixed it on 2026-12-04, `c707d0ca31`; neither release branch has it. Carried for 7.1 as
  `0000-12`. FATE's HEVC tests: 182 of 183 with and without it, `hevc-afd-tc-sei` failing alike.
- M20, 6.18.71, mpv, 40 closed seeks: 38 right before, 40 and 40 after.
- Wrong turns: my script was blamed for reading mpv's place too early, then the driver for lending a
  surface twice. The trace showed both seeks decoded in order.

## 2026-12-24: old pictures after a seek on MPP

- On the 3518D mpv ended on an older picture, or black, after 11 and 12 of 40 seeks in open H.264
  groups and after 19 in closed ones. Two faults were filed; the trace shows one.
- MPP's pictures were known by their surface's number alone. One that came out after the client had
  begun another on its surface landed there, and with that one's place in the send order. All sent
  before it then looked passed and lost: 32 of 32 pictures called lost in the traces were so, and
  none had been passed. MPP hands H.264's pictures out in the order sent, so that rule stays.
- The packet's timestamp now says which picture begun on the surface it is, as with meson's decoder,
  and a picture of an earlier one is dropped.
- With it, 40 seeks each, wrong ones: open and closed H.264 and open HEVC 0 in Chromium and mpv;
  closed HEVC 0 and 2, the two FFmpeg gets wrong. The suite's `seek.h264-open-shades` passes, 3 of
  40 old pictures without it.
- Damage, the slowest of 20 decodes: within 0.1 s of the driver without it in all nine cases.
  `damage.mpeg2` and `seek.hevc-open-shades` fail with both drivers alike, both filed.

## 2026-12-24: which decoder those Chromium numbers were on

- The M20's Chromium numbers above, for seeks in open groups and after an ended session, were
  measured without the desktop's `WLR_DRM_FORCE_LIBLIFTOFF=1`, so on the VA driver. In the desktop
  session `clients/chromium` prefers V4L2 there, and H.264, VP9 and HEVC go to the kernel directly.
  They stand for the driver, not for what a user of the M20's desktop sees. mpv's are on the driver.
- Read in Chromium 156.0.8078.129: at a seek its V4L2 decoder closes the video node and opens it
  again; it drains only at a video's end or a track change, where it stops both queues before going
  on. So it keeps no reference of the old place. To be shown by the same seeks run the user's way.

## 2026-12-24: two faults of the seek suite's own

- `seek.*-open-shades` sought target 0 at -0.5 pictures, which mpv takes from the clip's end. It now
  seeks 0.
- Some targets were a group's last pictures, where mpv lands on the next group's first, in software
  too. The step between targets is 155 now, 157 before, and meets none of them.
- On the 3518D both clips give 40 of 40.

## 2026-12-25 — Chromium's 4K films black under a labwc of Debian's

On the M2 Plus, 6.1.172 of the next release, its Chromium and VA driver, 1920x1080, each film twice
by `grim`, 1 s apart.

- Under Debian's labwc 0.8.3-1 with Debian's wlroots, libliftoff and libdrm, HEVC and VP9 at 4K in 8
  bits are black, the page counting pictures; HEVC in 10 bits is black for some seconds, then right.
  H.264 at 1080p and 4K and HEVC at 1080p are right, drawn.
- `clients/chromium` asked for AFBC on every desktop. Chromium hands the pictures to the compositor
  as they are; no GPU here draws AFBC, and only our labwc puts them on a plane or tells the driver
  that none took one. The 10-bit ones went linear by the count of pictures with none on a plane.
- With `TVB_VA_AFBC=0` all are right. The file now asks for AFBC only where the running labwc's
  program names `tvb-video-shown`: all four 4K films right under Debian's labwc.
- Under ours nothing changes: 28 of 30 of `browser.py`'s 4K60 cases in HEVC, HEVC 10 bits and VP9
  pass, the two at 160 px in 10 bits fail as before; `desktop.py`'s 4K film is in AFBC on its plane.
- The H313, 6.18.71, the same two films black and right, by twelve captures.
- The M20, 6.18.71: H.264, HEVC and VP9 at 1080p and 4K right with either file, so its choice of
  V4L2 stays as it is.
- Wrong turn: the fault was first reported as every film missing, from one HEVC 4K clip.

## 2026-12-25: the whole suite with the release's driver, on three boxes

`vaapi_test.py box`, `tvb-va-driver` of `350eda45`, FFmpeg 7.1 of `5baf8c68`, no desktop running:

| Box     | Kernel                | Backend     | Pass | Fail | What fails                               |
| ------- | --------------------- | ----------- | ---- | ---- | ---------------------------------------- |
| 3518D   | `rk35xx` 6.1.172      | MPP         | 124  | 1    | `damage.mpeg2`, the kernel's line, filed |
| M2 Plus | `rk35xx-next2` 7.3.11 | request API | 122  | 0    |                                          |
| H313    | `sunxi64` 6.18.71     | request API | 119  | 6    | damage cases, Cedrus's timeout, filed    |

- The M20's failures at a change of size and in MPEG-2 pass on all three: only `backend_v4l2m2m.c`
  hands out its own mapping (`maps`); for the others the copy maps the picture itself.
- The regression leaves this suite out unless `--enable va` is given, so none of this release's had
  run it.
- `desktop.py` on the 3518D with the same driver: 81 pass; `autostart` fails, as the test's set-up
  had stopped `swayidle`.

## 2026-12-25: the repaired driver's package, and three failures that were the suite's own

The package of `c74c77da`, driver md5 `f1efc7d6`, whole suite, 6.1.172, FFmpeg of `5baf8c68`: the
3518D and the M2 Plus 124 pass each, `damage.mpeg2` fails as filed. `desktop.py` on the 3518D: 81
pass; `autostart` fails by the test's set-up, `config.browser` by a check of the checkout's that the
bundle does not carry yet.

`mpv.export-order` and the two `open-shades` seeks failed in three runs today, "the first frame
never showed" or one picture read again and again. By turns on the M2 Plus, three cases a run:

| Run from        | Driver installed | Driver in a folder |
| --------------- | ---------------- | ------------------ |
| a shell         | 3 pass           | 3 pass             |
| systemd service | 3 fail           | 3 fail             |

- The suite's headless labwc read the desktop's own autostart. In a service `lxpolkit` finds no
  login session and shows "No session for pid …" over the centre, the one pixel the check reads:
  (51, 51, 50) for the clip's (19, 41, 0). The film under it was right.
- Wrong turn: the missing `HOME`. With it set the service still failed, without it the shell still
  passed.
- labwc now starts with an empty configuration folder: 9 of 9 in a service. The regression runs in
  one, so its step would have failed each time: it did on the 3518D with the suite before.

## 2026-12-25: the repaired driver as a file, on two more kernels

`881c1dd7`, before its package, loaded from a folder; the M20's run is in its own worklog:

| Box     | Kernel            | Pass | Fail | What fails                                                              |
| ------- | ----------------- | ---- | ---- | ----------------------------------------------------------------------- |
| H313    | `sunxi64` 6.18.70 | 113  | 11   | 6 filed, 2 by the folder, 3 without a desktop                           |
| M2 Plus | `rk35xx` 6.1.172  | 118  | 6    | 2 by the folder, `damage.mpeg2` filed, 3 by the suite's labwc, as above |

No crash and no kernel oops on either.

## 2026-12-25: 4K jumps in Chromium showed another picture

M2 Plus, 6.1.172, driver `f1efc7d6`, HEVC 4K in AFBC, paused, each picture its own grey, read off
the display: 8 to 14 of 30 seeks show a picture other than the one sought, and it stays so 2.6 s
later. In linear all are right. The driver is held, so no release had it.

- After a flush MPP still holds its references. A target among them is not free, so the picture is
  decoded into a spare. A linear one is then copied into the surface's memory; an AFBC one was only
  held, while Chromium shows the memory it exported once.
- Now the spare's bytes are copied where both are laid out alike: AFBC's header names each block
  from its own start. 30 of 30, three runs; H.264 in AFBC with the held patches 30 of 30, 17 before.
- `desktop.py` has the check, `live.picture.4k.sought`: the page's corner names the grey sought.
- One wrong of 30 was the clip's: a picture just before an open group's key frame shows that one, in
  linear too. The clip has closed groups.
- Not run: the VA suite, and the 3518D.

H.264 in AFBC is in now, with `chromium-gles2` 20. The build of both on this repair, driver
`44c11a99`, Chromium `c15cd880`: 15 of 15 seeks in 4K H.264 on the M2 Plus. The 3518D's plays ran
before this repair, its seeks not at all.

## 2026-12-26: a copied picture is read through the decoder's own mapping again

`92cd2242`'s pointer was taken out by `c74c77da`, as a size change or a close left it dead. Now each
CAPTURE buffer's plane has one counted mapping, held by the queue and by every picture made from it;
the last to let go unmaps it. The driver on file is `9d30ef78`, against `f1efc7d6` without the
change.

- `tests/unit/test_v4l2m2m_maps.c`, a fake device under the sanitizers, reads a picture after a size
  change and after a close. It passes, and fails on `92cd2242`: wrong pictures at the size change, a
  crash at the close.
- `vaGetImage` alone, on the M20, 6.18.70, by turns, medians of five runs of 300 pictures, no
  overlap:

| Size  | Without | With    |
| ----- | ------- | ------- |
| 720p  | 2.29 ms | 1.98 ms |
| 1080p | 4.69 ms | 4.31 ms |
| 4K    | 21.1 ms | 20.4 ms |

- Timed as whole decodes it shows nothing: runs differ by as much as the copy saves.
- Six clips that change size or are interlaced: every picture as without it.
- The VA suite on that box: 148 checks, 15 fail; without the change 14, `seek.hevc-open-gop` in
  both. The one more is `gstreamer.h264-mbaff`, looped 40 times each: it failed once without the
  change and never with it (`docs/todo/amlogic.md`).

## 2026-12-27: a compressed picture past 4 MiB

Each compressed picture had a buffer of 4 MiB, and a larger one was dropped without a word. The
buffer is now a byte a pixel, 4 MiB at least; a picture past that is told as a decoding error.

- H313, 6.18.70, a 4K key frame of 7.75 MB: with 4 MiB, 4 pictures of the stream spoilt; now exact.
  At 8.36 MB, past the new size too, FFmpeg prints an error for it and plays on.
- The suite's clip for it, `hevc-bigkey`, has a key frame of 5.5 MB: fails before, passes now.
- The suite: H313 111 of 141 pass, 6 fail, all damaged streams the engine times out on.
- M20, 6.18.71: the kernel grants the size; its 8 buffers take 63 MiB at 4K, from 32. CMA free at
  the worst of 4K60: 119 MB.
- Wrong turn: 4 buffers on the M20 to save that. No rate drops (4K60 HEVC 77 pictures a second, VP9
  70, 1080p H.264 109, encoders 43 and 46), but GStreamer decodes `h264-refs` wrong, 29.4 dB, where
  8 are exact. Its suite with 4: 14 fail, the other 13 as on 2026-12-25.

## 2026-12-28: black pictures at a size change on MPP

`video.py --engine vaapi --suite resize`, 101 sizes of 4 H.264 pictures, gave all 404 on the M2 Plus
(6.1.172), 12 to 54 of them wrong a play. By `h264_rkmpp` alone they are right.

- Each wrong picture is black, luma 16, its memory never decoded into. Most are the last before a
  change, some the one or two ahead of it.
- FFmpeg closes the context at a change with up to three pictures still in MPP. `mpp_sync` ends the
  stream to drain it, took pictures until the one asked for came, then reset MPP: the later ones
  were lost. It now takes them until MPP says the stream has ended.
- Ten plays each by turns, the driver as a file: before, 10 of 10 with black pictures; now 10 of 10
  exact, 3.2 s a play both ways.
- The suite, installed on that box: 126 pass, `damage.mpeg2` fails as filed. Its own switch clips
  have three sizes and never showed the fault.
