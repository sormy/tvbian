# Stock dump

The factory firmware is the board's specification, and the only reference once the box is gone. Its
image in `backup/` is required; a capture from running Android is optional, worth taking where a
shell on stock is at hand.

## Do

1. **Optional: from a shell on stock**, serial, `adb` or `ssh`, most useful for a new family or
   chip: a dump carved from the image has no `dmesg` or `getprop`. Text files and small binaries fit
   serial, each `gzip | base64` on the console and its SHA-256 checked on the host, a 1 MiB file in
   about two minutes at 115200.
2. **`stock/<board>/`, local, never in the repo**, what that shell gave; the rest comes from the
   factory image in `backup/`. Both are evidence to reason from: fed to the AI, they land in the
   repo only as what they showed, digested into `board.md`. Hundreds of boards' dumps would take the
   repo past its host's free limits.

   | File                                                     | What                                  |
   | -------------------------------------------------------- | ------------------------------------- |
   | `README.md`                                              | how and when; the identity table      |
   | the bootloader stages                                    | idbloader or BL2, TEE/trust, U-Boot   |
   | `board-runtime.dtb`                                      | the tree after U-Boot edited it       |
   | `firmware/`                                              | every chip's and SoC block's firmware |
   | `boot.log`, `dmesg.txt`, `cmdline.txt`                   | the boot, from power-on               |
   | `getprop.txt`, `kernel-config.txt`                       | the build                             |
   | `cpuinfo.txt`, `meminfo.txt`, `iomem.txt`                | the SoC and its memory                |
   | `partitions.txt`, `gpt.bin`, `emmc-identity.txt`         | the eMMC                              |
   | `lsmod.txt`                                              | the vendor's drivers                  |
   | `gpio.txt`, `pinmux.txt`, `regulators.txt`, `clocks.txt` | the wiring state                      |
   | `cpufreq.txt`, `thermal.txt`                             | the factory OPPs and trip points      |
   | `devfreq.txt`                                            | the GPU's and DDR's ladders           |
   | `input-devices.txt`, `leds.txt`                          | buttons, remote, LEDs                 |
   | `iw-list.txt`                                            | the Wi-Fi's modes, bands and rates    |

   The README's identity table: product properties, build, kernel version, the SoC's own ID,
   silkscreen.

3. **The factory trees** → `boards/<board>/factory_board.dtb`, and `factory_uboot.dtb` where we
   build U-Boot from it: carved from the image at the `d00dfeed` magic in the boot partition, the
   size in the next four bytes.
4. **The bases**: vendor or mainline and the version of the kernel and U-Boot, from the boot banner,
   `/proc/version` and the binaries' strings, set the `_DTB_SOURCE` bases in `tools/dtxpy/bases/`. A
   base's source is the SoC vendor's own repository where it publishes one; else the base says which
   it uses and why. A missing base is written, never routed around.
5. **What differs per unit**, from stock's boot log and runtime tree: RAM size and ranks, the eMMC's
   mode, clock and tuning, the SoC's bin. Each is detected at boot by our loaders, never built in.
6. **The vendor's own matrices**: every codec, profile, depth and largest size from the datasheet or
   user manual.
7. **Stock's front panel and remote, from everything that defines them**, never the tree alone: a
   tree node often holds only pins, while the segment map, the icons and the keymap live in a
   module, a service or a config file. Search the whole image on the host, its partitions mounted,
   by file name and by content, such as
   `grep -ril -e vfd -e 1628 -e led_time -e keylayout -e remote`, and record in `board.md` what each
   place says and where it is:

   | Where                  | What to look for                                                  |
   | ---------------------- | ----------------------------------------------------------------- |
   | the factory tree       | the panel's node and pins; the IR node's address and key table    |
   | vendor kernel modules  | `lib/modules/*.ko` on every partition: names, strings, parameters |
   | the vendor kernel      | a built-in driver, read as `import.md`'s vendor driver section    |
   | init scripts           | `etc/init/*.rc`: a panel or remote service, its binary, its args  |
   | services, their config | that binary's strings; its `*.conf`, `*.cfg`, `*.tab` files       |
   | key layouts            | `usr/keylayout/*.kl`, the remote's named after its address        |
   | apps                   | an APK driving the panel, by its package name                     |

   A driver found in code, built in, a module or a service, gives its map to `src/display-mapper`,
   which writes the tm16xx tree node from the driver's own drawing calls: `scan` names the recipe
   that matches the driver, and a driver no recipe knows is mapped by hand and becomes one.
   `src/remote-mapper layouts` copies every `usr/keylayout/` folder out of the image; with the tree,
   `remote-mapper` reads every remote stock knows.

## Bites

- **Never take a tree from `/proc/device-tree`**: U-Boot has edited it, even the SoC's `compatible`.
- **The proof a base decodes the blob is not provenance**: never claim the factory tree came from
  the base's source.
- **Odd RAM sizes are known trouble** (1.5 GB, 3 GB): search the DRAM blob's values (`para1`,
  `para2`, `tpr13`) and the size against public reports before the first boot.
- **Kept out of the repo**, `backup/` and `stock/` holding them locally: every dump and log, and
  above all the per-unit window, DRM and attestation keys, secure storage, Wi-Fi credentials,
  anything naming the owner, a traceable MAC. The factory trees in `boards/<board>/` are the
  exception: small, and the build needs them.

## Check

- [ ] **D1** If stock Android gave a shell, its captured files (`dmesg`, `getprop` and the rest) are
      in the local `stock/<board>/`, and what they show is in `board.md`
- [ ] **D2** For a new family or chip, its README's identity table is filled
- [ ] **D3** The factory trees are carved from the image
- [ ] **D4** Nothing kept out is in the repo
- [ ] **D5** The `_SOURCE` bases are named, with versions and their source
- [ ] **D6** The per-unit values are listed in `board.md`, each with how it is detected
- [ ] **D7** No dump or log from `stock/` or `backup/` is in the repo
- [ ] **D8** The vendor's codec matrix is recorded
- [ ] **D9** Every place stock defines the front panel and the remote is in `board.md`, with what it
      says
