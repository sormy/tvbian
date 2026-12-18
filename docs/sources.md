# Upstream sources

Every source TVBian builds from, and whether it moves on its own. The rule: **float what makes
trustworthy releases, pin what has one maintainer, no releases, or can brick a box.** Trusted:
mainline Linux on kernel.org, and a vendor's kernel on the vendor's own GitHub account. A floating
source resolves at build time; the release notes name what it resolved to.

## Kernels

| Kernel         | Upstream              | Follows                                       |
| -------------- | --------------------- | --------------------------------------------- |
| `meson64`      | kernel.org stable     | newest longterm tag (`FOLLOW`)                |
| `meson64-next` | kernel.org stable     | newest stable tag; opt-in                     |
| `sunxi64`      | kernel.org stable     | newest longterm tag (`FOLLOW`)                |
| `sunxi64-next` | kernel.org stable     | newest stable tag, LibreELEC's series; opt-in |
| `rk35xx`       | rockchip-linux/kernel | tip of `develop-6.1`, soaked                  |
| `rk35xx-next`  | rockchip-linux/kernel | tip of the newest `develop-*`, soaked; opt-in |
| `rk35xx-next2` | kernel.org stable     | newest stable tag; opt-in                     |

Mainline floats to tags: kernel.org's own releases. Rockchip tags nothing, so the vendor kernels
follow a branch tip, **soaked**: the newest commit at least 7 days old, so a commit pushed and
reverted within the week never ships. The vendor tip is worth following: the RK3528's HDMI PHY fix
reached `develop-6.1` and no tagged kernel. Moving a kernel to another series is a change in
`packages/kernel/`, by hand.

## Out-of-tree drivers

| Driver       | Upstream                     | Follows            | Why                                 |
| ------------ | ---------------------------- | ------------------ | ----------------------------------- |
| `aic8800`    | radxa-pkg/aic8800            | newest release tag | how Radxa ships its own package     |
| `swt6621s`   | sormy/swt6621s               | pinned `COMMIT`    | KickPi's SDK copy, kept pristine    |
| `meson-venc` | ray38080289/meson-sm1-codecs | pinned `COMMIT`    | the kernel imports a snapshot of it |
| `atbm6031`   | gtxaspec/atbm-wifi           | pinned `COMMIT`    | one maintainer, untagged            |
| `tm16xx`     | jefflessard/tm16xx-display   | pinned `COMMIT`    | driver and binding snapshot         |

Seekwave publishes no driver: `sormy/swt6621s` holds the copy in KickPi's Linux SDK, checked against
KickPi's checksum, each SDK commit as KickPi made it. A newer drop is a new branch there, made daily
by the tool on its `mirror` branch.

`meson64`'s decoder is the same repository at the same commit, imported with 18 patches ported onto
it, so the encoders and the decoder move together, as a porting job.

## Bootloaders

| Bootloader           | Upstream                          | Follows                         | Built by         |
| -------------------- | --------------------------------- | ------------------------------- | ---------------- |
| U-Boot, every board  | u-boot/u-boot                     | pinned `TAG`                    | `uboot/*.conf`   |
| TF-A BL31, Allwinner | ARM-software/arm-trusted-firmware | pinned `TFA_TAG`, `TFA_PATCHES` | `uboot/build.sh` |

Pinned: a bad bootloader can leave a box with no way back short of maskrom. A new tag goes onto a
box before its pin moves.

## Firmware

Copied into `firmware/<chip>/`, each with a README naming origin and version: the vendor's stock
build by default, a newer one from any source where it is shown to work. It moves by hand. The
AIC8800 set comes from Radxa's tree at the driver's commit and moves with the driver.

## Userspace and the build

| Source                                   | Follows                                  |
| ---------------------------------------- | ---------------------------------------- |
| Debian packages                          | the stable suite, through `apt`          |
| shadows in `packages/`                   | Debian's newest source, our patches over |
| FFmpeg, for `ffmpeg9`                    | pinned release, by its SHA-256           |
| Rockchip MPP, for `ffmpeg` and `ffmpeg9` | pinned release tag                       |
| VK-GL-CTS and deqp-runner, for `deqp`    | pinned release tag and version           |
| Sunshine                                 | its newest release tag, prereleases too  |
| the build container                      | `debian:<stable>`, rebuilt as it changes |
| `dtc`, `e2tools` on the host             | pinned release tag                       |
| `rkdeveloptool`, `gxlimg`, `sunxi-fel`   | pinned commit                            |
| dt-bindings headers                      | pinned commit, per `tools/dtcx/bases/`   |
| `display-mapper`'s Python packages       | pinned release, in its `pyproject.toml`  |
| `remote-mapper`'s `input-event-codes.h`  | mainline's UAPI header, copied by hand   |

Host tools carry our patches and touch boards directly; they move by hand.

## Recipes

A package in `packages/`, built by `src/tvb-build`, versions by its recipe's `Kind`:

| Kind     | Names    | Version             |
| -------- | -------- | ------------------- |
| `own`    | our own  | `<upstream>-<n>`    |
| `shadow` | Debian's | `<Debian's>+tvb<n>` |

A `shadow` sorts above Debian's own build of the same version, as apt only upgrades; Debian's next
upload outranks it until our next release rebuilds on it. A shadow's source floats with Debian's
newest in our suite, or in the one its `Suite` names: `wpewebkit` takes sid's, as trixie's has no
WPEPlatform and no security support.

## When a floating source breaks

A floating source whose new release breaks our patches fails that week's build, and nothing
publishes. `COMMIT=` in its conf holds it at the last good commit until the patch is rebased, then
comes out again.

## Moving a pin

The `repin` workflow, run by hand (`gh workflow run repin`), does step 1 for every pinned source at
once and opens one pull request: each pin at its newest commit or tag, old and new linked, a source
whose patches no longer apply left out and named. The PR's check is the build; the box test and the
merge stay manual.

1. Change `COMMIT=` or `TAG=` in its conf, or the variable in the host script.
2. Rebase any patch that no longer applies.
3. Build, and run the result on a box that carries that hardware.
4. Commit the pin with the box it ran on in the message.
