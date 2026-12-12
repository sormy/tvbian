# Rockchip MPP patches

MPP probed the platform from constructors as it loaded: every process linking it read the device
tree, and off Rockchip each logged "can not found match soc name". `0001` starts each platform
service the first time it is asked for, and matches a HAL to the SoC when a codec looks it up, not
when it registers. A process that loads MPP but never calls it probes nothing; callers are
unchanged. `packages/media/rkmpp` applies the patches to MPP 1.1.0, which `ffmpeg` and `ffmpeg9` and
`tvb-va-driver` link in.

| Patch  | Fixes                                                 | Upstream |
| ------ | ----------------------------------------------------- | -------- |
| `0001` | the platform probe and its log line in every process  | not sent |
| `0002` | IEP2 deinterlace dropping fields at a stream's edges  | not sent |
| `0003` | a VP8 stream without a parsable key frame hanging     | not sent |
| `0004` | a VP8 picture the VDPU2 did not decode given unmarked | not sent |

`0002`: IEP2 deinterlace gives two pictures for each interlaced one, but stock MPP lost the first
field, the last picture's two, and the last picture before a format change. The patch deinterlaces
those spatially and drains before the new format.

`0003`: a VP8 key frame damaged past its start code was counted as found, and the frames after it
asked for a 0-byte buffer and waited for it forever; and a stream that ended without a decoded frame
never gave its EOS frame. The key frame now counts once its header parses, and a packet's end of
stream reaches the decoder whatever its parse.

`0004`: the VDPU2's VP8 layer polled a job and read nothing back: a refused job, or one the engine
faulted on, gave its picture out with `errinfo` 0. The picture is now marked when the poll fails or
the job ends without its ready interrupt. A picture past the RK3528's area decodes wrong with the
ready interrupt set, so only the kernel's refusal catches it.
