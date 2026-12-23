# One build system for every package

One tool, `tvb-build` (`src/tvb-build`), in Python, builds every package from one recipe format, for
a tiny distro on one GitHub account's free runners. It aims to be:

- **Useful**: a box gets working hardware, not a showcase.
- **Not breaking others**: close to Debian; we shadow only what we must, and pin only what we
  shadow.
- **Reliable**: a box upgrades from any earlier release, whether Debian is ahead of us or behind.
- **Scalable to the box zoo**: a new board is data, a new package a recipe; neither rebuilds the
  rest.

- [ ] Every package a Debian source package under `packages/{group}/{name}/`.
- [ ] Our code in `src/{name}`, each buildable alone; patches stay in `patches/<upstream>/`.
- [ ] A package rebuilds when its own inputs change, not when only Debian or the build image moved.
- [ ] A shadow wins over Debian's same version while published; Debian's next upload once we stop.
- [ ] A failing package is carried; everything else still builds.
- [ ] Every release rehearses the upgrade from the last one.
- [ ] Nothing builds on a box; a doc installs a package instead. Built on boxes today: MPP's
      `mpi_dec_test` and `mpi_enc_test`, and `gstreamer-rockchip` (`docs/mpp.md`).
- [ ] No shell but `debian/rules` and maintainer scripts.
- [ ] A rebuild that changes nothing a box gets is not published: same installed files, same control
      fields but `Version`. Today an edit to a build script that leaves the packages alone, a
      `BUILD_FORMAT` bump that changes nothing, or a group's move to a recipe, publishes a new
      version of the same packages.
- [ ] A recipe builds the commit or `.dsc` its plan resolved, as a kernel builds its plan's ref.
- [ ] A vendor kernel's branch tip is taken once soaked 7 days, as `docs/sources.md` says: the plan
      takes the tip.
- [ ] A recipe too long for the packages job builds in a job of its own, as a kernel does, with the
      recipes it builds with: WebKit first, librice and GStreamer with it. Its debs go to the
      release job. WebKit takes about 30 minutes and 24 GB of memory cold on the host; GitHub's
      arm64 runner has 4 cores and 16 GB.
- [ ] A shadow whose patches Debian's version carries, every one applying in reverse, fails the
      plan: "retired: Debian's <version> carries its patches; delete the recipe"
- [ ] **`./build.sh boards` rebuilds the loaders byte-identical.** On 2026-12-19, on `c88a2be7` with
      no loader input changed, it rewrote four: the M2 Plus's and HK1's `maskrom_loader.bin` (from
      byte 17) and the H313's and TX1's `fel_loader.bin` (from byte 13), the 3518s' not. Both are
      header bytes, so likely the stamps: the idbloader's `git log --follow --diff-filter=AM` time,
      the U-Boot tag's. The guard's full run on `6786676d` rewrote none. Next probe: the stamp each
      run used against the committed loader's.

## Appendix: the design

### Layout

```
src/{name}/                  our code
patches/<upstream>/          patches to upstream code, README with upstream status
packages/settings            the tool's settings, each overridden by TVB_BUILD_<FIELD>
packages/{group}/{name}/
  recipe                     the source, and what debian/ has no field for
  series                     patches applied, paths under patches/; @debug a kernel's test hook
  debian/                    control, rules, <pkg>.install, .postinst, .service, …
  files/                     installed, not built
  config/                    a kernel's defconfig and fragment
```

- A program is ours (`src/`, changed by commit) or upstream's (patched), never both.
- One patch serves every recipe on its upstream.
- Groups are for people; the tool ignores them: `kernel` (the kernels), `modules` (out-of-tree
  drivers and every firmware), `boot`, `board`, `media` (userspace: players, FFmpeg, the libraries
  and codecs under them), `display`, `desktop`, `base`, `tools` (host tools: flashing and recovery),
  `misc`.

### `src/{name}`

Builds and tests from a sparse checkout of its prefix alone: its own Make, Meson or CMake, deps by
`pkg-config`, no packaging.

| Today            | Moves to         | Loses                                |
| ---------------- | ---------------- | ------------------------------------ |
| `tools/dtxpy`    | `src/dtxpy`      |                                      |
| `tools/validate` | `src/board-test` | its host half, to `tools/regression` |

`tvb-board-test` comes last, after a refactor splits the suite: what runs on the box reads only the
kernel's interfaces and the skips it is handed; the host half keeps the boards, the history and the
report. Installed, it is the suite `regression.py` runs and a user's bug report.

MPP: one `rkmpp` recipe, `own` (Debian has none), builds it static into `librockchip-mpp-dev`,
build-only, with both `patches/mpp/`; `ffmpeg`, `ffmpeg9` and `tvb-va-driver` link it in.

### The recipe

deb822 with `debian/watch` v5 fields for the source. A further source is a paragraph named by
`Component`.

```
Source: https://github.com/u-boot/u-boot.git
Mode: git
Matching-Pattern: refs/tags/v(2026\.10)
Kind: own

Component: tf-a
Source: https://github.com/ARM-software/arm-trusted-firmware.git
Mode: git
Matching-Pattern: refs/tags/v(2\.14)
```

From `watch`: `Source`, `Mode` (`git`, `http`), `Matching-Pattern`, `Component`, `Git-Mode`.

| Ours            | Holds                                           |
| --------------- | ----------------------------------------------- |
| `Mode`          | also `debian`, `path` and `files`               |
| `Commit`        | a pinned commit, instead of a pattern           |
| `Sha256`        | a tarball's                                     |
| `Suite`         | a `debian` source's suite                       |
| `Build-Depends` | a shadow's, added to Debian's                   |
| `Subdirs`       | paths of a git source, fetched blob-less        |
| `Kind`          | `own`, `backport`, `shadow`, `kernel`, `module` |
| `Kernels`       | kernels a module builds for, by name or pattern |
| `Extends`       | a recipe this one inherits, as `-next` kernels  |
| `Follow`        | a kernel's kernel.org release kind              |
| `Make-Args`     | a module's make arguments                       |
| `Inputs`        | a kernel's repo files its build reads, by glob  |
| `Held`          | why it stays out of releases                    |
| `Ccache`        | `off` or its own's size; `ci`, `local` each     |
| `Epoch`         | an `own` package's, above an earlier scheme     |

The pattern's group is the version, the newest match wins: one version pins, a wildcard floats.

| Today                | `Matching-Pattern`                        |
| -------------------- | ----------------------------------------- |
| `TAG=v2026.10`       | `refs/tags/v(2026\.10)`                   |
| `BRANCH=develop-6.1` | `heads/develop-6.1`                       |
| `BRANCH=develop-*`   | `heads/develop-(\d+\.\d+)`                |
| `FOLLOW=stable`      | `refs/tags/v(\d+\.\d+\.\d+)`              |
| `FOLLOW=longterm`    | `refs/tags/v(6\.18\.\d+)`, bumped by hand |
| `COMMIT=<sha>`       | `Commit: <sha>`                           |
| a tarball            | `ffmpeg-(9\.0\.2)\.tar\.xz`, `Sha256`     |

A pattern over branches is ours; `watch` takes one branch. `stable` takes a kernel at its first
point release. A `Commit` without a version in its source is `0~git<date>.<short>`.

### The package

- `debian/rules` is `dh $@`. A kernel has no `debian/`: its tree's `bindeb-pkg` packages it, and
  tvb-build adds each module naming it and the metapackage, all at the kernel's version, so a module
  never steps down below a published `<kernel>-N`.
- `debian/<pkg>.install` places `files/`; renames by `dh-exec`, modes from git.
- `debian/changelog` is generated, never committed; `noautodbgsym` for every build: no `-dbgsym`
  packages in our repo.
- A shadow has no `debian/`; Debian's source brings it.
- `Build-Depends` is the dependency graph between recipes.
- `series` lines take `component:` and `dir:` prefixes; the tool copies the patches into
  `debian/patches/`. `tvb-build patch <recipe>` gives the patched tree.

### Versions and shadows

| Kind       | Built from                   | Version           | Retires            |
| ---------- | ---------------------------- | ----------------- | ------------------ |
| `own`      | upstream                     | upstream's `-N`   | recipe deleted     |
| `backport` | another suite's, no patches  | that, `~tvbN`     | when Debian has it |
| `shadow`   | Debian's newest, our patches | Debian's, `+tvbN` | recipe deleted     |

- A shadow sorts above Debian's build of the same version: apt only upgrades, so a box with Debian's
  copy installed takes ours, and none ever steps down. No pin: ours stay at 990.
- Debian's next upload outranks a shadow until the next release rebuilds on it.
- A retired shadow leaves the repo; boxes keep it until Debian's next upload.
- A shadow takes another suite's source by `Suite`; once that suite's version carries all its
  patches, it becomes a backport. The switch comes with Debian's new version, so it never steps
  down.
- A backport's `~` lets Debian's build of the same version replace it, on the next stable; no pin.

### The weekly release

| Debian                       | Breaks                      | Guard                     |
| ---------------------------- | --------------------------- | ------------------------- |
| uploads a newer one we patch | ours replaced, unpatched    | the next release rebuilds |
| moves past our patches       | the release, for everyone   | carry                     |
| updates mid-run              | builds see two Debians      | one snapshot              |
| numbers a version below ours | every box downgrades        | no step down              |
| drops a package we need      | `full-upgrade` removes ours | rehearsal                 |
| releases a new stable        | boxes drift                 | a codename, not `stable`  |
| moves sid under a backport   | an unasked major            | backports pinned          |

- **Carry**: a package that fails publishes its last debs again; the notes list it, and a GitHub
  issue stays open until it builds. Never published, it stays out.
- **Build everything that can**: a failure blocks only what builds on it. Every deb and ccache entry
  built is kept, the run failed or not, so a retry rebuilds only what failed; on CI the cache save
  is a step that always runs.
- **One snapshot**: every Debian input at `snapshot.debian.org/archive/debian/<plan start>/`.
- **No step down**: a version below the published one is refused and carried.
- **Rehearsal**, before signing: last release's packages in a `debian:<codename>` container, then
  `apt-get -s upgrade` and `full-upgrade` to this one. Anything removed or ours held stops the run.

A failure in the guard, the rehearsal or signing publishes nothing.

### Inputs and caches

A package rebuilds only when its key changes. The key hashes:

- the recipe folder, comments and field order ignored, `Held` and `Ccache` left out;
- each patch its series names;
- the source by content: a commit, a tarball's or a `.dsc`'s SHA-256;
- the builder's build format, a number bumped by hand when its debs would change;
- a folder source's inputs, all its build gets: every file but those `Ignore-Inputs` names;
- the key of each recipe of ours it links statically, as `Static-Build-Depends` names them;
- the architecture, and the settings `Suite`, `Debug` and `Maintainer`.

Not in it, for now: the snapshot, the build image, Debian's `-dev` packages; `dpkg-shlibdeps`
already states the library versions a deb needs. A key matching a published deb reuses it.

The build sees only its inputs, offline after the fetch; `tvb-build verify` builds twice to find an
undeclared one.

ccache, for what does rebuild:

- One fixed path a recipe, `<stage>/<name>/src`, and `CCACHE_BASEDIR=<stage>`: a version bump keeps
  every path.
- Sloppiness `include_file_mtime,include_file_ctime,time_macros`: trees are unpacked fresh; and
  `pch_defines`, so files built with precompiled headers are cached.
- `/usr/lib/ccache` first in `PATH`, `CC=gcc`, `CXX=g++`.
- WebKit's `Ccache: 12G, ci off`: its own, so it does not evict the kernels. None on GitHub: CI
  rebuilds it only when its source or patches change, and a rebuild of the same source with the
  cache warm hit 44% and saved 3 of 32 minutes, its cache 1.9 GB.
- Hits per build from its own `stats_log`.
- Sizes by profile: `local` large, `remote` within CI's quota.

### Commands

- `tvb-build plan`: each package new, reused or carried, and the input that moved.
- `tvb-build why <recipe>`: what made it rebuild.
- `tvb-build check`: pins against upstream's newest, patches against upstream, backports against
  Debian.
- `tvb-build patch`, `tvb-build verify`.
- Every build's files diffed against the last.

### Outside `tvb-build`

- Host tools: `./build.sh tool`.
- Board trees and loaders: `./build.sh boards`, committed.

### Steps

Each checked by a payload diff against today's build; its scripts go with it.

0. ✅ `src/tvb-build` builds `packages/` in the release beside the scripts: `plan`, `build`, `debs`;
   `Mode: path`, `Kind: own`, no series. `packages/media/rkhdrvivid` its first package.
   `packages/desktop/qtwpewebkit` next, held: a CMake version, and `Build-Depends` from our built
   debs before Debian's. `packages/desktop/librice`, held: `Mode: git`, its commit in the key.

1. ✅ Files: firmware, `base`, keyring, session.
2. Boards: `tvb-<board>`, its U-Boot inside it as board data, never a package of its own. A U-Boot
   recipe per SoC, outside `packages/` as it makes no package, holds its source, `series` and config
   and makes nothing alone; each board builds it with its own tree and, on Allwinner, its factory
   `boot0`'s DRAM settings, as a kernel builds its modules. A SoC's change rebuilds its boards, a
   board's its own.
3. ✅ Debian's sources, `libliftoff` first: `Mode: debian`, `Kind: shadow`, a series; held. Then
   `wlroots` and `labwc`: recipes in their `Build-Depends` order. Then `gstreamer`, and `mesa`: its
   `debian/control.in` stamped too. Then `wpewebkit`: sid's source (`Suite`), our librice added to
   its `Build-Depends`, a cache of its own and none in CI (`Ccache`), its rules changed by a patch.
   Then `falkon`, on qtwpewebkit: its `debian/` changed by a patch too. `device-tree-compiler`:
   sid's 1.8.1, the series the host's `dtc` carries, its `debian/control` at compat 13 by a patch.
4. ✅ Our extras and `src/`: `src/va-driver`, `src/amlcmd` ✅; `ffmpeg9` first, FFmpeg's release
   (`Mode: http`) on `rkmpp`, its `Epoch` above the extra's `+tvb` versions; held once `ffmpeg`,
   Debian's shadowed with the same patches, carries them. Then `deqp`, on VK-GL-CTS's tag, and
   `whitesur`, the last extra; `extras/` and its steps removed.

5. ✅ Modules, then kernels: each module's recipe in `packages/modules/`, beside its chip's
   firmware; each kernel's in `packages/kernel/`, built by `tvb-build`'s kernel builder.
6. Release: snapshot, carry, no step down, rehearsal, publish.
