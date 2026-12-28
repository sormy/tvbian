#!/bin/bash
# Decide each package group's version against the published apt index, inside the build container.
#   plan.sh [<dir>...] -> /out/release/plan: "<step> <argument> <version> new|published", one group
#   a line; a kernel's line ends with the commit its build takes
# Given packages/ or boards/ folders, a patch release: those groups alone, listed in
# /out/release/patch, which leaves the images out and expires nothing.
# A group whose X-Tvb-Inputs matches a published deb is not rebuilt: its debs are fetched instead.
set -euo pipefail
cd /repo
APT=${TVB_APT_URL:-https://github.com/sormy/tvbian/releases/download/apt}
REL=/out/release
mkdir -p "$REL" /out/debs
rm -f "$REL/plan" "$REL/patch"
packages=() boards=()
for dir in "$@"; do
  dir=${dir%/}
  case $dir in
    boards/*) [ -f "$dir/board.conf" ] || { echo "✗ $dir: no board" >&2; exit 1; }; boards+=("$dir") ;;
    *) packages+=("$dir") ;;
  esac
  echo "$dir" >>"$REL/patch"
done
# published <file>: the repo's own copy; none only when nothing is published. Read as empty after a
# failed fetch, the index would expire everything this run did not build, and publish.sh delete it.
published() {
  local code
  code=$(curl -sSL -w '%{http_code}' -o "$REL/$1.published" "$APT/$1") || code=000
  case $code in
    200) ;;
    404) : >"$REL/$1.published" ;;
    *) echo "✗ $APT/$1: HTTP $code, refusing to plan against a repo it cannot read" >&2; exit 1 ;;
  esac
}
published Packages
published Contents

field() {  # field <package> <name> [inputs]: that field of the package's stanza, by inputs if given
  awk -v RS= -v p="$1" -v f="$2" -v i="${3:-}" '
    $0 ~ "(^|\n)Package: " p "\n" && (i == "" || $0 ~ "\nX-Tvb-Inputs: " i "(\n|$)") {
      n = split($0, l, "\n"); for (k = 1; k <= n; k++) if (index(l[k], f ": ") == 1) print substr(l[k], length(f) + 3)
    }' "$REL/Packages.published"
}
# stanzas <awk condition> [-v <name>=<value>]...: Package, Source, Version and Filename of each
# published stanza the condition matches
stanzas() {
  local cond=$1
  shift
  awk -v RS= "$@" '{
    pkg = src = ver = file = ""
    n = split($0, l, "\n")
    for (k = 1; k <= n; k++) {
      if (index(l[k], "Package: ") == 1) pkg = substr(l[k], 10)
      else if (index(l[k], "Source: ") == 1) { src = substr(l[k], 9); sub(/ .*/, "", src) }
      else if (index(l[k], "Version: ") == 1) ver = substr(l[k], 10)
      else if (index(l[k], "Filename: ") == 1) file = substr(l[k], 11)
    }
    if (src == "") src = pkg
  } '"$cond"' { print pkg, src, ver, file }' "$REL/Packages.published"
}
fetch() {  # fetch <package> <version>: its published deb, into /out/debs
  local file
  file=$(stanzas 'pkg == p && ver == v' -v p="$1" -v v="$2" | awk '{print $4}' | sed 's|^\./||')
  curl -fsSL "$APT/$file" -o "/out/debs/$file"
}
# plan <step> <argument> <package> <inputs>: the next version is the next revision
plan() {
  local had next
  # the newest match: the index lists a package's versions oldest first
  had=$(field "$3" Version "$4" | tail -1)
  if [ -n "$had" ]; then
    echo "$1 $2 $had published" >>"$REL/plan"
    fetch "$3" "$had"
    return
  fi
  next=$(field "$3" Version | sed -n 's/^\([0-9]*\)$/\1/p' | sort -n | tail -1)
  echo "$1 $2 $((${next:-0} + 1)) new" >>"$REL/plan"
}

[ $# -gt 0 ] || for c in boards/*/board.conf; do boards+=("${c%/board.conf}"); done
for dir in ${boards[@]+"${boards[@]}"}; do
  c=$dir/board.conf b=$(basename "$dir")
  k=$(sed -n 's/^BOARD_KERNEL=//p' "$c")
  [ -n "$k" ] && [ -f "packages/kernel/$k/recipe" ] || continue
  plan board "$b" "tvb-$b" "$(bash release/inputs.sh board "$b")"
done
if [ $# = 0 ] || [ ${#packages[@]} -gt 0 ]; then
  TVB_BUILD_APT_URL=$APT PYTHONPATH=src/tvb-build python3 -m tvb_build plan \
    ${packages[@]+"${packages[@]}"} >>"$REL/plan"
fi
cat "$REL/plan"
