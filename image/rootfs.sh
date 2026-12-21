# Sourced by the image builders, inside the build container: newest, and build_rootfs, which makes
# $WORK/root.ext4 from Debian minbase, the shared list and the debs it is given.

# where debs are found: the build's, and another a TVB_BUILD_DEBS build wrote, kept out of a release
DEB_DIRS="/out/debs ${TVB_BUILD_DEBS:-}"

newest() {  # the last built <package>_*.deb: a release's revision outsorts 0+local
  local deb
  # shellcheck disable=SC2086  # the folders, one a word
  deb=$(find $DEB_DIRS -name "$1_*.deb" -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)
  [ -n "$deb" ] || { echo "✗ no $1 in build/out/debs: build it first" >&2; exit 1; }
  echo "$deb"
}

# The kernel metapackage's debs and the drivers it names, on one line.
kernel_debs() {
  local k debs=$1
  for k in $(dpkg-deb -f "$1" Depends | tr "," "\n" | sed 's/^ *//; s/ .*//'); do
    debs="$debs $(newest "$k")"
  done
  echo "$debs"
}

# build_rootfs <hostname> <debs> [mmdebstrap option...]: sets ROOT, UUID and ROOT_COUNT; the
# options run before the menu is written, so a hook may set its settings
build_rootfs() {
  local hostname=$1 debs=$2 packages
  shift 2
  ROOT=$WORK/root
  UUID=$(cat /proc/sys/kernel/random/uuid)
  packages=$(sed 's/#.*//' /repo/image/packages.list | tr -s ' \n' ',' | sed 's/^,//; s/,$//')
  # shellcheck disable=SC2016  # the hooks expand $1, the chroot, when mmdebstrap runs them
  mmdebstrap --variant=minbase --mode=root --architectures=arm64 \
    --components=main,non-free-firmware --include="$packages" \
    --customize-hook='bash /repo/package/install-list.sh /repo/image/rootfs/package.list /repo/image/rootfs "$1"' \
    --customize-hook="echo $hostname >\"\$1/etc/hostname\"" \
    --customize-hook="printf '127.0.0.1\tlocalhost\n127.0.1.1\t$hostname\n' >\"\$1/etc/hosts\"" \
    --customize-hook="echo 'UUID=$UUID / ext4 defaults,noatime,x-systemd.growfs 0 1' >\"\$1/etc/fstab\"" \
    --customize-hook="mkdir -p \"\$1/tmp/tvb\" && cp $debs \"\$1/tmp/tvb/\"" \
    --customize-hook='chroot "$1" env TVB_SKIP_BOARD_CHECK=1 sh -c "apt-get install -y --no-install-recommends /tmp/tvb/*.deb && rm -r /tmp/tvb"' \
    --customize-hook='echo root:1234 | chroot "$1" chpasswd && chroot "$1" chage -d 0 root' \
    --customize-hook='rm -f "$1"/etc/ssh/ssh_host_*' \
    --customize-hook='rm -f "$1/etc/update-motd.d/10-uname"; : >"$1/etc/motd"' \
    "$@" \
    --customize-hook='chroot "$1" update-initramfs -c -k all 2>/dev/null || chroot "$1" update-initramfs -u -k all' \
    --customize-hook='chroot "$1" u-boot-update' \
    --customize-hook='rm -f "$1/var/lib/dbus/machine-id"' \
    "$SUITE" "$ROOT" \
    "deb http://deb.debian.org/debian $SUITE main non-free-firmware" \
    "deb http://deb.debian.org/debian $SUITE-updates main non-free-firmware" \
    "deb http://security.debian.org/debian-security $SUITE-security main non-free-firmware"
  # a first boot: mmdebstrap's cleanup leaves the file empty, which systemd does not count as one,
  # so the first-boot units, sshd's host keys among them, would never run
  echo uninitialized >"$ROOT/etc/machine-id"
  # the build container's DNS; NetworkManager writes the box's own
  rm -f "$ROOT/etc/resolv.conf"
  # a box without an RTC starts its first boot at this file's time, not systemd's months-old build
  # date, so no file in the image is from its future
  touch "$ROOT/usr/lib/clock-epoch"
}

# make_rootfs_image: $WORK/root.ext4 from $ROOT, a quarter free so first boot has room before it
# grows to the medium; sets ROOT_COUNT, its sectors
make_rootfs_image() {
  local root_mib=$(($(du -sm "$ROOT" | cut -f1) * 5 / 4 + 256))
  mkfs.ext4 -q -L tvbian -U "$UUID" -d "$ROOT" "$WORK/root.ext4" "${root_mib}M"
  ROOT_COUNT=$((root_mib * 2048))
  echo "✓ rootfs: $root_mib MiB"
}
