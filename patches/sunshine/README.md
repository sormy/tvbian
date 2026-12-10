# Sunshine — screen streaming on an OpenGL 2.1 GPU, from wlroots

Sunshine converts the captured screen to the encoder's format on the GPU, in an OpenGL 3 context.
The Mali-450 under lima offers OpenGL 2.1 and GLES 2.0 only, so stock Sunshine fails every encoder
there, software included, at `Couldn't create EGL context` (`0x3009`). `0001` gives it an OpenGL 2.1
path; an OpenGL 3 GPU runs upstream's code unchanged.

The patches follow Sunshine's newest release. Upstream marks nearly every release a prerelease and
deletes old ones, so the newest, prerelease or not, is the base.

| Patch  | Does                                                                   | Upstream |
| ------ | ---------------------------------------------------------------------- | -------- |
| `0001` | an OpenGL 2.1 context when OpenGL 3 is refused, and its path           | not sent |
| `0002` | `max_resolution`: a larger request encoded smaller, keeping its aspect | not sent |
| `0003` | a stream refused, not a crash, where no output is left to capture      | not sent |

On OpenGL 2.1 the function table's OpenGL 3 calls point at extensions lima has: framebuffer objects
as `EXT_framebuffer_object`, each plane drawn through the one colour attachment, a clear as
`glClear`, texture storage as `ARB_texture_storage`. The colour matrix, a uniform block upstream, is
set as plain uniforms; a vertex attribute stands in for `gl_VertexID`; GLSL 1.20 shaders in
`shaders/opengl2` are read. The NV12 planes it draws into are R8 and RG8, which lima renders.

`0002`: a client asks its own screen's size, the same on every host it streams from. An encoder can
take a size it cannot hold the client's rate at: `max_resolution = WIDTHxHEIGHT` in `sunshine.conf`
fits a larger request inside it, keeping its aspect, and the client scales the picture up. The log
says `Encoding <size>, within max_resolution, for the <size> requested`.

`0003`: an output switched off or unplugged after Sunshine started leaves the compositor no
`wl_output`, and a stream starting then crashed Sunshine (SIGSEGV). It now logs
`No monitor to capture` and retries; the next stream after the output returns captures it.
