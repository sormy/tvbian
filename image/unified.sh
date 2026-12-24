#!/bin/bash
# Build the unified image, inside the build container, from the debs in /out/debs and the rules
# blobs in /out/dtxpy: one card for every RK3528 box, no board's files on it. The eMMC's factory
# idbloader trains DRAM and loads the card's U-Boot, whose dtx translates the box's stock tree.
#   unified.sh -> /out/images/tvbian-unified-<suite>-<date>.img.xz
set -euo pipefail
SUITE=${TVB_BUILD_SUITE:?}
DATE=${TVB_BUILD_DATE:-$(date -u +%F)}
WORK=/work/image/unified
NAME=tvbian-unified-$SUITE-$DATE
HOSTNAME=tvbian
KERNEL=rk35xx-next2
UBOOT=u-boot-one
FIT=/usr/lib/u-boot-one/rockchip.itb
# the RK3528 boards' command line, and the UART console a next2 kernel takes, as tvb-<board> adds it
CMDLINE="earlycon=uart8250,mmio32,0xff9f0000 console=ttyFIQ0 cma=16M video=Composite-1:d console=ttyS0,1500000n8"
# where U-Boot's preboot loads the rules from: the card's rootfs, /boot/dtx
RULES=/out/dtxpy
# no per-kernel folder there, so the menu names no tree and extlinux boots dtx's, $fdt_addr
FDT_DIR=/usr/lib/tvb/fdt/
# the RK3528 layout: U-Boot's FIT once, where the factory SPL reads it, the rootfs above; the
# idbloader is the eMMC's. A second copy would overlap the first: the SPL's 2 MiB slot is too small
FIT_SEEK=16384 ROOT_SEEK=32768 GPT_BACKUP=34
FIT_ROOM=$(((ROOT_SEEK - FIT_SEEK) * 512))
rm -rf "$WORK" && mkdir -p "$WORK" /out/images
# shellcheck source=/dev/null
. /repo/image/rootfs.sh
# shellcheck source=/dev/null
. /repo/boards/common/cmdline.conf

DEBS="$(kernel_debs "$(newest "linux-image-tvb-$KERNEL")") $(newest "$UBOOT")"
DEBS="$DEBS $(newest tvb-base) $(newest tvb-archive-keyring)"
# shellcheck disable=SC2086  # the folders, one a word
for f in $(find $DEB_DIRS -name 'tvb-firmware-*.deb' -printf '%f\n' | cut -d_ -f1 | sort -u); do
  DEBS="$DEBS $(newest "$f")"
done
MENU="U_BOOT_FDT_DIR=$FDT_DIR
U_BOOT_MENU_LABEL=TVBian
U_BOOT_TIMEOUT=10
U_BOOT_PARAMETERS=\"$CMDLINE $TVB_CMDLINE\""
build_rootfs "$HOSTNAME" "$DEBS" \
  --customize-hook="mkdir -p \"\$1/usr/share/u-boot-menu/conf.d\" && printf '%s\n' '$MENU' >\"\$1/usr/share/u-boot-menu/conf.d/tvb.conf\"" \
  --customize-hook="mkdir -p \"\$1/boot/dtx\" && cp $RULES/*.rules \"\$1/boot/dtx/\""
! grep -q '^\s*fdt' "$ROOT/boot/extlinux/extlinux.conf" ||
  { echo "✗ extlinux.conf names a tree: the unified image boots dtx's"; exit 1; }
make_rootfs_image

IMG=$WORK/$NAME.img
truncate -s $(((ROOT_SEEK + ROOT_COUNT + GPT_BACKUP) * 512)) "$IMG"
printf 'label: gpt\nstart=%s, size=%s, type=linux, name=rootfs, attrs=LegacyBIOSBootable\n' \
  "$ROOT_SEEK" "$ROOT_COUNT" | sfdisk -q "$IMG"
[ "$(stat -c %s "$ROOT$FIT")" -le "$FIT_ROOM" ] ||
  { echo "✗ $FIT: $(stat -c %s "$ROOT$FIT") bytes, past the $FIT_ROOM before the rootfs"; exit 1; }
dd if="$ROOT$FIT" of="$IMG" bs=512 seek="$FIT_SEEK" conv=notrunc status=none
dd if="$WORK/root.ext4" of="$IMG" bs=1M seek=$((ROOT_SEEK / 2048)) conv=notrunc status=none

xz -T0 -6 -c "$IMG" >"/out/images/$NAME.img.xz"
rm -rf "$WORK"
echo "✓ $NAME.img.xz: $(du -m "/out/images/$NAME.img.xz" | cut -f1) MiB"
