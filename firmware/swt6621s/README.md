# Seekwave SWT6621S firmware

Shared by every board carrying this radio. `packages/modules/tvb-firmware-swt6621s` builds
`tvb-firmware-swt6621s` from this folder with both NV variants, and each board's package links
`SWT6621S_NV_SDIO.<compatible>.bin`, the name the driver asks for first, to its variant.

Every file is the one in KickPi's Linux SDK, `rk356x-linux-2026092909`, from the driver drop's
`SDIO-Firmware/` and matching the checksums there; `sv6160lite.nvbin` from beside the Bluetooth
driver.

| File                           | SDK file                          | Sets                      |
| ------------------------------ | --------------------------------- | ------------------------- |
| `SWT6621S_DRAM_SDIO.bin`       | same name                         | chip code                 |
| `SWT6621S_IRAM_SDIO.bin`       | same name                         | chip code                 |
| `SWT6621S_NV_SDIO_ALONE.bin`   | `NV_BIN/` same name               | BT stand-alone, FDD       |
| `SWT6621S_NV_SDIO_SHARE.bin`   | `NV_BIN/` same name               | BT shared, TDD            |
| `SWT6621S_SEEKWAVE_R00001.bin` | `RF_BIN/SWT6621S_SEEKWAVE_R00001` | RF table, `SWT6621S_V1.1` |
| `sv6160lite.nvbin`             | same name                         | BT NV                     |

`SWT6621S_IRAM_SDIO.bin` stamps the chip code `20260307-01:02:24`. The NV and RF files carry no
version.

A board's one setting is which NV variant its package links: the one its factory image ran. The two
differ in two bytes — `0x20` `BSP_CFG0` bit0 and `0x24` `BT[0]` — decoded by the SDK's
`SWT6621S_NV_SDIO.ini`.

For a new board, `cmp` its factory NV against both and link the one it matches in its
`package.list`.
