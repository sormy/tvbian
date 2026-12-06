# libva: a primary node its client holds as master

libva authenticates a handle on a DRM primary node with `drmAuthMagic` on that same handle, which
only the master may call. A client that holds the master itself, as Kodi on GBM does where the
display has no render node, gets no VA display: `vaInitialize` fails in `vaGetDriverNames` before
any driver loads. `tvb-va-driver` decodes through its own devices and never uses the DRM handle.
`packages/media/libva` rebuilds Debian's `libva` with the patch.

| Patch  | Does                                                             | Upstream |
| ------ | ---------------------------------------------------------------- | -------- |
| `0001` | goes on when authentication fails, the handle left to the driver | not sent |
