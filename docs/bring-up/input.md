# USB, remote, buttons, LEDs, front panel

## Do

1. **USB**: one device a generation, each on its own path: a USB 3 stick or SSD (`5000M`, `uas`), a
   USB 2 stick (`480M`, `usb-storage`), a keyboard, mouse or receiver (`12M`, HID). Ask for all
   three at once, each said disposable or not. `lsusb -t` first, then each stick under `fio` and
   `stress-ng` together; `fio` sized to the link, 256 MB read and 128 MB write on `480M`, 1 GB on
   `5000M`; raw reads `--readonly`, writes only to a disposable one.
2. **IR, every remote stock knows, before any key is pressed**: the batch's remote is one of several
   stock answers. `src/remote-mapper` reads them all from stock's tree and key layouts (`dump.md`
   step 7), each key normalized to the canonical keymap in `docs/remote-keymap.md`, and names the
   mainline keymaps that already hold one; the keys it leaves waiting are named from photos and
   presses. `ir-keytable -s rcN -p all -t` decodes with no keymap. After a cold boot,
   `ir-keytable -r` lists every remote's buttons.
3. **The front panel, end to end**: its map from stock's driver (`dump.md` step 7,
   `src/display-mapper`) is the tree's node, on an `i2c-gpio` or `spi-gpio` bus with a tm16xx
   compatible; each icon is named by the function `tvb-base`'s panel service lights (`lan`, `wlan`,
   `usb`, `sd`, `hdmi`, `bluetooth`, `power`, `play`, `pause`, `colon`). The board's kernel builds
   `tvb-tm16xx-modules`; on the box the clock runs and `box.py --suite input` prints `panel.icons`.
4. **The human's presses**, last: under `evtest`, saying the order; each button's icon seen, on the
   remote or a photo, before its key is chosen.

## Bites

- **A stick is another board's image until `lsblk -f` says not.**
- **USB 3 is judged by its BOS capability**, not `bcdUSB`, the device plugged straight in.
- **The keymap lives in one layer**: a keymap the tree names, never one corrected by `hwdb`, which
  `ir-keytable -a` undoes at every add. A built-in IR driver probes before the rootfs and finds no
  keymap: build it as a module.
- **A bound node is the receiver, not the remote**: IR is ✅ only on key events.
- **A name in a message is not an icon**: "rewind" was `|<<`.
- **An icon named by a function the panel service lacks stays dark**: add the function to
  `base/front-panel-icons` with its test in `box.py`, or say in `board.md` why it stays dark.

## Check

- [ ] **U1** `lsusb -t`: no USB 2 hub in the way
- [ ] **U2** USB 3 judged by its BOS capability, at `5000M` on `uas`
- [ ] **U3** USB 2 at `480M`, a stick in at power-on enumerating as one plugged in after does
- [ ] **U4** Every port under `fio` and `stress-ng` together, stable
- [ ] **U5** 👤 Hotplug on every port
- [ ] **U6** USB 1.1 at `12M`: a keyboard, mouse or receiver enumerates, its inputs appear
- [ ] **R1** `ir-keytable -r` lists every button, against the canonical keymap
- [ ] **R2** 👤 A remote the keymap doc lacks: every button under `evtest`, over IR and over BLE
- [ ] **R3** 👤 The remote cold-boots the box; each button registers or does its job; the recovery
      button reaches the service mode with our loader on the eMMC, not only the factory's
- [ ] **R4** Every on-board input — IR, CEC, a button — has a name in `/dev/input`, from
      `base/input-names.rules`
- [ ] **R5** A recovery button the kernel sees sends `KEY_VENDOR` on `/dev/input/recovery-button`; a
      FEL or maskrom button only the boot ROM reads is ➖
- [ ] **J1** The panel's node is `src/display-mapper`'s from stock's driver, every icon named by a
      function the panel service lights or its reason in `board.md`
- [ ] **J2** `tvb-tm16xx-modules-<release>` installed with the kernel, the driver bound:
      `/sys/class/leds/display` present, `dmesg | grep tm16xx` clean
- [ ] **J3** `tvb-front-panel.timer` active; `box.py`'s `panel.icons` passes
- [ ] **J4** 👤 The clock shows the time; each icon lit alone matches the one printed on the panel;
      with no box here, the product photos show the icons stock's code names
- [ ] **R7** The keymap holds every remote `remote-mapper` finds in stock, each key canonical or its
      wait named in `board.md`
- [ ] **E1** 👤 The LEDs on, off and asleep match the factory's
