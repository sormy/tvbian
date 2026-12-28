# validate — a running box against the bring-up criteria

One script a component, each run from the host or on the box as its header says;
`docs/bring-up/regression.md` runs them after a change. What a script cannot check, a hand, a
screen, a speaker or a cable, is the list in the same doc.

| Script          | Checks                                                                      |
| --------------- | --------------------------------------------------------------------------- |
| `regression.py` | deploy the suite to the boxes, collect their results, write the PR report   |
| `onbox.py`      | on the box, alone: each kernel, each step of the profile, across reboots    |
| `box.py`        | on the box, a sub-suite a bring-up phase: system to soak                    |
| `reboots.sh`    | warm reboots from the host, each proven by its `boot_id`                    |
| `kexec_once.py` | on the box: a test kernel entered by kexec, the menu untouched              |
| `boot_once.py`  | on the box, no kexec: a test kernel boots once, the menu back in its initrd |
| `video.py`      | the hardware video matrix: decode, scale, encode                            |
| `display.py`    | the display: planes, composition, pacing, colour stages, HDMI, composite    |
| `probe.py`      | each datasheet option, by the kernel's interfaces: works or not, no verdict |
| `gpu.py`        | GLES conformance: dEQP against Mesa CI's expectations, from the host        |
| `layouts.py`    | on the box, by `gpu.py`: the layouts a GPU says it imports, imported        |
| `screen.py`     | the GPU's frames at 1080p and 4K, by writeback, against llvmpipe's          |
| `tiles.py`      | no render target whose last 16-row tile runs into the buffer after it       |
| `va_driver.py`  | the VA driver's suite on a box: every clip, both clients, its speed         |
| `desktop.py`    | a session on a box: its defaults, the one a user runs, a video's picture    |
| `browser.py`    | each browser on a box: synthetic clips, frames presented, decoded where     |
| `youtube.py`    | Chromium on YouTube in the desktop: Big Buck Bunny 4K60, flips and drops    |
| `stream.py`     | Moonlight on the host streaming the box's desktop; its frames' order        |

## Build the box tools

The box needs TVBian's `ffmpeg`, Debian's patched: `./build.sh package packages/media/ffmpeg` on the
host, then on the box `apt install` its `ffmpeg` and runtime libraries. `gpu.py` installs `deqp`,
Mesa CI's GLES conformance tests, itself, once `./build.sh package packages/tools/deqp` has built
it.

## video.py

Every codec the box's video engine offers, at every size of a fixed ladder, decoded in hardware and
compared with FFmpeg's software decoder; the decoder's own downscaling; AFBC frames at 1080 lines
and 4K, decoded clean in the decoder's AFBC format; the deinterlacer's frame per field against
`bwdif`'s; each hardware encoder, decoded back. The same run is the hardware video tables, a board's
measured matrix, and the regression check after a kernel or FFmpeg change.

The MPP H.264 interlaced decode check compares each output’s preserved luma field against the
software decoder’s fields in playback order.

### Run

Each run uses a private directory under the box's `/var/tmp` and removes it on exit.

All from the host, in the repo checkout. The clips, 3 frames each, come from the host's FFmpeg, and
the JPEG samplings it cannot write from libjpeg's `cjpeg` (`libjpeg-turbo`), which has the software
encoders the boxes' builds lack; the video call's stream is the exception, 101 segments of 4 frames
each, made on the host too because a box's static FFmpeg has no libx264.
`build/validate/video/clips/manifest.json` records its version, each clip's hash and its software
decode's per-frame checksums: the reference a hardware decode must match, checked again with the
box's own software decoder before a mismatch counts.

```sh
python3 tools/validate/video.py clips
python3 tools/validate/video.py run --box root@<box> --engine sunxi
python3 tools/validate/video.py report build/validate/video/<box>-<kernel>.json
python3 tools/validate/video.py matrix build/validate/video/<box>-<kernel>.json
python3 tools/validate/video.py compare <before>.json <after>.json
```

`--engine` is `sunxi` (Cedrus through `v4l2request`), `rkmpp` (Rockchip's MPP, the vendor kernel),
`rkvdec` (Rockchip's `rkvdec` and Hantro through `v4l2request`, the mainline kernel) or `meson`
(`meson_vdec` through `v4l2m2m`); `--ffmpeg` the FFmpeg to run, `ffmpeg` by default, one without the
engine's hwaccel stopping the run. `vaapi` runs the same matrix through the box's `tvb-va-driver`,
`--suite decode,encode`: the package installed, and `vainfo` among its clients. `--only` takes a
regex over `<codec>-<size>`, `--suite` any of
`decode,scale,conceal,failure,encode,input,profile,rate,afbc,deinterlace,refusal,convert,drain,lockstep,starve,ahead,announced,switch,resize,beside,fields,readback,hdr,range,listed`:
`listed` reads which hardware codecs FFmpeg lists: only the engine's own, and every encoder it has;
`input` codes the test picture from each source layout FFmpeg hands a V4L2 encoder, against that
picture through the same layout; `profile` encodes H.264 as Constrained Baseline, Main and High,
each read back in the profile asked, a lower one a decoder of it plays not offered; `rate` asks an
H.264 encoder for 2 Mbit/s in each rate control mode it names, CBR's average within 10%; `conceal`
decodes each codec's 1080p clip with a span zeroed mid-stream, frames out against the software
decoder's; `refusal` sends what a driver must refuse, a header that hangs the engine or an encode
past its limits, and `convert` puts a frame through each mem2mem converter, a 1:1 copy exact and a
scale near FFmpeg's. `drain` stops and restarts a stateful decoder 15 times over 10 frames of each
codec it takes, CAPTURE set up before the first frame and after it: every frame out once, a LAST
each stop; `-mid-group` stops H.264 every 3 frames and plays on, every picture the software
decoder's. `lockstep` sends a frame and waits for its picture before the next, as GStreamer's VA
decoders do, on streams that reorder nothing, each picture with its frame's timestamp; for H.264 and
HEVC, `-apart` sends the parameter sets in a packet of their own first and `-bare` drops the AUD and
SEI, as a VA-API client does; `-synced` sets CAPTURE up first and drains after each frame. `starve`
keeps an H.264 decoder's pictures until it stands still, so each next one waits for a CAPTURE
buffer: every picture the software decoder's. `ahead` keeps every picture and counts how many the
decoder makes: VP9 leaves three CAPTURE buffers empty. `announced` sets CAPTURE up only at the
decoder's size event, as our VA driver does; `-refilled` streams it before a buffer is queued and
sends more only once a picture came out, as Chromium. `switch` decodes an H.264 stream whose SPS
turns MBAFF mid-way: each picture the software decoder's, or the stream refused at the switch, none
damaged. `resize` decodes the video call's stream, a key picture at each of 100 changes of size and
one more to 1080: every picture the software decoder's, at the size the stream shows, not the coded
one. `--skip` takes a regex over `<suite>:<codec>-<size>` for the cases known to hang a box its
watchdog does not reset: recorded as skipped, never run, so the pass finishes.

`report` gives the largest passing size per codec, its frame rate, the largest that runs at 24 fps,
and what failed past it; `matrix` the whole grid, the table a board's `board.md` publishes with its
kernel and date; `compare` lists every case that got worse and exits 1 if any did.

### What passes

- **Planes:** every plane listed; a YUV video plane and an interface plane that can sit above it.
- **Compose:** the interface, opaque over the top half and transparent below, over a scaled video
  plane, by writeback.
- **Blend:** the interface at half alpha over the video plane, by writeback: premultiplied colours
  in Pre-multiplied and straight ones in Coverage blend source-over, None shows them opaque; a plane
  without the property blends as Pre-multiplied, as KMS assumes.
- **Planes at once:** every plane in its own cell at its own zpos, the YUV ones scaled, then a YUV
  plane over another, by writeback.
- **Writeback formats:** each format a capture can be read back in: listed, the quadrant pattern
  right at each quadrant's centre and outer corner, full size or half where the engine scales;
  unlisted, refused; listed with no reader here, a failure.
- **Writeback scale:** at the mode, captures from 3/4 to 1/8, one axis or both, in an RGB format and
  NV12: right where the engine takes the size, recorded where it refuses it; twice the mode refused.
- **Writeback ladder:** each ladder mode the driver offers, captured in every listed format, full
  size or half: right, or refused; never taken and left unwritten.
- **LUT:** malformed blobs refused; tables applied while active and held over 60 flips; HDR10 to
  SDR, HLG to SDR, SDR to PQ and HLG to PQ on 64 YUV patches, within two 8-bit codes of the same
  table on the host. It checks that the hardware applies a table, not how good the table is.
- **HDMI after composite:** a writeback mode that captured before the composite check still accepts
  capture after the switch back to HDMI.
- **SDR to HDR:** a short `HDR_EXT_DATA` refused; seven colours to PQ and HLG within two codes of
  BT.2408 (gamma 2.2, BT.709 to BT.2020, white at 203 nits).
- **Color pipelines:** a plane's SDR to PQ and to HLG against BT.2408, within two codes; the bottom
  plane's PQ to SDR, greys and colours against PQ decoded to a 100-nit white and gamma 2.2, within
  two codes, and a half-transparent plane over it source-over; a bottom plane with no pipeline
  beneath planes mapped to PQ, unchanged; each refusal the driver owes, partly bypassed, out of
  range or on the wrong plane.
- **Scope:** which planes each stage maps: the interface left alone, or the whole output, recorded.
- **Pacing:** 60 s of player-paced nonblocking commits, an idle plane in each: none refused.
- **HDMI:** SDR, PQ and HLG at each `max bpc` the connector allows: the DRM InfoFrame with HDR only,
  its EOTF as asked, BT.2020 colorimetry where the connector has `Colorspace`. On a synthetic screen
  the output is cycled after each change, since Rockchip sets InfoFrames only as it comes up.
- **HDR10+:** malformed payloads refused; payloads switched in place, none giving the slot back to
  HDMI's VSIF; kept across a mode set.
- **Underruns:** the count holds still over a static picture for 3 s.
- **Rating:** each mode the driver keeps, from 8K60 to 720p60 at 24 to 120 Hz, 10 s at a player's
  pace with the video at the mode's size: sustained with every flip on time, no underrun and no new
  kernel warning. Underruns count from sun4i's counter or Rockchip's `POST_BUF_EMPTY`; elsewhere
  they are marked unmeasured. The verdicts: `RATING display: largest 4K60, fastest 1080p120`.
- **Sinks:** each synthetic screen gets HDR for every EOTF it lists; what the box sends for the rest
  is recorded (Rockchip nothing, mainline everything), as are the mappings left to the GPU.

## probe.py

On the box, as root: `python3 probe.py`, or `--area` any of `system,video,display,audio,network`.
One line an option: `PROBE <area>: <option>: works|does not work (<what showed it>)`. An option is
asked of the kernel's own interfaces: V4L2 formats and selections, MPP's device list, DRM properties
and test-only commits against a synthetic 4K screen, the rates each PCM takes, `/proc/crypto`,
`ethtool`, the buses in sysfs. It never fails: a line not working may be the board's hardware, and
the reader judges it against the SoC's datasheet and the board's `board.md`. The regression report
lists every line under each kernel.

## pcm-rewind.c

On the box, with `gcc` and `libasound2-dev`, stop the player and compile the copied source:

```sh
gcc -O2 -Wall -Wextra /tmp/pcm-rewind.c -lasound -lm -o /tmp/pcm-rewind
```

Use the HDMI card and device from `aplay -l`:

```sh
timeout 5 /tmp/pcm-rewind hw:1,0 S16_LE
timeout 5 /tmp/pcm-rewind hw:1,0 S32_LE
```

Each run plays a synthetic tone, reports rewindable, requested and returned frames, refills without
recovery, then tests drop, prepare and restart. Two periods stay queued during rewind to avoid an
intentional underrun. A fixed PCM returns `rewind=requested`, greater than zero; require
`state=RUNNING`, `restart=ok xruns=0` and exit 0. Any ALSA error fails without recovery. Restart the
player after the runs.
