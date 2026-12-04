#!/bin/bash
# Build the CAT S22 Flip kernel: Image.gz, qm215.dtb and the S22 overlay.
#   CLANG_DIR  clang toolchain directory (default: ../clang next to the tree;
#              we use AOSP's prebuilt clang-r547379)
#   OUT        output directory (default: ../out-<branch>)
set -euo pipefail
SRC=$(cd "$(dirname "$0")" && pwd)
CLANG_DIR=${CLANG_DIR:-$SRC/../clang}
OUT=${OUT:-$SRC/../out-$(git -C "$SRC" branch --show-current)}
export PATH=$CLANG_DIR/bin:$PATH
ARGS=(O="$OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1
      CROSS_COMPILE=aarch64-linux-gnu- CROSS_COMPILE_ARM32=arm-linux-gnueabi-
      CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy
      OBJDUMP=llvm-objdump STRIP=llvm-strip)
cd "$SRC"
make "${ARGS[@]}" cats22_defconfig
DT=vendor-legacy/qcom
make -j"$(nproc)" "${ARGS[@]}" Image.gz $DT/qm215.dtb $DT/qm215-cats22-overlay.dtbo
ls -l "$OUT/arch/arm64/boot/Image.gz"
ls -l "$OUT/arch/arm64/boot/dts/$DT"/qm215.dtb "$OUT/arch/arm64/boot/dts/$DT"/qm215-cats22-overlay.dtbo
