# dtxpy: decompile a device tree blob into readable source

`dtc` decompiles a blob into raw numbers: `<&cru 0x101>`, `<0x00 0x58 0x04>`, `<0x1b7740>`. The
vendor's source used names from the dt-bindings headers instead. `dtxpy` puts those names back:
`<&cru CLK_SARADC>`, `<GIC_SPI 88 IRQ_TYPE_LEVEL_HIGH>`, `<1800000>`.

Named values make a tree portable between binding versions: switching vendor to mainline means
changing the `#include`s and the few names that differ.

Run on the host after `./build.sh tool dtc`. The first run of a base fetches its headers.

```sh
tools/dtxpy/dtxpy.py -n <base> factory_board.dtb > factory_board.dts   # kernel tree, no __symbols__
tools/dtxpy/dtxpy.py --strict <base> factory_uboot.dtb > factory_uboot.dts
tools/dtxpy/dtxpy.py --render <base> board.dts > board.dts.new           # re-render a tree, unproven
tools/dtxpy/dtxpy.py --include <base>                                    # the base's include root
tools/dtxpy/translate.py [--config factory_config.dts] [--facts 'key=value ...'] <source> <target> factory_board.dts > factory_board_translated.dts
tools/dtxpy/defaults.py [--facts 'key=value ...'] <target> factory_board.dts > factory_board_defaulted.dts  # no translation
tools/dtxpy/semdiff.py <old.dtb> <new.dtb>                              # what changed, by meaning
tools/dtxpy/canonical.py [--base <base>] <a.dtb> <b.dtb>               # equal except phandle numbers
tools/dtxpy/devices.py [--all] board.dtb                                # a block described twice
tools/dtxpy/upstream.py --prove board.dtb <source> <target> board.dts   # the tree as a board file
tools/dtxpy/bindings.py <kernel tree> packages/kernel/<kernel> <out dir> # bindings with our patches
tools/dtxpy/rules.py <source> <target> <out.rules>                     # the translation for dtx
```

## Proofs

- **dtxpy** writes a tree only if it compiles back to the same blob: compiled with the base's
  headers and decompiled again, it must match the original decompile exactly. `--strict` also fails
  when a provider cell has no single name.
- **canonical.py** proves two blobs equal except for phandle numbers. It reads the blobs directly
  (every node, disabled ones too, every property, the memory reservations) and replaces each proven
  phandle with its target's path. Anything else that differs is reported. A value it cannot decode
  is compared as raw bytes; if it holds a number that is a phandle pointing at different nodes in
  the two trees, that is reported too, unless the property is declared numeric.
- **references.py** is the one list of which properties hold phandles and how to decode them. dtc's
  own `-P` table must agree with it (`tests/test_tools_dtxpy_references.py` checks).

## Bases

A base is `bases/<kind>-<soc>-<vendor|mainline>-<version>.conf`, for example
`kernel-rk3528-vendor-6.1` or `uboot-rk3528-mainline-2026.10`. Each board names two per tree in
`board.conf`: `_SOURCE`, the one its factory blob was built from, and `_TARGET`, the one its final
tree compiles against.

| Key       | Meaning                                                                                 |
| --------- | --------------------------------------------------------------------------------------- |
| `source`  | repository, commit and include directory, written into the tree                         |
| `url`     | a header's address, `{header}` its path; fetched once into `build/dtxpy/<name>/`        |
| `header`  | one dt-bindings header                                                                  |
| `local`   | a header no public tree has, kept in `tools/dtxpy/headers/`                             |
| `render`  | the renderers to run                                                                    |
| `cells`   | `<provider> <properties> <prefixes>`: name the cell after a reference; a `.h` limits it |
| `decimal` | vendor quantities to print in decimal; `<node>:<property>` when a name is ambiguous     |
| `gpio`    | vendor properties holding GPIO specifiers                                               |
| `ref`     | vendor properties holding bare phandles                                                 |
| `numbers` | properties holding plain numbers, never phandles; printed as read                       |
| `mask`    | `<property> <pattern>`: print a bitmask as the OR of its one-bit names                  |
| `rules`   | inherit another base's `decimal`, `gpio` and `ref`, except `ref`s a binding defines     |
| `fix`     | `<node> <property> <value> [over <vendor value>]`: every tree on this base carries it   |

| Renderer        | Writes                                                              |
| --------------- | ------------------------------------------------------------------- |
| `cells`         | provider cells: clocks, resets, SCMI, power domains                 |
| `gic`           | `GIC_SPI`/`GIC_PPI`, `IRQ_TYPE_…`, the CPU mask, under the GIC only |
| `gpio-flags`    | `GPIO_ACTIVE_HIGH`, `GPIO_ACTIVE_LOW`, `GPIO_OPEN_DRAIN`            |
| `rockchip-pins` | `<bank RK_PB4 func &conf>`, `RK_FUNC_GPIO`, `<&gpio4 RK_PC3 …>`     |
| `meson-gpio`    | Amlogic pin names: `GPIODV_24`, `GPIOAO_2`                          |
| `input-codes`   | `KEY_…`, `BTN_…`, including `rockchip,key_table` key codes          |
| `thermal`       | `THERMAL_NO_LIMIT`                                                  |
| `opp-hz`        | `/bits/ 64 <1200000000>`                                            |

Always on, for every base:

- Decimal for unit suffixes (`-hz`, `-microvolt`, `-us`, …), `#*-cells`, `clock-frequency`, the
  standard names in `DECIMAL`, and the arguments after each decoded reference. Not for `opp-hz`.
- Values dtc misread as strings become cells again: `"", "\f5"` is `<800000>`.
- Aliases use the target's label when it has one.
- Tables of fixed-size entries (`TABLE_ENTRY`: key tables, voltage selectors) print one `<…>` per
  entry, packed to the line width.
- `interrupt-map` prints one `<…>` per mapping, the parent by label.

## Translation

When a board's `_SOURCE` base has a `<source>.translate.conf`, `translate.py` rewrites the factory
tree in the `_TARGET` dialect first (`factory_board_translated.dts`). The board's patch then holds
only the board's own decisions.

A board whose boot package keeps `sys_config` apart (a 5.4 image) keeps that tree as
`factory_config.dtb`, beside its factory blob. `build-dtb.sh` decompiles it and passes it as
`--config`: `sys_config.py` merges its sections into the factory tree as the vendor's 4.9 U-Boot
does, so the 4.9 rules read them on either kernel. dtx does the same in `dtx_translate`.

Each vendor node is matched to a node in mainline's SoC dtsi (fetched from the conf's `soc` URL,
with the `soc-patches` kernel recipe's patches applied). Matching tries, in order: the label (only
if the address agrees), the unit address or name under the matched parent, a unique CPU address, a
unique name. A node whose compatible says it is another block never matches. Several vendor nodes at
one address become one node. SoC facts come from mainline, board facts from the factory tree.
Translation never deletes mainline content and never fixes vendor content; the target's defaults
(below) are its last step. A fix every board on a base needs is a `fix` line in that base's conf:
`fixes.py` writes it into each tree on the base after the board's patch, translated or not, on the
node a compatible or a name with its unit address names. A value already there is kept when it
agrees; a fix written `over` the vendor's value replaces exactly that value; any other value, or a
fix matching no node, stops the build. A board's own fix goes in its patch. `reg` is converted to
mainline's cell counts, and `"vendor, name"` reads as `vendor,name`.

The conf maps every vendor token to one outcome. Syntax:

- One rule per line: a key, then its words.
- `#` starts a comment that explains the rules below it, up to the next blank line. `##` is a
  heading.
- A rule that drops a token or leaves it open (`none`, `none-if-empty`, `unused-by`, `supply-name`,
  `shadowed-by`, `unsupported`, `unresolved`) needs a comment saying why.
- In patterns, `{n}` is an instance number, `{w}` a word, `*` any text. `token@scope` limits a rule
  to nodes with that vendor compatible or name (not on `node` lines).
- The first matching rule wins; scoped rules first. A node is tried by its name with its unit
  address, then its compatible, then its name: a twin of a block, sharing its compatible, is told
  apart by its address.

| Key             | Meaning                                                                         |
| --------------- | ------------------------------------------------------------------------------- |
| `soc`           | URL of mainline's SoC dtsi, pinned to a tag                                     |
| `soc-patches`   | the kernel recipe whose patches to that dtsi we apply                           |
| `config-pins`   | `<label> [<first bank> <label>]…`: a merged `sys_config` pin's controller       |
| `detect`        | `<compatible\|node> <alternatives…>`: what tells dtx a tree is this dialect's   |
| `rules`         | `<base>`: that base's conf after this one's rules, its settings where unset     |
| `cells`         | `<vendor node> <address cells> <size cells>`: mainline's counts under that node |
| `pin-group`     | the property that makes a node a pin group; unselected groups are dropped       |
| `pin-functions` | a mainline pinctrl driver source; a function it lacks is `unknown`              |
| `compatible`    | `<vendor> <mainline …>`                                                         |
| `label`         | `<vendor> <mainline>`, applied to every reference                               |
| `name`          | `<vendor> <mainline>`, for a node with no counterpart                           |
| `value`         | `<property> <vendor> <mainline>`: a quoted word in that property                |
| `node`          | `<tokens…> <action> [args]`: a vendor node by compatible, name or full name     |
| `prop`          | `<tokens…> <action> [args]`: a vendor property                                  |
| `state`         | `<tokens…> <action>`: a pin state: `same`, `as`, `used-as <state>` or `none`    |
| `clock`         | `<tokens…> as <provider> <cell>`: a vendor clock, by `<label>[:<cell>]`         |
| `also`          | `<token> <conversion> [args]`: a conversion besides the node's translation      |

| Action          | Does                                                                           |
| --------------- | ------------------------------------------------------------------------------ |
| `same`          | keep as written                                                                |
| `mainline`      | mainline's dtsi has it; keep only on a node without a mainline counterpart     |
| `as`            | `<name>`: rename; quoted words go through `value`                              |
| `used-as`       | `<state>`, a pin state: rename it where another node uses the node, else drop  |
| `flag`          | `<n>:<flag> …`: a number as a flag, `-` for none; other numbers are a question |
| `scale`         | `<name> <step> <offset> [<n>:-]`: write `n × step + offset`; `<n>:-` is unset  |
| `bits`          | `<from>:<to> …`: map each vendor bit; any other bit is a question              |
| `gpio`          | `<high\|low> [pull]`: a sunxi GPIO as `<&pio bank pin flags>`                  |
| `pinctrl`       | `pinctrl-names` with its `pinctrl-N`: keep default, others via `state`         |
| `alias`         | an `/aliases` path as the label of its translated node                         |
| `opp-v2`        | `<label>`: `operating-points` as an OPP v2 table                               |
| `opp-range`     | a supply: bound its regulator by the node's OPPs                               |
| `bank-1v8`      | a 1.8 V host: supply its pins' bank from the 1.8 V rail                        |
| `implies`       | `<name> <value>`: the vendor property means this mainline one                  |
| `none`          | drop it (the comment says why that is safe)                                    |
| `none-if-empty` | `[same]`: drop when empty; keep a value with `same`, else a question           |
| `unused-by`     | `<flag>`, on a node: drop when the vendor flag is absent or 0, else a question |
| `wrapper`       | on a node: drop it, its children in its place, its pin state theirs            |
| `withhold`      | drop it from the vendor's node and mainline's; OPPs' cooling maps too          |
| `supply-name`   | a supply by regulator name: drop when no vendor regulator has it               |
| `shadowed-by`   | `<props…>`: drop where the node has one of them, else the next rule applies    |
| `same-with`     | `<props…>`: keep where the node has one of them, else the next rule applies    |
| `unresolved`    | a question for the board's bring-up                                            |
| `unsupported`   | no mainline binding exists: listed, not written                                |

`node` can also name a conversion from `conversions.py`, which builds the mainline node from the
vendor's own description: `pwrseq [parent]`, `vbus`, `enable <label>`, `boot-voltage`, `leds`,
`hdmi-connector <controller> <port> [<DDC state> <bank> <SDA> <SCL>]` (the vendor's DDC pin state,
by its name, given to an `i2c-gpio` bus on those lines), `bluetooth-reset <property>` with
`bluetooth-uart`, `bank-bias`, `recovery-key <level>`, `cec <controller> <hdmi>`, `rk-sound-card`,
`pwm-ir` (with the power key at power-off), `init-voltage`, `hdmi-ddc-i2c`,
`led-roles <name>:<role>…`, `adc-recovery <key>`, `shared-reset` and `host-vbus` (each an `also`),
`console`, `radio-pcm`, `gpu-power`, `rk-bluetooth`, `rk-wlan`, `panel-bus <clock> <data>`,
`supply <consumer> <property> <rail>` (an `also`), and for Amlogic `aml-slot <host>`,
`aml-pwrseq <host>`, `aml-32k`. OPP rows sharing a frequency merge into one row with
`opp-microvolt-speed<bin>` per speed bin, from a row's own per-bin voltages or its one voltage. An
OPP table keeps the vendor's rows, and of mainline's only an `opp-suspend` row below them all. Pin
states without pin groups are not written. A pin state a node takes from mainline's, where the
vendor's has none, is dropped when an enabled node's own state muxes one of its pins: the board runs
that pin as something else (`none`, `mainline pin state`). Rockchip and sunxi groups name their
pins; Amlogic's do not, so theirs always stay.

Each conversion is written twice: in `conversions.py`, and in `src/dtx/convert.c` for U-Boot. A
change to one goes to the other in the same pass; `tests/dtx_boards.py` fails while their trees
differ.

`--report <file>` lists every decision the conf made away from the vendor, one a line: `none` (a
node, property or pin state dropped from an enabled node), `unresolved` (a question), `dormant` (a
question on a node the vendor disabled), `unsupported`, and `unknown` (a token the conf does not
name; never guessed). A conf is done when nothing is unknown and every `none` names what it did on
the vendor kernel and why mainline needs none of it.

## Defaults

A target base's `<target>.defaults.conf` holds what every board on that target carries where the
block is fitted, learned from the boards' patches. `translate.py` writes it into each translated
tree as its last step; a tree kept in its factory dialect gets it from `defaults.py`
(`factory_board_defaulted.dts`). Either way the board's patch applies on top, holds only what is the
board's own, and overrides a default where it must. dtx applies the same lines, so a box with no
patch gets them too.

A line is `<node> <prop> [value]`:

| Node      | Names                                                  |
| --------- | ------------------------------------------------------ |
| `&label`  | the node with that label                               |
| `/path`   | that node, created where only its last name is missing |
| `l:/path` | the same, labelled `l`; a later line can reference it  |
| other     | every node with that compatible, or that name and unit |

| Value    | Writes                                |
| -------- | ------------------------------------- |
| DTS text | the property, over the vendor's value |
| left out | a flag                                |
| `none`   | drops the property                    |
| `&label` | in `/aliases`, that node's path       |

A line whose node is missing, or whose value names a label the tree lacks, is skipped. A default any
board on the target contradicts is not one: a board without the value, its block fitted, keeps it
out. Unlike a `fix`, a default never stops the build. dtx writes the target's `fix` lines after its
defaults.

A radio's wiring (its UART, reset and wake pins) comes from the factory tree, where the translation
writes the `bluetooth` node; only the chip, which an SDIO scan reads, says what that node is. What
the factory tree cannot say is a fact about the box, `key=value`: `sdio=c8a1:0082`, the radio's SDIO
function 1 as Linux's `SDIO_ID` reads it. Defaults keyed by a fact, as the Bluetooth's compatible
and speed, are in `bases/facts.defaults.conf`, read with every target's defaults:
`<key=value> <node> <prop> [value]`. One applies only where the box has that fact. A board's
`BOARD_FACTS` in `board.conf` lists its facts, space-separated, for its trees on every kernel;
`build-dtb.sh` passes them as `--facts` to `translate.py` or `defaults.py`. On a box, U-Boot passes
what it finds to dtx in `dtx_input`'s `facts`.

A bank's voltage measured on the box is a fact too, `vcc-p<bank>=<mV>` (`PIO_POW_VAL` on an H616),
which a conversion reads rather than a default: the bank's supply is the one regulator held at that
voltage, over the vendor's word, and each host wired to its device on that bank, eMMC or SDIO, gets
the same rail as its `vqmmc-supply`. A bank no fact measures, under a wired host with a
`vqmmc-supply`, takes that rail. An SD slot's card switches its own voltage, so its host is left
alone.

## Comparing trees: semdiff.py

`semdiff.py` compares two trees by meaning, even when their layouts differ. Nodes are paired by the
CPU address of their registers (the most alike node wins when several share one address), then by
path, unique compatible, or name. Each node pairs with at most one other.

It reports blocks enabled in only one tree, and properties an enabled block drops, adds or changes,
including those of its compatible-less children (LEDs, endpoints, thermal maps, aliases). Named
lists like `clocks` with `clock-names` compare by name. A node paired by path whose registers moved
to another address is reported.

- A phandle compares as the node it points at, so renumbering is not a difference and a reference to
  another node is. Only properties `references.py` decodes, plus the base's `gpio` and `ref` names;
  anything else compares as numbers.
- An alias compares as the node its path names.
- A pin group compares only if an enabled device selects it, and so do the pin configurations it
  names.
- Not compared: disabled blocks, layout (`reg` beyond the address, `ranges`, `#…-cells`), phandle
  numbers, and node or property order. Use `canonical.py` for trees with the same layout.

## One block described twice: devices.py

A tree can prove and pass every schema while it describes one block twice: each node is valid alone,
and the kernel probes the block twice. `devices.py` reads each enabled node's register windows as
the CPU sees them, through the buses' ranges, and fails on two nodes, neither holding the other,
whose first windows are the same or that overlap with a compatible in common. Different devices
sharing registers is common and works (a clock in a syscon's window, an IOMMU inside its master's);
`--all` lists those for review without failing.

## The upstream view: upstream.py

`upstream.py` writes a board's final tree the way mainline writes a board file: include the base,
then write only what the board changes, using the labels and macros `board.dts` uses.

- A node the dtsi labels changes in `&label { }`; others change inside their nearest labelled
  ancestor, so no reference is a path.
- A node the dtsi disables and the board enables gets `status = "okay"`.
- A node disabled in both is not written. A node the board disables gets only `status = "disabled"`,
  plus whatever keeps references valid.
- A pin group or disabled node the board adds is dropped when nothing references it. An empty node
  the board adds on purpose is kept.
- A dtsi device the board lacks is disabled, not deleted.
- The distribution's own nodes (`ramoops`) are left out and named in the header.

The view orders properties so it compiles to the same blob: deletions first, then the dtsi's
properties (standard before vendor), children and aliases by name, then new properties in the
board's order, `status` last. Spellings are normalized when comparing: unit addresses and numbers by
value, macros evaluated, aliases by the node they name. Only headers whose names the view uses are
included. Each sunxi GPIO's pin is named in a comment (`/* PG18, PG19 */`).

**`--prove`** compiles the view against the same patched dtsi and compares it with `board.dtb` using
`canonical.py`, through one explicit projection of what a view may leave out:

- a disabled device's contents (the view only says it is off; its status value still counts),
- pin groups no enabled device selects,
- the distribution's nodes,
- labels (`__symbols__`),
- a missing `status` (counts as `okay`),
- unit-address spelling (`@00000000` is `@0`).

Anything else that differs fails the proof.

The header lists patches the view needs beyond its base kernel (the repository and tag or commit the
dtsi URL pins). They are found by name, so the list is best-effort: patches adding a node, property
or label the view uses, and patches adding a vendor compatible, rc-map name or property to a driver
or binding. A patch needed only by another listed patch is not named.

The base is the `soc` named by the `.translate.conf`. A board kept on its vendor kernel uses the
target base's `soc` and `soc-patches` instead, which may name a reference board file. A board's
`BOARD_KERNEL_DTB_BASE` overrides both, and `--soc <url>` tries another for one run (see `trees.md`
for choosing). The dtsi is read as cpp would splice it, with every header fetched from its own tree.
The proof compiles with `-@`, like the board's own build.

## board.dts and phandles

`factory_board.dts` keeps the blob's explicit `phandle` lines, so it decompiles back exactly.
`board.dts` does not: `build-dtb.sh` strips them, dtc numbers phandles itself, and `canonical.py`
must find the trees equal except for numbering, or the build stops. A raw phandle number cannot
survive into `board.dts`, since renumbering would change what it points at.

## Bindings

`bindings.py` copies the bindings of the kernel the tree is written against (the tag of the conf's
`soc` URL) and applies the binding changes from the kernel recipe's patches, in order. Build the
schema from that and validate a dtb:

```sh
tools/dtxpy/bindings.py <kernel tree> packages/kernel/<kernel> build/bindings
uvx --from dtschema dt-mk-schema -j -o build/schema.json build/bindings/Documentation/devicetree/bindings
uvx --from dtschema dt-validate -s build/schema.json boards/<board>/board.dtb
```

A patch that adds a compatible or property carries its binding in a `dt-bindings:` patch ahead of it
in the conf. Whatever the check still reports is what an upstream submission must answer; today,
only each board's own compatible.
