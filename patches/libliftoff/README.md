# libliftoff — upstream's fixes since 0.5.0

libliftoff maps a compositor's layers to a CRTC's planes by trying allocations as atomic test
commits. Debian's 0.5.0 is its newest release; upstream's branch since adds faster allocation that
stops at the best possible score and tests fewer combinations, the composition layer no longer
counted as needing composition, and leak fixes. The RK3528's VOP2 needs more than libliftoff's 1 ms
budget for its tests (`patches/wlroots` `0003`), so fewer tests matter there. The public header and
exported symbols are those of 0.5.0, soname `libliftoff.so.0`: a drop-in for Debian's.
`packages/desktop/libliftoff` rebuilds Debian's `libliftoff` with them.

| Patches       | Are                                                         | Upstream                 |
| ------------- | ----------------------------------------------------------- | ------------------------ |
| `0001`–`0013` | every commit on upstream's branch since 0.5.0, in its order | merged, not yet released |
| `0014`        | planes with a mutable zpos stack as their layers            | not sent                 |
| `0015`        | a plane under the primary takes a layer under composition   | not sent                 |
| `0016`        | a deadline neither loses the first answer nor keeps a poor  | not sent                 |

`0001`–`0013` are dropped when Debian packages a release that has them.

`0014` writes a plane its layer's rank among the visible layers' zpos values, not the value itself:
wlroots numbers the cursor past every layer it has made, and Allwinner's DE3 takes a zpos of 0 to 2,
so the raw value left the cursor without a plane and every commit failed. A layer that must be
composited holds no rank: a page's buffer the display cannot import pushed the cursor to 3.

`0015`: with fixed zpos, a layer under the composition layer was refused every plane but the
primary, since a layer left composited over it counted against it. What is composited goes onto the
primary, so a plane under the primary, as Amlogic's video plane, takes the layer.

`0016`: the search has 16 ms of wall clock on our desktop. As Chromium started on the H313, one test
commit alone took 23 to 32 ms, and the search ended with the composition on its plane and the cursor
on none. wlroots makes no commit then, and libliftoff kept that answer while the layers stayed
alike, for 7 to 75 frames in a row; a search that is not held up takes 2 to 3 ms. A first answer is
now waited for, up to two tests a plane, and an answer the deadline cut short is searched for again
with the next frame. With a test held up for 40 ms on purpose as a video goes on its plane, the M2
Plus loses 2 frames in place of 10 (10 rounds each, 2026-12-24). libliftoff's own
`dynamic@deadline-exceeded` test holds it.
