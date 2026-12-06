# `tvb-va-driver`: hardware video in Debian's own programs

Debian's programs, unpatched, decode and encode on the box's video hardware: Firefox, Chromium, mpv,
VLC, Kodi, GStreamer's players, WebRTC. We ship only what sits beneath them: drivers, plugins,
settings.

## Open

Highest first: a tier, then its items in order of reach.

### 1. A picture wrong, lost or frozen in a Debian program

- [ ] **HEVC 1080p60 in WebKit on `rk35xx-next2` now and then decodes nothing**: one Falkon file run
      of several, the others at full rate; GStreamer's `vah265dec` into DMA-BUF alone, 30 runs of 30
      whole.
- [ ] **VP9 dense damage on `rk35xx-next2` within 3 s of the clean clip**: on the M2 Plus,
      `vp9-p2`'s fifth dense seed takes longer, the damage test's one failure there.
- [ ] **A lost picture out without a second's wait**: with MPP, a picture lost when nothing later
      has come out yet waits the sync's full second before it is given up black.
- [ ] **A VC-1 stream MPP cannot parse costs no wait a packet**: on `rk35xx` each VC-1 packet whose
      picture has no layout yet waits 200 ms for one; every other codec waits only at a packet
      carrying a sequence header.
- [ ] **Smooth from the first picture**: decoders stutter for the first seconds of a play, seen by
      eye, not measured; a warm-up before the first picture shows, a short delay in place of drops.
      Kernel or driver is not known: the first pictures' times, through VA and our `ffmpeg`'s own
      path, on each family, tell which; on `meson-gxl` the kernel's first HEVC sessions are one
      cause.
- [ ] **MPP's AFBC layout refused when it differs from the plan**: the driver plans it from MPP
      1.1.0's own sizing, checked on the RK3528; a mismatch now lands in spare buffers it cannot
      copy.
- [ ] **`meson-gxl` MPEG-4 Simple now and then wrong**: `mpeg4-sp` gives one picture at 22.8 dB in
      about one run in three, on either driver build.
- [ ] **`meson-gxl` VC-1 with slices refuses every wrong picture after a drain**: `vc1-ap-slices`
      lets one through at 17 dB.
- [ ] **`ffmpeg9 -hwaccel vaapi` on `meson-gxl` ends MPEG-2 and MPEG-4 with every picture**: the
      last 2 are lost at the end of the stream, at any `-hwaccel_output_delay`; Debian's FFmpeg 7.1
      gets them.

### 2. Debian's programs playing on the hardware

- [ ] **`mpv --hwdec=vaapi` on `rk35xx` and `meson-gxl`**: through Wayland, as on `sunxi-h616`. On
      `meson-gxl`, with the system heap, VP9 and HEVC play with no copy; H.264 stops after about 11
      pictures, mpv waiting on one meson holds, and the drain losing its references.
- [ ] **Chromium's sandbox**: every engine's device opened in `vaInitialize`, before the sandbox
      closes; today each opens at its first context.
- [ ] **Chromium's linear YouTube 4K60 VP9 on the M2 Plus**: decode calls p99 216 ms, 10 pictures a
      second shown, where AFBC shows 56.8.
- [ ] **4K in Debian's programs**: linear frames carry 1080p; 4K needs AFBC end to end, which a
      program gets only by listing the modifier at surface creation, and only Panfrost samples.
- [ ] **AFBC for the client that lists it, on MPP**: Cedrus and `rkvdec` give AFBC to a client
      listing the modifier at `vaCreateSurfaces`; MPP only under `TVB_VA_AFBC`, a box-wide test
      switch that every 8-bit H.264, HEVC and VP9 client then gets, CPU readers refused.
- [ ] **Chromium lists the AFBC modifier**, so the switch goes: it creates surfaces with no list.
      With the switch, YouTube 4K60 VP9 on the M2 Plus shows 56.8 of 60 pictures a second.
- [ ] **GStreamer's VP9 on `rk35xx` next2 as fast as FFmpeg's**: on the M2 Plus, `vavp9dec` decodes
      at 36.2 fps and 15.5 ms of CPU a frame, FFmpeg through the same driver at 81.6 fps and 4.7 ms.
- [ ] **GStreamer on `rk35xx`**: an MPP plugin package; AirPlay mirroring (`uxplay`) needs it.
- [ ] **Every family at our `ffmpeg`'s native rate through VA-API**, decoding only, frames left on
      the GPU: `rk35xx` HEVC Main 10 at 88 to 89% when narrowed by the CPU; as P010 not measured.
- [ ] **AV1 ranked `NONE` for the browser alone**: `tvb-va-driver` hides GStreamer's software AV1
      box-wide, so YouTube in WebKit picks VP9, and AV1 files play in no GStreamer player; the line
      moves to the browser's launcher once it is packaged.
- [ ] **Chromium off software AV1**: YouTube in Chromium on `sunxi-h616` decoded on the CPU, the
      engine idle; no box decodes AV1 in hardware, and Chromium 156 reports AV1 supported with or
      without `Dav1dVideoDecoder`, so only the page's codec checks can steer it to VP9.
- [ ] **Firefox shows what VA decodes on `sunxi-h616`**: HEVC 1080p60 decodes at 60 fps through VA
      and 4 are shown, the rest dropped; as few with its CPU decoder, so its drawing on Panfrost.
- [ ] **Interlaced MPEG-4 through `tvb-va-driver`** on `sunxi-h616` and `rk35xx`, and interlaced
      MPEG-2 on `rk35xx` with MPP: refused now, as `ffmpeg9` fails them too.
- [ ] **`VideoProc` scaling**: for Jellyfin's `scale_vaapi`, and NV12 to ARGB where Chromium's GL
      cannot import NV12; it converts 8-bit and 10-bit at one size today.
- [ ] **The two-layer AFBC export only where asked**: NV12's second layer is a copy of the first,
      for Chromium; another client may read it as a plane.
- [ ] **10-bit AFBC** (`AN6a`, MPP's 10-bit FBC): offered, never shown on a plane.
- [ ] **GStreamer's `va` offers AFBC downstream**: it offers the modifier a plain surface exports.
- [ ] **Zero copy to the screen on Lima**: a VA-API frame imported without a CPU copy, as Panfrost
      does.
- [ ] **VC-1 Main on Cedrus** once `linux-sunxi` `0815` ships: offered, and a sequence that allows B
      pictures (`MAXBFRAMES` above 0) refused at its context, as the kernel refuses it.
- [ ] **Held pictures detected**: `backend_v4l2m2m.c` assumes them by codec; a decoder seen holding
      one should switch the workaround on.
- [ ] **A damaged JPEG through VA as through software**: FFmpeg's MJPEG decoder, its Huffman tables
      not parsing, ends a picture before `vaBeginPicture` that its software path still decodes; the
      damage test exempts JPEG's count (`SHORT_BY_FFMPEG`) until our FFmpeg hands it to VA.

### 3. Encoding

- [ ] **Encode** for WebRTC and screen capture, through `tvb-va-driver`'s H.264, HEVC and JPEG
      encoders in a browser.
- [ ] **Chromium's call on the box's encoder**: its VA encoder runs, but WebRTC drops to software
      below 360p, where a 3.5 fps canvas sends it.
- [ ] **Firefox's calls on the box's encoder**: ESR 153's FFmpeg encoder opens `libx264` alone.
- [ ] **CBR from the first second on `sunxi-h616`**: Cedrus-enc's first frame is ten times its
      share, its first second 2.7 times the target.
- [ ] **CBR on `meson-gxl`**: its encoder lists VBR alone, and WebKit asks for CBR.
- [ ] **Constrained Baseline on `meson-gxl`**: its encoder lists Main and High alone, and WebKit's
      call asks for Constrained Baseline.

### 4. The suite and maintenance

- [ ] **The suite as a player drives VA**: each decode call's time, its slowest against one frame's
      interval. A real-time sink does not show it, as GStreamer decodes ahead of the sink: no late
      picture at 4K60 VP9 before the stall fix or after. Nor does libvpx's test pattern, which MPP
      decodes too easily to stall.
- [ ] **The suite times VA against our `ffmpeg`'s native path**, clip by clip, not only against the
      box's last run.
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
      each case short enough to read whole: `headers.py`'s `mpeg4_vol` runs 58 lines, `rebuild.py`'s
      `compare_parsed` 55.
- [ ] **Standalone build**: `build.sh` reads repo paths, and the host engine needs
      `patches/ffmpeg9/0039`; a meson build of its own, and no licence yet.
