# Rockchip MPP patches

MPP probed the platform from constructors as it loaded: every process linking it read the device
tree, and off Rockchip each logged "can not found match soc name". `0001` starts each platform
service the first time it is asked for, and matches a HAL to the SoC when a codec looks it up, not
when it registers. A process that loads MPP but never calls it probes nothing; callers are
unchanged. `packages/media/rkmpp` applies both patches to MPP 1.1.0, which `ffmpeg` and `ffmpeg9`
link in; `va-driver/build.sh` applies `0001` at the commit it pins.

| Patch  | Fixes                                                | Upstream |
| ------ | ---------------------------------------------------- | -------- |
| `0001` | the platform probe and its log line in every process | not sent |
| `0002` | IEP2 deinterlace dropping fields at a stream's edges | not sent |

`0002`: IEP2 deinterlace gives two pictures for each interlaced one, but stock MPP lost the first
field, the last picture's two, and the last picture before a format change. The patch deinterlaces
those spatially and drains before the new format.
