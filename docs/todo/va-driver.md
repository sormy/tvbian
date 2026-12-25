# `tvb-va-driver`: hardware video in Debian's own programs

Debian's programs, unpatched, decode and encode on the box's video hardware: Firefox, Chromium, mpv,
VLC, Kodi, GStreamer's players, WebRTC. We ship only what sits beneath them: drivers, plugins,
settings.

## Open

Highest first: a tier, then its items in order of reach.

### 1. A picture wrong, lost or frozen in a Debian program

- [ ] **A video that changes its size never reads unmapped memory** (High, blocks the release: the
      bundle's `350eda45` has the fault, no released driver does): on the M20, 7.3.11, 2026-12-25,
      the VA suite's `vp9-switch` gives 55 of 90 pictures, `h264-switch` and `hevc-switch` 18 of 90,
      `mpeg2` and `mpeg2-odd` one at 5.0 dB; all five passed on December 22. The damage case of
      `vp9-p0` crashed on 9 of 20 clips. Since `92cd2242`, by the code, a picture carries a pointer
      into the decoder's own mapping (`maps`), and `m2m_close()` and `setup_capture()` unmap it by
      `release_capture()` while surfaces still hold pictures (`5c3aec25`): the next copy reads a
      dead pointer, or what a new session has mapped there. The parent of `92cd2242` passes all five
      on the final 6.18.71, on the same FFmpeg; `92cd2242` and the bundle's driver crash FFmpeg
      there too, exit 139. Every client that changes size or drains on `backend_v4l2m2m.c` is
      exposed, so the Amlogic boxes alone: no other backend sets `maps`, and the five cases pass
      with `350eda45` on the 3518D (MPP) and on the H313 and the M2 Plus on 7.3.11 (the request
      API). Probes, the repair and what stays unexplained: the appendix, "Pictures read after their
      session".
- [ ] **Chromium shows a picture only once it is in its memory** (Medium): Chromium hands a frame on
      once `vaEndPicture` has returned and never syncs, so a frame drawn too early shows the picture
      its memory held before. Two engines, both 2026-12-24: - MPP, the M2 Plus, 6.1.172: in 4K60
      HEVC that changes to 10 bits, 609 of 1,332 frames went to the display early, by up to 108 ms;
      a 10-bit picture is copied in 131 ms later, median (`docs/va-driver/worklog.md`,
      `live.picture.depth-change.4k`). Next: whether the driver can wait for its own copy in
      `vaEndPicture` at the rate of today; else a write fence, whose maker is open, as the RGA gives
      one for its copy alone. Past 1080p 10 bits are written in place since 2026-12-24, 0 of 1,356
      early at the same change; the copy is left for a video Chromium draws, and up to 1080p. A wait
      brought the picture in 1,808 of 1,845 times, 44 ms median, at 21 decoded a second for 23 in
      HEVC and 18 to 19 for 22 in VP9 (the 3518D). - meson, the M20: 2 of 40 paused seeks in open
      H.264 groups show a picture decoded ahead at the old place, 102 for 293 and 255 for 152. That
      is without the desktop's own setting, on the VA driver; with it Chromium decodes through V4L2
      and does not come here. A new session begins at the jump, and the decoder is behind. Next:
      `vaEndPicture` waits until the decoder has caught up, for the first group after a jump alone,
      while the picture can come without later packets, and for a short time at most; 293 and 152
      right, and the seek's 394 ms, median, no longer. Written, not in:
      `build/tmp/desktop/m20-h264/nb/va-driver-a-seek-waits-for-the-new-session.patch` waits up to
      100 ms a picture there until one comes too late. It waits for the owner's word on 4K60 in
      Chromium through this driver, and its last form has not run on a box.
- [ ] **`meson-gxl` VA decode on 7.3.8 neither wrong nor hung**: on the M20's installed 7.3.8 the VA
      driver's decode of `h264-shades` (640x360 H.264 High, B-frames, flat colour) gave zeros then
      black once, and hung the box at its first decode after a kexec; 7.3.7 decodes it right, and
      `h264_v4l2m2m` did on 7.3.8.
- [ ] **`mpv.export-order` on the M20**: on 7.3.7 frames 5 to 10 show black, then the rest as
      stepped, with the stable export and without. 6.18.70 passes since the m2m backend stamps a
      surface's reuse (2026-12-22).
- [ ] **`meson-gxl` exported surfaces at full rate**: an exported surface keeps memory of its own,
      system heap, each picture copied in by the CPU, and meson-drm cannot scan it out. With a
      screen, mpv drops H.264 1080p60 242 of 600 and every 4K clip over half, where exporting the
      engine's buffers dropped none but showed stale pictures.
- [ ] **An AFBC picture exported stays its surface's**: a compressed picture still goes out as the
      engine's buffer, which later pictures of the surface do not land in on MPP.
- [ ] **`meson-gxl` HEVC 4K60 from the engine's own buffers at full rate**: kept in one session
      (`QUIET_MS` 60), mpv drops 330–400 of 600 whether the picture is composited or on a plane;
      copied out of the engine, 14–26.
- [ ] **`meson-gxl` 4K60 in one decoder session**: mpv's HEVC 4K60 reopens the decoder about once a
      second. Quiet past `quiet_ms`, then 80 ms at 4K, the m2m backend drains and opens a new
      session; the old one's 23 capture buffers stay in CMA while surfaces hold its pictures, so the
      new one gets 4, and with no spare its pictures are copied into the system heap, which
      meson-drm cannot import: composited. Not draining a session whose CAPTURE is not streaming,
      where STOP starts no drain, took the opens in 10 s from about 10 to 4–6; the drains left came
      from a decoder quiet past `quiet_ms`, below its slowest picture (30 ms at 1080p, 110 at 4K).
      `quiet_ms` is now 60 at 1080p, 240 at 4K; 4K60 not measured since.
- [ ] **`meson-gxl` H.264 1080p60 in Chromium at 60 a second**: on the M20, 7.3.8, Chromium decodes
      51 to 61 a second, from a file 51 to 59, where FFmpeg into surfaces does 64.
- [ ] **A Moonlight stream recovers from a loss on MPP, on 6.1 and 6.12**: the IDR it asks for comes
      with its parameter sets, and the picture is back within a second or two.
- [ ] **HEVC 1080p60 in WebKit on `rk35xx-next2` now and then decodes nothing**: one Falkon file run
      of several, the others at full rate; GStreamer's `vah265dec` into DMA-BUF alone, 30 runs of 30
      whole.
- [ ] **`va.damage.mpeg2` gives as many pictures as software** (Low): 11 of 17 on `dense 2`, the
      same in three runs of the host suite on 2026-12-23, plain main (`f2ea3237`) among them; two
      runs that day passed. Next: that decode alone, with FFmpeg's log, to see what differs.
- [ ] **An ordinary 4K VP9 play keeps its references on the M20** (Medium): with each picture synced
      before the next, 2 of 5 runs went wrong from the 17th picture on and others had 15 wrong from
      the 112th (6.18.70, 2026-12-23), not explained.
- [ ] **HEVC 4K60 on the M20 keeps its references in mid-play** (Low): lost once 10 s into a play,
      with no new session, dark for half a second (6.18.70, 2026-12-23), after the fix of the losses
      at the start.
- [ ] **A damaged H.264 stream on `meson-gxl` recovers within a second of each fault**: the
      `va.damage.h264-*` checks run past 3.5 s on the M20 (header damage 4.7 s and no picture,
      sparse 9.5 to 18 s; clean 0.57 s), the time in `m2m_sync`'s waits, a drain and a new session
      each, about 4.6 s a step. The kernel ends each stuck chunk by aborting the session, or drops
      packets it cannot configure from; the VA driver could reopen at the abort, not after its
      waits. Measured in `docs/h96max-m20/worklog.md`, 2026-12-17, and the same with surfaces from
      the CMA heap, 2026-12-22.
- [ ] **A lost picture out without a second's wait**: with MPP, a picture lost when nothing later
      has come out yet waits the sync's full second before it is given up black. Known so far: the
      appendix.
- [ ] **Smooth from the first picture**: decoders stutter for the first seconds of a play, seen by
      eye, not measured; a warm-up before the first picture shows, a short delay in place of drops.
      On `rk35xx` the decoder keeps pace from its first picture, both kernels: the appendix.
- [ ] **`meson-gxl` VP9 read back exact on 6.18**: on the M20 on 6.18.67 inexact in 1 or 2 runs of
      10, with or without `meson-codecs/0059`; 7.3.8 0 of 10.
- [ ] **`meson-gxl` VP9 pictures lent, not copied**: `meson-vdec`'s VP9 CAPTURE queue grants what is
      asked past its 16-buffer minimum (20 asked, 20 given at 1080p and 4K, on the M20, 6.18.68-1,
      419 MiB CMA free), but the driver asks for the minimum alone and copies every picture out on
      the CPU. A few above it, as for H.264 and HEVC, lets it lend them.
- [ ] **`meson-gxl` MPEG-4 Simple now and then wrong**: `mpeg4-sp` gives one picture at 22.8 dB in
      about one run in three, on either driver build.
- [ ] **`meson-gxl` interlaced VC-1 through VA as exact as the kernel's**: `vc1-ap-interlaced`
      (FATE's `ilaced_twomv`) is 13 of 13 out at 13.2 dB Y through VA on the M20, 6.18.68-1, every
      run since 2026-12-16; `vc1_v4l2m2m` on the same kernel gives 13 of 13 exact (2026-12-17). On
      2026-12-05 VA gave 5 of 13, exact. The M20's `tvb-va-driver` was a `0+local` build: next, the
      release's driver against the same clip, then the commits between.
- [ ] **`meson-gxl` VC-1 with slices refuses every wrong picture**: `vc1-ap-slices` is 30 of 30 out
      at 3.3 dB Y since 2026-12-16, where 2026-12-05 gave 8 of 30 at 17 dB; the kernel's own
      pictures for it are inexact (`amlogic.md`).
- [ ] **`ffmpeg9 -hwaccel vaapi` on `meson-gxl` ends MPEG-2 and MPEG-4 with every picture**: the
      last 2 are lost at the end of the stream, at any `-hwaccel_output_delay`; Debian's FFmpeg 7.1
      gets them. For MPEG-2, Armbian's edge 7.3 (2026-12-17) carries
      `general-meson-vdec-parse-queued-mpeg12-eos.patch`: three picture start codes after the
      sequence end, for the firmware to give its last pictures; ours sends the sequence end alone.

### 2. Debian's programs playing on the hardware

- [ ] **GStreamer plays MPEG-2 through VA on the M20** (Medium): `va.gstreamer.mpeg2`, `mpeg2-odd`
      and `mpeg2-interlaced` give no picture, "pipeline doesn't want to preroll" (in the suites of
      2026-12-22 and, on 7.3.11, 2026-12-25), where FFmpeg decodes the same clips. Next:
      `gst-launch-1.0` with `GST_DEBUG=va*:6` on `build/validate/va-driver/clips/mpeg2.mpg`, once
      the item on unmapped memory is repaired.
- [ ] **mpv lands on the picture sought in an open HEVC group** (Low): at 209 it shows 210, at 117
      it shows 120, decoding in software too (the 3518D, 2026-12-24). 210 and 120 are CRA pictures;
      those sought come just before them in output, after them in the stream. Next: filed upstream.
- [ ] **A 10-bit video keeps its 10 bits on the M20 where it is not compressed** (Low): meson-vdec
      gives a 10-bit stream out as 8-bit NV12, and 10 bits in Amlogic's FBC alone. Against software,
      300 pictures of HEVC 1080p average 59.9 dB, by VA and by V4L2 alike, about what rounding to 8
      bits costs; VP9 averages 66.6 by VA (6.18.71, 2026-12-25). Next: the lowest two bits of the VA
      surface read, 0 throughout if so; then whether the engine writes P010.
- [ ] **A seek into an open H.264 group on the M20 as quick as before** (Low): about 145 ms slower
      since our VA driver opens a new session at the jump: median 394 ms against 247 in Chromium,
      248 against 104 in mpv (618j, 2026-12-24). Next: STREAMOFF and STREAMON of the decoder's own
      queues in the same session; or meson-vdec dropping its references at H.264's end-of-sequence
      NAL unit, type 10, as the standard has it, which today does nothing there. The second serves
      FFmpeg's `v4l2m2m` too.
- [ ] **GStreamer's `va` elements and the speed runs pass on `meson-gxl`**: on the M20 (6.18.68-1,
      stock `meson_vdec`, driver at `f8d6709`) the suite fails `va.gstreamer.h264-refs`, `hevc-odd`,
      `hevc-switch` and the MPEG-2 clips, and `va.speed.hevc` and `vp9`.
- [ ] **`mpv --hwdec=vaapi` on `rk35xx` and `meson-gxl`**: through Wayland, as on `sunxi-h616`. On
      the M20 (6.18.70, the stack of 2026-12-22, 2256x1504 test EDID) H.264 High 1080p60 with B
      frames no longer stops: `vaapi-copy` headless decodes 600 frames in 7.9 s, none damaged, and
      `--vo=dmabuf-wayland` keeps the clip's clock (763 frames in 12 s) but drops about 15 a second
      at the display. `--vo=gpu` shows the clip's colours on lima since `packages/media/mpv`: the M2
      Plus 46.1 dB against software, as `vaapi-copy`; the M20 right by eye, its frame six old
      (`mpv.export-order`). The drops are the GPU's compositing: the display plane refuses surfaces
      from the system heap (`desktop.md`).
- [ ] **Chromium's sandbox**: every engine's device opened in `vaInitialize`, before the sandbox
      closes; today each opens at its first context. Not yet reproduced: the appendix.
- [ ] **Chromium's linear YouTube 4K60 VP9 on the M2 Plus**: decode calls p99 216 ms, 10 pictures a
      second shown, where AFBC shows 56.8.
- [ ] **4K in Debian's programs**: linear frames carry 1080p; 4K needs AFBC end to end, which a
      program gets only by listing the modifier at surface creation, and no GPU of ours is known to
      sample: not Mali-450, nor the H313's Mali-G31.
- [ ] **MPP's AFBC layout refused when it differs from the plan**: the driver plans it from MPP
      1.1.0's own sizing, checked on the RK3528; a mismatch now lands in spare buffers it cannot
      copy. Reached only under the switch below, and never yet seen: first a size where they differ.
- [ ] **Chromium lists the AFBC modifier**, so the switch goes: it creates surfaces with no list.
      With the switch, YouTube 4K60 VP9 on the M2 Plus shows 56.8 of 60 pictures a second.
- [ ] **GStreamer on `rk35xx`**: an MPP plugin package; AirPlay mirroring (`uxplay`) needs it.
- [ ] **Every family at our `ffmpeg`'s native rate through VA-API**, decoding only, frames left on
      the GPU: `rk35xx` HEVC Main 10 with MPP at 94%: the appendix.
- [ ] **AV1 ranked `NONE` for the browser alone**: `tvb-va-driver` hides GStreamer's software AV1
      box-wide, so YouTube in WebKit picks VP9, and AV1 files play in no GStreamer player; the line
      moves to the browser's launcher once it is packaged.
- [ ] **Chromium off software AV1**: YouTube in Chromium on `sunxi-h616` decoded on the CPU, the
      engine idle; no box decodes AV1 in hardware, and Chromium 156 reports AV1 supported with or
      without `Dav1dVideoDecoder`, so only the page's codec checks can steer it to VP9.
- [ ] **Firefox shows what VA decodes on `sunxi-h616`**: HEVC 1080p60 decodes at 60 fps through VA
      and 4 are shown, the rest dropped; as few with its CPU decoder, so its drawing on Panfrost.
- [ ] **Interlaced MPEG-4 through `tvb-va-driver`** on `sunxi-h616`, `rk35xx` and `rk35xx-next2`,
      and interlaced MPEG-2 on `rk35xx` with MPP: refused now, as `ffmpeg9` fails them too.
- [ ] **`VideoProc` scaling**: for Jellyfin's `scale_vaapi`, and NV12 to ARGB where Chromium's GL
      cannot import NV12; it converts 8-bit and 10-bit at one size today.
- [ ] **The two-layer AFBC export only where asked**: NV12's second layer is a copy of the first,
      for Chromium; another client may read it as a plane.
- [ ] **10-bit AFBC** (`AN6a`, MPP's 10-bit FBC): offered, never shown on a plane.
- [ ] **GStreamer's `va` offers AFBC downstream**: it offers the modifier a plain surface exports.
- [ ] **Zero copy to the screen on Lima**: a VA-API frame imported without a CPU copy, as Panfrost
      does.
- [ ] **VC-1 Main on Cedrus** once `linux/tvbian/allwinner` `0815` ships: offered, B pictures
      included.
- [ ] **Held pictures detected**: `backend_v4l2m2m.c` assumes them by codec; a decoder seen holding
      one should switch the workaround on.
- [ ] **A damaged JPEG through VA as through software**: FFmpeg's MJPEG decoder, its Huffman tables
      not parsing, ends a picture before `vaBeginPicture` that its software path still decodes; the
      damage test exempts JPEG's count (`SHORT_BY_FFMPEG`) until our FFmpeg hands it to VA.

### 3. Encoding

- [ ] **Encode** for WebRTC and screen capture, through `tvb-va-driver`'s H.264, HEVC and JPEG
      encoders in a browser.
- [ ] **Firefox's calls on the box's encoder**: ESR 153's FFmpeg encoder opens `libx264` alone.
- [ ] **CBR from the first second on `sunxi-h616`**: Cedrus-enc's first frame is ten times its
      share, its first second 2.7 times the target.
- [ ] **CBR on `meson-gxl`**: its encoder lists VBR alone, and WebKit asks for CBR.
- [ ] **Constrained Baseline on `meson-gxl`**: its encoder lists Main and High alone, and WebKit's
      call asks for Constrained Baseline.

### 4. The suite and maintenance

- [ ] **The regression runs the VA suite unasked** (Medium): it is off by default since 2026-11-27
      (`OFF_BY_DEFAULT` in `tools/validate/regression.py`), from when the driver was not released,
      and no report says it was left out. After 2026-12-22 it ran whole on the 3518D alone, over
      some 30 changes of the driver, and the M20's fault with a change of size, the first item of
      this page, was found on 2026-12-25 by hand. It takes about 10 min a box. Until then:
      `--enable va`. The bundled driver has to pass it on every family first.
- [ ] **The suite as a player drives VA**: each decode call's time, its slowest against one frame's
      interval. A real-time sink does not show it, as GStreamer decodes ahead of the sink: no late
      picture at 4K60 VP9 before the stall fix or after. Nor does libvpx's test pattern, which MPP
      decodes too easily to stall.
- [ ] **A clip as a site encodes it**: VP9 and AV1 with alt-refs, show-existing frames and the rate
      control a site uses, beside libvpx's real-time clips.
- [ ] **The suite through GStreamer's DMA path**: every clip to `DMA_DRM` caps, as WebKit takes
      them, into `fakevideosink`; it converts to system memory today. GStreamer's latency tracer
      stalls such a pipeline, so it cannot time it.
- [ ] **A desktop suite in the regression, off by default**: composited punch-hole video rendering,
      and Chromium playing 4K60 through `tvb-va-driver`.
- [ ] **GStreamer in the host check**: its `va` plugin opens only a DRM render node, which the build
      container lacks; a Linux host or CI could pass `vgem`'s node in.
- [ ] **Cedrus's AFBC by its own probe**: the driver now asks which AFBC CAPTURE lists, where it
      named Cedrus's; not run on the H313 since.
- [ ] **Survey, one box a family**: what Debian's GStreamer and FFmpeg 7.1 already decode; whether
      Debian's arm64 Chromium is built with VA-API; whether Firefox and Chromium list modifiers at
      surface creation.
- [ ] **A matrix**: program by codec by family, in `tools/validate/`.
- [ ] **A test suite a person can maintain**: a module a concern now; still, shared steps once and
      each case short enough to read whole: `vaapi_test.py`'s `suite` runs 52 lines, a list of the
      cases, and `cedrus.py`'s `mapping_case` 42.
- [ ] **Standalone build**: `build.sh` reads repo paths, and the host engine needs
      `patches/ffmpeg9/0039`; a meson build of its own, and no licence yet.

## Appendix: pictures read after their session

The item "A video that changes its size never reads unmapped memory".

**Probes** on the M20's final 6.18.71, by `build/tmp/desktop/m20/step-iso.sh`, the drivers as files,
nothing installed:

| Driver                  | `h264-switch`, exit | `mpeg2`, exit | Size changes, pictures of 90 | MPEG-2       | `vc1-ap`        |
| ----------------------- | ------------------- | ------------- | ---------------------------- | ------------ | --------------- |
| `350eda45`, the bundle  | 139, 3 of 3         | 0, 3 of 3     | 15 to 55, 6 of 6 fail        | 1 of 4 fails | 54 of 60        |
| `92cd2242`              | 139, 3 of 3         | 139, 2 of 3   | 16 to 54, 6 of 6 fail        | 1 of 4 fails | 13.5 dB, 2 of 2 |
| `a67c7640`, its parent  | 0, 3 of 3           | 0, 3 of 3     | 90, 6 of 6 exact             | 4 of 4 pass  | 60 of 60 exact  |
| `c72a62e1`, 23 December | 0, 3 of 3           | 0, 3 of 3     | 90, 6 of 6 exact             | 4 of 4 pass  | 60 of 60 exact  |

✅ on the M20, 2026-12-25, kernel 6.18.71 (`7cf368db`), FFmpeg `5baf8c68`: the fault came with
`92cd2242`, and the crash is FFmpeg's, exit 139. FFmpeg and the kernel are the same in all four
rows. A failing MPEG-2 run gives all 30 pictures with one at 5.0 dB; a passing one with the two
newer drivers has 29 of 30, the last one lost. Lists: `build/tmp/desktop/m20/iso/out/*.txt`; wrong
pictures beside software's: `build/tmp/desktop/m20/iso/out/kept/`.

The whole suite on 7.3.11 with `350eda45` (`build/tmp/desktop/m20/after/next/va.txt`), against the
one of December 22: 98 pass, 20 fail; 99 and 13 then. New:

- `vp9-switch`, `h264-switch`, `hevc-switch`, `mpeg2` and `mpeg2-odd`
- `damage.mpeg4-sp`, crashed on most of its 20 clips
- crashes in `damage.vp9-p0`, `vp9-p2`, `mpeg2` and `vc1-ap`, which were only too slow before
- `gstreamer.vp9-switch` (30 of 90 pictures) and `gstreamer.vp9-tools` (5.3 dB), not played with
  another driver. VP9's start was refused its memory 3 times in that part of the run, which may be a
  second cause (`amlogic.md`, "VP9 takes its whole workspace from CMA at each start").

**Repair:** `maps` comes out, and each copy maps the picture itself again:

- `backend_v4l2m2m.c`: `picture_of()`'s line `p->base.maps[i] = b->map[i];`
- `driver.h`: `engine_picture`'s field `maps` and its comment
- `pixels.c`: `pixels_from_engine()` as in `a67c7640`; nothing has changed the file since

`92cd2242`'s other part, `sync_backing_written()` in `surface.c`, stays. Later commits changed
`backend_v4l2m2m.c` and `driver.h` (`46bd2e10`, `1550d3c6`, `1c8fc411`, `4a36d1ae` among them), not
these lines, so a plain revert is not needed. A copy for Chromium costs its tenth more again.
Keeping the mapping alive with its picture can win that back later.

**Test:** a crash has to fail by name. `luma_by_pts()` and `framemd5()` in
`src/va-driver/tests/decode.py` drop FFmpeg's exit code, so a crash shows as missing pictures, and
`held_case()` passes MPEG-4 at 29 of 30 and VC-1 at 54 of 60. The exit code belongs in each verdict;
with the driver of today the five cases must then say that FFmpeg crashed. A unit test under the
sanitizers, a picture read after its session has closed, would find it without a box.

**VC-1's missing pictures** have the same cause: with the parent `vc1-ap` gives 60 of 60 and
`vc1-ap-slices` 30 of 30. The latter's 3.3 dB is older, the same with all four drivers, and so is
`mpeg4-interlaced`'s 38.7 dB.

**Closed by** the whole VA suite on the M20 with the repaired driver, on 6.18.71 and 7.3.11, and the
bundle's driver package built again.

## Appendix: a lost picture out without a second's wait

- Damaged clips on the 3518D now take 1 to 1.3 s beyond the clean clip, about that one second.
- MPP 1.1.0's `MPP_DEC_QUERY` counts packets taken in (`dec_in_pkt_cnt`) and hardware runs done
  (`dec_hw_run_cnt`), both zeroed at a reset: a picture its parser dropped never runs, one it holds
  for reordering has. Neither count names a picture, so with two pending and one run missing the
  lost one is not known; taking the wrong one paints a held, good picture black.

## Appendix: smooth from the first picture

- 1080p60 HEVC, each of the first 30 pictures timed as FFmpeg hands it out, three runs a path:
  through VA and our `ffmpeg`'s own path every gap is within a 60 Hz frame, the 3518D's VA path
  aside, 1 to 3 gaps of 29 at 17 to 22 ms. The first picture comes 0.8 to 1.0 s in on either path,
  FFmpeg's own start; on the M2 Plus the first VA run of a boot 1.9 s.
- Left: the player's and the compositor's first seconds; `meson-gxl`'s first HEVC sessions in its
  kernel; `sunxi-h616`.

## Appendix: Chromium's sandbox

- No backend holds a device from `vaInitialize`: MPP, the stateful and the request backends each
  open their nodes at a decoder context, so a sandbox already closed would refuse them.
- Chromium 156 played YouTube through the driver on the M2 Plus with its sandbox on, so its broker
  let the nodes in there; which nodes it allows, and on which engines, is not known.
- Reproducing needs Chromium in a Wayland session: `--headless=new` on the M2 Plus gets no GPU
  process (ANGLE wants an X display, or ES 3.0, which Lima lacks), so the video never reaches VA.

## Appendix: HEVC Main 10 at the native rate

- 4K60 Main 10, 240 pictures, best of three, pictures left where the decoder put them: the 3518D
  through VA 51.0 fps against `hevc_rkmpp`'s 58.1 (88%); the M2 Plus on next2 67.8 against
  `v4l2request`'s 69.2 (98%).
- `perf` on the 3518D's VA run: 10% in `dma_sync_sg_for_cpu`'s cache invalidation and 10% in the
  driver's own code, with no picture read by the CPU. With symbols and `perf probe`, a 60-picture
  run: 9 pictures unpacked from NV15 to P010 (`nv15_unpack`, 21% of the samples), each into the one
  surface FFmpeg derives at start, which keeps its memory after; and every picture's `mpp_get_frame`
  syncing MPP's cached buffer for the CPU (9%), which nothing then reads. An uncached group,
  measured: 25.4 fps on the GPU and 3.0 read by the CPU, against the cached 50.7 and 16.0; kept.
- A picture MPP decodes into its own buffer is held there, the memory of a surface no client has
  seen dropped: the unpacks into the derived surface gone, 54.8 fps, 94%.
- MPP's sync of each picture out of its cached group gone, the 10-bit path decoding into the
  driver's own memory as 8-bit does: CPU a frame 6.59 to 5.22 ms, `hevc_rkmpp` 2.55; the rate
  unchanged, the engine its limit. Left: the CPU's other 2.7 ms a frame.

## Appendix: `meson-gxl` in Chromium

- 2026-12-09, the M20 (7.3.7), H.264 1080p60, 10 s of Chromium's GPU process under `strace`: its
  decoding thread spends 0.48 s in 635 `VIDIOC_QBUF`, 0.18 s in 1051 `VIDIOC_DQBUF` and 0.59 s in
  1890 `DMA_BUF_IOCTL_SYNC`; the box is 93% idle. `perf`: its waits are on the V4L2 device's mutex,
  from `vaEndPicture`. Not CPU-bound: next, how many pictures Chromium keeps in flight against the
  decoder's latency.
- The same clip through FFmpeg with CPU readback, which syncs each picture before sending the next:
  `vaSyncSurface` returns `VA_STATUS_ERROR_DECODING_ERROR` after a 2.1 s wait, 7 pictures in. Into
  surfaces FFmpeg never syncs and runs at 64 a second. The clip is Baseline,
  `max_num_reorder_frames` 0, `max_dec_frame_buffering` 1, so no picture is held for reordering: the
  decoder gives a picture back only once a later packet arrives. Suspected: the stream parser finds
  a frame's end from the next start code.
- Confirmed a kernel item, on the Amlogic page as "Pictures in decode order on request": the GXLX2's
  legacy H.264, MPEG-1/2 and MPEG-4 microcode holds each picture until the next packet; an end
  marker after each packet does not release it. The driver's drain on a quiet sync is the workaround
  in place: a client syncing every picture drains and reopens the session per picture, and its
  references are lost. The fix is the multi-instance microcode.
- 2026-12-10, the M20 on 7.3.8 with the multi-instance H.264 microcode, the same clip: into surfaces
  1200 pictures in 6.2 s, about 195 a second. With CPU readback the first picture fails, "internal
  decoding error": the firmware makes no progress for 2 s with one packet queued (142 bytes), and
  the session is aborted.
- 2026-12-10, the M20 on 7.3.8 with the final multi-instance patch: Chromium decodes the clip at
  59.5 to 60.2 a second, file and MSE alike, no screen to show it. CPU readback still fails at the
  first picture (142 bytes queued, the session aborted after 10 s); into surfaces 20 s of it took
  33.4 s, where the first version of the patch took 6.2 s.
