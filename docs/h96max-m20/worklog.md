# H96 Max M20 — worklog

Dated history, wrong turns included. Board id `h96max-m20`, provisional — the box's own strings say
`S905LTS` on platform `p291`. PCB silkscreen `905_DG_ZX01_V01 2025/09/03`.

## 2026-09-14 — serial, root shell, full small-evidence sweep

**This box is Amlogic, not Rockchip.** The first line out of the ROM is
`GXLX2:BL1:3cfee7:42a5ae;FEAT:ADFD318C:0;…`. The loader pair and the maskrom route do not carry
over; the rest of the overlay does. `docs/todo/h96max-m20-port-path.md` holds the plan.

**Serial pads are on the back of the PCB**, dead centre — three plated through-holes, no header
fitted. `RX` is the square pad:

```
[RX]  GND  TX
```

**Serial is 115200, not 1500000.** Same FT232 on `/dev/cu.usbserial-BG00WUDY` as the RK boxes, but
at a rate macOS `termios` can set directly — the `IOSSIOSPEED` ioctl the 3518D needed for 1.5 Mbaud
is not required here. The console is a **root-capable Android shell**: `/system/xbin/su` works,
`ro.build.type=userdebug`.

**Kernel spam had to go first.** The MediaTek Wi-Fi driver prints an `AIS`/`SCN` state-machine
transition every scan, several lines a second, and it drowned the shell — the first two commands
came back as nothing but `[wlan]` traces. `echo 1 4 1 7 > /proc/sys/kernel/printk` as root fixed it.

**The evidence came over in one stream.** `tar -czf` the collection directory, `base64`, `cat` it to
the console: 310 KB of base64 in about 27 s. gzip's CRC32 gates the archive and the box-side
`md5sum` matched the host file.

A first `md5sum` printed a different digest from the same file, at the same byte count, one command
before the transfer. Re-running it on the box agreed with the host. It was a stale read, not a
corrupt transfer — `gzip -t` and a per-file `md5sum` both pass.

### What the box is

Amlogic GXLX2 on the `p291` reference board, `RevE (2A:E - C5:0)`. 4× Cortex-A53 (`0xd03`), 2 GB
LPDDR3 rank0+1 @ 600 MHz, 15.76 GB SanDisk `DF4016` eMMC, SD slot present and empty.

**The silicon is aarch64; the vendor firmware is not.** BL31 hands off to U-Boot with
`Next image spsr = 0x3c9` — M[4]=0, M[3:0]=0b1001, AArch64 at EL2. The kernel above it is 4.9.113
`armv7l` and `ro.product.cpu.abilist64` is empty, so Android is 32-bit only. That is a BSP choice,
not a limit.

Android reports `ro.build.version.release` as `14`. The base fingerprint underneath it is
`PPR1.180610.011` — Android 9. The build itself is fresh: 2026-06-10.

**No address on this box is fused, and none of them is random.** U-Boot prints
`key[mac_wifi] not programed yet`, yet `mac=62:b4:4d:3b:72:e6` came back identical on all three
boots — the two captured vendor boots and a reboot issued during the sweep. `wlan0`
(`b2:14:26:85:16:d0`) and the bdaddr (`72:76:68:48:3f:07`) survived that reboot unchanged too.

They are derived, not assigned: every first octet has the locally-administered bit set
(`0x62 0xb2 0xb6 0x72`), and the bdaddr carries the chip id in octets 2–3 (`76 68`). A first reading
of "U-Boot invents a random address" was wrong — a random value cannot repeat three times.

`EEPROM_MT7668.bin` is a red herring for the Wi-Fi MAC. Offset 0 is `68 76`, the chip id
little-endian; offset 4 is `00:0c:43:26:60:48`, MediaTek's own OUI. That is the shipped template
default and it is **not** what `wlan0` comes up with, so the driver does not read its address there.

Cheaper than `docs/todo/rk35xx-mac-pinning.md` looked at first: there is no fused address to
recover, but there is also nothing to fight — the values are reproducible.

**Wi-Fi and Bluetooth are one MediaTek MT7668 on SDIO** — vendor `0x37a`, device `0x7668`, SDR50 at
50 MHz, func1 Wi-Fi and func2 Bluetooth. The vendor loads `wlan_mt76x8_sdio.ko` (MediaTek's gen4m
tree) and `btmtksdio.ko`, and pulls `mt7668_patch_e2_hdr.bin` at probe.

USB is 2.0 only on two ports — `amlogic-new-usb3 d0078080.usb3phy: This phy has no usb port`, and
dwc3 is forced to `dr_mode=host`. Ethernet is 10/100 on the SoC's internal PHY `0x01814400`.

### The device tree

`/dev/dtb` gives the whole Amlogic multi-DTB container gzipped. Inflated it is `AML_` v2 with six
entries, matching what U-Boot lists:

| #   | soc     | plat   | vari    |
| --- | ------- | ------ | ------- |
| 0   | `gxlx`  | `p271` | `1g`    |
| 1   | `gxlx`  | `p271` | `1gid0` |
| 2   | `gxlx`  | `p271` | `1gid6` |
| 3   | `gxlx`  | `p271` | `2g`    |
| 4   | `gxlx2` | `p291` | `1g`    |
| 5   | `gxlx2` | `p291` | `2g`    |

U-Boot prints `Find match dtb: 5`, so entry 5 is this box. It is `stock/h96max-m20/board.dtb` and it
round-trips through the patched `dtc`.

The entry table is not the documented v1 layout — each of the three name fields is 16 bytes of
4-byte words stored little-endian, so `gxlx2  ` reads as `xlxg`-` 2` until the words are reversed.

Do **not** take this tree from `/proc/device-tree`: there it reads `model = "Amlogic"` and
`compatible = "amlogic, Gxl"`, with no mention of gxlx2 at all.

### Boot path out of Android

The stock environment already carries the SD hook every Armbian-on-Amlogic image relies on:

```sh
recovery_from_sdcard=if fatload mmc 0 ${loadaddr} aml_autoscript; then autoscr ${loadaddr}; fi;…
```

`recovery_from_udisk` is the same off USB. U-Boot also prints `Enter USB burn` before autoboot, so
the Amlogic USB Burning Tool is a recovery route over OTG, and `Hit any key to stop autoboot` leaves
a 1-second window to the U-Boot shell on serial.

Nothing has been written to the box. No eMMC backup exists yet — the box has no network (`eth0` has
no carrier, `wlan0` is not associated) and 15.76 GB over a 115200 console is not a route.

### The U-Boot prompt, and what it can and cannot do

`Hit any key to stop autoboot` is a 1-second window, so catching it means flooding the line with
carriage returns from the moment `reboot` is issued. The prompt is `gxl_p211_v1#` — the vendor never
renamed it off Amlogic's p211 reference.

99 commands. The ones that matter for moving an image:

| Command                      | Use                                              |
| ---------------------------- | ------------------------------------------------ |
| `update`                     | enter v2 USB burning mode — the host-tool target |
| `usb_burn`, `usb_update`     | the same path under other names                  |
| `sdc_burn`, `sdc_update`     | burn an image sitting on the SD card             |
| `amlmmc`, `store`, `imgread` | read and write eMMC from the prompt              |
| `dhcp`, `tftpboot`, `ping`   | Ethernet works in U-Boot                         |

**No `ums` and no `fastboot`**, and no `loady` either, so the vendor U-Boot cannot expose the eMMC
as a block device and cannot take a file over the serial line. Anything bulk has to go through the
USB burning protocol, the SD card, or a booted Linux.

`tftpboot` loads _to_ the box; there is no `tftpput`. So U-Boot alone gives no route for a backup
either — only the USB protocol's `mread`, or `dd` from a Linux booted off SD.

### The loaders, the keys, and a `dd` that lies

`dd bs=1M` **reads nothing** on this box — toybox's `dd` does not take the suffix, and it fails by
returning zero bytes rather than an error. A first magic scan over `bs=1M count=40` reported every
pattern absent; it had read 0 bytes. `bs=1048576` works. Anything scanned with a suffixed block size
here is void, not negative.

`/dev/block/bootloader`, `mmcblk0boot0` and `mmcblk0boot1` all hash to
`9d2f1f376efa55ede5034f8aca120f14` — three identical copies. Only the first 2 MiB of the 4 MiB
partition is non-zero. Pulled as `gzip | base64` over the console, 1.76 MB of base64, md5 verified
against the box.

**Only two unifykey slots are provisioned**, and one of them rewrites an earlier conclusion: `mac`
holds `62:b4:4d:3b:72:e6`, the exact eth0 address. So that address is **stored, not derived** — "the
values must be derived" was right for Wi-Fi and Bluetooth, where `mac_wifi` and `mac_bt` both read
`exist=none`, and wrong for Ethernet. `usid` holds the Android serial.

The other seventeen slots are empty, including every DRM one — `widevinekeybox`,
`PlayReadykeybox25`, `netflix_mgkid`, the HDCP set and both attestation boxes. There is nothing on
this box for a migration to destroy.

`DKVR` and `SSKR` appear nowhere in the bootloader or in the first 16 MiB of `reserved`. That
reserved region is high-entropy — each 4-character string in it occurs exactly twice — which is what
an encrypted key store looks like, and matches the `secure` flag those slots carry.

### The OTG port enumerates, and the button holds it open

The **USB-C port is the OTG one**; the USB-A port is host-only. With the board's button held through
a power-cycle, the Mac saw `1b8e:c003` — Amlogic's own VID and the GX-CHIP product id — for a
measured **8 seconds** (00:16:56 to 00:17:03), after which the box fell through the `update` chain
and booted Android normally.

Without the button the same gadget still appears, but only for the ~700 ms of
`try_auto_burn=update 700 750`. Under Android it never appears at all: `dwc3` is forced to host
(`Configuration mismatch. dr_mode forced to host`), so a poll from a running system always comes
back empty. A first look found nothing for exactly that reason.

`1b8e:c003` is the pair `pyamlboot` defaults to (`idVendor=7054, idProduct=49155`), so the tooling
question is now narrow: the device answers, and what remains is **which protocol** answers. ROM USB
Boot mode and U-Boot's burning mode present the same ids.

## 2026-09-15 — Armbian on the vendor U-Boot

### The stock U-Boot can boot an arm64 kernel off ext4, which settles the base image

Probing the boot commands over USB, with serial catching what only the UART carries:

| Command    | Present | What it printed                                       |
| ---------- | ------- | ----------------------------------------------------- |
| `ext4load` | ✅      | its usage — it can read an ext4 filesystem            |
| `fatload`  | ✅      | its usage                                             |
| `booti`    | ✅      | `Bad Linux ARM64 Image magic!`                        |
| `bootm`    | ✅      | `Wrong Image Format`, then `ee_gate_off` — disconnect |

`booti` complaining about **ARM64** image magic is direct evidence that this U-Boot boots a 64-bit
kernel, where before it was inferred from BL31 handing off at EL2. Android being 32-bit `armv7l` is
a BSP choice and nothing in the bootloader stops an arm64 kernel.

`ext4load` existing is what frees the base image. Official Armbian ships
`Armbian_26.8.1_Lepotato_trixie_current_6.18.44_minimal.img.xz` — Debian 13, kernel 6.18.44, a
supported target where `apt upgrade` still tracks upstream — and it carries no FAT partition, so
`recovery_from_udisk` cannot load an `aml_autoscript` from it as shipped. It does not have to:
`amlcmd` issues U-Boot commands, so `usb start`, `ext4load` and `booti` boot it with the host
attached. The autoscript is only needed for booting unattended, and ophub's fork is demoted to a
throwaway first-boot check and a source of reference trees.

**`bootm` disconnects the gadget** — `optimus_transform.c` calls `dwc_otg_pullup(0)` the moment it
sees the word — so probing it costs the link even when the command then fails. It was known and
probed anyway.

### U-Boot 2015 cannot read a modern Armbian rootfs

`ext4ls usb 0:1 /boot` returns fragments of file contents where a directory listing belongs. The
filesystem explains it — `dumpe2fs` on the official image reports `64bit` and `metadata_csum`, both
newer than this bootloader's ext4 driver.

So the boot files go on **FAT**, which is what `recovery_from_udisk` wants anyway: it does
`fatload usb 0 ${loadaddr} aml_autoscript`. `images/m20-usb-test.img` is built for that — a 512 MiB
FAT32 partition holding `vmlinuz`, `uInitrd`, `meson-gxlx-s905l-p271.dtb` and an `aml_autoscript`,
with the Armbian rootfs moved to partition 2 and left alone. Rooting on `/dev/sda2` sidesteps the
UUID in `armbianEnv.txt`, which U-Boot could not read either.

The same split is what an eMMC install will need, so it is not throwaway work.

### The board has no Ethernet jack

Reported from the hardware: USB-C, USB-A, HDMI, a button and two LEDs, with Wi-Fi and Bluetooth and
**no Ethernet connector**. The SoC MAC block at `c9410000` is real and the driver binds to it — that
is where `eth0` and its stored `mac` unifykey come from — but nothing is routed to a socket, which
is why `eth0` never showed carrier. Wi-Fi is therefore the only route to a network, and the first
boot has no network at all.

❓ Whether an IR receiver is fitted is unconfirmed; the factory tree carries `rc@c8100580` and a
19-key map, but the tree describes the SoC and a reference board, not what is populated here.

### What the vendor U-Boot demands of a device tree before it will boot one

The mainline `meson-gxlx-s905l-p271.dtb` loads fine and `booti` accepts the arm64 kernel, but the
boot dies in U-Boot's own tree fixup. `common/cmd_rsvmem.c` in the Amlogic U-Boot reads and writes
node paths that only the vendor tree has:

```c
"fdt get value env_compatible /reserved-memory/linux,secmon compatible;"
"fdt set /reserved-memory/linux,secmon reg <0x0 %x 0x0 %x>;"
"fdt set /secmon reserve_mem_size <0x%x>;"
"fdt set /reserved-memory/linux,secos status okay;"
```

Mainline calls the same region `secmon@10000000`, so `fdt_path_offset` returns `FDT_ERR_NOTFOUND`,
`[rsvmem] bl31 reserved memory set addr error` prints, and U-Boot takes a synchronous abort
(`esr 0x96000210`, an external abort on a read with `x1 = 0`) and resets.

Patching the tree in memory at the U-Boot prompt fixes that specific error:

```
fdt addr 0x1000000
fdt resize 8192
fdt mknode /reserved-memory linux,secmon
fdt set /reserved-memory/linux,secmon compatible "amlogic, aml_secmon_memory"
fdt set /reserved-memory/linux,secmon reg <0x0 0x10000000 0x0 0x200000>
```

`fdt print` confirms the node, and the `rsvmem` message is gone — but `booti` still aborts at the
same address, so at least one more vendor-only node is missing. The factory tree has a **root-level
`/secmon`** with `compatible = "amlogic, secmon"` and `reserve_mem_size`, which mainline has
nowhere. `linux,secos` is likely not needed: BL31 reports `tee size: 0`, so the bl32 branch is
skipped.

The compatible string decides which branch runs — `shared-dma-pool` takes the CMA path and uses
`size`/`alignment`/`alloc-ranges`, `amlogic, aml_secmon_memory` takes the reserved path and uses
`reg`. The factory tree uses the first.

**The eventual fix is a patch to the mainline tree**, which is board data and belongs in
`firmware/h96max-m20/`, not a local hack. Whether it is worth carrying depends on whether a tree
that satisfies the vendor U-Boot also satisfies mainline Linux.

### The vendor U-Boot cannot place a modern arm64 kernel, and that is the real blocker

With the patched tree the `rsvmem` complaint is gone, so `linux,secmon` and `/secmon` were genuinely
required — but `booti` still aborts, and the kernel's own header says why:

```
text_offset : 0x0
image_size  : 0x2480000
flags       : 0xa        bit 3 set: physical placement is flexible
```

`image_size` is exactly the `x2`/`x3` in the abort, and `x1` — the destination — is **0**. U-Boot
2015.01 predates the flexible-placement flag, so it computes `ram_start + text_offset` = 0 and
memmoves 38 MB there, into the `hwrom@0` no-map region. Hence `esr 0x96000210`, an external abort on
a read, every time and regardless of where the kernel was loaded.

Changing the load address does not help: `x5` tracked `0x11000000` on the attempt that used ophub's
addresses, and the destination was still 0.

**So the boot needs a newer U-Boot, chain-loaded.** That is exactly what ophub's `s905_autoscript`
does before anything else:

```sh
if fatload usb 0 0x1000000 u-boot.ext; then go 0x1000000; fi;
```

Their `u-boot.ext` starts `0a000014`, an arm64 branch — a raw U-Boot proper of about 710 KB, run at
`0x1000000`, the meson-gxl text base. Official Armbian ships a U-Boot for the same family at
`/usr/lib/linux-u-boot-current-lepotato/u-boot.bin`, but that file starts `2b6c9213`: it is the
signed FIP, not a raw image, so it cannot be `go`-ne as it stands. `gxlimg -t fip -e` on it yields
only `bl2.sign`, so getting BL33 out of it needs more work, or U-Boot has to be built from source
for `libretech-cc`.

Everything below that bootloader works: the stock U-Boot reaches `recovery_from_udisk`, runs our
`aml_autoscript`, and loads the patched DTB, a 37 MB kernel and a 25 MB initrd off FAT at 1.9 MiB/s.
Only the final hand-off fails.

### Armbian boots — and patching the stock tree is why the memory is right

Mainline 6.18.44 runs on the box, from official Armbian, on a tree built from
`stock/h96max-m20/board.dtb` plus a twelve-hunk `board.patch`:

```
Linux 6.18.44-current-meson64 aarch64
/proc/device-tree/model -> H96 Max M20
nproc 4      Mem: 1954 MB
EXT4-fs (sda2): resized filesystem to 29986560
lepotato login: root (automatic login)
```

**1954 MB is the argument for the stock base, made concrete.** The board has 2 GB and the factory
tree says so; mainline's `meson-gxlx-s905l-p271.dtb` declares `0x40000000`, and building on that
would have booted this box with half its memory. `model` is the same story: the factory string is
only `"Amlogic"`, and the patch supplies the real name.

Three fixes got from "kernel hangs before console" to a login prompt, each found from the box rather
than guessed:

| Fix                                       | What it unblocked                       |
| ----------------------------------------- | --------------------------------------- |
| syscon wrappers on both clock controllers | every clock consumer; userspace started |
| `chosen`/`stdout-path`, uart clocks       | the kernel console                      |
| USB as `meson-gxl-usb-ctrl` + two phys    | `/dev/sda`, so root could mount         |

`amlogic,gxl-clkc` is a syscon child in mainline — it takes its regmap from the parent — and the
vendor driver mapped the registers itself, so the vendor tree models no syscon at all. Everything on
the SoC deferred behind that one node.

`/sys/bus/usb/devices` being _empty_, read from the initramfs shell, is what identified the USB
problem: the vendor's flat `dwc3` with a `usb-phy` property and `amlogic, amlogic-new-usb2` phys is
claimed by no mainline driver.

### Still deferred

```
d0070000.sdio   wait for supplier /pinctrl@4b0/sdio_all_pins
d0072000.sd     wait for supplier /pinctrl@14/sd_to_ao_uart_pins
d0074000.emmc   wait for supplier /pinctrl@4b0/emmc_conf_pull_done
```

One subsystem — pinctrl — gates all three, and with it Wi-Fi and the eMMC. `gpioleds` still wants a
GPIO controller mainline recognises.

### The box can be power-cycled from the host now

The OTG cable moved to a hub with per-port power switching, and `uhubctl` drives it:
`uhubctl -l 2-1 -p 1 -a cycle` cuts VBUS (`Port 1: 0000 off`) and the box drops off the bus. The
`-a off` form without `-p` does nothing on this hub, which is what made an earlier attempt look like
the hub ignored PPPS.

Booting from USB, with the vendor U-Boot untouched:

| Step               | Why                                                                               |
| ------------------ | --------------------------------------------------------------------------------- |
| warm reboot        | a cold boot runs `try_auto_burn`, and the gadget it starts makes `usb start` hang |
| interrupt autoboot | `usb start 0` then `run recovery_from_udisk`                                      |
| `aml_autoscript`   | chain-loads Armbian's own U-Boot 2024.01 with `go 0x1000000`                      |
| `boot.scr`         | loads kernel, initrd and our tree at 43 MiB/s                                     |

## 2026-09-16 — the board becomes board data

The image had been assembled by hand — `dd` a partition table, `newfs_msdos`, `e2cp` a payload —
which is not reproducible and not how any other board in this repo is built. It is a
`firmware/h96max-m20/` directory now, and `build-image.sh` builds it.

### `u-boot.ext` was in the base image the whole time

The chain-loaded U-Boot did not come from ophub, and it is not the signed FIP at
`/usr/lib/linux-u-boot-current-lepotato/u-boot.bin` that the earlier entry gave up on. It is
`u-boot-dtb.img` in that same directory — a legacy uImage — with its 64-byte header cut off:

```
$ dd if=u-boot-dtb.img bs=64 skip=1 | shasum
7ec69cc7b00993dd2054d346c58e4fcb154341f3     # byte-identical to the u-boot.ext that booted
$ strings u-boot.ext | grep ^U-Boot
U-Boot 2024.01_armbian-2024.01-… libretech-cc
```

So no bootloader blob is committed: the build extracts it from the base image, and it tracks
whatever U-Boot that image ships. `BOARD_UBOOT_SRC` in `board.conf` is the path, and the build
checks the `27051956` uImage magic before cutting the header off.

### Two families, one builder

`BOARD_FAMILY` selects the two steps that genuinely differ, and nothing else moved:

| Step            | `rk35xx`                                | `meson-gxl`                            |
| --------------- | --------------------------------------- | -------------------------------------- |
| Partition table | the base's GPT, kept                    | rebuilt as MBR: FAT32 boot, then root  |
| Loaders         | idbloader ×5 @64, `uboot.itb` ×2 @16384 | left in eMMC; a FAT partition is added |
| `armbianEnv`    | `fdtfile`, `console`, `extraargs`       | `fdtfile` only                         |

The rootfs work — DTB, payload, DKMS staging, rebrand, `fsck` — is the same code for both.

`aml_autoscript` and `boot.scr` are generated by `mkimage` from the kernel version read out of the
image, so the paths in them cannot drift from what is installed. The FAT filesystem is built with
`mformat` into a plain file and `dd`-ed in after the image is detached, which keeps the whole build
free of `sudo` and of writing under a live attachment.

### Every board now declares the image it is built from

`BOARD_BASE` per board, checked against `BOARD=` in the base's `/etc/armbian-release`, with
`EXPECT_BASE_BOARD` still overriding it. Three ways a wrong base is caught:

```
$ ./build-image.sh Armbian_..._Rock-2f_...img h96max-m20
  …rkbase.img is GPT-partitioned, and this board is built from an MBR image
$ ./build-image.sh armbian-lepotato-trixie.img h96max-3518d
  no GPT in …-3518d.img — refusing to guess where the rootfs starts
$ EXPECT_BASE_BOARD=lafrite ./build-image.sh armbian-lepotato-trixie.img h96max-m20
  Base image is BOARD='lepotato', but h96max-m20 is built from 'lafrite'.
```

The scheme mismatch is caught before a byte is written. `./build-image.sh` with no arguments now
lists each board beside its base.

**The 3518D image was rebuilt either side of the change**: sectors 0–32767 — GPT, five idbloader
copies, both U-Boot slots, the factory window — byte-identical, and every file in `payload.list`
plus `armbianEnv.txt` byte-identical.

### MT7668 packaged, and one claim retracted

The driver tree is pinned at `70b09b60` with `patches/mt7668/0001-…` adding the `dkms.conf` upstream
does not ship. The tree carries its own firmware, so `board_stage_dkms` installs that too rather
than committing vendor blobs.

An earlier note here said Bluetooth needed only firmware because mainline `btmtksdio` names 0x7668.
Upstream's own `install.sh` says otherwise: it blacklists `btmtksdio` and `btmtk` and builds
`bt_mt7668`, which takes `glResetTrigger` from the Wi-Fi module — the two halves share a reset path
mainline's split does not model. Only the Wi-Fi half is packaged until there is an SDIO bus to test
the other on.

### The staged driver cannot build yet

The Lepotato base ships no kernel headers, so `/usr/src` holds the driver tree and nothing to build
it against — `rk35xx-firstboot` will skip it. With no Ethernet socket and no Wi-Fi, the box cannot
`apt install` them either. Sideloading the `.deb` set or a USB Ethernet dongle are the two ways out;
neither is in the build.

### Why the RK images have a compiler and this one does not

Not a Rockchip-versus-Amlogic difference, and not `minimal` versus anything. Armbian's
`config/boards/rock-2f.conf` carries `enable_extension "radxa-aic8800"`; that installs
`aic8800-usb-dkms`, which depends on `dkms`, which depends on `make | build-essential` and
`dpkg-dev`, so the image must also ship `linux-headers-vendor-rk35xx` to build it at first boot. 348
installed packages against Lepotato's 302, and the 46 extra are that chain.

`lepotato.conf` enables no extension, and no `meson-gxl` board does, so the base was not chosen
wrongly — there is no Amlogic Armbian image with a toolchain to switch to.

### The image's own apt links expire, so the indices are refetched

The base ships a populated `/var/lib/apt/lists`, and every stanza in it carries a pool path and a
SHA256 — which looks like all that offline staging needs. It is not: a Debian pool keeps only
current versions, and the image's index is a snapshot from image-build time.

```
libc6-dev 2.41-12+deb13u3: HTTP Error 404 for .../pool/main/g/glibc/libc6-dev_2.41-12+deb13u3_arm64.deb
```

So `fetch-apt-debs.py` takes only the two things from the image that do not decay — the sources it
trusts, and what is already installed — and fetches the indices itself. `BOARD_APT_DEBS` in
`board.conf` names the wanted packages; the closure lands in `/var/cache/apt/archives`, and
`rk35xx-firstboot` installs it by path so apt resolves among the staged files rather than against
lists that predate them. 48 packages, 75.8 MiB, every one SHA256-checked against its index.

Two traps cost a wrong answer each before the numbers came out right:

| Trap                       | What naive resolution picked     | What apt would pick         |
| -------------------------- | -------------------------------- | --------------------------- |
| backports pinned below 500 | `libelf-dev` 0.195-1~bpo13+1     | `libelf-dev` 0.192-4        |
| same, via a kernel package | `linux-libc-dev` 7.1.3-1~bpo13+1 | `linux-libc-dev` 6.12.107-1 |

And the Armbian one, which is worse because it installs cleanly and only fails later: **an Armbian
kernel package's apt version does not identify the kernel it carries.**
`linux-headers-current-meson64` 26.8.1 is 6.18.43 in the repo, while the image's
`linux-image-current-meson64` 26.8.1 owns `/boot/vmlinuz-6.18.44`. Headers are selected by the
kernel stamped into the pool filename, and a miss is fatal rather than a fallback:

```
linux-headers-current-meson64: no build for kernel 6.18.44; the indices offer 6.12.17, …, 6.18.43
```

26.8.3 is the one carrying 6.18.44, and that is what ships.

### Pinctrl was one word, found by diffing against the mainline board

Comparing the patched tree against the base image's own `meson-gxl-s905x-libretech-cc.dtb`, node by
node and matched on unit address, gave 16 compatible mismatches. Two of them were the whole Wi-Fi
blocker:

```
pinctrl@14    amlogic,meson-gxlx-aobus-pinctrl    -> amlogic,meson-gxl-aobus-pinctrl
pinctrl@4b0   amlogic,meson-gxlx-periphs-pinctrl  -> amlogic,meson-gxl-periphs-pinctrl
```

`pinctrl-meson-gxl.c` matches `gxl`, never `gxlx`. With neither controller bound there were no pin
groups, so `d0070000.sdio`, `d0072000.sd` and `d0074000.emmc` all sat in deferred probe on a
supplier that could never appear, and with no SDIO bus the MT7668 was never enumerated.

**The rest of the pinctrl node needed nothing.** The stock groups are already in mainline's shape,
and every group and function name they use is in the GXL pin data verbatim — checked, not assumed:

```
ours:      "emmc_ds"  "sdio_d0".."sdio_d3"  "sdio_clk"  "sdio_cmd"  "sdcard_d0".."sdcard_clk"
mainline:  emmc_clk emmc_cmd emmc_ds emmc_nand_d07 sdcard_clk sdcard_cmd sdcard_d0..d3
           sdio_clk sdio_cmd sdio_d0..d3 sdio_irq
```

The bank `reg` and `reg-names` match as well. Mainline writes them as offsets under a `simple-bus`
with two address cells where the vendor writes absolute addresses, which resolves the same. The one
real absence is `gpio-ranges`, and that governs GPIO-by-pin lookups rather than pin muxing — the
LEDs, not the MMC controllers.

### The other fourteen were wrong too, blocking or not

Calling the rest "non-blocking" was the wrong test. A compatible that matches no driver is simply
untrue about the hardware, and three of these sit on nodes that are `status = "okay"` — live nodes
claiming a driver that never arrives:

```
cpu@0..3     + arm,armv8 (deprecated)      -> arm,cortex-a53 alone
serial@4e0   amlogic, meson-uart           -> amlogic,meson-gx-uart + amlogic,meson-ao-uart
serial@84c0  amlogic, meson-uart   okay    -> amlogic,meson-gx-uart
serial@84dc  serial@8700                   -> same
i2c@8500 @87c0 @87e0  amlogic,meson-gx-i2c -> amlogic,meson-gxbb-i2c
pwm@550      amlogic,gx-ao-pwm             -> amlogic,meson-gxbb-pwm-v2 + amlogic,meson8-pwm-v2
pwm@8550 @86c0  amlogic,gx-ee-pwm  okay    -> same
```

The console was never one of them: it is `uart_AO` at `4c0`, already converted, and the boot log
says `c81004c0.serial: ttyAML0 … is a meson_uart`. The four vendor-spelled UARTs are idle siblings.
After the pass the tree has **no compatible mismatch left** against the mainline board at any shared
unit address.

### Wi-Fi needs one more thing the vendor tree hides in a driver

`cap-sdio-irq` was missing, and the vendor's own caps list asks for `MMC_CAP_SDIO_IRQ`; mainline
reads it from the property, so that is now translated. The larger gap is power:

```
wifi {
        compatible = "amlogic, aml_wifi";
        power_on_pin  = <&gpio 88 0>;
        interrupt_pin = <&gpio 100 0>;
        pinctrl-0 = <&wifi_32k_pins>;   /* mux pwm_e as the chip's 32 kHz clock */
};
```

Mainline has no `aml_wifi`. The equivalent is an `mmc-pwrseq-simple` with `reset-gpios`, plus a
`pwm-clock` feeding it as `ext_clock`, referenced from the SDIO node. It is **not** in this pass:
the vendor's GPIO indices are its own numbering rather than mainline's GXL pin numbers, and driving
the wrong pin is worse than leaving the node out. It has to be derived against a box that can be
reached — which this one currently cannot, its OTG cable being on the hub's unswitched port 1.

## 2026-09-17 — the clock tree was reading zero, and everything downstream of it

### The image teaches the box to boot itself

`aml_autoscript` now rewrites the factory environment on its first run: `try_auto_burn` cleared (it
is what starts the USB gadget that makes `usb start` hang on a cold boot), `bootcmd` set to try the
stick and fall back to `run storeboot`. One button-initiated boot, and every power-on after that
lands in Armbian with no serial at all. Proven by cutting power and only listening:

```
[  OK  ] Started fstrim.timer …          # systemd on the stick, nothing sent to the console
```

The button's own recovery path is `upgrade_sadckey`, a different variable, so Maskrom is untouched.

### Offline package staging works

The reflashed image came up with `gcc`, `make`, `dkms` and matching headers installed from
`/var/cache/apt/archives` with no network — `dpkg -i` where `apt-get install --no-download` had
failed, because apt treats even a local `.deb` path as something it must acquire.

### `default` is the only pinctrl state Linux applies, and the eMMC paid for it twice

The SDIO fix generalised. The eMMC node named its states `emmc_clk_cmd_pins` and `emmc_all_pins`,
and the first one muxes **only clk and cmd** — the eight data lines live in `emmc_conf_pull_up`. So
nothing configured the data pins and reads returned I/O errors at sector 49256 onwards. Naming the
full set `default` cleared them. Its `max-frequency` also asked for 200 MHz, which is HS200/HS400 on
1.8 V signalling this board never switches to; 50 MHz is what a fixed 3.3 V rail supports.

### The real fault: the clock controller had no crystal

Reads stopped erroring and started crawling — 4 MB in 20.9 s, 201 kB/s, on a bus `ios` reported as
50 MHz 8-bit high-speed. The clock summary said why:

```
fixed_pll_dco   rate 0      sys_pll_dco   rate 0      fclk_div2   rate 0
xtal            24000000
```

Every PLL read zero. Not the regmap — that works, and `HHI_MPLL_CNTL` at offset `0x280` reads
`c00006fa`, which decodes to m=250 n=3, exactly the 2 GHz `fixed_pll` should be. The node was
missing its input:

```
clkc: clock-controller@0 {
        compatible = "amlogic,gxl-clkc";
+       clocks = <&xtal>;
+       clock-names = "xtal";
-       reg = <0x00 0x3db>;        /* mainline's has none; the regmap comes from the parent */
```

Without `clocks`, every PLL's parent resolves to nothing and the whole tree recalculates as 0. The
hardware was running the whole time — BL2 programmed it — so what worked, worked because the
bootloader had left it that way.

| Measure         | Before   | After     |
| --------------- | -------- | --------- |
| `fclk_div2`     | 0 Hz     | 1 GHz     |
| eMMC read       | 201 kB/s | 45.0 MB/s |
| eMMC I/O errors | many     | 0         |

`dd if=/dev/mmcblk0 bs=1M count=256 iflag=direct` → 268435456 bytes, 5.96 s, **45.0 MB/s**.

### LEDs: one is fitted, and the other is active low

The factory tree carries a second, disabled node for the same pin as `sys_red`:

```
sysled { status = "disabled"; led_gpio = <&gpio 0x4c 0x00>; led_active_low = <0x01>; };
```

So `gpioleds`' active-high for that pin contradicts the vendor's own data, and driving it "on" drove
it high, which is off. Corrected to active low. Confirmed from the box: driving `power` lights the
**blue** LED and driving `standby` lights nothing, so only the power half is fitted on this unit —
the p291 reference design's second LED is not. Labels are now `power`/`standby`, matching the other
boards and the shared LED hooks.

### Wi-Fi: mainline plus one device id, packaged as DKMS

Not the vendor gen4m tree. `patches/mt76-mt7668/` takes mainline 6.18.44's mt76, adds
`0x037a:0x7608` beside the `0x7603` that `mt7663s` already claims, and builds **only** `sdio.c` and
`sdio_mcu.c` via a `Kbuild` that wins over the tree's own Makefile. The module keeps its mainline
name, so DKMS installs it under `updates/` where depmod prefers it: the stock driver with one id
added, not a second driver beside it. 1.4 MB against the vendor blob's 57 MB.

It binds, and stops at the ownership handshake:

```
mt7663s mmc1:0001:1: Cannot get ownership from device
mt7663s mmc1:0001:1: probe with driver mt7663s failed with error -110
```

and the chip then stops answering SDIO entirely — `mmc1: error -110 whilst initialising SDIO card` —
through warm reboots. ❓ Whether the clock fix changes this is untested: the chip wedged before it
landed, and nothing short of cutting VBUS brings it back. `power_on_pin = <&gpio 88 0>` does not
reset it, and sweeping the rest of the X bank did not either, so like the red LED and the
out-of-range `interrupt_pin = <&gpio 100 0>`, that node looks like reference-design data rather than
this board's wiring.

### Still missing

No `cpufreq` and no thermal zones. Both want nodes the vendor tree models its own way — mainline
gets them through SCPI and a `operating-points-v2` table this tree has neither of.

### Wi-Fi after the clock fix: the bus works, the MCU protocol does not

The clock fix changed the answer. With a real SDIO bus clock the chip enumerates and `mt7663s` binds
cleanly — where before it could not even take ownership:

```
/sys/bus/sdio/devices/  mmc1:0001:1  mmc1:0001:2
phy0                    wlan0  DOWN  <BROADCAST,MULTICAST>
```

So the ownership handshake that failed earlier was starving on a 0 Hz bus, not a chip difference.
The TX/RX workers run. What fails now is one layer up:

```
mt7663s …: Message 00000010 (seq 1) timeout
mt7663s …: Failed to get patch semaphore
mt7663s …: failed to load mediatek/mt7663pr2h_rebb.bin
```

The "not found" line that follows a semaphore timeout is a fallback message, not the fault: the MCU
never answers. `ip link set wlan0 up` returns `EIO`, and `mt7615_eeprom_init` warns because the
efuse reads back invalid, so the MAC is random.

**Mainline asks this chip for MT7663 firmware.** Feeding it the vendor's own MT7668 blobs under the
names it requests — `mt7668_patch_e2_hdr.bin` as `mt7663pr2h.bin`, `WIFI_RAM_CODE_MT7668.bin` as
`mt7663_n9_rebb.bin` — does not help either: the module load hangs and leaves no interface. The two
parts share an SDIO host interface and a Bluetooth driver, but not the MCU download protocol.

Bluetooth sits behind the same wall. `btmtksdio` binds function 2, accepts firmware
(`Firmware already downloaded`) and registers `hci0`, then times out identically:

```
Bluetooth: hci0: Execution of wmt command timed out
Bluetooth: hci0: Failed to send wmt func ctrl (-110)
hci0: … BD Address: 00:00:00:00:00:00 … DOWN
```

which matches the vendor tree's own note that its Bluetooth module takes a symbol from the Wi-Fi
one: the chip's MCU has to be brought up once, by whoever does it first.

So the remaining work is the MCU layer, not the bus and not the device id. `firmware-mediatek` is
staged into the image now so the mt7663 firmware is present offline either way.

### Both drivers tried; mainline is the one to carry

|                | mainline `mt7663s` + one id | vendor gen4m                        |
| -------------- | --------------------------- | ----------------------------------- |
| Size           | 1.4 MB                      | 57 MB                               |
| Builds on 6.18 | unmodified                  | after six compat fixes              |
| Binds the chip | yes — `phy0`, `wlan0`       | `insmod` hangs in module init       |
| Fails at       | patch semaphore, cleanly    | nothing legible; the process wedges |
| Diagnosable    | yes                         | no                                  |

The vendor tree needed `local_clock`'s include, `del_timer_sync` → `timer_delete_sync`,
`MODULE_IMPORT_NS` as a string literal, `tdls_mgmt`'s `link_id`, the removal of `scan_width`, five
`cfg80211_ops` signature shims and DFS master switched off — and then hung on load with two
unkillable `insmod` processes, recoverable only by `sysrq-trigger`. Mainline fails in one line and
leaves the box usable, so that is what the repo carries.

**The delta looks small enough to be worth upstreaming.** Both drivers name the same command:

```
vendor:    INIT_CMD_ID_PATCH_SEMAPHORE_CONTROL = 0x10
mainline:  Message 00000010 (seq 1) timeout      /* MCU_CMD(PATCH_SEM_CONTROL) */
```

So the MCU command set is shared and the difference is below it — the SDIO transport framing, or an
init step the vendor performs first (`wlanAccessRegister` reads TOP_HVR at `0x80021000` before the
semaphore, which mt76 does not). That is a bounded comparison against `mt7615/sdio_mcu.c` and
`mt76_connac_mcu.c`, and if it lands it is a device id plus a small quirk for a chip mainline
already half-supports — `btmtksdio` names MT7668 today.

❓ The chip's state also varies with how it was reset: after a cold power cycle it gets as far as
the patch semaphore, while after warm reboots it returns `query whisr timeout` instead.

## 2026-09-17 — validation pass against `docs/board-validation.md`

Ten warm reboots, checking devices after each rather than just that it came back:

```
reboot 1..10: root=/dev/sda2 emmc=/dev/mmcblk0boot0 wlan0=1 hci0=1 eth0up=1
```

All ten clean. The box also survived losing every USB device at once — it rebooted and came back
with no filesystem errors.

| Measure                     | Result                                  |
| --------------------------- | --------------------------------------- |
| Boot to `graphical.target`  | 16.18 s (6.11 kernel + 10.07 userspace) |
| eMMC seq read / write       | 43.3 / 32.7 MiB/s                       |
| eMMC random 4K read / write | 2711 / 3839 IOPS                        |
| USB stick read / write      | 21.2 / 20.8 MiB/s                       |
| USB throughput (Gb NIC)     | 196 Mbit/s, idle and under 4-core load  |
| `stress-ng` 4×cpu + 2×vm    | 120 s `--verify`, 6 passed, 0 failed    |

The eMMC write figures were taken in the last 128 MiB, outside the factory partitions, then the
region was restored and verified byte-identical. **`mmcblk` numbering moved between boots** — the
eMMC was `mmcblk0` one boot and `mmcblk1` the next, depending on whether SDIO probed first — so
every command here finds it through its `boot0` companion, exactly as `AGENTS.md` says to.

### What the dmesg audit turned up

The spec asks for `dmesg` accounted for line by line, and that is what found the rest of this:

| Line                                   | Cause                                      | Now                       |
| -------------------------------------- | ------------------------------------------ | ------------------------- |
| 24 × `invalid function uart_ao_a_card` | the `sd` node's nine vendor pinctrl states | one `default`; 0 errors   |
| `meson_uart c11084c0.serial … -2`      | vendor's single `clk_uart`                 | three named clocks        |
| `meson-saradc … [mem 0x0-0xc110867f]`  | two-cell `reg` under a one-cell root       | `reg = <0xc1108680 0x38>` |
| `meson-saradc … failed to get clkin`   | vendor's three clock names                 | mainline's four           |

Fixing the `sd` node's pinctrl brought up a **third MMC host** — the SD controller now probes where
before it sat in deferred probe. The ADC now registers as `iio:device0 meson-gxl-saradc`, which is
what reads this board's button, and `/dev/ttyAML1` appeared beside `ttyAML0`.

Each fix exposes the next node still wearing vendor wiring. Still erroring, and recorded rather than
guessed at: `meson_ee_pwrc` wants the resets and clocks mainline's node carries, `lima` wants its
bus clock, and the CMA reservation fails. None of them is reachable to test — the VPU, GPU and video
path have never been exercised on this box.

### Power control, settled

`uhubctl` reports the hub switching its ports, and the box keeps running with all four off — it is
not plugged into that hub at all. `ioreg` shows the serial adapter at location `0x1100000`, directly
on the Mac, and no devices under either hub. The hub's PPPS works; there is simply nothing on it. So
the box cannot be power-cycled from the host, and the Wi-Fi chip — which only a VBUS cycle recovers
once it wedges — needs a hand on the cable.

### The chip id is a candidate root cause, and the hub is not switchable at all

`is_mt7663()` decides the MCU message format, the EEPROM size and the firmware names, and it is a
bare equality:

```c
static inline bool is_mt7663(struct mt76_dev *dev)
{
        return mt76_chip(dev) == 0x7663;
}
```

with `rev` read from `MT_HW_CHIPID` in the SDIO probe. An MT7668 reports `0x7668`, so every one of
those decisions would quietly take the MT7615 branch on a chip that is an MT7663 sibling. That is
`patches/mt76-mt7668/0003`, and because the test is an inline used by `mt7615-common` and
`mt76-connac-lib` as well, `0002` now builds the whole SDIO path rather than the leaf alone. The
full stack compiles clean and installs over the in-tree modules through `updates/`.

**It is untested.** Adding a `dev_info` of the id never printed: `mt7663s_hw_init()` fails first —
the `query whisr timeout` lines _are_ that failure — and the probe jumps to its error path before
`mdev->rev` is ever assigned. hw_init did succeed once, immediately after a cold power cycle, which
is the only state in which the chip has reached the patch semaphore. Warm reboots do not restore it.

So the test needs a VBUS cycle, and that turns out to be impossible from here. Every port on both
hubs was cut individually:

```
hub 2-1 port 1..4 -> ALIVE      hub 2-2 port 1..4 -> ALIVE
```

The box answers on serial through all eight, so its OTG supply is not on either hub. A cable that
only draws power does not enumerate, so `uhubctl` and `ioreg` cannot tell such a port from an empty
one — which is why an earlier reading of "the hub is empty" was wrong.

### The chip id was right, and it is not the whole story

Cold power cycle, and the print lands:

```
mt7663s mmc2:0001:1: ASIC revision: 76680011 chip=7668
```

So `is_mt7663()` — a bare `mt76_chip(dev) == 0x7663` — was false on this part, and every decision it
gates (MCU message format, EEPROM size, firmware names) took the MT7615 branch. The patch is correct
and necessary. What it buys:

|                   | before                | after                       |
| ----------------- | --------------------- | --------------------------- |
| `mt7663s_hw_init` | `query whisr timeout` | completes                   |
| chip id read      | never reached         | `0x7668`                    |
| probe             | error path            | completes, driver **bound** |
| `phy0` / `wlan0`  | sometimes             | registered every boot       |

What it does not buy is a working radio. The patch-semaphore timeout has moved from probe to
interface-up:

```
12:19:37  ASIC revision: 76680011 chip=7668        /* probe */
12:22:40  Message 00000010 (seq 2) timeout         /* ip link set wlan0 up */
```

`ip link set wlan0 up` returns `EIO` with nothing logged at the netlink level, and the efuse still
reads invalid — `mt7615_eeprom_init` WARNs at `eeprom.c:31`, the EEPROM is zeroed and the MAC is
random. The vendor's calibration lives in its own `EEPROM_MT7668.bin`, which mainline has no reason
to look for.

So the remaining delta is the firmware download itself: MT7668's ROM does not answer the MT7663
patch-semaphore exchange. That is the comparison to make next — the vendor's
`wlanImageSectionDownload` path, which reads TOP_HVR through `wlanAccessRegister` before the
semaphore, against `mt76_connac_mcu_patch_sem_ctrl`. Both drivers agree on the command id, so it is
the framing or a missing wake step rather than a different protocol.

### Auto-boot has a trap: `usb start` resets the box rather than failing

A cold boot came up in a reset loop:

```
XHCI timeout on event type 33... cannot recover.
BUG: failure at ../drivers/usb/host/xhci-ring.c:467/xhci_wait_for_event()!
resetting ...
```

The `bootcmd` the autoscript installs ends in `run storeboot`, so a stick that will not read should
fall back to Android. It never gets there: `usb start` does not return an error, it **resets the
SoC**, so nothing after it in the command list runs and the box loops. `usb reset` at the prompt
does not clear it either, and the state survives a warm reboot.

Recovery, from the U-Boot prompt: `setenv bootcmd 'run storeboot'` then `saveenv`. Anything that
makes the XHCI controller unhappy — and it is unhappy with the hub, stick and Ethernet adapter that
were attached here — turns auto-boot into an unbootable box until someone interrupts it on serial.
❓ Whether a guard is possible from the vendor shell is unknown; no command tried so far probes USB
without risking the reset.

### Power-cycling the chip from the device tree

The tree already expresses it. `mmc-pwrseq-simple` is the mechanism, and the SDIO host references
one:

```
sdio_pwrseq: sdio-pwrseq {
        compatible = "mmc-pwrseq-simple";
        reset-gpios = <&gpio 88 1>;     /* GPIOX_9 */
        clocks = <&wifi32k>;
        post-power-on-delay-ms = <100>;
};
```

The mmc core runs it on `mmc_power_off`/`mmc_power_up`, so unbinding and rebinding `d0070000.sdio`
is already a device-tree-driven chip power cycle — it just has no physical effect here, because
nothing responds to GPIOX_9 and a sweep of the rest of the X bank found no line that drops the card
off the bus.

The other lever is `vmmc-supply`. Ours is a `regulator-fixed` marked `regulator-always-on`, which
the core cannot gate. A `regulator-gpio`, or a fixed regulator with a `gpio` and no `always-on`,
would let `mmc_power_off` cut the rail — but only if a GPIO actually switches it. If the radio sits
on the 3.3 V rail with no enable, which is what the evidence so far suggests, no device tree can
express a power cycle the board does not have.

❓ The negative sweep was run against a chip already wedged. The test worth doing is the positive
one: with the radio working, toggle each candidate and watch for the card to leave the SDIO bus.

### Android proves the radio has a power line, and names the caller

Booted to the factory image, its serial log shows the vendor driver switching the radio on:

```
aml_wifi wifi: [usb_power_control] Set WiFi power on !
aml_wifi wifi: [usb_power_control] Set BT power on !
```

So the `wifi` node's `power_on_pin` is not decoration — Android drives it, twice, for the two
halves. That settles the earlier doubt: there **is** a switchable line, and the reason
`mmc-pwrseq-simple` with `reset-gpios = <&gpio 88 1>` does nothing is that GPIOX_9 is not it. The
vendor's index and mainline's pin numbering agree for the LED at 14, so the offset is not a simple
shift; the mapping has to come from the vendor pinctrl's own pin list rather than by assuming the
two number the same bank the same way.

Once that pin is known, a device tree can express the power cycle — either as the `reset-gpios` of
the existing pwrseq, or as a `regulator-gpio` for `vmmc-supply`, which would let `mmc_power_off` cut
the rail and give the host a real way to recover a wedged chip.

### The USB bus, not the software

The same boot could not read its USB devices at all:

```
usb 1-1.1: device descriptor read/64, error -110
usb 1-1.1: Device no response
usb 1-1.1: device not accepting address 7, error -62
usb 1-1-port1: attempt power cycle
```

Android fails on it exactly as U-Boot's XHCI did, so the earlier `xhci_wait_for_event()` BUG and the
boot loop are a device or cabling fault rather than anything in the boot chain.

### Where the Wi-Fi work stands, and why it iterates so slowly

With the environment auto-booting USB from cold, the chip probes cleanly — no `whisr` timeouts, no
semaphore failure, `phy0` and `wlan0` registered, and only the efuse WARNing left:

```
WARNING: CPU: 3 at mt7615/eeprom.c:31 mt7615_eeprom_init+0x348/0x4d0 [mt7615_common]
wlan0  DOWN  2a:a2:3f:be:a7:a6
```

`ip link set wlan0 up` still returns `EIO`, and prints **nothing** — so the failure is inside
`mt7615_start()` or the firmware load below it, on a path with no `dev_err`. `dev_dbg` is invisible
too: this kernel has no dynamic debug, and `__mt7663_load_firmware` logs "Firmware is already
download" only at debug level, so it cannot be told from here whether the MT7668 images were used,
skipped, or never reached.

Three things make each attempt expensive:

|                               |                                                              |
| ----------------------------- | ------------------------------------------------------------ |
| A failed `up` taints the chip | every later probe returns `query whisr timeout`              |
| Android taints it too         | `aml_wifi` powers and initialises the radio before we get it |
| `unbind`/`bind` of `mt7663s`  | crashes the box (`mt7663s_remove` oops, reset)               |

So the chip is only clean after a **cold power-on that boots straight to Armbian**, and there is one
experiment per power cycle, which no host-side switch can perform on this wiring.

**Next step, when someone picks this up:** add a `dev_info` to `mt7615_start()` and to the top of
`__mt7663_load_firmware()` reporting which branch is taken and what `MT_TOP_MISC2_FW_N9_RDY` reads.
That turns the silent `EIO` into a fact, and it is the only way to tell whether the firmware
selection added in `patches/mt76-mt7668/0004` is being exercised at all.

### The silent EIO, named at last

With every failure on the MCU init path reported, one `ip link set wlan0 up` says all of it:

```
mt7663s mmc0:0001:1: Message 00000010 (seq 1) timeout
mt7663s mmc0:0001:1: Failed to get patch semaphore
mt7663s mmc0:0001:1: failed to load mediatek/mt7668_patch_e2_hdr.bin
mt7663s mmc0:0001:1: MCU init failed: -11
mt7663s mmc0:0001:1: MCU not running, cannot start
```

Read from the bottom: `mt7615_start()` refuses because `MT76_STATE_MCU_RUNNING` was never set; it
was never set because `mt7663s_init_work()` discarded an `-EAGAIN`; that came from the firmware
load; and the load died on command `0x10`, the patch semaphore.

**Two things are settled by this.** The chip-id selection from `0004` is exercised and correct — the
driver is asking for `mt7668_patch_e2_hdr.bin`, the chip's own image, not an MT7663 one. And the
container is not the problem either, since the file is never reached: the chip does not answer the
semaphore that precedes the download.

So the gap is exactly where the ranked comparison put it — the MCU download sequence, item 2. The
MT7668 ROM does not implement the MT7663 patch-semaphore exchange, though both drivers agree on the
command number. The next thing to try is the step gen4m performs first and mt76 does not:
`wlanAccessRegister` reads TOP_HVR at `0x80021000` before touching the semaphore, which would wake
or identify the ROM. That was item 6 on the list and untestable until now; it is testable now.

The error reporting that produced this is `patches/mt76-mt7668/0005`, and it stands on its own: five
failure paths on a workqueue init, none of them audible on a kernel without dynamic debug.

## 2026-09-20 - the PCB silkscreen, and the part behind the product name

`905_DG_ZX01_V01 2025/09/03`. Same `_DG_ZX_` vendor PCB family the RK3518 boxes carry, with the
Amlogic part number in front and a date code behind. It does not say M20, so the board key stays the
retail name.

**The SoC is an S905L3.** Nine strings in `getprop.txt` say `S905LTS`, which is the vendor's product
name, but `ro.fota.platform` reads `S905L3` and `ro.fota.device` reads `S905L3_9_ZX001` - whose
`ZX001` is the same vendor board family as the silkscreen's `ZX01`. The silicon answers to GXLX2 in
the BL1 banner and in `amlogic-dt-id = gxlx2_p291_2g`, so GXLX2 is the die and S905L3 is the part it
is sold as.

## 2026-09-26 — where the vendor U-Boot keeps its environment

- `gxlimg -t bl3x -d` decrypts `stock/h96max-m20/loader-stages/bl33.enc`; the result is an `LZ4C`
  container whose raw LZ4 block, from 0x80, decompresses to 730520 bytes of
  `U-Boot 2015.01-g7ae3b4f-dirty (Jun 10 2026 - 09:09:02)`.
- A built-in partition table sits at 0x0a4d18, 40-byte entries of name, size, offset and mask:
  `bootloader` 4 MiB, `reserved` 64 MiB, `cache` 0, `env` 8 MiB, then `logo` and `recovery` at 32
  MiB. Every offset is 0: the layout is computed at boot from the sizes and the gaps between them,
  and the device tree's own list, which starts at `logo`, overrides the later sizes.
- So `env` is not at a stored sector: it follows `cache`, whose 1120 MiB on the eMMC comes from
  somewhere other than this table, not found.
- The layout itself is stored: `reserved` (sector 73728, 36 MiB) opens with an `MPT` table - magic
  `MPT`, version `01.00.00`, 20 entries of name, size, absolute offset and mask, and a checksum -
  giving every partition's offset, `env` at 1236 MiB among them. The two gzipped `AML_` multi-DTB
  copies sit at `reserved` +4 MiB and +4 MiB 256 KiB (sectors 81920 and 82432), both identical to
  `factory-multidtb.bin`. Entry 5's `cache` node is 1120 MiB, the size the built-in table leaves at
  0, and BL33 carries "update mbr/partition table by dtb": `env` should move with that size.
- BL33 reads the multi-DTB at MMC init, before `preboot`: `Find match dtb: 5`, `parts: 17`, then
  `mmc env offset: 0x4d400000` - `env`'s offset is computed there, from the tree. Each copy carries
  a checksum U-Boot verifies (`_verify_dtb_checksum()`: `calc 74a83725, store 74a83725`,
  `total valid 2`): not signed, but an edited copy needs a matching checksum. What BL33 does with an
  invalid DTB is not in the log.

## 2026-10-01 — validation after a deploy

- `rk35xx-deploy` from the host: payload, DKMS rebuild, the tree with its new model string. Rebooted
  onto it in under a minute.
- The watchdog was never armed: the payload carried no drop-in, `RuntimeWatchdogUSec=0`. It now
  ships the Rockchip boards' `zz-rk35xx-watchdog.conf`. The GXBB watchdog counts at 1 kHz into 16
  bits, a 65.5 s hardware maximum; systemd asks for 80 s and the kernel pings in between:
  `Watchdog running with a hardware timeout of 1min 20s`.
- mt76 at boot: the box's development blacklist of `mt7663s` removed, `wpa_supplicant@wlan0`
  enabled. 18 warm reboots: the driver loads and joins on its own every time, boot 14.1-16.7 s, no
  failed units. `hci0` read `DOWN` twice at 22 s of uptime and `UP` at 60 s on eight more boots:
  setup timing, not a failure.
- USB drive, the fixed `fio` set: 21.3 MiB/s read, 21.1 write, 1842 and 1644 random 4K IOPS; USB 3
  on a USB 2.0 host behind a hub, `usb-storage`.
- `btmgmt find` read 0 under `timeout 20`: killed before it flushed its output. Run to completion it
  finds devices.
- The Wi-Fi findings of the day are in `worklog-wifi.md`.

## 2026-10-07 — the hang under a build is a machine check

- A DKMS build of mt76 at four jobs took the box down mid-build; the watchdog reset it. ramoops kept
  the cause: `Kernel panic - not syncing: Asynchronous SError Interrupt` in `cc1`, tainted
  `MACHINE_CHECK` - an external abort from the memory system under load, not a software fault.
- Every build that completed here ran two jobs. The payload now caps DKMS at two through
  `/etc/dkms/framework.conf.d/`, which first boot, `rk35xx-update` and kernel upgrades all read.

## 2026-10-07 — suspend and the keys

- `/sys/power/mem_sleep` offers `s2idle` alone: the factory BL31 is PSCI 0.2, with no system
  suspend.
- With no IR receiver the Bluetooth remote is the only wake source, and it cannot wake `s2idle` yet:
  its events arrive on the SDIO interrupt, which `meson-gx-mmc` does not arm for wake.
- logind powered the box off on the power key, and nothing turns it back on short of a power cycle.
  The M20 now ships a logind drop-in ignoring power, suspend and hibernate keys, short and long;
  `busctl` reads `ignore` for each. The power LED is on at boot from the tree's `default-state`.
- `armbian-install` would zero 0-10 MiB, partition over `reserved` and write Le Potato's u-boot. The
  M20 ships a `platform_install.sh` defining no `write_uboot_platform`, so its pre-flight finds no
  install method: against a loop device, exit 72, `refusing to modify`, the target unchanged.

## 2026-10-11 — the LED was on the other pin

- The blue LED lit through boot and went dark once Linux was up. Blinking `GPIOZ_14`, our `power`
  node, lit nothing; blinking `GPIODV_24`, our `standby`, blinked the LED.
- The factory's `sys_red` on `GPIODV_24` is the fitted one. Its `gpioleds` node is active high and
  "off", which on this active-low pin lit it, and Android's LED looked like the green one's.
- The tree now has one LED, `power` on `GPIODV_24`, active low, on by default; `sys_green` is marked
  not fitted. Lit through boot and after. The leds-gpio driver turns it off at shutdown and the LED
  core on suspend, so it needs no hook.

## 2026-10-11 — HDMI and the GPU

- Grafted mainline's display, GPU and decoder nodes one block at a time, rebooting on each. The VPU
  power domain registered once `pwrc` had its twelve resets and two clocks.
- The vendor CMA pools came to 480 MiB, none used by mainline, and one, `linux,secmon`, was reusable
  CMA over BL31's 2 MiB that U-Boot `/memreserve/`s at `0x10000000`. All disabled; one 256 MiB
  `linux,cma` instead. `MemAvailable` 1.81 GB after. The SError under a 4-core build may have been
  movable pages landing in BL31's memory; not retested.
- HDMI at mainline's `0xc883a000`: `Unsupported HDMI controller (0d0d:0d:0d)`. GXLX2 maps the
  controller directly at `0xda800000`, as G12A does — "[RFC PATCH 0/2] drm/meson: add HDMI support
  for GXLX2" (linux-amlogic, 2026-07), from an S905L3 FiberHome HG680-LC.
- meson-drm and meson-dw-hdmi are built into Armbian's kernel. Wrong turn: the node at `0xda800000`
  with a GXL fallback stopped the boot, no ping, nothing on netconsole — built-in meson-dw-hdmi
  bound first and wrote its GXL port layout into the direct window. Recovered by writing the tree
  onto the stick from the host.
- Fixed by dropping `reset-names`: the built-in driver fails its first reset lookup before mapping
  anything. `meson-dw-hdmi-gxlx2`, DKMS, takes resets by index, pins the node with `driver_override`
  and releases it from the built-in one at load. `Detected HDMI TX controller v2.01a with HDCP`,
  fbcon on `fb0`, 2256x1504@60.
- lima: `Mali450` under Mesa 25.0.7, `kmscube` 60.0 fps vsync-locked, devfreq at 744 MHz.

## 2026-10-11 — the panel and glmark2

- The panel is a BOE `135` over HDMI, EDID-preferred 2256x1504, driven at it: 235.7 MHz over
  2536x1549, 60.00 Hz. The console font renders at native size.
- `glmark2-es2-drm` on screen at 2256x1504: score 64, every scene but `terrain` (GLES 2 lacks it),
  no artifacts. `--off-screen -s 1920x1080` ignores the size under DRM and scored 47 at 2256x1504.

## Video codecs

- Encoder and decoder work: `research/h96max-m20-video-codecs/worklog.md`.

## 2026-10-12 — HDMI audio

- No sound card: the vendor's audio nodes bind to nothing in mainline. Grafted mainline's GXL AIU at
  `0xc1105400` with its nine clocks and `RESET_AIU`, a `gx-sound-card` linking the I2S encoder to
  the HDMI transmitter, and `#sound-dai-cells` on `hdmi_tx`. `dw-hdmi-i2s-audio` was already there
  through `meson-dw-hdmi-gxlx2`.
- `H96-MAX-M20` registers; `AIU HDMI CTRL SRC` defaults to I2S. The panel's ELD offers 2-channel
  LPCM, 32-192 kHz. `speaker-test` at 44.1, 48 and 96 kHz: heard, no driver error.
- The screen blinked once after the first playback, with and without audio, and the kernel logged no
  HDMI event. A fresh boot, playback and three rates did not bring it back.
- `rmmod snd_soc_meson_aiu` while the card was up: NULL dereference at `0x13`, the watchdog reset
  the box; the journal kept no trace.

## 2026-10-12 — boot output on HDMI

- The generated `boot.scr` gave `console=ttyAML0` alone: kernel and systemd output reached serial
  only. It now ends `console=tty1 consoleblank=0 loglevel=1`, as the Rockchip boards' command line
  does: `/dev/console` is HDMI, systemd's status shows there from ~10 s, when the DKMS HDMI driver
  brings up `fb0`, and kernel messages stay out of it. The box's own `boot.scr` got the same edit.
- A shutdown logged `Failed unmounting tmp.mount` in 2 of 12 boots: the services' PrivateTmp
  directories still in use.

## 2026-10-12 — the panel blinks on some boots

- On about one boot in three the BOE panel loses sync at random, as if the cable were pulled; on the
  others it holds. The mode, every clock, the HDMI PLL and PHY registers and the whole ENCP block
  read the same on both kinds of boot. `HHI_HDMI_PLL_CNTL_I` differed, but it is a live monitor
  field that changes by the second.
- The transmitter sees nothing during a blink: no HDMI interrupt, no `EVENT=` with
  `dw_hdmi.dyndbg=+p`. The 2827 interrupts every boot logs are the EDID reads. The panel's board
  drops sync on its own.
- Amlogic's driver picks the same PHY profile for a non-CEA mode, and the 3G profile (`0x33353382`,
  `0x2036315b`) from a 200 MHz pixel clock did not stop it. Reverted.
- Blanking and unblanking `fb0` on a blinking boot re-runs the PLL setup and stopped it. The 235.7
  MHz pixel clock needs a fractional PLL; a lock that comes up marginal fits.

## 2026-10-12 — cpufreq and thermal through SCPI

- The factory ran the CPUs to 1.752 GHz through the SCP firmware; the tree had the MHU and SCPI
  clock under vendor bindings mainline does not match, so no cpufreq and no thermal zone.
- Mainline's GX SCPI grafted: the MHU at `0xc883c404` with SPI 208-210, SCP shared memory at SRAM
  `0x13000`/`0x13400`, the SCPI node with `scpi_dvfs` and `scpi_sensors`, `#cooling-cells` on the
  CPUs, and `cpu-thermal` in place of the vendor zone. `scpi-cpufreq` offers the factory table, 100
  MHz-1.752 GHz; the sensor reads 66-67 °C idle.
- Five minutes of `stress-ng --cpu 4`: 78 °C in 30 s, the 80 °C passive trip throttles to 1.0-1.2
  GHz from 50 s, 88 °C at the end. No crash.

## 2026-10-12 — four-job DKMS builds hold

- `dkms build mt76-mt7668 -j 4 --force`, three times in a row with SCPI DVFS on: 9:37, 8:50 and
  9:03, all clean, no SError in the kernel log. Two jobs took ~25 min. The crash under a 4-core
  build was the reusable CMA pool over BL31; the two-job cap is gone, and `rk35xx-update` removes
  the copy it installed.

## 2026-10-12 — Linux 7.x and the DKMS packages

- Armbian trixie arm64 offers `linux-*-edge-meson64` 26.8.8, 7.2.8; `current` stays 6.18.44.
- `linux-headers-edge-meson64` alone, no image: DKMS autoinstall builds and installs the codecs,
  HDMI and btmtksdio for 7.2.8 from the 6.18.44 trees; mt76 fails on 7.x's mac80211 (the action
  frame union, `link_id` arguments).
- The fetch scripts took `v6.x/` from kernel.org whatever the version; the directory now follows the
  major. `rk35xx-update --kernel 7.2.8-edge-meson64` fetches 7.2.8's sources (all mt76 and btmtksdio
  patches apply as they are) and builds for that kernel alone: all six install for 7.2.8 while
  6.18.44 keeps its own. A plain `rk35xx-update` afterwards restores the 6.18.44 trees and leaves
  the 7.2.8 modules installed.
- `fetch-mt76-src.sh` left an empty `.new.tmp` tree after every successful fetch.
- 7.2.8 itself not booted. `boot.scr` loaded `vmlinuz-<version>`, `uInitrd-<version>` and
  `dtb-<version>/` by name, files the next `current` kernel upgrade deletes; `build-image.sh` now
  writes `/boot/Image`, `/boot/uInitrd` and `/boot/dtb/`, the links Armbian keeps on the installed
  kernel.
- First boot of that template after a soft reboot: no network. A diagnostic `boot.scr` (each step
  logged to `diag.txt` by `fatwrite`, then the old boot) gave `devtype=usb devnum=0`, `part uuid`
  `00000000-02`, and all three links loaded at the files' sizes. This stick predates the disk
  signature `build-image.sh` writes, so `root=PARTUUID=00000000-02` named nothing; Linux lists no
  PARTUUID for it. With `sfdisk --disk-id` set, the template booted from a power cycle:
  `root=PARTUUID=9736a7e8-02`, all units up, Wi-Fi joined.

## 2026-10-13 — 7.2.8 booted

- `linux-image-edge-meson64` and `linux-dtb-edge-meson64` install beside `current`; the postinst
  moves `/boot/Image`, `uInitrd` and `dtb` to 7.2.8, and `rk35xx-dtb-persist` puts our tree in its
  dtb directory. The install's DKMS autoinstall rebuilt from the 6.18.44 trees and lost mt76, so
  `rk35xx-update --kernel 7.2.8-edge-meson64` before the reboot, as `docs/apt-upgrade.md` says.
- A soft reboot came back in 40 s on 7.2.8. All units up; mt76 joined Wi-Fi, Bluetooth up, HDMI
  connected, lima loaded. H.264, HEVC and VP9 bit-exact at 1080p and 4K; MPEG-2 at 720x576 and 1080p
  complete; MPEG-4, MJPEG and VC-1 as on 6.18.44. Both encoders 60 frames at 720p. `scpi-cpufreq`
  with the same table, `cpu-thermal`, HDMI audio plays at 48 kHz.
- Back to 6.18.44 for daily use: `rk35xx-update --kernel 6.18.44-current-meson64`, the links back on
  6.18.44, reboot, then the edge packages purged. The purge leaves the generated `uInitrd-<version>`
  and our tree in `dtb-<version>/`, which no package owns.

## 2026-10-13 — DKMS follows the kernel, mt76 builds what it installs

- Armbian moves `current` to a new series under the same package name: 25.11.2 is 6.12.58, 26.2.1
  6.18.10. A plain `apt upgrade` brings the next series.
- The mt76 package built every mt76 driver the kernel's config enables, 48 linked objects, to
  install six. The `dkms.conf` the fetch writes now sets the other 22 `obj-$(CONFIG_*)` symbols
  empty: 154 s instead of 516 s for `dkms build`, 12 links, and Wi-Fi from a reboot on the result.
- `01-rk35xx-kernel-dkms-src`, apt with `linux-image`, `linux-dtb` and `linux-headers-edge-meson64`
  and nothing else: the headers configure first and run `header_postinst.d/dkms`, which built from
  the 6.18.44 trees and failed mt76 while only `postinst.d` carried the hook. In both directories:
  the hook fetches 7.2.8's sources at the headers' turn, autoinstall builds all six, no error. The
  image's turn fetches again, from the cached tarball.
- `build-image.sh` stages `linux-headers-<flavour>` of the base's own kernel; `board.conf` named
  `current`. Against `armbian-lepotato-trixie.img`'s apt state: `linux-headers-current-meson64` for
  6.18.44.

## 2026-10-14 — the silent reset, closed

- The one silent reset, the first HEVC decode on 2026-10-12, left an empty pstore and was never
  reproduced. Its profile matches the 4-job build's SError: a reset under memory load while the
  reusable `linux,secmon` pool overlaid BL31. The pool's removal and the reset entered the repo in
  one commit, so whether the box ran the fix at the time is unknown.
- None since: three 4-job DKMS builds, a 26-minute 4-job ffmpeg build, the codec matrices to 4K, ten
  warm reboots and kernel 7.2.8. Closed as the secmon pool; reopened if it recurs.

## 2026-10-14 — the panel blink is not a clock mismatch

- The device tree sets no display pixel clock. Its clocks run at mainline's GXL rates: VPU 666.67
  MHz from `fclk_div3`, VAPB 250 MHz, HDMI `isfr` 24 MHz from the crystal.
- The factory kernel, 4.9.113 from the eMMC backup's `boot`, programs GXLX2's HDMI PLL the GXL way,
  with mainline's constants: `CNTL3 0x860f30c4`, `CNTL4 0x0c8e0000`, `CNTL5 0x001fa729`,
  `CNTL6 0x01a31500`. No G12A PLL values appear in its routine. Its table ships fractional DCOs near
  this one.
- Live at 2256x1504: `CNTL 0xc00002c4` (locked, m 196), `CNTL2 0x800cb1aa` (fraction 426/1024), DCO
  4713.98 MHz, /2 to 2.357 GHz TMDS.
- Differences from the factory: it resets the PLL up to ten times until the lock bit sets, where
  mainline resets once; it has an `sspll` spread-spectrum switch; and its table has no entry for
  this DCO, since its HDMI driver drives listed modes only. The lock bit is set on blinking boots
  too, so the retry would not have fired.
- Reported from the screen: some blinking starts when the panel is switched on and stops by itself
  later. A receiver still adapting to the signal fits that; a PLL that locked marginal does not
  heal.
- Driven from a Mac at 2256x1504, the panel never blinks: the weak side is the box's output at this
  mode, not the panel's receiver.

## 2026-10-15 — LE heard nothing

- The BLE remote never showed in a scan. `btmgmt find -l` found no device in 15 s; `btmon` showed LE
  Set Scan Enable succeed and no advertising report follow.
- `btmtksdio-mt7668` `0001` skipped reading the supported-command bitmap, so the core took every LE
  command as absent and set the LE event mask to `0x650`: no LE Advertising Report, no LE Connection
  Complete. The firmware's own bitmap, read with `hciconfig hci0 commands`, has octets 25-28 empty
  as well, so reading it would not have helped.
- `0001` now fills octets 25-28 with the Core 4.2 LE commands and still skips the read: mask
  `0x65f`, 60 devices in an LE scan, the remote paired as `Bluetooth remote Keyboard` and
  `Bluetooth remote Mouse`, `2b54:1600`.

## 2026-10-15 — the BLE remote keymap

- The bundled remote pairs as `2b54:1600` and sends the 3518D handset's scancodes: cog `c008f`,
  hamburger `c0011`, OK `c0041`, backspace `c0040`, YouTube `c0056`, Netflix `c003b`, Prime Video
  `c003d`, voice `c0221` plus a stray `700aa`.
- `rk35xx-bt-remote.hwdb` moves to `firmware/common/` and both payloads list it; the R69 and H96 Max
  still do not, their handsets uncaptured. `rk35xx-input-names.rules` names it
  `/dev/input/bt-remote` and `bt-remote-mouse`.
- Installed by hand: all nine overrides reach the device, and the remapped buttons report the new
  keycodes on the handset.

## 2026-10-16 — the button, not found

- No input device for the front button. The factory tree's `gpio_keypad` names `GPIOAO_2`, active
  low; polled with `gpioget` while pressed, it stayed high. `gpiomon` cannot take edges on that pin.
- The factory U-Boot's `upgrade_sadckey` checks SARADC channel 0 below `0x50`. Every channel of
  `iio:device0`, polled for 3 minutes with the button pressed and held several times: none dropped.
  Channels 0, 2, 3, 4, 5 and 7 wander over hundreds of counts, as unconnected inputs do; 1 and 6
  hold steady, 9 reads 0.
- All six variants of the factory multi-DTB name the same `gpio_keypad` pin, and the factory kernel
  registered `gpio_keypad` as an input; U-Boot itself is encrypted, `bl33.enc`, with no tree to
  read.
- Every pin no driver claims, 78 lines bar the console's `GPIOAO_0` and `GPIOAO_1`, read with
  `gpioget --as-is` for 3 minutes with the button pressed: no line changed.
- Held through a power cycle it keeps the USB burning gadget up, as recorded on 2026-09-14, so it is
  wired to something. Next: `gpio input` and `saradc getval` at the U-Boot prompt with it held.
- No IR receiver on the board, from the hardware itself; `dtb.md` had called one present.

## 2026-10-16 — 4K on the screen

- Watched on the BOE panel: hardware decode plays every size; 4K at 30 fps is clean, 4K at 60 fps
  glitches. Measured in the Fuseamp work: a frame dumped from the scanout buffer is whole, so the
  display's video plane, reading 3840x2160 NV12 at every 60 Hz refresh, about 750 MB/s, is what
  breaks. Half the data reads clean.

## 2026-10-16 — mt76 under load

- wlan0 given a DHCP lease from a networkd file in `/run` at route metric 2048, so eth0 kept the
  default route; `iperf3 --bind-dev wlan0` to plex, 10 s each.
- 2.4 GHz, channel 1 at 40 MHz, -36 dBm: idle 127 up and 118 down; under `stress-ng --cpu 4`, load
  1.8, 128 and 113; 131 up once the load stopped. The SoC read 66 °C.
- 5 GHz not run: the box was associated on 2.4 GHz and stayed there.

## 2026-10-16 — the owner's checks

- Display, from the owner: a TV at 1080p and 4K, a PC monitor, and HDMI hotplug all work.
- The BLE air-mouse is the 3518D handset's, where it works; not tried here.
- The front button is closed as no Linux input: what it drives at power-on is left unread.

## 2026-10-16 — validation audit

- Uptime 4 h 49 min: no failed units, 15.5 s to `graphical.target`, the watchdog held by systemd at
  80 s, 1951 MB, every DKMS package installed.
- dmesg at warning and above, line by line, is in `board.md`. One is a bug: four
  `stop_streaming operation is leaving buffer N in active state` traces, from `fuseamp-flips` and
  `fuseamp-quality`. ffmpeg decodes of H.264, HEVC 8- and 10-bit and VP9 to 4K, stopped after 5 or
  60 frames, add none.
- `Bluetooth: hci0: Opcode 0x041a failed: -22` once, during the pairing scans; nothing broke.
- The live box cleaned: `mt7668_patch_e1_hdr.bin`, `TxPwrLimit_MT76x8.dat` and
  `BT_RAM_CODE_MT7668_1_1_hdr.bin` removed from `/lib/firmware/mediatek`, none loaded or packaged;
  the development `rtnl-watchdog` timer, service and script removed; `/root` from 5.6 to 4.2 GB.

## 2026-10-16 — clock measurement, and a reboot's findings

- `meson_clk_msr` given mainline's compatible and one window from `0x8758`; back from a soft reboot
  in 40 s. `measure_summary` reads `hdmi_tx_pixel` 235.699 MHz, `hdmi_todig` 235.695,
  `vid_pll_div_out` 471.375, `vpu` 666.625, `clk81` 166.664.
- The 4-hour log audited earlier held 9 lines at warning and above: the four traces had pushed the
  boot lines out of the ring buffer. A fresh boot logs 35, all now in `board.md`. Among them the
  HEVC encoder's probe, eight lines at `err` including `vpu_probe fuck, clock_a: 0 …`; it does reach
  the log, though its source marks it `LOG_DEBUG`.
- Wi-Fi did not rejoin: `wpa_supplicant` scans 2437 MHz only, and the access point has moved
  to 2412. `wpa_cli scan freq=2412` joined it; the configuration is unchanged.
- The stick's FAT `boot.scr` carries `cma=768M`, edited 2026-10-14 with `boot.scr.before-cma` beside
  it: CMA is 768 MiB here, against the 384 MiB pool `board.conf` ships. The 4K CMA failure of
  2026-10-13 was measured at 384 MiB.

## 2026-10-16 — Wi-Fi joins on its own

- The box's `wpa_supplicant-wlan0.conf`, hand-written on 2026-09-18, lost its two `scan_freq` and
  `freq_list` lines; a backup sits beside it. `/etc/systemd/network/25-wlan0.network` gives wlan0
  DHCP at route metric 600, under eth0's 100. A forced disconnect rejoined on 2412 MHz; from a
  reboot the box came back over Wi-Fi in 35 s at `192.168.1.239`.

## 2026-10-16 — 768 MiB of CMA

- `cma=768M`, added on the box for 4K at 60 fps, becomes the tree's pool size: `linux,cma` from 384
  to 768 MiB, `BOARD_CMA` still empty. The box's `boot.scr` keeps its `cma=768M`, now the same size
  as the tree's.

## 2026-10-16 — the HEVC encoder, quiet

- Its nine probe lines, `vpu_probe fuck …` among them, are all `LOG_DEBUG`, printed because the
  module's `print_level` defaulted to `LOG_DEBUG` through a bare `printk`. `meson-codecs` `0016`
  defaults it to `LOG_ERROR`. Rebuilt through DKMS and reloaded: no line at warning or above from
  the probe; a 1280x720 HEVC encode gives 60 of 60 frames.
- The boot before ended with no shutdown logged, pstore empty and the watchdog boot status 0; the
  next came up with the cable out and joined Wi-Fi alone, `192.168.1.239`.

## 2026-10-18 — the panel blink was the cable

- With another HDMI cable the BOE panel no longer blinks at 2256x1504, 60 Hz: the cable, not the
  box.

## 2026-10-19 — CEC

- No `/dev/cec*`: mainline's `ao-cec.ko` is built, but the tree has only the vendor's
  `amlogic, amlogic-aocec` node, and its pin group asks for `ao_cec` where mainline's GXL pinctrl
  lists `cec_ao` (debugfs `pinmux-functions`).
- Grafted `cec@100` from `meson-gx.dtsi` + `meson-gxl.dtsi` and renamed the function. After a
  reboot: `ao_cec` loads, `/dev/cec0`, GPIOAO_8 held by `c8100100.cec` as `cec_ao`;
  `cec-ctl --playback` takes physical address 1.0.0.0 and logical address 4. A topology scan finds
  nothing else: the panel has no CEC. Kernel errors as the boot before.

## 2026-10-19 — vendor nodes left unbound

- 77 enabled nodes with a `compatible` bind no driver on 6.18. Most are the vendor 4.9 software
  stack (`vout`, `amvideom`, `ppmgr`, `codec_mm`, `ion_dev`…), whose work meson-drm, meson-vdec, AIU
  and SCPI do, or plumbing that needs no driver of its own.
- Hardware with a mainline driver but nothing to drive here: CVBS (`cvbsout`, `vdac`), the `t9015`
  analogue codec and S/PDIF — the box fits none of those jacks — and `aml_vrtc`, an alarm register
  with no suspend wake to serve. `ge2d` and the deinterlacer have no mainline driver for GXL.

## 2026-10-19 — DDC/CI

- `ddcutil -b 0` on dw-hdmi's own master, `DesignWare HDMI`: `EOPNOTSUPP`, every VCP read retried
  out.
- `i2c-gpio` on GPIOH_1/2 with `ddc-i2c-bus` on `hdmi-tx`, `hdmi_i2c` dropped from its pins: the bus
  bound, but the EDID read 0 bytes and the console fell to 1024x768. `mux6` still `0xe000003f`, bits
  29-30 the `hdmi_scl`/`hdmi_sda` mux U-Boot set; with no `gpio-ranges` requesting the lines does
  not switch it. Cleared by hand: EDID 256 bytes, 2256x1504, `getvcp 62` reads volume 50.
- `hdmitx_ddc_gpio`, the two pins on `gpio_periphs`, as the bus node's default state. After a
  reboot: `mux6` `0x8000003f`, EDID 256 bytes, 2256x1504, volume 50, brightness 100 read and 90 set
  and back; CEC keeps physical address 1.0.0.0.

## 2026-10-20 — TVBian's kernel and packages

- `./build.sh kernel kernel/meson64.conf`: kernel.org's newest longterm, 6.18.57, Armbian 26.8.1's
  meson64 config as a defconfig, mt76, btmtksdio, `meson-dw-hdmi` `0001` and a socinfo ID applied
  in-tree. First booted as 6.18.44 through a one-shot `extlinux.conf` in front of Armbian's
  `boot.scr`, a unit renaming it after one boot: Wi-Fi −48 dBm, BT, CMA 768 MiB, PSCI reboot.
- HDMI stayed dark: the tree's `hdmi-tx` has no `reset-names`, which the DKMS `0002` had hidden by
  taking resets by index. `soc0` was absent, as it had been on Armbian: no `ao-secure` node. The
  serial needed `/firmware/secure-monitor`. All three, as fdtput on the test tree, then
  `board.tvbian.patch`.
- Wrong turn: the three copied into Armbian's own tree, with `boot.scr` falling through to Armbian
  when `extlinux.conf` is gone, hung the boot. The stick came out; a recovery `boot.scr` loaded the
  saved original tree. Cause not isolated; the patch stays off Armbian's kernel.
- `soc_id` read `GXLX2 (Unknown)`: package `0xc5` is named nowhere public. `S905L3` at mask `0x0`,
  as upstream's S905L: `GXLX2 (S905L3)`.
- The running decoder was mainline staging's, not ours: Armbian's DKMS had replaced it. The codecs
  moved in-tree under `drivers/staging/media/meson/` (`linux-meson` `0002`, `0003`). The encoders
  failed to build: `0004`/`0005` guessed the mem2mem API changed at 6.18.50, but 6.18.57 still takes
  three arguments; the switch is now 6.19. `KUNIT_ALL_TESTS=m` turned the decoder's KUnit suite on,
  built into the module; off in the fragment.
- H.264 and VP9 decode bit-exact against software, both encoders produce streams software decodes.
  The first HEVC session after boot aborted on `dec_status 0`, as once on DKMS; five more bit-exact.
- `tvb-h96max-m20`, `linux-image-tvb-meson64` and Debian's `u-boot-menu` installed; the generated
  `extlinux.conf` boots 6.18.57 with `/usr/lib/tvb/board.dtb`, `ro`, no `cma=` (the tree's pool is
  768 MiB). The overlay retired to `/root/tvb-pkg/retired/`; two reboots, everything back, firmware
  now from `/usr/lib/firmware/updates/`.
- The image, `tvbian-2026-10-20-h96max-m20-trixie.img.xz`, 177 MiB, builds; not booted. It
  chain-loads our libretech-cc `v2024.01`, the release Armbian's U-Boot is built from, with the same
  boot targets.
- U-Boot moved to `v2026.10`, its newest release: nothing tested `v2024.01` on the box either. Same
  boot targets, 862312 bytes, inside the 4 MiB `u-boot.ext` slot.
- Migrated to the image's state, `docs/migrate.md` as written from this run. NetworkManager took
  `wlan0` from netplan's networkd behind a 5-minute fallback unit: same AP and address, boot 113 s →
  45 s. Armbian's eight packages purged, Debian's `base-files` back (`--force-confnew` for
  `/etc/issue`), DKMS, netplan, resolved, rsyslog and fake-hwclock gone; the five `armbian-*` units
  replaced by `systemd-zram-generator` and a volatile journal. The power LED's trigger reads `none`
  where `armbian-led-state` had restored `default-on`; it stays lit. Nothing on the box names
  Armbian or rk35xx. No backup of the stick was taken first.
- Our libretech-cc `v2026.10` on the FAT as `u-boot.ext`, Armbian's kept as `u-boot.ext.armbian`:
  booted, `/proc/device-tree/chosen/u-boot,version` `2026.10`, nothing failed. A git checkout had
  named it `2026.10-g<hash>`, then `2026.10+`; the build now drops `.git` before `make`.
- Reboot to SSH 41.7 s. The extlinux menu waited 5 s (`u-boot-menu`'s default), our U-Boot 2 s
  (`bootdelay`): now 1 s (`U_BOOT_TIMEOUT=10` in the board package) and 0 (`CONFIGS="BOOTDELAY=0"`
  in `uboot/libretech-cc.conf`); `console-setup` gone. Three reboots after: 34.3, 38.5, 36.1 s.
- The kernel reaches `/init` at 2.5 s and mounts the stick at 4.9 s. NetworkManager waits 3.6-3.9 s
  for its first scan before it starts the connection. DHCP loses about 4 s: traced, the INIT-REBOOT
  REQUEST and the first DISCOVER after association go unanswered, the DISCOVER at +4.1 s gets its
  OFFER in 5 ms. Broadcast replies seem not to arrive in the first seconds after association; ❓
  mt76's group key or RX filter. Before the kernel, about 15-18 s: shutdown, the factory U-Boot's
  `bootdelay=1` and boot logo (`preboot`), two `usb start`s.
- The encoders out of tree: vendor code over compat shims, with no road upstream short of a rewrite.
  `modules/meson-venc.conf` builds them from the sm1-codecs pin with `0004`, `0005`, `0016` and
  `0019` into `tvb-meson-venc-modules-6.18.57-tvb-meson64`; the decoder stays in-tree. After a
  reboot both load from `updates/tvb-meson-venc/`, and a 720p H.264 and HEVC encode each give a
  stream software decodes to 60 of 60 frames.
- `kernel/meson64-next.conf` on 7.2.11, kernel.org's stable: 32 of 33 patches as they are; the
  decoder import, which replaces the staging driver whole, regenerated against 7.2's under
  `patches/linux/tvbian/amlogic/7.2/`, and the 14 decoder patches apply on top. Booted once, back to
  6.18 by `U_BOOT_DEFAULT`: Wi-Fi −46 dBm, BT, HDMI, CEC, `GXLX2 (S905L3)`, H.264 and HEVC decode
  bit-exact, both encoders 60 of 60 frames, nothing failed. A stray
  `/usr/lib/modules/6.18.44-current-meson64` with the vendor MT7668 fallback's hand-built modules,
  58 MB, deleted.

## 2026-10-20 — `/etc/udev/hwdb.bin` masked the packaged keymap

- Wrong turn: the migration rebuilt the hardware database with a plain `systemd-hwdb update`, as
  `rk35xx-firstboot` did. That writes `/etc/udev/hwdb.bin`, which udev reads instead of
  `/usr/lib/udev/hwdb.bin`, so the copy udev's dpkg trigger rebuilds (`systemd-hwdb --usr update`)
  was never seen again and every later keymap change in a package would have gone unread.
- Removed on all four boxes. `systemd-hwdb query` returns the BLE remote's `KEYBOARD_KEY_*` from
  `/usr/lib` on the M20 and the 3518D. `docs/migrate.md` moves the overlay's `hwdb.bin` aside with
  the rest and rebuilds only with `--usr`.

## 2026-10-21 — the MT7668's firmware in its own package

The four blobs moved from `tvb-h96max-m20` to `tvb-firmware-mt7668`, the EEPROM with them: it is
MediaTek's reference blob, byte-identical in an unrelated S905L2 port (2026-09-18), not this unit's.
On this box the two packages went in by one `dpkg -i --force-overwrite`, which warned once per moved
path; `dpkg -S` then names the chip package for all four. After a reboot mt76 loaded both RAM codes,
`wlan0` connected, `hci0` came up, nothing failed.

## 2026-10-21 — the codec microcode in tvb-firmware-amlogic

Compared with trixie's `firmware-misc-nonfree` 20250410-2: `gxl_h264.bin` and `gxl_mpeg4_5.bin` are
byte-identical, so they now come from it; `g12a_hevc_mmu.bin`, `g12a_vp9.bin` and `gxl_mjpeg.bin`
differ, the factory's GXLX2 builds of names Debian builds for G12A and GXL; the other five and
WAVE420L's licence are not in Debian. `tvb-firmware-amlogic` ships those five directly and the three
GXLX2 builds in `updates/meson/gxlx2/`, which no request names; this board links them into
`/usr/lib/tvb/firmware`, so another Amlogic box keeps Debian's. With the loader's dynamic debug on:
`Loading firmware from /usr/lib/tvb/firmware/meson/vdec/g12a_hevc_mmu.bin`, the same for
`g12a_vp9.bin`, and `/lib/firmware/meson/vdec/gxl_h264.bin`. Through stock ffmpeg 7.1.5, H.264,
MPEG-4, HEVC and VP9 decode 60 of 60 frames of a 720p clip and H.264 encodes 60 to a raw stream;
MJPEG untested, stock ffmpeg has no `mjpeg_v4l2m2m`.

## 2026-10-21 — no Debian firmware package

`firmware-mediatek`, 46 MB installed, was here for `mt7668pr2h.bin` alone, and
`firmware-misc-nonfree`, 13 MB, for two meson files. Bluetooth now takes the stock
`mt7668_patch_e2_hdr.bin` under that name, a link in `tvb-firmware-mt7668`: the vendor driver's own
choice, a newer build than Debian's, and the file Bluetooth already ran on (2026-10-06). The two
meson files, byte-identical to linux-firmware's, ship in `tvb-firmware-amlogic` with Amlogic's
licence. With both Debian packages purged and a reboot: `hci0` up and powered, `wlan0` connected,
H.264 and MPEG-4 decode 60 of 60 frames, loaded from `updates/meson/vdec/`, nothing failed.

Could every Amlogic blob come from the factory `video_ucode.bin` instead? `data_size` sits at offset
200 of each 512-byte `EDOC` header. MPEG-4 already does: linux-firmware's `gxl_mpeg4_5.bin` is the
factory's `gxl_xvid.bin`, byte for byte. H.264 needed a repack. The factory's `gxl_h264.bin` is a
newer build, `v0.2.287de0d` of 2021-01-27, 28672 bytes; mainline's `codec_h264` wants 16 KiB of main
code and then exactly 20 KiB (`SIZE_EXT_FW`), and refuses less. As loaded, and padded to size, it
decoded nothing. In 4 KiB pages, linux-firmware's carries copies of main pages 2 and 3 in its
extended area, at 5 and 7, and the factory's dropped them: its 4 matches linux-firmware's 4 at 94%,
its 5 their 8 at 96%, its 6 their 6 at only 29%. Rebuilt as pages 0-3, then 4 2 6 3 5, it decodes 60
of 60 frames of a 720p clip and 120 of 120 of a 1080p High clip with B-frames, all bit-exact against
ffmpeg's software decode, the same as linux-firmware's; loaded from `updates/$(uname -r)/`, the
loader's debug confirming. It replaces linux-firmware's.

## 2026-10-22 — the first TVBian image: an old board package, and 1920x1200

Booted from USB, the image's banner was one line, and `dpkg -l` showed `tvb-h96max-m20` at `1`: a
release build of 2026-10-20 left in `build/out/debs/`, which `image/build.sh` picked by version over
the fresh `0~local`. It now takes the last built deb of each name.

HDMI came up at 1920x1200, not the panel's 2256x1504 (EDID: one detailed timing, 235.70 MHz). With
`drm.debug=0x1e` and a re-probe: `Rejected mode: "2256x1504" ... (BAD_HVALUE)`. 6.18's
`meson_venc_hdmi_supported_mode` caps a DMT mode at 1920 wide; the PLL solver had found the clock.
Armbian's meson64 carries Hardkernel's 2560 cap, which is why the overlay showed the native mode;
upstream lifted it to 3840x2160 in 6.19, `26ce0b87a815`, backported to meson64 as `0003`.

Rebuilt with both: `tvb-h96max-m20 0~local` in the image, the native 2256x1504 @ 60 on HDMI. At that
size fbcon picks the built-in Terminus 16x32 over 8x16, so the console reads larger than it did
under Armbian.

The console stayed noisy after boot: `kernel.printk = 4 4 1 7` is the kernel's and procps' own
default, so every error still reached it. At `1 4 1 7` it is quiet once `systemd-sysctl` runs.

The banner's WAN address needs `wget`, now listed in the image (`curl` is not in it), and the uptime
drops a zero hour. Without `whiptail`, `apt-get install` printed debconf's fallbacks through
`Term::ReadLine`; with it, nothing.

`tvb-install` from the USB stick to the eMMC: 754 MiB of rootfs, then sectors 1-253951 raw but
73760-74271. With the stick out it boots from the eMMC, root on the partition beside `boot0`, no
failed units. Sectors 73760-74271 hash the same on the eMMC as in `h96max-m20-stock.img.xz`, sha256
`402778df…6081a`. A first answer of `Y` had been refused without a word, and `mount` printed
systemd's daemon-reload hint twice; both fixed.

`mount`'s daemon-reload hint during `tvb-install` was the clock. The image had no
`/var/lib/systemd/timesync/clock`, and the M20 has no RTC, so its first boot started at systemd's
built-in epoch, `2026-04-13 19:38:05`, and loaded its units then; network time moved the clock to
October, past the image's `/etc/fstab`, and `mount` compares the two. Reproduced on the eMMC with
timesyncd stopped and its clock file removed: `System time advanced to built-in epoch`, units loaded
`2026-04-13`. With `/usr/lib/clock-epoch` touched: `advanced to timestamp on /usr/lib/clock-epoch`,
units loaded after `fstab`. The image now touches it last.

## 2026-10-23 — the tree on mainline's clock numbers

The factory tree was decompiled with mainline's headers, but it was built from the vendor 4.9
kernel's, and the two number GXL clocks differently: 69 of the 84 names both declare differ
(`CLKID_SD_EMMC_C` 46 vendor, 96 mainline). Khadas' `khadas-vims-4.9.y` `amlogic,gxl-clkc.h` decodes
every factory MMC clock to its `clock-names` (`CLKID_SD_EMMC_C`, `_P0_COMP`, `CLKID_FCLK_DIV2`);
mainline's reads `CLKID_BLKMV`, `CLKID_VPU_1_DIV`.

So `board.dtb` carried vendor numbers in nodes mainline binds: the four `i2c`, `uart_B`, `uart_C`
and `ethmac`, whose compatibles the patch had moved to mainline. All seven are `disabled`, so
nothing read the wrong clock. Now the factory tree is named from the vendor header and the patched
one compiled against mainline's, so those clocks take mainline's numbers.

19 vendor clock names have no mainline equivalent, all in nodes no mainline driver binds. Dropped:
`cvbsout`, `ge2d`, `mesonstream`, `vpu`, `dwc2_a`, the four vendor DAIs and `aml_sound_meson`.

Deployed to the box and rebooted: HDMI, `wlan0`, three MMC hosts, two sound cards, `hci0`, lima,
three video devices, 23 err/warn lines and no failed units, as before; the messages differ only in
probe order. `/usr/lib/tvb/board.dtb.good` holds the previous tree.

## 2026-10-23 — the passive trip at 85 °C

The 80 °C passive trip came with the SCPI graft, copied from mainline's `meson-gx.dtsi`; nothing
measured it against the factory, whose `power_allocator` zone starts at 75 °C and holds 85 °C. Our
kernel offers `step_wise`, `bang_bang`, `fair_share` and `user_space`, no `power_allocator`.

Ten minutes of `stress-ng --cpu 4` each, on the stick as it sits:

| Trip  | Start | Full 1.752 GHz | Then        | Mean after 60 s | Peak  |
| ----- | ----- | -------------- | ----------- | --------------- | ----- |
| 80 °C | 65 °C | ~2 min         | 1.0-1.4 GHz | 1250 MHz        | 82 °C |
| 85 °C | 62 °C | ~5½ min        | 1.4-1.5 GHz | 1572 MHz        | 86 °C |

The trip is now 85 °C; hot stays 90 °C and critical 110 °C. The idle reading was 50 °C cold, 62-65
°C straight after a run; the 67 °C idle recorded on 2026-10-12 matches the latter.

## 2026-10-31 — media parity: ffmpeg 9.0.2 on the box, the drain race

- ffmpeg 9.0.2 with `patches/ffmpeg/0001`–`0018`, built on the box in 85 min. H.264, HEVC, VP9 bit
  exact to 4K and DRM PRIME frames byte-identical to the raw path; HEVC Main10 out as 8-bit NV12, 53
  dB; MPEG-1/2 66–69 dB; MJPEG 64 dB, I420. Both encoders decode back: 1080p H.264 45.2 dB, HEVC
  45.1 dB.
- HEVC Main10 oopsed on a stream's end, the decoder then hung until a reboot: the end-of-stream
  drain runs in a worker, the LAST buffer woke ffmpeg, whose STREAMOFF drained again from
  `stop_streaming` while the worker still walked the frames; both completed buffer 16, then HEVC's
  frame list was freed under the other (`dead000000000108`). `meson-codecs/0020` runs one drain at a
  time; three full Main10 runs, the PRIME client and H.264 since, no warning.
- Not drain-related, the same on the box's own module: an Advanced Simple MPEG-4 720p AVI with
  B-frames gives 43 of 120 frames, `mpeg4_unpack_bframes` or not; a VC-1 1440x576 stream gives 1193
  of 1451 frames, each bit exact to some software frame, out of order.

## 2026-10-31 — media parity: MPEG-4, VC-1, compressed scan-out, seeking

- The decode matrix's PSNR compared `setpts=N` streams of different time bases: MPEG-4 and VC-1 read
  24 dB and "out of order" where every picture was right. Hardware pictures now match software ones
  by luma PSNR against their neighbours, raw NV12 on both sides.
- MPEG-4 43 of 120, VC-1 1193 of 1451: ffmpeg queues the whole clip into the 16 MiB VIFIFO and
  stops; the microcode decodes at the pace CAPTURE buffers return, and the drain gave it 1 s before
  LAST. `meson-codecs/0022` waits while the VIFIFO level falls. An Xvid ASP AVI: 348 to 591 of 591.
- Every end of stream waited the parser's 200 ms: the sequence lacked its search pattern, `0021`.
- ffmpeg segfaulted reading 544x352 and 720x540 DivX: a plane was width×height rounded to 64 KiB,
  the canvas 64-aligned lines down 64-aligned rows, so the decoder wrote past it. `0023`.
- MPEG-4 without B-frames came out with timestamps `15 15 17`, `41 41 43 43`: the microcode reports
  some offsets 22–213 bytes into the padding behind the previous packet. `0024`.
- Packed DivX and Xvid (P and B in one AVI packet, a 7-byte N-VOP after): `patches/ffmpeg/0027`
  unpacks, as `mpeg4_rkmpp` does.
- Open: `mpeg4_720.avi`, ffmpeg's own rate-controlled encode, stalls the microcode at picture 44,
  `MREG_BUFFERIN` unconsumed with 425 KB in the VIFIFO; B-pictures 31, 33, 39 and 41 come out at
  29–32 dB before it. Not the workspace (172 KB of 1 MiB used), not a P on a time-base wrap, not the
  VOL: every re-encode of the same pictures decodes whole.
- VC-1: 5 skipped pictures (1-byte P) in the clip, none decoded; the 2 B-pictures after the first
  two come out ahead of their I and are dropped; 2 stay in the microcode. 1442 of 1451, the rest
  bit-exact and in order.
- Compressed scan-out: references written compressed but contiguous, the basic layout, hung the SoC
  and the watchdog reset it. The scatter layout works: `0025`, CAPTURE `AMF8`/`AMFA` holding the MMU
  header. AddFB2 refused it until `bytesperline` 0: DRM checks `(height - 1) × pitch`.
- `-afbc 10` on Main10 first gave 0 frames: ffmpeg started on NV12M, the driver resumed, and the
  source change still queued made ffmpeg reinit a running decoder. ffmpeg now starts compressed.
- H.264 ½ through `codec_h264_g12a`, ❌: with `g12a_h264_multi` or `gxl_h264_multi` cut from the
  factory `video_ucode.bin`, the driver first spun on `SEARCH_HEAD` (a resume from inside its own
  configure, CAPTURE already streaming); past that the microcode sends `CONFIG_REQUEST` twice, takes
  `CONFIG_DONE` and raises nothing more. Reverted.
- Seeking as players do (`avcodec_flush_buffers`): H.264, MPEG-1/2, MPEG-4, MJPEG and VC-1 stalled,
  HEVC now and then before any seek. The restart's drain flagged LAST (`0026`); a stale source
  change made ffmpeg reinit a resumed decoder (`0027`); canvases went to the buffers queued, in
  queue order, while recycling counts vb2 indices (`0028`); MPEG-4 and VC-1 headers live only in
  `extradata` (`patches/ffmpeg/0029`).
- H.264 changing resolution inside one stream stopped at the first change when fed at a player's
  pace, 60 of 180, on the module before `0021` too: after its reinit the wrapper restarted the
  capture queue only on a new packet. `patches/ffmpeg/0030`: 180 of 180. Open: a change inside the
  final drain, ffmpeg's CLI on a short file, still gets 120 and trips `Assertion pkt failed`.
- GStreamer is not installed on the box: its pipelines are not re-run against `0027`.
- 6.18.60 with `0021`-`0028` in-tree: 4K VP9 through ffmpeg's CLI aborted on its first decode after
  four boots, `Unrecognized dec_status: 00000000`, every packet EIO, and twice the SoC hung minutes
  later, in the matrix and in a repeat. A module without `0027` passed its first run after a boot;
  so did the next six fresh boots with every build, the in-tree one included, and 8 rounds of 4K
  HEVC then VP9. Not attributed to a patch; open.
- The watchdog never fired: the non-MMU FBC hang, the 13:51 hang and the later one each ended in a
  manual power cycle. `meson_gxbb_wdt` is active, 80 s, systemd pets it, `bootstatus` 0.
- The hangs need 4K VP9 decoding while ~1.5 GB goes to eMMC: the decode alone, frames read and
  dropped, passed; a 1.5 GB `dd` alone passed; both together froze the SoC 5 s in, every time, with
  nothing in dmesg, 54 °C and 850 MB free. The last samples show the write's dirty page cache moving
  into CMA beside the decoder's 330 MiB. The `0020` module, none of `0021`-`0028`, hangs the same:
  not this work's. HEVC and H.264 at 4K with the same writes pass. The earlier matrix piped frames
  to `md5sum`, no page cache, and never met it.
- The first 4K VP9 decode after a boot aborts, `Unrecognized dec_status: 00000000`; the box stays up
  and later runs pass.
- One HEVC 1080p decode in the 6.18.60 matrix never got its end-of-stream LAST: ffmpeg waited in
  poll for good, ignored SIGTERM, and its session kept the core from every VDEC_1 and VP9 decode
  after it, 0 frames each, until `kill -9`. 30 repeats drained clean.
- `video.py` timed no HEVC rate: its clip, 3 pictures, 16 times back to back, stalled at 40 of 48,
  every time. The drain waited on 6 OUTPUT buffers that needed a free CAPTURE buffer; 13 of 16 held
  IDR pictures, POC 0 each, still marked referenced: references match by POC, so the pictures after
  the newest IDR kept every older one. `meson-codecs/0029` releases them at an IDR or BLA: 48 of 48,
  20 copies 60 of 60, 30 copies 90 of 90; 8-bit HEVC bit-exact, seek, resolution change and FBC as
  before. On the out-of-tree module; not yet in a built kernel.
- `tools/validate/video.py --engine meson`, sizes past 4096x2304 and H.264 10-bit `--skip`ped, on
  6.18.60 and 7.3.1: the same verdicts, `compare` nothing worse. H.264 and VP9 to 3840x2160, HEVC to
  4096x2304, MPEG-1/2/4 and MJPEG to 1920x1080, HEVC encode to 4096x2304, H.264 encode to 1920x1080;
  VP8 and H.263 refused. Its encode verdict read `software`: these encoders free their interrupt on
  close, and a `*_v4l2m2m` encoder now counts as hardware. 4K rates on 6.18.60 with `0029`: H.264
  30, HEVC 47, Main10 64, VP9 58, VP9 profile 2 75 (10-bit timed as 8-bit), HEVC encode 21.
- CMA, no debugfs or sysfs here, `CmaTotal` less `CmaFree` with the clip resident first: the decoder
  takes 291-331 MiB at 4K as NV12, 139 MiB Main10 compressed, 87 VP9 compressed; the pool peaked at
  370 of 768 MiB, no display attached.

## 2026-11-02 — RAM no longer capped at 2 GB

The factory tree's memory node carried `linux,usable-memory = <0x100000 0x7ff00000>` and no `reg`.
Mainline U-Boot writes `reg` and leaves that property, which the kernel prefers, so a bigger unit
would have run on 2 GB. `board.patch` drops it.

On the box, `tvb-h96max-m20` 3 built from this tree: after the reboot, 33 s, the node holds only
U-Boot's `reg` (`0x0`, `0x80000000`), the kernel counts `2097152K`, `MemTotal` 2004492 kB (2004488
before), CMA 768 MiB as before, `wlan0` connected, nothing failed. The previous tree is kept at
`/root/board.dtb.known-good`.

## 2026-11-03 — a hang that resets itself, `0005`

- A full read of `regmap/da800000.hdmi-tx/registers` took an oops at register `0x10000`, past the 64
  KiB the node maps, in `dw_hdmi_g12a_dwc_read()`: `cat` died with the regmap lock held and
  interrupts off, and the next reader spun on it. systemd kept pinging from another CPU, so the
  watchdog never fired: the hangs that needed a power cycle.
- `kernel/meson64.fragment`: soft and hard lockup detectors that panic, the hard one the buddy
  detector. The same read: `Watchdog detected hard LOCKUP on cpu 1`,
  `Kernel panic - not syncing: Hard LOCKUP`, the box back by itself about a minute later, the record
  in pstore.
- `patches/linux/tvbian/amlogic/0005` ends the map at `0x7fff`: eight full reads, 32768 registers
  each, no oops. A kexec of that build hung and the watchdog reset it; kexec with the installed
  initrd and the live tree boots since, 2026-11-04.

## 2026-11-03 — no OSD HDR stage, and `display.py`

- The S905L3 has no OSD EOTF/OETF stage: `VIU_OSD1_EOTF_CTL`, `OETF_CTL` and the EOTF matrix read 0
  and keep no write; the OSD's RGB to YCbCr matrix does. `MESON_OSD_HDR` dropped: an SDR interface
  over HDR video is the GPU's here.
- `display.py`, headless on the synthetic screen, the box setting its own mode: 13 passed. HDMI is 8
  bits only (`max bpc` 8 to 8); PQ and HLG InfoFrames sent, but with no `Colorspace` property the
  AVI carries no BT.2020 colorimetry (EC 0). 3601 paced commits in 60 s, none refused. Rating 4K60
  kept pace, underruns unmeasured: the driver reports none, and video at 4K60 is known to glitch.

## 2026-11-03 — `HZ` 300

- `kernel/meson64.fragment`: `PREEMPT`, already on, and `HZ` 300 from 250. `cyclictest` under
  `stress-ng --cpu 4 --io 2 --vm 1`, 60 s, every CPU: an ordinary thread's worst wakeup 13.3 ms at
  250, 9.95 ms at 300, the average 138 µs either way; a real-time thread's worst 610 µs against 698.

## 2026-11-04 — BT.2020 colorimetry, refusals, a stray VP9 interrupt, `0029` on 7.3.1

- No sink: meson drives a forced connector with the synthetic EDID and sends its InfoFrames, so
  `display.py` runs headless here.
- A tree built in a private work volume reproduced the installed 6.18.60 byte for byte: `Image`,
  `mt76.ko`, `meson-vdec.ko`. kexec with the installed initrd and the live tree booted three times
  today, Wi-Fi up each time.
- `linux/tvbian/amlogic/0006`, `0007`, kexec'd: the connector gains `Colorspace`; `display.py` 10
  passed, PQ and HLG with EC 6, SDR EC 0.
- Before `meson-codecs/0030`: H.264 4096x2160 gave no frame and 41 `vb2_core_reqbufs` warnings in
  one decode, at `videobuf2-core.c:957`, `WARN_ON(!plane_sizes[i])` on REQBUFS: the 8-bit macroblock
  width wraps to 0 at 4096. High 10 at 1080p decoded at 7.8 dB.
- With `0030`, module swapped on the installed kernel: H.264 and VP9 at 1920x1080 and 3840x2160
  bit-exact; H.264 4096x2160, High 10 1080p and VP9 4096x2160 refused with their sizes, no warning.
  FFmpeg's `h264_v4l2m2m` then waits in poll and ignores SIGTERM; `vp9_v4l2m2m` exits in 1.9 s.
- `video.py` decode, H.264, High 10, HEVC, Main10, VP9 and profile 2 from 1920x1080 to 4096x2304, 27
  cases on the module with `0030` and `0031`: no `vb2_core_reqbufs` warning, 12 refusals, every size
  inside a format's limit passing as before. A refusal reads `broken`: FFmpeg fails after opening,
  past `video.py`'s fallback pattern.
- A killed FFmpeg left holding the device keeps every later session from the decoder: 0 frames in
  0.1 s each, until it is killed.
- The first 4K VP9 decode after a boot, with `stress-ng --vm` holding CMA down to 134 MiB free:
  `Unrecognized dec_status: 00000000`, 1 of 3 frames, then 3 of 3 once the load stopped. With debug
  logging on it passed; stock passed 3 fresh boots more. With `0031`, the first patched boot caught
  it: `dec_status 00000000, debug tag 50ED7E00: no header, ignored`, 3 of 3 frames.
- 7.3.1 with `0029`, its modules and an initrd of its own, kexec'd: HEVC 3840x2160 and 4096x2304
  bit-exact, their rates timed, 49.5 and 44 fps; Main10 198 and 60.4 fps; Main10 4096x2304 0 frames,
  as on 6.18.60. The first HEVC decode after that boot gave 0 frames in 60 s, three repeats passed:
  open.
- A VPU underrun bit, looked for: at 4K60, `VIU_OSD1_FIFO_CTRL_STAT` bit 20 holds 0 idle and toggles
  under `stress-ng --stream 4`, then keeps toggling about 11,000 times a second after the load stops
  until the output goes off. Not sticky: `CLEAR_ERR`, bit 4, finds nothing to clear, and
  `fifo_sync_rst`, bit 3, does not stop it. Its meaning is unconfirmed without a screen or the
  register's documentation.

## 2026-11-04 — CMA from `BOARD_CMA`, 512 MiB

- In use, `CmaTotal` less `CmaFree` every 50 ms, on the tree's 768 MiB: a 4K60 synthetic screen with
  a 4K NV12 video plane and the interface over it, flipped at a player's pace, while the engine
  decoded 4K60 HEVC and VP9 at 8 bits, 4K HEVC Main10 and VP9 profile 2, twice each, frames copied
  out by `*_v4l2m2m`: 396.5 MiB; 4500 commits, 60.0/s, every decode whole.
- The tree's `linux,cma` node removed from `board.patch`; `cma=512M`: pool 512 MiB, idle 5.5 MiB,
  the same load 396.7 MiB, 4493 commits, none refused, no allocation failure; `display.py` 10
  passed.

## 2026-11-05 — HEVC: an interrupt with nothing parsed, `0032`

- Fuseamp, a 4K24 HEVC Main10 film with E-AC3: one open of five logged
  `Unrecognized dec_status: 00000000` and `Aborting decoding session!`; the player fell to software
  for about 15 s. `0031` ignores the same status-0 interrupt in VP9; HEVC still aborted on it.
- `0032`: HEVC ignores `dec_status` 0 and clears `DEBUG_REG1`; any other unknown status still
  aborts.
- Our FFmpeg 9.0.2 (`patches/ffmpeg/`, host-built into `/opt/ffmpeg-9`), `hevc_v4l2m2m`, 4K Main10:
  10 starts after filling the page cache, `CmaFree` about 300 MiB; 10 more beside 1.45 GiB of held
  anonymous memory, `CmaFree` 0-51 MiB. Every frame decoded, no abort, no OOM.
- Fuseamp, the film opened 10 times on the `0032` kernel: hardware throughout, 24 fps from the
  start.
- The status-0 interrupt fired in none of the 30 runs (dynamic debug on `codec_hevc.c`): no
  regression, the fix itself not exercised. 🟡

## 2026-11-09 — RAM bandwidth

- `stress-ng --stream`, 15 s, read / write MB/s: 954 / 636 on one core, 2087 / 1392 on four.

## 2026-11-12 — regression, both kernels; one tree for any RAM size

- U-Boot rewrites `memory@0`'s `reg` at boot (0x7fe5b000 live), so one tree serves any RAM size.
  `board-upstream.dts` on our S905L3 dtsi, proven: 389 lines; every Amlogic reference board, all
  GXL, gives 477 or more.
- `validate.sh` and `reboots.sh` 5 on 6.18.63 and 7.3.4, tree `4e810b69`: 43 lines each. BLE scan 15
  and 16; the card plays at both rates; HDMI not connected. A `simpledrm` card, U-Boot's
  framebuffer, stays registered beside meson's on both kernels (its `Unknown-1` reads connected): to
  look into; no MMC error, failed unit or IOMMU fault; every reboot back. No throughput: the box has
  no `iperf3`, which `validate.sh` now says. Wi-Fi associates in 17–18 s every boot.
- A first pass lost a reboot on 7.3.4: the box was up, but avahi lost a name race and took
  `h96max-m20-2.local`, so `.local` stopped resolving. The bare name reached it.

## 2026-11-29 — the S905L3 against a datasheet and its vendor kernel

- No S905L3 datasheet is public. The nearest, the S905X's rev 0.2 (GXL), is in `datasheets/`
  (gitignored), from `https://www.scs.stanford.edu/~zyedidia/docs/amlogic/s905x.pdf`.
- The vendor's own capability table is CoreELEC's `media_modules-aml`,
  `drivers/common/chips/decoder_cpu_ver_info.c`: GXLX2 is `0x2a`, decoders at 667 MHz, 4K on both
  cores, `FMT_VDEC_ALL | FMT_HEVC_VP9_AVS2` (MPEG-1/2, MPEG-4, H.264, MJPEG, VC-1, MVC, AVS; HEVC to
  level 5.1, VP9, AVS2) and H.264 MMU. GXL's entry is the same but for AVS2. No VP8 on either.
  CoreELEC's `linux-amlogic` carries Amlogic's kernel (`amlogic-4.9-20`, the stock 4.9.113's
  generation, and 5.15).
- The stock kernel (`stock/h96max-m20/`): decoders `amvdec_avs`, `_avs2`, `_h264`, `_h264mvc`,
  `_h265`, `_mavs`, `_mh264`, `_mjpeg`, `_mmjpeg`, `_mmpeg12`, `_mmpeg4`, `_mpeg12`, `_mpeg4`,
  `_real`, `_vc1`, `_vp9`; GE2D, the deinterlacer, `vdin`, `cvbs_out`, S/PDIF, HDCP's init and the
  demux probe. No crypto driver; `hdr10_tmo_alg` fails to load on a symbol version; deep suspend
  fails, "gxbb_pm: get system suspend level fail!".
- `probe.py` on 7.3.5: AES ECB/CBC on `gxl-crypto`, the RNG, watchdog, one I2C bus, SAR ADC, two PWM
  chips and `efuse0`; the three codec nodes with H.264, HEVC, VP9, MPEG-1/2, MPEG-4, VC-1 and JPEG;
  no MVC, VP8 or AV1. 4096x2160@60 refused on HDMI, no colour-format property; `max bpc`,
  `HDR_OUTPUT_METADATA` and `Colorspace` present. The HDMI card offers 2 to 8 channels to 192 kHz.
  `mem_sleep` `s2idle` only. Its PLL and DMA lines look for Rockchip's names.
- A `simpledrm` card for U-Boot's 720x576 composite framebuffer is still registered beside
  `meson-drm` after 4 days up, its `Unknown-1` connector read connected.
- The gaps went to `docs/todo/amlogic.md`.

## 2026-12-04 — a decoding session the driver ends, and FFmpeg 7.1

- `video.py` scored H.264 High 10 and 4:2:2 scaling at 4K "full" under an FFmpeg 7.1 build: the
  scale case read the output stream's size, which FFmpeg prints with no frame decoded. The kernel
  refuses both ("H.264 3840x2160 at 10 bits: past the decoder's 3840x2160 at 8", then "Aborting
  decoding session!"); a failed run now scores broken.
- `ffmpeg9` on the same streams never returned, past SIGTERM: its mem2mem decoder polled a capture
  queue that would get no picture. `amvdec_abort` errors both queues; FFmpeg took the capture
  queue's EIO for a lack of memory and asked for its buffers again, which clears the error, or the
  abort came before that request. Which order a run takes is a race: 6 of 10 one way. 7.1 only
  escaped through its error-rate check.
- `patches/ffmpeg9/0070`: an EIO from queueing a packet or a capture buffer ends the session; each
  packet after it is an error, the input's end ends the stream. 10 of 10 runs end in 1 to 2 s, both
  orders, on 9 and 7.1. The video suite after it: no case worse; the 4:2:2 scaling cases read broken
  on every run, where they flipped between full and broken before.

- The `ffmpeg` shadow (`patches/ffmpeg/`) installed over Debian's, `libavcodec-extra61` in place of
  `libavcodec61`: `video.py --engine meson --ffmpeg ffmpeg` against `ffmpeg9` with `0070`, 174
  cases, nothing worse, every verdict the same. VP9 8192² went unrecorded in the run and was
  `memory` in `ffmpeg9`'s (1152 MB needed, 1649 free); alone, `broken` through both. The box reset
  three times during the run (boots at 01:04, 01:07 and 01:12 UTC), the `video` step's known resets.

## 2026-12-05 — the `gst-plugins-good` shadow, dropped

- `packages/media/gst-plugins-good`, held: Debian's 1.26.2 with `0001`, in place of the on-box
  rebuild and the parked extra. It builds; `0001` applies without fuzz.
- On 7.3.7, the conformance clip `SA20021` (VC-1 Advanced, 704x480, 60 pictures) remuxed to
  Matroska: Debian's plugin fails at preroll; the shadow's negotiates `video/x-wmv` and an `NM12`
  CAPTURE and decodes no frame, to `fakesink` or through `videoconvert`, mmap or DMABUF, no kernel
  line. `vc1_v4l2m2m` decodes the same file, 32 frames. Debian's plugin reinstalled.
- Dropped, patch and recipe: nothing plays VC-1 through GStreamer, the route decodes nothing with
  the patch, and FFmpeg reaches the decoder. GStreamer 1.26.2's VA plugin has no VC-1 decoder
  (`vah264dec`, `vah265dec`, `vah266dec`, `vaav1dec`, `vavp8dec`, `vavp9dec`, `vampeg2dec`,
  `vajpegdec`).

## 2026-12-05 — HDMI audio, every combination

- `display.py`'s `hdmi audio` skipped the M20: it found an HDMI card by its name, and the M20's one
  card is `H96MAXM20`; it now also takes the card with a sink's ELD. It played 32-bit containers
  only, which the AIU does not offer; it now plays every rate from 32 to 192 kHz at 2, 6 and 8
  channels in 16-, 24- and 32-bit containers, a combination not offered listed.
- 6.18.66 by kexec, a synthetic 7.1 screen: 2 and 8 channels at every rate, 16 and 24 bits, in real
  time, lanes, channel count and layout set; 6 channels not offered (the I2S encoder takes 2 or 8),
  32-bit not offered, IEC958 subframes not offered.

## 2026-12-05 — a stuck decoder powered off under its DRAM requests hung the box

- `video.py --suite corrupt` on 7.3.7, damaged H.264 (`noise` on the first packet): the box went
  silent, no netconsole line, no pstore record, and the watchdog reset it; the run's `video.py` on
  the box came back full of zeros. The pattern, twice: a decode left stuck, FFmpeg's decoder thread
  in `ppoll` on the device forever, then that session killed. Killing a stuck one hung the box at
  once; killing running ones, 20 rounds, did not.
- Vendor `media_modules-aml` closes the decoder's port at the DMC (`dec_dmc_port_ctrl()`) and waits
  for it idle before a power-off. Our driver did not, except MPEG-1/2's core reset.
- `meson-codecs/0043`: the DMC port closed and waited on before a VDEC1 or HEVC power-off, opened at
  power-on, per SoC from platform data. Its first build used the vendor's bit 21, the vendor's
  choice for a chip numbered past G12A: the next decode after a kill still hung, and
  `DMC port 0x200000 did not go idle` followed every power-off. Read on the box: `REQ_CTRL`
  `0000ffff`, `CHAN_STS` `000affff`, bit 21 absent: the GXLX2's DMC is GX's, VDEC1 bit 13, HEVC
  bit 4. MPEG-1/2's gating used bit 21 too, a no-op.
- With bits 13 and 4, `meson-vdec` loaded by hand on 7.3.7: 75 damaged decodes, six stuck and
  killed, the box up throughout, no idle warning.
- Left: the stuck decode itself, and FFmpeg's SIGABRT on damaged H.264 (9 of 25 in one case).
- The corrupt suite with `0043` loaded: no hang through every H.264 case, its stuck decodes killed;
  then one silent hang, the watchdog's reset, at `hevc10:dense`, about 2 h into the run. Not
  reproduced since: 100 dense-damaged 10-bit HEVC decodes alone, with and without the driver's debug
  prints, and 75 more after 12 stuck H.264 sessions killed; the HEVC stalls among them end in the
  driver's own "made no LCU/input progress for 500 ms; aborting session".

## 2026-12-05 — a damaged H.264 decode stuck at its drain

- Seeds 1 and 7 of the header damage stuck every time: FFmpeg sent `V4L2_DEC_CMD_STOP` and waited in
  `ppoll` until killed. A debug print at the stop: no source buffer left, 3 in the parser, no job
  running, no source change pending. The GXL's single-instance `codec_h264` queues its end code and
  waits for the decoder to reach it; the decoder stalled on the damage never did, and with no
  `.drain` nothing returned a LAST buffer.
- `meson-codecs/0044`: `codec_h264`'s drain is `amvdec_drain_empty_last`, as MPEG-4, MJPEG and
  VC-1's: an empty LAST once the end code's wait is over, unless the decode already ended the
  stream. Loaded by hand on 7.3.7: 50 decodes of the 25 damaged clips, none stuck; seed 24 still
  aborts FFmpeg, the drain's EAGAIN `0072` answers.

## 2026-12-05 — a stopped decoder powered off with its pipelines busy

- `video.py --suite corrupt` on 7.3.7, FFmpeg 7.1.6 with `0072`, `meson-vdec` with `0043` and
  `0044`: 81 cases, 76 pass, 4 refused (VP8: the clean clip does not decode either), no hang, abort,
  timeout or oops.
- The same on 6.18.66: at `h264i:dense` five stops in a row logged
  `VDEC1 deblock pipeline did not become idle` and
  `VDEC1 motion-compensation pipeline did not become idle`, then the box hung hard: the watchdog's
  reset, no pstore record, the DMC port closed each time.
- The vendor's `amvdec_pg_enable(false)` waits 100 ms for each pipeline and resets the one still
  busy: `MDEC_PIC_DC_CTRL` bit 0 pulsed, `DBLK_CTRL` 3 then 0, `MC_CTRL1` 0x9 set and cleared. Ours
  waited 10 ms and powered off. `0045` does as the vendor.
- `0045` on 6.18.66, `meson-vdec` with `0043`, `0044` and `0045`: `video.py --suite corrupt`, 81
  cases, 72 pass, 4 refused (VP8), no hang, abort, timeout or oops; 21 pipeline resets, each decode
  after one sound. The `h264i:dense` case that hung the box passes.
- Four cases failed on the clean clip before or after the damage, not on it: HEVC three times,
  MPEG-4 once. Not reproduced since: on a fresh boot clean HEVC passed 11 of 11 with either module;
  after the four HEVC damage cases 5 of 5; after the H.264 damage cases, 611 pipeline resets, 5
  of 5.
- A module swap does not reopen the DMC ports: 6.18.66's own module after ours failed every HEVC
  firmware load, `Firmware load fail (DMA hang?)`, until a reboot. A comparison runs from a reboot.
- `tvb-va-driver` on 6.18.66: with `0043`–`0045` after 611 pipeline resets, `mpeg4-packets` came out
  at 22.7 dB and `vc1-ap` with no picture; with `0043` and `0044` alone both pass, as with 6.18's
  own module. Not reproduced since with `0045`: `mpeg4-packets` through VA 68.6 dB, before and after
  27 fresh pipeline resets, and `vc1-ap` 6 of 60 out as before; no reset on a clean decode.

## 2026-12-06 — `0045` on 7.3.7; a damaged VP9 header stalls its drain

- `video.py --suite corrupt` on 7.3.7, `meson-vdec` with `0043`–`0045`, FFmpeg 7.1.6 with `0072`: at
  `h264i422:sparse`, about 15 min in, the box hung hard: no pstore record, the journal in RAM. That
  case again alone, the kernel log streamed to the host: all four pass, 250 pipeline resets. The
  rest of the suite: every case passes but VP8, refused as before, and `vp9:header`; 866 pipeline
  resets, no box hang.
- `vp9:header`, 25 damaged decodes a run: 1, 1 and 2 never end, killed at the suite's limit (exit
  124), with `0045`; 2 and 3 with `0043` and `0044` alone, from a reboot. No kernel line. Not
  `0045`'s: the VP9 decoder's drain, as H.264's before `0044`.

## 2026-12-06 — a damaged VP9 header under 256 wide deadlocked the drain

- `vp9:header`'s second damaged clip declares 224x1080. With FFmpeg's `timeout 20` its decode ran 50
  min; SIGTERM did not end it, its threads in futex waits and one in `poll` on the decoder.
- ftrace and the driver's debug lines: one interrupt, `Res. changed (224x1080)`, the source change
  queued, then STOP and a second decoder command, START; `vdec_m2m_job_ready` refused the queued
  input every time after.
- `TRY_FMT` raises a CAPTURE format to at least 256x144: FFmpeg's queue was 256x1080. The source
  change compared 224 with 256 and waited for the queue to be set up again; FFmpeg compared
  `G_FMT`'s 224 with its own 224, saw no change, and sent START, which resumes only a fitting queue.
- `0046`: both sizes raised to the smallest format before the comparison. Modules built against
  7.3.7's headers from one tree, each from a reboot: without it, 4 of that clip's 12 decodes hung;
  with it, 0 of 12. The suite's VP9 damage cases, twice: all pass, `vp9:header` included.
- 6.18.67 by `--kernel`, built with and without `0046`, each from a reboot: 3 of 12 hung without it,
  0 of 12 with it.
- 7.3.7's decode suite, every codec, each module from a reboot: 77 of 79 verdicts alike; H.264 4K
  flaky 3 of 3 without `0046`, 1 of 3 with it. No box reset in either run.

## 2026-12-06 — 6.18's HD modes: the console's buffer, not the kernel

- `display.py --sinks sdr` on 6.18.66 by kexec: the rating refused every mode from 720p50 up, errno
  22; 576p50 and 480p60 kept.
- One 720p60 commit alone, DRM's debug on: `Plane must cover entire CRTC`, dst 720x576 against a
  1280x720 CRTC. The primary plane held fbcon's 1024x768 buffer; meson's primary plane takes no
  position, on 6.18 and 7.3 alike, and the rating's commit set the mode alone.
- 7.3.7, the same commit alone: errno 22 too. Its full run passed only because the checks before the
  rating, which 6.18 skips for want of writeback at the boot's mode, had replaced that buffer.
- `display.py`'s rating takes every plane off the CRTC before each mode, as a player's commit would
  bring its own: 720p60 alone on 7.3.7 then takes, and 6.18.66 keeps pace at every mode it offers,
  4K60 to 480p60, 0 refused, 0 late.
- The overlay's NV12 refusal after a fresh boot, tried as the same cause: 7.3.7 from a reboot, the
  synthetic screen hot-plugged at 37 s, then NV12 at 3840x2160 on the overlay alone, the primary
  plane untouched: the primary holds no buffer (`fb=0`) and the commit takes. Not this cause; not
  reproduced this way.

## 2026-12-06 — glmark2 on 6.18: a stale screen, then kexec's slow GPU

- `box.py --suite gpu` on 6.18.66: `glmark2.score failed`. glmark2 by hand scored 290. Under
  `box.py`'s `screen()`, 6 runs: 3 failed, alternately, `Failed to find a suitable connector`.
- The sysfs status still read `connected` after the synthetic screen left, while a probe found
  nothing: `screen()` took that for a real screen and skipped the synthetic one. It now asks for an
  EDID as well; the same 6 runs: 6 pass.
- The suite then gave 103 on 6.18.66 by kexec against 294 on 7.3.7 booted. The GPU clock is not it:
  devfreq at 744 MHz under load, and `HHI_MALI_CLK_CNTL` and the GP0 PLL read alike on both. The
  scheduler's tracepoints over 3 s: GP jobs 0.7 ms on both; PP jobs 4.9 ms against 1.17 ms.
- 7.3.7 by kexec: PP jobs 4.88 ms, as slow. 6.18.66 through U-Boot (`boot_once.py`): PP jobs 1.17
  ms, glmark2 319. After a kexec the Mali's fragment jobs run four times slower, either kernel.

## 2026-12-06 — 4K decode on 7.3 and 6.18, cold and by kexec

- `ffmpeg9`'s `v4l2m2m`, the suite's 4K clips looped to 180 frames, two runs each: 7.3.7 through
  U-Boot VP9 61–62 fps, HEVC 51–52; 7.3.7 by kexec 59–60 and 52; 6.18.66 by kexec 58–60 and 54–56.
  Kexec does not slow the decoder, as it does the GPU.
- The todo's 7.3 VP9 4K at 15.6 fps against 6.18's 46 is gone; HEVC 4K on 7.3 is about 6% behind.

## 2026-12-06 — H.264 switching size mid-stream: stale buffer returns

- The VA suite's switch clip built alike, 640x360, 1280x720 and 640x360, 30 frames each with
  B-frames, through `ffmpeg9`'s `h264_v4l2m2m`, frame checksums against software. 7.3.7 with
  `0043`–`0046`: 3 to 6 runs of 10 hang; the rest give 85–87 of 90 right, every bad frame in the
  1280x720 part, with `Buffer N done but it doesn't exist in m2m_ctx` and `Unexpected H264 ISR: 3`.
- Command 3 is the microcode's stream switch: the vendor's `vh264.c` holds the buffer returns and
  clears `AV_SCRATCH_7` and `8` before it acks. Done so here: no hang, but 82–87 of 90 still.
- Buffers the client queues back wait on `bufs_recycle` for the firmware; a CAPTURE stop freed them
  and left the list, so the new size's firmware got the old queue's indexes. `0047` empties the list
  at a CAPTURE stop. Alone, without the switch handling: 7.3.7 30 runs of 30 at 90 of 90, no kernel
  line; HEVC's and VP9's switch clips 5 of 5 each. The switch handling went: not needed.
- 6.18.67 by `--kernel`, built with and without `0047`: without it 10 runs of 10 lose 1 to 6 frames,
  all in the 1280x720 part; with it 10 of 10 at 90 of 90.

## 2026-12-06 — HDMI audio on 7.3: passthrough tried, a stall found

- `display.py`'s `hdmi audio` on 7.3.7: 20 of 28 LPCM plays pass, 8 stop part-way with
  `write error: Input/output error`, S16 and S24, 2 and 8 channels; 6.18.66 passes 28 of 28. One
  case right after a boot stalled on its first play three times; later runs, 6 and then 6 more,
  never. With the sound core's debug on it does not stall.
- `rmmod snd_soc_meson_gx_sound_card` oopsed: NULL dereference in `meson_card_clean_references`.
  Modules swapped instead from a boot that loads none of the three, by a modprobe blacklist.
- IEC 958 passthrough over I2S, `linux/libreelec/allwinner/0500` with an AIU part after `0502`,
  built as modules: NLPCM at 44.1 to 192 kHz plays, set right; 32 kHz stalls in 2 of 3 rounds and
  HBR in 3 of 3, at 0.55 s. Not staged.

## 2026-12-06 — the 7.3 stall is a change of channel count; passthrough plays

- Alternating 2 and 8 channels, S16 at 48 kHz, on 7.3.7: 7 plays of 8 stop with the write error; the
  same channel count every time, none. 7.3's encoder writes the channel mode when its formatter
  starts, after the FIFO, the front end, has started. `linux/tvbian/amlogic/7.3/0011` starts the
  FIFO last: 10 of 10, and the HDMI audio grid 28 of 28.
- With it, 32 kHz and HBR passthrough pass: their failures were this stall, `display.py` playing
  each case once, right after another channel count.
- `linux/tvbian/allwinner/0037` and `0500` and `linux/tvbian/amlogic/0012` on 6.18, `0500`,
  `7.3/0011` and `7.3/0012` on 7.3, kernels built with them, by `--kernel`: 6.18.67 and 7.3.8 each
  pass 34 of 34, LPCM, NLPCM at 32 to 192 kHz, HBR at 8 channels and 192 kHz, in real time.

## 2026-12-06 — the sound card unloads

- `rmmod snd_soc_meson_gx_sound_card` oopsed on 7.3.7 and on 6.18.66, the module left loaded, at
  `meson_card_clean_references+0x54`: a load of `link->cpus` from a pointer of about 3.
  `snd_soc_register_card()` had made the card the device's drvdata, which `meson_card_remove()` read
  as its `meson_card`. `linux/tvbian/amlogic/0013` takes the card from the drvdata.
- With it, load, play, unload, three rounds: 7.3.7 with the module built against its headers, and
  6.18.67 built with it, by `--kernel`: 3 of 3 each, no kernel line.
- A kexec into 6.18.66 with the card and `card-utils` modules blacklisted in `modprobe.d` reset the
  box twice, no pstore record; without the file it boots.
- The same kexec from three clean boots, the blacklist in place: 6.18.66 came up each time. The
  blacklist is not the cause of the two resets; what is, is open.

## 2026-12-06 — a drain's START, and the second LAST

- `tools/validate/v4l2_drain.py`, a new `drain` suite in `video.py`: 15 rounds of 10 1080p frames
  from the stream's start, STOP, pictures to the LAST, START.
- Plain decodes, 15 runs of MJPEG and MPEG-4 on 7.3.7, logged no buffer completed twice: the item
  needs a drain and a restart.
- Without the fix, 7.3.7 and 6.18.66 with `0047`: both codecs hang at the second round's LAST. The
  m2m core logs "Device has stopped" on every frame after the START.
- Debug prints: the client's START lands while the drain's work item still runs. START clears the
  stopped state; the drain's `amvdec_drain_empty_last` then sees it clear, sends a second empty LAST
  and stops the queue again. A flag deferring the stop missed that second LAST.
- `0048`: a lock held from the drain's start until the queue is stopped, taken by START. MJPEG on
  7.3.7 and 6.18.66: 150 frames in, 150 pictures out, 15 LAST, no kernel line.
- MPEG-4 with `0048` gets its 15 LAST but 10 pictures, all from the first round, headers resent or
  not: the end-of-sequence code the drain queues leaves the firmware stopped. On the todo.
- The decode suite with and without `0048`, the installed 7.3.7 and 6.18.66: the same verdicts case
  for case, H.264 and HEVC 1080p rates within run-to-run noise.
- A segfault in the first suite run was the script's: a CAPTURE buffer's plane array freed before
  its `QBUF`.

## 2026-12-07 — a START after a drain restarts the decoder

- The `drain` suite takes every codec `meson-vdec` decodes with a stream at hand: MJPEG, MPEG-2,
  MPEG-4, H.264, HEVC and VP9, H.264 and HEVC cut at their access unit delimiters, VP9 from IVF.
- A format without the size event (MPEG-2, MPEG-4, MJPEG) gets its CAPTURE queue from the OUTPUT
  format. Started before the first frame, MJPEG found its size and decoded nothing; started after
  it, as FFmpeg does, it decodes. That first order is on the todo.
- With `0048` alone, 7.3.7 and 6.18.66: MPEG-4 and H.264 gave the first round's 10 pictures of 150,
  every later round's frames taken and none decoded; MPEG-2 never gave its second LAST. MJPEG, HEVC
  and VP9 passed. The drain's end-of-sequence code stops the firmware for good.
- `0049`: a START after a drain stops and starts the decoder, as STREAMOFF and STREAMON of OUTPUT
  do, the CAPTURE queue kept. HEVC switches contexts and passed without it, so it is left out. All
  six codecs, both kernels: 150 frames in, 150 pictures out, 15 LAST, no kernel line.
- The decode suite with `0049` against `0048`, 7.3.7 and 6.18.66: the same verdicts case for case,
  but MJPEG 48x48 on 6.18. It came out flaky, no picture in 60 s, and is so with `0048` too: one of
  five with `0049`, three of five with `0048`.

## 2026-12-07 — CAPTURE set up before the first frame

- The `drain` suite runs each codec twice, CAPTURE set up before the first frame and after it.
- Before, on 7.3.7 with `0049`: MJPEG and MPEG-4 gave 140 of 150 pictures, the first round lost; the
  four codecs that find their size in the stream passed.
- Traced: MJPEG reports its size from its own start. With CAPTURE already streaming, that resumed
  the queue there, and the resume rebooted the firmware inside `vdec_1_resume` while it was still
  loading it. MPEG-4 and VC-1 report from the same place.
- `0050`: the session marks the power-on as starting; a size found then is taken once it is done, by
  the resume STREAMON uses. All twelve cases pass on 7.3.7: 150 of 150, no kernel line.
- Its first version held the size event back whenever the decoder was starting, not only when it
  deferred the resume: MJPEG 48x48 failed 6 of 10 decodes against 2 of 10 without `0050`. Held back
  only when deferred, it fails 2 of 10, the flake on the todo.
- 6.18.66: with `0049`, MJPEG and MPEG-4 gave 140 of 150 with CAPTURE first; with `0050`, 150.
- The 6.18 suite run with `0050` stopped at MPEG-2's drain, the box reset, no pstore record. The
  same case ten times on its own, both orders, `0050` loaded: 150 of 150 each, no reset.

## 2026-12-07 — pictures in lockstep

- `video.py`'s `lockstep` suite: each frame sent, its own picture awaited before the next, on
  streams with no B pictures and no hidden VP9 frames. 6.18.66 with `0050`: every codec but HEVC
  late on all 10 frames.
- MJPEG: the first frame waited for the next QBUF, since a START that resumes after a source change
  scheduled nothing (`0051`); then each picture came out only when the next packet reached the
  parser, VDEC1's fetch reading ahead into data not yet there; 4 KiB of zeros behind each packet, as
  the HEVC core gets, ends that (`0053`). Picture on time, the drain at the end of a stream then
  never ended: a STOP with nothing pending took a path that sends no LAST (`0052`).
- VP9: the driver held each frame's decode until the next frame was in the VIFIFO, and the ucode
  raises no interrupt at a picture's end, only at the next header. Its status register leaves
  `DECODE_SLICE` for `0xff` about 3 ms after the slice decode starts at 1080p: `0054` polls it and
  hands the picture out then; a drain keeps its own end, since the poll handing out its last picture
  beside it sent a second LAST.
- The vendor's single-instance low-latency mode (`DECODE_MODE_SINGLE_LOW_LATENCY`, `0xa` at each
  picture's end) raises no interrupt at all with `g12a_vp9.bin`, the stock ucode.
- MPEG-1/2, MPEG-4 and H.264 stay one picture late: an end marker after each packet (user data, an
  AUD) changes nothing, nor does a `low_delay` MPEG-2 stream. The legacy ucode holds it.
- 6.18.66 with `0051` to `0054`: lockstep passes MJPEG, HEVC and VP9; the 12 drain cases pass; the
  decode suite the same verdicts case for case as before, 31 broken, VP9 4K at 73.6 fps.
- VP9 without the deferral under memory load (`stress-ng --vm 2`, 40% of RAM): 1080p and 4K, 8 and
  10 bits, 10 runs, 40 of 40 exact. The skipped frame the deferral guarded against shows with
  neither build.
- 7.3.7 with `0051` to `0054`: lockstep as on 6.18, the 12 drain cases pass, the decode suite the
  same verdicts case for case.

## 2026-12-07 — U-Boot's framebuffer, NV12 after boot

- A boot through U-Boot registers `simpledrm` on `/chosen/framebuffer@7fe5b000`, which our chained
  U-Boot adds, at 9.3 s; `meson-drm`, built in, removed conflicting framebuffers at 3 s. The card's
  `Unknown-1` reads connected.
- A kexec into stock 7.3.8 with the live tree, the node in it: no `simpledrm` card. With
  `CONFIG_DRM_SIMPLEDRM=y`, the same kexec did not come up and the watchdog reset the box to 7.3.7.
- `display.py` the moment SSH answered after a reboot, 7.3.7: pacing 3599 NV12 commits, 0 refused.
  The refused stretch after the first mode set did not show.

## 2026-12-07 — `0040` on a built kernel

- 7.3.7, built on 30 November with `0040` (17 November), its own module: VP9 and VP9 Profile 2 pass
  1920x1080 to 3840x2160; MPEG-4 1920x1080 passes. The module built outside the tree on 7.3.5 failed
  MPEG-4.
- VC-1 conformance on it: `ilaced_twomv` passes, SA00040, SA00050, SA10091, SA10143 and SA20021
  broken, as in the 3 December regression; no run before `0040` to compare.

## 2026-12-07 — VC-1 skipped pictures shown again (`meson-codecs/0055`)

- A skipped picture's packet is 5 bytes, `00 00 01 0D` and PTYPE 1111; the ucode gives no picture
  for it. Frames by hand, `vc1_v4l2m2m` against software, 7.3.7, before: SA00040 7 of 15, SA00050 15
  of 30, SA10091 14 of 30, SA20021 32 of 60.
- First cut, the copy into a spare buffer in the ISR, a picture handed out at once: 6 spares gave
  SA00040 11 of 15, 8 gave 13 of 15. The client returns the spares no faster than the pictures, so a
  repeat had none free. Pictures now wait for their repeats' spares.
- Second cut, that wait under a mutex in the ISR: `BUG: scheduling while atomic` from
  `amvdec_dst_buf_done_offset`, and the watchdog reset the box. The copy and the hand-out moved to a
  work item, the lists under a spinlock.
- With it, 7.3.7 and 6.18.66: SA00040 15 of 15, SA00050 30 of 30, SA10091 30 of 30, SA20021 60 of
  60; SA10091, SA20021 and `ilaced_twomv` pass `video.py --suite conformance`. The repeats fall
  where software's do: SA00040's frame checksums repeat on the same frames.
- SA00040 and SA00050 still differ from software: SA00040's first picture from row 120 of 144 down,
  every 8x8 block there, the same bytes without the patch. SA10143 29 of 30, as without it.
- 6.18.66, `--suite decode` at 1920x1080, without and with: the same verdict for each of 20 codecs.
- Once, SA00040 gave no picture in the first `video.py` run after the kexec to 6.18.66; not in 13
  decodes after it, by hand, after a module reload, or in two suite runs.
- Lockstep MPEG-2, MPEG-4 and H.264 at 1080 read broken on 7.3.7 with the module built from `0054`,
  with and without `0055`.

## 2026-12-08 — FFmpeg's capture format chosen per stream (`ffmpeg/0074`, `0075`)

- First cut of `0074` refused every decoder here: its check compared fourccs, and `meson-vdec`
  answers NV12 as `NV12M`. Fixed to compare the pixel format either maps to.
- "Firmware load fail (DMA hang?)" from 01:41 UTC, 55 times, every codec refused, the stock 7.3.7
  module reloaded after the VC-1 tests hours before; a reboot cleared it. Not `0074`: the drain
  suite, which drives the device without FFmpeg, met it first.
- After the reboot, 7.3.7, `video.py --suite decode` at 1080, 7.1.6 without and with `0074` and
  `0075`: the same verdict in all 30 cases.

## 2026-12-08 — `0055` under drain and lockstep; a module reload's first decode

- The module built through `0055`, swapped in for 7.3.7's: the drain suite's first case, MJPEG, hung
  the box, and the watchdog reset it, with no pstore record. The `0054` module swapped in after: the
  12 drain cases pass. `0055` swapped in again: the 12 pass, then 12 and 12 in two more runs, HEVC
  with CAPTURE first broken once in the first.
- Lockstep with `0055`: MPEG-2, MPEG-4 and H.264 a picture late, as with `0054`, the legacy ucode's
  hold; MJPEG, HEVC and VP9 pass.
- Today's three module swaps: two wedged the decoder on its first use, the morning's as 55 firmware
  load failures, this one as a hang; the `0054` swap between them did not.

## 2026-12-08 — NV12 on the overlay from the boot's first mode set

- 7.3.7, two fresh boots, `display.py`'s synthetic SDR screen hot-plugged as soon as SSH answered,
  the mode set, then a 1080p NV12 dumb buffer committed to the overlay every 0.5 s for 60 s: taken
  from the first commit, 0.0 s, every commit after. The refusal seen on 19 November does not come
  back; its todo item is gone.

## 2026-12-08 — meson64 without KUnit

- `kernel/meson64.fragment`: `# CONFIG_KUNIT is not set`, which takes its suites with it (the
  decoder's own among them). 7.3.8 meson64-next rebuilt: 4254 modules, 164 fewer, none of KUnit;
  `test_lockup` and the other `CONFIG_TEST_*` modules stay.
- Installed beside 7.3.7, the menu's default left on it, entered by kexec: no failed unit, the error
  lines the 7.3.7 boot before it had (`meson-drm` binding, `no regulator (mali)`), H.264 and HEVC
  1080p decoded, 139.9 and 196.2 fps.
- 6.18.67 meson64 rebuilt with it, the same way: 4305 modules, none of KUnit; no failed unit, the
  same error lines, H.264 and HEVC 1080p decoded, 125.7 and 200.2 fps.

## 2026-12-09 — simpledrm built in, so meson-drm removes it

- 7.3.7 booted through U-Boot: `card0` meson-drm, `card1` simple-framebuffer, `card2` lima. U-Boot's
  `framebuffer@7fe5b000` node: meson-drm, built in, bound at 3.5 s and removed no framebuffer;
  simpledrm, a module, bound the node at 9.3 s, a second card over the scan-out memory. Under
  `kexec_once` the repo's tree has no such node, so neither kernel shows it.
- labwc on 7.3.7 drove that card as a second output, `Unknown-1` 720x576 at 0,0; Chromium's
  `--kiosk` window opened there, and `browser.py` timed out in 10 cases of 10.
- `kernel/meson64.fragment`: `CONFIG_DRM_SIMPLEDRM=y`. 7.3.8 installed with its modules (the GEM
  shmem helper moves into the image) and booted once through U-Boot by `boot_once.py`: simpledrm at
  1.7 s, meson-drm's `fb0` at 3.6 s, then `card0` meson-drm and `card1` lima alone; lima loaded, no
  failed unit.
- The 2026-12-07 hang with `CONFIG_DRM_SIMPLEDRM=y` was a kexec carrying the live tree, U-Boot's
  node in it, and the image without its own modules; through U-Boot it came up.
- 6.18.67, the same way: simpledrm at 1.8 s, meson-drm's `fb0` at 3.5 s, `card0` meson-drm and
  `card1` lima alone, no failed unit.

## 2026-12-09 — H.264 Constrained Baseline on the CAVLC microcode (`meson-codecs/0056`)

- `meson-venc`'s H.264 encoder offered Main alone, always on `ga_h264_enc_cabac`. Forced by a test
  parameter onto `gxl_h264_enc`, the GXL CAVLC microcode in `tvb-firmware-amlogic`, the HCodec
  encoded 30 frames: `profile_idc` 66, `entropy_coding_mode_flag` 0, one slice group, no weighted
  prediction, frames only; no `constraint_set` flag.
- `0056`: Baseline and Constrained Baseline on that microcode, `constraint_set0` and `1` set in its
  SPS. 7.3.8 and 6.18.67 by kexec, the packaged module: `video.py --suite profile,encode`, `meson`:
  Constrained Baseline and Main pass, 48.4 dB alike (entropy coding is lossless), High `unoffered`;
  H.264 1280x720 and 1920x1080 pass as before. `vaapi`: Constrained Baseline passes.
- `amvenc_avc` requests `enc-irq` per encode and frees it on close: no counter before or after.

## 2026-12-10 — H.264 on the multi-instance microcode (`meson-codecs/0057`)

- The GXLX2's H.264 moved from `codec_h264` and `gxl_h264.bin` to `codec_h264_g12a` and the
  factory's `gxlx2/g12a_h264_multi.bin`. First run on 7.3.8: an endless configure, each resume
  during it restarting the search (`SEARCH_HEAD`), the firmware asking for the sequence again.
- Fixed one by one, each by its own run: a resume during configure needs nothing; the firmware waits
  after `CONFIG_DONE` for the DPB's sizes in `AV_SCRATCH_0` (stalled at `mpc 0x4a`), as the vendor's
  `vh264_set_params` writes them; the run decodes on after `CONFIG_DONE` (a yield made the next run
  search past the IDR, `0x83` the firmware's `H264_STATE_SEARCH_HEAD`); a run decoding on must not
  rewind to the SPS (`restore_config_rp`), or every picture decoded twice.
- The firmware asks for the sequence on every run. As the vendor, a new sequence is a new
  `seq_info2` or DPB: the repeat reported `chroma_format_idc` 0, and the whole-config compare reset
  the DPB, `unable to reorder H.264 L0 references` with no reference left.
- `vdec_1_resume` reset all of DOS (`0xfffffffc`), the assist registers with it; the vendor's
  `vdec_reset_core` and `amvdec_start` keep them. Kept for a resumed run; a session after another
  reset afresh, or the box hung on the second session. The vendor mask without the CPUs (bits
  11, 12) hung the SoC too.
- Chroma 8 rows low in every frame, luma exact: the G12A entry's single-plane NV12, its chroma
  offset at the coded 1088 lines. NV12M only, as the legacy entry.
- A picture goes out once decoded, a reference too: no picture is decoded into a buffer a DPB slot
  holds. The drain ends with an empty LAST when none is held. An SPS above 8 bits is refused; the
  legacy codec's reader, shared, now stops at the first slice: scanning whole packets cost 35%.
- 7.3.8, the module from the patch: `--suite lockstep` H.264 passes, 10 of 10, 0 late, where the
  legacy microcode was a picture late; `--suite decode` H.264 the same verdict as stock in every
  case, bit-exact to 3840x2160, 10-bit refused. Four sessions back to back, a module reload among
  them: no hang.
- Slower than stock, measured back to back: 1080p 87.4 fps against 116–169, 4K 26.7 against 30–31. A
  1080p picture takes the firmware about 8 ms, slice to picture done; the rest is the run's restart
  per packet.
- Packaged, both kernels built with `0057` and installed, entered by kexec: lockstep H.264, HEVC and
  VP9 pass; the H.264 decode suite as stock, 1080p 101.6 fps on 6.18.67 and 93.9 on 7.3.8, 4K 27.5
  and 26.7. 7.3.8: decode and drain at 1080p for MPEG-1/2/4, HEVC, HEVC 10-bit, VP9, MJPEG and H.264
  all pass.
- The VA path, reported on 7.3.8: FFmpeg reading each picture back failed at the first one, `0x83`
  at timeout with 142 bytes queued. Reproduced with lockstep and the first frame's parameter sets in
  a packet of their own: no picture. The firmware parses them, asks for data, and on the next run
  reaches the slice without a `CONFIG_REQUEST`. Not the run's `DECODE_SEQINFO` (0 both times) nor
  `M4_CONTROL_REG` bit 13, the vendor's per chunk. Putting the sets in front of the slice in its
  packet configures, then stalls after the capture's setup: the first run's state persists. Fixed in
  `0057`: a packet with no slice waits in the FIFO, the next run covers both, its timestamp dropped.
  Its own `held` timestamp had kept `input_pending` set, the next packet never queued. `video.py`'s
  `lockstep` now runs `-apart` for H.264 and HEVC and checks each picture's timestamp: H.264
  `-apart` fails on the installed `0057` (0 pictures) and passes with the fix; HEVC passes either
  way; no picture misstamped.
- MPEG-1/2 one picture late in lockstep even with `low_delay`: the firmware's hold, not the
  driver's. A driver patch for `low_delay` alone moved nothing and is dropped; the findings are in
  `docs/todo/amlogic.md`.
- The packages with that fix: the drain suite hung the box on 7.3.8, H.264 with CAPTURE first, then
  on a rerun MPEG-4 with CAPTURE first; no ramoops record, the watchdog's reset. H.264's case alone
  passed 10 times. A/B on 7.3.8, one boot, the drain suite three times: the tree's module without
  `0057` passed all three; with it, a hang in the first round both times. `0057` had made every new
  session reload its microcode, for every codec, to keep H.264's assist registers from another
  session; a reload's DMA is where the decoder hung before. Now the microcode reloads as upstream
  has it, and H.264 keeps the assist registers only for the session that left them: three drain
  rounds, lockstep, four H.264 sessions back to back and two at once, three times, pass, nothing in
  the kernel log.
- Packaged, both kernels with that `0057`, entered by kexec: two rounds of lockstep and drain each,
  no reset; all pass but lockstep MPEG-1/2 and MPEG-4, one picture late as before. H.264 1080p 106.6
  fps on 6.18.67; on 7.3.8 71.0 right after the drain rounds, then 89.3 and 97.2. 4K 26.3 on both.
- FFmpeg reading each VA picture back still failed at the first one on 7.3.8. Reproduced without the
  VA driver, step by step: its SPS and PPS ahead of x264's slices failed lockstep, x264's own stream
  passed, and the difference was the leading AUD, or the SEI. The replay after `CONFIG_DONE` started
  at `VLD_MEM_VIFIFO_RP` read as the chunk was queued, `0x200` into it, the fetch ahead; then at the
  parser's write offset, and still failed: the restarted search misses a start code at its first
  byte, and with the SPS there the firmware's repeat request reported `seq_info2` `0x4078004` for
  `0x831fe078`. The replay now starts 256 bytes ahead, in zeros: all pass.
- A drain sent right after a packet, with CAPTURE set up first: one picture, then no LAST. The
  interrupt path ended the drain with nothing held to carry it; it now gives an empty LAST.
- `video.py`'s `lockstep` gained `-bare`, packets without AUD or SEI as the VA driver sends them,
  and `-synced`, CAPTURE first and a drain after each frame: H.264 fails both on the installed
  `0057`, passes both with the fix. HEVC passes all four. `-synced` fails MPEG-2 (2 pictures of 10),
  MPEG-4 (11 of 10) and VP9 (aborted after the first) on either module.
- FFmpeg's readback then ran 5 pictures, to the VA driver's drain and reopen at picture 6, a P
  picture: no decoder configures there; reported to the VA driver's owner.
- Packaged, both kernels with these fixes: lockstep H.264 and HEVC pass in every mode on 7.3.8 and
  6.18.67; FFmpeg's VA readback of a 1080p60 Constrained Baseline stream, 300 pictures of 300, each
  bit-exact against software decoding, on both. Two resets on 7.3.8 during the suites, MPEG-2
  lockstep after MJPEG's `-synced` and MJPEG's drain after the lockstep suite; neither pair repeated
  in three targeted runs each, nor did the suites in two more rounds.
- The VA driver's owner, on 7.3.8 with these fixes: FFmpeg's readback of a real 1080p60 Constrained
  Baseline clip, 2137 pictures of 2137 bit-exact against software, 26.1 s, no session aborted, no
  reset; the same with or without a longer first-picture wait in the VA driver. The reopen at a P
  picture seen before followed the drain that never ended; the kernel fixes were the whole bug.
- VP9 `-synced`: one picture, then the session aborted. `DEC_CMD_START` after the drain restarted
  the decoder, and the next inter frame found no reference (`couldn't find VP9 ref -1`). VP9's end
  of stream is 4 KiB of padding; nothing ends in the firmware. `meson-codecs/0058`: a codec that
  says so decodes on at START. With it on 7.3.8, as a module: `-synced` 10 of 10, three times;
  lockstep and drain suites pass but the known MPEG cases; decode 1080p 215.8 fps, 4K 79.6; VA
  readback of a VP9 stream, 120 pictures of 120 bit-exact.
- Packaged, both kernels with `0058`: lockstep, two drain rounds, no reset; all pass but MPEG-2 and
  MPEG-4 lockstep. Decode H.264 1080p 92.1 fps and 4K 25.5 on 7.3.8, 106.9 and 26.4 on 6.18.67; VP9
  326.5 and 79.5, 285.4 and 73.7. VA readback bit-exact on both: H.264 300 of 300, VP9 120 of 120.
- MPEG-4 `-synced` from a fresh boot on 7.3.8 hung the box once, the watchdog's reset, no record;
  its rerun with the log streamed passed the same way as before, 11 pictures of 10: each drain
  pushes `0x1b1`, START restarts the decoder, each picture comes out as the first of a new stream.
- MPEG-1/2 in the vendor's frame mode (`meson-codecs/0059`): a picture start code written behind
  each packet, `00 00 01 00`, so the firmware ends a picture with its own packet, and skips the
  header written, the next packet's following it; no sequence end into the stream at a drain, which
  now hands the held reference out and ends with an empty LAST, the stream going on. Wrong turns,
  each shown by `pair.py` or FFmpeg's `mpeg2_v4l2m2m` on the M20: `DATA_REQUEST` taken for "all
  decoded" (it is the fetch running low, the last picture still decoding); the first `DATA_EMPTY`
  after new input (it predates the input: the second ends the drain); a picture carrying the LAST
  (START did not resume after it; no picture carries it now); the first picture decoded before
  FFmpeg queued its CAPTURE buffers, "unknown REC canvas" in 1 run of 10 (input now waits for every
  buffer mapped, and `mpeg12m_capture_complete()` no longer counts none requested as complete).
- Packaged, both kernels with `0059`: lockstep MPEG-2 with `low_delay`, plain and `-synced`, pass; a
  `-bf 0` stream without `low_delay` stays one picture late, its reference held for B pictures as
  the stream allows. Lockstep, two drain rounds, decode and concealment for MPEG-1/2, H.264 and VP9
  pass on 7.3.8 and 6.18.67, no reset; FFmpeg's MPEG-1 in a program stream, 0 stalls in 20 on each.
  VA readback bit-exact but VP9 on 6.18.67, 1 or 2 runs in 10 inexact with or without `0058` and
  `0059`; 7.3.8 0 in 10.
- MPEG-4 with a VOP start code (`00 00 01 b6`) behind each packet, as `0059` does for MPEG-1/2, on
  the single-instance `gxl_mpeg4_5`: lockstep 8 pictures of 10, each late; the decode suite broken.
  Not the way: MPEG-4 needs the vendor's multi-instance `gxl_xvid_multi`, a codec of its own.
- MPEG-4 on the multi-instance `gxl_xvid_multi` in frame mode (`meson-codecs/0060`), a codec of its
  own: one packet a run, the VIFIFO at its aligned start, `VIFF_BIT_CNT` its size, `MREG_INPUT` bit
  7, each packet's place from the parser's size with padding (`input_queued_buf`), a VOP start code
  behind it outside the count. On the way: a VOP start code in stream mode, the firmware parsing it,
  lost the second of two B pictures; behind FFmpeg's header-only first packet it made the firmware
  report a picture, 11 of 10, and that run, decoding into buffer 0, is the likeliest cause of the
  one hang seen (none since nothing is written behind headers). The VOL's `low_delay` read: I and P
  out as decoded.
- Packaged, both kernels with `0060`, the microcode installed by hand where the package puts it:
  lockstep all pass for every codec; two drain rounds, no reset; decode MPEG-4 1080p 71.61 dB, as
  the old codec, at 127.5 fps on 7.3.8 and 140.8 on 6.18.67, against the old codec's 199.3;
  concealment broken as with the old codec; H.264 and VP9 VA readback bit-exact.
- MPEG sizes past 1920x1080 (`meson-codecs/0061`): the format's cap lifted, each size encoded by
  FFmpeg, decoded, PSNR against software. MPEG-1/2: 4080x2800 71.8 dB, 4000x2250 29.7 fps; 4112x2160
  and 2048x2816 at 5 dB. MPEG-4: any shape to 21760 macroblocks (2176x2560, 4096x1024, 1024x4096 at
  74 dB); 21780 at 46 dB, 21888 at 31 dB; a 2 MiB workspace for the 768 KiB changes nothing.
  Packaged, both kernels: lockstep, two drain rounds and decode at every size in the limits pass, no
  reset; MPEG-4 3840x2160 broken, past the limit.

## 2026-12-11 — VP9 loses a picture now and then, on both kernels

- `vp9.webm` (1080p, 120 pictures), each run's frame hashes against software: through VA 4 of 30
  runs inexact on 6.18.67 and 5 of 30 on 7.3.8, through `vp9_v4l2m2m` 1 of 30 on 6.18.67. Each bad
  run has 119 pictures, one lost at a different place (5, 37), every one after it shifted; nothing
  in the kernel log. The earlier "7.3.8, 0 of 10" was a short sample.
- With `-fps_mode passthrough` too, 7.3.8 still hands out 119: the picture is lost, not dropped by
  FFmpeg for its timestamp. Modules for 7.3.8 swapped by `insmod`: all patches 1 of 25, without
  `0058`'s VP9 flag 4 of 25, without `0057` to `0061` 1 of 25. Not this session's patches; 7.3.7, 0
  of 40, is short of proof at that rate.

## 2026-12-11 — interlaced H.264 on the multi-instance microcode (`meson-codecs/0062`)

- `video.py`'s `h264i` (x264 `--interlaced`, MBAFF, I B P) at 39.8 dB on 7.3.8: I and P exact, the B
  picture wrong in both fields, 38.6 and 41.3 dB.
- Amlogic's `vmh264.c` gives an MBAFF frame two co-located entries a macroblock pair and tells
  `CO_MB_RD_ADDR` L1[0]'s structure, 3 for MBAFF; ours wrote and read a plain frame's, structure 2.
  `0062` keeps each picture's MBAFF flag, from the DPB's picture structure, in its DPB slot.
- Modules by `insmod`, 7.3.8 and 6.18.67: `h264i` 68.42 dB, the single-instance microcode's;
  lockstep H.264 in every mode, two drain rounds, decode to 3840x2160 and concealment pass. Every
  other H.264 verdict on 7.3.8 the same with and without it.
- The box reset once on 7.3.8 with the module, during a plain decode of `h264i` and a comparison on
  the CPU, no pstore record; the same decode ten times then, and both suites, did not repeat it.
- Packaged, both kernels with `0062`, installed, entered by kexec: 7.3.8 and 6.18.67 each `h264i`
  68.42 dB, lockstep H.264 in every mode, both drain cases, decode to 3840x2160 pass; a 1080p60
  H.264 clip read back through VA, 300 of 300 pictures bit-exact.

## 2026-12-11 — decode after a module reload

- 7.3.8, a 60-picture 4K H.264 stream: on a fresh boot 10 of 10 decodes whole and exact; after
  `rmmod`/`modprobe`, 3 of 12 and 4 of 18 give no picture, "firmware made no progress", the session
  aborted, the next decode whole. The stall's state: write pointer at the VIFIFO's start, level 0,
  the chunk's size set: the parser delivered nothing.
- The replay's 256-byte lead reaches the VIFIFO's tail on a stream's first chunk; capping it at the
  bytes written moved the search to the start and changed nothing. Not kept.
- Traced: a resume restoring no VIFIFO context, after `esparser_queue_all_src` finished the job; the
  stack from `vdec_stop_hardware`. The parser's worker, finding no source buffer, finished the job
  unless the codec had a job ready; H.264 setting CAPTURE up had input pending but was not ready,
  and its chunk was lost with the hardware stopped unsaved.
- `meson-codecs/0063` finishes only when the codec has nothing pending. The same steps, 10 reloads
  of 2 decodes: stock 2 of 20 with no picture, a yield instead 6 of 20 (the VIFIFO kept, the source
  change broken), `0063` 0 of 20, twice. All four suites, every codec, 144 cases: the same verdicts
  as stock.
- Packaged, both kernels with `0063`, installed, entered by kexec: 7.3.8 and 6.18.67 each 0 of 16
  decodes after reloads without a picture, lockstep and drain pass, the 1080p60 H.264 clip read back
  through VA 300 of 300 bit-exact.

## 2026-12-11 — Chromium's H.264 1080p60, and a panic in Lima's resume

- 7.3.7, a test login, `browser.py --only h264-1080p60` with Chromium: 48.7 to 53.5 decoded a
  second, 29.5 to 38.5 on screen. The same clip through the VA driver by FFmpeg alone: 78 fps.
- During the plays: the GPU at 125 MHz under `simple_ondemand` with 36 to 50 `gp` interrupts a
  second, once 744 MHz; the CPU 9 to 43% idle, a third of it in the kernel; Chromium's decode thread
  at about half a core, at times in `D`.
- The GPU's governor set to `performance` (744 MHz) for a rerun: the box panicked 6484 s after boot,
  "Asynchronous SError Interrupt" in `lima_pmu_resume`, from `rpm_resume` in `lima_sched_run_job`
  (`/var/lib/systemd/pstore`). It rebooted to 7.3.7; not retried.

## 2026-12-11 — the kexec resets into 6.18 were the card's unload oops

- From 7.3.7, which lacks `linux/tvbian/amlogic/0013`: `rmmod snd_soc_meson_gx_sound_card` oopses,
  and a kexec into 6.18.67 after it reset the box 3 of 3, no pstore record. The same kexec without
  the unload came up.
- From 7.3.8, with `0013`: the unload is clean, and a kexec into 6.18.67 after it came up 3 of 3.

## 2026-12-11 — a damaged H.264 stream hung the box once

- `video.py --suite corrupt` on 7.3.8 entered by kexec: the first case, `h264:header` at 1080p, left
  the box unreachable for about 15 minutes until its watchdog rebooted it into 7.3.7; no pstore
  record, the hung boot's journal kept only its first 10 s.
- Then, `dmesg -w` streamed to the host: six rounds of the H.264 1080p corrupt cases, 600 damaged
  decodes, every one passing, the box up.
- 417 of 710 kernel lines in one such run are `linux/tvbian/amlogic/0002`'s `dev_info` at each H.264
  source resume and hardware start.

## 2026-12-11 — Lima's resume panic reproduced

- With no session, Lima runtime-suspended: the governor set to `performance` (744 MHz, GP0 PLL),
  then `glmark2-es2-drm -b build:duration=2`: the same panic 253 s after boot. The same at 666 MHz
  (`fclk_div3`, `max_freq` capped): the same panic, 130 s after boot. Both a rate change while both
  Mali branches are gated; a glitch-free mux switched without its inputs running.

## 2026-12-11 — `linux/tvbian/amlogic/0014`: the Mali mux switched with both branches on

- `CLK_OPS_PARENT_ENABLE` on `gxbb_mali`. On 7.3.8 and 6.18.67, each entered by kexec, the panic's
  steps: Lima runtime-suspended, the governor set to `performance` at 744 MHz, then 666 MHz
  (`max_freq` capped), then 744 MHz again, three `glmark2-es2-drm -b build:duration=2` at each, Lima
  suspended between: nine jobs a kernel, no fault, scores 113 to 118 on the forced 2256x1504 EDID.
  Unpatched 7.3.7 panicked on the first job, at either rate.
- The first 7.3.8 run lost its screen in the third round, the TV's HDMI going `disconnected`; rerun
  with the EDID override forced on.
- `/var/lib/systemd/pstore/dmesg-ramoops-1`, stamped 1970, predates the journal's oldest boot (9
  December): a 7.3.8 boot's NULL dereference at 2.6 s in `scpi_handle_remote_msg`, from
  `platform_mhu_rx_interrupt`, a mailbox message before SCPI's channel is ready. Not ours here.

## 2026-12-11 — `meson-vdec`'s H.264 traces at debug level

- A Chromium H.264 1080p60 play logged `H.264 source resume` about 28 times a second, `journald` at
  about 21% of a core. `linux/tvbian/amlogic/0002` and `7.2/0002`: the seven H.264 state traces from
  `dev_info` to `dev_dbg`.
- Modules by `insmod`, 7.3.8 and 6.18.67, H.264 `decode`, `lockstep` and `corrupt`: none of the
  seven traces logged; the 19 decode and lockstep verdicts as in today's earlier runs, the corrupt
  verdicts alike on both kernels but `h264i422:dense` on 6.18.67, one of 25 past its 20 s.

## 2026-12-11 — HEVC 4K on 7.3.8 as fast as on 6.18

- `ffmpeg9`'s `v4l2m2m`, the video suite's 3840x2160 HEVC and VP9 clips looped to 180 frames by
  stream copy, two runs each, every kernel the installed one by kexec: HEVC 7.3.7 52.5–52.9 fps,
  6.18.67 62.2–62.4, 7.3.8 62.4–63.0; VP9 61.7, 60.3–62.7 and 59.9–61.5. 7.3.8 closes the todo's
  gap; the installed 7.3.7 is the build before.

## 2026-12-12 — SCPI's crash after a kexec, not reproduced

- The pstore record of a 7.3.8 boot: SCPI's version request timed out, then a late SCP reply reached
  `scpi_handle_remote_msg` with `scpi_info` already NULL. 12 kexecs into 7.3.8: SCPI found its
  legacy firmware each time.
- Test kernels of 7.3.8 failing the probe on purpose and sending a request to time out (timeout 0)
  right before clearing `scpi_info`, then 50 ms: the probe failed as asked, no late reply came, no
  crash. With the timeout alone at 0, the version check fell back to legacy and passed.

## 2026-12-12 — MJPEG 48x48, a hang on 7.3.7 and errors on every run

- `mjpeg-48x48.avi` (3 pictures) through `mjpeg_v4l2m2m`, `framemd5`, each run bounded at 60 s. On
  7.3.7, 2 h 37 min up and idle since another session's tests: the first run hung 35 min in a futex
  wait, `timeout`'s `SIGTERM` unanswered, until `SIGKILL`; the kernel logged
  `esparser_pad_start_code: unable to pad start code`, `esparser: input parsing error` and
  `Couldn't remove buffer with timestamp 0 from list` from its start.
- Bounded by `SIGKILL` since: 7.3.7 10 of 10 with all 3 pictures, 30 "unable to pad start code" and
  18 "input parsing error"; 6.18.67 by kexec 10 of 10, 30 and 16. 6.18's "now and then no picture"
  did not come; the hang after idle and the errors on every run stay.
- 7.3.7 by kexec from 6.18.67, idle 20 min: every H.264 and MJPEG decode refused, "Firmware load
  fail (DMA hang?)", HEVC decoding. The installed 7.3.7's `meson-vdec.ko` is from 11-30, before
  `meson-codecs/0043` (12-06), which opens VDEC_1's DMC port in `vdec_1_start` and closes it at
  power-off; 6.18.67's and 7.3.8's modules carry it. From that wedged state, by kexec into 7.3.8:
  H.264 1080p, MJPEG 48x48 and 1920x1080, HEVC 1080p, all 3 pictures each, no firmware failure. The
  35 min hang was on the same pre-`0043` module; it is to be retried after idle on 7.3.8.
- 7.3.8, 26 min up and idle since its kexec: `mjpeg-48x48.avi` 10 of 10 with all 3 pictures, the
  first after the idle included; 30 "unable to pad start code", 21 "input parsing error", no
  firmware failure. The hang after idle does not come with `0043`; the parser's errors stay.
- The errors' cause: FFmpeg sizes an OUTPUT buffer `width * height * 3 / 4 + 128`, 1856 bytes at
  48x48, and the driver took it unchecked; the parser pads a packet to 4 KiB and then needs 512
  bytes for its start code, so every packet went in without it. `meson-codecs/0064` raises an OUTPUT
  format's `sizeimage` to that much. Its module loaded into the running kernel, the same 10 decodes:
  7.3.8 30 and 21 errors before, 0 and 0 after; 6.18.67 by kexec 30 and 23 before, 0 and 0 after;
  all 3 pictures every run. With it on 7.3.8: H.264, HEVC and VP9 1080p bit-exact to software, MJPEG
  and MPEG-2 1080p differing as they do on the module before it. `checkpatch.pl --strict` clean. The
  M20 left on 7.3.8 by kexec: a kexec from 6.18 into the installed 7.3.7 wedges VDEC_1, its module
  being older than `0043`.

## 2026-12-12 — MPEG past the hardware's size refused (`meson-codecs/0065`)

- Before, 7.3.8 and 6.18.67 alike: MPEG-2 4000x3000, past the GXLX2's 2800 lines, 3 pictures at 5.07
  dB against software (`-f null` counts 3; `framemd5` counts 0 at this size on any module, so it is
  no count here). MPEG-4 past 21760 macroblocks (3840x2160, 4080x2160, 4080x4080): no picture, no
  error. The size the client set was clamped by `try_fmt`; the stream's own size,
  `MREG_PIC_WIDTH`/`MREG_PIC_HEIGHT` for MPEG-1/2 and `MP4_PIC_WH` at MPEG-4's VOL header, was never
  held to it.
- A first cut checked `amvdec_src_change` only; neither multi-instance MPEG codec calls it with the
  stream's size, so it refused nothing. `0065` checks there, at MPEG-1/2's picture done and at
  MPEG-4's VOL header, and aborts the session.
- Its module loaded into the running kernel, 7.3.8 and 6.18.67 by kexec: MPEG-2 4000x3000 0
  pictures, "MPEG1/2: 4000x3000 past the decoder"; the three MPEG-4 refused with an FFmpeg error;
  MPEG-2 4000x2250 and 1920x1080, MPEG-1 3840x2160, MPEG-4 1920x1080, H.264, VP9, MJPEG 1080p and
  HEVC 4096x2160 all 3 pictures. `checkpatch.pl --strict` clean.

## 2026-12-12 — CBR from `meson-venc`'s H.264 (`meson-codecs/0066`)

- `h264_vaapi -rc_mode CBR`: "Driver does not support CBR RC mode (supported modes: CQP, VBR)". VBR,
  `testsrc2` 1080p30 with 0, 4 and 12 temporal noise, 10 s: 103 to 166% of its target at 2, 4 and 8
  Mbit/s: the frames at the starting QP and the IDRs' allowance never paid back.
- `0066`: the bytes spent past the bitrate kept, a share taken from each frame's target, over 1 s in
  CBR and 8 s in VBR; CBR offered. Modules by `insmod`, 7.3.8 and 6.18.67 alike: CBR 99 to 101% at 4
  and 8 Mbit/s, VBR 103 to 107%; 720p at 2 Mbit/s, CBR 99 to 100%.
- 1080p at 2 Mbit/s and 720p at 1: 136 to 168% in both modes, the encoder's floor: CQP 45 and 51
  give the same 2.6 to 2.9 Mbit/s at 1080p.
- `video.py --suite rate`, `vaapi`, 720p at 2 Mbit/s: stock CBR unoffered, VBR 110%; with `0066` CBR
  99.5%, VBR 104.7%. `encode` and `profile` for H.264 as before: 48.4 and 48.8 dB.

## 2026-12-12 — VP9 4K beside eMMC writeback, no hang

- The todo's SoC hang (VP9 at 3840x2160 while about 1.5 GB went to eMMC): `vp9_v4l2m2m` looping a 4
  s 3840x2160 clip for 30 s, 600 MB written by `dd` from its first second, five rounds each on 7.3.8
  and 6.18.67 by kexec and the installed 7.3.7; three more on 7.3.8, 60 s against 1.8 GB rewritten
  in place (the disk has 600 MB free). The box stayed up in all 18, no kernel error.
- The first round after each boot ran 1 to 4 decodes, later ones 8 to 17; CMA 507 of 512 MiB free at
  the start.

## 2026-12-12 — VP9's lost picture: not on the installed 7.3.7

- `vp9.webm` (1080p, 120 pictures) through VA on the installed 7.3.7, each run's frame hashes
  against software: 0 of 60 inexact, 0 of 100 with the 40 before. 7.3.8 lost one in about 5 of 30.
- That 7.3.7 kernel was built 2026-11-30 (`/boot/vmlinuz-7.3.7-tvb-meson64`), before `meson-vdec`'s
  and `meson-codecs`' changes of 12-06 to 12-10 (`0bd85dc`, `f3b25a9`, `12b324e`, `b067ce0`,
  `83edfeb`, `411ed7b`, `3f687b0`, `0dfb6d2`); 6.18.67, with them, loses pictures too. With `0057`
  to `0061` already cleared, the regression is in those; a bisect by module swap is next.

## 2026-12-12 — `meson-vdec` after a reload, on today's kernels

- `rmmod meson_vdec && modprobe meson_vdec`, then an H.264 1080p and an MJPEG 720p decode of 30
  frames each: 7.3.8 10 of 10 reloads and 6.18.67 5 of 5, every decode 30 frames, no "Firmware load
  fail", no kernel error. The wedge was the installed 7.3.7's module, built before `0043`.

## 2026-12-12 — HEVC 4K through `hevc_v4l2m2m`, fresh

- A 60-picture 3840x2160 HEVC Main, three B-frames (x265 from `testsrc2`), 20 decodes on the
  installed 7.3.7 against software: 0 inexact, CMA 507 MiB free after. The one wrong run came after
  a long series of other decodes; fresh runs do not reproduce it.

## 2026-12-12 — HEVC's first decode after idle, not slow after 15 minutes

- The installed 7.3.7, idle about 15 minutes, a 40 s 1080p24 HEVC (x265 from `testsrc2`) through
  `hevc_v4l2m2m`, pictures counted in 5 s blocks: first decode 254, 253, 253, then 200 at the end;
  the second 251, 254, 252, 203. No slow start, where the item saw 51 ms a picture (about 98 a
  block) for 20 s. The fresh-boot case is not rechecked.

## 2026-12-12 — VP9's lost picture bisected to `meson-codecs/0054`

- 7.3.8 by kexec, `meson-vdec.ko` rebuilt against its tree with the later patches reversed, swapped
  by `insmod`; `vp9.webm` (1080p, 120 pictures) 30 times through VA against software: through `0049`
  to `0053` 0 of 30 each; through `0054` 2, through `0055` 7, every patch 5. A module from before
  `0043` wedges on the swap (`IMEM DMA did not become idle`), as known.
- `0054` decodes each frame as its header comes, where the driver held it until the next frame was
  in the VIFIFO. With `codec_vp9.c`'s debug on, the header interrupts are the pictures plus two in
  every run, one fewer in a run that loses one: the ucode never sees that frame's header.
- Not the padding: 16 KiB of zeros behind each packet in place of 4 KiB, 3 of 60 lost.
- Not fixed by the hold alone: the hold restored with a 10 ms limit, the early hand-out kept, 6 of
  60 lost through VA and 1 of 30 through `vp9_v4l2m2m`. Not kept.
- Rate, the whole clip three times, VA and `vp9_v4l2m2m`: through `0053` 58 to 61 and 63 to 65 fps,
  every patch 59 and 64 to 65, with the hold 59 to 60 and 62 to 64.
- The hold with its 10 ms limit and no early hand-out: 2 of 60 lost through VA. The limit lets a
  decode start before VA's next packet, which then lands during the header search.

## 2026-12-12 — the first decode after a boot, beside eMMC writeback

- A 4 s VP9 3840x2160 clip three times after a fresh 7.3.7 boot: 6.1, 3.7, 3.6 s; with a 600 MB `dd`
  to `/var/tmp` from the first second, 22.1, 4.8, 3.6 s. `pgmigrate_success` 0 without the write,
  1812 with it: not CMA. The first run reads FFmpeg, its libraries, the firmware and the clip cold,
  behind the writeback.
- The eMMC's scheduler, with the write: `mq-deadline` (the default) 22.1 s, `kyber` 20.4, `bfq` 9.3;
  the later runs 3.6 to 4.8 s under each.

## 2026-12-12 — HEVC's first decode after a boot, seven boots

- The installed 7.3.7, a 40 s 1080p24 HEVC through `hevc_v4l2m2m` to `framemd5`, started 23 to 27 s
  after boot: 960 of 960 pictures in five boots, 34 to 35 s each (about 28 fps). The same decode a
  minute after boot: 20.5 s (47 fps). The first decode is slow only while the boot still reads and
  writes.
- One first decode of seven boots, counted per 5 s block through a shell loop, stopped at 594 of 960
  pictures (251, 252, 91), its exit code and FFmpeg's errors not kept; not reproduced in the six
  boots after.

## 2026-12-12 — damaged H.264 hangs 7.3.7

- `video.py --engine meson --suite corrupt` on 7.3.7, our FFmpeg 7.1.6: the first case,
  `h264:header` (the first packet damaged), hung the box twice, at 23:14 and 23:27. No panic record
  in `pstore`; systemd's 80 s watchdog reset it each time. A script copied just before the second
  hang came back as null bytes.
- Six rounds of the four H.264 cases passed on 7.3.8 earlier the same day, where `h264:header` has
  also hung the box once before.

## 2026-12-13 — a decode past the memory fails cleanly

- `hevc_v4l2m2m` on 10-bit HEVC at 8192x8192, 7.3.8, the size `video.py`'s estimate skips as past
  the box's memory: "cma: alloc failed, req-size: 12289 pages", then "meson-vdec: dma alloc of size
  50335744 failed", FFmpeg ending with 3 decode errors, no OOM kill, the box up. The decoder's
  buffers come from CMA, which fails, where next2's IOMMU pages ran the kernel out.

## 2026-12-14 — the VA hang of the 2026-12-06 7.3.8 gone from today's tree

- The installed 7.3.8 of 2026-12-06 (`166360cd`): the first VA decode of `h264-shades.mp4`, 640x360
  H.264 High with 2 B-frames, hung the box twice in two boots, the watchdog back on 7.3.7 in 20 s.
  With `watchdog_thresh=2` no lockup detector fired and `pstore` stayed empty: every core stalled, a
  bus stall, not a CPU spinning.
- 7.3.8 built from today's tree (`98ac29c3`; `uname -v` keeps the pinned build date), installed with
  its modules, the default left on 7.3.7: three boots, each first decode 60 of 60 frames, three more
  decodes after; no hang.
- The meson decoder's commits since 2026-12-06 (lockstep output, H.264 on the multi-instance
  microcode, the parser keeping a job with input left) changed what hung; which one is not bisected.

## 2026-12-14 — damaged interlaced H.264 hangs today's 7.3.8, once in two

- Three `--suite corrupt` rounds on today's 7.3.8: the first hung at `h264i:dense`, after six cases
  passed; the watchdog brought the box back on 7.3.7, where `video.py` carried on from its first
  case and hung 7.3.7 at `h264:header` fourteen times. The root file system was full, 62 MB free,
  from nine runs' scratch left by hangs; removed.
- `h264i` alone on 7.3.8 again: all four damages pass. The hang is intermittent.
- `video.py` now stops when the box comes back on another kernel, and a resumed run skips every
  codec a case of any suite hung in. Shown with a forced reset (`sysrq b`) mid-case: "the box came
  back on 7.3.7-tvb-meson64, not 7.3.8-tvb-meson64: stopped", its scratch removed.

## 2026-12-14 — the damaged interlaced H.264 hang, narrowed

- Reproduced on today's 7.3.8: `--suite corrupt --only '^h264i-1920x1080$'` hangs the box about once
  in two to ten rounds. `pstore` keeps nothing across it, the watchdog reset rerunning the RAM's
  set-up; `netconsole` does not send over the MT7668's Wi-Fi. `dmesg --follow` over SSH to the host
  keeps all but the last milliseconds.
- Every hang follows an H.264 firmware timeout ("made no progress for 2000 ms"), the timed-out
  picture with `l0=1 l1=1` and no picture held (`dpb_slots=0x0`).
- A debug build marking each teardown step, a 100 ms pause after each: the last hang came after
  "reset, isolating", every step before it passed, the DMC port drained (`amvdec_dmc_close`, no
  warning).
- A debug build skipping and reporting any DOS register access while VDEC1 is off: 9 rounds clean,
  the 10th hung with no such access, 60 s after its abort, the last line "unable to reorder H.264 L0
  references: -22". No teardown race; the stall comes from the decoder at work.

## 2026-12-14 — VDEC1 drains its DMA after a firmware timeout

- After a firmware timeout the teardown wrote `MPSR` and `CPSR` 0 and went on to reset both firmware
  CPUs and isolate VDEC1, without the bounded waits on `IMEM_DMA_CTRL`, `LMEM_DMA_CTRL` and
  `WRRSP_LMEM` the clean path makes, as the vendor's `amvdec_stop` does in every case.
- `meson-codecs/0067` makes them on the stalled path, in `vdec_1_stop` and `vdec_1_suspend`. 7.3.8
  by `kexec_once.py`, the built `meson-vdec.ko` loaded in place of the installed one: 20 rounds of
  `--suite corrupt --only '^h264i-1920x1080$'`, all four damages passing each round, 1,400 firmware
  timeouts and aborts, no hang, no wait running out.
- 6.18.68 by `kexec_once.py --kernel=`, its modules copied in for the run and removed after: 5
  rounds, 350 firmware timeouts and aborts, no hang.
- The whole `--suite corrupt` with `0067`: 7.3.8, 79 cases passing and VP8's 4 refused, in two runs
  (the first ended after `mpeg1:dense` with no error, the rest run alone); 6.18.68, 76 passing and
  VP8's 4 refused, 384 firmware timeouts. No hang on either: `known.conf`'s skip of the suite on
  `*-meson64` removed.

## 2026-12-14 — the decode suite through without a reset

- 7.3.8 with `0067`'s module, the whole `--suite decode`: no reset, where 7.3.8 reset twice before
  (MPEG-2 lockstep, MJPEG drain). 49 cases passing, 4 refused, 29 `broken` with no picture: H.264
  4:0:0, 4:2:2 and 10-bit, and sizes past each format's largest, each aborted by the driver, which
  FFmpeg reports only as `capture POLLERR`. A todo.
- 6.18.68 with `0067`, its modules copied in for the run: the whole `--suite decode` through without
  a reset, 49 passing, 12 refused, 21 `broken` with no picture, the same kinds as 7.3.8's. The reset
  during the decode suite is gone on both kernels.

## 2026-12-14 — H.264 not 8-bit 4:2:0 refused at its SPS

- A grey H.264 stream on 7.3.8: taken, the firmware no progress for 2 s, the session aborted; FFmpeg
  saw `capture POLLERR` and no picture, `video.py` called it `broken`.
- `meson-codecs/0068`: the SPS parser reads the chroma format beside the bit depth, and the
  multi-instance codec aborts a stream not 8-bit 4:2:0 at the packet carrying its SPS, logging "past
  the decoder's 8-bit 4:2:0". `video.py`: on `meson`, no picture with such a line in `dmesg` is
  refused.
- 7.3.9 and 6.18.68 by `kexec_once.py --kernel=`, their modules copied in for the run: H.264 4:2:2,
  4:2:2 MBAFF and frame, 4:0:0 and 10-bit, 8 cases, refused, no firmware timeout; the 8-bit 4:2:0
  cases as before.
- The whole `--suite decode` on 7.3.9 with `0068` and `video.py` reading the driver's refusals: 49
  passing, 18 refused (28 "past the decoder" lines), 15 `broken`: 13 with no picture and no such
  line, interlaced H.264 at 68.4 dB and 10-bit HDR HEVC at 60.8 dB as before. No firmware timeout.

## 2026-12-14 — the installed 7.3.7 entered by kexec loads no firmware

- 7.3.7-tvb-meson64 (built 2026-11-30), entered by `kexec_once.py` from a 7.3.9 test kernel: every
  decode fails at once, "Firmware load fail (DMA hang?)", even 1080p H.264; 2,777 such lines in one
  such boot, 70 in another.
- Today's 7.3.9 entered by kexec from that failing 7.3.7, and again from itself: 1080p H.264 5 of 5
  frames, no firmware failure. Rebooted through U-Boot, 7.3.7 decodes 5 of 5 again.
- Results taken on a 7.3.7 entered by kexec from a newer kernel are not evidence about the decoder.

## 2026-12-14 — H.264 with B pictures in lockstep

- mpv's VA decode on 7.3.7 (built 2026-11-30) stalled on a 1080p60 High stream that declares
  `max_num_reorder_frames=2`: 4 packets queued, no picture.
- `video.py --suite lockstep` now sends such a stream too, x264's default B pictures, and awaits
  every picture but the last 2 before each next packet, its parameter sets with the first picture or
  in a packet of their own as a VA driver sends them. The published 6.18.68-1 and today's 7.3.9: 10
  of 10 each way, none late. The holding is not in today's decoder; the VA driver's backend, or the
  older 7.3.7, is the next look, on the VA driver's page.

## 2026-12-14 — MJPEG refused past what it decodes

- Baseline: 6.18.68-1 from its cold boot, today's `meson-vdec.ko` with `0070` in place of its own.
- Before: MJPEG 4:0:0, 4:1:1 and 4:4:4 gave no picture and no reason; past the format's largest,
  1920x1080, a taller image gave no picture and a wider one came out garbage, 17.4 dB at 2048x1080
  and 9.7 dB at 4096x1080 against software, 73.7 dB at 1920x1080.
- `meson-codecs/0070`: each packet's header walked to its frame header; any sampling but 4:2:0 and
  4:2:2 refused ("3 components, sampling 41 11 11"), and a size past the format's largest ("1936
  wide: past the decoder's 1920", "1088 high: past the decoder's 1080").
- `video.py --suite decode --only '^mjpeg'`: 48x48, 1920x1080 and 4:2:2 passing as before;
  3840x2160, 4096x4096, 4:0:0, 4:1:1 and 4:4:4 refused.

## 2026-12-14 — the last decode cases with no reason

- Baseline: 6.18.68-1 from its cold boot, today's `meson-vdec.ko` swapped in.
- VP9 profile 2 at 4096 wide: refused, "VP9 4096 wide: past the decoder's 3840"; `video.py` called
  it `broken` as it checks 10-bit VP9 by frames counted and read no refusal there. Fixed in
  `video.py`.
- 10-bit HEVC at 4096x2304: "Failed to build MMU map: -7" at its first picture; 4096x2160 and
  3840x2304 decode. Its compressed picture needs 4,624 pages, the frame MMU's map holds 4,608.
  `meson-codecs/0071` refuses it at its sequence, naming both.
- HEVC at 5120x2880 came out `flaky`: `video.py` took a case's new kernel lines as those past the
  snapshot's count, and on a box up an hour the ring had dropped old lines, so a refusal was missed
  on one run and seen on the next. It now finds the snapshot's last line instead.

## 2026-12-14 — MJPEG and 10-bit HEVC past the driver's numbers

- Baseline: 6.18.68-1 from its cold boot, test modules swapped in, the installed one put back.
- A debug module with MJPEG's largest picture at 4096x4096 and the HEVC frame MMU map at `0x9000`:
  MJPEG 4:2:0 exact at 1936x1080, 2048x1080 and 2560x1440, 72 to 74 dB, and at 4096x4096; none at
  3840x2160, 4096x2304 or 1920x2160. 10-bit HEVC at 4096x2304: 3 of 3, as at 4096x2160.
- MJPEG heights: 2032 and 2048 decode, 2064, 3072 and 4080 do not, 4096 does. The driver writes
  `(height << 4) | 0x8000`, an 11-bit field: 2048 and 4096 read as 0, 2064 as 16. A second debug
  module writing 0 decodes every 4:2:0 size to 4096x4096, and `cjpeg`'s 4:2:2 at 1920x1080 and
  1920x2160, 53 dB; FFmpeg's own 4:2:2 (`22 12 12`) is refused by `0070`.
- `meson-codecs/0072`: the height below 2048, 0 from there, the format's largest 4096x4096. The
  suite: MJPEG 3840x2160 and 4096x4096 passing, 6000x4000 and 6144x4096 refused, 4096x4112 refused
  ("4112 high: past the decoder's 4096").
- `meson-codecs/0071` reworked: the frame MMU map sized for the format's largest picture at 10 bits,
  not refused past `0x4800`. 6.18.68-1 booted through U-Boot, the module swapped in: 10-bit HEVC at
  4096x2304 decodes, 3 of 3, and `video.py --suite decode` passes it, 55.7 fps; every other HEVC
  case as before, 5120x2880 and 4080x4080 refused.

## 2026-12-15 — the reset under system-wide `perf`: a PMU interrupt storm on CPU 0

- 6.18.68-1, rebooted through U-Boot, owner's word that the M20's recovery is proven.
- `/proc/interrupts`: of the PMU's four lines, SPI 137 (CPU 0's) alone ever fires. Sampling pinned
  to CPU 1 for 2 s: SPI 137 took 100,000 interrupts `armpmu_dispatch_irq` on CPU 0 did not claim,
  "irq 24: nobody cared", the line disabled; CPU 1 got no sample. Sampling on CPU 0: 8,045
  interrupts, 8,045 samples. CPU 1's overflow raises SPI 137 too, which only CPU 0 can clear.
- The two resets of 2026-12-15 were that storm under `perf record -a`, CPU 0 in the handler until
  the soft lockup and panic. Once the line was disabled, later `perf` ran harmlessly, which is why
  neither a 120 s `perf -a` over both encoders and a decode, nor one over a live stream, reset it.
- A `fix` in the GXL base (`kernel-gxl-mainline-6.18`): the PMU with SPI 137 alone, its affinity
  CPU 0. By `kexec_once.py --tree=`: no PMU interrupt, no storm; `perf record -a` 141,174 samples
  over all four CPUs by its clock fallback, CPU 1 pinned 7,506.

## 2026-12-15 — an oversized HEVC stream reaches its refusal

- 6.18.68-1, booted through U-Boot, `meson-vdec` from a local build swapped in by `rmmod`/`insmod`.
- With `0069`–`0072`, HEVC at 5120x2880 is refused in 5 runs of 5 ("5120 luma samples wide"), 8- and
  10-bit. 8-bit HEVC at 6144x3456 ran out of CMA first in 2 runs of 3: `cma_alloc` failed, 5,296
  pages free of 131,072, "dma alloc of size 4718592 failed", then the SPS refusal.
- Why: FFmpeg sizes its OUTPUT buffers for the picture asked, 6144x3456 (16 MB each); the driver
  clamped the picture to 4096x2304 but kept that size. Those, with the CAPTURE buffers of the
  clamped picture, passed `cma=512M`. FFmpeg's "Cannot allocate memory" after a refusal is its own
  code for "can't request capture buffers", not an allocation.
- `0073`: a clamped picture's OUTPUT size scaled by the area it lost. 3 runs of 3 refused at the
  SPS, no CMA failure. Decode suite: 52 of 87 pass; `video.py compare` against the `0067` run:
  nothing worse. Interlaced H.264 (68.4 dB) and HEVC Main10 HDR (60.8 dB) read `broken` on both
  runs.
- 7.3.9 with `0073`, entered by `kexec_once.py --kernel=`: HEVC and Main10 at 6144x3456 and
  5120x2880 refused, at 4096x2304 pass; H.264, VP9, MPEG-2 and MJPEG at 1920x1080 pass.

## 2026-12-15 — MJPEG 4:2:2 as FFmpeg writes it is past the firmware

- FFmpeg's `mjpeg` encoder writes `yuvj422p` as sampling `22 12 12`: luma 2x2, chroma 1x2. `0070`
  refuses it. Let through by a debug patch, on 6.18.68-1 with the module swapped in: 3 pictures at
  1920x1080 against FFmpeg's software decode, Y 5.2 dB, U 4.5, V 4.2: garbage.
- The same pipeline on `cjpeg -sample 2x1,1x1,1x1` (`21 11 11`): Y 74.1 dB. The refusal stays.

## 2026-12-15 — MPEG-4 conceals a damaged picture

- 6.18.68-1, booted through U-Boot. `video.py`'s `conceal` on MPEG-4 at 1920x1080 with the released
  module: 2 pictures of 3, the kernel log clean. The zeroed 4096 bytes fall inside picture 2's data,
  its VOP start code intact; the multi-instance ISR took its `BUFFEROUT_DATA_EMPTY` as a packet of
  headers alone.
- VC-1's repeat of a skipped picture does not fit: it marks the repeat when the packet is queued,
  and a damaged VOP is known only at its interrupt.
- `0074`: on a packet that holds a VOP and decodes to nothing, the newest reference copied into the
  picture's buffer, kept as the next VOP's reference, handed out marked damaged (its timestamp's
  `V4L2_BUF_FLAG_ERROR`, the buffer returned in the error state). 3 pictures of 3; the third
  `flags = 00000040` in `vdec_helpers.c`'s debug line, FFmpeg "corrupt decoded frame", its MD5 the
  second's. Its timestamp is the clean clip's third, 66667 µs, the same as the second: the AVI's
  first two packets carry no pts, as on the released module.
- Decode and conceal suites with `0074`: decode nothing worse than the `0073` run; conceal against
  the released module differs in MPEG-4 alone, `broken` to `pass`. 7.3.9 by
  `kexec_once.py --kernel=`: MPEG-4 decode to 2560x1440 and 2048x2048 as before, `conceal` passes.
- `video.py`'s `conceal` read a stream the driver refuses as `broken`: it now reads the driver's
  refusal as the decode suite does.

## 2026-12-15 — H.264 encode's low-bitrate floor is its mode decision

- 6.18.68-1, `amvenc_avc` swapped by `rmmod`/`insmod`. `testsrc2` 1080p30: QP 45 3028 kbit/s, QP 51
  2973; 2 Mbit/s asked, 3149. Per macroblock 87% sit 3 below the QP asked: the vendor's
  simple-macroblock offsets, up to -3 for a flat one.
- Those offsets off past QP 48: every macroblock at 49 and 51 as asked, the stream 2933 and 3077
  kbit/s, 2 Mbit/s asked 3139. The QP was not what held the size; the patch was dropped.
- A P picture at QP 51 is 5802 I16, 1353 I4, 929 skipped and about 76 inter macroblocks. Static
  `smptebars`: every macroblock skipped, 28 kbit/s at QP 30. libx264 on the host, `testsrc2` at QP
  51: `ultrafast` 1262 kbit/s, `medium` 668.

## 2026-12-15 — a damaged JPEG keeps out of the next picture

- 6.18.68-1. Three 1920x1080 4:2:2 JPEGs (`cjpeg -sample 2x1,1x1,1x1`), the middle one's 4096 bytes
  at a point of its scan zeroed: the firmware reads on past the packet and its 4 KiB of padding for
  the blocks it still lacks, into the third, which is lost. Alone, the damaged one gives no picture.
- Padding behind each packet, by a debug kernel entered with `kexec_once.py`: 64 KiB keeps the third
  at 10%, 50% and 90%; 16 KiB loses it at 10% (1.1 bytes per block-group left) and keeps it at 50%;
  32 KiB keeps it at 2%, the worst. So 0.5 to 1.1 bytes a block of zeros are read.
- `0075`: a byte of zeros per block of the picture behind its packet, where the buffer has room.
  4:2:2 and FFmpeg's 4:2:0, damage at 2%, 10% and 50%: 3 pictures each, the JPEGs either side exact
  (74.1 and 74.6 dB). Decode as before, 1080p 80 fps, 4096x4096 passing; `conceal` on 4:2:2 now
  passes. 7.3.9 by `kexec_once.py --kernel=`: the same.
- A module swap of a `TVB_BUILD_DEBUG=1` build no longer loads into the release kernel, whose
  release it does not share: a debug build is tested by kexec into its own kernel.

## 2026-12-15 — H.264 encode declares the colour range

- Stock Android's `libOmxVideo.so` (vendor partition of `backup/h96max-m20-stock.img.xz`) rewrites
  the H.264 SPS's VUI in userspace: `hacked: sps.vui.video_full_range_flag`,
  `video_signal_type_present_flag`, `colour_primaries`, `transfer_characteristics`. Its HEVC encoder
  passes colour aspects as encoder parameters (`updateColorAspectsInfo`). The vendor kernel writes
  no VUI.
- `0076`: the OUTPUT format's colorimetry kept, and a VUI of the video signal type written behind
  the microcode's SPS fields. By `v4l2-ctl` streaming 30 NV12 pictures, 6.18.68-1 with `amvenc_avc`
  swapped, and 7.3.9 by `kexec_once.py`, alike, `ffprobe` range, matrix, transfer, primaries:
  default `tv,bt709,bt709,bt709`; Rec. 709 full range `pc,bt709,...`; SMPTE 170M
  `tv,smpte170m,bt709,smpte170m`; BT.2020 PQ `tv,bt2020nc,smpte2084,bt2020`; every stream decoded,
  30 of 30. FFmpeg's `h264_v4l2m2m` sets no colorimetry on the OUTPUT format, so through it the
  default, limited BT.709, is declared.
- HEVC through `v4l2-ctl`: `tv,unknown,unknown,unknown` whatever was asked, full range included: no
  VUI, FFmpeg's default read.

## 2026-12-15 — HEVC encode declares the colour range

- `0077`: the OUTPUT format's colorimetry kept, and an IDR's SPS rewritten with a VUI of the video
  signal type, the bytes behind it moved up. The firmware's own VUI registers are unknown here.
- `v4l2-ctl`, 30 NV12 pictures, 6.18.68-1 with `amvenc_hevc` swapped and 7.3.9 by `kexec_once.py`,
  alike: default `tv,bt709,bt709,bt709`; Rec. 709 full range `pc,...`; SMPTE 170M
  `tv,smpte170m,bt709,smpte170m`; BT.2020 PQ `tv,bt2020nc,smpte2084,bt2020`; 30 of 30 decoded.
  FFmpeg 4 s with an IDR every 30: every SPS with its VUI, 120 of 120 decoded.
- `video.py`'s encode suite, whose check reads the range from the stream since `1a48477`, both
  encoders: H.264 to 1920x1080 and HEVC to 4096x2304 pass on both kernels.
- 7.3 numbers the encoders' nodes otherwise (H.264 `video0`, HEVC `video2`): a test names a node by
  its driver, not its number.

## 2026-12-15 — CEC remote keys as input events

- `CONFIG_MEDIA_CEC_RC` needs `RC_CORE` built in where `CEC_CORE` is, and `meson64`'s `CEC_CORE` is
  built in: `meson64.fragment` sets `RC_CORE=y` and `MEDIA_CEC_RC=y`, for both kernels.
- A `TVB_BUILD_DEBUG=1` build of each, entered by `kexec_once.py`: "Registered IR keymap rc-cec",
  `rc0` `meson_ao_cec` with its input device, on 6.18.68 and 7.3.9. A key press needs a TV.

## 2026-12-15 — the Mali's slow fragment jobs: a scanout, not a kexec or a regression

- Through U-Boot on 6.18.68-1, glmark2 `--off-screen` scored 77, fragment jobs 5.3 ms: the "after a
  kexec" figure, without one. The Mali counts 743.9 MHz (`meson-clk-msr`).
- Not Mesa: the local build, our `+tvb4` and Debian's, each loaded through `LD_LIBRARY_PATH` and
  shown by `GL_VERSION`, all scored 76–77. Not the decoders (unloaded), runtime PM (`control=on`),
  devfreq (`performance`), or `0014` (6.18.68 built without it: 54 fps on `cel`).
- 6.18.66-1 through U-Boot: `cel` 145 fps, full suite 232; 6.18.67-1: `cel` 145 fps. Their
  `simpledrm` is a module that stays bound beside `meson-drm`; 6.18.68 builds it in and lets it go
  (`ebcee32`). Unbinding it on 6.18.67: 54 fps. Bound again, `strace` shows glmark2 opening `card1`,
  `simpledrm`'s, whose connector nothing scans out: 136 fps.
- So the fast runs drew to a screen no one scans; a kexec gets no U-Boot framebuffer, so it always
  drew to `meson-drm`'s 1080p60. Blanking `fb0` changes nothing: glmark2's own scanout is the load.
- Wrong, corrected the same night: under a synthetic 1080p60 EDID, the desktop stopped, the CRTC
  reads `enable=0` six seconds into glmark2's `cel` run, still 54 fps; so the gap is not that
  scanout. Under the ladder EDID, 4K60 first, the CRTC is active: 17 fps.
- The vendor raises the display, not the GPU: `osd_hw.c` sets each OSD's FIFO request urgent and
  writes 0xffff to 0x27c2 (`osd_set_basic_urgent`).
- Left: why rendering through `meson-drm`'s card runs at a third of `simpledrm`'s.
- Not software rendering: the M20 has no `simpledrm_dri.so`, yet the fast runs were the Mali.
  `MESA_LOADER_DRIVER_OVERRIDE=kms_swrast` on `meson-drm`'s card gives `softpipe`, `cel` at 1 fps;
  the Mali gives 31 with labwc and Sunshine up (6.18.68-1, 2026-12-15).
- devfreq pinned (`max_freq`, then `min_freq`, 744000000) reads `cur_freq` 744000000 under load, and
  the clock tree's `mali` 744000000: the Mali reaches its top step.
- Not the Mali either: glmark2's drm backend paces itself by the display even off-screen. `cel` runs
  31 fps at 800x600 and at 64x64 alike, labwc up on a 2256x1504 60 Hz CRTC; `simpledrm`'s card has
  no vblank, so its runs went unpaced. A Python `ctypes` client drawing one fragment-heavy 1080p
  quad into an FBO through GBM, `glFinish` each: 45.1 ms on `card0` (kmsro) and 45.2 on
  `renderD128`, twice each. Item deleted; glmark2's drm scores on this box measure pacing, not the
  GPU.

## 2026-12-15 — MPEG-2 after the Mali: one raster line

- The box after labwc's GLES, 6.18.68-1, uptime 2 h: `mpeg2.mpg` through `mpeg2_v4l2m2m` 44.9 dB
  against FFmpeg's own decode.
- Luma against the reference, past ±16: one run a picture, row 11 from column 128, up to 320 pixels,
  every value 0; the rest ±1–2 along edges, IDCT rounding. Five decodes of picture 0: the same run
  each time.
- Every damaged picture of the 30, I, P and B alike, has its run inside row 11, columns 128–448;
  buffers reused keep 0 there, so the line is never written. `mpeg2-interlaced.mpg` (640x360) the
  same; `mpeg2-odd.mpg` (642x362) clean.
- `memcheck.py`: 700 MiB, five patterns, two passes, nothing differing: the CPU's memory is sound.
- Not the power domains: the S905L3 is GXL, and its Mali has none in `meson-ee-pwrc`.
- `testsrc2` MPEG-2 clips by width, same state: 320x180, 576x324 and 640x360 each lose the luma
  bytes from 7168 on (rows 22, 12, 11), up to 320; 640x480, 720x404, 1280x720 and 1920x1080 clean;
  704x396 has other damage, scattered blocks late in the clip. The damaged pictures are the same
  each run: 0–2 and 16–23 of 30, not 3–15.
- Not a physical address: holding 1, 4 or 16 MiB of the CMA pool the decoder allocates from
  (`/dev/dma_heap/default_cma_region`) leaves the damage where it was.
- Not a buffer: `vb2:vb2_dqbuf` gives each picture's CAPTURE index (`vb2_v4l2_*` events never fire
  on this path). Buffer 0 is damaged in pictures 0, 16 and 21 and clean in 7 and 12; 2 and 3 alike.
  The damage follows the picture, at the same luma byte whatever the width.
- What sets it, from fresh boots of 6.18.68-1 with `greetd` off, 15 runs 1.5 s apart each, then the
  320x180, 576x324 and 640x360 clips:

  | Load                                                             | Decoder after   |
  | ---------------------------------------------------------------- | --------------- |
  | none                                                             | clean           |
  | `gpuprobe.py` on `renderD128`, then on `card0`: GPU only         | clean, both     |
  | `modetest` 1024x768 on HDMI, a dumb buffer: modesets only        | clean           |
  | `glmark2-es2-drm` `cel` 1 s, a modeset and GBM surfaces each run | damaged, 2 of 3 |

  One glmark2 batch ran with the connector unforced, 7 of 15 finding no connector, and damaged; of
  the two with it forced, the first left it clean, the second damaged.

- Not scanout: the desktop session's headless labwc (`WLR_BACKENDS=headless`, GLES on lima, nothing
  scanned out) took it from 68.0 to 33.2 dB from a fresh boot. What glmark2 and labwc do that
  `gpuprobe.py` (one context, one FBO, one draw a frame) does not: GBM surfaces and their buffers
  kept and reused, dma-buf exports, many short jobs.
- Mesh off-screen (`renderD128`, 45 runs) and surface with depth (`card0`, 45) left it clean;
  surface with mesh set it after 30, and the next 15 cleared it again. Not sticky: the damage comes
  and goes within one boot.
- The cause, by kprobes on `amvdec_write_dos` (the workspace, CC and swap registers) and
  `meson_canvas_config` over six decodes with GPU runs between: every damaged decode had its 256 KiB
  workspace at 0x5b400000 with the first CAPTURE luma at 0x5b440000, right after it; every clean one
  had the workspace at 0x5a3c0000. The damage is workspace + 0x41c00, width / 2 bytes (160, 288, 320
  for 320, 576, 640): the firmware writes 8 bytes a macroblock column past the 256 KiB
  `codec_mpeg12_multi` allocates. Whatever follows the workspace takes those writes; the GPU only
  moves the CMA layout.
- The vendor's `vmpeg12_multi.c` also allocates 256 KiB (`WORKSPACE_SIZE`, "swap&ccbuf&matirx&MV")
  but from its 32 MiB `codec_mm` pool, where the spill lands in its own memory.
- Measured with a test module: the workspace 1 MiB, the CC buffer 8 KiB and the swap 64 KiB, each
  filled with 0xa5 past its used size at the session's start and read back at its stop. The last
  byte written past 256 KiB, by width: 320x180 0x41ca0, 576x324 0x41d20, 640x360 and 640x480
  0x41d40, 642x362 0x41d48, 704x396 0x41d60, 720x404 0x41d68, 1280x720 0x41e80, 1920x1080 0x41fc0,
  4080x2160 0x423f8: 0x41c00 + 8 bytes a macroblock column. The CC and swap buffers are never
  written past their size.
- `0081` sizes the workspace 0x41c00 + 8 x 256 columns (the 4096-pixel width the decoder accepts).
  Its module in the running 6.18.68: eight traced 640x360 decodes with GPU runs between, the
  workspace at 0x5b400000 each time and no CAPTURE plane in the 12 KiB past its old end, all exact;
  every clip 320x180 to 4080x2160 exact but 704x396, which is damaged the same on a fresh boot
  without `0081` (its own Low item). 7.3.9 builds with it; not yet run there.
- `modetest` needs the CRTC's id (43 here) or none; with a wrong one it fails silently.
- `0081` on 7.3.9: the local `meson64-next` build installed (the menu's default set back to
  6.18.68's label) and entered by `kexec_once.py`. The traced loop reset the box twice: after five
  clean rounds the first time, in round 8's GLES runs the second, with `dmesg -w` streamed to the
  host and a marker before each step; nothing after the marker. Each reset came back on 6.18.68 by
  the menu's default.
- Split on 7.3.9, each from a fresh boot but one: 30 min of the GLES runs alone and 30 min of the
  decodes alone (106, none damaged) stayed up. The combined loop without `0081` (once late in a
  boot, once fresh), with a 1 MiB guard workspace (fresh) and with `0081` again (fresh): no reset.
  So 2 resets in 6 combined runs, not tied to `0081`. The guard module on 7.3.9: the firmware's last
  write at 0x41ca0, 0x41d40, 0x41fc0 and 0x423f8 for 320, 640, 1920 and 4080 wide, as on 6.18.
- After `printf on` to the connector's `status`, an EDID written to `edid_override` shows in its
  modes only after a connector query (`modetest -c`).

## 2026-12-15 — H.264 slices on the multi-instance microcode

- Found by the desktop session's VA suite, which then hung the box: on 6.18.68-1 `h264_v4l2m2m` on
  `h264-slices.mp4` (x264 `slices=4`, 640x360) gives the first picture, then
  `unable to begin H.264 picture: -22 (active=0 first_mb=480)` for every other. Since `0dfb6d2`
  (2026-12-10) put H.264 on the multi-instance microcode; the VA report of 2026-12-05 predates it.
- The DPB status register by kprobe: a fresh job takes each slice (0x11, 0xf2, 0x1, 0xf3 or 0xf1),
  then 0x2; each job after a context switch raises a data request (0x12) after slice 0.
- A probe module logging each status's `VIFF_BIT_CNT` and VLD pointers, loaded into the running
  kernel (a `-debug` kernel kexec'd from 6.18.68 never booted; the watchdog reset it): the second
  job's 4327-byte chunk began with 1833 bits, the read pointer 4104 bytes past the first payload's
  end, through its 4096 bytes of padding.
- `0078` gives the firmware the bytes from where it reads to the chunk's end. Its module in the
  running 6.18.68: `h264-slices`, `h264-high` and `h264-baseline` each 30 of 30 bit-exact against
  FFmpeg's software decode; `video.py` decode, drain, lockstep and conceal for H.264 pass but
  `h264i`, which fails as its todo says (68.42 dB, no concealed picture). 7.3.9 builds with it.
- The VA driver's black last pictures: at the drain a picture waits for a free CAPTURE buffer, and a
  queued buffer resumed it only once two were free, a new job's check. `0079` resumes it on one.
  With it and the desktop session's driver giving one back before STOP: the waiting picture resumes,
  the next then waits (`h264-baseline` through VA 16.3 to 18.1 dB, `h264-high` 14.1 still). The
  decoder takes 11 of the client's 24 buffers; the rest go unused. H.264's decode, drain, lockstep
  and conceal suites with `0079` as before, `h264i` alone failing as its todo says.
- `0080` ends an H.264 stall at 400 ms without progress, not 2 s; the vendor's `vmh264` ends one
  near 200 ms. With it in the running 6.18.68: `video.py`'s H.264 decode (every size to 4K), conceal
  and corrupt suites pass, 70 stalls, all on damaged streams. The VA suite: 16 FAIL, against 24 on
  the stock module that morning; HEVC 79.5 fps (78.9 on stock). `va.decode.h264-switch` failed once
  in that run (10.2 dB) and decoded 90 of 90 identical alone on both modules.
- A second VA suite run in a boot that had seen module swaps left the HEVC core unusable: every HEVC
  and VP9 session aborted with nothing else logged, `meson_vdec` reloaded or not; a reboot cleared
  it. Not reproduced since.
- Tried and dropped: a 200 ms limit for a stall in the header search (the vendor's), 400 ms kept
  mid-picture. `video.py`'s H.264 suites passed (27 stalls at 200 ms, 43 at 400), but in the VA
  suite with the desktop stopped 17 of `h264-high`'s 20 damaged streams still ran over 3.5 s,
  against 15 at 400 ms; shorter stalls alone don't bring a damaged stream within it.
- The first run of that suite had labwc and Sunshine up: every codec about 15% slower, `h264-odd`
  38.1 dB and MPEG-2 a worst 32.7; with them stopped, 30 of 30 identical and 66.4.
- `0040` and VC-1's conformance: the patch changes `vdec/codec_vp9.c` alone, and VC-1 decodes
  through `codec_vc1.c`, which calls nothing in it, so it cannot change VC-1. The todo closed by the
  diff.

## 2026-12-15 — the HEVC core stuck again, in a VA soak

- The VA suite back to back from the host (`va_driver.py --family meson-gxl`), `greetd` stopped
  (Sunshine stayed up, the user service outliving it), `meson_vdec` reloaded after each run, then a
  1280x720 HEVC clip through `hevc_v4l2m2m`: runs 1 to 3 (27 min each) left the box up and the clip
  30 of 30 frames; after run 4, at 1 h 52 min, 0 frames.
- FFmpeg: `capture buffer[14] initialization (Input/output error)`; `CmaFree` 464744 kB of 524288,
  so not memory: every HEVC session is aborted as it starts. MPEG-2 decodes 30 of 30.
- By kprobes: `amvdec_abort` from `vdec_threaded_isr`; `codec_hevc_start` and the workspace setup
  return 0, then `codec_hevc_process_segment_header` returns -22: the firmware's RPM parameters fail
  its checks.
- Reloading `meson_vdec`, with and without Sunshine running, changes nothing, as in the first
  sighting.
- Every DOS write and read of the stuck session (1170 events, to the abort) against the same clip's
  first 1151 after a reboot, by kprobes on `amvdec_write_dos` and `amvdec_read_dos`: every read
  returned the same value; only the DMA addresses differ (the stream buffer at 0x5cb00000 stuck,
  0x5b000000 after the reboot). The registers are not stuck: what the firmware reads from memory is.
- The soak ran the released 6.18.68-1, without `0081`: every MPEG-2 session in the suite wrote up to
  960 bytes past its workspace. Next: the same soak with `0081`'s module; and, stuck again, a CMA
  hold to move the HEVC buffers.
- The same soak with `0081`'s module (today's tree over 6.18.68): runs of 18 and 1 min (a network
  drop took both SSH links, the box up), then five full runs, 2 h 35 min of suite in all: HEVC 30 of
  30 after each, no reset, 13 to 17 FAIL a run. Against the released module's stuck core after 1 h
  52 min, one soak each.
- A reset 98 s into that module's first run, before the soak proper, left no log (the journal is in
  RAM); the module file, copied over seconds before, read back as zeros after it.

## 2026-12-16 — An aborted H.264 session's reset, its log kept

- Baseline: `6.18.68-1` (built 2026-12-14) from a cold boot, its own `meson_vdec`; the desktop
  session's local labwc, Mesa, wlroots and Sunshine, and a local `tvb-va-driver`.
- The VA suite back to back, `dmesg -w` streamed to the host over SSH. The box reset 263 s into the
  first run, 4 h after boot, as the suite left `vc1-main-multires` for the damaged-clip cases.
- The log's last 31 s: three `H.264 firmware made no progress for 2000 ms` (status 0x83, mpc 0x41,
  0x61, 0x44 and 0x46 across them), each `Aborting decoding session!`; after the second and third,
  `VDEC1 deblock pipeline stuck, reset` and `motion-compensation pipeline stuck, reset`, the third
  also `picture write pipeline stuck`. Nothing after the third abort: no oops, no lockup.
- Back on its own a minute later, on 6.18.68; `/sys/fs/pstore` empty, as after the 7.3.9 resets,
  though the tree gives ramoops a 32 KiB console region.
- The suite's damaged H.264 clips alone, on the box after the reset: 13 clips × 4 damage kinds × 5
  seeds through VA, each marked in the kernel log, 40 min. 161 stalls, 206 pipeline resets, no
  reset. The pipeline resets come from a session's clean teardown before the stall; a stalled
  session's teardown skips them (`hardware_stalled`, imported code) and powers VDEC1 off anyway.
  Draining after a stall too, as the vendor's `amvdec_pg_enable(false)` does on every power-off, is
  a candidate, not a fix: 161 such teardowns here passed without one.

## 2026-12-16 — RAM keeps nothing across a reset

- 6.18.68-1's config has `PSTORE_RAM` but not `PSTORE_CONSOLE`: ramoops keeps a panic's or oops's
  log, never the console. So an empty `/sys/fs/pstore` after a silent reset was never evidence.
- A marker in the log, then `sysrq c`: the panic reboots through the firmware after `kernel.panic`
  10 s; `/sys/fs/pstore` empty after it. The firmware's reset loses the ramoops region at
  `0x7400000`, so a persistent trace buffer cannot be read back on this box either.
- The deliberate watchdog reset could not run: systemd holds `/dev/watchdog` (`RuntimeWatchdogUSec`
  80 s).

## 2026-12-16 — A fifth reset, in the plain H.264 cases

- Another session's VA suite run on 6.18.68-1, the released `meson_vdec`, lost the box between 16:26
  and 16:35 UTC, after `va.decode.h264-high`, `h264-main-cavlc` and `h264-baseline` passed. At 16:29
  the box was 2 min up. The journal is kept in RAM, so nothing survived.
- The suite's next case is `h264-slices` (x264 `slices=4`, `-bf 3`), which this module decodes to
  6.3 dB through aborted sessions. The reset at 13:04 came in the damaged-clip cases: both amid
  H.264 aborts.

## 2026-12-16 — The sixth reset, its log kept: `h264-recover` again

- The same soak, the VA driver from HEAD, 6.18.68-1 and its own `meson_vdec`, from 16 min after
  boot: runs 1 to 3 whole (20 to 22 FAILs each, the released module's usual), 17 691 stalls and
  aborts logged. Reset 1074 s into run 4, at 18:16 UTC, 1 h 50 min in.
- The suite was in `va.damage.h264-recover`, the case the 13:04 reset was in. The log's end: VDEC1
  pipelines reset as stuck at each clean teardown, every 10 s; then
  `H.264 firmware made no progress for 2000 ms` (status 0x83, mpc 0x4a),
  `Aborting decoding session!`, and nothing more.
- Both logged resets end on a stalled session's abort, whose teardown skips the pipeline drain
  (`hardware_stalled`) before VDEC1 is isolated and powered off.
- `0082` (a stalled session's teardown drains VDEC1's pipelines too) built into 6.18.68's
  `meson-vdec.ko`, over today's `0078` to `0081`, loaded 22 min after a cold boot; the same soak, up
  to 6 h, started 18:45 UTC. Two resets in 6 h 30 min of the suite without it.
- The `0082` soak: 15 whole suite runs, 6 h 15 min, no reset; 946 stalls and aborts logged, against
  the released module's 20 000 in 1 h 50 min, as `0080` ends a stall at 400 ms. Before it, two
  resets in 6.5 suite-hours. Committed to 6.18's series.
- A seventh reset, on the released module, in another session's VA suite run 40 min after a cold
  boot (about 01:07 UTC): the last case done was `va.damage.jpeg`, and the next, which never
  reported, is `va.damage.h264-recover`. Three resets in that case now, none in 6 h with `0082`.
- An eighth, about 01:13 UTC, 3 min into a suite run after a cold boot, on the released module with
  a VA driver build using the contiguous heap: right after `va.decode.vc1-main-multires`, so in the
  damage stage's first clip, `h264-high`. Every logged or placed reset is in a damaged-H.264 case.

## 2026-12-17 — `0082` does not hold

- Another session, `0082`'s module insmodded right after a cold boot, the VA suite once per boot:
  reset about 3 min in after `va.decode.h264-mbaff` (decode stage, before any damaged clip), and
  again after `va.damage.jpeg`, before `h264-recover`. No panic or oops in the journal either time.
- My 6 h soak with `0082` had loaded it 22 min after boot; the resets without it came at 1 h 50 min
  and about 4 h, while these came minutes after a fresh boot. `0082`'s message no longer claims the
  fix; it stays, as the vendor's own teardown.

## 2026-12-17 — The teardown step it hangs at

- `0082`'s module, a fresh boot, loaded at 35 s: reset 90 s into the suite, the log ending on an
  H.264 stall (400 ms, VIFIFO level 2) and its abort, on a clean clip.
- A debug module logging each VDEC1 teardown step (`dev_emerg`), a fresh boot: reset 173 s in, after
  a clean VC-1 case's teardown (`stalled=0`). The last steps streamed: drained, DMC closed, the
  `DOS_SW_RESET0` bits 11 and 12 pulse; "isolated" never came. So it is no H.264 stall, nor the
  pipelines: the box hangs at that pulse or the isolation after it.
- The vendor's `pm_vdec_legacy_power_off` for VDEC1 isolates, powers the memories down, stops the
  clock and powers off; it pulses no reset. Power-on resets the block whole (`0xfffffffc`). Next:
  the same module without the pulse, three fresh boots of 50 min each.

## 2026-12-17 — The clock across VDEC1's power transitions

- The debug module paced 100 ms after each step: two suite runs from a fresh boot, no reset. So a
  race between steps, not one bad write.
- The vendor's `pm_vdec_legacy_power_on` powers the domain, waits 10 µs, then starts the clock;
  `pm_vdec_legacy_power_off` stops the clock before powering down, with no reset pulse. Ours started
  the clock first and stopped it last, the clock running across both transitions.
- `0083` follows the vendor's order (checked in the binary: `vdec_1_start` calls
  `regmap_update_bits` and `usleep_range` before `clk_prepare`). As a `-debug` kernel by
  `kexec_once.py` after a reboot through the firmware, three cycles of 50 min, 384 stalls and
  aborts: no reset. Without it, four fresh boots of four reset within 3.5 min.
- `0082` and `0083` on `meson64-next` 7.3.9, by `kexec_once.py` after a reboot through the firmware:
  three cycles of 50 min (seven suite runs, 2 h 55 min), no reset.

## 2026-12-17 — simpledrm built in on the released kernel

- 6.18.68-1 (2026-12-14, after `ebcee32`): `CONFIG_DRM_SIMPLEDRM=y`, and `/sys/class/drm` holds
  `card0` meson-drm and `card1` lima alone, no second display card. 7.3.9's build of today has it
  built in too. The item is closed.

## 2026-12-17 — Damaged H.264 through VA: the time is in the client's waits

- A 200 ms stall limit in `0080` again: the worklog already had it tried and dropped (17 of 20 over
  3.5 s, against 15 at 400 ms). Reverted before any commit.
- HEAD's module, the suite's `h264-high` clip damaged as the check does, through VA: `header0` 4.73
  s and 0 pictures, `header1` 9.53 s (one abort, status 0x21), `sparse0` 17.97 s, `sparse2` 9.52 s,
  `sparse3` 17.98 s and 29 pictures; clean 0.57 s. No stall logged in any.
- The steps of about 4.6 s match the VA driver's `m2m_sync`: a picture not out within its wait, a
  drain (`SYNC_WAIT_MS` 1000) and a new session, repeated. So the decoder holds or drops damaged
  pictures without a word.
- `v4l2` tracepoints over `header0` through VA: 8 `v4l2_qbuf` on OUTPUT (timestamps 2000 to 9000),
  no CAPTURE queued, no `v4l2_dqbuf` at all in 4.7 s. The damaged first packet held the SPS, so no
  source change came; and the input queued was never consumed or returned.
- kprobes over `header0`: `can_queue_input` 1 for the first packet, then 0 on every retry while
  `has_pending_job` is 1; `codec_h264_multi_watchdog_work` never runs. `input_queued` sets
  `input_pending` but arms the watchdog only if the firmware already waits for input.
- Armed there unconditionally (a debug build, not kept): `header0` 5.62 s, `header1` 18.02 s, sparse
  15.6 to 16.7 s, each with aborts logged. The abort hands the cost to the client's reopen.
- A debug build that skips a chunk stuck before any SPS (no abort) and drops later packets with no
  SPS until configured: it does both (`header0`: one chunk skipped, seven packets dropped), but the
  times stay (`header0` 4.72 to 5.57 s, sparse 17.7 to 17.9 s). With the stream configured, a
  mid-stream stall still aborts, by design, and the client's reopen costs the seconds. Not kept; the
  item moves to the VA driver.

## 2026-12-17 — H.264 decodes into any CAPTURE buffer

- `codec_h264_multi_get_buffer` took only a buffer whose index was a DPB position, below
  `capture_buf_count` (11), so a VA client's other 13 of 24 never decoded, and one holding surfaces
  starved the decoder. HEAD's VA suite runs each failed one to three H.264 decodes, a different set
  each time (`h264-high`, `refs`, `weighted`, `mbaff`, `main-cavlc`, `switch`).
- `0084`: a picture takes the lowest free position and any free buffer, the position's `ANC` canvas
  register pointed at that buffer's canvas (each buffer's own value kept from setup), the mapping
  kept in `fw_idx_to_vb2_idx` and `canvas_values` for the restore after a context switch. A buffer
  is free only while no position holding a reference or the current picture maps to it.
- Two whole VA suite runs on a debug kernel with it: every H.264 decode case identical to software,
  through VA and GStreamer, both runs; 13 FAILs, the same set, all outside H.264 decode.
- `0084` on `meson64-next` 7.3.9 by `kexec_once.py`: one whole VA suite run, every H.264 decode
  identical through VA and GStreamer. 15 FAILs, two past 6.18's: `va.gstreamer.hevc-main` and
  `va.speed` (`ffmpeg.hevc` 70.7 fps against the 6.18 run's 79.3). Both HEVC, which `0084` does not
  touch: 7.3's against 6.18's, to look at on their own.
- `va.decode.h264-refs` (x264 `-refs 6 -bf 3`): with `0084`, 30 of 30 identical through VA and
  GStreamer in all three runs (two on 6.18.68, one on 7.3.9); without it, failed in two of five HEAD
  runs. The 11-buffer limit was it; the item is closed.

## 2026-12-17 — 7.3.9's MPEG-2 and GLES loop with `0083`

- 7.3.9 `meson64-next` with `0083` and `0084`, entered by `kexec_once.py` after a reboot through the
  firmware, each run 8 rounds of the 640x360 MPEG-2 decode and 15 `gpuprobe.py` surface mesh runs,
  the kernel log streamed to the host: 6 of 6 runs done, 711 to 713 s each, no reset, no oops.
  Before `0083` the same loop reset the box 2 times in 6 (2026-12-15). Six clean runs by chance at
  that rate is 9 %: six more follow.
- Six more runs the same way: 6 of 6 done, 710 to 714 s, no reset, no oops. 12 clean runs where the
  rate before `0083` predicts four resets; by chance 0.8 %. The resets were VDEC1's clock running
  across its power transitions, as with 6.18's H.264 resets; the item is closed.

## 2026-12-17 — a silent reset during a VC-1 decode on 6.18.68-1

- The released 6.18.68-1, rebooted through the firmware at 20:31 UTC, no `0083`: `vc1_v4l2m2m` on
  FATE's `ilaced_twomv` ran past 120 s, and the box came back at 21:05:41 with nothing in the
  journal. Not power: the 3518D on the same strip port stayed up from 19:06; no session rebooted it.
  The same decode right after, the kernel log streamed: 13 of 13 pictures exact, no reset.
- VC-1 runs on VDEC1, whose clock `0083` keeps off across its power transitions; the release lacks
  it. Next: the next release's kernel through the same VC-1 decodes, before calling it gone.

## 2026-12-18 — single-plane NV12 for Chromium's V4L2 decoder

- `meson-codecs/0085`: single-plane NV12 reports the coded height,
  `ALIGN(height, canvas_height_align ?: 64)`, where `set_canvas_nv12` puts chroma; COMPOSE keeps the
  visible height. `0086`: GXLX2 H.264 offers NV12 beside NV12M. Drafted by the desktop session.
- 6.18.68 debug by `kexec_once.py`: with H.264 set, `/dev/video2` lists NM12 and NV12. The VA suite:
  13 FAILs, the baseline's set, `vc1-ap` 60 of 60 exact. One earlier run's `vc1-ap` at 13.5 dB (with
  the first `0085`, whose S_FMT mapping was not yet NV12-only) did not recur.
- Chromium 156's `V4L2StatefulVideoDecoder` (`PreferV4L2VideoAcceleration`) on it: H.264 1080p60 10
  of 10 plays at 59.7-60 decoded a second, 0 of 10 before; H.264 4K30 picks a format in 10 of 10.
- The released 6.18.68-1 went down in the same suite after `h264-baseline`, back by a power cycle:
  it lacks `0083` and `0084`.

## 2026-12-18 — the translated tree: CMA, the critical trip, the DDC

- The GXL defaults now carry mainline's critical trip, 110 °C, which the patch had set by hand, and
  a 512 MiB CMA pool, the size `cma=512M` sets. A fresh translation also brings two changes from
  upstream's dtsi: `secure-monitor` on `ao-secure` and a disabled `audin`.
- `hdmi-connector` now takes the DDC: the vendor's `hdmitx_ddc` state becomes an `i2c-gpio` bus. The
  patch's three DDC hunks are gone, along with the GPIO pin group they added.
- First test: a kexec into the tree on `6.18.68-tvb-meson64`, from the default. `CmaTotal` was
  524288 kB, and `i2c-ddc` was up on GPIO 17 and 18. The mux bits read clear, but that proves
  nothing: the default's tree had already switched the pins before the kexec.
- Second test: the tree booted once through U-Boot as `/usr/lib/tvb/board.dtb`. Periphs mux register
  6 read `0x8000003f`, both DDC bits clear, and the kernel errors were the default's. The released
  tree was then put back.
- The sink attached reads `connected`, but even dw-hdmi reads no EDID from it; 0x50 and 0x37 refuse
  on both trees. The EDID through the bus waits on a sink that answers DDC.
- A kexec into the prototype tree (`dtx translate`, no `board.patch`) left the box unreachable for
  15 minutes, with no trial-guard reboot. Strip port 1 was cycled once both sessions cleared the
  3518D. pstore was empty after the cut.

## 2026-12-18 — the tree's 2 GiB and GPIOX_17, probed

- Baseline: 6.18.68-tvb-meson64, the box's installed tree, each probe that tree with one value
  changed, entered by `kexec_once.py --tree`, then installed and booted cold from strip port 1.
- `memory@0` without `reg`: three kexecs, `MemTotal` 1968696 kB each, as the default boot. The live
  `reg` is `0x7fe5b000`, U-Boot's own, not the tree's `0x80000000`: U-Boot overwrites it, and
  `kexec_once.py` copies the running one. No record of a reset blamed on the RAM size was found; the
  line came with the translation (2026-11-13) and goes.
- The kexecs above prove nothing about memory: `kexec_once.py` hands on the running tree's `reg`.
  Through U-Boot: a reboot on the tree holding `0x80000000` came up with `0x7fe5b000`; a reboot on
  the tree without `reg` came up with `0x7fe5b000` and `MemTotal` 1968696 kB, Wi-Fi and `hci0` up.
  U-Boot writes the node whatever the tree says.
  `stress-ng --vm 4 --vm-bytes 85% --vm-method all --verify`, 20 minutes over 1.3 GB: 4 passed, 0
  failed, nothing in `dmesg`.
- `sdio-pwrseq` without GPIOX_17: ten kexecs and two cold boots, Wi-Fi associated and `hci0`
  `UP RUNNING` on each. GPIOX_17 reads as an input pulled down, so low: on this board it is not the
  Bluetooth enable the factory's `bt-dev` node names. It goes.

## 2026-12-19 — the HDMI sound card keeps the SoC tree's name

- `hdmi-audio.rules` and `hdmi-audio.conf` find the card by its driver, `gx-sound-card`, not by the
  id `H96MAXM20`; the patch no longer renames the card, which is `GXLX2-HDMI`, id `GXLX2HDMI`.
- Baseline: 6.18.68-tvb-meson64, the box's tree with only the card's `model` changed, entered by
  `kexec_once.py --tree`, the two files installed by hand. After boot `AIU HDMI CTRL SRC` reads I2S.
  Set to DISABLED, `systemctl restart alsa-restore` brings back I2S; set to DISABLED again,
  `udevadm trigger --action=add` on `controlC0` brings back I2S.

## 2026-12-19 — LibreELEC's `amvdec` beside `meson-codecs`

- Baseline, `meson64-next` 7.3.9 by `kexec_once.py` from 6.18.68: `video.py --engine meson`, the
  decoder suites. H.264 to 3840x2160 at 24.5 fps, HEVC to 4096x2304 at 51.6, VP9 to 3840x2160 at
  73.3, MPEG-2 to 4000x2250, MPEG-4 to 2048x2048, MJPEG to 4096x4096.
- Trial `7.3.9-tvb-amvdec`: the same series without `meson-codecs`, staging's decoder removed by
  hand (`0139` deletes the files as LibreELEC's earlier patches left them), LibreELEC's
  `0140`–`0151`, `0155`, `0229`. Without `0140`–`0144`, its own uAPI, the driver does not compile.
- Entered by `kexec_once.py --kernel=` from 6.18.68: `meson_amvdec` binds `video0` with
  `/dev/media0`. Output formats `S264`, `S265`, `MG2S`, `SVC1`; capture `NM12` only. No VP9.
- `video.py --engine sunxi` (`v4l2request`): every case refused. By hand, our FFmpeg stops at
  `Failed to select a CAPTURE format S264 of /dev/video0: Invalid argument (22)`.
- Owner's call: `meson-codecs` to become stateless (Medium, `amlogic.md`); `amvdec` considered again
  only reworked (Low). The box is back on 6.18.68, the trial's files removed.

## 2026-12-19 — the prototype tree's hang is `cap-sdio-irq`

- Baseline: 6.18.68-tvb-meson64, each round a reboot to the default, then `kexec_once.py --tree`.
- `dtx translate --fact sdio=037a:7608`, no patch: six kexecs, every one up in about 32 s, Wi-Fi
  associated, `hci0` `UP RUNNING`. Against the default: `eth0` and `meson-ir` present, the LEDs
  `sys_green` and `sys_red`, and `dwc2 c9100000.usb: probe ... failed with error -16`.
- The same without the fact, which only adds `cap-sdio-irq` on `mmc@70000`: the first kexec left the
  box unreachable for over 8 minutes, as on 2026-12-18 (that prototype predates the fact). Neither
  the lockup detectors nor the trial guard reset it; strip port 1 was cycled, pstore empty.
- The same tree with `modprobe.blacklist=mt7663s,btmtksdio`: unreachable again after the kexec,
  once. Neither MT7668 driver loads there, so the hang is the host's side with `cap-sdio-irq`.
- `cap-sdio-irq` is kept out by the board's patch again, as before 2026-12-18; the fact rule that
  did it stays in `facts.defaults.conf`, commented, until its todo decides.
- The blacklisted run repeated: unreachable again, recovered by strip port 1. Two hangs in two with
  neither MT7668 driver loaded.
- The HDMI card named `HDMI` (`0008`): booted by `kexec_once.py --tree` with the board's new audio
  files, the card registers as `HDMI`, `AIU HDMI CTRL SRC` reads I2S after boot and again after
  DISABLED and `systemctl restart alsa-restore`.

## 2026-12-19 — IPv4 and the journal, off the baseline

- Both IPv4 losses were seen off the baseline, so they are not todos until seen on it: at 06:12 UTC
  on 6.18.68-1, 8 min after an interrupted regression deploy put local `tvb-base` and
  `tvb-h96max-m20` builds on the box; at 11:29 UTC on a local 7.3.9 entered by kexec. Each time
  Wi-Fi rejoined and DHCPv4 got no lease while IPv6 worked; `nmcli con up` brought it back.
- `iw dev wlan0 disconnect` on a local 7.3.10 kept IPv4, drew no DHCP traffic, and left nothing in
  the journal, whose last entry was 14:03 UTC at 16:34 UTC. How the RAM journal shows entries was
  not checked, so this is not a finding.
- The M20's Wi-Fi is mainline `mt76` (`mt7663s`), shipped in the kernel package: no 7.3 kernel
  booted here lacked its Wi-Fi driver.
- Back to the baseline: `tvb-base` and `tvb-h96max-m20` to the released 9, the local 7.3.9 and
  7.3.10 kernels removed, booted on 6.18.68-1 (IPv4 up). The desktop session's held stack is left as
  it was.

## 2026-12-23 — `display.py`'s refused mode sets were the test's

- On released 7.3.10 (`7.3.10-1`, kexec from 6.18.70), the full run reproduced one
  `hdmi: no mode set (21 modes, errno 22)`: the ladder screen's first `Box()`, so the rating was
  skipped. The sink sets and `deep_colour` passed, 43 passed and 0 failed.
- Not state from a check: after no check at all, the ladder screen's first mode set failed in 1 of 5
  tries; after `afbc_video`, which does nothing here, in 3 of 4.
- `drm.debug=0x16` at a failure: the commit set 3840x2160 and left the primary plane on its
  1920x1080 framebuffer, and meson's plane check refused it, `Plane must cover entire CRTC`.
- `display.py`'s `Box()` now detaches the CRTC's planes before that mode set, and `detach_planes`
  reads which planes the card has on the CRTC. 0 of 12 failed, and the full run passed 45 of 45 with
  the rating: every offered mode, 480p60 to 4K60, kept pace.

## 2026-12-23 — a first VDIN1 writeback connector, twice

- Draft: five meson-drm patches, a writeback connector on VDIN1 (`meson_writeback.c`), probed when
  the VPU node has a second interrupt. The M20's tree for the test is its `board.dtb` with
  `fdtput -t u … /soc/vpu@d0100000 interrupts 0 3 1 0 85 1`, SPI 85 as `factory_board.dts`'s `vdin1`
  node has it. Entered by `kexec_once.py 7.3.10-tvb-meson64 --kernel= --tree=` from 6.18.70.
- Run 1, `VDIN_COM_CTRL0` input 0: `card0-Writeback-1` appears, `meson-vdin1` (GIC 117) counts 0
  before, during and after `display.py --no-ladder`; every job logs "VDIN1 wrote no frame in 200
  ms"; 63 passed, 5 failed; the box stays up.
- The vendor's screen capture (`start_tvin_capture_ex`, port 0) uses `TVIN_PORT_VIU1_WB0_VPP`, which
  `vdin_set_top` maps to `VDIN_MUX_VIU1_WB0`, 7, with `VDIN_ASFIFO_CTRL3` 0xe4 on VDI6, positive
  vsync; on GXL `viuin` sets only `VPU_VIU_VENC_MUX_CTRL`'s VDIN fields (0x22 for ENCP), as the
  draft does.
- Run 2, input 7 and 0xe4: the box reset seconds after `display.py` started, before its log got a
  line and before the journal flushed; no pstore record. Back on 6.18.70 by itself. What reset it is
  not measured. Next: a one-shot capture with `dmesg -w` streamed to the host, `drm.debug` on.

## 2026-12-23 — a framebuffer taller than the mode, and writeback's third run

- Test kernel: meson64-next 7.3.10 with `mode_config.max_height` raised to 8192 (`max_width` 4096),
  kexec'd from 6.18.70 with `module_blacklist=hci_uart`, desktop stopped, the connector forced on
  with a 2160p60 EDID.
- fuseamp's `ui_proto_box`, a 3776-line picture scrolled by the plane's source window: 240 frames,
  16.6 ms median, 0% past a refresh, 7.3% of the screen drawn; redrawn instead, 77 frames, 50.0 ms,
  100% past a refresh.
- A legacy `SETCRTC` pan through 3840-wide XRGB buffers, four offsets each down to the last screen:
  2160, 4096, 8191 and 8192 lines all set, 60-61 vblanks a second at every offset. The picture was
  not seen: the M20 has no capture yet. 8192 was accepted although the canvas height field
  (`DMC_CAV_LUT_DATAH` bits 9-21) holds 8191 at most: the limit belongs at 8191.
- Writeback, VDIN input 7, `drm.debug=0x16`, `dmesg -w` streamed to the host: `display.py`'s first
  job was refused XR24 and AR24, then committed NV12 with a full modeset enabling the writeback
  encoder; the commit finished at 57.13 s and the log ends there, no oops. `meson-vdin1` counted 0
  before the run. The box reset and came back on 6.18.70 by itself. With input 0 VDIN never wrote
  and never reset, so the reset follows the enable once VDIN can write. Next: the canvas and address
  VDIN writes to, read back on an enable without a job.

## 2026-12-23 — 0015 at its limit, and writeback with VDIN's writes off

- `0015` (framebuffer height 8191) on local 6.18.70 and 7.3.10 builds: 8191-line buffers set at four
  offsets down to the last screen, 60-61 vblanks a second; 8192 refused with `EINVAL`.
- Writeback with a debug patch reading the setup back and a `meson_drm.wb_req_en` switch, VDIN
  input 7. Writes off: `display.py --no-ladder` ran to the end, `meson-vdin1` counted 22, no reset.
  Writes on: the box reset within milliseconds of the enable, back on 6.18.70 by itself.
- Read back at the enable: luma canvas 4 at `0x60500000`, pitch 1920, 1080 lines; chroma canvas 5
  1920x1080 bytes on; `VDIN_COM_CTRL0` `00800900`, `WR_CTRL` `88c42704`, `WR_CTRL2` `00042005`,
  `ASFIFO_CTRL3` `e4`, VENC mux `22a`, `HHI_VPU_MEM_PD_REG0` 0. The setup is what the code means;
  the reset is the write's path to memory. Next: the vendor's VPU write arbiter port for VDIN1 and
  any DMC protection of the VPU master.

## 2026-12-23 — writeback with the vendor's VDIN1 MIF bits

- Vendor read for GXL: no VPU write arbiter, DMC, secure-register or SMC write on the VDIN path;
  `WR_CTRL` and `WR_CTRL2` match ours for NV12. The one write it always makes for VDIN1, at probe
  and with no chip check: `VDIN_MISC_CTRL` (`0x2782`) bits 16 and 17 set, bit 18 cleared.
- A debug switch `meson_drm.wb_misc` sets them before the write enable. Writes off: `MISC_CTRL`
  reads `00000000` at the enable, `display.py` ran to the end, no reset.
- Writes on with `wb_misc=1`: the box reset as before, back on 6.18.70 by itself. The streamed log
  ends at the writeback connector's probe (51.06 s), before the first `wb:` line, so the run does
  not show the bits written before the reset; the previous boot's journal is not kept.
- Next: the write logged by a path that survives the reset, then the VPU `CLKB` gate the vendor
  switches, the vendor's order (`req_en` before the datapath enable), and `words_swap`.

## 2026-12-23 — writeback: what the vendor read rules out, and a log across the reset

- The three candidates, read in CoreELEC's `amlogic-4.9-20` `vdin/`, all match the draft:
  `vdin_start_dec` opens the VPU `CLKB` gate on GXL, which the draft already does in its setup;
  `vdin_set_all_regs` writes `VDIN_WR_CTRL` with `req_en` before `vdin_hw_enable` sets the input,
  the draft's order; `WORDS_SWAP` (bit 19) is 0 under `MEM_ORDER_STD`, as ours. The vendor's
  `0x0bc01000` also sets `VDIN_WR_CTRL` bits 25:24, which `vdin_regs.h` marks VDIN0 only, and
  `vdin_write_mif_or_afbce_init` returns at once for VDIN1.
- Why no reset left a record: the M20's tree reserves ramoops (`0x7400000`, 32 KiB console), but
  6.18 and 7.3 build `CONFIG_PSTORE_CONSOLE` off, so ramoops keeps a log only on a panic or oops. A
  hardware reset is neither. The test kernel builds it on.
- Next run, a test-only `wb-8`: VDIN1 writing a 64x1 window, then the whole frame, ramoops read
  after each reset.

## 2026-12-23 — YouTube's page on 6.18.71 with the VP9 fixes

Kernel 618b (module `bf661ac7f2429180`), by kexec, `cma=768M`, the desktop at 2256x1504, a fresh
Chromium profile a play, 90 s each, a screenshot every 3 to 4 s.

| Play | Asked of the player | Sizes              | Seen                                  |
| ---- | ------------------- | ------------------ | ------------------------------------- |
| a1   | nothing             | 854x480            | 32 pictures, all right                |
| a2   | 720p60 at 15 s      | 854x480, 1280x720  | 30 pictures, all right, the step too  |
| a3   | 2160p60 at 15 s     | 640x360, 3840x2160 | right until the step, a spinner after |
| a4   | nothing             | 854x480            | 35 pictures, all right                |
| a5   | nothing             | not known          | the box switched itself off           |

- **a3, 2160p60 does not play:** 27 frames in some 25 s, the clock at 9.0 s, then a new start that
  stood too. 10 migration failures from `vdec_reqbufs`; a2 had 16 and played. The screenshots take 3
  s of a core each. The cause is unknown; the next probe is the same play with four screenshots, the
  threads' load and the free memory once a second.
- **a5, the box off:** its journal ends in order: `cpu-thermal: critical temperature reached` and
  `HARDWARE PROTECTION shutdown`, 21:33:54 UTC. The trip is at 110 °C.

## 2026-12-23 — it heats up to its shutdown, and the throttling does not hold it

6.18.70, a plain boot, the CPU's sensor read ten times a second, with the four cores once. A run
ended itself at 100 °C, so the last ten degrees to the shutdown are not recorded.

| Load                                       | Reached                    |
| ------------------------------------------ | -------------------------- |
| Four busy cores, 1752 MHz                  | 75 °C in 160 s             |
| YouTube's page, a screenshot every 2 s     | 93 °C in 207 s, 100 in 496 |
| The same, the CPU held at 1000 MHz         | 86 °C, level from 110 s on |
| Cores busy a second, idle a second, 10 min | 85 °C, 71 to 79 later      |

- **The heat is real, not a reading:** no step over 5 °C between two readings in any run, none of
  them through 23057 changes of the CPU's rate either, which share the sensor's SCPI channel. No
  SCPI or timeout line in the kernel's log.
- **The throttling never passes step 4 of 8,** mostly 3 or 4: 1200 or 1000 MHz, at 100 °C as at 88.
  The tree sets no limit there. Above 93 °C the reading changed between two 100 ms polls in 57 % of
  them, 999 times up and 997 down, and the step went up and down with it, 2282 times in six minutes.
- The CPU's cap that held the load at 86 °C is a test, not the cure: the page drops half its
  pictures with it and without it, for the screenshots.

## 2026-12-23 — a metapackage left on the box

`linux-image-tvb-meson64` 6.18.71-0+local went on the box with a test kernel by a wildcard. The
default stays 6.18.70. The next baseline puts the package right.

## 2026-12-23 — VP9's held input, the endless buffer search, and a gate that counts references

Build 618d: 6.18.71 with meson-codecs `0091` to `0102`, `meson-vdec.ko` sha256 `dbefcaee…`,
`cma=768M`, through FFmpeg's `vp9_v4l2m2m`.

| Run                                    | Result                                       |
| -------------------------------------- | -------------------------------------------- |
| 720p reproducer, 40 runs               | 40 right, every picture; no kernel line      |
| The same through our VA driver         | 8 of 8                                       |
| Flag-0 clips, the captures             | right, twice                                 |
| The size step, c2-00, 10 runs          | 813 of 813 nine times; 812 once              |
| noex, plain8, eight, five runs each    | none to its end: 33-41 of 180                |
| `No dst buffer available`, RT throttle | one a stopped run, 15 in 15; throttling none |

- **`0101`** tries held input again when a hidden picture's buffer comes back. Alone it ends no
  clip.
- **`0102`** tries each ready CAPTURE buffer once. Where mainline's search went round forever, in
  the interrupt thread with the codec's lock held, it gives up once, the frame is dropped and FFmpeg
  stops with its error. Both committed as they are.
- **The reference count was off.** A shown picture handed out stays a reference, and once the client
  queues its buffer back, the input gate counts it as free (`esparser.c:376`): input goes in with no
  buffer to decode into. A reference let go while its buffer waits in the ready queue tried no input
  again.
- **`0103`, drafted, not built:** VP9 holds a returned buffer while it is a reference, by the
  `hold_capture_buf` op HEVC uses. The ready queue then holds only free buffers and the gate's count
  is right. A buffer let go goes back through `vdec_requeue_capture()` with the input tried again; a
  drain gives held buffers back, a stop returns them as active. QBUF takes `sess->lock`, then
  `vp9->lock`, the order the parser's work already has; the gate takes no codec lock.
- **0103's risk:** the gate keeps a reserve of 3 buffers. With references no longer counted it may
  close while a buffer is free, until the client gives one back. The noex debug run shows who holds
  each buffer when the frame is dropped; that log decides the reserve.
- The headers counted were 996 in 39 runs and 995 once, with every picture right. The suite stops
  reading the log 0.3 s after FFmpeg's 900th picture, so the count past it is timing; a run's own
  log, kept, would show a hole mid-stream if there were one.
- **SCPI's late reply is ruled out as the switch-off's cause.** The legacy SCPI hands a reply to
  whichever command heads its channel (`arm_scpi.c:372`), so a reply that came after its command's
  30 ms timeout could read as a temperature. The 10-a-second log rules it out: no step over 5 °C, no
  SCPI or timeout line.

## 2026-12-23 — the vendor's power_allocator on mainline

The vendor cools by power_allocator with an energy model per CPU and GPU; ours ran step_wise, which
never got past cooling state 4 and let the box reach 100 °C. A meson64 6.18.71 build with the
allocator and the energy model, `drm-lima-devfreq-cooling-energy-model`, and a tree with the
vendor's coefficients (CPU 140, GPU 946) went on the M20 by `kexec_once.py --tree=`, the zone
switched to `power_allocator` by hand. The export it came from is not committed yet.

- **The coefficients.** The vendor's CPU model is c × MHz × mV² / 10⁹ mW, mainline's the same in µW
  over 10⁶: 140 stays 140. The vendor's GPU model is linear, c × PPs × MHz / 1024 mW; at the GPU
  rail's one 950 mV and the tree's 2 PPs that is mainline's 946. Both give 635 mW at 744 MHz.
- **The weights.** The vendor weights each map 1024; the translation kept it on the GPU's map alone,
  which would have left the CPU no share of the budget. All maps now carry none, so they share
  alike.
- **The vendor's floors, tried and dropped.** The vendor never runs the CPU below 1 GHz or the GPU
  below 400 MHz, with hot-unplug beside them. Under the load below, step_wise sat at 1000 MHz and
  285 MHz and still reached 100 °C, so the floors would fail; mainline has no hot-unplug to stand
  in. The CPU's map runs to its lowest OPP, the GPU's is the vendor's 0 to 4 (285 MHz).
- **YouTube's own page does not make the load.** It stops a signed-out play after about 60 s: on
  6.18.70 the page played 55 s of 720p60, 1926 of 3272 frames dropped, peak 88 °C at 122 s.
- **The load.** A page with YouTube's glow, `step-vp91k.webm` (VP9 1080p60, 10 s) looped full screen
  in Chromium through our VA driver, and `stress-ng --cpu 1 --cpu-load 70` for the page's script.
  Logged ten times a second: temperature, CPU and GPU clock; the video's frames every 10 s.

| Run, 600 s unless said      | Gains k_po k_pu k_i | Temperature after 120 s | Frames shown, 240-545 s |
| --------------------------- | ------------------- | ----------------------- | ----------------------- |
| step_wise, released 6.18.70 | —                   | 100 °C at 243 s         | 9.5 /s to 231 s         |
| power_allocator             | 220 440 44          | 79-87 °C                | 12.6 /s                 |
| power_allocator, again      | 220 440 44          | 77-88 °C                | 13.4 /s                 |
| power_allocator, half gains | 110 220 22          | 76-87 °C                | 9.3 /s                  |
| power_allocator, 1800 s     | 220 440 44          | 83-87 °C                | 12.4 /s, 120-582 s      |

The gains 220, 440 and 44 are those the tree derives from `sustainable-power` and its two passive
trips; the half gains are what trips 20 °C apart would derive.

| Run, readings after 120 s | CPU 100 | 250 | 500 | 667 | 1000 | 1752 | GPU 250 | 400 | 500 | 744 |
| ------------------------- | ------- | --- | --- | --- | ---- | ---- | ------- | --- | --- | --- |
| power_allocator           | 18 %    | 25  | 12  | 27  | 15   | 2    | 41 %    | 14  | 9   | 34  |
| again                     | 20 %    | 23  | 13  | 26  | 14   | 2    | 42 %    | 14  | 8   | 32  |
| half gains                | 7 %     | 27  | 27  | 18  | 19   | 1    | 33 %    | 13  | 41  | 9   |
| 1800 s                    | 7 %     | 12  | 16  | 14  | 46   | 6    | 28 %    | 13  | 21  | 37  |

- **The budget follows the sensor's flicker.** Its reading moves a degree between polls; at k_pu 440
  the budget goes 860 mW at 84 °C, 431 at 85 and 216 at 86, 100 ms apart. The step's median is 429
  mW at full gains and 215 at half. Half gains steadied the clocks and cost a third of the frames,
  so the tree's own gains stay.
- **The 1800 s run's decoding fell at about 600 s**: 37.9 frames decoded and 12.4 shown a second up
  to 582 s, then 4.8 and 1.2 to the end, the page playing, the box at 84 °C. No kernel line in the
  run. The kernel lacks `0101` to `0103`, and the load is a looped VP9 clip: likely the VP9 stall
  they fix, to be seen on 6.18.71 with them. The heat after 600 s is a lighter load's.

## 2026-12-23 — VP9 waits for a free CAPTURE buffer, and FFmpeg's wrapper is what stops

- **The first reading was wrong.** The input gate counts every ready CAPTURE buffer as free
  (`esparser.c:376`), a shown reference the client queued back included, so a draft held such
  buffers out of the ready queue by `hold_capture_buf`, as HEVC does. The noex debug run on 618d
  showed no reference waiting in the queue: the draft would have changed nothing, and was dropped.
- **What the log showed:** noex packs five frames into a packet, four hidden. At the fifth, all 20
  CAPTURE buffers were in use: 6 hidden references and 3 shown ones with the decoder, 11 with
  FFmpeg, whose threads queue frames between decoder and muxer. The frame was dropped, and the clip
  stopped.
- **`0103`:** a frame with no free buffer leaves its header parsed and waits; a CAPTURE buffer
  queued back, or a hidden frame's buffer given back, decodes it from a work item. Nothing is
  scheduled once the block is quiesced, by a flag under its own spinlock, since quiesce runs under
  `hw_lock` and must not take the codec's lock.
- **On 618e:** 13 waits in a noex run, each woken by the next buffer. `vp9_v4l2m2m` still stops noex
  at picture 146 of 313 every run, plain8 at 46 to 259 of 600, eight at 35 to 62: while the decoder
  waits, sending and receiving both return `EAGAIN`, which FFmpeg's wrapper calls "Internal bug,
  should not have happened". A client feeding and taking as the queues allow decodes noex 313 of
  313, plain8 and eight 600 of 600, every picture right by software's MD5s.
- **Picture 147 is ordinary:** an inter frame on slots 6, 1 and 5, right after a superframe of four
  hidden frames; no key frame, no shown existing frame. The slots first hold eight distinct pictures
  at frame 30, so a full reference set alone is not the cause.
- **plain8's 259 pictures were not handed out twice:** the runs set no frame limit, the clip holds
  600, and the check compares the first 180.
- **618e's whole suite passed:** the 720p reproducer 40 of 40; through our VA driver 8 of 8, one at
  a time and 16 ahead 900 of 900, the whole file 1914 of 1914; the flag-0 clips and six captures
  right twice; c2-00's size step 20 of 20 with no picture lost, where 5 in 60 were lost before
  `0101` to `0103`; MPEG-2, H.264 and HEVC as before. The boot's journal holds no throttling, no
  `No dst buffer`, no page dump, no missed header, no oops, no SCPI timeout.
- **FFmpeg's stop reaches a player:** Fuseamp decodes through `*_v4l2m2m` on the M20, and every
  decode path we ship plays what the VA driver plays, so the wrapper's `EAGAIN` on both queues is
  High, fixed in both FFmpegs.

## 2026-12-24 — writeback at a 64x1 window and at the whole frame

Test kernel 7.3.11 with `wb-1` to `wb-8` and `CONFIG_PSTORE_CONSOLE=y`, entered by
`kexec_once.py --kernel= --tree=` (the tree adds VDIN1's interrupt) from 6.18.70, the desktop
stopped, `display.py --no-ladder`, 02:08 to 02:13 UTC.

| VDIN1's write window            | Seen                                                          |
| ------------------------------- | ------------------------------------------------------------- |
| 64x1 (`wb_width=64 wb_lines=1`) | no reset; 20 s of commits, `meson-vdin1` 750 interrupts, rc 0 |
| 1920x1080                       | reset within ms of the first `wb: input on`                   |

- **The reset follows the size written**, not the input switch: both runs set the same input, the
  same canvases (luma pitch 1920, 1080 lines; chroma 540) and the same `WR_CTRL` `88c42704`.
- **ramoops now keeps the log across the reset**: `console-ramoops-0` (02:12) ends at
  `wb: input on`, nothing after it. `dmesg-ramoops-0` is from 13:55 the day before: no oops or
  panic, so the kernel saw nothing, as a bus hang or a hardware reset would leave it.
- **No reserved region of the tree** overlaps the buffer, 0x60500000 to 0x607f7600.
- **Read since, in the vendor's `vdin_ctl.c`, all matching the draft**: the canvas is the buffer's
  size; `WR_CTRL2` bit 8 is written 0 on GXL by both (the vendor names it "discard data before line
  fifo"; its reset path uses the same bit as VDIN1's `VCP_WR_EN`); the VPU write arbiter's request
  enable `VPU_WRARB_REQEN_SLV_L1C2` (0x27af) the vendor only assumes is 0x3, never writes on a
  normal start.
- Not shown: whether the 64x1 window wrote memory at all. The run kept only the last lines of
  `display.py`.
- Next: one boot stepping the window 64x64, 1920x1, 64x1080, 1920x64, 1920x540, 1920x1080, each size
  logged to `/dev/kmsg` and synced before its writes, with `display.py --only writeback_stream`'s
  whole output.

## 2026-12-23 — power_allocator for 1,799 s with the VP9 fixes

The 1800 s run on the bundle's kernel, 618e: 6.18.71 with `meson-codecs/0101` to `0103`, the tree
with the vendor's coefficients, lima's energy model, `power_allocator` set by hand on
`thermal_zone0`, gains 220/440/44 from the tree's 2150 mW. Load b: the looped VP9 1080p60 page full
screen at 2256x1504, `stress-ng --cpu 1 --cpu-load 70`. Run by tvbian-desktop; table and `judge.py`
in `build/tmp/desktop/m20/load18/`.

| Measure          | Value                                               |
| ---------------- | --------------------------------------------------- |
| Temperature      | 83-87 °C from the third minute, mean 85; never > 90 |
| Over 85 °C       | 3 % of readings                                     |
| Drift            | none: the last 12 minutes as minutes 3-9            |
| Frames a second  | 32.2 decoded, 10.7 shown, whole run                 |
| Fall in decoding | none; my kernel's at 590 s did not come back        |
| Boot log         | no throttling, oops, page dump or missed header     |

| Clock | Shares                                                       |
| ----- | ------------------------------------------------------------ |
| CPU   | 100 MHz 8 %, 250 33, 500 20, 667 24, 1000 11, 1752 4, idle 9 |
| GPU   | 125 MHz 3 %, 250 41, 400 7, 500 25, 744 23                   |

- The CPU's mean was 532 MHz. Shown frames in the first three minutes, at a third of the CPU's full
  clock, were as later: the page does not need the CPU.
- divvy_up_power, read in 6.18: each actor gets the budget in proportion to its request, its power
  at its current state times its load, capped at its maximum, with the rest handed on. With no
  `contribution`, every weight is 1024, so the vendor's 1024 on both maps would change nothing; the
  levers are the coefficients and `sustainable-power`.
- The vendor stops CPU frequency cooling at `min_state` 1 GHz and takes cores off beyond it, which
  mainline cannot; whether its split differs is a Low todo, measured only on the stock image.
- Committed: `8645a9e6` the translator, `9b3f62dd` the tree (HEAD regenerates its `board.dtb` byte
  for byte, b2b6bd1a), `c2821402` lima's patch in `common/`, `d9a92b97` meson64's governor and
  energy model. Next: the default and `PSTORE_CONSOLE`, built with `0104`, booted.

## 2026-12-23 — VP9's shown copies wait, a drain's lost last picture, and FFmpeg's held packet

All runs by tvbian-desktop on the M20, 618e (6.18.71 with `meson-codecs/0103`), entered by
`kexec_once.py`.

**Shown copies.** eight-ins (887 pictures, 287 a hidden frame's second show) gave 832 and 826. The
aligned runs listed each missing picture: 43 and 51 lost, every one a second show, none a first
show, no wrong picture. The suspect held: `codec_vp9_show_existing_frame()` drops a copy without a
word when no CAPTURE buffer is free. `0104` waits there as `0103` does for a new frame; it is in
618f. eight-once (each hidden frame shown once, as the VA driver sends) gave 287 of 287 right in 5.

**Other take-buffer sites, read:** H.264 multi-instance parks its picture on `-ENOBUFS`; HEVC on
GXLX2, G12 and SM1 starts a job only with a free buffer. Two HEVC gaps by reading are Low todos:
GXBB's stream mode aborts, and a resolution change sends no LAST with every buffer held.

**A drain's lost last picture.** eight-once in full: 3 of 19 runs end at 599 of 600, LAST empty
about 1.1 s after the last activity; 0 of 48 short runs.

- Wrong turn: I read it as the last header waiting for a CAPTURE buffer at STOP, skipped by
  `codec_vp9_capture_work()` once `should_stop` is set, and wrote `0105` to let it resume while the
  EOS is queued. The todo said "cause measured" (86fff613) before any run had tested it.
- The record refuted it. With the "waits for a CAPTURE buffer" line on, the losing run's last four
  waits each resumed when a buffer came back, and delivered pictures 595 to 598. Picture 599 never
  waited, though buffers 10, 9, 6 and 3 were free from 4168.774 on. Provoked short runs (100
  packets, STOP straight after, the client idle 1.5 s or one picture each 150 ms) lost none, 16 to
  28 pictures owed at STOP.
- `should_stop`, read again: STOP only sets `draining` (`vdec.c:1536`). `vdec_m2m_finish_drain()`
  sets `should_stop` once the job is idle and no source buffer is ready, so after every packet is
  written. The waits I blamed come before it.
- The six waits after STOP are one cause: `codec_vp9_take_capture()` skips a returned buffer VP9
  still references, so each one queued back woke the header and found nothing it could use.
- 1.1 s matches the drain's EOS wait: `vdec_wait_eos_decoded()` gives up after
  `VDEC_INACTIVE_TIMEOUT_MS`, 1000 ms without the FIFO level falling, then `flush_output` sends an
  empty LAST when nothing is owed.
- `0105` stays out: the hole is in the source, but nothing we have fails for want of it.
- `0106`, in 618f: a `dev_dbg` "EOS not decoded: VIFIFO level %u, no progress in %d ms" where that
  wait gives up. `0107` (`@debug`, kept for later): the decoder's status, stream pointers, bytes
  taken and the codec's header, park and wait state as the drain ends.
- Cause unknown; a Low todo, closed by 40 full runs without a loss.

**FFmpeg's held packet.** `0080`, first form: with the input queue full and a packet held, `v4l2m2m`
waited for a frame without bound, as `0009`'s bounded wait otherwise made send and receive both say
`EAGAIN` and ffmpeg stop with "Internal bug". The coordinator read the cost: a player that holds
every frame and joins its decoding thread before freeing them would hang for good, `0009`'s own
case. Second form, built for 7.1 and 9: packets queue inside the wrapper while one waits for room,
so send always has room and receive keeps `0009`'s 100 ms bound; a flush drops them. 7.1 needs its
own copy of the patch, for one context line in `v4l2_m2m.c`. A small client
(`build/tmp/vp9-b/hold/`) holds every DRM PRIME frame, then stops or pauses; it waits for the box,
to show the hang on the first form and none on the second.

## 2026-12-24 — writeback: a second line resets the box, the write arbiter does not matter

The same 7.3.11 test kernel (`wb-1` to `wb-8`, `CONFIG_PSTORE_CONSOLE=y`), by `kexec_once.py` from
6.18.70, `cma=512M` on this boot's command line, 03:46 to 03:53 UTC. The window steps by
`/sys/module/meson_drm/parameters/wb_width` and `wb_lines`, each check
`display.py --only writeback_stream`. VPU registers read by `/dev/mem` at meson-drm's own block.

| Boot | VDIN1's write window | `VPU_WRARB_MODE_L2C1`  | Seen                              |
| ---- | -------------------- | ---------------------- | --------------------------------- |
| 1    | 64x64, the first     | `00020000`, mainline's | reset at the first `wb: input on` |
| 2    | 1920x1080            | `00000000`, set first  | reset at the first `wb: input on` |

- **Two lines reset the box where one never did** (64x1 ran 20 s, the entry before). Width is not
  it: 64 pixels both times.
- **The write arbiter is not it**: with write slave 1 back on master port 0 the whole frame still
  resets. Before any write, on mainline: `VPU_WRARB_REQEN_SLV_L1C2` `00000007` (VDIN1's request on),
  `VPU_ARB_URG_CTRL` 0, `VPU_VDIN_ASYNC_HOLD_CTRL` 0, `VPU_RDARB_MODE_L1C1` `00210000`,
  `VPU_ARB_DBG_STAT_L1C2` `0002bf7f`. The vendor 4.9 tree writes none of the arbiter's modes;
  mainline's `meson_vpu_init` writes all four on every probe.
- ramoops: each record ends at `wb: input on`; the `/dev/kmsg` step marks never reach the console
  record, the `wb: window` line names the size instead.
- **Read since, all matching the vendor's**: `VDIN_WR_CTRL` bit for bit (`vdin_set_wr_ctrl`: hconv,
  vconv 0 for even lines' chroma, swap_cbcr, pause, urgent, req_en); the canvases' size, wrap and
  block mode (`vdin_canvas.c`); mainline's canvas encoding (`meson_canvas_config`) for a 1920 stride
  and 1080 lines.
- What only a second line uses is unread on the box: the canvas entry's stride and height in the
  DMC's table, and the address after the first line. Whether 64x1 wrote chroma is unknown
  (`VCONV_MODE` 0 writes even lines' chroma, and line 0 is even). Next: 64x1 to read canvases 4 and
  5 back by `DC_CAV_LUT_RDATAL/H` (meson-canvas's own registers), then 64x2, 64x4, 64x16.

## 2026-12-24 — hand-over: meson-vdec VP9 and FFmpeg's held packet

**Committed:** `2c9716be` `meson-codecs/0103` (VP9 waits for a free CAPTURE buffer), in on 6.18; the
todos and worklogs since.

**Built, not committed.** Each waits for its runs on the M20. Files are in `build/tmp/vp9-b/`.

| Change                      | File                                                                                               | Waits for                                      |
| --------------------------- | -------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| `meson-codecs/0104`         | `0104-vdec-vp9-a-shown-copy-waits-for-a-free-capture-buffer.patch`                                 | eight-ins ×5 whole on 618f, 887/887            |
| `meson-codecs/0106`         | `0106-vdec-say-when-a-drain-gives-up-on-the-eos.patch`                                             | 618f's short list (a message only)             |
| `meson-codecs/0107` @debug  | `0107-vdec-vp9-test-the-state-a-drain-ends-in.patch`                                               | a lost last picture, if `0106` doesn't name it |
| `ffmpeg` and `ffmpeg9` 0080 | `0080-avcodec-v4l2_m2m_dec-queue-packets-while-the-input-queue-is-full.patch`; 7.1's copy in `q7/` | the hold client, then the clip checks          |

- 618f, the kernel with `0104` and `0106`: fork H's export `build/tmp/thermal-m20` at `52acf47`,
  debs in its `build/out/debs/` (`meson-vdec.ko` sha256 e4c0bf4ae33dda35).
- FFmpeg with the queue form of `0080`: `ff-debs/9/` and `ff-debs/7/`; the first form, for the
  hang's reproduction, `ff-debs-wait/9/`.
- The hold client: `hold/hold_probe.c`, built as `hold_probe9` and `hold_probe7`.
- `0105` is not to be committed: nothing we have fails without it.

**Open, on the box:**

1. 618f, by `kexec_once.py --kernel=`: eight-ins ×5 (887/887), eight-once ×10, half with STOP right
   after the last packet (600/600), with 0106's line on:
   `echo 'module meson_vdec format "EOS not decoded" +pt' > /sys/kernel/debug/dynamic_debug/control`.
   On pass, commit `0104` and `0106` to `patches/meson-codecs/` with their series lines after `0103`
   and README rows, and delete the shown-copy todo.
2. The hold client on ffmpeg9, `hold_probe9 <clip> vp9_v4l2m2m stop`, then `pause 600` on eight:
   - the first form of `0080` (expect stop FAIL);
   - the released ffmpeg9;
   - the queue form (expect PASS with 0 both-EAGAIN calls);
   - then `hold_probe7` on 7.1.
3. Both FFmpegs with the queue form: noex, plain8 and eight through `-c:v vp9_v4l2m2m` against their
   MD5s, H.264 and HEVC unchanged, Chromium's V4L2 decoder with the VP9 clips. On pass, commit
   `0080` to `patches/ffmpeg` and `patches/ffmpeg9` with series lines and README rows, and update
   the High todo on FFmpeg's `v4l2m2m`.
4. The drain's lost last picture: full eight-once runs until one loses (Low todo).

## 2026-12-24 — hand-over: every kernel cooling as its vendor's

Committed: `8645a9e6` the translator's aml-thermal power models, `9b3f62dd` the M20's tree,
`c2821402` lima's energy model in `common/`, `d9a92b97` meson64's power allocator and energy model,
step_wise still the default. Docs: `93b24ea1`, `cd17a1d8`, `92648e45`.

Built, not committed:

| What                                     | Where (host)                               | State                              |
| ---------------------------------------- | ------------------------------------------ | ---------------------------------- |
| meson64 default `power_allocator`        | `build/tmp/thermal-handover/meson64.patch` | waits on the hot 4K60 HEVC play    |
| meson64 `PSTORE_CONSOLE`                 | same patch                                 | waits on 618f's pstore check       |
| H616 GPU power model (`gpu-power`, 750)  | `build/tmp/thermal-sr`, `976adf0`          | not run on a box                   |
| RK3528 GPU coefficient (724), vendor 6.1 | same, `fa6d526`                            | not run on a box                   |
| sunxi64 and rk35xx default governor      | same, `807a3a5`, `e3f8bd8`                 | out of this bundle; builds stopped |
| H313 trees A (drift) and B (+750), 3518D | `build/tmp/thermal-sr/trees/`              | not run on a box                   |

618f is HEAD `d9a92b97` plus the default, `PSTORE_CONSOLE`, `meson-codecs/0104` and `0106`; its debs
are in `build/tmp/thermal-m20/build/out/debs/`, vmlinuz sha256 `8a13f2a7…`. On 618f (2026-12-23,
tvbian-desktop): `thermal_zone0` reads `power_allocator` at boot with no hand write, and
`energy_model` lists cpu0 and `d00c0000.gpu`. The patch's README says what each hunk waits on.

The bundle's sunxi64 is HEAD plus fork I's `drm-panfrost-raise-the-job-timeout-to-5-seconds`, built
by the release, with its governor as it is.

Open, each with its next step:

- The meson64 default lands if a hot 4K60 HEVC play on 618f drops no more pictures under
  `power_allocator` than under step_wise, with both actors in the trace; `PSTORE_CONSOLE` once
  pstore holds the previous boot's console after a reboot. Then `git apply` the patch and
  `git commit --only` the fragment, as two commits.
- sunxi64 and rk35xx: on the H313 the released kernel, then the new kernel on tree A with step_wise
  by hand, then A with `power_allocator`, then B; on the 3518D the released kernel, then the new
  one. Each 600 s of load b, one 1,800 s for what lands, from the same start temperature. Entered by
  `tools/validate/kexec_once.py --kernel= --tree=`. Tree A doubles as the boot check of `d79f8ed3`'s
  tree patches (Medium in `docs/todo/allwinner.md`).
- mpv dropped 332-383 pictures of a 4K60 HEVC clip on 618e at 82 °C, none on 6.18.70; unexplained.
  The governor throttles only the CPUs and mali, and keeps an integral built above 85 °C until the
  zone falls below 75. Probe: cpu0's and the GPU's clocks each second and the trace's `err_integral`
  beside mpv's drop count, cool and hot, step_wise and `power_allocator`.

## 2026-12-24 — 0104 on 618f, and 0105 back for the shown copy

Runs by tvbian-desktop on 618f (HEAD with `0104`, `0106`, the `power_allocator` default and
`PSTORE_CONSOLE`).

- eight-ins ×5: none lost mid-stream (618e lost 43 and 51), but at the drain 885 and 886 lost in
  three runs and 886 alone in one, every one a second show; one run whole.
- eight-once: none lost in 5 full runs and 10 short.
- Correction to the last entry: `0105` was right, for a case I had not tested. A shown copy that
  waits for a CAPTURE buffer (`0104`) when the drain sets `should_stop` is, by reading, never
  resumed. That is the hole `0105` closes, and eight-ins now fails without it 4 of 5. Eight-once's
  loss stays refuted as that case: its picture 599 never waited.
- 618g: HEAD (`0104` in, `057777b6`), then `CONFIG_THERMAL_GOV_STEP_WISE=y` in meson64's fragment
  (618f had none: `echo step_wise` gave `EINVAL`), then `0105`; export `build/tmp/vp9-b/x618g`,
  volume `tvb-work-vp9-meson64`. Next: eight-ins ×5 at 887/887 there, then `0105` is committed.

## 2026-12-24 — 618g: 0105 and step_wise in

Runs by tvbian-desktop on 618g (HEAD with `0104`, then step_wise kept, then `0105`; `meson-vdec.ko`
sha256 2a7512aa).

| Run                                          | Result                        |
| -------------------------------------------- | ----------------------------- |
| eight-ins ×5                                 | 887/887 in 5, 885 and 886 out |
| eight-once ×5                                | 600 in 5                      |
| eight-once, STOP right after the last packet | 10 of 10                      |
| VA decodes                                   | 12 of 12 right                |
| step_wise                                    | writable on the zone          |
| hot 4K60 pair under step_wise                | 1 and 0 dropped               |

- No kernel complaint in the journal.
- Committed: `93c34df9` meson64 keeps step_wise beside `power_allocator`, `6d67763b`
  `meson-codecs/0105`.
- Left: eight-once's rare lost last picture, 3 of 19 full runs on 618e, 0 of 10 on 618f and 618g; a
  Low todo, closed by 40 full runs without a loss. FFmpeg's `0080` waits for its runs.

## 2026-12-24 — H.264 loses the reference marking of a picture that waited

- An x264 veryfast 1080p clip of 150 pictures, 3 B pictures, through `h264_v4l2m2m` on 618g by kexec
  at `cma=768M`, a probe module of the same H.264 code: 10 of 40 runs broken, from one picture
  between 112 and 124 to the end, the B pictures alone, all 68 macroblock rows. Runs that break at
  the same picture are byte-identical.
- Refuted by the trace: a picture finished early (every one ended with status 0x2 at the last
  macroblock), handed out before its writes landed (waiting for the pipelines, 6 of 20 broken), a
  byte count short (by 8 in good and bad runs alike).
- In all 16 traced bad runs the first broken picture is the one decoded after the first reference
  that waited for a CAPTURE buffer. `SLICE_HEAD_DONE` stored `pic_marking` only for a picture begun
  at once; one begun from QBUF was finished with the marking before it.
- A reader slowed to 25 ms a picture did not show it on 618g's module, 0 of 10. A client that gives
  a buffer back only once the decoder stands still, from its nth picture on, n 16 to 31, does:

| Module, by build ID     | Places that broke a picture |
| ----------------------- | --------------------------- |
| 618g's, `0e5ac0a0`      | 4 of 16: 16, 20, 24 and 28  |
| with `0111`, `01f0952b` | 0 of 16                     |
| 618g's again            | the same 4 of 16            |

- With `0111` as well: 40 soak runs, the four-slice clip and a 4K clip, 60 pictures each, none
  broken.

## 2026-12-24 — VP9 across a size change; FFmpeg's packet queue, revision 2

- A libvpx clip of 120 pictures, one key frame: 1080p, 720p from picture 40, 1080p from 80. On 618g
  through `ffmpeg9`'s `vp9_v4l2m2m`, 3 runs: 0–39 right, 40–119 no picture; through the VA driver
  its black for a lost picture. Journal: "VP9: an inter frame without its references, dropped". The
  todo said such frames went out wrong and unmarked: refuted. They are refused, as the references
  are freed at the reallocation.
- FFmpeg's `0080` on `ffmpeg9`, a client holding every frame until the decoder stalls: the first
  form blocked its stop 1000 ms; the queue form stopped in 100 ms, released and played on 600 of
  600, no call where send and receive both said EAGAIN; noex, plain8, eight right in 6 of 6.
- On 7.1 the queue form still ended VP9 early with "Internal bug" in 3 of 9 runs: plain8 at 61 of
  600, eight at 473 and 281; noex 3 of 3 right. By reading: send says EAGAIN while the codec has not
  taken the caller's last packet. A call that fed the device from the queue took none of the
  caller's, and a hidden picture gave no frame within the 100 ms wait. Revision 2 takes the caller's
  packets before every wait. Next: 27 runs of the three clips on 7.1, none to stop.

## 2026-12-24 — HEVC begun at a CRA: signed counts, and the pictures it leaves out

- An open GOP begins at a CRA picture. x265's order count wraps at 256, so a stream begun at 150 or
  210 of it gives counts below 0. They were compared as unsigned and never went out. The leading
  pictures that refer to ones before the CRA (RASL) were decoded as well.
- 618h, 720p clips of our own against software's sums, each begun at counts 60, 150 and 210: alone,
  after a drain, and as a VA client seeks. Then two clips through FFmpeg by our VA driver from 1.0,
  2.5 and 3.5 s. Cases right:

| Clip                            | 618h's, `84fe7a01` | `0117`, `8eb1a01d` | and `0118`, `5a6c052c` |
| ------------------------------- | ------------------ | ------------------ | ---------------------- |
| HEVC, open groups               | 2 of 9             | 3 of 9             | 9 of 9                 |
| HEVC, IDR with leading pictures | 0 of 9             | 3 of 9             | 3 of 9                 |
| H.264, open groups              | 0 of 9             | 0 of 9             | 0 of 9                 |
| HEVC, open groups, by VA        | 1 of 3             | 3 of 3             | 3 of 3                 |
| HEVC, closed groups, by VA      | 3 of 3             | 3 of 3             | 3 of 3                 |

- 618h's module lost pictures or stopped in the cases below 0. With `0117` all come, and 4 RASL
  pictures too many in the 6 open cases that send them; `0118` drops those.
- IDR with leading pictures: the 6 left have every picture and none too many, so their order is
  wrong. The 3 right ones compare sorted sums and cannot see it. By reading:
  `codec_hevc_show_frames()` empties its queue at count 0, so the IDR goes out before its leading
  pictures.
- H.264: 1 or 2 pictures too many, alike on all three modules. Software leaves out as many at the
  start, those before the recovery point. That the box's extra ones are the same is not checked.
- The same open clip seeks right in Chromium on the M2 Plus and the H313, 12 of 12 each.

## 2026-12-24 — 618h: VP9 takes CAPTURE buffers as they come

- 618h: 6.18.71, HEAD `5143198f` with `meson-codecs/0106` to `0110`. `0106`: references for every
  CAPTURE index, set again when a buffer is taken; `0107`: a referenced buffer keeps its place;
  `0108`: no reserve of three for VP9 input; `0109`: VP9 starts streaming with one buffer queued.
  Module `7c0e3760`, each patch seen in its symbols against 618g's.
- By reading: on the M20 VP9's references are FBC pictures in driver memory, one for each CAPTURE
  index; the CAPTURE buffer holds only the NV12 copy. Each listed picture owns a distinct buffer, so
  the index stays the reference's slot and no pool of its own is needed.
- Runs by tvbian-desktop on the M20: HEVC seeks 120/120; eight-ins, eight-once, noex 3/3; plain8
  1/1; 12/12 through the VA driver; `fbc_reference=0` at 1920 wide right; their client with 24
  buffers of its own 600/600 in each order, one buffer queued a packet among them (618g: 0/600); no
  kernel fault.
- `0106` to `0109` committed; `0090`'s context follows `0108`. Next: 618i, H.264 and HEVC the same.

## 2026-12-24 — 0119, and what 0117 and 0118 leave

- `0119` empties the HEVC output queue before a picture that starts a sequence, not at every count
  of 0. On 618h, module `dd98fefe`: IDR with leading pictures 9 of 9, up from 3; open groups 9 of 9
  still.
- **`0117` and `0118` do not end the wrong seeks.** 40 seeks one after another in one session, by
  tvbian-desktop on 618h, right ones:

| Clip          | Client   | 618h's own | `0117`, `0118` |
| ------------- | -------- | ---------- | -------------- |
| open groups   | Chromium | 1 of 40    | 33 of 40       |
| open groups   | mpv      | 1 of 40    | 28 of 40       |
| closed groups | Chromium | 40 of 40   | 40 of 40       |

- The cases of the entry above seek once a session, so they pass over it.
- Suspected: a reference found by its order count among old pictures only waiting to be shown. A
  model of the driver's list over the same 40 seeks gives none wrong. Cause unknown.
- H.264's extra pictures at an open start are the leading ones, the 1st or the 1st and 2nd in the
  stream after the I picture; their sums are wrong and they carry no damage mark. A patch, module
  `b5dbaa3e`, marks exactly them and none in a stream begun at its IDR. Held: Chromium shows a wrong
  picture after 25 of 40 seeks in such a clip on 618h's own module.

## 2026-12-24 — Seeks into open groups by V4L2: what outlives the jump

- 40 seeks one after another in the open-group clips, 1080p, by V4L2 on 618i with `0117` and `0118`,
  each picture against software's sums. Places wrong:

| At each jump                   | HEVC     | H.264                      |
| ------------------------------ | -------- | -------------------------- |
| nothing                        | 33 of 40 | 10 of 40                   |
| a drain                        | 0        | the same 10                |
| a new session                  | 0        | aborted in the second seek |
| an end-of-sequence NAL unit    | aborted  | the same 10                |
| the CRA picture renamed to BLA | 0        | no such type               |

- HEVC is right for 7 seeks and wrong from the 8th on, where the kernel's order count, by our
  arithmetic, first falls below -256. Why the engine fails there is unknown. A client that flushes
  counts anew from the CRA picture's low bits; VA has no call to say so, and the kernel counts on.
- A BLA picture starts the count and drops the old references: 840 of 840 pictures right in one
  session.
- H.264's drain keeps the old references in the kernel's list. A new session ends at
  `unable to reorder H.264 L0 references: -22`: the leading pictures after the first I picture ask
  for references it never got.
- After an abort our VA driver sends on into the dead session: every later picture is black,
  `vaEndPicture` succeeds and `vaSyncSurface` fails. Seen on 6.18.70, 618h and 618i.

## 2026-12-24 — 618i: HEVC through the VA driver gives no picture; 0115 repaired

- 618i's module `5226eec6` gives 0 of 60 HEVC pictures through our VA driver, 1080p and 4K, every
  try; `hevc_v4l2m2m` gives 60 of 60, and 618h's module on the same boot 60 of 60. H.264 and VP9
  right.
- By strace: OUTPUT set up, started and fed; the VA driver waits for `V4L2_EVENT_SOURCE_CHANGE`
  before it sets CAPTURE up; no event comes, and the interrupt counters stand still.
- Cause, by reading: `0115` made HEVC's `can_queue_input` want a free CAPTURE buffer, where the
  check used to wait in `esparser_queue` for CAPTURE to stream. Before CAPTURE streams no buffer is
  free, so every packet is turned away and the size is never found.
- Repaired in `0115`: input wants a free buffer only once CAPTURE streams, as its `job_ready` does.
  618j's module `8391e920` (618i, `0115` repaired, `0117`–`0120`) is with the box; not yet run.
- Our `announced` suite in `video.py` sets CAPTURE up only at that event and runs for HEVC on GXLX:
  it should catch this. Asked the box to run it on 618j.

## 2026-12-24 — H.264's missing reference: right in new sessions, held for a slip at the drain

- A patch puts a reference the decoder does hold in the place of a missing one and marks the picture
  damaged; before, the kernel ended the session. Module `067b408b`, 40 seeks by V4L2 with a new
  session each: 878 of 878 pictures, all right from each start on, the 38 leading pictures marked.
- Held. Drained at each jump instead, 40 drains a run, wrong places:

| Module                 | Runs           |
| ---------------------- | -------------- |
| without it, `dd98fefe` | 10, 10, 10, 10 |
| with it, `067b408b`    | 16, 10, 10, 39 |

- The ten are the old references', the same each time. In the run with 39 every picture from the
  first drain on carries the next one's stamp: stamp 180 holds picture 9, the last before the drain.
  The run with 16 goes wrong from the 31st jump on. So the packets slip by one at a drain; whether
  the patch causes it is not known.
- Refuted: a P picture with no reference held ends the session at the reference check. Begun at a P
  or a B picture, the firmware makes no progress for 400 ms (`status=0x83`, no slice seen) and the
  watchdog ends the session. A follow-up patch for that check, `e16f28e1`, changed nothing: dropped.
- The players' lists after a seek, by a trace of our VA driver: at 38 of 38 open starts in each clip
  and player none of the references listed is a picture sent before. Chromium lists none; mpv lists
  stand-ins, in H.264 with count 0 on surfaces used before, in HEVC with the stream's own counts.
- mpv in software on the box is right at all 40 seeks in the three clips.

## 2026-12-24 — The slip at H.264's drain is older than `0120`

- The held patch is `0120`. Two modules in turn, three turns each, by V4L2: 40 seeks drained at each
  jump, twice, and a 300-picture clip played through with a drain every 7 packets, five times.

|                                  | without, `dd98fefe` | with `0120`, `067b408b` |
| -------------------------------- | ------------------- | ----------------------- |
| plays through that go wrong      | 10 of 15            | 15 of 15                |
| of them, ended by an abort       | 10                  | 0                       |
| drained seeks, runs that slipped | 1 of 6, an abort    | 1 of 6                  |
| drains up to the first slips     | 351                 | 210                     |

- Every play goes wrong at the first packet after a drain, and stays so. Pictures there are often
  the neighbour's: picture 56 is 58, 97 is 95.
- So `0120` does not cause it, and goes in. The slips come sooner with it, 15 in 210 drains against
  10 in 351: more often, or chance.

## 2026-12-24 — `0112` to `0116` in; `0111` proved on the filed clip

- 618j's module `8c7e8702` (618i with `0115` repaired, `0117` to `0120`) against 618h's source with
  `0117` and `0118`, `5a6c052c`: mpv's 40 seeks in the closed HEVC clip, ten runs each, in turn. All
  20 alike: 38 right and the two known places, no lost reference, no other kernel line.
- HEVC through the VA driver, 1080p and 4K: 60 of 60, three times each. `announced`: three passes;
  on 618i's own module HEVC broken, waiting for `V4L2_EVENT_SOURCE_CHANGE`.
- A client with 24 buffers of its own: VP9, H.264 and HEVC, one buffer a packet or all queued ahead,
  either end free first: 600 of 600 pictures, each in the buffer queued for it.
- Two losses stay open, both on this module: a seek run in Chromium, then one in mpv, each lost an
  HEVC reference. Filed.
- HEAD's series, compiled, is this module instruction for instruction.
- The 1080p H.264 clip with 3 B pictures, 40 plays: 0 broken on 618j, 6 on 618h without `0111`, each
  in pictures 62, 68, 72, 106 and 110. Those are the five that lose a reference if the first picture
  to wait for a CAPTURE buffer is the 60th decoded, by calculation from the stream's markings.
- `starve` on 618j: every picture right from each of the four places; on 618h it was broken.

## 2026-12-24 — The slip at H.264's drain: the read position was not saved

- The cause, by reading: a drain that catches the last packet still decoding ends in that packet's
  interrupt. `vdec_m2m_release_hardware()` then powers the decoder off as for a session that ends,
  without saving its read position, and the packet before is decoded again. `0121` saves it.
- A 300-picture 1080p H.264 clip drained every 7 packets by V4L2, five plays a pass, three passes;
  wrong plays:

| Module                 | Wrong plays | Drains |
| ---------------------- | ----------- | ------ |
| with `0121`            | 0 of 15     | 630    |
| a second build with it | 0 of 15     | 630    |
| without                | 1 of 5      | 210    |

- The drain suite with a drain every 3 frames in mid-group, five plays of 60 pictures, wrong in each
  play, the same with and without `0121`: H.264 0, HEVC 57, VP9 22. The suite's 12 other cases pass
  on both. HEVC's and VP9's fault is another one, filed.

## 2026-12-24 — The lost HEVC picture: a packet written into a job that is ending

- Four of some 5,200 packets gave no picture while Chromium and mpv sought in a closed HEVC clip,
  and the pictures after it missed a reference. By a log in meson-vdec, each time: status `0x22`, no
  input, some 20 us after the job's start, the stream buffer empty and both pointers at its base.
- Ruled out in turn, each by its own module: a late interrupt of the job before; the firmware let go
  on after such an end, as the vendor's 4.9 driver does; the parser not writing the packet; the
  core's write pointer not following the parser's.
- The cause, by a log of every step on the stream buffer, four times of four: a job's end marks its
  packet decoded, then lets the hardware go. The input worker wrote the next packet between the two,
  1 to 7 us from the stop, and the set-up for the next job wiped the buffer.
- `0122` takes a packet only while a job runs that has none yet. With a log of each packet held back
  so: 10 in 13 rounds of 40 seeks in Chromium and in mpv, no empty start, no lost picture, no
  missing reference. Before it, 4 in one round, all lost.
- Without the logs: the drain, announced and starve suites pass; a client with one buffer a packet
  or all queued ahead gets 600 of 600 in VP9, H.264 and HEVC; HEVC right to the last picture through
  the VA driver and V4L2, 1080p and 4K.
- H.264 lets the hardware go between jobs too, but saves its place in the buffer. VP9 and MPEG keep
  the hardware for the whole session. By reading.

## 2026-12-24 — Chromium by V4L2 and by the VA driver, side by side: V4L2 stays

- 6.18.71 with `0102` to `0122`, entered by kexec; Chromium 156.0.8078.159 with `chromium-gles2` 11
  asking for 8 input buffers. A bare page plays each clip for 30 s, both paths in turn, two rounds.
  Pictures a second by the page's own count, decoded / shown:

| Clip                                 | V4L2                     | VA driver                |
| ------------------------------------ | ------------------------ | ------------------------ |
| H.264 1080p60                        | 58.2 / 55.8, 58.5 / 56.2 | 59.2 / 55.4, 59.4 / 56.0 |
| HEVC 1080p60                         | 36.7 / 35.9, 58.2 / 56.3 | 58.5 / 54.2, 58.6 / 54.5 |
| VP9 1080p60                          | 58.5 / 52.9, 58.4 / 52.2 | 59.2 / 57.4, 59.5 / 57.1 |
| HEVC 4K60, 35.4 Mbit/s               | 30.4 / 9.0, 30.5 / 8.4   | 20.2 / 10.4, 20.9 / 11.0 |
| HEVC 4K60, 10 bits, 18.4 Mbit/s      | 29.3 / 7.9, 28.9 / 7.8   | 18.2 / 8.5, 20.7 / 10.2  |
| VP9 4K60, 30.4 Mbit/s                | 42.1 / 16.8, 42.0 / 16.4 | 23.6 / 14.4, 23.5 / 14.7 |
| VP9 4K60, 10 bits, 20.0 Mbit/s       | 7.8 / 2.1, 7.7 / 2.3     | 22.1 / 12.8, 23.4 / 14.5 |
| CPU of 400 % at 1080p60, both rounds | 196 to 246               | 251 to 281               |

- 10-bit VP9 by V4L2 was decoded in software: no decoder interrupt. The driver doesn't tell which
  VP9 profiles it takes.
- HEVC's 36.7 was one bad play of five; the others showed 56.0 to 56.3. It fits a play that stopped
  for good at the clip's loop: 1100 pictures are 18.9 s at the usual 58.2, and an allocation of 28.7
  MiB, the size of an HEVC session's workspace, failed some 19 s into the 30 counted. The play's own
  log was not kept.
- YouTube's page, a new profile, two loads each: whole after 118 and 126 s by V4L2, 123 and 142 s by
  the VA driver; 43 to 44 % of the film dropped at 480p by both, 56 % in the VA driver's one load at
  720p.
- More capture buffers change nothing by V4L2. 16 in place of 10 for HEVC and 24 in place of 18 for
  VP9: 4K60 decodes within half a picture of before, VP9 1080p60 shows 52.3, 52.5 and 52.2, HEVC
  1080p60 54.3 to 55.0. They take 72 MiB more at 4K.
- What fills up at HEVC 4K60, one play each, the CPU at its full 1752 MHz throughout: by the VA
  driver one thread of Chromium's GPU process, at 104 % of a core, four fifths of it copying the
  picture into Chromium's memory; by V4L2 no thread, but all four CPUs together.
- V4L2 stays the default, for its lower CPU at 1080p60, HEVC's 2 pictures more and a path without a
  copy at 4K60, once 10-bit VP9 decodes on the engine there. The VA driver shows 5 pictures of VP9
  1080p60 more; filed.
- A first run of these plays was no measure: the waits of the test logged in to the box every 3 to 6
  s, and each login takes up to a third of a core.

## 2026-12-24 — A decoder that names its VP9 profiles

- By V4L2, Chromium decoded 10-bit VP9 in software on the M20. By its source, it asks the decoder
  for its profiles by `V4L2_CID_MPEG_VIDEO_VP9_PROFILE`, and without that control takes 8 bits
  alone.
- `0123` offers the control with profiles 0 and 2 on each SoC whose table lists VP9. The vendor's
  4.9 driver registers VP9 as 10-bit on all of them.
- On the M20 (6.18.71) Chromium plays 10-bit VP9 on the engine: at 1080p60, 1735 and 1737 pictures
  in 30 s, 129 and 134 dropped; 8 bits as before, 1751 and 1760, 160 and 148 dropped.

## 2026-12-24 — A stream past 4 GiB

- meson-vdec matches a picture to its packet by a stream position of 32 bits, for MPEG-1, MPEG-2,
  MPEG-4, VC-1 and MJPEG. By a host model of the driver's list, each picture after the wrap takes
  another packet's timestamp, to the end of the stream. HEVC and H.264 take theirs in order.
- VP9 does too, but drops a packet whose header the decoder passed unseen, by the same positions.
- `0124` compares the distance of two positions instead.
- On the M20 (6.18.71), one VP9 1080p session of 4517 MiB: without `0124`, 39 packets lost their
  timestamps as the count neared 4 GiB, each later picture took that of a packet 39 further on, and
  the last 39 had none. With it all 11340 are right. HEVC is right to 4581 MiB without it.
- The decode suite passes with both on MPEG-1, MPEG-2, MPEG-4, MJPEG and VP9.
- VP9 goes on past 2 GiB: the firmware limit LibreELEC works around is not met here.
- MPEG-2 loses pictures on long streams with and without `0124`, 59 and 66 of 19080; filed.

## 2026-12-25 — HEVC's workspace refused

- HEVC allocated its workspace, 28.7 MiB in one piece, in the session's first job. Refused, the
  driver aborted the session: both queues in error, and nothing at STREAMON.
- `0125` allocates it beside the VIFIFO, at STREAMON. A refusal there is `-ENOMEM` for the client.
- On the M20 (6.18.71), the refusal forced at the loop of an HEVC clip in Chromium by V4L2: before,
  picture and sound stand until a seek; with `0125` the clip goes on, as Chromium selects its
  decoder anew (`docs/chromium-gles2/worklog.md`).
- HEVC decodes in 16 of 16 cases from 1080p to 4096x2304, 10 bits by picture count alone, and the
  `announced` suite passes, 6 of 6.
- VC-1, the eight FATE samples against software, is the same without `0123` to `0125` and with them:
  SA10091, SA20021 and `ilaced_twomv` exact; SA00040, SA00050, SA10143, SMM0005 and SMM0015 not;
  filed.

## 2026-12-25 — 4K60 in Chromium: the memory; 10-bit video against software

- 6.18.71 with `0102` to `0122`, Chromium 156 by V4L2, 8 s of the decoder's jobs traced in a play:

| Clip                   | Decoded / shown a second | Decoder busy / idle | A job, median |
| ---------------------- | ------------------------ | ------------------- | ------------- |
| HEVC 4K60, 35.4 Mbit/s | 30.6 / 8.8               | 7.93 / 0.04 s       | 33.4 ms       |
| HEVC 4K60, 25.4 Mbit/s | 37.5 / 15.6              | 7.43 / 0.81 s       | 24.1 ms       |
| HEVC 1080p60           | 58.2 / 56.4              | 7.94 / 0.06 s       | 12.2 ms       |

- Busy is a job's whole length, so at 1080p60 it holds waits as well. On the hard 4K60 clip packets
  and picture buffers were there whenever the decoder was idle.
- The decoder alone in linear NV12, the desktop stopped: 67 pictures a second on the hard VP9 4K60
  clip, 52 on the hard HEVC one.
- A plain copy on one CPU: 1085 MiB/s alone, 395 beside the decoder on the hard HEVC clip in linear
  NV12, 1100 alone again.
- mpv on that clip, on its plane in the decoder's compression: 1 picture dropped in 34 s at 59 % CPU
  of 400; Chromium takes 379 %. `perf` over the system shows no hot spot there: 53 % of the busy
  time in Chromium's code, 37 % in the kernel, 8 % in the largest function.
- So the memory is the likely limit of uncompressed 4K60. The CPUs' instructions a cycle, which
  would prove it, are not measured.
- 10-bit 1080p60 against software, 300 pictures, the same by the VA driver and by V4L2: HEVC with B
  pictures 59.9 dB on average, 59.1 at the lowest; VP9 66.6 and 64.4. The decoder gives 10-bit video
  out in 8 bits in linear NV12, and HEVC's figure fits the rounding.

## 2026-12-25 — VP9 1080p60 in Chromium: 55 of 60, and `0108`

- `browser.py` on the next release's kernel showed VP9 1080p60 at 54 to 55 of 60, all of it decoded;
  the released 6.18.70 59.7. The module alone was exchanged on one running kernel, 6.18.71, the mean
  of four layouts each:

| Decoder up to         | Shown of 60 |
| --------------------- | ----------- |
| `0089`, the released  | 58.4        |
| `0100`                | 57.7        |
| `0105`                | 57.9        |
| `0107`                | 57.9        |
| `0108`                | 54.8        |
| `0109`                | 54.1        |
| `0125`                | 54.5        |
| `0125` without `0108` | 57.9        |

- `0108` let VP9 take packets without three CAPTURE buffers in reserve, for a client that queues
  them one by one. None we ship does, so it goes.
- Three repairs that failed: the reserve kept, but one packet taken always, 54.9; a packet taken
  only for a buffer that holds no reference, 55.0; `0109`'s reference table written only when it
  changes, 54.8.
- So VP9 shows its rate only while three CAPTURE buffers stay empty. Why is not known: HEVC takes a
  packet with one ready and shows 58.8 to 60. `video.py`'s suite `ahead` checks for the three.
- `video.py`'s suite `ahead`, a client that keeps every picture, tells them apart: without `0108`
  VP9 makes 13 pictures in 16 buffers of 13 packets, with it 16 of 49.
- The first two of those repairs in the suite `ahead`: 16 pictures in 16 buffers of 17 and of 16
  packets. So packets taken ahead are not what costs the rate; the slow decoders share only that
  they fill every buffer.
- H.264's first 60 pictures after a fresh load of the module, 6.18.71: 1200 of 1200 as software's,
  two files, 10 loads each. Armbian's second reset of the VLD, in the 7.3 series, has nothing to
  repair here: our `vdec_1_start()` powers the memories on before its reset.
- VP9 4K60 shows the same with either decoder, 13 to 15 of 60.
- The series without `0108`, played on 6.18.71: decode, conceal, drain, starve and `announced` pass;
  40 of 40 VP9 seeks right in Chromium, HEVC 1080p60 at 59.3 to 60.0. In lockstep VP9 drained after
  every picture is broken, the drain's filed fault.
- The client that hands its own buffers over one a packet: H.264 and HEVC 600 of 600 in every mode;
  VP9 stops after 130 to 598 pictures, on the released decoder after 0 to 17.

## 2026-12-25 — The bundle's verdict

- 6.18.71 with `0102` to `0125` but `0108`, main's tree, entered by kexec from 6.18.70; the bundle's
  packages, Chromium with `chromium-gles2` 18. No kernel fault, GPU error or refused CMA allocation
  from the start to the end of it.
- `browser.py` by V4L2, on screen a second:

| Clip                   | Passed   | On screen    |
| ---------------------- | -------- | ------------ |
| H.264 1080p60          | 10 of 10 | 58.3 to 60.0 |
| HEVC 1080p60           | 10 of 10 | 58.7 to 60.0 |
| VP9 1080p60            | 10 of 10 | 57.0 to 58.9 |
| VP9 4K30               | 3 of 10  | 25.2 to 30.0 |
| VP9 4K60               | 0 of 10  | 11.3 to 19.0 |
| VP9 4K60, 10 bits      | 0 of 10  | 7.8 to 14.9  |
| HEVC 4K30, with `0108` | 9 of 10  | 27.8 to 32.1 |
| HEVC 4K60, with `0108` | 0 of 10  | 12.3 to 22.9 |

- 40 of 40 seeks each in Chromium: VP9 and H.264 with closed groups; with `0108` still in, H.264
  with open groups, twice, and HEVC with open and with closed ones. HEVC looped for 590 s: no second
  without a picture.
- mpv, 21 plays of 33 s, 4K60 in HEVC and VP9, 8 and 10 bits: none dropped after 3 s, each on its
  plane in the decoder's compression, 85 °C at most. `desktop.py`: 48 pass; `covered-window` and
  H.264 4K30 fail, both filed, and `autostart`, as the test's own script had ended swayidle.
- A screen of 3840x2160 at 60 Hz, by EDID: mpv the same in five clips. Chromium full screen shows
  7.8 to 10.3 of 60, on 2256x1504 10.9 to 15.2.
- The call: the decoder gives up on Chromium's H.264 with status `0x21` in 2 of 2 runs, and Chromium
  goes on in software, 13.7 of 30 pictures a second captured; filed.
- lima: clients killed with up to 100 jobs in flight, two rounds, 0 errors; the desktop started anew
  after it without a reboot. The released kernel was not tried here.
- FFmpeg's client that pauses: 600 of 600 frames, 3 of 3.
- `beside`, two streams at once: 19 of 24 broken, the same 19 on 6.18.70's decoder. Of them:
  - 12, one codec looped while the other opens and closes: FFmpeg's `v4l2m2m` gives nothing after
    the first round of `-stream_loop`, with no other stream too ("capture VIDIOC_DQEVENT").
  - HEVC 10-bit beside a held stream, 3: two by the decoder's 8 bits against the software's 10; the
    one beside VP9 gives no picture.
  - VP9 beside HEVC, HEVC 10-bit or H.264, and H.264 beside VP9: no picture; filed. HEVC and H.264
    beside each other are right.

## 2026-12-25 — A Chromium call's H.264: the decoder stops at a change of size

- Two calls of `browser.py`'s kind on 6.18.71, a 720p30 canvas from OpenH264 to Chromium's V4L2
  decoder, each encoded picture kept before it was decoded: 786 and 761 packets, Constrained
  Baseline, one slice a picture. Chromium moves between 640x360, 960x540 and 1280x720 by itself, 3
  times in each, with a key frame and new headers.
- Both calls lost the decoder: "H.264 firmware made no progress for 400 ms", the session aborted,
  the motion compensation stuck. In the first call 1 picture after its first key frame, in the
  second 3 after the one that brought 960x540, by `frame_num` and Chromium's count.
- The recordings through FFmpeg's `h264_v4l2m2m`, pictures out:

| Recording, software's pictures | 6.18.70's decoder | today's  |
| ------------------------------ | ----------------- | -------- |
| first, 779                     | 779, 779          | 779, 249 |
| second, 755                    | 471, 755          | 755, 471 |

- Each stop is at the key frame of a change of size, packet 249 to 1280x720 and 471 to 960x540, and
  in none of the 8 plays at another place. The same file plays whole the next time, so it is timing
  at that point, not the content alone; and it is no step back.

## 2026-12-25 — The bundle's kernel through U-Boot, by a marker

- 6.18.71, the decoder without `0108`, main's `board.dtb` and `cma=768M`, once by the installed
  U-Boot 2026.10. The box's way back has never been tried, so a hang must not repeat at the next
  power-on.
- U-Boot runs `boot.scr.uimg` on the FAT before `boot.scr`. That script starts the test kernel only
  where raw sector 13000 of the eMMC holds `TVB-ONCE-MARKER!`: it writes the same content back,
  reads it, writes zeros, reads them, and only then runs `sysboot` with a menu of its own. In every
  other case the normal menu follows. The sector lies in U-Boot's slot, behind the 0x695 sectors the
  factory loader reads. 14 cases in U-Boot's sandbox first, on a copy of the FAT.
- Sectors 0 to 253951, all before the root partition, compared from Linux: after the rehearsal with
  6.18.70 and after the test, only sector 13000 differed from the state armed, and it was zero.
- On the network 31 s after the reboot, by `u-boot,version` in the running tree; that tree is main's
  but for what U-Boot adds. No failed unit, no kernel fault, no error line that 6.18.70 lacks.
- Wi-Fi on 5 GHz 0 of 20 lost, Bluetooth finds 11 devices, sound's `hw_ptr` at 48 kHz on HDMI,
  `power_allocator` in charge. mpv: 4K60 in HEVC, VP9 and HEVC 10-bit, none dropped after 3 s, each
  on its plane. Chromium: HEVC, VP9 and H.264 1080p60 by V4L2 decode 58 to 59 a second.
- Back by a plain reboot, 32 s: the marker already zero, U-Boot wrote nothing and ran the normal
  menu. The script is off the FAT, the menu file untouched.

## 2026-12-25 — The bundle's last labwc and Chromium patches, after the verdict

- The verdict ran on the labwc and the `chromium-gles2` before the last ones. With the final two
  (`/usr/bin/labwc` 991e95a7, Chromium e4bf2931), on the same boot of 6.18.71: `desktop.py` without
  its plays fails `covered-window` alone, as before, and `autostart` passes with swayidle running;
  H.264 1080p60 in Chromium 10 of 10, 58.4 to 60.0 of 60. HEVC and VP9 were not played again.

## 2026-12-25 — VP9's drain ended twice, and a scaled picture a quarter high

- The regression on 6.18.71 found two VP9 faults once each: the 1080p drain with CAPTURE first hung
  at "LAST 10", 80 pictures of 90, and 4K scaled to 960x540 gave 6.59 dB. Three repeats of both
  passed.
- The drain: since `0097` the last picture leaves when the ucode reaches the frame written behind
  it. If STOP comes while it decodes, it leaves with the LAST, and the drain's end sent another. The
  client takes that one in its next round, and its CAPTURE queue then gives nothing more.
- 130 drains each, STOP 0 to 12 ms after the ninth picture of ten came out:

| Decoder          | Two LASTs |
| ---------------- | --------- |
| shipping         | 19        |
| `0094`           | 0         |
| `0097`           | 20        |
| shipping, `0127` | 0         |

- All of them within 0 and 1 ms. `video.py`'s drain case `1080-late-stop` stops in that window: VP9
  broken without `0127`, hung at LAST 3, and right with it; HEVC, H.264, MPEG-4, MPEG-2 and MJPEG
  right on both.
- The scaled picture: 1 of 60 sessions wrong, on 6.18.70's decoder too, the same bytes, and 2 of the
  13 in one run of the suite. The whole picture sits in the top 135 rows of 540, row y the right
  one's row 4y, zeros below. So the decoder wrote its 540 rows 960 bytes apart and the client read
  them 3840 apart.
- By the code, `S_SELECTION` and the stream's first header set the size at once, and the header's
  full size wins while the ratio stays. Not shown on the box yet.

## 2026-12-25 — A STREAMOFF during a drain: the driver's worker on freed state

- A test module that held VP9's first header back for 30 ms (0127 in it) crashed 6.18.71 at 341 s: a
  NULL pointer in `mutex_lock`, from `codec_vp9_drain` in the worker `vdec_m2m_drain_work`. FFmpeg's
  close then waited for that worker for good, and new logins behind it. `echo b` to
  `/proc/sysrq-trigger` brought the box back.
- The drain's worker hands out the last pictures from the codec's state; STREAMOFF frees that state
  under another lock. By the code 6.18.70 has it too; not seen there.
- An ordinary drain is not hit: a client that sends STOP and leaves 0 to 200 ms later, 300 rounds in
  VP9 on the decoder without `0129`, none crashed. The stop waits for 50 ms of quiet itself, and the
  worker is done by then.
- The worker waits up to 1 s for input nobody decodes. A size change the client leaves unanswered
  does that: six pictures, a key picture of another size, STOP, and gone after 30 ms crashed the
  decoder without `0129` in the first round, the same trace.
- `0129` ends the worker before the decoder stops. With it: that client 100 rounds each in VP9, HEVC
  and H.264, the other 300 each, no crash; 130 timed drains with one LAST each; `video.py`'s drain,
  ahead, starve and announced pass; 40 of 40 seeks in Chromium in VP9 and in H.264.
- Leaving with the size change unanswered, HEVC gives a kernel warning in each round that stops the
  input queue first, with `0129` (48 rounds) and without (4): it hands its packet back twice.
- A size change after STOP, through FFmpeg, 60 runs each with `0129` and 40 without: VP9 loses a
  picture in 12 and in 12, HEVC in none and in 1, H.264 stops at the change in 8 and in 5. Old.

## 2026-12-25 — The release's meson64 with 0129: boot through U-Boot and the short proof

- 6.18.71, decoder `7cf368db`, main's tree, `cma=768M`, FFmpeg `5baf8c68`, labwc `991e95a7`,
  Chromium `e4bf2931`. By the marker, as this morning: back after 33 s, only sector 13000 changed
  and zero. No failed unit, no kernel warning by the log and the taint; Wi-Fi 0 of 20 lost,
  Bluetooth finds 15 devices, sound's `hw_ptr` at 48,070 a second.
- mpv, 4K60 in HEVC, HEVC 10-bit and VP9: none dropped after 3 s.
- 130 timed drains with one LAST each. The client that leaves a size change unanswered, 20 rounds,
  and the one that leaves in mid-drain, 60 rounds, both VP9: no crash.
- `video.py`: VP9's decode, conceal and scale, and every codec's drain, starve, ahead, announced and
  lockstep pass; the one broken case is VP9 drained after each picture, as before.
- The kernel log's other lines have a cause: six aborts are VP9 clips 4096 wide, refused; ten
  "Missing L0 reference" come from HEVC drained after each picture, the filed fault.
- Chromium, VP9: 40 of 40 seeks right. 1080p60, ten layouts, against the run at 03:54 with the
  decoder before `0127` and an older labwc and Chromium:

| Run                                  | Passed | Mean of 60 | Lowest |
| ------------------------------------ | ------ | ---------- | ------ |
| 03:54                                | 10     | 57.9       | 57.0   |
| 11:41, after 20 min of suites, 77 °C | 8      | 57.7       | 55.4   |
| begun at 56 °C                       | 8      | 57.7       | 55.7   |
| begun at 57 °C                       | 8      | 57.7       | 56.6   |

- The decoder gave 59.8 to 60.2 a second in the three later runs; the display lost the rest. Another
  layout falls below the pass line of 57 each time. Heat is not the cause; what is was not looked
  for.

## 2026-12-25 — The release's regression on the final meson64

- The default profile, 48 min, 6.18.71, decoder `7cf368db`, FFmpeg `5baf8c68`, `tvb-va-driver` of
  `4a36d1ae`. No failure that the run of this morning (decoder `0a539797`) or of 2026-12-19 did not
  have; each step's taint unchanged, by the check new today.
- Worse by more than 10 %: random writes to the eMMC, 9.3 MB/s, against 11.0 on 2026-12-19 and 9.4
  this morning, trimmed before; the M20's earlier runs gave 6.8 to 15.1.
- `beside vp9 1080-by-hevc` gave no picture, the filed fault; this morning's pass was the exception.
- `video.py`'s rates looked lower, VP9 1080p 175 a second against 302. That is the measure's swing:
  six readings each gave 203 to 575 with the decoder before and 238 to 328 with this one. 600
  pictures by turns, four rounds:

| Decoder              | 1080p, s     | 4K, s        |
| -------------------- | ------------ | ------------ |
| `0a539797`, before   | 2.01 to 2.11 | 7.19 to 7.40 |
| `7cf368db`, this one | 1.97 to 2.07 | 7.20 to 7.21 |

## 2026-12-25 — meson64-next 7.3.11 with 0129, and the VA driver's crash

- 7.3.11, decoder `f88256cb`, by kexec from 6.18.70, main's tree, `cma=768M`, `tvb-va-driver`
  `350eda45`, FFmpeg `5baf8c68`, labwc `991e95a7`, Chromium `e4bf2931`. 20 loads of first pictures,
  1200 right. `video.py`'s ahead and all 19 drain cases pass. The client that leaves a size change
  unanswered, 20 rounds, and the one that leaves in mid-drain, 60, both VP9: no kernel line.
  Chromium 1080p60 by V4L2: H.264, HEVC and VP9 10 of 10 layouts each, VP9 58.4 of 60 on average.
- The VA suite there: 98 pass, 20 fail, where 2026-12-22 had 99 and 13. FFmpeg crashes, exit 139. On
  6.18.71 with the release's driver and FFmpeg the same. By four drivers as files, same kernel, same
  FFmpeg: `92cd2242` brought it, its parent passes. The table and the repair:
  `docs/todo/va-driver.md`, "Pictures read after their session". It blocks the release.
- That suite was not run on this box between 2026-12-22 and today, so neither the bundle's proof nor
  the regression saw it.
- One warning in it: VP9's start got no 28.7 MiB from CMA, `mm/page_alloc.c:5423`, with 600 MiB free
  in one run (`docs/todo/amlogic.md`).
- Chromium under Debian's labwc, six films with the bundle's `/etc/chromium.d/tvb-va-driver`: none
  black. One of three plays of VP9 4K60 stood at one damaged picture while the page counted on
  (`docs/todo/amlogic.md`, "VP9 4K60 in Chromium on the M20 moves on to its end").

## 2026-12-25: the repaired VA driver on 6.18.71, and the HEVC core stuck again

- 6.18.71, decoder `7cf368db`, by kexec from 6.18.70, FFmpeg `5baf8c68`, the drivers as files,
  greetd stopped. The bundle's driver fails the size changes, MPEG-2 and `vc1-ap` 12 of 12, 9 by
  signal 11; the repaired one, its pointer into the decoder's mapping out, passes 12 of 12.
- The whole VA suite with it: 98 pass, 19 fail, no crash, no kernel oops. Its last part ran on a
  stuck HEVC core: `gstreamer.vp9-switch` with 1 picture wrong, then `speed.ffmpeg.vp9` at 6.1 fps
  for the usual 63 to 72, and `hevc_v4l2m2m` and `vp9_v4l2m2m` ending in an error.
- 10 minutes later on the same boot: VP9 with 90 of 90 pictures wrong, HEVC at 205 fps. H.264 whole
  at 30. After a kexec into the same kernel VP9 is as wrong. After a boot through U-Boot and a kexec
  it is right, 3 of 3.
- On that boot the speed cases alone: H.264 right, HEVC by VA 81.5 fps, then nothing: off the
  network during `hevc_v4l2m2m`, and still off at 16:31 local, minutes later, the watchdog
  notwithstanding. The kernel log was not streamed.
- Open: whether the bundle's driver meets it too, and 6.18.70.
- It had reset itself: the journal has a boot of 6.18.70 at 21:23 UTC, which never came to the
  network and left no other boot after it, so it was perhaps alive without Wi-Fi. A power cycle
  brought it back.
- 6.18.70 from that power-on, the speed cases: one round right, cut short by my own timeout.
- 6.18.71's shipping decoder from a boot through U-Boot, the same cases: 11 rounds, 70 minutes,
  native HEVC at 73 to 75 fps, VP9 90 of 90 after each, no kernel line.
- 6.18.71 with `hevcport.ko` (`ea15f43e`) under a rougher load, `build/tmp/kernel-va/mix.py`: size
  changes, 40 HEVC and VP9 sessions ended after 0.25 to 1.6 s and damaged HEVC, each with right
  pictures after it. Early in the next 40 such sessions, 243 s after the kernel's start, the box
  hung and reset itself. Its last line is the start of an HEVC session; no oops, nothing more in
  `ramoops`. The port was busy at 0 of 3,600 resets.
- So a reset with memory requests open is not shown, and closing the port alone does not stop the
  hang. The clock around the power switch is left, not proven; CMA was not short: all 15 allocations
  that failed were cut short by the signal that ended their session (`ret: -4`), with 381 MiB or
  more free in one piece. The last came 9 s before the hang, so what such a start leaves behind is a
  second candidate.

- The shipping decoder on 6.18.71, from boots through U-Boot, both `cycles.py` loads on one of them:

  | Load                                                    | Ran                        | Hang |
  | ------------------------------------------------------- | -------------------------- | ---- |
  | HEVC and VP9 sessions ended after 0.25 to 1.6 s         | 840 sessions, 26 minutes   | no   |
  | the whole mix                                           | 643 s after kernel's start | yes  |
  | the whole mix again                                     | 1,260 s, stopped by me     | no   |
  | `cycles.py empty`, power, clock and firmware on and off | 10,000 at 63 a second      | no   |
  | `cycles.py hevc`, one frame a session                   | 10,000 at 13.5 a second    | no   |

- The hang at 643 s came 0.4 s into a native 4K HEVC session, right after the health check; the one
  at 243 s during the health check. The three short HEVC sessions of that check are what both share,
  not the damaged streams, as I first read it.
- Neither lockup detector nor a panic left a line in `ramoops`, though both are on and set to panic:
  every CPU stops at once, as on a bus access that never returns.
- Free CMA after each of the 840 sessions was 654 to 741 MiB, with no fall.
- `hevctrace.ko` (`bff9967d`), which logs each register access to `ramoops`' unused memory, under
  the whole mix: 3,269 s and 49 health checks right, no hang; stopped by me. It slows the driver, so
  this neither clears nor names anything.
- A new load, `mix.py switch`: short sessions of changing size, with Chromium's and the libraries'
  files read and the page cache dropped in a loop. It never got to the sessions. The first health
  check, done 15 and 19 s into the run, had `hevc-main` with 8 of 30 pictures right, on the shipping
  decoder and, after another boot, on `hevc-guard.ko`; VP9 and both size changes were right in it.
  The same first check without that load was right in three of three boots.
- Later on the second of those boots, `hevc-main` and `h264-high`, 8 runs each beside nothing, the
  reads, the cache drops, both, and four busy cores: all right. `hevc-switch` gave 30 of 90 in every
  run, idle too: my script compared it without the suite's scaling, so that says nothing.
- Open: whether the wrong first clip and the hang are one fault, and whether 6.18.70 has either.

## 2026-12-25: `chromium-gles2`'s patch 20 changes nothing by V4L2

6.18.71 by kexec from 6.18.70, the bundle, 2256x1504 by EDID, HDMI not plugged in. Patch 20 sends a
file's H.264 parameter sets with each key frame; Chromium `c15cd880` for `e4bf2931`, by a bind
mount. H.264 alone, as the HEVC core's state was not checked.

| `browser.py`, on screen a second | As shipped   | With patch 20 |
| -------------------------------- | ------------ | ------------- |
| 1080p60, 10 cases                | 57.2 to 60.0 | 58.5 to 60.0  |
| 4K30, the 8 larger               | 16.7 to 22.5 | 17.4 to 22.3  |
| 4K30, 160 px                     | 30.1, 30.1   | 29.7, 30.2    |
| 4K60, the 8 larger               | 7.5 to 12.0  | 7.6 to 12.1   |
| 4K60, 160 px                     | 17.3, 17.7   | 16.6, 17.9    |

- 40 seeks each in clips whose grey names the picture, by V4L2: closed groups 40 right, open 38, at
  1080p and 4K, with it and without, the same two wrong, 357 for 360 and 118 for 120. A seek takes
  0.48 s at 1080p and 1.8 to 2.1 at 4K, both ways.
- No line of the decoder's in the kernel's log in 44 minutes.

## 2026-12-26: VP9 with hidden frames plays to its end through FFmpeg's `v4l2m2m`

`0082` in both FFmpegs, six revisions; the clips noex, plain8 and eight, 4K, 313, 600 and 600
pictures. All on 6.18.71 by kexec; 6.18.70 loses VP9 references on these clips by itself.

- The fault: the device's input was full and no frame came within the 100 ms wait, so sending and
  receiving both answered `EAGAIN`, and `ffmpeg` stopped. The installed 7.1 ends noex at 146, eight
  at 142.
- What made the last revision, each found by a fake V4L2 device or by a player that holds every
  frame: an unbounded queue read the whole film into memory while paused; a stop after the last
  packet never returned; a full queue gave up after 100 ms, which ends a slow consumer's play and a
  flush.
- Now the queue holds 64 packets, and a wait ends 2 s after the last progress.

| Test                                             | 7.1              | 9                |
| ------------------------------------------------ | ---------------- | ---------------- |
| noex, plain8, eight, 9 runs each; noex on 9      | 27 of 27 right   | 9 of 9 right     |
| stop, every frame held; near the clip's end      | 1105 ms, 1004 ms | 1105 ms, 1005 ms |
| pause of 60 s, every frame held                  | 600 of 600       | 600 of 600       |
| one picture a second through `ffmpeg`            | 60 of 60         | not run          |
| H.264, HEVC, MPEG-2, MPEG-4, MJPEG, 720p         | as installed     | as installed     |
| both encoders, 150 pictures                      | 150              | 150              |
| peak memory of the paused player, 24 KB a packet | 34 MB            | 48 MB            |

- plain8 and eight are compared with software over their first 180 pictures, noex whole.
- On 9 it is no slower than the same series without it: noex 8.68 s against 8.82, five runs each
  (revision 4).
- Not run: Chromium, which has a V4L2 decoder of its own.

## 2026-12-27 — the visit: job_ready's fixed decoder and the encoders' power bits

Phases 1 to 4 in one visit; raw logs in `build/tmp/qwen2-jobready/raw-logs/` (visit12.log,
visit34.log).

- The fixed decoder: pictures pass at 320x180, 1080p and 4K beside software's; 200 starts/stops, 40
  seeks and two streams at once, 0 fails; kernel lines since start: 1, the staging warning at module
  load. This boot's dmesg holds the installed module's job_ready WARN from earlier testing (1414 s,
  `irq/33-vdec-mbo`, `codec_h264_g12a.c:1425`) — the bug the fixed module ends, seen here on the
  installed one. The decode-rate case returned None fps on both modules: video.py's rate parse found
  nothing in runs that were otherwise clean.
- The encoders' power bits (0135/0136), not proven: 400 start/stops on the installed encoders and
  400 on the patched builds, 0 fails, 0 kernel lines across the visit; pictures pass on the
  references and on the patched builds' files. hevc patched-vs-installed: 300 of 300 pictures'
  hashes alike. h264: 290 of 300 — and the installed encoder is deterministic (a second
  installed-encode matched the first 300 of 300), so the 10 frames are the patched build's, and
  every one still decodes right beside software's.
- The decodes meant to run beside the encoders had all ended by start 50 of 200, on both builds
  (h264, hevc and vp9: rc 0, then 69, 69 and 0): no start was tried beside a running decode, the
  case the patches are for.
- The box's v4l2m2m encoders take NV12 only: a source without `format=nv12` is refused by the device
  scan as "Could not find a valid device" — which cost the first visit34 attempt its whole run. The
  suite's clips (h264-baseline.mp4, hevc-main.mp4, speed-vp9.webm) decode clean for the side loops.

## 2026-12-27 — off the network for two hours: Wi-Fi, not a hang

- 6.18.71 entered by kexec, idle since 18:15 EST. At 18:28:24 NetworkManager restarted DHCP, a
  second later wpa_supplicant disconnected (`reason=4 locally_generated=1`), then `ssid-not-found`;
  scans found no network again. No kernel line of mt76 or the MMC host. The journal runs to 20:26,
  the minute before the power cycle: the box never hung. Joined again at once after it.
- Decoder modules had been swapped in and out all day; the Wi-Fi driver's patches are the released
  kernel's. Cause unknown.

## 2026-12-27 — the release's smoke test

- The published desktop (labwc 0.8.3-1, Mesa `+tvb4`) from a scratch folder, 6.18.71 with the
  release's tree by kexec. FFmpeg, 91 pictures of three 4K60 films against software's: the published
  kernel and FFmpeg 34 VP9 pictures wrong, H.264 and HEVC right; the new kernel none, with the
  published FFmpeg and with the new. Decoded a second: H.264 29 to 34, HEVC 65 to 72, VP9 82 and 83.
- mpv through `v4l2m2m-copy` on a 4K screen as before, colours right. `dmabuf-wayland` shows nothing
  without the VA driver, old set or new.

## 2026-12-27 — size changes on 6.18.71: a driver draft for the stop, and one for the lost picture

- Under test, all uncommitted. **The stop draft**: the firmware waits at a size change until CAPTURE
  is set up again. **The last-picture draft**, on top: every old picture is handed out before the
  event, then an empty LAST, and only when an event went out. FFmpeg `0083` (the visible size) and
  `0084` (a drain past a size change). FFmpeg is the installed 7.1.6 unless named.
- H.264, one change, 40 plays each, 90 pictures:

  | Module      | Whole | One picture lost | Stopped at the change |
  | ----------- | ----- | ---------------- | --------------------- |
  | installed   | 37    | 2                | 1, 31 pictures lost   |
  | stop draft  | 32    | 8                | 0                     |
  | both drafts | 40    | 0                | 0                     |

  With the visit before, a picture is lost in 19 of 80 plays by the stop draft, 9 of 80 without it.
  Looped, 150 plays each: 2 of 150 on both drafts ended at the change, FFmpeg refused its packet
  (`EAGAIN`), none of 150 on the stop draft alone; one more was seen before the 40. The box's FFmpeg
  is of 25 December and lacks `0082`, which queues packets while the input is full: likely the
  cause, to be shown by the same loop on a package that has it.

- Why a picture is lost, by the code: FFmpeg takes ready pictures before it handles the event, but
  the driver sent the event with the last picture still held. FFmpeg set its queue up anew, and
  STREAMOFF threw the picture away.
- 100 changes, 404 pictures, 20 plays each:

  | Clip  | Module      | FFmpeg        | Pictures out                                 |
  | ----- | ----------- | ------------- | -------------------------------------------- |
  | H.264 | stop draft  | `0083`+`0084` | 388 in 19, one ended by a buffer setup error |
  | H.264 | both drafts | installed     | 388 in 15, 5 with the same setup error       |
  | HEVC  | installed   | installed     | 392 in all                                   |
  | HEVC  | stop draft  | installed     | 392 in all                                   |
  | VP9   | installed   | installed     | 351 to 383, the missing scattered            |
  | VP9   | stop draft  | installed     | 354 to 371, the missing scattered            |

  H.264's 16 and HEVC's 12 are the clip's last ones; `0084` does not bring H.264's back. The setup
  error is EINVAL on a CAPTURE buffer (1, 2 or 3) with no kernel line, four of the five times with
  exit code 0. Whether it is as frequent without the last-picture draft is not measured.

- `0083`: 388 of 388 pictures wrong without it, none with it. With both FFmpeg patches the MJPEG
  48x48 case has no picture of the right size any more; the installed FFmpeg passes it.
- 128x96, 160x120, 128x96, 30 pictures each, 5 plays: the installed module ends after the first 30,
  both drafts hand out all 90, the first picture still unlike software's.
- An event left unanswered, then close: 50 of 50 close at once on all three modules. The event did
  not come within 5 s in 13 rounds on the installed module, 3 on the stop draft, 1 on both.
- A raw client that seeks through a size change: 0 of 40 rounds right in each codec, alike on all
  three modules. `codec_hevc_release` warned of a buffer handed back twice in 20 of 20 of HEVC's
  even rounds, and in 3 of 40 FFmpeg plays of the HEVC clip, 2 of them on the installed module.
- The VA suite's H.264 part on the stop draft: nine cases, 30 of 30 pictures each.
- Wrong turns: 79 of the first 80 plays never ran, FFmpeg without `-y` refusing to overwrite the
  first one's output, which was then compared 80 times. An exit code of 0 hid failed plays until
  each line on stderr counted as a failure.

## 2026-12-28 — FFmpeg's faults at a size change

Five faults of the FFmpeg side, each fixed in the patch that carries its cause; both FFmpeg trees,
the series re-applied over the folds. The two driver drafts are _a job cancelled at a source change
is put aside_, the stop draft, and _the H.264 source change hands out every old picture, then an
empty LAST_, the last-picture draft.

- The race, counted on today's package (patches through `0084`), 20 changes plays each:

  | Module             | Plays ended in `capture buffer[N] initialization (Invalid argument)` |
  | ------------------ | -------------------------------------------------------------------- |
  | stop draft         | 2 of 20                                                              |
  | last-picture draft | 3 of 20                                                              |

  The last-picture draft is not the cause. In the prediction run — the debug module, vb2 debug and
  the v4l2 qbuf/dqbuf events — the wrong state was at QBUF, not QUERYBUF:
  `vb2_core_qbuf: invalid buffer state queued` in all three failures, each right after the filter
  thread's stray QBUF and the decoder's own of the generation (play 7: the stray of index 1 at
  10019.063574, invalid at .065573), and each failure's FFmpeg error names the stray's index. The
  two thread ids are the decoder's and ffmpeg's filter thread, which returns the frames a player
  holds. Each stray comes right after the new REQBUFS, 14 to 72 ms after the old buffers were
  orphaned (`vb2_core_reqbufs: memory in use, orphaning buffers`, 50 to 59 times a play): the filter
  thread read the queue as on before the STREAMOFF, then hung on the queue's lock through the whole
  reinit, and its QBUF landed on the queue that had replaced it. Under the race, by the code: the
  free's refcount drop can precede the release's held-check, which leaves the buffer array to be
  freed under a free that has yet to read it.

- The proof loop: the switch clip, 150 plays, the last-picture draft and today's package: 150 of 150
  whole, 0 stalls. The stalls the earlier loop saw were the missing packet-queueing patch (`0082`).
- The drain's 16: the changes clip gave 388 of 404 in all 40 plays, both drafts — the loss is
  module-independent. One play traced (debug log, strace's ioctls): the drain's STOP goes out once,
  at its start; the change met in the drain ends with its empty buffer, the reinit sets the new
  format, and after that reinit CAPTURE never starts again — no REQBUFS, no STREAMON, no further
  DQBUF — so the drain's next dequeue meets a stopped, empty context and ends the stream at EOF, the
  pictures behind the change never coming out. 16 in the fast plays, 4 when the play is slowed:
  however many packets wait in OUTPUT when the drain begins. The drain now starts CAPTURE again
  after such a reinit. The restart does not always get its turn: a change met just BEFORE the drain
  — the dequeue takes it with draining 0 and goes to the top, the input's end sets draining at the
  empty packet, `if (!s->draining) v4l2_try_start()` is skipped, and the drain's dequeue ends for
  want of buffers — leaves the stream 16 short in about 2% of the locked package's plays (3 of some
  120, no stderr, no kernel line) and in 23 of 195 plays of the 3-size clip. The proof is the debug
  package's drain-end line: those plays ended with `streamon=0 buffers=(nil) draining=1`, the last
  handle_event the change just before the drain and no start after it. The fix is folded into
  `0084`: the end marker starts CAPTURE first while the stream is on, before the STOP that ends the
  input — the driver drops a STOP unless both queues stream, dev-decoder.rst making it a defined
  no-op and the client's duty to have both streaming. A start after the dropped STOP left the driver
  decoding as if more were coming: the bar's seventh changes play hung there, and the logging shim
  proved it — the hung play's log holds the one STOP with CAPTURE off, 24 whole plays hold none, and
  200 plays on the fixed package hold none. A start that fails for good sets draining with the
  error, so the stream ends instead of asking for the start again.
- The clamp taken for the picture: MJPEG 48x48, three pictures, came out 256x144 with both size
  patches and 48x48 with the installed FFmpeg. The driver clamps a stream smaller than its working
  format and announces the clamp as an event in which nothing changed; the compose rectangle is the
  working format, not the picture. The visible size is taken for a change only now. The upper-left
  48x48 of the 256x144 pictures is the installed FFmpeg's 48x48 pictures, md5 for md5.
- The segfault, told by the two cores and the debug package: a clip whose demuxer probe ends on
  another size than the first segment's opens the decoder with the probed one in the context — both
  clips probe 960x540, their first segment is 640x360. At the start G_FMT is asked twice:
  try_start's reads the size the init's S_FMT set (the probed one, coded 960x544), and the one
  ff_v4l2_context_init asks before REQBUFS can read the driver's format after it has parsed the
  first header — the buffers, their lines and their length the new size, while the context keeps the
  probed 960x540. Four pictures go out stamped 960x540 on 640x368 buffers — the debug package's
  ERROR hand-off lines name them, and the cores' frame is that frame (width 960, linesize 640, plane
  353280, buffer index 0) — and swscale reads rows past the 368 at linesize 640 until it runs off
  the mapping's end. The race is at the start, before any held frame: the lock is cleared of it —
  the proof's pkg7 was spared by its own code, whose `0083` took the visible size at every event,
  unchanged ones too, so its first event put the stamp right before the pictures went out; the
  restructured `0083` takes it only at a change, and the installed package has none. Two plays of
  195 died this way; clean plays share the same head — the first announcement's reinit lands before
  the pictures do. The crop filter is innocent of the stamp: the input link, the crop's configured
  and computed sizes and the input filter's last received frame all say 960x540 — the context
  stamped it. The fix (`0085`): both start G_FMT calls go through one function that reads the format
  into a copy, stores it on every success, and takes the size, the sample aspect ratio and the
  visible rectangle with it only when the capture resolution changed — an unchanged driver's compose
  can be its working format, and the 48x48 JPEG needs that kept out.
- The package's bar (`pkg8g`, both module drafts, 2026-12-28): changes 100 plays whole on the stop
  draft; changes3 100 and HEVC 20 whole on each draft; VP9 lost pictures in all 40 plays, 354 to 378
  of 404, and every missing pts ≡ 3 mod 4 — the last picture of a segment, the one before the change
  — on both drafts and on every package, filed under High in `docs/todo/amlogic.md`. The switch
  clip: 29 of 40 whole on the stop draft, the 11 losing one picture at the change, 89 of 90; 40 of
  40 whole on the last-picture draft — the installed module's 5 whole switch plays prove nothing at
  that rate. The one-picture and empty files rc 0 on the package and on the installed, the 48x48
  whole on each draft, the resize suite whole twice, the drains rc 0 on both drafts and on the
  installed's module — h263 excepted, which never reaches `v4l2m2m` on this SoC ("Could not find a
  valid device" on every package and both modules) and is off the drain list.
- The failure cases on the shim, stop draft: the probe's whole play counted 102 capture REQBUFS.
  Case 2, refused from the last one, ended by itself, 400 of 404, the error on stderr. Case 1,
  refused from the 98th, hung, 818,476 refused REQBUFS in its kept log with QBUF stuck at 401: the
  loop is `0030`'s own branch — get_packet's EAGAIN with CAPTURE off, a start that gets ENOMEM, and
  the return without a packet consumed leaves fftools asking again for ever. The fix folds
  `s->failed = 1` into `0030` in both trees, so the stream ends at the input's end. With it
  (`pkg8h`) case 1 ended by itself, 384 of 404, and case 2, 400 of 404, both with the error on
  stderr; changes3 20 of 20 and HEVC 5 of 5 whole on the stop draft, the switch clip 10 of 10 and
  the resize suite on the last-picture draft.
- On the installed module (`7cf368db`), as the patches go out before the drafts: `video.py`'s
  decode, conceal, drain, lockstep, starve, ahead, announced, switch and resize, the package against
  the released `+tvb3`: 156 cases, the same verdicts, no rate worse. `resize` breaks on both, as the
  module stops at the first change: 8 of 404 pictures, 8 of them wrong before, none now. FFmpeg 9
  with the same patches builds and plays changes3 whole.
- VP9's lost picture, three plays under a log of each ioctl: 38 lost, none of them ever handed out,
  and no buffer marked LAST in any change. By the code `codec_vp9_threaded_isr` sends the size
  change's event, then shows the held picture, and never sends a LAST, where `codec_hevc` flushes
  its pictures first and ends with an empty LAST. FFmpeg takes the event whenever no picture is
  ready, and its STREAMOFF drops the one still held.
- Wrong turns: the race's first reading looked for the two QBUFs of one index at the plays' ends,
  where the error comes earlier and the play goes on; the driver's own debug lines were missing from
  the prediction run, the dyndbg setting lost on every play's reload; and the bar's first run proved
  nothing, the package unpacked from its main deb alone, so every play ran the installed FFmpeg —
  the wrapper's version line cannot tell them apart, and the guard now checks the libavcodec the
  play opens against the deb's. The segfault's first reading said a held buffer was unmapped and its
  VA reused; the pointer arithmetic disproved it — the source pointers are consistent with a live
  640x368 buffer read with a 960x540 configuration. The 960 stamp was first read as the next
  segment's, in mid-play: it is the demuxer probe's, at the start. And G_FMT was first read as
  carrying the visible size; the debug lines say it carries the coded one, the visible arriving with
  the compose. VP9's missing pictures were called scattered in the 12-27 table; the full lists
  correct it — every missing pts is ≡ 3 mod 4, the last picture of a segment, the one before the
  change, on both drafts and on every package. And the failure-case hang was first put at
  `v4l2_m2m_dec.c`'s `:297` skip, whose fail label drops the packet; the refused REQBUFS are
  `0030`'s branch, which returns the error without a packet consumed.
