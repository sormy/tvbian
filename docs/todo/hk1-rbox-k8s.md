# HK1 RBOX K8S

- [ ] 👤 **The HK1 back on its 6.1 default**: since 2026-12-15 03:20 it boots
      `7.3.9-tvb-rk35xx-next2-debug` once from the menu (`boot_once.py`, label `l0`) and stays dark;
      two power cycles on the strip's port 0 left it so. On the serial pads (1500000 baud), pick
      label `l2` in U-Boot's menu; or, with its rootfs mounted on another system, copy
      `/var/lib/tvb-boot-once/extlinux.before` over `/boot/extlinux/extlinux.conf`.
- [ ] **The DMC scales the DDR without hanging the SoC**: its rate changes hang this board, so its
      tree disables it, the DDR held at 786 MHz; why the change fails is open.
- [ ] 👤 **next2's power-off ends on the power key alone**: with `soc-rockchip-ir-power-key`, after
      `systemctl poweroff`, another remote's keys leave the box off and the HK1's power key starts
      it.
