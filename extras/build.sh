#!/bin/bash
# Build an extra: an upstream release Debian does not ship, by the extra's own build.sh, at
# <VERSION>+tvb<revision>.
#   build.sh <name>, from extras/<name>/extra.conf
set -euo pipefail

NAME=$1
EXTRA=/repo/extras/$NAME
# shellcheck source=/dev/null
. "$EXTRA/extra.conf"

PACKAGE_VERSION=$VERSION+tvb$TVB_BUILD_REVISION
INPUTS=$(bash /repo/release/inputs.sh extra "$NAME" "$VERSION")
# shellcheck source=/dev/null
. /repo/build-env/ccache.sh
# the build's own hits and misses, at its end
if [ -n "${CCACHE_DIR:-}" ]; then
  ccache -z >/dev/null
  trap 'ccache -s | grep -E "Hits|Misses" || true' EXIT
fi

bash "$EXTRA/build.sh" "$PACKAGE_VERSION" "$INPUTS"
