# H96 Max M2 Plus: what is left

The board's open items.

Issues are ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high,
medium, low.

## Issues

### Medium

- [ ] **Chromium's 4K YouTube on a 4K screen with all four CPUs**: in plays back to back it takes
      the SoC to 105 °C, where Rockchip's system monitor takes CPUs 2 and 3 offline: 8 times on
      2026-12-23, 70 s in all, 31 times in 10 minutes with a Sunshine stream beside it. One play
      from a cool start peaks at 88 °C with all four. A cap on the CPU is no way: at 1800 and 1608
      MHz the same play peaks at 88 and 86 °C and shows no more frames. The chip's own zone
      throttles at 110 °C, and the 30-minute combined soak holds 100 to 105 °C.
- [ ] **A TV at 4K60.** Picture and sound, replugged, the TV remote's mute and volume over CEC.

## Features

- [ ] **`rk35xx-next`: the combined soak and hours of traffic.** 30 minutes of CPU, RAM, eMMC and
      Wi-Fi load, then hours of Wi-Fi traffic, on 6.12.
- [ ] **The serial pins outlined on a PCB photo**, TX · GND · RX named.
- [ ] **A few days of daily use**, each issue a worklog entry.

## Findings

- **A trial kernel without network did not come back by itself.** Seen once, 2026-12-19, on
  6.1.172-11 entered by kexec from itself, its tree without the SWT6621S's `power-off-delay-us`:
  unreachable for over 14 minutes until a power cycle. Systemd armed the watchdog (1 min 29 s, at
  5.99 s) and it never fired, so PID 1 lived; no pstore record, so no panic. `tvb-base`'s trial
  guard, a reboot at 300 s without a default route, never shut it down: the persistent journal,
  synced last at 7.4 s, before the SDIO card was identified, holds no shutdown and no later boot.
  Next probe: the same entry with the serial console.
- **The USB 3 root port logs `config error`** with nothing plugged. Not seen in four boots of
  6.1.172 on 2026-12-12, a HID receiver in the port.
- **No single packets lost on Wi-Fi**: a steady 20 Mbit/s UDP stream to another box loses 0.02 to
  0.04 %, one packet at a time, where the 3518's loses none.
