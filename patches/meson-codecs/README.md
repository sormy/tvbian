# meson-codecs — the video decoder and both encoders on the GXLX2 (S905L3)

Patches over `meson-sm1-codecs` at `eb7a444`: its out-of-tree decoder (the mainline staging
meson-vdec with SM1 work) and its two encoders, ported to the S905L3. On TVBian the decoder is
in-tree: `patches/linux/tvbian/amlogic/` `0002` puts meson-sm1-codecs's decoder under
`drivers/staging/media/meson/vdec/`, and the `vdec` patches here apply there. The encoders, `0004`,
`0005`, `0016`, `0019`, `0056` and `0066`, build out of tree from the same pin,
`packages/modules/meson-venc`.

| Patch  | Holds                                                                      |
| ------ | -------------------------------------------------------------------------- |
| `0001` | the decoder runs GXLX2 as G12A-class, minus two G12A settings              |
| `0002` | no `EPOLLERR` before CAPTURE streams                                       |
| `0004` | the H.264 encoder (HCodec) on GXLX2                                        |
| `0005` | the HEVC encoder (WAVE420L) on GXLX2                                       |
| `0006` | MPEG-1/2 canvases mapped once every CAPTURE buffer is queued               |
| `0007` | CAPTURE formats other than NV12M                                           |
| `0008` | helpers to reboot a microcode and end a drain with LAST                    |
| `0009` | MPEG-4 Part 2                                                              |
| `0010` | MJPEG, its pictures marked full range                                      |
| `0011` | `wrap_input`: a codec frames its input before the parser                   |
| `0012` | VC-1, Advanced profile                                                     |
| `0013` | the VIFIFO level read while the VLD is reset                               |
| `0014` | at most 16 CAPTURE buffers above 1080p, for CMA                            |
| `0015` | the drain on `STOP` runs from a worker, not the ioctl                      |
| `0016` | the HEVC encoder logs errors only, unless `print_level` asks               |
| `0017` | HEVC and VP9 CAPTURE scaled by 2 or 4, per stream through COMPOSE          |
| `0018` | HEVC coded up to 4096x2304 on GXLX2                                        |
| `0019` | the H.264 encoder finds its canvas run past held canvases                  |
| `0056` | H.264 Constrained Baseline on the CAVLC microcode                          |
| `0020` | one drain at a time: end of stream against a stop's                        |
| `0021` | the end-of-stream sequence ends with the parser's search pattern           |
| `0022` | the end-of-stream drain waits while the VIFIFO drains                      |
| `0023` | a CAPTURE plane holds the canvas the decoder writes                        |
| `0024` | an offset in a packet's padding belongs to the next packet                 |
| `0025` | HEVC and VP9 CAPTURE as Amlogic FBC, scatter layout, 8 or 10 bits          |
| `0026` | a seek's drained pictures end nothing with LAST                            |
| `0027` | resume on the client's answer to a source change                           |
| `0028` | a canvas for every CAPTURE buffer, kept across a seek                      |
| `0029` | HEVC: an IDR or BLA picture releases every earlier reference               |
| `0030` | H.264 and VP9 past their largest picture refused, H.264 past 8 bits        |
| `0031` | VP9: an interrupt without a parsed header is no error                      |
| `0032` | HEVC: an interrupt before anything is parsed is no error                   |
| `0033` | `V4L2_DEC_CMD_START` clears CAPTURE's last-buffer state                    |
| `0034` | a drain waits for the pictures its end code pushes out                     |
| `0035` | HEVC and VP9 at a width not a multiple of 64                               |
| `0036` | VC-1: a drain pushes out the two held pictures                             |
| `0037` | a buffer sent as an empty LAST is not recycled again                       |
| `0038` | HEVC and VP9 reference compressed pictures on G12A                         |
| `0039` | CAPTURE buffers up to the codec's maximum, as other decoders grant         |
| `0040` | VP9: a key frame keeps its own size                                        |
| `0041` | HEVC: an MMU body for a CAPTURE buffer with none, or a short one           |
| `0042` | a stop gives back every buffer the decoder holds                           |
| `0043` | the DMC port closed before VDEC1 or HEVC powers off                        |
| `0044` | H.264: a drain the decoder cannot finish ends with an empty LAST           |
| `0045` | VDEC1: a pipeline still busy reset before power-off                        |
| `0046` | a picture under the smallest CAPTURE format fits it                        |
| `0047` | a CAPTURE stop drops the buffer returns queued for the firmware            |
| `0048` | a START waits for the drain to stop the queue                              |
| `0049` | a START after a drain restarts the decoder                                 |
| `0050` | a size found while the decoder starts is taken once it has started         |
| `0051` | a START schedules frames queued while a source change was pending          |
| `0052` | an idle decoder drains as a busy one does                                  |
| `0053` | every packet padded against the stream fetch reading ahead                 |
| `0054` | VP9: a picture out once decoded                                            |
| `0055` | VC-1: a skipped picture shows the one before it again                      |
| `0057` | H.264 on the GXLX2's multi-instance microcode, pictures out at once        |
| `0058` | VP9 decodes on after a drain, its references kept                          |
| `0059` | MPEG-1/2: each picture with its own packet; a drain keeps the stream       |
| `0060` | MPEG-4 on the GXLX2's multi-instance microcode, in frame mode              |
| `0061` | GXLX2 MPEG-1/2 to 4096x2800, MPEG-4 to 21760 macroblocks, measured         |
| `0062` | H.264 multi-instance: an MBAFF frame's co-located vectors                  |
| `0063` | the parser keeps a job whose codec still has input to decode               |
| `0064` | OUTPUT buffers hold the parser's padding and start code                    |
| `0065` | a stream past its format's largest picture refused                         |
| `0066` | H.264 encoder CBR, and a stream's rate paid back towards its bitrate       |
| `0067` | VDEC1's DMA drained after a firmware timeout, before its reset             |
| `0068` | H.264 not 8-bit 4:2:0 refused at its SPS, not after a 2 s stall            |
| `0069` | H.264 and HEVC past the format's largest say which side, in coded units    |
| `0070` | MJPEG past 4:2:0 and 4:2:2 or the format's largest refused, saying why     |
| `0071` | HEVC's frame MMU map sized for the format's largest picture at 10 bits     |
| `0072` | MJPEG to 4096x4096, its height past the firmware's 11-bit field given as 0 |
| `0073` | OUTPUT buffers sized for the picture the driver accepts, not the one asked |
| `0074` | MPEG-4 multi: a VOP decoded to nothing concealed, marked damaged           |
| `0075` | MJPEG: a damaged picture's overrun kept out of the next, by padding        |
| `0076` | H.264 encode: the colour range declared in a VUI                           |
| `0077` | HEVC encode: the colour range declared in a VUI                            |
| `0078` | H.264 multi: the padding read after a switch counted, slices kept          |
| `0079` | H.264 multi: a waiting picture resumes on one free CAPTURE buffer          |
| `0080` | H.264 multi: a stall ended at 400 ms without progress, not 2 s             |
| `0081` | MPEG-1/2 multi: a workspace that holds the firmware's macroblock row       |
| `0082` | VDEC1: a timed-out session's teardown drains its pipelines too             |
| `0083` | VDEC1: its clock only while powered, as the vendor's power sequence        |
| `0084` | H.264 multi: any CAPTURE buffer behind any free DPB position               |
| `0085` | single-plane NV12 reports its coded height, where chroma sits              |
| `0086` | GXLX2 H.264 offers single-plane NV12, as G12A and SM1 do                   |
| `0087` | VP9 writes single-plane NV12, its chroma where the format reports it       |
| `0088` | HEVC writes single-plane NV12 the same way                                 |
| `0089` | GXLX2 HEVC and VP9 offer single-plane NV12                                 |
| `0090` | debug: HEVC logs input turned away; its last edit not compiled             |
| `0091` | a compressed CAPTURE buffer carries its body after the header              |
| `0092` | VP9 keeps a hidden frame while it is a reference                           |
| `0093` | VP9 shows an existing frame, a held one or a copy                          |
| `0094` | VP9 refuses an inter frame without its references                          |
| `0096` | VP9 marks pictures after a missed header damaged                           |
| `0097` | VP9 stops its search at the end of the input                               |
| `0098` | VP9 sets the deblock pipeline from the stream's width                      |
| `0099` | VP9 adapts every mode and MV context                                       |
| `0100` | VP9 adapts an intra-only frame as a key frame                              |
| `0101` | VP9 lets held input go on when a buffer comes back                         |
| `0102` | VP9 tries each free CAPTURE buffer once                                    |
| `0103` | VP9 waits for a free CAPTURE buffer                                        |
| `0104` | VP9 waits for one to show a held picture again too                         |
| `0105` | a VP9 drain decodes the header waiting for a CAPTURE buffer                |
| `0106` | HEVC and VP9 references for every CAPTURE buffer, set again when taken     |
| `0107` | a VP9 CAPTURE buffer still referenced keeps its place in the queue         |
| `0109` | VP9 starts streaming with one CAPTURE buffer queued                        |
| `0110` | an HEVC I slice keeps no collocated picture                                |
| `0111` | H.264 multi: a picture that waited for a buffer keeps its marking          |
| `0112` | H.264 multi points a picture's canvas at its buffer when taken             |
| `0113` | H.264 multi: a referenced CAPTURE buffer keeps its place in the queue      |
| `0114` | H.264 multi starts streaming with one CAPTURE buffer queued                |
| `0115` | an HEVC CAPTURE buffer still referenced keeps its place in the queue       |
| `0116` | HEVC starts streaming with one CAPTURE buffer queued                       |
| `0117` | HEVC picture order counts are signed: those below 0 go out                 |
| `0118` | HEVC starts at a CRA picture, its undecodable leading pictures left out    |
| `0119` | an HEVC IDR's leading pictures go out before it                            |
| `0120` | H.264 multi: a missing reference damages one picture, not the session      |
| `0121` | a drained H.264 decoder goes on from its place in the stream               |
| `0122` | HEVC: no packet is written into a job that is ending, and lost             |
| `0123` | VP9 names the profiles it decodes, 8 and 10 bits                           |
| `0124` | pictures keep their own timestamps past 4 GiB of stream                    |
| `0125` | HEVC asks for its workspace at STREAMON, so the client hears a refusal     |
| `0127` | VP9 ends a drain with one LAST, where a late STOP got it two               |
| `0129` | a STREAMOFF ends the drain first: its worker used the state just freed     |
| `0137` | H.264 multi: `job_ready`, called in atomic context, took a mutex           |

| Overlay package     | Module        | Device                |
| ------------------- | ------------- | --------------------- |
| `meson-vdec-gxlx2`  | `meson-vdec`  | `meson-video-decoder` |
| `amvenc-avc-gxlx2`  | `amvenc_avc`  | `meson-venc-h264`     |
| `amvenc-hevc-gxlx2` | `amvenc_hevc` | `meson-venc-hevc`     |

## 0001

Amlogic's `media_modules` place GXLX2 (`0x2a`) after G12B, give it G12A's capability entry, and load
G12A's HEVC and VP9 microcode on it. Mainline calls it GXLX and runs it as GXL: HEVC stops after one
frame, VP9 never starts.

Two G12A settings do not hold:

- no HEVC front clock — the factory clock tree has no `clk_hevcb_mux`;
- `HEVC_SAO_CTRL1[15:14]`, `axi_linealign`, at its reset value: 0 or 2 writes the linear output at
  twice the pitch, and Amlogic's driver never writes the field.

HEVC's multi-instance microcode reports on mailbox 0, so the decoder node names SPI 43 `mbox0`.

## 0002

The parser can take a short stream into its FIFO before the first source change; the m2m core then
reports an empty OUTPUT queue with CAPTURE off as `EPOLLERR`, and GStreamer gives up.

## 0004, 0005

The vendor tree already carries `amvenc_avc` and `hevc_enc` nodes, which make platform devices of
those names; the encoders adopt them, with their interrupts and, for WAVE420L, its register window.
The factory kernel probed the WAVE420L on this chip, so GXLX2 joins its chip list. Below 6.19,
`v4l2_m2m_buf_copy_metadata` still takes its `copy_frame_flags` argument.

The H.264 encoder addresses twelve canvases as one run; `0019` takes the first run free, so a canvas
another driver holds no longer fails its load with `ENODEV`.

## 0008-0010

Maxime Jourdan's 5.3-era `codec_mpeg4` and `codec_mjpeg`. Their microcode latches its canvases at
boot, and this decoder boots it before any CAPTURE buffer exists: start raises a source change, and
resume maps the canvases and boots the microcode again. MJPEG writes three planes whatever
`MDEC_PIC_DC_CTRL` says, so it offers YUV420M only, which `0007` lets GStreamer negotiate.

## 0017

The HEVC core's second write, the uncompressed one CAPTURE gets, can be scaled by 2 or 4 each way
while the references stay full size, compressed. A client asks per stream, the stateful decoder's
way: `VIDIOC_S_SELECTION` with `V4L2_SEL_TGT_COMPOSE` on CAPTURE after the source change, before
CAPTURE buffers exist. The driver keeps the rectangle and takes the smallest ratio whose picture
fits it, worked out again from the stream's own visible size once its headers are parsed; `G_FMT`
reports the scaled size, and `G_SELECTION` the visible picture as `CROP` and `COMPOSE_BOUNDS`.

A client that never asks gets `capture_max_width` and `capture_max_height`, 0 for off: the smallest
ratio that fits both. Sizes round down. HEVC and VP9 only: the other codecs run on cores without the
scaler, at 1080p or less here. On the box, as root:

    echo 1920 > /sys/module/meson_vdec/parameters/capture_max_width
    echo 1080 > /sys/module/meson_vdec/parameters/capture_max_height

`patches/ffmpeg9/` `0011` makes FFmpeg ask: its decoders' `-capture_max_width` and
`-capture_max_height`.

## 0021-0024

A client queues a stream into the 16 MiB VIFIFO long before the decoder gets through it, at the pace
CAPTURE buffers come back. `0022` lets the end-of-stream drain wait while the VIFIFO level falls,
until only the queued sequence is left, and gives up after 1 s without progress; `0021` ends that
sequence with the parser's search pattern, so the write no longer waits out its 200 ms timeout.

`0023` sizes a plane as the canvas the decoder writes, 64-byte lines down 64-aligned rows; a 544x352
or 720x540 picture overran the old size, which rounded width times height to 64 KiB.

The VDEC_1 microcode reports each picture's VIFIFO offset, and the timestamp is the one of the
packet written there; MPEG-4 and VC-1 at times report an offset in the zero padding behind the
previous packet. `0024` records where a packet's payload ends, and an offset past it takes the next
packet's timestamp.

## 0025

The CAPTURE formats `AMF8` and `AMFA` hand the client the decoder's compressed reference itself: the
header of Amlogic FBC's scatter layout, 288 KiB, followed in the same buffer by the body pages it
maps (`0091`), so a picture on the display outlives the decoder session that made it. The display's
video plane reads it as `DRM_FORMAT_YUV420_8BIT` or `_10BIT` with `DRM_FORMAT_MOD_AMLOGIC_FBC`,
scatter, memory saving at 8 bits; nothing else can. A 10-bit stream stays 10-bit, and there is no
second, uncompressed write.

A request for either answers with the stream's bit depth once the headers are parsed, and a queue of
the other depth is not ready for the stream, so the client learns it from the source change.
`bytesperline` is 0: the layout has no pitch. `patches/ffmpeg9/` `0028` asks for it with `-afbc`.

GXLX2 hangs the SoC when its references are written compressed but contiguous, the basic layout: the
watchdog resets the box.

## 0026-0028

A seek streams OUTPUT off and on, and the decoder restarts in between. `0026` keeps the pictures it
completes then from carrying LAST, which made every later DQBUF return EPIPE. `0028` maps a canvas
to every allocated CAPTURE buffer in vb2 order, queued or not, and keeps them across the restart:
the microcode numbers its buffers so, and recycles by that number. `patches/ffmpeg9/` `0029` sends
the stream headers again after the flush, which MPEG-4 and VC-1 carry only in `extradata`.

A client that streams CAPTURE on early raced its own source change: STREAMON resumed the decoder,
the event still queued made the client reallocate, and STREAMOFF of a running decoder powers it off.
With the event unread, `0027` leaves the decoder waiting for the client's answer, STREAMOFF and
STREAMON, or `V4L2_DEC_CMD_START` to keep its buffers.

## 0029

HEVC marks references by POC, and every IDR has POC 0: pictures after an IDR kept every earlier IDR
referenced with it, one CAPTURE buffer each, until a reference set no longer named POC 0. Short GOPs
ran out of buffers and stalled, an end of stream never answered. An IDR or BLA picture now releases
every earlier one.

## 0030

GXL's H.264 decoder reads the width from an 8-bit macroblock count: 4096 wide came out 0 wide, and
CAPTURE planes of size 0 drew videobuf2's `vb2_core_reqbufs` warning on every REQBUFS. Its microcode
decodes 8 bits only, and High 10 came out wrong. H.264 now reads a wrapped width as 256 macroblocks,
as G12A's path does, and refuses past its format's largest picture or an SPS past 8 bits; VP9
refuses past its size; a source change to an empty picture aborts. HEVC refused already.

The session aborts with both queues in error. MPEG-1/2/4, VC-1 and MJPEG take their size from the
client's format, which the driver clamps: the client must see the clamp.

## 0031

The microcode also interrupts with no header parsed, `dec_status` 0, as for its debug messages
through `DEBUG_REG1`. The driver aborted on each: with CMA full of movable pages, the first 4K VP9
decode after a boot failed every packet. Amlogic's driver ignores them; so does this one, clearing
the debug tag.

## 0032

The same interrupt in HEVC, `dec_status` 0 with nothing parsed, aborted a 4K Main10 session at its
start while its CAPTURE buffers migrated into CMA. It is ignored too, the debug tag cleared; any
other unknown status still aborts. 🟡 The status-0 interrupt did not recur in 30 runs since; no
regression.

## 0033

A drain ends with a CAPTURE buffer flagged LAST, and videobuf2 then answers every DQBUF with `EPIPE`
until the queue's last-buffer state is cleared. `V4L2_DEC_CMD_START` resumed the decoder but left it
set, so a client that drained and started again dequeued nothing more. Mainline has the same gap.
The VA-API driver drains on a sync; as a swapped module on 6.18, a drain at the end of an H.264
stream then handed every held picture out. On a built 6.18 kernel the `EPIPE` is gone, but the
stream does not resume: after a drain's end code the microcode's session is over, and pictures fed
after `V4L2_DEC_CMD_START` come out as none, or a few, late.

## 0034

A drain queues the end-of-stream sequence, which pushes the pictures the microcode holds through,
and ends once the decoder has been 50 ms without an interrupt. That quiet counted from the last
interrupt before the drain, so a client quiet for longer had the drain end at once: a 3-picture
1080p MPEG-4 stream, queued whole and stopped a second later, gave 1 or 2 pictures. It now counts
from the sequence; 3 of 3 in each run.

## 0035

The HEVC core writes an uncompressed picture at a 32-byte pitch, while CAPTURE announced 64 and the
core reads its references at 64. A width a multiple of 64 hides it; 642×362, coded 656 wide, landed
at 672 where the client read 704, and every inter picture came out at 8 dB, HEVC and VP9 alike.
CAPTURE now announces the HEVC core's pitch, and at such a width the references stay compressed, as
for 10-bit: the 642×362 HEVC and VP9 clips decode bit-exact.

## 0036

The VC-1 microcode keeps its last two decoded pictures until it parses the next frame, and the
end-of-sequence code a drain queued does not count as one: every stream lost its last two. A drain
now queues two frame start codes, one per held picture. SA10091, SA20021 and `ilaced_twomv` give
every coded picture bit-exact, and none gives one more. A skipped picture still yields none: the
microcode only counts it as a repeat of the picture before.

## 0037

A drain takes a queued CAPTURE buffer for its empty LAST behind the microcode's back, so the
microcode still counts it free; queued again, it was recycled a second time, and the microcode
decoded two pictures into it in a row, overwriting the client's. Such a buffer now skips its next
recycle. MJPEG and MPEG-4 drained and restarted 15 times gave 23 of these double completions, now 1.

## Upstream

Not submitted. `0099` fixes mainline's VP9 backward adaptation, broken by `5e1a33759a57` ("media:
meson/vdec: always init coef_node_start"): sendable. On the M20, libvpx clips coded with frame
parallel decoding off, at three sizes, and seven of YouTube's 360p and 480p streams decode right
with it (2026-12-23); without it every one breaks.
