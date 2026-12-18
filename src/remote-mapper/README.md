# remote-mapper: every remote a box's stock firmware knows, for each kernel

A box ships with whichever remote its batch came with, and stock's firmware knows them all: one
table each. `remote-mapper` copies stock's key layouts out of its image, reads every table, gives
each key the canonical key (`docs/remote-keymap.md`), and writes them for each kernel: a mainline
keymap module, or the Rockchip vendor kernel's `ir_keyN` nodes. A key's meaning comes from the
vendor's table and Android's key layouts, never from the one remote at hand.

Run on the host, from this folder; it needs Python and e2tools' `e2ls` and `e2cp`
(`./build.sh tool e2tools`). `make check` runs its formatters, linters and tests.

## Map a box's remotes

1. **Copy stock's key layouts out** of its eMMC image, raw or `.xz`, read as a stream: each ext4 is
   cut to a scratch file in turn, so the disk holds one filesystem at a time, never the image.

   ```sh
   uv run remote-mapper layouts ../../backup/<board>-stock.img.xz /tmp/<board>-layouts
   ```

2. **Scan**: every remote, each key with its canonical key or what it waits on, the layouts used,
   and the mainline keymaps that already hold a remote.

   ```sh
   uv run remote-mapper scan ../../boards/<board>/factory_board.dts \
     --keylayout /tmp/<board>-layouts --keymaps <linux>/drivers/media/rc/keymaps
   ```

3. **Name what waits by its label**: stock's `F3` to `F9` and the like are app and voice keys only
   the printed button names. A photo of the remote, or a press under `evtest`, gives each its key:
   `--key <usercode>:<command>=KEY_<name>`. A key no label names stays out of a mainline keymap.
4. **Write each kernel's form**, every remote at once; `--usercode` keeps only some.

   ```sh
   uv run remote-mapper map <the scan's tree and options> \
     --keymap rc-<board> --title '<model>'     # mainline: drivers/media/rc/keymaps/rc-<board>.c
   uv run remote-mapper map <the scan's tree and options> \
     --key-tables                              # Rockchip's vendor kernel: the ir_keyN nodes
   ```

   A keymap also needs its line in the keymaps `Makefile` and its `RC_MAP_` name in
   `include/media/rc-map.h`.

5. **Or normalize a board's tree in place**, for the vendor kernel: each key still stock's takes its
   canonical key, a key the board already chose stays, nothing else moves. The board's patch is then
   the diff from the factory tree (host, repo root):

   ```sh
   patch -p0 -o /tmp/board.dts boards/<board>/factory_board.dts < boards/<board>/board.patch
   uv --project src/remote-mapper run remote-mapper map boards/<board>/factory_board.dts \
     --keylayout /tmp/<board>-layouts --normalize /tmp/board.dts > /tmp/board.new.dts
   diff -u --label factory_board.dts --label board.dts boards/<board>/factory_board.dts \
     /tmp/board.new.dts > boards/<board>/board.patch
   ./build.sh board-dtb <board>
   ```

## Where each vendor keeps its remotes

| Vendor    | Table                                            | Command  | A key means                     |
| --------- | ------------------------------------------------ | -------- | ------------------------------- |
| Rockchip  | the tree's `ir_keyN`: `rockchip,usercode`, pairs | inverted | its Linux key, through a layout |
| Amlogic   | the tree's `map_N`: `customcode`, `keymap` cells | as sent  | its Linux key, through a layout |
| Allwinner | `usr/keylayout/customer_ir_<usercode>.kl`        | as sent  | its Android name                |

A usercode is the NEC address as the vendors write it, the second byte high: `0xfb04` is address
`0x04` sent with its inverse, plain NEC; `0x4040` is extended NEC. An Amlogic cell is the command
over the Linux key's number. An Allwinner tree's `ir_addr_codeN` lists only the remotes that wake
the box.

A Linux key means what Android makes of it: the IR device's own layout, else `Generic.kl`. On
Rockchip the device's layout is named after the remote's PWM block, `pwm@ffa90030` reading
`ffa90030_pwm.kl`, and only it gives `KEY_REPLY` (`DPAD_CENTER`, so `KEY_OK`), `KEY_HOME` and the
mouse key (`PROFILE_SWITCH`) their meanings. `--layout` names another.

## The two kernels

| Mainline                                                   | Rockchip's vendor kernel                             |
| ---------------------------------------------------------- | ---------------------------------------------------- |
| one keymap; the NEC decoder reports plain and extended NEC | one `ir_keyN` a remote, each command inverted        |
| a key that waits on its label is left out                  | a key that waits keeps stock's: one left out is dead |
| any number of keys                                         | 60 keys a table (`MAX_NUM_KEYS`), read unchecked     |
| two remotes giving one scancode two keys is refused        | the first table for a usercode, the first key        |

Both follow the vendor driver where a table repeats itself: a command listed twice keeps its first
key, and a later table with an earlier one's usercode is shadowed, said on stderr. The R69-1's stock
tree has two `0xfe01` tables; its driver never reads the second.

The vendor driver also writes every table's `KEY_POWER` as a wake code to the PWM's capture
registers, 10 of them, 16 on PWM v4; `--key-tables` counts them.

## How it reads them

- **A mainline match** is a NEC keymap holding half a remote's scancodes, a quarter of those on the
  same key: a remote sharing only the address agrees on none.
- **Canonical keys**: Android's names by the table in `remote_mapper/keys.py`, from
  `docs/remote-keymap.md`; a Linux key passes only when it is canonical already.

## Checked against what we ship

Each board's shipped keymap, read back from its stock firmware with no label given, 2026-12-17: a
key that differs would be a wrong reading; one that waits needs its printed label.

| Board                        | Remotes | Shipped keymap      | Same | Waits on its label             |
| ---------------------------- | ------- | ------------------- | ---- | ------------------------------ |
| H96 Max H313                 | 13      | `rc-h96max-h313`    | 17   | 5: voice, 4 app keys           |
| H96 Max M2 Plus, 3518, 3518D | 9       | `rc-h96max-m2-plus` | 17   | 5: voice, 4 app keys           |
| H96 Max RK3528, M2 Plus's kl | 6       | `rc-h96max-rk3528`  | 12   | none                           |
| HK1 RBox K8S                 | 11      | `rc-hk1-rbox-k8s`   | 12   | none                           |
| R69-1                        | 9       | `rc-r69-1`          | 14   | 8: voice, 4 app keys, 3 others |
| Tanix TX1 V2                 | 13      | `rc-tanix-tx1-v2`   | 30   | `1/a`, Android's `PERIOD`      |
| X98H                         | 12      | `rc-x98h`           | 26   | `@`, Android's `AT`            |

None differs. The vendor kernel's bundled table on the RK3528, `ir_key4`, comes back key for key.
Each keymap above, and each board's `ir_keyN` tables, hold every one of its board's remotes. The M20
has no IR receiver.

## Limits

- NEC remotes only; a layout for another protocol, such as `customer_rc5_ir_04.kl`, is skipped.
- `layouts` reads ext4 laid out whole, as an eMMC image holds it. An Android sparse image, such as
  an Allwinner package's `super.fex`, is unpacked by `simg2img` first; EROFS is not read.
- A key only its printed label names, such as an app or voice button, stays out until someone
  presses it on that remote. Stock keeps no text tying such a key to an app (the X98H's images,
  2026-12-17); its key layouts name it `F5` or `CALL`.
