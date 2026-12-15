# H96 Max M2 Plus: what is left

The board's open items.

Ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high, medium, low.

## High

- [ ] **No Lima MMU fault under the combined soak.** Seen once in three 30-minute soaks on 6.1, at
      103 °C; the other two, to 105 °C and capped at 95 °C, were clean. None in four more on
      2026-12-12, to 106 °C.
- [ ] **Chromium's 4K YouTube and a Sunshine stream below 105 °C**: together they took the SoC to
      the system monitor's 105 °C, which takes CPUs 2 and 3 offline, 31 times in 10 minutes.

## Medium

- [ ] **A TV at 4K60.** Picture and sound, replugged, the TV remote's mute and volume over CEC.
- [ ] **`rk35xx-next`: the combined soak and hours of traffic.** 30 minutes of CPU, RAM, eMMC and
      Wi-Fi load, then hours of Wi-Fi traffic, on 6.12.

## Low

- [ ] **The serial pins outlined on a PCB photo**, TX · GND · RX named.
- [ ] **The USB 3 root port logs `config error`** with nothing plugged. Not seen in four boots of
      6.1.172 on 2026-12-12, a HID receiver in the port.
- [ ] **A few days of daily use**, each issue a worklog entry.
- [ ] **No single packets lost on Wi-Fi**: a steady 20 Mbit/s UDP stream to another box loses 0.02
      to 0.04 %, one packet at a time, where the 3518's loses none.
