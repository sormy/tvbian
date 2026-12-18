# Import bring-up

**Deprecated once the generic image works** (`docs/todo/generic-image.md`): a box with no board
directory then boots it, U-Boot translating its stock tree with `dtcx2` and `tvb-install` writing
the box's whole tree, which hand-written imports cannot match at scale. Until then this route
stands. The tables of where each family's image keeps its files stay, for reading a stock image.

A board built from its stock firmware image with no box in hand, beside a similar board already
here. The riskiest route: no box boots its image before an owner does, so a wrong tree, loader or
DRAM init reaches a box unseen. It has no validation of its own: an owner's report is all that
comes, and it is coarse, the box boots or not, Wi-Fi works or not. Each report fills only the lines
it names; the rest stay ❓. Reserve `BOARD_SUPPORT=not_tested` for an import with no hardware test
run.

## Do

1. **Identify the board** from an owner's PCB photos and a seller or vendor page: the silkscreen
   gives `BOARD_PCB`, the parts give SoC, RAM, eMMC and radio, the case gives the ports. With no
   page, `BOARD_NAME` is the PCB marking. If the name is also used for other PCBs, add the PCB or a
   version to the ID, unless the human decides otherwise. Settle the ID before naming any file:
   renaming it later renames the package on every box.
2. **Tie the image to that board** before creating anything: read the source's whole thread; the
   image's tree must match the photos and the vendor's spec (RAM type, Ethernet PHY, radio bus). An
   owner's boot log or carved tree that matches is the strongest proof.
3. **Unpack it** in scratch, on the host: the loader with its DRAM init, the kernel tree, the U-Boot
   tree and the radio's files, each where its family's image keeps it (below). Take every file from
   one image: the newest one that matches the box. An owner's dump only confirms the match.
4. **Classify the DRAM init** against the SoC vendor's public blobs: equal is the public blob, a few
   bytes off is vendor tuning, no match is the vendor's own build. Note it in the worklog.
5. **Write `board.conf`** from the closest board's, with `BOARD_SUPPORT=not_tested`, and its
   `BOARD_FACTS`: `sdio=<vendor:device>`, the radio's SDIO ID, read from `SDIO_ID` in
   `/sys/bus/sdio/devices/*:1/uevent`, or from its module marking until a box is read, saying which.
6. **Write the trees**: empty patches, then `./build.sh board-dtb <board>` and `uboot-dtb <board>`;
   apply the family's recipe from the closest board's patch. Per-board rows (names, LEDs, remote,
   radio UART, Ethernet) come from this factory tree, the image's files and the photos, each naming
   its source. A sibling's value is a question, not a row: ask, never guess or eliminate. Search the
   tree and the image's settings files before calling a part absent. If no `dtcx` base reads this
   vendor's kernel, add the base and its translation first (`trees.md`, `family.md` step 7). The
   remotes come from `src/remote-mapper`: every remote stock knows, each key canonical, a keymap for
   mainline and the `ir_keyN` nodes for Rockchip's vendor kernel.
7. **Build**: `./build.sh loader <board>`, `uboot <board>`, `board <board>`, `image <board>`.
8. **Review before it ships**, a second pass over everything the image writes: every hunk of the
   patches read against this factory tree, every per-board row against its named source, the loader
   and DRAM init the image's own. Run `conversion.md`'s checks that need no box: V1, and V3 to V6.
   If an owner runs another tree on the box, compare it with ours by `semdiff` and explain each
   difference. The owner approves the import before a release carries it.
9. **Document**: `board.md` with `identity.md`'s sections, the Test report and the image's source;
   `dtb.md` and `worklog.md`; the board's rows in `README.md` and its family's README, marked ❓.
   Each open question goes on the board's todo page as one step an owner can do, booted from the
   image on an SD card.

## Where each family's image keeps it

Rockchip, an `RKFW` image:

| Part                    | Where                                                         |
| ----------------------- | ------------------------------------------------------------- |
| loader                  | `RKFW` header: offset and length at byte 25                   |
| partitions              | the `RKAF` archive after it                                   |
| `factory_board.dtb`     | `boot.img`'s `RSCE` resource, `rk-kernel.dtb`                 |
| `factory_uboot.dtb`     | `uboot.img`, a FIT: its `fdt` image                           |
| `factory_idbloader.bin` | the loader's FlashHead, FlashData, FlashBoot, padded to 2 MiB |
| radio files             | `super.img`, sparse: `vendor`'s `/etc/firmware/`              |
| public DRAM blobs       | rkbin's `bin/rk35/`                                           |

- The loader's entries are RC4 per 512 bytes; the whole buffer through RC4 also starts `RKNS`, then
  garbage.
- Older DRAM inits print `DDR V1.05`, newer `ddr-v1.11`.

Allwinner, a PhoenixSuit `IMAGEWTY` image, unencrypted where it starts `IMAGEWTY` in clear:

| Part                 | Where                                                                 |
| -------------------- | --------------------------------------------------------------------- |
| items                | a 1 KiB header, then a 1 KiB entry each: name, length, offset         |
| `factory_board.dtb`  | `sunxi.fex`: the kernel's tree, which U-Boot also reads               |
| `factory_boot0.bin`  | `boot0_sdcard.fex`; a box's eMMC copy adds what boot0 trained         |
| DRAM tables          | `sys_config.fex`: `[dram_para]`, `[dram_paraN]`, `[dram_select_para]` |
| PMIC boot voltages   | `sys_config.fex` `[power_sply]`, 1000000 + mV                         |
| recovery key         | `sys_config.fex` `[key_boot_recovery]`, where the tree has none       |
| `factory_config.dtb` | a 5.4 image's `boot_package.fex`: the tree inside item `u-boot`       |
| remote keymaps       | `super.fex`, sparse: `simg2img`, then `remote-mapper layouts`         |
| kernel               | `boot.fex`'s banner; `vmlinux.fex`, bzip2 over a tar of the vmlinux   |
| radio files          | `super.fex`, Android sparse: `vendor_a`'s `/etc/firmware/`            |
| public DRAM settings | U-Boot's sunxi DRAM defconfigs                                        |

- An entry's name is at byte 0x24, its length at 0x12c, its offset at 0x134; the count is the
  header's word at 0x3c.
- `vmlinux.fex` is the vendor kernel with its symbols. `llvm-objdump` shows what its drivers do,
  such as how it picks the CPU's speed bin or drives a front panel.
- A remote's layout file, `customer_ir_<usercode>.kl`, is named after its NEC address. It covers
  every remote the vendor ships on that address, so it has more keys than one remote.
- `[dram_select_para]` picks a table by strap pins; which one a box runs is what its eMMC copy
  trained, and an image may change one table and not the others.

Amlogic images are not run yet.

## Reading a vendor driver's code

A driver built into the vendor kernel, with no source, is read in the image's `boot.img`. In the
build environment's container, which has GNU `grep` and `objdump`, cut the kernel out of `boot.img`
(its page size is the header's word at byte 36), then find where one of the driver's own log strings
starts:

```sh
dd if=boot.img of=kernel bs=2048 skip=1
grep -aboP '[^\x00]*leds_clk = %d' kernel | cut -d: -f1 | xargs printf '%x\n'
```

The code loads that address as a page and an offset: for `19995ab`, `adrp` to `0x1999000`, then
`add` of `#0x5ab`. Find that pair, then disassemble around it:

```sh
objdump -D -b binary -m aarch64 kernel | grep -A4 'adrp.*0x1999000$' | grep -B4 '#0x5ab$'
objdump -D -b binary -m aarch64 --start-address=0xdc2600 --stop-address=0xdc2800 kernel
```

A constant moved into the register `printk` prints is the value the driver used. A Rockchip GPIO
number is bank × 32 + port × 8 + pin, ports A to D as 0 to 3: 148 is GPIO4 C4. A pin toggled high
then low per bit is the clock.

## Bites

- **A download's name is not the board, nor is what its image shares with others**: a DRAM init or a
  tree built on a vendor's evaluation board can sit on several boards. Match the tree to the photos'
  chips.
- **One unit's radio is not the board's**: a vendor fits whichever module it buys, and its image
  ships every one's firmware, its tree's radio entry a placeholder. An owner's log or a module's
  marking names that unit's chip; the board depends on a firmware package that carries every chip
  the image's firmware directories name.
- **A property's name is not its wiring**: a vendor driver can ignore its node, or name its pins the
  other way round. Where its log disagrees with the tree, its code decides (above). An unexplained
  disagreement is a question, never a note the row ships past.
- **Every remote stock knows is mapped, not the one in the photo**: a batch may ship any of them.
  The photo's remote names the keys `remote-mapper` leaves waiting, such as its app buttons; which
  table is the bundled one, where several fit, is the driver's `code_print`, one owner step on the
  todo page.
- **An image can be older than the boards in the field.** Its driver and firmware dates against an
  owner's boot log show it; read a chip's revision from that log, not from what the image supports.
- **A node is not a part, a name not a use**: every factory tree enables `sdmmc`, slot or not; a
  `pwr-wifi` LED can be the box's only LED.
- **A calibration file fits the board** when it equals the image's own in every enabled value; a
  vendor's template shared by every box is not evidence either way.
- **Shared tools change only for a tied image.** An unchecked image's quirk is not a reason to widen
  a build script.
- **A forum's dump can be carved from the vendor image**: hash its tree against the image's before
  taking it as the box's.
- **An image is not a dump**: no per-unit data, MACs or DRAM training.
- **Several images of one box differ.** Compare their trees, ignoring phandles, and their DRAM
  settings. Use the newest image that matches an owner's dump, and take every file from it.
- **An owner's pull request made for another distribution's kernel can't be merged.** Its tree uses
  that kernel's drivers. Keep its photos, dumps and measurements, and compare its tree with ours.
- **Sellers reuse photos of similar models.** Use a listing photo only if the case shows the board's
  name and the ports match the PCB. The front panel's icons can differ between listings.
- **Check the DRAM voltage when the family has not had this RAM type before.** Our U-Boot's
  defconfig is another board's. A DDR3 box left at LPDDR3's 1.2 V does not start.
- **Allwinner's 5.4 trees leave the PMIC rails at their full range.** Its U-Boot sets them from
  `sys_config`, but mainline's MMC driver may raise a 1.8 V I/O rail to 3.3 V. Fix each rail to the
  voltage `sys_config` gives it.

## Marks

| Line                                        | Mark                       |
| ------------------------------------------- | -------------------------- |
| identity, trees, loader, build              | ✅ where the files show it |
| SoC block identical to a sister's           | 🟡, the sister named       |
| board wiring, per-unit values, anything run | ❓                         |

One fact moves a claim one mark, never from one end to the other.

## Check

- [ ] **P1** The board identified from an owner's photos and a seller or vendor page
- [ ] **P2** The image tied to that board, the evidence recorded
- [ ] **P3** The DRAM init classified
- [ ] **P4** The factory trees decompile with no cell left a number
- [ ] **P5** The recipe applied; every per-board row names its source, or was asked
- [ ] **P6** `loader`, `uboot`, `board` and `image` build
- [ ] **P7** `BOARD_SUPPORT=not_tested`; `board.md` names the image's source
- [ ] **P8** The Test report marks only what the files show; each 🟡 names its sister
- [ ] **P9** `conversion.md`'s V1 and V3 to V6 pass; any owner's tree is compared and explained
- [ ] **P10** Each open question is one owner step on the board's todo page
