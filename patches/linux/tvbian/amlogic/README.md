# linux/amlogic — mainline kernel patches for Amlogic boards

Applied to the `meson64` kernel through `packages/kernel/meson64`; each leaves on the bump that
brings it from upstream.

A row naming Armbian's or LibreELEC's patch points at `../../armbian/amlogic/` or
`../../libreelec/amlogic/`, where it lives; the rest are ours, here.

| Patch                                                 | Holds                                             | Upstream                                |
| ----------------------------------------------------- | ------------------------------------------------- | --------------------------------------- |
| `0001`                                                | `meson-gx-socinfo`: GXLX2 `0x2a`, S905L3          | not sent; linux-amlogic list            |
| `0002`                                                | staging `vdec` from meson-sm1-codecs              | not for upstream                        |
| `0003`                                                | `venc`: DMT modes up to 3840x2160                 | `26ce0b87a815`, 6.19                    |
| `0005`                                                | `dw-hdmi`: the regmap ends at the DWC             | not sent                                |
| `0006`                                                | `dw-hdmi`: AVI colorimetry from `Colorspace`      | `linux/libreelec/allwinner/0260`'s half |
| `0007`                                                | meson HDMI: the `Colorspace` property             | not sent                                |
| `0011`                                                | `gx-card`: the FIFO starts after the encoder      | not sent; 7.3 only                      |
| `0012`                                                | AIU: IEC958 subframes to HDMI over I2S            | not sent; `7.3/` for 7.3                |
| `0013`                                                | `card-utils`: the card from the device at remove  | not sent; both kernels                  |
| `0014`                                                | `gxbb`: both Mali branches on while the mux moves | not sent; both kernels                  |
| `general-drm-dw-hdmi-call-hdmi_set_cts_n-after-clock` | `dw-hdmi`: audio CTS/N once its clock runs        | Armbian `meson64`                       |
| `general-irqchip-meson-gpio-allow-wakeup`             | `meson-gpio`: a GPIO interrupt wakes the system   | Armbian `meson64`                       |

## 0001

The S905L3 reports major ID `0x2a`, a gap in the table between G12B and SM1, so `soc0` reads
`Unknown (Unknown)`. The S905L3 is the only GXLX2 part known here, so its package entry matches any
package byte (mask `0x0`), as the S905L entry does for GXLX; the M20 reports `0xc5`.

## 0002

meson-sm1-codecs at `eb7a444`, in-tree: its decoder replaces the staging one and selects `V4L2_H264`
for its H.264 reference lists. Its port to the GXLX2 is `patches/meson-codecs/`, applied on top. The
two encoders, vendor code over compat shims, are built out of tree: `packages/modules/meson-venc`.

## 0003

Upstream's, unchanged. 6.18 caps a DMT mode at 1920 pixels wide, so a monitor's native mode past
that, such as 2256x1504, is pruned as `BAD_HVALUE` and a smaller one picked. meson64-next drops it.

## 0005

The regmap dw-hdmi reaches the controller through ended at `0x10000`, past the 64 KiB block the node
maps; the DWC registers are `0x0000`–`0x7fff`, TOP has its own accessors. A full read of
`regmap/da800000.hdmi-tx/registers` on the M20 took an oops at `0x10000` with the lock held and
interrupts off, and the next reader hard-locked. Both kernels take it.

## 0006, 0007

The connector had HDR_OUTPUT_METADATA and no `Colorspace`, so under HDR the AVI InfoFrame kept
dw-hdmi's BT.601/BT.709 colorimetry: EC 0, and a TV may show BT.2020 pictures as BT.709. `0006` is
Jernej Skrabec's `linux/libreelec/allwinner/0260` without its sun8i half: dw-hdmi takes the
colorimetry from the property once userspace sets it. `0007` attaches it beside HDR_OUTPUT_METADATA
and takes a change as a mode change. PQ and HLG now send EC 6, BT.2020.

## 0011

7.3's AIU I2S encoder sets the FIFO's channel mode in `AIU_I2S_SOURCE_DESC` when its formatter
starts, at trigger time; the FIFO, the DPCM front end, started first. A stream whose channel count
differed from the last one ran a moment in the old mode and stalled: 7 plays of 8 alternating 2 and
8 channels. `0011` starts the back end first. 6.18 sets the mode in `hw_params` and needs none.

## 0012

The AIU offers `IEC958_SUBFRAME_LE` on the I2S FIFO, the I2S encoder and the HDMI control, and a
component `.copy` moves each subframe into the word dw-hdmi samples: B, P, C, U and V from bit 31,
then the 16-bit payload. mmap is refused for the format. With `linux/libreelec/allwinner/0500`, the
dw-hdmi I2S side, and on 6.18 `linux/tvbian/allwinner/0037`, the subframe definitions: AC-3, DTS and
E-AC-3 as NLPCM at 32 to 192 kHz, TrueHD and DTS-HD MA as HBR at 8 channels and 192 kHz.

## 0013

`meson_card_probe()` sets the platform drvdata to its `struct meson_card`, then
`devm_snd_soc_register_card()` sets it to the card; `meson_card_remove()` read the card as the
`meson_card`, 8 bytes off. Unloading the card module oopsed in `meson_card_clean_references()` and
left it loaded, on 6.18 and 7.3. `0013` takes the card from the drvdata and the `meson_card` from
the card's own.

## 0014

The Mali clock is a glitch-free mux over two gated branches, `mali_0` and `mali_1`, each
`CLK_SET_RATE_GATE`; a rate change retunes the idle branch and switches the mux to it. Set while
Lima is runtime-suspended, both branches are gated, the switch never completes, and the next job
panics with an asynchronous SError in `lima_pmu_resume()`. `0014` sets `CLK_OPS_PARENT_ENABLE`, so
the clock core runs both branches around the switch. `g12a.c`'s Mali mux has the same flags; no box
of ours runs it.

## Imported

`../../armbian/amlogic/` and `../../libreelec/amlogic/` hold the family's patches from those
distributions, unchanged, after ours in `meson64-next`'s series; each folder's README gives every
patch's status. `src/patch-sweep` finds new ones. The ones that fail to build on 7.3 are a todo in
`docs/todo/amlogic.md`.

Not taken:

| Patch                                                                     | Why                                                                                              |
| ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `amlogic-0001-LOCAL-set-meson-gx-cma-pool-to-512MB.patch`                 | fixes CMA at 512 MB on every box without cma=; ours sizes it per board, measured                 |
| `amlogic-0003-LOCAL-set-meson-s4-cma-pool-to-512MB.patch`                 | fixes CMA at 512 MB on every box without cma=; ours sizes it per board, measured                 |
| `amlogic-0010-LOCAL-arm64-dts-amlogic-gx-add-dummy-mali-GPU-regula.patch` | invents a fixed 950 mV GPU regulator to silence a log line; an OPP at another voltage would fail |
| `amlogic-0011-LOCAL-arm64-dts-amlogic-gxm-add-dummy-mali-GPU-regul.patch` | invents a fixed 950 mV GPU regulator to silence a log line; an OPP at another voltage would fail |
| `amlogic-0012-LOCAL-arm64-dts-amlogic-g12-add-dummy-mali-GPU-regul.patch` | invents a fixed 950 mV GPU regulator to silence a log line; an OPP at another voltage would fail |
| `general-fix-Kodi-sysinfo-CPU-information.patch`                          | changes every arm64 box's /proc/cpuinfo for one application                                      |
| `general-meson64-overlays.patch`                                          | Armbian's overlay packaging; our build installs trees itself                                     |
| `general-media-cec-silence-CEC-timeout-message-HACK.patch`                | hides a CEC timeout message                                                                      |
| `amlogic-0138-media-videobuf2-dma-contig-fix-cache-maintenance-of-.patch` | ours, media-videobuf2-dma-contig-dmabuf-cpu-access-sync, covers it                               |
| `amlogic-0140-media-uapi-add-the-Amlogic-AM21B-and-AM21C-compresse.patch` | Amlogic compressed pixel formats upstream never merged: no private uAPI                          |
| `amlogic-0141-media-Documentation-biblio-add-VC-1-MPEG-4-Part-2-an.patch` | a second VC-1/MPEG-4 stateless uAPI beside ours, which our VA driver uses                        |
| `amlogic-0142-media-v4l2-ctrls-add-VC-1-profile-and-level-controls.patch` | a second VC-1/MPEG-4 stateless uAPI beside ours, which our VA driver uses                        |
| `amlogic-0143-media-uapi-add-VC-1-stateless-decoder-pixel-format-a.patch` | a second VC-1/MPEG-4 stateless uAPI beside ours, which our VA driver uses                        |
| `amlogic-0144-media-uapi-add-MPEG-4-Part-2-and-H.263-stateless-dec.patch` | a second VC-1/MPEG-4 stateless uAPI beside ours, which our VA driver uses                        |
| `general-add-Amlogic-Meson-GX-PM-Suspend.patch`                           | changes suspend on every GX box; the M20's deep-suspend todo tests it                            |
| `meson-gx-dts-add-support-for-GX-PM-and-VRTC.patch`                       | changes suspend on every GX box; the M20's deep-suspend todo tests it                            |
| `board-jethub-j80-add-rtc-vrtc-aliases.patch`                             | an alias to the vRTC node, which only the GX suspend tree patch above adds                       |
| `board-khadas-vims-add-rtc-vrtc-aliases.patch`                            | an alias to the vRTC node, which only the GX suspend tree patch above adds                       |
| `amlogic-0009-LOCAL-arm64-dts-meson-add-rtc-vrtc-aliases-to-Minix-.patch` | an alias to the vRTC node, which only the GX suspend tree patch above adds                       |
