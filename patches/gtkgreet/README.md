# gtkgreet — the greeter outlives a screen that goes

In layer-shell mode, as `tvb-desktop`'s greeter runs it (`gtkgreet -l`), gtkgreet gives each monitor
a window and destroys it when the monitor goes; GtkApplication then quits with its last window. A
screen unplugged, or an HDMI link that drops while it comes up, ends the greeter, and greetd stops
after five such exits. `packages/desktop/gtkgreet` rebuilds Debian's `gtkgreet` with the fix.

| Patch  | Does                                      | Upstream |
| ------ | ----------------------------------------- | -------- |
| `0001` | holds the application in layer-shell mode | not sent |

`monitor-added` already creates the new monitor's window; with the hold, gtkgreet waits for it.
