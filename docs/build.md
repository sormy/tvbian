# Building TVBian

`./build.sh` runs every step in one container image, `build-env/Containerfile` on Debian stable.
Outputs land in `build/out/`. Each kernel family and each package has a volume of its own for its
compiler cache, `tvb-work-<name>`, so different ones build at once, as many as the host's disk and
cores carry: a kernel takes about 6 GB while it builds. Everything else, U-Boot, boards, images and
the release steps, shares `tvb-work` and runs one at a time. A step refuses to start while another
holds its volume (each container is labelled `project=tvbian` and `tvbian.work=<volume>`), and
`./build.sh plan`, which empties `build/out/debs/`, while any build runs. A cache no longer wanted
goes with `container volume rm tvb-work-<name>`; a tree deleted from a volume frees nothing on a
macOS host until the volume is trimmed, and then only once Time Machine's local snapshots are gone:

```sh
container run --rm --cap-add CAP_SYS_ADMIN -v tvb-work:/work debian:trixie fstrim -v /work   # host
```

## Hosts

| Host           | Runtime           | State                                         |
| -------------- | ----------------- | --------------------------------------------- |
| macOS arm64    | Apple `container` | ✅ `brew install container`                   |
| Linux arm64    | `podman`          | ❓ `sudo apt install podman`                  |
| Linux x86-64   | `podman`, `qemu`  | ❓ `sudo apt install podman qemu-user-static` |
| GitHub Actions | `podman`, rootful | ✅ `ubuntu-24.04-arm`, `release.yml`          |

Every host builds in the same image, Debian stable on arm64, so each gets the same toolchain; an
arm64 host could build without it, and does not. An x86-64 host runs that arm64 image under `qemu`
(`--platform linux/arm64`): the same steps and outputs, slower for every instruction it emulates.
`binfmt_misc` belongs to the host kernel, so the host's `qemu-user-static` registers `aarch64`. ❓
byte-identical modules from a macOS and a Linux host.

The work volume is a case-sensitive ext4, never a bind mount: macOS's APFS is case-insensitive, and
the kernel has names that differ only by case (`xt_TCPMSS.h`, `xt_tcpmss.h`).

Maskrom, FEL, `amlcmd` and writing a card stay on the host: a container on macOS reaches no USB. So
do the tools they need: `./build.sh tool <name>` builds one from `tools/<name>/`, or `amlcmd` from
`src/amlcmd/`, natively, into `build/tools/<name>/`, its commands linked in `build/bin/`;
`./build.sh tools` builds every one.

| Host         | Beyond the runtime                       |
| ------------ | ---------------------------------------- |
| macOS arm64  | `xz`; host tools from `./build.sh tools` |
| Linux arm64  | a udev rule for maskrom USB              |
| Linux x86-64 | the same                                 |

Every host also needs `cc`, `patch`, `fdtput`, `fsck.ext4`, `python3` and `npx prettier`, and
`mtools` and `mkimage` for a board whose image has a FAT boot partition.

## Steps

```sh
./build.sh kernel meson64               # host: the kernel, headers, its drivers, the metapackage
./build.sh board h96max-m20             # host: tvb-h96max-m20, after the U-Boot it ships
./build.sh kernel meson64-next          # host: the same on the next series, opt-in
./build.sh kernel rk35xx-next2          # host: mainline beside the vendor kernels, opt-in
./build.sh package packages/media/rkhdrvivid   # host: a packages/ recipe, by src/tvb-build
./build.sh package-test packages/media/rkhdrvivid   # host: its whole folder, tests run
./build.sh debs                         # host: all of the above, every kernel and board
./build.sh image h96max-m20             # host: build/out/images/, from build/out/debs/
./build.sh image unified                # host: the same, one card for every RK3528 box
./build.sh test                         # host: tests/, src/tvb-build's and src/va-driver's
```

A recipe's build installs every deb in `build/out/debs/` over Debian's, its build dependencies'
included: a recipe removed or moved to another suite has its debs deleted from there with it, or the
next build links them, and its packages depend on what Debian does not ship.

A build, and `package-test`, stop where a build dependency of ours has no deb there: Debian's would
take its place unsaid. `tvb-va-driver`'s tests need `ffmpeg` and `mpv` built too, as its CPU engine
is our FFmpeg.

`src/rkhdrvivid` tests against the 3518D's stock `libhdr_params_parser.so`, kept in
`build/vendor-blobs/rk3528-hdr/`. Its package build leaves the tests where `TVB_BUILD_STAGE` says,
and `make check` runs them on a box:

```sh
TVB_BUILD_STAGE=/out/stage ./build.sh package packages/media/rkhdrvivid   # host
make -C src/rkhdrvivid OUT=../../build/out/stage/rkhdrvivid/src/build check TARGET=root@<box> \
  STOCK=../../build/vendor-blobs/rk3528-hdr/libhdr_params_parser.so      # host
```

`./build.sh` alone lists every step and `TVB_BUILD_*` variable. A kernel is a recipe,
`packages/kernel/<family>/`, `Kind: kernel`: its source, `config/defconfig`, `config/fragment` on
top and a `series`, a line `<folder in the tree>:<patch>` where a patch applies below the root. A
`-next` kernel names its base in `Extends`, taking its defconfig and fragment, its own fragment
after. `Follow: longterm` or `stable` builds kernel.org's newest release of that kind, its series
followed without a bump. Its version is its tree's Makefile's. A git source's `Mirror` names copies
of its repository, tried in order when its own cannot be listed or refuses a file; a source pinned
to a commit, as a plan's is, fetches that commit from whichever answers (`gregkh/linux` on GitHub
for kernel.org's stable tree). A kernel's out-of-tree drivers, `packages/modules/<name>/` recipes,
`Kind: module`, whose `Kernels` names it or a pattern matching it (`rk35xx*`; none is `*`, every
kernel), build in its step into `tvb-<name>-modules-<kernelrelease>`; the metapackage depends on
them, and a driver's change rebuilds every kernel it names. A local build is versioned `0+local`, a
shadow's `<Debian's>~0+local`, below every published one and Debian's:
`apt install --allow-downgrades ./<deb>` puts it on a box, and `apt upgrade` brings the archive's
back. A board builds once `packages/kernel/` has its `BOARD_KERNEL`. `TVB_BUILD_SUITE=forky` builds
against Debian testing. `TVB_BUILD_DEBUG=1` adds a kernel's series lines tagged `@debug`, test hooks
no release ships, and keeps a package's `-dbgsym` debug symbols. Such a kernel's release ends in
`-debug` (`6.18.68-tvb-meson64-debug`), its own packages and module directory, and it builds no
family metapackage: it never replaces a release kernel in `build/out/debs` or on a box.

A one-file kernel change goes through the step too: the patch in the kernel's `series`, then
`./build.sh kernel`. The step brings ccache and the host's CPUs and memory; a bare `container run`
gets the runtime's 4 CPUs and 1 GB and no cache, 40 minutes where the step takes under two. A kernel
goes on a box with every deb its step built, `tvb-*-modules` included, in one `dpkg -i`: the
kernel's own `modules.dep` drops a driver whose package ran `depmod` before it.

## Release

```sh
./build.sh release --key <private-key-file>   # host: plan, build what moved, images, signed repo
./build.sh serve                              # host: build/out/ on port 8000
./build.sh publish                            # host: gh, a clean and pushed tree
```

The plan looks up each group's `X-Tvb-Inputs`, from `release/inputs.sh` or a recipe's from
`tvb-build`, in the published `Packages`: a match is fetched, anything else builds at the next
revision, `6.18.57-1` then `-2`, or `1` then `2`. Plan and notes land in `build/out/release/`. A
kernel's plan line ends with the commit it resolved, which its release build takes, so an upstream
release during the run changes nothing. `release` is `plan` then `assemble`; `assemble` builds what
the plan calls new, skipping a kernel whose debs are already in `build/out/debs/`, then the guard,
the images and the repo. `packages` builds the plan's new packages alone, then the guard: the check
before pushing a package change, and CI's early one; `TVB_RELEASE_PACKAGES=0` leaves them out of
`assemble`. A package build skips our own code's tests; `TVB_RELEASE_TEST=1` runs those of what it
rebuilt.

### A patch release

A fix goes out to `apt upgrade` between the weekly releases, without images: the packages named, and
any changed one of ours they build with. Nothing else that moved ships, and nothing expires. Once
the fix is pushed:

```sh
gh workflow run release.yml -f packages="packages/media/ffmpeg packages/display/libdrm"   # host
```

The names are `packages/` folders, a kernel's too, or `boards/` ones; a held one is refused. The run
waits for one in progress, the push's own included. On a host, `./build.sh plan <folder>...`, then
`./build.sh assemble --key <private-key-file>` and `./build.sh publish`. The next full release takes
the same packages as published, and its images carry them.

### What ships

`Held: <reason>` in a recipe keeps it out of releases, the reason in the plan. Local builds are
unaffected; remove the line to release it.

A path that moves between packages needs `Replaces` and `Breaks` on its new owner, versioned below
the old owner's first release without it; `release/guard.sh` fails the release otherwise, checking
the debs a run adds against the published `Contents`. A path renamed within one package needs
neither.

A board renamed gets no transition package: a box on the old package moves by hand, as the board's
`board.md` says.

Testing the served repo from a box, 🟡 run from a trixie container only:

```sh
src='deb [signed-by=/usr/share/keyrings/tvb-archive-keyring.gpg] http://<mac>.local:8000/repo/ ./'
echo "$src" | sudo tee /etc/apt/sources.list.d/tvb-test.list && sudo apt update   # box
```

`publish` refuses a dirty tree or an unpushed commit, so every release names its commit, and a live
index other than the one the run was planned against. It deletes the debs no index names, a failed
run's, then uploads the new debs and the index to the rolling `apt` release, a pre-release so it is
never latest. `release/verify.py` then reads the repo back as a box would: `InRelease` signed by our
key, the index matching `Release`, every deb served at its indexed size, every `Depends` on a `tvb-`
or kernel package resolvable. Only then do the expired debs go, and the images with a signed
`SHA256SUMS` go up to a release named by the day, `.2` for a second. One key signs CI's releases and
a Mac's alike; `verify.py` also runs alone, on the host.

## CI

`.github/workflows/release.yml` splits the same steps into jobs, on `ubuntu-24.04-arm`: native
arm64, GitHub's hosted runners, free for a public repo.

| Job      | Count        | Does                                                       |
| -------- | ------------ | ---------------------------------------------------------- |
| plan     | 1            | each group's version, `new` or `published`, as an artifact |
| kernel   | one a kernel | that kernel's debs, unless already published; as artifacts |
| packages | 1            | the new packages, then the guard; as artifacts             |
| test     | 1            | `tests/`, on the runner; the release waits on it           |
| release  | 1            | boards, guard, images, repo; publish                       |

| Trigger                   | Builds                | Publishes |
| ------------------------- | --------------------- | --------- |
| `schedule`, Mondays 03:17 | everything that moved | yes       |
| `workflow_dispatch`       | the same              | yes       |
| the same, with `packages` | those named           | apt only  |
| a push to a build input   | the same              | no        |
| a pull request            | at the PR's pins      | no        |

A run that does not publish also skips expiry and the release notes; it checks what a release would
build, and the `test` job runs on every one.

The release job starts only once every kernel job, the packages and the tests passed, so a failure
publishes nothing. A failing package or guard ends its own job early; the kernels still build and
save their caches. Only the release job signs, from the `ARCHIVE_SIGNING_KEY` secret. A dispatch
with `clean` builds without ccache; one with `unguarded` skips `release/guard.sh`, for a release no
box upgrades into.

- **Schedule:** off the hour, where GitHub delays or drops fewest runs. A public repo's schedule is
  disabled after 60 days without a push; a dispatch revives it, and covers a dropped week.
- **Disk:** a runner has 14 GB, the binding limit. The fragment's `CONFIG_DEBUG_INFO_NONE=y` drops
  debug info and BTF, and each job deletes the runner image's preinstalled toolchains.
- **ccache** alone carries over: each kernel job keeps its own through `actions/cache`
  (`TVB_BUILD_CCACHE_DIR`), the packages job one, and the release job one for the boards, each
  capped at 1 GB so they fit the repo's 10 GB. Families do not share one: their configs differ. A
  pull request reads `main`'s and saves only its own; one unused for 7 days is evicted. A package's
  recipe may turn its cache off in CI (`Ccache: ci off`), or give it one of its own, in the runner's
  work volume, never saved.
- **Unchanged pins** still give a new image: `mmdebstrap` pulls the week's Debian updates.

`docs/sources.md` holds what floats and what is pinned.

## Hosting

Everything is published from this repo, as GitHub releases.

| What        | Where                                                   |
| ----------- | ------------------------------------------------------- |
| apt repo    | release `apt`, rolling, never latest: `.deb`s and index |
| images      | release `YYYY-MM-DD`, every one kept                    |
| checksums   | `SHA256SUMS`, signed, beside the images                 |
| signing key | `keyring/tvb-archive-keyring.gpg`; CI signs from secret |

An image is named `tvbian-<board>-<codename>-<YYYY-MM-DD>.img.xz`, the unified card naming its board
`unified`, so a downloaded file still says what it is, and a board's images sort together. Every
image is kept, so a past one can be flashed to bisect.

`apt` expires, since GitHub holds at most 1000 assets in a release. `release/expire.py` keeps each
package's newest version, and an older one for `TVB_APT_KEEP_DAYS` after something newer replaced
it, six months by default; a kernel's own packages, named for its release, stay while a kept
metapackage depends on them, its headers beside them, and every deb a run built or reused stays. So
`apt install linux-image-<kernelrelease>` goes back to any kernel replaced in that window without a
reflash. Expiry happens only in a run that publishes, a scheduled or dispatched one, which is the
only kind that signs: an unsigned run, a push, a pull request or a local `./build.sh assemble`,
merges its debs into the index and drops nothing. A publishing run with nothing new leaves the `apt`
repo as it is, though its images still go out. `./build.sh test` runs the rule's cases.

The repo is flat, `Packages.xz`, `Release` and `InRelease` beside the `.deb`s, from
`apt-ftparchive`, signed with `gpg`. apt's `https` method follows `releases/download`'s redirect to
the asset and checks its hash; ✅ in a `debian:trixie` container, 2026-10-18.

```sh
deb [signed-by=/usr/share/keyrings/tvb-archive-keyring.gpg] https://github.com/sormy/tvbian/releases/download/apt ./
```

The key never expires: a box that missed a renewed keyring would fail `apt update` with `EXPKEYSIG`
and could not fetch the fix. Rotation is in `keyring/README.md`.

## Website

`python3 site/build.py` writes `build/out/site/`. Its inputs, the deploy to GitHub Pages and its
triggers are in `site/README.md`.

## Image

`mmdebstrap --variant=minbase` of the suite, plus one list, `image/packages.list`, shared by every
board, `tvb-base`, and the two files of image state in `image/rootfs/`. A board adds packages only
through `tvb-<board>`'s `Depends:`. Every package is Debian's except the `tvb-*` ones, so
`apt upgrade` keeps the whole box current. No desktop, no recommends, no translations.

An image build takes its debs from `build/out/debs/`, or from `TVB_BUILD_DEBS`, where another build
wrote them.

The unified card, `./build.sh image unified`, is one image for every RK3528 box: no board's package,
the `rk35xx-next2` kernel, every radio's firmware, `u-boot-one`'s FIT, and dtx's rules blobs in
`/boot/dtx`, which U-Boot's preboot translates the box's stock tree by. `image/unified.sh` writes
its menu from the RK3528 boards' command line, and its rules from `image/unified.dtx.defaults.conf`
beside the target base's defaults.

Each build reads the suite's codename from Debian's `stable` alias, so a new Debian release
publishes the week it lands. A box never moves on its own: its `sources.list` names the codename.

### First boot

- **Login:** `ssh root@<hostname>.local`, password `1234`, expired by `chage -d 0`, so PAM asks for
  a new one before any shell. A drop-in lets `sshd` take a root password. A second box of the same
  board answers as `<hostname>-2.local`.
- **No Ethernet:** a USB Ethernet adapter (`r8152`, `ax88179_178a`, `asix`, `cdc_ether`, `cdc_ncm`
  in the fragment), or HDMI and a keyboard on `tty1`, then `nmtui`.
- **Unique per box:** SSH host keys and `machine-id`, generated at first boot.
- **The rootfs** fills its medium: `x-systemd.growfs`, with a quarter free in the image.
- **`systemd-firstboot`** adds nothing: on a Debian rootfs with `/etc/shadow` present it never asks
  for a root password, and the image presets locale, keymap and timezone.

The rest, a user, the timezone, the locale and Wi-Fi, is `docs/first-login.md`.

### Firmware

The vendor's, from the board's stock image, unless a newer build or one that runs on our driver
replaces it: each file's origin and version is in `firmware/<chip>/README.md`. No Debian firmware
package is a dependency: `firmware-mediatek` is 46 MB for one file, `firmware-misc-nonfree` 13 MB
for two, both older than or identical to the stock builds.

| Blob              | Source                     | Ships in                |
| ----------------- | -------------------------- | ----------------------- |
| Seekwave SWT6621S | 3518, 3518D stock          | `tvb-firmware-swt6621s` |
| MT7668            | M20 stock                  | `tvb-firmware-mt7668`   |
| AIC8800 family    | radxa-pkg/aic8800          | `tvb-firmware-aic8800`  |
| meson vdec, venc  | M20 stock; WAVE420L, newer | `tvb-firmware-amlogic`  |

The meson H.264 file is the factory's newer GXL build and shadows Debian's on any Amlogic box. Three
others are GXLX2's builds of names Debian builds for G12A and GXL: they install to
`updates/meson/gxlx2/`, which no request names, and the M20 links them into `/usr/lib/tvb/firmware`.

### eMMC wear

| Writer      | Where                    | Mechanism                               |
| ----------- | ------------------------ | --------------------------------------- |
| swap        | zram, half of RAM        | `systemd-zram-generator`                |
| the journal | RAM, batched to the eMMC | `tvb-journal-spill`, in `tvb-base`      |
| `/tmp`      | tmpfs                    | trixie's default                        |
| `/var/log`  | eMMC: `apt`, `dpkg` only | minbase ships no `rsyslog`              |
| TRIM        | weekly                   | `fstrim.timer`, enabled by `util-linux` |

The journal stays in `/run`, 64 MB, and moves to `/var/log/journal` at three quarters full (a
15-minute check), daily and at shutdown, so `journalctl -b -1` reads the previous boot. An unplug
loses what had not moved yet.

### A board package for the right box

Every board package names its family in `X-Tvb-Family`. `tvb-base` runs `/usr/lib/tvb/board-check`
before `apt` changes anything, and it refuses a board package of another family than the loader on
the eMMC:

| Family       | Loader magic | eMMC byte |
| ------------ | ------------ | --------- |
| `rk35xx`     | `RKNS`       | 32768     |
| `meson-gxl`  | `@AML`       | 528       |
| `sunxi-h616` | `eGON.BT0`   | 8196      |

A blank or unknown eMMC passes. `TVB_SKIP_BOARD_CHECK=1` skips the check; the image build sets it.

### Taken from Armbian

What `armbian-bsp` does, done by a Debian package where one exists and by ours only where none does.

| Need                      | Armbian                     | TVBian                              |
| ------------------------- | --------------------------- | ----------------------------------- |
| root, `1234`, must change | `armbian-firstlogin`        | `chage -d 0 root`                   |
| rootfs fills the medium   | `armbian-resize-filesystem` | `x-systemd.growfs`                  |
| swap in RAM               | `armbian-zram-config`       | `systemd-zram-generator`            |
| logs in RAM               | `armbian-ramlog`            | `tvb-journal-spill`, journald flush |
| login names the board     | `armbian-motd`              | `update-motd.d`, in `tvb-base`      |
| Wi-Fi power-save off      | NM conf                     | the same, with a stable MAC         |
| boot log stays on tty1    | `getty@tty1` drop-in        | the same drop-in                    |
| lean image                | apt conf                    | the same lines                      |

Power-save stays off: every box is mains-powered, so it would only add latency. The console gets the
kernel's boot log until `kernel.printk = 1 4 1 7` applies; after that only emergencies, oopses and
panics, with `dmesg` and the journal keeping the rest.
