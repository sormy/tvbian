# linux/allwinner — mainline kernel patches for Allwinner boards

Applied through `packages/kernel/sunxi64` (6.18) and `packages/kernel/sunxi64-next` (newest stable,
7.3), each listing its patches one by one; each leaves on the bump that brings it from upstream. The
top level is the current kernel's series, 6.18's; `next/` holds what only `-next` does: patches
written for its API, and rewrites of top-level ones it takes in their place (`0103`, `0246`, `0257`,
`0263`, `0265`, `0276`, `0281`, `0282`, `0289`, `0712`, `0721`, for 7.3).

A row naming Armbian's or LibreELEC's patch points at `../../armbian/allwinner/` or
`../../libreelec/allwinner/`, where it lives; the rest are ours, here.

| Patch                                                           | Holds                                                                               |
| --------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `0034`                                                          | 7.2.12's display drivers                                                            |
| `0036`                                                          | 7.2's display drivers on 6.18's API                                                 |
| `0037`                                                          | 7.2's IEC958 subframe definitions                                                   |
| `0038`                                                          | the H616 audio hub on 6.18's ASoC API                                               |
| `0001`–`0033`                                                   | LibreELEC's: MMC, clocks, SCPI, wake, Bluetooth                                     |
| `0100`–`0903`                                                   | LibreELEC's: HDMI, display, video, audio, AC200                                     |
| `0039`, `0041`                                                  | 6.18: upstream's H616 SRAM bindings, as in 7.3; and `next/0043`, the sample delay's |
| `0040`                                                          | `hci_h4`: an AIC8800 without eFuse, the tree's address                              |
| `0042`                                                          | `sunxi_wdt`: timeouts past its 16 s                                                 |
| `0043`                                                          | `sunxi-mmc`: the vendor's output phase in DDR                                       |
| `0045`                                                          | Cedrus: the H616 on the H6 variant                                                  |
| `0046`                                                          | upstream's H616 SRAM regions, several per device                                    |
| `0047`                                                          | `sun50i-iommu`: a master's port reset, exported                                     |
| `0048`                                                          | Cedrus: reset its IOMMU port after a timeout                                        |
| `0049`–`0050`                                                   | the H96 Max H313's remote keymap, `rc-h96max-h313`                                  |
| `0051`                                                          | `musb` sunxi: unbinds without a NULL dereference                                    |
| `0052`–`0063`                                                   | Cedrus: VP9, P010 10-bit, AFBC out on the H616                                      |
| `0064`–`0065`                                                   | VC-1: parsed-slice uAPI and Cedrus decoding                                         |
| `0066`                                                          | Cedrus: AFBC out for HEVC                                                           |
| `0067`                                                          | the DI300 deinterlacer                                                              |
| `0068`                                                          | `0067` on 6.18's `v4l2_m2m_buf_copy_metadata()`                                     |
| `0069`–`0074`                                                   | Cedrus: Bootlin's H.264 encoder, for the V3s                                        |
| `0075`–`0088`                                                   | Cedrus encode, P010; IR wake, the remote                                            |
| `0089`                                                          | `sun4i_tv`: the H616 TV encoder                                                     |
| `0090`                                                          | `tve0` kept on its assigned parent                                                  |
| `0091`                                                          | mixer: the H616 display engine at 696 MHz                                           |
| `0092`                                                          | `sunxi_wdt`: armed through system sleep, pinged                                     |
| `0093`                                                          | `sun50i-iommu`: page sizes to 1 MiB advertised                                      |
| `0094`                                                          | Cedrus: CAPTURE scaled by 2 or 4 via COMPOSE                                        |
| `0095`                                                          | bridge connector: a mode set on HDR change                                          |
| `0096`                                                          | planes: AFBC past the scaler alone refused                                          |
| `0097`                                                          | Cedrus: 10-bit H.265 scaled as P010                                                 |
| `0098`                                                          | TCON-TOP: the H616's TV1 gate at bit 21                                             |
| `0099`                                                          | VI scaler: edge-directed only to enlarge                                            |
| `0107`                                                          | `sunxi-mmc`: the H616's UHS modes, the sample phase tuned                           |
| `0108`                                                          | `sunxi-mmc`: a stop left unanswered resets the controller                           |
| `0276`                                                          | DE33: the CDC 3D LUT on the VI planes                                               |
| `0277`                                                          | TCON: FIFO underflows counted in debugfs                                            |
| `0278`                                                          | DE33: 10-bit RGB and YCbCr 4:2:2 out                                                |
| `0279`                                                          | UI layers: no scaling past the line buffer                                          |
| `0280`                                                          | dw-hdmi: an HDR10+ VSIF, sent in place                                              |
| `0281`                                                          | CRTC: `HDR10PLUS_VSIF`, no mode set to change it                                    |
| `0282`                                                          | ccu: MP clocks round to the closest rate                                            |
| `0283`                                                          | H616: video clocks round to the closest rate                                        |
| `0284`                                                          | no early flip event on a TCON CRTC                                                  |
| `0285`                                                          | H616: TV TCON rates reachable by HDMI                                               |
| `0287`                                                          | dw-hdmi: 4:2:2 on the PHY's 8-bit setting                                           |
| `0288`                                                          | H616 PHY: PLL settings bounded by TMDS rate                                         |
| `0289`                                                          | dw-hdmi: HDR in 10 bits, RGB or 4:2:2                                               |
| `0290`                                                          | dw-hdmi: HDMI or DVI from the connector, its override                               |
| `0291`                                                          | dw-hdmi: HDR10+ at a mode with no HDMI VIC                                          |
| `0292`–`0293`                                                   | the X98H's remote keymap, `rc-x98h`                                                 |
| `0294`                                                          | DE33: the last UI channel of three or more, the cursor plane                        |
| `0295`                                                          | sun8i planes: the pixel blend mode, premultiplied by default as KMS assumes         |
| `0296`                                                          | sun4i crtc: a writeback connector joining or leaving needs no modeset               |
| `0297`                                                          | sun4i crtc: a self-timed CRTC's unfetched queue written at its disable              |
| `0298`                                                          | sun4i crtc: no vblanks on a self-timed CRTC, so no 1 s vblank waits                 |
| `0299`                                                          | dw-hdmi: the color format property, RGB, 4:2:2 and 4:2:0; 7.3 only                  |
| `0310`                                                          | `sun8i-ce`: AES CTR on the H616                                                     |
| `0311`                                                          | `sun8i-ce`: single DES, DES and TDES CTR on the H616                                |
| `0312`                                                          | `sun8i-ce`: AES XTS on the H616, as the vendor's RAES                               |
| `0313`                                                          | `sun8i-ce`: AES CTS on the H616, Linux's CS3                                        |
| `0314`                                                          | `sun8i-ce`: HMAC-SHA1 and HMAC-SHA256 on the H616                                   |
| `0315`                                                          | `sun8i-ce`: AES, DES and TDES CBC-MAC on the H616                                   |
| `0316`                                                          | `ccm`: `cbcmac` instantiated for the ahash core's fallback                          |
| `0317`                                                          | `sun8i-ce`: RSA on the H616, 512 to 4096 bits; `next/0317` for 7.3                  |
| `0318`                                                          | `sun8i-ce`: ECDH on P-192, P-256 and P-384; `next/0318` for 7.3                     |
| `0319`                                                          | `sun8i-ce`: ECDSA verification, P-192 to P-521; `next/0319` for 7.3                 |
| `0320`                                                          | `sun8i-ce`: the engine reset after a task that fails or times out                   |
| `0800`–`0804`                                                   | Cedrus: VP8 to 4096 wide, JPEG both ways                                            |
| `0805`–`0806`                                                   | Cedrus: MPEG-4 Part 2 and H.263 decode                                              |
| `0807`                                                          | Cedrus: a coded format sized by its own engine                                      |
| `0808`                                                          | Cedrus: HEVC and VP9's largest picture, measured                                    |
| `0809`                                                          | Cedrus: a missing HEVC reference skipped quietly                                    |
| `0810`                                                          | Cedrus: scaled H.264 referenced from tiles                                          |
| `0811`                                                          | Cedrus: VP9's low 2 bits plane by frame height                                      |
| `0812`                                                          | Cedrus: H.264 and HEVC lines at a 32-byte pitch                                     |
| `0813`                                                          | Cedrus: cache hints on the capture queue                                            |
| `0814`                                                          | Cedrus: VC-1 lines at a 32-byte pitch                                               |
| `0815`                                                          | Cedrus: VC-1 Main                                                                   |
| `0822`                                                          | Cedrus: full-size H.264 references in 32x32 tiles                                   |
| `0823`                                                          | Cedrus: an H.265 slice refused whose reference holds no picture                     |
| `0824`                                                          | Cedrus: the engine reset after a picture it fails                                   |
| `0825`                                                          | `v4l2-jpeg`: a scan refused that selects a Huffman table past 1                     |
| `0826`                                                          | Cedrus: the watchdog sized to the picture                                           |
| `0827`                                                          | Cedrus: MPEG-1 decoded in its own mode, its full-pel vectors taken                  |
| `0828`                                                          | Cedrus: a JPEG it cannot decode refused at QBUF                                     |
| `0829`                                                          | Cedrus: a 4:1:1 JPEG decoded into planar 4:1:1                                      |
| `0830`                                                          | Cedrus: only the picture formats the coded format and its depth produce             |
| `0837`                                                          | Cedrus: the engine reset before a decode that follows an encode                     |
| `0838`                                                          | Cedrus: the H.264 encoder's colour range in its VUI                                 |
| `0841`                                                          | Cedrus: a failed H.264 encode job restarts the stream                               |
| `0842`                                                          | Cedrus: where an H.265 AFBC picture begins, by the compose rectangle                |
| `0843`                                                          | Cedrus: closing a VP9 stream leaves the engine on for the others                    |
| `0844`                                                          | Cedrus: the engine reset before another codec follows VP9                           |
| `0845`                                                          | Cedrus: the 10-bit output settings cleared for an 8-bit picture                     |
| `0846`                                                          | Cedrus: a JPEG's pictures marked full range, as mainline's JPEG decoders mark them  |
| `0831`                                                          | sun4i: an idle plane's flip done before the planes                                  |
| `0832`                                                          | sun4i writeback: unscaled RGB past the H616's 2048 pixels, to 297 MHz               |
| `0833`                                                          | sun4i writeback: its RCQ fetch waited for two of the mode's frames                  |
| `0834`                                                          | sun4i writeback: a screen-timed capture written directly, two frames not three      |
| `0835`                                                          | sun4i writeback: a self-timed capture's RCQ not polled before its start             |
| `0836`                                                          | sun4i writeback: the next capture started while one is written, 60 a second         |
| `0839`                                                          | sun4i writeback: full-range YCbCr when its `Broadcast RGB` is `Full`                |
| `0522`                                                          | audio hub: its clock high enough for 8 ch at 192 kHz                                |
| `0523`                                                          | sunxi-hdmi: the HDMI jack                                                           |
| `0904`                                                          | audio hub: rewinds for ordinary HDMI PCM                                            |
| `0905`                                                          | sunxi-ng: a gated PLL not waited on to relock                                       |
| `of-property-fw_devlink-Support-allwinner-sram-links`           | Cedrus probes after its SRAM controller                                             |
| `drv-mmc-sunxi-mask-data0-when-updating-the-clock-on-h616-emmc` | the H616 eMMC masks DATA0 as its SD hosts do                                        |
| `drv-phy-sun4i-usb-disable-the-clock-that-was-enabled-for-phy2` | PHY2's clock, not the PHY's own, disabled after use                                 |

`0522` runs the audio hub at the highest clock its dividers allow, 98.304 or 90.3168 MHz as the
vendor's: at 24.576 MHz eight channels at 192 kHz played at half speed towards HDMI. `0523` gives
the HDMI card its jack, which `hdmi-codec` reports a screen's arrival to. Not yet submitted.

The display stack is 7.2's on both kernels. `0034` takes 7.2.12's `drivers/gpu/drm/sun4i`,
`bridge/synopsys`, `ccu-sun8i-de2.c`, `sun50i-iommu.c` and `dw_hdmi.h` as they are; LibreELEC's
display patches then apply unchanged: `0100`–`0106`, `0200`–`0275` less `0236`, a tree change, and
`0409`, `0500`, `0901`, `0902`. `0036` is 7.2's API on 6.18: `struct drm_atomic_state` under its old
name, the color-format bits, `of_drm_find_bridge()`, `hpd_notify()`'s arguments, `field_prep()`. The
H616 dtsi takes `-next`'s nodes, `0424`–`0725`, after `0436`–`0439`, 7.x's NAND, timer, SRAM and
hstimer nodes: both kernels' H616 dtsi are the same file. 6.18 binds the timer by its A23 fallback;
its hstimer and NAND nodes bind nothing there.

`0042` is ours: the watchdog's hardware stops at 16 s and the driver refused any longer timeout, so
systemd's 80 s left it unarmed. It now declares 16 s as its hardware heartbeat, as `meson_gxbb_wdt`
does, and the watchdog core pings in between. Not yet submitted.

`0043` and `0044` are ours, after Allwinner's own driver: command at 180°, data at 180° in DDR, and
a board's tuned sample delay as `allwinner,sample-delay`, where mainline samples at 0. On the Tanix
TX1 V2.0's eMMC in DDR52 the two together end the data errors and the hang in recovery; whether
`0044` alone does is untested. Not yet submitted: the binding needs a schema.

`0107` and `0108` are ours, after Allwinner's driver. `0107` drives past 50 MHz at the BSP's phases
in the 2x mode and tunes the sample phase over its three settings: SDR104 at 150 MHz. `0108` resets
the controller when a stop goes unanswered, which leaves its state machine busy and the bus dead
until a power cycle. On 6.18 both ride on LibreELEC's `sunxi-mmc` series, `0014` and `0019`–`0033`,
with `next/0044` in place of `0044`, as on 7.3. Not yet submitted.

`0045` is Jernej Škrabec's, as Armbian's `sunxi-6.18` carries it; upstream, v2 of "arm64: allwinner:
h616: Support Video Engine" (2026-07). `0046` is the H616 SRAM series as 7.2 applied it, so a tree
names the video engine's SRAM as upstream does. The `video-codec` node and its SRAM sections come
with the translation, from `-next`'s dtsi.

`0047` and `0048` are ours: a stream the engine cannot decode makes it read outside its buffers, the
IOMMU's fault handler resets the engine's port while it still transfers, and the port stays stuck —
every later stream decodes to garbage until a reboot. After its watchdog resets the engine, Cedrus
resets the port again, with nothing in flight; the vendor BSP's `sunxi_reset_device_iommu()` is the
same reset. Not yet submitted.

`0707` is ours: the IOMMU on mixer 0, the DRM device's DMA device. `0725` adds the H616's TV
encoder, disabled, for a board with an AV jack to enable.

Ethernet on an H616 with the AC300 EPHY is the same on both kernels: EMAC1 (`0708`), the sun20i PWM
that clocks the EPHY (`0712`–`0715`) and the AC200/AC300 EPHY driver (`0720`–`0721`). The AC200 core
and its PHY (`0600`–`0607`) are on 7.3 only.

Audio is LibreELEC's on both kernels: the H616 audio hub (`0520`), its HDMI path (`0500`–`0505`,
`0514`), the PLL's sigma-delta table and rate changes (`0518`, `0519`) and the codec's 1024 × fs
module clock (`0521`). The RK3528's next2 kernel carries `0500` too, for the same dw-hdmi's
passthrough. 6.18 needs `0037`, 7.2's IEC958 subframe masks, and `0038`, the hub's `pcm_new` under
6.18's name. Armbian's vendor audio hub, which held the PLL at the rate its own dividers expected
and left the analog codec at half speed, is retired.

`0052`–`0066` are Jernej Škrabec's, LibreELEC's `projects/Allwinner/patches/linux` `0410`–`0425`
(LibreELEC.tv `96d9f0f`), less `0424`, a tree change, and `0406`, which is `0045`. `0053`'s hunk
adding blank lines to the watchdog is left out against `0048`. VP9 runs in the H616 video engine's
HEVC slot; VC-1 takes Simple and Advanced profiles; Main is refused, its P pictures drifting against
the SMPTE conformance streams. Not upstream.

`0067` is Jernej Škrabec's, LibreELEC's `0426`; `0068` is ours, for 6.18's API. The tree needs
LibreELEC's node, `0435`.

`0069`–`0074` are Paul Kocialkowski's, Bootlin's `cedrus/h264-encoding` on
`github.com/bootlin/linux` at `4e9497947c56`, rebased onto `0068`: the driver split into a decoder
and an encoder device, `cedrus-dec` and `cedrus-enc`, and a QP-only H.264 encoder for the V3s.
Unmerged upstream.

`0075`–`0082` are ours. The H616 encoder takes buffer addresses in 256-byte units, the scaler size
in 8-pixel units and a macroblock row buffer at `0xb9c`, and past 2048 wide writes deblocking data
to memory. On top: the stop command ffmpeg and GStreamer drain with, escaped headers, the SPS timing
and cropping, references kept out of the picture buffers, and frame rate control. `0083` lets
`sunxi-cir` wake the system; `0085` keeps P010 the 10-bit default over `0066`'s AFBC, which a
software consumer cannot read; `0088` is the TX1 V2's remote keymap, `rc-tanix-tx1-v2`, and `0050`
the H96 Max H313's, `rc-h96max-h313`, both on the canonical keys. `0293` is the X98H's, `rc-x98h`,
from the stock firmware's key layout. Not yet submitted.

## `next/`: `sunxi64-next`

`packages/kernel/sunxi64-next` takes the root's series, with these in place of, or beside, its
patches:

| Patch                  | Holds                                             |
| ---------------------- | ------------------------------------------------- |
| `0044`                 | the sample delay, less LibreELEC's member         |
| `0069`–`0085`          | Cedrus, less `0083`, on LibreELEC's Cedrus        |
| `0087`                 | Cedrus metadata copy, 7.2's two-argument call     |
| `0103`, `0257`, `0265` | the dw-hdmi bridge on 7.3's encoder and state API |
| `0246`, `0263`         | AFBC framebuffers, the writeback check on 7.3     |
| `0276`, `0281`, `0289` | the CDC LUT, HDR10+, HDR's formats on 7.3's API   |
| `0282`                 | the MP closest rate on 7.3's `determine_rate`     |
| `0712`                 | the sun20i PWM in 7.3's `drivers/pwm/Makefile`    |
| `0721`                 | the ACx00 EPHY on 7.3's autonomous-EEE hook       |

`0021` stays out of `-next`: 7.3.7's stable branch carries the same probe unwinding. `0027` is gone:
6.18.69 and 7.3.10 carry it. `0719` stays out of `-next`, and `next/0039` is gone: 7.3.10 carries
the first, and its `of_gpiochip_get_hog_desc()` hogs the line the chip's xlate names, as `0039` did.

## LibreELEC's series and ours

`0001`–`0033` and `0100`–`0903` are LibreELEC's `projects/Allwinner/patches/linux` at LibreELEC.tv
`96d9f0f`, all 202, written for 7.2, which 7.2 applies whole: the display stack (DE33 YUV and AFBC
planes, plane scalers, HDMI 10-bit and YUV 4:2:0, the dw-hdmi CEC fixes), the video engine and the
DI300. Eight are rebased onto 7.2.12, the rest are LibreELEC's as they are; 7.3 changed the encoder
setup, the bridge state hook and the atomic check again, so `-next` takes five rewrites from
`next/`. On top, ours LibreELEC lacks: `0042`–`0044`, `0047`, `0048`.

`packages/kernel/sunxi64-next/config/fragment` keeps the hung-task panic off and the soft-lockup
panic on, both counts since 6.19 and 7.0, NTFS3 as 6.18 builds it, and LibreELEC's AC200 core built
in, its PHY driver sharing the module name.

`0092` is ours. In s2idle nothing pings the watchdog, so any sleep longer than its 16 s hardware
maximum reset the box. The first fix stopped the watchdog across sleep, but then a hang during sleep
never recovered: the H313 did not come back from a 100 s s2idle. Now the watchdog stays armed, and
the unused channel 1 of the timer block next to it pings it at half the timeout while the system
idles in the s2idle loop (`platform_s2idle_ops`). A device that hangs in its own suspend or resume
gets no ping, so the watchdog resets the box once systemd's 80 s run out. A tree without that timer
falls back to stopping the watchdog across sleep. Tested on the Tanix with 6.18.63 and 7.3.4: 120 s
and 300 s of s2idle on one boot (15 and 37 pings), and a 200 s hang in a noirq suspend
(`tools/validate/sleep-stall`) reset after 131 s and 153 s. On the H313, 6.18.63, 120 s of s2idle
kept its boot, but the same hang was not reset (`docs/todo/h96max-h313.md`). Not yet submitted.

`0093` is ours: LibreELEC's `0409` writes runs of entries per call, but the domain still advertised
4 KiB alone, so the core mapped buffers a page at a time. Importing a 4K P010 frame and dropping it
took 8.7 ms, 3.7 ms with every size to 1 MiB advertised. Not yet submitted.

`0094` is ours: the video engine's secondary output writes the picture scaled by 2 or 4 each way
while the engine reconstructs and references the full one, hidden after it in the same buffer as
P010's. A client asks with `S_SELECTION`, `V4L2_SEL_TGT_COMPOSE` on CAPTURE, before CAPTURE buffers
exist; the decoder node's selection ioctls, disabled until now, answer COMPOSE. 8-bit H.264 and
H.265; `ffmpeg/0017` asks. Not yet submitted.

`0800`–`0802` are ours. Past 2048 wide VP8 keeps the deblocking and intra prediction rows in DRAM,
as H.264 does, and reads 0x5400 bytes of probabilities, the vendor library's size. A stopped picture
queue returns its buffers, and the empty last buffer a drain ends on carries no payload. `0803` is
Emmanuel Gil Peyrot's JPEG decoder from his v1 series, ported to Bootlin's rework: baseline JPEG and
Motion JPEG to 24 million pixels and 6000 on a side, as NV12, the Annex K tables standing in for
missing ones; the engine parses the headers itself, so it takes no request and drains as a stateful
decoder. `0804` is ours, the H616 encoder's JPEG mode after the vendor library: the Annex K Huffman
tables fixed in the engine, the quantisation tables loaded at `0xe0`/`0xe4`, the headers put through
the engine and the end marker by the CPU. `0800`–`0813` apply last on both kernels, in order. Not
yet submitted.

`0805`–`0806` are ours. `0805` adds private stateless MPEG-4 Part 2 controls, as `0064` does VC-1's:
VOL, VOP, quantisation matrices and a slice. `0806` decodes Simple and Advanced Simple profile and
H.263 baseline in the MPEG engine after the vendor library's register map: a request per video
packet or H.263 GOB, the engine parsing no packet header; GMC from the sprite trajectory; the DivX
chroma-rounding bugs as the engine's own modes; to 4080 wide, the most its 8-bit macroblock count
holds. Refused: interlaced B-VOPs, whose field direct mode the engine gets wrong, static sprites,
data partitioning, RVLC. `ffmpeg/0019` drives it. Not yet submitted.

`0807` is ours: `S_FMT` sized a coded format by the engine it replaced, the MPEG-2 engine the
context opens with, so JPEG took MPEG-2's 4096x2304 in place of its own. Not yet submitted.

`0808` is ours: HEVC and VP9's largest picture, as measured: 8192x4320, 8192x8192 hanging the SoC;
10-bit to 6144x3456, 7680x4320 hanging. Not yet submitted.

`0809` is ours: an HEVC reference the queue no longer holds, after a gap in the stream, is skipped
with a rate-limited debug line, not a `WARN_ON`. Not yet submitted.

`0810` is ours: a scaled H.264 picture's hidden reconstruction, the one the engine references, is in
32x32 tiles, not linear NV12. Motion compensation reads tiles faster: a 4K High profile picture
takes the H616's engine 33 ms, not 38.5, scaled, and 4K at 24 fps scaled to 2256x1504 keeps up. Not
yet submitted.

`0811` is ours: the engine finds a 10-bit VP9 reference's low 2 bits plane after its chroma at the
frame's height, not the buffer's padded one; at 1080 lines every inter frame came out at 64 dB, at
1072 and 1088 exact. Not yet submitted.

`0812` is ours: H.264 and HEVC motion compensation fetches references at a 32-byte pitch whatever
the stride registers say, so a picture 16 but not 32 aligned in width, 1936 or 4080, decoded its
inter pictures with the chroma wrong, 15 dB at 4080x4080. Their pictures and hidden reconstructions
are laid out at 32 bytes, and the stride registers follow the layout; VP9 keeps 16. Not yet
submitted.

`0813` is ours: the capture queue takes `V4L2_MEMORY_FLAG_NON_COHERENT`, so a CPU reading decoded
pictures reads them cached; videobuf2 syncs them at dequeue and queue. Not yet submitted.

`0814` is ours: VC-1 motion compensation also fetches references at a 32-byte pitch, as `0812` found
for H.264 and HEVC; its pictures are laid out at 32 bytes, and the chroma no longer drifts across P
pictures. Not yet submitted.

`0815` is ours: with `0814`, VC-1 Main decodes bit-exact, SMPTE's SMM0015 and SMM0005, B pictures
included. FFmpeg's software decoder differs on 7 of SMM0005's B pictures: it skips SMPTE 421M's
figure 68, the Main profile pullback of an anchor's vectors before direct mode buffers them. Not yet
submitted.

`0276` is ours: DE33's VI channel 0 carries a 17-point 3D LUT, CDC, ahead of the channel's CSC, on
the channel's own signal: Y, Cb, Cr for YUV input in the red, green and blue fields; R, G, B for
RGB. Its plane carries `SUNXI_CDC_LUT3D_SIZE`, immutable, 17, and `SUNXI_CDC_LUT3D`, a blob of 17³
`drm_color_lut`, the first component fastest, reserved zero; 0 bypasses. The plane's
`COLOR_ENCODING` and `COLOR_RANGE` describe the table's output. The table goes through the RCQ in
the hardware's eight parity banks when the blob changes or the plane becomes visible; the CSC stages
around it stay at identity. The vendor driver lists a CDC on channel 1 too; the H313's keeps no
write there. Not yet submitted.

`0096` is ours: an AFBC layer skips the fetcher's coarse downscale, so a shrink the VI scaler cannot
keep up with breaks the picture up below its top. The scaler takes a source pixel a clock: an output
line's source pixels, the wider width times the shrink, must fit in 98% of the mixer clocks of its
line time, or the commit is refused for userspace to take a linear buffer. The share is
`sun8i_mixer.afbc_shrink_margin`, percent, default 98, clamped to 50–150, writable at run time
(`/sys/module/sun8i_mixer/parameters/`). Not yet submitted.

`0277`–`0279` are ours. `0277` counts the TCON's latched FIFO underflow at each vblank, clearing it,
as `dri/<n>/crtc-<i>/underruns` in debugfs. `0278` lets the DE33 mixer output 10-bit RGB and 10-bit
YCbCr 4:2:2 (`UYVY12_1X24`, a 12-bit container at the 8-bit TMDS rate). `0279` refuses a UI layer
scaled from a source wider than its channel's line buffer, 2048 on DE33. Not yet submitted.

`0280` and `0281` are ours. `0280` lets dw-hdmi send CTA-861-G's HDR10+ VSIF in its one
vendor-specific slot, written at once without a mode set and again after every setup; none gives the
slot back to HDMI's VSIF. A 3D mode keeps HDMI's; on a mode HDMI's VSIF names by `HDMI_VIC`, the 4K
24, 25 and 30 Hz ones, the AVI InfoFrame names the CTA VIC instead. `0281` exposes it as
`HDR10PLUS_VSIF` on each CRTC, a blob of the 27-byte payload, PB1–PB27, the OUI `8b 84 90` first;
another size or OUI is refused. Where only the payload changes, the commit tail has the CRTC's TMDS
encoder hand it to dw-hdmi again. Not yet submitted.

`0282` and `0283` are ours. The video PLLs are integer and the TCON and HDMI clocks divide them;
rounding down, a 1000/1001 pixel clock settled on the rate below, 4K at 23.976 Hz 4056 ppm slow, a
picture held about every 10 s. `0282` lets an MP clock round to the closest rate where
`CCU_FEATURE_CLOSEST_RATE` is set, as NM, divider and mux clocks already do; `0283` sets it on the
H616's video PLLs, TV TCONs and HDMI clock: 78 ppm fast at 1080p and 720p 59.94 Hz, 443 ppm slow at
4K 23.976 and 29.97 Hz, 1000 ppm fast at 4K 59.94 Hz, the 60 Hz rate. Not yet submitted.

`0831` is ours: a plane off before and after a commit rides on the state's fake commit, whose
`flip_done` the helpers complete at `hw_done`. The CRTC's flip event can go out well before: a
commit arming a writeback waits for the capture before it, a frame; a modeset commits the planes
before HDMI's encoder, whose enable took 128 ms. A nonblocking commit sent on the event found that
plane busy, `-EBUSY`: every second frame of a capture, and on the H313 the compositor's commit after
its writeback connector joined the CRTC, after which it committed no more. Its `flip_done` completes
before the planes are committed, as `drm_atomic_helper_wait_for_flip_done()` completes it once the
CRTCs flip. Not yet submitted.

`0832` is ours: the H616's fine scaler holds 2048 pixels a line and wraps past them, swapping a
scaled capture's first and last pixels; an unscaled RGB capture skips it, right at 3840x2160 at 24
and 30 Hz, its bottom rows black at 60. Taken wider than 2048 there alone, up to a 297 MHz pixel
clock. Not yet submitted.

`0833` is ours: the writeback's RCQ is fetched at the next frame's start, but its finish was polled
for 20 ms, so every capture below 50 Hz warned that it timed out. It waits two of the mode's frames.
Not yet submitted.

`0834` is ours: through the RCQ a capture began a frame after the queue's fetch, three frames each,
20 a second at 60 Hz. Under a screen's timing its registers are written and the engine started at
once, two frames each, 30 a second; a self-timed capture and a modeset keep the RCQ, stopped before
direct writes so its image does not land over them. A display engine without an RCQ, the H6's,
writes every capture directly, as before. Not yet submitted.

`0835` is ours: a self-timed writeback fetches its RCQ at its own frame start, which comes only once
the engine starts, yet the commit polled for that fetch first: two frames lost and "writeback RCQ
sync timed out" for every capture with no screen, each capture right. It polls only under a screen.
Not yet submitted.

`0836` is ours: the H616's writeback captures one frame a START, and a START written during a
capture takes the next frame, with the address group `ADDR_SWITCH` bit 20 selects. A screen-timed
capture that differs from the running one only in its addresses goes into the other group and is
started at once; any other change waits for the engine to go idle. 60 captures a second at 1080p60,
each the picture its commit showed. Not yet submitted.

`0837` is ours: on the H616, an H.264 decode triggered right after an H.264 encode sometimes raises
no interrupt, twice in about 3000 such switches. Resetting the decoder alone was not enough; the
whole engine is reset, as Allwinner's VE library does for either half. Not yet submitted.

`0838` is ours: the H.264 encoder's VUI carried no video signal type, so a decoder guessed the
range. The VUI now states the range, from the picture format's quantization or V4L2's default for
it. Not yet submitted.

`0839` is ours: the writeback wrote YCbCr in limited range only, and Moonlight's Vulkan renderer
shows every stream as full range, so a streamed capture's black (Y 16) read as RGB 28. The writeback
connector takes `Broadcast RGB`, whose values name the range: `Full` writes full-range YCbCr from an
RGB or a YCbCr blender output; `Automatic` and `Limited 16:235` keep limited. The H6's writeback,
without a programmable CSC, gets none. Not yet submitted.

`0841` is Armbian's fix by D.R.racer, ported to our encoder's stream state: a failed job wrote no
reconstruction and may have carried the only SPS and PPS, yet the next picture was coded as a P
slice against it. The next job now restarts the stream with SPS, PPS and an IDR. Not yet submitted.

`0284` is ours, a fix to `0251`. `0251` lets the writeback interrupt complete a self-timed CRTC's
flip from its state's event, but the TCON interrupt took that path too: a vblank between a
nonblocking commit's swap and its commit work sent the event before the hardware had the commit, and
the next commit was refused with `-EBUSY`, a picture dropped each time. Only a CRTC without vblank
takes it now. Not yet submitted.

`0285` is ours. HDMI divides only by M, 1–16, and shares only video0 with the TV TCONs: at 640×480
59.94 Hz the TCON took 453 MHz / 18 and HDMI fell to video2, a different rate. `0285` makes
`tcon-tv0`, the HDMI one, an M divider on video0, its P cleared at probe, so the two always agree;
640×480 59.94 Hz lands 840 ppm slow. `tcon-tv1` feeds the TV encoder from video1 and keeps its MP
divider. Not yet submitted.

`0287`–`0289` are ours. dw-hdmi picks the PHY's setting by TMDS rate and colour depth: `0287` gives
4:2:2 the 8-bit setting, its container running at the 8-bit rate. The H616's table held Allwinner's
settings by pixel clock; `0288` bounds them by TMDS rate, the five bands of the BSP's `phy301`
table, so 10-bit at 148.5 and 235.5 MHz gets the HDMI 1.4 setting, not 2.0's, and shows a picture.
The `hdmi` clock stays at the pixel clock, as the BSP sets it: the PHY's PLL makes the 5/4. `0289`
sends HDR in 10 bits where `max bpc` is 10 or more and `HDR_OUTPUT_METADATA` names an EOTF other
than SDR: RGB where the sink takes 10 bits at 5/4 of the pixel clock within its TMDS limit, else
4:2:2 where it lists it; SDR stays 8-bit RGB. Shown on a 2256x1504 monitor, both formats, native and
1080p60. Not yet submitted.

`0089` adds the H616 TV encoder to `sun4i_tv`, on both kernels, its DAC load detection left off:
armed, it clicks on the AV jack, and it sensed no cable here; `0090` keeps the encoder's clock on
the parent the tree assigns.

`0904` limits the audio hub's `NO_REWINDS` to IEC958 subframes, converted in place; ordinary HDMI
PCM keeps its application pointer rewindable. Not yet submitted.

`0905` skips the relock wait after a rate change for a PLL the clock core gated again: thermal
throttling the idle GPU on 7.3 warned in `ccu_helper_wait_for_lock`. Not yet submitted.

## Imported

`../../armbian/allwinner/` and `../../libreelec/allwinner/` hold the family's patches from those
distributions, unchanged, after ours in `sunxi64-next`'s series. Each folder's README gives every
patch's status, the patches not taken and why, and those that fail to build on 7.3.
`src/patch-sweep` finds new ones.
