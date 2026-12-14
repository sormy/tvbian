# Shipping a package through the release

What a package needs to build, take its version and publish, through `./build.sh release` on a host
and the `Release` workflow in CI. A package that misses one builds on a Mac and never ships, or
ships and never rebuilds.

## Every package

- [ ] A path it ships that another package shipped before gets `Replaces` and `Breaks` on it;
      `./build.sh release` runs the guard that fails otherwise.
- [ ] An image that should carry it lists it in `image/packages.list`, or a board in its
      `BOARD_DEPENDS`.

## A recipe

A package in `packages/<group>/<name>/`, built by `src/tvb-build`: our own code or an upstream's
(`Kind: own`), or Debian's source with our patches (`Kind: shadow`). The plan and CI find every
`packages/*/*/recipe` themselves. A new package starts here.

- [ ] `recipe` names `Source`, `Mode` and `Kind`; `Held:` with the reason keeps it out of releases.
- [ ] An `own` package brings its `debian/`; the others have none, Debian's source brings it.
- [ ] A `Mode: path` source's `Ignore-Inputs` names, as `.gitignore` does, what its build never
      reads, such as `**/*.md tests`; a `Mode: files` folder's `debian/*.install` name its inputs.
      The build sees nothing else.
- [ ] `Static-Build-Depends` names each build dependency of ours it links statically; the build
      refuses one wrong.
- [ ] Our own code's tests are guarded by `nocheck` in its `debian/rules` and its `<!nocheck>` build
      dependencies, and pass a test build:

  ```sh
  ./build.sh package-test packages/<group>/<name>   # host: its whole folder, tests run
  ```

- [ ] A `Source` in the repo outside `packages/` and `src/` is in both `paths` lists of
      `.github/workflows/release.yml`: missing there, a change to it alone starts no run.
- [ ] Every patch is in `series`, one path under `patches/` a line. The version moves when the
      recipe's folder, its source's inputs or a listed patch does.
- [ ] A package it builds with that another recipe makes is in its `Build-Depends`: that orders the
      builds.
- [ ] The plan sees it:

  ```sh
  ./build.sh plan    # host: a line "package packages/<group>/<name> <version> new"
  ```

- [ ] It builds alone:

  ```sh
  ./build.sh package packages/<group>/<name>    # host: its debs in build/out/debs/
  ```

## A new kind of package

A package that is not a recipe, built by a step of its own, as a board's is. Everything above
applies, and the wiring a recipe gets for free has to be added by hand:

- [ ] `build.sh`: the step in the list of steps it accepts, the usage line, the loop of `debs` and
      the `case` of `build_new` that builds what the plan calls new.
- [ ] `release/plan.sh`: one `plan` line per package, with its step, argument, package name and
      inputs.
- [ ] `release/inputs.sh`: every file the build reads, sources and confs alike, and the versions of
      the tools that shape its bytes, the compiler for code.
- [ ] `.github/workflows/release.yml`: its directory in both `paths` lists, `push` and
      `pull_request`. Missing there, a change to it alone starts no run, and the package waits for
      the weekly one.
- [ ] Its tests under `tests/`, which CI's `test` job runs; a check outside it runs on a host only.

Before its first release each of its plan lines reads `new`; after it, a second `./build.sh plan`
reads `published`.
