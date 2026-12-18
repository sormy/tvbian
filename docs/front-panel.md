# Front-panel clock and icons

A box whose front-panel display has a driver shows the time on it, whatever the chip: the clock runs
wherever a display named `display` and its colon, `display::colon`, appear under `/sys/class/leds/`.
Settings go in `/etc/default/tvb-front-panel` on the box:

| Setting              | Values                                    | Default         |
| -------------------- | ----------------------------------------- | --------------- |
| `DISPLAY_CLOCK`      | `12h`, `24h`, `off`                       | `24h`           |
| `DISPLAY_BRIGHTNESS` | `1`–`8`                                   | `3`             |
| `DISPLAY_COLON`      | `on`, `off`, `blinking`                   | `blinking`      |
| `DISPLAY_TIMEZONE`   | Zoneinfo name, such as `America/New_York` | System timezone |

The clock picks up a change at the next minute. To apply it now, on the box, as root:

```sh
systemctl start tvb-front-panel.service
```

- The 12-hour clock leaves the leading digit blank for single-digit hours.
- `DISPLAY_CLOCK=off` blanks the digits and the colon.
- A panel with fewer than 8 brightness levels caps `DISPLAY_BRIGHTNESS` at its top one.
- Asleep, the panel is dark. It redraws at once on waking, and when the system clock or time zone is
  set.

## Icons

A panel's status icons follow the box, set at each minute's update and at once when a card or a
screen comes or goes; a link and a USB device switch theirs as they happen:

| Icon        | Lights                                                      |
| ----------- | ----------------------------------------------------------- |
| `lan`       | the box's wired interface has a link                        |
| `wlan`      | the box's wireless interface has a link                     |
| `usb`       | a device is plugged into a USB port                         |
| `sd`        | a card is in the SD slot                                    |
| `hdmi`      | a screen is connected                                       |
| `bluetooth` | Bluetooth is powered                                        |
| `power`     | the box is on                                               |
| `play`      | `tvb-front-panel play`                                      |
| `pause`     | `tvb-front-panel pause`; `tvb-front-panel stop` clears both |

A player calls `tvb-front-panel play`, `pause` or `stop`; the `video` group may, so a desktop user's
player needs no root. A USB network adapter lights `lan` or `wlan` only on a box without its own. An
icon whose trigger the kernel lacks stays dark.

## By hand

The panel is a set of LEDs under `/sys/class/leds/`, on the box, as root:

| Path                                         | Write                                |
| -------------------------------------------- | ------------------------------------ |
| `/sys/class/leds/display/message`            | the text to show: `echo 1234 > …`    |
| `/sys/class/leds/display/brightness`         | `0` off, `1` up to `max_brightness`  |
| `/sys/class/leds/display::<icon>/brightness` | `1` on, `0` off                      |
| `/sys/class/leds/display::<icon>/trigger`    | what lights it on its own, or `none` |

The service redraws the clock and resets the icons each minute:
`systemctl stop tvb-front-panel.timer` first keeps what you write;
`systemctl start tvb-front-panel.timer` gives the panel back.
