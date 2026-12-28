#!/usr/bin/env bash
# Build TVBian in one container image: Apple `container` on macOS, `podman` on Linux.
#   usage: ./build.sh kernel <family> [<version> <commit>]
#                                             packages/kernel/<family>'s debs, its modules' and its
#                                             metapackage; at a plan's version and commit if given
#          ./build.sh uboot <board>           the U-Boot a board package ships
#          ./build.sh board <board>           tvb-<board>, after its U-Boot
#          ./build.sh package [<dir>]         a packages/ recipe's debs, or every one's
#          ./build.sh package-test [<dir>…]   our own code's whole folder built, its tests run
#          ./build.sh session-check <name>    that package in a clean Debian, its labwc run headless
#          ./build.sh debs                    all of the above
#          ./build.sh image <board>           its image, from build/out/debs/
#          ./build.sh image unified           one image for every RK3528 box, its tree by U-Boot
#          ./build.sh images                  every board's image
#          ./build.sh repo [--key <file>]     build/out/debs/ as a signed flat apt repo
#          ./build.sh plan [<dir>...]         each group's version against the published repo; given
#                                             packages/ or boards/ folders, a patch release: those
#                                             alone, no images
#          ./build.sh assemble [--key <file>] build what the plan calls new, images, repo
#          ./build.sh packages                the plan's new packages alone, then the guard
#          ./build.sh release [--key <file>]  plan, then assemble: what CI runs, in one go
#          ./build.sh serve                   build/out/ on port 8000
#          ./build.sh publish                 upload a release to GitHub
#          ./build.sh tool <name> [args]      a host tool from tools/ or src/, built natively; its
#                                             executables linked into build/bin/
#          ./build.sh tools                   every host tool
#          ./build.sh board-dtb <board>       factory_board.dts, board.dts, board.dtb from
#                                             factory_board.dtb + board.patch
#          ./build.sh uboot-dtb <board>       factory_uboot.dts, uboot.dts from factory_uboot.dtb +
#                                             uboot.patch
#          ./build.sh loader <board>          maskrom_loader.bin from factory_idbloader.bin + rkbin, or
#                                             fel_loader.bin, a variant of the board's U-Boot
#          ./build.sh board-dtbs | uboot-dtbs | loaders   the same, for every board that has the input
#          ./build.sh boards                  all three plurals, then whether boards/ drifted from git
#          ./build.sh test                    tests/, in the build container
#   env:   TVB_BUILD_CPUS (all cores), TVB_BUILD_MEMORY (8g), TVB_BUILD_SUITE (Debian stable),
#          TVB_BUILD_REVISION (0+local), TVB_BUILD_CACHE (1; 0: clean), TVB_BUILD_CCACHE_SIZE (5G),
#          TVB_BUILD_DEBUG (0; 1: a kernel's @debug patches too),
#          TVB_RELEASE_GUARD (1; 0: skip the guard on paths changing package),
#          TVB_RELEASE_TEST (0; 1: the tests of our own code a release rebuilds),
#          TVB_RELEASE_PACKAGES (1; 0: assemble leaves the packages to `./build.sh packages`),
#          TVB_APT_KEEP_DAYS (183: how long apt keeps a version after a newer one replaced it),
#          TVB_BUILD_CCACHE_DIR (in the work volume; a host directory for CI's cache to keep,
#          slow on macOS, where a bind mount is a file share),
#          TVB_BUILD_<KEY> (any other of src/tvb-build's settings: TVB_BUILD_STAGE=/out/stage)
set -euo pipefail
cd "$(dirname "$0")"

WORK=tvb-work   # named volume: a case-sensitive ext4 for caches and trees; a recipe builds with its own
CPUS=${TVB_BUILD_CPUS:-$(getconf _NPROCESSORS_ONLN)}
MEMORY=${TVB_BUILD_MEMORY:-8g}   # a -j build without debug info peaks at a few GB
OUT=build/out

install_hint() {
  case "$(uname -s)" in
    Darwin)
      if [ "$(uname -m)" != arm64 ]; then
        echo "macOS needs Apple silicon: Apple container does not run on Intel Macs." >&2
        exit 1
      fi
      cat >&2 <<'EOF'
No container runtime found. Install Apple container:
  brew install container
  container system start
EOF
      ;;
    Linux)
      cat >&2 <<'EOF'
No container runtime found. Install podman:
  sudo apt install podman      # Debian, Ubuntu
  sudo dnf install podman      # Fedora
  sudo pacman -S podman        # Arch
EOF
      ;;
    *) echo "unsupported build host: $(uname -s)" >&2 ;;
  esac
  exit 1
}

# the host tools built from a src/ project's Makefile, not a tools/<name>/build.sh
SRC_TOOLS="amlcmd"
src_tool() { [[ " $SRC_TOOLS " == *" $1 "* ]]; }
tool() {
  local f
  if src_tool "$1"; then
    make -s -C "src/$1" OUT="$PWD/build/tools/$1"
  else
    bash "tools/$1/build.sh" "${@:2}"
  fi
  mkdir -p build/bin
  for f in "build/tools/$1"/*; do
    if [ -f "$f" ] && [ -x "$f" ]; then ln -sf "../tools/$1/${f##*/}" build/bin/; fi
  done
}

# every board's boot files, then whether they still match what git has
boards_files() {
  bash tools/board/build-dtb.sh kernel && bash tools/board/build-dtb.sh uboot && bash tools/board/build-loader.sh
  if [ -z "$(git status --porcelain -- boards/)" ]; then
    echo "boards/ is up to date"
  else
    echo "boards/ changed — commit these or find out why they drifted:"
    git status --short -- boards/
  fi
}

usage() { awk 'NR > 2 { if (!/^#/) exit; sub(/^# ?/, ""); print }' "$0"; exit 1; }
case "${1:-}" in
  kernel | uboot | board | session-check | package | package-test | test | debs | image | images | plan | repo | assemble | release | packages) ;;
  serve) cd "$OUT" && exec python3 -m http.server 8000 ;;
  publish) exec bash release/publish.sh ;;
  tool)
    [ -f "tools/${2:-}/build.sh" ] || src_tool "${2:-}" || usage
    tool "${@:2}"; exit ;;
  tools)
    for t in tools/*/build.sh; do t=${t%/build.sh}; tool "${t##*/}"; done
    for t in $SRC_TOOLS; do tool "$t"; done
    exit ;;
  board-dtb | board-dtbs) exec bash tools/board/build-dtb.sh kernel "${@:2}" ;;
  uboot-dtb | uboot-dtbs) exec bash tools/board/build-dtb.sh uboot "${@:2}" ;;
  loader | loaders) exec bash tools/board/build-loader.sh "${@:2}" ;;
  boards) boards_files; exit ;;
  *) usage ;;
esac

RT=""
case "$(uname -s)" in
  Darwin) command -v container >/dev/null && RT=container ;;
  Linux)  command -v podman >/dev/null && RT=podman ;;
esac
[ -n "$RT" ] || install_hint
# a host other than arm64 runs the same arm64 image under qemu: every step works, only slower
PLATFORM=
if [ "$RT" = podman ] && [ "$(uname -m)" != aarch64 ]; then
  [ -e /proc/sys/fs/binfmt_misc/qemu-aarch64 ] ||
    { echo "a $(uname -m) host runs the arm64 image under qemu: sudo apt install qemu-user-static" >&2; exit 1; }
  PLATFORM=--platform=linux/arm64
fi

# Debian's own stable alias names the release, unless TVB_BUILD_SUITE does: forky, for testing
SUITE=${TVB_BUILD_SUITE:-$(curl -fsSL https://deb.debian.org/debian/dists/stable/Release | sed -n 's/^Codename: //p')}
[ -n "$SUITE" ] || { echo "cannot read Debian's stable codename from deb.debian.org" >&2; exit 1; }
# tagged by release and Containerfile hash: either changing rebuilds the image
hash=$(sha256sum build-env/Containerfile 2>/dev/null || shasum -a 256 build-env/Containerfile)
IMAGE=tvb-build-env:$SUITE-${hash:0:12}
if [ "$RT" = container ] && ! container system status >/dev/null 2>&1; then
  echo "Apple container is installed but not running: container system start" >&2
  exit 1
fi

work_holders() {  # <pattern>: the running containers whose work volume matches
  local list=(container list)
  [ "$RT" != podman ] || list=(podman ps)
  "${list[@]}" --format json | python3 -c '
import fnmatch, json, sys
for c in json.load(sys.stdin):
    config = c.get("configuration") or {"id": c["Names"][0], "labels": c["Labels"]}
    if fnmatch.fnmatchcase((config.get("labels") or {}).get("tvbian.work", ""), sys.argv[1]):
        print(config["id"])' "$1"
}

# the unified image's rules blobs, one a SoC: the stock trees' dialect, the kernel it boots. Built
# on the host, as the board trees are: the translator fetches the SoC's sources
UNIFIED_RULES="rk3528:kernel-rk3528-vendor-6.1:kernel-rk3528-mainline-7.3"
# the card's own stopgaps for the box it is tried on, which only its rules carry
UNIFIED_DEFAULTS=image/unified.dtx.defaults.conf
unified_rules() {
  local entry soc source target
  mkdir -p "$OUT/dtxpy"
  for entry in $UNIFIED_RULES; do
    IFS=: read -r soc source target <<<"$entry"
    python3 tools/dtxpy/rules.py "$source" "$target" "$OUT/dtxpy/$soc.rules" \
      --defaults "$UNIFIED_DEFAULTS"
  done
}

run() {  # run a command inside the image, the repo read-only at /repo
  local rel="" ccache=()
  "$RT" image inspect "$IMAGE" >/dev/null 2>&1 ||
    "$RT" build ${PLATFORM:+"$PLATFORM"} --build-arg SUITE="$SUITE" -t "$IMAGE" -f build-env/Containerfile build-env
  mkdir -p "$OUT/debs"
  [ "$RT" = podman ] && rel=",Z"   # SELinux hosts relabel bind mounts; a no-op elsewhere
  "$RT" volume create --label project=tvbian "$WORK" >/dev/null 2>&1 || true
  if [ -n "${TVB_BUILD_CCACHE_DIR:-}" ]; then
    mkdir -p "$TVB_BUILD_CCACHE_DIR"
    ccache=(-v "$TVB_BUILD_CCACHE_DIR:/ccache${rel:+:${rel#,}}" -e CCACHE_DIR=/ccache)
  fi
  # Apple container attaches a volume to one container at a time
  local holder
  holder=$(work_holders "$WORK")
  [ -z "$holder" ] || { echo "$holder is building in $WORK: wait for it" >&2; exit 1; }
  # any other TVB_BUILD_<KEY>: one of src/tvb-build's settings
  local settings=() v
  for v in $(compgen -e | grep '^TVB_BUILD_'); do
    case $v in
      TVB_BUILD_CPUS | TVB_BUILD_REVISION | TVB_BUILD_CACHE | TVB_BUILD_CCACHE_SIZE | TVB_BUILD_DEBUG) ;;
      TVB_BUILD_SUITE | TVB_BUILD_MEMORY | TVB_BUILD_CCACHE_DIR) ;;
      *) settings+=(-e "$v=${!v}") ;;
    esac
  done
  # Apple container does not forward a signal to the container: stop it by name
  local name=tvb-$$
  trap '"$RT" stop "$name" >/dev/null 2>&1; exit 130' INT TERM
  "$RT" run ${PLATFORM:+"$PLATFORM"} --rm --name "$name" -l project=tvbian -l tvbian.work="$WORK" \
    --cpus "$CPUS" --memory "$MEMORY" -e TVB_BUILD_CPUS="$CPUS" -e TVB_BUILD_REVISION="${TVB_BUILD_REVISION:-0+local}" \
    -e TVB_BUILD_CACHE="${TVB_BUILD_CACHE:-1}" -e TVB_BUILD_CCACHE_SIZE="${TVB_BUILD_CCACHE_SIZE:-5G}" \
    -e TVB_BUILD_DEBUG="${TVB_BUILD_DEBUG:-0}" \
    -e TVB_BUILD_SUITE="$SUITE" -e TVB_APT_KEEP_DAYS="${TVB_APT_KEEP_DAYS:-183}" ${settings[@]+"${settings[@]}"} \
    -v "$WORK:/work" -v "$PWD:/repo:ro$rel" -v "$PWD/$OUT:/out${rel:+:${rel#,}}" ${ccache[@]+"${ccache[@]}"} \
    -w /repo "$IMAGE" "$@" </dev/null
}

build_recipe() {  # <dir> [<version> [<commit>]]: beside any other recipe's build
  local WORK=$WORK-${1##*/}
  run "${TVB_BUILD[@]}" build "$@"
}

require_plan() {
  [ -s "$OUT/release/plan" ] || { echo "✗ no plan in $OUT/release: ./build.sh plan first" >&2; exit 1; }
}

# build_new <step>...: the plan's new lines of those steps; a rebuilt package's own tests with
# TVB_RELEASE_TEST=1
build_new() {
  local step arg version state commit rebuilt=()
  while read -r step arg version state commit; do
    [ "$state" = new ] && [[ " $* " == *" $step "* ]] || continue
    case $step in
      # a kernel built in its own CI job arrives as debs: skip it
      kernel) [ -f "$OUT/debs/linux-image-tvb-$(basename "$arg")_${version}_arm64.deb" ] ||
        build_recipe "$arg" "$version" "$commit" ;;
      board) TVB_BUILD_REVISION=$version board "$arg" ;;
      package)
        build_recipe "$arg" "$version"
        rebuilt+=("$arg") ;;
    esac
  done <"$OUT/release/plan"
  if [ "${TVB_RELEASE_TEST:-0}" = 1 ] && [ ${#rebuilt[@]} -gt 0 ]; then
    run "${TVB_BUILD[@]}" test "${rebuilt[@]}"
  fi
}

guard() {
  if [ "${TVB_RELEASE_GUARD:-1}" = 0 ]; then
    echo "⚠ release guard skipped: TVB_RELEASE_GUARD=0" >&2
  else
    run bash release/guard.sh
  fi
}

# a board builds once packages/kernel has its family's kernel
boards() {
  local c
  for c in boards/*/board.conf; do
    k=$(sed -n 's/^BOARD_KERNEL=//p' "$c")
    [ -n "$k" ] && [ -f "packages/kernel/$k/recipe" ] && basename "$(dirname "$c")"
  done
  return 0
}
# packages/, built by src/tvb-build
TVB_BUILD=(env PYTHONPATH=src/tvb-build python3 -m tvb_build)


board() {
  ! grep -q '^BOARD_UBOOT=' "boards/$1/board.conf" || [ -f "$OUT/uboot/$1/u-boot.bin" ] ||
    run bash uboot/build.sh "$1"
  run bash package/board.sh "$1"
}

case "$1" in
  kernel)
    family=${2:?usage: ./build.sh kernel <family> [<version> <commit>]}
    build_recipe "packages/kernel/$family" "${@:3}" ;;
  uboot) run bash uboot/build.sh "${2:?usage: ./build.sh uboot <board> [boot|loader]}" "${3:-boot}" ;;
  board) board "${2:?usage: ./build.sh board <board>}" ;;
  test)
    run python3 -m unittest discover -s /repo/tests -v
    run python3 -m unittest discover -s /repo/src/tvb-build/tests -t /repo/src/tvb-build -v
    run python3 -m unittest discover -s /repo/src/va-driver/tests -v ;;
  package) if [ -n "${2:-}" ]; then build_recipe "${2%/}"; else run "${TVB_BUILD[@]}" build; fi ;;
  package-test) run "${TVB_BUILD[@]}" test "${@:2}" ;;
  session-check) run python3 tests/session_check.py "${2:?usage: ./build.sh session-check <name>}" ;;
  debs)
    run "${TVB_BUILD[@]}" build
    for b in $(boards); do board "$b"; done ;;
  image)
    case "${2:?usage: ./build.sh image <board>|unified}" in
      unified) unified_rules && run bash image/unified.sh ;;
      *) run bash image/build.sh "$2" ;;
    esac ;;
  images) for b in $(boards); do run bash image/build.sh "$b"; done ;;
  plan)
    building=$(work_holders "$WORK*")
    [ -z "$building" ] || { echo "a plan empties $OUT/debs: wait for" $building >&2; exit 1; }
    rm -rf "$OUT/debs" "$OUT/images" "$OUT/release"
    run bash release/plan.sh "${@:2}" ;;
  packages)
    require_plan
    build_new package
    guard ;;
  repo | assemble | release)
    if [ "${2:-}" = --key ]; then
      cp "${3:?usage: ./build.sh $1 --key <file>}" "$OUT/signing.key"
      trap 'rm -f "$OUT/signing.key"' EXIT
    fi
    [ "$1" != release ] || "$0" plan
    if [ "$1" != repo ]; then
      require_plan
      build_new kernel board
      [ "${TVB_RELEASE_PACKAGES:-1}" = 0 ] || build_new package
      guard
      if [ ! -f "$OUT/release/patch" ]; then
        for b in $(boards); do run bash image/build.sh "$b"; done
        # the notes are a published release's, and only a run that publishes signs
        [ ! -f "$OUT/signing.key" ] || run bash release/notes.sh
      fi
    fi
    run bash release/repo.sh ;;
esac
