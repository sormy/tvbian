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

Optional, for a higher frame rate: stream at half the screen's size.

```sh
mkdir -p ~/.config/environment.d
printf 'SUNSHINE_SCALE_DOWN=2\n' > ~/.config/environment.d/sunshine.conf
```

## Ours against stock

- Runs on OpenGL 2.1, as the Mali-450 has.
- Captures the screen by the display's writeback, with no GPU work, where the box has one.
- Streams the screen's size, not the client's.
- Tray icons follow the icon theme.
- A stream asked with the screen off is refused, not a crash; through the writeback, not yet.
