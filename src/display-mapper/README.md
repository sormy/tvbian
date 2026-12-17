# display-mapper: a front panel's map from its vendor driver

A vendor tree gives a panel's pins, never its map: which `<grid segment>` lights each digit's
segment, and each icon. That lives in the vendor's driver code: a built-in kernel driver, a module
or a service. `display-mapper` runs the driver's own drawing function under emulation and writes the
`display` node the tm16xx driver takes.

Run on the host, from this folder; `uv` fetches its two Python packages on the first run.
`make check` runs its formatters, linters and tests.

```sh
uv run display-mapper <vmlinux|module.ko|program> --ram <symbol>[:<bytes>] \
  --compatible <name> [--compatible <name>] \
  --digits '<function>(<expression of d0, d1, …>)' \
  [--icon <function>=<call>] [--icon <function>=<grid>,<segment>] [--follow <regex>]
```

1. **Find the driver** in the stock image: a built-in driver in the vmlinux the boot image holds, a
   module or a program in its partition.
2. **Name its pieces** from its symbols (`nm`, `objdump -t`):

   | Option         | Names                                                            |
   | -------------- | ---------------------------------------------------------------- |
   | `--ram`        | the buffer the driver copies to the chip, byte for byte          |
   | `--compatible` | the chip, as the tm16xx binding names it; sets the RAM's layout  |
   | `--digits`     | the call drawing digit `d0` leftmost: `show(d0*10+d1, d2*10+d3)` |
   | `--icon`       | a call lighting one icon, or a pair read elsewhere; repeatable   |
   | `--follow`     | functions the call needs run; any other call returns 0 at once   |

3. **Run it**, and put the node it prints under the panel's bus in the board's patch, with the pins
   from the factory tree's node.

On the X98H's stock kernel:

```sh
uv run display-mapper vmlinux --ram Led_Buffer \
  --compatible wxicore,aip1628 --compatible titanmec,tm1628 \
  --digits 'Led_Time_Display(d0*10+d1, d2*10+d3)' \
  --icon usb='usb_led_switch(1)' --icon sd='card_led_switch(1)' \
  --icon wlan='wlan_led_switch(1)' --icon apps='app_led_switch(1)' \
  --icon lan='ethernet_led_switch(1)' --icon colon='MDrv_Test(2)'
```

## How it reads the map

- **Digits**: ten calls, each on a fresh machine, every position showing every digit at a different
  time. The bit lit exactly when a segment should be is that segment. Fonts differ in 6's `a`, 7's
  `f` and 9's `d`; those are not compared.
- **Icons**: the bits a call lights outside the digits. The call repeats on one machine, up to 100
  times, until a bit lights: a blink timer counts down before it toggles.
- **The chip's RAM**: two bytes a grid on the TM1628 family, one on the TM1650 family; bit `b` of a
  grid's second byte is segment `8 + b`.

## Limits

- AArch64 binaries only; another architecture is refused by name.
- The `--ram` buffer must be the chip's RAM image. A driver that keeps its own logical buffer and
  maps it on the way out needs its mapping read by hand.
- A drawing function that range-checks its input, such as hours below 24, refuses some frames, and
  the solve fails naming the segment no bit matched.
- A module's relocations are the AArch64 kinds a compiler emits for code and data; another kind is
  refused by its number.
