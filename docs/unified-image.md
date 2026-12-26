# The unified image and USB boot: how they work

One image for every box of three families: Rockchip, Allwinner H616 and Amlogic GXL. It goes on an
SD card or a USB stick, reads the box's own Android device tree from the eMMC at boot, and
translates it for our kernel. The user's guide is
[unified-image-install.md](unified-image-install.md); open work is in
[todo/generic-image.md](todo/generic-image.md).

✅ seen on a box · 🟡 likely, read from binaries or source · ❓ never run · ❌ tried and failed

## Where it stands (2026-12-25)

| Family             | From an SD card                 | From a USB stick          |
| ------------------ | ------------------------------- | ------------------------- |
| Rockchip RK3528/18 | 🟠 the 3518, by hand: see below | ❓ parts probed, below    |
| Allwinner H616     | ❓ loader built                 | ❓ not designed           |
| Amlogic GXL        | ❓ loader built                 | ❓ `aml_autoscript` built |

- The 3518 boots to a login from a card with an earlier, Rockchip-only layout. Each boot needs the
  card's UHS modes removed at U-Boot's prompt, or the kernel does not find its root.
- The three-family layout is built and checked on the host; no box has booted it.
- The image's only kernel is Rockchip's `rk35xx-next2`. An H616 or GXL box gets as far as U-Boot
  until the image has a kernel for it.
- `tvb-usbboot`, the tool that turns USB boot on, changes a dump of an eMMC so far, not a box:
  Amlogic GXL and 64-bit Rockchip there and back, the other firmware refused
  (`src/tvb-usbboot/README.md`).
- USB boot itself is proven on Amlogic with the M20's own image: `amlcmd` sets the environment, the
  stick boots, and Android is back without it. The unified image has not been tried that way.

## The image

An MBR, since the H616's boot ROM reads its loader where a GPT's entries would be. Offsets are
512-byte sectors:

| Sector | Holds                                          | Read by                                 |
| ------ | ---------------------------------------------- | --------------------------------------- |
| 16     | `sunxi-h616.bin`: SPL, BL31, U-Boot            | the H616's boot ROM                     |
| 16384  | `rockchip.itb`: the router, BL31s and U-Boots  | the SPL in the eMMC's factory idbloader |
| 32768  | FAT, 16 MiB: `aml_autoscript`, `meson-gxl.bin` | the stock Amlogic U-Boot                |
| 65536  | ext4 root file system, rules in `/boot/dtx`    | our U-Boot, then the kernel             |

It carries no DRAM init for Rockchip or Amlogic: the box's own runs first, from the eMMC. The H616's
SPL takes its DRAM settings from the factory boot0 on the eMMC. An eMMC without its factory loader
therefore starts nothing from this image, and an H616 box with TVBian installed has lost its boot0.

Our U-Boots only read the eMMC, and save no environment.

## From power-on to TVBian, by family

**Rockchip**

1. The boot ROM runs the eMMC's idbloader: DRAM init, then the SPL.
2. The SPL looks for a FIT on the SD card before the eMMC, and loads the card's.
3. Its firmware is our router. It reads which SoC this is, and starts that SoC's BL31 and U-Boot. On
   a SoC it does not know it stops; the box boots its eMMC once the card is out.

**Allwinner H616**

1. The boot ROM tries the SD card first, and runs our SPL from sector 16.
2. The SPL reads the DRAM settings from the eMMC's boot0, then starts BL31 and U-Boot.

**Amlogic GXL**

1. The eMMC's stock U-Boot runs, and its environment decides what comes next.
2. `aml_autoscript`, run once, saves an environment that tries the card, then a stick, then Android.
3. On each later boot the stock U-Boot loads `meson-gxl.bin` and starts it with `go`.

**Then, on all three**

1. Our U-Boot's preboot loads the rules from `/boot/dtx` and runs `dtx`, which finds the stock tree
   on the eMMC and translates it.
2. `extlinux` starts the kernel with that tree. Where `dtx` fails, U-Boot's own generic tree is
   used.

## USB boot: what it has to do

For a box with no SD slot. The order is **the SD card, then a stick in any USB port, then the
eMMC**:

- a preference, not a replacement: with no card or stick in, Android boots as before;
- it stays on until turned off;
- the idbloader, keys, MAC address and DRAM init are never written.

`tvb-usbboot enable`, on a host connected to the OTG port, saves what it will change, then writes.
`tvb-usbboot undo` puts the factory settings back from what the box holds: on Rockchip the second
U-Boot FIT, never written; on Amlogic the old value, kept as a variable. The saved copy is for a box
that lost them.

| Family    | Written on the eMMC                  | How the factory U-Boot starts ours          |
| --------- | ------------------------------------ | ------------------------------------------- |
| Amlogic   | the saved environment                | `fatload`, `go`                             |
| Rockchip  | the first U-Boot FIT, 16384 to 20479 | `booti`, or through the stub                |
| Allwinner | not decided                          | its U-Boot has no USB storage: not designed |

## USB boot on Rockchip

The factory U-Boot saves its environment nowhere, so the setting goes into the default environment
built into its binary, and the FIT's sha256 is recomputed. ✅ On the 3518 the SPL accepted the
patched U-Boot, which looked for a stick, found none, and booted Android.

The rest depends on the factory firmware. Read from the 14 RK3528 and RK3518 images we hold; no
other Rockchip SoC has been checked:

|                      | 64-bit                          | 32-bit                            |
| -------------------- | ------------------------------- | --------------------------------- |
| Seen in              | HK1, H96 Max RK3528, X88 Pro 13 | 3518, 3518D, M2 Plus, R69-1       |
| The FIT's `uboot`    | `arch = "arm64"`                | `arch = "arm"`                    |
| Android's kernel     | arm64 5.10                      | ARMv7 6.1                         |
| EL2                  | U-Boot has code to use it 🟡    | unused: ✅ 3518, 3518D, 🟡 others |
| Starts our U-Boot by | `booti` ❓                      | the stub ✅ 3518                  |

### Why the 32-bit variant needs a stub

BL31 starts U-Boot in the state its FIT names, here 32-bit, and nothing below BL31 can change that.
❌ `bootm`, `bootz` and an Android image cannot start a 64-bit U-Boot. ❌ Rockchip's own BL31 call
for it answers "not supported" on both RK3528 versions there are, v1.20 and v1.21.

The stub is 8 KiB of our 64-bit code that takes the `uboot` place in the FIT, so BL31 starts it at
EL2:

| Level | Today                        | With the stub |
| ----- | ---------------------------- | ------------- |
| EL3   | BL31                         | the same      |
| EL2   | unused                       | the stub      |
| EL1   | factory U-Boot, then Android | the same      |

1. **At power-on** it starts the factory U-Boot in 32-bit mode, as BL31 did.
2. **Under Android** it stays in memory. Android's calls to start, suspend or resume a core carry a
   32-bit address, which BL31 would now enter in 64-bit. The stub gives BL31 its own address, then
   drops the core to Android's in 32-bit mode. Every other call passes through.
3. **With a stick in**, the factory U-Boot loads our U-Boot and asks the stub to start it. The stub
   hands EL2 over and is gone for that boot.

The 3518's state, 2026-12-25, from an SD card:

| Step                                                      | State                            |
| --------------------------------------------------------- | -------------------------------- |
| The factory SPL checks and loads the changed FIT          | ✅ every sha256 `OK`             |
| BL31 starts the stub at EL2, the stub the factory U-Boot  | ✅ `CPU: AArch32`                |
| The factory kernel starts four cores, and turns them off  | ✅ 50 rounds                     |
| It sleeps and wakes                                       | ✅ by a timer; ❓ by the remote  |
| Its memory, `0x1f0000` to `0x1f1fcf`, is out of its reach | ✅ its RAM starts at `0x200000`  |
| The stub starts our U-Boot, then Linux on four cores      | ✅ with OP-TEE's memory reserved |
| Android itself, cold boots, a factory reset               | ❓ its kernel alone was run      |
| Our U-Boot reads a stick on an RK3528                     | ❓ its USB hosts come up         |
| The same from the eMMC's FIT                              | ❓                               |

**OP-TEE stays resident under ours.** The factory one owns `0x08400000` to `0x08bfffff`. Our U-Boot
and the tree must reserve it, on both variants, or Linux dies on touching it: not done yet.

### What `enable` must refuse

A stub that hangs blocks Android too, and the recovery button with it, as U-Boot reads that button.
The SPL's second FIT copy helps when the first is damaged, not when it hangs. A box with no SD slot
is then recovered through maskrom only. So `enable`:

1. saves both FIT slots on the host, and checks the copy, before it writes;
2. tells the variant by the `uboot` image's `arch` and BL31's checksum;
3. refuses a FIT, a BL31 or an environment it does not know, and an SPL that checks signatures
   (`Verified-boot` other than 0);
4. leaves the factory FIT in the second slot;
5. reads back what it wrote.

It ships for a variant once Android has passed cold boots, reboots, suspend and a factory reset with
the change in place, and recovery through maskrom has been shown on a box.

## Build

```sh
./build.sh image unified            # host -> build/out/images/tvbian-unified-<suite>-<date>.img.xz
```

| Part                                 | Where                           |
| ------------------------------------ | ------------------------------- |
| the image's layout, `aml_autoscript` | `image/unified.sh`              |
| the loaders and the router           | `src/u-boot-one/`               |
| the tree translation, in U-Boot      | `src/dtx/`                      |
| turning USB boot on and off          | `src/tvb-usbboot/`              |
| the rules it carries                 | `UNIFIED_RULES` in `build.sh`   |
| U-Boot patches                       | `patches/u-boot/`               |
| what was tried, with the logs' names | `docs/generic-image/worklog.md` |
