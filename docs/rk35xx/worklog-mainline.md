# RK35xx mainline worklog

The mainline kernel, next2: its patches, translation and tests.

## 2026-11-15 — next2 exploration

- A mainline 7.x `rk35xx-next2`, first tested on the H96 Max 3518.
- Candidate source: `zte-cloud-computer/w132d-linux-mainline`, commit
  `d9bfd153f813b7f35280db6d356ca35106d37577`, downloaded to `build/rebase/w132d-mainline`.
- Its rkvdec, thermal and display patches imported unchanged into `patches/linux/tvbian/rockchip/`;
  all apply to Linux 7.3.4.
- Its rkvdec patch selects the VDPU381 variant for RK3528's VDPU382: a candidate, not a verified
  hardware equivalence.
- `kernel/rk35xx-next2.*`: mainline's arm64 defconfig with only Rockchip among `CONFIG_ARCH_*`, plus
  an experimental fragment. The release planner discovers every kernel conf; this target is not
  release-ready.
- Config check 1 failed: built-in DWMAC under modular STMMAC; STMMAC enabled. Check 2: the
  regulatory key options need `CONFIG_EXPERT`; enabled. Check 3 passed.
- DT rebase toolkit: an explicitly invoked experimental vocabulary; one under the vendor source name
  would change every existing vendor-tree build.
- Mainline's power binding header is `rockchip,rk3528-power.h`; the vendor filename returned
  HTTP 404.

## 2026-11-15 — first mainline build and translation

- Linux 7.3.4 builds with the decoder, thermal and display patches: 606 s first, 42 s cached with
  the SoC descriptions and binding patches.
- Imported the candidate's SoC-only descriptions as a patch to `rk3528.dtsi`; its media, display,
  PHY and thermal bindings, then the SAI/PDM binding changes.
- The vendor kernel has no kexec support: no one-time kexec test.
- DT toolkit bugs: aliases before their targets disappeared; macro unit addresses did not match
  numeric ones, duplicating power domains. Fixed, with tests; all 165 pass, the H616 and GXL factory
  translations byte-identical.
- First binding validation: unconsumed vendor clock/OPP nodes, node names, missing audio fallback
  bindings, the vendor OTG supply spelling. Corrected.
- The translation report still lists unresolved blocks and policies: zero unknown tokens is not a
  completed port.

## 2026-11-15 — ready for the first boot

- Combined build passes: kernel, radio modules, metapackage. Log:
  `build/rebase/rk3528-next2-complete-build.log`.
- Binding validation reports only the board-compatible tuple:
  `build/rebase/rk3528-next2-dt-validate.log`.
- Test install beside the vendor kernels: a local-bottom initramfs hook restores the saved vendor
  menu; a systemd guard reboots an unconfirmed test after 180 s. Neither protects a hang before root
  mount.

## 2026-11-16 — First serial mainline boot

- The imported SRAM node has a label, so the translator merges the factory SRAM there: no duplicate
  `fe480000.sram`.

## 2026-11-16 — Post-mortem

- `research/rk3528-mainline/postmortem.md`: observed failures, recovery limits, agent omissions,
  proposed bring-up procedure changes. Root cause open: the PMU access trace is a failure site, not
  its cause.

## 2026-11-16 — Power-domain policy diagnostic

- Vendor 6.12 and mainline power-domain sources both use PMU ack offset `0x1120`; the vendor marks
  every RK3528 domain always-on, mainline does not.
- `pd_ignore_unused` skips only the late-init unused-domain pass, not every runtime shutdown.
- A diagnostic patch setting `GENPD_FLAG_ALWAYS_ON` on RK3528's domains reaches userspace where
  mainline's policy aborts in `genpd_power_off_work_fn`. The PMU fault's cause stays open.

## 2026-11-16 — SDIO diagnostics: the kernel side

- Config: tracing and dynamic debug, the missing font, lockup detectors, the zram baseline.
  Mainline's `CONFIG_BOOTPARAM_SOFTLOCKUP_PANIC` is an integer: `1`, not `y`. `CONFIG_ZRAM=m`
  removes the missing-`zram0` startup wait.
- Early root access for one boot: `systemd.debug_shell=ttyS0` with the serial getty masked.
- `pmdomain-clear-failed-clock.patch`: clear the failed `of_clk_get` entry before `clk_bulk_put`
  sees it. The deferred clock probe had tainted the kernel (512) and warned in `__clk_put`.
  `checkpatch.pl --strict --no-tree` on 7.3.4, with its spelling and const-struct tables, clean.
  With it: taint 0.
- `CONFIG_RESET_GPIO=m` makes the MMC power sequence pulse the enable during its off sequence
  (`pre_power_on`: `reset_control_deassert`, then `reset_control_assert`; `post_power_on` deassert
  about 12 ms later). `=n` makes the optional reset request return NULL and selects MMC's GPIO-array
  fallback. SDIO fails either way: the pulse was not the cause.
- Mainline has no RK3528 cpuidle driver.

## 2026-11-16 — SDIO found: the radio's PCM pins

- Mainline has no SAI0 node, so the translation dropped the factory SAI0, which feeds `bt_sco`, and
  its `i2s0m0` pins (GPIO3_B5–B7) kept their pull-downs. The four `i2s0m0` groups, bias off as
  factory, go in `sdio-pwrseq`'s `pinctrl-0`, in `build/rebase/prepare-next2-tree.py`.

## 2026-11-16 — next2: GPU, display, and a one-shot boot that works

- The one-shot hook never restored the vendor menu: klibc `mount` needs a device and a directory,
  and the initramfs has no `cp`. It remounts with `"$ROOT" "$rootmnt"` and copies with `cat`.
- `rockchip-drm` bound nothing: the translation drops the factory `display-subsystem` (no base
  node). Folded into `arm64-dts-rk3528-media-display.patch`, as upstream SoC dtsi files carry it.
- The GPU enabled without its OPP table, at the assigned 300 MHz.

## 2026-11-17 — glmark2 off a headless box: void

- Every `glmark2` score taken with no screen plugged in is void: the suite forced HDMI on without an
  EDID, so each kernel scanned out its fallback mode, next2 likely nothing; the near-doubling was
  memory bandwidth, not the GPU. dEQP stands: 832 passes on both kernels say next2 renders
  correctly, not faster.
- The `ACLK_GPU_MALI` 498 MHz choice rested on the void numbers.

## 2026-11-17 — gaps closed without a box, untested on one

- `media-rc-keymaps-r69-1.patch`: the R69-1's remote at NEC address 0x05; its factory table holds
  the M2 Plus remote's 22 command codes, every button the same key.
- `media-hantro-rk3528-bindings.patch`, `media-hantro-rk3528.patch`: the node is
  `"rockchip,rk3528-vpu", "rockchip,rk3568-vpu"`, as in Kwiboo's tree; the RK3528 variant caps VP8
  at 1080p, so a larger stream is refused, not decoded broken.
- `rockchip,disable-mmu-reset` on the decoder's IOMMU, as mainline's RK3576 has it: va-api saw
  `FORCE_RESET command timed out` at boot.
- The kernel builds; the three next2 trees are rebuilt and proven.

## 2026-11-17 — VP9 and PVTM, built, untested on a box

- VP9: patchwork series 1134753 (VDPU381 VP9, v1), patches 1–3 as written; 4/4 dropped, as its
  reviewers agreed. RK3528's match already points at the VDPU381 variant, so VP9 appears with no
  patch of ours. Applies on 7.3.4 over `media-rkvdec-rk3528.patch`; the kernel builds.
- PVTM: `cpufreq-rockchip-pvtm.patch` measures as the vendor does (CPU to 1608 MHz, rail to 900 mV,
  1.1 ms, the GRF count at 0x18), maps it by the factory's `rockchip,pvtm-voltage-sel` and names the
  bin's `opp-microvolt-L<n>` columns before cpufreq-dt; `rockchip,rk3528` joins cpufreq-dt's
  blocklist. The translation keeps the bin columns and, in the CPU table only, the measurement
  properties; `core_grf` at 0xff300000 is new in the dtsi patch, with its binding. The vendor's 10
  °C floor (`rockchip,low-temp-min-volt`) is not applied.
- An OPP row with no unit address met any mainline node of its name: the CPU's 600 MHz row met the
  GPU table's and was dropped. Rows now meet only their own table's.

## 2026-11-17 — the M2 Plus on the new kernel (va-api's run)

- The VDPU381 VP9 series drives the VDPU382 as it stands; `rockchip,disable-mmu-reset` clears the
  decoder IOMMU's `FORCE_RESET` timeout.
- PVTM driver: samples until two counts agree within 0.5%, no bin if they never do. Then report-only
  (`apply=1` to use it): it logs the count with the clock rate and the rail read back at the read,
  and the bin it maps to.
- CMA: `onbox.py` samples `/sys/kernel/debug/cma/*/used` every 50 ms through each regression step
  and appends `cma.peak.mib <peak> of <pool>`, failed past 90% of the pool.

## 2026-11-17 — PVTM matches vendor on the R69-1

- PVTM driver: sets exactly the measuring voltage, restores exactly the old one, and gives no bin
  when the rate or the rail reads back off it. The RK3528's point (1608 MHz, 900 mV) is unchecked.

## 2026-11-17 — the vocabulary: unresolved as the last resort

- The vendor codec, TVE and IOMMU nodes `enable` their mainline blocks; each next2 `board.patch`
  lost about 80 lines of status changes, DTBs byte-identical (the 3518D's TVE, enabled in its
  factory tree, is its board's own `disabled` now: no AV jack).
- Every other unresolved item checked against a 7.3.4 binding or a carried driver: `same` where
  mainline reads it (`opp-suspend`, `mali-supply`, `pa-ctl-gpios`, `tx_delay`, `snps,reset-*`,
  `rockchip,default-sample-phase`), `none` with its reason for vendor frameworks and tuning,
  `unsupported` for hardware with no driver here. Unresolved per board: 60–66 to 10–13.
- The trees gained `opp-suspend`, `mali-supply` and the codec's `pa-ctl-gpios` (GPIO0_A0, the analog
  amplifier the M2 Plus's tree had lacked).
- Wrong turn: mapping the BSP's `active` PWM pin state to `default`. The vendor applies it only once
  a channel runs, mainline at probe, so on the R69-1 PWM5 took the Ethernet LED's pin. It is `none`
  now.

## 2026-11-17 — the generator's conversions into dtxpy, batch 2

- The vendor's SAI, S/PDIF, RNG, display subsystem and simple cards map onto mainline's by
  compatible; SAI0, SAI1 and their cards (Bluetooth PCM, the microphone array) are unsupported:
  mainline's dtsi lacks them. The vendor's dwc3 wrapper and GRF go: mainline's nodes are flat.
- New conversions: `rk-sound-card` (the vendor's HDMI card as a `simple-audio-card`) and `pwm-ir`
  (the PWM-capture remote as `gpio-ir-receiver` on its pin).
- Each tree keeps what its vendor tree enables: the generator no longer disables TVE, the analog
  card, SAI2 or S/PDIF on a board without the jack. The 3518D gains TVE, analog, S/PDIF and the IR
  receiver; the M2 Plus and the R69-1 gain S/PDIF; the H96 Max RK3528 gains HS400.
- Every other change proven by `semdiff.py` against the previous build: no difference.
- A `wrapper` node action: the vendor's dwc3 wrapper goes and its child meets mainline's flat
  `usb@fe500000`, with the vendor's PHYs, role, speed and quirks. The 3518D gains USB3 as its vendor
  tree has it; the H96 Max RK3528 runs USB2-only at high speed, as its vendor tree does.
- `#cooling-cells` kept as the vendor writes it: CPU 0 and the GPU. The cooling map names CPU 0, the
  policy CPU; the generator's copies on CPUs 1–3 went.
- `init-voltage`: a rail with the vendor's `regulator-init-microvolt` is held there unless a
  consumer's OPPs scale it (`vdd_logic`; `vdd_gpu` where it is its own rail). `withhold`: a property
  dropped from mainline's node too, for the GPU's OPP table while GPU scaling is unproven. The four
  trees byte-identical to the generator's.
- Profiles hold only what the generator reads: model, compatible, keymap, the AIC8800 marker. The
  3518 has one again; the 3518D gains the keymap its factory remote address (`0x4040`) names.

## 2026-11-18 — MPEG-4 and H.263 on VDPU2, against MPP's own registers

- The back end (`media-hantro-vdpu2-mpeg4.patch`) on the private MPEG-4 controls (`linux-sunxi`
  `0422`, `0805`); FFmpeg `0048` hands a decoder that holds no CAPTURE buffer the VOP whole.
- First run: every picture ended `DEC_TIMEOUT` (`0x2001` in the interrupt register), all zero out.
- Ground truth from the vendor kernel:
  `echo 0x1004 > /sys/module/rk_vcodec/parameters/mpp_dev_debug` (`DEBUG_SET_REG` and
  `DEBUG_IRQ_STATUS`) logs every register MPP writes and each job's status, under
  `ffmpeg9 -c:v h263_rkmpp` / `mpeg4_rkmpp` on one clip. Against Hantro's `debug=64` register log
  the differences were the prefetch threshold (1, not MPEG-2's 8), the quarter-pel filter taps in 59
  and 153 (set for every picture), and H.263's VOP time resolution (30000, fixed in MPP).

## 2026-11-18 — the next2 generator's fixes into dtxpy

- A withheld `operating-points-v2` takes the cooling maps naming its node (`translate.py`,
  `unthrottled`): the GPU's map left the five trees' `board.patch`.
- `hdmi-ddc-i2c` (`conversions.py`, `also rockchip,rk3528-dw-hdmi`): dw-hdmi's DDC on the I2C
  controller whose pins are the HDMI group's, the group keeping CEC, the controller enabled; the
  three DDC hunks left each `board.patch`, the generator's comment on the pins left `board.dts`.
- Each step: retranslate, `board.patch` rewritten from the new translation to the same `board.dts`,
  `build-dtb.sh`, every DTB byte-identical. Left in `gen.py`: the radio's power sequence and reset
  (PCM pins, delay, Seekwave polarity), the AIC8800 MAC node, the board's own choices.

## 2026-11-19 — DDR rate changes: what vendor's kernel asks of BL31

Read from rockchip-linux/kernel develop-6.6 `drivers/devfreq/rockchip_dmc.c` (`rk3528_dmc_init`,
`rockchip_ddr_set_rate`); nothing run.

- SIP `0x82000008`, `smc(fid, arg0, arg1, cmd)`: `GET_VERSION` (`0x08`, needs `>= 0x100`), then
  `SIP_SHARE_MEM` (`0x82000009`, 2 pages, type DDR) mapped non-cached and zeroed, the `complete` IRQ
  (GIC SPI 17) written into the page, `INIT` (`0x00`), `GET_FREQ_INFO` (`0x0e`): BL31 lists the
  trained rates, which replace the DT's.
- A change fills `hz`, `lcdc_type`, `vop_scan_line_time_ns` and both wait flags, then `SET_RATE`
  (`0x01`); on `-6` it waits up to 85 ms on the IRQ, whose handler calls `POST_SET_RATE` (`0x09`).
  No timing parameters pass on RK3528.
- `center-supply` is `vdd_cpu`, shared with the CPU and GPU; every factory DMC OPP needs 900 mV,
  mainline's CPU and GPU OPPs reach 875 mV.
- Mainline lacks `GET_VERSION`, `POST_SET_RATE`, `GET_FREQ_INFO` and `SIP_SHARE_MEM`; `rk3399_dmc`
  uses the old register API. `rockchip-dfi.c` has no RK3528: its DDR type sits in PMUGRF
  `0x248`/`0x24c` (`0xff370000`), one channel; mainline knows no DDR3 or DDR4 there.
- Load-based scaling hung the M2 Plus on vendor (2026-11-06): change the rate on status, not load.
  The 3518D's loader trains 666 MHz (LPDDR3), the M2 Plus's 786 MHz (DDR3).

## 2026-11-19 — AFBC from rkvdec to the VOP: where each end stands

Read from MPP develop, vendor 6.1 and mainline 7.3.4; nothing run.

- VOP: mainline VOP2 scans out AFBC `YUV420_8BIT` and `YUV420_10BIT` on Cluster windows
  (`formats_cluster`, `format_modifiers_afbc`, `WIN_FEATURE_AFBDC`). Our RK3528 Cluster0 lists
  `formats_cluster` with linear `format_modifiers` and no `WIN_FEATURE_AFBDC`. Vendor's RK3528
  Cluster0 uses `rk3568_cluster0_afbc` at the RK3568 offsets, with `format_modifiers_afbc_tiled` and
  `WIN_FEATURE_AFBDC`.
- Decoder: MPP's VDPU382 HAL sets `reg012.fbc_e`, both horizontal strides to the header stride
  `/ 16`, and `reg020` to the payload offset `/ 16`, where `reg020` holds `y_virstride` linear. The
  header stride is `ALIGN(width, 64)`; the payload starts at
  `ALIGN(hdr_stride * (ver_stride + 64) / 16, 4K)`; the picture starts 4 lines down
  (`offset_y = 4`). With FBC on, MPP sizes an `RCB_FBC_ROW` row buffer and HEVC's filter column
  buffer from `filterd_fbc_on`. Mainline's `rkvdec-vdpu381-regs.h` already has `fbc_e`,
  `reg014_fbc_param_set` and the stride registers.
- V4L2: Cedrus already carries AFBC as `V4L2_PIX_FMT_YUV420_8_AFBC_16X16_SPLIT` (`AS12`) and the
  10-bit `AS01` (`patches/linux/libreelec/allwinner/0058`), and FFmpeg's `0018` asks a v4l2request
  driver for its AFBC format through the device option `afbc`. Rockchip's decoder writes AFBC 16x16
  sparse, not split (`0025` exports vendor's frames with `BLOCK_SIZE_16x16 | SPARSE`), so rkvdec
  needs sibling sparse formats beside Jernej's, offered after NV12 so a client composing with the
  GPU (lima samples no AFBC) never gets them unasked; `0018` maps each to its modifier.

## 2026-11-19 — the CPU clock is not its request on next2

- Method: `perf stat -e cycles,task-clock` on a pinned busy loop, the rate pinned by
  `scaling_min_freq` and `scaling_max_freq`. Each board's rates are in its worklog.
- BL31 takes and reports every rate: SCMI `CLOCK_RATE_SET` and `GET` on clock 0x15, flags 0, the
  same messages on both kernels. `core_grf` 0x14 and 0x18 read the PVTPLL's rate in MHz: the core
  runs off the PVTPLL from 816 MHz up, and at a given ring setting (`core_grf` 0x04) its rate
  follows the chip and the rail.
- The vendor's OPP code asks BL31 about each PVTPLL (`SIP_PVTPLL_CFG` 0x82000029, `GET_INFO`) before
  measuring the PVTM, and gives it the bin (`VOLT_SEL`). Both calls made from next2's PVTM driver:
  not kept. The factory trees carry no `rockchip,pvtpll-table`.
- The cause: the PWM regulators' pins were never muxed. The vendor names a PWM's pins `active`
  (`pinctrl-names = "active"`), and the translation dropped every `active` state, to keep an unused
  channel off a shared pin (PWM5 against the R69-1's Ethernet LED). With the CPU pinned at one ring
  setting, the GPU at 800 MHz raising the shared rail from 900 to 964 mV left the CPU at 1598 MHz:
  the rail sat at its power-on voltage on every next2 board. The translation now takes a PWM's
  `active` pins as its default where another node uses it (`state active used-as default`): the M2
  Plus's PWM0, 1 and 2, the RK3518 boards' PWM1; the R69-1's PWM5 stays off. `BOARD_PVTM=off`
  removed from the M2 Plus and the H96 Max RK3528.
- Vendor 6.12 and next2 give a chip the same clock for the same voltage (3518 against 3518D): next2
  drives the rail as vendor does.
- The RK3528 translation conf, re-read rule by rule against a runtime diff on the 3518D: stock's
  `pinmux-pins`, `gpio`, `regulator_summary` and `clk_summary` against next2's.
  `translate.py --report` now lists each `none` drop on an enabled node, which it had dropped
  unreported.
  - Pins: the HDMI DDC pins as I2C2, the IR pin as a GPIO and the eMMC pins claimed are the
    conversions; the FEPHY LED pins are unmuxed on the 3518D, which has no PHY fitted
    (`cannot attach to PHY`), and muxed on the M2 Plus, its PHY bound to the RK3528 FEPHY driver.
  - GPIOs, regulators and clocks match stock, but for the moment's state: CPU and GPU rate, the
    audio MCLK, and the GMAC clocks running with no PHY. The codec clocks are mainline's assigned
    300 and 340 MHz, the vendor's `normal-rates`.
  - `mbist-vmin`: the vendor raises an OPP under `mbist-vmin[index - 1]`, the index from OTP byte 9
    (CPU bits 0-2, GPU 3-4, logic 5-6). Byte 9 is 0x29, index 1 for each, on the 3518D, 3518, M2
    Plus and R69-1: floors 825, 825 and 850 mV, at or under every applied OPP. `opp-info` is zero.
  - `rockchip,grf`: the vendor gives it to 15 blocks; its CRU, GPU, codec, DFI and Wi-Fi drivers
    never read it, VOP2 only to invert RGB and BT.656 clocks. The codecs' `grf-mem-*`, which only
    stock's 6.1.118 Android kernel reads: rkvenc's 0x20010 already reads 0x21, VDPU2's 0x40034 and
    RGA/VDPP's 0x600e0 read 0 on next2 where stock writes 0x0f04 and 0x0ff1/0xf004.
  - The DMC's `leakage-voltage-sel` picks a column its table does not have. The GPU's
    `simple-power-model`: next2's IPA runs on the GPU's `dynamic-power-coefficient`. The OTG
    controller's `extcon`: host only on both. `pm_qos`: in mainline's dtsi.
  - Left as gaps: the PHY's temperature RX switch (`rockchip,thermal-zone`), the suspend firmware's
    config (`rockchip,pm-rk3528`), HDMI audio's computed CTS and always-on SAI clocks, the GPU bus's
    scaling. The DFI rule said unsupported; the next2 dtsi has it.
- Every `unresolved` and `dormant` entry in the RK3528 translation decided; the five boards' reports
  list none. The trees change only by `hpd-gpios`.
  - `hpd-gpios` kept: the RK3528 HDMI pad senses no hot-plug, and next2's driver mirrors this GPIO
    into the VO GRF sink-detect bit, holding its output bit set so the pad's input works.
  - `rockchip,use-v2-tuning` dropped: the vendor's v2 tuning keeps the bootloader's sample phase,
    then tries four coarse phases, then falls back to the full sweep mainline always runs.
  - `wlan-platdata`, `bluetooth-platdata` dropped: the vendor rfkill driver's lines. Wi-Fi's host
    wake serves suspend only; SDIO interrupts in band. The AIC8800's Bluetooth needed neither reset
    nor wake on the H313; on the RK3528 boards untested.
  - hwspinlock, mailbox and secure OTP dropped, disabled on every board; HDCP2 and the SCO codec
    unsupported; the ES7243 array dropped, its I2C bus disabled on every board.
- The next2 generator's edits now in the translation, each read from its vendor node: the FIQ
  debugger's console as uart0 on its pins (`console`); the template's LED names as roles
  (`led-roles`); its volume-up ADC key as the recovery button (`adc-recovery`); the Seekwave reset
  in the SDIO power sequence's polarity (`shared-reset`); vendor SAI0's pins in the power sequence,
  where the vendor enables SAI0 (`radio-pcm`). `board.patch` keeps the board's own: model,
  compatible, keymap, the watchdog, the measured 200 ms power-off and the AIC8800 MAC node. The
  generator is gone. The three Seekwave boards' DTBs are unchanged.
- The generator had copied the Seekwave boards' radio fixes onto the AIC8800 boards: `i2s0m0` pins
  in the power sequence where the R69-1's vendor SAI0 names `i2s0m1`, disabled, and stock leaves
  GPIO3_B5–C0 unclaimed; and the M2 Plus's measured 200 ms power-off. Both gone from the R69-1 and
  H96 Max RK3528 trees, untested on either box.
- HDMI pixel clocks off the PHY's table: next2's inno PHY took only its table's 99 rates, so a 3:2
  panel's native DTD, 2256x1504 at 235.7 MHz, never reached the mode list. Vendor 6.1 runs it:
  `clk_hdmiphy_pixel_io` 235700000, from `phy-rockchip-inno-hdmi-phy.c`'s PLL search
  (`inno_hdmi_phy_pll_cal`), a driver next2 does not carry.
  `phy-rockchip-inno-hdmi-rk3528-scaled-pre-pll.patch`: a rate off the table takes the dividers of
  the nearest entry whose TMDS clock is its pixel clock, the VCO scaled through the fractional
  feedback divider, inside the VCO range the table's entries span; 235.7 MHz from 234.59's chain at
  a 1885.6 MHz VCO.
- HDMI audio silent on next2: mainline's SAI sets its slot width to the sample's (16 bits, a 32 fs
  bit clock), the vendor's never changes it from 32 (64 fs), which the HDMI controller's I2S takes
  (`AUD_INPUTCLKFS` 64 fs). `rk-sound-card` now writes the CPU DAI's two slots 32 bits wide; no CTS
  patch needed.
- next2 in the release, beside the vendor kernels, opt-in as next is: a board with a `next2/` tree
  ships it as `/usr/lib/tvb/board-next2.dtb`, and its kernel hook links
  `/usr/lib/tvb/fdt/<version>/board.dtb` to that tree for a `*-next2` kernel, to `board.dtb` for any
  other; u-boot-menu's per-version `U_BOOT_FDT_DIR` gives each entry its link. One command line for
  every kernel: next2's `cma=128M` and its `ttyS0` console, which the vendor kernels skip. The
  release already publishes `linux-image-tvb-rk35xx-next2` and its modules. U-Boot 2026.10 follows
  ext4 symlinks.

## 2026-11-20 — the GPU's clock and throttling, vendor against next2

- Every next2 soak and test result so far is void on the owner's word; every RK3528/RK3518 box is
  back on vendor 6.1 by default.
- Our vendor tree names lima's `core` and `bus` both `aclk_gpu_mali`, the CRU's 500/300/100/24 MHz
  mux; the factory tree runs the GPU on the SCMI clock, as next2 does.
- The factory's own PVTM and `mbist-vmin` selection lands on next2's voltages.
- Thermal: the factory's 95 °C trip only switches `power_allocator` on; cooling is bound to the 110
  °C `target`, so neither kernel throttles below it. The gap: lima registers its cooling without an
  energy model, so the allocator budgets only the CPU. The factory gives the GPU a
  `simple-power-model`, `dynamic-coefficient = <724>`, which the conf dropped while saying mainline
  takes the GPU's `dynamic-power-coefficient`: no rule wrote it.
- Changed: `conversions.py` `gpu-power`, the conf's `node simple-power-model gpu-power`, every
  RK3528/RK3518 `next2/board.dts` (`dynamic-power-coefficient = <724>`, each from its own factory
  tree), and `drm-lima-devfreq-cooling-energy-model.patch` (`devfreq_cooling_em_register`, as
  panfrost and panthor), checkpatch `--strict` clean. The reset itself stays open.

## 2026-11-20 — the RK3528 datasheet against next2

Read: "RK3528 Datasheet", Rev 1.4, © 2025 Rockchip, pages 6-15 (features), from
`https://rockchip.fr/RK3528%20datasheet%20V1.4.pdf`, a host not confirmed as Rockchip's own.

- Against next2 it adds VC-1 (SP, MP, AP to 1080p60), H.264 MVC, H.264 4:2:2 and 4:0:0 output, JPEG
  decode to 8176x8176 with ROI, the VOP's HDR10, HLG, SDR2HLG and HDR Vivid, Esmart's 4 regions,
  Cluster rotation, SAI3's 8 channels to HDMI, S/PDIF and CVBS cable detection: each a row in
  `docs/todo/rk35xx.md`.
- It rates the encoder at 1080p60 (H.264 HP@L4.2, HEVC Main@L4.1) and the decoder at 4Kx2K@60; it
  lists neither VP8 nor VP9.

## 2026-11-21 — the patched next2 under the soak

- With `drm-lima-devfreq-cooling-energy-model.patch` and the GPU's coefficient, the M2 Plus's 1800 s
  soak completes with no reset; from 95 °C the allocator throttles the GPU and the CPU.

## 2026-11-21 — next2 on the boards' own `cma=16M`

- `BOARD_CMA=128M` in each `next2/board.conf` sized the pool for a display without its IOMMU. With
  the VOP behind its IOMMU, the full regression on next2 peaks under 3 MiB. `BOARD_CMA` and
  `package/board.sh`'s substitution are gone: next2 boots with each board's `cma=16M`, as the vendor
  kernels do. The H96 Max RK3528's next2 peak is unmeasured.

## 2026-11-21 — a mainline board as the next2 view's base

- The next2 views sit over `rk3528.dtsi` and run 911-1134 lines. Over each of mainline v7.3.4's
  RK3528 boards (ArmSoM Sige1, HINLINK H28K, NanoPi Zero2, Radxa E20C, ROCK 2A, ROCK 2F), set as
  `BOARD_KERNEL_DTB_UPSTREAM` on the M2 Plus's `next2/board.conf`, `upstream.py --prove` fails
  alike: the view drops the base board's `vcc_3v3` and `rgmii_phy`, which its PCIe, Ethernet, EEPROM
  and a regulator still name, and `dtc` stops. The vendor views over `rk3518-evb1-ddr4-v10.dts`
  prove.
- `upstream.py` fixed, with a test each: a deletion cascades until no reference dangles, across
  parents and into nodes off in both trees; an added node the base still points to is kept, as the
  M2 Plus's `rgmii_phy: phy@1` under the disabled `gmac1`, which the base's `phy-handle` names.
- Every RK3528 board then proves as the M2 Plus's base: Sige1 1162 lines, NanoPi Zero2 1139, H28K
  1131, E20C 1132, ROCK 2A 1126, ROCK 2F 1116, against `rk3528.dtsi`'s 1134. The view is the box's
  own rails, keys, LEDs and sound (380), the vendor's per-bin OPP tables (261), its pins (59) and
  OTP cells (44), none of which a router or SBC carries; next2 stays on `rk3528.dtsi`. Every other
  board's view regenerates byte-identical.

## 2026-11-21 — Bluetooth on next2, and what the translator dropped

- `kernel-rk3528-vendor-6.1.translate.conf` dropped `bluetooth-platdata` as `none`, so nothing
  powered the AIC8800's Bluetooth or bound `hci_h4`. The `rk-bluetooth` conversion puts a serdev
  `bluetooth` node on its UART, with the reset (other polarity) and wake lines; each board's patch
  adds `compatible` and `max-speed`.
- Sweep of every `none` across the seven RK3528/RK3518 factory trees: 56 drops. `wlan-platdata` also
  dropped `WIFI,poweren_gpio` and `WIFI,reset_gpio`, the chip's power line, noted only for its host
  wake. The `rk-wlan` conversion adds them to the SDIO power sequence's `reset-gpios`, once: the
  HK1's hand-written `RK_PB2` hunk goes, its tree byte-identical; the X88 Pro 13 gains
  `<&gpio1 RK_PA6 GPIO_ACTIVE_LOW>`, untested on the box.
- Parity: `box.py` records each device class's count and names, and the report fails a kernel with
  fewer than the board's own. next2 lacked `CONFIG_MEDIA_CEC_RC` (the CEC remote's input), now set
  and `dw_hdmi` registers; the IR is `gpio_ir_recv` on next2, the same receiver; the CEC and
  Bluetooth wake keys, the HDMI jack and DDR's cooling device are todos.
- CI: 8 caches at 1G; the Amlogic two at 0.97 GiB each.

## 2026-11-22 — translation rules from the HK1

- `amlogic,fd628_dev` joins the front-panel `unsupported` rule; `amlogic,dummy-battery` and
  `-charger` are `none`, no 6.1 driver binding them; `cec-enable`, `num-slots` and `supports-emmc`
  are `none`, no mainline reader. Every RK3528 next2 DTB regenerated byte-identical.
- `cec-enable`: in the vendor kernel only the RK628 bridge drivers read it; both kernels' `dw-hdmi`
  register CEC when the block's `HDMI_CONFIG0_CEC` bit is set (mainline `dw-hdmi.c` line 3573).

## 2026-11-22 — the same planes on both kernels

- The vendor driver types RK3528 VOP2 as VOP3 and ignores `rockchip,plane-mask`: each plane's ports
  are its window table's `possible_vp_mask`. Esmart0, Esmart1, Cluster0 VP0; Esmart2 VP0 and VP1,
  `DRM_PLANE_TYPE_CURSOR`; Esmart3 VP1, primary. `esmart_lb_mode` `02` feeds Esmart0 (4K), Esmart2
  and Esmart3 (2K); the vendor registers no plane for Esmart1.
- Next2 hard-coded `02`, offered Esmart1 unbuffered, kept Esmart2 VP1-only, and registered no cursor
  plane: mainline VOP2 types none on any SoC.
- `drm-rk3528-vop2-esmart-lb-mode.patch`: the split from the tree's `esmart_lb_mode` or
  `rockchipdrm.esmart_lb_mode`, `02` without either; Esmart windows it leaves unbuffered not
  registered. A `u8` mask dropped Esmart2 and Esmart3, whose IDs pass bit 7: `W=1` caught it.
- `drm-rk3528-vop2-cursor-plane.patch`: the vendor's table, Esmart2 a cursor plane on VP0 and VP1,
  Esmart3 VP1's primary. Composite's desktop moves to Esmart3, which showed black on next2.
- The vendor kernels take `rockchipdrm.esmart_lb_mode` over the tree's value. The translator keeps
  `esmart_lb_mode`; every next2 board patch sets `02`, each DTB's only change.
- Built: 6.1, 6.12, next2; checkpatch clean. The 20:42 regression, the 3518, 3518D and R69-1 on all
  three kernels: HDMI's planes alike everywhere, primary, overlay and cursor.

## 2026-11-22 — the front panel's bus, translated

- `panel-bus`: a vendor front-panel node, `rockchip,fd655_dev` or `amlogic,fd628_dev`, becomes
  mainline's `i2c-gpio` bus `i2c-display` on its clock and data pins, open drain. The chip and its
  digit map stay in each board's patch: no vendor node carries them.
- The HK1's next2 tree came out identical to its hand-written bus; its patch and the H96 Max
  RK3528's now add only `display@24`.

## 2026-11-24 — next2: Bluetooth's RTS, and the datasheet's blocks

- `rk-bluetooth` adds the vendor Bluetooth node's pin state, its RTS, to the UART's own. On the
  R69-1 and the HK1, 7.3.5: pin 98 owned by `ffa00000.serial` in `uart2m0-rtsn` (before: unclaimed),
  `hci0` powered, a 60 s scan found 39 and 33 devices, no pin-claim error. The Seekwave boxes' trees
  are unchanged.
- The datasheet's blocks on the R69-1's next2: `rockchip-rng` the current hwrng; V4L2's JPEG
  decoder, IEP2, VDPP, RGA, `rkvenc`, `rkvdec` and the Hantro decoder; both SAIs, S/PDIF, the analog
  codec, TSADC and the PWMs bound. The crypto engine has no driver.
- The analog codec at the datasheet's rates: 8, 16, 32, 44.1, 48 and 96 kHz open as asked; 12 kHz
  opens 11.025, 24 kHz opens 22.05. Next2's driver lists `SNDRV_PCM_RATE_8000_192000`, as the
  vendor's does.

## 2026-11-24 — next2's Bluetooth UART with its RTS

- `rk-bluetooth` adds the vendor Bluetooth node's pin state, its RTS, to the UART's `pinctrl-0`;
  next2's H4 driver turns on flow control, which had no RTS pin. Trees changed: the HK1, the R69-1
  and the H96 Max RK3528, one line each; the 3518s' and the M2 Plus's vendor node is disabled.
- On 7.3.5, the HK1 and the R69-1: GPIO3 A2 (pin 98) `MUX UNCLAIMED` before, `ffa00000.serial`,
  group `uart2m0-rtsn` after; `hci0` powered, a 60 s scan finding 33 and 39 devices.
- Idle on the R69-1, 20 s, nothing running: vendor 6.1 spends 93% at 1200 MHz; next2 7.3.5 100% at
  1416, under `ondemand` and `schedutil` both. Neither has a cpuidle driver: the factory gives CPU0
  and CPU1 the disabled `cpu-sleep0`, which `cpuidle-psci` cannot register, and the vendor binds
  none either.
- The PVTM bin decides it, and this chip sits on the bin 4/5 line (1544/1545): 6.1 read 1541 (bin 4)
  and 1557 (bin 5) on two boots, next2 1554 to 1556 (bin 5). On bin 4, 1200 MHz costs the energy
  model 168603 against 1416's 173129 and is used; on bin 5, 1648 against 1646, so 1200 is marked
  inefficient and skipped, on either kernel. Next2's measurement and table match the vendor's.
- DDR on the R69-1: next2 decodes 300 frames of 4K60 HEVC in 3.57 s (84.1 fps) at 780 MHz under
  `performance`. `simple_ondemand` hung the box within seconds, watchdog reset. One step at a time
  under `userspace`: 780 → 528 MHz holds; 528 → 324 hangs. Vendor 6.1, same box, steps 780 → 528 →
  324 → 780 and stays up; its default governor is `dmc_ondemand`, not `performance`.
- One next2 boot hung within a minute at idle, before any DDR change, with nothing logged; the next
  idled 5 minutes clean. Not reproduced.
- The first DDR change after boot always holds, up or down (780 → 528, 780 → 324); the second always
  hangs (528 → 324, 324 → 780). The first took 6 ms and the completion IRQ (GIC 49) never fired:
  `set_rate` compared `(long)res.a1` with `-6`, and BL31's 32-bit `-6` reads `0xfffffffa` as a long,
  so "pending" was never seen, no `POST_SET_RATE` was sent, and the firmware was left mid-change.
  The vendor compares `(int)res.a1`; `devfreq-rk3528-dmc.patch` now does.
- On next2 7.3.6 with the cast corrected: six spaced changes in a row hold, all three rates, 5–7 ms
  each, the completion IRQ never raised, so the firmware never answered "pending" and the cast was
  not what the 7.3.5 build lacked. `simple_ondemand` under the 4K60 decode still hangs the SoC, with
  nothing in pstore. The vendor scales by system status (`dmc_ondemand`), not by polled load.
- Decode against FFmpeg's software, R69-1, next2 7.3.6: H.264 4:2:2 (High 4:2:2) and 4:0:0
  (`chroma_format_idc` 0), 10 frames each, bit-exact in every plane, `rkvdec` 10 interrupts each.
  JPEG on `ff870000.video-codec`: 4:0:0, 4:2:0 and 4:1:1 at 77–78 dB luma, 8176×8176 at 78 dB,
  8192×8192 at 80 dB; 4:2:2, 4:4:0 and 4:4:4 fail `capture: driver decode error` with no interrupt.
- `rkjpegd` converts every colour JPEG to NV12 in the hardware (`YUV_OUT_FMT_NV12`). Against
  FFmpeg's decode subsampled the same way, nearest-neighbour: 4:1:1, 4:2:2 and 4:4:4 (libjpeg's) at
  77 dB luma, 44/43 dB chroma; 4:2:0 at 78/75/76 dB. `v4l2_jpeg_parse_header` refuses 4:4:0 and
  FFmpeg's 4:2:2 (luma 2x2, chroma 1x2), `-22`, so those decode in software.
- Encode ladder, R69-1, next2 7.3.6: H.264 passes to 8192x8192 (48 dB luma), HEVC to 4096x2304, and
  HEVC 4096x4096 is refused by the driver's 5120x2880 cap. The 8192x8192 H.264 that failed before
  was the OOM killer: FFmpeg queues 16 raw frames, 1.6 GB, on a box with 1.5 GB. `video.py` now
  gives a V4L2 encoder a queue of 4.
- 10-bit encode input: the VEPU540C takes none. MPP's `vepu5xx_yuv_cfg` maps every 10-bit format to
  `VEPU5xx_FMT_BUTT`. Its `src_cfmt` does take BGRA8888, BGR888, BGR565, YUYV, UYVY, 4:0:0, and
  4:2:0, 4:2:2 and 4:4:4 planar and semi-planar; next2's `rkvenc` offers NV12 and NM12 only
  (`v4l2-ctl --list-formats-out`, R69-1).
- MPEG-4 VOP with `vop_time_increment_resolution` 0, sent by a raw request-API client (FFmpeg's
  parser rejects it first), R69-1, next2 7.3.6: both buffers come back `ERROR`, no VDPU2 interrupt,
  and an MPEG-4 decode after it matches software at 71 dB. The request itself never completed: the
  refusal returned after `hantro_start_prepare_run` without `hantro_end_prepare_run`, leaving its
  controls pending. With the patch completing it before refusing, the request completes, both
  buffers `ERROR`, and the decode after still matches at 71 dB; AIC8800 Wi-Fi up on the rebuilt
  modules.
- rkvenc's WARN on a failed `start_streaming` (`videobuf2-core.c`, `done_list` not empty), R69-1,
  next2 7.3.6: tripped by an H.264 encode at 32x64, which the driver refuses; 16384x8640 is now
  refused at `S_FMT` and never reaches it. In separate header mode, `buf_queue` completed a CAPTURE
  buffer with the parameter sets while vb2 queued the waiting buffers ahead of `start_streaming`.
  `media-rkvenc-header-after-start.patch` hands them out after a successful `start_streaming`: two
  refusals log no WARN, and the H.264, HEVC and MJPEG ladder passes as before.
- `video.py`'s encode ladder had never timed H.264 or HEVC here: in separate header mode the
  parameter sets come out as a packet of their own, 61 for 60 frames, and the timing wanted an exact
  count. With that packet allowed, R69-1, next2 7.3.6: H.264 134 fps at 720p, 60.5 at 1080p, 17 at
  2160p; HEVC 157, 72 and 20. Past a size too slow to play, the ladder now climbs on untimed to the
  size limit, and a pass with no rate counts as neither playable nor faster than the CPU.
- Size caps measured past 1920x1088, R69-1, next2 7.3.6 with the caps lifted to 4096x2304 in a
  throwaway build. VDPU2: MPEG-1, MPEG-2, MPEG-4 and VP8 decode at 5–20 dB past 8160 macroblocks
  (2560x1440, 3840x2160, 2048x2048, 1920x1200, 1600x1600, 1920x1920, 1920x2160), with interrupts and
  no faults; 1080x1920, the same 8160 macroblocks, decodes right (MPEG-2 72.7 dB, VP8 bit-exact).
  The hardware's limit is the area, not each side. VDPP: 3840x2160 page-faults `ff860800.iommu` at
  iova 0, its `FORCE_RESET` times out, and VDPP and IEP2 then output nothing until a reboot. Both
  caps stay. IEP2 was not tried: its 1920x1088 already takes 1080i, the largest interlaced picture.
- VDPP at 1:1, 1920x1080 and 1920x1088 NV12, four runs each: output identical to the input. An
  earlier run scoring 29.8 dB on alternate runs, and 2560x1440 at 5.8 dB, came from a script whose
  FFmpeg read the script itself from stdin (`sh -s` without `-nostdin`).
- OTP `opp-info` (CPU 0x32, GPU 0x38, DMC 0x3e, 6 bytes each, from the factory tree's cells), read
  from `/sys/bus/nvmem/devices/rockchip-otp0/nvmem`: all zero on the R69-1, the H96 Max 3518D and
  the M2 Plus.
- DDR rate changes, R69-1, one test a boot, each step logged and synced first. next2 7.3.6: ten
  steps 1 s apart under a 4K60 HEVC decode hold; 324 MHz held 60 s holds; `simple_ondemand` polling
  the DFI, pinned at 780 or at 324 MHz for 60 s, holds; steps 0.5 s apart hang the SoC within eight,
  with cpufreq pinned too; `simple_ondemand` over all three rates hangs within seconds of its first
  change. Vendor 6.1, `userspace` governor: one run took steps 0.5 s, 0.2, 0.1, 0.05 s apart and
  back to back; a second hung in the 50 ms round. Changes close together hang the firmware or the
  controller on both kernels. The vendor tree scales by system status only
  (`auto-freq-en = <0x00>`), never by load; next2's default `performance` never changes the rate.
- The vendor never changes the DDR rate in use: its tree gives `dmc_ondemand` one status rate,
  `NORMAL`, and no load scaling (`auto-freq-en = <0x00>`). The M2 Plus on vendor 6.1 after 8 h 56
  min: `trans_stat` 0 transitions, 786 MHz throughout, `system_status` 0x801. next2's `performance`
  holds the top rate the same way; nothing more to port.
- Crypto: the RK3528's block is Rockchip's `crypto-v4` (`crypto@ffc40000`); mainline's
  `rk3288_crypto` takes only the RK3288, RK3328 and RK3399 blocks. The A53s carry
  `aes pmull sha1 sha2`, and vendor 6.1 serves AES and SHA-256 from them (`*-ce` drivers), not the
  block.
- Plane rotation by writeback (`display.py`'s new `rotation` check), R69-1, next2 7.3.6: the Esmart
  planes offer `reflect-y` and mirror right; Cluster0 offers `reflect-x` and `reflect-y`, took both
  on a linear buffer and showed it unmirrored, its mirror bits being the AFBC decoder's
  `ROTATE_MODE`. `drm-rockchip-vop2-cluster-mirror-afbc-only.patch` refuses them on a linear buffer:
  both refused, every other transform as before. A reflection is sent with `rotate-0`, as DRM wants
  one rotate bit.
- HDMI audio plug state on next2: `hdmi-codec` reports no jack unless the card hands it one, and
  `simple-card` made jacks for aux devices only. With `asoc-hdmi-codec-jack-type.patch` and
  `asoc-simple-card-link-jacks.patch`, R69-1, next2 7.3.6: card `rockchip,hdmi` has
  `hdmi-audio-codec.4.auto-jack Jack` and the input device
  `rockchip,hdmi hdmi-audio-codec.4.auto-jack`; with no screen it reads off. A forced connector runs
  no detection, so `dw-hdmi` never reports a plug through it: the on state needs a screen on a next2
  box.
- VDPP fault recovery, throwaway build with VDPP's cap at 4096x2304 and a job watchdog, R69-1:
  3840x2160 finished, garbage, no fault; 4096x2304 ended in an error interrupt
  (`job failed, status 0x20`), the soft reset reported done, yet `ff860800.iommu` went on faulting
  (333 lines) and its `FORCE_RESET` and stall requests timed out; every job after wrote nothing. The
  watchdog never fired, so it was not kept. Recovery needs the IOMMU reset with the engine's, as
  MPP's `mpp_iommu_refresh` does; the cap refuses the only trigger known.
- Rotation on vendor 6.1, R69-1: Cluster0 offers `reflect-x`, `reflect-y`, `rotate-90` and
  `rotate-270`; on a linear buffer `reflect-y` shows right, the other three are refused. The vendor
  writes a linear buffer's vertical mirror to `CLUSTER_WIN_CTRL0` bit 21 and an AFBC one's to
  `AFBCD_ROTATE_MODE`; mainline writes only the latter, so next2 refuses both reflections there.
- Integration coverage for this round, run on the R69-1: `video.py` decodes H.264 4:2:2 (bit-exact)
  and 4:0:0 (55 dB, x264's full range taking another swscale path), JPEG 4:0:0, 4:1:1, 4:2:2 and
  4:4:4 from `cjpeg` (78–79 dB); its `refusal` suite (the zero-resolution VOP, H.264 at 32x64) and
  `convert` suite (VDPP and RGA: 1:1 exact, scales 45–51 dB) pass. `box.py`'s `ddr.governor`,
  `ddr.transitions` and `audio.<card>.hdmi-jack` read `performance`, 0, `off disconnected` on next2
  and `dmc_ondemand`, 0, `off disconnected` on vendor; `display.py`'s `rotation` passes on both.
- Composite on next2: `display.py composite` sets PAL and NTSC but the writeback is black, as in the
  2026-11-22 regression on the 3518 and 3518D; it broke when the cursor plane took Esmart2 and left
  VP1 Esmart3. Esmart3 written into VP1's mixer slot 1 (`0xff1f`) instead of slot 0, a throwaway
  build on the R69-1: still black, so the slot is not the cause.
- The R69-1 left unbootable: an edit of `/boot/extlinux/extlinux.conf` through an `awk` program that
  failed to parse truncated the menu before a reboot. Its copy is at `/var/tmp/extlinux.before` on
  the eMMC root; the way back is a TVBian SD card, the SPL taking the card's U-Boot first.
- Line buffer split `02` on the RK3528, measured: with every Esmart registered, Esmart0, Esmart1 and
  Esmart2 each scan out their fill by writeback on HDMI, and Esmart3 on composite stays black; split
  `03` (2K each) shows composite through Esmart3. The vendor's generic table, which has split 2 drop
  Esmart1, is wrong for this chip; vendor 6.1 shows composite in `02` through Esmart2. The lb-mode
  patch now registers Esmart0, 1 and 2 in `02`, and the cursor patch gives VP1 Esmart2 as its
  primary there, Esmart1 HDMI's cursor. Composite through Esmart2 is untested on this kernel: the
  boxes with an AV jack were down, offline or another session's.
- Composite cable detection in the vendor's code: the kernel's TVE driver and Rockchip's U-Boot
  (`rockchip_tve.c`, next-dev) both report the connector connected always. The kernel header names
  `VDAC_CABLE_CTRL` (`0x288`) for the RK3528 without fields; the RK322x VDAC's bits at that offset
  are `CAB_EN` (5), `CAB_REF` (4), `CAB_FLAG` (0), and the only use clears `CAB_EN`. The datasheet
  lists cable detection; which bit follows a cable needs one plugged and unplugged. Our
  `drm-rockchip-tve-unknown-connector.patch` stays, its message corrected: the VDAC can sense, the
  driver does not.
- JPEG decode in the hardware's own layout, `media-rkjpegd-native-422-444.patch` and FFmpeg `0053`,
  the 3518D on next2 7.3.6: the decoder lists `NV16` and `NV24`; 4:2:2 decodes at 74.6 dB chroma
  (42.4 as NV12), 4:4:4 at 76.6 (39.5); the 4:2:0 ladder to 8192x8192 and 4:0:0 unchanged; 4:1:1
  stays NV12 at 34 dB, V4L2 having no 4:1:1 format. `video.py` now holds a lossy decode's chroma to
  30 dB as well as its luma to 50: no pass among the 997 recorded falls under it.
- RGA on next2, the 3518D: `horizontal_flip` gave a vertical flip and `vertical_flip` a horizontal
  one, exact against FFmpeg's `vflip` and `hflip`; mainline sets `MIRR_MODE_X`, which mirrors left
  to right, for VFLIP. `media-rga-mirror-axes.patch` swaps them. Then `video.py`'s `convert` suite,
  now a table: the RGA's copy, flips and 90/180/270 rotations byte-exact against FFmpeg (V4L2's
  rotation clockwise), NV12 to XRGB at 57.6 dB of FFmpeg's BT.601 limited range, scales at 39.2 and
  39.6 dB of bicubic; VDPP's copy exact, scales 43.2 and 46.6 dB; both refusals pass.
- HDMI on next2, the 3518D, a synthetic screen, read from `dw-hdmi`'s registers: at 1080p60 and at
  4K60, max bpc 8 or 10, SDR or PQ, `TX_INVID0` `0x01` (RGB, 8-bit) and `VP_PR_CD` `0x40` (24-bit);
  4K60 at 594 MHz. HDR goes out as 8-bit RGB with EC 0: the connector has no `Colorspace`. Mainline
  `dw-hdmi`, the only bridge after Rockchip's encoder, offers `MEDIA_BUS_FMT_FIXED`, which the glue
  takes as RGB888: no deep colour and no YCbCr whatever the sink lists.
- The H96 Max 3518 left unbootable: next2 7.3.6 (the HDMI bus format, VP0's four layers, split
  `02`'s plane roles) installed and made its default, to be put back once it answered; it never did,
  and ARP shows it off the network. The 3518D boots the same kernel; the 3518's difference is VP1
  driving composite, which this kernel changed. Its menu is at `/var/tmp/extlinux.safe`.
- `tools/validate/boot_once.py`, the 3518D: next2 7.3.6 booted once; its initramfs restored the menu
  2.99 s in (`tvb-boot-once: the menu before restored`), the default back on 6.1. BusyBox's remount
  needs the device named: without `$ROOT` it left the root read-only and the menu on next2.
- HDMI bus format on next2, the 3518D, `drm-bridge-dw-hdmi-select-bus-format.patch` and
  `drm-rockchip-dw-hdmi-rk3528-deep-colour.patch`: `display.py`'s new `deep colour` check on a
  synthetic screen that takes 4:2:0 (`hdr_edid(y420=True)`): 1080p60 at max bpc 10 sends 10-bit RGB
  (`TX_INVID0` `0x03`, `VP_PR_CD` `0x50`), 4K60 10-bit YCbCr 4:2:0 (`0x0b`, AVI 4:2:0) at the PHY's
  594 MHz in, 371.25 MHz TMDS out; max bpc 8 unchanged. The PHY's rate is doubled for pixel
  repetition: without it 576i50 and 480i60 were refused. VP0 takes the datasheet's four layers, so
  four planes compose at once. The full `display.py` then 27 passed, 0 failed; one run in three
  failed Cluster0's `rotate-0` with the frame plane 47 had shown before: a stale writeback.
- HDMI `Colorspace`, `drm-bridge-dw-hdmi-colorspace.patch`, the 3518D on next2 7.3.6: the property
  attached beside `HDR_OUTPUT_METADATA`, the AVI InfoFrame's colorimetry from it. `display.py` hdmi,
  judged now the property exists: PQ and HLG at max bpc 8 and 10 send EC 6 (BT.2020), SDR EC 0. The
  full `display.py` 27 passed, 0 failed.
- HDMI 8-channel PCM on next2, the 3518D, `asoc-rockchip-sai-tdm-lanes.patch` and SAI3's
  `rockchip,sai-tx-route = <0 1 2 3>` folded into `arm64-dts-rk3528-media-display.patch`. Before:
  the screen attached sends no ELD, so the codec offered 2 channels; under a synthetic 7.1 screen
  (`hdr_edid(surround=True)`) dw-hdmi took 8 (`AUD_CONF0` 0x2f, `FC_AUDICONF0` 0x70, allocation
  0x13) but the SAI refused: `Mismatch mclk: 6144000, at least 12288000`, its TDM putting every
  channel on its one lane. The ELD reaches the codec only while the output is lit (`curr_conn`).
  After: SAI `TXCR` 4 lanes of two 32-bit slots, a 64-bit frame; `display.py`'s new `hdmi audio`
  passes 2, 6 and 8 channels at 48 kHz and 8 at 192 kHz, 3.01–3.08 s for 3 s, lanes 0x1/0x7/0xf.
  Vendor 6.1 on the same box: the same four lines.
- HDMI YCbCr 4:4:4 and 4:2:2 on next2, the 3518D, `drm-bridge-dw-hdmi-color-format.patch`: dw-hdmi
  attaches the core `color format` property and offers 4:4:4 and 4:2:2 only when asked, so AUTO
  stays RGB then 4:2:0; 4:2:2 takes 4:4:4 from the VOP and dw-hdmi decimates it, as the vendor does.
  10-bit 4:2:2 at 4K60 was refused alone: the glue took the TMDS rate from the VOP's 10-bit 4:4:4,
  742.5 MHz; the rate now comes from the bridge's output, folded into
  `drm-rockchip-dw-hdmi-rk3528-deep-colour.patch`. `display.py`'s `color format` 7 of 7.
- Writeback's stale frame (1 full `display.py` in 3, Cluster0 `rotate-0` showing the frame before):
  a commit landing between a frame start and its interrupt latched a frame late, and the job's stop
  went with its start, so it completed with nothing written. The stop now waits for the job's second
  frame start, `drm-rk3528-vop2-writeback.patch`; the vendor counts frame starts as before, the
  RK3528 having no `WB_COMPLETE` in its interrupt table. 10 rotation sweeps 70 of 70; full
  `display.py` 36/1 (the audio line below) and 37/0.
- HDMI 8 channels at 192 kHz: one underrun in 15 runs, inside a full `display.py`, with
  `rockchip-sai ffb70000.sai: TX FIFO Underrun` and `dma-pl330: Runtime PM usage count underflow!`;
  10 of 10 alone.
- `video.py` conceal on next2, the 3518D: a 1080p clip of each codec with 4096 bytes zeroed
  mid-stream; every codec decodes as many frames as FFmpeg's software decoder, the log quiet. The
  10-bit codecs first read 0 frames: the suite downloaded frames this engine only counts.
- `probe.py` on the 3518D, next2 7.3.6 against vendor 6.1.172: vendor takes AFBC rotate-90/270 and
  both mirrors on Cluster0, next2 the mirrors only; vendor has `Content Protection` and
  `GAMMA_LUT`/`ACM_LUT_DATA`/`HDR_EXT_DATA`, next2 none; next2 has `color format`; both take
  4096x2160@60 and refuse 4096x2304@60; neither registers a crypto engine; the vendor's video is
  MPP's (`VDPU2 RKVDEC AVSPLUS_DEC RKJPEGD RKVENC IEP2 VDPP`), next2's V4L2's, rkvenc taking NV12
  only, VDPP NV12 to NV12, JPEG answering no crop selection.
- VP0 gamma LUT on next2, the 3518D: `dt-bindings-rk3528-vop-gamma-lut.patch`,
  `arm64-dts-rk3528-vop-gamma-lut.patch` (the vendor tree's window at `0xff845000`, 4 KiB) and
  `drm-rockchip-vop2-rk3528-gamma-lut.patch` (1024 entries, VP0 only; the vendor loads it as the
  RK3588's). `GAMMA_LUT` attached; after an inversion commit the window reads `0x3fffffff` at 0, `0`
  at 1023. The writeback shows no table, inversion or square, on next2 and on vendor 6.1 alike: it
  is taken before gamma. Mainline's gamma port select wrote all of `LUT_PORT_SEL`, `0x8000000` to
  `0`: the Esmart line-buffer split (bits 27:26) back to mode 0 on every gamma commit;
  `drm-rockchip-vop2-lut-port-sel-fields.patch` updates the port's field alone, the split read
  `0x8000000` before and after. `display.py` runs gamma first now: full run 37 passed, 0 failed.
- Cluster0 AFBC rotate-90/270 on next2, the 3518D, `drm-rockchip-vop2-rk3528-cluster-rotate.patch`.
  `display.py`'s rotation now also shows a 256x256 AFBC quadrant buffer, written as uncompressed
  sub-blocks (size code 1, the bytes in linear XRGB8888's order): no encoder needed. Offered as the
  vendor offers it, rotate-90 showed the clockwise picture and rotate-270 the anticlockwise one, on
  next2 and on vendor 6.1 alike: the decoder's 90-degree bit turns clockwise, DRM's 90
  anticlockwise. The RK3528's bits are now swapped, the transform offset following the hardware's
  turn. A linear buffer rotated was taken and scanned out as garbage; refused now, as the vendor
  refuses it. Rotation 12 passed, 0 failed: AFBC rotate-0, both reflections, rotate-90 and
  rotate-270 exact. Cropped to 240 lines, not whole superblocks, the five pass too: 17 passed, 0
  failed; by quadrant centres, which a shift of a few lines would not move.
- rkvenc source formats on next2, the 3518D, `media-rkvenc-rk3528-source-formats.patch` and FFmpeg
  `0054`. The VEPU540C takes MPP's layouts: a format code, a red/blue or U/V swap and an alpha swap,
  strides in bytes, three plane addresses; RGB through nine weights and three offsets. Measured
  against MPP's names: the 24-bit "BGR888" code reads R, G, B unswapped, so RGB24 takes no swap and
  BGR24 the swap (its picture showed red and blue exchanged). Grey codes 4:0:0 with a 4:2:0 SPS,
  which FFmpeg's decoder rejects ("left block unavailable"): not offered. FFmpeg mapped its 32-bit
  RGB to V4L2's ambiguous BGR32 and RGB32, and had no NV21: "Encoder requires nv12 pixel format";
  mapped now. An RGB-sourced stream read 28.6 dB, its samples limited range under FFmpeg's
  full-range tag; the SPS's VUI now says limited, BT.601 (ffprobe `tv`, `smpte170m`, H.264 and
  HEVC), JPEG takes full-range weights. `video.py` input: NV12, NV21, YUV420P, YUYV, UYVY 47.3 dB;
  NV16, YUV422P 39.9; the four 32-bit orders and both 24-bit 35.1–35.2; RGB565 45.9; HEVC and JPEG
  from BGR0 35.2, 35.3. The encode suite holds a chroma floor now too: every case passes.
- VDPP formats on next2, the 3518D, `media-rockchip-vdpp-formats.patch`: NV12 and NV21 in, those and
  NV24, NV42 out, the scaler's chroma at full size and its output format 6 for 4:4:4, as MPP's VDPP
  v1 sets them. MPP forces a 4:2:0 source ("vep only support yuv420"), so 4:2:2 is not offered.
  `video.py` convert: NV21 copy and NV21 to NV12 exact; NV24 and NV42 at 1:1 43.0 dB against
  FFmpeg's bicubic chroma; the scales 43.2 and 46.6 as before.
- VC-1 and JPEG ROI, read in the vendor's code: MPP has no VC-1 decoder (no `vc1` under `codec/dec`
  or `hal`), so no Rockchip code drives VC-1 on the VDPU2; MPP's rkjpegd registers
  (`hal_jpegd_rkv_reg.h`) have a scale-down mode but no ROI position. Both stay open, the reason
  recorded.
- H.264 4:0:0 on next2, the 3518D: decoded into NV12, the VDPU381 writing luma alone, chroma left as
  memory held it (`video.py` decode `h264gray` U/V 6 dB). MPP sizes a 4:0:0 picture by its luma, so
  the decoder writes no chroma: `media-rkvdec-h264-grey.patch` offers GREY for such a stream, FFmpeg
  `0055` maps it to GRAY8 over R8. `h264gray` exact at 1080p and 2160p, 274 fps.
- HEVC past 8K, measured with clips made for it: 8192x4320, 8256x4320, 8192x8256, 10240 to 16384
  wide at 1088, 16384x2160 all decode exact; 16384x8640 and 8192x16384 stop at
  `rkvdec: dma alloc of size 268435456 failed`, 8192x8192 10-bit one time in two: the 2 GB box's
  memory, not the decoder. `video.py`'s estimate charged 10-bit twice and held 8 frames: now 5/4, 12
  frames and 512 MB beside them, so those sizes are skipped past the box's memory, not called
  broken.
- Esmart regions as planes, the 3518D on next2, `research/esmart-regions`: regions 1 to 3 of each
  Esmart as planes, each region's registers 0x30 on from the one before, the window's CSC, mirror,
  colour key and bus fields left to the window. Measured by writeback: a window and its three
  regions in four strips exact; a region after a gap, or sharing a line with the one before, stays
  dark, so the patch refuses both, and a region alone, above the one before or at another zpos. 18
  passed. Kept out of the kernel: the vendor's sub-windows reached writeback but showed black on
  HDMI (the 3518D's `dtb.md`), and writeback here precedes stages HDMI passes through; the whole
  `display.py` with it failed `planes`'s no-sub-window rule and `planes-all` on 13 planes.
- Crypto engine on next2, the 3518D: Dawid Olesinski's RK3568/RK3588 driver (v3, 2026-08-16, from
  Corentin Labbe's), carried; the vendor's v3 driver, which takes the RK3528's `crypto-v4`, is the
  same v2 register map with version registers. The RK3528's: AES `0x3717ff`, every mode and key
  size; hash `0x100187`, SHA-1, SHA-224, SHA-256, MD5, SM3, no SHA-384 or SHA-512. Registered whole,
  SHA-512 timed out on its DMA and SHA-224 beside it failed; `crypto-rockchip-rk3528.patch`
  registers what the flags name. Kernel self-tests on, all 8 pass (`box.py` `crypto.selftests`, its
  engine pattern now matching `-rk2` drivers). AF_ALG here binds by algorithm name only, and the
  engine ties the CPU's crypto extensions at priority 300.
- Cluster0's Y mirror on a linear buffer, next2, the 3518D: mainline's RK3576-style table, the
  RK3528's, takes Y mirror from the AFBC decoder's rotate mode, which a linear buffer ignores; the
  vendor sets the window's `CTRL0` bit 21 for a linear buffer and the decoder's bit for AFBC. Moving
  YMIRROR to `CTRL0` alone mirrored linear but left AFBC unmirrored, so both are written, each for
  its buffer: `drm-rockchip-vop2-cluster-linear-ymirror.patch`. `display.py` 42 passed, 0 failed:
  linear `reflect-y` and AFBC `reflect-x`/`reflect-y` by writeback; linear `reflect-x` refused, the
  vendor's RK3528 window having no field for it.
- VDPP DMSR on next2, the 3518D: MPP enables it by default with fixed parameters; its 21 registers
  at `0x80`, from MPP's own `set_dmsr_to_vdpp_reg()` compiled on the host, and `CONFIG0` bit 24, as
  `V4L2_CID_SHARPNESS`, off by default: `media-rockchip-vdpp-dmsr.patch`. It smooths edges: 1:1,
  54.2 dB luma of the plain scaler, edge energy 1.60 to 1.49; up 1280x720 to 1080p 43.0 dB of
  FFmpeg's bicubic, 43.2 without; down, 64.9 dB of off. `video.py` convert `dmsr`, `dmsr-up`.
- VDPP 4:2:2 in, the 3518D: an experiment offered NV16 with format code 1, then 2: both identical,
  luma exact, chroma 25/19 dB of FFmpeg's, the engine reading 4:2:0. MPP's VDPP v1: "vep only
  support yuv420"; the datasheet's 4:2:2 is likely the IEP2's. Output untried: no code to try.
- A 3518D reset during that experiment's script, on next2: not reproduced by any of its steps run
  one at a time (DMSR down, NV16 by either code), the box up after each; the previous boot's journal
  was in RAM, the ramoops record an old one. Unexplained.
- HDMI 3D frame packing back in, the owner's word: `display.py` stereo passes 5 modes on the 3518D
  and the M2 Plus, 1080p24 and 720p60/50, active lines twice the picture plus the gap, the vendor
  InfoFrame's payload `(0x40, 0x00)`.
- Esmart regions in next2's patch list, the owner's word that HDMI's black was the vendor kernel's:
  `drm-rockchip-vop2-rk3528-esmart-regions.patch`, from `research/`. `display.py`: region planes
  kept out of every check but `regions`; `compose()` turns them off with the rest and resets each
  plane's rotation, which `rotation` left mirrored, refused beside an unrotated region. 3518D 64/0,
  M2 Plus 62/0; the no-sub-window rule dropped.
- `video.py` memory: a case past the box's memory is its own verdict, `memory` (💾), its reason in
  the report, never a fail. The M2 Plus (4 GB) decodes every 8192x8192 case, 10-bit included;
  16384x8640 10-bit reads "needs 3037 MB, 3399 MB free".
- IR on next2: mainline has no Rockchip PWM-capture IR driver; the translator gives the vendor's
  `rockchip,remotectl-pwm` as `gpio-ir-receiver` on the same pin, the board's keymap. The M2 Plus
  registers `rc0`, `gpio_ir_recv`, NEC; a key press waits on a person. `probe.py` counted CEC's rc
  device as an IR receiver, the 3518D's only one: now an rc device offering only `[cec]` is not.
- S/PDIF to HDMI: the six RK3528 factory trees here each give HDMI's sound card `sai3` as its CPU
  DAI; `spdif_8ch` drives its GPIO pins alone. No board wires the second input: ➖.
- Analog codec rates on next2, the M2 Plus: the SAI and the codec offered `SNDRV_PCM_RATE_8000_*`,
  which leaves out 12 and 24 kHz; `asoc-rockchip-sai-12k-24k.patch` and
  `asoc-rk3528-codec-12k-24k.patch` add them. `box.py` audio now plays every rate a card offers: a 3
  s play took 3.14 s at 11.025 and 22.05 kHz, a constant 0.125 s, the last period of 1378 frames
  padded (6 s took 6.135); the line is now a 3 s play less a 1 s one, 2.000 s at every rate on the
  codec, S/PDIF and HDMI, 11.025 kHz 1.990. 176.4 and 192 kHz run in time; heard, unknown.
- HDMI 8 channels at 192 kHz, the underrun seen 1 run in 15 on an earlier next2 build: not
  reproduced on the current one, 0 of 80 on the M2 Plus (40 with the dw-hdmi register dump
  `display.py` reads mid-stream) and 0 of 60 on the 3518D, against a synthetic 7.1 screen. Which
  change since cured it is not known; `display.py` hdmi audio keeps watching for it.
- Bluetooth PCM on SAI0: the six RK3528 factory trees here each disable the Bluetooth sound card and
  its `delta,dfbmcs320` codec; SAI0 is on in three, with no card on it. No board wires it: ➖.
- SAI0 and SAI1 on next2: mainline's dtsi had neither; `arm64-dts-rk3528-sai0-sai1.patch` adds both,
  no pins, each board giving its mux. The translator's `radio-pcm` rule now also turns SAI0 on where
  the vendor does, the 3518D, the M2 Plus and the H96 Max 3518, its pins still held by the SDIO
  power sequence so the radio initialises. On the M2 Plus and the 3518D: `rockchip-sai` bound to
  `ffb80000.sai`, no pin conflict, Wi-Fi associated and `hci0` up.
- VP0's ACM: the vendor drives it through its own `ACM_LUT_DATA` blob property, hue, saturation and
  luma gain tables after blending; mainline has no post-blend colour interface to carry it and
  nothing here would set it: ➖, as AVS. The RK3528's overlay HDR differs: one window through the
  HDR engine, mixed with the rest before writeback, which 7.3's per-plane colorop API can express.
- Overlay HDR, the plan: the RK3528's engine takes every parameter from a userspace blob, its
  `hdrvivid_regs`, which on stock Rockchip's closed display library computes. Its SDR-to-HDR half is
  known here: `display.py`'s `rk_sdr2hdr()` builds it for PQ and HLG, passing by writeback on the
  vendor kernel. 7.3's per-plane colorop API has its terms, gamma 2.2, a 3x4 matrix, a multiplier
  and the inverse PQ curve: SDR planes on a PQ screen first. HDR to SDR, the tone-mapping half, has
  no known parameters.
- SDR to PQ, the design: on VP0's planes a colorop pipeline, gamma 2.2 curve, 3x4 matrix,
  multiplier, PQ_125 inverse EOTF, the engine's order; taken whole or bypassed whole, alike on every
  plane using it, the stage being shared. The matrix fills `SDR_CSC_COE*` (Q13, no offsets); the
  multiplier `m` sets SDR white at 80·m nits, `SDR_CFG_COE0`'s term −log10(8m)·1020; the rest are
  `display.py` `rk_sdr2hdr()`'s constants: `SDR2HDR_CTRL` 0x2, `SDR_CFG_COE1` 4913, `HDRVIVID_CTRL`
  0x203, the inverse-gamma curve (69 words), its start and change indices (6 each) and 64 unit
  gains, at `0x2010`–`0x2900`; `OVL_CTRL` bit 5 the path, VP0's background delay 21 more. Checked by
  writeback against `sdr_to_hdr()`.
- SDR to PQ on next2, the 3518D: `drm-rockchip-vop2-rk3528-sdr2hdr-colorop.patch`, each plane's
  color pipeline "SDR to PQ", gamma 2.2, 3x4 matrix, multiplier, PQ 125 inverse EOTF, programming
  VP0's SDR-to-HDR stage, `OVL_CTRL` bit 5, the background delay 21 more. `display.py` sdr2pq: 7
  colours by writeback within 1 code of `sdr_to_hdr("PQ")` at 203 nits; part bypassed, a negative
  coefficient and two planes' whites apart refused, two alike taken; the suite 69/0. SDR to HLG: the
  engine does it, DRM's colorops name no HLG curve.
- SDR to PQ on the M2 Plus: `display.py` sdr2pq the same, 7 colours within 1 code, the refusals and
  the shared pipeline as on the 3518D; the suite 67/0.
- HDR video under SDR planes on PQ, the vendor's way: the bottom window is the HDR layer, out of the
  layer mixer (alpha from the second layer on) and through the HDR engine in bypass, `OVL_CTRL` bit
  4 and `HDRVIVID_CTRL` bypass; the SDR mix, through SDR to HDR, blends over it in the HDR mixer,
  alpha at `0x660`–`0x66C`. The HDR window waits the SDR path's lead, about 26 cycles
  (`hdrvivid_dly` in bypass 1 against `sdr2hdr_dly` 21 and the layer mix), the SDR windows none, the
  background 37. Next: a plane left bypassed at the bottom while the rest ask SDR to PQ, by
  writeback.
- The HDR layer under SDR planes on PQ, tried on the 3518D: the bottom plane routed through the HDR
  engine (`OVL_CTRL` bit 4, its alpha to the HDR mixer, 26 cycles' delay) with `HDRVIVID_CTRL`
  `0x236`, `0x237`, `0x234` or `0x34`: the bypassed plane read (151, 245, 255) for (40, 120, 200)
  and the converted one (240, 255, 243) for (111, 125, 82); with `0x203` the two swapped and the top
  black. In "bypass" the engine still applies tables, its PQ gamma and a tone table by DMA, that
  only Rockchip's closed userspace sets, and no program here feeds the vendor kernel's
  `HDR_EXT_DATA` to read them from. Dropped; SDR to PQ alone stays.
- VDPP 4:2:2 out, the 3518D: an experiment set the output code to 1, then 2, the ZME's output to 5
  and its chroma to half width, full height, into an NV24-sized buffer: each job failed, status
  `0x20`, nothing written; the code-0 control exact (luma 0.00, chroma 0.39 of FFmpeg's NV24). The
  VDPP took three NV12 copies after, byte-exact. The RK3528's VDPP writes 4:2:0 or 4:4:4 alone; the
  datasheet's 4:2:2 is likely the IEP2's.
- The crypto engine's hashes failing their self-tests now and then, next2 on the 3518: each a "Hash
  result not valid", `HASH_VALID` not set within 1 ms of the DMA's end; a different set each boot (3
  boots: 2, 0 and 4 errors). The vendor's driver checks the flag only before engine v4 ("crypto < v4
  need to check hash valid"); the RK3528's reads `0x4000001`, v4. The poll now runs below v4 alone,
  in `crypto-rockchip-rk3528.patch`: three boots, all 8 algorithms pass, no hash error, taint 4096
  (out-of-tree modules) alone.
- The Seekwave's board-named firmware asked with `firmware_request_nowarn()`, `0015`: no "Direct
  firmware load" on three boots of the 3518.
- The 3518D's next2 baseline, the regression on 7.3.6 alone (2026-11-24): 3 fails, the Seekwave
  firmware names (since fixed), `firmware:optee` and `SKW_CMD_GET_STA`, the last two on the vendor
  kernels too. Untested: multichannel audio (no 7.1 screen), gamma (writeback before it), suspend
  (no RTC), `va.mpv.vaapi` (no labwc session), `va.probe.initialize` (no `va_probe`).
- The vendor's `optee` node dropped from every RK3528 board's next2 tree, a translation rule: each
  boots our U-Boot (`BOARD_UBOOT=rk3528`), whose FIT carries ATF and U-Boot alone, and the driver's
  probe answered "api uid mismatch" on 6.1, 6.12 and next2. The 3518 on next2 with it:
  `drivers.unbound` none, crypto 8 pass, no firmware failed, Wi-Fi up. The 3518's next2 regression
  before it (2026-11-24): 851 checks, its one fail this node.
- kexec for kernels under test, on the 3518D: the installed vendor 6.1.172 (built 2026-07-28) lacked
  `CONFIG_KEXEC`, its syscalls weak stubs; rebuilt from today's fragment it has both. A `kexec -l`
  of next2 7.3.6 from its menu entry, then `systemctl kexec`: no answer, not even ping, and no
  reset, for systemd stops the watchdog before a kexec unless `KExecWatchdogSec` is set.
  `base/watchdog.conf` sets it to 80 s beside `RuntimeWatchdogSec`; `tools/validate/kexec_once.py`
  loads a menu entry and refuses to jump without it. The strip's port 1 cycled the box; it has not
  answered since, cause not yet seen.
- DDR rates on next2 as Android's: `rk3528_dmc_trained_opps()` gave every rate BL31 trained, where
  Rockchip's `rockchip_dmcfreq_adjust_opp_table()` maps the factory table's enabled rows, in order,
  onto the trained rates and offers none past the last row. On the HK1 (two enabled rows) that ran
  next2 at 786 MHz, stock Android and the vendor kernels at 528, with no long verified memory run at
  786 and a dark boot 1 in 4 in the window the loader runs 786. The driver now maps as the vendor's
  does. The 3518D on next2: 324, 528, 666 MHz, at 666, as vendor 6.1; the M2 Plus: 324 to 786, at
  786, as vendor. A rate past the factory table waits on that board's own hours of verified memory
  stress at temperature.
- The GPU on next2 offers 300 MHz below the vendor's table on the 3518D (vendor 700 and 800) and
  idles there: a lower rate at the row's voltage.

## 2026-11-24 — kexec from the vendor kernel into next2

- On the 3518, vendor 6.1 into 7.3.6-next2 by `kexec_once.py`, the watchdog running at the jump
  (`Watchdog running with a hardware timeout of 1min 29s` in the old boot's journal): no answer in 4
  minutes and no watchdog reset; the strip's port 3 brought it back. The persistent journal holds no
  next2 boot: it never reached journald.
- The same jump with `rootwait=20 panic=10` added reset by itself 57 s after the kexec, back on
  vendor 6.1. next2's tree has the vendor's ramoops region and its kernel `PSTORE_RAM`, yet the
  console pstore kept after the reset is the vendor boot that jumped: next2 stopped before its
  ramoops probed. Not the root wait, then; the handoff. A vendor display still scanning out through
  its IOMMU at the jump is the next suspect. `boot_once.py` stays the way into next2.
- With the vendor's `display-subsystem` unbound before the jump, still dark past 4 minutes: not the
  display. The 3518 back by the strip's port 3.

## 2026-11-25 — next2's H.264 encode held to 7680 wide

- At 8192 wide the VEPU540C's H.264 is now and then garbage, with no error: 8192x4320 in half the
  3518D's runs at any DDR rate, 8192x8192 on the HK1 (30.25 dB) and the R69-1 (broken). Every size
  to 7680x4320 is bit-exact in every next2 run on every board. JPEG is bit-exact to 8192x8192 on all
  of them.
- `RKVENC_RK3528_MAX_WIDTH` is 7680 in `media-rkvenc-rk3528-vepu540c.patch`; the HEVC patch carried
  the old define as context and was regenerated with it. A JPEG width of its own was tried and
  dropped: the raw picture's size is clamped to the codec set at the time, H.264 by default, so JPEG
  past 7680 was refused anyway. JPEG shares the 7680.
- On the 3518D after the change: H.264 and JPEG at 8192x4320 refused; at 7680x4320, H.264 47.533 and
  JPEG 50.335 dB.

## 2026-11-25 — the M2 Plus's display suite: a run poisoning the next, and 3D's planes

- A second `display.py` run failed 11 checks, errno 22, where the first passed: `sdr2pq` left its
  plane's `COLOR_PIPELINE` set, its colorops on, and later tests commit that plane without clearing
  it. Not `screen.py`, which skipped in 3 s. `display.py` now sets every plane's pipeline to bypass
  as it opens the card; the poisoned box's next run passed as the first.
- 13 warnings at `rockchip_drm_vop2.c:1525` came from frame-packed 3D: the plane check clips to
  `drm_mode_get_hv_timing()`, both views (1470 lines at 1280x720), and the update bounded the plane
  by the mode's 720, skipping a 1080-line plane. The update now bounds it as the check does, in
  `drm-rockchip-dw-hdmi-rk3528-frame-packing.patch`: no warning in a full run, the 5 stereo modes
  pass.
- One earlier run of the pair reset the box (no pstore record, the RAM journal lost): not seen again
  in three since, with the kernel log streamed.
- Two intermittent captures, 1 in 3 runs each: AFBC reflect-y cropped, two cells misplaced; and
  Esmart0's regions all black, Esmart1's right in the same run.
- The reset found: display.py's regions check repeated 20 times on the M2 Plus ended in 258 IOMMU
  write faults on the VOP's MMU at IOVA 0xfd2000, then an oops in `try_module_get` on
  0xff000000ff000000, two opaque black pixels (pstore). A cancelled writeback job ended without
  stopping the engine; once the VOP's IOMMU detached, the engine went on writing, its buffer's IOVA
  taken as a physical address in kernel memory. `vop2_wb_cancel()` now stops the engine first
  (`drm-rk3528-vop2-writeback.patch`). The regions check on the box: 1 bad round of 20 before, all
  strips black and every refusal taken.
- On the fix, the M2 Plus: the regions check 40 rounds, none bad; no IOMMU fault, warning or reset;
  `screen.py` passes; a full `display.py` 67 passed, 0 failed. The bad regions round and the black
  captures were the same engine writing on, not a capture race.
- The `display.py` run straight after those 40 rounds was refused from `sdr2pq` on, errno 22, by
  vop2's CRTC check (drm.debug 0x14: `[CRTC:386:video_port0] atomic driver check failed`); `sdr2pq`
  alone then passed, and the next full run passed 67 of 67.
- A board's build now prints each unresolved and unknown item under its counts
  (`tools/dtxpy/translate.py`); before, only the counts reached the build. The HK1's one: its HDMI
  node's `sleep` pin state, the same `hdmi_pins` as `default`. `state sleep same` keeps it, the
  vendor's as set: no other board's tree carries a sleep state.
- The R69-1's, `h96max-rk3528`'s and the HK1's next2 trees regenerated: OP-TEE dropped; the crypto
  engine, SAI0 and SAI1 disabled, and the VOP's gamma LUT range added from the SoC patches. Not yet
  booted on the R69-1 or the HK1; `h96max-rk3528` has no box here.
- The M2 Plus's display-full refusals in the regression, found: DRM turns a CRTC off when the
  framebuffer its primary plane shows is freed (`Disabling [PLANE:35] because [FB:404] is removed`,
  then `Set [NOMODE]` on both CRTCs), and display.py frees a buffer when Python collects it. Every
  check after composes on an off CRTC: `Writeback-1 has framebuffer, but [CRTC:386] is off`,
  errno 22. When it struck depended on collection: rotation's Cluster0 cases first, regions,
  `sdr2pq` and the rest after. `compose()` now turns the CRTC back on with the run's mode where it
  reads off. On the M2 Plus: the replay that failed every time passes, a full run 73 passed, 0
  failed.
- `display_free()` now stops a session unit that is starting as well as one running: greetd's
  greeter on the M2 Plus restarts in a loop on next2 (`greeter exited without creating a session`),
  and between restarts it reads `activating`.
- The R69-1 on its regenerated next2 tree: the default regression, 715 checks, 0 failed. The crypto
  engine's 8 algorithms pass their self-tests, the OP-TEE failure is gone, and both SAI playback
  devices work.
- The M2 Plus's regression, after the CRTC fix: 8 failed where it was 14. Rotation, regions and
  `sdr2pq` pass. Still failing: pacing, whose first 89 commits pass and every later one fails, and
  the six HDMI sink checks after it. pacing now records the CRTC's and HDMI's state at its first
  failed commit. greetd's failure is the desktop's greeter, labwc running gtkgreet on VT 7, exiting
  on next2: 5 restarts and `start-limit-hit` before any test.
- The numbers of the 2026-11-25 next2 runs read against each board's vendor 6.1 run (2026-11-22, the
  M2 Plus's 2026-11-20):
  - fio within 1–4% on every board; Wi-Fi 20–30% faster on next2, the Seekwave fixes.
  - glmark2 about twice the vendor's (3518 114 against 55): the vendor's GPU sits at 498 MHz, a rate
    its own table of 700 and 800 lacks.
  - DDR: the 3518 at 786 MHz on both kernels.
  - CPU under load: the R69-1 read 1200 MHz on next2 against 1416, the M2 Plus 1008 against 2016,
    neither thermal. `box.py` took its last sample after `stress-ng` ended, the `ondemand` governor
    already stepping down. It now samples only under load: the R69-1 on next2, 1416 MHz sustained,
    as vendor.
  - The CPU's voltages run above the vendor's: 1416 MHz at 914 mV on the R69-1 against 900; on the
    M2 Plus 964 against 950 at 1416 MHz, 1100 against 1073 at 2016.
- The M2 Plus's pacing failure, narrowed: it follows a `screen.py` that rendered its frames, never
  one that skipped (5 replays). The whole-output disable is the kernel's fbdev client restoring the
  console: ftrace on next2 shows `close()` → `drm_release` → `drm_client_dev_restore` →
  `drm_fbdev_client_restore` → `drm_client_modeset_commit`, every plane cleared and no mode on
  either CRTC. greetd's crash loop is one trigger: `display_free()`, `screen.py`'s too, started it
  again after a run, its greeter took the console's VT 1.5 s into the next. `display_free()` now
  stops every session unit whatever it reads and starts again only one that was steadily active.
  Pacing still failed in 2 of 4 rounds after that, about 1.7 s in each time: another closing
  descriptor, being traced.
- Correction: greetd's greeter on the M2 Plus is the desktop's, labwc running gtkgreet on VT 7
  (`50-tvb-desktop.conf`), not Debian's `agreety`; why it exits on next2 is open.
- The M2 Plus's regression with greetd off: 758 checks, 1 failed. display-full 73 passed, 0 failed;
  the CPU 2016 MHz under load as vendor; settled in 2 s, not 18. The fail:
  `mmc0: Tuning failed, falling back to fixed sampling clock`, random writes 3.7 MB/s against
  vendor's 9.8. Both kernels run the eMMC at HS200, 100 MHz, from the same node; mainline gives the
  RK3528 the RK3588's HS200 transmit tap, 16, where Rockchip's driver sets 12 for the RK3528 (and
  the RK3562). `arm64-dts-rk3528-emmc-txclk-tapnum.patch` sets 12 by the binding's
  `rockchip,txclk-tapnum`. soak peaked at 95.1 °C, the M2 Plus's trip.
- Tap 12 on the M2 Plus: in its running tree (`/proc/device-tree/soc/mmc@ffbf0000`), six next2 boots
  tuned with no failure, and `box.py`'s storage step twice: sequential read 87.9 and 87.2, write
  76.7 and 69.9, random read 22.5 and 22.6 MB/s, as vendor's 87.5, 76.3 and 22.6. Random writes, 4.3
  and 6.1, vary run to run on next2 with tuning good (3.7 to 8.2); vendor's 9.8 is still above them.
  Every next2 tree regenerated with the tap; the 3518s, the R69-1 and the HK1 not yet booted on it.
- The four boxes on the tap-12 trees, default profile: the 3518 742 checks, 0 failed; the M2 Plus
  756, 0 failed; the 3518D 708 and the R69-1 723, 1 each: HDMI audio, 8 channels at 192 kHz, an
  underrun of 0.1–0.6 ms. No eMMC tuning failure on any. Wi-Fi lower on the R69-1 and the M2 Plus
  than their last runs (loaded download 83 against 160 on the R69-1), the four boxes run at once;
  random writes vary run to run, the M2 Plus's 4.8 MB/s against vendor's 9.8.
- The M2 Plus's panic step on next2: back with 3 pstore records in both of today's runs; the
  stranding on the todo is gone. Its lines read "back -49 s after it", "reset -15 s after it went
  unpinged": a box without an RTC boots on its last saved time, and the gap is negative until NTP
  sets the clock, so every "timely" check passed on it. `onbox.py` now times a reset only once NTP
  has set the clock, waiting up to 90 s, and says the gap is unknown otherwise.
- Remote wake on next2: `soc-rockchip-pm-config.patch` hands BL31 the board's
  `rockchip,sleep-mode-config`, `wakeup-config` and `pwm-regulator-config`; the translator keeps the
  vendor's `rockchip,pm-rk3528` node, Rockchip's flag header as a local dtxpy header, and gives the
  IR receiver `wakeup-source`. On the 3518: the driver bound, BL31 took every value,
  `wake.remote 1 of 1 armed: rc0:enabled`, `mem_sleep` deep. A key waking it needs a hand.
  `soc-rockchip-pm-config-virtual-poweroff.patch` makes power-off the vendor's sleep the remote
  ends.
- Virtual power-off on the 3518, next2: off at 11:05:27, answering again within 120 s, up 44 s. The
  same on vendor 6.1: off at 11:09:26, back within 120 s. `tvb-base` runs systemd's hardware
  watchdog, the DesignWare counter cannot be stopped once started, and a firmware sleep in place of
  power-off keeps it powered: it resets the box about 80 s after power-off, on both kernels. Suspend
  is safe: `dw_wdt_suspend()` gates its clocks. `watchdog-dw-wdt-stop-at-power-off.patch` gates the
  counter's clock at power-off prepare, before the virtual power-off's handler, the bus clock left
  for a ping still on its way.
- With the watchdog patch, the 3518 on next2 powered off at 11:17:17 and stayed off 12 minutes; the
  strip's port 3 brought it back. The remote starting it from that sleep needs a hand.
- The CPU's voltage against vendor: both kernels pick the same PVTM level. R69-1: vendor
  `pvtm=1543`, `pvtm-volt-sel=4`; next2 `pvtm 1533: bin L4`, L4 at 1416 MHz being 912.5 mV, read
  back 914. The 3518: vendor `pvtm=1566`, `pvtm-volt-sel=5`, its tree having no L5 at 1416 MHz, so
  the plain `opp-microvolt`, 900 mV (debugfs `u_volt_target 900000`); next2's L5 is 900 too. The
  vendor's PVTPLL calibration (`rockchip_pvtpll_calibrate_opp`) needs `rockchip,pvtpll-avg-offset`
  and its siblings, which no factory tree here carries: it never runs. Open: the R69-1's vendor
  reads 900 at level 4. `box.py`'s CPU step now records `pvtm.cpu` and `pvtm.gpu`, count and level,
  from either kernel's log, and the report fails a level unlike the board's own kernel's.
- Bring-up checklist against the suite: each box-testable item in `system.md`, `network.md`,
  `power.md` and `storage.md` now names the key that answers it. New checks where none answered:
  `boot.startup`, systemd's startup waited for before `boot.seconds`, which every run before read
  `none`, the step running before startup finished; `wake.remote`; `pvtm.cpu`, `pvtm.gpu`;
  `gpu.ladder`; `eth.<if>.mbits` untested without a cable, where it was silent; the report fails an
  address unlike the board's last run's or its own kernel's.
- The four boxes with the sleep-config node, the IR wake source, virtual power-off and the watchdog
  patch, default profile: 744, 714, 764 and 722 checks, one failure each, `boot.seconds none`:
  startup had finished (`boot.startup running`), but a boot past a minute prints as `= 1min 4.2s`,
  which the parse missed. `boot.seconds` now reads systemd's `FinishTimestampMonotonic` (the 3518:
  10978375 µs, as `systemd-analyze`'s 10.978 s).
- The new lines: `wake.remote 1 of 1 armed` on the three with a receiver; `gpu.ladder` 300, 700, 800
  MHz at 900 mV on three, five rates at 824 mV on one, a rail the GPU shares and does not scale;
  `pvtm.cpu` L2 to L5 and `pvtm.gpu` L5 to L8 across the four chips.
- `tools/validate/power_switch.py`, `regression.py run --power-switch CMD`: where the host switches
  the box's outlet, each kernel tested is held asleep 180 s and off 300 s, a box answering before
  the hold ends failed, then power-cycled back.
- The R69-1's CPU voltage, explained: on vendor 6.1 this boot `pvtm=1557`, `pvtm-volt-sel=5`, the
  OPP target at 1416 MHz 900000 µV, the rail 900700; the boot before read 1543 and level 4, next2
  1533 and L4 (912.5 mV). The chip sits at the L4/L5 boundary, about 1550 counts, and its count
  moves boot to boot. Both kernels select by the same rule: no gap.
- `power_switch.py` on the 3518, next2: `power.sleep held 190 s`, `power.poweroff held 310 s`, each
  back after the strip's cycle. Two runs before failed to boot next2 for the second hold:
  `boot_once.py` rebuilds the initramfs, 23 s on an idle box and more on one just up, and the call
  gave it 30 s with `systemctl reboot` chained after; the ssh cut short, no reboot came. It now has
  180 s and the reboot is its own call; startup is waited for before each.
- `video.py` `readback` (video.md C12): a 4K decode's frames a second kept in the device's buffers
  against copied to memory. The 3518, vendor 6.1, MPP: H.264 61.3 fps kept, 12.1 copied, 188 MB/s;
  HEVC 115.8 and 12.0, 167 MB/s. The copy reads uncached memory: a player that takes 4K frames
  through the CPU stops near 12 fps. C7 needs no new check: `decode`'s ladder runs its largest
  passing size again after the failures past it, `flaky` where it no longer passes.
- `readback` on next2, the 3518: H.264 58.6 fps kept, 11.5 copied, 178 MB/s; HEVC 107.1 and 11.5,
  160 MB/s: as vendor's. FFmpeg's V4L2 request decode copies its frames to memory unless asked to
  keep them (`-hwaccel_output_format drm_prime`), so `readback_case` times both forms; the copy
  reads uncached memory on both kernels.
- 4K decode, kept frames, the 3518: next2 H.264 58.6, HEVC 107.1 fps; vendor 61.3 and 115.8. The
  decoder's clocks are the same on both kernels, idle and decoding (`aclk_rkvdec` 339428572,
  `clk_hevc_ca_rkvdec` 594000000, DDR 786 MHz), and so is its row-cache SRAM, 48 KB at `0xfe480000`.
  Per frame next2 takes 0.75 ms more for H.264 (17.06 against 16.31) and 0.70 ms more for HEVC (9.34
  against 8.64): a fixed cost a frame whatever the decoder's work, FFmpeg's request decode waiting
  on each frame before the next, where MPP keeps the decoder fed.
- The 4K decode gap's cause, the 3518 on next2, `video.py`'s timing: HEVC 105.1 fps at FFmpeg's
  default threads, 110.9 at two, 113.4 at one; H.264 58.6, 59.2, 60.1. Vendor's MPP: 115.8 and 61.3.
  Frame threads only add the hand-off and the hwaccel context's mutex where the hardware decodes;
  one thread already overlaps the next request with a decode, the frames leaving in display order
  behind it. The earlier reading, a serialized request path, was wrong: two threads only looked
  faster with FFmpeg's start-up in the timing.
- ffmpeg9 `0056`: where a decoder gets a V4L2 request device and the caller leaves the thread count
  to FFmpeg (`threads auto`, the CLI's default), it decodes on one thread; a count the caller sets
  is kept. `video.py` leaves the count alone, so next2 is timed as a program using ffmpeg9 runs it,
  as vendor's MPP decoder is.
- ffmpeg9 with `0056` on the 3518, next2, the default threads: HEVC 111.6 fps (105.1 before; one
  thread 113.4), H.264 59.7 (58.6 before; one thread 59.6). Against vendor's MPP 115.8 and 61.3:
  3.6% and 2.6% behind, from 9% and 4.4%.
- The last 3%, traced on the 3518 (function tracer on `rkvdec_device_run` and the IRQ handler, 4K
  HEVC): the decoder runs 8.85 ms a frame, idle 40-120 us between jobs, except every third frame
  idles 1.4-1.5 ms, the job started by the decoding thread itself. `avcodec_send_packet()` decodes
  into its one-frame buffer and the request hwaccel's `post_process` waits there on the frame's
  hardware: the next frame is parsed and submitted only once this one is done. Vendor's MPP parser
  runs ahead of its hardware on its own thread (`mpp_dec_parser`, `mpp_worker_0`).
- ffmpeg9 `0057`: an hwaccel with `HWACCEL_CAP_DELAY_OUTPUT` hands its frames out one late, so the
  wait falls on a frame already decoded while the next runs; the V4L2 request hwaccels set it. 3518,
  next2, 4K: HEVC 115.2 fps (vendor 115.8), H.264 60.0 (61.3); 15 frames hardware against software,
  `-pix_fmt yuv420p` framemd5, identical for both, the held frame out at the end.
- `0057` fixed: draining, a frame with none held passed through, or FFmpeg's CLI asserted
  (`ffmpeg_dec.c:809`, `EAGAIN` while flushing) on a damaged HEVC clip whose first frame left only
  at the drain. The 3518's conceal, decode, scale, deinterlace, refusal and readback suites: nothing
  worse than the 12:29 regression.
- Where next2's 4K HEVC frame goes, function tracer, medians of 30: hard IRQ to the IRQ thread 26
  us, the thread to `rkvdec_device_run` (the mem2mem kworker) 66 us, `device_run` to the kick 90 us,
  the hardware 8645 us. The hardware's bound is 115.7 fps, vendor's MPP 115.8: its link mode queues
  the next job in hardware and hides the 182 us. Clocks (340/600 MHz), SRAM row buffers and colmv
  compression match vendor's.
- CPU of 600 4K frames without flushes, whole box from `/proc/stat`, the 3518: HEVC next2 5.43 s,
  1.23 s CPU; vendor MPP 5.12-5.43 s, 1.81-2.15 s. H.264 next2 10.29 s, 0.96 s; vendor 9.91-10.01 s,
  1.84-2.01 s. V4L2 takes a third to a half less CPU.
- The same 600 frames as a three-frame clip looped (`-stream_loop`, a flush each loop): H.264 next2
  12.19 s and 3.5 s CPU against vendor's 10.26 s and 1.53 s. FFmpeg's `h264_decode_flush` freed
  every table and the next slice rebuilt them, "Reinit context" each loop, the 4K picture pools
  zeroed again. ffmpeg9 `0058` keeps them; a changed SPS still reinitialises.
- `0058` on the 3518, next2: the looped H.264 600 frames 10.47-10.80 s and 1.0 s CPU (12.19 s and
  3.5 s before; vendor MPP 10.26 s and 1.53 s); HEVC unchanged, 5.66 s. framemd5 of a 1080p clip
  looped 10 times, software unflushed against software and hardware looped: identical for H.264 and
  HEVC. H.264 4:0:0 differs as yuv420p in one pass too, identical as `gray`: hardware hands out
  GREY, software yuvj420p. Decode, conceal and input suites: nothing worse than the 12:29 run.
- Per-job hardware time, the 3518, the same 600-frame 4K files, vendor's link IRQ against next2's
  hard IRQ: H.264 16.13 against 16.59 ms, HEVC 8.47 against 8.76; next2's decoder busy 98-99%. The
  slow frames differ by frame type, at the same clocks (340/600 MHz) and DDR (786 MHz).
- The RCB SRAM, read from the decoder's base registers mid-decode: next2 filled it in register order
  at generic sizes, a page each (intra, transd row and column, stream row), the deblocking row in
  DDR. MPP sizes each for the stream and gives the SRAM deblocking, intra, SAO, inter first.
  `media-rkvdec-vdpu381-rcb-sram-priority.patch`: H.264 and HEVC size theirs as MPP does, in MPP's
  order. Packed a page each, HEVC's deblocking (24960 B for 32x32 CTUs) took 28 KB and SAO missed;
  the SRAM mapped once and packed at 64 B, H.264 holds deblocking and intra, HEVC deblocking, intra
  and SAO. Mapped at its kernel address, the 8K VP9 cases' buffers collided with it
  (`iova 0x80470000 already mapped`); mapped through `dma_map_resource()` they pass.
- With it, per job: H.264 16.17 ms, HEVC 8.63 ms (next2's still carry ~150 us between jobs).
  `video.py` rate, medians of five, 4K: next2 HEVC 115.6 fps, H.264 61.4; vendor MPP 116.8, 61.0.
  framemd5 against software identical for 4K and 1080p HEVC and H.264 and 1080i H.264. Decode,
  conceal, scale, afbc, input, refusal, deinterlace and readback suites: nothing worse than the
  12:29 regression; no kernel warnings.
- `dpkg -i` of the next2 image ran `u-boot-update`, which set the menu default to the newest kernel,
  l0; boot_once saved and restored that menu. The 3518 came up on next2 from a plain reboot. The
  default put back to l4, 6.1.172, beside the file and moved over it.
- Between two jobs on next2, medians over 64, the 3518: hard IRQ to the IRQ thread 21 us, the thread
  to `device_run` 45 us (the mem2mem worker), `device_run` to the kick 81 us. FFmpeg started only
  the first job of each run, the worker every other: the next frame was always queued.
- `media-v4l2-mem2mem-run-next.patch` and `media-rkvdec-run-next-from-irq-thread.patch`: the next
  job started from the IRQ thread; that step 27-30 us.
  `media-rkvdec-vdpu381-start-before-request- complete.patch`: the decoder kicked before the
  request's controls complete, its IRQ and watchdog waiting on a completion `device_run` holds;
  `device_run` to the kick 60-62 us. 3000 64x64 frames, H.264 and HEVC, three runs each (about 1500
  jobs a second): identical to software, no warnings.
- The vendor driver sets the decoder's three caches (cacheable, read-allocate, 64 B lines), clears
  them and sets 0x1c outstanding reads before every job; next2 never did. Written to the binding's
  "cache" region (0xff740600, as the RK3588's and RK3576's): per-frame means unchanged, HEVC 8.61 to
  8.62 ms, H.264 16.14 to 16.15. Dropped.
- Wrong turn: next2's "frame A 0.5 ms slower" compared different frames of the three-frame cycle,
  the two traces starting at different frames. Per cycle, vendor 25.3 ms, next2 25.8 ms: the
  hardware matches; the difference is the ~110 us a frame between jobs.
- `va.probe.initialize` read "no va_probe beside the driver" on every box: nothing installs it in
  the system's dri folder. `vaapi_test.py --probe` names it; the regression sends the built
  `va_probe` with the VA suite and refuses to start without it. The 3518, next2: seven `probe.*`
  lines through the option, the missing path named without it.
- `boot_once.py`'s restore moved from `local-bottom` to `local-premount`: root mounted by the hook,
  the menu written beside and moved over, not with `cat >` onto it. Two wrong turns on the 3518:
  klibc's `mount` needs a type, and a hook gets neither the init's `$FSTYPE` nor its resolved
  `$ROOT`; `resolve_device` and `get_fstype` from `/scripts/functions` give both. Then next2 once,
  "tvb-boot-once: the menu before restored" at 3.0 s, default back to l4, a plain reboot on 6.1.
  Each failed try left the default on next2 until it was put back by hand.
- Every other engine against vendor's MPP, the 3518, `video.py`'s rates and the whole box's CPU
  while each runs, one run each; next2 against vendor: VDPU2 decode at 1080p, MPEG-2 76.4 against
  72.9 fps (CPU 37 against 50% of a core), MPEG-4 84.8 against 80.8 (32 against 45%), VP8 60.2
  against 58.9 (25 against 27%), H.263 1408x1152 82.6 against 80.2 (32 against 39%). The encoder at
  40 Mbit/s: H.264 1080p 62.2 against 55.4, 4K 17.2 against 14.4; HEVC 1080p 73.9 against 61.9, 4K
  20.0 against 16.3. MPP refuses MPEG-2, MPEG-4 and VP8 at 4K; next2's 14-17 fps there at 84-103%
  CPU is FFmpeg's software fallback, the VDPU2 being a 1080p engine. JPEG has no MPP path in
  ffmpeg9.
- ffmpeg9 `0059`: `-nosw_fallback` fails a decode whose hwaccel cannot be set up, where FFmpeg went
  on in software; `video.py` passes it on every hwaccel path, and the message is a fallback the
  verdicts already read as "refused". The 3518's decode, conceal, scale, afbc and refusal suites:
  nothing worse; AFBC MJPEG (six) "linear" and scale MJPEG 4K "full" now "refused": MJPEG has no
  request hwaccel, those were software decodes. VDPU2 at 4K: no rate, where it timed the CPU.
- The HDMI audio jack on next2 follows the output, not the hotplug: dw-hdmi reports it in the
  bridge's enable and disable. The 3518D with no screen, `box.py`'s `hdmi-jack.follows` under
  `display.py`'s SDR sink and after: on within 0.3 s; off at once 7 times in 8, once at 10.2 s, the
  connector poll; waited up to 15 s, ten runs of ten "on with a screen, off without".
- HEVC encode past 5120x2880 is the hardware's: the 3518D on vendor 6.1 through MPP's `hevc_rkmpp`
  at 40 Mbit/s, 10 frames of `testsrc2` scored against the source, six runs a size: 6144x3456
  garbage in 5 (5.4-13.1 dB, one 34.4), 7680x4320 in 6 (5.2-15.2 dB), 5120x2880 33.98 dB in all 6.
  next2's encoder holds HEVC at 5120x2880, where MPP has no such cap.
- C9 on rkvdec: `media-rkvdec-test-failure.patch`, `fail_next_job` 1 gives the next job a one-cycle
  timeout, 2 points its output at IOVA 0x1000, unmapped. On the 3518, next2: each mode's decode
  reports one corrupt frame (none without), the IOMMU logging "Page fault at 0x1000 of type write"
  for 2 and nothing for 1; the clip decodes identical to software right after, no reboot. The IOMMU
  lets the core go on, its writes dropped: a fault ends the job, it does not stall it. `video.py`
  `failure`, both modes for H.264 and HEVC at 1080p: 4 passed; the 1080p decodes, 18.
- C9 on Hantro VDPU2 and VDPP: `media-hantro-vdpu2-test-failure.patch` and the VDPP fix,
  `media-rockchip-vdpp-recover.patch` (`fail_next_job`: 1 leaves the next job unstarted, 2 points
  its output at IOVA 0x1000). A write to an unmapped page left the Rockchip IOMMU idle with the
  fault active and the write in its replay buffer (status 0x6b): each PAGE_FAULT_DONE replayed it,
  the bank never stalled, `rk_iommu_enable()` gave up before its force reset, and every later job of
  the master came out blank until a reboot. 7.3 refuses `iommu_set_fault_handler()` on a DMA-API
  domain, so the master cannot hear of it. `iommu-rockchip-reset-a-bank-stuck-on-a-fault.patch`:
  such a bank is reset unstalled, and a work after the fault enables it again once its master is
  idle.
- VDPP before its fix: a bus error soft-reset the core in the interrupt, timed out on the stalled
  IOMMU, and the CRU pulse that followed left VDPP and IEP2 with no output to a reboot. Now a
  watchdog ends a failed or unanswered job from a work: the IOMMU reset through the group VDPP
  shares with IEP2, then the core; no CRU pulse. On the 3518: modes 1, 2 and 2 again, each followed
  by a 1080p copy byte-identical to its source.
- `video.py` `failure` on the 3518, next2: H.264, HEVC and VP8 pass both modes, MPEG-2 and MPEG-4
  pass the timeout; after a fault their next decode is 5.35 dB until a VP8 decode runs, then 75.8
  and 76.0 dB. Hantro reports a failed job only in the kernel log: the case counts that or a corrupt
  frame as the failure. MPEG-2 against software is never bit-exact: the case judges the decode after
  by the decode suite's own verdict.
- Why MPEG-2 and MPEG-4 stayed wrong after a fault: VDPU2's interrupt handler took the pending bit
  (`DEC_IRQ`, set for any cause) as a finished job, so a bus error on the faulted write came back as
  a good picture and the core kept the error's state until a VP8 job reprogrammed it. G1's handler
  takes the ready bit. `media-verisilicon-vdpu2-done-only-when-ready.patch`; and
  `media-hantro-recover-timeout.patch` now ends a failed job through the watchdog's recovery, the
  core and its IOMMU reset, as a timed out one.
- `video.py` `failure` on the 3518, next2, with VDPP's case added: H.264, HEVC, VP8, MPEG-2, MPEG-4
  and VDPP, timeout and fault each, 12 passed, the next job right every time; 18 1080p decodes pass;
  no warning at boot.
- `TVB_BUILD_DEBUG=1`: a kernel conf's `DEBUG_PATCHES` applied after its `PATCHES`. next2's three
  `fail_next_job` patches moved there, VDPP's split out of its recovery patch; a release build
  applies 128 patches and its `rockchip_vdec`, `hantro_vpu` and `rockchip_vdpp` carry no
  `fail_next_job`.
- Wrong turn: the debug kernel looked to hang at boot on the 3518, four times; the release image
  booted. Blacklisting the three modules did not help, and a release build versioned `+debug` "hung"
  too: the image alone broke the `tvb-*-modules` pin, their `depmod` trigger stayed pending, and
  next2 came up with no Wi-Fi. Installed with its own module packages, it boots.
- The debug build's `+debug` version suffix dropped: it broke the module packages' version pin.
- The debug kernel installed with its own module packages on the 3518: the three `fail_next_job`
  parameters present; `video.py` `failure`, H.264, HEVC, VP8, MPEG-2, MPEG-4 and VDPP, timeout and
  fault each: 12 passed, the next job right every time.
- C9 on every video engine: `media-rkvenc-vepu540c-test-failure.patch` and
  `media-rkjpegd-test-failure.patch` join the debug list (133 patches in a `TVB_BUILD_DEBUG=1`
  build); `video.py` `failure` gains MJPEG decode and an encoder case. On the 3518, the debug kernel
  installed with its module packages: H.264, HEVC, VP8, MPEG-2, MPEG-4, MJPEG decode, H.264, HEVC
  and JPEG encode, and VDPP, timeout and fault each, 20 passed, each failure in the kernel log and
  the next job right.

## 2026-11-25 — HDMI audio, 8 channels at 192 kHz

- `display-full`'s `hdmi audio` across today's next2 runs: 8 channels at 192 kHz passed 17 times;
  its two underruns (0.109 and 0.610 ms) were one run, 10:42, on the R69-1 and the 3518D at once.
- The HDMI PCM's buffer, vendor and next2 alike: 512 KiB preallocated, `BUFFER_BYTES` to 524288,
  about 85 ms at 8 channels, 192 kHz, S32. Vendor has no record of the case.
- On the 3518D, next2, the suite's synthetic surround screen, `display.py`'s own `play_reading`: 25
  of 25 clean while the 32275-register dump (216 ms) is read mid-stream, 25 of 25 without. Not
  reproduced on the current build; the regression keeps the case.

## 2026-11-25 — the GPU bus on vendor 6.1

- `aclk_gpu_root` in `clk_summary` on vendor 6.1, no bus devfreq on any box (`/sys/class/devfreq`:
  `dmc` and the GPU): 498 MHz on the 3518, the 3518D and the R69-1; 297 MHz on the M2 Plus, whose
  `gpu-bus` fails to probe. On the 3518D the same at idle and through glmark2, the GPU's own
  `scmi_clk_gpu` reading 300 MHz under load. Vendor does not scale the bus here; next2's fixed 498
  MHz is the vendor's rate or above it.

## 2026-11-25 — kexec from vendor 6.1 into next2, on serial

- The HK1, 6.1 into next2 7.3.5 by kexec, `keep_bootcon loglevel=8` beside its `earlycon`
  (`build/logs/hk1-rbox-k8s/next2-kexec-from-6.1-hang.log`): ramoops registers at 0.077 s; the last
  line `clk: Disabling unused clocks` at 1.234584 s, then nothing for 2.5 min and no watchdog reset.
  `pd_gpu` `failed to get clk at index 0: -517` three times at 0.41–0.46 s.
- The 3518, 6.1 into next2 7.3.6 with `clk_ignore_unused` added: `systemd-kexec` done, the watchdog
  running; back on 6.1 by itself within about 20 s, where without it the box stayed dark. pstore
  empty: next2 stopped before its ramoops probed, earlier than the HK1.
- The HK1 with `clk_ignore_unused`
  (`build/logs/hk1-rbox-k8s/next2-kexec-from-6.1-clk-ignore-unused.log`): past
  `clk: Not disabling unused clocks` to `/init` at 1.25 s, but at 0.250 s
  `of_clk_src_onecell_get: invalid clock index 511` and
  `rockchip_clk_of_add_provider: could not register clk provider`: the CRU never registered, and at
  12.2 s nearly every device deferred on a clock or GPIO; then a reset into 6.1. The same kernel and
  DTB picked once from U-Boot's menu: none of those lines, `devices_deferred` empty. The CRU node's
  first assigned clock is `XIN_OSC0_DIV`, 372; no tree here names 511.
- What U-Boot adds to the 3518's next2 tree (`/sys/firmware/fdt` against the file): `/memreserve/`
  for the initrd, `serial-number`, `/chosen`, the `memory` node, the GMAC's `local-mac-address`;
  nothing in the CRU. The 3518 kexec'd into next2 with that exact tree: dark, the strip's port 3.
- The 3518 kexec'd with the GMAC, EHCI, OHCI and DWC3 unbound first: dark, the strip's port 3. Not
  the tree, nor those DMA masters. Left: the state 6.1 leaves in the CRU or GRF, read at probe; it
  needs the HK1's serial.

## 2026-11-26 — VDPU2 limited by area

- `media-hantro-rk3528-vdpu2-area-limit.patch`: a Hantro format may carry `max_macroblocks`, applied
  after its size box by shrinking the height; the RK3528's NV12, MPEG-2 (MPEG-1 through it), MPEG-4
  and VP8 take either side to 1920 within 8160 macroblocks. H.264 keeps 1920x1088, untested past it.
- FFmpeg took the shrunk OUTPUT size and decoded nothing, unexplained (VP8 1920x1200 `broken`, 0
  frames): FFmpeg `0060` refuses a coded size the driver gives back smaller, as one it does not
  list.
- `video.py`: `AREA_SIZES`, 1080x1920 at the area and 1920x1200 past it, in the ladder and the MPEG
  lists; `--only=` and `--skip=` passed to the box, as a regex starting with `-` was read as an
  option.
- The 3518, release next2 7.3.6 (129 patches), its module packages, FFmpeg with `0060`: 1080x1920
  decodes on MPEG-1 74.3 fps (75.94 dB), MPEG-2 74.8 (75.43), MPEG-4 84.7 (75.99), VP8 69.9;
  1920x1200 refused on each; 2560x1440 refused as before; H.263 to 1408x1152 passes (78.22 dB); the
  refusal suite passes. rkvdec passes all three sizes, H.264 to VP9 profile 2.

## 2026-11-26 — rkvenc's grey source, withdrawn

- A patch offering `GREY` as `RKVENC_CFMT_YUV400` (10), its headers saying 4:0:0: H.264 High with
  `chroma_format_idc` 0, HEVC range extensions' Monochrome profile, JPEG one component, the crop in
  luma samples, HEVC SAO off. checkpatch clean; `v4l2-ctl --list-formats-out` lists `GREY`.
- The 3518, next2 7.3.6 (130 patches), `video.py` `input`: every layout passed as before (NV12 47.3
  dB to RGB565 45.9); H.264 from `gray` at 1280x720 hung the box: no answer, no watchdog reset,
  pstore empty; the strip's port 3 brought it back on 6.1. The driver defaults to High and CABAC, so
  the earlier grey run that did not hang coded the same registers: the H.264 change was the headers
  only. A 4:0:0 encode can hang the VEPU540C; grey stays refused, the patch out of the tree, the
  input suite without `gray`.

## 2026-11-26 — the regression, vendor 6.1, 6.12 and next2

- `regression.py run --profile default --kernels all`, the 3518, 3518D, M2 Plus and R69-1 at once
  (`build/validate/regression/2026-11-26`). next2 7.3.6, 129 patches, FFmpeg `0057`–`0060`: 782–832
  checks a box, 2–3 failed: parity with 6.1 (`hdmi_cec_key`, `bt-powerkey`, `devfreq-dmc` cooling,
  the R69-1's `bt_default` rfkill), `pvtm.cpu` and `pvtm.gpu` a bin under 6.1's, and on the 3518 one
  Seekwave `stale TXBA, tid: 0, renegotiating` in the soak. Every untested video case is past a
  box's memory. Decode, scale, AFBC, encode, input, conceal and refusal pass.
- Measures past 10% on next2: idle and soak temperatures and `cpu.load.c` above 6.1's, which ran
  first: each box's idle temperature climbs with the run's order (M2 Plus 48.3, 56.6, 61.6 °C).
  Wi-Fi under load 12–18% under, four boxes on the air and one iperf3 server at once.
- PVTM on the R69-1 at one temperature: 6.1 1558 and 1546 (40–43 °C, bin 5); next2 1513 and 1514 at
  1416000 kHz, 950750 uV (bin 4). Vendor's `rockchip_get_pvtm_pvtpll` asks
  `regulator_set_voltage(reg, pvtm->volt, INT_MAX)`, sleeps `pvtm-sample-time` and reads once: a
  rail above 950 mV stays there. next2 asks 950 mV exactly, so it reads lower and picks a bin's
  higher voltages. `rockchip,pvtm-temp-prop` is `<0 0>` in the factory tree: neither corrects for
  heat.

## 2026-11-26 — kexec: the HK1's clock 511 is vendor's tree

- The factory blob's CRU `assigned-clocks` start `<&cru 0x1ff>`, 511 in vendor 6.1's numbering;
  next2's start `<&cru 0x174>`, `XIN_OSC0_DIV`. The HK1's kexec'd next2 ran on vendor's tree, what
  kexec-tools takes from `/sys/firmware/fdt` without `--dtb`.
- Not so: both HK1 captures passed `--dtb` (kexec-tools `--debug`: 92046 bytes, next2's 91929-byte
  tree; vendor's is 103747), and next2 still asked for 511: which tree it parses is the next check.
- On the 3518, `kexec_once.py`'s load with `--debug`:
  `dtb: /usr/lib/tvb/fdt/7.3.6-tvb-rk35xx-next2/board.dtb`, 89112 bytes at 0x2700000, the kernel at
  0x200000. With its own tree the 3518 still goes dark.

## 2026-11-26 — PVTM measured as the vendor does

- `cpufreq-rockchip-pvtm.patch`: the measuring voltage asked as `(volt, INT_MAX)`, one
  `pvtm-sample-time` wait, one read, as vendor's `rockchip_get_pvtm_pvtpll`; the settle loop and the
  rate and voltage check gone.
- Each box booted once on it: R69-1 1539 (39 °C, bin 4), 3518 1498 (bin 3), 3518D 1556 (bin 5), M2
  Plus 1322 (bin 1); vendor 6.1's 1546–1558 (bin 5), 1545 (5), 1618 (6), 1361 (2). Both kernels
  measure at 950 mV (`vdd_cpu: ... at 950 mV`, `regulator-init-microvolt` 953000) and 1416 MHz,
  next2's built in (`CONFIG_ARM_ROCKCHIP_CPUFREQ_PVTM=y`) as vendor's. Vendor 6.1's `clk-pvtpll.c`
  and `rockchip_opp_select.c` carry nothing for the RK3528: its PVTPLL is BL31's, through SCMI, on
  both kernels. The 2.5–4% is unexplained; next2's bin a step lower runs each OPP higher.

## 2026-11-26 — kexec from vendor 6.1 into next2, on next2's own tree

- The HK1's session found it (`build/logs/hk1-rbox-k8s/`): the kexec'd next2 held a 104610-byte
  tree, vendor 6.1's with U-Boot's `/chosen`; kexec-tools 2.0.29 loads by `kexec_file_load` first
  (6.1 has `CONFIG_KEXEC_FILE`), which on arm64 takes the running kernel's tree. Forced to
  `kexec -c` with next2's file, next2 panicked at 0 s, `Failed to allocate page table page`: the
  file has no `/memory`, which U-Boot adds.
- `kexec_once.py`: `kexec -c`, and the entry's tree copied to `/var/tmp/kexec.dtb` with the running
  tree's `/memory`, `serial-number` and each `local-mac-address` (by node name) put in by `fdtput`.
- The 3518, vendor 6.1 into next2 7.3.6 by it: up in 33 s on its own tree (compatible
  `h96max-3518,rk3518-tvbox rockchip,rk3528`, 89460 bytes), `running`, no clock errors, `eth0`
  `00:ef:00:4a:43:a6` from vendor storage, `wlan0` `fe:fd:fc:99:08:5f` as a menu boot gives, the
  menu's default still 6.1.

## 2026-11-26 — the regression's vendor kernels, read against their last runs

- Video, case by case against each kernel's last run: no case that passed fails now. Changed: the
  3518D's 6.12 `decode h264i 1920x1080` pass to flaky; cases now skipped as past memory (the R69-1's
  next2 five, its 6.12 three, the 3518D's next2 one), from `video.py`'s larger allowance, 12 frames
  held and 512 MB spare, RAM the same (1467 MiB).
- Vendor failures new since 2026-11-22 are cases new since then: MPP's `conceal` (every codec),
  H.264 4:2:2 and grey through MPP, VP9 8192x8192 (an `rk_iommu` fault), HEVC encode 7680x4320 (5.9
  dB); the checks `drivers.unbound` (crypto, OP-TEE, `rkvtunnel`), `mtd_vendor_storage` deferred,
  6.12's `hdmi-jack.follows` (off with a screen) and AFBC rotate-90 and rotate-270 on vendor's VOP2.
  next2 passes each.
- `display-full` crashed on both vendor kernels: `DRM_CLIENT_CAP_COLOR_PIPELINE` gives `EINVAL` on
  them, and `color_pipelines` let it out. Now no pipelines where the kernel refuses the cap.

## 2026-11-26 — writeback, each format the datasheet lists

- `display.py` `writeback`: a quadrant pattern full screen captured through each
  `WRITEBACK_PIXEL_FORMATS` entry, each quadrant read back. The 3518, next2: `BG24`, `AR24`, `RG16`,
  `NV12` offered; `BG24` came back red and blue exchanged, `NV12` 13–15 codes off.
- `BG24`: the engine's "BGR888" writes B first in memory, DRM's `RGB888`.
  `drm-rk3528-vop2-writeback.patch` now offers `DRM_FORMAT_RGB888` for it.
- `NV12` of an RGB output: BT.601 limited within 1 code, BT.709 limited 25 off; read as BT.601.
- After: `RG24`, `AR24`, `RG16`, `NV12`, 4 passed at 1920x1080.

## 2026-11-26 — VDPP colour conversion, the datasheet's BT601_l/BT601_f/BT709_l/BT709_f

- next2's VDPP copies the output queue's colour fields to the capture queue: no conversion, and none
  claimed.
- MPP develop's `mpp/vproc/vdpp/` (`vdpp`, `vdpp2`, `vdpp3`, `hwpq_vdpp_proc`, `vdpp_api`,
  `vdpp_common`): no matrix, range remap or YUV-RGB step on pixels. `sw_dci_csc_range` (DCI reg3 bit
  3, 0x10EC) tells the histogram the input's range; `src_range` scales the black-bar threshold
  (`bbd_det_blcklmt * 219 / 255 + 16`). The ZME's `format_in`/`format_out` choose 4:2:0 or 4:4:4. No
  register drives the datasheet's conversion: ❓.

## 2026-11-26 — RGA against the datasheet

- New `video.py` convert cases, failing first on next2: `BX24` either way, `NV15` and `NV20` sources
  (made from P010/P210, packed four samples to five bytes), 4096x2304 and 4608x2592 destinations.
  3840 to 4608 hung the RGA for good: `v4l2-ctl` in `v4l2_m2m_cancel_job`, a hung-task trace every
  two minutes, the RGA unusable until a reboot.
- `media-rga-recover-timeout.patch`: a 1 s watchdog a job; past it the IOMMU reset by an empty
  domain, the core by vendor 6.1's `rga2_soft_reset` (`SYS_CTRL` bits 3, 4 and 6, bit 0 polled), the
  buffers failed.
- `media-rga-rk3528-formats.patch`: XRGB32 (ARGB32's format, a source's alpha swap lost on
  XBGR8888); NV15/NV20 sources by `SRC_INFO` bits 27 and 28 as vendor sets them, and vendor's forced
  tile read for a 10-bit source neither scaled nor turned (its rows' first 16 pixels read from pixel
  192 on without it); corner addresses in bytes; destination 4096 a side (vendor's `rga2e` output
  range). Vertical upscale measured: a source 2048 wide to 4096x2304 39.7 dB, 2064 wide 31.3, 2560
  wide 21.6, horizontal alone right at 2560: refused past 2048 wide.
- `media-rga-csc-quantization.patch`: RGB to YUV was BT.601 full range (white 255, red 77/85/255)
  under a format saying limited; now by `ycbcr_enc` and `quantization`, vendor's mode numbers.
- `v4l2-ctl` does its gets and its capture try before its output set: a refusal is read from the
  frame's size. The 3518, next2: 27 convert cases, 25 pass, `dst-past-4096` and `vup-past-2048`
  refused.

## 2026-11-26 — system blocks against the datasheet

- `probe.py` DMA memcpy, by `dmatest` (`CONFIG_DMATEST=m` in the next2 fragment): before, no module;
  after, the 3518, `dma0chan6` 20 copies, 0 failed, `dma0chan2` and `dma0chan3` alike.
- Against the factory tree: one DMAC (`dma-controller@ffd60000`), as vendor; the USB3 port
  `dr_mode = "host"`; `i2c6` and `i2c7` disabled, no client wired. SARADC: all four channels read.
- Crypto: next2's engine serves AES ECB/CBC/XTS, MD5, SHA-1/224/256 and SM3; vendor 6.1 serves none,
  its crypto device unbound, every algorithm the CPU's. The datasheet's HMAC, other AES modes, SM4,
  DES/TDES and RSA: no driver, a todo.

## 2026-11-26 — JPEG decode, SAI samples and IEP2 modes against the datasheet

- JPEG decode's 48x48 minimum: 48x48 and 64x64 against FFmpeg's software decode, 67.1 and 67.0 dB;
  32x32 and 16x16 end in `driver decode error`, the frame flagged corrupt. `video.py` decodes MJPEG
  48x48 now: 59.2 dB. Its 76 Mpixel/s: 1080p at 313 fps, about 650.
- SAI samples: each card offers S16, S24 and S32; `box.py` audio plays each at 48 kHz, 2 s in 2.000
  s on S/PDIF, the codec and HDMI.
- IEP2: `media-rockchip-iep2.patch` sets `IEP2_DIL_MODE_I2O2` alone; the datasheet's other modes are
  a todo.

## 2026-11-26 — the crypto engine: more ciphers, HMAC, recovery, priorities

- `crypto-rockchip-rk2-more-ciphers.patch`: AES CTR, SM4 ECB/CBC/CTR, DES and TDES ECB/CBC, each by
  its version register. R69-1, next2: all pass their self-tests. CFB and OFB were added, then
  dropped: the kernel has no test vectors for them (`alg: No test for ofb(aes)`).
- Version registers, read with the engine pinned active (`power/control` on): AES `0x3717ff`, DES
  `0x370033`, SM4 `0x3007ff`, HASH `0x100187`, HMAC `0x10001b`. A first read with the engine
  suspended gave `0x5` everywhere, meaningless: the rule on `/dev/mem` broken, the box unharmed.
- `crypto-rockchip-rk2-hmac.patch`: HMAC_VERSION read as the hash register first offered
  `hmac(sha1)` and `hmac(sha512)`; SHA512 HMAC timed out on DMA at boot. Read as Rockchip's own list
  in order (SHA1, SHA256, SHA512, MD5, SM3), `0x1b` gives SHA1, SHA256, MD5, SM3: SHA1, SHA256 and
  MD5 pass; SM3 fails on a wrong digest and is not offered.
- After that one SHA512 HMAC timeout every engine job timed out until a reboot: the driver pulsed
  the CRU reset with the engine's DMA busy. `crypto-rockchip-rk2-recover-timeout.patch` resets as
  Rockchip's driver does, `RST_CTL` `SW_CC_RESET` polled. With
  `crypto-rockchip-rk2-test-failure.patch` (debug), a provoked timeout and a provoked wedge: the
  next hash runs, 98 and 97 MB/s.
- Userspace cannot reach the engine: on 7.3 AF_ALG binds only names in an allowlist
  (`/proc/sys/crypto/af_alg_restrict`), and never an async driver (`AF_ALG_CRYPTOAPI_MASK`). The
  bench is `tcrypt` (`CONFIG_CRYPTO_BENCHMARK`), each driver named.
- tcrypt's multi-update hash test oopsed in the fallback (`sha1_ce_transform`, a read past the
  caller's stack): the driver passed the fallback every request flag, the core's own among them.
  `crypto-rockchip-rk2-hash-fallback-flags.patch` passes `MAY_SLEEP` alone, as the RK3288 driver.
  tcrypt's multi-update rates (3–4 GB/s) are its own artefact: the CPU's `sha1-lib` shows them too.
- tcrypt, R69-1, MB/s at 256 B and 4 KiB: `ecb(aes)` engine 16/245, `aes-ce` 401/1224; `ctr(aes)`
  15/212 against 322/974; `sha256` 6/96 against `sha256-lib` 205/613; `hmac(sha1)` 5/85 against
  155/551; `md5` 6/95 against 129/176; `ecb(sm4)` 15/175 against `sm4-generic` 34/35; `ecb(des)`
  16/176 against 29/29; `sm3` 6/94 against `sm3-lib` 56/83. Every engine algorithm was at 300, tied
  with the CPU's and winning the tie. `crypto-rockchip-rk2-priority.patch`: AES, MD5, SHA and their
  HMACs at 200, under the CPU's and over `aes-lib`'s 110.
- `box.py` read tcrypt's lines by counting the log's lines; a full log buffer drops old ones, so
  late results and both recovery checks read nothing. Now by a marker written to `/dev/kmsg`.
- `kexec_once.py` took `memory-controller` for the memory node when run from next2. Matched by name
  now. Kexec from next2 into next2 resets the box; from vendor it boots: a todo.

## 2026-11-26 — IEP2 reads the frames either side (I5O2)

- `media-rockchip-iep2.patch`: I5O2, the previous, current and next frames read, as MPP's motion
  mode; FFmpeg's `0061` feeds it a frame ahead and drains at the end with `V4L2_DEC_CMD_STOP`.
- The test's two-input graph (the filter beside `bwdif`, through `psnr`) timed out in the drain: the
  core's stop marks the last frame but schedules no job, so with the job before it done the last one
  never ran. A single-input graph hid it: its stop came while a job ran. The driver's stop now
  schedules.
- Against `bwdif`, luma PSNR by output frame, the 3518: I2O2 42.4 at its worst; I5O2 39.6, 43.3,
  43.8, 43.7, 41.3, 31.6. The first and last frames, given themselves for the missing neighbour,
  wove moving fields. They run I2O2 now: 42.8, 42.4, 43.6, 43.7, 42.4, 43.0.
- With the priorities and the marker, R69-1, debug next2: `box.py --suite crypto` passes, every
  default the fastest at 4 KiB (20 algorithms; `xts(aes)` 216 engine, 868 `xts-aes-ce`), the next
  hash after a provoked timeout and wedge 95 and 93 MB/s, no oops.

## 2026-11-26 — rkvenc's sources past the ten: 4:4:4 in, 16-bit RGB refused

- MPP's VEPU5xx format enum runs 0–15: ARGB1555 3, YUV400 10, AYUV2BPP 11, YUV444SP 12, YUV444P 13,
  ARGB4444 14, AYUV1BPP 15. Its HALs never drive 12–15 or 3: no plane offsets, the HEVC buffer setup
  refusing them, a 4:4:4 chroma stride of half the luma's. AYUV2BPP and AYUV1BPP have no V4L2
  format.
- `media-rkvenc-rk3528-more-sources.patch`, the 3518, `video.py` input, H.264: NV24 passes at 35.3
  dB, with the chroma stride twice the luma's, in bytes as V4L2 lays it; MPP's half would read the
  chroma wrong. NV12 47.3, NV16 39.9 beside it.
- An RGB555 source (ARGB1555, MPP's U-V swap) hung the SoC past its watchdog: no reset in five
  minutes, a power cut, nothing in pstore. ARGB1555 and ARGB4444 are not offered; 4444 untried.
- FFmpeg had no V4L2 map for NV42 or planar 4:4:4: `0064` adds them, for NV42 and YUV444M.
- With `0064`, NV42 and `yuv444p` (YUV444M) encode as NV24 does, 35.3 dB, YUV444M with MPP's U-V
  swap. `yuv444p` into Matroska first crashed FFmpeg: the global header's black frame, from
  `av_frame_get_buffer`, holds every plane in `buf[0]`, and the multi-buffer copy read `buf[1]`.
  `0065` copies each plane by rows at the driver's stride.

## 2026-11-26 — a decoded 4K picture read by the CPU, cached

- The todo's cached capture buffers were there: rkvdec and Hantro set `allow_cache_hints`, and our
  FFmpeg's `0037` asks for non-coherent CAPTURE buffers with `v4l2request=v:,cacheable=1`.
- The 3518, next2, `video.py` readback at 3840x2160: H.264 61.6 fps kept, 11.6 copied uncached, 49.0
  cached; HEVC 116.6, 11.6, 49.7. Frames cached and uncached hash alike (framemd5), and match
  FFmpeg's software decode. The MB/s the case derives (2980 cached for H.264) is above the board's
  RAM read: copy and decode overlap, so the frames a second are the measure. A cached decode nobody
  reads costs its upkeep: 0.83 s against 0.74 s for 63 frames of 4K HEVC.
- `video.py` readback times the cached copy against the plain decode and fails one whose frames
  differ from the uncached.

## 2026-11-26 — the decoder's ½ downscale, read in MPP

- MPP's RK3528 entry: `vdpu382`, `cap_down_scale = 1`. `vdpu382_setup_down_scale` sets
  `reg012.scale_down_en`, all four `reg029` ratios to 2, `reg030`/`reg031` strides of half the
  frame's in 16-byte units, and `reg198`/`reg199` to offsets in the decode buffer: the half-size
  copy follows the full picture, luma at the frame's NV12 size, chroma after it. No ¼ ratio, no
  10-to-8-bit flag on `vdpu382`. Nothing in the files read turns it on: a frame's `thumbnail_en`
  gates it, `MPP_FRAME_THUMBNAIL_MIXED` the only mode used.
- Our `rkvdec-vdpu381-regs.h` has the fields. On V4L2 a smaller CAPTURE than the stream needs the
  full picture kept as a reference elsewhere: internal reference buffers, the copy in the CAPTURE
  buffer, as Hantro's post-processor does.

## 2026-11-26 — IEP2 4:2:2

- MPP's IEP2: `IEP2_FMT_YUV422 2`, `IEP2_FMT_YUV420 3`; `CONFIG0` source format bits 1:0, swap 5:4,
  destination 9:8 and 13:12; `SP_VU` 1. A semi-planar chroma stride is the luma's. MPP's decoder
  sends 4:2:0 alone; no 4:2:2 path was ever driven.
- `media-rockchip-iep2.patch` offers NV12, NV21, NV16 and NV61 each side. `video.py` gains an
  interlaced 4:2:2 clip, `h264i422`, de-interlaced against `bwdif` in 4:2:2.

## 2026-11-26 — PVTM a bin low: vendor's read, step by step

- Vendor's `rockchip_get_pvtm_pvtpll` (develop-6.1): an OTP `pvtm` cell first, used if set; then the
  rate, the voltage (`volt`, `INT_MAX`), one `usleep_range(sample_time)`, one `regmap_read` at
  `pvtm-offset`, a temperature term from `pvtm-temp-prop`. The 3518's tree has no `pvtm` cell
  (`leakage`, `opp-info`, `mbist-vmin`) and a zero `temp-prop`: vendor measures as we do, the same
  order, register and window. `clk-pvtpll.c` has no RK3528 table, the CPU clock is SCMI on both.
- Left: the rail. Both ask 950 mV of the PWM regulator; mainline's duty for it may not be vendor's.
  Next: the PWM's period and duty in debugfs, vendor and next2, at one OPP.

## 2026-11-26 — the mainline patches against checkpatch

- `checkpatch.pl --strict` over the 135 next2 patches: 97 clean. The errors are imports (the W132D
  patches without a `Signed-off-by`, Gaignard's AFBC formats) and our `afbc-nonsplit` keeping
  `v4l2-ioctl.c`'s one-line `case` style. Fixed: the Seekwave binding, now described and split from
  its vendor prefix; `pm-config`'s bindings split from the driver, twice; an alignment in
  `iommu-rockchip-attach-only`. Left as checkpatch flags them: the `MAINTAINERS` note on each new
  file, an entry naming its maintainer; `esmart-regions`' `reg_field` array, built at run time; the
  macro arguments `crypto-rockchip-rk2-priority` shows outside its hunk.
- The README missed `media-rkvenc-recover-timeout.patch` and the Seekwave binding; its
  `source-formats` row said grey, which is refused.

## 2026-11-26 — the FE PHY's temperature switch, read in vendor's driver

- The RK3528's integrated FE PHY (`0x00441400`) is vendor's `rk630phy.c`, its T22 branch (address
  2). Every 500 ms to 1 s `rk630_phy_service_task` reads `rockchip,thermal-zone`; at or under 85 °C
  page 6 register 0x14 bits 7:6 read `11` (receive detect at 260 mV, init `0x10c8`), over 85 °C
  `10`. No hysteresis. The same task switches page 6 register 0x10 between `0x5540` and `0x555e` by
  its no-signal and packet counts. `rk630,phy-disable-switch` turns both off, 0x14 left at `0x1088`.
- Mainline's `rockchip.c` writes `0x1088` once: vendor's over-85 °C and disabled setting, at every
  temperature. A change needs a cabled link to test; none on the 3518.

## 2026-11-26 — next2's 10-bit pictures, unchecked until now

- `video.py` counted next2's 10-bit decodes (`count_only`): our FFmpeg's `v4l2request` mapped the
  decoder's NV15 and NV20 to `yuv420p10` and `yuv422p10`, then offered no download format, so no
  10-bit picture was ever compared. A frame count passes a decoder writing garbage.
- FFmpeg `0066` unpacks NV15 and NV20 on download to P010 and P210, keyed on the CAPTURE format so
  other packed 10-bit layouts stay out. `video.py`'s `rkvdec` engine downloads 10-bit like 8-bit,
  each frame hashed against FFmpeg's software decode.

## 2026-11-26 — the HK1's next2 regression: its eMMC would not write

- The release 7.3.6 next2 on the HK1: `I/O error, dev mmcblk1 … op 0x1:(WRITE)` at 4.3 and 6.1 s,
  the superblock among them; `invalid driver type` and
  `Can't reduce the clock below 52MHz in HS200/HS400 mode` beside them. `systemd-remount-fs` failed,
  root stayed read-only, `onbox.py` died on `state.json`. The same kernel boots the 3518, 3518D, M2
  Plus and R69-1 from eMMC cleanly: the HK1's chip or its next2 tree, handed to its session.
- The regression had set the default to next2 for that boot, and a read-only root could not put it
  back. Out: the vendor tree fixed up on the host with the live memory, serial and MACs, a manual
  `kexec -c` with a direct `kexec -e` so the hardware watchdog stayed armed, the default restored
  from vendor 6.1. Root `clean`, an orphan cleanup only.
- Before the HK1 deployed, `build/out/debs` held the 25th's `+debug` kernel and module debs beside
  the release ones; its deploy refused the mixed set. Moved to `build/stale-debs`. The four other
  boxes had installed the release `7.3.6-0~local`.
- Cause, likely: the HK1 is the only RK3528 tree at HS400ES (`mmc-hs400-enhanced-strobe`, 150 MHz);
  the four others run HS200 at 100 MHz or less. Mainline's `sdhci-of-dwcmshc` takes the RK3528 as
  the RK3588: HS400 transmit and command taps at 90° (0xA, 0x8, `EN_SRC_CLK_NEG`), strobe tap 4,
  strobe delay 0x16, no lock-value selection. Vendor's `rk3528_drvdata`: transmit 6, command 6 on
  both clock edges, strobe 3, strobe delay 10, the DLL's lock value selected on every tap,
  `ORI_GATE` on the receive clock. `mmc-sdhci-of-dwcmshc-rk3528-taps.patch` gives the RK3528 those;
  the RK3576 and RK3588 keep theirs. The 52 MHz line fits as aftermath: after an error the core
  lowers the clock still at HS400 timing, and the driver skips the DLL. Untested.
- With the taps patch, the HK1 did not come back: a kexec from vendor reset at once, nothing logged;
  `boot_once.py` then put next2 on the menu for one boot, and it never reached the network, a power
  cycle alike. Its hook restores the menu only once the initramfs runs, so a kernel hanging earlier
  boots again at each reset. The patch is out of the conf until a box with a serial console shows
  what it does: it changes the HS200 path of every RK3528 tree too.
- From the HK1's serial (`build/logs/hk1-rbox-k8s/next2-emmc-taps-boot-once.log`): with the taps
  patch next2 boots, `invalid driver type` at 2.69 s, then from about 25 s every eMMC read fails,
  132 lines of `I/O error, dev mmcblk1, sector 0 op 0x0:(READ)`; root never mounts. Without it only
  writes failed: the vendor numbers on mainline's sequence read worse, not better. The patch stays
  out. Recovered over serial by the HK1's session, `default l3`.
- The HK1's next2 tree at HS200 (`mmc-hs400-1_8v` and `mmc-hs400-enhanced-strobe` dropped, as the
  four other RK3528 trees run), until next2's HS400 works on this card: the patch's harm exception.
  Installed with the release kernel, one menu boot by serial due.
- The HK1 at HS200 on next2, by one serial menu boot: root read-write, HS200 at 148.5 MHz, `fio` 512
  MiB direct write 66.1 MiB/s with crc32c verify, read 114 MiB/s, a second verify pass clean, no mmc
  error. The `invalid driver type` lines are there too: harmless. HS400ES on next2 stays a todo.

## 2026-11-26 — the batch's regression, next2 against vendor 6.1

- Failing as this morning: input and cooling parity (`hdmi_cec_key`, `devfreq-dmc`), the PVTM bins.
  The recovery cases and the crypto recovery read untested: a release build has no knobs.
- next2 runs hotter: R69-1 idle 53.3 °C against 44.9, CPU load 61.6 against 53.8, soak 66.6 against
  59.4; 3518D idle 53.3 against 47.7. Both sit a PVTM bin under vendor, a higher voltage at each
  rate.
- 3518D eMMC sequential write 30.8 MB/s against vendor's 37.6, at the tree's 50 MHz on both.
- glmark2 on next2 116–120 against vendor's 54 on both boxes, lima against Mali's own driver:
  checked as a too-good number, its rates and frames still to read.
- R69-1 `crypto.bench.ecb(des)`: the engine's 4 KiB rate missing (`16/-`), 176 MB/s this afternoon;
  the 3518D's measured.
- HS200 on the HK1 is a workaround, not the fix. The fix is HS400ES's own delay line, measured:
  `mmc-sdhci-of-dwcmshc-test-taps.patch` (debug) sets the HS400 transmit, command and strobe taps
  while the card runs; one menu boot at HS400ES on a debug kernel, root read-only as reads work,
  then each tap against writes to an eMMC boot partition, backed up first and read back.

## 2026-11-26 — next2's 10-bit, HDR10 and 4:2:2 interlaced, compared

- With FFmpeg `0066`, the 3518 on next2: every H.264 10-bit and HEVC Main10 size from 1080p to
  8192x4320 matches FFmpeg's software decode, frame by frame, where until now only frames were
  counted. HEVC Main10 4K 104 fps.
- `hevc10hdr` (4K HEVC Main10, BT.2020, PQ, a 1000-nit mastering display, MaxCLL 1000): decoded in
  hardware at 106.5 fps, its mastering display, light levels, BT.2020 and `smpte2084` as software
  gives them. The `hdr` case first failed on its own parser: FFmpeg 9 writes "Mastering display
  metadata" capitalised.
- `h264i422` (High 4:2:2, interlaced): luma exact, chroma off, U 17 dB and V 9 dB; progressive 4:2:2
  (`h264422`) exact. MPP's `vdpu382` H.264 HAL sets the same strides for 4:2:2 and 4:2:0, frame or
  field, and no chroma plane register exists: next, vendor's MPP on the same clip.
- VP9 profile 2 on next2, the 3518: every size to 8192x4320 matches software frame by frame. 4K, the
  clip 61 times over less once, to drop the start-up: 65 fps linear, 83 fps AFBC.
- M2 Plus: next2 as the others (parity, PVTM), and Wi-Fi: soak ping loss 1.1%, loaded download 120
  Mbit/s against the last run's 134. Its vendor 6.12 hung after its reboot test until a power cut by
  hand (the M2 Plus is on no strip port). Not hotter on next2. The 3518: idle 48.9 °C against 43.1,
  CPU load 59.4 against 53.1, soak 66.1 against 60.
- The rule's names: the run took `.local` names, and this Mac lost them mid-run; collected again by
  bare name (`AGENTS.local.md`), the R69-1 as `cnc` past the Mac's own ssh alias.
- `h264i422` on vendor 6.1 through MPP: the decoded frame's chroma U 17.5 dB, V 9.2 dB, as next2's;
  MPP's de-interlaced frames worse. The datasheets (RK3528, RK3528A, RK3518) list H.264 BP/MP/HP
  only, neither High 4:2:2 nor High 10, both of which decode exact, and say YUV422 output "is
  supported by H.264"; of fields they say nothing. So the hardware does it, and both drivers miss a
  step. A refusal patch refuses it on the RK3528 until ours decodes it.
- `h264i422`, narrowed on next2 with a debug kernel (no refusal), each run checked for hardware
  frames: FFmpeg decodes in software after the refusal despite `-nosw_fallback`, which made two
  experiments read as fixes until checked.
  - Luma exact in every variant: intra only, no deblocking, CAVLC. So the bitstream parses right.
  - Row buffers ruled out: each at 400%, alone or all, the same U 14.85 / V 9.79 dB.
  - The SPS height as the frame's, not the field's: no change, and the first frame breaks.
  - x264's `fake-interlaced` with `tff=1` failed as MBAFF did: `tff=1` turns MBAFF back on, so that
    clip was MBAFF too.
  - The chroma picture is mispredicted, not misplaced: no constant row shift fits; flat areas a
    shade off, errors every 32 chroma rows carried down and right, as intra prediction carries them.
  - MPP's "same failure" was read from frames not aligned one to one; not evidence.
- A clip that really is `fake-interlaced` (`frame_mbs_only` 0, `mb_adaptive_frame_field` 0, read
  back with `trace_headers`): bit-exact in hardware. The fault is 4:2:2 in MBAFF. The refusal is
  narrowed to it (`media-rkvdec-rk3528-refuse-mbaff-422.patch`); field pictures (PAFF) untested, no
  encoder at hand writes them. `video.py` gains `h264i422frame`; the debug row-buffer and SPS
  patches go, their answers here.
- The de-interlace case judged luma alone; it now judges chroma too, the psnr parse shared with the
  decode cases. `h264i422frame` is signalled progressive (FFmpeg's libx264 writes no field order
  under `fake-interlaced`), so the case names `setfield=tff` on both sides; without it the two
  de-interlacers guessed opposite orders, 28.8 dB. IEP2 on the 3518, against bwdif: 4:2:0 42.4 /
  36.1 dB, 4:2:2 42.3 / 38.7 dB (luma / worst chroma).

## 2026-11-26 — the RK3528's delay-line taps, read after the DLL locks

- The earlier taps patch read the DLL's lock value before the DLL was started: every tap was set
  against a stale lock, hence every eMMC read failing on the HK1. Rockchip's
  `dwcmshc_rk3568_set_clock` reads it once the DLL locks, as `(STATUS0 & 0xff) * 2`, then sets the
  receive clock (gated), transmit (HS200 12, HS400 6), command (6, both edges, HS400) and strobe (3)
  against it. The patch now does the same, HS200's transmit tap included; checkpatch clean.
- The HK1 on next2's HS200 tree failed card init one boot in two (`error -110`, from its serial):
  HS200 there is no workaround either.
- Each box by kexec into next2 with root read-only, then a 512 MiB direct read twice and three 4 MiB
  random patterns written direct to the unused `boot0` and read back, `boot0` zeroed after:
  - 3518, HS200 99 MHz: reads agree, writes verified, no eMMC errors; vendor 6.1 the same at 100.
  - 3518D, high-speed 49.5 MHz: the same; vendor at 50.
  - R69-1, HS200 99 MHz: the same; vendor at 100. The read hashes differ between kernels where
    vendor's read-write root wrote in the first 512 MiB between runs; within a kernel they agree.
  - M2 Plus: off the network, not checked.
  - HK1, vendor 6.1 only so far: HS400ES at 100 MHz, not the tree's 150, all clean. next2 drove
    HS200 at 148.5 MHz.
- kexec next2 into next2, the 3518: reset, back on 6.1 by the watchdog and the default; it
  reproduces. Ruled out: the watchdog (89 s, next2 on the network in ~20 s); `/proc/kcore`, absent
  on vendor too. kexec-tools places the second kernel's segments higher from next2 (initrd
  0x7b00000, tree 0x8dea000, purgatory 0x8e00000) than from vendor (0x4130000, 0x2700000,
  0x2716000): next2 keeps its own tree and initrd reserved at exactly the addresses vendor's kexec
  used. Both kernels see one RAM range from 0x200000, no holes, no secure reservation, so the higher
  placement alone explains nothing yet. pstore after the reset is empty on vendor, which maps
  ramoops at the same 0x110000: the second kernel's console needs a serial line.
- glmark2 at 2.2× vendor on next2 (3518D 117 against 53, M2 Plus 116 against 54): both bind `lima`
  with the same Mesa, `simple_ondemand`, 700/800 MHz OPPs. DDR during the run: vendor's
  `dmc_ondemand` holds 666 MHz, next2's fixed 786, 18% at most. The clock tree during the run:
  vendor's `scmi_clk_gpu` at 300 MHz, enable count 0, while its devfreq reports 800; next2's at 800,
  enabled. Vendor's OPP never reaches the GPU clock, so the GPU runs at its 300 MHz floor (800/300 =
  2.7×, the rest DDR and the CPU). next2's number is the GPU's; vendor's is vendor's gap. From the
  clock tree's rate, not a measured clock: likely, not verified.
- `crypto.bench.ecb(des)` read "not run" on the R69-1 and M2 Plus: `ecb-des-rk2` had no 4096 B rate.
  On the 3518 five tcrypt runs give every size, 177 MB/s at 4096 B. The runs kept no kernel log, so
  the bench now names tcrypt's own failure line where a size has no rate.
- "next2 idles 5–8 °C over vendor" was the run's order, not the kernel. `temp.idle.c` was read once
  at the start of each kernel's run, and the kernels run in turn: on the 3518D vendor 6.1 47.7,
  vendor 6.12 52.7, next2 53.3, both later kernels warm from the tests before. Measured alike, two
  minutes idle each: both kernels 44.4 falling to 42.7 °C, both at 1416 MHz the whole minute (the
  3518D's table is 1200 and 1416), neither with cpuidle. The CPU rail: next2's PWM sets 1667 ns of
  5000 for vendor's requested 1700, a 24 MHz tick down, ~3.8 mV on the 746–1201 mV map: not heat.
  `temp.idle.c` is now read once the box stops cooling (no lower reading for 60 s, 300 s at most),
  with `temp.idle.cooled.s` beside it. The todo item goes.
- The 3518D's CPU stays at 1416 MHz idle on both kernels: one transition in 321 s of vendor 6.1;
  forced through `userspace`, 1200 reaches `scmi_clk_cpu`. The governor skips 1200 as inefficient,
  the energy-model todo's case, not a clock that will not move.
- The 3518D's eMMC write "18% under vendor" was the run's order too: in that run vendor 6.12 wrote
  32.8 against 6.1's 37.6, reads equal on all three. Alternating kernels, two minutes' rest each,
  the suite's fio write (512 MiB, 1 MiB, depth 32, direct, 30 s) twice a boot: vendor 31.0, 32.4,
  34.0, 34.0; next2 33.2, 33.6, 32.5, 31.0 MB/s. Means 32.9 and 32.6: no gap. The todo item goes.
- PVTM against the CPU PWM: next2's `pwm-rockchip` rounds the duty down (`mul_u64_u64_div_u64`),
  1667 of 5000 ns read back for 1700 asked, one 24 MHz tick, ~3.8 mV on the 746–1201 mV map; about
  1% of a ring oscillator's count at most, short of the 2.5–4% gap. Vendor's actual duty unread: a
  `/dev/mem` read of the PWM went to registers whose bus clock `pclk_pwm0` next2 gates between calls
  (enable count 0; vendor keeps it at 1), and read 0. Against the rule; nothing hung.
- Vendor's `pwm-rockchip` rounds the duty to the nearest tick (`DIV_ROUND_CLOSEST_ULL`), mainline's
  down, as the PWM API asks of `.apply`: for 1700 ns, vendor 41 ticks (1708 ns), next2 40 (1667). On
  the 746–1201 mV map: vendor ~901.4 mV, next2 ~897.0 at the same OPP, next2 4.4 mV lower at every
  OPP the rounding hits. The direction PVTM's lower count points to; likely not all of it.
- The M2 Plus "down" at 01:02 UTC was a suspend: logind logged "Power key pressed short", most
  likely the IR remote pressed by accident, then suspend (deep) and a wake later on its own. Up
  since its last regression; not cycled, no fault.
- IR remotes across boxes: the 3518, 3518D and M2 Plus trees take nine remote codes each, the HK1
  eleven, the R69-1 nine; `0xff00`, `0x1dcc`, `0x7f80`, `0xfe01`, `0xdd22`, `0x3bc4` and `0x4040`
  are on most, each with a power key. One remote's power press reaches every box that takes its
  code: the M2 Plus's 01:02 suspend fits a press meant for another box. Stock Android has the same
  tables. A dual-mode remote paired over BLE reaches its own box alone.
- The glmark2 gap, by scene (`build`, fps): 3518D vendor 6.1 with `SCMI_CLK_GPU` at 300 MHz 86; the
  HK1 vendor 6.1 at 800 MHz 108, vendor 6.12 128 (the HK1 session, its tree's `core` on
  `SCMI_CLK_GPU`, `dc27cb7`); next2 177 (3518D), 192 (M2 Plus). The clock is real and worth about a
  quarter; vendor at 800 MHz is still 1.4–1.6x short of next2. The other trees name `ACLK_GPU_MALI`
  as `core`, so vendor's devfreq moves the CRU clock and leaves `SCMI_CLK_GPU` at 300 MHz.
- `crypto.bench.sm3` at 4 KiB: the engine 97–102 MB/s against the CPU's 80–85 on the three RK3518
  boxes; on the M2 Plus (RK3528, a faster CPU) the CPU 104 against the engine's 93 (96 last run,
  inside the slack then). One priority serves both SoCs: the engine stays the default, freeing the
  CPU; the M2 Plus's line fails by 1%.
- The HK1 on next2 with the corrected taps patch, its HS200 tree, three boots by kexec, root
  read-only: HS200 at 148.5 MHz each time, no `-110`, no "Can't reduce the clock" line, no eMMC
  error; 512 MiB direct read 75.6–76.6 MiB/s, hashes agreeing; three 4 MiB `boot0` writes a boot
  verified, 51.5–59.5 MiB/s. Before the patch, card init failed one boot in two. `kexec_once` first
  refused the HK1 and the M2 Plus: no `fdtput`, and a 22 November `tvb-base` without
  `KExecWatchdogSec`; rebuilt and installed with `device-tree-compiler`.
- The M2 Plus's GPU rail, the HK1 session's question: vendor 6.12 drives `vdd_gpu` at full PWM duty
  (5000 of 5000 ns, 1148 mV, the regulator's top; the OPP table's is 1000) while the GPU idles, 873
  mV only while it renders; vendor 6.1 holds 873 mV. Handed to the lima patch's owner.
- The HK1 at HS400ES on next2, the same three boots with its tree's `mmc-hs400-1_8v` and
  `mmc-hs400-enhanced-strobe` back: enhanced strobe at 148.5 MHz each time, no eMMC error; 512 MiB
  direct read 102.0–102.3 MiB/s (HS200 76), hashes agreeing; `boot0` writes verified, 54.7–62.0
  MiB/s, the first boot's 20.4, 10.2, 11.2. The HK1's next2 tree drops its HS200 hunk; the
  regenerated `board.dtb` decompiles, sorted, to the tree tested.
- The 3518's idle heat, controlled: vendor 6.1, then next2 by kexec, then 6.1, each idle 15 minutes,
  read every 3: next2 settles at 44.4 °C from 9 minutes, 6.1 at 39.4–40.0 from 7. A real ~4 °C gap
  on this box, where the 3518D and R69-1 measured alike show none; back on the todo page, scoped to
  the 3518. Its Seekwave Wi-Fi, the power domains and the clocks left on are where the boxes differ.
- The 3518 again, an hour later: 6.1 at 39.4 °C, then next2 by kexec steady at 37.2 for 12 minutes.
  Two controlled comparisons on one box, +4.4 and −2.2 °C: the shelf's own drift, as the other
  boxes' regressions start and stop beside it, is larger than any kernel gap. Interrupts at idle
  (11: ~330/s both; IPI5 79 against 134/s), Wi-Fi power save off on both, 294 against 389 clocks
  enabled: no difference yet tied to heat. The todo now asks for a reference box read at the same
  moments.

## 2026-11-27 — the HK1's first full next2 regression, HS400ES

- `build/validate/regression/2026-11-27/hk1-rbox-k8s`: next2 with the HS400ES tree and the corrected
  taps: every step done; storage on the HS400ES root, display, the video suite's 16384x8640 encode
  (refused by next2's 4096 clamp) all pass. Failures: input and `bt_default` parity, a PVTM bin,
  `crypto.bench.sm3` (the RK3528's CPU 104 against the engine's 79 MB/s, as the M2 Plus), and 10-bit
  decode and 4:4:4 encode input "broken".
- Those video failures were a stale FFmpeg: the HK1's `ffmpeg9` was installed 26 November 14:58,
  before `0064`–`0066`, over the deb the runner had placed and marked `.installed`; the runner
  trusted the marker. `regression.py` now also compares each deb's `md5sums` with dpkg's installed
  copy (`/var/lib/dpkg/info/<package>.md5sums`; for a deb that ships none, the list dpkg writes,
  each data file's MD5 in archive order), and reinstalls on a difference. Checked against the HK1:
  `tvb-base` and the next2 kernel match, `ffmpeg9` differs.
- Vendor 6.1 on the HK1: the video step's 16384x8640 H.264 encode left the box off the network, no
  watchdog reset; port 0 cycled after an hour. The 2 GB boxes skip that case for memory. The HK1
  session's `0067` refuses past 8192 in FFmpeg; the kernel wedge is its todo.
- The HK1's next2 video cases again with the current `ffmpeg9`: H.264 10-bit, HEVC Main10, VP9
  profile 2 at 1920x1080, 1080x1920 and 3840x2160, their concealment, `hevc10hdr` decode and its
  signalling, every H.264 encode input (`nv24`, `nv42`, `yuv444p` 35.3 dB): all pass.
- Vendor 6.12's rail, the HK1 too: from boot until the GPU first sets a voltage, its supply's PWM
  sits at full duty, `vdd_logic` at 1006 mV, the regulator's top; 912 mV at 800 MHz, and held after.
  General to 6.12, as on the M2 Plus's `vdd_gpu`; with the lima patch's owner.
- next2 does not share vendor 6.12's full-duty rails: the M2 Plus booted into next2, 86 s up, GPU
  suspended and never used: `vdd_gpu` 1350/5000 ns, 824 mV; `vdd_cpu` 3900/5000, 964 mV; `vdd_logic`
  2800/5000, 874 mV. The HK1 session traced 6.12's to Rockchip's enable path applying
  `regulator-init-microvolt` only at duty 0, after upstream's `pwm_regulator_init_boot_on`.
- The HK1 session's 6.12 regulator fix on the M2 Plus, a real boot of the 05:26 debs: `vdd_gpu` 900
  mV at 2200/5000 ns with the GPU never used, where it sat at 1148. Installing that kernel moved the
  M2 Plus's default to `l0`, next2 (no `U_BOOT_DEFAULT` there), and its next reboot came up on
  next2: put back to `l3`, the todo's case again.

## 2026-11-27 — driver gaps: the PWM rails' minimum, composite in split 03

- `regulator-pwm-reach-the-requested-minimum.patch`: `pwm-regulator` set the duty its formula gave
  and the PWM rounded it down, the lower voltage on these rails, and reported the duty asked, not
  the one run. It now reads the PWM's own state (`pwm_get_state_hw`) for the voltage it reports, and
  after a set steps the duty toward the higher voltage until that state reaches the requested
  minimum, never past the maximum. The 3518 on next2: `vdd-cpu` asked 2014 ns, ran 2000, reported
  928 mV, at or over each OPP's minimum. CPU PVTM 1484 at 950.75 mV, bin L3 (the last regression L2;
  vendor 1558, L5): one boot, so the rail's share of the gap is not separable; about 5% stays.
- A kexec from that next2 into next2 with a command-line word: reset, back on 6.1 by the watchdog,
  the todo's case. From 6.1 it boots.
- Composite in line-buffer split `03` (`rockchipdrm.esmart_lb_mode=3`, one boot by kexec): Esmart3
  composite's plane, PAL and NTSC set, both writebacks keep the colour bars. With `02` (Esmart2) on
  four boxes in the last regression, composite works in both splits; the todo item goes.
- `crypto-rockchip-rk2-gcm.patch`: GCM for AES and SM4 on the crypto v2 engine, as Rockchip's kernel
  drives it: the associated data and the text one DMA list of two items, the first marked
  `STRING_AAD`, their lengths in `CH0_AAD_LEN` and `CH0_PC_LEN`, the 12-byte IV loaded as given, the
  tag from `CH0_TAG_0..3` after `TAG_VALID`. Both are copied into one 64 KiB coherent buffer per
  request; empty data or text, or more, go to software. The 3518, next2: `gcm-aes-rk2` (priority
  200, under the CPU's) and `gcm-sm4-rk2` (300) register and pass their self-tests; tcrypt mode 224,
  `gcm(sm4)` on the engine, 558584 engine interrupts over the run: 51.8 MB/s at 4 KiB, 32.0 at 1
  KiB, 0.9 at 16 B. tcrypt's AEAD speed modes take a name, not a driver, so `gcm-aes-rk2`, under the
  CPU's, is timed by none; the bench's AEAD line is a todo with the rest. CCM: the mode exists
  (`0x07`), vendor never drives it.
- The VP1 underflow at a 4K HDMI teardown with composite lit, the 3518 on next2: not reproduced. No
  console holds either output here (no fbdev; `video=Composite-1:d`), so a client must: one
  `modetest` per output cannot both be DRM master, and one `modetest` with two `-s` builds one
  4560x2160 framebuffer the driver refuses. Reproducing it needs per-CRTC framebuffers and one CRTC
  disabled, `display.py`'s atomic path: the check to write before the fix.
- RK3528 FE PHY against vendor's `rk630phy.c` (T22, PHY address 2): `config_init` writes page 6
  register 0x14 as `0x10c8`, receive detect at 260 mV; a delayed work (500 ms with signal, 1 s
  without) reads the thermal zone the tree names (`rockchip,thermal-zone = "soc-thermal"` in every
  factory tree here) and sets 160 mV (`0x1088`) over 85 °C, no hysteresis; the same work tunes the
  ADC for long cables (page 6 reg 0x10, `0x555e` or `0x5540`) from link and packet counts. next2
  wrote `0x1088` always: `net-phy-rockchip-rk3528-fephy.patch` now writes `0x10c8`, folded in as the
  patch is not yet upstream. The 85 °C switch and the long-cable tuning need a binding for the zone
  and a service task: the todo. Only the HK1 has its internal port cabled; its test waits on the HK1
  session.
- The HK1's cabled FE PHY, 100 full, `iperf3` to `plex` 10 s each way: vendor 6.1 93.8 / 94.2
  Mbit/s, 0 retransmits; next2 at 160 mV 94.1 / 94.0, 0; next2 at 260 mV 94.0 / 94.0, 2; link up ~2
  s after configuring each time, no receive errors. No regression on this short cable; the setting's
  gain, a weaker signal detected, needs a long or poor one. The register is not read back: its page
  is reached only by writing the page select.
- A kexec from vendor 6.12 into next2 reset the HK1 too, as from next2 into next2 on the 3518; from
  vendor 6.1 it boots.
- The idle CPU at 1416 MHz, 1200 skipped: vendor 6.1 does the same on the 3518D (one transition in
  321 s), and it is the energy model's right answer, not a gap: two steps at one voltage cost the
  same energy a cycle, so the lower is only slower, and running at the higher one then idling costs
  no more. The todo item goes.
- The HDR overlay item against the datasheets (RK3528, RK3528A, RK3518 alike): "HDR10, SDR2HLG, HDR
  VIVID, HLG"; no HDR to SDR, which the stock composer also refuses on the RK3528 ("RK3528 TV
  unsupport HDR2SDR"). next2's SDR to HDR stage is a programmable inverse gamma before a fixed PQ
  mode (`0x203`, `4913`); HLG there needs an HLG curve in DRM's colorop API, which 7.3 lacks (sRGB,
  PQ 125, BT.2020, gamma 2.2), and Vivid's dynamic metadata has no Linux interface. The item is now
  those two, waiting on the interfaces; `research/rk3528-hdr` stays for the tables.
- DDR rate changes against their spacing, the R69-1 on next2 by kexec, `userspace`: six changes 2 s
  apart (780, 528, 324 MHz) held; the seventh, 780 → 528 MHz, again 2 s after the last, hung the
  SoC, the watchdog back to 6.1. A change can hang at any spacing, not only under a second; vendor's
  load scaling hung the M2 Plus the same way (2026-11-06), and vendor stays up only by never
  changing the rate in use. Its `devfreq-dmc` cooling device is in no thermal zone's cooling map
  (the maps take `cpu0` and the GPU), so it never moves either. next2 holds the top trained rate and
  registers no DMC cooling device: one would only expose the hang. The parity line stays reported,
  the todo says why.
- Vendor's crypto v2 list (`crypto_v2_algs[]`): CFB and OFB for AES, SM4, DES and TDES, which Linux
  dropped from its crypto API; XTS for SM4; GCM; RSA by the PKA. The mode codes in
  `rk_crypto_v2_reg.h` go further than vendor drives: CTS 2, CCM 7, CMAC 9, CBC-MAC 10, none used.
- `crypto-rockchip-rk2-xts-sm4-cts.patch`: `xts(sm4)` on the AES XTS path (two key banks, no
  key-size bits) and `cts(cbc(aes))` on mode 2, any length from a block as one DMA item. The 3518 on
  next2: both pass their self-tests, CTS's vectors of 17, 31 and 47 bytes on the engine; `xts(sm4)`
  176.7 MB/s at 4 KiB, 784136 engine interrupts over tcrypt's run.
- CCM on the crypto v2 engine, mode 7, three IV layouts by a boot parameter, the 3518: the IV as
  Linux passes it and the nonce alone give wrong results; A0 as the IV with B0 and the
  length-prefixed data built in software gives the right result once, then `-110` on the next
  request, a reset before each job and `TAG_VALID` cleared or not. Not offered; the experiment and
  its table are in `research/rk3528-crypto-ccm/`.
- `crypto-rockchip-rk2-rsa.patch`: raw RSA on the crypto v2 engine's PKA, Rockchip's sequence (the
  length and map tables, NP = 2^(bits + 132) / N by the PKA's own shifts and divisions, then
  `MOD_EXP`), every wait bounded where Rockchip's spins, the SRAM hand-over included. One difference
  kept on purpose: Rockchip's register-clearing loop stops at the count, not first plus count, and
  clears one register of the three it is asked for. The 3518 on next2: `rsa-rk2` and
  `pkcs1(rsa-rk2,sha256)` pass their self-tests; a kernel signature (`keyctl pkey_sign`, PKCS#1,
  SHA-256) verifies under OpenSSL. Signing by `keyctl`, 20 each: the engine 9.1/s at 2048 bits and
  1.4/s at 4096, generic RSA 31.2/s and 5.3/s, its CRT the difference; OpenSSL 133.7 and 19.7/s.
  `rsa-rk2` ranks 50, under generic's 100; CRT on the PKA is the todo.
- kexec from next2 into next2, bisected on the 3518 by unbinding drivers before the jump (the script
  detached on the box, its log synced first): the ten media devices unbound, still a reset; the
  fourteen I/O devices unbound, next2 booted (Wi-Fi among them, so it came up unreachable, read back
  from the journal); USB, Ethernet and audio unbound, a reset; I2C2 (`ffa60000`, an enabled bus with
  nothing on it) unbound, next2 booted, and in that next2 I2C2 failed to bind, silently. A clean A/B
  from 6.1 then left the box unreachable with nothing unbound and no watchdog reset, and the journal
  does not keep every kexec'd boot. Leading suspect: I2C2 left mid-state across the jump. Not
  confirmed: a reset, a hang and a boot without Wi-Fi look alike from the network; the serial
  console settles it.
- `media-rockchip-iep2-frame-per-frame.patch`: IEP2's one-frame modes behind a driver control,
  `V4L2_CID_ROCKCHIP_IEP2_FRAME_PER_FRAME` in a range reserved for the driver: I5O1T or I5O1B
  mid-stream, I1O1T or I1O1B at the edges, the first field's, one capture buffer a job. Vendor's
  modes: DISABLE 0, I5O2 1, I5O1T 2, I5O1B 3, I2O2 4, I1O1T 5, I1O1B 6, PD 7, BYPASS 8, DECT 9. The
  3518, `v4l2-ctl`, ten 1080 NV12 frames as `interlaced-tb`: 18 frames out with the control off, 9
  with it on (no stop sent, the tenth undrained); each one-frame output against the two-frame run's
  first-field frame 62 dB to identical, against its second 33–35 dB.
- SDR to HLG on next2: `drm-colorop-hlg-inv-eotf.patch` adds DRM's fixed curve "HLG Inverse EOTF",
  BT.2100's for the 1000-nit reference display (system gamma 1.2, the inverse OOTF weighting each
  component by the luminance of all three); `drm-rockchip-vop2-rk3528-sdr2hlg.patch` offers it as
  the pipeline's last curve beside PQ's, the pipeline now "SDR to HDR". HLG's multiplier is SDR
  white as a share of the peak, 2^-16 to 1, the white term −log10(m)·850; `SDR_CFG_COE0`'s high half
  −171, `SDR_CFG_COE1` 4094 and `SDR2HDR_CTRL` bit 3 (vendor's `sdr2hdr_dstmode`), the HLG terms
  `display.py` `RK_TARGETS` had by writeback on the vendor kernel. The 3518D: `display.py` colorop
  (was sdr2pq) SDR to PQ and to HLG at 203 nits, 7 colours each within 1 code; the refusals as
  before; the suite 80/0.
- HDR Vivid, what it takes: the vendor's dw-hdmi sends no CUVA InfoFrame; the RK3528's "HDR VIVID"
  is the VOP's hdrvivid engine tone-mapping from the frame's dynamic metadata, its curves (264-word
  tone table by DMA, 81 gamma points, 9 modifiers, PQ gamma and HLG terms) all from the stock
  `libhdr_params_parser.so`, CUVA's basic and spline tone curves and a register generator a mode.
  FFmpeg already parses the metadata (`AV_FRAME_DATA_DYNAMIC_HDR_VIVID`).
- `video.py` `fields`, the IEP2's one-frame control unattended: ten 1080 frames, the control off,
  then on. The first run on the 3518D: 18 and 9 frames, the one-frame outputs 49.8 dB at worst
  against the first-field frames, 35.3 at best against the second's; the next, 61.9. The same input
  differed run to run: hashed per frame, the first job (the frame alone) alike every run, every
  later job, motion read, different each run, in the shipped two-frame mode too. The motion and
  motion-vector buffers were the device's, never cleared, so each stream started from the last one's
  motion history, and two streams at once would share it. Folded into `media-rockchip-iep2.patch`:
  each stream allocates its own at its start, zeroed, freed at its stop. `fields` now runs the
  two-frame mode twice and needs the two alike.
- The motion-history fix on the 3518D: `fields` twice, each 18 and 9 frames, the two-frame runs
  byte-identical, each one-frame output identical to its first-field frame (35.5 dB to the
  second's). `video.py` deinterlace as before: h264i 42.41 dB, h264i422frame 42.31, h264i422 (MBAFF)
  refused.
- The kexec reset, without serial: the FTDI adapter on `h96max-h313` hears no box. In the 3518's
  journal every next2 boot was entered from 6.1; no next2 entered from next2 logged a line, so the
  second kernel dies before journald. pstore reaches across the reset (systemd-pstore moves records
  to `/var/lib/systemd/pstore/` at boot, `/sys/fs/pstore` empty after): a sysrq panic on 6.1 and one
  on next2 both read back on 6.1. next2 into next2 with `panic_on_oops`, `softlockup_panic` and
  `hung_task_panic`: silent, 6.1 back 2 min 24 s later by the watchdog, no new record. Not the
  watchdog's limit: `tclk_wdt_ns` 24 MHz and 89 s on both kernels, past `KExecWatchdogSec` 80.
- `patches/ffmpeg/0068`: `deinterlace_v4l2m2m=rate=frame` sets the driver's "Frame per Frame"
  control, found by name, takes one frame a job and keeps the input's time base; a driver without it
  refused at configuration. `video.py` deinterlace runs each clip at both rates against bwdif's.
  First run on the 3518D: `rate=frame` 27.2 dB, the edges exact and the middle frames matching
  nothing. Saved to files, each `rate=frame` frame was the `rate=field` first-field frame exactly;
  the comparison was wrong: bwdif halves its time base at either rate, so `setpts=N` paired frames
  one apart. Both sides now `settb=AVTB,setpts=N`: h264i 42.41 dB at a frame a field, 42.42 a frame
  a frame; h264i422frame 42.31 and 42.41; h264i422 (MBAFF) refused at both. MPP never runs IEP2's
  I5O1 modes (I5O2 mid-stream, I1O1T for the first frame alone).
- kexec next2 into next2, counted strictly (the second kernel's own command line read back): 3 of 3
  failed, the watchdog bringing 6.1 back each time. The earlier bisection by unbinding counted any
  next2 answering, a first kernel whose kexec never ran included: its results are void, I2C2's among
  them. Next: next2 into 6.1, to tell the first kernel's leftover state from the second's early
  boot.
- The decoder's downscale, `media-rkvdec-rk3528-scale-down.patch`: MPP's `vdpu382_setup_down_scale`
  enables `reg012.scale_down_en`, writes 2 to register 29's four five-bit ratios and the half stride
  to 30 and 31, the scaled luma and chroma bases at 198 and 199. Mainline's VDPU381 map matches the
  VDPU382's (its names are off by one: `reg164_180_ref_base` holds 16, ending at 179; the CABAC
  table at 197), 198 and 199 unused before 200. A COMPOSE on CAPTURE picks the ratio; a buffer holds
  the scaled NV12 picture, the full one, then the motion vectors, as Cedrus does. The row buffers
  and the decoder's strides keep the full picture; a TRY_FMT no longer moves the running layout.
  `video.py` scale now asks 1080, 540 and 270 lines of a 4K stream, recording the size asked. The
  3518D: half 67.0 dB (H.264), 65.35 (HEVC), 66.35 (VP9) against FFmpeg's area scale; a quarter and
  an eighth, with every ratio code from 1 to 24 by a test parameter, about 10 dB, most codes leaving
  the buffer unwritten: capped at half, asked smaller it gives 1920x1080. VP9 was first given a
  quarter for 1080 lines: its 2176 padded lines do not halve into 1080; the fit is now judged on the
  coded size. 10-bit, 4:2:2 and 4:0:0 stay full size; decode rates as before (4K H.264 60.1 fps,
  HEVC 114.1, VP9 72.0).
- PVTM's low-temperature floor, read against the vendor: `rockchip_system_monitor.c` polls the SoC
  zone and below `rockchip,low-temp` (10 °C, 5 °C hysteresis) raises each OPP to at least
  `rockchip,low-temp-min-volt` (900 mV), dropping those it would push past the rail's maximum, and
  goes cold before suspend. The 3518 on next2: CPU 900 and 925 mV (bin L3), GPU 875, 900 and 912.5
  mV (bin L4), the GPU on `vdd_cpu`, so the rail never falls under 900 mV and the floor changes
  nothing; vendor 6.1 holds 900 mV throughout. The GPU has its own rail on the M2 Plus and the H96
  Max RK3528 (`vdd_gpu`) and the HK1 (`vdd_logic`): there 875 mV is reached. Left a medium item: a
  thermal poll, runtime OPP voltages applied to the running OPP, and the suspend hook.
- `crypto-rockchip-rk2-rsa-crt.patch`: a private key carrying its CRT parameters signs by RFC 3447's
  CRT, as generic RSA does since 6.10: m1 = c^dP mod p and m2 = c^dQ mod q on the PKA, c reduced
  below each prime on the CPU first, the combination by the MPI library. The 3518 on next2, PKCS#1
  SHA-256 by the keyring, routed by priority (`CRYPTO_MSG_UPDATEALG`, the other PKCS#1 instance
  deleted): 23.5/s at 2048 bits and 4.6/s at 4096, from 9.1 and 1.4; generic 28.8 and 5.2, so
  `rsa-rk2` stays at 50. The first run of 8 fresh keys oopsed in `rk2_rsa_words`: the key parser
  keeps DER's leading zero byte, about half of private exponents carry one, and the words were
  counted without it but filled with it, past the array. Folded into
  `crypto-rockchip-rk2-rsa.patch`: the zero bytes dropped first. 24 fresh keys of 1024, 2048 and
  4096 bits through `pkcs1(rsa-rk2,sha256)` after, every signature verified by OpenSSL, no oops.
  `box.py` crypto.rsa does the same unattended.
- `box.py` crypto.rsa on the 3518, in-process through the keyring syscalls: 4 of 4 fresh keys
  verified at 1024, 2048 and 4096 bits; 29.9/s at 2048 bits through `pkcs1(rsa-rk2,sha256)`, the
  CPU's 31.2/s; the keyctl tool's own start-up was the rest of the earlier gap. Two wrong turns on
  the way: `struct keyctl_pkey_params` is 40 bytes, its seven spare words zero, and the signature's
  length must be the key's, nothing longer.
- VP1's underflow, reproduced on the 3518 by `display.py composite`: 10 `POST_BUF_EMPTY` lines (the
  rate limit's burst) within 2 ms of a composite mode set, the TV encoder's interlaced output on
  VP1. Per enable: without writeback 1 in 12, with it 3 in 12; a PAL mode set with NV12 writeback
  and a line-alternating picture, 8 of 8, NTSC 0 of 8. Vendor's `rockchip_drm_vop2.c` flags a VP1
  `POST_BUF_EMPTY` on the RK3528 and at the next frame start turns `p2i_en` off for a frame and on
  again, its comment: to re-sync the line parity, else odd and even lines go out in the wrong order.
  Writeback takes the current field, so it cannot show the parity the encoder sends: a TV check, the
  todo's 👤 item. The recovery, and an enable that does not underflow, are the todo.
- The FE PHY's 85 °C switch, folded into `net-phy-rockchip-rk3528-fephy.patch`: a delayed work reads
  the `soc-thermal` zone each second and clears page 6 register 0x14 bit 6 over 85 °C (`0x1088`, 160
  mV), sets it back under (`0x10c8`, 260 mV), bit 13 (10BASE-T) left to the link handler; cancelled
  at suspend and remove, restarted by `config_init` on resume. The zone is the SoC's by name: the
  factory trees' `rockchip,thermal-zone = "soc-thermal"` on the PHY node was dropped in translation,
  and names the zone every next2 tree has. A debug build's `hot_mc`
  (`net-phy-rockchip-rk3528-fephy-test-hot.patch`) moves the threshold. The 3518, no cable, link up:
  `box.py` `eth.eth0.hot` 160 mV at 44.4 °C in 0.4 s, back to 260 mV in 0.9 s. The long-cable tuning
  stays the todo.

## 2026-11-27 — research notes into the todo's appendices

- `research/rk3528-hdr/README.md` and `research/rk3528-crypto-ccm/README.md` are now the HDR Vivid
  and AES CCM appendices of `docs/todo/rk35xx-mainline.md`, beside the items they serve.
  `ccm-experiment.patch` moved to
  `patches/linux/tvbian/rockchip/crypto-rockchip-rk2-ccm-experiment.patch`, in no kernel conf. The
  earlier entries' `research/` paths name where they were.

## 2026-11-29 — the GPU stuck at 300 MHz (issue #12)

- The issue, on the H96 Max 3518 and the released 7.3.6-1: the GPU at 300 MHz under every governor,
  `set_freq` ignored. Reproduced on HEAD's next2: idle, no transition; under glmark2 on a synthetic
  screen, `simple_ondemand` reached 800 MHz and a `userspace` rate set while rendering took, but
  `performance` held 300 throughout. `scmi_clk_gpu` in `clk_summary` agreed with `cur_freq` each
  time.
- Cause: `devfreq-skip-suspended-device.patch` drops a target while the device is suspended, and
  runtime PM suspends lima's idle GPU on its own, within a second. `devfreq_resume_device()`
  restores only the rate saved at suspend, then sends the governor `DEVFREQ_GOV_RESUME`, which
  `performance` and `userspace` ignore; only a polling governor looked again. No system sleep is
  involved: on an idle desktop the GPU is suspended nearly all the time, so a governor or rate
  chosen then never applied.
- Folded into the patch: `devfreq_resume_device()` reevaluates the target, `update_devfreq()` under
  the devfreq lock, after the governor resumes. `checkpatch.pl --strict` clean.
- `box.py`'s new `gpu.follows`: each governor's rate chosen while the GPU idles powered down, read
  under glmark2. `gpu.ladder` now steps under the same load and prints the rate read back, not the
  one asked for; idle, it had printed 300/700/800 while the GPU stayed at 300.
- The 3518, by kexec from 6.1, each kernel with its own module packages:

  | Check                       | 7.3.5, before | 7.3.6, the fix          |
  | --------------------------- | ------------- | ----------------------- |
  | `gpu.follows.performance`   | 300 of 800 ❌ | 800 of 800              |
  | `gpu.follows.userspace.700` | 300 of 700 ❌ | 700 of 700              |
  | `gpu.follows.userspace.800` | 300 of 800 ❌ | 800 of 800              |
  | `gpu.ladder`                | 300 300 800   | 300@900 700@928 800@928 |
  | `glmark2.score`             | 197           | 199                     |

## 2026-12-01 — kexec from next2 into next2: the GPU left in reset

- The HK1, every box on the last release first, the next2 7.3.7 local build: 6.1 into next2 boots,
  next2 into next2 resets by the watchdog, as on the 3518. next2 into 6.1 boots, all four CPUs and
  SCMI up: the first kernel's state is not the trouble for every kernel, only for next2's boot.
- pstore does survive a watchdog reset here: a sysrq panic with `kernel.panic=0`, the watchdog's
  reset 80 s on, read back on 6.1, panic record and console both. A failed jump's console record
  surfaces one boot late, so the earlier "dies before ramoops" was a record not yet read.
- The failed second kernel's console: it runs to 2.9 s and stops between the CPU's PVTM line and the
  GPU's. Keeping the GPU runtime-active before the jump (`power/control` `on`), next2 boots;
  `earlycon` dropped or `clk_ignore_unused` added changes nothing.
- Breadcrumbs in a debug build: the GPU domain powers on, the bus and core clocks enable, the rate
  and voltage set, then `regmap_read` of the GPU GRF never returns. The same read at run time, the
  GPU woken and at 800 MHz, returns 816.
- Wrong turns, each a debug build that still hung: QoS restored only once saved (a domain found off
  writes zeros on its first power-on, but that is not it); the voltage raised before the rate
  (`vdd_logic` idles at 875 mV, the measure asks 900).
- Cause: lima's runtime suspend asserts `SRST_A_GPU` before gating its clocks, and a kexec keeps the
  CRU's reset state. The second kernel's PVTM powers the domain and enables the clocks but leaves
  the GPU in reset, and the GPU GRF stalls a read in reset. After U-Boot the reset is released.
- Folded into `cpufreq-rockchip-pvtm.patch`: the GPU's shared reset (`resets` on its node, as lima
  takes it) deasserted around the measurement, as lima's resume does. `checkpatch.pl --strict`
  clean.
- The HK1, three jumps next2 into next2 with the GPU suspended: 3 of 3 up in 45 s, GPU PVTM 816 (bin
  L4), CPU 1378 (L3), as a menu boot gives; lima probes. `box.py --suite gpu` on the last of them:
  every `gpu.follows` rate reached, `glmark2.score` 119 (the 2026-11-27 regression's menu boot,
  116).

## 2026-12-01 — HDR Vivid: the stock library's curves, ported

- `libhdr_params_parser.so` and `hwcomposer.rk30board.so` are aarch64, not 32-bit as first noted:
  the library runs on our boxes. Under glibc it needs bionic's symbol version `LIBC` (a shim
  `libc.so` and `libm.so` forwarding each symbol as `name@LIBC`), and its `.init_array`'s one entry,
  an unrelocated null bionic skips, kept from glibc (`DT_INIT_ARRAYSZ` 0 in a copy). Its stack
  canary sits at `TPIDR_EL0 + 0x28`, inside the executable's TLS under glibc: a pad there keeps it
  still. At log level 0 ten runs gave one image byte for byte; at levels 2 and 4 a run crashed at
  the canary's compare, its log formatting overrunning the frame.
- HDR10 into a 100-nit SDR display (dataspace 2, EOTF 0): mode 7, 0xc1c bytes of register image,
  `hdrvivid_ctrl` 0x14b. Into a PQ display (EOTF 2): mode 6. The target display's luminance words
  are min then max, at `0x28` and `0x2c` of its 48 bytes.
- The curves are CUVA's: `getBasicCurve0` makes the basic curve's p (piecewise in the average and
  the source peak, knees 0.1/0.3/0.6 and 0.67/0.75/0.9), m 2.4, a and b; `getOneSplineCurve0` and
  `getThreeSplineCurve0` the low segments; `toneCurveMappingHDR10` samples 1024 points, ST 2084's
  constants for nits to PQ. Mode 7 adds a 131-point gamma curve, 17 low-end points from `exp2`, and
  the BT.2020 to BT.709 matrix in Q10 (1700, -602, -75 / -128, 1160, -9 / -19, -103, 1146).
- `tools/hdrvivid/`: each function ported in the library's own float32 order, `fmaf` where it fuses,
  constants by bit pattern. Two wrong turns, each caught by the unit test: 0.9 typed a hex digit
  short, and 0.0225 (0x10f44) read as -0.45 (0x10f48). `units`, 20000 random cases a function: 0
  differences in `basic_curve`, `getBasicCurve0`, `getOneSplineCurve0`, `getThreeSplineCurve0`; 1000
  cases each of `Generate_hdr10_curve`, `Mode7` and `Sdr2Hdr10`, 0.
- `end_to_end`: `hdr_parser` builds its object on its own stack, so a `run()` exported from the test
  (the library calls it through its PLT) copies the object and calls the library's. 400 inputs on
  the M2 Plus, the display's range and gamma random: 300 took mode 7, their register images from
  `sdr2hdr_ctrl` through the AXI tables identical to the library's; 100 took mode 6, not ported.
- Mode 6, HDR10 into a PQ display: its hardware block stays as `cfg()` zeroed it, path mode 6, the
  SDR planes' tables as in mode 7. `end_to_end`, 400 inputs: 300 in mode 7 and 100 in mode 6, every
  image identical to the library's.
- HLG content (dataspace 3) and an HLG display (EOTF 3) added to `end_to_end`, 800 inputs: HLG takes
  mode 4 to a PQ display and 5 otherwise; HDR10 to an HLG display takes mode 6 with `Sdr2Hlg` for
  the SDR planes. `Sdr2Hlg` is `Sdr2Hdr10` with HLG's terms (`dstmode` 1, -171, 4094, 0.203 and 850
  in the scale), the ones writeback found for next2's SDR to HLG. Mode 4 computes no curve: path 4
  and the HLG r_fix 205 and scale factor 1020. Ported, `units` 0 differences; `end_to_end` 600 cases
  in modes 4, 6 and 7, every image identical; the 200 in mode 5 not ported.
- Mode 5, HLG to SDR: HLG's inverse OETF as a three-piece fit over 256 points (linear to 0.5247, a
  cubic to 0.7518, 0.6383 above), a gain `1024.5 - 1024 * 10^(-0.012549 i)`, 13 `exp2` low points, a
  163-point inverse-gamma curve, and BT.2020 to BT.709 in Q13 (13603, -4814, -597 / -1020, 9280, -68
  / -149, -824, 9165), all in a block of its own the packer reads for path 5. Three misses on the
  way, each one register word: the scratch block too short for that block, the low points written
  before the curve whose last entry they overwrite, and the AXI tone table copied from the block's
  start, an `add` the first reading of `run()` filtered out. `end_to_end`, 800 inputs: every image
  in modes 4 to 7 identical to the library's.
- Toward modes 0 to 3, the dynamic metadata's adjusters: `adjBasicCurve1` takes the metadata's basic
  curve, a and b rescaled to the display's range over the metadata's target peak, and p moved by
  `sqrt(100 |L(display) - L(target)|)` times a strength, held to 3 to 7.5 (L the ST 2084 EOTF);
  `adjBasicCurve2` blends `getBasicCurve0`'s curve toward the metadata's by the same distance, then
  makes a again. `correctMaxLum` weighs three luminances 0.2, 0.8, 0.4 and holds the result to
  0.5081 and a floor. Ported: `units`, 20000 cases each, 0 differences.
- `adjOneSplineCurve0`: when the basic curve is a plain one (m 2.35 to 2.45, n 0.95 to 1.05) and its
  a passes a threshold falling with p (0.99 under 2.5, lines to 0.54 over 7.5), the one spline's
  slope and intercept rise toward the display's peak, never down and held at 1, and the basic
  curve's b goes to 0. Ported: `units`, 20000 cases across p's thresholds, 0 differences.
- `getThreeSplineCurve1`: the three spline from the metadata's own thresholds (two deltas and a
  strength, through a pointer at `0x18` of `SplineFuncParam_t`), each value past its threshold held
  there unless the curve's kind (a u16 at `0x20` of the basic curve) is 2, 3 or 6. Ported: `units`,
  20000 cases across the eight kinds, 0 differences.
- `getThreeSplineCurve2`: the metadata's second segment, from three thresholds after the first
  segment's end; below that end it flags the segment and stops. Its end is the basic curve's, the
  display's peak or an override by the metadata's mode (1 to 3) and the curve's kind; its end slope
  the basic curve's, less the metadata's offset, or a blend of the chord and a 0.1 share of it by
  the metadata's strength. Ported: `units`, 20000 cases across the modes and kinds, 16919 of them
  through the whole solve, 0 differences. Every spline builder is now ported.
- `toneCurveMapping`, the sampler for dynamic metadata: without a second segment it is the HDR10
  sampler; with one, past the first segment the basic curve to the second's start, its two cubics,
  then the basic curve again, or with `this[0x21f1]` clear a straight tail from the last cubic's
  value and slope, which it leaves at `0xc` and `0x10` of the one spline. Ported: `units`, 1000
  cases across both, 0 differences.
- `Generate_ToneCurve_LUT` (the 1024-point grid through mode 7's sampler or the dynamic one, into
  `this[0x310]`) and `getOneSplineCurve1` (the metadata's own line): ported, `units` 0 differences.
  Left for modes 0 to 3: `Generate_pq_curve`, which reads the source's PQ statistics at `0x3c` to
  `0x48` and two 0x80-byte tone-mapping groups from `0x50`, and per group takes CUVA's default
  curve, the metadata's own or an adjuster by the curve's kind; then modes 1 and 3, and the SEI
  parser for the end-to-end test.
- `Generate_pq_curve`, modes 0 and 2's curves: the source peak corrected from the PQ statistics
  (`correctMaxLum`'s weights inline, held to the display's peak); per metadata group whose target
  code agrees with the display's (0x820 either both or neither), the metadata's own basic curve,
  `adjBasicCurve1` (kinds 0, 2, 4, 6) or `adjBasicCurve2` (1, 5), else CUVA's default; the one and
  three splines, then each of the matched group's up to two spline entries (mode 0
  `getThreeSplineCurve1`, 1 to 3 `getThreeSplineCurve2`); the 1024 samples; a saturation curve from
  the display's peak, held to 0.8 to 1. Its working blocks at `0x2100` and `0x21b8` are
  `BaseFuncParam_t` and `SplineFuncParam_t`, so the port overlays them. Two misses: the saturation's
  source is the mastering peak spilled before its correction, and the clamps compare unsigned, a
  negative tone becoming 0x1fff. `units`, 1000 random objects: tables, samples and state identical.
- Modes 0 to 3: `run()` gives mode 0 and 2 `Generate_pq_curve` alone (2 with HLG's 205 and 1020, the
  object's mode zeroed for it); `Mode1` adds mode 7's gamma section, its range from 0, and the
  BT.2020 to BT.709 matrix always; `Mode3` fixes gamma at 2.2 (its rodata's 1/2.2 and 2.2), its low
  points a constant table, runs `Generate_pq_curve` as mode 1. Ported: `units` runs the library's
  `run()` on 1000 objects of random metadata across the four modes, every register image identical.
  Every mode is now ported; the SEI parser that fills the metadata is not.
- `rk_hdrvivid_updateDynamicParames`, CUVA's syntax values to the curves' units: the PQ statistics
  over 4095; per tone-mapping item the target's code and ratio (refused at 80 nits or under), the
  basic curve (p times 10/16383, m and n tenths, a over 1023, b over 4092, K1 to K3 range-checked),
  the delta over 127 (negated in its modes 2 and 6), the spline entries' thresholds, strength
  (1.1/255 or 1/63 by mode) and offset (`e/127.5 - 1`, fused); the saturation gains over 128. Three
  of its constants first written from their nominal values, not the library's bits: 10/16383,
  1.1/255, and the 1/4095 built from `movk` immediates. Ported: `units`, 20000 random syntax values,
  18194 through the whole conversion and the rest through its refusals, every output and return
  identical.
- FFmpeg's `AVDynamicHDRVivid` holds CUVA's syntax integers as its numerators, counts with their +1
  as the library's parser stores them, so `raw_from_vivid` maps it onto `RkDynamicMeta_tag`; a
  disabled three spline the parser still leaves as one entry of mode 0. `units` writes 20000 random
  SEIs in FFmpeg's syntax: the library parses every one without error, into the block the mapping
  makes. `end_to_end` now sends HDR Vivid through `hdr_parser` as MPP's messages carry it (static
  payload, then the SEI): 400 inputs, 248 in modes 0 to 3 across all four, every register image
  identical to the port's, from the object `run()` receives.
- The rest of `hdr_parser` ported, `hdrvivid_regs()`: the target's HDMI metadata (a zero primary the
  EOTF's default, max times 0.01, min times 100; any EOTF but 0 and 2 refused and the refusal
  ignored), the static metadata's units, the user's settings clamped, the path table (format, codec,
  which payloads, the dynamic parse's status, the film's transfer 16/18 or AVS's 12/14, the
  display's EOTF), the static colour space reset, `cfg()`, and modes 100 and 101 for SDR into an HDR
  display. `end_to_end` against `hdr_parser`, nothing of the library's in the port's path: 800
  inputs without metadata, 251 of HDR Vivid, every image identical. The 26 others carry Delta mode
  7: it matches none of `Generate_pq_curve`'s branches, so the library tone-maps with whatever its
  stack held from an earlier call; the port takes CUVA's default curve there, and the test counts
  them apart.
- The port's image on the vendor kernel: `hdrvivid-image 1000 100 2.2` (an HDR10 film mastered at
  1000 nits into a 100-nit SDR display, mode 7) as the CRTC's `HDR_EXT_DATA`, a full-screen XRGB8888
  plane of PQ code values with `EOTF` 2, read back by writeback on the M2 Plus, vendor 6.1, a
  synthetic HDR sink. Grey 0/32/64/96/128/160/192/224/255 in: bypass gives them back; the image
  gives 0/12/40/83/134/192/255/255/255, monotonic, black kept, white from code 192 (about 1000 nits,
  the master's peak) on. The vendor driver takes the tone table from the AXI copy, by DMA, and loads
  the gamma curve, its low points, the CSC and the PQ and HLG words from the image.
- The engine's stages, each varied from the port's mode-7 image (`hdrvivid-image 1000 100 2.2`) on
  the vendor kernel, greys and four colours read back by writeback, the M2 Plus:

  | Change                     | Greys 0, 32, 64, 96, 128, 160 → | Colours                   |
  | -------------------------- | ------------------------------- | ------------------------- |
  | none, the port's image     | 0, 12, 40, 83, 134, 192         | desaturated toward grey   |
  | tone table the identity    | 0, 25, 66, 135, 247, 255        | as the port's             |
  | and saturation table all 0 | the same                        | pure: (255, 0, 0) for red |
  | saturation table all 1023  | the same                        | grey                      |
  | tone table halved          | 0, 11, 25, 43, 66, 96           | darker                    |
  | `pq_gamma` k doubled       | 0, 49, 131, 255, 255, 255       | each output doubled       |

  The identity's greys are PQ to nits over the display's 100, then `x^(1/2.2)`, within 2 codes (96:
  25 nits, 135 predicted, 135 read). So the tone table maps PQ to PQ, the engine then applies the PQ
  EOTF; the gamma curve encodes linear light; k is a gain after it, the range to the display's peak;
  the saturation table scales chroma by `1 - s/1024` per luminance. As colorops: a 1D LUT, the PQ
  EOTF, the BT.2020 to BT.709 matrix, a multiplier, an inverse gamma curve; the saturation stage has
  none, and at 0 changes nothing.

- What next2 needs to drive the engine, read from the vendor's `rockchip_drm_vop2.c` and
  `rockchip_vop2_reg.c`: on the RK3528 the engine takes the bottom window (`vop2_zpos[0]`), no
  window select; `OVL_CTRL` (0x600) bit 4 enables it; `HDRVIVID_CTRL` (0x2040) holds enable (bit 0),
  bypass (2) and the path (3 to 5, mode 7 written as 1); the tone table goes by the LUT DMA, its
  address in `HDR_LUT_MST` (0x2004), `HDR_LUT_CTRL` (0x2000) mode bit 1 and update bit 0, VP0's read
  ID 14 in `SYS_AXI_LUT_CTRL` (0x024) bits 4 to 7, bit 0 its enable; the gamma curve, its low
  points, the CSC and the PQ and HLG words are registers. Mainline defines those addresses; nothing
  drives the LUT DMA yet.
- The port moved from `tools/hdrvivid/` to `src/rkhdrvivid/`, a userspace library: `rkhdrvivid.h`
  its interface (`rkhdrvivid_regs()`, the inputs as FFmpeg and MPP hold them), the image tool
  `rkhdrvivid-image`, the tests under `test/`; built by `./build.sh rkhdrvivid`. The earlier
  entries' `tools/hdrvivid/` and `hdrvivid-image` name it as it was. Both tests as before, every
  image identical.
- The engine's tone table is applied on luminance in linear light, not per channel: with the matrix
  at identity and saturation 0, the table halved shows (224, 64, 0) as (255, 20, 0) where each
  channel through the grey response gives (184, 25, 0); with the table at identity the two agree on
  every colour tried. No DRM colorop describes a luminance tone map, so next2's HDR plane offers the
  stages that are per channel (PQ EOTF, matrix, multiplier, gamma 2.2 inverse) with the table at
  identity; the tone map waits for an interface.
- The library's gamma curve is 160 points; its 161st, read past the curve's end, is the gain `k`
  (1038 for 100 nits, 630 for 300). `k` = round(128 × (10000 / display nits)^(1 / 2.2)) for every
  display tried (100, 200, 300, 500 nits, masters 1000 and 4000); the 160 points and the 9 low
  points depend on the gamma alone.
- PQ to SDR on next2: `drm-rockchip-vop2-rk3528-pq2sdr.patch` offers a second color pipeline on each
  plane, "PQ to SDR": PQ 125 EOTF, 3x4 matrix (no offsets, Q10, under 32), multiplier (1/125 to 3.5)
  and gamma 2.2 inverse; taken on VP0's bottom plane alone, not beside SDR to HDR. The gain is found
  by a search on `intlog2`, equal to the library's for 23 to 10000 nits but for 7 values within
  0.001 of a rounding tie. The tone table goes to `HDR_TONE_SCA` (0x213c) by register with
  `HDR_LUT_CTRL` mode 0, no DMA, at identity; saturation 0. The SDR windows wait 23 cycles
  (`hdrvivid_dly` 29 less the layer mixer's 6), the HDR mix takes the layer mix's alpha.
- The first build wrote `OVL_CTRL` in each stage, read-modify-write: SDR to PQ and HLG then failed
  by 119 and 134 codes, the 0~dbg4 kernel passing them within 1 on the same HK1. A read returns the
  active value, so the second write dropped the first's path bit; one write of both bits after both
  stages fixed it.
- The HK1 on it: `display.py` colorop PQ to SDR at 100 nits, 11 signals within 1 code of PQ decoded
  to 100 nits and gamma 2.2, the greys identical to the vendor kernel's with the port's image and
  the tone table at identity (0, 25, 66, 135, 247, 255 for 0 to 160); its three refusals; SDR to PQ
  and HLG within 1; the suite 80/0. The BT.2020 to BT.709 matrix takes (0, 96, 224) to green 56, the
  float model 41: Q10's −8/1024 for −0.0083, against a blue 32 times white, predicts 54.
- The HDR bypass on next2, in the same patch: a bottom plane with no pipeline beneath planes mapped
  SDR to HDR goes through the engine's bypass, `HDRVIVID_CTRL` `0x236` (the library's mode-6 word
  `0x233`, enable cleared and bypass set, as the vendor's driver does), the bottom window waiting 26
  cycles (layer mix 6 and SDR to HDR 21 against the bypass's 1).
- Its first run added the planes above to the bottom one: SDR to PQ over it came back as the sum,
  and so did any plane over PQ to SDR ((200, 30, 30) over a grey mapped to 66 gave (255, 96, 96)),
  which the one-plane checks had missed. A debug build overriding the HDR mix's four words showed
  the mix taking the layer mixers' output as source and the HDR window as destination, and no alpha
  arriving: per-pixel, ARGB at 128 gave 166 for an expected 133. Mainline leaves the mixers above
  the top plane at zero, which passes no alpha; the vendor sets them to pass it. Doing that while
  the HDR path is on: ARGB at 128 gives (132, 47, 47) for (133, 48, 48), 0 and 255 exact.
- The HK1 on it: `display.py` colorop 12 checks, the bypass exact beneath and within 1 above, an
  interface at alpha 128 over PQ to SDR within 2; the suite 82/0.
- VP1's underflow, counted: on the 3518 every composite mode set on next2 storms `POST_BUF_EMPTY`,
  about 30,000 interrupts in 1.15 s (one each ~38 µs), starting about 1 s before VP1's first frame
  start; `display.py composite` takes 29,000 to 90,000 VOP interrupts a run, the rate-limited log
  hiding it as "10 lines" in some runs and none in others. A build without the P2I patch below
  storms alike; the vendor's 6.1 on the same box takes about 20 VOP interrupts a run, its
  `POST_BUF_EMPTY` enabled at the port's enable as ours is. The HK1 takes 15 and never storms. Next:
  what next2 starts before VP1's clock or the TV encoder runs.
- `drm-rockchip-vop2-rk3528-vp1-p2i-resync.patch`: the vendor's recovery, P2I off a frame from the
  frame start after a `POST_BUF_EMPTY` and on at the next, done in the interrupt handler. The
  composite checks pass with it, 5 of 5 on 12 runs; the field order it restores shows only on a TV
  (the todo's 👤 item), so its effect is unverified.
- The storm, narrowed on the 3518: a single composite enable without writeback stormed alike (about
  30,000 interrupts across the 1.04 s commit, PAL and NTSC, 4 of 4), so writeback is not its cause.
  The commit enables the CRTC, then the encoder, whose `TVE_SETTLE_MS` sleeps 1000 ms before the DAC
  (the vendor's encoder sleeps the same), then updates the plane: the storm spans that second, VP1
  running before its plane is programmed. An hour later the same script and `display.py composite`
  gave 76 to 90 interrupts per enable, none storming, with the HDMI connector reading disconnected
  (the TV on it asleep) and under a synthetic EDID alike. What state the storm needs is open;
  `dclk_vop1` takes GPLL through `dclk_vop_src1` at 108 MHz.
- PVTM a bin low, same box and temperature: the 3518 alternating by kexec, vendor 6.1 read 1565 and
  1560 (bin 5) at 41–45 °C, next2 1477 and 1479 (L3) at 46–47 °C. The CPU's PVTPLL registers in
  `core_grf` (0xff300000) are the same on both: `0x00` 0x103, `0x04` 7, `0x08` 0x18, `0x0c` 0x40000;
  `0x2c` differs, 0xefe0 vendor and 0xef30 next2.
- Not the rail's settling: a debug build sampling the count after the measuring voltage, 100 µs to
  50 ms, read 1466 at 100 µs and 1480 to 1488 from 250 µs on (the tree's settling time, 250 µs). The
  GPU's count, on the same rail, kept rising: 888 to 5 ms, 917 at 50 ms, bin L4 against L6.
- The live count at a pinned OPP (userspace governor, register `0x18`): vendor 1193 at 1200 MHz and
  1354 at 1416, both at a reported 900.7 mV; next2 1215 and 1456 (928 mV). A second next2 boot with
  `rockchip_cpufreq_pvtm.apply=0`: 1083 at 1200 MHz and the same reported 900.7 mV, 1516 at 1416 MHz
  and 964.4 mV. Two next2 boots 11% apart at one reported voltage and rate: the voltage reported is
  not the rail's, or the count follows something besides voltage, rate and temperature. Open.
- A read of the vendor's `core_grf` regmap file past its first page (`grep -c .`, `sed -n 7p`) hung
  the 3518 until the watchdog reset it into 6.1; `head` of the first lines does not.
- The count is the PVTPLL's, read against Rockchip's TF-A for the RK3576 and the 2025 `clk-pvtpll`
  series: firmware sets each rate's ring select and length, the calibration window 24 cycles of 24
  MHz (1 µs), so `0x18` counts the ring's frequency over the window. On the 3518 `core_grf` `0x04`
  is the ring length firmware picks per rate: 7 at 1416 MHz on both kernels, 0x16 or 0x19 at 1200
  MHz by boot, the count following (0x348 against 0x313). At 1416 MHz the two kernels read alike
  (0x550 against 0x546). Vendor's `rockchip_pvtpll_calibrate_opp` needs
  `rockchip,pvtpll-avg-offset`, which the factory tree lacks: not run there either.
- With the ring fixed, next2's count at 1416 MHz still moved between boots (1456 at a reported 928
  mV, 1350 on another): the rail's real voltage is the suspect, the PWM regulator's output against
  what it reports. Next: the PWM's state per boot from its debugfs, never `/dev/mem` (next2 gates
  `pclk_pwm0`).
- The rail is not it either: at 1416 MHz pinned and a reported 900.7 mV, next2 counted 1351 and
  vendor 1352 and 1353, the PWM's actual duty 1709 ns against vendor's 1700
  (`/sys/kernel/debug/pwm`).
- next2's boot read across entries, rate first as committed: from 6.1, 1515 and 1517 (L4); from
  next2, 1558 and 1561 (L5, vendor's). Voltage first instead: 1479 to 1484 (L3) from either, so
  reverted. A debug build logging `core_grf` around each step, rate first again: ring 0x2e before
  from 6.1 and 7 from next2, 7 after the rate in both, the count 0x547 to 0x5cb on the voltage step,
  1485 and 1484: the earlier 1558 not repeated. One procedure gives 1477 to 1561 on this box by
  boot, more than the gap to vendor; the vendor's boot-time conditions are what remain unknown.
- HMAC-SM3: Rockchip's crypto v2 driver keys every HMAC as ours does, the key zero-padded to the
  block from `CH0_KEY_0`, `HMAC_ENABLE` set, and registers `hmac(sm3)`. A debug build offering the
  engine's as `rkhmacsm3dbg` bound with `ENOENT` through AF_ALG, as software `hmac(sm3)` did: 7.3's
  `algif_hash` serves only its allowlist (the HMACs and hashes iwd and bluez use: MD4, MD5, SHA-1,
  SHA-2, `cmac(aes)`), no SM3 among them. SM3 and its HMAC are the kernel's alone, tested by their
  self-tests at registration.
- CFB and OFB stay off the engine: Linux removed both from its crypto API, so nothing in the kernel
  would use them.
- The owner's call: a cipher mode Linux dropped is not ported, as AVS and MVC are not; `system.md`
  says so beside S32.
- The engine's `hmac(sm3)` under its own name, three key layouts by `rk_crypto2.sm3_layout`, the
  3518 by kexec: big-endian words as the other HMACs, little-endian words, the words reversed. Each
  fails `testmgr`'s vector 0 ("wrong result"), while `hmac(sm3-lib)` registers and passes beside it.
  Not the key's layout; the engine's SM3 HMAC is wrong on this chip by every keying tried, its plain
  SM3 and the other HMACs right. No vendor kernel here runs `hmac(sm3)` to compare.
- VP9 profile 2 at 2160p, frame to frame, the 3518 on next2 by kexec: the CAPTURE queue's
  `v4l2_dqbuf` trace events over 121 passes of the 3-frame clip, `drm_prime` out, 352 intervals past
  start-up: 15.68 ms mean (63.8 fps), median 14.92, p95 17.61, worst 17.83; 117 past 16.67 ms, none
  past 33.3. 2160p60 holds with a frame decoded ahead, about 6% to spare. The difference of 121 and
  61 passes gives the same, 64.1 and 63.7 fps.
- The same clip copied to system memory, the decoder's NV15 unpacked to P010 by the CPU: 0.5 fps
  from its uncached buffers, 14.5 fps with `cacheable=1`; a player keeps the frame in hardware.
- `drm-rockchip-vop2-rk3528-pq2sdr.patch`, reviewed: a matrix coefficient was bounded below 32
  before its rounding to Q10, so one from 31.9995 rounded to 32768 and went to the engine as −32768.
  Now the rounded value is bounded by `S16_MAX`. The 3518 on next2 by kexec: 31.9 taken, 31.9999 and
  32 refused; `display.py` colorop's 13 checks pass there, the first run on that box, with "a
  coefficient past Q10's range refused" new.
- The next2 patches read for upstream, the result in `patches/linux/tvbian/rockchip/README.md`'s
  Upstream section. `checkpatch.pl --strict` given a patch's path read some as source files (1142
  "trailing whitespace" errors, each a diff's blank context line); on stdin 120 of 162 are clean,
  the rest a `MAINTAINERS` entry or a lore link, the imports aside. What blocks the most: W132D's
  RK3528 display, media, codec and thermal base has no `Signed-off-by` and was never posted, and
  every VOP2, HDMI, codec and media patch of ours for the RK3528 sits on it.
- The decoder's ¼ and ⅛ downscale is no gap: the RK3528 datasheet (Rev 1.0, §1.2.5) lists no
  downscale at all, and MPP's `vdpu382_setup_down_scale` writes ratio 2 alone; the todo had read MPP
  as offering them. ½ stays, the others stay refused, the datasheet table marks them ➖.
- The same datasheet lists HMAC of SM3 among the engine's (§1.2.4, "Support HMAC of SHA-1, SHA-256,
  MD5, SM3 with hardware padding"): the engine's wrong `hmac(sm3)` is our driver's to fix.
- VDPP's 4:2:2 is the module's, not its scaler's: the datasheet (§1.2.7) lists YUV422 in and out for
  the "VDPP module", de-interlace among its parts; MPP's VDPP v1 says "vep only support yuv420", and
  the scaler read 4:2:2 as 4:2:0 and failed every 4:2:2 output code. The IEP2 takes and gives 4:2:2
  (`video.py` deinterlace, 42.3 and 38.7 dB): the module's 4:2:2 is there. The scaler's rows are ➖,
  the todo item gone.
- VDPP's BT.601/709 conversion, which the datasheet lists for the module: MPP gives the RK3528
  `vdpp_ver` 1, and its v1 register map (`vdpp_reg.h`) and IEP2 code carry no colour-conversion
  field; v2's (RK3576) has only `sw_dci_csc_range`. Still ❓.
- rkvenc's grey source, back: MPP's VEPU540C H.264 HAL sets `src_fmt.out_fmt` 0 for YUV400 and 1 for
  every other source (`hal_h264e_vepu540c.c`), and points both chroma addresses at the luma buffer,
  offset 0. Our driver set the bit for every source, so a grey source was coded 4:2:0 from chroma it
  has not: the likely hang of 2026-11-26. `media-rkvenc-rk3528-grey.patch`: GREY as code 10, the bit
  clear, the SPS's `chroma_format_idc` 0 under High; HEVC and JPEG, whose headers here say 4:2:0,
  refuse it at stream start. The 3518 by kexec: four grey encodes (720p and three of 120 frames at
  1080p) without a hang; `video.py` input `gray` 35.30 dB beside every other layout's 35–46; refusal
  `hevc` and `mjpeg` from `gray` refused, nothing in the kernel log; the input suite gains `gray`,
  the refusal suite a source format per case.
- MPP sets ARGB1555 (3) and ARGB4444 (14) with `rbuv_swap` 1 and the output bit set; plain RGB555
  and RGB444 it leaves unsupported (`VEPU5xx_FMT_BUTT`).
- The encoder's RGB555 with MPP's ARGB1555 settings (code 3, the red-blue swap, the output bit set),
  a debug build on the 3518 by kexec: the first job came back failed ("capture driver encode error",
  FFmpeg's EIO), the box up; then `dmesg`, `ps` and a new NV12 encode each stopped answering, load
  10, tasks in the kernel. Strip port 3 brought it back on 6.1, no pstore record, the journal in
  RAM. ARGB1555 stays refused. The driver's recovery covers a timeout and a fault, not this failed
  job, after which its waiters stay blocked: a reboot to recover, against the rule.
- FFmpeg maps `rgb555le` to V4L2's `RGB555` and nothing to a 4444 format, so ARGB4444 needs a V4L2
  test of its own before it can be tried.
- The RGB555 encode again, `dmesg -w` streamed to the host, a debug build giving a failed job the
  timeout's full reset (core, then the IOMMU through an empty domain): within 1.1 s of the job's
  start both MMC hosts failed, the SDIO Wi-Fi (`ffc20000`, CMD53 timeouts) and the eMMC (`ffc30000`,
  "tried to HW reset card, got error -110", read errors, ext4 errors on the root); the encoder timed
  out three times and recovered, an NV12 encode after it finished. The earlier "blocked tasks" were
  the root file system gone, not the encoder. A power cycle: the root `clean`, no ext4 error count,
  the journal replayed. An ARGB1555 job on the VEPU540C takes the bus the MMC hosts share: refused
  for good, never tried again on a box whose root is on its eMMC. The failed-job reset went untried
  (these jobs timed out, they did not fail), so it stays out of the series.
- The owner's call: a box with its maskrom path proven and its eMMC backed up takes such a risk, a
  damaged eMMC being restorable; the rule in `AGENTS.md` says so in place of "root not on eMMC".
- HMAC-SM3 found: the base driver (Olesinski's) set `HASH_CTL`'s algorithm to 4 for SM3, a code
  Rockchip's crypto v2 header (`rk_crypto_v2_reg.h`) does not have; its `CRYPTO_SM3` is 6. Plain SM3
  passed its self-test with 4; the engine's HMAC over it gave a wrong digest whatever the key
  layout, and with 6 both pass. `crypto-rockchip-rk2-sm3-mode.patch` sets 6, a review comment for
  Olesinski's series; `crypto-rockchip-rk2-hmac-sm3.patch` offers `hmac(sm3)` by HMAC_VERSION's bit
  4, which the RK3528's `0x1b` sets.
- A grey JPEG, a debug build on the 3518 by kexec: the source as YUV400 with `out_fmt` 0, the header
  one component (SOF and SOS). No hang; a valid 1280x720 grey JPEG, its picture 5 dB from the
  source: the core does not lay a one-component scan's blocks out with the bit clear. MPP never
  codes a grey JPEG (`out_fmt` 1 for every source). Next for HEVC and JPEG: grey coded as 4:2:0 from
  a neutral chroma plane the driver supplies, a stream any decoder takes.
- Grey for HEVC and JPEG, folded into `media-rkvenc-rk3528-grey.patch`: coded as 4:2:0 from a plane
  of 128s the driver allocates at stream start (the source's luma stride by half its height) and
  frees at stop; the encoder reads it as NV12's chroma. The 3518 by kexec, decoded back: chroma 128
  on every row for both, HEVC luma 42.3 dB of the source. `video.py` input first had HEVC grey at
  27.8 dB: its stream said nothing of range, read as limited and stretched. Grey is now taken as
  full range unless its format says limited, and H.264's and HEVC's VUI say so (no colour
  description). The input suite: H.264 grey 35.30, HEVC 35.46, JPEG 35.54, every other layout as
  before; refusals pass.
- The JPEG decoder against the vendor's MPP, the 3518: a 4K MJPEG stream of 60 frames (FFmpeg's
  software `mjpeg`, q 3). Vendor 6.1, MPP 1.1.0's `mpi_dec_test -t 8`: it takes the stream as one
  packet and decodes its first picture again and again, 75.5 fps without output, that picture
  identical to FFmpeg's software decode. next2 by kexec, `mjpeg_v4l2m2m`: all 60 frames identical to
  software (77.4 dB minimum, range kept), and 600 frames against 60 give 11.9 ms a frame, 84 fps.
  The GRF memory bits: only stock's closed Android kernel reads `rockchip,grf-mem-*`, the open
  `develop-6.1` has no reader; they wait for a TRM.
- The translation's dropped properties, the 3518: the eMMC runs HS200 at 100 MHz, 8-bit, 1.8 V on
  vendor 6.1 as on next2 (99 MHz actual), no HS400 or enhanced strobe on either; a 400 MiB direct
  read 87.6 MB/s vendor, 87.9 next2: `use-v2-tuning` and enhanced strobe dropped at no cost. VOP2's
  `rockchip,grf`, which the vendor uses for RGB and BT.656 clock inversion: composite passes on
  next2 without it. The xHCI quirks wait for a USB 3 device; none is in the port.
- next2 had no reboot mode at all: the translation drops the vendor's whole GRF node
  (`rockchip,rk3528-grf none`) and with it its `syscon-reboot-mode` child, so `reboot loader` never
  reached the Loader. `arm64-dts-rk3528-reboot-mode.patch` gives the PMU GRF (now `simple-mfd`, its
  binding folded into `dt-bindings-rockchip-grf-rk3528-pmu.patch`) a reboot-mode child at 0x200, the
  vendor's register, with mainline's modes; `rockchip,boot-mode.h` joins the board base's headers.
  Every next2 board tree now has it.
- One-shot boot, the first parts: `patches/u-boot/0009` adds `BOOT_ONCE` (0x5242c30f) to
  `setup_boot_mode()`, setting `pxe_label_override` to `once`; the 3518's U-Boot builds with it.
  `arm64-dts-rk3528-reboot-mode-ours.patch`, downstream, gives the reboot-mode node `mode-once` and
  `mode-maskrom` (0xef08a53c, as every vendor board tree here has it) and the GRF binding their
  names. `boot_once.py` uses the mode where the running tree offers it: a `once` label, the default
  untouched, `/run/systemd/reboot-param` set. Left: our U-Boot with `0009` on a box.
- 3518, next2 7.3.7 by kexec: `syscon-reboot-mode` binds `ff370000.syscon:reboot-mode`.
  `systemctl reboot --reboot-argument=loader` boots straight back: mainline U-Boot's
  `setup_boot_mode()` acts on fastboot and UMS only, never `BOOT_BL_DOWNLOAD`.
  `--reboot-argument=maskrom` leaves the box silent past 140 s; a power cycle on the strip brings
  6.1 back in 29 s. The Mac had no USB link to see the Maskrom device. systemd 257's
  `systemctl reboot` takes no argument ("Too many arguments"): it goes by `--reboot-argument`.

## 2026-12-01 — DDR rate changes hang on both kernels; next2 holds the loader's rate

3518, our U-Boot with BL31 v1.21 (rkbin's newest), no screen attached, `userspace` governor, one
change a second, each step logged and synced before its write (`/var/tmp/ddrstep-*.log`):

| Kernel         | Rates cycled (MHz) | Hung at change | Change    |
| -------------- | ------------------ | -------------- | --------- |
| next2 7.3.7    | 324, 528, 786      | 6th            | 528 → 786 |
| next2 7.3.7    | 324, 528, 786      | 5th            | 324 → 528 |
| vendor 6.1.172 | 324, 528, 786      | 6th            | 528 → 786 |
| vendor 6.1.172 | 324, 528           | 3rd            | 528 → 324 |

- Every hang is the whole SoC, watchdog reset, nothing in pstore: the DRAM itself stops.
- Ruled out: CPU idle (no cpuidle driver on either kernel: CPUs 0 and 1 name a disabled state), the
  center rail (every DMC row votes 900 mV), the display (none attached), power-domain switches (the
  driver already holds `rockchip_pmu_block()`), the top rate (the 324/528 run hung too), the MCU
  firmware (Rockchip's own `RK3528TRUST.ini` marks it disabled).
- The fault is the firmware's change, on any kernel; the vendor never changes the rate in use.
  `devfreq-rk3528-dmc-hold-rate-quirk.patch` offers the loader's rate alone, so no governor or sysfs
  write reaches the firmware. The DMC driver stays as sent, for a BL31 that changes the rate safely.
- The 3518's eMMC FIT still names its tree `fdt-rk3528-h96max-h313`: written before the board key's
  rename, harmless.

## 2026-12-01 — the encoder's ARGB4444 source: the bus down, as ARGB1555

- A debug build on the 3518 by kexec: `V4L2_PIX_FMT_ARGB444` as code 14 with MPP's red-blue swap and
  the output bit, and the RGB-to-YUV matrix programmed for it, which the ARGB1555 run lacked. Fed by
  `v4l2-ctl`, ten 640x368 colour-bar frames. The control, the same bars as RGB565, coded at 33.19 dB
  against the reference.
- ARGB4444, the root frozen (`fsfreeze`) for the job: no answer from that moment, no ping (the
  network is the SDIO Wi-Fi), no watchdog reset in 180 s. Strip port 3 brought 6.1 back; the root
  `clean` after its journal replay, no ext4 error count, nothing in pstore.
- ARGB4444 is refused as ARGB1555 is; the matrix was not the cause. Freezing the root before a job
  that may take the MMC hosts down left nothing to repair.

## 2026-12-01 — PVTM: the shared rail ruled out at the vendor's boot read

- Rockchip's `rockchip_get_pvtm_pvtpll` (develop-6.1) reads as ours does: the rate, then
  `regulator_set_voltage(volt, INT_MAX)`, one sample after `pvtm-sample-time`, the factory tree's
  `pvtm-temp-prop` `<0 0>` adding nothing.
- Vendor 6.1 on the 3518: `vdd_cpu` registers at 950 mV (11.26 s, from `regulator-init-microvolt`
  953000), the CPU's read follows at 11.34 s (1558, bin 5), the GPU and DMC requesting only later.
  next2 the same day: 1490 at a reported 950750 µV (L3). So no other consumer holds the rail higher
  when the vendor samples. From the pinned counts (both kernels about 1352 at 900.7 mV, next2 1490
  at 950.75 and 1516 at 964.4 mV), 1560 would want near 980 mV. Still open.

## 2026-12-01 — the HK1's boot loop: the regression run's default; `boot_once.py` without the mode

- The HK1 looped since the regression run: the kernel install moved `default` to `l0`, 7.3.7 next2
  (`0~local`), which never came up, and every reset booted it again; the no-network guard never ran.
  What stopped it is unknown: its pstore holds a hard lockup on CPU 1 at 16 s, but from a debug
  7.3.7 build (`0~dbg1`), not that one. Fixed over Maskrom from the H313: the root's `extlinux.conf`
  found with `debugfs -c` on a sparse image of the blocks it needed, one byte written (`default l4`,
  6.1.172), read back. The box boots 6.1, its root `clean`.
- `onbox.py` now enters each kernel, and arms each reboot, panic and watchdog step, through
  `boot_once.py`, so the default never moves; the first step puts back the default the installs
  moved; a box back on another kernel after a reboot fails that kernel and goes on. `boot_once.py`
  rebuilds the initramfs only when it predates the hook.
- `boot_once.py`'s reboot-mode path is out: next2's tree names `mode-once` while no box's U-Boot
  reads it, so the test kernel would never boot; and a panic or watchdog reset passes no mode.

## 2026-12-01 — the VP1 storm: POST_BUF_EMPTY from the first plane

- The storm back on the 3518, next2 7.3.7 by kexec: `display.py composite`, three runs, 30237, 90129
  and 90718 VOP interrupts.
- Rockchip's driver enables POST_BUF_EMPTY at CRTC enable as ours did, and handles it alike
  (counted, P2I re-synced); its `post_buf_empty_dsp_vcnt_en` exists on the RK3572 alone. The
  interrupts are VP1 underflowing every line through the encoder's one-second settle, before any
  plane: no fault.
- `drm-rockchip-vop2-post-buf-empty-with-a-plane.patch`: the interrupt on at the first flush with a
  plane, the P2I field order then taken as underflowed and re-synced once. Three runs: 218, 1046,
  496 interrupts; PAL and NTSC writeback bars pass; the full `display.py` 85 pass, 0 fail.

## 2026-12-01 — the FE PHY's long-cable tuning

- Read from Rockchip's `rk630phy.c` (develop-6.1), its T22 service task: a signal with no link tries
  ADC `0x555e` (page 6, 0x10) at 5 s and returns to `0x5540` at 10 s; a link that received fewer
  than 3 frames, or lost over 15% to CRC errors (page 9, 0x1b–0x1e), in its first 10 s tries
  `0x555e`, kept unless the next 10 s receive too few; no signal resets it. Its 10BASE-T transmit
  bit with the long setting is left to our link handler, which sets it on every 10 Mb/s link.
- `net-phy-rockchip-rk3528-fephy-long-cable.patch` does the same from the PHY's existing poll, 500
  ms while tuning, 1 s otherwise, logging each change. HK1, next2 7.3.7 by kexec, its short cable:
  100 full, `iperf3` to `plex` 94.0 Mb/s each way, 0 retransmits; no ADC change logged. `eth0` down
  15 s: no change either, the PHY reporting no signal with the interface down. The setting's gain
  waits on a long cable: the by-hand item.

## 2026-12-01 — AES CCM: the DMA's wait times out

- `crypto-rockchip-rk2-ccm-experiment.patch` rebased onto today's series (its algorithm table),
  still in no conf. A debug build on the 3518 with `rk_crypto2.ccm_iv=2` and a state dump after each
  AEAD job: the first CCM job right, the engine idle after it (`DMA_ST` 0, `DMA_STATE` 0); a GCM
  job; the next CCM job "DMA timeout" with `DMA_ST` 1, `DMA_STATE` 2, `DMA_INT_ST` 0, the tag never
  reached; GCM jobs after it complete. The appendix carries the next step.
- H.264 4:2:2 in MBAFF stays refused: mainline's driver carries `RKVDEC_QUIRK_NO_MBAFF_422`, MPP
  fails it too, and no reference decodes it to diff against.
- CCM, two more debug builds on the 3518: no GCM registered, the second CCM job's DMA times out
  alike (vector 0, "in-place (two sglists)"); a CRU reset pulsed before each CCM job, the engine
  idle then, the same timeout. Neither GCM nor state the engine keeps; the request's own layout
  next.
- CCM, two more builds: each job's two descriptors, the first 48 bytes of the bounce buffer, the IV
  and the lengths dumped, identical for the job that completes and the one that stalls (aad 32, text
  23, B0 `59 00 00 00 03 02 01 00 a0 a1 a2 a3 a4 a5 00 17`); 10 ms slept before each CCM job, the
  same stall. With the sleep inside the engine's queue a GCM vector also came out wrong (vector 3):
  the experiment's, in no conf.

## 2026-12-01 — 4K HEVC: the mem2mem worker on a high-priority queue gains nothing

- The 3518, `/var/tmp/long-hevc.mkv` (4K HEVC, 600 frames) decoded to null by ffmpeg9 through
  `v4l2request`, timed by the shell, FFmpeg's start-up included: next2 7.3.7 111.6–112.4 fps over
  five runs. With mem2mem's next job queued on `system_highpri_wq` instead of the system workqueue
  (the 66 µs hop measured before): 111.4–112.5 over five, the box settled. No gain; dropped. The two
  outliers right after the kexec (104.9, 21.6) came while the boot settled. Link mode stays the way.
- Link mode's size: the RK3528's decoder has it (the vendor tree's `link` registers at `0xff740000`,
  `task-capacity` 16), driven by Rockchip's `mpp_rkvdec2_link.c` (2803 lines, a VDPU382 table among
  its variants). V4L2 mem2mem runs one job per device at a time, so a port needs a second job queued
  while one runs: a mem2mem change or the driver's own two-deep queue.
- CCM against Rockchip's U-Boot `crypto_v2.c`, which drives CCM on this engine: each of its
  differences tried alone on the second job, which still stalls: no `AAD_LEN`/`PC_LEN` (U-Boot sets
  them for GCM only); `FIFO_CTL` `0x00030003`; the text descriptor ending on its write
  (`DST_DONE | LAST`, no list-done, the job complete on `DST_ITEM_DONE`). A destination on the AAD
  descriptor stalls the first job too.
- The tree's `SRST_CORE_CRYPTO` alone does not reset the register file: `CH0_AAD_LEN` read the same
  through the pulse. With `SRST_A_CRYPTO` and `SRST_H_CRYPTO` added (a kexec tree) it reads 0, and
  the second job stalls all the same; so too with the clocks gated across the reset. A kernel booted
  after one that suspended the engine under all three resets, its own tree naming the core reset
  alone, found the version registers 0 and registered RSA only: the bus resets left asserted.

## 2026-12-01 — link mode is the 4K HEVC gap, measured

- Rockchip's `mpp_rkvdec2.c` runs the RK3528's decoder in link mode only when the tree's
  `rockchip,task-capacity` is over 1 (the factory tree: 16); at 1 each job is written and started
  alone (`rkvdec_vdpu38x_run`).
- The 3518, `/var/tmp/long-hevc.mkv` (4K HEVC, 600 frames) to null, timed by the shell, five runs
  after a warm-up: vendor 6.1 through MPP (`hevc_rkmpp`) 117.1–117.2 fps; the same kernel kexec'd
  with `task-capacity` 1, link mode off, 112.7–113.5; next2 7.3.7 through `v4l2request` 111.6–112.4.
  Link mode is 3.5% of the vendor's rate; without it the two kernels are within 1%.
- Link mode, one job: a debug build (`zz-debug-rkvdec-link-test`, `rockchip_vdec.link_test`) builds
  one 222-word table from next2's HEVC register blocks (the image at registers 8, 64, 128, 160, 200,
  start bit set; words 8 and 9 the error mode; 0 and 1 the next table and the readback) and starts
  it through the link block's idle sequence. A 4K HEVC clip, 3 frames: link 3 of 3 matching FFmpeg's
  software decode, plain start 3 of 3 before it. After a link run the plain start times out every
  frame: the block stays in link mode until `0x18` is cleared. The link interrupt register read 0;
  completion came through the decoder's own interrupt.
- Link mode queued, a debug patch (`zz-debug-rkvdec-link-queue`, `rockchip_vdec.link_queue`): two
  jobs in a ring per context, each with its own link table and parameter table; `device_run` takes
  the job's buffers and ends the m2m job at once (`v4l2_m2m_job_queued`, a mem2mem helper without
  the hold-capture warning); the interrupt completes the oldest job and queues the context again.
  What it took: no direct register writes while queued (the next job's overwrote the running one's,
  status `0x1123`); a job done before the list's last reads `0x7` or `0x3`, the last `0x107`; the
  table's readback word stayed 0; a context `job_ready` refused had to be scheduled again.
- The 3518, 4K HEVC 600 frames, five runs: queued 113.1–113.6 fps, unqueued 111.3–112.1; 584 of the
  jobs logged were appended to a running list, none started idle; the 3-frame clip matches software;
  no timeouts. The decoder's read cache set as the vendor does (`0x51c`, `0x510`, `0x518`): no
  change either way. MPP's `hevc_rkmpp` writes linear frames too (`afbc` false). With the decoder
  never idle, the vendor's 117.2 means its decode itself is faster per frame: the next measure.
- Steady state, `(t600 - t60) / 540`, FFmpeg's start-up out: vendor 6.1 (link on) 8327 µs a frame,
  next2 queued 8451–8498, unqueued 8548–8585; most of the earlier gap was start-up. Clocks alike on
  both (`aclk_rkvdec` 339.4 MHz, `clk_hevc_ca` 594, `hclk_rkvdec` 198, DDR 786). Registers of the
  same frames diffed (vendor through `rk_vcodec.mpp_dev_debug=0x1000`, link mode off): 13–15 differ
  outside the addresses, among them the cabac error enables (24, 25), auto gating (26), error modes
  (11, 13, 21), the timeout (32) and the AXI statistic and QoS block (256, 257, 270). The QoS block
  set as vendor (`270 = 0x331100ff`, `257 = 1`): 8455–8482 µs against 8449–8488, no change.

## 2026-12-02 — `src/rkhdrvivid` builds with make

- A `Makefile` builds `librkhdrvivid.a` and `rkhdrvivid-image` (`make`), and the tests and bionic
  shims (`make tests`), into `OUT`; `build.sh` is that `make` in the build container.
  `test/loadable.py` is `test/loadable.c`, run on the box: the host needs no Python for the tests.
  Rebuilt from an empty `build/out/rkhdrvivid`, the 3518 against the stock library: `units` 0
  differences, `end_to_end` 0 across modes 4–7 (800 cases), standalone (800), HDR Vivid 0–3 (222)
  and standalone Vivid (251).
- No scripts left: `./build.sh rkhdrvivid` runs the `make` itself, and `test/test.sh` is
  `make check BOX=<box>`; on the 3518 the same 0 differences.

## 2026-12-02 — HEVC link mode as patches; what the last 1.6% is not

- The SRAM's choice: the inter row in it instead of SAO, 8478–8576 µs against 8448–8509; SAO is
  worth more, and the vendor's spill of part of the inter row into SRAM would gain less still.
- Every non-address register set as MPP writes it (11, 13, 21, 24–26, 30–32, 256, 257, 270):
  8466–8495 µs against 8462–8520. The registers are not it; the buffers' placement is what remains.
- The debug queue made into two patches: `media-v4l2-mem2mem-job-queued.patch` (mem2mem's
  `v4l2_m2m_job_queued()`) and `media-rkvdec-rk3528-link-queue.patch` (named link registers, plain
  `writel()` ordering the table before each start, no module parameter: on wherever the decoder has
  its link block). `media-rkvdec-test-failure.patch` follows: a linked HEVC job's failure goes into
  the registers its table is built from. A debug build: 3 of 3 against software, steady 8447–8487 µs
  a frame.

## 2026-12-02 — the HDR engine's tone map as a DRM colorop

- No mainline driver has a tone-map interface: AMD and Intel give the compositor 1D and 3D LUTs;
  meson and dw-hdmi pass `HDR_OUTPUT_METADATA` only. A per-channel 1D LUT does not describe the
  RK3528's luminance map, so `drm-colorop-1d-lut-luminance.patch` adds
  `DRM_COLOROP_1D_LUT_LUMINANCE` beside `DRM_COLOROP_1D_LUT`, its SIZE, interpolation and DATA
  alike, the entries' red the output.
- `drm-rockchip-vop2-rk3528-tone-map.patch`: PQ to SDR becomes PQ EOTF, the luminance LUT (257, the
  table's points), matrix, multiplier, gamma 2.2; bypassed, the table stays at identity.
- Measured on the 3518 by writeback (`display.py`): an identity LUT as bypassed, max 1. A halving
  LUT gave grey 128 at 66 where halved light would be 181: the table works on PQ codes. Fitted on 11
  signals and two curves: the engine's luminance is the BT.2020 luma of the PQ code values (0.2627,
  0.6780, 0.0593), each entry maps code to code, the light scales by the two codes' light; red 160
  under y = x / (1 + 50x) predicted 39, read 39. The model in `pq_tone_mapped()`; 88 pass, 0 fail.
- `rkhdrvivid_tone_points()` gives a film's table as the LUT's 257 points; through a LUT entry and
  the driver's scaling it comes back to the library's table bit for bit.

## 2026-12-02 — PVTM's boot count: other cores' load on the shared rail

- `core_grf` `0x2c` is read-only: written `0xefe0` from the command line, it kept `0xef00`, and the
  count did not move (1479, 1485).
- Sampled every 10 ms for 250 ms after the measuring voltage, on the 3518: 1484 for 60 ms, 1515 for
  30 ms, then 1567 held, the vendor's 1560. The steps came at the same moments with the rail already
  at 950 mV before the kexec, so not the rail's settling. `0x2c` gained bits 5 to 7 with each step,
  `0xefe0` at 1567; at runtime they did not follow a pinned busy loop core by core, so they are no
  per-core signal. The load is: at runtime, 1458 idle, 1438 with one core busy, 1425 with three.
- `cpufreq-rockchip-pvtm.patch`: the count is the quietest moment of a 200 ms window, each moment
  the least of three samples, so noise only lowers a bin. On the 3518, four boots, two from next2
  and two cold from 6.1: CPU 1568 to 1570 (L5), GPU 917 and 918 (L6), the vendor's bins both.

## 2026-12-02 — AES CCM on the engine

- Logged the DMA's addresses on the CCM job that times out (`ccm_iv` 2, the 3518): source
  `0x7ea40057`, the text's end, destination `0x7ea40040`, the text's start. The engine read the
  whole request and wrote nothing. A destination for the associated data item broke the first job
  too.
- Test vector 0's text is 23 bytes. The text's DMA padded to a block with zeros: every job of the
  self-tests completed, 136 with `PC_LEN` the true length or the padded one. Encryption passed and
  decryption failed its tag: the engine's MAC covers the padded block of its output, zeros when
  encrypting, the decrypted padding when decrypting.
- `crypto-rockchip-rk2-ccm.patch` replaces the experiment: B0 and the length-prefixed data as the
  associated data, A0 as the IV, the text padded, a decryption's tag from encrypting its plaintext
  again. Self-test passed; with `CRYPTO_SELFTESTS_FULL` and `CRYPTO_CCM=y` (the generic built in for
  the comparison) and `cryptomgr.fuzz_iterations=2000`, passed against the generic.
- The full self-tests' other findings, on the todo: `cts-cbc-aes-rk2` wrong or timing out on a
  16-byte decryption, and `ecb-sm4-rk2`'s 16-byte IV.

## 2026-12-02 — H.264 4:2:2 in MBAFF: the decoder's limit

- MPP's VDPU382 H.264 code (`hal_h264d_vdpu382.c`, read as text) sets no register by chroma format
  or MBAFF. Its SPS packing matches ours field for field, the height the frame's, which we tried.
  Its row-buffer sizes are the same for 4:2:0 and 4:2:2 MBAFF (intra `width * 44`), since 4:2:2
  subsamples chroma horizontally as 4:2:0 does; 400% buffers changed nothing.
- The errors start every 32 chroma rows, one MBAFF pair in 4:2:2, and intra prediction carries them:
  the decoder's neighbour rows for a field pair are wrong in 4:2:2, inside the block.
- MPP decodes the same clip with the same chroma, and the datasheets list H.264 to High profile, not
  High 4:2:2. The refusal stays as the decoder's limit; its comment no longer says "not yet". FFmpeg
  decodes such a stream on the CPU after the refusal.

## 2026-12-02 — the full crypto self-tests' two findings

- `ecb-sm4-rk2` declared SM4's 16-byte IV, ECB having none: `RK2_SM4` gives ECB (mode 0) an IV of 0,
  folded into `crypto-rockchip-rk2-more-ciphers.patch`, the line's context in `-priority`, `-gcm`
  and `-ccm` with it.
- `cts-cbc-aes-rk2` on a one-block text wrong or timing out: a block has no block before it to steal
  from, so one block goes to the fallback, as less than one did, folded into
  `crypto-rockchip-rk2-xts-sm4-cts.patch`.
- The 3518, `CRYPTO_SELFTESTS_FULL`, `CRYPTO_CCM=y` and `cryptomgr.fuzz_iterations=2000`: all 17
  engine algorithms passed, no DMA timeout.
- The release kernel with link mode, the tone map, PVTM's window and CCM: 4K HEVC at 8439 to 8474 µs
  a frame (118 fps); bins L5 and L6.

## 2026-12-02 — the decoder's QoS; link mode and HEVC with the SPS's reference sets

- The 3518d, a 4K HEVC Main clip from the Mac's VideoToolbox (testsrc2 with noise, 40 Mbit/s): the
  decoder's QoS block (`0xff250000`, read during a decode) is `0x202` priority, mode 3, bandwidth
  `0x100`, saturation `0x40` on vendor 6.1 and on next2 alike. Not the HEVC gap; nothing to write.
- The same clip on next2: every frame "Frame processing timed out!". FFmpeg sent no `EXT_SPS_ST_RPS`
  (the clip's SPS holds 4 sets), and the kernel warns and runs anyway. FFmpeg `0069` sends them; the
  timeouts stayed.
- Bisected over the debug builds: dbg54 to dbg72 decode it, dbg73 on, the first with link mode
  always on, time out. A debug switch, `link=N`, decodes it; `link=Y` stalls with status `0x1123`
  (the decoder's own timeout, the stream consumed). The cause: the scaling list and reference set
  caches were one per context, so with a parameter table per queued job the second table never got
  them. `media-rkvdec-rk3528-link-queue.patch` keeps one per table. 60 frames bit-exact against
  software, link on and off.
- x265 writes its reference sets in the slice header unless two-pass with `multi-pass-opt-rps`:
  `video.py` gains `hevcsps`, 4K, so made. On dbg86 (link, one cache) its decode is broken; with the
  fix it passes, 117 fps.
- The 3518's regression (default, next2) on the release kernel before this fix: the box left the
  network mid-run and stays off it after three power cycles; a 👤 item on the todo.
- The release kernel with the fix on the 3518d, `video.py --only '^hevc'`: every HEVC case as
  before, `hevcsps` included. Readback's cached-buffer timing came back empty once ("broken"); two
  reruns of that case passed, 46 fps cached and bit-exact. A one-off, not explained.

## 2026-12-02 — next2's unattended steps on the 3518d, by kexec

- The regression's runner left out: after the 3518 went silent, its steps ran by hand on the 3518d
  in 7.3.7 entered by kexec, the boot menu untouched; the panic, unpinged watchdog and warm reboots,
  which reboot the box, not run. Against its last full run, 7.3.6:
  - Better: glmark2 104 to 122, Wi-Fi 209 to 394 Mbit/s down, soak ping loss 0.19 to 0.03 %; the
    system step finished (killed past 300 s on 7.3.6); `display.py` 79 pass and `screen.py` 6, as
    before.
  - fio random write 13.5 to 10.3 MB/s and H.263 176x144 3181 to 2707 fps: three reruns each, 12.3
    to 14.0 MB/s and 3182 to 3570 fps, noise. `settled.after.s` 2 to 8: started a minute after the
    kexec, startup not yet idle.
  - `crypto.bench.hmac(sm3)` failed: the engine's 94 MB/s at a page against the CPU's 82, the CPU's
    the default. The library's HMACs register at 400, over the engine's 300 and 200: HMAC-SM3 now
    ranks at 500 (`crypto-rockchip-rk2-priority.patch`); passed, the engine's the default.
- `onbox.set_default` wrote the boot menu in place, unsynced, at every run's start since this week's
  change: now beside it, synced and moved over it.

## 2026-12-02 — the regression's boxes lost: next2 cold-booted, boot-once gone

- The next2 regression on the 3518d, HK1, R69-1 and M2 Plus: all four left the network after their
  runs started, as the 3518 had. Its SD, read on the Mac: menu default `l0` (7.3.7 next2),
  `/var/lib/tvb-boot-once/pending` from 08:17, `state.json` a switch to 7.3.7 with `booted` false,
  no journal after 08:17, `run.log` last "booting l0 once". The runner rebooted into next2 7.3.7
  through U-Boot with the tree the deploy had just installed (`board-next2.dtb`, the working tree's,
  its reboot-mode node new), and it never reached its root: the boot-once hook, in the initramfs,
  never ran, so the menu stayed on next2 and every power cycle booted it again. Every next2 test
  before had entered it by kexec, mostly with the box's older tree.
- Which of the two hangs, the 7.3.7 build or the tree, is not yet split.
- The runner now enters each kernel by `kexec_once.py`, the menu never changed: a reset, a panic,
  the watchdog or a reboot step brings the default back, and the kernel is entered again; a kexec
  that comes back fails the kernel. `boot_once.py` is out of the bundle; U-Boot's `0009` (the `once`
  label) and the tree's `mode-once` are dropped, `mode-maskrom` kept.
- `regression.py`'s deploy installs a stale `tvb-base` (`0~local`, 11-27) over a box's released 8:
  it drops the journal's RAM units. To fix.

## 2026-12-02 — next2's cold-boot lockup: PVTM put the GPU back in reset

- The HK1's console on the FTDI behind the H313, U-Boot's menu answered over it (`conboot.py`), the
  default left on 6.1: a boot that locks up resets into 6.1 by itself.
- The released next2 7.3.7-1 cold-boots; the local build did not, every time: PVTM's bins at 3 s,
  then "Watchdog detected hard LOCKUP" on CPUs 1 and 2 (or 0 and 3) at 16 s, the cores not answering
  the NMI, a panic and a reset. Kept from starting one at a time on the command line, the DMC
  driver, PVTM's bins (`apply=0`), crypto, the decoder and encoder, VOP2 and the PHY driver left it
  as it was; the PVTM driver kept out (`initcall_blacklist=rockchip_pvtm_init`) booted.
- Measuring the CPU at its PVTM point for the whole 200 ms window, then for 3 ms a time across it,
  both locked up: the measuring point was not it. The GPU's measurement put the GPU's resets back
  after it (`reset_control_assert`), its bus live and no PMU idle request: the reset pulsed under a
  live bus, which AGENTS.md names as a SoC hang. Left out of reset, three cold boots of three came
  up on the HK1. `cpufreq-rockchip-pvtm.patch` keeps the brief measurements, the GPU out of reset.
- A kexec from 6.1 never showed it: the vendor kernel leaves the GPU in a state where the assert
  does no harm, or idles it.
- The regression's runner, kexec now: `kexec_once.py` loads and returns, its kexec two seconds
  later, and `kexec_into` took the return for a failure and ran a step into the kexec. It waits for
  the kexec now; on the HK1 the run entered next2 by kexec and `system` and `cpu` passed.

## 2026-12-03 — the regression on every board, the boxes at the release first

- Every box at the release's packages first, then this tree's builds by the deploy: the deploy sends
  each kernel's local metapackage where the box has the released one (apt refused the local image
  under it), and `tvb-base` is built fresh. `fdtput` and `kexec` back on the H313 and M20, which the
  cleanup's autoremove had taken.
- next2 7.3.7 against 7.3.6 (11-27): the 3518, 3518d, M2 Plus and R69-1, 0 FAIL; three fixed. The
  HK1's run ended on the box; its collection and the power switch's checks wait on the strip, out of
  Bluetooth reach.
- The 3518d's 6.1 and 6.12 against 11-27: 6.12 as it was; 6.1's two new FAILs are checks added since
  (`dmesg.deferred`, `drivers.unbound`), on the RK35xx todo.
- The H313 (sunxi 6.18.66, 7.3.7) and M20 (meson 6.18.66, 7.3.7) against 11-15: no FAIL from this
  session's work; the new ones are checks added since (the codec's 2 s clips, writeback of every
  listed format, HDMI audio and jack) and the M20's `video` reset, on their todo pages.
- `display.py`: a writeback format the connector lists but takes no framebuffer of fails, not
  crashes; `EOPNOTSUPP` on the color pipeline cap (sunxi 7.3) means none, as `EINVAL` does; the PQ
  to SDR chain matched with and without the tone map; a bypassed op named, not counted.
- `power_switch.py` enters its kernel by `kexec_once.py`, as the runner does.
- The HK1's next2 run collected once the strip answered again: against 7.3.6, `crypto.bench.sm3` as
  before and `crypto.bench.hmac(sm3)` new: its CPU outruns the engine at SM3 (103 and 99 MB/s at a
  page against 79), where the RK3518 boxes' engine wins; on the todo, a priority per chip.
- The power switch's checks, by kexec, the HK1, 3518 and R69-1 on next2, the H313 on sunxi 7.3.7 and
  the 3518d on 6.1 and 6.12: every sleep held 190 s and every poweroff 310 s, each box back on its
  default from the switch's power cycle.
- Crypto's default rule, the owner's: an engine within a quarter of the CPU's speed at a page is the
  default: the CPU stays cooler and free for the rest of the system. `box.py`'s bench names it the
  preferred driver (`ENGINE_SHARE` 0.75); the HK1's SM3 engine, 79 MB/s against the CPU's 103, is
  the right default.
- A tree change on the H313 (`vcc-pl-supply` on the R_PIO, DLDO1) went in through the board package,
  then by kexec: the box never came back, and the installed tree is what its resets boot, so FEL.
  Likely a probe loop: the PMIC is on port L's I2C, and port L then waits on the PMIC. Reverted.
  `kexec_once.py` takes `--tree=<file>`, the installed tree untouched; AGENTS.md has a tree under
  test go in that way, the package carrying it only once it booted.
- Crypto ranking follows mainline's convention instead of a speed share: other offload engines
  (`sun8i-ce`, `amlogic-gxl`, `ccree`) register at 400, over the arm64 instructions' 300. The rk2
  priority patch now registers every algorithm at 400 and every HMAC at 500 (over `hmac()` on a CPU
  hash, 100 above the hash), the per-algorithm priority argument gone; RSA stays at 50 in the PKA
  patch, three times slower without CRT, and joins the rest at 400 in the CRT one (24.1 signs/s
  against the CPU's 28.9, its waits sleeping). On the 3518 by kexec: all 27 algorithms the engine
  offers are the default, every self-test passed. mac80211 masks `CRYPTO_ALG_ASYNC`, so Wi-Fi's CCMP
  never reaches the engine. `box.py`'s preferred driver is the fastest engine, else the fastest;
  `ENGINE_SHARE` and the old "fastest" line format gone.

## 2026-12-05 — damaged H.265 stalled `rkvdec` on the RK3528

- `video.py --suite corrupt` on the M2 Plus, 7.3.7-next2: every codec passed but H.265, 8 and 10
  bits: 245 `Frame processing timed out!` in 200 damaged decodes, each job ended by the driver's
  watchdog, the clean clip sound after.
- Rockchip's MPP for the VDPU382 (`hal_h265d_vdpu382.c`, `vdpu382_com.h`) sets the CABAC error
  enables `0xffffdfff`/`0x3ffbf9ff`, `h26x_error_mode`, `error_deb_en`, `error_intra_mode`,
  `err_head_fill_e` and `err_colmv_fill_e`, and a timeout of `0x3ffff` cycles for any size; mainline
  set none and `0xefffff` at 1080p, its watchdog at twice that. The VDPU382 moves the timeout enable
  to `reg205` (`dec_timeout_dis`): mainline's `dec_timeout_e` at `reg011` bit 5 is the VDPU382's
  `dec_line_irq_dis`.
- `media-rkvdec-rk3528-hevc-stream-errors`, the RK3528 alone (`RKVDEC_QUIRK_STREAM_ERRORS`): the
  error enables brought the stalls to 4; MPP's timeout, the watchdog kept on the picture's own
  budget, to none. Every damaged case passes; clean H.265 at every size to 8192x8192, 28 cases,
  bit-exact. The vendor kernel through MPP stalled on none.

## 2026-12-05 — PVTM's bins on the HK1 since the quietest-moment count

- The HK1, vendor 6.1.172: CPU `pvtm=1413`, `pvtm-volt-sel=4`; GPU `pvtm=808`, `pvtm-volt-sel=3`.
  Next2 7.3.7 by kexec from it: CPU 1414, bin L4, as the vendor's; GPU 817, bin L4, one over: the
  tree's GPU table splits 791–810 (3) from 811–830 (4). The GPU runs a step under the vendor's
  voltage. The count is the highest of brief samples, where the vendor takes one of 1100 µs.
- A debug build logging each pass, the HK1: the GPU counts 817 or 818 in every pass, so no choice of
  samples moves it; the CPU's passes span 1371–1415 with load. The rail under the GPU's measurement
  read 902.98 mV: `vdd_logic` is an inverted PWM regulator, mainline's `pwm-rockchip` rounds the
  duty down and so the voltage up a step, where Rockchip's rounds to the nearest
  (`DIV_ROUND_CLOSEST_ULL`). `cpufreq-rockchip-pvtm.patch` now takes the nearer step: 899.95 mV, the
  GPU 813, still bin L4 against the vendor's 807. The vendor's RK3528 read
  (`rockchip_get_pvtm_pvtpll`) is one sample after the clock's set to 800 MHz, through the same SCMI
  clock (`scmi_clk_gpu`) and BL31 as next2: the measuring moment is what is left, 13.8 s into the
  vendor's boot against 1.9 s into a kexec. The 3518 with the fix: CPU 1564 (L5), GPU 916 (L6), the
  vendor's bins as before.
- Measured 15 s in, by a debug build: GPU 813 at 16.7 s, the SoC at 41.4 °C (the vendor's 807 at
  13.8 s, 43.8 °C): not the moment. Both kernels set `SCMI_CLK_GPU` to 800 MHz, the vendor's
  `clk_get(dev, NULL)` naming it first: not the clock. Rockchip's 6.1 `pwm-regulator` has no
  `pwm_regulator_reach_min()`; its 900 mV is a 35% duty, 899.95 mV, where next2 now measures: not
  the rail. Left: the PVTPLL's ring setting as BL31 programs it for 800 MHz on each kernel.

## 2026-12-06 — damaged VP9 ran `rkvdec` to its timeout on the RK3528

- The M2 Plus, 7.3.7: `vp9-p2` with dense damage 4.4 to 4.5 s through VA against 0.9 s clean, the VA
  damage test over its limit. Each picture timed from its OUTPUT queue to its CAPTURE dequeue
  (`dev_debug`): clean 1 to 3 ms, damaged 130 to 145 ms, the last 244, each flagged error. The
  timeout grows with the picture, `0xefffff` cycles below 1080p; MPP sets `0x3ffff` on VDPU382
  whatever the size, and fills a damaged header and colocated MVs, as for H.265.
- `media-rkvdec-rk3528-vp9-stream-errors.patch` does the same under the RK3528's stream-errors
  quirk, the watchdog on the picture's own budget. 7.3.8 with it, entered by kexec: damaged pictures
  5 to 15 ms, the last 199; the clip 2.1 s, 22 pictures as before; the clean clip identical to
  software; no watchdog. The before ran on 7.3.7, the after on 7.3.8: stable's step leaves `rkvdec`,
  V4L2's core and videobuf2 unchanged. The VA suite on 7.3.8: `vp9-p2`'s damage case 2.1 s against
  1.0 s clean; only `h264-mbaff` fails, as on 7.3.7.

## 2026-12-07 — Cluster0 showed nothing between 2.67 and 6 times down

- The M2 Plus, 7.3.8: Chromium's video on a watch page, 4K AFBC on Cluster0 at 1490x839 (2.58× down)
  under a transparent page, showed black. `display.py --only afbc_video` on a 1080p mode, two thirds
  of the width added to its sizes: 2× and 8× hold; 1440x810, 1280x720, 960x540 and 640x360 fail,
  VOP2's interrupt at 26,000 to 65,000 a second.
- Rockchip's `develop-6.1` `vop2_setup_scale` pre-scales on the RK3528, which scales two pixels a
  cycle: the width averaged down by 2 or 4 when the source is that much wider (`xavg_en`,
  `xgt_mode`), lines from 1.54× and 2.86× down when it is still wider than 1920, averaged for AFBC
  (`vsd_avg2`, `vsd_avg4`). Mainline skips lines from 2× and 4×, the width never.
- `drm-rockchip-vop2-rk3528-cluster-prescale.patch` does the same. Its `rockchipdrm.ko` loaded in
  place of the installed one (`rmmod`, `insmod`): every size holds, alone and under the primary
  plane, the busiest interrupt the timer's at about 340 a second, a green bar on screen at each
  size. The test's picture is all zero, green however it decodes: that the scaled picture is right
  is not shown.
- Filling it with 0x80, for a grey any byte order keeps, showed garbage, and writeback read black at
  every size, 2× included: the picture's uncompressed superblocks are not what the decoder reads,
  and writeback does not see Cluster0's AFBC. Taken back out.

## 2026-12-08 — a decode killed mid-stall, before and after link mode

- On the 3518, a 1080p HEVC clip damaged by FFmpeg's `noise` (1 byte in 50 to 75), decoded with
  `-nosw_fallback -hwaccel v4l2request`, killed 0.5 to 3.5 s in, 150 times. 7.3.7 of 2026-11-30: 50
  timeouts, 38 `vb2_buffer_done` warnings from `rkvdec_watchdog_func`. 7.3.8 next2, installed with
  its module packages, entered by kexec: 0 timeouts, 0 warnings.
- Without `-nosw_fallback` FFmpeg decoded on the CPU and no kill reached the decoder.

## 2026-12-08 — a linked HEVC job's failure recovered; the decoder IOMMU's reset

- `video.py --suite failure` on the 3518, debug 7.3.8 next2 by kexec: H.264, both encoders, MJPEG
  and VDPP pass timeout and fault; HEVC broken in both. Afterwards every linked HEVC job times out,
  status `0x3123`, the same picture each frame, across a module reload; H.264 on the same box,
  bit-exact. The IOMMU after the fault: `a bank stuck on a fault, resetting it`, the next encode
  clean.
- Ruled out on a wedged box: the link block's interrupt (`0x00`), error flag (`0x24`) and enable
  (`0x18`) written 0 on an error, alone and together; `WAIT_RESET` left out of the table; the three
  read caches cleared before an idle start, as Rockchip's `rkvdec2_clear_cache`. The link block's 32
  registers read alike in a good run and a wedged one.
- Found by writing registers directly before an idle start, by block then by register: register 32,
  the timeout threshold, alone brings it back. Read at each interrupt: the forced job leaves 1 in
  the core, later tables carry `0x3ffff` and the core keeps 1. A table loads under the threshold the
  core holds, so one cycle aborts every load. Any direct write but 1 (`0x12345`) and the next table
  loads (`0x3ffff` read back); the decode is bit-exact with software.
- A real timeout leaves `0x3ffff`, under which the next table loads: the fault is the test hook's.
  `media-rkvdec-test-failure.patch`: a linked job writes its own threshold to the core first. The
  kernel's module: HEVC broken in both modes; rebuilt with the change: H.264 and HEVC pass both, 3
  runs of 3.
- `rockchip,disable-mmu-reset` on the decoder IOMMU, added 2026-11-17 for a boot-time
  `FORCE_RESET command timed out`, also skips the reset Rockchip's RK3528 decoder relies on
  (`rkvdec2_vdpu382_reset`: "rkvdec will reset together when rkvdec_mmu force reset"). The vendor
  tree gives that IOMMU the decoder's `CLK_HEVC_CA_RKVDEC` too. The 3518's tree by kexec, the
  property dropped: the timeout at boot; dropped and the clock added: no timeout.
- The vendor's node made ours: `vdec_mmu` without `rockchip,disable-mmu-reset`, the CABAC clock
  third (`master`), `dt-bindings-rockchip-iommu-master-clock.patch` allowing it; `rockchip-iommu`
  takes every clock (`devm_clk_bulk_get_all`). `dt-doc-validate` passes; `dt-validate` on an RK3528
  tree clean, the old binding refusing the node.
- By kexec, the old tree against the new: the 3518, 7.3.8 debug: decode twice, `corrupt` and
  `failure`, the same verdict in every case, HEVC 1080p 510–615 against 490–549 fps, H.264 4K
  58.5–61.4 against 60.1–60.4. The 3518D, 7.3.7: decode and `corrupt` alike, no `FORCE_RESET`
  timeout in either.
- The regenerated trees by kexec: the M2 Plus, 7.3.8 release (build-system session's run): the node
  as written, no IOMMU line, 1080p60 H.264 and HEVC 535 of 535 frames each against software. The
  R69-1 and HK1, 7.3.7: booted, the node as written, no `FORCE_RESET` line; their decodes never ran,
  Debian's FFmpeg 7.1.5 being installed, and `video.py` now stops on an FFmpeg without its engine's
  hwaccel rather than calling every case `broken`.
- H.264 8192x8192 `broken` on the 3518 was the OOM killer: through `v4l2request` a decode holds
  about 24 frames (1237 MB at 8192x4320, 1225 for HEVC, 341 for H.264 at 4K), against the 12
  `video.py` counted. The rkvdec engine now counts 24: 8192x8192 is `memory` on a 2 GB box, and
  8192x4320 there too, 1215 MB with the 512 MB headroom against 1723 free.

## 2026-12-08 — an SPS turning MBAFF mid-stream refused

- On the 3518, 7.3.8 next2: 10 progressive pictures then 10 MBAFF at 1920x1080, one H.264 stream,
  through FFmpeg's `v4l2request`. The kernel's module: 20 pictures, the 10 MBAFF ones differ from
  software's, no error. The MBAFF half alone: 10 of 10. The SRAM row buffers are sized from the SPS
  at stream start (`rkvdec_h264_rcb_bits`: an MBAFF intra row 44 bits a pixel against 22, a
  deblocking row 2 + 12 × depth against 2 + 6 × depth), and the MBAFF pictures write past them.
- `media-rkvdec-vdpu381-rcb-sram-priority.patch`: `rkvdec_try_ctrl` refuses with `-EBUSY`, while the
  output queue streams, a value whose buffers would be larger than the ones given. Wrong turn:
  `v4l2_ctrl_find()` there takes the handler's lock the control framework already holds, and the
  first `S_EXT_CTRLS` while streaming hung its task; the other controls are now read off the
  handler's list.
- `video.py --suite switch`: kernel's module `broken`, 10 of 20 damaged; with the refusal `refused`,
  FFmpeg's `Device or resource busy` at the switch, 10 pictures, none damaged. The decode suite,
  H.264 and HEVC, unchanged; `frame_hashes` counted FFmpeg's error lines as frames, now framemd5
  records only.
- `media-rkvdec-rk3528-link-queue.patch` left `hevc_ctx` unused in `assemble_hw_pps()`: dropped.
- The M2 Plus, a release next2 build with both patches, through `tvb-va-driver`, which restarts its
  session on an SPS change: `h264-mbaff` 30 of 30 and `h264-switch` 90 of 90 identical, FFmpeg and
  GStreamer; no `-EBUSY` reached the client, no rkvdec message.
- Not this change, on the kernel's module too: H.264 8192x8192 `broken`; HEVC 8192x8192 `broken`,
  the OOM killer taking FFmpeg and a 96 MiB `dma alloc` failing.

## 2026-12-08 — next2 leaves the GPU out of reset at shutdown

- The 3518, cold boot into 6.1, kexec to next2 7.3.8, kexec back to 6.1: 6.1's Lima fails
  `mmu gpmmu dte write test fail`, no render node. The PMU reads the GPU domain on and not idle;
  next2's Lima holds `SRST_A_GPU` asserted on runtime suspend, and 6.1's tree gives the GPU no
  reset.
- `drm-lima-leave-the-gpu-out-of-reset-at-shutdown.patch`: Lima's `.shutdown` releases the reset.
  The same chain with next2's `lima.ko` built with it (swapped on disk, then restored): 6.1's Lima
  probes, `renderD128`. The M2 Plus, where it was seen, next2 7.3.8 built with it, kexec'd into
  6.1.172: Lima initialized, `renderD128`.
- `rmmod lima` then loading it again on next2 warns in `devm_pm_opp_set_clkname()` and probes
  nothing: a todo.

## 2026-12-09 — Lima loads again after `rmmod`

- After `rmmod lima` the GPU's OPP table kept `opp:300000000`, the rate it idled at: the table holds
  its current OPP until the table itself is released, and PVTM's bin config keeps the table. The
  next load's `dev_pm_opp_set_config()` found an OPP already there and refused.
- The table's `enabled` also stayed set after its regulators were disabled: the second unload
  disabled `vdd_cpu` again, "unbalanced disables".
- `opp-leave-a-table-outliving-its-user-as-new.patch`: the current OPP put with the static OPPs,
  `enabled` cleared with the regulators. The 3518, its image by kexec: three `rmmod`/`modprobe`
  rounds, a render node each, no warning; `glmark2-es2-drm` `build` 112 fps after them.

## 2026-12-09 — the VOP's IOMMU disabled at shutdown

- The M2 Plus, 6.1 entered by `kexec_once` from 7.3.8:
  `rk_iommu ff847e00.iommu: Enable stall request timed out ... status: 0x00018b` and
  `vp0 failed to attach dma mapping, -110` from boot, then 60 a second through every Chromium play,
  about 890 a case. `0x18b` is paging on and a page fault active: the attach-only IOMMU, which only
  its master's detach disables, kept paging through 7.3.8's tables into 6.1, and no detach comes
  before a kexec.
- `iommu-rockchip-attach-only.patch` now disables it at shutdown, the VOP shut down first by its
  device link; `iommu-rockchip-reset-a-bank-stuck-on-a-fault.patch` refreshed on it. Without: 7.3.8
  then 6.1, 19 errors at boot. With, its image by `kexec_once`: two rounds, 0 each; the VOP's IRQ
  ran on 7.3.8, HDMI `connected` on 6.1.
- 6.1 booted cold: no such error. Chromium's VP9 1080p60, three `browser.py` runs: one passed all
  ten cases, two failed one each (`fullscreen` 56.8, `full` 43.4 on screen), decoding at 60.0, the
  DDR at 786 MHz throughout. Before, by kexec: `page` 52.1 and 53.4. A GPU held at 800 MHz did not
  take: `min_freq` 800, `cur_freq` 500.

## 2026-12-09 — rkvenc offers H.264 Constrained Baseline

- The profile menu offered Baseline, Main and High; its Baseline is already profile_idc 66 with
  constraint_set0 and constraint_set1 set, a Constrained Baseline stream, so a client asking for
  that profile by name (WebRTC in Chromium, through `tvb-va-driver`) encoded on the CPU.
- `media-rkvenc-h264-constrained-baseline.patch` adds it to the menu. Release next2 7.3.8 on the
  3518: the menu lists Constrained Baseline; FFmpeg's `h264_v4l2m2m` with `-profile:v 578`, 30
  frames at 720p, 30 encoder interrupts, `ffprobe` reading Constrained Baseline.
- The M2 Plus, the same build (build-system session's run): `tvb-va-driver` unchanged lists
  `VAProfileH264ConstrainedBaseline` `EncSlice`; `browser.py`'s call passes, 29.9 fps sent, 28.7
  received, `VaapiVideoEncodeAccelerator`, 408 encoder interrupts, where it used OpenH264 before.

## 2026-12-09 — `video.py --suite profile` on next2

- The 3518, 7.3.8: rkvenc through `h264_v4l2m2m` passes Constrained Baseline, Main and High, 47.2
  dB. Through `tvb-va-driver` High came back Main; the VA driver's fix passes all three, 53.6 dB.
- A VA encode on next2 read "software": rkvenc's IRQ is `ff780000.video-codec`, which the `vaapi`
  engine's pattern lacked. A box's VA driver has no CPU encoder: `video.py` counts its encodes as
  hardware.

## 2026-12-08 — VP0's underrun storm after a video plane (RK3528)

- The M2 Plus, next2 7.3.8, HDMI 2256x1504 at 235.7 MHz: VP0 raising `POST_BUF_EMPTY` about 91,000
  times a second, every line (1549 lines at 60 Hz), with Esmart0 alone enabled: its window control
  registers read 0 for Cluster0, Esmart1 and Esmart2. Nothing else busy; DDR at 786 MHz,
  `performance`.
- Its history in the boot's journal: the first at 936 s, as Chromium played a video on Cluster0; 10
  s bursts during each `browser.py` play; continuous from 2754 s.
- A mode set does not end it: off, 0 interrupts; on again, 91,000. A kexec into the same kernel
  does: 61 a second, vblanks only. The next Chromium play brings it back, linear pictures
  (`TVB_VA_AFBC=0`) as well as AFBC: every one of ten H.264 plays stormed through its 13 s, quiet
  between plays.
- At 1920x1080, 148.5 MHz: 65,700 a second, every line again, idle. Back at 2256x1504: 91,000 once
  Esmart0 scans out.
- Registers, freshly probed against stuck (a full window read through `/dev/mem`): the stuck state
  differs in VP0's `0x0cf0` (`0x2a` against `0x0002002a`), `0x008c` (`0x104` against `0x184`), 64
  words from `0x0200` (0 against `0x032000c8`), and Cluster0's and VP0's mix controls at
  `0x0530`–`0x053c` and `0x0620`–`0x062c`, left set after Cluster0 was disabled.
- `browser.py` now reads `/dev/kmsg` through each play and fails one the display underran: on the
  stuck box every play, `the display underran (30 kernel messages)`, the 60-flip ones included.
- Narrowed. The storm follows flips, not a plane: idle, 61 interrupts a second; mpv composited in an
  1800x1000 window, Esmart0 alone flipping, 88,900; mpv at 1:1 on Esmart1, 89,600. Freshly probed,
  `stream.py`'s full-screen clip ran 30 s without one; every Chromium play after it stormed.
- Ruled out: Esmart0's buffer (both of labwc's buffers quiet at idle, one of them the stuck dump's);
  Cluster0's leftover AFBC enable (`CLUSTER_CTRL` `0x2` while quiet; cleared, no change); the VOP's
  NoC QoS (`0xff270500`: priority `0x303`, mode 3, bandwidth `0xcc`, saturation `0x40`; mode 0
  during a storm, no change; mode 3 restored); the line buffer split (Esmart0 keeps 4K). `0x008c`
  and VP0's `0x0cf0` ignore writes: status, not configuration.
- Next: the same composited mpv on vendor 6.1 at 2256x1504, counting its underruns; and VP0's
  picture read back by writeback during a storm, to see whether a line is lost.
- Vendor 6.1.172, booted through U-Boot, 2256x1504: idle 0 VOP interrupts a second, composited mpv
  60, no underrun message, fresh and after ten `browser.py` H.264 plays. Its `overlay`, `fullscreen`
  and `page` plays drop to 54.8–55.9 too: those drops are not the storm.
- Vendor against next2, its debugfs `regs` beside our dumps: VP0's colour matrix (`0x0cd0`–`0x0cec`)
  and Cluster0 and Esmart0 settings differ, as the two drivers program them.
- Esmart scaler leftovers ruled out: `vop2_setup_scale` writes the CbCr factors and modes only for
  YUV, so a scaled NV12 video leaves `SCL_CTRL` `0x5944` and `SCL_FACTOR_CBR` `0x6cd16cde` on
  Esmart0 once it shows the RGB desktop again; composited flips after it, 60 interrupts a second.
- next2 again, by kexec from that 6.1: the same ten plays, a scaled NV12 plane and composited mpv
  all clean. The first boot's storm began with the AFBC play in which the old labwc's `grim` hung
  for minutes; not reproduced since.

## 2026-12-08 — VP0's storm: the 2.58× downscale, ended by the pre-scale

- The M2 Plus, 7.3.8 built 2026-12-06, a fresh kexec, no mode change: Big Buck Bunny's H.264 4K60 in
  Chromium, five layouts, `POST_BUF_EMPTY` lines timed against each play: `full`, `160px`, `overlay`
  and `fullscreen` 0; `page`, 4K AFBC on Cluster0 at about 1489 wide (2.58× down), 1.32 million,
  from the play's load. The synthetic 1080p60 plays: 0. Not a mode change: the same on a boot that
  had none.
- The installed kernel predates `drm-rockchip-vop2-rk3528-cluster-prescale.patch` (committed
  2026-12-07). Its module (`/var/tmp/rockchipdrm-prescale.ko`, built from the patch before its
  commit) in place of the installed one, the session restarted: every play 0, `page` 57.8 on screen.
  That the scaled picture is right is not shown: writeback cannot read Cluster0's AFBC.
- A release next2 build from the tree, the pre-scale patch in it, installed on the M2 Plus and
  entered by kexec: the five H.264 4K60 plays 0 underruns, `page` 58.0 on screen;
  `display.py --only afbc_video` passes every size from 1440x810 to 480x270, alone and under
  Esmart0, 0 underruns.

## 2026-12-09 — next2 7.3.8 through U-Boot on the HK1, five times

- The release 7.3.8 next2 installed with its module packages, the menu's default put back on
  6.1.172; five boots of it through U-Boot by `boot_once.py`, a reboot to 6.1 between: 7.3.8 up
  every time, no failed unit, no new pstore record (four, the newest the 2026-12-03 `sysrq` test).
  The 7.3.7 that did not come up after the regression's install (2026-12-01) is not repeated; its
  todo item goes.

## 2026-12-12 — an H.264 SPS turning MBAFF mid-stream

- The HK1, 7.3.8 next2: x264 1280x736 progressive then `interlaced=1`, 30 frames each, joined, the
  coded size unchanged; `-hwaccel v4l2request`: "Failed to set 4 control(s) ... Device or resource
  busy", 30 pictures of 60. `rkvdec_try_ctrl` refused the SPS: the SRAM's row buffers are sized for
  the stream at its start.
- `media-rkvdec-grow-row-buffers-a-stream-outgrows.patch`: the control marks the context; its next
  job waits for link mode's ring to empty, then runs with its request applied and the buffers given
  again where they no longer fit, a failed allocation failing the job. 60 of 60 bit-exact, the
  module built by hand and the packaged one; `video.py --suite decode` H.264, HEVC and VP9, 93 cases
  as before. First placed in `DEBUG_PATCHES` by mistake: the release build left it out, found by the
  packaged module lacking `rkvdec_rcb_regrow`.

## 2026-12-15 — composite on a TV, and its cable bit, on the R69-1

- The R69-1 on a local next2 7.3.9 by `kexec_once.py`, the kit's AV cable through the CTIA-to-OMTP
  adapter, red into the TV's video input; `echo on > /sys/class/drm/card0-Composite-1/status`.
- `modetest -M rockchip -s 751@738:720x576i`: video port 1, `Esmart2-win0`, 720x576i50; the owner
  saw the colour bars. `720x480i`: 720x480i60, the same plane, bars again. The mode picks the
  standard; next2's connector has no `TV mode` property.
- `VDAC_CABLE_CTRL` (`0xffde0000 + 0x288`) read every 0.1–0.2 s while the owner unplugged and
  replugged the cable twice, three rounds: `0` as the driver leaves it, constant; `0x20` (`CAB_EN`
  on the RK322x's layout), constant; `0x30` (`CAB_EN`, `CAB_REF`), cleared to `0` once by something
  17 s before the restore, no bit 0 set at any time. Restored to `0` each time.
- Field order after VP1's underflow: `display.py composite` (PAL and NTSC pass; 20
  `POST_BUF_EMPTY irq err at vp1`), then PAL held with 1-, 2- and 4-line white and black bands top
  to bottom: the owner saw no band flicker or comb.
- The gamma inversion on composite can't be shown: next2's VP1 has no `GAMMA_LUT`, only VP0 has.
- VP0's gamma on a monitor over HDMI, 2256x1504: colour bars, the CRTC's `GAMMA_LUT` switched
  between an inversion and none every 8 s, each commit error 0: the owner saw the negative and back.

## 2026-12-15 — a decode killed while its jobs wait out the watchdog

- `stop_streaming` in link mode waits 2 s for the decoder's jobs, but each ends by its own 2 s
  watchdog: a full link can take 4 s. A debug mode for it: `fail_next_job=3` drops the decoder's
  interrupts until the watchdog fires; `video.py`'s `failure` kills a decode 0.5 s into it.
- On the HK1, `7.3.9-tvb-rk35xx-next2-debug` kexec'd from 6.1: the stall taken, no oops or warning,
  the next HEVC decode right. How many watchdogs fired was not recorded; the case now counts them.
  Not reproduced, so no fix yet.
- The same run's encoder cases: after a timeout or a fault the next H.264 and HEVC encodes broken,
  then the HEVC timeout case hung the box, which came back on 6.1. Seen only after a kexec from 6.1.
- Wrong turn: to retry on a boot through U-Boot, the debug kernel installed with its module packages
  and booted once by `boot_once.py`. It stayed dark before its initramfs, so the menu was never
  restored, and two power cycles on port 0 booted it again. The HK1 waits for hands.
- On the 3518, the same debug kernel kexec'd from 6.1: H.264 and HEVC encodes "broken" even fresh,
  every picture right (47.5 dB) but no range declared, which `video.py` asks since `d6904f6`. The
  VUI declared a signal only for RGB and grey sources. `media-rkvenc-signal-type` writes it for
  every source: both encodes pass, 62.4 and 73.8 fps.
- The `input` suite then: every YUV layout passes; RGB 22 dB, converted by BT.601 where the check
  asks BT.709; grey declared full where it asks limited. Neither changed by the patch.
- `failure` with it: H.264 and HEVC decode, the stall case's HEVC with both watchdogs fired (a link
  of two held 4 s) and no warning; encoder timeouts recover; an HEVC fault leaves the next HEVC
  encode broken and the encoder's IOMMU failing its stall request, both JPEG cases after it broken.
- So the todo's `stop_streaming` item closes. Its earlier record: 7.3.7 next2 of 2026-11-30, before
  link mode, on the 3518, a damaged HEVC decode killed while the decoder stalled warned from
  `rkvdec_watchdog_func` in 38 of 150; 7.3.8 with link mode and H.265 stream errors raised, the same
  150 kills, 0 stalls, 0 warnings.
- The fault's cause: a job ending on an error interrupt got the core's own clears alone; the IOMMU
  reset (an empty domain attached and detached) ran only from the watchdog. Folded into
  `media-rkvenc-recover-timeout`: every failed job but an overflow gets both. On the 3518, two
  `failure` runs: H.264, HEVC and JPEG encode, JPEG decode and VDPP, timeout and fault each, all
  pass; the IOMMUs still log `Enable stall request timed out` while being reset.
- `media-rkvenc-rgb-bt709`: an RGB source converted by BT.709's matrix where the OUTPUT format's
  `ycbcr_enc` asks, the VUI saying so with the format's primaries and transfer. `video.py`'s `input`
  is unchanged, as FFmpeg's `S_FMT` carries `colorspace` default and nothing else; the stream's
  `bt709` an earlier check read was Matroska's own tags. By `v4l2-ctl` on the 3518: asked BT.709,
  46.5 dB luma against FFmpeg's BT.709 conversion and 22.4 against BT.601; asked BT.601, 45.5 and
  22.2.

## 2026-12-15 — the FE PHY's long-cable tuning left untested

- No 50 m or poor cable to hand: the owner cancelled the check. The tuning stays as ported, its
  vendor values, tried on no long cable.

## 2026-12-16 — HDMI passthrough on next2, and its rates past 48 kHz

- The HK1, next2 7.3.9 by `kexec_once.py`, `display.py --only hdmi_audio`: IEC 61937 passthrough
  went out as LPCM, `AUD_CONF1` 0x18 and `AUD_CONF2` 0x4, at every rate, as the item said.
- `linux/libreelec/allwinner/0500` (Jernej Skrabec's dw-hdmi IEC958 and HBR support, carried for the
  H616) added to `packages/kernel/rk35xx-next2/series` after next2's dw-hdmi patches: it applies and
  builds. Its `dw-hdmi-i2s-audio.ko` swapped in: passthrough at 32, 44.1 and 48 kHz passes, NLPCM
  with the 21-bit BPCUV word; LPCM unchanged, 10 cases passing as before.
- Past 48 kHz, with and without `0500`: 88.2 and 96 kHz play 3 s of LPCM in 5.6 and 6.0 s; 176.4 and
  192 kHz hang `aplay`, LPCM and passthrough alike. The 8-channel HBR case is not offered.
- `display.py`'s `play_reading` died on the first hang (`subprocess.TimeoutExpired`); it now kills
  `aplay` and reports the hang as the case's failure.

## 2026-12-16 — HDMI audio past 48 kHz was the test's screen

- The "past 48 kHz" failures were not the kernel. ALSA opened 88.2 to 192 kHz requests at 48 kHz
  (`hw_params` `rate: 48000`; `aplay -q` hides its "rate is not accurate" warning), so 3 s of 96 kHz
  took 6 s and 192 kHz overran the 8 s timeout. The SAI's `clk_set_rate` was asked for 6.144 MHz,
  128 × 48 kHz (kprobe on `clk_set_rate`).
- A `CLK_SET_RATE_PARENT` patch for the RK3528 audio mclk gates, tried first, changed nothing and
  was dropped.
- The ELD had `sad_count 0`: `display.py --only hdmi_audio` ran against the default stereo screen
  (basic audio only: 2 channels, 32 to 48 kHz); only the full run gave it the 8-channel 192 kHz one.
  `--only` now gives every check its own screen (`OWN_SCREEN_CHECKS`), and `play_reading` names the
  rate the card opened at when it is not the one asked.
- Against the 8-channel screen, next2 7.3.9: stock dw-hdmi passes 64, failing the 6 passthrough
  cases (LPCM, `AUD_CONF1` 0x18); with `0500`, 70 of 70, NLPCM `AUD_CONF2` 0x2 to 192 kHz and HBR
  0x1 for 8 channels.

## 2026-12-16 — 4:2:0 at 1080p goes out with an RGB AVI InfoFrame

- `display.py --only color_format` on the HK1, next2 7.3.9: 4:2:0 asked at 1080p60, max bpc 8, read
  back as RGB, no errno. The check had dropped the errno of its colour-format commit; it now reports
  it. Still 0.
- KMS debug: the bridge chain picks `0x2026` (8-bit 4:2:0) for each request. dw-hdmi's own debug:
  input and output `0x2026`, final TMDS 74.25 MHz at a 148.5 MHz pixel clock. So the link is set up
  as 4:2:0.
- Yet `FC_AVICONF0` (0x1019) reads `0x60`, RGB, after the same commit; `hdmi_config_AVI` maps 4:2:0
  right. At 4K60 the same request reads 4:2:0.
- The AVI was stale, not rewritten: setup stopped before it. `phy poweron failed --> -22`: the inno
  HDMI PHY's pre-PLL table had no row for a 148.5 MHz pixel clock at 74.25 MHz TMDS (kprobes on
  `inno_hdmi_phy_configure` and `inno_hdmi_phy_get_pre_pll_cfg`). The commit had succeeded.
- `phy-rockchip-inno-hdmi-1080p-ycbcr420.patch` adds it: 148.5 MHz's pixel dividers and 74.25 MHz's
  TMDS dividers from one 2376 MHz VCO, as the 4K60 4:2:0 row pairs 594's and 297's. The PHY module
  loads from the initramfs, so a module in `updates/` alone changed nothing; `kexec_once.py` now
  takes `--initrd=`, and `mkinitramfs -o /var/tmp/...` built one with it.
- With it: 1080p 4:2:0 sent (`FC_AVICONF0` `0x63`), `color_format` 8 of 8. One PHY power-on failure
  still logged in the run, its rate not captured.

## 2026-12-19 — next2 entered by kexec hung: the crypto node's PKA clock

- Symptom: from 6.1.172 and 6.12.69 built 2026-12-19, every `kexec_once.py` into next2's 7.3 reset
  the box about 90 s later (R69-1, HK1). pstore held 7.3's log: a CPU in hard lockup about 0.5 s
  after `Freeing initrd memory`, deaf to the NMI, `Kernel panic - not syncing: Hard LOCKUP`.
- Wrong turns: no journal was read as "dies before userspace", but the journal lives in RAM and a
  reset loses it; a kexec into the released 6.1.172-11 from the new 6.1 was taken as a clean test,
  but hardware state carries across a kexec. GPU forced active and the CPU at 2016 MHz, 1.05 V:
  still hung. The R69-1 was lost to a boot entry apt wrote for the released 6.1 (labelled "Debian
  GNU/Linux 13 (trixie)"), set as default unread.
- From a cold-booted 6.1.172-11, 7.3.9 booted (HK1). The new 6.1's config builds in
  `CONFIG_CRYPTO_DEV_ROCKCHIP_V3`; with `initcall_blacklist=crypto_driver_init`, 7.3.9 booted.
- Cause: the vendor tree gives the crypto engine four SCMI clocks, `SCMI_PKA_CRYPTO` among them; our
  `arm64-dts-rk3528-crypto.patch` gave three. The vendor driver gates all four at idle, a kexec
  keeps them so, and 7.3's `rk2-crypto` enables only the tree's three before its registers. A cold
  boot starts with the PKA clock on, which hid it.
- Fix: the PKA clock in the node and the binding (the RK3528 takes four); the six RK3528 next2 trees
  regenerated by `build-dtb.sh`. From the new 6.1, crypto bound, 7.3.9 entered by kexec with the
  HK1's regenerated tree: up in 17 s.

## 2026-12-24 — RK3576 NPU v18 and power-domain v17 in place of v14

- Armbian's 7.3 line replaced `rk3576-npu-v14` with `rk3576-npu-v18` (seven mails),
  `rk3576-pmdomain-v17` (two) and the node patch `rk3576-npu-15` (rock-4d). On 7.3.11 with next2's
  series up to v14, mail by mail with GNU `patch`: v18's mails 0001, 0002 and 0004–0007 apply as
  they stand, and so do v17 and `npu-15`. A `--dry-run` of the whole v18 file rejects in
  `rocket_core.c`, `rocket_drv.c` and `rocket_job.c`, as each mail is checked against the tree
  without the earlier ones; 2026-12-22's rejects were on a tree that held v14.
- Mail 0003, the IOMMU binding, rejects on our `dt-bindings-rockchip-iommu-master-clock`, which
  makes the third clock `master`. Adapted: the third is `master` or `aclk_cbuf`, the fourth
  `hclk_cbuf`, four required on `rockchip,rk3576-npu-iommu` and at most three elsewhere.
  `rockchip-iommu.c` takes its clocks by `devm_clk_bulk_get_all`, so the driver needs nothing.
- v18 keeps v14's node labels (`pd_npu`, `rknn_core_0`/`_1`, `rknn_mmu_0`/`_1`), so the armsom-cm5,
  lckfb-tspi-3m and rock-4d trees reference them unchanged.
- The whole series on a fresh 7.3.11 applies without a failure, and its tree is the same as the one
  built mail by mail. Export `build/tmp/npu-j/repo`, built by `./build.sh kernel rk35xx-next2`:
  exit 0. `rocket.ko` carries the `rockchip,rk3576-rknn-core` alias, and `rk3576-rock-4d.dtb`
  enables `npu@27700000` with its six clocks and `npu-supply`.
- On the 3518 (generic image on its SD card), entered by `kexec_once.py` from `old` (7.3.10) with
  the tree it booted, the installed 7.3.11 initrd and `module_blacklist=rocket`, since those modules
  are another build's: `uname -r` 7.3.11-tvb-rk35xx-next2, the banner the build's own; up in 21 s.
  No oops or call trace. eMMC at HS200, the SD card root at high speed, the SDIO Wi-Fi at SDR104,
  `eth0` up and resolving; `card0-HDMI-A-1` present, disconnected. The power domains bind, none
  deferred; their one `-517` at 0.064 s is in `old`'s boot too.
- The generic image lacks `kexec-tools` and `device-tree-compiler`, which `kexec_once.py` needs
  (`kexec`, `fdtput`), and had no apt lists: both installed by `apt-get` before the run.
  `rk3588-npu-dvfs-v2` and the `rocket-rk356x` chain stay out of the series.

## 2026-12-25: Cluster0's scaling filters on next2

- The filter fields of Cluster0's `CTRL1` read 0 on next2: `rk3576_vop_cluster_regs`, which the
  RK3528 shares, leaves both unmapped, and `vop2_setup_scale` returns for a cluster window before
  writing them. `drm-rockchip-vop2-cluster-scaling-filters` maps them and moves the writes up.
- The HK1, entered by `kexec_once.py`; a 1-pixel black and white stripe pattern on plane 199,
  captured by writeback at 1920x1080 in AR24 (the probe's first runs asked XR24, which this
  writeback does not list, errno 22). Grey is the share of captured pixels between the stripes'
  colours:

  | Kernel                | Scale     | `CTRL1`      | Vertical, horizontal filter | Grey  |
  | --------------------- | --------- | ------------ | --------------------------- | ----- |
  | released 7.3.10       | 4x up     | `0x00404000` | 0, 0                        | 0.000 |
  | released 7.3.10       | 1.5x down | `0x00808000` | 0, 0                        | 0.000 |
  | 7.3.11 with the patch | 4x up     | `0x00605000` | 1, 2                        | 0.684 |
  | 7.3.11 with the patch | 1.5x down | `0x00909000` | 1, 1                        | 0.896 |

- On the patched kernel `display.py --only afbc_video,writeback_scale,compose_check`: 30 passed,
  none failed, 0 underruns, 4K AFBC at 1920x1080 and 1536x864 included.

## 2026-12-25: two videos at once hang rkvdec, on the released 7.3.10 too

- The M2 Plus, 7.3.11 of the next release, `video.py`'s suite `beside`, new today: HEVC looped while
  VP9 streams open, decode and close. The first run of the case hung: the VP9 player in
  `v4l2_m2m_cancel_job` from STREAMOFF, HEVC's in `v4l2_m2m_fop_poll`. No oops, no timeout logged,
  `rkvdec` runtime active, its interrupt count standing still.
- The released `7.3.10-1`, its own modules, entered by `kexec_once.py`: the same case in a loop hung
  in round 3, with the same stacks. So it is not new in 7.3.11.
- Kprobes on `rkvdec_device_run`, `vdpu381_irq_handler` and `rkvdec_watchdog_func`, `n` the jobs in
  the link ring: 430 runs, 429 interrupts, no watchdog. The end of it:

  | Time, s   | Event     | Stream | `n` |
  | --------- | --------- | ------ | --- |
  | 72.479205 | job run   | HEVC   | 0   |
  | 72.479362 | job run   | VP9    | 1   |
  | 72.480344 | interrupt | HEVC   | 1   |

- `systemctl reboot` could not end the hung players: the box was away from 13:13 to 13:19. By sysrq
  `s`, `u`, `b` from a shell opened before, it was back within a minute or two.

## 2026-12-25: the repair for two videos at once, written

- `build/tmp/qwen2-fix/out/`: `media-rkvdec-rk3528-link-queue`, `rk3562-0030`,
  `grow-row-buffers-a-stream-outgrows` and `test-failure`, the fourth form. The earlier ones asked
  again in `job_ready` or at the run; the last parks the job and starts it as the ring empties.
- Built with a sleep in the interrupt handler, to widen the race, over today's patch and over the
  repair: `build-v0-widen.log`, `build-v4-widen.log`.
- The HK1 on a local 7.3.11, before the repair: `hevc` 3840x2160 at 119.6 a second, the figure to
  keep.
- Two debug builds entered there by `kexec_once.py`, neither reached the network. The first, 20:33,
  left no log and took a power cycle. The second, 21:39, with `panic=10` and `rockchip_vdec` kept
  out, stopped with a NULL dereference at 0x580 1.21 s after its start, before any module, and came
  back by itself on the default. Its record is damaged, so the place is not known, nor the cause.
- None of the repair's tests has run. Next: the plain 7.3.11, with `rockchip-vdec.ko` alone swapped,
  as the repair, the sleep and the injected failures are all in that module.

## 2026-12-25: 7.3.11 with the cluster's scaling filters, the short run on the M2 Plus

- `rk35xx-next2` of `5423c4f9`. Against the build of `30833971`, `rockchipdrm.ko` alone differs, in
  `vop2_plane_atomic_update`. The regression's `system`, `display`, `screen`, `display-full` and
  `video` steps, entered by kexec; the loaded module's build ID checked.
- `display.py` whole: no failure that 7.3.10 did not have on 2026-12-20, but the rating's 4K modes,
  the test's fault, repaired since (`6af0af3a`). `video.py`: 351 cases, none worse than on 7.3.10;
  `conformance` and `fields` as then.
- `beside` with HEVC hangs the decoder, the entry above. This build hung in round 1 of the case,
  with the same end of the trace: 8 runs, 7 interrupts, no watchdog. The control, H.264 looped while
  VP9 closes, ran 20 rounds, and the pairs of H.264 and VP9 pass.
- `video.py --skip` does not reach the cases of `beside`: it is one unit to it.
- Not run: the VA suite.

## 2026-12-26: two videos at once, repaired and tested

- Two faults. A job of another stream started while the HEVC link ring ran, and the ring's interrupt
  cancelled the watchdog both share. And one interrupt ended one job, however many had ended.
- The repair: a job that cannot start is parked and starts as the ring empties; one lock over run,
  interrupt and watchdog; each job ends by the word the decoder writes back into its own table.
- Wrong turns, each found in a trace. The status used only where no word was there: a done job and a
  failed one behind one interrupt left the list stopped, 2.05 s. The status dropped after an error
  word: 2.01 s. Every table sets `WAIT_RESET`, so any error stops the list: each one now restarts
  it.
- A job that timed out or met a page fault leaves word 0, status 0x3123; a damaged slice writes an
  error word, 0x11a3 or 0x1123.
- The HK1 ran a build with the test's trace points and delays, the M2 Plus the module as shipped,
  both on a local 7.3.11 entered by `kexec_once.py`:

  | Test                                      | HK1                                  | M2 Plus                              |
  | ----------------------------------------- | ------------------------------------ | ------------------------------------ |
  | HEVC plays, VP9 opens and closes          | 20 rounds of 20, none wrong          | 60 of 60, none wrong                 |
  | HEVC beside HEVC, HEVC beside H.264       | not run                              | 5 of 5 each, none wrong              |
  | one damaged slice, 300 pictures           | 1 wrong, longest gap 3.9 ms          | 1 wrong, no time-out                 |
  | ten damaged slices, 300 pictures          | 170 wrong, to each GOP's end, no gap | the same 170, no time-out            |
  | 4K60 HEVC, pictures a second, 3 runs each | 118.2, before 117.0                  | 119.7, before 116.3                  |
  | `video.py`'s `decode`                     | not run                              | 112 pass, 9 refused, 6 out of memory |
  | `video.py`'s `corrupt`                    | HEVC, 100 decodes, no hang           | H.264, HEVC, VP9, 300, no hang       |

- The old patch on the HK1 hung within 2 rounds on 3 of 3 boots, and ran its watchdog 286 times over
  the ten damaged slices.
- A stalled job, by `fail_next_job` 3, still waits for the 2 s watchdog, then the rest plays on.
- The resets of the decoder itself stay unused: `docs/todo/rk35xx-mainline.md`.
