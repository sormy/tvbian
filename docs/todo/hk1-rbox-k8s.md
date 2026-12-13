# HK1 RBOX K8S

- [ ] **The DMC scales the DDR without hanging the SoC**: its rate changes hang this board, so its
      tree disables it, the DDR held at 786 MHz; why the change fails is open.
- [ ] 👤 **The remote wakes next2 from sleep and from off**: `systemctl suspend`, then the power
      key; `systemctl poweroff`, then the power key. next2 sleeps and stays off.
