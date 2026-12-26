# Regression

The bring-up's validation, `system.md` to `input.md`, run again on what a change can break: a
kernel, a patch, a tree, a package. Every board the change reaches, on both kernels, before the
change is reviewed. It is the full pass of `finish.md` minus what no change touches, and the same
tools: a line that differs from the board's last run is a finding.

## Do

1. **Before a tree boots**, for a translated board, `conversion.md`'s checks: `semdiff.py` against
   the last proven tree, `upstream.py --prove`, `dt-validate` against the patched bindings,
   `devices.py`. A board's tree is rebuilt from its patch, `build-dtb.sh`, the patch reproducing it.
2. **Run the suite on the boxes, which run it alone**:
   `tools/validate/regression.py run [--profile short|default|extended] BOARD=USER@HOST ...` deploys
   the suite, waits, collects the results and reports.

   - `--power-switch CMD` names the command that switches the box's outlet, `{state}` standing for
     on or off. After the on-box run, the host enters each tested kernel by kexec and holds the box
     asleep, then off. A kernel that answers before the hold ends fails. The host then power-cycles
     the box back.
   - `--disable STEP` skips a step.

   It refuses a box at once if the run could not finish there: a command a step needs is missing (it
   prints the `apt install` line), the `iperf3` server is out of reach, `/var/lib` has under 2 GB
   free, or `/usr/lib/tvb/board-id` names another board. The report fails any result recorded on a
   different board from the one it is filed under.

   A run goes like this:

   - Deploy installs the family's kernels, the tools and the board's package, all built fresh from
     this tree. A box that fails to install is not run.
   - The host checks what needs the repo: that the box runs the repo's tree, and that its upstream
     view proves.
   - It copies the suite to the box and starts it; a systemd unit runs `onbox.py` at every boot.
   - The box enters each kernel the profile names, the family's and its `-next`, by kexec, its boot
     menu untouched: a reset, a panic or a reboot step brings the default back, from which the
     kernel is entered again, and a guard reboots a kernel that brings no network up (`boot.md`).
   - On each kernel it runs every check unattended, whatever the change touched: the `box.py`
     phases, a soak, `display.py`, `screen.py`, `video.py`'s decode suite, the VA driver's suite
     through FFmpeg and GStreamer, dEQP against Mesa CI's lists, a panic, an unpinged watchdog and
     warm reboots.

   `short` samples the checks and leaves out the VA driver's suite, `default` runs them all, and
   `extended` soaks longer. The decode suite's clips come from the host's FFmpeg. `video.py`'s
   conformance streams, pinned from FFmpeg's FATE suite, add what its encoders never produce: VC-1,
   slices, odd widths. Each must decode exactly, the same twice, in a `conformance` step of its own
   that `short` skips. `extended` adds a `corrupt` step: each codec's clip damaged 25 ways, none of
   which may hang, crash or log a fault, the clean clip decoding as before after them.

   | Scope       | `short`               | `default`              | `extended`               |
   | ----------- | --------------------- | ---------------------- | ------------------------ |
   | Soak        | 30 s                  | 2 min                  | 30 min                   |
   | s2idle      | 10 s                  | 20 s                   | 120 s, past the watchdog |
   | Reboots     | 1                     | 2                      | 5                        |
   | Screens     | SDR, HDR10, no ladder | every sink, the ladder | every sink, the ladder   |
   | Video sizes | 4K                    | the whole ladder       | the whole ladder         |
   | dEQP        | 1/2000                | 1/500                  | 1/500                    |
   | Damaged     | none                  | none                   | every codec              |

   `--kernels own|next|next2|both|all` picks the kernels apart from the profile: `next2` the
   mainline series beside the vendor kernels, `all` the three; `both`, own and next, unless named.

   `--released` tests a box as its owner has it: what it lacks comes from its own apt, nothing is
   built on the host, and the checks against this tree are left out.

   - **`short`, 9 minutes a kernel as measured, every board the change reaches.**
   - **`default`, 22 minutes a kernel as measured, every change, one box per hardware block**:
     boards that share a SoC, its kernel and the engine's tree nodes (the 3518, 3518D, R69-1 and M2
     Plus) need it on one; the rest get `short`. A board whose tree changed gets `default` itself.
   - **`extended`, about 100 minutes a kernel estimated, a release or a kernel series.**

   The boxes need no session: a driver reload, a reboot or a hang ends nothing. `collect` fetches
   each box's results whenever it answers; the box restores its default and stops when done.

3. **Report**: `regression.py report build/validate/regression/<date>` writes `report.md` there, for
   the pull request, to be read by a person or an agent alike. For each board and kernel it gives:

   - one opening line: failures, untested, checks, minutes and clock span;
   - the box: board, kernel, tree, idle temperature;
   - each step's result, checks, minutes and clock times;
   - every ❌, and the ❓ grouped by reason;
   - `probe.py`'s options, on and off;
   - each measure (heat, CPU clock under load, DDR rate, storage, Wi-Fi, GPU) beside the board's
     last run and its own kernel's, marked WORSE when it is more than 10% worse;
   - what moved since the board's last run.

   Losing devices fails too: any device class (network, Bluetooth, input, sound, LEDs, thermal,
   cooling, devfreq, DRM connectors, rfkill, RTC, watchdog, hwmon) where a kernel has fewer than the
   board's own oldest kernel, with the names it lacks. A step that breaks a box, hanging it or
   worse, is skipped on that box by a `step:<name>` line in `tools/validate/known.conf` with its
   reason, and shows as ❓ in every report until the fix lands. No failure stops the run: every step
   runs, and each ❌ is judged in the report against its todo. Attach the report to the PR.

4. **Record** each kernel's lines in the board's Test report and a worklog entry: the lines that
   moved, and why.
5. **Hand the human** the lines below that the change reaches, each with what to look for.

## What needs hands

The unattended pass proves a device answers; these need a person, a screen or a plug.

| Item                 | What the human confirms                                        | Phase        |
| -------------------- | -------------------------------------------------------------- | ------------ |
| The IR remote        | every key as labelled, the canonical layout, in `evtest`       | `input.md`   |
| The BLE remote       | pairs; every key canonical in `evtest`; survives a power cycle | `network.md` |
| Bluetooth            | a scan finds devices; a keyboard pairs and types               | `network.md` |
| Wi-Fi                | joins the owner's network, its password given                  | `network.md` |
| Sleep and wake       | the remote and the power key wake it; the pass wakes by RTC    | `power.md`   |
| Power off and on     | off from the power key; on from the remote's                   | `power.md`   |
| Reboots by hand      | a cold boot and a soft reboot each come back, not dark         | `system.md`  |
| HDMI on a screen     | modes, EDID, CEC; plugged in after a headless boot             | `display.md` |
| HDMI sound           | audible at both rates; multichannel                            | `display.md` |
| The GPU on a screen  | glmark2 at the screen's own mode                               | `display.md` |
| A player on a screen | 4K60 H.264, HEVC and HEVC 10-bit, smooth, with sound           | `video.md`   |
| HDR on an HDR TV     | the TV switches to HDR for a 10-bit HDR film                   | `video.md`   |
| The AV jack          | composite picture and analog sound                             | `display.md` |
| S/PDIF               | sound on a receiver                                            | `display.md` |
| A monitor's DDC/CI   | its brightness read and set                                    | `display.md` |
| Ethernet             | links at 10, 100 and 1000 Mb/s where fitted; out and back      | `network.md` |
| USB 3                | a fast stick at SuperSpeed, its read rate                      | `storage.md` |
| USB 2                | the same stick at high speed; a keyboard at low speed          | `storage.md` |
| The OTG port         | a keyboard works on it as a host                               | `storage.md` |
| The SD slot          | a card at stock's fastest mode; out and in                     | `storage.md` |
| The recovery button  | held at power-on, U-Boot or the boot ROM answers on OTG        | `input.md`   |
| The recovery path    | the service mode reads the eMMC; restores are the family's     | `storage.md` |
| Buttons and LEDs     | the power button; each LED's colour and state                  | `input.md`   |
| The front panel      | the clock, time zone, brightness; each icon as printed         | `input.md`   |
| The serial pads      | their labels match the signals; the console at its baud        | `system.md`  |

Once the recovery path is proven on a board, its unattended pass may install to the eMMC with
`tvb-install`: a failed install is then a restore away.

## Bites

- **A pass must not hang on what it measures against**: an `iperf3` server that does not answer
  stopped one; every network step has a timeout.
- **The `iperf3` server is this machine unless named**: `--iperf HOST`, a name the box resolves;
  unnamed, `regression.py` serves here, at its IPv4 address on the route to the box. Never a written
  address: addresses drift.
- **Each link is measured through itself**: `iperf3 --bind-dev` the interface, whatever the server's
  address family; unbound, a box with a cable measures the cable under the radio's name.
- **The `iperf3` server takes one box at a time**, so boxes run at once, one `regression.py run`
  each, every profile: a box the server refuses as busy waits and retries, and measures only its own
  link. The soak pings the server instead of loading it.
- **A missing tool is a line, not a gap**: a box without `bluetoothctl` or `iperf3` says so; a
  number that is not there is not a pass.
- **Measure a settled box**: the first boot after an install runs setup, and a player left running
  skews every number; `box.py` waits for the CPU to idle.
- **A reboot is a new `boot_id`**, not an answered ping: a box that never went down answers too.
- **A refused reboot is not a lost box**: `systemctl reboot` as a user is refused without a word;
  `reboots.sh` reboots through `sudo -n`.
- **Ending a run early takes two steps**: the run goes on by itself on the box at each boot, so
  after `regression.py` on the Mac, on the box
  `systemctl disable --now tvb-regress.service tvb-regress-guard.service`, then the menu's default
  looked at. Left on, it took the H313 out of another session's test (2026-12-25).
- **A box that stops answering by `.local` may be up**: avahi that loses a name race renames the box
  (`h96max-m20-2.local`); try the bare name before calling it lost.

## Check

- [ ] **R1** Each translated board's tree passes `conversion.md` V3 to V5
- [ ] **R2** `regression.py deploy`, both kernels: `short` on every board the change reaches,
      `default` on one per hardware block and on each board whose tree changed, `extended` for a
      release; `report.md` on the PR, each new ❌, ❓ and moved line explained
- [ ] **R3** `reboots.sh`, 5 on each kernel, every boot back with its radios and no MMC error
- [ ] **R4** `video.py compare` and the VA suite's speed against the last run: nothing worse
- [ ] **R5** The hands-on lines the change reaches, handed to the human with what to confirm
- [ ] **R6** No kernel short of the board's own in parity, or each gap a row in its todo page
