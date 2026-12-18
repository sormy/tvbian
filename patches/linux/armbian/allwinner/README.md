# Armbian's Allwinner patches

Imported unchanged from Armbian's `patch/kernel/archive/sunxi-7.3` by `src/patch-sweep`, applied
after our own in `sunxi64-next`. They cover the family's arm64 SoCs and boards, ones we have no box
for included.

Status: the Armbian folder each came from: `megous/*` is Ondřej Jirman's tree, `backports`
upstream's, `armbian` Armbian's own.

| Patch                                                                                   | Status               | Subject                                                                                             |
| --------------------------------------------------------------------------------------- | -------------------- | --------------------------------------------------------------------------------------------------- |
| `0001-drivers-Use-dev_err_probe-to-handle-EPROBE_DEFER-err.patch`                       | megous/misc          | drivers: Use dev_err_probe() to handle EPROBE_DEFER errors                                          |
| `0002-thermal-sun8i-Be-loud-when-probe-fails.patch`                                     | megous/misc          | thermal: sun8i: Be loud when probe fails                                                            |
| `0003-i2c-mv64xxx-Don-t-make-a-fuss-when-pinctrl-recovery-.patch`                       | megous/misc          | i2c: mv64xxx: Don't make a fuss when pinctrl recovery state is not present                          |
| `0004-iio-st_sensors-Don-t-report-error-when-the-device-is.patch`                       | megous/misc          | iio: st_sensors: Don't report error when the device is not present on I2C bus                       |
| `0005-opp-core-Avoid-confusing-error-when-no-regulator-is-.patch`                       | megous/misc          | opp: core: Avoid confusing error when no regulator is defined in DT                                 |
| `0006-rtc-class-Print-which-error-caused-the-read-failure.patch`                        | megous/misc          | rtc: class: Print which error caused the read failure                                               |
| `0009-mmc-sdhci-of-arasan-Add-runtime-PM-support.patch`                                 | megous/misc          | mmc: sdhci-of-arasan: Add runtime PM support                                                        |
| `0010-mmc-Add-delay-after-power-class-selection.patch`                                  | megous/misc          | mmc: Add delay after power class selection                                                          |
| `0011-mtd-spi-nor-Add-Alliance-memory-support.patch`                                    | megous/misc          | mtd: spi-nor: Add Alliance memory support                                                           |
| `0012-mtd-spi-nor-gigadevice-Add-support-for-gd25lq128e.patch`                          | megous/misc          | mtd: spi-nor: gigadevice: Add support for gd25lq128e                                                |
| `0013-clk-rk3399-Export-SCLK_CIF_OUT_SRC-to-device-tree.patch`                          | megous/misc          | clk: rk3399: Export SCLK_CIF_OUT_SRC to device tree                                                 |
| `0014-dt-bindings-leds-Add-a-binding-for-AXP813-charger-le.patch`                       | megous/misc          | dt-bindings: leds: Add a binding for AXP813 charger led                                             |
| `0015-leds-axp20x-Support-charger-LED-on-AXP20x-like-PMICs.patch`                       | megous/misc          | leds: axp20x: Support charger LED on AXP20x like PMICs                                              |
| `0016-dt-bindings-input-gpio-vibrator-Don-t-require-enable.patch`                       | megous/misc          | dt-bindings: input: gpio-vibrator: Don't require enable-gpios                                       |
| `0017-Input-gpio-vibra-allow-to-use-vcc-supply-alone-to-co.patch`                       | megous/misc          | Input: gpio-vibra - allow to use vcc-supply alone to control the vibrator                           |
| `0018-nfc-pn544-Add-support-for-VBAT-PVDD-regulators.patch`                             | megous/misc          | nfc: pn544: Add support for VBAT/PVDD regulators                                                    |
| `0019-Bluetooth-bcm-Restore-drive_rts_on_open-true-behavio.patch`                       | megous/misc          | Bluetooth: bcm: Restore drive_rts_on_open = true behavior on bcm20702a1                             |
| `0022-iio-light-stk3310-Implement-vdd-supply-and-power-it-.patch`                       | megous/misc          | iio: light: stk3310: Implement vdd supply and power it off during suspend                           |
| `0023-iio-light-stk3310-Add-support-for-I2C-regulator.patch`                            | megous/misc          | iio: light: stk3310: Add support for I2C regulator                                                  |
| `0024-iio-stk3310-Fix-regulator-disable-enable-order.patch`                             | megous/misc          | iio: stk3310: Fix regulator disable/enable order                                                    |
| `0025-misc-modem-power-Power-manager-for-modems.patch`                                  | megous/misc          | misc: modem-power: Power manager for modems                                                         |
| `0029-drm-rockchip-dw-mipi-dsi-Fix-hsclk-calculation-for-n.patch`                       | megous/misc          | drm/rockchip: dw-mipi-dsi: Fix hsclk calculation for non-burst video modes                          |
| `0030-clk-rockchip-rk3399-Don-t-allow-to-reparent-dclk_vop.patch`                       | megous/misc          | clk: rockchip: rk3399: Don't allow to reparent dclk_vop0 to frac clock                              |
| `0031-Input-goodix-add-config-debugfs-file.patch`                                       | megous/misc          | Input: goodix - add config debugfs file                                                             |
| `0032-Input-goodix-add-option-to-power-off-the-controller-.patch`                       | megous/misc          | Input: goodix - add option to power off the controller during suspend                               |
| `0033-Input-goodix-try-to-keep-regulator-enable-disable-ba.patch`                       | megous/misc          | Input: goodix - try to keep regulator enable/disable balanced                                       |
| `0034-Input-goodix-respect-IRQ-flags-from-DT-when-asked-to.patch`                       | megous/misc          | Input: goodix - respect IRQ flags from DT when asked to                                             |
| `0035-Input-goodix-implement-runtime-power-management.patch`                            | megous/misc          | Input: goodix - implement runtime power management                                                  |
| `0036-gnss-ubx-Send-soft-powerdown-message-on-suspend.patch`                            | megous/misc          | gnss: ubx: Send soft powerdown message on suspend                                                   |
| `0038-drm-bridge-dw-mipi-dsi-Tracing.patch`                                             | megous/misc          | drm/bridge: dw-mipi-dsi: Tracing                                                                    |
| `0039-misc-modem-power-Use-serdev_device_driver-shutdown-c.patch`                       | megous/misc          | misc: modem-power: Use serdev_device_driver shutdown callback                                       |
| `0040-Input-goodix-only-advertise-touchkeys-where-they-can.patch`                       | megous/misc          | Input: goodix - only advertise touchkeys where they can exist                                       |
| `0041-Input-goodix-enable-runtime-PM-before-registering-in.patch`                       | megous/misc          | Input: goodix - enable runtime PM before registering input devices                                  |
| `0042-brcmfmac-Demote-informational-boot-messages-to-debug.patch`                       | megous/misc          | brcmfmac: Demote informational boot messages to debug level                                         |
| `0043-USB-cdc-wdm-Clear-the-stale-response-state-on-resume.patch`                       | megous/misc          | USB: cdc-wdm: Clear the stale response state on resume                                              |
| `0044-net-usb-qmi_wwan-Re-assert-DTR-after-a-bus-reset.patch`                           | megous/misc          | net: usb: qmi_wwan: Re-assert DTR after a bus reset                                                 |
| `0045-misc-modem-power-Fix-MG3732-support.patch`                                        | megous/misc          | misc: modem-power: Fix MG3732 support                                                               |
| `0046-nfc-nxp-nci-Enable-reading-MIFARE-Classic-tags.patch`                             | megous/misc          | nfc: nxp-nci: Enable reading MIFARE Classic tags                                                    |
| `0047-nfc-nxp-nci-Send-NXP-proprietary-configuration-at-se.patch`                       | megous/misc          | nfc: nxp-nci: Send NXP proprietary configuration at setup                                           |
| `0048-nfc-nxp-nci-TEMP-trace-MIFARE-Classic-read-response-.patch`                       | megous/misc          | nfc: nxp-nci: TEMP: trace MIFARE Classic read-response path                                         |
| `0049-nfc-nxp-nci-Fix-deadlock-on-driver-removal-while-the.patch`                       | megous/misc          | nfc: nxp-nci: Fix deadlock on driver removal while the device is up                                 |
| `0050-nfc-nxp-nci-Also-send-NXP_NFC_PROFILE_EXTN-at-setup.patch`                        | megous/misc          | nfc: nxp-nci: Also send NXP_NFC_PROFILE_EXTN at setup                                               |
| `0051-nfc-nxp-nci-Complete-proprietary-command-requests.patch`                          | megous/misc          | nfc: nxp-nci: Complete proprietary command requests                                                 |
| `0052-media-rockchip-rga-Add-support-for-downconverting-fr.patch`                       | megous/misc          | media: rockchip: rga: Add support for downconverting from NV15 to NV12                              |
| `0001-media-sun6i-csi-capture-Use-subdev-operation-to-acce.patch`                       | megous/cams          | media: sun6i-csi: capture: Use subdev operation to access bridge format                             |
| `0002-media-sun6i-csi-subdev-Use-subdev-active-state-to-st.patch`                       | megous/cams          | media: sun6i-csi: subdev: Use subdev active state to store active format                            |
| `0003-media-sun6i-csi-Merge-sun6i_csi_formats-and-sun6i_cs.patch`                       | megous/cams          | media: sun6i-csi: Merge sun6i_csi_formats and sun6i_csi_formats_match                               |
| `0004-media-sun6i-csi-Add-V4L2_CAP_IO_MC-capability.patch`                              | megous/cams          | media: sun6i-csi: Add V4L2_CAP_IO_MC capability                                                     |
| `0005-media-sun6i-csi-Implement-vidioc_enum_framesizes.patch`                           | megous/cams          | media: sun6i-csi: Implement vidioc_enum_framesizes                                                  |
| `0006-media-sun6i-csi-Add-multicamera-support-for-parallel.patch`                       | megous/cams          | media: sun6i-csi: Add multicamera support for parallel bus                                          |
| `0007-MAINTAINERS-Add-entry-for-Himax-HM5065.patch`                                     | megous/cams          | MAINTAINERS: Add entry for Himax HM5065                                                             |
| `0008-dt-bindings-media-Add-bindings-for-Himax-HM5065-came.patch`                       | megous/cams          | dt-bindings: media: Add bindings for Himax HM5065 camera sensor                                     |
| `0009-dt-bindings-media-hm5065-Add-incomplete-YAML-binding.patch`                       | megous/cams          | dt-bindings: media: hm5065: Add incomplete YAML binding                                             |
| `0010-media-hm5065-Add-subdev-driver-for-Himax-HM5065-came.patch`                       | megous/cams          | media: hm5065: Add subdev driver for Himax HM5065 camera sensor                                     |
| `0011-media-gc2145-Move-upstream-driver-out-of-the-way.patch`                           | megous/cams          | media: gc2145: Move upstream driver out of the way                                                  |
| `0012-media-gc2145-Galaxycore-camera-module-driver.patch`                               | megous/cams          | media: gc2145: Galaxycore camera module driver                                                      |
| `0013-media-gc2145-Added-BGGR-bayer-mode.patch`                                         | megous/cams          | media: gc2145: Added BGGR bayer mode                                                                |
| `0014-media-gc2145-Disable-debug-output.patch`                                          | megous/cams          | media: gc2145: Disable debug output                                                                 |
| `0015-media-gc2145-Add-PIXEL_RATE-HBLANK-and-VBLANK-contro.patch`                       | megous/cams          | media: gc2145: Add PIXEL_RATE, HBLANK and VBLANK controls                                           |
| `0016-media-gc2145-Implement-system-suspend.patch`                                      | megous/cams          | media: gc2145: Implement system suspend                                                             |
| `0017-media-gc2145-Fix-white-balance-colors.patch`                                      | megous/cams          | media: gc2145: Fix white-balance colors                                                             |
| `0018-media-gc2145-Parse-and-register-properties.patch`                                 | megous/cams          | media: gc2145: Parse and register properties                                                        |
| `0019-media-imx258-Add-i2c-supply.patch`                                                | megous/cams          | media: imx258: Add i2c supply                                                                       |
| `0020-media-imx258-Add-reset-gpio.patch`                                                | megous/cams          | media: imx258: Add reset gpio                                                                       |
| `0021-media-imx258-Drop-interface-speed-to-1224-mbps.patch`                             | megous/cams          | media: imx258: Drop interface speed to 1224 mbps                                                    |
| `0022-media-ov5640-Sleep-after-poweroff-to-ensure-next-pow.patch`                       | megous/cams          | media: ov5640: Sleep after poweroff to ensure next poweron is not too early                         |
| `0023-media-ov5640-Don-t-powerup-the-sensor-during-driver-.patch`                       | megous/cams          | media: ov5640: Don't powerup the sensor during driver probe                                         |
| `0024-media-ov5640-Set-default-ae-target-lower.patch`                                   | megous/cams          | media: ov5640: Set default ae target lower                                                          |
| `0025-media-ov5640-Improve-error-reporting.patch`                                       | megous/cams          | media: ov5640: Improve error reporting                                                              |
| `0026-media-ov5640-Implement-autofocus.patch`                                           | megous/cams          | media: ov5640: Implement autofocus                                                                  |
| `0027-media-ov5640-Improve-firmware-load-time.patch`                                    | megous/cams          | media: ov5640: Improve firmware load time                                                           |
| `0028-media-ov5640-Fix-focus-commands-blocking-until-compl.patch`                       | megous/cams          | media: ov5640: Fix focus commands blocking until complete                                           |
| `0029-media-ov5640-Add-read-only-property-for-vblank.patch`                             | megous/cams          | media: ov5640: Add read-only property for vblank                                                    |
| `0030-media-ov5640-Use-pm_runtime_force_suspend-resume-for.patch`                       | megous/cams          | media: ov5640: Use pm_runtime_force_suspend/resume for system suspend                               |
| `0031-media-imx258-Add-debug-register-access.patch`                                     | megous/cams          | media: imx258: Add debug register access                                                            |
| `0032-media-ov5640-Try-to-disable-denoising-and-sharpening.patch`                       | megous/cams          | media: ov5640: Try to disable denoising and sharpening                                              |
| `0033-media-ov5640-Don-t-ignore-PLL-setup-failure-in-set_m.patch`                       | megous/cams          | media: ov5640: Don't ignore PLL setup failure in set_mode                                           |
| `0034-media-ov5640-Fix-autofocus-start-stop-and-status-rea.patch`                       | megous/cams          | media: ov5640: Fix autofocus start/stop and status readback                                         |
| `0035-media-ov5640-Fix-runtime-PM-reference-leak-on-volati.patch`                       | megous/cams          | media: ov5640: Fix runtime PM reference leak on volatile control read                               |
| `0036-media-ov5640-Handshake-with-the-autofocus-firmware.patch`                         | megous/cams          | media: ov5640: Handshake with the autofocus firmware                                                |
| `0037-media-ov5640-Fix-manual-white-balance-gain-defaults.patch`                        | megous/cams          | media: ov5640: Fix manual white balance gain defaults                                               |
| `0038-media-ov5640-Fix-analogue-gain-control-range.patch`                               | megous/cams          | media: ov5640: Fix analogue gain control range                                                      |
| `0039-media-ov5640-Fix-exposure-range-update-on-mode-chang.patch`                       | megous/cams          | media: ov5640: Fix exposure range update on mode changes                                            |
| `0040-media-ov5640-Clamp-manual-exposure-instead-of-droppi.patch`                       | megous/cams          | media: ov5640: Clamp manual exposure instead of dropping it                                         |
| `0041-media-ov5640-Fix-contrast-control.patch`                                          | megous/cams          | media: ov5640: Fix contrast control                                                                 |
| `0042-media-ov5640-Fix-saturation-control.patch`                                        | megous/cams          | media: ov5640: Fix saturation control                                                               |
| `0043-media-ov5640-Fix-hue-control.patch`                                               | megous/cams          | media: ov5640: Fix hue control                                                                      |
| `0044-media-ov5640-Add-brightness-control.patch`                                        | megous/cams          | media: ov5640: Add brightness control                                                               |
| `0045-media-ov5640-Sort-the-SDE-defines.patch`                                          | megous/cams          | media: ov5640: Sort the SDE defines                                                                 |
| `0046-media-gc2145-Fix-three-error-path-defects.patch`                                  | megous/cams          | media: gc2145: Fix three error path defects                                                         |
| `0047-media-gc2145-Stop-erroring-out-on-read-only-control-.patch`                       | megous/cams          | media: gc2145: Stop erroring out on read-only control updates                                       |
| `0048-media-gc2145-Report-real-blanking-and-pixel-rate-val.patch`                       | megous/cams          | media: gc2145: Report real blanking and pixel rate values                                           |
| `0049-media-gc2145-Fix-AWB-measure-window-register-page.patch`                          | megous/cams          | media: gc2145: Fix AWB measure window register page                                                 |
| `0050-media-gc2145-Fix-the-UXGA-test-pattern.patch`                                     | megous/cams          | media: gc2145: Fix the UXGA test pattern                                                            |
| `0051-media-gc2145-Add-analogue-gain-and-fix-the-digital-g.patch`                       | megous/cams          | media: gc2145: Add analogue gain and fix the digital gain control                                   |
| `0052-media-gc2145-Apply-frame-interval-changes.patch`                                  | megous/cams          | media: gc2145: Apply frame interval changes                                                         |
| `0053-media-gc2145-Add-power-line-frequency-control.patch`                              | megous/cams          | media: gc2145: Add power line frequency control                                                     |
| `0054-media-gc2145-Fix-the-PLL-output-frequency.patch`                                  | megous/cams          | media: gc2145: Fix the PLL output frequency                                                         |
| `0055-media-gc2145-Fix-the-AWB-measure-window-horizontal-r.patch`                       | megous/cams          | media: gc2145: Fix the AWB measure window horizontal ratio                                          |
| `0056-media-gc2145-Manage-power-with-runtime-PM.patch`                                  | megous/cams          | media: gc2145: Manage power with runtime PM                                                         |
| `0057-media-gc2145-Keep-the-format-in-the-sub-device-state.patch`                       | megous/cams          | media: gc2145: Keep the format in the sub-device state                                              |
| `0058-media-gc2145-Switch-to-the-streams-API-for-streaming.patch`                       | megous/cams          | media: gc2145: Switch to the streams API for streaming                                              |
| `0059-media-gc2145-Keep-the-field-of-view-at-every-resolut.patch`                       | megous/cams          | media: gc2145: Keep the field of view at every resolution                                           |
| `0060-media-gc2145-Set-the-frame-rate-through-the-vertical.patch`                       | megous/cams          | media: gc2145: Set the frame rate through the vertical blanking                                     |
| `0061-media-gc2145-Program-the-AEC-anti-flicker-parameters.patch`                       | megous/cams          | media: gc2145: Program the AEC anti-flicker parameters                                              |
| `0062-media-gc2145-Add-the-white-balance-and-3A-lock-contr.patch`                       | megous/cams          | media: gc2145: Add the white balance and 3A lock controls                                           |
| `0063-media-gc2145-Add-the-image-processing-controls.patch`                             | megous/cams          | media: gc2145: Add the image processing controls                                                    |
| `0064-media-gc2145-Enable-the-edge-enhancement-block.patch`                             | megous/cams          | media: gc2145: Enable the edge enhancement block                                                    |
| `0065-media-gc2145-Keep-the-AEC-off-the-fixed-value-test-p.patch`                       | megous/cams          | media: gc2145: Keep the AEC off the fixed-value test patterns                                       |
| `0066-media-gc2145-Put-unity-in-the-middle-of-the-image-co.patch`                       | megous/cams          | media: gc2145: Put unity in the middle of the image control sliders                                 |
| `0067-media-gc2145-Keep-the-digital-gain-inside-the-total-.patch`                       | megous/cams          | media: gc2145: Keep the digital gain inside the total gain clamp                                    |
| `0068-media-gc2145-Give-the-automatic-exposure-a-working-e.patch`                       | megous/cams          | media: gc2145: Give the automatic exposure a working envelope                                       |
| `0069-media-gc2145-Report-control-changes-as-events.patch`                              | megous/cams          | media: gc2145: Report control changes as events                                                     |
| `0070-media-gc2145-Let-the-automatic-exposure-use-the-whol.patch`                       | megous/cams          | media: gc2145: Let the automatic exposure use the whole frame                                       |
| `0071-media-gc2145-Allow-the-flicker-avoidance-to-be-turne.patch`                       | megous/cams          | media: gc2145: Allow the flicker avoidance to be turned off                                         |
| `0072-media-gc2145-Let-the-automatic-exposure-act-on-every.patch`                       | megous/cams          | media: gc2145: Let the automatic exposure act on every frame                                        |
| `0073-media-gc2145-Give-the-ISP-block-enables-a-single-wri.patch`                       | megous/cams          | media: gc2145: Give the ISP block enables a single writer                                           |
| `0074-media-ov5640-Put-unity-in-the-middle-of-the-image-co.patch`                       | megous/cams          | media: ov5640: Put unity in the middle of the image control sliders                                 |
| `0075-media-ov5640-Add-manual-focus-and-a-focus-zone.patch`                             | megous/cams          | media: ov5640: Add manual focus and a focus zone                                                    |
| `0076-media-hm5065-Report-the-mounting-from-the-device-tre.patch`                       | megous/cams          | media: hm5065: Report the mounting from the device tree                                             |
| `0077-media-hm5065-Fix-error-path-defects.patch`                                        | megous/cams          | media: hm5065: Fix error path defects                                                               |
| `0078-media-hm5065-Fix-the-flicker-detection-attempt-count.patch`                       | megous/cams          | media: hm5065: Fix the flicker detection attempt count write width                                  |
| `0079-media-hm5065-Convert-the-register-access-to-the-CCI-.patch`                       | megous/cams          | media: hm5065: Convert the register access to the CCI helpers                                       |
| `0080-media-hm5065-Manage-power-with-runtime-PM.patch`                                  | megous/cams          | media: hm5065: Manage power with runtime PM                                                         |
| `0081-media-hm5065-Keep-the-format-in-the-sub-device-state.patch`                       | megous/cams          | media: hm5065: Keep the format in the sub-device state                                              |
| `0082-media-hm5065-Switch-to-the-streams-API-for-streaming.patch`                       | megous/cams          | media: hm5065: Switch to the streams API for streaming                                              |
| `0084-media-hm5065-Report-the-auto-focus-status-from-the-i.patch`                       | megous/cams          | media: hm5065: Report the auto-focus status from the in-focus flag                                  |
| `0085-media-hm5065-Limit-the-analogue-gain-control-to-the-.patch`                       | megous/cams          | media: hm5065: Limit the analogue gain control to the documented range                              |
| `0086-media-hm5065-Report-full-range-quantization.patch`                                | megous/cams          | media: hm5065: Report full range quantization                                                       |
| `0087-media-hm5065-Add-an-absolute-focus-control.patch`                                 | megous/cams          | media: hm5065: Add an absolute focus control                                                        |
| `0088-media-hm5065-Add-manual-exposure-time-via-the-compil.patch`                       | megous/cams          | media: hm5065: Add manual exposure time via the compiled manual mode                                |
| `0089-media-hm5065-Add-automatic-frame-rate-control.patch`                              | megous/cams          | media: hm5065: Add automatic frame rate control                                                     |
| `0090-media-hm5065-Honor-the-firmware-reported-frame-rate-.patch`                       | megous/cams          | media: hm5065: Honor the firmware reported frame rate limits                                        |
| `0091-media-hm5065-Implement-the-focus-lock.patch`                                      | megous/cams          | media: hm5065: Implement the focus lock                                                             |
| `0092-media-hm5065-Expose-the-contrast-stretch-block.patch`                             | megous/cams          | media: hm5065: Expose the contrast stretch block                                                    |
| `0093-media-hm5065-Add-a-focus-zone-control.patch`                                      | megous/cams          | media: hm5065: Add a focus zone control                                                             |
| `0094-media-ov5640-Fix-the-focus-zone-control.patch`                                    | megous/cams          | media: ov5640: Fix the focus zone control                                                           |
| `0095-media-hm5065-Add-crop-support-through-the-selection-.patch`                       | megous/cams          | media: hm5065: Add crop support through the selection API                                           |
| `0096-media-gc2145-Hold-the-sensor-in-reset-while-it-is-po.patch`                       | megous/cams          | media: gc2145: Hold the sensor in reset while it is powered down                                    |
| `0097-media-hm5065-Let-the-shared-supplies-settle-before-t.patch`                       | megous/cams          | media: hm5065: Let the shared supplies settle before the clock                                      |
| `0098-media-sun6i-csi-Do-not-warn-about-formats-userspace-.patch`                       | megous/cams          | media: sun6i-csi: Do not warn about formats userspace chose                                         |
| `0099-media-hm5065-Ask-to-be-probed-again-if-the-camera-is.patch`                       | megous/cams          | media: hm5065: Ask to be probed again if the camera is silent                                       |
| `0100-media-gc2145-Ask-to-be-probed-again-if-the-camera-is.patch`                       | megous/cams          | media: gc2145: Ask to be probed again if the camera is silent                                       |
| `0101-media-hm5065-Report-the-crop-the-sensor-makes-for-it.patch`                       | megous/cams          | media: hm5065: Report the crop the sensor makes for itself                                          |
| `0102-media-gc2145-Only-offer-the-raw-formats-at-the-full-.patch`                       | megous/cams          | media: gc2145: Only offer the raw formats at the full size                                          |
| `0103-media-gc2145-Add-the-other-three-Bayer-phases.patch`                              | megous/cams          | media: gc2145: Add the other three Bayer phases                                                     |
| `0104-dt-bindings-media-sun6i-a31-isp-Add-the-A83T-compati.patch`                       | megous/cams          | dt-bindings: media: sun6i-a31-isp: Add the A83T compatible                                          |
| `0105-media-sun6i-isp-Add-support-for-the-A83T-ISP.patch`                               | megous/cams          | media: sun6i-isp: Add support for the A83T ISP                                                      |
| `0106-media-sun6i-isp-Only-configure-the-bayer-modules-for.patch`                       | megous/cams          | media: sun6i-isp: Only configure the bayer modules for bayer input                                  |
| `0107-media-sun6i-isp-Accept-YUV422-input.patch`                                        | megous/cams          | media: sun6i-isp: Accept YUV422 input                                                               |
| `0108-media-sun6i-isp-Add-the-YUV-gain-offset-module.patch`                             | megous/cams          | media: sun6i-isp: Add the YUV gain/offset module                                                    |
| `0109-media-sun6i-isp-Add-the-chroma-noise-reduction-modul.patch`                       | megous/cams          | media: sun6i-isp: Add the chroma noise reduction module                                             |
| `0110-media-sun6i-isp-Add-the-contrast-module.patch`                                    | megous/cams          | media: sun6i-isp: Add the contrast module                                                           |
| `0111-media-sun6i-isp-Add-the-saturation-module.patch`                                  | megous/cams          | media: sun6i-isp: Add the saturation module                                                         |
| `0112-media-sun6i-isp-Add-the-sharpness-module.patch`                                   | megous/cams          | media: sun6i-isp: Add the sharpness module                                                          |
| `0113-media-sun6i-isp-Add-the-colour-correction-matrix.patch`                           | megous/cams          | media: sun6i-isp: Add the colour correction matrix                                                  |
| `0114-media-sun6i-isp-Give-the-active-mbus-format-a-defaul.patch`                       | megous/cams          | media: sun6i-isp: Give the active mbus format a default                                             |
| `0115-media-sun6i-isp-Upload-tables-and-add-the-gamma-curv.patch`                       | megous/cams          | media: sun6i-isp: Upload tables, and add the gamma curve                                            |
| `0116-media-sun6i-isp-Add-lens-shading-correction.patch`                                | megous/cams          | media: sun6i-isp: Add lens shading correction                                                       |
| `0117-media-sun6i-isp-Add-dynamic-range-compression.patch`                              | megous/cams          | media: sun6i-isp: Add dynamic range compression                                                     |
| `0118-media-sun6i-isp-Align-the-capture-planes-the-way-the.patch`                       | megous/cams          | media: sun6i-isp: Align the capture planes the way the hardware steps them                          |
| `0119-media-sun6i-isp-Tidy-up-the-capture-buffer-state.patch`                           | megous/cams          | media: sun6i-isp: Tidy up the capture buffer state                                                  |
| `0120-media-sun6i-isp-Give-the-pipeline-a-start-and-a-stop.patch`                       | megous/cams          | media: sun6i-isp: Give the pipeline a start and a stop of its own                                   |
| `0121-media-sun6i-isp-Support-both-output-channels.patch`                               | megous/cams          | media: sun6i-isp: Support both output channels                                                      |
| `0122-media-sun6i-isp-Add-the-scaler.patch`                                             | megous/cams          | media: sun6i-isp: Add the scaler                                                                    |
| `0123-media-sun6i-isp-Add-mirror-and-flip.patch`                                        | megous/cams          | media: sun6i-isp: Add mirror and flip                                                               |
| `0124-media-sun6i-isp-Add-the-remaining-output-formats.patch`                           | megous/cams          | media: sun6i-isp: Add the remaining output formats                                                  |
| `0125-media-sun6i-isp-Add-the-rotator-as-a-mode-of-a-captu.patch`                       | megous/cams          | media: sun6i-isp: Add the rotator as a mode of a capture channel                                    |
| `0126-media-sun6i-isp-Configure-the-statistics-windows.patch`                           | megous/cams          | media: sun6i-isp: Configure the statistics windows                                                  |
| `0127-media-sun6i-isp-Configure-the-white-balance-and-flic.patch`                       | megous/cams          | media: sun6i-isp: Configure the white balance and flicker statistics                                |
| `0128-media-sun6i-isp-Add-a-statistics-node.patch`                                      | megous/cams          | media: sun6i-isp: Add a statistics node                                                             |
| `0129-media-sun6i-isp-Copy-statistics-out-from-an-interrup.patch`                       | megous/cams          | media: sun6i-isp: Copy statistics out from an interrupt thread                                      |
| `0130-media-sun6i-isp-Give-the-params-node-a-.link_validat.patch`                       | megous/cams          | media: sun6i-isp: Give the params node a .link_validate                                             |
| `0131-media-sun6i-isp-Apply-the-default-parameters-again-w.patch`                       | megous/cams          | media: sun6i-isp: Apply the default parameters again when the input domain changes                  |
| `0132-media-i2c-ov8858-Fix-the-digital-gain-register-layou.patch`                       | megous/cams          | media: i2c: ov8858: Fix the digital gain register layout                                            |
| `0133-media-sun6i-isp-Show-the-staged-and-running-register.patch`                       | megous/cams          | media: sun6i-isp: Show the staged and running registers in debugfs                                  |
| `0134-media-sun6i-isp-Make-the-parameter-and-table-request.patch`                       | megous/cams          | media: sun6i-isp: Make the parameter and table requests rising edges                                |
| `0135-media-sun6i-isp-Add-the-demosaic-and-white-balance-m.patch`                       | megous/cams          | media: sun6i-isp: Add the demosaic and white balance modules                                        |
| `0136-media-sun6i-isp-Add-defect-pixel-correction-and-the-.patch`                       | megous/cams          | media: sun6i-isp: Add defect pixel correction and the YUV range compression                         |
| `0137-media-sun6i-isp-Copy-only-the-white-balance-records-.patch`                       | megous/cams          | media: sun6i-isp: Copy only the white balance records the hardware writes                           |
| `0138-media-sun6i-isp-Describe-what-the-white-balance-wind.patch`                       | megous/cams          | media: sun6i-isp: Describe what the white balance window actually sets                              |
| `0139-media-sun6i-isp-The-statistics-window-gives-the-zone.patch`                       | megous/cams          | media: sun6i-isp: The statistics window gives the zone size                                         |
| `0140-media-sun6i-isp-Document-the-reach-of-the-statistics.patch`                       | megous/cams          | media: sun6i-isp: Document the reach of the statistics grid                                         |
| `0141-media-sun6i-isp-Show-the-live-registers-and-allow-a-.patch`                       | megous/cams          | media: sun6i-isp: Show the live registers and allow a poke, in debugfs                              |
| `0142-media-hm5065-Add-raw-bayer-output.patch`                                          | megous/cams          | media: hm5065: Add raw bayer output                                                                 |
| `0143-media-hm5065-Allow-the-raw-bus-format-to-be-overridd.patch`                       | megous/cams          | media: hm5065: Allow the raw bus format to be overridden                                            |
| `0144-media-hm5065-Offer-raw-as-ten-bit-mode-over-the-eigh.patch`                       | megous/cams          | media: hm5065: Offer raw as ten bit mode over the eight bit bus                                     |
| `0145-media-sun6i-csi-Show-the-registers-and-allow-a-poke-.patch`                       | megous/cams          | media: sun6i-csi: Show the registers and allow a poke, in debugfs                                   |
| `0146-media-sun6i-csi-Feed-the-input-from-DRAM-with-the-pa.patch`                       | megous/cams          | media: sun6i-csi: Feed the input from DRAM with the pattern generator                               |
| `0147-media-sun6i-csi-Only-stop-the-source-if-it-was-start.patch`                       | megous/cams          | media: sun6i-csi: Only stop the source if it was started                                            |
| `0148-media-hm5065-Make-every-raw-size-reachable.patch`                                 | megous/cams          | media: hm5065: Make every raw size reachable                                                        |
| `0149-media-sun6i-csi-Do-not-validate-the-source-format-ag.patch`                       | megous/cams          | media: sun6i-csi: Do not validate the source format against a pattern                               |
| `0150-media-sun6i-csi-Make-the-pattern-generator-a-source-.patch`                       | megous/cams          | media: sun6i-csi: Make the pattern generator a source in the graph                                  |
| `0151-media-sun6i-isp-Default-the-bayer-offsets-to-unity-n.patch`                       | megous/cams          | media: sun6i-isp: Default the bayer offsets to unity, not one level bright                          |
| `0152-media-sun6i-isp-Default-the-bayer-offsets-to-zero.patch`                          | megous/cams          | media: sun6i-isp: Default the bayer offsets to zero                                                 |
| `0153-media-sun6i-isp-Add-the-optical-black-clamp.patch`                                | megous/cams          | media: sun6i-isp: Add the optical black clamp                                                       |
| `0154-media-sun6i-isp-Dump-the-whole-register-file-in-debu.patch`                       | megous/cams          | media: sun6i-isp: Dump the whole register file in debugfs                                           |
| `0155-media-sun6i-isp-Add-the-per-channel-optical-black-cl.patch`                       | megous/cams          | media: sun6i-isp: Add the per-channel optical black clamps                                          |
| `0156-media-sun6i-isp-Let-the-demosaic-minimums-be-set-apa.patch`                       | megous/cams          | media: sun6i-isp: Let the demosaic minimums be set apart                                            |
| `0157-media-sun6i-isp-Report-what-the-demosaic-measured.patch`                          | megous/cams          | media: sun6i-isp: Report what the demosaic measured                                                 |
| `0158-media-sun6i-isp-Correct-what-the-vendor-does-with-th.patch`                       | megous/cams          | media: sun6i-isp: Correct what the vendor does with the demosaic                                    |
| `0159-media-sun6i-csi-Take-the-bus-width-from-the-format-w.patch`                       | megous/cams          | media: sun6i-csi: Take the bus width from the format when there is no endpoint                      |
| `0161-media-sun6i-isp-reach-the-staged-registers-no-config.patch`                       | megous/cams          | media: sun6i-isp: reach the staged registers no config field names                                  |
| `0162-media-rkisp1-Raise-the-NoC-QoS-priority-of-the-ISP-s.patch`                       | megous/cams          | media: rkisp1: Raise the NoC QoS priority of the ISP's AXI masters                                  |
| `0163-media-rkisp1-Add-a-MIPI-additional-data-capture-vide.patch`                       | megous/cams          | media: rkisp1: Add a MIPI additional-data capture video node                                        |
| `0164-media-imx258-Emit-shield-pixel-PDAF-data-AF-window-v.patch`                       | megous/cams          | media: imx258: Emit shield-pixel PDAF data, AF window via selection                                 |
| `0001-usb-musb-sunxi-Avoid-enabling-host-side-code-on-SoCs.patch`                       | megous/musb          | usb: musb: sunxi: Avoid enabling host side code on SoCs where it's not used                         |
| `0002-usb-musb-Drop-CONFIG_USB_-_DMA-ifdefs-from-generic-c.patch`                       | megous/musb          | usb: musb: Drop CONFIG_USB_*_DMA #ifdefs from generic code                                          |
| `0003-usb-musb-Change-quirk-use-from-controller-id-to-beha.patch`                       | megous/musb          | usb: musb: Change quirk use from controller id to behavior description                              |
| `0004-usb-musb-Defer-request-giveback-from-queue-set_halt-.patch`                       | megous/musb          | usb: musb: Defer request giveback from queue/set_halt kick paths                                    |
| `0005-usb-musb-Fix-pointer-integer-casts-in-musb_rx_dma_is.patch`                       | megous/musb          | usb: musb: Fix pointer/integer casts in musb_rx_dma_iso_cppi41                                      |
| `0006-usb-musb-Don-t-skip-host-REQPKT-cleanup-without-a-DM.patch`                       | megous/musb          | usb: musb: Don't skip host REQPKT cleanup without a DMA controller                                  |
| `0007-usb-musb-Add-Allwinner-A64-USB-OTG-internal-DMA-supp.patch`                       | megous/musb          | usb: musb: Add Allwinner A64 USB-OTG internal DMA support                                           |
| `0008-dt-bindings-phy-sun50i-a64-usb-phy-Widen-phy_ctrl-in.patch`                       | megous/musb          | dt-bindings: phy: sun50i-a64-usb-phy: Widen phy_ctrl in the example                                 |
| `0009-dt-bindings-usb-sun4i-a10-musb-Add-A64-compatible-an.patch`                       | megous/musb          | dt-bindings: usb: sun4i-a10-musb: Add A64 compatible and idma region                                |
| `0010-dt-bindings-usb-allwinner-sun4i-a10-musb-Allow-idma-.patch`                       | megous/musb          | dt-bindings: usb: allwinner,sun4i-a10-musb: Allow idma region on A83T and H3                        |
| `0011-usb-musb-sunxi-Enable-internal-DMA-on-the-A83T.patch`                             | megous/musb          | usb: musb: sunxi: Enable internal DMA on the A83T                                                   |
| `0012-usb-musb-sunxi-Enable-internal-DMA-on-the-H3-H5.patch`                            | megous/musb          | usb: musb: sunxi: Enable internal DMA on the H3/H5                                                  |
| `0013-dmaengine-sun4i-Allow-clients-to-override-the-DDMA-t.patch`                       | megous/musb          | dmaengine: sun4i: Allow clients to override the DDMA timing parameters                              |
| `0014-usb-musb-sunxi-Add-A13-compatible.patch`                                          | megous/musb          | usb: musb: sunxi: Add A13 compatible                                                                |
| `0015-usb-musb-sunxi-Add-system-DMA-ddma-support-for-the-A.patch`                       | megous/musb          | usb: musb: sunxi: Add system DMA (ddma) support for the A13                                         |
| `0016-dt-bindings-usb-allwinner-sun4i-a10-musb-Add-A13-com.patch`                       | megous/musb          | dt-bindings: usb: allwinner,sun4i-a10-musb: Add A13 compatible and DMA channel                      |
| `0001-cpufreq-sun50i-Show-detected-CPU-bin-for-easier-debu.patch`                       | megous/clk           | cpufreq: sun50i: Show detected CPU bin, for easier debugging                                        |
| `0003-clk-sunxi-ng-Change-NKMP-algorithm-for-finding-facto.patch`                       | megous/clk           | clk: sunxi-ng: Change NKMP algorithm for finding factors                                            |
| `0004-clk-sunxi-ng-Shorten-wait-time-for-PLL-lock.patch`                                | megous/clk           | clk: sunxi-ng: Shorten wait time for PLL lock                                                       |
| `0005-clk-sunxi-ng-Mark-TWD-clocks-as-critical.patch`                                   | megous/clk           | clk: sunxi-ng: Mark TWD clocks as critical                                                          |
| `0006-clk-sunxi-ng-a64-Increase-PLL_AUDIO-base-frequency.patch`                         | megous/clk           | clk: sunxi-ng: a64: Increase PLL_AUDIO base frequency                                               |
| `0010-clk-sunxi-ng-a83t-Export-CLK_DRAM-for-devfreq.patch`                              | megous/clk           | clk: sunxi-ng: a83t: Export CLK_DRAM for devfreq                                                    |
| `0001-Input-cyttsp4-add-Cypress-TMA445-touchscreen-driver.patch`                        | megous/pb            | Input: cyttsp4 - add Cypress TMA445 touchscreen driver                                              |
| `0002-video-fbdev-EInk-display-driver-for-A13-based-Pocket.patch`                       | megous/pb            | video: fbdev: EInk display driver for A13 based PocketBooks                                         |
| `0003-regulator-tp65185x-Add-tp65185x-eInk-panel-regulator.patch`                       | megous/pb            | regulator: tp65185x: Add tp65185x eInk panel regulator driver                                       |
| `0004-regulator-tp65185-Add-hwmon-device-for-reading-tempe.patch`                       | megous/pb            | regulator: tp65185: Add hwmon device for reading temperature                                        |
| `0006-video-sun5i-eink-rework-to-a-palette-mode-V4L2-scano.patch`                       | megous/pb            | video: sun5i-eink: rework to a palette-mode V4L2 scanout driver                                     |
| `0007-video-sun5i-eink-use-the-vendor-layer-attributes-for.patch`                       | megous/pb            | video: sun5i-eink: use the vendor layer attributes for palette mode                                 |
| `0008-video-sun5i-eink-add-a-direct-32-bit-pin-word-pixel-.patch`                       | megous/pb            | video: sun5i-eink: add a direct 32-bit pin-word pixel format                                        |
| `0009-video-sun5i-eink-per-format-layer-attributes.patch`                               | megous/pb            | video: sun5i-eink: per-format layer attributes                                                      |
| `0010-video-sun5i-eink-Program-DEBE-in-the-vendor-epdc_hw_.patch`                       | megous/pb            | video: sun5i-eink: Program DEBE in the vendor epdc_hw_open order                                    |
| `0011-video-sun5i-eink-Write-the-palette-to-the-pipe0-pale.patch`                       | megous/pb            | video: sun5i-eink: Write the palette to the pipe0 palette table                                     |
| `0012-regulator-tps65185-Port-PocketBook-support-from-the-.patch`                       | megous/pb            | regulator: tps65185: Port PocketBook support from the tp65185x driver                               |
| `0013-video-sun5i-eink-Use-the-split-tps65185-supplies.patch`                           | megous/pb            | video: sun5i-eink: Use the split tps65185 supplies                                                  |
| `0014-video-sun5i-eink-Per-frame-metadata-in-a-leading-buf.patch`                       | megous/pb            | video: sun5i-eink: Per-frame metadata in a leading buffer header                                    |
| `0015-iio-adc-sun4i-gpadc-Don-t-busy-wait-100ms-on-every-t.patch`                       | megous/pb            | iio: adc: sun4i-gpadc: Don't busy-wait 100ms on every temperature read                              |
| `0001-dt-bindings-sound-Add-jack-type-property-to-sun8i-a3.patch`                       | megous/audio         | dt-bindings: sound: Add jack-type property to sun8i-a33-codec                                       |
| `0002-ASoC-sun8i-codec-Allow-the-jack-type-to-be-set-via-d.patch`                       | megous/audio         | ASoC: sun8i-codec: Allow the jack type to be set via device tree                                    |
| `0003-ASoC-sun8i-codec-Define-button-keycodes.patch`                                    | megous/audio         | ASoC: sun8i-codec: Define button keycodes                                                           |
| `0004-ASoC-sun8i-codec-Add-debug-output-for-jack-detection.patch`                       | megous/audio         | ASoC: sun8i-codec: Add debug output for jack detection                                              |
| `0005-ASoC-sun8i-codec-Set-jack_type-from-DT-in-probe.patch`                            | megous/audio         | ASoC: sun8i-codec: Set jack_type from DT in probe                                                   |
| `0006-ASoC-simple-card-Allow-to-define-pins-for-aux-jack-d.patch`                       | megous/audio         | ASoC: simple-card: Allow to define pins for aux jack devices                                        |
| `0007-dt-bindings-mfd-Add-codec-related-properties-to-AC10.patch`                       | megous/audio         | dt-bindings: mfd: Add codec related properties to AC100 PMIC                                        |
| `0008-ASoC-ac100-codec-Support-analog-part-of-X-Powers-AC1.patch`                       | megous/audio         | ASoC: ac100-codec: Support analog part of X-Powers AC100 codec                                      |
| `0009-ASoC-sun8i-codec-Add-support-for-digital-part-of-the.patch`                       | megous/audio         | ASoC: sun8i-codec: Add support for digital part of the AC100 codec                                  |
| `0010-ASoC-ec25-New-codec-driver-for-the-EC25-modem.patch`                              | megous/audio         | ASoC: ec25: New codec driver for the EC25 modem                                                     |
| `0011-ASoC-sun9i-hdmi-audio-Initial-implementation.patch`                               | megous/audio         | ASoC: sun9i-hdmi-audio: Initial implementation                                                      |
| `0012-ASoC-codecs-rt5640-Fix-output-mixer-input-channel-li.patch`                       | megous/audio         | ASoC: codecs: rt5640: Fix output mixer input channel list                                           |
| `0013-ASoC-codecs-rt5640-Fix-hpout-restore-when-lout-is-en.patch`                       | megous/audio         | ASoC: codecs: rt5640: Fix hpout restore when lout is enabled                                        |
| `0014-ASoC-codecs-rt5640-Add-input-mixer-input-volume-cont.patch`                       | megous/audio         | ASoC: codecs: rt5640: Add input mixer input volume controls                                         |
| `0015-ASoC-codecs-rt5640-Allow-to-control-single-ended-dif.patch`                       | megous/audio         | ASoC: codecs: rt5640: Allow to control single-ended/differential mode                               |
| `0016-ASoC-codecs-rt5640-Keep-the-codec-enabled-when-idle.patch`                        | megous/audio         | ASoC: codecs: rt5640: Keep the codec enabled when idle                                              |
| `0017-ASoC-codecs-rt5640-Add-support-for-power-supplies.patch`                          | megous/audio         | ASoC: codecs: rt5640: Add support for power supplies                                                |
| `0018-mfd-ac100-Allow-writes-to-the-ADDA-tuning-registers.patch`                        | megous/audio         | mfd: ac100: Allow writes to the ADDA tuning registers                                               |
| `0019-ASoC-ac100-codec-Enable-HBIAS-current-sensing-and-th.patch`                       | megous/audio         | ASoC: ac100-codec: Enable HBIAS current sensing and the internal osc                                |
| `0020-ASoC-sun8i-codec-Parametrize-jack-detection-per-vari.patch`                       | megous/audio         | ASoC: sun8i-codec: Parametrize jack detection per variant                                           |
| `0021-ASoC-sun8i-codec-Implement-jack-detection-for-the-AC.patch`                       | megous/audio         | ASoC: sun8i-codec: Implement jack detection for the AC100                                           |
| `0022-dt-bindings-mfd-x-powers-ac100-Allow-jack-type-in-th.patch`                       | megous/audio         | dt-bindings: mfd: x-powers,ac100: Allow jack-type in the codec node                                 |
| `0023-ASoC-ac100-Arm-HBIAS-statically-instead-of-through-t.patch`                       | megous/audio         | ASoC: ac100: Arm HBIAS statically instead of through the card DAPM                                  |
| `0024-ASoC-sun8i-codec-Clear-stale-HMIC-pendings-when-armi.patch`                       | megous/audio         | ASoC: sun8i-codec: Clear stale HMIC pendings when arming interrupts                                 |
| `0025-ASoC-sun8i-codec-Detect-an-accessory-already-inserte.patch`                       | megous/audio         | ASoC: sun8i-codec: Detect an accessory already inserted at boot                                     |
| `0026-ASoC-sun8i-codec-Fix-NULL-component-deref-in-jack-IR.patch`                       | megous/audio         | ASoC: sun8i-codec: Fix NULL component deref in jack IRQ                                             |
| `0001-drm-rockchip-Fix-panic-on-reboot-when-DRM-device-fai.patch`                       | megous/fixes         | drm/rockchip: Fix panic on reboot when DRM device fails to bind                                     |
| `0002-media-ov5648-Fix-call-to-pm_runtime_set_suspended.patch`                          | megous/fixes         | media: ov5648: Fix call to pm_runtime_set_suspended                                                 |
| `0003-drm-rockchip-dw-mipi-dsi-rockchip-Fix-ISP1-PHY-initi.patch`                       | megous/fixes         | drm/rockchip: dw-mipi-dsi-rockchip: Fix ISP1 PHY initialization                                     |
| `0004-wifi-mac80211-Fall-back-to-mandatory-rates-if-rate-s.patch`                       | megous/fixes         | wifi: mac80211: Fall back to mandatory rates if rate set matches no rate                            |
| `0005-usb-gadget-f_fs-Init-reset_work-at-alloc-to-avoid-ki.patch`                       | megous/fixes         | usb: gadget: f_fs: Init reset_work at alloc to avoid kill_sb WARN                                   |
| `0007-ASoC-rockchip-Fix-doubling-of-playback-speed-after-s.patch`                       | megous/fixes         | ASoC: rockchip: Fix doubling of playback speed after system sleep                                   |
| `0008-usb-serial-option-Add-reset_resume-callback-for-WWAN.patch`                       | megous/fixes         | usb: serial: option: Add 'reset_resume' callback for WWAN devices                                   |
| `0010-phy-rockchip-usbdp-Change-init-exit-callbacks-to-pow.patch`                       | megous/fixes         | phy: rockchip-usbdp: Change init/exit callbacks to power_on/off                                     |
| `0011-iio-adc-sun4i-gpadc-iio-Allow-to-use-sun5i-a13-gpadc.patch`                       | megous/fixes         | iio: adc: sun4i-gpadc-iio: Allow to use sun5i-a13-gpadc-iio from DT                                 |
| `0014-PCI-portdrv-Work-around-ITS-timeouts-on-poweroff-reb.patch`                       | megous/fixes         | PCI: portdrv: Work around ITS timeouts on poweroff/reboot on Orange Pi 5 Plus                       |
| `0015-watchdog-dw_wdt-Don-t-warn-when-the-optional-TOPs-ar.patch`                       | megous/fixes         | watchdog: dw_wdt: Don't warn when the optional TOPs array is absent                                 |
| `0016-iio-magn-st_magn-Add-SPI-IDs-matching-the-magn-compa.patch`                       | megous/fixes         | iio: magn: st_magn: Add SPI IDs matching the -magn compatibles                                      |
| `0017-mfd-core-Don-t-overwrite-sub-device-DMA-masks-with-u.patch`                       | megous/fixes         | mfd: core: Don't overwrite sub-device DMA masks with unset parent masks                             |
| `0018-soc-rockchip-grf-Convert-to-a-platform-driver.patch`                              | megous/fixes         | soc: rockchip: grf: Convert to a platform driver                                                    |
| `0019-ASoC-rockchip-i2s-Add-the-I2S_XFER-register-default.patch`                        | megous/fixes         | ASoC: rockchip: i2s: Add the I2S_XFER register default                                              |
| `0020-Input-goodix-don-t-warn-when-the-config-firmware-is-.patch`                       | megous/fixes         | Input: goodix - don't warn when the config firmware is missing                                      |
| `0021-usb-phy-generic-Only-request-the-vbus-regulator-when.patch`                       | megous/fixes         | usb: phy: generic: Only request the vbus regulator when it is wired                                 |
| `0022-clocksource-drivers-sun4i-Wait-for-pending-reload-be.patch`                       | megous/fixes         | clocksource/drivers/sun4i: Wait for pending reload before CTRL write                                |
| `0023-clocksource-drivers-sun4i-Report-failed-reprogrammin.patch`                       | megous/fixes         | clocksource/drivers/sun4i: Report failed reprogramming to clockevents                               |
| `0024-clocksource-drivers-sun4i-Verify-that-the-counter-ru.patch`                       | megous/fixes         | clocksource/drivers/sun4i: Verify that the counter runs after arming                                |
| `0025-clocksource-drivers-sun4i-Log-failed-arms-and-add-a-.patch`                       | megous/fixes         | clocksource/drivers/sun4i: Log failed arms and add a SysRq-y state dump                             |
| `0026-clocksource-drivers-sun4i-Never-program-a-zero-inter.patch`                       | megous/fixes         | clocksource/drivers/sun4i: Never program a zero interval                                            |
| `0027-clocksource-drivers-sun5i-Never-program-a-zero-inter.patch`                       | megous/fixes         | clocksource/drivers/sun5i: Never program a zero interval                                            |
| `0028-ASoC-rockchip-i2s-Switch-the-BCLK-pad-from-hw_params.patch`                       | megous/fixes         | ASoC: rockchip: i2s: Switch the BCLK pad from hw_params/hw_free, not trigger                        |
| `0030-mmc-Don-t-use-card_busy-shortcut-for-MMC_BUSY_ERASE.patch`                        | megous/fixes         | mmc: Don't use card_busy() shortcut for MMC_BUSY_ERASE                                              |
| `0033-rtc-ac100-Allow-the-alarm-to-wake-the-system.patch`                               | megous/fixes         | rtc: ac100: Allow the alarm to wake the system                                                      |
| `0034-irqchip-gic-Take-the-hardware-spinlock-around-GIC-ac.patch`                       | megous/fixes         | irqchip/gic: Take the hardware spinlock around GIC accesses on the A83T                             |
| `0035-clk-sunxi-ng-a83t-keep-the-hardware-spinlock-clock-o.patch`                       | megous/fixes         | clk: sunxi-ng: a83t: keep the hardware spinlock clock on                                            |
| `0001-drm-sun4i-Mark-one-of-the-UI-planes-as-a-cursor-one.patch`                        | megous/drm           | drm/sun4i: Mark one of the UI planes as a cursor one                                                |
| `0003-drm-panel-st7703-Fix-xbd599-timings-to-make-refresh-.patch`                       | megous/drm           | drm/panel: st7703: Fix xbd599 timings to make refresh rate exactly 60.006Hz                         |
| `0001-phy-sun4i-usb-Add-support-for-usb_role_switch.patch`                              | megous/anx           | phy: sun4i-usb: Add support for usb_role_switch                                                     |
| `0002-phy-sun4i-usb-Force-session-end-on-role-changes-ente.patch`                       | megous/anx           | phy: sun4i-usb: Force session end on role changes entering/leaving host                             |
| `0003-phy-sun4i-usb-Don-t-force-session-end-on-dr_mode-cha.patch`                       | megous/anx           | phy: sun4i-usb: Don't force session end on dr_mode change when role is claimed                      |
| `0004-regulator-axp20x-Add-support-for-vin-supply-for-driv.patch`                       | megous/anx           | regulator: axp20x: Add support for vin-supply for drivevbus                                         |
| `0005-regulator-axp20x-Turn-N_VBUSEN-to-input-on-x-powers-.patch`                       | megous/anx           | regulator: axp20x: Turn N_VBUSEN to input on x-powers,sense-vbus-en                                 |
| `0006-drm-bridge-dw-hdmi-Allow-to-accept-HPD-status-from-o.patch`                       | megous/anx           | drm/bridge: dw-hdmi: Allow to accept HPD status from other drivers                                  |
| `0007-drm-bridge-dw-hdmi-Report-HDMI-hotplug-events.patch`                              | megous/anx           | drm/bridge: dw-hdmi: Report HDMI hotplug events                                                     |
| `0008-usb-typec-anx7688-Add-driver-for-ANX7688-USB-C-HDMI-.patch`                       | megous/anx           | usb: typec: anx7688: Add driver for ANX7688 USB-C HDMI bridge                                       |
| `0009-usb-typec-anx7688-Claim-role-switch-at-boot-online-v.patch`                       | megous/anx           | usb: typec: anx7688: Claim role switch at boot, online vbus_in at connect                           |
| `0001-ARM-dts-allwinner-Make-microbuttons-work-as-power-of.patch`                       | megous/private       | ARM: dts: allwinner: Make microbuttons work as power off buttons                                    |
| `0001-arm64-dts-allwinner-sun50i-a64-Set-fifo-size-for-uar.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64: Set fifo-size for uarts                                          |
| `0017-arm64-dts-allwinner-sun50i-h5-Use-my-own-more-aggres.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-h5: Use my own more aggressive OPPs on H5                             |
| `0019-arm64-dts-allwinner-sun50i-a64-Increase-clock-latenc.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64: Increase clock-latency-ns to 2ms                                 |
| `0022-arm64-dts-allwinner-sun50i-h5-Add-missing-GPU-trip-p.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-h5: Add missing GPU trip point                                        |
| `0023-arm64-dts-allwinner-sun50i-a64-Fix-LRADC-compatible.patch`                        | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64: Fix LRADC compatible                                             |
| `0024-arm64-dts-allwinner-sun50i-a64-Enforce-consistent-MM.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64: Enforce consistent MMC numbering                                 |
| `0032-arm64-dts-allwinner-sun50i-a64-Change-A64-SoC-usb-ot.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64: Change A64 SoC usb otg compatible                                |
| `0034-arm64-dts-allwinner-sun50i-a64-pinephone-Add-front-b.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Add front/back cameras                                 |
| `0038-arm64-dts-allwinner-sun50i-a64-pinephone-Add-detaile.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Add detailed OCV to capactiy conversion table          |
| `0039-arm64-dts-allwinner-sun50i-a64-pinephone-Shorten-pos.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Shorten post-power-on-delay on mmcs                    |
| `0040-arm64-dts-allwinner-sun50i-a64-pinephone-Add-support.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Add support for Bluetooth audio                        |
| `0042-arm64-dts-allwinner-sun50i-a64-pinephone-Add-support.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Add support for modem audio                            |
| `0043-arm64-dts-allwinner-sun50i-a64-pinephone-Bump-I2C-fr.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Bump I2C frequency to 400kHz                           |
| `0044-arm64-dts-allwinner-sun50i-a64-pinephone-Add-interru.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Add interrupt pin for WiFi                             |
| `0045-arm64-dts-allwinner-sun50i-a64-pinephone-Power-off-t.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Power off the touch controller in sleep                |
| `0046-arm64-dts-allwinner-sun50i-a64-pinephone-Don-t-make-.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Don't make lradc keys a wakeup source                  |
| `0052-arm64-dts-allwinner-sun50i-a64-pinephone-Add-support.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinephone: Add support for Pinephone 1.2 beta                     |
| `0063-arm64-dts-allwinner-sun50i-a64-pinetab-Add-front-cam.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinetab: Add front camera                                         |
| `0064-arm64-dts-allwinner-sun50i-a64-pinetab-Enable-K101-I.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinetab: Enable K101-IM2BYL02 panel for PineTab                   |
| `0065-arm64-dts-allwinner-sun50i-a64-pinetab-Name-sound-ca.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinetab: Name sound card PineTab                                  |
| `0066-arm64-dts-allwinner-sun50i-a64-pinetab-Add-accelerom.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinetab: Add accelerometer                                        |
| `0067-arm64-dts-allwinner-sun50i-a64-pinetab-Enable-RTL872.patch`                       | megous/dts-allwinner | arm64: dts: allwinner: sun50i-a64-pinetab: Enable RTL8723CS bluetooth                               |
| `0001-ASoC-ac100-codec-Register-the-component-with-snd_soc.patch`                       | megous/orange-pi     | ASoC: ac100-codec: Register the component with snd_soc_register_component()                         |
| `media-videobuf2-dma-contig-sync-new-non-coherent-buffers-for-the-device.patch`         | media                | media: videobuf2: dma-contig: sync new non-coherent buffers for the device                          |
| `dma-sun6i-dma-add-sun50i-h616-support.patch`                                           | media                | dma: sun6i-dma: add sun50i-h616 support                                                             |
| `05-dt-bindings-mfd-x-powers-axp152-Add-polyphased-prope.patch`                         | backports            | dt-bindings: mfd: x-powers,axp152: Add polyphased property                                          |
| `06-mfd-axp20x-Refactor-axp20x_is_polyphase_slave.patch`                                | backports            | mfd: axp20x: Refactor axp20x_is_polyphase_slave()                                                   |
| `07-mfd-axp20x-Allow-programming-dual-phase-regulator-pa.patch`                         | backports            | mfd: axp20x: Allow programming dual-phase regulator pairs                                           |
| `08-mfd-axp20x-Support-tri-phase-setup.patch`                                           | backports            | mfd: axp20x: Support tri-phase setup                                                                |
| `09-arm64-dts-allwinner-a523-Mark-dual-phased-regulators.patch`                         | backports            | arm64: dts: allwinner: a523: Mark dual-phased regulators                                            |
| `21-Enable-uart1-on-Radxa-Cubie-A5E.patch`                                              | backports            | Enable BT on Radxa Cubie A5E                                                                        |
| `22-Enable-wifi-on-Radxa-Cubie-A5E.patch`                                               | backports            | Update WiFi patch on Radxa Cubie A5E                                                                |
| `23-fix-wifi-regulator-cubie-a5e.patch`                                                 | backports            | Add regulator-always-on for wifi on sun55i-a527-cubie-a5e.dts                                       |
| `0501-drv-mmc-sunxi-add-h5-emmc-compatible.patch`                                       | armbian              | drv:mmc:host:sunxi-mmc: add h5 emmc compatible                                                      |
| `arm64-dts-add-axp313a-pmic.patch`                                                      | armbian              | arm64: dts: allwinner: Add axp313a.dtsi                                                             |
| `arm64-dts-allwinner-sun55i-a523-add-e906-rproc-node.patch`                             | armbian              | arm64: dts: allwinner: a523: add E906 RISC-V remoteproc node                                        |
| `arm64-dts-allwinner-sun55i-t527-avaota-a1-enable-spi-lcd.patch`                        | armbian              | arm64: dts: allwinner: sun55i-t527-avaota-a1: Enable SPI LCD                                        |
| `arm64-dts-and-drivers-sun55i-t527-avaota-a1-st7789v-lcd-fix.patch`                     | armbian              | Avaota A1: fix ST7789V LCD write errors and panel geometry                                          |
| `arm64-dts-sun50i-a64.dtsi-adjust-thermal-trip-points.patch`                            | armbian              | arm64:dts:sun50i-a64.dtsi adjust thermal trip points                                                |
| `arm64-dts-sun50i-a64-force-mmc0-bus-width.patch`                                       | armbian              | arm64:dts: sun50i-a64 force mmc0 bus-width                                                          |
| `arm64-dts-sun50i-a64-pine64-add-spi0.patch`                                            | armbian              | arm64:dts: sun50i-a64-pine64 add spi0                                                               |
| `arm64-dts-sun50i-h5-orangepi-prime-add-regulator.patch`                                | armbian              | arm64:dts: sun50i-h5-orangepi-prime add regulator                                                   |
| `arm64-dts-sun50i-h616-bigtreetech-cb1.patch`                                           | armbian              | arm64: dts: sun50i-h616: Add BigTreeTech CB1 board support                                          |
| `arm64-dts-sun55i-a527-cubie-a5e-enable-spi-nor.patch`                                  | armbian              | arm64: dts: allwinner: Cubie A5E: enable SPI flash                                                  |
| `arm64-dts-sun55i-t527-avaota-a1-enable-wifi-bt.patch`                                  | armbian              | arm64: dts: allwinner: t527: avaota-a1: enable WiFi and Bluetooth                                   |
| `arm-arm64-dts-axp209-axp22x-axp81x-axp803-add-led-charger.patch`                       | armbian              | arm:arm64:dts: Add leds axp20x charger                                                              |
| `clk-sunxi-ng-a80-fix-the-audio-PLL.patch`                                              | armbian              | clk: sunxi-ng: a80: fix the audio PLL                                                               |
| `clk-sunxi-ng-a80-prepare-CPU-clusters-for-cpufreq.patch`                               | armbian              | clk: sunxi-ng: a80: prepare the CPU clusters for cpufreq                                            |
| `clk-sunxi-ng-a31-gate-then-ungate-PLL-CPU-after-rate-change.patch`                     | armbian              | clk: sunxi-ng: a31: gate then ungate PLL CPU after rate change                                      |
| `clk-sunxi-ng-h616-fix-the-emac-25m-clock-parent-and-divider.patch`                     | armbian              | clk: sunxi-ng: h616: Fix the EMAC 25 MHz clock parent and divider                                   |
| `dmaengine-sun6i-add-A80-support.patch`                                                 | armbian              | dmaengine: sun6i: add A80 support                                                                   |
| `Doc-dt-bindings-usb-allwinner-dwc3.patch`                                              | armbian              | Doc:dt-bindings:usb: add binding for DWC3 controller on Allwinner SoC                               |
| `drm-sun4i-a523-crtc-vblank-order.patch`                                                | armbian              | drm/sun4i: crtc: disable the TCON before the vblank                                                 |
| `drm-sun4i-backend-route-the-frontend-of-a-second-pipeline.patch`                       | armbian              | drm/sun4i: backend: route the frontend of a second pipeline                                         |
| `drm-sun4i-dw-hdmi-add-A80-support.patch`                                               | armbian              | drm/sun4i: dw-hdmi: add A80 support                                                                 |
| `drm-sun4i-frontend-fix-the-source-offset-filters-and-throughput-of-video-planes.patch` | armbian              | drm/sun4i: frontend: fix the source offset, filters and throughput of video planes                  |
| `drm-sun4i-let-a-video-player-under-X-show-an-overlay-plane-opt-in.patch`               | armbian              | drm/sun4i: let a video player under X show an overlay plane (opt-in)                                |
| `drv-asoc-sunxi-sun4i-codec-select-capture-source.patch`                                | armbian              | sound:soc:sunxi:sun4i-codec adcis select capture source                                             |
| `drv-asoc-sunxi-sun8i-codec-analog-enable-sound.patch`                                  | armbian              | sound:soc:sunxi:sun8i-codec-analog enable sound                                                     |
| `drv-char-add-dump-reg-sysinfo-drivers.patch`                                           | armbian              | Add dump_reg and sunxi-sysinfo drivers                                                              |
| `drv-clk-gate-add-regmap-gate-support.patch`                                            | armbian              | clk: gate: add support for regmap based gates                                                       |
| `drv-clk-sunxi-ng-fix-clock-handling-for-ccu-sun55i-a523.patch`                         | armbian              | clk: sunxi-ng: add A523 USB3 ref clock and reset                                                    |
| `drv-clk-sunxi-ng-ccu-common-atomic-lock-wait.patch`                                    | armbian              | [ARCHEOLOGY] clk: sunxi-ng: ccu_common: Replace ktime-dependent lock wait loop with udelay (#10119) |
| `drv-cpuidle-psci-no-idle-states-without-cpu-suspend.patch`                             | armbian              | cpuidle: psci: register no idle states when the firmware has no CPU_SUSPEND                         |
| `drv-clocksource-timer-fix-a64-timejump.patch`                                          | armbian              | drv:clocksource:arm_arch_timer fix a64 timejump                                                     |
| `drv-devfreq-sun8i-a33-mbus-disable-autorefresh.patch`                                  | armbian              | drivers: devfreq: sun8i-a33-mbus: disable autorefresh                                               |
| `drv-drm-panel-simple-add-olinuxino-lcd.patch`                                          | armbian              | drv:gpu:drm: panel-simple Add compability olinuxino lcd                                             |
| `drv-drm-sun4i-hdmi-add-audio-support.patch`                                            | armbian              | drv:gpu:drm:sun4i: Add HDMI audio support                                                           |
| `drv-iio-adc-axp20x-enable-hwmon-thermal.patch`                                         | armbian              | drv:iio:adc:axp20x_adc arm64:dts:axp803 hwmon enable thermal                                        |
| `drv-i2c-busses-mv64xxx-pin-runtime-pm.patch`                                           | armbian              | [ARCHEOLOGY] sunxi: pin mmc and i2c controllers to active to break circular PM deadlock (#10120)    |
| `drv-input-touchscreen-edt-ft5x06-retry-identify-after-bus-recovery.patch`              | armbian              | Input: edt-ft5x06 - retry identification after I2C bus recovery                                     |
| `drv-input-touchscreen-sun4i-ts-Enable-parsing.patch`                                   | armbian              | drv:input:touchscreen:sun4i-ts Enable parsing                                                       |
| `drv-input-tsc2007-add-polling-method.patch`                                            | armbian              | Optimize: TSC2007 touchscreen add polling method                                                    |
| `drv-iommu-sunxi-add-iommu-driver.patch`                                                | armbian              | iommu: sunxi: add sun55i (A523) IOMMU driver                                                        |
| `drv-leds-ws2812-add-h616-driver.patch`                                                 | armbian              | Add: ws2812 RGB driver for allwinner H616                                                           |
| `drv-mailbox-sun55i-add-msgbox-driver.patch`                                            | armbian              | mailbox: sun55i: add T527/A523 msgbox driver                                                        |
| `drv-mfd-axp20x-add-sysfs.patch`                                                        | armbian              | drv:mfd:axp20x add sysfs interface                                                                  |
| `drv-misc-sunxi-add-addr-mgt-driver-uwe5622.patch`                                      | armbian              | Add sunxi-addr driver - Used to fix uwe5622 bluetooth MAC addresses                                 |
| `drv-mmc-sunxi-add-r40-emmc-compatible.patch`                                           | armbian              | mmc: sunxi: add sun8i-r40-emmc compatible, fixes eMMC boot hang                                     |
| `drv-mmc-sunxi-pin-runtime-pm.patch`                                                    | armbian              | [ARCHEOLOGY] sunxi: pin mmc and i2c controllers to active to break circular PM deadlock (#10120)    |
| `drv-mtd-nand-add-h27ubg8t2btr-nand.patch`                                              | armbian              | drv:mtd:nand:raw:nand_ids.c add H27UBG8T2BTR-BC nand                                                |
| `drv-net-bluetooth-hci-ignore-def-link-policy-error.patch`                              | armbian              | [ARCHEOLOGY] bt-hci: ignore -22 for uwe5622                                                         |
| `drv-net-stmmac-dwmac-sun8i-fix-ephy-clock-leak.patch`                                  | armbian              | net: stmmac: dwmac-sun8i: Fix EPHY clock leak in get_ephy_nodes()                                   |
| `drv-net-stmmac-dwmac-sun8i-reset-mac-after-phy-init.patch`                             | armbian              | net: stmmac: sun8i: reset the MAC after PHY initialization                                          |
| `drv-net-phy-add-maxio-mae0621-phy-driver.patch`                                        | armbian              | drv: net: phy: Add Maxio MAE0621 PHY driver                                                         |
| `drv-net-phy-maxio-honor-rgmii-delay-modes.patch`                                       | armbian              | [ARCHEOLOGY] kickpi-k2b-v2: fix 1G Ethernet packet loss (RGMII delays)                              |
| `drv-net-usb-r8152-add-led-configuration-from-of.patch`                                 | armbian              | net: usb: r8152: add LED configuration from OF                                                      |
| `drv-net-wireless-brcmfmac-add-ap6330-firmware.patch`                                   | armbian              | [ARCHEOLOGY] Feat/add tanix tx6s axp313 (#10290)                                                    |
| `drv-nvmem-sunxi-add-chipid-serial-helpers.patch`                                       | armbian              | nvmem: sunxi_sid: add sunxi_get_soc_chipid, sunxi_get_serial                                        |
| `drv-nvmem-sunxi-add-h616-support.patch`                                                | armbian              | drv:nvmem:sunxi_sid: Support SID on H616                                                            |
| `drv-pci-sunxi-enable-pcie-support.patch`                                               | armbian              | pci: sunxi: add sun55i PCIe RC and DMA support                                                      |
| `drv-pci-sunxi-reset-unresponsive-endpoint.patch`                                       | armbian              | PCI: sunxi: reset the endpoint when the inherited link does not answer                              |
| `drv-phy-sun4i-usb-Allow-reset-line-to-be-shared.patch`                                 | armbian              | drv:phy: sun4i-usb: Allow reset line to be shared                                                   |
| `drv-pinctrl-sun50i-a64-disable-strict-mode.patch`                                      | armbian              | drv:pinctrl: pinctrl-sun50i-a64 disable_strict_mode                                                 |
| `drv-remoteproc-copy-rsc-table-to-iomem.patch`                                          | armbian              | remoteproc: copy the loaded resource table into MMIO memory                                         |
| `drv-remoteproc-sun55i-e906-add-rv-driver.patch`                                        | armbian              | [ARCHEOLOGY] sunxi-7.1: add E906 RISC-V remoteproc support                                          |
| `drv-rpmsg-char-bind-sunxi-channels.patch`                                              | armbian              | [ARCHEOLOGY] sunxi-7.1: add E906 RISC-V remoteproc support                                          |
| `drv-spidev-add-armbian-spi-dev-compatible.patch`                                       | armbian              | drv:spi:spidev Add armbian spi-dev compatible                                                       |
| `drv-spidev-fix-include-uapi-header.patch`                                              | armbian              | Fix include uapi spi spidev module                                                                  |
| `drv-spi-sun4i-fix-sck-low.patch`                                                       | armbian              | drv:spi:spi-sun4i.c spi bug low on sck                                                              |
| `drv-spi-sun6i-add-dual-read-support-for-the-h616.patch`                                | armbian              | spi: sun6i: Add dual read support for the H616                                                      |
| `drv-staging-rtl8723bs-AP-bugfix.patch`                                                 | armbian              | drv:staging:rtl8723bs: AP bugfix                                                                    |
| `drv-thermal-sun8i-guard-against-null-caldata.patch`                                    | armbian              | drv:thermal:sun8i: guard against NULL caldata in calibrate functions                                |
| `drv-usb-gadget-composite-rename-serial-manufacturer.patch`                             | armbian              | drv:usb:gadget:composite rename gadget serial console manufacturer                                  |
| `drv-video-st7796s-fb-tft-driver.patch`                                                 | armbian              | Add: FB_TFT ST7796S driver                                                                          |
| `dt-bindings-display-allwinner-add-h3-h5-tv-encoder-and-mixer1.patch`                   | armbian              | dt-bindings: display: allwinner: add H3/H5 TV encoder and H3                                        |
| `dt-bindings-display-allwinner-sun4i-a10-tv-encoder-add-an-output-port.patch`           | armbian              | dt-bindings: display: allwinner,sun4i-a10-tv-encoder: add an output port                            |
| `dt-bindings-display-dw-hdmi-add-sun55i-a523-and-sound-dai-cells.patch`                 | armbian              | dt-bindings: display: dw-hdmi: add sun55i A523 compatible and #sound-dai-cells                      |
| `dt-bindings-sound-simple-card-add-playback-capture-only.patch`                         | armbian              | dt-bindings: sound: simple-card: add playback-only and capture-only                                 |
| `dt-bindings-spi-sun6i-allow-dual-and-quad-spi-for-the-h616.patch`                      | armbian              | spi: dt-bindings: sun6i: Allow Dual SPI and Quad SPI for the H616                                   |
| `include-uapi-drm_fourcc-add-ARM-tiled-format-modifier.patch`                           | armbian              | include:uapi:drm_fourcc: add ARM tiled format modifier                                              |
| `pm-sleep-add-dpm-watchdog-to-all-phases.patch`                                         | armbian              | PM: sleep: Add DPM watchdog to prepare/late/early/noirq/complete phases                             |
| `dt-bindings-rtc-allwinner-sun4i-a10-rtc-add-the-external-32k-crystal.patch`            | armbian              | dt-bindings: rtc: allwinner,sun4i-a10-rtc: add the external 32k crystal                             |
| `rtc-sunxi-run-LOSC-from-the-external-32k-crystal-when-present.patch`                   | armbian              | rtc: sunxi: run LOSC from the external 32k crystal when present                                     |
| `soc-sunxi-mbus-add-the-A10-A20-Mali-GPU.patch`                                         | armbian              | soc: sunxi: mbus: add the A10/A20 Mali GPU                                                          |
| `soc-sunxi-mbus-restore-the-DMA-offset-when-a-driver-binds-again.patch`                 | armbian              | soc: sunxi: mbus: restore the DMA offset when a driver binds again                                  |
| `thermal-sun8i-add-A80-THS-support.patch`                                               | armbian              | thermal/drivers/sun8i: add A80 THS support                                                          |
| `wifi-brcmfmac-demote-unexpected-firmware-channel-message.patch`                        | armbian              | wifi: brcmfmac: demote unexpected firmware channel message to debug                                 |
| `wifi-brcmfmac-ignore-P2P-probe-requests-without-P2P-interface.patch`                   | armbian              | wifi: brcmfmac: ignore P2P probe requests without a P2P interface                                   |
| `sun55i-a523-cpu-ccu-1-update-bits.patch`                                               | armbian              | clk: sunxi-ng: add update_bits field (minimal backport of 'generalise update bit')                  |
| `sun55i-a523-cpu-ccu-2-dt-bindings.patch`                                               | armbian              | dt-bindings: clock: sun55i-a523-ccu: Add A523 CPU CCU clock controller                              |
| `sun55i-a523-cpu-ccu-3-driver.patch`                                                    | armbian              | clk: sunxi-ng: add support for the A523/T527 CPU CCU                                                |
| `sun55i-a523-cpu-ccu-4-dtsi-cpu-clocks.patch`                                           | armbian              | arm64: dts: allwinner: a523: add CPU clocks                                                         |
| `sun55i-a523-speedbin-0001-dt-bindings-opp-sun50i-Add-A523-operating-points.patch`      | armbian              | dt-bindings: opp: sun50i: Add A523 operating points                                                 |
| `sun55i-a523-speedbin-0002-cpufreq-dt-platdev-Blocklist-Allwinner-A523-family.patch`    | armbian              | cpufreq: dt-platdev: Blocklist Allwinner A523 family                                                |
| `sun55i-a523-speedbin-0003-cpufreq-sun50i-Add-A523-support.patch`                       | armbian              | cpufreq: sun50i: Add A523 support                                                                   |
| `sun55i-a523-speedbin-0004-arm64-dts-allwinner-a523-Add-CPU-OPP-tables.patch`           | armbian              | arm64: dts: allwinner: a523: Add CPU OPP tables                                                     |
| `a5e-0002-phy-allwinner-add-a523-usb-phy-config.patch`                                  | armbian              | phy: allwinner: sun4i-usb: add A523 configuration                                                   |
| `a5e-0005-dt-bindings-phy-sun4i-usb-add-a523-third-port.patch`                          | armbian              | dt-bindings: phy: sun4i-usb: add A523 third USB port                                                |

## Not taken

| Patch                                                                        | Why                                                                              |
| ---------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| `0005-ARM-sunxi-Add-A13-suspend-to-RAM-support.patch`                        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0012-ARM-sunxi-sunxi_cpu0_hotplug_support_set-is-not-supp.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0031-ARM-sunxi-Skip-secure-CNTVOFF-init-on-A83T-when-boot.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0032-ARM-sunxi-Select-ARM_PSCI-for-sun8i.patch`                             | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0002-ARM-dts-allwinner-Add-support-for-the-Sapomat-device.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0003-ARM-dts-sun8i-h3-orange-pi-one-Enable-all-gpio-heade.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0002-ARM-dts-allwinner-sun8i-a83t-Add-cedrus-video-codec-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0003-ARM-dts-allwinner-sun8i-a83t-Add-i2s0-pins.patch`                      | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0004-ARM-dts-allwinner-axp81x-Add-charger-LED.patch`                        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0007-ARM-dts-allwinner-sun8i-h3-Enable-hdmi-sound-card-on.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0008-ARM-dts-allwinner-sun8i-a83t-Add-hdmi-sound-card.patch`                | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0009-ARM-dts-allwinner-sun8i-a83t-Enable-hdmi-sound-card-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0016-ARM-dts-allwinner-sun8i-h3-Use-my-own-more-aggressiv.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0018-ARM-dts-allwinner-sun8i-a83t-Improve-CPU-OPP-tables-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0020-ARM-dts-allwinner-sun8i-a83t-Increase-clock-latency-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0021-ARM-dts-allwinner-sun8i-a83t-Add-missing-GPU-trip-po.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0026-ARM-dts-allwinner-sun5i-Allow-to-use-sun5i-a13-gpadc.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0027-ARM-dts-allwinner-sun5i-Add-soc-handle.patch`                          | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0028-ARM-dts-allwinner-sun8i-a83t-Add-SCPI-protocol.patch`                  | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0030-ARM-dts-allwinner-sun8i-a83t-Give-Linux-more-privile.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0033-ARM-dts-allwinner-sun8i-a83t-Add-MBUS-node.patch`                      | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0070-ARM-dts-allwinner-sun5i-a13-pocketbook-touch-lux-3-A.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0071-ARM-dts-allwinner-sun5i-a13-pocketbook-touch-lux-3-A.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0072-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-PN544-NFC-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0073-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-powerup-do.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0074-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-sound-supp.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0075-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-regulators.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0076-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-camera-sen.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0077-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-flash-led-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0078-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Enable-chargin.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0079-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-support-fo.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0080-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Increase-volta.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0081-ARM-dts-allwinner-sun8i-h2-plus-bananapi-m2-zero-Ena.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0082-ARM-dts-allwinner-sun8i-h3-orangepi-pc-Increase-max-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0085-ARM-dts-sun8i-a83t-Add-USB-OTG-DMA-register-region.patch`              | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0086-ARM-dts-sunxi-h3-h5-Add-USB-OTG-DMA-register-region.patch`             | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0087-ARM-dts-sun5i-Wire-up-USB-OTG-DMA.patch`                               | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0089-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Describe-camer.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0090-ARM-dts-allwinner-sun8i-a83t-Add-UART-DMA-channels.patch`              | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0091-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-pin-bank-s.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0092-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-speaker-am.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0093-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-touchscree.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0094-ARM-dts-allwinner-sun8i-a83t-Add-the-ISP.patch`                        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0095-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Enable-the-ISP.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0096-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Gate-the-speak.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0097-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-the-accele.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0098-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Smooth-backlig.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0099-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Enable-headset.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0100-ARM-dts-sun5i-pocketbook-touch-lux-3-Use-the-upstrea.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0101-ARM-dts-sun5i-pocketbook-touch-lux-3-Smooth-CIE-comp.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0102-ARM-dts-sun5i-pocketbook-touch-lux-3-Backlight-minim.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0103-ARM-dts-sun8i-a83t-tbs-a711-Use-edge-IRQ-for-the-NFC.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0104-ARM-dts-allwinner-sun8i-a83t-Use-the-non-secure-SCPI.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `0106-ARM-dts-allwinner-sun8i-a83t-tbs-a711-Add-DCDC-ramp-.patch`            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arch-arm-patch-flush-icache-earlier.patch`                                  | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-h3-nanopi-neo-Add-regulator-leds-mmc2.patch`                        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-h3-nanopi-neo-air-Add-regulator-camera-wifi-bluetooth-o.patch`      | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-h3-orangepi-2-Add-regulator-vdd-cpu.patch`                          | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun4i-a10-cubieboard-green-LED-mmc0-default-trigger.patch`          | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun4i-a10-emac-enable-dma.patch`                                    | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun4i-a10-pcduino-add-hdmi.patch`                                   | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun5i-a13-olinuxino-Add-panel-lcd-olinuxino-4.3-needed-.patch`      | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun5i-a13-olinuxino-micro-add-panel-lcd-olinuxino-4.3.patch`        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-add-the-external-32k-crystal.patch`                       | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-bananapro-add-AXP209-regulators.patch`                    | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-bananapro-add-hdmi-connector-de.patch`                    | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-cubietruck-add-alias-uart2.patch`                         | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-cubietruck-disable-oob-irq-brcm-wifi.patch`               | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-cubietruck-run-the-RTC-from-the-32k-crystal.patch`        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-cubietruck-vga-output-and-the-tv-encoders.patch`          | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-olimex-som-204-evb-olinuxino-micro-decrease-d.patch`      | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-olinuxino-lime2-enable-audio-codec.patch`                 | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-olinuxino-micro-emmc-Add-vqmmc-node.patch`                | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun7i-a20-orangepi-fix-ethernet-phy-mode.patch`                     | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-a83t-fix-cpu-opp-table.patch`                                 | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h2-plus-orangepi-zero-fix-usb_otg-dr_mode.patch`              | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h2-plus-orangepi-zero-fix-xradio-interrupt.patch`             | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h3-add-thermal-zones.patch`                                   | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h3-bananapi-m2-plus-add-wifi_pwrseq.patch`                    | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h3-nanopi-add-leds-pio-pins.patch`                            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h3-nanopi-duo2-enable-emac.patch`                             | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h3-orangepi-pc-plus-add-wifi_pwrseq.patch`                    | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-h3-reduce-opp-microvolt.patch`                                | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `ARM-dts-sun8i-h3-zeropi-drop-the-K1-power-key.patch`                        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `ARM-dma-mapping-do-not-cross-sparsemem-sections-in-dcache-clean-loop.patch` | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-r40-add-clk-out-a.patch`                                      | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-r40-bananapi-m2-ultra-add-codec-analog.patch`                 | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-r40-bananapi-m2-ultra-add-usb0-otg-host.patch`                | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun8i-v3s-s3-pinecube-enable-sound-codec.patch`                     | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-add-HDMI.patch`                                           | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-add-I2S1-and-HDMI-audio.patch`                            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-add-the-DMA-controller.patch`                             | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-add-thermal-sensor.patch`                                 | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-add-thermal-zone.patch`                                   | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-cpu-OPP-tables-and-thermal-trips.patch`                   | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-cubieboard4-add-CPU-supplies.patch`                       | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-cubieboard4-enable-Bluetooth.patch`                       | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-cubieboard4-enable-HDMI-audio.patch`                      | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-cubieboard4-enable-HDMI.patch`                            | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sun9i-a80-cubieboard4-enable-USB-host.patch`                        | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `arm-dts-sunxi-h3-h5.dtsi-add-i2s0-i2s1-pins.patch`                          | 32-bit arch/arm only: nothing our arm64 kernel builds                            |
| `build-makefile-config-shell-use-bash.patch`                                 | Armbian's overlay and image packaging in Kbuild; our build installs trees itself |
| `build-scripts-add-overlay-compilation.patch`                                | Armbian's overlay and image packaging in Kbuild; our build installs trees itself |
| `build-scripts-add-scr-fixup-support.patch`                                  | Armbian's overlay and image packaging in Kbuild; our build installs trees itself |
| `build-scripts-dtc-enable-symbols-node.patch`                                | Armbian's overlay and image packaging in Kbuild; our build installs trees itself |
| `drv-of-add-overlay-configfs-interface.patch`                                | a configfs overlay uAPI never merged upstream: no private uAPI                   |
| `0009-Revert-usb-dwc3-Abort-suspend-on-soft-disconnect-fai.patch`            | reverts an upstream fix: we follow mainline                                      |
| `0013-Revert-drm-sun4i-lvds-Invert-the-LVDS-polarity.patch`                  | reverts an upstream fix: we follow mainline                                      |
| `0160-Revert-media-sun6i-csi-Take-the-bus-width-from-the-f.patch`            | reverts an upstream fix: we follow mainline                                      |
| `media-videobuf2-Fix-dmabuf-cache-sync-flush-in-dma-contig.patch`            | ours, media-videobuf2-dma-contig-dmabuf-cpu-access-sync, covers it               |

## Fails to build on 7.3

`src/patch-sweep` `check` on 7.3.9 with our series as it stood before 2026-12-18's additions, then
pruned: the file that failed once the patch was applied with the rest. A todo in
`docs/todo/allwinner.md`.

| Patch                                                                                  | Fails in                                                             |
| -------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `sun50i-a64-olinuxino-1G.dts`                                                          | no longer applies once others are dropped                            |
| `sun50i-a64-olinuxino-1Ge16GW.dts`                                                     | no longer applies once others are dropped                            |
| `sun50i-a64-olinuxino-1Ge4GW.dts`                                                      | no longer applies once others are dropped                            |
| `sun50i-a64-olinuxino-1Gs16M.dts`                                                      | no longer applies once others are dropped                            |
| `sun50i-a64-olinuxino-2Ge8G.dts`                                                       | no longer applies once others are dropped                            |
| `sun50i-a64-recore-a5.dts`                                                             | no longer applies once others are dropped                            |
| `sun50i-a64-recore-a6.dts`                                                             | no longer applies once others are dropped                            |
| `sun50i-a64-recore-a7.dts`                                                             | no longer applies once others are dropped                            |
| `sun50i-a64-recore-a8.dts`                                                             | no longer applies once others are dropped                            |
| `sun50i-a64-recore.dts`                                                                | no longer applies once others are dropped                            |
| `sun50i-a64-recore.dtsi`                                                               | no longer applies once others are dropped                            |
| `sun50i-h313-x96q-lpddr3.dts`                                                          | no longer applies once others are dropped                            |
| `sun50i-h5-nanopi-k1-plus.dts`                                                         | no longer applies once others are dropped                            |
| `sun50i-h5-nanopi-m1-plus2.dts`                                                        | no longer applies once others are dropped                            |
| `sun50i-h5-nanopi-neo-core2.dts`                                                       | no longer applies once others are dropped                            |
| `sun50i-h5-nanopi-neo2-v1.1.dts`                                                       | no longer applies once others are dropped                            |
| `sun50i-h5-pbstvstick.dts`                                                             | no longer applies once others are dropped                            |
| `sun50i-h6-inovato-quadra.dts`                                                         | no longer applies once others are dropped                            |
| `sun50i-h616-bigtreetech-cb1-emmc.dts`                                                 | no longer applies once others are dropped                            |
| `sun50i-h616-bigtreetech-cb1-sd.dts`                                                   | no longer applies once others are dropped                            |
| `sun50i-h616-gpu-opp.dtsi`                                                             | no longer applies once others are dropped                            |
| `sun50i-h616-sovol-sv08-max.dts`                                                       | no longer applies once others are dropped                            |
| `sun50i-h616-sovol-sv08.dts`                                                           | no longer applies once others are dropped                            |
| `sun50i-h616-sovol-zero.dts`                                                           | no longer applies once others are dropped                            |
| `sun50i-h616-tanix-tx6s-axp313.dts`                                                    | no longer applies once others are dropped                            |
| `sun50i-h616-tanix-tx6s.dts`                                                           | no longer applies once others are dropped                            |
| `sun50i-h618-bananapi-m4-berry.dts`                                                    | no longer applies once others are dropped                            |
| `sun50i-h618-bananapi-m4-zero-rev-2.dts`                                               | no longer applies once others are dropped                            |
| `sun50i-h618-bananapi-m4-zero.dts`                                                     | no longer applies once others are dropped                            |
| `sun50i-h618-bananapi-m4.dtsi`                                                         | no longer applies once others are dropped                            |
| `sun50i-h618-kickpi-k2b-v2.dts`                                                        | no longer applies once others are dropped                            |
| `sun50i-h618-kickpi-k2b.dts`                                                           | no longer applies once others are dropped                            |
| `sun50i-h618-mellow-fly-c5.dts`                                                        | no longer applies once others are dropped                            |
| `sun50i-h618-walnutpi-1b.dts`                                                          | no longer applies once others are dropped                            |
| `sun50i-h618-walnutpi-box.dts`                                                         | no longer applies once others are dropped                            |
| `sun50i-h618-walnutpi-cm1.dtsi`                                                        | no longer applies once others are dropped                            |
| `sun50i-h618-walnutpi-zerow.dts`                                                       | no longer applies once others are dropped                            |
| `sun50i-h618-walnutpi.dtsi`                                                            | no longer applies once others are dropped                            |
| `0014-arm64-dts-allwinner-sun50i-a64-Enable-hdmi-sound-car.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-bananapi-m64.dts            |
| `arm64-dts-sun50i-a64-nanopi-fix-ethernet-phy-mode.patch`                              | arch/arm64/boot/dts/allwinner/sun50i-a64-nanopi-a64.dts              |
| `arm64-dts-sun50i-a64-olinuxino-emmc-enable-bluetooth.patch`                           | arch/arm64/boot/dts/allwinner/sun50i-a64-olinuxino-emmc.dts          |
| `arm64-dts-sun50i-a64-olinuxino-add-regulator-audio-mmc.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-a64-olinuxino.dts               |
| `arm64-dts-sun50i-a64-orangepi-win-add-alias-ethernet1.patch`                          | arch/arm64/boot/dts/allwinner/sun50i-a64-orangepi-win.dts            |
| `arm64-dts-sun50i-a64-pine64-enable-wifi-mmc1.patch`                                   | arch/arm64/boot/dts/allwinner/sun50i-a64-pine64.dts                  |
| `0049-arm64-dts-allwinner-sun50i-a64-pinephone-Workaround-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.0.dts           |
| `0049-arm64-dts-allwinner-sun50i-a64-pinephone-Workaround-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.1.dts           |
| `0061-arm64-dts-allwinner-sun50i-a64-pinephone-Sense-VBUS-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.2.dts           |
| `arm64-dts-sun50i-a64-pinephone-fix-mailbox.patch`                                     | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-a64-sopine-baseboard-enable-Bluetooth.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-a64-sopine-baseboard.dts        |
| `0014-arm64-dts-allwinner-sun50i-a64-Enable-hdmi-sound-car.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-teres-i.dts                 |
| `arm64-dts-sun50i-h5-add-cpu-opp-refs.patch`                                           | arch/arm64/boot/dts/allwinner/sun50i-h5-bananapi-m2-plus.dts         |
| `0015-arm64-dts-allwinner-sun50i-h5-Enable-hdmi-sound-card.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h5-emlid-neutis-n5-devboard.dts |
| `arm64-dts-sun50i-h5-nanopi-neo-plus2-add-cpu-supply.patch`                            | arch/arm64/boot/dts/allwinner/sun50i-h5-nanopi-neo-plus2.dts         |
| `arm64-dts-sun50i-h5-nanopi-neo2-add-regulator-led-trigger.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h5-nanopi-neo2.dts              |
| `arm64-dts-sun50i-h5-nanopi-r1s-h5-add-ehci1-address-cells.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h5-nanopi-r1s-h5.dts            |
| `arm64-dts-sun50i-h5-orangepi-pc2-add-spi-flash.patch`                                 | arch/arm64/boot/dts/allwinner/sun50i-h5-orangepi-pc2.dts             |
| `arm64-dts-sun50i-h5-orangepi-prime-enable-power-button.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-h5-orangepi-prime.dts           |
| `arm64-dts-sun50i-h5-orangepi-zero-plus-add-regulator.patch`                           | arch/arm64/boot/dts/allwinner/sun50i-h5-orangepi-zero-plus.dts       |
| `0015-arm64-dts-allwinner-sun50i-h5-Enable-hdmi-sound-card.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h5-orangepi-zero-plus2.dts      |
| `arm64-dts-sun50i-h5-add-thermal-zones.patch`                                          | arch/arm64/boot/dts/allwinner/sun50i-h5.dtsi                         |
| `0012-arm64-dts-allwinner-sun50i-h6-Enable-hdmi-sound-card.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h6-beelink-gs1.dts              |
| `arm64-dts-sun50i-h6-orangepi-3-delete-node-spi0.patch`                                | arch/arm64/boot/dts/allwinner/sun50i-h6-orangepi-3.dts               |
| `arm64-dts-sun50i-h6-orangepi-lite2-spi0-usb3phy-dwc3-enable.patch`                    | arch/arm64/boot/dts/allwinner/sun50i-h6-orangepi-lite2.dts           |
| `arm64-dts-sun50i-h6-orangepi-increase-vdd-cpu-max-volt.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-h6-orangepi.dtsi                |
| `arm64-dts-sun50i-h6-pine-h64-add-wifi-rtl8723cs.patch`                                | arch/arm64/boot/dts/allwinner/sun50i-h6-pine-h64.dts                 |
| `0403-arm64-dts-sun50i-h6-enable-ac200-codec.patch`                                    | arch/arm64/boot/dts/allwinner/sun50i-h6-tanix-tx6-mini.dts           |
| `arm64-dts-sun50i-h6-h616-add-sunxi-info-nodes.patch`                                  | arch/arm64/boot/dts/allwinner/sun50i-h6.dtsi                         |
| `arm64-dts-sun50i-h616-orangepi-zero-add-mmc-aliases.patch`                            | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero.dtsi         |
| `arm64-dts-sun50i-h616-orangepi-zero2-spi-nor-dual-read.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero2.dts         |
| `arm64-dts-sun50i-h618-orangepi-zero2w-zero3-cpu-dvfs.dtsi.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h618-orangepi-zero3.dts         |
| `a5e-0004-arm64-dts-allwinner-a527-cubie-a5e-add-usb3-mux.patch`                       | arch/arm64/boot/dts/allwinner/sun55i-a527-cubie-a5e.dts              |
| `7006-arm64-dts-sun55i-a523-hdmi-audio.patch`                                          | arch/arm64/boot/dts/allwinner/sun55i-t527-orangepi-4a.dts            |
| `0011-clk-sunxi-ng-a64-Allow-PLL-MIPI-down-to-432-MHz.patch`                           | drivers/clk/sunxi-ng/ccu-sun50i-a64.c                                |
| `0048-arm64-dts-allwinner-sun50i-a64-pinephone-Add-supply-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.0.dts           |
| `0048-arm64-dts-allwinner-sun50i-a64-pinephone-Add-supply-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.1.dts           |
| `0059-arm64-dts-allwinner-sun50i-a64-pinephone-Increase-ba.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.2.dts           |
| `0088-arm64-dts-allwinner-sun50i-a64-pinephone-Add-speaker.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-h5-nanopi-r1s-h5-add-rtl8153-support.patch`                          | arch/arm64/boot/dts/allwinner/sun50i-h5-nanopi-r1s-h5.dts            |
| `0004-arm64-dts-allwinner-Enable-uart1-on-Orange-Pi-PC2.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-h5-orangepi-pc2.dts             |
| `arm64-dts-sun50i-h5-orangepi-prime-add-rtl8723cs.patch`                               | arch/arm64/boot/dts/allwinner/sun50i-h5-orangepi-prime.dts           |
| `0029-ARM-dts-allwinner-sunxi-h3-h5-Add-SCPI-protocol.patch`                           | arch/arm64/boot/dts/allwinner/sun50i-h5.dtsi                         |
| `arm64-dts-sun50i-h6-orangepi-3-add-ruart-alias.patch`                                 | arch/arm64/boot/dts/allwinner/sun50i-h6-orangepi-3.dts               |
| `arm64-dts-sun50i-h6-fix-emmc-compatible.patch`                                        | arch/arm64/boot/dts/allwinner/sun50i-h6.dtsi                         |
| `arm64-dts-sun50i-h616-orangepi-zero2-zero3-add-wifi.patch`                            | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero.dtsi         |
| `arm64-dts-sun50i-h616-orangepi-zero2-fix-emac-rx-delay.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero2.dts         |
| `arm64-dts-sun50i-h616-thermal-gpu-cooling.patch`                                      | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `0302-arm64-dts-sun50i-h618-orangepi-zero2w-add-emac-sound.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h618-orangepi-zero2w.dts        |
| `arm64-dts-sun50i-h616-h618-orangepi-vdd-sys-900mv-floor.patch`                        | arch/arm64/boot/dts/allwinner/sun50i-h618-orangepi-zero3.dts         |
| `arm64-dts-sun55i-a527-cubie-a5e-spi-nor-generic-compatible.patch`                     | arch/arm64/boot/dts/allwinner/sun55i-a527-cubie-a5e.dts              |
| `7002-clk-and-dts-sun55i-a523.patch`                                                   | arch/arm64/boot/dts/allwinner/sun55i-t527-orangepi-4a.dts            |
| `0007-clk-sunxi-ng-a64-Set-CPUX-PLL-constraints-per-the-da.patch`                      | drivers/clk/sunxi-ng/ccu-sun50i-a64.c                                |
| `0009-clk-sunxi-ng-h3-Set-CPUX-PLL-constraints-per-the-dat.patch`                      | drivers/clk/sunxi-ng/ccu-sun8i-h3.c                                  |
| `7005-clk-and-dts-sun55i-a523-remoteproc.patch`                                        | no longer applies once others are dropped                            |
| `sun55i-a523-speedbin-0005-arm64-dts-allwinner-a527-cubie-a5e-Enable-CPU-freque.patch` | no longer applies once others are dropped                            |
| `arm64-dts-sun55i-a527-cubie-a5e-cpu-thermal-backstop.patch`                           | no longer applies once others are dropped                            |
| `arm64-dts-sun55i-a527-cubie-a5e-disable-npu.patch`                                    | no longer applies once others are dropped                            |
| `a5e-0001-clk-sunxi-ng-add-a523-usb3-clocks.patch`                                     | no longer applies once others are dropped                            |
| `0041-arm64-dts-allwinner-sun50i-a64-pinephone-Enable-inte.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.0.dts           |
| `0047-arm64-dts-allwinner-sun50i-a64-pinephone-Set-minimum.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.1.dts           |
| `0047-arm64-dts-allwinner-sun50i-a64-pinephone-Set-minimum.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.2.dts           |
| `0060-arm64-dts-allwinner-sun50i-a64-pinephone-Add-missing.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-h6.dtsi-improve-thermals.patch`                                      | arch/arm64/boot/dts/allwinner/sun50i-h6.dtsi                         |
| `arm64-dts-sun50i-h616-orangepi-zero2-fix-led-functions.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero.dtsi         |
| `arm64-dts-sun50i-h616-orangepi-zero2-add-spi-nor-supply.patch`                        | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero2.dts         |
| `arm64-dts-sun50i-h616-thermal-trips-and-cooling-maps.patch`                           | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `arm64-dts-sun55i-a527-cubie-a5e-spi-nor-supply.patch`                                 | arch/arm64/boot/dts/allwinner/sun55i-a527-cubie-a5e.dts              |
| `arm64-dts-sun55i-t527-orangepi-4a-enable-pcie-combophy.patch`                         | arch/arm64/boot/dts/allwinner/sun55i-t527-orangepi-4a.dts            |
| `0036-arm64-dts-allwinner-sun50i-a64-pinephone-Add-modem-p.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.0.dts           |
| `0037-arm64-dts-allwinner-sun50i-a64-pinephone-Fix-BH-mode.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.1.dts           |
| `0036-arm64-dts-allwinner-sun50i-a64-pinephone-Add-modem-p.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.2.dts           |
| `0058-arm64-dts-allwinner-sun50i-a64-pinephone-Define-jack.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-h6.dtsi-add-pinctrl-pins-for-spi.patch`                              | arch/arm64/boot/dts/allwinner/sun50i-h6.dtsi                         |
| `arm64-dts-sun50i-h616-orangepi-zero2-enable-expansion-board-usb.patch`                | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero.dtsi         |
| `arm64-dts-sun50i-h616-orangepi-zero2-enable-ahub-dam-card.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero2.dts         |
| `arm64-dts-sun50i-h616-add-cpu-idle-states.patch`                                      | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `arm64-dts-sun55i-a527-cubie-a5e-enable-usbc-pcie-combophy.patch`                      | arch/arm64/boot/dts/allwinner/sun55i-a527-cubie-a5e.dts              |
| `0035-arm64-dts-allwinner-sun50i-a64-pinephone-Add-Type-C-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.0.dts           |
| `0035-arm64-dts-allwinner-sun50i-a64-pinephone-Add-Type-C-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.1.dts           |
| `0035-arm64-dts-allwinner-sun50i-a64-pinephone-Add-Type-C-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone-1.2.dts           |
| `0057-arm64-dts-allwinner-sun50i-a64-pinephone-Define-orie.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-h6-Add-r_uart-uart2-3-pins.patch`                                    | arch/arm64/boot/dts/allwinner/sun50i-h6.dtsi                         |
| `arm64-dts-sun50i-h616-orangepi-zero-add-gpu-opp.patch`                                | arch/arm64/boot/dts/allwinner/sun50i-h616-orangepi-zero.dtsi         |
| `arm64-dts-sun50i-h616-increase-bl31-reserved-memory.patch`                            | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `0056-arm64-dts-allwinner-sun50i-a64-pinephone-Define-orie.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `0402-arm64-dts-sun50i-h6-add-ac200-codec.patch`                                       | arch/arm64/boot/dts/allwinner/sun50i-h6.dtsi                         |
| `arm64-dts-sun50i-h616-bananapi-m4-zero-add-pinctrl.patch`                             | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `0055-arm64-dts-allwinner-sun50i-a64-pinephone-Use-newer-j.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `0401-arm64-dts-sun50i-h6-add-ac200-ephy.patch`                                        | arch/arm64/boot/dts/allwinner/sun50i-h6.dtsi                         |
| `arm64-dts-sun50i-h616-bananapi-m4-berry-fix-rgmii-pins.patch`                         | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `0054-arm64-dts-allwinner-sun50i-a64-pinephone-Add-reboot-.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-h616-add-pwm-nodes.patch`                                            | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `0053-arm64-dts-allwinner-sun50i-a64-pinephone-Add-power-s.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-h616-bigtreetech-cb1-emac1-ac300.patch`                              | arch/arm64/boot/dts/allwinner/sun50i-h616-bigtreetech-cb1.dtsi       |
| `arm64-dts-sun50i-h616-add-lradc-keys.patch`                                           | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `0051-arm64-dts-allwinner-sun50i-a64-pinephone-Enable-Pine.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `arm64-dts-sun50i-h616-add-i2c-uart-pinctrl.patch`                                     | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `0050-arm64-dts-allwinner-sun50i-a64-pinephone-Add-support.patch`                      | arch/arm64/boot/dts/allwinner/sun50i-a64-pinephone.dtsi              |
| `0701-arm64-dts-sun50i-h616-orangepi-zero-enable-sound.patch`                          | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
| `drv-asoc-sunxi_v2-mach-bind-a-dai-without-streams-as-an-aux-device.patch`             | no longer applies once others are dropped                            |
| `0301-arm64-dts-sun50i-h616-add-emac1-rmii-pins.patch`                                 | arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi                       |
