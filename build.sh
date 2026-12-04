#!/usr/bin/env bash
# Build TVBian in one container image: Apple `container` on macOS, `podman` on Linux.
#   usage: ./build.sh kernel <kernel/*.conf>  its debs and metapackage
#          ./build.sh uboot <board>           the U-Boot a board package ships
#          ./build.sh board <board>           tvb-<board>, after its U-Boot
#          ./build.sh firmware <dir>          tvb-firmware-<chip>, from firmware/<dir>/
#          ./build.sh base                    tvb-base, what every box gets, from base/
#          ./build.sh keyring                 tvb-archive-keyring
#          ./build.sh extra <name>            extras/<name>: an upstream release Debian does not ship
#          ./build.sh va-driver               tvb-va-driver, every backend in one driver;
#                                             check: the driver, then the host's tests
#          ./build.sh session <name>          tvb-<name>, from session/<name>/
#          ./build.sh package [<dir>]         a packages/ recipe's debs, or every one's
#          ./build.sh session-check <name>    that package in a clean Debian, its labwc run headless
#          ./build.sh debs                    all of the above
#          ./build.sh image <board>           its image, from build/out/debs/
#          ./build.sh images                  every board's image
#          ./build.sh repo [--key <file>]     build/out/debs/ as a signed flat apt repo
#          ./build.sh plan                    each group's version against the published repo
#          ./build.sh assemble [--key <file>] build what the plan calls new, images, repo
#          ./build.sh release [--key <file>]  plan, then assemble: what CI runs, in one go
#          ./build.sh serve                   build/out/ on port 8000
#          ./build.sh publish                 upload a release to GitHub
#          ./build.sh tool <name> [args]      a host tool from tools/<name>/, built natively; its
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
#          TVB_BUILD_DEBUG (0; 1: a kernel's DEBUG_PATCHES too),
#          TVB_RELEASE_GUARD (1; 0: skip the guard on paths changing package),
#          TVB_APT_KEEP_DAYS (183: how long apt keeps a version after a newer one replaced it),
#          TVB_BUILD_CCACHE_DIR (in the work volume; a host directory for CI's cache to keep,
#          slow on macOS, where a bind mount is a file share),
#          TVB_BUILD_<KEY> (any other of src/tvb-build's settings: TVB_BUILD_STAGE=/out/stage)
set -euo pipefail
cd "$(dirname "$0")"

WORK=tvb-work   # named volume: a case-sensitive ext4 the kernel tree lives in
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

tool() {
  local f
  bash "tools/$1/build.sh" "${@:2}"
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
  kernel | uboot | board | firmware | base | keyring | extra | va-driver | session | session-check | package | test | debs | image | images | plan | repo | assemble | release) ;;
  serve) cd "$OUT" && exec python3 -m http.server 8000 ;;
  publish) exec bash release/publish.sh ;;
  tool)
    [ -f "tools/${2:-}/build.sh" ] || usage
    tool "${@:2}"; exit ;;
  tools) for t in tools/*/build.sh; do t=${t%/build.sh}; tool "${t##*/}"; done; exit ;;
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

work_holder() {  # the running container labelled with the work volume, if any
  if [ "$RT" = podman ]; then
    podman ps --filter "label=tvbian.work=$WORK" --format '{{.Names}}'
  else
    container list --format json | python3 -c '
import json, sys
for c in json.load(sys.stdin):
    if c["configuration"].get("labels", {}).get("tvbian.work") == sys.argv[1]:
        print(c["configuration"]["id"])' "$WORK"
  fi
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
  # builds share the volume's tree: one at a time
  local holder
  holder=$(work_holder)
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

# a board builds once kernel/ has its family's kernel
boards() {
  local c
  for c in boards/*/board.conf; do
    k=$(sed -n 's/^BOARD_KERNEL=//p' "$c")
    [ -n "$k" ] && [ -f "kernel/$k.conf" ] && basename "$(dirname "$c")"
  done
  return 0
}
# packages/, built by src/tvb-build
TVB_BUILD=(env PYTHONPATH=src/tvb-build python3 -m tvb_build)

firmwares() { for c in firmware/*/firmware.conf; do [ -f "$c" ] && basename "$(dirname "$c")"; done; return 0; }
extras() { for c in extras/*/extra.conf; do [ -f "$c" ] && basename "$(dirname "$c")"; done; return 0; }
sessions() { for c in session/*/session.conf; do [ -f "$c" ] && basename "$(dirname "$c")"; done; return 0; }

board() {
  ! grep -q '^BOARD_UBOOT=' "boards/$1/board.conf" || [ -f "$OUT/uboot/$1/u-boot.bin" ] ||
    run bash uboot/build.sh "$1"
  run bash package/board.sh "$1"
}

case "$1" in
  kernel) run bash kernel/build.sh "${2:?usage: ./build.sh kernel <kernel/*.conf>}" ;;
  uboot) run bash uboot/build.sh "${2:?usage: ./build.sh uboot <board> [boot|loader]}" "${3:-boot}" ;;
  board) board "${2:?usage: ./build.sh board <board>}" ;;
  firmware) run bash package/firmware.sh "${2:?usage: ./build.sh firmware <dir>}" ;;
  base) run bash package/base.sh ;;
  test)
    run python3 -m unittest discover -s /repo/tests -v
    run python3 -m unittest discover -s /repo/src/tvb-build/tests -t /repo/src/tvb-build -v ;;
  keyring) run bash package/keyring.sh ;;
  extra) run bash extras/build.sh "${2:?usage: ./build.sh extra <name>}" ;;
  va-driver) run bash va-driver/build.sh "${2:-}" ;;
  session) run bash package/session.sh "${2:?usage: ./build.sh session <name>}" ;;
  package) run "${TVB_BUILD[@]}" build ${2:+"$2"} ;;
  session-check) run python3 tests/session_check.py "${2:?usage: ./build.sh session-check <name>}" ;;
  debs)
    for k in kernel/*.conf; do run bash kernel/build.sh "$k"; done
    for f in $(firmwares); do run bash package/firmware.sh "$f"; done
    for b in $(boards); do board "$b"; done
    run bash package/base.sh
    run bash package/keyring.sh
    for e in $(extras); do run bash extras/build.sh "$e"; done
    run bash va-driver/build.sh
    for s in $(sessions); do run bash package/session.sh "$s"; done
    run "${TVB_BUILD[@]}" build ;;
  image) run bash image/build.sh "${2:?usage: ./build.sh image <board>}" ;;
  images) for b in $(boards); do run bash image/build.sh "$b"; done ;;
  plan)
    rm -rf "$OUT/debs" "$OUT/images" "$OUT/release"
    run bash release/plan.sh ;;
  repo | assemble | release)
    if [ "${2:-}" = --key ]; then
      cp "${3:?usage: ./build.sh $1 --key <file>}" "$OUT/signing.key"
      trap 'rm -f "$OUT/signing.key"' EXIT
    fi
    [ "$1" != release ] || "$0" plan
    if [ "$1" != repo ]; then
      [ -s "$OUT/release/plan" ] || { echo "✗ no plan in $OUT/release: ./build.sh plan first" >&2; exit 1; }
      while read -r step arg version state; do
        [ "$state" = new ] || continue
        case $step in
          # a kernel built in its own CI job arrives as debs: skip it
          kernel) [ -f "$OUT/debs/linux-image-tvb-$(basename "$arg" .conf)_${version}_arm64.deb" ] ||
            TVB_BUILD_REVISION=${version##*-} run bash kernel/build.sh "$arg" ;;
          board) TVB_BUILD_REVISION=$version board "$arg" ;;
          firmware) TVB_BUILD_REVISION=$version run bash package/firmware.sh "$arg" ;;
          base) TVB_BUILD_REVISION=$version run bash package/base.sh ;;
          keyring) TVB_BUILD_REVISION=$version run bash package/keyring.sh ;;
          extra) TVB_BUILD_REVISION=${version##*+tvb} run bash extras/build.sh "$arg" ;;
          va-driver) TVB_BUILD_REVISION=$version run bash va-driver/build.sh ;;
          session) TVB_BUILD_REVISION=$version run bash package/session.sh "$arg" ;;
          package) run "${TVB_BUILD[@]}" build "$arg" "$version" ;;
        esac
      done <"$OUT/release/plan"
      if [ "${TVB_RELEASE_GUARD:-1}" = 0 ]; then
        echo "⚠ release guard skipped: TVB_RELEASE_GUARD=0" >&2
      else
        run bash release/guard.sh
      fi
      for b in $(boards); do run bash image/build.sh "$b"; done
      # the notes are a published release's, and only a run that publishes signs
      [ ! -f "$OUT/signing.key" ] || run bash release/notes.sh
    fi
    run bash release/repo.sh ;;
esac
