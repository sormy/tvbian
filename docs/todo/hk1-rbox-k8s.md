# HK1 RBOX K8S

- [ ] **The DMC scales the DDR without hanging the SoC**: its rate changes hang this board, so its
      tree disables it, the DDR held at 786 MHz; why the change fails is open.
- [ ] 👤 **Another remote's key ends next2's power-off**: after `systemctl poweroff`, a key of a
      remote not the HK1's: it starting the box shows any IR edge wakes it.
- [ ] 👤 **The power key starts the box from next2's power-off**: `systemctl poweroff`, then the
      power key. Once next2 stays off on any edge but the power key's (`rk35xx-mainline.md`).
