# dtcx2: device tree translation in C

dtcx2 writes a vendor device tree in mainline's dialect, the tree `tools/dtcx/translate.py` writes,
from the blob alone. It is written for U-Boot. A generic card boots a box nobody has seen: U-Boot
finds the stock tree on the eMMC, dtcx2 translates it, and the kernel boots on the result.

It needs libfdt and the C library's string functions, nothing else. It never parses DTS text: what
needs a parser, a preprocessor or a network is done on the host, once per vendor dialect, into a
rules blob.

| Step                                          | Runs on | Does                                                     |
| --------------------------------------------- | ------- | -------------------------------------------------------- |
| `tools/dtcx/rules.py <source> <target> <out>` | host    | compiles a `.translate.conf` and mainline's SoC tree     |
| `dtcx2_detect()`                              | U-Boot  | picks the rules blob whose `detect` lines the tree meets |
| `dtcx2_translate()`                           | U-Boot  | the vendor blob in, the translated blob out, a report    |

## Build and test

On the host, with libfdt (Debian's `libfdt-dev`, Homebrew's `dtc`):

```sh
make -C src/dtcx2                 # dtcx2, the host command
make -C src/dtcx2 test            # the C unit tests
python3 -m unittest tests.test_dtcx2   # the unit tests, and parity on a fixture
tests/dtcx2_boards.py [board...]   # parity on every board's factory tree
```

```sh
tools/dtcx/rules.py kernel-h616-vendor-4.9 kernel-h616-mainline-6.18 h616.rules
src/dtcx2/dtcx2 detect boards/<board>/factory_board.dtb *.rules
src/dtcx2/dtcx2 translate h616.rules boards/<board>/factory_board.dtb board.dtb
```

`translate` prints the report one entry a line: kind, what, where, tab-separated.

## Proof: the same tree as translate.py

dtcx2 is right when it writes the tree `translate.py` writes. Both run on the same factory blob, and
`canonical.py` compares the two compiled trees: equal but for phandle numbers. The reports compare
entry by entry, without the value text after `=`, which only dtcx's decompile can give.

| Test                    | Covers                                                                        |
| ----------------------- | ----------------------------------------------------------------------------- |
| `tests/test_rules.c`    | patterns as vocabulary.py's regexes match, `fill`, globs                      |
| `tests/test_tree.c`     | unit addresses, dtc's string guess, a blob round trip                         |
| `tests/test_dtcx2.py`   | a fixture through both translators: tree, report, detection                   |
| `tests/dtcx2_boards.py` | every board's factory tree through both; needs our `dtc`, the fetched headers |

A board kept on its vendor kernel is tried against mainline's base for its SoC: the generic image
boots mainline only.

## The rules blob

A flattened device tree; `dtc -I dtb -O dts` shows one. Format 3:

| Node               | Holds                                                                 |
| ------------------ | --------------------------------------------------------------------- |
| `/`                | `dtcx2-rules`, the format; `source` and `target`, the bases' names    |
| `/detect/detect-N` | one line: `compatible` or `node`, its alternatives                    |
| `/vocabulary`      | `pin-group`, `opp-hz-rendered`, `compatibles/map-N`, `cells/cells-N`  |
| `/names` … `/also` | each rule list in the conf's order, a `rule-N` per rule               |
| `/mainline`        | `tree`, mainline's SoC tree; `omit-if-no-ref`, the nodes dtc may drop |
| `/references`      | references.py's model: a node per property, the vendor dialect's own  |
| `/renumber`        | vendor-to-mainline numbers of cells dtcx names, a table a naming      |
| `/pin-functions`   | each pin's mux functions, from mainline's pinctrl driver              |
| `/defaults`        | the target's defaults, then its fixes, a `default-N` per line         |

A rule node has `pattern`, `action`, `args` and `scope`, as the conf writes them. A rule whose
arguments are DTS value text, `implies` and `clock … as`, also has `value`, its bytes compiled with
the target's headers, and `value-at` with `value-labels`, the label each phandle cell names. A clock
pattern's cell is the source header's number: `rtc_ccu:CLK_OSC32K_OUT` is `rtc_ccu:5`.

Mainline's tree is compiled as a `/plugin/`, so dtc lists every reference the dtsi wrote in
`__local_fixups__`: dtcx2 reads mainline's references exactly. The vendor tree's are read by
`references.py`'s model, as dtcx reads them when it decompiles the factory blob.

dtcx writes a cell by the vendor header's name, and the translated text compiles it by mainline's: a
name the two headers number apart moves (`GPIOX_6` is 85 for the vendor, 88 for mainline).
`/renumber` holds each move, by the naming dtcx applies: a base's `cells` rules after a reference to
their provider, Meson's pins by bank. dtcx2 renumbers the vendor tree as it reads it, and a `clock`
pattern's cell is compiled renumbered.

A `default-N` has `node` and `prop` as the line writes them, then `value` with `value-at` and
`value-labels` as a rule's, `path-label` for an alias, or `drop`. A `fix` line is one too, its value
written whatever the vendor's: refusing an unexpected value is `fixes.py`'s, on known boards.

### Detection

A vendor tree is read by the one blob all of whose `detect` lines hold, a line holding where any of
its alternatives does: `compatible`, some node has it; `node`, the path exists. No blob, or two, is
refused. A marker names what tells this dialect from the others and from mainline, ideally the
vendor's pinctrl compatible. `tests/dtcx2_boards.py` checks that each board's factory blob picks its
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
rules, mainline's own), else by path. dtcx2 then numbers the phandles, writes `__symbols__`, and
drops each `/omit-if-no-ref/` node nothing references.

| File          | Holds                                                           |
| ------------- | --------------------------------------------------------------- |
| `api.c`       | `dtcx2_detect`, `dtcx2_translate`                               |
| `tree.c`      | the arena, the tree, blob in and out, values as dtc prints them |
| `rules.c`     | the rules blob, patterns, `fill`                                |
| `refs.c`      | which cells are phandles                                        |
| `translate.c` | node rules, counterparts, completion, relocation                |
| `props.c`     | property rules, pin states, `reg` cells, aliases                |
| `finish.c`    | the passes after the walk, binding references                   |
| `convert.c`   | the conversions                                                 |
| `defaults.c`  | the target's defaults                                           |

## Status

| Part                                   | State                                                     |
| -------------------------------------- | --------------------------------------------------------- |
| rules compiler, detection, translation | ✅ the fixture's tree and report equal translate.py's     |
| the factory trees                      | ✅ tree and report equal translate.py's, on all 10 boards |
| detection on the factory trees         | ✅ each board its own base, mainline none                 |
| `fix` lines of the target base         | ✅ written after the defaults, as `fixes.py` writes them  |
| U-Boot command                         | not written                                               |

The open work is in `docs/todo/generic-image.md`.
