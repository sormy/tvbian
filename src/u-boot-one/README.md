# u-boot-one

Combines one U-Boot per SoC into one image, so one card boots every box of a family. Rockchip's for
now: the box's own SPL, in its factory idbloader on the eMMC, loads the card's FIT and starts its
firmware at EL3 as BL31. That firmware is this router. It reads the boot core's `MIDR_EL1`, the GIC
field of `ID_AA64PFR0_EL1`, and on a Cortex-A53 the GIC base in `CBAR_EL1` or on a Cortex-A55 the
number of cores in its cluster's `CLUSTERCFR_EL1`. It finds the route for those values in the table
packed after it, copies the route's BL31 and U-Boot to their load addresses, and starts that BL31
with mainline's version 1 handoff. No route: it parks, and the box boots its eMMC once the card is
out.

## Build and test (Linux, the build container)

Everything builds into `O`, `build/` by default:

```sh
make                   # the router, for ROUTER_BASE (default 0x0a000000), and the packer
make test              # the packer, and the router's lookup reading what it packed
make rockchip.itb UBOOT=<U-Boot tree> RKBIN=<rkbin checkout>
```

`rockchip.itb` builds each SoC's U-Boot from the tree, which must carry `patches/u-boot`'s `dtx`
command and `src/dtx` in its `lib/dtx`, packs them with their BL31s behind the router, and wraps
that in a FIT (`rockchip.its`) for the box's own SPL.

## The SoCs, `rockchip.conf`

One row a SoC whose DRAM starts at 0, where the router loads: its name, the four values its boot
core reads (`-` for one not compared), then its U-Boot defconfig and rkbin's BL31. A comment above
each row says whether it was read on a box or guessed from public data. Each route the packer takes
names its SoC, and one the config lacks is refused.

## The table, at `ROUTER_BASE + TABLE_OFFSET` (`table.h`)

| Part    | Holds                                                                         |
| ------- | ----------------------------------------------------------------------------- |
| header  | magic `TVBR`, the number of routes                                            |
| route   | the key, BL31 entry, U-Boot entry, its tree, segments                         |
| segment | load address, offset from the table, size                                     |
| data    | each BL31 `PT_LOAD` segment; U-Boot with its tree appended, as mainline's SPL |

The packer (`pack.c`) refuses two routes one chip would match, and a segment that overlaps another
of its route, the router's own image or the ATAGs the box's loader left at 2 MiB - 8 KiB.
