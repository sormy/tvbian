# Boot

From loaders to an installed system, and how a running box is changed without losing it.

## Do

1. **The board data**: copy the closest `boards/<board>/`, change only what the dump says.
   - `board.conf`: `BOARD_ID`, `BOARD_NAME`, `BOARD_PCB`, `BOARD_DATE`, `BOARD_FAMILY`,
     `BOARD_HOSTNAME`, `BOARD_KERNEL`, `BOARD_UBOOT`, `BOARD_DEPENDS`, `BOARD_FACTS` (what the
     factory tree cannot say, as a pin bank's voltage, `vcc-pg=1800`), the `_DTB_SOURCE` and
     `_DTB_TARGET` bases, `BOARD_HOME` and `BOARD_STORE`, and the family's own keys. `BOARD_CMDLINE`
     holds the family's and board's kernel parameters, written out: the serial console and its
     `earlycon`; `cma=`, the pool, a player's peak plus a margin as `docs/video-support.md` measures
     it; `video=Composite-1:d` where there is composite. The distro's follow it, from
     `boards/common/cmdline.conf`.
   - A box that runs a listed board's image unchanged is an alias, not a board:
     `boards/<id>/alias.conf` with `BOARD_ALIAS_OF`, its name, PCB and links; its photos in
     `docs/<id>/`.
   - `package.list`: mode, repo file, install path, at Debian's paths; `link <target> <dest>` makes
     a symlink.
   - **Firmware is per chip, the SoC's blocks counted**: `tvb-firmware-<chip>` from
     `firmware/<chip>/`, by its recipe in `packages/`, the vendor's from the stock image, assumed
     the same on every board. A file keeps its stock name, mapped by its recipe's `.install` file to
     what the driver asks for; settings variants (Seekwave's RF NV by antenna) ship in the chip
     package, the board picking one with a `link`. Firmware only one board needs goes in its own
     package, at `/usr/lib/tvb/firmware`, searched first.
2. **The loaders**, by family:

   | Family    | Factory, kept           | Ours                                           |
   | --------- | ----------------------- | ---------------------------------------------- |
   | Rockchip  | the idbloader: DDR init | U-Boot, with `uboot.dts` from the factory tree |
   | Amlogic   | U-Boot, and its tree    | mainline U-Boot, chain-loaded, no board tree   |
   | Allwinner | boot0's DRAM settings   | mainline SPL and U-Boot, settings from boot0   |

   The service-mode loader never depends on the board tree: a tree bug must not take the way in
   away.

   Check the configured kernel drivers for enabled tree nodes and their clock, reset and regulator
   providers before building the first image. A leaf driver alone does not complete its probe chain.

3. **RAM before anything else**: `stress-ng --vm` over most of RAM on the first boot; `mtest` over
   every range first, optionally, where the service-mode U-Boot sizes every bank. A box that fails
   only under memory load has a RAM fault until shown otherwise.
4. **Confirm the boot medium before writing it**: the selected connector must be present on the
   delivered box, and its bootloader must support that medium. A family sibling's connector is no
   evidence for this board. **Use SD when a slot is available**, with the eMMC untouched. FEL is for
   identification, backup and recovery; do not upload a kernel through FEL when SD is available.
   Without SD, use a supported USB stick or a RAM boot through the service mode.
5. **Network first**: a boot that comes up on Ethernet or Wi-Fi and takes `ssh`; the USB Ethernet
   adapter stands in until the board's own works (`r8152` is in every family's kernel). On the first
   login, use the expired root password `1234` and set a new one when prompted. From the host, run
   `ssh-copy-id root@<hostname>.local` to install the SSH public key for unattended bring-up. If
   using the console, add the public key to `/root/.ssh/authorized_keys` on the box. Verify from the
   host with `ssh -o BatchMode=yes root@<hostname>.local true`.
6. **Install** with `tvb-install` from external media, which keeps what the family's preserve list
   names; a box that boots none is written over the service mode.
7. **Changing a running box**, every tree or kernel change:
   1. a second way in plugged: USB Ethernet or serial;
   2. a driver patch is built and loaded on the box, no reboot; only a kernel change needs one;
   3. the kernel builds through `./build.sh`; a string only the patch adds, `grep -a` in
      `/boot/vmlinuz-*`, proves the installed image is the one tested;
   4. the test kernel goes in beside the known-good one, never over it;
   5. the kernel and every driver package of its release in one `dpkg -i`; before the reboot
      `modinfo -k <release> <driver>` finds each out-of-tree driver;
   6. the reboot is bounded: back on `ssh` within 2 min, or straight to the second way in;
   7. after: `uname -r` and `/boot/config-$(uname -r)` show the build just made, `ip -br link` has
      every interface, `lsmod` every driver, `dmesg -l err,warn` nothing the last good boot did not.

## Bites

- **Check a symbol in the built kernel's `.config`**, not the defconfig: a symbol no patch defines
  vanishes without an error.
- **Build in a driver whose clock the MAC's reset needs.** As a module it loses the race at boot:
  `EMAC reset timeout`, no Ethernet.
- **A box that boots U-Boot is never lost**: stop it over serial, load the disk's kernel and tree,
  `fdt rm` or `fdt set` the suspect, `booti`.
- **A log that stops at `bootconsole [uart0] disabled`** is not a hang yet: boot with `keep_bootcon`
  and the kernel's last words show.
- **A test harness checks its own premise** in the log before it reports: the test kernel's or
  tree's marker line, or the run tested nothing. Bootstd ignores a FEL script and boots the disk.
- **A build is not a boot test.** A first boot's risk is judged on the control tree, the factory
  tuning and the way back, against the closest sister's.
- **Test a new tree's U-Boot before installing it to eMMC**: use SD where available, otherwise the
  service mode, whose SPL has set nothing up for it.

## Check

- [ ] **O1** The service-mode loader boots without the board tree
- [ ] **O2** Optional: `mtest` passes over every RAM range
- [ ] **O3** 👤 The image boots from an SD card, the eMMC untouched, where there is a slot
- [ ] **O4** 👤 Optional: the image boots from a USB stick, the eMMC untouched
- [ ] **O5** It comes up on the network and takes `ssh`
- [ ] **O6** On Rockchip, the image's loaders at sectors 64 and 16384 are the board's
- [ ] **O7** `/usr/lib/tvb/board.dtb` is identical to `boards/<board>/board.dtb`
- [ ] **O8** Every firmware file is in its chip's or SoC's package, or the board's where it differs
- [ ] **O9** Enabled tree nodes and their clock, reset and regulator providers have configured
      drivers
