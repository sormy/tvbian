# Sunshine

Streams the box's desktop and sound to Moonlight on another device.

## Use

On the box, install it and set the web page's login; the second line prints the password:

```sh
apt install sunshine
sunshine --creds admin "$(openssl rand -hex 8 | tee /dev/stderr)"
```

It starts with the desktop session. Settings, in `~/.config/sunshine/sunshine.conf`:

```ini
capture = wlr
# Moonlight finds the box over IPv6 too
address_family = both
# kbit/s: within the box's Wi-Fi
max_bitrate = 20000
```

On the other device, install Moonlight (`moonlight-stream.org`) and pick the box: it shows a PIN.
Enter it at `https://<hostname>.local:47990`, then start **Desktop**.

## Ours against stock

- Runs on OpenGL 2.1, as the Mali-450 has.
- Captures the screen by the display's writeback, with no GPU work, where the box has one.
- Streams the screen fitted into the client's size, its shape kept.
- Tray icons follow the icon theme.
- A stream asked with the screen off is refused, not a crash.
- Sound is read in 5.3 ms periods, not PipeWire's 2.7 ms: at those a busy box misses cycles, gaps in
  the stream's sound (`tvb-desktop`).
