# posted/common — patches posted upstream, not yet merged

Taken unchanged from the mailing list (patchwork.kernel.org's mbox). Every mainline kernel takes
them.

Jean-François Lessard's TM16xx front-panel driver, v6, patchwork series `1026379` (2025-11-21).
Patch 2/7, the LED binding's `default-brightness`, is not carried: it changes only a binding
document, which 7.3 already has. The driver needs `linedisp_attach()`, which 6.19 added; 6.18 takes
that from `../../mainline/common/`. Rockchip's vendor kernels take a backport
(`patches/linux-vendor-rockchip`).

| Patch                                                                    | Posting |
| ------------------------------------------------------------------------ | ------- |
| `tm16xx-v6-1-dt-bindings-vendor-prefixes-add-fdhisi-titanmec-prin.patch` | v6      |
| `tm16xx-v6-3-dt-bindings-auxdisplay-add-titan-micro-electronics-t.patch` | v6      |
| `tm16xx-v6-4-auxdisplay-add-tm16xx-7-segment-led-matrix-display-c.patch` | v6      |
| `tm16xx-v6-5-auxdisplay-tm16xx-add-keypad-support-for-scanning-ma.patch` | v6      |
| `tm16xx-v6-6-auxdisplay-tm16xx-add-support-for-i2c-based-controll.patch` | v6      |
| `tm16xx-v6-7-auxdisplay-tm16xx-add-support-for-spi-based-controll.patch` | v6      |
