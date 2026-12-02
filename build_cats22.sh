#!/bin/bash
set -e

CLANG_DIR=/home/aju/Android_Dev/toolchains/clang-r547379
GCC64_DIR=/home/aju/Android_Dev/toolchains/aarch64-linux-android-4.9
GCC32_DIR=/home/aju/Android_Dev/toolchains/arm-linux-androideabi-4.9

export PATH=$CLANG_DIR/bin:$GCC64_DIR/bin:$GCC32_DIR/bin:$PATH

ARGS=(
    ARCH=arm64
    CC=clang
    CLANG_TRIPLE=aarch64-linux-gnu-
    CROSS_COMPILE=aarch64-linux-android-
    CROSS_COMPILE_ARM32=arm-linux-androideabi-
    LD=ld.lld
    AR=llvm-ar
    NM=llvm-nm
    OBJCOPY=llvm-objcopy
    OBJDUMP=llvm-objdump
    STRIP=llvm-strip
    DTC_EXT=/usr/bin/dtc
)

cd /home/aju/Android_Dev/kernel_msm-4.19

# Ensure CC=clang is passed to make so it detects clang instead of gcc 4.9
make "${ARGS[@]}" cats22_defconfig
make "${ARGS[@]}" olddefconfig
make -j$(nproc) "${ARGS[@]}" Image.gz
/usr/bin/dtc -@ -I dts -O dtb -o arch/arm64/boot/dts/vendor-legacy/qcom/qm215-cats22.dtb arch/arm64/boot/dts/vendor-legacy/qcom/qm215-cats22.dts
