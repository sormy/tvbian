# mainline/common — mainline's commits, backported

Taken unchanged from mainline by `git format-patch`, for a kernel older than the release that has
them. Each patch's `From` line is its mainline commit.

`0001`–`0005` are 6.19's "auxdisplay: linedisp: support attribute attachment to auxdisplay devices"
(merged as `94e244d9ccab`), `0007` a later fix; the fix between them is in stable 6.18.68 already.
6.18 (`meson64`, `sunxi64`) takes them before the TM16xx driver, which needs `linedisp_attach()`.

| Patch                                                             |
| ----------------------------------------------------------------- |
| `0001-docs-ABI-auxdisplay-document-linedisp-library-sysfs-.patch` |
| `0002-auxdisplay-linedisp-encapsulate-container_of-usage-w.patch` |
| `0003-auxdisplay-linedisp-display-static-message-when-leng.patch` |
| `0004-auxdisplay-linedisp-add-num_chars-sysfs-attribute.patch`    |
| `0005-auxdisplay-linedisp-support-attribute-attachment-to-.patch` |
| `0007-auxdisplay-line-display-fix-NULL-dereference-in-line.patch` |
