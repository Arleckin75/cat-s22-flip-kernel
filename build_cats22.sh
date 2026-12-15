#!/bin/bash
# Build the CAT S22 Flip kernel: Image.gz, the S22 base DTB and the S22 overlay.
#   CLANG_DIR  clang toolchain directory (default: ../clang next to the tree;
#              we use AOSP's prebuilt clang-r547379)
#   OUT        output directory (default: ../out-<branch>[-user])
#   CAT_S22_KERNEL_VARIANT  userdebug (default) or user (without debugfs)
#   CAT_S22_STOCK_BOOT  owner's V30 boot.img, required for Q2805 calibration
set -euo pipefail
SRC=$(cd "$(dirname "$0")" && pwd)
CAT_S22_STOCK_BOOT=${CAT_S22_STOCK_BOOT:?set CAT_S22_STOCK_BOOT to your stock V30 boot.img}
test -r "$CAT_S22_STOCK_BOOT"
CLANG_DIR=${CLANG_DIR:-$SRC/../clang}
source "$SRC/cats22_build_paths.sh"
export PATH=$CLANG_DIR/bin:$PATH
ARGS=(O="$OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1
      CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi-
      CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy
      OBJDUMP=llvm-objdump STRIP=llvm-strip)
cd "$SRC"
make "${ARGS[@]}" cats22_defconfig
if [[ "$CAT_S22_KERNEL_VARIANT" == user ]]; then
    scripts/config --file "$OUT/.config" --disable DEBUG_FS
    make "${ARGS[@]}" olddefconfig
    if ! grep -qx '# CONFIG_DEBUG_FS is not set' "$OUT/.config"; then
        echo "user kernel must disable CONFIG_DEBUG_FS" >&2
        exit 1
    fi
fi
DT=vendor-legacy/qcom
make -j"$(nproc)" "${ARGS[@]}" Image.gz $DT/qm215-cats22-base.dtb
# Keep CAT's calibration outside git. The generic QM215 profile is for a
# different battery; applying it would also report the wrong full capacity.
python3 "$SRC/prepare_cats22_battery.py" \
    --stock-boot "$CAT_S22_STOCK_BOOT" \
    --base-dtb "$OUT/arch/arm64/boot/dts/$DT/qm215-cats22-base.dtb" \
    --dtc "$OUT/scripts/dtc/dtc" \
    --output "$OUT/arch/arm64/boot/dts/$DT/qm215-cats22-base.dtb" \
    --kernel "$OUT/arch/arm64/boot/Image.gz" \
    --kernel-output "$OUT/arch/arm64/boot/Image.gz-dtb"
# The overlay has no make target outside "make dtbs" (which builds every board):
# preprocess and compile it with the tree's own dtc.
DTS=arch/arm64/boot/dts
cpp -nostdinc -undef -x assembler-with-cpp -I include -I "$DTS" -I "$DTS/$DT" \
    "$DTS/$DT/qm215-cats22-overlay.dts" > "$OUT/$DTS/$DT/qm215-cats22-overlay.dts.tmp"
"$OUT/scripts/dtc/dtc" -q -@ -I dts -O dtb -o "$OUT/$DTS/$DT/qm215-cats22-overlay.dtbo" \
    "$OUT/$DTS/$DT/qm215-cats22-overlay.dts.tmp"
ls -l "$OUT/arch/arm64/boot/Image.gz" "$OUT/arch/arm64/boot/Image.gz-dtb"
ls -l "$OUT/arch/arm64/boot/dts/$DT"/qm215-cats22-base.dtb "$OUT/arch/arm64/boot/dts/$DT"/qm215-cats22-overlay.dtbo
