# Armbian's Amlogic patches

Imported unchanged from Armbian's `patch/kernel/archive/meson64-7.3` by `src/patch-sweep`, applied
after our own in `meson64-next`. They cover the whole family, boards and SoCs we have no box for
included.

Status: Armbian's own marker where it has one; the rest are downstream in Armbian.

| Patch                                                                            | Status       | Subject                                                                                                |
| -------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------ |
| `board-bananapi-cm4-cm4io.patch`                                                 |              | arch: arm64: dts: amlogic: meson g12b bananapi cm4                                                     |
| `board-bananapi-m2s.patch`                                                       |              | arch: arm64: dts: amlogic: meson g12b bananapi m2s                                                     |
| `board-bananapim5-001-sd-use-270-mmc-clock-phase-via-dt.patch`                   |              | BananaPi M5: 270 clock phase, via amlogic,mmc-phase                                                    |
| `board-bananapim5-002-add-wifi-bt-support.patch`                                 | WIP          | arm64: dts: meson: add WiFi/BT support to BananaPi M5                                                  |
| `board-bananapism1-add-uart_A-and-AO_B.patch`                                    |              | arm64: dts: amlogic: meson-sm1-bananapi: add uart A and AO_B                                           |
| `board-khadas-vim3-add-npu-node.patch`                                           |              | arm64: dts: amlogic: enable npu node for khadas vim3 (a311d)                                           |
| `board-khadas-vim3-fix-missing-i2c3-nod.patch`                                   | WIP          | arm64: dts: meson: khadas-vim3: fix missing i2c3 node                                                  |
| `board-nanopi-k2-add-uartC-alias.patch`                                          |              | add uartC alias for nanopi-k2                                                                          |
| `board-nanopi-k2-enable-emmc.patch`                                              |              | nanopik2 - enable eMMC                                                                                 |
| `board-odroid-sm1-reset.patch`                                                   |              | board odroid sm1 reset                                                                                 |
| `board-odroidc2-add-uartA-uartC.patch`                                           |              | add uartA and uartC for Odroid-C2                                                                      |
| `board-odroidc2-enable-SPI.patch`                                                |              | Odroid C2 enable SPI                                                                                   |
| `board-odroidc2-enable-scpi-dvfs.patch`                                          |              | Enable odroidc2-dev DVFS                                                                               |
| `board-odroidc2-usb-hub-disable-autosuspend-for-Genesys-Logic-.patch`            | LOCAL        | usb: hub: disable autosuspend for Genesys Logic Hubs                                                   |
| `board-odroidhc4-enable-fan1_input.patch`                                        |              | ODROID-HC4: add DT attributes to enable fan1_input                                                     |
| `board-odroidhc4-phy-wakeup-source.patch`                                        |              | arm64: dts: meson: odroid: mark the ethernet PHY as a wakeup source                                    |
| `board-odroidhc4-rtc-alarm-irq.patch`                                            |              | arm64: dts: meson: odroid-hc4: wire the RTC alarm interrupt                                            |
| `board-odroidn2plus-Add-missing-CPU-opp.patch`                                   |              | Add missing CPU opp values for clocking g12b / N2+ higher                                              |
| `board-odroidn2plus-sd-enable-uhs-modes.patch`                                   |              | arm64: dts: amlogic: meson-g12b-odroid-n2-plus: enable SD UHS modes                                    |
| `board-radxa-zero-dts-add-aliases-for-serial-i2c-and-spi.patch`                  |              | arm64: dts: Radxa Zero: set aliases for serial, i2c and spi                                            |
| `board-radxa-zero-dts-add-support-for-the-usb-c-controller.patch`                |              | arm64: dts: meson: radxa-zero: add support for the usb type-c controller                               |
| `board-radxa-zero-dts-slow-down-sdio-for-working-wifi.patch`                     | VENDOR       | Radxa Zero Wi-Fi fix                                                                                   |
| `general-drm-panfrost-reset-the-Amlogic-GXM-GPU-o.patch`                         | FROMLIST(v1) | drm/panfrost: reset the Amlogic GXM GPU on runtime resume                                              |
| `general-irqchip-meson-gpio-restore-after-hibernation.patch`                     |              | irqchip/meson-gpio: Restore the channel setup after hibernation                                        |
| `general-meson-mmc-1-arm64-amlogic-mmc-meson-gx-Add-core-tx-rx-eMMC-SD-SD.patch` |              | arm64: amlogic: mmc: meson-gx: Add core, tx, rx eMMC/SD/SDIO phase clock settings from devicetree data |
| `general-meson-mmc-3-arm64-dts-docs-Update-mmc-meson-gx-documentation-for.patch` |              | arm64: dts: docs: Update mmc meson-gx documentation for new config option amlogic,mmc-phase            |
| `general-meson-vdec-h264-reset-vld-at-start.patch`                               |              | media: meson: vdec: reset the VLD before H.264 decoding                                                |
| `general-pci-asm1061-disable-aspm.patch`                                         |              | PCI: Disable ASPM on ASMedia ASM1061 SATA controllers                                                  |
| `general-pci-meson-pm-1-system-suspend-resume.patch`                             |              | PCI: meson: Add system suspend/resume support                                                          |
| `general-pci-meson-pm-2-link-retrain.patch`                                      |              | PCI: meson: Retrain the link on resume if the data link layer is down                                  |
| `general-pci-meson-pm-3-link-watchdog.patch`                                     |              | PCI: meson: Rebuild the root complex after a link down                                                 |
| `general-phylink-hand-wol-to-phy.patch`                                          |              | net: phylink: hand Wake-on-Lan to the PHY when it attaches                                             |
| `general-soc-0003-dt-bindings-arm-amlogic-amlogic-meson-gx-ao-secure-a.patch`    |              | dt-bindings: arm: amlogic: amlogic,meson-gx-ao-secure: add secure-monitor property                     |
| `general-soc-0004-arm64-dts-meson-add-dts-links-to-secure-monitor-for-.patch`    |              | arm64: dts: meson: add dts links to secure-monitor for soc driver in a1, axg, gx, g12                  |
| `general-sound-soc-remove-mono-channel-as-it-curren.patch`                       |              | ODROID-N2: sound/soc: remove mono channel as it currently doesn't work hdmi output.                    |
| `general-spi-nor-add-support-for-XT25F128B.patch`                                |              | spi-nor: add support for XT25F128B & XT25Q64                                                           |
| `general-usb-core-improve-handling-of-hubs-with-no-ports.patch`                  |              | usb: core: improve handling of hubs with no ports                                                      |
| `hwmon-emc2305-fixups-for-driver-submitted-to-mailing.patch`                     |              | hwmon: emc2305: fixups for driver submitted to mailing lists                                           |
| `jethome-0001-Fix-meson64-add-gpio-irq-patch-from-https-lkml.org-l.patch`        |              | Fix: meson64: add gpio irq (patch from https://lkml.org/lkml/2020/11/27/8)                             |
| `jethome-0002-arm64-dts-jethub-j1xx-add-eeprom-node.patch`                       |              | arm64: dts: jethub-j1xx: add eeprom node                                                               |
| `jethome-0003-arm64-dts-meson-add-dts-links-to-secure-monitor-for-jethub.patch`  |              | arm64: dts: meson: add dts links to secure-monitor for JetHub devices                                  |
| `meson-g12a-pinctrl-add-missing-ir-options.patch`                                |              | pinctrl: meson-g12a: add missing ir options                                                            |
| `meson-g12a-radxa-zero-gpio-pin-names.patch`                                     | ARCHEOLOGY   | add Radxa Zero GPIO names to support libgpiod (#7563)                                                  |
| `meson-g12b-dt-Add-missing-pinmux-node-for-pwm.patch`                            |              | arm64: dts: amlogic: Add several missing g12b pinmux node for pwm functions                            |
| `meson-gxbb-dts-i2cX-missing-pins.patch`                                         |              | fix i2cA and i2cB miossing pins                                                                        |
| `meson-gxbb-vdec-add-HEVC-support-to-GXBB.patch`                                 | WIP          | drivers: meson: vdec: add HEVC support to GXBB                                                         |
| `meson-gxl-gxm-arm64-dts-meson-set-p212-p23x-q20x-SDIO-to-100MH.patch`           | WIP          | arm64: dts: meson: set p212/p23x/q20x SDIO to 100MHz + add UHS SDIO capabilities                       |
| `meson-gxm-vdec-add-VP9-support-to-GXM.patch`                                    |              | drivers: meson: vdec: add VP9 support to GXM                                                           |
| `meson-sm1-dts-add-higher-clocks.patch`                                          |              | Add higher clocks for SM1 family                                                                       |
| `meson64-reboot-01-driver.patch`                                                 |              | pyavitz meson64-generalized `odroid-reboot` driver                                                     |
| `meson64-reboot-02-port-to-gpiod.patch`                                          |              | power: reset: meson64-reboot: port to gpiod                                                            |
| `meson64-reboot-04-dt-regulator-supplies.patch`                                  |              | arm64: dts: amlogic: point meson64-reboot at the SD regulators                                         |
| `x-PATCH-v9-3-3-PCI-dwc-Remove-redundant-MPS-configuration.patch`                |              | PCI: Match the hierarchy's MPS to a device's MPSS as necessary                                         |
| `general-clk-meson-g12a-restore-cpu-clocks-after-firmware-suspend.patch`         |              | clk: meson: g12a: restore the CPU clocks after a firmware suspend                                      |
| `general-serial-meson-restore-the-port-after-hibernation.patch`                  |              | serial: meson: Restore the port after hibernation                                                      |
