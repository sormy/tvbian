# remote-mapper: every remote a box's stock firmware knows, for each kernel

A box ships with whichever remote its batch came with, and stock's firmware knows them all: one
table each. `remote-mapper` reads every table, gives each key the canonical key
(`docs/remote-keymap.md`), and writes them for each kernel: a mainline keymap module, or the
Rockchip vendor kernel's `ir_keyN` nodes. A key's meaning comes from the vendor's table and
Android's key layouts, never from the one remote at hand.

Run on the host, from this folder; it needs nothing past Python. `make check` runs its formatters,
linters and tests.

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

A Linux key means what Android makes of it: the IR device's own layout (`--layout`, Rockchip's
`<address>_pwm.kl`), else `Generic.kl`. Stock's `KEY_REPLY` is `DPAD_CENTER`, so `KEY_OK`.

## Map a box's remotes

1. **Copy out stock's tree and key layouts**: the decompiled factory tree, and every
   `usr/keylayout/` folder of the image's `system`, `vendor` and `odm`.
2. **Scan**: every remote, each key with its canonical key or what it waits on, and the mainline
   keymaps that already hold that remote.

   ```sh
   uv run remote-mapper scan factory_board.dts --keylayout system/usr/keylayout \
     --keylayout vendor/usr/keylayout [--layout vendor/usr/keylayout/<device>.kl] \
     --keymaps <linux>/drivers/media/rc/keymaps
   ```

3. **Name what waits by its label**: stock's `F3` to `F9` and the like are app and voice keys only
   the printed button names. A photo of the remote, or a press under `evtest`, gives each its key:
   `--key <usercode>:<command>=KEY_<name>`. A key no label names stays out.
4. **Write each kernel's form**, every remote at once; `--usercode` keeps only some.

   ```sh
   uv run remote-mapper map factory_board.dts <the scan's options> \
     --keymap rc-<board> --title '<model>'     # mainline: drivers/media/rc/keymaps/rc-<board>.c
   uv run remote-mapper map factory_board.dts <the scan's options> \
     --key-tables                              # Rockchip's vendor kernel: the ir_keyN nodes
   ```

   A keymap also needs its line in the keymaps `Makefile` and its `RC_MAP_` name in
   `include/media/rc-map.h`. Two remotes giving one scancode two keys is refused, naming both.

## How it reads them

- **Mainline's NEC decoder** reports a plain NEC frame as `address << 8 | command` and an extended
  one as `address << 16 | inverse << 8 | command`, whichever protocol the keymap names: one keymap
  holds every remote.
- **A mainline match** is a NEC keymap holding half a remote's scancodes, a quarter of those on the
  same key: a remote sharing only the address agrees on none.
- **Canonical keys**: Android's names by the table in `remote_mapper/keys.py`, from
  `docs/remote-keymap.md`; a Linux key passes only when it is canonical already.

## Limits

- NEC remotes only; a layout for another protocol, such as `customer_rc5_ir_04.kl`, is skipped.
- Key layouts are read from files; copying them out of the image is the dump's step.
