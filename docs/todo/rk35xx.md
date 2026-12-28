# Rockchip: what is left, every board

Issues are ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high,
medium, low.

## Issues

### Medium

- [ ] **Unsolved: the 3518 does not boot with the SH64G in** (on hold: the owner keeps hands off
      this one): every boot of the default hangs, cold or a plain `systemctl reboot`, because the
      card holds DAT0 low after CMD11 and only a power cut releases it. The card switches in a
      host's USB reader (92.5 MB/s), and the JC1S5 runs SDR104 in this slot. Everything a trace can
      read or vary in our switch is ruled out (appendix). Left are two analog questions: the level
      `vccio_sd` really reaches at the switch, and the card's VDD under it. An oscilloscope on
      `vccio_sd`'s output and the socket's VDD pin, triggered on CMD11, answers both.
- [ ] **A VOP IOMMU page fault leaves the display underrunning until a reboot**: on the 3518D, the
      released 6.1.172 (2026-12-23). A client's malformed AFBC buffer reaches it: an unshipped VA
      driver copied a linear picture into a surface laid out in AFBC, so pixels sat where the
      headers' offsets belong, and faulted in 1 run; guarded (`dd9a683b`) 0 in 12, its layout fixed
      0 in 30. Nothing shipped reaches it, so it ranks High, not Critical; any client still can.
      Cluster0, showing 4K AFBC YU08, read an iova outside every buffer on screen, in a page mapped
      once and since unmapped (0x0fdcbe80, then 0x18bb1680); the RK3528's cluster has no AFBC
      payload range check. The IOMMU then stays faulted, status 0x10b (paging enabled, page fault
      active, idle), and holds every VOP read: POST_BUF_EMPTY about 87,000 a second, nearly every
      line, whatever is on screen. The fault IRQ came once the first time, 7,060 times in 1.2 s the
      second, then stopped with the fault still active. At the CRTC's disable the stall and
      paging-disable requests time out (status 0x00010b), the detach fails (`iommu.c:1969`), and
      every later attach fails with -16 (EBUSY) until a reboot. Stuck, the IOMMU reads STATUS 0x10b
      with INT_RAWSTAT and INT_STATUS 0 and INT_MASK 0x3: the fault cleared unserved, as
      `rk_pagefault_done` (and mainline 7.3's `rk_iommu_irq`) sends PAGE_FAULT_DONE before
      INT_CLEAR. With INT_CLEAR first, the faults stay served and the display fed (one
      POST_BUF_EMPTY), but the VOP faults on without end, over a million in minutes, with no window
      on a bad address, and the stall still times out at the CRTC's disable: -16, a reboot
      (2026-12-23). The goal: the faulting window off and the master quiesced, and the VOP back with
      no modeset. The vendor tree gives the VOP no reset and no power domain, so `vop2_disable`'s
      AXI reset has never run here, and RK3528 sets no `dma_stop`. Built on `b5918a5`, ported onto
      the current trees, linux-image sha256 `14cda325` (2026-12-25, export `build/tmp/qwen2-vop`):
      the reorder; `drm-rockchip-vop2-rk3528-reset-after-an-iommu-fault` (on a fault, AFBC windows
      off, a frame, then the AXI reset inside the VO idle request; refuses without reset or domain);
      and a dtxpy `fix` giving the VOP `PD_VO` and its AXI and AHB resets. Next, after the release's
      push: on the 3518D by `--kernel=` and `--tree=`: PD_VO stays on through DPMS, a session
      restart, 10 min idle and suspend; the reproducer twice in one boot, each recovering with no
      -16; the storm's CPU cost. The idle request panics if the VOP doesn't drain in 10 ms: journal
      synced, pstore read, a panic stops the run.
- [ ] **The RK3528 Cluster refuses a downscale past its read rate, not past a fixed 8x**: on the M2
      Plus, 6.1.172 (VOP 498 MHz, DDR 786 MHz), 4K AFBC of a clip that compresses well underruns on
      Cluster0 (POST_BUF_EMPTY) past 2,799 source px/µs, 5.62 a VOP clock (2026-12-23, 12 s plays):
      at 4K60, 0 extra interrupts a second at 711x400 (2,799), 1 at 709x399 (2,806), 10 at 706x397
      (2,820); at 2256x1504, none at 485x273 (2,824), nor through 60 s at 489x275 (2,803) with the
      desktop animating. `drm-rockchip-vop2-rk3528-cluster-refuse-past-read-rate` refuses AFBC past
      5552 per 1000 VOP clocks (2,765 px/µs), the edge with the page animating, `@debug` only:
      720x405 taken and clean through 60 s animated, 718x404 and 711x400 refused at 4K60; 496x279
      taken, 494x278 refused at 2256x1504 (2026-12-23). A refused video goes linear on Esmart0,
      clean at 700x394 and 709x399; it ships once the switch keeps 60 a second (the next item). That
      limit is an easy picture's: `hevc-2160p60.mp4`. A held noise picture, `still4k.mp4`, underran
      at 4K60 on the released 6.1.172 from 960x540 (2,074 px/µs, 42 to 284 extra interrupts a
      second) and was clean to 1100x619 (1,809), about 3,630 per 1000 VOP clocks (2026-12-23). In
      AFBC, by the headers' block offsets, the noise picture is 99.5% of linear and a film 42%; the
      easy clip's share is not yet measured. Next: a moving clip at a film's 42%.
- [ ] **4K60 video the Cluster refuses keeps 60 a second through the switch to linear.** The refused
      play stalls about 4 s, then holds 60: on the M2 Plus, 6.1.172 with the read-rate patch at
      5552, Chromium and `labwc` `4ad862b0` at 4K60 (2026-12-23), a 3840x2160 HEVC 60 fps clip moved
      from 1920x1080 AFBC on Cluster0 to 700x394 decoded 46, 6, 0, 0, 0 frames a second, then 56 to
      61 as NV12 on Esmart0, 0 extra VOP interrupts; 709x399 the same, 30 then 60. Moved on to
      767x431, it stayed linear on Esmart0 at 60; moved straight from 1920x1080 to 767x431, it
      stayed AFBC on Cluster0 at 60. Next: what the 4 s stall waits on, Chromium's decoder restart
      or the VA driver's, from their logs over the switch. Earlier, on 6.1.172 with
      `drm-rockchip-vop2-rk3528-cluster-refuse-past-read-rate` kexec'd from the released 6.1.172
      (2026-12-23), a 3840x2160 HEVC 60 fps clip in Chromium decoded 44 to 46 fps once refused
      (702x395 and 700x394 at 4K60, 482x271 at 2256x1504), 7 with the page animating, 59 to 60 on
      the plane. The linear decode is not the cost: linear from the start, it decoded 58 to 60 at
      every size, composited or on a plane. An Esmart window takes linear NV12 3840x2160: Esmart2 at
      960x540 (4x) clean at 59 fps; the vendor VOP2 pre-scales a linear source wider than 1920 by
      skipping lines (`vop2_setup_scale`), where AFBC averages and reads every line. From 768x432
      (5x) no plane took it, and the kernel was not asked: `labwc`'s 0001 gives no plane to a buffer
      showing on less than an eighth of the output, by its shown size alone, until `4ad862b0`.
- [ ] **The RK3528's Esmart shows a linear downscale past its read rate without underruns**: on the
      M2 Plus, 6.1.172 (2026-12-27), linear NV12 3840x2160 on Esmart2 at 4K60, by writeback: every
      picture whole, 60 interrupts a second at 496x279, 1,800 to 2,800 from 491x276 to 484x271, and
      13,700 at 1900x1090, where the VOP pre-scales nothing vertically; 1920x1200 and every size at
      1080p60 clean. The limit, 2015 source pixels per 1000 VOP clocks, is in
      `drm-rockchip-vop2-rk3528-esmart-refuse-past-read-rate`, right at each of those sizes, and
      held (`@debug`): a refused window goes to the GPU. Next: `labwc`'s rate with a 4K60 video at
      1900x1090 and at 485x272, drawn by the GPU against the underrunning plane, and the switch's 4
      s stall (above).
- [ ] **YouTube 2160p in a window on a 4K screen underruns below the read rate**: on the M2 Plus,
      6.1.172, 3840x2160 AFBC on Cluster0 at 767x431 on 4K60 underruns (POST_BUF_EMPTY), clean full
      screen (2026-12-23). It reads 2,598 px/µs, below the 2,765 a lone clip played clean, so memory
      bandwidth runs short with the desktop on top. The same clip alone at 767x431, on the released
      6.1.172, decoded 59 to 63 a second with none dropped after the first second and no underrun
      (2026-12-23): the desktop's traffic is what differs. The clip on an animated page held 767x431
      60 s clean too: only the real page reproduces it. That window had the glow, the GPU drawing
      the whole 4K desktop beside it; Chromium 15 and `labwc` `4ad862b0` change that load, so it is
      measured again with today's packages first. A clip that hardly compresses fails sooner alone
      too: 4K60 clean at 3.62x, not at 3.84x, video and desktop near 4.5 to 5.0 GB/s. The vendor
      kernel widens no margin on this board (appendix). The AFBC clip held 60 s with its page
      animating underruns sooner than on a still page: 711x400 (2,799) 7 a second, 720x405 (2,765),
      729x410 and 738x415 clean (6.1.172 with the read-rate patch, 2026-12-23). The VOP's QoS
      already sits at its top priority before the kernel starts: `qos_vop` reads PRIORITY 0x303,
      MODE 0x3, BANDWIDTH 0xcc, SATURATION 0x40. No QoS setting widens it: the GPU's priority is
      already the lowest, 0x0, and the VOP's mode in bypass underran 30,860 a second at 711x400
      (`docs/rk35xx/worklog.md`). With today's packages on the released 6.1.172 (2026-12-23), the
      desktop AR24 on Esmart0 over the AFBC video on Cluster0, the window underran in 14 of 101 s:
      up to 223 extra VOP interrupts a second at 788x443, about 2,530 px/µs, and 261 at 721x406
      while the page settled, 35 POST_BUF_EMPTY lines; lima about 80% busy, Chromium 59%, `labwc`
      21%, the page at 10 frames a second. On 6.1.172 with the read-rate patch at 5552 (2026-12-23),
      every refusal came at 700x394 while the page settled, and the video returned to AFBC on
      Cluster0 at 767x431: underruns in 13 of 101 s and 6 of 76 s, against 37 of 111 and 33 of 89 on
      the released kernel, 20 to 23 s of them at 700x394. The page's glow is the load: with today's
      packages at 3840x2160 it underran in 2 to 9 of 17 s, 8 to 13 shown a second; its two blurred
      canvases taken out, none, 36.4 shown, Chromium's GPU jobs 4% busy against 52 to 61%; beside a
      2256x1504 desktop with the glow, none, 21.1 shown (2026-12-23). The glow's cost is cut in user
      space (`desktop.md`). The DMC held DDR at its top, 786 MHz, through every play: `trans_stat`
      4,931 s there, 0 transitions (`dmc_ondemand`, 2026-12-23), so the kernel has no margin left to
      give. Next: the glow's cost cut, then the same window.
- [ ] **The GPU draws at 800 MHz as fast as it once did**: on the M2 Plus, 6.1, the core on SCMI, a
      fragment-heavy 1080p draw reads 39.6–40.1 ms at 800 MHz on every warm boot and test tree tried
      on 2026-12-27; December's 28.9 fresh from boot (2026-12-15) has returned on none. Ruled out by
      measurement: voltage — the 851 mV bin and the plain 950 draw alike, 40.0 and 39.7; the PVTM
      bin, bin 8 both ways; temperature, 47–52 °C against December's cool 48; and a lower rate asked
      in the boot — a tree whose only ask was 498→800 through the OPP path, voltage first, still
      drew 39.6–39.8, so a lower rate within the boot is not what costs the speed. Ruled out
      earlier: the CRU's mux (`CLKSEL_CON(76)` 0xc1, `aclk_gpu` on the PVTPLL, fresh and after
      alike); `calibrate_opp`, which never runs for want of `pvtpll-avg-offset`; the 3518's
      700-and-800 table held 36.4 ms through 94 suspends, and the 3518D, sharing 900 mV at 700 and
      800, does not slow (36.2 fresh, 39.9 at 700, 36.1 back, 2026-12-16). Not known: whether 28.9
      is reachable at all. Next, 👤: one cold start, the plug out for a minute; before it, lima
      blacklisted in the menu entry for that one boot, so the first ask is watched as on 2026-12-27;
      then the 800-only tree by kexec, five draws. 28.9: firmware state that outlives a warm reboot.
      40: December's stack is the difference, and its tree is tried next.
- [ ] **A stream's black as black in Moonlight**: the RK3528's writeback converts to limited range
      only, so Sunshine `0004` labels the stream limited, and Moonlight's Vulkan renderer, showing
      every stream as full range, shows black grey. No `WB_CTRL` bit chooses the range: on the M2
      Plus (6.1.172, a probe ORing each in) bits 6 and 9 to 15 leave Y' 16 and 235, bits 16 to 18
      stop the capture. Left: the capture expanded on another engine (RGA) before the encoder.
- [ ] **The hardware cursor over a full-screen video leaves the picture whole.** On the M2 Plus, 6.1
      and next2, in Chromium on YouTube, the cursor over the picture smears its right side
      horizontally; at the top of the screen it does not. Writeback sees none of it on 6.1: a
      1280x720 NV12 video scaled to 1920x1080 under the cursor plane, at the centre, the top and
      either side, each capture as without the cursor. Nor over a full-screen AFBC picture
      (`display.py` `cursor_over_afbc`, the HK1, 6.1, 2026-12-15), opaque or transparent but for a
      band. 👤 Next: a photo of the screen with the cursor over a paused full-screen video, to tell
      the HDMI path from the screen.
- [ ] **A 4K display on the R69 and the 3518.** Every RK3528 `board.dts` sets
      `esmart_lb_mode = [02]`, a 4K line buffer for Esmart0; the factory's `[03]` corrupts the right
      third of a 4K frame. ✅ on the 3518D only. Check `3840x2160p60` full-screen with no fringe on
      the right, then that a 1080p display still comes up clean.
- [ ] **HDR on a real HDR screen**, the picture checked by eye.

### Low

- [ ] **Every RK35xx box comes back from a device-suspend test on 6.1**: `pm_test=devices`, three
      suspends, then the box answers. Seen failing once, on the M2 Plus (6.1.172-tvb-rk35xx-debug
      with the adopted `dw_wdt`, `pl330` and `lima` fixes, 2026-12-17, by `kexec_once.py`): SSH
      dropped at once and the box stayed unreachable past 12 min, the watchdog (89 s) and the trial
      guard both silent; the new `dw_wdt` holds its reset across suspend, so a hang there leaves no
      watchdog. The 3518D, the same RK3528 and the same SWT6621S on SDIO, passes the same three on
      the released 6.1.172 and on that debug build (2026-12-18: `rc=0`, same boot, 3 counted). The
      HK1 passes them too, on its released 6.1.172 (2026-12-18: `rc=0` each, same boot, 3 suspend
      entries), and the R69-1 on its default, 7.3.9 `next2` (2026-12-18, the same). Cause unknown.
      Next: the same test on each other RK35xx box; then 👤 the M2 Plus again on the released 6.1,
      on serial if attached, which only a person can power-cycle.
- [ ] **`display.py` on 6.1.172 passes on the RK3528**: the M2 Plus, 2026-12-18, connector off, 194
      passed and 15 failed. Untracked: AFBC on plane 124 rotated 90 or 270 puts the quadrants in the
      wrong places (cropped or not); `writeback-self-timed` refused (errno 22) with no screen;
      `writeback-no-modeset` refuses a capture leaving the CRTC (errno 22); `blend` shows (255,
      112, 0) for (200, 100, 0); the rating loses 4K50, 1080p50, 1080i60, 1080i50, 720p50, 576p50
      and 576i50 of the broadcast modes. Next: each on the HK1, to tell the board from the kernel.
- [ ] **6.1: every decoded picture of a 1080p60 video reaches the screen.** On the M2 Plus booted
      cold the decoder keeps 60 a second, but VP9 at 1080p shows fewer: in Chromium, 2026-12-11, an
      idle box 2 h up, 41.9 at 160 px and 46.1 in the MSE overlay; VP9, H.264 and HEVC at 4K60 and
      H.264 and HEVC at 1080p60 every picture; the DDR at 786 MHz. The short plays move from run to
      run; the 8 times shrink at 160 px holds on its own.
- [ ] 👤 The M2 Plus on next2: a 4K video scaled 2.58 times down in Chromium's watch page, whole on
      screen, with no stripes or garbage.
- [ ] **A kexec'd 6.12.69 cannot kexec**: from one, into 6.12.69 three times and into 7.3.10 once,
      the box lands on its menu default 6.1.172 about 20 s after the command (2026-12-20, the R69-1
      and the HK1) — too soon for the 1min 20s watchdog or the trial guard's 300 s. The same kernels
      entered from 6.1.172 boot and serve Bluetooth, five consecutive kexecs into 7.3.10 on the
      R69-1 all came up, and four warm reboots out of a kexec'd 6.12.69 each reached the default.
      Every `kexec -l` reported success, so either the jump or the new kernel's first seconds fail,
      and which is unknown: `/sys/fs/pstore` stayed empty and no serial is attached. The same tree
      also carries the kernel it replaced into the new one's `dmesg` — 250 s, 271 s, 360 s and 762 s
      for events the journal puts seconds into the boot, where 6.1 and 7.3.10 read their own uptime.
      These boxes have no RTC, so the journal is the weaker reading, but the two disagree by more
      than any skew. Next: a 6.12.69 without our patches; then 👤 on serial.
- [ ] **A cache flush of the eMMC never times out**: on the 3518D, 6.1.172 of the next release
      (2026-12-25), one `mmc1: cache flush error -110` 31 s into the regression's CPU step, 29 s
      after its `stress-ng --cpu 0` began; ext4 logged nothing, the box went on and `fio` passed.
      Once in 5 regression boots of that day. The M2 Plus logged the same once, `mmc2`, 6.1.172,
      2026-11-27. By mainline's code the core waits 30 s for a flush, so writes may have stood still
      that long: not measured. Next: `mmc` trace events and `fsync` in a loop under
      `stress-ng --cpu 0`, for the flush's length and what the card answers.
- [ ] **HDR goes out as BT.2020 every time**: once, on the 3518D, 6.1.172 of the next release
      (2026-12-25), `display.py`'s whole run sent PQ and HLG with the InfoFrame's extended
      colorimetry 0 in place of 6, at 8 and 10 bits; never in some 40 runs before on five boards,
      nor in 6 repeats of `--only hdmi` after it, 3 of them after a boot. `dw_hdmi-rockchip` falls
      back so where it holds no BT.2020 from the sink's EDID, and logs
      `colorimetry … is not supported in edid`. Next: that line and the EDID as the kernel holds it,
      kept by the check when it fails; then what in a whole run, each with its own forced EDIDs,
      leaves the old one in place.
- [ ] **Chromium's 4K film shows on the 3518D under Debian's labwc**: HEVC and VP9 at 4K were black
      on the M2 Plus and the H313 until `/etc/chromium.d/tvb-va-driver` asked for AFBC under our
      labwc alone (`350eda45`, 2026-12-25). The 3518D has the M2 Plus's chip and was not tried.
      Next, ten minutes: `build/tmp/desktop/lima/black-film/` copied to `/var/tmp/black-film` on the
      box, `./run.sh new` as root with a screen forced on; it captures six films twice, a black one
      some 4 KB, a right one 30.
- [ ] **lima's requested power reads 0 under load on Rockchip's 6.1**: on the 3518D, with lima's
      energy model, `power_allocator`'s trace shows the GPU's `req_power` 0 while a VP9 page plays
      at 800 MHz (2026-12-24), so a throttling budget would give the GPU only what the CPU leaves.
      Held on it, to land as one set: lima's energy model on 6.1, rk35xx's `power_allocator` default
      and `CONFIG_THERMAL_GOV_STEP_WISE=y` (`build/tmp/thermal-rk`), once a run past 110 °C shows
      both actors budgeted. Next: lima's devfreq busy time (`trans_stat`, `load`) under the same
      page.
- [ ] **next2's writeback captures each frame, so a stream reaches 60**: on the M2 Plus, 7.3.9 by
      kexec from 6.1.172, a Sunshine stream of the 2256x1504 test screen receives 21.97 a second,
      15.0 new pictures, at 98 % idle, encoding HEVC by VA; 6.12.69 streams 60. `display.py`'s
      `writeback_stream` (1920x1080 NV12): with the session stopped, one run failed all 40 commits,
      2.9 captures a second; the next none, 39.5 a second, none written by the frame after.
      Sunshine's first NV12 capture was refused once of two streams, falling back to RGB. The cap is
      the patch's: a job ends three frame starts after its commit (`VOP2_WB_JOB_VSYNCS`), two in
      flight (`VOP2_WB_JOB_MAX`), so at most 40 a second at 60 Hz, and each job's stop stops the
      engine under the one after. Vendor 6.1 ends a job at its second frame start
      (`fs_vsync_cnt == 2`). In one 7.3.9 boot with no session, `writeback_stream` failed 4 of 4
      runs alike (40 failed, 40 without a flip, 2.9 a second); the nonblocking commits mostly
      returned 0, one `EBUSY`. `vop2_wb_commit` takes slots in turn (`wb_job_index`), not the free
      one, so it can overwrite a job still counting: that job's completion is lost and later ones
      signal one off. Next: a job takes a free slot, and the hardware says which frame start latched
      it, so one ends each frame. Ranked Low while no box ships 7.3.
- [ ] **`display.py` passes with a real screen attached**, HDR or not.
- [ ] **Check the `ttyFIQ0` login on a serial header.** Every Rockchip board's console is `ttyFIQ0`,
      seen in `/proc/consoles` with its getty running, but never tried on a cable.

## Features

- [ ] **Every window of the RK3528's display as a plane on 6.1**: with the line buffers split `02`,
      Esmart0, 1 and 2 have one and Esmart3 has none, yet 6.1.172 offers `Cluster0`, `Esmart0`,
      `Esmart2` and `Esmart3`, no `Esmart1` (the 3518D and the HK1, 2026-12-27). HDMI so has a
      desktop, a video and a cursor plane, and could have an overlay more. Next: why 6.1's driver
      leaves Esmart1 out, then the plane shown on a test kernel; next2 registers it.
- [ ] **`rk35xx-next` on Rockchip's newest 6.12**: `armbian/linux-rockchip`'s `rk-6.12-rkr1.1`
      carries 389 commits by Rockchip, to 2026-09-29, missing from `rockchip-linux/kernel`'s
      `develop-6.12` (June), which `rk35xx-next` follows: VOP2 writeback, dw-hdmi, DMC devfreq, MPP
      and RGA fixes, and the RK3528's PWM clock source. Where Rockchip publishes them is the owner's
      call (`docs/sources.md`).
- [ ] **The GPU on stock's SCMI clock, soaked on the R69-1**: the vendor 6.1 defaults put every
      board's core on SCMI, 800 MHz, soaked where a board's `board.md` says so; and `gpu-bus`
      scaling `vdd_logic` with it, once `rockchip_bus.c` asks for its `bus` regulator, not `pvtm`.
- [ ] **Vendor 6.1's RSA engine goes untested: the kernel has no `CRYPTO_USER`**: `box.py`'s RSA
      check routes RSA between the engine and the CPU by `NETLINK_CRYPTO`, which 6.1's config leaves
      out, so it reports `not run` (HK1, 6.1.172-12, 2026-12-25). Next: `CONFIG_CRYPTO_USER=m` in
      the vendor config, after the release's push, then the check on the HK1.
- [ ] **`linux-vendor-rockchip/mmc-dw-mmc-rockchip-per-host-inherit.patch`, in a series or gone**:
      no kernel's series has named it since series exist (2026-12-16); it came in with the August
      collection under `patches/`. `patch-sweep ours` lists it unused (2026-12-18). Next: read what
      it does, and whether 6.1 and 6.12 need it.
- [ ] **The front panel's USB icon on the vendor kernels**: 6.1 and 6.12 build no
      `CONFIG_USB_LEDS_TRIGGER_USBPORT`, so `tvb-base`'s icon script leaves a panel's `usb` icon
      dark; next2 builds it as a module.
- [ ] **AIC8800 Bluetooth address as on sunxi**: the chip's eFuse first, then the Wi-Fi's own
      address plus one, wherever that came from. Today a tree address beats the eFuse, and the
      fallback is derived from the SoC serial.
- [ ] **DDC/CI on `rk35xx-next`**, on one RK3528 box for them all.
- [ ] **`display.py`'s AFBC check holds a 1080p picture, to the plane's largest shrink**: it holds a
      4K one down to a quarter of the screen's width, where Chromium's 160 px asks 8 times.

## Findings

- **A 4K scanout buffer takes 46 ms to allocate and 28 ms to free on the 3518D**, 37 and 24 on the
  M2 Plus; a 1080p one 12 and 8. Timed by `DRM_IOCTL_MODE_CREATE_DUMB` and `DESTROY_DUMB` on
  `rockchip-drm`, eight each, idle, 6.1.172, 2026-12-28. Why is not known; next, `perf` on that
  loop. Until then a client allocates its buffers once and keeps them.
- **The 3518D's GPU cannot fill a 4K screen at 60 Hz**: only to clear and write out a 3840x2160
  linear `ARGB8888` picture takes the Mali-450 19.5 ms of a refresh's 16.7, at 800 MHz, DDR at 666
  (6.1.172, 2026-12-28, a client's own timing, not repeated by us). So a 4K60 picture has to stay on
  its planes.
- **A damaged MPEG-2 stream through VA leaves the kernel quiet on 6.1**: `va.damage.mpeg2` fails on
  `rk_vcodec: mpp_process_task_default:589: alloc_task failed.` on the 3518D's released 6.1.172 and
  on the M2 Plus's 6.1 and 6.12 debug builds (2026-12-17), where the M2 Plus passed it on
  2026-12-10. Both boxes run a `0+local` `tvb-va-driver`. On the 3518D 10 of 12 runs failed on
  2026-12-24, by the same line, with two builds of the driver: all 6 with `622028fc`'s, 4 of 6 with
  the one before. No task is left over: one session open after 472,098 tasks. Next: the released
  driver on the same case, and which of its 20 damages the kernel refuses.
- **The 3518D's display does not underrun under a 4K60 video.** Seen once, 2026-12-17, on 6.1.172:
  Chromium's H.264 4K60 through MSE, full screen at 2256x1504 (test EDID), 10 underrun messages,
  59.9 on screen; not in 89 other 4K60 plays on it that night.
- **The film plane in the mixed mode is black.** Only a client filling Rockchip's own `HDR_EXT_DATA`
  blob reaches it, as Android's composer does; nothing on TVBian does, only `display.py`. An HDR
  film at zpos 0 under SDR planes (`HDR_BYPASS`): the SDR planes map exactly, but the film comes out
  black with `POST_BUF_EMPTY`, with Rockchip's own blob too. The register image is at fault, not the
  screen. The VOP then underruns until a reboot.
- **The encoder recovers from a job it cannot finish, without a reboot.** Only a test kernel timing
  every frame out reaches it now: the job timeout gives a real frame its time. With its bus
  interface reset too it recovers from each reset its safe clear failed; but frames cut short by the
  job timeout dozens of times in a row hang the SoC, on 6.1 and 6.12. See the appendix.
- **The 6.1 line-buffer refusal logs nothing**: on the 3518D, 6.1.172 with
  `drm-rockchip-vop2-refuse-a-layer-past-its-line-buffer`, a refused layer returned errno 22 but no
  "wider than its line buffer" line came with `drm.debug=0x4` (2026-12-23), though the config routes
  DRM debug outside dynamic debug. Next: `cat /sys/module/drm/parameters/debug` and the refusing
  commit with the plane check's other debug lines in `dmesg`.
- **Unbinding the RK3528's crypto engine during its own self-test faults on 6.12**: on the HK1,
  6.12.69 with the unregister fix (2026-12-24), an unbind 0.75 s after a rebind, while `rsa-rk`'s
  self-test still ran, warned at `crypto/algapi.c:467` and faulted in `rk_pka_expt_mod`: the remove
  takes the engine from under a user of its algorithm. An unbind after the self-tests settle is
  clean. Next: the same unbind on 6.1 right after its bind, and whether any `rsa-rk` user does the
  same.
- **A GPU rate chosen while the RK3528's GPU sleeps is lost at its power-up**: on 6.1 and 6.12,
  `performance` and `userspace` 800 chosen while the GPU is runtime-suspended render at 700 MHz
  (R69-1, 2026-12-19 regression); chosen under load, 700 and 800 apply, read from the firmware's
  `scmi_clk_gpu` (2026-12-24). The GPU reaches 800 MHz. lima's runtime resume calls
  `devfreq_resume_device`, which restores the rate saved at suspend, the reading from the source,
  not yet probed. Next: the rate devfreq sets at a resume after a choice made while suspended.
- **The vendor IR driver's power-key wake codes fit the PWM**: `rockchip_pwm_remotectl` writes each
  table's `KEY_POWER` to the PWM's capture registers, 10 of them, 16 on PWM v4, and checks the limit
  only after a write. The HK1's tree holds 12 across 11 tables. Probe: the RK3528 PWM's version, as
  the driver reads it; on v4 all 12 fit.
- **H.264 4:2:2 MBAFF decodes right on the RK3528**: luma exact, chroma wrong, U 17 and V 9 dB, on
  both drivers. next2 refuses it, and FFmpeg's `h264_rkmpp` on vendor 6.1 (`0079`).
- **VDPU2 refuses an H.263 picture past its size, in the kernel.** No client sends one: MPP and our
  FFmpeg stop H.263 at 16CIF, inside the engine's size, so its H.263 limit is unmeasured. See the
  appendix.
- **MPP and FFmpeg leave VDPU2's size to the kernel**: MPP's MPEG-2 parser, which takes MPEG-1 too,
  its MPEG-4 parser and FFmpeg's `0031` refuse past 1920x1088, though the engine decodes 1360x1536
  and 1024x2032 and the kernel refuses past its size. Then `video.py`'s decode suite reaches the
  kernel's refusal.
- **VDPU2 and rkvdec in their power domains**, `PD_VPU` and `PD_RKVDEC`, as the encoder is: their
  CRU reset is unfenced too, though no soft reset has failed on them yet. `PD_RKVDEC` is an
  idle-only domain, as `PD_RKVENC`; `PD_VPU` also holds the eMMC, SD, Ethernet and UARTs, whose bus
  an idle request would stall.
- **Composite writeback captures the picture on the vendor kernels.** The RK3528's engine writes
  nothing of VP1 there, at a field's height or a frame's, so they refuse it; next2 captures it. See
  the appendix.
- **No `_regulator_put` WARNING when the USB2 PHY is unbound**: its removal puts the OTG port's VBUS
  still enabled, on 6.1 with the probe's fix too. Its power must stay on where a board is fed
  through that socket. Switching it off first needs every board's wiring checked.
- **AFBC through a size change.** Only Cluster0 takes AFBC; check whether it refuses an AFBC frame
  mid-play when the stream changes size.
- **4:1:1 and 4:4:0 JPEGs decode in hardware through our FFmpeg.** MPP decodes them; neither DRM nor
  FFmpeg has a semi-planar format to hand them out in, so `mjpeg_rkmpp` refuses them.
- **Name the DDR parameters a vendor tunes.** The H96 Max 3518's factory DDR init is rkbin's
  `rk3528_ddr_1056MHz_4BIT_PCB_v1.11.bin` with three bytes changed in its parameter table. Read
  which fields they are with `ddrbin_tool`, and whether rkbin's blob with them set equals a factory
  loader, so an imported board's DRAM need not wait for its dump.
- **Optional: every codec the hardware decodes or encodes reaches our FFmpeg**, AVS, AVS+ and AVS2
  included where the chip has them. For completeness more than use.
- **8K in real time on the DDR3 boxes**: decode and display together at 8K, fps and dropped frames,
  against an LPDDR3 box. The 8K line today is the engine alone; bandwidth is what DDR3 lacks.
- **power_allocator leaves a late cooling device uncooled, silently**: on a kernel whose zones run
  it (next2, by default), a cooling device without an energy model is refused only if it is bound
  when the governor binds (`gov_power_allocator.c:595-606`, 6.18.70); one bound after is skipped by
  every step (`:430`, `:554`, `:677`), no line logged. Lima was such a device until
  `drm-lima-devfreq-cooling-energy-model`. No box seen hurt. Next: on each next2 board, every
  `cooling_device*` its zone binds against `/sys/kernel/debug/energy_model/`.
- The M2 Plus's display stayed black, 6.1.172 (2026-12-27), after a test client crashed and greetd
  restarted: every CRTC enable logged `vp0 failed to attach dma mapping, -16`, commits reported
  success, a warm reboot cleared it. Seen once on the 3518D too (2026-12-23), after a fault of the
  VOP's IOMMU was left unserved; what came first here was not caught.
- Mainline 7.3.10's `vop2_scale_factor()` computes 8207 at exactly 8x down as the vendor's does, by
  reading; whether the RK3528 on 7.3 shows one line repeated there is not yet seen.
- **An oops in the DMA teardown during a reboot on the M2 Plus**: Xwayland at 884.5 s and labwc at
  885.1 s, the same fault — a paging request at `0003201faa1e03e9`, `dma_release_from_dev_coherent`
  from `dma_free_attrs` — during the reboot sequence, on the local build 6.1.172-0+local
  (2026-12-27; pstore `dmesg-ramoops-0/1`). In that boot lima had been unbound and bound by hand —
  as a user never does — and sat on minor 2, two DRM devices preceding it; a desktop session was up.
  The box rebooted fine. Seen once, in teardown.

## Appendix: the encoder after a job it cannot finish

- `mpi_enc_test` from the build's MPP on the HK1, vendor 6.1.172-9, 2-frame jobs, each followed by a
  1080p one. Past about 73 Mpx the job ran into the kernel's 500 ms job timeout, the frame taking
  longer (8192x8192 478 ms, 15360x8640 946 ms at 297 MHz), and the encoder was reset mid-frame.
  `video-rockchip-mpp-rkvenc2-job-timeout-past-the-frame` gives a job its frame's time: every size
  to 16384x16384 encodes.
- The RK3528's trees put the encoder in no power domain, so `mpp_pmu_idle_request` returned -22 and
  the CRU reset ran unfenced: the first left the encoder dead, the second hung the SoC until its
  watchdog reset it. In `PD_RKVENC` (the base's `fix` lines) the CRU reset revives the encoder after
  a reset mid-frame 4 times of 6, with 1080p encoding after it.
- Once the safe clear had timed out (-110), the fenced CRU reset did not revive it.
  `video-rockchip-mpp-rkvenc2-niu-reset` pulses the encoder's BIU resets as `niu_a` and `niu_h`,
  named in every tree by the base's `fix` lines: each such reset then revives it.
- Left: a test kernel timing every frame past 8192x8192 out at 50 ms, a reset mid-frame each time,
  hangs the SoC after 38 to 60 resets, the last one logged complete; always taking the CRU reset
  does not change it.

## Appendix: 6.1's writeback at 4K

- `screen.py` on the 3518, 6.1.172: the 4K screen fails in each run, frames 0.7% to 75% alike to
  llvmpipe's, or one equal to the frame before.
- The RK3528 shares the RK3568's writeback data: `max_output` 1920x1080, which checks connector
  modes alone; a capture of any size the scalers allow is accepted.
- A four-colour 3840x2160p30 screen on plane 59, `ARGB8888` captures, each quadrant read back:
  1920x1080, 2560x1080 to 3712x1080 and 1920x2160 right every time (20 of 20, 5 for 1920x2160);
  3776x1080 19 of 20, 3840x1080 13 of 20; 3520x2160 12 of 20; 3840x2160 never, all black. Not width
  alone nor pixels alone: 3840x1080, unscaled across, fails where 1920x2160 of the same pixels
  passes.
- `display.py --only writeback_ladder`, 2026-12-10, 3518D and HK1: at 4K60, 4K30 and 4K24 the 32-bit
  `AR24` and 24-bit captures come back part black; `RG16` and `NV12` are right at all three. The
  bytes a line takes, not the size.
- The HK1, 6.1.172, 2026-12-14, each size five times at 3840x2160: `RG16` and `NV12` right at every
  width 1920 to 3840 and height 1080 or 2160, at 30 and 60 Hz. `AR24` right to 3456x2160 at 30 Hz,
  then 2 of 5 to 1 of 5; at 60 Hz 4 of 5 already at 3072x2160, 1 of 5 at 3840x2160; 3840x1080 3 of 5
  at 30 Hz. No size limit: a share of large captures fails, more at 60 Hz, as bandwidth runs out
  (the HK1's DDR held at 786 MHz).
- `WB_UV_FIFO_FULL` and `WB_YRGB_FIFO_FULL` fire meanwhile ("irq err", 24 in the run, rate-limited);
  the vendor driver logged them and completed the job with 0.
- `drm-rockchip-vop2-writeback-overflow-fails`, 2026-12-14, the HK1, `AR24` at 2560 to 3840 wide,
  1080 and 2160 high, 30 and 60 Hz: 6.12.69 none of 100 wrong, the large ones refused; 6.1.172 one
  of 140 wrong, 3712x2160 at 30 Hz.
- 2026-12-17, the HK1, 6.1.172 at 3840x2160p30: 1000 `AR24` captures at 3712x2160, 891 refused (FIFO
  full, 523 such lines logged), 109 right, none wrong or unwritten. The one wrong capture of 140 did
  not recur, where its rate predicts seven; the item is closed.
- The M2 Plus, 6.1.172, 2026-12-18, `display.py` with the connector off: `RG24`, `RG16` and `NV12`
  right at 3840x2160 at 4K60, 4K30 and 4K24; `AR24` refused at full size, right at 1920x1080.

## Appendix: composite writeback on 6.1

- The 3518, 6.1.172, `display.py composite`: PAL 720x288 black, NTSC 720x240 a constant
  `(0, 77, 0)`. next2 7.3.8 on the same box keeps the colour bars in both, at a field's height.
- Not the field: the source taken as a field's height for an interlaced mode, so a field-high
  capture enables no vertical scaler, as next2 sizes it. Still black, and HDMI's writeback after it
  came back black in every format, where stock 6.1 keeps it. Reverted.
- 6.12.69 refuses an RGB capture of composite outright: `YUV2RGB is not supported by writeback`,
  BT.656 being a YCbCr output.
- An NV12 capture on 6.1, no conversion asked: unwritten too, every bar `(0, 77, 0)`. The engine
  writes nothing on VP1 there in any format. Not a `LUT_PORT_SEL` clobber of the writeback's port:
  vendor writes its fields masked.
- Read back during an NV12 capture (vendor by debugfs, next2 by `/dev/mem` at the writeback's
  registers, the VOP active): `LUT_PORT_SEL` `0x08000100` on both, the writeback on VP1. Vendor sets
  `WB_CTRL` bit 8 (the 1/2 vertical scaler, `0x70680108`) and a horizontal factor `0x0fff` with that
  scaler off; next2 neither (`0x70680008`, factor 0).
- Vendor built to program as next2 does (the field's height as the source, the factor 0 unscaled):
  its composite capture faulted on the IOMMU and oopsed in `rk_pagefault_done`, a panic; the box
  came back on 6.1. The engine writes past a field-high buffer under vendor's other settings.
  Reverted.
- Stock 6.1 asked a frame's height (720x576, 720x480), so no vertical scaling: unwritten too. Vendor
  writes nothing of VP1 at a field's height or a frame's, RGB or NV12.

## Appendix: VDPU2's H.263 limit

- The engine decodes H.263 in its own mode, 2, on both kernels: MPP's `hal_h263d_vdpu2.c` and
  `media-hantro-vdpu2-mpeg4.patch` set it, with the size in register 120 as MPEG-4's.
- MPP 1.1.0's parser takes the five standard source formats alone, 16CIF the largest (88x72
  macroblocks), and refuses `PLUSPTYPE`.
- next2 with the area limit and the 1920 width box lifted for MPEG-4's format, on the HK1,
  2026-12-15: FFmpeg's `h263p` writes slice-structured mode and the rounding bit on every stream,
  and `0019` refuses both, so no H.263+ picture reached the engine, at 352x288 or 1920x1088.
- Measuring it needs an FFmpeg built without `0019`'s refusal of those two, decoding H.263+ at
  1920x1088, 1936x1072 and 1920x1104.

## Appendix: the SH64G card's failed 1.8 V switch on the 3518

On the 3518 over serial, 2026-12-20, next2 7.3.10 booted cold (power strip) through the generic
U-Boot on dtx's translation of the stock tree, which equals `next2/board.dtb` but for `model`,
`compatible` and `rc-map-name`. Each row is one cold boot, the tree edited at U-Boot's prompt. An
added property needs `fdt resize` first: dtx's tree has no slack, and `fdt set` without it fails
with `FDT_ERR_NOSPACE`.

| Edit                                                       | The SD card                         |
| ---------------------------------------------------------- | ----------------------------------- |
| none                                                       | ❌ CMD0 timeouts, no root           |
| `sd-uhs-*` removed                                         | ✅ high speed, 50 MHz, `login:`     |
| `sd-uhs-sdr12` alone kept                                  | ❌                                  |
| `vqmmc-supply` removed                                     | ❌                                  |
| GPIO4's `power-domains` (venc) removed                     | ❌                                  |
| `vccio-sd` `regulator-settling-time-us = <100000>`, traced | ❌ 103 ms at 1.8 V before the check |
| none, released 6.1.172 on the 3518's own 6.1 tree          | ❌ the same CMD0 timeouts           |

- MMC debug: ACMD41 returns `c1ff8000` (S18A), CMD11 returns `00000320`, the clock stops, restarts
  11 ms later, and `card_busy` fails at once.
- `trace_event=regulator:*,gpio:gpio_value tp_printk`: `vccio_sd`'s GPIO4 pin 14 goes low at the
  switch and high again after the failure; the power cycle that follows never disables `vcc_sd` (pin
  1); the later ones hold it off 4 ms, too short to reset a card the 3.3 V pull-ups feed.
- Equal in the vendor 6.1 and mainline 7.3.6 sources: dw_mmc's `dw_mci_switch_voltage` and CMD11
  path, the core's `mmc_set_uhs_voltage`, the RK3528 pull, drive and Schmitt maths, and the trees'
  regulators and SD pin configs. Neither tree has an IO-voltage domain.
- Other cards pass the switch on this slot from a cold boot: the JC1S5 at SDR104, 148.5 MHz, 1.80 V
  (2026-12-23); and earlier from a kexec out of 6.1 (the regression runs) and a reboot from vendor
  6.12 (2026-11-16).

On the 3518, 2026-12-20 to 12-24, cold boots (power strip) of rk35xx-next2; from the DAT0 wait on,
7.3.11 `@debug` builds with SDCLK kept free of low-power gating, each card init traced:

| Tried                                                    | The SH64G              |
| -------------------------------------------------------- | ---------------------- |
| `vcc_sd` (GPIO4 PA1) cycles of 10 ms to 1 s, then HS     | ❌ no answer           |
| the pins parked low, `vcc_sd` off 100 ms                 | ❌ latched             |
| `vcc_sd` off ~120 s, the pins pulled up, PA1's pad high  | ❌ latched             |
| `vcc_sd` off ~200 s, the pins parked low                 | ❌ latched             |
| an SoC reset                                             | ❌ latched             |
| SDCLK free of low-power gating through the switch        | ❌                     |
| DAT0 waited for 1, 5, 20 and 100 ms                      | ❌ busy at every check |
| the clock gated 12.76, 51.0 and 200.45 ms                | ❌                     |
| CMD11's end to the clock stop 0.12, 1.38 and 5.26 ms     | ❌                     |
| CMD11 at 187.5 kHz, the controller's floor, stop 0.14 ms | ❌                     |
| the clock restarted at 187.5 kHz                         | ❌                     |

- Read in every run: CMD11 answered in 277 µs at 400 kHz, DAT busy at once; vqmmc at 1.8 V 126 µs
  after the clock stops; the regulator declares no settling time; the Wi-Fi's SDIO, switched the
  same way, comes up SDR104 each boot.
- The SD bank's `VCCIO2_POC` voltage-detect bit reads `0x120` (set) throughout; the eMMC's and the
  Wi-Fi's 1.8 V banks read it clear, and the JC1S5's SDR104 needs the pads at 1.8 V, so the bit is
  not live.
- The socket's VDD is most likely not switched: Radxa's E20C, an RK3528A sibling, feeds it from 3.3
  V through 0 Ω (`3V3_SD`), as mainline's `rk3528-radxa-e20c.dts` says; PA1 is the SoC's
  `SDMMC0_PWREN`. The core's power cycle after a failed switch then cuts nothing.
- The vendor's 6.1 `mmc_sd_get_cid` is mainline's: ten power-cycled retries, then the switch
  skipped. Android 14 hangs on the card too.
- `error -95` in some runs is the same latch: CMD0 times out, then CMD55 is answered without
  `R1_APP_CMD`, which `mmc_app_cmd` returns as `-EOPNOTSUPP`. The SD is `mmc1` or `mmc2` by probe
  order.

## Appendix: the VOP's memory bandwidth on vendor 6.1

Read in Rockchip's `develop-6.1` at `77168c8d` and the M2 Plus's factory tree, 2026-12-23.

| What                       | On the M2 Plus                                         | Where                                       |
| -------------------------- | ------------------------------------------------------ | ------------------------------------------- |
| DDR raised for the VOP     | never: only with `auto-freq-en`, which the tree sets 0 | `rockchip_dmc_common.c:112`, `:121`, `:151` |
| A VOP bandwidth table      | none: no `vop-bw-dmc-freq` in the tree                 | `factory_board.dts:404`                     |
| Memory scheduler latency   | never set: the RK3528's dmc init has no hook           | `rockchip_dmc.c:1800`                       |
| VOP aclk                   | fixed at 498 MHz: no `rockchip,aclk-*-mode-rates`      | `rockchip_drm_vop2.c:19490`                 |
| VOP QoS (`qos@ff270500`)   | present, referenced by nothing                         | `factory_board.dts:888`                     |
| QoS the vop2 driver writes | only the RK3572's MMU                                  | `rockchip_vop2_reg.c:6449`                  |
| Top DDR rate               | 786 MHz, pinned; load-based scaling hung the box       | `docs/h96max-m2-plus/board.md`              |
