# TODO

What spans families lives here. An item that needs its own page gets one beside this file, listed
below.

## Themes

Selected by the owner; each page holds every item of its theme, whatever the family.

| Page               | Theme                                                                        |
| ------------------ | ---------------------------------------------------------------------------- |
| `adoption.md`      | other distributions' kernel patches: imports, ports, the sweep               |
| `generic-image.md` | one image for every box: the translator, facts, patch lines without a source |

## Plan

The order work resumes in, from 2026-12-18; each step's own item holds its detail.

1. **X98H's power key** suspends, as its siblings' do, once its `s2idle` is tested (`x98h.md`).
2. **Every RK35xx box through a device-suspend test**: seen hanging once, on the M2 Plus; each box
   tested in turn (`rk35xx.md`).
3. **The whole family adopted**: every family's 7.3 imports are in, under
   `patches/linux/<source>/<family>/`; next the patches that conflicted (Rockchip's 95; Amlogic's
   55; Allwinner's 81), then 6.x (`adoption.md`).
4. **Four kernels**: `tvb-current`, `tvb-edge`, `tvb-rockchip-current`, `tvb-rockchip-edge`, with
   the migration and the release's names (below).
5. **The weekly sweep scheduled**: `patch-sweep` run each week, its `new-since-last.tsv` read and
   acted on (`adoption.md`).

## Open

- [ ] **The next release goes out whole**: the owner releases kernels and user space as one bundle
      (2026-12-23), so neither side guards against an older other. Everything in it is on `main`,
      not pushed. A package's commit is the last that changed it:

  | Package                  | Commit     | Ran on                     |
  | ------------------------ | ---------- | -------------------------- |
  | `libdrm`                 | `43da51f4` | all four boxes             |
  | Mesa                     | `b0992e12` | all four boxes             |
  | `libliftoff`             | `ba5696e2` | all four boxes             |
  | wlroots                  | `0b86e46f` | all four boxes             |
  | labwc                    | `1d7276e0` | all four boxes             |
  | `tvb-desktop`            | `21129bff` | all four boxes             |
  | mpv                      | `8cae396d` | all four boxes             |
  | FFmpeg 7.1               | `5baf8c68` | all four boxes             |
  | `tvb-va-driver`          | `888014bc` | M2 Plus, 4K seeks alone    |
  | `chromium-gles2`         | `a62d6f38` | M2 Plus, 3518D, M20, H.264 |
  | kernel `rk35xx` 6.1.172  | `e39baa24` | 3518D, M2 Plus             |
  | kernel `meson64` 6.18.71 | `87ddc988` | M20                        |
  | kernel `sunxi64` 6.18.71 | `c0fe92d1` | H313                       |

  The boxes are the 3518D, the M2 Plus, the H313 and the M20, one or two a family; each has booted
  its kernel by U-Boot. What is proven where, the push day's steps, the sources that move by
  themselves and the boxes' state: "Appendix: the next release".

  Missing before the push, in this order:

  1. **The M20's HEVC core, stuck again on the bundle's 6.18.71** (2026-12-25): after one VA suite,
     and minutes after the next boot, when the box left the network. `amlogic.md`, "The HEVC core
     never left unusable until a reboot": Critical, its trigger not known.
  2. **`tvb-va-driver` of `888014bc` and `chromium-gles2` of `a62d6f38`, built and put on all four
     boxes.** They bring H.264 4K60 to its rate on a 4K screen and the right picture after a 4K
     seek; both ran by bind mounts. Then the VA suite whole on one box a family, `desktop.py` and
     `browser.py`'s 4K cases. The suite on the driver before, `c74c77da`: 124 pass on the 3518D and
     on the M2 Plus, damaged MPEG-2 as filed; not yet on the H313 and the M20.
  3. The regression's `extended` profile on the H313 and the M20, unattended, 2 h 10 min on the
     3518D. The H313's kernel log of its `default` run is lost, so a warning in it would be unknown;
     this run closes that.
  4. If wanted in this release: `meson64-next`'s decoder fixes (`amlogic.md`, "7.3 carries 6.18's
     decoder fixes") and the repair of `rk35xx-next2`'s decoder hang (`rk35xx-mainline.md`, High).
     Both are optional kernels, the hang is in the released one too: neither holds the push.

  The owner's to decide; the first is answered, the others are open (2026-12-25):

  1. **The `Held:` lines** stay until the owner has tested the bundle end to end, by hand, and says
     so. Nine recipes keep the desktop, the browser, Mesa, the VA driver and Sunshine out of a plan;
     unlifted, a push ships half the bundle.
  2. **The kernels of the build's minute**: pinned to the tested versions for this release, or
     whatever kernel.org's newest is then.
  3. **Sunshine**, in or out.
  4. **When to push.** GitHub releases whatever `origin/main` holds on Mondays at 03:17 UTC, next on
     2026-12-28.

  Left out of the bundle until its proof is in:

  | Change                                   | Where                      | Proof                                              |
  | ---------------------------------------- | -------------------------- | -------------------------------------------------- |
  | FFmpeg's `v4l2m2m` waits on a full queue | `build/tmp/vp9-b/ff-debs/` | `hold_probe` stop and pause, the VP9 clips by sums |
  | The RK3528's read-rate refusal for AFBC  | `rk35xx`, as `@debug`      | its switch shows no freeze                         |

- [ ] **Two mainline kernels for every family, named as other distributions name theirs** (owner's
      decision, 2026-12-17):

  | Kernel                 | From today's                                   | Base          |
  | ---------------------- | ---------------------------------------------- | ------------- |
  | `tvb-current`          | `meson64`, `sunxi64`, and Rockchip backported  | mainline 6.18 |
  | `tvb-edge`             | `meson64-next`, `sunxi64-next`, `rk35xx-next2` | mainline 7.3  |
  | `tvb-rockchip-current` | `rk35xx`                                       | Rockchip 6.1  |
  | `tvb-rockchip-edge`    | `rk35xx-next`                                  | Rockchip 6.12 |

  Release names follow: `7.3.9-tvb-edge`, `6.1.172-tvb-rockchip-current`: every kernel we build is
  `tvb-`, and a vendor's source tree names its vendor, as a second vendor's would. One series and
  one config per mainline kernel; a choice one family made alone moves to its boards' command line
  or tree. `tvb-edge` first, as no box ships it, proven on one box per family; then `tvb-current`,
  with transitional packages (`Replaces`, `Breaks`) for the family metapackages. The RK35xx boards
  default to `tvb-current` once it passes their regression; the Rockchip kernels stay installable.
  Four kernels in all, their caches kept across the rename: ccache's base is the kernel's own tree,
  not `/build`, so a renamed or merged kernel, and its debug build, hit the same entries; the
  Rockchip git caches (`/build/cache/rk35xx.git`) move to the new names, not refetched.

  A box moves by a plain `apt upgrade`, nothing done by hand:

  - Transitional metapackages: `linux-image-tvb-meson64` and `-sunxi64` depend on
    `linux-image-tvb-current`; `-rk35xx` on `-tvb-rockchip-current`, `-rk35xx-next` on
    `-tvb-rockchip-edge`, `-rk35xx-next2`, `-meson64-next` and `-sunxi64-next` on `-tvb-edge` (the
    owner, 2026-12-23). `packages/retired` lists them.
  - Old kernels stay installed, their tree links too: a boot menu fallback until `autoremove`.
  - Boards depend on the new names; RK35xx boards on `tvb-rockchip-current` until `tvb-current`
    passes their regression, so a newer mainline never becomes their default unasked.
  - `package/board-fdt.postinst` picks the tree by name: `-tvb-rockchip-*` the board's Rockchip
    tree, `-tvb-current` and `-tvb-edge` its mainline tree; `*-next2` still maps for old installs.
  - Proven by the release guard, then a box on today's release upgraded by apt on each family,
    booting the new kernel and its tree.
  - The release follows the names: `release/notes.sh`'s rows show each board's default kernel and
    the opt-in ones its trees boot (`tvb-edge`; on RK35xx boards also `tvb-current` and
    `tvb-rockchip-edge`), its footer names them for `apt install` in place of `<family>-next`;
    `release/plan.sh` reads the new `BOARD_KERNEL`; the release workflow's ccache keys are the four
    kernels'.
  - The `tvb-edge` merge, built, waiting on two boots (2026-12-25): the tree is
    `build/tmp/tvbian-packaging/edge`, `main` of that day with edge on top; its
    `docs/tvb-edge/worklog.md` is the hand-over. 1,817 patches apply, none fails, meson64's `0104`
    to `0129` and Cedrus's `0842` to `0845` and `0279` among them; no driver of the three kernels is
    missing from its config. Both boxes boot it; the H313 had no Ethernet, as Rockchip's PHY driver
    claimed its AC300 by their shared ID: fixed there, the rebuild not booted yet. It passed on the
    3518 on 2026-12-23's build. It lands once it boots on the M20 and the H313 by `kexec_once.py`
    with `box.py`'s suites passed, the release guard passes, and tvbian-kernel has read it. `Since`
    is that day. In the same pass: `image/unified.sh`, `release/notes.sh`, `regression.py`, the
    dtxpy conf, `board.md`, the READMEs, and the VA tests' engine.

- [ ] **`display.py` takes the display from a running session**: on the M2 Plus (7.3.9, 2026-12-17),
      in a session started by greetd's autologin, `systemctl stop greetd` left labwc running in the
      user's login session, so `display_free` ran its checks beside it: every writeback commit
      failed, 40 without a flip. Unmeasured on a box's own session.
- [ ] **DDC/CI on every board, from one mechanism**: each board's own patch carries its DDC bus, and
      the HK1's lacked it unnoticed; a `display.py` check reaching the monitor at 0x37, no
      `ddcutil`.
- [ ] **The trial guard on every box**: `kexec_once.py` relies on `tvb-base`'s trial guard (added
      2026-12-15) to reboot a trial kernel with no network, but the released `tvb-base` 9 lacks it.
      On 2026-12-16 the H313 and the HK1 each sat unreachable on a trial kernel until a power cycle.
- [ ] **`boot_once.py` recovers a kernel that stops before its initramfs**: the restored menu is
      written there, so such a kernel is retried at every power-up, and only hands bring the box
      back (the HK1, 2026-12-15). The once moves to U-Boot, which runs before any kernel: its boot
      count (`CONFIG_BOOTCOUNT_LIMIT`) in a writable environment, reset by the test kernel once up,
      `altbootcmd` booting the default past the limit, so a strip's power cycle recovers the box.
      Our U-Boot only; each board's first try with serial attached. The M20 needs no new U-Boot: the
      installed one runs a `boot.scr.uimg` on its FAT before `boot.scr`. That boots the test kernel
      only while a marker stands in a free raw sector, and clears it first. All 14 cases passed in
      U-Boot's sandbox, failed writes among them, and a rehearsal and a test kernel on the box,
      where only that sector changed (2026-12-25). Next: `boot_once.py` takes this way on the M20.
      The H616 and RK3528 boxes have no FAT and no such way yet.
- [ ] **The eMMC keeps its speed between weekly trims** (Low): Debian's `fstrim.timer` runs on
      Mondays, and after some gigabytes of writes the H313's eMMC wrote at 6.9 MB/s, 48.3 right
      after a trim (2026-12-25). An `apt upgrade` or a download meets that. Next: the same on the
      RK3528's and the M20's eMMC, then a daily timer or `discard` at mount, by `fio` before and
      after 4 GB.
- [ ] **A box's default kernel survives a kernel install**: the default the regression restores
      holds after `u-boot-update` runs, which today makes the newest kernel the default.
- [ ] **The players light the panel's play and pause icons**: `tvb-front-panel` with `play`, `pause`
      or `stop` sets them, and the `video` group may run it; no player runs it yet. Low.
- [ ] **The canonical keymap takes the TV keys stock names**: `INFO`, `SUBTITLE`, `ZOOM_IN`/`OUT`,
      `TV_INPUT`, `AUDIO`, `PAGE_UP`/`DOWN`, `STAR`, `POUND` and the like, each traced to a Kodi
      action as the keymap's keys are, then `remote-mapper` maps them on every board. Each board's
      `board.md` lists what is left. Low.
- [ ] **One remote's IR power suspends only its box**: every RK35xx tree takes 9–11 remotes' codes,
      most shared, so one press suspends every box in sight. A per-box setting, off by default.
- [ ] **Our patches upstream before new ones**: what we carry we rebuild, keep warm and bump.
      WebKit's (`docs/todo/desktop.md`) first, its builds the dearest; then Falkon's, FFmpeg's
      request decoders and the kernels' codec patches, each as its upstream takes them.
- [ ] **Damaged input never hangs the RK3528's crypto engine on the vendor kernels**: run `box.py`'s
      `crypto.damaged` there once `e4d588b` is released (6.1.172-11 predates it). It holds on the
      M20's `gxl` and the H313's `sun8i-ce`. On next2 7.3.9, whose `AF_ALG` binds no asynchronous
      driver, the `rk2` RSA holds it and all 27 `rk2` drivers pass the kernel's full self-tests
      (`CRYPTO_SELFTESTS_FULL`, fuzzed against the generic drivers; CCM's comparison has no generic
      to run), 2026-12-15. On the vendor 6.1.172-12 the run reaches nothing (HK1, 2026-12-24):
      `box.py`'s engine pattern misses the vendor's `-rk` drivers, and the vendor marks each hash
      and cipher internal, out of `AF_ALG`'s reach.
- [ ] **A film's audio, tested on every box**: AC-3, E-AC-3, TrueHD, DTS and DTS-HD MA decoded by
      our FFmpeg in real time with CPU to spare, Atmos and DTS:X as their base channels; and each
      passed through to HDMI bit-exact, framed by FFmpeg's `spdif` muxer, where the HDMI path offers
      IEC 61937, so a receiver renders Atmos and DTS:X. Only passthrough keeps them.
- [ ] **Pinned upstreams bumped by a process, not by hand**: each recipe and kernel pins what it
      builds from: a release (`ffmpeg9` 9.0.2, `librice` 0.4.3, `deqp`, `whitesur`), a tool or
      library inside a build (cbindgen 0.29.4, MPP 1.1.0, the deqp runner, the cursors commit), a
      kernel release or commit (`packages/kernel/`). Wanted: one command that lists each pin against
      its upstream's newest, and a bump that rebuilds the package, checks its patches still apply,
      runs its tests and the box checks it touches, before anything is committed; then run on a
      schedule, its findings as to-dos. The recipes that follow Debian (`wpewebkit` from sid) are in
      it too: they take the suite's newest source at build time, so the process notices the suite
      moving, rebuilds, drops what upstream now carries (`0002` at WebKit 2.56) and checks the rest
      still apply.
- [ ] **Kernel configs normalized across families**: every kernel builds one common set of generic
      options (filesystems, USB and Bluetooth devices, networking, input), each family adding only
      its SoC's; today they build from 4066 generic options (`rk35xx-next`) to 6524 (`meson64`), and
      their default CPU governors differ.
- [ ] **Orphaned packages retired from the repo**: `release/expire.py` keeps every package's newest
      version for good, so a package no release publishes any more (a package dropped, as
      `gst-plugins-bad`, or a package renamed) stays in the index forever and boxes keep it
      installed. Wanted: expiry notices a package no run's plan names and retires it
      `TVB_APT_KEEP_DAYS` after its last publication, the policy older versions follow; the
      kernel-release rule (kept while what it serves stays) unchanged.
- [ ] **U-Boot updatable on a running box, by an optional command**: an upgrade installs the board's
      new `/usr/lib/tvb/u-boot.bin` but writes no sector, so the disk keeps its image's U-Boot, and
      `tvb-install` copies the source disk's sectors on (issue #10: the H313's eMMC fix never
      reached a box that upgraded). Wanted: `tvb-bootloader <disk>`, writing the installed
      `u-boot.bin` with the family's layout, the one `image/build.sh` uses, run by hand and by
      `tvb-install` on its target; upgrades stay sector-free.

- [ ] **DDC/CI on the H616**: its boxes run DDC on the HDMI block's own pads, not PI0/PI1, so the
      `i2c-gpio` graft cannot reach them, and dw-hdmi's I2C master refuses DDC/CI; whether the sun8i
      HDMI PHY can drive those pads by bit-bang is the question.

- [ ] **Every board in one folder**: `docs/<board>/`, its `board.md`, worklog, `dtb.md` and photos,
      merged into `boards/<board>/` beside its `board.conf` and trees, an alias's too; every link,
      the site's and the release's readers followed.

- [ ] **Every board: schedutil as the CPU governor**, with the rest of the low-latency baseline
      (`PREEMPT`, `HZ` 300). Every family defaults to ondemand, which samples load on a timer, so a
      short burst (an app start, a page load) starts at the floor: 100 MHz on the M20. Then
      `CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y` in each family's fragment and in `family.md`'s
      baseline; `regression.py` on one box per family against its last run, soak temperatures
      included.

- [ ] **Every board: answer the TV's CEC queries.** The TV asks for the box's power status and gets
      `FEATURE_ABORT`: nothing on the box speaks CEC's follower side. The TV's remote reaches the
      box.

- [ ] **The BLE remote wakes every box from sleep.** Today only IR does; it matters most where there
      is no IR receiver.

- [ ] **A board names its radio's driver, not its kernel's every driver**: one `tvb-<chip>-modules`
      package per out-of-tree driver, Debian's naming, carrying its build for each kernel and
      depending on its `tvb-firmware-<chip>`; a board's `BOARD_DEPENDS` names it, and the kernel
      metapackage depends on the kernel alone.

- [ ] **To consider: remotes by name, every known one on every box.** Three handsets ship today: the
      H96 Max's, also the R69's (22 keys, NEC 0x04 on the H96 Max boxes, 0x05 on the R69: one look,
      two factory codes), the RK3528's (12 keys, `0x7f80` by its table, not yet read) and the
      Tanix's (31 keys, NEC 0x80, mainline's `rc-tanix-tx3mini` handset). `remotes/<name>.toml` the
      one source per handset: its codes, buttons, canonical keys, labels and photo. A scancode
      carries its address, so tables never collide and a box can answer them all: the Rockchip
      vendor trees get every remote's `ir_keyN`, generated by `build-dtb.sh`; a mainline tree names
      its bundled remote's kernel keymap (`linux,rc-map-name`, upstreamable, a test holding the C
      table to the TOML) and `ir-keytable` loads the others at boot. An unknown remote is learned by
      a `tvb-remote learn` that prompts each canonical key and writes its file (a DT overlay for the
      vendor driver, which reads tables only from the tree). Names: by handset (`h96max`, `tanix`,
      `h96max-rk3528`) or by code (`nec-04`…), one notation either way.

- [ ] **Every script reads as `AGENTS.md` asks**: settings named at the top, one step a line, Python
      where it parses.

- [ ] **A package's install keeps the boot menu's default**: installing a board package regenerates
      `extlinux.conf` and its default goes back to the first entry, next2's.

- [ ] **A `tools/validate/` test shows decoded AFBC and scaled frames on a plane**, unattended.

- [ ] **`video.py`'s rates repeat** (Low): `decode_rate()` takes the difference of a short and a
      longer run of a 3-picture clip, and one decoder build read 203 to 575 pictures a second for
      VP9 at 1080p in six tries (the M20, 6.18.71, 2026-12-25), so a report's 40 % loss means
      nothing. Over 600 pictures of one clip two builds agreed within 2 %. Next: a clip of some
      hundred pictures a size.

- [ ] **`video.py --skip` reaches each case of `beside`** (Low): the suite is one unit to it,
      `beside:all-1080`, so a pattern naming a codec skips nothing, and `rk35xx-next2`'s decoder
      hangs in its HEVC cases (2026-12-25).

- [ ] **Four tests of `tests/test_tools_validate_onbox.py` pass on a Mac** (Low): they read
      `/proc/uptime` and `/proc/sys/kernel/random/boot_id`, which macOS lacks; CI's Linux passes
      them.

- [ ] **Blu-ray 3D plays in 3D on a 3D TV.** Today only its 2D view.

- [ ] **Three uses on one image**: server (the minimal image as it ships), desk (`tvb-desktop`,
      `desktop.md`) and TV (`tvb-kodi`, `kodi.md`). Switching use is installing another session, the
      old one removed with no leftover service; each session's install is tested by the regression
      on one box per family.

- [ ] **FFmpeg, Kodi and Fuseamp install as `tvb-*` packages**, Fuseamp once it is ready for
      release.

- [ ] **Consider: the console fits each screen plugged after the first.** The kernel's console is
      one framebuffer, sized by the first screen and cloned to every output, so a larger screen
      plugged later shows it small. A userspace console (kmscon) redraws per screen on hot-plug.

- [ ] **Every board: which recovery button it has.** Most boxes expose a U-Boot recovery button, a
      key the bootloader reads and Linux sees, not the SoC's maskrom or FEL strap, which is rarely
      wired out. Each board's README row and `board.md` name it: "Recovery button (U-Boot)", or "→
      Maskrom" where holding it reaches the boot ROM, shown by the boot ROM's USB device.

- [ ] **Every board without an SD slot: our U-Boot boots a USB disk first when one is in**, as an SD
      card does on the boards that have one. A failed update is then undone by plugging in a stick,
      with no hidden button to find. Rockchip's part is in `docs/todo/rk35xx-uboot-usb.md`; on an
      Allwinner board it is the U-Boot conf's `BOOT_PREBOOT`, done on the Tanix.

- [ ] **Every board: a recovery button with no other use picks the fallback in our U-Boot.** Held at
      power-on: the previous kernel (u-boot-menu's second entry, the one Debian keeps). Held longer:
      U-Boot's boot menu on HDMI, for a USB keyboard. On a board without an SD slot a USB disk needs
      no button: it boots first whenever one is in. Never Android's recovery, which our images do
      not have. The Tanix TX1 V2.0's PH9 was built once this way.

- [ ] **Every board: built outputs made by the build, not committed.** The repo keeps the inputs
      (`factory_*`, `*.patch`) and builds the rest: factory tree → `.dts` → patch → `board.dts` →
      `board.dtb`, and the same for `uboot.dts`, `maskrom_loader.bin` and `fel_loader.bin`. Today
      those outputs are committed beside their inputs, and can drift from them.

- [ ] **Rename `rk35xx` to `rockchip64`**, beside `meson64` and `sunxi64`: one family for every
      Rockchip arm64 SoC, the RK35xx today and others later, where `rk35xx` names one series.
      Armbian's `rockchip64` is its mainline kernel and its `rk35xx` the vendor one; ours names the
      family whatever kernel it runs. The rename covers the kernel recipes, the release name
      (`-tvb-rk35xx`) and so every kernel package's name, `BOARD_KERNEL`, the modules' `Kernels`,
      the `rk35xx-` todo prefix. An empty `linux-image-tvb-rk35xx` and its `-next`, each depending
      on the new name, move boxes that installed the old by hand. `BOARD_FAMILY` stays:
      `base/board-check` reads it on the box, and a board package naming a family the box's
      `tvb-base` does not know yet is refused. Splitting it into an SoC key, as `meson-gxl` and
      `sunxi-h616` are, is a change of its own. A new kernel boots through U-Boot once on a box with
      serial before any other box takes it.

- [ ] **Docs: user guides apart from developer docs.** The guides a user follows (install, back up,
      restore, first login, the service modes) beside the bring-up, build and reference docs today,
      in one `docs/`. Split them, by folder or by name, so a user never lands in a worklog.

- [ ] **Docs: the cross-references out.** `AGENTS.md` now has docs stand alone; the reference docs
      still name others, the board docs up to five. Each goes: the fact stated where it is needed,
      or the reference dropped.

- [ ] **Docs: the family READMEs, one structure.** The same sections in the same order, each install
      route with its commands: only `README_ROCKCHIP.md` spells out the OTG install today;
      `README_AMLOGIC.md` and `README_ALLWINNER.md` defer or leave steps out.

- [ ] **`patches/linux/tvbian/allwinner/`: folders by subsystem.** 178 patches, 151 of them in one
      list, ours squeezed into the gaps of LibreELEC's numbering, `0099` against its `0100`. Split
      by the files a patch touches into `soc/`, `mmc/`, `sound/`, `drm/`, `media/`, `dts/`, numbered
      per folder, applied in that order, a patch spanning two in the later. Origin goes in each
      folder's README. A move-only commit: the patched tree byte-identical before and after.

- [ ] **Every board's Test report has a row for every check, by name**, so a line never run shows.

- [ ] **An AI review on every pull request, against `AGENTS.md`.** A fork PR runs without our
      secrets, so a GitHub App fits: CodeRabbit's open-source plan, free for a public repo and
      rate-limited per developer, pointed at `AGENTS.md`. Gemini Code Assist's free GitHub app is
      reported shut down in July 2026. To think about: the Claude Code action, automatic on the
      maintainer's own PRs and on anyone else's only when the maintainer invokes it by comment,
      since a comment from a maintainer runs with the repo's token and a fork PR does not. ❓
      CodeRabbit's current limits, and the file it reads guidelines from.

- [ ] **The repo restructure.** Folders named for what they hold, every patch in `patches/`, docs
      current or in `research/`: `docs/todo/repo-layout.md`.

- [ ] **`tvb-install`, a first real install.** `boards/common/tvb-install` has reached its prompt on
      the 3518, never past it: the 3518 from its SD to the eMMC, keeping `DVKR`/`SSKR`; the M20
      image from a stick to the eMMC, then back from the eMMC to a stick. Together they test phases
      4 and 5.
- [ ] **Low priority: `tvb-firstlogin`, the first-login wizard.** Until then, `docs/first-login.md`
      gives the commands. Runs once, from `/etc/profile.d/`, at root's first interactive login; Esc
      skips a step; `/var/lib/tvb/firstlogin.done` marks it finished, so an interrupted run starts
      again:
  - a user: `adduser`, added to `sudo`;
  - the timezone: `timedatectl list-timezones` through `fzf`;
  - the locale: `SUPPORTED`'s UTF-8 lines through `fzf`, then `locale-gen`;
  - Wi-Fi, where a Wi-Fi device exists: `nmcli device wifi list` through `fzf`, then
    `nmcli --ask device wifi connect`.
- [ ] **A USB keyboard's keymap on `tty1`:** `console-setup` in the image and a README line, or US
      only.
- [ ] **BTF:** dropped with debug info by `CONFIG_DEBUG_INFO_NONE`, or kept for BPF tools at the
      cost of runner disk.
- [ ] **Gate a kernel that moved** on the validation script passing on one box of its family, or
      keep publishing it automatically.
- [ ] **Sealed TVBian:** image-based A/B updates, an option for any flavour, plain or Kodi. Levels:
      a read-only root, a volatile root, then A/B with `systemd-sysupdate`, two roots plus a data
      partition and a fallback at boot.

- [ ] **A test's desktop never locks under it**: `swayidle` locks a session after 15 idle minutes,
      and `browser.py` then reports "the desktop is locked" for every run until a person unlocks it.
      A test holds an idle inhibitor while it runs, or a test session runs without the lock.
- [ ] **`tools/validate/`: JSON out.** `box.py`'s sub-suites and `regression.py`, the one runner,
      are done; left: each line tied to its `docs/bring-up/` check ID, JSON out with `report` and
      `matrix` for a board's `board.md`, as `video.py` has.
- [ ] **The test tools from the apt repo**: `regression.py` and `gpu.py` take `deqp` from the box's
      apt alone, and our `ffmpeg` too unless a local build is asked for; today both ship them from
      `build/out/debs/`, and with no `deqp` there the regression's step fails as a GPU fault
      (`exit 127`).
- [ ] **What every box gets, in `tvb-base`**: `tvb-install`, `led-sleep`, `led-shutdown`, and
      `powerkey.conf` if it is generic, out of `boards/common/`, with `Replaces` and `Breaks`
      against each board package that ships them now.
- [ ] **Ethernet first, in `tvb-base`**: with a cable in, everything to and from the box goes over
      Ethernet, Wi-Fi idle, as on an Apple TV and most TV boxes; the cable out, Wi-Fi takes over in
      seconds. Known so far: the appendix.
- [ ] **A composite grabber**: a USB composite capture stick on a host, so composite's picture is
      checked unattended, not only its writeback and encoder registers. The writeback is taken
      before the TV encoder, so a blank TV passes it, as the H313's was once on a test kernel.

- [ ] **Unattended board enrollment: the goal.** A new box brought up with as few human actions as
      possible: the factory evidence harvested before the wipe, an image matched, bring-up driven
      over serial, and each subsystem proven by an automated check: display, video, audio, Wi-Fi,
      Bluetooth and its remote, input, power, storage.

- [ ] **A program starts at once while the eMMC writes**: a write in progress delays every cold read
      behind it, a program's first start the most. See the appendix.

- [ ] **Every test's limit a few times its work**: a round per-operation ceiling far above the work
      (`video.py`'s 60 s a decode case, `stream.py`'s 30 s first packet and 20 s refusal,
      `browser.py`'s 90 s load, `youtube.py`'s 60 and 90 s) scaled from a clean run or measured.
- [ ] **Other distributions' kernels as packages**: Ophub's, Armbian's, LibreELEC's and CoreELEC's
      kernels offered beside ours, their binaries as they ship them, not rebuilt (the owner's ask of
      2026-12-23): a distribution that supports boards generically gives people a choice, and a box
      ours doesn't yet serve may boot on theirs (`generic-image.md`). A new package kind, so its
      design waits for the owner's review. To settle in it: where each publishes binaries (Armbian's
      apt `linux-image-*` debs, Ophub's release tarballs, LibreELEC's and CoreELEC's kernels inside
      their system images, which ship no debs); which tree boots each (theirs, or our board's); and
      what of ours no such kernel carries, as our out-of-tree Wi-Fi modules are built per kernel.
      Each tested on every board through the regression, its gaps against ours written in the
      board's `board.md`.
- [ ] **A box's files survive its power cuts** (Low): on the 3518D `/etc/logrotate.conf` was all
      zeros and `/etc/locale.gen` began with them (seen 2026-12-24; 978 mounts, many of them after a
      hard cut), so `logrotate.service` failed; the first restored from its package. When it
      happened is not known. Next: `dpkg --verify` and a search for zeroed files on every box, then
      cuts in mid-write on a test box.
- [ ] **Panfrost carries Arm's errata for our Malis** (Low): Arm's kbase lists 12 hardware issues
      for a G31 r0p0 (`mali_base_hwconfig_issues.h`, `armbian/linux-rockchip` `rk-6.1-rkr7.2`),
      where `panfrost_issues.h` lists one; each checked for what kbase does about it, and the ones
      panfrost lacks written as a sendable series, each tied to the GPU ids kbase names. The same
      for each Mali a box of ours has. `TTRX_921`, an L2 clean before a shader power-off, is on the
      H313's GPU-timeout item.
- [ ] **A kernel builds only drivers a box of its family can use** (Low): `meson64` builds VMware's
      `vmwgfx` (`CONFIG_DRM_VMWGFX=m`) and `rk35xx-next2` Nvidia's `nouveau`, from the arm64
      defconfig. Each family's config is swept for drivers no SoC of the family can reach, and those
      are dropped in its fragment; a `meson64` build took over two hours on 2026-12-24 under a
      shared host's load.

## Bigger todos

| File                            | Open question                               |
| ------------------------------- | ------------------------------------------- |
| `docs/todo/video.md`            | hardware video: what is left, every SoC     |
| `docs/todo/va-driver.md`        | `tvb-va-driver`: video in Debian's programs |
| `docs/todo/desktop.md`          | the desk: `tvb-desktop` and its apps        |
| `docs/todo/media-stick.md`      | the universal media stick                   |
| `docs/todo/kodi.md`             | Kodi 22 on our FFmpeg, built on trixie      |
| `docs/todo/build-system.md`     | one build system for every package          |
| `docs/todo/generic-image.md`    | one SD image for a box never seen           |
| `docs/todo/rk35xx.md`           | Rockchip boards, every one                  |
| `docs/todo/rk35xx-mainline.md`  | Rockchip on mainline: what is left          |
| `docs/todo/rk35xx-boot-log.md`  | boot log cleanup                            |
| `docs/todo/rk35xx-uboot-usb.md` | USB in our U-Boot                           |
| `docs/todo/allwinner.md`        | Allwinner boards, every one                 |
| `docs/todo/amlogic.md`          | Amlogic boards, every one                   |
| `docs/todo/tanix-tx1-v2.md`     | the Tanix TX1 V2.0: what is left            |
| `docs/todo/h96max-h313.md`      | the H96 Max H313: what is left              |
| `docs/todo/x98h.md`             | the X98H: what is left                      |
| `docs/todo/h96max-m20.md`       | the H96 Max M20: what is left               |
| `docs/todo/h96max-m2-plus.md`   | the H96 Max M2 Plus: what is left           |
| `docs/todo/h96max-rk3528.md`    | the H96 Max RK3528: what is left            |
| `docs/todo/hk1-rbox-k8s.md`     | HK1 RBOX K8S                                |
| `docs/todo/swt6621s.md`         | the SWT6621S Wi-Fi/BT: what is left         |
| `docs/todo/aic8800.md`          | the AIC8800 Wi-Fi/BT: what is left          |
| `docs/todo/website.md`          | tvbian.com: what the page still lacks       |
| `docs/todo/repo-layout.md`      | folders, patches, tools and docs, regrouped |

## Appendix: Ethernet first

- NetworkManager's defaults already rank a wired route above Wi-Fi's (metric 100 against 600), the
  default route and the local subnet's both.
- Avahi publishes every interface's address, so a client resolving `<box>.local` may still reach the
  box over Wi-Fi.
- Apple TV and most Android TV boxes turn Wi-Fi off while Ethernet is up.
- Not yet seen on a box with both connected: the 3518D, the M2 Plus and R69-1 run on Wi-Fi alone.

## Appendix: the eMMC's scheduler under a write

- The M20, 7.3.7: a VP9 4K decode's first run after a boot takes 6.1 s, 22.1 s beside a 600 MB write
  under `mq-deadline` (the default), 20.4 s under `kyber`, 9.3 s under `bfq`.
- The HK1, 6.12, a cold 64 MB read beside the same write: `mq-deadline` 1.8 and 1.9 s, `bfq` 22.5 s
  once and 0.4 s next. Vendor 6.1 builds no `bfq`. No switch yet: `bfq` helps the slow eMMC and is
  erratic on the fast one.

## Appendix: the next release

State of 2026-12-25, 15:00 EST. Kept beside it and not in git: `build/tmp/desktop/bundle-debs/`, the
packages the boxes ran, with `BUILD.txt` for each one's commit, sum and build folder, the kernels'
too; `build/tmp/desktop/regress/`, the clean clones the regression runs from. All of it can be built
again from `main`.

### Proven, by box

| Check                                      | 3518D                            | M2 Plus                                    | H313      | M20              |
| ------------------------------------------ | -------------------------------- | ------------------------------------------ | --------- | ---------------- |
| Regression, `default`                      | ✅                               | ✅                                         | ✅        | ✅ on `87ddc988` |
| Regression, `extended`                     | ✅                               | not planned                                | open      | open             |
| `-next` kernel, `short`                    | ✅ 6.12.69; 7.3.11 of `30833971` | ✅ 7.3.11 of `3cc2aa02`, display and video | ✅ 7.3.11 | open             |
| `desktop.py`, pass and fail                | 81, 1                            | 82, 0                                      | 74, 4     | 48, 3            |
| `browser.py`, pass and fail                | 85, 27                           | 107, 5                                     | 26, 84    | 42, 38           |
| VA suite, driver `c74c77da`, pass and fail | 124, 1                           | 124, 1                                     | open      | open             |
| Boot by U-Boot                             | ✅                               | ✅                                         | ✅        | ✅ by the marker |

- The failures of `browser.py` and `desktop.py` were read one by one: the tests' own faults, or
  filed. 64 of the H313's were there before, 20 are 10-bit cases run for the first time. The 3518D's
  one in `desktop.py` is `swayidle`, stopped by the test's own set-up. In the VA suite the one
  failure on each is damaged MPEG-2, filed.
- `desktop.py` with the driver of `c74c77da` ran on the 3518D alone.
- `sunxi64` carries a repair of Cedrus for streams that share the engine. `desktop.py`, `browser.py`
  and the half hour of plays ran on the build before it.
- `meson64` is without `meson-codecs/0108`, which took VP9 1080p60 in Chromium from 58 to 55 of 60.
  `0127` and `0129` repair VP9's drain ending twice and an oops where a stream stops in its drain.
- Not run: the packages of the six boards not here. Sunshine 2026.1225 passed its stream test on the
  H313.
- Seen by nobody on a real screen: 4K60 video, 10-bit colours, a TV switching to HDR, the desktop's
  new planes, the greeter after a cold boot. Heard by nobody: HDMI sound. Pressed: no remote.

### The push day

1. The blockers closed, the owner's own test of the bundle passed, and the open decisions.
2. Lift the lines: delete `Held:` in the recipes of `chromium-gles2`, `labwc`, `libliftoff`,
   `wlroots`, `tvb-desktop`, `whitesur`, `mesa`, `tvb-va-driver` and, if it goes, `sunshine`. Ready
   as `build/tmp/desktop/regress/lift-held.patch`, its message in `lift-held.msg`; it applied on
   2026-12-25. Held stay `libva`, `falkon`, `qtwpewebkit`, `wpewebkit`, `librice`, `gstreamer`,
   `ffmpeg9` and `u-boot-one`.
3. Pinned kernels, if wanted: in `meson64` and `sunxi64` `Follow: longterm` becomes
   `Matching-Pattern: refs/tags/v(6\.18\.71)`, in the three 7.3 recipes `Follow: stable` becomes
   `Matching-Pattern: refs/tags/v(7\.3\.11)`. Tried: the same commits as tested. Taken back after
   the release.
4. The desk's guide, `docs/desktop.md`, linked from the family READMEs (`README_ROCKCHIP.md`,
   `README_ALLWINNER.md`, `README_AMLOGIC.md`), in the commit that lifts the lines: its
   `apt install tvb-desktop` works only once the packages are published.
5. In a clean clone, as `plan` empties `build/out/debs`: `./build.sh plan`, each version read
   against the table above, then `./build.sh packages`, which ends with the guard. On `a199c166`
   with the lines lifted it built 13 recipes in 18.5 min on 8 CPUs and passed; the rebuilt code was
   the tested code, instruction by instruction. `meson64`, `rk35xx-next2`, `tvb-va-driver` and
   `chromium-gles2` have moved since: run it again.
6. Look at `git status` and `git log origin/main..`: other sessions' work goes along.
7. Push on the owner's word. A release begun by hand (`workflow_dispatch`) right after resolves the
   sources of that minute; Monday's run brings what has moved since.
8. After it: a box of each family upgraded from the published repo (the boxes' local builds sort
   below it), the pins taken back, this item and its appendix deleted.

GitHub's runner has 4 CPUs and an empty compiler cache; the job's limit is 6 h, its time not known.

### Sources that move by themselves

A patch that no longer applies fails its job, and then nothing is published. Where all apply, it
ships unrun.

| Source                        | For                         | Tested                | Moves              | Can be held                        |
| ----------------------------- | --------------------------- | --------------------- | ------------------ | ---------------------------------- |
| kernel.org's longterm         | `meson64`, `sunxi64`        | 6.18.71               | every 5 to 6 days  | by its tag, above                  |
| kernel.org's stable           | the three 7.3 kernels       | 7.3.11                | every 6 days       | by its tag, above                  |
| Rockchip's `develop-6.1`      | `rk35xx`                    | 6.1.172 at `77168c8d` | last on 2026-07-29 | `Commit:`, not tried               |
| Rockchip's newest `develop-*` | `rk35xx-next`               | 6.12.69 at `470f9dcc` | last on 2026-06-29 | `Commit:`, not tried               |
| Sunshine's newest tag         | `sunshine`                  | 2026.1225             | up to daily        | by its tag, which upstream deletes |
| Debian's security updates     | `ffmpeg`                    | 7.1.6-0+deb13u1       | last on 2026-12-05 | no                                 |
| Debian's point releases       | the other shadows           | trixie 13.8           | every two months   | no                                 |
| Debian's Chromium, on the box | patched by `chromium-gles2` | 156.0.8078.159        | every 7 to 10 days | no; unpatched it plays in software |

### For the release notes

- mpv's volume display over a full-screen film on a 4K screen comes sooner than in the last release,
  which runs Debian's labwc: 226 ms against 665 on the H313, 65 against 208 on the M2 Plus, median.
- Known fault: seldom, mpv's volume display or a new window over a full-screen film lies behind it
  for up to half a second, 0.9 s once under full load.
- Known fault of the optional `linux-image-tvb-rk35xx-next2` alone, older than this release: a
  second video beginning or ending beside an HEVC one can hang the decoder until a restart.

### The boxes on 2026-12-25

Each carries the bundle's packages, `0+local` builds, and its own `tvb-<board>`; `tvb-va-driver` is
`c74c77da`'s on the 3518D and the M2 Plus, still `350eda45`'s on the H313 and the M20. All older
than `3756b622`, the 4K jumps' repair: built again, step 2 above. The H313's `extended` was stopped
after a quarter, nothing new in it: it runs once, at the end.

The owner isn't testing yet (2026-12-25, 21:10 EST), so no box is set aside. For that test the M2
Plus and the 3518D get the packages of step 2; `greetd` is enabled there and test clips lie in
`~/Videos`. On the M2 Plus `art` has old copies of our settings, `labwc/environment` and
`waybar/config` in `~/.config`, which override the package's. What to try:
`build/tmp/desktop/owner-test.md`. Outlet port 1, shared by the 3518D and the M20: the one not
cycled is shut down first.

| Box     | Runs    | Menu default     | Bundle's kernel                  | Its `-next` kernels                                            |
| ------- | ------- | ---------------- | -------------------------------- | -------------------------------------------------------------- |
| 3518D   | 6.1.172 | the bundle's     | installed, the default           | 6.12.69 and 7.3.11, local builds; this 7.3.11 is of `30833971` |
| M2 Plus | 6.1.172 | the bundle's     | installed, the default           | 7.3.11 of `5423c4f9`, local; 6.12.69 and 7.3.10 released       |
| H313    | 6.18.70 | released 6.18.70 | 6.18.71, installed               | 7.3.11, local                                                  |
| M20     | 6.18.70 | released 6.18.70 | 6.18.71 of `87ddc988`, installed | 7.3.11 with `0129`, local                                      |

- The bundle's kernel on the H313 and the M20: `tools/validate/kexec_once.py 6.18.71-tvb-sunxi64`,
  or `-tvb-meson64`, on the box.
- The 3518D and the M20 share a switched outlet: before one is power cycled, the other is shut down.
- The regression runs from a clean clone whose `build/out/debs` holds the bundle's packages alone:
  `python3 tools/validate/regression.py run --profile extended --kernels own h96max-h313=root@h96max-h313`
  on the Mac.
