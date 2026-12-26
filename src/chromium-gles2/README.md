# Chromium on GLES 2, video on Wayland overlays

Debian's arm64 Chromium draws in software on a GLES 2 GPU such as the Mali-450 (`lima`), and puts no
video on a hardware plane. `patch.py` rewrites a copy of the binary in twenty places, rather than
rebuilding Chromium: a build with Debian's profile-guided optimisation takes hours on a large
machine, compute a small distribution cannot spend on each upgrade, and without it the binary loses
that optimisation. Patching keeps Debian's build, its optimisation and its security updates, and
takes seconds on the box.

1. **The GPU probe allows no ES 2.0 fallback**: `gpu/config/gpu_info_collector.cc`'s
   `InitializeGLContext` sets `attribs.allow_es_version_fallback = false`, the one place in Chromium
   that does. Its attributes are loaded from an 8-byte constant; the patch loads them from another
   constant identical but for the fallback's byte.
2. **ANGLE's per-stage sampler limit** (`UniformLinker::flattenUniformsAndCheckCapsForShader` in
   `src/libANGLE/ProgramLinkedResources.cpp`) rejects every Skia program with "VERTEX shader texture
   image units count exceeds MAX_VERTEX_TEXTURE_IMAGE_UNITS(0)", though the vertex shaders sample
   nothing. The patch removes that branch; Mesa still enforces the driver's own limit.
3. **`WaylandOverlayManager::CanHandleCandidate` refuses any candidate with a `clip_rect`**, and web
   content always carries its window's clip, so no video reaches a plane. A code cave refuses the
   candidate only when the clip does not hold its display rect, the clip grown by 0.01 px so that
   float rounding at a fractional scale does not count as clipping.
4. **No AV1 unless the hardware decodes it.** `RenderMediaClient` asks
   `IsDefaultDecoderSupportedVideoType` once the GPU's decoders have declined a type; its codec
   switch now answers false for AV1, so a site serves a codec the hardware decodes. A box whose VA
   driver offers AV1 still gets it.
5. **Overlays with fractional scaling**: `WaylandConnection::ShouldUseOverlayDelegation`, inlined in
   four places, refuses delegation when `wp_fractional_scale_manager_v1` is bound. Without
   fractional scaling Chromium renders at the next integer scale (2 on a 1.5 screen, 78% more
   pixels) and the plane scales it down. The patch drops that condition, so the page renders at the
   output's scale.
6. **Whole pixels**: `CanHandleCandidate`'s last check refuses a display rect off whole pixels, as
   most are at a fractional scale. It now accepts them; the subsurface lands on whole logical
   pixels, within 2/3 of a device pixel.
7. **Rounded corners**: `OverlayCandidateFactory::FromDrawQuadResource` refuses a quad with rounded
   corners where the strategy cannot mask them, so a page's rounded video is composited. It now
   takes it square, as a plane shows it.
8. **Redraws bounded by their damage.** Skia's `GrGLOpsRenderPass::onBindPipeline` bounds each draw
   by the whole render target. A draw Skia has cropped by geometry then runs with the scissor off,
   and a tiling GPU such as the Mali-450 under `lima`, which sizes a job by the scissor, renders
   every tile: a player's 59×28 px clock cost Chromium a 13 to 18 ms job four times a second, and
   the video's flip waited on it. The patch bounds each draw by the pass's content bounds, which
   hold everything the pass draws; Skia's Vulkan backend relies on the same bounds for its render
   area.
9. **A video kept on its overlay through a stuttering start.** Viz's overlay prioritisation drops a
   candidate whose modelled power gain is below 0: outside full screen, under about one new frame in
   three refreshes, scaled by the share of the screen it damages. A video whose play starts unevenly
   falls under it, the GPU composites it, at 20 frames a second for 4K on the Mali-450, and it never
   climbs back: a VP9 4K60 file showed 8 to 43 a second. `OverlayProcessorUsingStrategy`'s
   constructor now leaves `damage_rate_threshold` off; `changing_threshold` still keeps a quad that
   does not change off the planes.
10. **A muted video keeps its audio sink's clock.** `AudioRendererImpl` plays a muted video's audio
    into a null sink, its clock a timer, unless `render_muted_audio_` is set, and nothing outside
    the media pipeline sets it. Timed by that timer, a 60 fps video on a 60 Hz screen shows a frame
    twice and skips the next: on the HK1, VP9 4K60 played muted fell under 59.6 a second in 22 of 80
    plays, unmuted in none of 30. The constructor now starts the flag true, so a muted video renders
    silence to its real sink and keeps the sink's clock: on the HK1, headless, 30 muted plays
    decoded 58.7 to 60.0 a second on 6.1, and 60 on 7.3.9 next2 58.7 to 60.2.
11. **HEVC reaches a stateful V4L2 decoder.** `V4L2StatefulVideoDecoder::Decode` answers HEVC
    `NOTIMPLEMENTED()` with `kUnsupportedCodec`; the branch to it is now a no-op, so HEVC is queued
    in whole frames, as VP8 and VP9 are. Chromium takes this decoder only with
    `PreferV4L2VideoAcceleration`. On the M20, HEVC 1080p60 reached CAPTURE's setup in 10 of 10
    plays, 0 of 10 before (2026-12-18).

    `Initialize` gives every codec but H.264 8 input buffers, not 2: Chromium refills them only as a
    picture comes out, so a stream that reorders by 2 pictures stood still on its first two packets
    once meson-vdec held an IDR picture back like any other (2026-12-24).

12. **A video goes on after a decode error.** `DecoderStream::OnDecodeDone` gives a video up when a
    decode fails after its first frame. The block that did now selects a new decoder from a new
    list. `DecoderStream` saves frames for the next decoder only until a first picture; now it goes
    on holding the last key frame and up to 119 after it, and the new decoder starts with them; its
    own first picture then drops them, so that a frame no decoder takes is offered twice at most.
    Held they are some 10 MB of a 50 Mbit/s video at 60 a second, 25 at its hardest. A seek while a
    decoder is chosen drops them. Before, a frame still being read or a seek at that moment left the
    page without an answer for good: 4 of 6 pages on the 3518D with seeks fired through a layout
    change, none of 12 now; 8 of 30 on the H313 with a looping clip. A decode that fails later than
    that goes on from the next key frame. The VA driver fails a key frame's decode, or one of the
    104 after it, so to change a video between AFBC and linear, where the display has no plane for
    it and the GPU cannot draw it: `chromium-flags` tells it with `TVB_VA_RESTARTS=1` that this
    Chromium goes on. On the 3518D, a 4K60 HEVC video with a key frame every 5 s, kept on its plane
    by a labwc under test, then has new pictures in every second through the change, where it stood
    for up to 4.5 s (6.1.172, 2026-12-23).
13. **A VP9 decoder may start between key frames.** `VP9Decoder::Decode` takes a frame its parser
    refuses as fatal; before the first key frame, one that is none now ends the buffer, as the
    decoder would drop it anyway. It sits in what 12 leaves of the old block.
14. **A video partly out of view stays on its overlay.** Viz cuts a clipped candidate to its visible
    part (`OverlayCandidateFactory::HandleClipAndSubsampling`) for protected video alone; any other
    kept its clip, which `CanHandleCandidate` refuses, so a video scrolled one pixel out of view was
    drawn by the GPU, black where it was in AFBC, which the Mali-450 cannot sample. Every NV12 and
    P010 candidate is now cut.
15. **Nothing redrawn for what an opaque layer hides.** cc skips drawing what lies under an opaque
    layer, yet counts its damage, so a page animating behind its full-screen video redraws the whole
    screen: YouTube fades its ambient light in 15 steps a second, each some 60 ms of the Mali-450.
    `DamageTracker::UpdateDamageTracking` visits layers back to front; it now drops the damage
    gathered so far as it reaches a layer that wholly covers it: opaque by its frames, on its
    target's own effect, upright, not 3D sorted. A copy or a cached pass keeps its damage. Where the
    layer leaves bars, or in a window, the light is seen and redraws as before.
16. **A 10-bit video's frames are reused where the driver gives them in 8 bits.** The VA driver
    answers Chromium's request for P010 with NV12 where the GPU reads no P010.
    `PlatformVideoFramePool::OnFrameReleased` takes a frame back only in the format asked for, so
    none was reused and each stayed allocated: 4 MB a frame at 1080p60, a 2 GB box out of memory in
    seconds. It now also takes a frame whose lines are as long as those the pool was allocated with.
    What notices a stream's new format, in `Initialize`, is untouched.
17. **No pass drawn that nothing reads.** Viz draws a page's helper passes, then the root pass that
    reads them, unless the root has no damage. A video on a plane takes its own damage from the
    root, not from the pass it sits in: that pass was drawn 60 times a second for nobody. The GPU
    driver gathered up to 615 draws in one job, 2.7 s of the Mali-450, and its tile heap overflowed.
    `DirectRenderer::DrawFrame` now skips the helper passes with the root. One that changed is
    marked never drawn, and `ComputeScissorRectForRenderPass` has it drawn whole when it is next
    read. With a copy request, a screenshot's, or a cached pass in the frame, all are drawn as
    before.
18. **A video goes on after its V4L2 decoder gave up.** A driver that aborts a session, for want of
    memory or after a hang, puts both queues in error, and `poll()` answers `POLLERR` alone.
    `V4L2StatefulVideoDecoder` ignores that, so the video stands still for good. It now looks at the
    queues then too. Where a buffer cannot be dequeued it fails the end of stream it waits for, or
    else the oldest packet still waiting, or else the next to come, and 12 selects a new decoder. It
    polls only while a buffer is queued, as `poll()` answers `POLLERR` at once with none.
19. **No picture of its own for a scaled element on whole pixels.** Blink has the layers of an
    element scaled in 2D drawn into a picture of their own first, so that no seam shows where two
    meet: `PropertyTreeManager::UpdateConditionalRenderSurfaceReasons`. YouTube's glow in full
    screen is one canvas fading in over another, 15 steps a second, each a whole picture more, drawn
    under the film as well, since viz leaves out what an opaque layer hides only within one pass.
    Where the element's origin and each layer's edges lie on whole pixels nothing is blended or
    resampled, so the layers now go straight into the page's pass. Else, and with a child blended or
    filtered by itself, the picture stays.
20. **A file's H.264 can start at any key frame.** `FFmpegH264ToAnnexBBitstreamConverter` sends a
    file's parameter sets with its first packet alone, so the decoder 12 selects had none and waited
    for a later key frame. The converter now asks whether the packet is a key frame, in the place of
    its flag for having sent them, and sends them with each, as its H.265 sibling does. On the M2
    Plus a small 4K60 player that goes from AFBC to linear stood for 3.8 s, now not at all (6.1.172,
    2026-12-25).

Each binary patch has its source form in `patches/`, against Chromium's tree at the release
`patch.py` targets: `0001` is patch 3's, the form sent upstream; `0002` is patch 8's, `0003` patch
9's, `0004` patch 11's, `0005` patch 12's, `0006` patch 13's, `0007` patch 14's, `0008` patch 15's,
`0009` patch 16's, `0010` patch 17's, `0011` patch 18's, `0012` patch 19's, `0013` patch 20's; the
last nine were never compiled. Patches 1, 2, 4 to 7 and 10 have none yet.

## Use

`patch.py` needs Python 3.13, `numpy` and `pyelftools`:

```sh
python3 patch.py /usr/lib/chromium/chromium chromium.patched
```

It prints each word it changes and the cave, and copies the binary's mode. A site not found exactly
once ends it with the reason and nothing written. Patching Debian's 300 MB binary takes 13 s on a
Cortex-A53 and at most 1 GB of memory, of which the mapped binary's pages are the kernel's to drop.

`make install` also puts `chromium-flags` in `/etc/chromium.d/chromium-gles2`: it turns on
`WaylandOverlayDelegation`, the video subsurfaces patches 3, 5, 6, 7 and 9 widen. Chromium keeps
only the last `--enable-features` it is given, so the file adds the feature to one already set. It
also turns off the address bar's WebUI popup (`WebUIOmniboxPopup`, `WebUIOmniboxFullPopup`,
`WebUIOmniboxAimPopup`), joining `--disable-features` the same way: the popup's page keeps a
renderer of its own busy beside every page, a core on a 1.3 GHz Cortex-A53, and the native popup
takes its place.

## Tests

```sh
make check                                # black, pyright and the tests, with uv
make test CHROMIUM=/usr/lib/chromium/chromium    # the tests with the system's Python
```

The unit tests round-trip each instruction encoder through its decoder. With `CHROMIUM` set, a whole
binary is patched: every site found, no other word changed, the result executable. Where Python is
an ELF, patching it writes nothing.

## Locating the sites

Each site is found from anchors that survive a rebuild:

| Patch | Anchor                                                                                     |
| ----- | ------------------------------------------------------------------------------------------ |
| 1     | the trace event `gpu_info_collector::InitializeGLContext`; then the load of `00000001…`    |
| 2     | the function formatting `s count exceeds `; its call with `mov w1, #1`; the `b.hi` there   |
| 3, 6  | `s0 = 0.01f` before a tail call, after an `ldrb`/`tbnz` on `x19` to `return false`         |
| 4     | the `base::Location` `IsDecoderSupportedVideoType`; its callee comparing the codec with 10 |
| 5     | the `WaylandOverlayDelegation` feature, by its name's relocation; each `IsEnabled`         |
| 7     | `mov w0, #kFailMaskFilterNotSupported` beside a `b`, and the `b.ne` testing the mask bit   |
| 14    | a call of patch 7's function; the `tbnz`, `cbz` past the clip to `mov w8, #3`              |
| 9     | `mov w8, #0x101; strh w8, [x0, …]` before the tracker's 0.3f, `mov x8, #0x999a; movk …`    |
| 15    | the loop's seven words from a layer's target to its tracker; `OcclusionTracker`'s own test |
| 17    | `DirectRenderer::DrawFrame`'s trace event; its loop's 21 words; its two pixel histograms   |
| 12    | the log `decode error!` of the video stream; the 6-word save of a frame beside `Decode()`  |
| 18    | three logs of `V4L2StatefulVideoDecoder`; in each function its queues' own words           |
| 19    | the store of the surface's reason before its test of ids; the parent frame a node takes    |
| 20    | the converter's tests of the packet, its data and its flag; the load of the packet's size  |
| 16    | the trace event `PlatformVideoFramePool::OnFrameReleased`; its caller's 14-word test       |

Struct offsets (the clip, the display rect) are read from the function's own loads. Patch 3's cave
goes in the longest run of zero words in `.text`, the alignment before V8's embedded blob, once no
branch is found to land in it, and patch 15's after it, which its site is too far from to branch to:
the three zero words between two functions nearer by jump on. The `brk #0; hlt #0` runs that look
like padding elsewhere are the targets of failed `CHECK`s. Patch 17 needs no cave: it takes the
place of two histograms in `DrawFrame`, of the pixels it drew. Nor does 18: it takes that of the log
lines of the failures it handles.

| Debian build               | Result                                               |
| -------------------------- | ---------------------------------------------------- |
| `156.0.8078.159-1~deb13u1` | every site                                           |
| `156.0.8078.129-1~deb13u1` | refused: no padding near patch 15's site             |
| `156.0.8078.114-1~deb13u1` | every site                                           |
| `156.0.8078.108-1~deb13u1` | patches 1–6; 7 not tried                             |
| `156.0.8078.79-1~deb13u1`  | patches 1–6; 7 not tried                             |
| `150.0.7871.100-1~deb12u1` | refused: patch 1's attributes are built on the stack |

For a build whose shapes differ, `xref.py BINARY STRING` lists the code taking a string's address
and `callers.py BINARY ADDRESS` the calls to a function.
