# Remote desktop

A box's screen streamed to another computer: Sunshine on the box captures the desktop through labwc
and encodes it in the box's hardware, through the VA driver; Moonlight on the host shows it and
sends back the keyboard and mouse.

## Prerequisites

On the box: the desktop session logged in, `avahi-daemon` running, the VA driver installed, and
`vainfo --display drm --device /dev/dri/va` listing `VAEntrypointEncSlice` for an H.264 profile.

On the host: Moonlight, and a container runtime to build Sunshine (`container` on macOS, `podman` or
`docker` on Linux, with the same arguments). On macOS, Moonlight needs **Local Network** access in
System Settings → Privacy & Security to see a box.

## Build Sunshine

Sunshine is not in Debian, and on a GPU without OpenGL 3, the Mali-450 among them, it needs
`patches/sunshine`. Its sources come with their submodules, at its newest release, which the patches
follow, on the host:

```sh
TAG=$(git ls-remote --tags --refs --sort=-v:refname https://github.com/LizardByte/Sunshine.git 'v*' |
  head -1 | sed 's|.*refs/tags/||')
git clone --depth 1 --branch $TAG --recurse-submodules --shallow-submodules \
  https://github.com/LizardByte/Sunshine.git build/sunshine
git -C build/sunshine am "$PWD"/patches/sunshine/*.patch
```

It builds in a Debian trixie container for the box's architecture, with upstream's build
dependencies; its configure step downloads LizardByte's own FFmpeg build:

```sh
container run -d --name tvb-sunshine --label project=tvbian -c 8 -m 12G \
  -v "$PWD"/build/sunshine:/src debian:trixie sleep infinity
container exec tvb-sunshine sh -c 'apt-get update && apt-get install -y --no-install-recommends \
  build-essential cmake ninja-build git file pkg-config ca-certificates python3 python3-jinja2 \
  python3-venv nodejs npm glslang-tools libcap-dev libcurl4-openssl-dev libdrm-dev libevdev-dev \
  libgbm-dev libminiupnpc-dev libnuma-dev libopus-dev libpipewire-0.3-dev libpulse-dev libssl-dev \
  libsystemd-dev systemd-dev libudev-dev libwayland-dev wayland-protocols libx11-dev \
  libxcb-shm0-dev libxcb-xfixes0-dev libxcb1-dev libxfixes-dev libxrandr-dev libxtst-dev \
  libvulkan-dev qt6-base-dev qt6-svg-dev libva-dev libegl-dev libgl-dev libboost-dev'
container exec tvb-sunshine sh -c 'cmake -B /build -S /src -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_DOCS=OFF -DBUILD_TESTS=OFF -DCMAKE_INSTALL_PREFIX=/usr \
  -DSUNSHINE_ASSETS_DIR=share/sunshine -DSUNSHINE_EXECUTABLE_PATH=/usr/bin/sunshine \
  -DSUNSHINE_ENABLE_DRM=ON -DSUNSHINE_ENABLE_KWIN=ON -DSUNSHINE_ENABLE_PORTAL=ON \
  -DSUNSHINE_ENABLE_WAYLAND=ON -DSUNSHINE_ENABLE_CUDA=OFF &&
  ninja -C /build && cd /build && cpack -G DEB && cp cpack_artifacts/*.deb /src/sunshine.deb'
container rm -f tvb-sunshine
```

## Install

The package goes to the box and is installed there with its dependencies, which apt fetches; it
gives Sunshine the capabilities its capture needs. Loading `uinput` lets its udev rule give the
desktop user the virtual keyboard and mouse now; a boot does the same. From the host, with `BOX` the
box's `<hostname>.local`:

```sh
scp build/sunshine/sunshine.deb root@$BOX:/var/tmp/
ssh root@$BOX 'apt-get install -y /var/tmp/sunshine.deb && rm /var/tmp/sunshine.deb && modprobe uinput'
```

## Configure and start

Sunshine runs in the desktop user's session, as that user. Its settings say to capture through
labwc's screencopy, to encode with VA-API on the GPU's render node, and to listen on IPv6 as well as
IPv4: the box announces both addresses, and Moonlight picks the one it likes. A client asking more
than `max_resolution` is streamed at the largest size inside it and scales the picture up, so one
Moonlight setting serves every host; set it to what the box's encoder holds at 60 fps.
`max_bitrate`, in kbit/s, caps the stream likewise: a client's 4K setting asks over 100 Mbit/s, more
than a box's Wi-Fi carries, and a stream that loses packets freezes on keyframe requests. On the
box, as the desktop user:

```sh
mkdir -p ~/.config/sunshine
printf '%s\n' 'capture = wlr' 'encoder = vaapi' 'adapter_name = /dev/dri/renderD128' \
  'address_family = both' 'max_resolution = 1920x1080' 'max_bitrate = 20000' \
  > ~/.config/sunshine/sunshine.conf
sunshine --creds admin "$(openssl rand -hex 8 | tee /dev/stderr)"
systemctl --user daemon-reload
systemctl --user restart app-dev.lizardbyte.app.Sunshine.service
```

The second command sets the web page's login and prints its password. Its log,
`~/.config/sunshine/sunshine.log`, then names the encoder it found,
`Found H.264 encoder: h264_vaapi`, and on an OpenGL 2.1 GPU says `trying OpenGL 2.1` first.

## Pair

In Moonlight, click the box; it shows a PIN. Enter it on Sunshine's page,
`https://<hostname>.local:47990`, under PIN. Without a browser, the host sends it through the same
page's API: the pending pairing's id first, then the PIN with it.

```sh
curl -sk -u admin:<password> https://$BOX:47990/api/pin
curl -sk -u admin:<password> -X POST -H 'Content-Type: application/json' \
  https://$BOX:47990/api/pin \
  -d '{"pairing_id":"<id>","pin":"<PIN>","name":"<host>"}'
```

Moonlight then lists the box's Desktop; starting it streams the screen.

## Check

From the host, once paired: a 30 s stream while the box plays a clip, with Moonlight's frames
received and shown and Sunshine's keyframe requests, then a stream asked while the box's output is
off, which Sunshine refuses and survives:

```sh
tools/validate/stream.py --box root@$BOX
```

Caveats:

- A video that started before the stream keeps its layout until its next decoder: on a GPU that
  cannot read AFBC it is missing from the stream until then.
- While a stream runs, labwc composites what it showed on planes: a playing video costs the box GPU
  time, on its own screen as well.
- Only H.264 is offered where the VA driver encodes nothing else.
- A Mac receiving over Wi-Fi loses 80 to 100 ms of the stream at times, which a box receiving the
  same stream does not: Moonlight then asks a keyframe.
