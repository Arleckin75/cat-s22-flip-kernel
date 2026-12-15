#!/bin/bash
# Pack the CAT S22 Flip boot.img and dtbo.img from a build of build_cats22.sh.
#
#   mkboot_cats22.sh <stock-v30-boot.img> <output-dir>
#
# boot.img: our Image.gz and qm215-cats22-base.dtb with the ramdisk, command
#           line and header fields (v2, addresses, OS version) of the stock
#           V30 boot image. The ramdisk is CAT's: it is read from the stock
#           image you pass and never stored in this repository.
# dtbo.img: one entry, qm215-cats22-overlay.dtbo (board-id 0x1000b 0x4). The
#           bootloader applies it to the base DTB, like stock dtbo entry 27.
#
#   MKBOOTIMG   mkbootimg.py   (default: AOSP system/tools/mkbootimg)
#   UNPACKBOOT  unpack_bootimg.py
#   MKDTBOIMG   mkdtboimg.py   (default: AOSP system/libufdt)
#   OUT         kernel build output (default: ../out-<branch>[-user])
#   CAT_S22_KERNEL_VARIANT  same variant as build_cats22.sh (default: userdebug)
set -euo pipefail
SRC=$(cd "$(dirname "$0")" && pwd)
STOCK=${1:?stock V30 boot.img}
DEST=${2:?output directory}
AOSP=${AOSP:-$HOME/aosp16}
MKBOOTIMG=${MKBOOTIMG:-$AOSP/system/tools/mkbootimg/mkbootimg.py}
UNPACKBOOT=${UNPACKBOOT:-$AOSP/system/tools/mkbootimg/unpack_bootimg.py}
MKDTBOIMG=${MKDTBOIMG:-$AOSP/system/libufdt/utils/src/mkdtboimg.py}
source "$SRC/cats22_build_paths.sh"
DT=$OUT/arch/arm64/boot/dts/vendor-legacy/qcom

test -s "$OUT/.config" || { echo "Missing kernel configuration: $OUT/.config" >&2; exit 1; }
if [[ "$CAT_S22_KERNEL_VARIANT" == user ]]; then
	for option in DEBUG_FS FHANDLE; do
		if ! grep -qx "# CONFIG_${option} is not set" "$OUT/.config" || \
			grep -q "^CONFIG_${option}=" "$OUT/.config"; then
			echo "user packaging requires CONFIG_${option} disabled in $OUT/.config" >&2
			exit 1
		fi
	done
fi

mkdir -p "$DEST"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

python3 "$UNPACKBOOT" --boot_img "$STOCK" --out "$WORK/stock" >/dev/null
python3 "$SRC/prepare_cats22_battery.py" \
	--stock-boot "$STOCK" --base-dtb "$DT/qm215-cats22-base.dtb" \
	--dtc "$OUT/scripts/dtc/dtc" --output "$WORK/base-battery.dtb" \
	--kernel "$OUT/arch/arm64/boot/Image.gz" --kernel-output "$WORK/Image.gz-dtb"
# the stock header fields, as mkbootimg arguments (one per line)
python3 "$UNPACKBOOT" --boot_img "$STOCK" --out "$WORK/stock" \
	--format=mkbootimg -0 > "$WORK/args"

# keep every stock argument except the kernel and dtb
mapfile -d '' ARGS < "$WORK/args"
KEEP=()
for ((i = 0; i < ${#ARGS[@]}; i++)); do
	case "${ARGS[i]}" in
	--kernel|--dtb) i=$((i + 1)) ;;
	*) KEEP+=("${ARGS[i]}") ;;
	esac
done

# The arm64 kernel runs from 0x80080000 and takes about 42 MB with its BSS
# (up to ~0x82800000), across the stock ramdisk (0x81000000), DTB
# (0x81f00000) and tags (0x80000100) addresses, which suit the 9 MB 32-bit
# zImage. Put them above it. A bootloader that forces its own addresses for
# 64-bit kernels ignores these.
python3 "$MKBOOTIMG" "${KEEP[@]}" \
	--tags_offset 0x82c00000 \
	--dtb_offset 0x82e00000 \
	--ramdisk_offset 0x83000000 \
	--kernel "$WORK/Image.gz-dtb" \
	--dtb "$WORK/base-battery.dtb" \
	--output "$DEST/boot.img"

python3 "$MKDTBOIMG" create "$DEST/dtbo.img" --page_size=2048 \
	"$DT/qm215-cats22-overlay.dtbo"

python3 "$UNPACKBOOT" --boot_img "$DEST/boot.img" --out "$WORK/check" | \
	grep -E "header version|kernel_size|ramdisk size|dtb size|load address|command line"
ls -l "$DEST/boot.img" "$DEST/dtbo.img"
sha256sum "$DEST/boot.img" "$DEST/dtbo.img"
