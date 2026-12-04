#!/bin/bash
# Build the CAT S22 Flip kernel (Image.gz + device tree blobs).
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
make -j"$(nproc)" "${ARGS[@]}" Image.gz dtbs
ls -l "$OUT/arch/arm64/boot/Image.gz"
find "$OUT/arch/arm64/boot/dts" -name "qm215-cats22*.dtb*" -exec ls -l {} +
