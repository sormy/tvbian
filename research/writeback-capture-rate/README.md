# The H313's writeback capture rate, without Sunshine

`wbcopy.c` is a screencopy client that asks labwc for NV12 frames the display's writeback fills, as
Sunshine's NV12 path does. It captures into a new DMA-heap buffer each frame (`fresh`) or into a
pool (`pool:N`), with one or more frames in flight. It reads the stream clip's frame number from
each picture and counts the new, repeated, older and torn ones. Build: `build.sh` in an arm64 Debian
container, with `wlr-screencopy-unstable-v1.xml` from wlroots 0.18.2 beside it. Run on the box as
the desktop's user while mpv plays the `stream.py` clip full screen: `wbcopy pool:4 1616 1080 10 1`.

Measured on the H313, 2026-12-15, 1616x1080 from a 2256x1504 screen at 60 Hz:

| Kernel                         | Mode      | Captures a second | labwc, share of a core |
| ------------------------------ | --------- | ----------------- | ---------------------- |
| 6.18.68-1, released, no `0836` | fresh, 1  | 30.1              | 25 to 31%              |
| 6.18.68-1, released, no `0836` | pool:4, 1 | 30.1              | 19 to 24%              |
| local build with `0836`, kexec | fresh, 1  | 59.9              | 46%                    |
| local build with `0836`, kexec | pool:4, 1 | 59.6              | 33%                    |

- Without `0836` labwc's flips fall from 60 a second to 30 while a capture runs (150 in 5 s against
  300 vblanks): each commit with a writeback takes two refreshes. The released 6.18.68-1 was built
  before `0836` was committed.
- With `0836` every picture read back was a new one, in order, none torn, with one and with two
  captures in flight (reading each one capture later, at 40 a second).
- A pool of buffers saves labwc a quarter to a third of its capture time; it does not change the
  rate.
- wlroots `0010` refuses a second copy while the first's framebuffer waits for its commit, and tests
  the writeback with a test-only commit on every copy.
