# RK35xx vendor kernel worklog

The vendor kernel, 6.1: its patches and fixes.

## 2026-11-25 — the watchdog at power-off

- next2's `watchdog-dw-wdt-stop-at-power-off.patch` ported to the vendor 6.1 `dw_wdt.c`, from
  `rockchip-linux/kernel` `develop-6.1`, as
  `patches/linux-rockchip/watchdog-dw-wdt-stop-at-power-off.patch` in `kernel/rk35xx.conf`: the same
  added lines; the vendor tree has the sys-off API and the optional `pclk`.
  `patch -p1 --dry-run -F0` against the fetched file: clean. Not yet built or tested on a box: the
  HK1's session was building vendor 6.1.
- Built in `kernel/rk35xx.conf` (12 patches) and installed on the 3518 with its own module packages:
  `systemctl poweroff`, then no answer for 328 s, where 6.1 answered again about 80 s after
  power-off before; the strip brought it back. lima loaded with no error and its devfreq present
  (`drm-lima-devfreq-rockchip-opp.patch`, until now tested on the HK1 alone).
- Installing the image reset the menu default to the newest kernel, next2: put back to 6.1 by hand.
- `display.py` reads each writeback format by its DRM layout: vendor 6.1 on the 3518 lists BGR888
  but writes RGB888's byte order, red and blue swapped; it failed before too, misread. next2 passes
  RGB888, ARGB8888, RGB565 and NV12, NV12 within a code of BT.601.
- `screen.py` at 4K on the 3518: vendor 6.1 captures 3840x2160 whole, and a capture now and then
  holds the frame before, the GPU's in one run, llvmpipe's in another (99.92 % of bytes the same
  over three frames that recolour every triangle). next2 captures at half and passes, twice.

## 2026-12-06 — warm reboots: the stranded box closed

- The todo's "a warm reboot strands a box" blamed a watchdog count carried over a reboot; no log
  shows one. The strands came from a box running its root from SD, the SD and SDIO cards failing
  their first init after a reboot, since fixed in the trees.
- The regression's reboot steps on the 3518, 3518D, M2 Plus, HK1 and R69, every kernel, 71 runs: 330
  warm reboots, 330 back.

## 2026-12-08 — the GPU after a kexec: Lima's MMU reset before its DTE test

- The HK1, 6.1.172 kexec'd into 6.12.69: `gpmmu dte write test fail`, error -5, no render node;
  binding again fails the same. `lima_mmu_init()` writes `DTE_ADDR` and reads it back before the
  MMU's first hard reset, in `lima_mmu_hw_init()`: the MMU is as the kernel before left it.
- `drm-lima-mmu-hard-reset-before-the-dte-test.patch`, on 6.1 and 6.12: the hard reset first. The
  same 6.12, the module rebuilt with it: Lima probes, `renderD128`, `glmark2-es2-drm` `build` 130
  fps on the Mali-450 by a synthetic screen. 6.1.172 kexec'd into 6.1.172: stock fails the same, the
  patched module probes, `renderD128`.
- The M2 Plus, next2 7.3.8 kexec'd into 6.1.172: stock fails the same, and so does the patched
  module: its hard reset reads `DTE_ADDR` 0, the test write still lost, as from an unpowered GPU.
  Not the power domain: the PMU reads it on and not idle. next2's tree gives the GPU `SRST_A_GPU`,
  which mainline Lima asserts on runtime suspend; 6.1's tree names no reset, so its Lima never
  releases it. Fixed on next2's side, below.

## 2026-12-08 — vendor writeback's 24-bit format as the byte order it writes

- The 3518, 6.1.172, `display.py --only writeback_formats`: `BG24` failed, red and blue exchanged;
  `AR24`, `RG16`, `NV12` passed. The engine's "BGR888" mode writes blue first in memory, DRM's
  `RGB888`, as mainline's table already lists it.
- `drm-rockchip-vop2-writeback-rgb888.patch`, on 6.1 and 6.12: `formats_wb` and the mode's mapping
  say `RGB888`. 6.1.172 and 6.12.69 rebuilt, each image entered by kexec: `RG24`, `AR24`, `RG16`,
  `NV12` pass.
