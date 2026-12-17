# display-mapper: a front panel's map from its vendor driver

A vendor tree gives a panel's pins, never its map: which `<grid segment>` lights each digit's
segment, and each icon. That lives in the vendor's driver, and each vendor writes it differently: a
font in code or in a table, digits drawn into a RAM buffer or written to the chip one by one, icons
switched in the kernel or by a userspace service. `display-mapper` runs the driver's own drawing
function under emulation and writes the `display` node the tm16xx driver takes. A recipe holds what
one vendor's driver needs, so a known driver maps by name.

Run on the host, from this folder; `uv` fetches its two Python packages on the first run.
`make check` runs its formatters, linters and tests.

## Map a panel

1. **Find the driver** in the stock image: built into the kernel, a module, or a program. A raw
   arm64 `Image` has no symbol table; `vmlinux-to-elf` rebuilds one from its kallsyms.
2. **Scan it**: recipes that match, symbols that look like a panel driver, and every digit font
   table with the bits its segments sit on. A minute for a 30 MB kernel.

   ```sh
   uv run display-mapper scan vmlinux
   ```

3. **A recipe matches: map by it.** `--compatible` names the board's own chip when it is not the
   recipe's.

   ```sh
   uv run display-mapper map vmlinux --compatible wxicore,aip1628 --compatible titanmec,tm1628
   ```

4. **No recipe: name the driver's pieces** from its symbols and code, and map by hand:

   ```sh
   uv run display-mapper map vmlinux --compatible <chip> \
     --digits '<call of d0, d1, …>' (--ram <symbol>[:<bytes>] | --writes <function>) \
     [--icon <name>=<call>] [--icon <name>=<grid>,<segment>] [--follow <regex>]
   ```

   | Option         | Names                                                                           |
   | -------------- | ------------------------------------------------------------------------------- |
   | `--compatible` | the chip, as the tm16xx binding names it; sets the RAM's layout                 |
   | `--digits`     | the call drawing `d0` leftmost: `show(d0*10+d1, d2*10+d3)`, `show(f"{d0}{d1}")` |
   | `--ram`        | the buffer the driver copies to the chip, byte for byte                         |
   | `--writes`     | the function taking (command, byte) for the chip, where there is no buffer      |
   | `--icon`       | a call lighting one icon, or a pair its source names; repeatable                |
   | `--follow`     | functions the call needs run; any other call returns 0 at once                  |

   Text in a call, `f"{d0}{d1}"`, is passed as a pointer to its bytes.

5. **Add the recipe** once the map is right: `display_mapper/recipes/<driver>.toml`, its options as
   keys, `symbols` the names that identify the driver, `description` where it was seen and where its
   icons come from. `tests/test_recipes.py` lists the shipped recipes.
6. **Put the node** under the panel's bus in the board's patch, with the pins from the factory
   tree's node.

## Recipes

| Recipe           | Driver                                  | Digits land              | Icons                    |
| ---------------- | --------------------------------------- | ------------------------ | ------------------------ |
| `yxt-vfd`        | Allwinner kernel `vfd.c`, TM1623 family | `Led_Buffer`, transposed | a switch function each   |
| `rockchip-fd655` | Rockchip kernel `fd655_dev`, FD655      | `FD655_Disp` writes      | bits `FD655_Demo` writes |

## How it reads the map

- **Digits**: ten calls, each on a fresh machine, every position showing every digit at a different
  time. The bit lit exactly when a segment should be is that segment. Fonts differ in 6's `a`, 7's
  `f` and 9's `d`; those are not compared.
- **Writes**: each call to the `--writes` function is stubbed and kept as (command, byte); the
  chip's addressing turns the commands into RAM, the last write to an address winning.
- **Icons**: the bits a call lights outside the digits. The call repeats on one machine, up to 100
  times, until a bit lights: a blink timer counts down before it toggles.
- **The chip's RAM**: two bytes a grid on the TM1628 family, one on the TM1650 and FD655 families;
  bit `b` of a grid's second byte is segment `8 + b`.
- **Font tables**: ten entries as bytes, 16- or 32-bit words, or (character, byte) pairs, each the
  digits under some bit order. A table gives the segments' bits, never which grid a digit is on.

## Limits

- AArch64 binaries only; another architecture is refused by name.
- The `--ram` buffer must be the chip's RAM image. A driver that keeps its own logical buffer and
  maps it on the way out needs its mapping read by hand.
- Icons a userspace service sets are read from that program by hand, as pairs.
- A drawing function that range-checks its input, such as hours below 24, refuses some frames, and
  the solve fails naming the segment no bit matched.
- A module's relocations are the AArch64 kinds a compiler emits for code and data; another kind is
  refused by its number.
