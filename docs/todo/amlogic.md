# Amlogic boards: what is left

What spans the family's boards.

Ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high, medium, low.

## Critical

- [ ] **Stopping a stream during its drain never takes the box down on 7.3 either**: STREAMOFF freed
      the codec's state while the drain's worker still used it: an oops in `codec_vp9_drain`, then
      the player hangs in `vdec_close` and the box takes no login until a restart. On the M20,
      6.18.71 without `meson-codecs/0129`, the first round of a VP9 client that leaves with a size
      change unanswered: STOP, then CAPTURE stopped 30 ms later (2026-12-25). With `0129`, 100
      rounds each in VP9, HEVC and H.264 without one. By the code also in the released 6.18.70, not
      run there. 6.18 has `0129` since `87ddc988`. Closed by `0129` in `meson64-next`'s series, with
      the same rounds: 7.3.11 with it (decoder `f88256cb`,
      `build/tmp/m20-kernel/tree-stop/build/out/debs`) ran 20 of that client and 60 of the one that
      leaves in mid-drain, VP9 alone, without a kernel line. Next:
      `build/tmp/desktop/m20/quit/quitall.py vp9,hevc,h264 100` on that build, which counts HEVC's
      filed `videobuf2` warning apart; the kernel log streamed and a root shell open, as
      `build/tmp/desktop/m20/step-pair.sh` does on 6.18.71.
- [ ] **The M20 heats past its trips in a YouTube play and switches itself off**: on released
      6.18.70, step_wise never passes cooling state 4 (CPU 1000 MHz, GPU 285 MHz); a looped VP9
      1080p60 page with one busy core reaches 100 °C in 243 s, and one YouTube play reached the 110
      °C critical trip, an orderly HARDWARE PROTECTION poweroff (2026-12-23). The vendor's
      power_allocator, with its coefficients in the tree and lima's energy model, holds that page at
      83-87 °C for 1,799 s on 6.18.71 with the VP9 fixes, never over 90, with 32.2 frames decoded
      and 10.7 shown a second and no fall, against step_wise's 9.5 shown (2026-12-23). The tree, the
      translator's rule, lima's patch and meson64's governor are in, `power_allocator` as the
      kernel's default (`e190b0e4`); the M20's verdict boot of 2026-12-25 came up on it with no hand
      write. Closed by a trace of it with both the CPU and the GPU in it.
- [ ] **The HEVC core never left unusable until a reboot**: on the M20, 6.18.68-1, after VA suite
      runs with `meson_vdec` reloaded between them, every HEVC session aborts at its first header:
      `codec_hevc_process_segment_header` returns `EINVAL`, the firmware's parameters garbage (a POC
      length past 12 or no slice type), on a clip a healthy box decodes. MPEG-2 decodes on;
      reloading `meson_vdec` or stopping Sunshine changes nothing; a reboot clears it. Seen twice on
      2026-12-15, the second time after 4 suite runs, 1 h 50 min. Every register read of a stuck
      session matches a healthy one's; only memory differs. The released module lets each MPEG-2
      session write past its workspace; with `0081`'s module the same soak ran 2 h 35 min (5 full
      suite runs, 2 cut short) with HEVC whole and no reset. Likely `0081`: a 6 h 15 min soak of 15
      whole suite runs with `0082` over it, no reset (2026-12-16, its worklog); both are in
      meson64's series, not yet released. **They are not the whole of it**: on the bundle's 6.18.71
      (decoder `7cf368db`), 2026-12-25, one VA suite left the core stuck: from
      `gstreamer.vp9-switch` on, VP9 comes out wrong, HEVC "decodes" at 205 frames a second for the
      usual 80, and FFmpeg's own `hevc_v4l2m2m` fails. A kexec does not clear it, a boot through
      U-Boot does. On that fresh boot the suite's speed cases alone, no damaged clip among them,
      took the box off the network at the native HEVC one; it was still off at 16:31 local, minutes
      later. The VA driver was the repaired one both times; the bundle's was not run as a control.
      Plain playback does not bring it: 11 rounds of the speed cases, HEVC at 73 to 75. A mix of
      sessions ended in mid-play, damaged streams, size changes and short clips does, now and then:
      hangs without a kernel line at 243 s (`hevcport.ko`) and 643 s (the shipping decoder), none in
      another 1,260 s; the box resets itself. None in 840 ended sessions alone, nor in 10,000 power
      cycles of the core, nor in 10,000 HEVC sessions of one frame, so suspect 1 is unlikely to be
      all of it (the worklog, 2026-12-25). A decoder that logs its register accesses to `ramoops`'
      unused memory ran the mix 3,269 s without a hang; it slows the driver, so that proves nothing.
      **A lead, 2026-12-25**: with the disk read and the page cache dropped in a loop, the first
      `hevc-main` after a boot (U-Boot, then kexec to 6.18.71) came out wrong, twice of twice;
      without that load the first one after a boot was right, three of three. Minutes later on the
      same boot, 8 of 8 were right under each load tried, that one included. Not known: whether it
      is the cause of the hang. Next: that first decode after a boot, with and without the load, on
      6.18.71 and 6.18.70; then the size-change test (`mix.py switch`), which has not run, as its
      first check stops on this. Closed by a soak on the release that carries the repair.

## High

- [ ] **meson-vdec's H.264 multi never sleeps while scheduling a job**: v4l2-mem2mem calls
      `job_ready` with its job spinlock held and interrupts off (`__v4l2_m2m_try_queue()`), and
      `codec_h264_multi_job_ready()` takes `h264->lock`, a mutex the decode thread holds while it
      handles a picture. A QBUF that meets it held sleeps in atomic context; with `CONFIG_PREEMPT=y`
      that is `scheduling while atomic`. By reading (2026-12-24); never seen in a log. Next: a build
      with `CONFIG_DEBUG_ATOMIC_SLEEP`, which flags every call at once, then `job_ready` reading
      only what needs no sleeping lock.
- [ ] **VP9 with hidden frames plays to its end through FFmpeg's `v4l2m2m` on the M20**: while
      meson-vdec waits for a free CAPTURE buffer, sending and receiving both return `EAGAIN`, and
      the wrapper stops with "Internal bug, should not have happened": `vp9_v4l2m2m` ends noex at
      picture 146 of 313 every run, plain8 at 46 to 259 of 600, eight at 35 to 62 (6.18.71 with
      meson-codecs `0103`, 2026-12-23). A client feeding and taking as the queues allow decodes all
      of them right. Fuseamp decodes through `*_v4l2m2m`, and `video.py`'s `meson` engine too. The
      cause is ours: `patches/ffmpeg` and `ffmpeg9` `0009` bound the wait for a frame even while the
      full input queue holds the packet back. Next: a patch that waits there, in both FFmpegs, the
      three clips whole against their MD5s, and Chromium's V4L2 decoder with the same clips.
- [ ] **meson-vdec's HEVC loses a picture early in some plays**: on the M20, HEVC's clip lost its
      6th or 14th picture, the rest right, in 0 of 40 runs on released 6.18.70 by kexec, 1 of 30 by
      a plain boot, 1 of 12 on 6.18.71 with the VP9 series (2026-12-23); no kernel line. HEVC
      decodes each packet by its given size (`codec_hevc.c:835`). Perhaps what `0122` repairs, a
      packet written into a job that is ending. Next: 60 runs on a kernel with it.
- [ ] **meson-vdec's VP9 loses references mid-play**: YouTube's 4K60 page in Chromium on the M20
      shows a destroyed picture, 15 "couldn't find VP9 ref" lines a boot, at `cma=640M` and 768M
      (6.18.71 with `0091`, 2026-12-23): smeared blocks and a sharp vertical edge at about 52 % of
      the width, perhaps a tile-column boundary. An ordinary 4K VP9 clip, each picture synced before
      the next: 2 of 5 runs wrong from the 17th picture on after the decoder held one back for 340
      ms, others 15 wrong from the 112th on, once on the old VA driver too. Released 6.18.70 shows
      the page broken too (2026-12-23): at 10 s with no such line, right at 60 s with 7, so lost
      references don't explain it all. On 618g (2026-12-24) the clip gave 0 of 180 wrong in 5 of 5:
      too few runs to rule out a 2-in-5 fault. Unexplained. Next: the page on 618g, and the clip to
      20 runs.
- [ ] **VP9 4K60 in Chromium on the M20 moves on to its end**: in 1 of 3 plays of the test clip the
      screen stood at picture 58, damaged, while the page counted from 106 to 380 pictures, past a
      key frame; one line was added between the two captures, nothing erased (6.18.71 with `0129`,
      under Debian's labwc, first round, no seek, no kernel line, 2026-12-25). Which layer stood is
      not known. Next: ten plays under our labwc, then Debian's on 6.18.71 and 6.18.70:
      `build/tmp/desktop/m20/step-remains.sh <label> our|debian 10 [canvas]`, written, never run, a
      capture every 2 s, each matched against the clip (`build/tmp/desktop/m20/remains/match`, 1 of
      82,944 pixels off in the right captures, 418 and 805 in the wrong ones,
      `build/tmp/desktop/m20/blackfilm/pkg/old-vp9-4k60-a.png` and `-b.png`); then a V4L2 client
      that holds CAPTURE buffers for a varying time.
- [ ] **A DRM writeback connector on the VPU's VDIN1 loopback**, so a stream captures the whole
      screen, video planes included, with no GPU copy, as the Rockchip and Allwinner boxes do. Next
      in line, the owner's call of 2026-12-23: every check of the M20's picture waits on it too,
      `display.py`'s and `browser.py`'s. A draft resets the box with no oops once VDIN1 writes a
      second line (appendix). Next: the canvases read back from the DMC's table after a 64x1 frame,
      then 64x2, 64x4, 64x16: on the host, `build/tmp/m20-wb/m20-wb10.sh` (git-ignored, with the
      test kernel beside it), one kexec boot, about 10 min, the M20 asked of the session sharing it
      first; never a power cycle, as its outlet feeds another box.
- [ ] **meson-vdec's single-buffer NV12 on GXLX2, at the layout it writes**: Chromium's own V4L2
      decoder decodes zero-copy only into `NV12`, and GXLX2 offered `NM12` alone, its single-buffer
      format once reporting the visible height while chroma sat after the coded one. meson-codecs
      0085 (the coded height in the format) and 0086 (H.264 offers `NV12`) are in meson64, not yet
      in meson64-next; 0087 and 0088 give VP9 and HEVC the same write and 0089 offers it for both,
      held on `@debug` lines until built and tested.
- [ ] **4K60 video on the M20's screen without glitches**: 4K30 plays clean, 4K60 glitches (watched
      2026-10-16), the scanout buffer whole. That the video plane cannot read 750 MB/s of NV12 is a
      guess, never measured. Untried: HEVC and VP9 on the plane as Amlogic FBC, which passes the
      atomic checks but was never watched. VD1 already reads urgent in mainline: `VD_URGENT_LUMA`
      and `_CHROMA` for linear formats, `AFBC_MIF_URGENT(3)` for FBC (`meson_overlay.c`). Through
      the desktop the video plane gets only NV12: the VA driver has no Amlogic FBC export, and at 4K
      copies each picture when CMA grants the decoder too few buffers; mpv on the plane dropped 297
      of 600 at VP9 4K60 (7.3.8, 2026-12-13). FBC through VA needs the compositor to put it on the
      plane, since the GPU cannot read it.

- [ ] **Chromium's HEVC 4K60 by MSE decodes nothing in 2 of 10 plays**: on the M20, 6.18.70
      (2026-12-22), its own V4L2 decoder, full screen and in a page: two back-to-back plays held the
      clock at 0.00x for the whole 10 s window; the other 8 decoded 25 to 48 pictures a second. The
      kernel log over the run has only `HEVC ucode RPM layout: multi`, once a play, the stalled two
      included: no timeout, no `no CAPTURE buffer`, no abort. The session starts its microcode and
      nothing follows; the cause is unknown. Once before (6.18.68 debug, 2026-12-18, headless) a
      Chromium HEVC play stopped with both OUTPUT buffers queued, no CAPTURE buffer ready and 2 of 4
      holding pictures for display order. Next probe: the 4K60 plays again on meson-codecs 0090
      (@debug), which prints holds and input waits.

- [ ] **An HEVC session starts however scattered the memory is**: its work area, 28.7 MiB in one
      piece, was refused once (`-ENOMEM`, 6.18.71, 2026-12-24) in some hours of Chromium plays, each
      loop or seek a new session, though CMA had 159502 pages free in one range. The play of that
      time stood still, by its counts; since `0125` the client is told, and Chromium selects its
      decoder anew (`chromium-gles2` 18). Next: reproduced by sessions opened and closed while
      Chromium holds its 4K pictures; then the motion vectors, 27 of those MiB, in one small buffer
      a picture, for HEVC and VP9.

## Medium

- [ ] **meson-vdec's HEVC hands no input buffer back twice**: a client that leaves with a size
      change unanswered and stops the input queue first gets a kernel warning each time,
      `videobuf2-core.c:1233` from `codec_hevc_release()`; the decoder plays on. 4 of 4 such rounds
      without `0129`, 48 of 48 with it (the M20, 6.18.71, 2026-12-25). By the code the input queue's
      stop hands the current packet back, and `hevc->input_vbuf` keeps pointing to it. Read, not
      seen: a client that frees its buffers between the two stops lets the driver read a freed one,
      and Chromium's `Reset()`, on a seek, stops and frees the input queue first; one that restarts
      only the input queue there, as a seek does, may get the old packet decoded from a buffer it
      has filled anew. Next: `0130`, written and built, never run, by the appendix, "The next
      decoder patches".
- [ ] **VP9 keeps its last picture at a size change**: in 12 of 40 runs on the M20 a stream that
      goes from 640x384 to 1280x704 lost one picture there, through FFmpeg's `v4l2m2m` (6.18.71 with
      `0127`, 2026-12-25; 4 of 20 with `0129` too). HEVC lost two in 1 of 60. Cause not shown. By
      the code HEVC and H.264 end the old size with a LAST buffer, and VP9 announces the change
      without one, so a client may stop CAPTURE before it took the last picture. Next: `0131`, which
      hands that picture out before the change is announced, written and built, never run:
      `build/tmp/desktop/m20/quit/middrain.py 40`, by the appendix, "The next decoder patches". The
      LAST itself waits for FFmpeg, which takes an empty one in a drain for the stream's end.
- [ ] **A 4K VP9 picture the decoder scales to 960x540 keeps its height**: in 1 of 60 sessions on
      the M20 the whole picture sits in the top 135 rows, green below (each fourth row of the right
      one), for the whole session. The released decoder does it as the next one does, with the same
      bytes (6.18.71, 2026-12-25). Each row is the right picture's row 4y: written 960 bytes apart,
      read 3840 apart. By the code the client's `S_SELECTION` and the stream's first header set the
      size at the same moment, and the header's full size wins; not shown. Next:
      `build/tmp/desktop/m20/vp9why/pixels.py 20 vp9-3840x2160.webm` on
      `build/tmp/desktop/m20-h264/nb/mod/meet.ko` (`3e406346`, the header waits up to 50 ms for the
      selection), all wrong if so, and on `meetfix.ko` (`c30281f8`, with the repair), none; then
      `0128`, which has the selection wait (`build/tmp/desktop/m20-h264/k0128`). In a scope of its
      own with 500 MB, the kernel log streamed: an earlier module that slept there took the box
      down. Both are older than `0129`, whose fault takes the box down: build them again with it
      first.
- [ ] **VP9 decodes beside another codec's stream**: with an HEVC or H.264 session held open, VP9 by
      V4L2 gives no picture; beside a held VP9 one H.264 and 10-bit HEVC give none, 8-bit HEVC is
      right; HEVC and H.264 beside each other are right (the M20, `video.py`'s `beside`, the same on
      6.18.70's decoder and today's, 2026-12-25). Two videos of two codecs on a page would meet it;
      what Chromium does then is not known. Next: two such videos in Chromium; then VP9 giving the
      hardware back between pictures, as HEVC does.
- [ ] **meson-vdec's HEVC and VP9 decode on right after a drain in mid-group**: by V4L2 on the M20,
      a 1080p clip of 60 pictures drained every 3 frames gives 57 wrong pictures in HEVC and 22 in
      VP9, the same in all five plays, with and without `0121` (6.18.71, 2026-12-24); H.264 gives
      none. By the stateful API a drain loses no reference. By reading, `codec_hevc_drain()` and
      `codec_vp9_drain()` free every frame, references too; VP9 then refuses inter frames until the
      next key frame. `video.py`'s lockstep `vp9 1080-synced`, a drain after each picture, shows it:
      10 pictures of 10 on the released decoder, not compared with software's; 1 of 10 since `0094`,
      each drain still ending; with the series to `0125` the third drain gives no LAST in the
      suite's 2 s, a hang or a late one (2026-12-25). None of our players goes on after a drain.
      Next: the patch that lost the LAST, `0105` first; a drain that hands the waiting pictures out
      and keeps the references; then both codecs join `MIDWAY_CODECS` in `video.py`, and lockstep
      compares its pictures: today it counts them and their stamps, and so passes
      `hevc 1080-synced`.
- [ ] **A video call's H.264 decodes on the M20's engine to its end**: in a Chromium call,
      OpenH264's stream changes its size a few times, and at or shortly after a change the firmware
      stops: its own timeout, status 0x21, or the driver's 400 ms. The driver aborts the session,
      and Chromium goes on in software (6.18.71, 4 calls of 4, 2026-12-25). Two recorded calls
      through FFmpeg stop at a change in 3 of 8 plays, the released decoder too. By the kernel's
      lines the picture before each stop in a call ended with 1.2 and 1.9 KB of its packet unread.
      Suspected, not shown: on a new size the driver lets the firmware go on and stops it a moment
      later, where the vendor holds back the DPB's sizes. A stream of 100 size changes stops on it
      in 10 of 10 plays, after 8 to 96 of 404 pictures (6.18.71, decoder `0a539797`). Next:
      `build/tmp/desktop/m20/step-cfg2.sh repair`, written, never run: that stream 20 times and both
      recordings 5 times on `cfg/cfgfix.ko`, which leaves the firmware waiting there (404 of 404,
      none wrong, no abort wanted). `cfgfix.ko` is older than `0129`: play its newer form instead,
      `0132`, `build/tmp/desktop/m20-h264/nb/mod/h264size.ko` (`488a768a`). Then the call itself by
      `build/tmp/desktop/m20/callrec/callrec.py`, five times on each decoder.
- [ ] ⚡ **FFmpeg's `v4l2m2m` keeps the visible size at a change of size**: a stream that goes from
      640x360 to 960x540 comes out as 960x544, 4 lines too many at the bottom; the 540 are exact
      (M20, 6.18.71, 2026-12-25). `v4l2_handle_event()` takes the size from `G_FMT`, the coded one,
      and asks for no selection, as `v4l2_m2m_dec.c` does at the start. By the source every size
      whose height is not a multiple of 16 is hit, 1080p too. A trial of both FFmpegs asks for the
      selection there and has the test, suite `resize`: `build/tmp/ffsize` (`d7.diff`, `d9.diff`,
      `debs/`, `box/`), built, never run. Next: `build/tmp/desktop/m20/step-resize.sh`, which runs
      them unpacked beside the installed one, once the decoder no longer stops at a size change (the
      item above): 404 pictures of 404, none wrong.
- [ ] **An encoder that starts never undoes a decoder's power switch**: read, not seen (2026-12-25).
      Both `meson-venc` drivers change `AO_RTI_GEN_PWR_SLEEP0` and `AO_RTI_GEN_PWR_ISO0` by a read
      and a write apart, each under a lock of its own, where meson-vdec changes the same registers
      by `regmap_update_bits()`. One that starts or stops between the two loses the other's change:
      a decoder left isolated or without power, a bus hang at its next register. `DOS_GCLK_EN0` and
      `DOS_GEN_CTRL0` are shared so too, and the HEVC encoder's start pulses `RESET0` bit 21, the
      whole DOS's register bus. Decoding and encoding at once meets it: a call, a stream of a film.
      Next: `regmap_update_bits()` in both encoders, no `vpu_clk_config(1)` in the HEVC one's probe,
      then 200 starts and stops of each beside a running decode.
- [ ] **meson-vdec's H.264 waits for a key picture instead of ending the session**: by V4L2 on the
      M20 a stream begun at a P or a B picture gives no picture; the firmware makes no progress for
      400 ms and the watchdog ends the session (6.18.71, 2026-12-24). Next: what the firmware
      reports for a packet it skips; the driver takes the packet as done and goes on.
- [ ] ⚡ **meson-vdec's HEVC decodes on past an end-of-sequence NAL unit**: by V4L2 on the M20 it
      ends the session, `Unrecognized dec_status: 00000009` (6.18.71 with `0117` and `0118`,
      2026-12-24); the firmware reports the unit so, by the vendor's driver. Our VA driver never
      sends one; a client that passes the stream as it is does. Next: handle the status, the next
      picture starting a sequence.
- [ ] **7.3 carries 6.18's decoder fixes**: `meson64-next`'s `meson-codecs` series stops at `0091`,
      6.18's goes on to `0129`. Ported, built and prepared, not committed: the packages of 7.3.11 in
      `build/tmp/m20-kernel/tree-stop/build/out/debs`, decoder `f88256cb`. On the M20 (2026-12-25)
      1200 first pictures, `ahead`, `drain` and 1080p60 of three codecs in Chromium passed. It waits
      for the VA suite with a repaired driver (`va-driver.md`, "A video that changes its size never
      reads unmapped memory"), nothing worse than on the kernel before, and for a short regression.
      Then `python3 build/tmp/m20-kernel/land-next.py` from the repo's root writes the series, moves
      Armbian's GXM VP9 patch to `patches/declined.toml` and deletes this item; it stops where the
      series has changed since `9da38be7`. Read the diff, prettier, commit.
- [ ] **A 4096x2304 picture on VD1**: meson DRM takes no framebuffer past 3840x2160
      (`mode_config.max_width`/`max_height`, `meson_drv.c:288`, one limit for every plane), so a
      4096x2304 HEVC clip, which the decoder plays, gets no plane on the M20 and drops heavily
      (2026-12-23). That is the driver's figure, not a measured one. Next: the vendor's VD1 and
      scaler limits on GXLX2, then a test kernel with the video plane's limit raised past 4096 and
      the clip played, at the limit and one step past.
- [ ] **meson-vdec's VP9 holds a decoded picture until the next packet**: the firmware raises no
      interrupt at a picture's end (`codec_vp9.c:1325`), and `codec_vp9_decoded_work()` polls its
      status only for `VP9_DECODE_POLL_MS`, 100 ms (`:1352`), then gives up without a word. A
      picture not done by then goes out at the next packet's header interrupt, so a gap in the input
      holds it back; a player that drains on a late picture then meets the drain fault above. Read
      in the 6.18 tree (2026-12-23), not measured. Next: ftrace of `v4l2`/`vb2` events on YouTube's
      720p page, a packet's queueing against the last picture's hand-out.
- [ ] **A missing VP9 reference leaves the others in their slots**: `codec_vp9_set_refs()` and
      `codec_vp9_set_mc()` fill the canvas and reference-info tables through auto-incrementing ports
      and skip a missing reference, so each later reference lands in the slot before its own and the
      missing one keeps the last frame's entry (read 2026-12-23). The picture then decodes from
      wrong references and leaves unmarked. Next: a placeholder entry for a missing reference and
      the picture marked damaged; a clip with one reference slot emptied, against its MD5s.
- [ ] **meson-vdec's VP9 scales the wrong reference**: `codec_vp9_set_mc()` (`codec_vp9.c:1251`)
      writes `VP9D_MPP_REF_SCALE_ENBL` as 1 when any reference's size differs, where vendor `vvp9.c`
      `config_mc_buffer()` (6150, 6166) sets bit `i` for each reference `i` that differs (read
      2026-12-23). Whether YouTube reaches it is unknown; High if its stream shows an inter frame
      predicting from a reference of another size. Next: the vendor's per-reference bits; a clip
      whose inter frames predict from a reference of another size (`vpxenc --resize-mode`), against
      its MD5s.
- [ ] **meson-vdec's VP9 keeps its references across a size change**: on a size change the ISR
      (`codec_vp9.c:2296`) reallocates CAPTURE and `codec_vp9_flush_output()` frees every reference,
      so the inter frames after it are refused until a key frame. The vendor's hardware scales a
      reference of another size, so such a stream can play on. ✅ 618g 2026-12-24, a libvpx clip of
      1080p, 720p from picture 40 and 1080p from 80, one key frame, 3 runs through `ffmpeg9`'s
      `vp9_v4l2m2m`: pictures 0–39 right, 40–119 none; through the VA driver its black for a lost
      picture; journal "VP9: an inter frame without its references, dropped". Medium: YouTube
      changed size at key frames as far as seen. Next: the references' FBC memory and sizes kept
      across the reallocation, then the clip against its MD5s.
- [ ] **An FBC body in scattered pages**: a 4K compressed CAPTURE buffer is 13 MB in one piece, so
      CMA's fragmentation, not its size, refuses it: on the M20 at `cma=640M`, `VIDIOC_REQBUFS` got
      -16 with 99 MB free, the largest piece 12.0 MB (2026-12-23). VD1 reads a scatter FBC through
      its header's page addresses alone (`meson_overlay.c`, body base 0), so only the 288 KiB header
      needs one piece. Two layers ask for all of it: meson DRM imports by `drm_gem_dma`, contiguous
      whole, and the CAPTURE queue allocates by `vb2-dma-contig`, one allocator a queue, where NV12
      needs it. Next: whether VD1 or the decoder takes a body base as well, then an import that asks
      a scatter FBC for its header's piece alone.
- [ ] **Wrong pictures from the decoder with free memory overwritten**: on the M20, 7.3.11, paused
      seeks while a program overwrites free memory read 2, 0, 2, 2 and 115 wrong pictures in 5 FBC
      runs, and 0, 55 and 1337 in 3 NV12 runs, which `0091` does not touch, one wrong value (252) in
      both (2026-12-23). With memory left alone, 0 of about 34,000. 6.18.71 had 0 in its one such
      run. So the decoder itself, not the display, likely writes or reads memory it no longer owns,
      or an allocation fails without a word. Next: the same series on 6.18.71, then the decoder's
      reference and workspace allocations' errors logged.
- [ ] **meson-vdec's VP9 CAPTURE minimum follows the stream**: GXL's and GXLX's VP9 ask 16 buffers
      whatever the stream holds, in two places (`min_buffers` in `vdec_platform.c`, and the DPB of
      16 `codec_vp9.c` reports at the header), and a client adds its own, 22 in all. VP9 holds at
      most 8 references. HEVC already sizes its DPB from the SPS, `max_dec_pic_buffering` + 1 + 2 (7
      for a 4K clip). At 4K a compressed buffer is 13 MB at 8 bits, 17 at 10: on the M20 512 MB of
      CMA refused VP9 once (2026-12-23). Next: VP9 4K60 plays with the minimum at 16, 12, 10 and 9,
      0 dropped and the picture checked. A 4K60 clip plays without drops at 16, 12, 10 and 9; a clip
      holding eight references has no checksum-right run at any count yet, 16 included, and at 8 the
      M20 went silent past its watchdog (2026-12-23, after two failed plays in that boot). The
      minimum never goes under the stream's references plus one, and 16 stays until the checksums
      pass.
- [ ] **The M20's empty HDMI port stays "disconnected"**: with nothing plugged in it reads connected
      in 5 of 8 looks half a second apart, with no EDID (6.18.70, 2026-12-23). Six uevents a second
      reach udev, each starts `tvb-front-panel.service`, and in 40 min of uptime systemd took 13 min
      of CPU, 32 % of a core, udev and labwc 8 to 9 % each; the log takes three
      `Unknown ELD version 0` lines a second. Next: what the hot-plug pin reads, and its pull
      against the factory tree's. The dw-hdmi rework in `declined.toml` made the flapping at boot
      worse.

- [ ] **The OSD planes' pixel blend mode, exposed without breaking page flips**: LibreELEC's `0137`
      offers None and Coverage, but with it `display.py`'s `pacing` on the M20 refuses every commit
      from the 134th with errno 22 (7.3.9, 2026-12-19), so it is declined. Next: the failing
      commit's atomic check, traced (`drm.debug=0x10`) with the patch back.

- [ ] **`meson-codecs` as a stateless decoder** (owner's call, 2026-12-19): the same engines behind
      V4L2's request API, as Allwinner's and Rockchip's mainline decoders, so FFmpeg's `v4l2request`
      and the VA driver drive Amlogic as every other chip; every codec it decodes today kept,
      mainline uAPI only. LibreELEC's `amvdec` as it stands: the appendix.

- [ ] **GStreamer's 8-bit HEVC exact in every run on 7.3**: on the M20, 7.3.9 by `kexec_once.py`
      with neither the 2026-12-18 imports nor `meson-codecs` 0085/0086, one of two VA suite runs
      decoded `va.gstreamer.hevc-main`, `-slices` and `-scaling` at 9.5–9.7 dB, all 30 frames; the
      other passed them exact, as `-odd` and `-main10` did in both. The M20's 6.18 runs of
      2026-12-17 and 18 passed them. Medium while no box ships 7.3; High once `tvb-edge` does.
      Probe: the three alone in a loop, the CAPTURE format and buffer count each run picks, then the
      first frame that differs.
- [ ] **VC-1 Advanced through VA exact in every run**: `va.decode.vc1-ap` fell to 13.5 dB once on
      the M20 (2026-12-18, 6.18.68 debug with `meson-codecs` 0085/0086, which leave VC-1's NM12
      untouched), where the same box passed 60 of 60 exact hours earlier. Again, the same 13.5 dB,
      on 7.3.9 with the day's Amlogic imports, in 1 of its 2 runs; 2 later 6.18 debug runs, 1 of
      7.3.9 with 0085/0086 alone and 2 of 7.3.9 without either passed exact. Seen twice in 9 runs,
      on both kernels, all before `92cd2242`, whose driver gives the same 13.5 dB in 2 of 2
      (`va-driver.md`, "never reads unmapped memory"): perhaps the same picture lost for another
      reason. Next: the case alone in a loop, to count how often and catch the first frame that
      differs.
- [ ] **Aborted H.264 sessions never hang the box**: Medium: it takes hours of decoding stalled and
      aborted H.264 sessions, which normal playback does not do. Twice on 2026-12-15 the M20
      (6.18.68-1) reset by its watchdog mid-way through the VA suite, once after
      `H.264 firmware made no progress for     2000 ms` (status 0x83, mpc 0x5d). Not reproduced on
      the same kernel since: 48 decodes of `h264-high` and `h264-baseline` through each path,
      `h264-slices` through VA with 13 064 aborts, and the whole VA suite with eight such stalls,
      each ending in an abort, the box up. A third reset that night, 98 s into a VA suite run, with
      the module of today's tree (`0078` to `0081` over 6.18.68) loaded: the suite past its package
      checks, no log kept (the journal is in RAM). The same module through a whole suite at once
      after: no reset. Four suite runs on the released module: no reset. A fourth reset on
      2026-12-16, 6.18.68-1 up 4 h, the kernel log streamed to the host: in the VA suite's
      damaged-clip cases, three H.264 stalls in 30 s (status 0x83), the second and third followed by
      VDEC1's deblock, motion-compensation and picture-write pipelines reset as stuck; the log stops
      0 s after the third abort, no oops, and the box is back a minute later. The damaged H.264
      clips alone, 240 decodes in 40 min (161 stalls, 206 pipeline resets), did not reset it. A
      fifth on 2026-12-16 between 16:26 and 16:29 UTC, in another session's VA suite run on
      6.18.68-1 just after `h264-high`, `h264-main-cavlc` and `h264-baseline` passed: next came
      `h264-slices`, which this module decodes to 6 dB through aborts. Its journal was in RAM. The
      sixth, logged (18:16 UTC), ended the same way, in `h264-recover`: a stalled session's abort,
      whose teardown skipped the pipeline drain. `0082` drains them there too, as the vendor does: 6
      h of the suite with no reset, loaded 22 min after boot; but another session's two runs with it
      reset the box minutes after a fresh boot, once in the decode stage after `h264-mbaff`, once
      before `h264-recover` (2026-12-17). So `0082` is not the fix. The cause, by a module logging
      each teardown step (2026-12-17): the box hangs at VDEC1's power-off, whatever ended the
      session; VDEC1's clock ran across its power transitions, where the vendor's sequence powers up
      before starting it and stops it before powering down. `0083` does the same: three fresh boots
      of 50 min each, no reset, where four of four had reset within 3.5 min. On 7.3.9 too: three
      fresh boots of 50 min, no reset. Closed by the release that carries it, checked on it.
- [ ] **A damaged H.264 stream through VA within the damage check's 3.5 s**: the time is not the
      kernel's stalls. On the M20, HEAD (2026-12-17), the 640x360 `h264-high` clip through VA,
      damaged as the check does: header damage 4.7 s and no picture, sparse damage 9.5 to 18 s for
      29 or 30, with no stall logged and at most one abort (firmware status 0x21); clean 0.57 s. The
      times step by about 4.6 s, the VA driver's waits (`SYNC_WAIT_MS`, a drain and a new session
      each) for pictures the decoder never hands out. Traced (`v4l2` events, `header0`): the client
      queued 8 OUTPUT packets (frames 2 to 9) and no CAPTURE, since no source change came from the
      damaged first packet's SPS; in 4.7 s not one OUTPUT buffer came back. Why (kprobes): the first
      packet is taken, then `codec_h264_multi_can_queue_input` refuses every next one while
      `input_pending` holds; `codec_h264_multi_input_queued` arms the stall watchdog only when the
      firmware already waits for input, which needs the decode started by CAPTURE, so the watchdog
      never runs. Arming it there regardless (a debug build): each stuck packet now ends in a
      session abort, and the client's reopen costs as much (`header1` 18.0 s, sparse 15.6 to 16.7
      s). A build skipping such a chunk within the session and dropping packets with no SPS until
      configured did both, but the times stayed: the client's reopen after each abort, mid-stream,
      costs the seconds. Moved to the VA driver (`docs/todo/va-driver.md`); the kernel's abort is
      the intended refusal.
- [ ] **`meson-vdec` keeps its pace beside `meson-venc`**: on the M20, 6.18.68-1, a 1080p60 H.264 VA
      decode's job (`amvdec_m2m_job_start` to `dst_buf_done`) takes a median 10.1 ms and at most
      12.4 alone, and a median 11.0, p99 19.3 and at most 20.5 beside an unpaced 1080p HEVC or H.264
      VA encode (about 57 pictures a second). Neither kernel programs the DMC's arbitration: the
      vendor's `amvdec.c` writes no DMC register, ours only `DMC_REQ_CTRL`'s enables, so the boot
      loader's settings rule both. Parked until the stock image is measured beside it.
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
- [ ] **VC-1 Advanced profile with slices decodes exact**: on the M20, 6.18.68-1, `vc1_v4l2m2m` on
      FATE's SA10143 gives 29 of 30 pictures, none exact (Y 33.6, 17.3, 36.9 dB for the first
      three), as on 2026-12-07; SA20021 (one slice) 60 of 60 and `ilaced_twomv` 13 of 13 exact
      (2026-12-17). Through VA, `vc1-ap-slices` is at 3.3 dB with every driver tried (6.18.71,
      2026-12-25). The fix MPEG had, its picture ended by its own packet, needs multi-instance
      microcode in frame mode: `gxl_vc1_multi` is in CoreELEC's 2025 pack alone, and the vendor tree
      drives it nowhere: its `vvc1.c` is single-instance and stream-fed.
- [ ] **Every VC-1 decode gives its pictures**: on 6.18.66 with `0055`, SA00040 once gave none, in
      the first `video.py` run after a kexec; not in 13 decodes since.
- [ ] **A clean HEVC decode is bit-exact after any damaged run on 6.18**: once on the M20, late in a
      full `video.py --suite corrupt`, clean HEVC failed 4 of 5 and MPEG-4 once; not reproduced
      since.
- [ ] **HEVC 4K wrong once, then never again**: `hevc_v4l2m2m` on `hevc-4k30.mp4` (Main, B-frames)
      gave 0 of 60 frames right with "Missing L0 reference POC 8, using POC 10/12", after a run of
      VA and native HEVC 4K decodes and speed tests; fresh, and after VP9 4K decodes, 60 of 60 with
      CMA near 400 MB free. When it shows again: the CMA free, the CAPTURE count and what ran
      before.
- [ ] **Pictures in decode order on request**, so GStreamer's va decoders run on the M20:
      `V4L2_CID_MPEG_VIDEO_DEC_DISPLAY_DELAY` 0 in `codec_hevc`'s and `codec_h264_g12a`'s output,
      which the driver decides. H.264 on the GXLX2 hands each picture out once decoded (`0057`).
      Through `tvb-va-driver` today, GStreamer's `vah264dec` times out with no frame and `vah265dec`
      comes out at 6 to 9 dB: GStreamer maps each picture before it feeds the next packet, and each
      sync drains. FFmpeg reading 4K H.264 and HEVC back drains the same way, past its reorder
      delay, and ends after 1 to 9 pictures.
- [ ] **Keep an Amlogic board's Ethernet address, as `LAN_MAC` is kept on Rockchip.** It is the
      unifykey `mac` slot, encrypted, so only the vendor U-Boot reads it (`keyman read mac`); the
      stock env hands it to Android as `mac=`. Our `aml_autoscript` runs in that U-Boot: read it,
      then `env export -t` `ethaddr` to fixed RAM for `boot.scr` to `env import` in the chained
      U-Boot, which sets `local-mac-address`. ❓ `env export` in this U-Boot; a RAM address neither
      relocates over.
- [ ] 👤 **A TV remote's keys over HDMI CEC as input events.** The M20 registers `rc0`
      (`meson_ao_cec`, keymap `rc-cec`, an input device) on 6.18 and 7.3. With a TV attached and the
      box a CEC playback device (`cec-ctl --playback`), the TV remote's arrows and OK show in
      `evtest` on that device.
- [ ] **`meson-venc`'s H.264 reaches low bitrates**: `testsrc2` 1080p30 at QP 51 is 2.97 Mbit/s, 2
      Mbit/s asked comes out at 3.15, where libx264 `ultrafast` at QP 51 is 1.26. Its P pictures are
      coded as intra: 7155 of 8160 macroblocks I16 or I4, 929 skipped. See the appendix.
- [ ] **6-channel LPCM to HDMI**, as the vendor offers it: the I2S encoder takes 2 or 8 channels.
      See the appendix.
- [ ] **HDMI 4096x2160@60 and YCbCr 4:2:0 on request**: mainline `meson` refuses the DCI 4K mode,
      and offers no colour-format property, so a client cannot ask for 4:2:0 to reach 4K60 at 10
      bits.
- [ ] **`meson-venc`'s H.264 takes a screen capture's RGB**: its MFDIN converts 32-bit RGBX to YUV
      itself, measured on the M20 (`research/meson-venc-rgb-input`): 44.2 dB luma where NV12 gives
      45.6, colours right. The vendor sends every RGBA frame through GE2D instead. The encoder's
      limit is 1920x1088, so a larger screen needs scaling first. Open: its matrix and range, the
      HEVC encoder, and a VA-API path that hands it Sunshine's capture as a dma-buf.
- [ ] **GE2D on the GXL**: the M20's factory tree has `amlogic, ge2d-gxl`, which the vendor encoder
      scales its input through; mainline's `meson-ge2d` matches `amlogic,axg-ge2d` alone and
      converts between RGB formats only. A scaled, converted capture would need both widened.
- [ ] **The S905L3 decodes HEVC 4K60 for a CPU reader**: 58 to 59 frames a second on 6.18.68-1,
      2026-12-15, a 4K60 `testsrc2` HEVC clip through `ffmpeg9`'s `hevc_v4l2m2m` to null, CAPTURE
      cache syncs included, exact (earlier 53 with them, 62 without). Handing each picture out after
      the next decode starts changed nothing (58 to 59 both ways): the sync no longer holds the
      decoder back.
- [ ] **meson-vdec's VP9 for a client that queues one CAPTURE buffer at a time**: it stands still,
      as VP9 takes no packet with three buffers or fewer. Nothing we ship does so; the VA driver
      decoding into Chromium's pictures would (`desktop.md`). `0108` had cured it and cost Chromium
      3 of 60 pictures a second at 1080p60, so it was dropped (2026-12-25, the worklog). Two repairs
      that filled the last three buffers in other ways cost the same; why is not known. Next: the
      packets each of the three takes, by `video.py`'s suite `ahead`, where `0108` took 49 for 16
      pictures; one and two buffers kept empty; then a trace of a play, when a buffer comes back,
      when it is written and when its picture is shown, with three kept and with none.

## Low

- [ ] **A VP9 seek in Chromium on the M20 ends within half a second**: 40 seeks in a 1080p60 clip
      take 1.2 s each at the median, 2.0 s the slowest, all right; H.264 takes 0.4 s (by V4L2,
      6.18.71, 2026-12-25). Not looked into. Next:
      `build/tmp/desktop/m20/seeks_user.py own step-hid.webm 40` with the drains and the pictures
      decoded per seek counted, against the clip's key-frame distance.
- [ ] **VP9 1080p60 in Chromium passes `browser.py` in every layout on the M20**: 24 of 30 plays do,
      57.7 of 60 pictures a second on average, the pass line 57, another layout below it each run
      (6.18.71 with `0129`, labwc `991e95a7`, Chromium `e4bf2931`, 2026-12-25); at 03:54, before
      `0127` and with an older labwc and Chromium, 10 of 10 at 57.9. The decoder gives 60. Not heat.
      On 7.3.11 with the same labwc and Chromium 10 of 10, 58.4 on average, one run: chance gives
      that one time in ten. Next: the older labwc and Chromium by turns with these on 6.18.71, ten
      layouts each, three times.
- [ ] **meson-vdec never decodes into CAPTURE buffers too small for the picture**: read, not seen
      (2026-12-25). A new size is compared with the format's, not with the one the buffers were made
      for, and no buffer's length is checked before the engine writes. A client that sets a larger
      OUTPUT format while its CAPTURE buffers are allocated and restarts both queues gets a larger
      picture written past their end. By their sources FFmpeg sets that format once a session, and
      Chromium opens the device anew for a seek. After a size change left unanswered the driver
      takes no packet instead, and the session stands. Next: the size compared with the buffers'
      own, and a test that restarts both queues with the old buffers.
- [ ] **meson-vdec runs under lockdep and KASAN**: one 6.18 debug kernel with
      `CONFIG_PROVE_LOCKING`, `CONFIG_DEBUG_ATOMIC_SLEEP` and `CONFIG_KASAN`, its own modules
      installed on the M20 beside it, plays the VA suite and `video.py`'s drain, starve, announced
      and leave cases, and a few hundred rounds in HEVC of a client that stops and frees its input
      queue before the other, a size change unanswered. The driver's seven locks and three workers
      are checked by reading alone (2026-12-25), the wait `0129` adds to STREAMOFF too. The next
      bundle's decoder changes run under it as well. Built, never booted: the appendix, "The debug
      kernel".
- [ ] **meson-vdec's VP9 frees its memory after a stall too**: read, not seen (2026-12-25). A stop
      that finds the decoder still busy after a second leaves the codec's own stop out, and VP9 has
      no `release` to free its workspace and reference pictures later: some 28 MiB of CMA are lost
      until a restart. VC-1 and the MPEG codecs on VDEC1 read alike. Next: the frees moved into a
      `release`, as HEVC's, and `CmaFree` before and after 10 such stops.
- [ ] **A clip looped by FFmpeg's `v4l2m2m` on meson plays on**: `-stream_loop` gives the first
      round alone, in H.264, HEVC and VP9, with "capture VIDIOC_DQEVENT" and exit 0 (the M20,
      6.18.71, 2026-12-25). `beside` loops its streams that way, so 12 of its cases say nothing
      here.
- [ ] **The suite compares 10-bit pictures on the Amlogic decoder**: `video.py` counts them alone
      there (`count_only`), as they come out in 8 bits, so a wrong picture passes. Compare them with
      software's by PSNR, 55 dB at least for each picture: on the M20 the lowest of 300 was 59.1 in
      HEVC with B pictures and 64.4 in VP9 (6.18.71, 2026-12-25).
- [ ] **meson-vdec's H.264 marks the pictures before a recovery point**: begun at an open group on
      the M20, it hands out 1 or 2 leading pictures, wrong and not marked damaged (2026-12-24); a
      patch marks exactly those. Next: the patch, renumbered, on today's series, and the 40 seeks
      with it.
- [ ] **meson-vdec's VP9 drain sometimes loses the last picture**: at a drain the last picture is
      sometimes missing, LAST comes empty some 1.1 s later; eight-once lost it in 3 of 19 full runs
      on 618e (2026-12-23), 0 of 10 on 618f and 618g (2026-12-24). Cause unknown: what was ruled out
      is in the appendix. Closed by 40 full runs without a loss.
- [ ] **Does the vendor's kernel split the M20's budget as ours does?** Under the 1,799 s load, ours
      ran the CPU at 250 MHz or below two fifths of the time (100 MHz 8 %, 250 MHz 33 %), the GPU at
      744 MHz a fifth. The vendor's tree cools the CPU by frequency only down to `min_state` 1 GHz,
      then by taking cores off (`cpucore_cool_cluster0`, map `0 3`); mainline has no core cooling,
      so ours goes on down in frequency. Shown frames were the same at a third of full clock, so
      this page doesn't need the CPU, but a desktop in use might feel 250 MHz. Probe: the same load
      on the stock Android image (`backup/h96max-m20-stock.img.xz`, which needs an eMMC restore),
      reading cpufreq's `time_in_state` and the online cores.

- [ ] **meson-vdec's HEVC ends a resolution change with its LAST buffer while the client holds every
      CAPTURE buffer**: `codec_hevc_signal_source_change()` only warns "No capture buffer available
      for source change" and sends none, where `amvdec_dst_buf_done_empty_last()` lets the next
      queued buffer carry it. By reading, not seen. Next: a 4K HEVC size step with the client
      holding all its buffers at the step, through a client that takes as the queues allow.
- [ ] **meson-vdec's stream-based HEVC waits for a CAPTURE buffer**: on GXBB, `codec_hevc_ops` gates
      no job on a ready buffer, so a picture finding none aborts the session
      (`codec_hevc_prepare_new_frame()`); GXLX2, G12 and SM1 start each picture's job only with one
      (`codec_hevc_job_ready()`). By reading; no GXBB box to test it.
- [ ] **The M20's VP9 decode fell tenfold at about 600 s into a looped play**: seen once,
      2026-12-23, on a local 6.18.71 build with the power_allocator tree (VP9 `0091` to `0100`,
      without `0101` to `0103`), a looped VP9 1080p60 clip full screen in Chromium: 37.9 decoded and
      12.4 shown a second to 582 s, then 4.8 and 1.2 to the end of 1800 s, at 83 to 87 °C, the page
      playing and the kernel silent. A repeat on the same build passed 1,166 s without it. Closed by
      three 1800 s runs on `618e` that keep their rate: seen once in two runs, three clean ones
      leave one chance in eight it was missed.
- [ ] **meson-vdec's VP9 takes its whole workspace from CMA at each start**: `codec_vp9_start()`
      allocates 28.6 MiB contiguous (`SIZE_WORKSPACE`, 24 motion-vector buffers sized for 4K) for
      every session. On the M20 one start of five YouTube plays logged
      `page dumped because: migration failure` from `dma_alloc_attrs` in `codec_vp9_start`, the
      decode going on (6.18.71 with meson-codecs `0092` to `0100`, 2026-12-23). Failing outright
      would refuse the play. VP9's start was refused 3 times late in a VA suite, `ENOMEM` for 7344
      pages where CMA had 170,000 of 196,608 free, 153,614 of them in one run, and one warning at
      `mm/page_alloc.c:5423` (M20, 7.3.11, `cma=768M`, 2026-12-25): so not for want of a free run;
      why is not known. HEVC is refused where CMA has 324 MiB free in pieces
      (`build/tmp/desktop/m20/mv/holes.py`, M20, 6.18.71, 2026-12-25). Goal: no fragmentation can
      fail a start. `0126` gives each picture a motion-vector buffer of its own
      (`build/tmp/desktop/m20-h264/k0126`): the same session then plays 60 of 60, 546 guarded
      sessions wrote past none, long plays are as fast; its form that takes the buffers first,
      `build/tmp/desktop/m20/mv/setup0126.ko` (`ee8f70e5`), is level in short clips too. Next: that
      form, rebuilt over `0129`: the VA suite whole, `holes.py` with
      `build/tmp/desktop/m20/twog/dense.hevc`, HEVC and VP9 1080p60 and 4K60 in Chromium, 40 HEVC
      seeks.
- [ ] **meson-vdec's REQBUFS warned once in the page allocator at 4K**: on the M20, 6.18.70
      (2026-12-22), mpv playing 4K through VA near the end of the desktop suite: one WARNING at
      `mm/page_alloc.c:5387` from `vdec_reqbufs`, then `dma alloc of size 8355840 failed` at 30784
      s; the play went on, and CMA showed 466 of 512 MB free shortly after. Closed by a desktop
      suite long enough to have caught it.
- [ ] **meson-vdec's VP9 recovers without a reboot**: seen on the M20 on 6.18.70 (2026-12-22), after
      hours of mpv plays and seeks and then the VA suite, and in the suite of 2026-12-15: every VP9
      clip decoded at about 5 pictures a second through VA with
      `VP9: no CAPTURE buffer, frame dropped`, and `vp9_v4l2m2m` failed at once with -22; kexec into
      6.18.69 or 6.18.68 kept it, a reboot through U-Boot cleared it (300 pictures in 1.0 s). The
      suite from a fresh boot left it well. Closed by a day of plays without it.
- [ ] **LibreELEC's `amvdec` considered again, reworked, not as it stands** (owner's call,
      2026-12-19): ours decodes more today. Its engine code is a reference for the stateless
      `meson-codecs`; any of it taken needs mainline uAPI only and every codec ours has kept. What
      was measured: the appendix.

- [ ] **Deep suspend, woken by a remote**: the GXLX2 offers `s2idle` only. With Armbian's
      `general-add-Amlogic-Meson-GX-PM-Suspend` and a tree with `system-suspend` and
      `amlogic,meson-vrtc` (2026-12-18, 6.18.68 debug by `kexec_once.py`), `mem_sleep` offers `deep`
      and the vRTC registers. `rtcwake -m mem -s 30` first fails at `mt7663s`, whose suspend times
      out (`-110`); with it and `btmtksdio` unloaded the box suspends and never comes back, the 30 s
      alarm unanswered, until a power cycle. The vendor's `amlogic, pm` node also names an
      `exit_reg` (`0xc810023c`) and shares the vRTC's `0xc81000a8` as its `debug_reg`: the vendor
      hands BL30 more than the PSCI call. The M20 has no IR receiver and no button Linux sees: its
      wakes are the vRTC alarm and the BLE remote through the MT7668's host-wake GPIO 100. Next: the
      vendor's GX `pm.c` for what it writes before `CPU_SUSPEND`, then the alarm again.
- [ ] **`meson-gx-mmc` waits out an R1b command's busy time**: it programs a fixed 1024 ms and
      reports no `max_busy_timeout` (6.18.44, 7.3.6), so an erase or cache flush with a longer
      timeout ends `-110`. Armbian's 6.12 carries `general-mmc-meson-gx-honour-busy-timeout.patch`.
      Next: `fstrim` on the M20's eMMC, its log read for `erase error -110`. Measured on the M20,
      6.18.68-1 (2026-12-17): `fstrim` trims 3.6 GiB in 3.2 s, no error; the core caps a discard at
      17.5 MiB, which stays within the 1024 ms. Low: the patch would only lift that cap.
- [ ] **HEVC on 7.3.9 as on 6.18**: on the M20, 7.3.9 `meson64-next` (2026-12-17), the VA suite's
      `ffmpeg.hevc` speed is 70.7 fps against 79.3 on 6.18.68 the same day, and
      `va.gstreamer.hevc-main` fails where 6.18 passes; seen in one run each. Again on 7.3.9 with
      Armbian's fixes (2026-12-17): `va.gstreamer.hevc-scaling` at 9.5 dB where `hevc-main` passed;
      the failure moves between HEVC cases, the same 9.5 dB, and the speed check passed (74.7 fps).
- [ ] **A 704x396 MPEG-2 clip decodes exact**: a `testsrc2` clip of that size, `mpeg2video`
      `-g 12 -bf 2 -q:v 4`, comes out of `mpeg2_v4l2m2m` with 449 8-pixel runs past ±16 in picture
      19 on the M20, 6.18.68-1 (2026-12-15), the same on a fresh boot; 704x400, 704x480, 704x576,
      720x576 and 640x396 decode exact.
- [ ] **Interlaced H.264 decodes bit-exact**: MBAFF B pictures with implicit weighted bi-prediction
      differ from FFmpeg's, 68.4 dB luma, on the M20, 6.18.68-1. From an interlaced source
      (`testsrc2` 60 fps, `tinterlace=interleave_top`), x264 `veryfast` `+ildct+ilme`: every B
      picture differs with `weightb=1`, its default; with `weightb=0`, `bframes=0` or a progressive
      source, every picture is exact. The driver writes the vendor's POC set; next, the vendor
      kernel on the same clip, to tell the firmware from the driver.
- [ ] **VC-1 and interlaced MPEG-4 decode exact**: SMPTE's SA00040 (176×144) and SA00050 differ from
      software at the bottom of every picture, SA00040's first from row 120; SA10143 (interlaced
      fields) comes out one picture short; interlaced MPEG-4's worst picture through VA is at 38.7
      dB (6.18.70). SMM0005 and SMM0015 differ too (6.18.71, 2026-12-25), not looked into.
- [ ] **Interlaced H.264 conceals a damaged picture**: `video.py`'s `conceal` on the M20, 6.18.68-1,
      gives 2 pictures of 3 where software gives 3. The damage falls in the P picture's packet; the
      I and the P come out, the B between them never does: no slice header for it reaches the
      driver, and no error is logged on the multi-instance path.
- [ ] **MPEG-4 on the multi-instance microcode as fast as the single-instance one**: `0060` decodes
      1080p at 127 to 176 fps on the M20, the old codec 199; a run per packet.
- [ ] **An underrun count for the VPU.** Without one the rating's 4K60 is unmeasured, and 4K60 NV12
      video is known to glitch. `VIU_OSD1_FIFO_CTRL_STAT` bit 20 moves only when memory is starved,
      but it is no sticky flag: a screen, to tie it to what shows, or the register's documentation.
- [ ] **A DMA engine on the GXL**: `probe.py` finds no DMA channel on the M20; the SoC's DMA block,
      which the vendor's `aml-dma.c` (`amlogic,aml_gxl_dma`) drives, has no mainline driver.
- [ ] **The graphics plane takes a buffer smaller than the screen**: on the M20 each smaller size
      and each position was refused with `EINVAL` in test commits (6.18.70, 2026-12-25). Next: what
      `meson_plane.c` asks of the plane's state, then a smaller buffer at an offset on a test
      kernel.
- [ ] **A hardware cursor plane**: the second graphics layer, OSD2, as a cursor plane, if the S905L3
      has one usable; mainline `meson` drives OSD1 only.
- [ ] **A JPEG encoder on the S905L3**: the factory `video_ucode.bin` carries `gxl_jpeg_enc`.
- [ ] **GE2D, the 2D blit and scaling engine**, through V4L2 mem2mem: mainline's `meson-ge2d` drives
      the AXG's only. The GXL's is the same block: the vendor's 4.9 `ge2d_io.h` reaches
      `GE2D_GEN_CTRL0` (0x18a0) at `0xd0160000 + 0x280`, mainline at its base `+ 0x2280`, so a node
      at `0xd015e000`, 0x2400 long, with SPI 150, `RESET_GE2D` and the `G2D` gate. The VPU node's
      `0xd0100000`, 0x100000, claims that range: it narrows first. The factory tree's `ge2d` node
      clocks it by `CLKID_VAPB_MUX`, `CLKID_G2D` and a GE2D gate, and the translator drops it;
      `meson-ge2d` takes one clock (the AXG's `CLKID_VAPB`). Tried on the M20, 6.18.68-1, by
      `kexec_once.py --tree=` with the node and the VPU's range narrowed to 0x5e000: the driver
      probes as `/dev/video3` beside meson-drm, and a 256x256 XRGB copy completes with every output
      byte 0, with VAPB alone and with VAPB and `CLKID_G2D` both enabled (2026-12-16). The AXG's
      driver writes buffer addresses to `GE2D_*_BADDR_CTRL`; the GXL's older block addresses buffers
      by canvas, so it needs a canvas path (`meson-canvas`, the canvas index registers) in the
      driver.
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
- [ ] **MPEG-2 keeps every picture of a long stream on the M20**: of 19080 packets, 4.5 GiB in one
      session at 119 Mbit/s, 59 gave no picture on `0122` and 66 on `0124` (6.18.71, 2026-12-24). On
      `0122` the first skip came after 0.15 GiB, later ones were not kept; on `0124` 8 were skipped
      near 3 GiB, the other 58 missing at the end. The first 726 MiB alone lost none on either. No
      kernel line names it. Next: the last pictures after a drain at 1 GiB and at 4.2, then the
      position the firmware reports for the picture at a skip.

## Appendix: H.264 encode's floor

- On 6.18.68-1, 2026-12-15, `testsrc2` 1080p30: QP 45 3028 kbit/s, 48 3016, 51 2973. The slice QP is
  as asked; `-debug qp` shows 87% of macroblocks 3 below it. `v5_simple_dq_setting` (`0x43210fed`)
  lowers a flat macroblock's QP by up to 3 and raises a busy one's by up to 4; past 48 the raise is
  clamped at 51 and the lowering is not.
- With the lowering off past 48, every macroblock at the QP asked, the stream does not shrink: QP 51
  3077 kbit/s. Not committed.
- `-debug mb_type` on a P picture at QP 51: 5802 I16, 1353 I4, 929 skipped, about 76 inter. A static
  `smptebars` picture is all skipped, 28 kbit/s at QP 30: motion search works, and the intra choice
  on a changing picture is the mode decision's (`HCODEC_IE_WEIGHT`, `ME_WEIGHT`, the `V3_*` skip
  thresholds, vendor defaults).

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
HDMI's `Colorspace` (`linux/tvbian/amlogic` `0006`, `0007`). The GXLX2's own stay its own: the
G12A-class setup (`0001`), HEVC to 4096x2304 (`0018`), the GXLX2 HDMI match and the encoders.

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
- Traced by ftrace on 6.18.68 with `0074`, a 300-picture 1080p High stream, 86 to 88 fps: a
  picture's cycle is 12.7 ms. Yield to `device_run` 0.43 ms, to the codec's `run` through
  `job_start`'s resume 0.4 ms, to `input_queued` 0.4 ms, to the first interrupt 0.25 ms; the
  firmware then takes 8.9 ms from the slice to the picture done, and 0.6 ms to the next yield.
  Scheduling and resume are 1.5 to 2 ms of it, not the 4.5 ms of 7.3.8's 4K trace; with none at all
  the firmware's 8.9 ms against the legacy microcode's 5.9 still leaves about 94 fps.
- Not the clock: VDEC1 decodes at 666 MHz (`fclk_div3`), the vendor's 4K rate, on 6.18.68-1; 500 MHz
  is only its idle reading.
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
records the screen, runs. Read in CoreELEC's `linux-amlogic` `amlogic-4.9-20`,
`drivers/amlogic/media/vin/tvin/vdin`, 2026-12-18:

| What                 | The vendor driver                                                                  |
| -------------------- | ---------------------------------------------------------------------------------- |
| Source, whole screen | `TVIN_PORT_VIU1` before SM1, `TVIN_PORT_VIU1_WB0_VPP` from SM1 (`vdin_drv.c`)      |
| Source, video only   | `TVIN_PORT_VIU1_WB0_VD1`                                                           |
| Mux                  | `VDIN_COM_CTRL0`'s `VDIN_SEL`: 7 for `VIU1_WB0`, 9 for `VIU1_WB1` (`vdin_set_top`) |
| Memory formats       | NV12 or NV21 converted from YUV or RGB input, in the engine (`vdin_ctl.c`)         |

Before G12A the source is picked by a second driver, `viuin`
(`drivers/amlogic/media/vin/tvin/viu/viuin.c`), which the M20's stock kernel loads
(`stock/h96max-m20/dmesg.txt`: `viuin_probe probe ok`). Its `viuin_open` taps the encoder that
drives the screen, so the capture is the whole blended screen at the output's timing:

| Step                           | `viuin_open` on GXBB, GXL, GXM                                         |
| ------------------------------ | ---------------------------------------------------------------------- |
| Which encoder feeds the screen | `VPU_VIU_VENC_MUX_CTRL` (0x271a) bits 1:0: ENCL, ENCI, ENCP, ENCT      |
| VDIN's source                  | the same register's bits 7:4 and 11:8 set to 8, 1, 2 or 4 for that one |
| 2160 lines above 30 a second   | `VPU_VIU2VDIN_HDN_CTRL` (0x2780) = `0x40f00`: halved across            |
| VDIN's input mux               | `VDIN_COM_CTRL0`'s `VDIN_SEL`: left at 0 for this port in this tree    |

Open: `VDIN_SEL` for this port, which an older 4.9 tree or the stock kernel's registers show;
whether a 4K60 screen can be captured unhalved on the GXL (the vendor always halves it, which may be
a limit or a choice). Mainline's `meson_vpp_setup_mux` writes the whole `VPU_VIU_VENC_MUX_CTRL`
(`meson_vpp.c`), clearing VDIN's bits at every mode set: a writeback connector sets them in its own
commit, after the mode.

The draft's reset, 7.3.11 with `wb-1` to `wb-8`, on the M20 (`docs/h96max-m20/worklog.md`,
2026-12-23 and 24):

| Tried                                         | Seen                       |
| --------------------------------------------- | -------------------------- |
| VDIN's writes off (`req_en` 0)                | no reset                   |
| the vendor's `VDIN_MISC_CTRL` MIF bits        | reset                      |
| a 64x1 window                                 | no reset, 20 s of commits  |
| a 64x64 window                                | reset at the first frame   |
| the whole frame, write slave 1 back on port 0 | reset at the first frame   |
| ramoops' console record across it             | ends at the input, no oops |

Read in the vendor's `vdin/` and matching the draft: the VPU `CLKB` gate, `req_en` before the input,
`WORDS_SWAP`, `VDIN_WR_CTRL` bit for bit, `VDIN_WR_CTRL2`, the canvases' size and mode.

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
- The vendor's frame mode (`media_modules-aml` 4.9 `vvp9.c`, `ammvdec_vp9`): its `VIDEO_DEC_VP9_MMU`
  microcode, and per chunk `HEVC_SHIFT_BYTE_COUNT` 0, `HEVC_DECODE_SIZE` the chunk's size plus its
  offset's misalignment, `HEVC_DECODE_COUNT` the slice index. The GXLX2 already runs `g12a_vp9.bin`,
  the M20's own build; whether it is that microcode is the first check.
- Tried on 6.18.68, a debug kernel by `kexec_once.py`: `g12a_vp9.bin` with `VP9_DECODE_MODE`
  `0x80000002` (frame-based), `HEVC_DECODE_SIZE` raised by each packet's parser size and
  `HEVC_ACTION_DONE` written to start: no interrupt at all, header or other, 0 pictures of 3. The
  vendor's frame mode runs inside its multi-instance run (state saved and restored per chunk); a
  register switch alone does not reach it.
- Not padding: the stream fetch reads past the write pointer and keeps what it read, so a header
  written there after is missed; 16 KiB of zeros lost as many.
- 2026-12-17, HEAD (6.18.68, `0078`–`0083`), a 1080p VP9 clip of 120 through `vp9_v4l2m2m`: 2 of 60
  runs give 119. Traced (`trace_printk` at each parser write and header interrupt): a lost run
  misses the one header at a packet's start (packet 85, then 52). At that packet's write both runs
  are alike: the microcode searching (`VP9_DEC_STATUS_REG` 0xff), the HEVC read pointer 304 bytes
  behind the parser's write pointer, in the last packet's padding. The good run interrupts at the
  new header (read pointer at its start plus 0x410); the lost run's read pointer runs to the
  packet's end, no header seen. The search meets the packet while the parser is writing it.
- Holding the fetch during the write (`HEVC_STREAM_CONTROL` bit 3 cleared, `HEVC_STREAM_WR_PTR` held
  at the old end, then set to the new end and bit 3 set again): 3 of 90 runs stop at 5 to 31
  pictures, the read pointer frozen mid-stream. Switching the fetch's pointer source while it
  streams stalls it; that route is out.
- What the fetch holds while VP9 streams (6.18.68, a read at each packet write):
  `HEVC_STREAM_CONTROL` 0x0eb14009 (bit 0 fetch on, bit 3 the parser's write pointer),
  `HEVC_STREAM_FIFO_CTL` 0x2000xxxx: bit 29 alone above the low 16 bits, which move with the fetch's
  fill (0x0808 to 0x4848). No hole size field shows beside bit 29 to widen; a guess at its bits is
  the next probe only with a register description.

## Appendix: VP9's lost last picture at a drain

- 618e, eight-once, a losing run: no "waits for a CAPTURE buffer" for picture 599, and LAST went out
  empty about 1.1 s after the last activity, the length of the drain's EOS-wait timeout
  (`VDEC_INACTIVE_TIMEOUT_MS`, 1000 ms). Whether 599's header came is not logged yet.
- Refuted for eight-once: a header waiting for a CAPTURE buffer at STOP. By reading, `should_stop`
  is set only once every packet is written, after STOP; every wait before the loss resumed and
  delivered, and the provoked short runs (100 packets, the last 16 at once, STOP straight after, the
  client idle 1.5 s or one picture each 150 ms) lost none, 16 to 28 pictures owed at STOP.
- The hole is real for a header still waiting when `should_stop` is set: eight-ins on 618f lost
  second shows at the drain, 4 of 5; with `0105` (618g) 887/887 in 5 of 5. Eight-once's loss never
  waited.
- A lost header would match the mid-play loss above: the next probe says which.
- Probes, not committed: one logs where the EOS wait gives up, with the VIFIFO level; another
  (`@debug`) the decoder's status, stream pointers and the codec's header and park counts as the
  drain ends.

## Appendix: the stuck HEVC core

By reading (2026-12-25), nothing below shown on a box. What is stuck outlives a new session, a
module load and a kexec, and all of those reset the block. On 2026-12-15 each register read alike,
stuck and healthy; only what the firmware read from memory differed. So the likely place is the way
between the block and the memory, which only a reset of the SoC clears.

The vendor's code is `media_modules-aml`, `5.15.196_20260225`: `vdec_power_ctrl.c` and `vdec.c`.

| Suspect                              | Ours                                                               | The vendor's                                                                  | Fits                              |
| ------------------------------------ | ------------------------------------------------------------------ | ----------------------------------------------------------------------------- | --------------------------------- |
| 1. The clock across power switches   | HEVC's runs before power-up and after power-down                   | on after power-up, off before power-down                                      | the hang; perhaps the stuck core  |
| 2. A reset with memory requests open | `vdec_hevc_init()` resets for each HEVC picture, the DMC port open | `hevc_reset_core()` stops the fetch, closes the port, waits, resets, opens it | the stuck core; perhaps the hang  |
| 3. Memory freed under a running core | VP9's stop frees its buffers, then the DMC port is closed          | `vdec_release()` closes the port, waits, then removes the decoder and frees   | wrong data anywhere, a hang later |

- Suspect 1 is what `0083` repaired for VDEC1 alone: the bus hung in four boots of four within 3.5
  minutes, and not in three boots of 50 minutes with the vendor's order.
- `vdec_hevc_quiesce()` waits for the firmware's own DMA, not for the picture's writes.
- All three are in the released 6.18.70 as well, so it can meet the fault too. A clean run of it
  lowers the odds and proves nothing.
- New in 6.18.71: `0124` touches timestamps alone, `0127` VP9's LAST. `0125` moves an allocation.
  `0129` ends a drain's wait early, so a STREAMOFF then meets a core still at work more often, and
  `0122` moves when a packet is taken: both can shift the timing of 2 and 3.
- The stuck boot's kernel log has no "did not become idle" and no "DMC port did not go idle". The
  driver asks the port only at a power-off, never at a reset.
- The saved pstore (`build/tmp/kernel-va/pstore`) shows no cause. `dmesg-ramoops-1`, a hard lockup
  on CPU 1, is older: the same bytes were saved at 10:44. `console-ramoops-0` is a 6.18.71 entered
  by kexec that ends at 7.4 s with no panic and no power-off line. If that is the boot that left the
  network, neither a lockup detector nor the thermal power-off ended it.

Probes, modules for 6.18.71 in `build/tmp/desktop/m20-h264/nb/mod/`, sources in
`build/tmp/desktop/m20-h264/in/<name>/`, made by `hevcprobe.py` beside `in/`:

| Module         | Build ID   | Does                                                                           |
| -------------- | ---------- | ------------------------------------------------------------------------------ |
| `hevcorder.ko` | `ca586764` | suspect 1 alone, the vendor's order                                            |
| `hevcport.ko`  | `ea15f43e` | suspect 2 alone, and a `PROBE:` line every 200 resets: port busy, longest wait |
| `hevcboth.ko`  | `f25748d3` | both                                                                           |

1. The shipping decoder from a boot through U-Boot, the kernel log streamed, until it hangs or gets
   stuck, for a time to compare with. Then each module from a boot of its own, for three times that.
2. `hevcport.ko`'s line first: a port never busy at a reset speaks against suspect 2. ✅ measured
   2026-12-25: busy at 0 of 3,600 resets, the longest wait 54 µs, over size changes, sessions ended
   in mid-play and damaged streams, and the box hung all the same.
3. The stuck core, met again: `hevcboth.ko` loaded onto it. Right again would mean the driver can
   clear it; a warning `HEVC reset left LMEM responses` or `DMC port` names the place.
4. Suspect 3, the weakest, as such writes last microseconds: VP9 sessions killed in mid-play on
   `hevc-guard.ko`, which leaves a pattern in what a stop frees and looks at it once the block is
   off. It prints `PROBE:` lines: each write found, every 20th stop, and the longest wait for the
   port. It does not cover reference pictures in scattered pages. `hevc-guardfix.ko` has the first
   four patches below and the same check.
5. The same decode with the clock at a quarter rate: gone then, it is a matter of load or timing.

The repairs, written as patches, not committed before a probe holds. They apply in this order behind
`0129`, `checkpatch` is clean, and all are in `build/tmp/desktop/m20-h264/k0133/`; `make.py` and
`patches.py` there make the sources and the patches anew. The modules hold a patch and those before
it:

| Patch  | Does as the vendor                                          | Module, in `nb/mod/`                                                            |
| ------ | ----------------------------------------------------------- | ------------------------------------------------------------------------------- |
| `0133` | suspect 1                                                   | `hevcorder.ko`, `ca586764`                                                      |
| `0134` | suspect 2, for HEVC and VP9                                 | `hevc-port.ko`, `6af9f59f`                                                      |
| `0135` | suspect 3                                                   | `hevc-stop.ko`, `5f40e893`                                                      |
| `0136` | suspect 2 on VDEC1, reset at each H.264 job in the same way | none of its own                                                                 |
| `0137` | not the vendor's: a killed client waits for the parser too  | `hevc-all.ko`, `d16afd5d`, all five; `hevc-wait.ko`, `beb0cabf`, this one alone |

`hevcport.ko` and `hevcboth.ko` differ from `0134`: they count, and clear all of
`HEVC_STREAM_CONTROL` where the patch stops the fetch alone.

What `hevcport.ko` showed (2026-12-25): the port idle at each of 3600 resets, and the box hung all
the same, so suspect 2 was not at work there. No warning came from a power-off's wait for the port
either, which leaves suspect 1 the first.

A start whose client is killed, by reading:

- A failed start undoes itself: power, clock, port and memory, each once, under `hw_lock`. The next
  start finds no block half on.
- The CMA lines with `ret: -4` are the signal. Up to 4 MiB the kernel then takes other memory and
  the start goes on; larger CAPTURE buffers fail, and `REQBUFS` returns the error before any start.
- What does break off is the wait for the parser. VP9's frame that stops its search (`0097`, new in
  6.18.71) and HEVC's packet written again are written from the client's own STREAMON. Killed, it
  goes on at once and takes the frame for unwritten: the two lines at 234.39 s. `0137` repairs it.
  The write itself lasts microseconds and the hang came 9 s later, so it is the weaker suspect.
- A stop before the first interrupt skips the wait for a quiet decoder, as there is no interrupt to
  count from. It stops the firmware, waits for its DMA, closes the port and powers off as any other.
- No leak shows in the log's CMA counts: what is taken fits one 4K session each time.

Damaged HEVC before a hang, by the logs and the code (2026-12-25): not the cause, as far as they
show.

- `loop-probe1` hung 56 s and 40 ended sessions after the damaged clips, not right after them: its
  last three "ucode RPM layout" lines, 242.6 to 243.3 s, are the health check's `hevc-switch`, the
  same spacing as at each check before. `loop-ship-rough1` hung after damage, a health check and 0.4
  s of a 4K session. `loop-ship-rough2` went through the same steps twice without a hang. The hang
  of 16:11 had no damaged clip before it.
- What the two share is a health check just before: three short HEVC sessions in 0.7 s.
- None of these 40 damaged decodes is aborted: no abort, no timeout in the log. The firmware reports
  each picture done, and the port is idle at every reset after them.
- Outside the block: HEVC uses no canvas; the parser is reset and pointed anew at each job; the
  workspace has one size, for 4096 pixels of width; the picture map (10 bits) is made with each
  session. The vendor does nothing for a damaged picture that would clear more: it counts its
  blocks, marks it, and resets the block before the next picture as before any. Not covered by
  reading: a 10-bit picture that decodes a part twice may use more pages than the map lists, and an
  entry past them is 0, the RAM's first page.

The test that parts the suspects, `cycles.py` in `build/tmp/desktop/m20-h264/nb/suite/box/`. Each
hundredth cycle goes to the kernel's log. On the shipping decoder neither `empty` nor `hevc` hung in
10,000, nor `vp9` in 1,800, where it was stopped (2026-12-25).

| Run                     | The block                                    | A hang on the shipping decoder says       |
| ----------------------- | -------------------------------------------- | ----------------------------------------- |
| `cycles.py empty 10000` | power, clock, firmware, off: nothing decoded | the power switch alone does it: suspect 1 |
| `cycles.py hevc 10000`  | the same, one header parsed                  | a stop at work is needed                  |
| `cycles.py vp9 10000`   | the same                                     | the same                                  |

No hang in 10,000 of `empty` speaks against suspect 1: the mixed load hung within some hundred
sessions.

The power order of the other blocks, against the vendor's: VDEC1 right since `0083`, for every codec
on it, and the H.264 encoder (HCodec) right. The HEVC encoder (WAVE420L) is right at each start and
stop, but its probe starts the clock with the power off, as the vendor's does, so the first encode
of a boot powers up under a running clock.

After a watchdog reset, by reading:

- `meson_vdec`'s probe maps, takes clocks and interrupts, and touches no register of the block. The
  HEVC encoder's writes only its own clock register in `HHI`. The block is first touched when a
  client starts to decode, so a stuck one should not hang a boot before that.
- The watchdog resets the EE domain, `GXBB_WDT_CTRL_EE_RESET` by U-Boot's driver, where the decoders
  are. Its power switches, `AO_RTI_GEN_PWR_SLEEP0` and `_ISO0`, are in the always-on domain; whether
  they are reset is not known. Next: both read at 0xc81000e8 and 0xc81000ec after a cold boot, a
  reboot and a watchdog reset, before any decode: HEVC is off with bits 7:6 and 11:10 set.
- Left on by a reset, the block is still brought up in the vendor's order by `0133` and `0134`,
  reset whole behind a closed port, but not without power for a moment. If the reading shows it on,
  the probe isolates it and switches it off first.
- The boot of 6.18.70 after the hang of 2026-12-25 left its first 3 s and no network. Every boot
  leaves only its first seconds until its journal is spilled, so they don't show where it ended. A
  boot that hangs once systemd runs is reset after 80 s, and would leave another boot in the
  journal. Without one, a box alive without Wi-Fi is as likely: its MT7668 once came back by a power
  cut alone (the worklog, September). Next time: ping over another network, or the HDMI screen,
  before the power is cut.

## Appendix: the next decoder patches

Five patches on `meson-codecs` behind `0129`, for 6.18 and 7.3 alike, as both have the same decoder.
`checkpatch` is clean. Built on 6.18.71, none run on a box but `0126`'s earlier form. In this order
they give `build/tmp/desktop/m20-h264/nb/mod/next.ko` (`d026144a`).

| Patch  | Repairs                                                      | Where                               | Alone         |
| ------ | ------------------------------------------------------------ | ----------------------------------- | ------------- |
| `0126` | HEVC and VP9 refused in scattered memory                     | `build/tmp/desktop/m20-h264/k0126/` |               |
| `0128` | a scaled picture a quarter high                              | `build/tmp/desktop/m20-h264/k0128/` | `meetfix.ko`  |
| `0130` | HEVC's packet handed back twice; a seek during a size change | `build/tmp/desktop/m20-h264/nb/`    | `seek.ko`     |
| `0131` | VP9's picture lost at a size change                          | `build/tmp/desktop/m20-h264/nb/`    | `vp9size.ko`  |
| `0132` | H.264 stops at a size change                                 | `build/tmp/desktop/m20-h264/nb/`    | `h264size.ko` |

- `0130` stops the decoder on a seek, as while it runs, instead of taking HEVC's packet away alone:
  H.264 and VP9 would keep the old place's packets too.
- By the code, with both queues restarted there the shipping driver takes no packet again. That
  stall alone keeps it from the old, smaller CAPTURE buffers, so `0130` also compares a new size
  with the one they were made for.

The clients: `video.py` with the suite `leave`, `reseek.py` and `leave_rounds.py` in
`build/tmp/desktop/m20-h264/nb/suite/box/`; `pixels.py` and `lasts.py` in
`build/tmp/desktop/m20/vp9why/`; `middrain.py` in `build/tmp/desktop/m20/quit/`; `plays.sh` and
`changes.h264` in `build/tmp/desktop/m20/cfg/`; `holes.py` in `build/tmp/desktop/m20-h264/nb/`.
`make_leave.py` in `build/tmp/desktop/m20-h264/nb/suite/` writes `leave` anew from `tools/validate`.

`leave` is a client that goes away during a drain, in four orders of stopping its queues. It is not
in `tools/validate` yet: step 1 comes first.

`meet.ko` and `meetfix.ko` are older than `0129`: before steps 2 and 3 the patch goes into their
sources, `meet/` and `meetfix/` in `build/tmp/desktop/m20-h264/in/`, and
`build-bundle.sh meet meetfix`, beside `in/`, builds them in the build container (`/m` the
checkout). The others have it.

On the M20, one after the other, a root shell open and the kernel log streamed. A step that fails
stops its patch alone.

| Step | Module    | Run                                                                  | Passes when                                                   |
| ---- | --------- | -------------------------------------------------------------------- | ------------------------------------------------------------- |
| 1    | shipping  | `video.py`'s `leave`                                                 | all but HEVC `1080-size-changed`, which warns; then commit it |
| 2    | `meet`    | `pixels.py 20 vp9-3840x2160.webm`                                    | nearly all wrong: the cause of `0128`                         |
| 3    | `meetfix` | the same                                                             | none wrong                                                    |
| 4    | `next`    | `reseek.py vp9,hevc,h264 40`                                         | 40 of 40 each                                                 |
| 5    | `next`    | `leave`                                                              | all, HEVC too                                                 |
| 6    | `next`    | `middrain.py 40`                                                     | VP9 and H.264 40 of 40; HEVC lost pictures once in 60 before  |
| 7    | `next`    | `plays.sh 20 changes.h264`                                           | 404 of 404 pictures, none wrong, in all 20                    |
| 8    | `next`    | a call in Chromium, 5 times; 3 more on shipping                      | H.264 on the engine to its end                                |
| 9    | `next`    | `holes.py`, `pixels.py 60`                                           | 60 of 60; none wrong                                          |
| 10   | `next`    | `video.py`'s `drain`, `ahead`, `starve`, `announced`; `lasts.py 130` | as on shipping                                                |
| 11   | `next`    | 40 seeks and 1080p60 in Chromium, in VP9, H.264 and HEVC             | right pictures, the shipping rates                            |
| 12   | `next`    | the VA suite                                                         | as on shipping                                                |
| 13   | shipping  | `reseek.py vp9,hevc,h264 10`: it may take the box down               | it shows what a seek there does today                         |

Then a kernel package each for 6.18 and 7.3, with their usual proof.

## Appendix: the debug kernel

`6.18.71-tvb-meson64-kasan`, of `695f2527`, so with `0127` and `0129`: lockdep, atomic sleep and
KASAN. Never booted. Packages: `build/tmp/m20-kernel/tree-debug/build/out/debs`, made by
`build/tmp/m20-kernel/start-debug.sh`. Its decoders with `0130` alone and with all five:
`build/tmp/desktop/m20-h264/nb/mod/kasan/`, `seek.ko` and `next.ko`.

- It has no metapackage. The build makes one that would pull this kernel in on `apt upgrade`; delete
  it after each build.
- Installing it moves the menu's default to it. Point `default` back at the release at once, and
  enter it by `kexec_once.py` alone.
- Its modules take 331 MB on the eMMC, its image 61 MB, and KASAN keeps an eighth of the RAM.
- Nothing timed on it counts.

Runs: `leave_rounds.py hevc 300`, Chromium's order on a seek, expected to name the freed packet on
the shipping decoder and nothing with `next`; then `video.py`'s `drain`, `starve`, `announced` and
`leave`, and the VA suite.

## Appendix: LibreELEC's `amvdec`, measured

Its stateless decoder, tried 2026-12-18/19 on the M20 (`7.3.9-tvb-amvdec`, by kexec from 6.18.68):
`meson64-next`'s series without `meson-codecs`, staging's decoder removed by hand, LibreELEC's
`0140`–`0151`, `0155`, `0229`.

| Check                    | Our `meson-codecs` (stateful)                  | `amvdec` (stateless)                                        |
| ------------------------ | ---------------------------------------------- | ----------------------------------------------------------- |
| Codecs                   | H.264, HEVC, VP9, MPEG-1/2/4, MJPEG            | H.264, HEVC, MPEG-2, VC-1 slices                            |
| `video.py` decode suites | H.264 3840x2160, HEVC 4096x2304, VP9 3840x2160 | every case refused                                          |
| uAPI                     | mainline                                       | `AM21B`/`AM21C`, VC-1, MPEG-4/H.263 stateless: not mainline |

- Our FFmpeg's `v4l2request` fails at
  `Failed to select a CAPTURE format S264 ... Invalid argument (22)`: it takes no `NM12`, so nothing
  decodes.
- Its own uAPI patches `0140`–`0144` are needed for the driver to compile.
- Its only output format is `NM12`.

What a stateless driver of ours would change, by reading (2026-12-25):

- It is no way to 4K60: LibreELEC's loads the same firmware and writes the same linear NV12.
- The client names each picture's references and its output buffer. Faults of the stateful driver's
  own bookkeeping fall away: a missing or a wrong reference (`0117` to `0120`), references lost over
  a drain. A packet written into a job that is ending (`0122`) is not of that kind.
- The firmware still parses headers, so the kernel builds them from the controls.
- Amlogic's own series, "Add Amlogic stateless H.264 video decoder for S4", was at v11 on
  2026-10-12: H.264 progressive alone, NV12 and NV21, its firmware loaded by the secure world, GXL,
  G12B and SM1 named as later work.
