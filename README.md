# CAT S22 Flip kernel

Kernel sources for the CAT S22 Flip (Qualcomm QM215) used by
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).
CAT/Bullitt never published the device kernel source; both branches start from
community GPL trees. Licensed GPL-2.0 (see `COPYING`).

| Branch | Base | Arch | Purpose |
|---|---|---|---|
| `s22-4.9` | [axelwar716/cat-shit22-kernel](https://github.com/axelwar716/cat-shit22-kernel) `stock-stable-5` (msm89x7-mainline msm-4.9), full history | arm (32-bit) | drop-in for the stock V30 kernel, loads the vendor modules; current Android 16 ROM |
| `s22-4.19` | [ajimsjames/kernel_msm-4.19](https://github.com/ajimsjames/kernel_msm-4.19) `cats22-4.19` at 42b8d6e, on a snapshot of Mi-Thorium kernel_msm-4.19 | arm64 | upstream import, kept as is |
| `develop` | `s22-4.19` + the S22 drivers from `s22-4.9` + our fixes | arm64 | work toward Android 17 (64-bit kernel, BPF JIT) |

Status (2026-12-04): `develop` builds and boots on the S22 into a test
recovery (arm64 AOSP 16); the other branches are imported as published.

## This branch (`develop`)

Built with `build_cats22.sh` (AOSP clang r547379): `Image.gz`, the S22 base
DTB `qm215-cats22-base.dtb` and the overlay `qm215-cats22-overlay.dtbo`;
`mkboot_cats22.sh` packs boot.img (header v2, DTB section) and dtbo.img.

Changes on top of `s22-4.19`: KernelSU and the unsafe workarounds removed
(check_copy_size, do_open_execat, battery temperature rescaling, /dev/fb*
0666), PSI enabled; the vendor DTS, audio/camera techpacks and prima imported
with their sources in the commit messages; from `s22-4.9`: Android switch
class, hall lid sensor, keypad scanning and backlight, aw881xx and aw8155
amplifiers, the SPI cover display, camera flash, wusb3801 Type-C and the
dual_role_usb class. The S22 base DTB follows the stock V30 QM215 DT where
the generic one differs: splash regions, ramoops at 0x91400000, no fstab in
the DT, main panel DSI PHY regulator in LDO mode with the panel vdd from L17
(2.8-3.3 V).

Tested on the phone (recovery, 2026-12-04): boot, adb, eMMC, keypad, touch,
lid sensor, main display and backlight, cover display and backlight (test
pattern on fb2 with the lid closed), ramoops. Not working or not tested yet:
the cover with the Android cover app, camera flash (probe
-22), wusb3801 (deferred), eMMC inline crypto (-19), memshare/sharedmem
(hyp_assign -95), qpnp LEDs (-10), audio, Wi-Fi/BT, camera, charging, a full
Android boot.

## Android side (`aosp/`)

`aosp/` holds the Android device tree that runs on this kernel: product
`aosp_cat_s22a64` (`device/cat/s22a64`, arm64 AOSP 16 with an own vendor from
the Mi-Thorium msm8937 trees), `vendor/cat/lineage-compat`, the build host
scripts and `aosp/docs/S22A64.md` (Russian: `S22A64.ru.md`). See
`aosp/README.md`.

Tested on the phone (2026-12-05, SELinux permissive): full Android boot to
the lock screen, FBE with the stock V30 keymaster 4.0, no out-of-memory
crashes. Not working or not tested yet: mobile network (fixes built, not yet
flashed), audio, sensors, enforcing mode.
