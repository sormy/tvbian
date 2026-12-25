# mesa — upstream fixes on Mesa 25.0.7

Debian trixie ships `25.0.7-2+deb13u1`. Each patch applies to it with `git am`. `0000` trims
Debian's packaging to the drivers a box uses. `0001` and `0002` are upstream commits backported, so
the shadow ends when Debian ships the release that carries them. The rest are ours: `0003`, `0004`,
`0006` and `0007` the desktop's video path to a display plane, `0005` and `0008` Lima fixes.

| Patch  | Fixes                                                 | Upstream                 |
| ------ | ----------------------------------------------------- | ------------------------ |
| `0000` | only lima, panfrost, softpipe and virgl, no LLVM      | Debian's packaging, ours |
| `0001` | tiler hierarchy on GPUs with < 8 levels               | in 25.2.0, `548f652d101` |
| `0002` | exported buffers mappable for write                   | in 25.3.0, `4531b8ace44` |
| `0003` | YUV dma-bufs importable through GBM                   | ours, to propose         |
| `0004` | AFBC dma-bufs importable on Lima, for a display plane | ours                     |
| `0005` | no Lima render target overrunning its buffer          | ours, to propose         |
| `0006` | AFBC YUV dma-bufs importable on Panfrost, for a plane | ours                     |
| `0007` | a decoder told of a refused AFBC picture              | TVBian only              |
| `0008` | Lima frames of up to 64 MB of tile lists, not 16      | ours, to propose         |
| `0009` | 10-bit AFBC importable on Lima, for a display plane   | ours                     |

`0000` builds arm64 without LLVM and with only the Mali drivers, `softpipe` as the software
fallback, and `virgl`, which Debian's VA and VDPAU packages need to build and no box loads.
`libgallium` drops from 35 MB to 17.8 MB, and opening the GPU, `gbm_create_device`, from 145 to 60
ms on a `lima` box and from 132 to 52 ms on a `panfrost` box: every program that draws pays it once
per process. Without LLVM, arm64 builds no Vulkan, OpenCL or Nine package.

`0001` is Eric R. Smith's, authorship and message kept, moved to `pan_util.h`, where 25.0 keeps the
function. With too few levels to cover the framebuffer, 25.0 keeps only the coarsest: on a two-level
Mali-G31 at 2256×1504, 1024- and 2048-pixel bins, so every tile walks nearly every primitive and
long frames end at Panfrost's 500 ms job limit, the previous frame left on screen. The commit
spreads the levels: 32 and 2048 pixels on two. `glmark2-es2-drm`, full suite on screen, H313: 42
→ 121.

`0002` is Emma Anholt's, its renderonly, Lima and Panfrost hunks: 25.0 exports a scanout buffer's
dumb object with `O_CLOEXEC` alone, so the dma-buf is read-only and every later export of that GEM
object, `DRM_RDWR` or not, returns the same file. A CPU writing a GBM buffer through its fd got
`EACCES`.

`0003` is ours. GBM's format query answers only for its RGB visuals table, so it reports NV12
unsupported even where the driver imports NV12 dma-bufs, as EGL does. Chromium on Wayland asks it
before importing a VA-API frame for a hardware overlay, so no decoded frame becomes an overlay: the
import is refused, the swap fails and the GPU process restarts. A format without a visual is now
answered from the driver's dma-buf list unless the use includes rendering or the cursor. So is
`gbm_device_get_format_modifier_plane_count()`, by which a client asks whether one layout of such a
format can be imported.

`0004` is ours. A 4K60 picture linear is 12 MB a frame, written by the decoder and read by the
display: more than the RK3528's memory carries beside the desktop, so 4K60 needs AFBC. Chromium
wraps each VA-API frame in a GBM buffer before handing it to Wayland, and Lima refuses an AFBC
modifier, so a decoder's AFBC picture never reaches the plane that reads it. Lima now imports Arm
AFBC, external only and untiled, marked compressed: the Mali-450 cannot decode it, and Mesa refuses
a compressed EGL image as a texture, so a compositor that would draw it gets `GL_INVALID_OPERATION`
instead of compressed bytes on screen.

`0005` is ours. The Mali-450's pixel processor writes whole 16-row tiles, and Lima rounds its own
buffers' rows up to that, but a dma-buf from another allocator holds only the rows asked for. Lima
imports one as a render target, checking its size against those rows, and a clear of a 1280x721 dumb
buffer wrote its last tile row, 73,728 bytes, into the buffer after it in the GPU's address space,
with no fault. A render target whose last tile row ends past its buffer is now refused where its
surface is made; the import stays, as a decoder's picture is only sampled.

`0006` is ours: `0004` for Panfrost. Panfrost on 25.0 has no AFBC mode for a YUV format, so it
refuses the modifier, and the H616's decoder writes VP9 and HEVC 4K60 in AFBC, its linear output
short of 60. A YUV dma-buf whose AFBC modifier the GPU cannot compress is now imported external
only, with no layout, and marked compressed: the display reads it, the GPU never samples it. An NV12
import is sampled as `R8_G8B8_420_UNORM`, which Mesa counts as RGB, and a P010 one a plane at a
time, as `R16` and `R16G16`: what is imported so is any format without an AFBC mode, or a drawn 4K
video is green on the H313.

`0007` is a quirk, TVBian only: Mesa could not take a file in the session's runtime directory as an
interface between two drivers. A video drawn by its client, not shown on a plane, is black in AFBC,
and only Mesa sees the refusal. It writes the process and the picture's dma-buf, by its inode, to
`$XDG_RUNTIME_DIR/tvb-video-drawn`, and the decoder of `tvb-va-driver` in that process whose picture
it is goes on linear. It does nothing without `TVB_VA_RESTARTS`, which `chromium-gles2` sets for
Chromium alone.

`0008` is ours. Lima's tile lists go to a heap the kernel doubles from 32 KB as a frame fills it, up
to the size Mesa asked for. Past 16 MB, between 280 and 300 full-screen quads at 3840x2160, the
kernel ended the job with `gp task error` and the frame was lost; on 6.1 without
`drm-lima-remove-guilty-drm-sched-context-handling`, every later one too. At 64 MB 600 quads draw,
1100 do not. A frame that fitted in 16 MB takes no more memory than before; a context that drew the
600 holds 128 MB in its two heaps, not 32, until it closes.

`0009` is ours: `0004` for 10 bits. The Mali-450 samples no 16-bit plane, so Mesa finds nothing to
use a P010 import for and refuses it, and Chromium's overlay of one takes its GPU process down. One
in Arm AFBC is now imported for scan-out alone, marked compressed as in `0004`, and GBM says so for
scan-out and no other use. EGL goes on leaving P010 out of what the GPU draws.
