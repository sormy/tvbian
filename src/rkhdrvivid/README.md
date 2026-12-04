# rkhdrvivid

Computes the tone-mapping curves for Rockchip's HDR Vivid engine, so HDR video plays right on Linux.

## Why it exists

The RK3528's display controller has a hardware HDR engine. Give it an HDR10, HLG or HDR Vivid film
and it adapts the picture to the TV: an SDR TV shows it without washed-out colours, an HDR TV gets
it at its own brightness. But the engine only applies curves; it doesn't work them out. The curves
depend on the film, and for HDR Vivid on every frame, so software has to compute them.

On Android, Rockchip's `libhdr_params_parser.so` does that. It comes only as a prebuilt binary, with
no source, built for Android. Linux has nothing in its place. This library is that code, ported to
plain C and checked against the original bit for bit.

## Which chips

| SoC                     | HDR block         | This library                      |
| ----------------------- | ----------------- | --------------------------------- |
| RK3528, RK3528A, RK3518 | HDR Vivid engine  | checked                           |
| RK3538, RK3572, RK3576  | HDR Vivid engine  | likely; register layout unchecked |
| RK3568, RK3588          | HDR10 only, older | no                                |

Rockchip's own display driver marks the HDR Vivid engine on the chips in the first two rows, and its
RK35xx Android composer ships a single build of `libhdr_params_parser.so`. Whether the second row's
chips lay their registers out the same way is not yet checked.

## Using it

Call `rkhdrvivid_regs()` from `rkhdrvivid.h`. Give it the film's HDR metadata (for HDR Vivid,
FFmpeg's `AVDynamicHDRVivid`), what the TV says it can show, and the user's settings. You get back
the full set of engine registers: tone and saturation tables, gamma curve, colour matrices. The
layout is the one Rockchip's own kernel takes as `HDR_EXT_DATA`.

Every case, by the film and what the TV takes:

| Film           | TV  | Mode              |
| -------------- | --- | ----------------- |
| HDR10          | SDR | 7                 |
| HDR10          | PQ  | 6, passed through |
| HDR10          | HLG | 6, passed through |
| HLG            | PQ  | 4                 |
| HLG            | HLG | 6, passed through |
| HLG            | SDR | 5                 |
| HDR Vivid, PQ  | PQ  | 0                 |
| HDR Vivid, PQ  | SDR | 1                 |
| HDR Vivid, HLG | PQ  | 2                 |
| HDR Vivid, HLG | SDR | 3                 |
| HDR Vivid      | HLG | refused           |
| SDR            | PQ  | 100               |
| SDR            | HLG | 101               |

The SDR rows are SDR planes beside HDR video, matched to it.

`example.c` sets up each, and `make example` builds and runs it. Its `film()` fills the film's
static metadata, `tv()` the TV's transfer function and peak and the user's gamma; HDR Vivid adds one
scene's dynamic metadata:

```c
int main(void)
{
	struct rkhdrvivid_input in;
	uint32_t meta[RKHDRVIVID_STATIC_WORDS];
	int failed = 0;

	memset(&in, 0, sizeof(in));
	film(&in, meta, RKHDRVIVID_TRC_PQ, 1000);
	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HDR10 on an SDR TV", &in);

	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HDR10 on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_HLG, 1000, 2.2f);
	failed |= show("HDR10 on an HLG TV", &in);

	film(&in, meta, RKHDRVIVID_TRC_HLG, 1000);
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HLG on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_HLG, 1000, 2.2f);
	failed |= show("HLG on an HLG TV", &in);

	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HLG on an SDR TV", &in);

	film(&in, meta, RKHDRVIVID_TRC_PQ, 1000);
	in.format = RKHDRVIVID_FORMAT_VIVID;
	in.dynamic = &scene;
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HDR Vivid, PQ, on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HDR Vivid, PQ, on an SDR TV", &in);

	meta[STATIC_TRC] = RKHDRVIVID_TRC_HLG;
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("HDR Vivid, HLG, on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_SDR, 300, 2.2f);
	failed |= show("HDR Vivid, HLG, on an SDR TV", &in);

	/* SDR planes beside HDR video: no metadata, the TV in PQ or HLG for the video */
	memset(&in, 0, sizeof(in));
	in.dataspace = DATASPACE_SDR;
	tv(&in, RKHDRVIVID_EOTF_PQ, 1000, 2.2f);
	failed |= show("SDR on a PQ TV", &in);

	tv(&in, RKHDRVIVID_EOTF_HLG, 1000, 2.2f);
	failed |= show("SDR on an HLG TV", &in);

	return failed;
}
```

One deliberate difference: in HDR Vivid's Delta mode 7 the original computes no basic curve and uses
whatever is left in memory. This library uses CUVA's default curve there.

For a DRM driver that takes the tone map as a "1D LUT Luminance" colorop, `rkhdrvivid_tone_points()`
gives its 257 points from 0 to 1; each times `0xffffffff` is one LUT entry's red.

`rkhdrvivid-image <film peak nits> <TV peak nits> <gamma> [tone]` writes the registers for an HDR10
film on an SDR TV to stdout, as binary, or with `tone` the tone map's points as text: handy for a
quick look.

## Building

```sh
make                                  # librkhdrvivid.a and rkhdrvivid-image, into build/
make example                          # every case in example.c, built and run
make tests CC=aarch64-linux-gnu-gcc   # the tests, built for an arm64 Linux device
make install PREFIX=/usr              # the library, header, pkg-config file and tool
```

`OUT=<dir>` builds somewhere else; `DESTDIR` and `LIBDIR` place an install. A program finds the
library with `pkg-config --cflags --libs rkhdrvivid`.

## Testing against the original

The tests run Rockchip's library and this one side by side on an arm64 Linux device and compare the
results:

```sh
make check TARGET=root@<device> STOCK=<libhdr_params_parser.so>
```

- `units` feeds each ported function and its original the same random inputs.
- `end_to_end` runs the whole thing, HDR Vivid included, and compares the final registers.

Both print every difference they find; any difference is a failure.

Rockchip's library is built for Android, so the tests load it with two small tricks: `test/shim/`
stands in for Android's C library, and `test/loadable.c` removes an Android-only startup entry that
would crash it under Linux.

Take `STOCK` from an RK3528 Android image's `vendor` partition (the 64-bit copy). The port was
checked against the build with BuildID `0e378273a0f257585454a518d7032814abc97df6` (80680 bytes).
Rockchip's Android hardware composer on GitHub carries a different build (113968 bytes, in
`rockchip/common/hdr/vivid/arm64/`), not compared yet.
