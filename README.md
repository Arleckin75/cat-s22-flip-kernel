# CAT S22 Flip kernel

**English** | [Русский](README.ru.md)

Kernel sources for the CAT S22 Flip (Qualcomm QM215) used by
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).
CAT/Bullitt never published the device kernel source; both branches start from
community GPL trees. Licensed GPL-2.0 (see `COPYING`).

| Branch | Base | Arch | Purpose |
|---|---|---|---|
| `s22-4.9` | [axelwar716/cat-shit22-kernel](https://github.com/axelwar716/cat-shit22-kernel) `stock-stable-5` (msm89x7-mainline msm-4.9), full history | arm (32-bit) | drop-in for the stock V30 kernel, loads the vendor modules; current Android 16 ROM |
| `s22-4.19` | [ajimsjames/kernel_msm-4.19](https://github.com/ajimsjames/kernel_msm-4.19) `cats22-4.19` at 42b8d6e, on a snapshot of Mi-Thorium kernel_msm-4.19 | arm64 | upstream import, kept as is |
| `main` (default) | `s22-4.19` + the S22 drivers from `s22-4.9` + our fixes, and `aosp/` (the Android side of the 64-bit build) | arm64 | work toward Android 17 (64-bit kernel, BPF JIT) |

Status (2026-12-05): `main` boots arm64 AOSP 16 (product `aosp_cat_s22a64`,
see `aosp/`) to the lock screen with SELinux permissive; the other branches
are imported as published.

## This branch (`main`)

Built with `build_cats22.sh` (AOSP clang r547379): `Image.gz`, the S22 base
DTB `qm215-cats22-base.dtb` and the overlay `qm215-cats22-overlay.dtbo`;
`mkboot_cats22.sh` packs boot.img (header v2, DTB section) and dtbo.img.

Tested on the phone: boot, adb, eMMC, keypad, touch, lid sensor, main display
and backlight, cover display and backlight (test pattern on fb2 with the lid
closed), ramoops (recovery, 2026-12-04); full Android boot to the lock screen,
FBE `/data` with the stock keymaster, Wi-Fi (pronto, built into the kernel:
connects to a 2.4 GHz WPA2 network) (2026-12-05). Not working or not tested
yet: the cover with the Android cover app, camera flash (probe -22), wusb3801
(deferred), eMMC inline crypto (-19), memshare/sharedmem (hyp_assign -95),
qpnp LEDs (-10), audio, Bluetooth, camera, charging, mobile network.

Kernel builds that are shared get a tag on the commit they are built from,
with the image hashes in the tag message: `s22a64-kernel-2026-12-05`
(4.19.325-cip136-st20cats22flip-g180d96ffc63a, boots Android on the phone).

## Changes on top of `s22-4.19`

Each change is one commit; imports name their source and commit in the
commit message.

| Area | Change |
| --- | --- |
| Clean-up | KernelSU removed; unsafe workarounds reverted (check_copy_size, do_open_execat, battery temperature rescaling, `/dev/fb*` 0666); PSI kept enabled; no VT, framebuffer console or ACM gadget |
| Imports | device tree `kernel_devicetree_msm-4.19` (ajimsjames, f308016e) into `arch/arm64/boot/dts/vendor-legacy`; audio techpack (Mi-Thorium, 625b3e5d); camera techpacks (Mi-Thorium, a7241366 and 1f56a74e); Wi-Fi driver prima (Mi-Thorium, 7fbe512f) into `drivers/staging/prima`; Xiaomi DTS subdirectories dropped |
| From `s22-4.9` | Android switch class; hall lid sensor (`SW_LID`); keypad scanning and debounce, input device name; GPIO keypad backlight; aw881xx speaker PA and AW8155 hearing-aid coil control (instead of aw8896); speaker PA and HAC control in the msm8952 machine driver; SPI cover display (fbdev) adapted to the 4.19 mdss API, backlight follows the level, restored when the panel turns on; camera flash torch (FL_EN only); `dual_role_usb` class; wusb3801 Type-C controller |
| Battery | `ACC_IBAT_ROWS` 4 → 6 for the S22 battery profile |
| Device tree | S22 base DTB with the labels the overlay needs; stock V30 values: splash regions, ramoops at 0x91400000, no fstab in the DT, main panel DSI PHY regulator in LDO mode with panel vdd from L17 (2.8–3.3 V); overlay with the aw881xx PA, built with the tree dtc |
| Build | `build_cats22.sh` (portable, S22 device trees only), `mkboot_cats22.sh` (boot.img header v2 and dtbo.img, addresses above the arm64 kernel) |
| Android side | `aosp/`: device tree `device/cat/s22a64`, `vendor/cat/lineage-compat`, build host scripts, `aosp/docs/S22A64.md` (see `aosp/README.md`) |

## Licenses

| Part | License |
| --- | --- |
| Kernel, including the imported device tree, techpacks and the S22 drivers from `s22-4.9` | GPL-2.0 (`COPYING`, SPDX headers in the files) |
| Wi-Fi driver prima (`drivers/staging/prima`) | as stated in its files (Qualcomm Atheros ISC-style permission notice) |
| `aosp/` files written for this project | Apache-2.0 (SPDX headers) |
| `aosp/device/cat/s22a64/device.mk`, `vendor/cat/lineage-compat/mkdir*` | Apache-2.0, adapted from LineageOS / Mi-Thorium (headers kept) |

CAT's V30 module-signing certificate is not in this repository: the
`s22-4.9` branch dropped it in f3edc8723 (it stays in the upstream history
that branch imports). The 64-bit build depends on the proprietary parts
listed below; none of them is in this repository.

## Still taken from stock V30 (for the 64-bit build)

| What | Where it comes from |
| --- | --- |
| Keymaster 4.0 and gatekeeper HALs, 32-bit: `android.hardware.keymaster@4.0-service-qti`, `android.hardware.gatekeeper@1.0-service-qti` (+ their `.rc`), `android.hardware.gatekeeper@1.0-impl-qti.so`, `gatekeeper.msm8937.so`, `libqtikeymaster4.so`, `libkeymasterdeviceutils.so`, `libkeymasterutils.so`, `libqcbor.so`, `libQSEEComAPI.so` | copied from the builder's own V30 `vendor` at build time (`aosp/host-scripts/s22a64_install_stock_km.sh`), never committed; the Mi-Thorium ones do not work with the S22 trusted OS |
| Bootloader, TrustZone and its apps (incl. the `keymaster` partition), RPM, SBL, modem firmware (`modem`), DSP, `persist` | left on the phone unchanged; nothing of the 64-bit build replaces them |
| Values in the S22 device tree (splash regions, ramoops, panel regulator) | read from the stock V30 DT; no stock files |

Not from stock, but proprietary as well: the Qualcomm/Xiaomi `vendor` blobs
from Mi-Thorium (`vendor/xiaomi/mithorium-common*`) and the Adreno 308
microcode (`vendor/xiaomi/Mi8937`), put into the Android tree on the build
host only.
