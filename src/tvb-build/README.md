# tvb-build

Builds `packages/<group>/<name>/` into debs. Each is a Debian source package; its `recipe` names the
source.

Run from a repo's root, as root on Debian with `dpkg-dev`, `debhelper`, `git` and `gcc`:

```sh
python3 -m tvb_build plan
python3 -m tvb_build build [<packages/group/name> [<version>]]
python3 -m tvb_build debs <packages/group/name> <version>
```

- `plan`: a line a recipe, `package <dir> <version> new|published`, or `held: <why>`. A published
  recipe's debs are fetched into `debs`.
- `build`: installs `Build-Depends`, preferring the debs in `debs` over Debian's, then runs
  `dpkg-buildpackage -b`, debs into `debs`. Without a version: `<upstream>-<revision>`.
- `debs`: the files `build` makes.

A recipe is published when a deb in the index carries its input hash as `X-Tvb-Inputs`. The hash
covers the recipe's folder, its source (a folder's files as git tracks them, or a commit), this
tool, the architecture, the settings `suite`, `debug` and `maintainer`, and the compiler for a
package not `Architecture: all`.

A recipe builds a package Debian lacks (`Kind: own`), without patches (`series`), from either:

- a folder in the repo, `Mode: path`: its version is its Makefile's `VERSION`, or its CMakeLists'
  `project(… VERSION …)`;
- a git repository, `Mode: git`: the newest ref its `Matching-Pattern` matches, whose one group is
  the version. A build refuses a ref that moves while it fetches.

## Settings

From the repo's `packages/tvb-build.toml`; `TVB_BUILD_<KEY>` overrides a key, `TVB_BUILD_CPUS=4`. A
boolean is `true`/`false` or `1`/`0`.

| Key           | Sets                                                    |
| ------------- | ------------------------------------------------------- |
| `suite`       | the Debian codename in the changelog and the input hash |
| `debug`       | part of the input hash                                  |
| `revision`    | the Debian revision of a build given no version         |
| `cpus`        | parallel jobs; `all`: every core                        |
| `cache`       | builds through ccache                                   |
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
