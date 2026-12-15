# SPDX-License-Identifier: GPL-2.0-only
# Sourced by the S22 build and pack scripts after SRC is established.
CAT_S22_KERNEL_VARIANT=${CAT_S22_KERNEL_VARIANT:-userdebug}
case "$CAT_S22_KERNEL_VARIANT" in
    userdebug) CAT_S22_OUT_SUFFIX= ;;
    user) CAT_S22_OUT_SUFFIX=-user ;;
    *) echo "Unsupported CAT_S22_KERNEL_VARIANT: $CAT_S22_KERNEL_VARIANT" >&2; exit 2 ;;
esac
OUT=${OUT:-$SRC/../out-$(git -C "$SRC" branch --show-current)$CAT_S22_OUT_SUFFIX}
