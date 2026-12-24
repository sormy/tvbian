# libdrm: a plane's formats past the 32nd

A display plane lists, for each layout, which of its formats it takes in it, as a mask of 64 bits.
libdrm's iterator over that list, `drmModeFormatModifierBlobIterNext()`, shifts a 32-bit one: on a
plane of more than 32 formats it tells a format the layouts of the one 32 before. The H616's video
plane has 45, and 10-bit video in AFBC was missing from the list our labwc read, so mpv was never
offered it. `packages/display/libdrm` rebuilds Debian's `libdrm` with the patch.

| Patch  | Does                                               | Upstream             |
| ------ | -------------------------------------------------- | -------------------- |
| `0001` | all 64 formats of a layout's mask are read rightly | not sent, to be sent |

Every other file of the eleven packages is as in Debian's `2.4.124-2`, compared 2026-12-24.
`display.py`'s `plane_layouts` reads each plane's list by libdrm and compares it with the kernel's:
on the H313's plane 33, Debian's read 23 of the 68 pairs of format and layout wrong, ours none
(2026-12-24).
