# tvb-build

Builds `packages/<group>/<name>/` into debs. Each is a Debian source package; its `recipe` names the
source.

Run from a repo's root, as root on Debian with `dpkg-dev`, `debhelper`, `git` and `gcc`:

```sh
python3 -m tvb_build plan
python3 -m tvb_build build [<packages/group/name> [<version>]]
python3 -m tvb_build debs <packages/group/name> <version>
```

- `plan`: a line a recipe, `package <dir> <version> new|published`, or `held: <why>`, in build
  order: each recipe after those making a package its `Build-Depends` names. A published recipe's
  debs are fetched into `debs`.
- `build`: every recipe in build order, or the one named. It installs `Build-Depends`, the debs in
  `debs` over Debian's even where Debian's are installed, then runs `dpkg-buildpackage -b`, debs
  into `debs`. Without a version: the `revision` setting's.
- `debs`: the files `build` makes.

A recipe is published when a deb in the index carries its input hash as `X-Tvb-Inputs`. The hash
covers the recipe's folder, its source (a folder's files as git tracks them, a commit, or a `.dsc`),
its patches, this tool, the architecture, the settings `suite`, `debug` and `maintainer`, and the
compiler for a package not `Architecture: all`.

A recipe's `Kind` says what it builds and how its version reads:

| `Kind`   | Builds                                 | Version             |
| -------- | -------------------------------------- | ------------------- |
| `own`    | a package Debian lacks, with `debian/` | `<upstream>-<N>`    |
| `shadow` | Debian's source package, its `debian/` | `<Debian's>+tvb<N>` |

A `shadow`'s `+` sorts it above Debian's own build of the same version: apt only upgrades, so a box
with Debian's copy installed takes ours, and none ever steps down. An `own` recipe's `Epoch` goes
before its version, `1:<upstream>-<N>`, to sort above a version it was published at before.

A local build's revision, `0+local`, sorts below every release: `<upstream>-0+local` for an `own`,
`<Debian's>~0+local` for a `shadow`, below Debian's own build too. `apt install --allow-downgrades`
installs one over the archive's, and `apt upgrade` brings the archive's back.

An `own` recipe's `debian/` replaces any its upstream ships.

A recipe's `Source` is where its source comes from, by `Mode`:

- `path`: a folder in the repo; its version is its Makefile's `VERSION`, or its CMakeLists'
  `project(… VERSION …)`.
- `files`: a folder or one file in the repo with no version of its own: the package's version is the
  revision alone, counting on from the last one published.
- `git`: a repository's newest ref its `Matching-Pattern` matches, whose one group is the version. A
  build refuses a ref that moves while it fetches.
- `http`: a release tarball's URL; its `Matching-Pattern`'s one group, on the file name, is the
  version, and its `Sha256` pins it. A build refuses another file.
- `debian`: the newest source package of that name in the build's suite, or in its `Suite`, such as
  `sid`; that suite gives the source alone, never a package the build installs. A shadow's own
  `Build-Depends`, the packages our patches build with, are added to Debian's.

A `series` beside the recipe lists patches, one path under the repo's `patches/` a line, applied
after any the source carries, before the control is stamped, so a patch may change `debian/`; a `#`
starts a comment. They need source format `3.0 (quilt)`; a build refuses any other, and a series
that does not apply without fuzz.

A recipe's `Ccache` sets its compiler cache: `12G, ci off`. A value alone sets both places; one
after `ci` or `local` sets that place, overriding it. A value is `off`, or a size: a cache of its
own, so a large build evicts nothing else's, in `<ccache_dir>/own/<name>`, never the one
`CCACHE_DIR` names. A place unset shares the cache: the one `CCACHE_DIR` names where set, which a CI
keeps, otherwise `ccache_dir`. The `ci` setting says which place a build is in.

## Settings

From the repo's `packages/tvb-build.toml`; `TVB_BUILD_<KEY>` overrides a key, `TVB_BUILD_CPUS=4`. A
boolean is `true`/`false` or `1`/`0`.

| Key           | Sets                                                    |
| ------------- | ------------------------------------------------------- |
| `suite`       | the Debian codename in the changelog and the input hash |
| `debug`       | part of the input hash                                  |
| `revision`    | our revision of a build given no version                |
| `cpus`        | parallel jobs; `all`: every core                        |
| `cache`       | builds through ccache                                   |
| `ci`          | a build in CI: a recipe's `Ccache` for `ci` applies     |
| `ccache_dir`  | its cache, unless `CCACHE_DIR` is set                   |
| `ccache_size` | its size limit                                          |
| `stage`       | where a recipe builds, `<stage>/<name>/src`             |
| `debs`        | where debs go                                           |
| `index`       | the published repo's `Packages`, which `plan` reads     |
| `apt_url`     | the published repo, which `plan` fetches from           |
| `maintainer`  | the changelog's maintainer                              |

## Checks

On the host, with [uv](https://docs.astral.sh/uv/), as CI runs them:

```sh
make -C src/tvb-build check     # black, ruff, strict pyright, tests
make -C src/tvb-build format    # black, ruff's fixes
```
