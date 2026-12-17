# aic8800 — the AIC8800 SDIO driver, as radxa-pkg/aic8800 builds it

`packages/modules/aic8800` builds `src/SDIO/driver_fw/driver/aic8800` at radxa-pkg/aic8800
`fce8802`, AIC's release `2026_0123_5f7be68d`, with these on top, in order.

Selected kernels: `rk35xx`, `rk35xx-next`, `rk35xx-next2`, `sunxi64`, `sunxi64-next`.

| Patch     | Source                                                                            |
| --------- | --------------------------------------------------------------------------------- |
| `01`–`17` | radxa-pkg/aic8800's `debian/patches`, in its series order, cut to the SDIO driver |
| `94`      | ours: the Wi-Fi probe refuses a card the platform driver did not power up         |
| `95`      | ours: the SDIO drivers name their module, as 6.12's register call does            |
| `96`      | ours: `custregd` off, so the wiphy follows cfg80211's domain and `iw reg set`     |
| `97`      | ours: power-off re-probes the MMC host where no platform hook does                |
| `98`      | ours: two bare `printk()`s, one per management frame, deleted                     |
| `99`      | ours: the MAC from vendor storage, efuse, the device tree or the SoC's serial     |
| `100`     | ours: no command once the card suspends; those already sent answered first        |
| `101`     | ours: bare `printk()`s at info, not the default warning                           |

`10` drops the default log level from every debug class to errors only. `99` is the old driver's
stable-MAC patch, rebased: with it, the R69 keeps `8a:00:33:65:64:b6` across boots.

## Upstream

`01`–`17` are radxa-pkg/aic8800's own. `99` went to `armbian/linux-rockchip`, whose tree carries the
driver, as `#527`: closed without merging. `94` and `98`: not submitted.
