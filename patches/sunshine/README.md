# Sunshine — screen streaming on an OpenGL 2.1 GPU, from wlroots

Sunshine converts the captured screen to the encoder's format on the GPU, in an OpenGL 3 context.
The Mali-450 under lima offers OpenGL 2.1 and GLES 2.0 only, so stock Sunshine fails every encoder
there, software included, at `Couldn't create EGL context` (`0x3009`). `0001` gives it an OpenGL 2.1
path; an OpenGL 3 GPU runs upstream's code unchanged.

The patches follow Sunshine's newest release. Upstream marks nearly every release a prerelease and
deletes old ones, so the newest, prerelease or not, is the base. `packages/desktop/sunshine` builds
it so. Its build links LizardByte's own static FFmpeg, which the release pins and its configure step
downloads.

| Patch  | Does                                                               | Upstream |
| ------ | ------------------------------------------------------------------ | -------- |
| `0001` | an OpenGL 2.1 context when OpenGL 3 is refused, and its path       | not sent |
| `0003` | a stream refused, not a crash, where no output is left to capture  | not sent |
| `0004` | an NV12 capture from the display's writeback, encoded in place     | not sent |
| `0005` | Linux tray icons by name, from the icon theme                      | not sent |
| `0006` | the next writeback frame asked for while this one is written       | not sent |
| `0007` | a 2D texture attached on OpenGL 3.0 and 3.1                        | not sent |
| `0008` | no flush of an encoder whose encode failed                         | not sent |
| `0009` | a screencopy's capture buffers kept and copied into again          | not sent |
| `0010` | the writeback's NV12 buffers kept, reused past the encoder's reads | not sent |
| `0011` | the default sink left to PipeWire after a stream                   | not sent |

On OpenGL 2.1 the function table's OpenGL 3 calls point at extensions lima has: framebuffer objects
as `EXT_framebuffer_object`, each plane drawn through the one colour attachment, a clear as
`glClear`, texture storage as `ARB_texture_storage`. The colour matrix, a uniform block upstream, is
set as plain uniforms; a vertex attribute stands in for `gl_VertexID`; GLSL 1.20 shaders in
`shaders/opengl2` are read. The NV12 planes it draws into are R8 and RG8, which lima renders.

`0003`: an output switched off or unplugged after Sunshine started leaves the compositor no
`wl_output`, and a stream starting then crashed Sunshine (SIGSEGV). It now logs
`No monitor to capture` and retries; the next stream after the output returns captures it.

`0004`: where the compositor offers the output in NV12, which only its display's writeback fills,
the VA-API capture takes NV12 into memory from `/dev/dma_heap/system`, rows packed, and the encoder
imports each capture as a surface and encodes it where it lies: no GPU copy or conversion. The
stream is the screen fitted into the size the client asked for, its shape kept and never larger, its
width a multiple of 16. A writeback may scale to some sizes only: one frame is captured at that
size, then at half the screen fitted, then at the screen's own, and the first filled is the
stream's. Where none is, the RGB capture and its scaling serve as before. Each buffer holds whole
16-row macroblocks past its last row, as an encoder may read them: one short of the encoder's own
buffer is copied on the CPU each frame instead. The stream is labelled with the writeback's colour,
not the client's: BT.601 up to 576 lines and BT.709 above, full range where the writeback connector
offers `Broadcast RGB` (the compositor sets `Full`), limited where it does not. The log says
`Capturing NV12 at <size> through the display's writeback`.

`0006`: a writeback capture is answered at the commit that carries it, its pixels a refresh or two
later. The capture thread asks for the next frame at once and sends its copy, so it takes the next
commit, and hands out the capture before, written by the next answer, so the encoder gets every
refresh's frame without waiting.

`0007`: the EGL context asked for is OpenGL 3, and panfrost on a Mali-G31 gives 3.1, where
`glFramebufferTexture` (core from 3.2) is null: Sunshine crashed trying VA-API. Where it is missing,
each plane's 2D texture is attached with `glFramebufferTexture2D`.

`0008`: an encode that fails ends its session, and Sunshine starts a new one, but the old session's
encoder was flushed first, where FFmpeg's VA-API encoder asserts on the failed picture it still
holds: Sunshine aborted after a cedrus timeout. A session whose encode failed is no longer flushed.

`0005`: Linux took the colour logo for its tray, which stood apart from a panel's own icons in
either scheme. It now names its icons, `sunshine-tray` and its `-playing`, `-pausing` and `-locked`
states, which the panel resolves in its icon theme, and installs them into `hicolor` in the white
macOS tray artwork. Notifications keep the colour logo. Our package adds copies to both WhiteSur
themes in their status colours, the badges' outlines in the bar's background, so the icon follows
the scheme.

`0009`: a screencopy capture allocated a GBM buffer for every frame and freed it once the frame was
read. Under lima a 2256x1504 XB24 buffer took 73 ms to create and 32 ms to free, holding the M20's
stream to 8 or 9 frames a second. The buffers are now kept with their `wl_buffer`; a frame holds a
lease on its buffer, and the compositor copies into one no frame still reads, never the two handed
out last, which the encoder may convert again.

`0011`: a stream's end set the sink before it as the default again, which PipeWire saves as the
user's choice: a box streamed with no screen stayed silent on one plugged in later. On PipeWire
nothing is set back after one of Sunshine's own null sinks: once it is unloaded, WirePlumber returns
to the user's last choice, or the best output. The null sink stays the saved choice, so a stream
that keeps the host's audio on unloads the null sinks as it starts, or they would take it. A sink
from the configuration is still set back, as is any on real PulseAudio.
