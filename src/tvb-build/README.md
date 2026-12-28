# tvb-build

Builds `packages/<group>/<name>/` into debs. Each is a Debian source package; its `recipe` names the
source.

Run from a repo's root, as root on Debian with `dpkg-dev`, `debhelper`, `git` and `gcc`:

```sh
python3 -m tvb_build plan
python3 -m tvb_build build [<packages/group/name> [<version> [<commit>]]]
python3 -m tvb_build test [<packages/group/name>…]
python3 -m tvb_build debs <packages/group/name> <version>
```

- `plan [<dir>...]`: a line a recipe, or one for each named and each of ours it builds with,
  `package <dir> <version> new|published`, or `held: <why>`, in build order: each recipe after those
  making a package its `Build-Depends` names; a kernel's
  `kernel <dir> <version> new|published <commit>`, the commit its build takes. A published recipe's
  debs are fetched into `debs`.
- `build`: every recipe in build order, or the one named. It installs `Build-Depends`, the debs in
  `debs` over Debian's even where Debian's are installed, then runs `dpkg-buildpackage -b`, debs
  into `debs`. Without a version: the `revision` setting's. A commit pins a git source's, as its
  plan resolved, though its ref moved on since. Our own code, a `path` source, builds with Debian's
  `nocheck` option and profile: its tests are not its inputs.
- `test`: our own code's whole folder, tests included, built with its tests run, for the recipes
  named or every one a release ships; its debs are kept nowhere. Another recipe named is skipped:
  its tests ran in its package build.
- `debs`: the files `build` makes.

A recipe is published when a deb in the index carries its input hash as `X-Tvb-Inputs`. The hash
covers the recipe's folder and its fields but `Held` and `Ccache`, their layout ignored, its source
(a folder's inputs, a commit, or a `.dsc`), its patches, the hashes of our recipes its
`Static-Build-Depends` names, this tool's build format, the architecture, and the settings `Suite`,
`Debug` and `Maintainer`. The build format is a number in `plan.py`, never the tool's code: it is
bumped by hand for a change that changes what a deb holds, and only that rebuilds every package. A
folder's inputs are all its build gets: a file it needs and nobody named fails the build, and one
nobody named never moves the hash. An untracked file counts unless git ignores it, and editors',
patch's and the OS's leftovers never do. A package's changelog is dated by its inputs' last commit.

A recipe's `Kind` says what it builds and how its version reads:

| `Kind`   | Builds                                 | Version             |
| -------- | -------------------------------------- | ------------------- |
| `own`    | a package Debian lacks, with `debian/` | `<upstream>-<N>`    |
| `shadow` | Debian's source package, its `debian/` | `<Debian's>+tvb<N>` |
| `kernel` | a Linux tree, by its own `bindeb-pkg`  | `<Makefile's>-<N>`  |
| `module` | nothing alone: its kernels build it    | its kernel's        |

A `shadow`'s `+` sorts it above Debian's own build of the same version: apt only upgrades, so a box
with Debian's copy installed takes ours, and none ever steps down. An `own` recipe's `Epoch` goes
before its version, `1:<upstream>-<N>`, to sort above a version it was published at before.

A local build's revision, `0+local`, sorts below every release: `<upstream>-0+local` for an `own`,
`<Debian's>~0+local` for a `shadow`, below Debian's own build too. `apt install --allow-downgrades`
installs one over the archive's, and `apt upgrade` brings the archive's back.

An `own` recipe's `debian/` replaces any its upstream ships.

A `kernel` recipe holds a `series` and, in `config/`, a `defconfig` and a `fragment` merged on top;
`Extends` names the kernel recipe whose defconfig and fragment it builds on, its own fragment after,
a later line winning. A fragment line `olddefconfig` drops fails the build. Its version is its
tree's Makefile's, read at the commit alone. It makes `linux-image-<release>` and
`linux-headers-<release>`, each `module` recipe whose `Kernels` names it or a pattern matching it
(none is `*`, every kernel) built against its tree into `tvb-<name>-modules-<release>`, and
`linux-image-tvb-<name>`, the metapackage depending on them at that exact version, whose
`X-Tvb-Inputs` stands for the set; the release is the version and the last fragment's
`CONFIG_LOCALVERSION`. A module's `Subdirs` are the folders `make M=` builds, its `Make-Args` that
make's arguments, split as a shell would. A package the release stops building is listed in
`packages/retired`, one deb822 paragraph each, kept at least six months after its `Since`, the day
the release shipping it empty came out; `plan` names, on stderr, each entry past that. A `Module`
the kernel now builds itself, with its `Why` and the `Kernels` it was for (none, every kernel),
makes an empty `tvb-<name>-modules-<release>` in each of their builds, depending on the new kernel,
so an `apt upgrade` swaps the old driver out on a box coming from any older release. A `Kernel`
renamed or merged names, in `By`, the kernel folder taking over its boxes: that kernel's build also
makes its `linux-image-tvb-<old>`, empty, depending on its own metapackage, and its revision counts
on from the old one's, so that package sorts above what it replaces. A retired package's recipe is
gone, and a `Kernel` retires into a kernel recipe; either otherwise is refused. A kernel's `Inputs`
names, by glob, the repo files its build reads besides its own, such as the keys its fragment points
the kernel at. An `own` recipe's does too, as U-Boot's reads `src/dtx`; nothing else takes the
field.

A kernel's or module's key holds what its build reads, not the files saying it: the options its
defconfig and fragments end up setting, the commit its source resolves to, the patches it applies,
in order and in their folders, the files its `Inputs` match, and gcc's and ld's versions. A comment,
a blank line, a `@debug` patch, a module's `Kernels` or a floating pin resolving to the same commit
moves no key; a kernel's holds each module's naming it. A `debug` build applies its series' lines
tagged `@debug` too, in their place, its release ending in `-debug`, and makes no metapackage. Its
`SOURCE_DATE_EPOCH` is the commit's date.

A recipe's `Source` is where its source comes from, by `Mode`:

- `path`: a folder in the repo; its version is its Makefile's `VERSION`, or its CMakeLists'
  `project(… VERSION …)`, which must be an input. Every file in it is an input but those its
  `Ignore-Inputs` ignores, as `.gitignore` does: globs from the folder's root, `*`, `**`, `?` and
  `[…]`, a folder taking every file under it, `!` taking back, the last match deciding; a name with
  a space is quoted, `"my file.c"`. A line that changes nothing is refused.
- `files`: a folder or one file in the repo with no version of its own: the package's version is the
  revision alone, counting on from the last one published. A folder's inputs are the sources its
  `debian/*.install` name; a line with dh-exec's `[arch]`, `${…}` or `$(…)` is refused.
- `git`: a repository's newest ref its `Matching-Pattern` matches, whose one group is the version,
  or the `Commit` it pins, which states none, or for a kernel the newest kernel.org release its
  `Follow` names, `longterm` or `stable`, read from kernel.org's `releases.json`. A build refuses a
  ref that moves while it fetches. `Subdirs` fetches those folders alone, blob-less. Its files are
  dated by the commit. `Submodules: yes` fetches its submodules too, at the commits the ref pins,
  which its commit already names; the field alone is an input.
- `http`: a release tarball's URL; its `Matching-Pattern`'s one group, on the file name, is the
  version, and its `Sha256` pins it. A build refuses another file.
- `debian`: the newest source package of that name in the build's suite, or in its `Suite`, such as
  `sid`; that suite gives the source alone, never a package the build installs. A shadow's own
  `Build-Depends`, the packages our patches build with, are added to Debian's.

A `series` beside the recipe lists patches, one path under the repo's `patches/` a line, applied
after any the source carries, before the control is stamped, so a patch may change `debian/`; a `#`
starts a comment. They need source format `3.0 (quilt)`; a build refuses any other, and a series
that does not apply without fuzz. A kernel's or a module's line may name the tree's folder a patch
applies in, `drivers/staging/media/meson:meson-codecs/0001-a.patch`; `patch` applies them.

A recipe's `Static-Build-Depends` names the build dependencies of ours it links statically, whose
change rebuilds it; a dynamic one does not, its soname and `Depends` carrying the change. A build
refuses the field when it leaves out one of ours shipping a library only as an archive, or names one
shipping it shared, and refuses one of ours its build installs whose debs are not in `debs` yet; a
held recipe's packages are Debian's, never ours.

A recipe's `Ccache` sets its compiler cache: `12G, ci off`. A value alone sets both places; one
after `ci` or `local` sets that place, overriding it. A value is `off`, or a size: a cache of its
own, so a large build evicts nothing else's, in `<Ccache-Dir>/own/<name>`, never the one
`CCACHE_DIR` names. A place unset shares the cache: the one `CCACHE_DIR` names where set, which a CI
keeps, otherwise `Ccache-Dir`. The `Ci` setting says which place a build is in.

## Settings

From the repo's `packages/settings`, one deb822 paragraph; `TVB_BUILD_<FIELD>` overrides a field,
`TVB_BUILD_CPUS=4`, `TVB_BUILD_CCACHE_DIR` its `Ccache-Dir`. A boolean is `true`/`false` or `1`/`0`.

| Field         | Sets                                                    |
| ------------- | ------------------------------------------------------- |
| `Suite`       | the Debian codename in the changelog and the input hash |
| `Debug`       | part of the input hash                                  |
| `Revision`    | our revision of a build given no version                |
| `Cpus`        | parallel jobs; `all`: every core                        |
| `Cache`       | builds through ccache                                   |
| `Ci`          | a build in CI: a recipe's `Ccache` for `ci` applies     |
| `Ccache-Dir`  | its cache, unless `CCACHE_DIR` is set                   |
| `Ccache-Size` | its size limit                                          |
| `Stage`       | where a recipe builds, `<Stage>/<name>/src`             |
| `Debs`        | where debs go                                           |
| `Index`       | the published repo's `Packages`, which `plan` reads     |
| `Apt-Url`     | the published repo, which `plan` fetches from           |
| `Maintainer`  | the changelog's maintainer                              |

## Checks

On the host, with [uv](https://docs.astral.sh/uv/), as CI runs them:

```sh
make -C src/tvb-build check     # black, ruff, strict pyright, tests
make -C src/tvb-build format    # black, ruff's fixes
```
