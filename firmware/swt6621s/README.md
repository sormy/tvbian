# Seekwave SWT6621S firmware

Shared by every board carrying this radio. `packages/modules/tvb-firmware-swt6621s` builds
`tvb-firmware-swt6621s` from this folder, both NV variants under their own names: the driver asks
for the one the tree's `bt_antenna` names (`patches/swt6621s/README.md`). Links in `swt6621s/` keep
the paths a driver without that patch reaches through a board's own link.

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

The two variants differ in two bytes — `0x20` `BSP_CFG0` bit0 and `0x24` `BT[0]` — decoded by the
SDK's `SWT6621S_NV_SDIO.ini`: the Bluetooth antenna and the coexistence mode. A board's setting is
its `BOARD_FACTS` `swt6621s.bt_antenna=shared` or `=alone`, which writes `bt_antenna`: the variant
its factory NV file matches by `cmp`.
