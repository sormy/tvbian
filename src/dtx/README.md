# dtx: device tree translation in C

dtx takes the device tree a box carries and writes the variant TVBian boots: today a vendor tree in
mainline's dialect, the tree `tools/dtxpy/translate.py` writes, from the blob alone; any input, a
mainline tree or another distribution's among them, is the goal (`docs/todo/generic-image.md`). It
is written for U-Boot. A generic card boots a box nobody has seen: U-Boot finds the stock tree on
the eMMC, dtx translates it, and the kernel boots on the result.

It needs libfdt and the C library's string functions, nothing else; the caller reads the disk and
inflates gzip. It never parses DTS text: what needs a parser, a preprocessor or a network is done on
the host, once per vendor dialect, into a rules blob.

| Step                                           | Runs on | Does                                                      |
| ---------------------------------------------- | ------- | --------------------------------------------------------- |
| `tools/dtxpy/rules.py <source> <target> <out>` | host    | compiles a `.translate.conf` and mainline's SoC tree      |
| `dtx_stock()`                                  | U-Boot  | finds the stock tree where its vendor's eMMC keeps it     |
| `dtx_stock_config()`                           | U-Boot  | finds `sys_config`'s tree, where kept apart from it       |
| `dtx_stock_facts()`                            | U-Boot  | reads facts from the files stock installs for its board   |
| `dtx_detect()`                                 | U-Boot  | picks the rules blob whose `detect` lines the tree meets  |
| `dtx_translate()`                              | U-Boot  | the stock trees and the radio's ID in; the tree, a report |

## Build and test

On the host, with libfdt and zlib (Debian's `libfdt-dev` and `zlib1g-dev`, Homebrew's `dtc`) and a
`dtc` on PATH where the tests compile a tree:

```sh
make -C src/dtx                 # dtx, the host command
make -C src/dtx test            # the C unit tests
python3 -m unittest tests.test_dtx   # the unit tests, and parity on a fixture
tests/dtx_boards.py [board...]   # parity on every board's factory tree
tests/dtx_stock.py [board...]    # the stock tree in every backup/ image is factory_board.dtb
src/dtx/tests/test_backups record <disk.img> src/dtx/tests/backups/<board>.reads.gz [<soc> <ram>]
```

```sh
tools/dtxpy/rules.py kernel-h616-vendor-4.9 kernel-h616-mainline-6.18 h616.rules
src/dtx/dtx detect boards/<board>/factory_board.dtb *.rules
src/dtx/dtx translate h616.rules boards/<board>/factory_board.dtb board.dtb
src/dtx/dtx translate --config factory_config.dtb --fact sdio=c8a1:0082 h616.rules \
    factory_board.dtb board.dtb            # a 5.4 image's sys_config; a fact about the box
```

`translate` prints the report one entry a line: kind, what, where, tab-separated.

```sh
src/dtx/dtx stock /dev/mmcblk2 stock.dtb               # box: its eMMC
src/dtx/dtx stock emmc.img stock.dtb gxlx2 2g          # host: an Amlogic dump, its entry
src/dtx/dtx config /dev/mmcblk2 config.dtb             # box: sys_config's tree, if apart
src/dtx/dtx facts emmc.img                             # host: the facts stock's files state
```

## Where the stock tree is

`dtx_stock` tries each layout in turn, and takes a tree only where `fdt_check_header` passes and it
fits its container. Of an installed box's eMMC, only Allwinner's boot package survives `tvb-install`
(the H313's, ✅): a Rockchip install replaces the GPT and an Amlogic one the DTB in `reserved`.

| Vendor    | Where                                                                    | The tree                                    |
| --------- | ------------------------------------------------------------------------ | ------------------------------------------- |
| Allwinner | boot package (`sunxi-package`) at sector 24576, its copy at 32800        | item `dtb`                                  |
| Rockchip  | the GPT's `boot`: Android boot image to v2, its second stage an `RSCE`   | entry `rk-kernel.dtb`                       |
| Amlogic   | `reserved` at 36 MiB (`MPT`), 4 MiB in, its copy 256 KiB on; gzip or not | the multi-DTB's entry by SoC, platform, RAM |

A tree kept as a file by a Linux install (Armbian, LibreELEC, TVBian) is not found yet: the goal is
that U-Boot reads it by its boot config and dtx translates it like any other
(`docs/todo/generic-image.md`).

**`sys_config`**, Allwinner's board settings: the PMIC's rails (`power_sply`), the recovery key, a
bank's bias. A 4.9 package's U-Boot merges it into item `dtb` under `/soc`. A 5.4 package keeps it
in a tree packed inside item `u-boot`, 4-byte aligned, which `dtx_stock_config` finds and
`dtx_translate` merges as the 4.9 U-Boot does: each section the kernel tree lacks, under its `/soc`,
its unit address dropped; a pin on its bank's controller by the conf's `config-pins`.

An Amlogic multi-DTB (`AML_`, version 2) names each entry by SoC, platform and variant, its RAM.
Stock U-Boot picks one by SoC and platform built into it and the RAM it measures; the M20's logs
`gxlx2`, `p291`, `2g`. dtx takes the SoC and the RAM size from its caller and the platform from
stock Android's `/build.prop` (`ro.board.platform`) in the MPT's `vendor`, and refuses anything but
one match. Where no entry has that platform, or `build.prop` names none, it matches SoC and RAM
alone.

## Facts from stock files

`dtx_stock_facts` reads files stock Android installs for its board and turns each into a fact, as
`BOARD_FACTS` writes it on the host. It reads only: the GPT's `super`, Android's liblp metadata 12
KiB into it, the logical partition `vendor` by its linear extents, then ext4 by inodes of extents to
depth 0. Anything else, a newer Android's erofs among them, gives no fact.

| File in `vendor`                     | Fact                                     | Read from                    |
| ------------------------------------ | ---------------------------------------- | ---------------------------- |
| `/etc/firmware/SWT6621S_NV_SDIO.bin` | `swt6621s.bt_antenna=shared` or `=alone` | bytes `0x20`, `0x24`: 0 or 1 |

The SWT6621S's two vendor NV files differ in those two bytes alone; stock installs one as
`SWT6621S_NV_SDIO.bin`. A file of another size, or flags that disagree, gives no fact.

## Proof: the same tree as translate.py

dtx is right when it writes the tree `translate.py` writes. Both run on the same factory blob, and
`canonical.py` compares the two compiled trees: equal but for phandle numbers. The reports compare
entry by entry, without the value text after `=`, which only dtxpy's decompile can give.

| Test                   | Covers                                                                                                    |
| ---------------------- | --------------------------------------------------------------------------------------------------------- |
| `tests/test_rules.c`   | patterns as vocabulary.py's regexes match, `fill`, globs                                                  |
| `tests/test_tree.c`    | unit addresses, dtc's string guess, a blob round trip                                                     |
| `tests/test_stock.c`   | each vendor's stock layout on synthetic disks, the multi-DTB pick                                         |
| `tests/test_facts.c`   | the SWT6621S antenna through liblp and ext4, synthetic                                                    |
| `tests/test_backups.c` | the stock readers on the reads real factory eMMCs served, kept in `tests/backups/`: a read not kept fails |
| `tests/test_dtx.py`    | a fixture through both translators: tree, report, detection                                               |
| `tests/dtx_boards.py`  | every board's factory tree through both; needs our `dtc`, the fetched headers                             |

A board kept on its vendor kernel is tried against mainline's base for its SoC: the generic image
boots mainline only.

## The rules blob

A flattened device tree; `dtc -I dtb -O dts` shows one, its `dtx-rules` numbering the format both
write and check:

| Node               | Holds                                                                 |
| ------------------ | --------------------------------------------------------------------- |
| `/`                | `dtx-rules`, the format; `source` and `target`, the bases' names      |
| `/detect/detect-N` | one line: `compatible` or `node`, its alternatives                    |
| `/vocabulary`      | `pin-group`, `opp-hz-rendered`, `compatibles/map-N`, `cells/cells-N`  |
| `/names` … `/also` | each rule list in the conf's order, a `rule-N` per rule               |
| `/mainline`        | `tree`, mainline's SoC tree; `omit-if-no-ref`, the nodes dtc may drop |
| `/references`      | references.py's model: a node per property, the vendor dialect's own  |
| `/renumber`        | vendor-to-mainline numbers of cells dtxpy names, a table a naming     |
| `/pin-functions`   | each pin's mux functions, from mainline's pinctrl driver              |
| `/defaults`        | the target's defaults, then its fixes, a `default-N` per line         |

A rule node has `pattern`, `action`, `args` and `scope`, as the conf writes them. A rule whose
arguments are DTS value text, `implies` and `clock … as`, also has `value`, its bytes compiled with
the target's headers, and `value-at` with `value-labels`, the label each phandle cell names. A clock
pattern's cell is the source header's number: `rtc_ccu:CLK_OSC32K_OUT` is `rtc_ccu:5`.

Mainline's tree is compiled as a `/plugin/`, so dtc lists every reference the dtsi wrote in
`__local_fixups__`: dtx reads mainline's references exactly. The vendor tree's are read by
`references.py`'s model, as dtxpy reads them when it decompiles the factory blob.

dtxpy writes a cell by the vendor header's name, and the translated text compiles it by mainline's:
a name the two headers number apart moves (`GPIOX_6` is 85 for the vendor, 88 for mainline).
`/renumber` holds each move, by the naming dtxpy applies: a base's `cells` rules after a reference
to their provider, Meson's pins by bank. dtx renumbers the vendor tree as it reads it, and a `clock`
pattern's cell is compiled renumbered.

A `default-N` has `node` and `prop` as the line writes them, then `value` with `value-at` and
`value-labels` as a rule's, `path-label` for an alias, or `drop`. A `fix` line is one too, its value
written whatever the vendor's: refusing an unexpected value is `fixes.py`'s, on known boards. A
default keyed by a radio has `sdio = <vendor device>`, and applies only where `dtx_input` names that
ID.

### Detection

A vendor tree is read by the one blob all of whose `detect` lines hold, a line holding where any of
its alternatives does: `compatible`, some node has it; `node`, the path exists. No blob, or two, is
refused. A marker names what tells this dialect from the others and from mainline, ideally the
vendor's pinctrl compatible. `tests/dtx_boards.py` checks that each board's factory blob picks its
own base and that each mainline tree is refused.

## How it works

Each vendor node is read in tree order, as `translate.py` reads it: its node rule, its counterpart
in mainline's tree (by label, under its counterpart parent, by its CPU address or its name), its
properties by their rules, its children. Then the passes after the walk, in `translate.py`'s order:
aliases, mainline's properties and nodes where the vendor's lack them, relocation under mainline's
parents, conversions, unthrottled cooling maps, shells and unselected pin groups dropped, the
target's defaults and fixes.

A reference is kept as the node it names, not a number. When the tree is whole, each one is bound as
dtc binds the translated text: by the label the text spells (the vendor's label through the `label`
rules, mainline's own), else by path. dtx then numbers the phandles, writes `__symbols__`, and drops
each `/omit-if-no-ref/` node nothing references.

| File            | Holds                                                           |
| --------------- | --------------------------------------------------------------- |
| `api.c`         | `dtx_detect`, `dtx_translate`                                   |
| `tree.c`        | the arena, the tree, blob in and out, values as dtc prints them |
| `rules.c`       | the rules blob, patterns, `fill`                                |
| `refs.c`        | which cells are phandles                                        |
| `translate.c`   | node rules, counterparts, completion, relocation                |
| `props.c`       | property rules, pin states, `reg` cells, aliases                |
| `finish.c`      | the passes after the walk, binding references                   |
| `convert.c`     | the conversions                                                 |
| `defaults.c`    | the target's defaults                                           |
| `disk.c`        | a stock eMMC's fields, its GPT and Amlogic's MPT                |
| `stock.c`       | the stock tree on a vendor's eMMC                               |
| `vendor.c`      | a file in stock Android's `vendor`: liblp or the MPT, then ext4 |
| `stock_facts.c` | the facts stock's files state                                   |

## Status

| Part                                   | State                                                     |
| -------------------------------------- | --------------------------------------------------------- |
| rules compiler, detection, translation | ✅ the fixture's tree and report equal translate.py's     |
| the factory trees                      | ✅ tree and report equal translate.py's, on all 10 boards |
| detection on the factory trees         | ✅ each board its own base, mainline none                 |
| `fix` lines of the target base         | ✅ written after the defaults, as `fixes.py` writes them  |
| the stock tree on the eMMC             | ✅ equal to `factory_board.dtb` in all 8 `backup/` images |
| facts from stock files                 | ✅ equal to `BOARD_FACTS` in 3 SWT6621S `backup/` images  |
| U-Boot command                         | `patches/u-boot/0009`, not yet booted on a box            |

The open work is in `docs/todo/generic-image.md`.
