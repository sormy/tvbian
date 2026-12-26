# TVBian's unified image — one card for any box

> **Draft: not released.** One Rockchip box has booted an earlier image, from an SD card and with
> help at the serial console. `tvb-usbboot`, which step 3 uses, has not been run on a box yet, and
> refuses 32-bit Rockchip boxes and Allwinner's. Where each family stands:
> [unified-image.md](unified-image.md).

One image for Rockchip, Allwinner H616 and Amlogic GXL boxes: it reads the box's own Android tree at
boot and translates it, so it needs no board picked. Try it from an SD card or a USB stick; the eMMC
keeps Android until you install.

## You need

- the unified image, `tvbian-unified-trixie-<date>.img.xz`, from the
  [latest release](https://github.com/sormy/tvbian/releases/latest);
- an SD card or a USB stick, 4 GB or more;
- for a box with no SD slot: a [USB-A male-to-male cable][amm], with a [USB-C→USB-A female
  adapter][ca] on any end that is USB-C, and a macOS or Linux host.

[amm]: https://www.amazon.com/dp/B0CLB4Y5XD
[ca]: https://www.amazon.com/dp/B0DSK82JK8

## 1. Write the image

On the host, to the card or the stick:

```sh
diskutil list                                    # macOS: find it   ·   lsblk on Linux
diskutil unmountDisk /dev/diskN
xz -dc tvbian-unified-trixie-<date>.img.xz | sudo dd of=/dev/rdiskN bs=4m status=progress; sync   # macOS
xz -dc tvbian-unified-trixie-<date>.img.xz | sudo dd of=/dev/sdX bs=4M status=progress; sync      # Linux
```

…or [Balena Etcher](https://etcher.balena.io/), which takes the `.img.xz` as it is.

## 2. A box with an SD slot: insert and power on

Put the card in and power the box on. Nothing to set: the chip tries the card before the eMMC. Pull
the card and Android boots as before.

If it boots Android anyway, go on to step 3 with a stick instead.

## 3. A box with no SD slot: turn on USB boot, once

This makes the box look for a USB stick before Android, over the OTG cable. It changes how the box's
own U-Boot starts, never its keys, MAC address or DRAM init. It keeps a copy of what it changes on
the host, and refuses a box whose firmware it does not know. **Keep that copy**: it turns USB boot
off again.

1. **Find the OTG port.** The board's silkscreen sometimes labels it `OTG`. If nothing says, take
   any USB port; if step 3 finds no box, try another, once.
2. **Unplug the power supply.** The cable powers the box: both at once can damage the box or the
   host.
3. **Start the tool on the host** and do what it says: hold the recovery button (a pinhole, often
   inside the AV jack), plug the cable into the box and the host, let go after two seconds. It names
   the box it found, asks, and shows each setting it changes:

   ```sh
   ./build.sh tool tvb-usbboot                   # once -> build/bin/tvb-usbboot
   build/bin/tvb-usbboot                         # finds the box, asks, saves a copy, sets USB boot
   ```

4. **Boot the stick.** Unplug the cable, put the stick in any USB port, plug the power supply in.

From now on the box boots an SD card first, then a stick in any USB port, then the eMMC: with none
in, Android boots as before. The setting stays until you turn it off.

## Turn USB boot off

If you decide not to keep TVBian, do this rather than leave USB boot on. The same entry as step 3,
then:

```sh
build/bin/tvb-usbboot undo                       # no file needed; any host will do
```

## Install to the eMMC

The unified image runs from the card or the stick only. To install, take your board's own image from
the release and follow its family's guide, backup first: only the backup brings Android back.

| Family    | Guide                                         |
| --------- | --------------------------------------------- |
| Rockchip  | [README_ROCKCHIP.md](../README_ROCKCHIP.md)   |
| Allwinner | [README_ALLWINNER.md](../README_ALLWINNER.md) |
| Amlogic   | [README_AMLOGIC.md](../README_AMLOGIC.md)     |

## When it does not boot

- **`tvb-usbboot` finds no box:** another port, once; then the button held longer. Each family's
  guide names the button for its boxes.
- **The box boots Android with the stick in:** another USB port for the stick; a box with one port
  takes the stick in its OTG port.
- **A black screen:** a serial adapter shows where it stops; the family's guide says where it plugs
  in.
