# HK1 RBOX K8S

Issues are ranked by what a user of a deployed box meets, as `AGENTS.md` says: critical, high,
medium, low.

## Issues

### Low

- [ ] 👤 **next2's power-off ends on the power key alone**: with `soc-rockchip-ir-power-key`, after
      `systemctl poweroff`, another remote's keys leave the box off and the HK1's power key starts
      it.

## Features

- [ ] **The DMC scales the DDR without hanging the SoC**: its rate changes hang this board, so its
      tree disables it, the DDR held at 786 MHz; why the change fails is open.
