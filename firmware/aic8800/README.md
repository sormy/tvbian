# AIC8800 family firmware

`packages/modules/tvb-firmware-aic8800` builds `tvb-firmware-aic8800` from this folder:
radxa-pkg/aic8800's `src/SDIO/driver_fw/fw/` at `fce8802`, every chip's directory as radxa ships it,
under `/usr/lib/firmware/aic8800_fw/SDIO/`. Its driver, `packages/modules/aic8800`, reads the
directory of the chip it finds on SDIO, so a board names no chip: one PCB can carry any of them.

| Directory       | Chips              | SDIO ID, known here |
| --------------- | ------------------ | ------------------- |
| `aic8800/`      | AIC8800 (AIC8801)  | `5449:0145`         |
| `aic8800DC/`    | AIC8800DC, DW      | ❓                  |
| `aic8800D80/`   | AIC8800D80         | `c8a1:0082`         |
| `aic8800D80N/`  | AIC8800D80N, D80WN | ❓                  |
| `aic8800D80X2/` | AIC8800D80X2       | ❓                  |

`fw_patch_*` and `fw_patch_table_*` are radxa's of Aug 01 2025, git `a26f071`; the rest released
with them. The D80's names are those the R69's stock image uses; its stock set, May 14 2025, git
`4f0d373`, is older, and runs on this driver too.

The R69's chip is the D80 at U03, H variant (`chip rev: 7`, `chip_sub_id=2`): the driver loads
`fmacfw_8800d80_h_u02.bin`, `fw_patch_8800d80_u02.bin` and its `_ext0`. radxa ships no D80 U01 set.

`tvb-aic8800-bt.conf` loads `aic8800_fdrv`, which powers the chip and loads its firmware, before
`hci_uart`: without it, Bluetooth's first command can reach the chip unpowered and time out. It
lives here, the chip's one package for every kernel, since the per-kernel module packages cannot
share a file.
