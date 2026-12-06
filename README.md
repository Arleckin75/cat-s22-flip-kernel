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
| `main` (default) | `s22-4.19` + the S22 drivers from `s22-4.9` + our fixes | arm64 | work toward Android 17 (64-bit kernel, BPF JIT) |

Status (2026-12-05): `main` boots arm64 AOSP 16 (product `aosp_cat_s22a64`,
the 64-bit ROM in progress in [cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go), `device/cat/s22a64`) to the lock screen with SELinux permissive; the other branches
are imported as published.

## This branch (`main`)

Built with `build_cats22.sh` (AOSP clang r547379): `Image.gz`, the S22 base
DTB `qm215-cats22-base.dtb` and the overlay `qm215-cats22-overlay.dtbo`;
`mkboot_cats22.sh` packs boot.img (header v2, DTB section) and dtbo.img.

Tested on the phone: boot, adb, eMMC, keypad, touch, lid sensor, main display
and backlight, cover display and backlight (test pattern on fb2 with the lid
closed), ramoops (recovery, 2026-12-04); full Android boot to the lock screen,
FBE `/data` with the stock keymaster, Wi-Fi (pronto, built into the kernel:
connects to a 2.4 GHz WPA2 network), loudspeaker through the aw881xx PA,
main microphone, Bluetooth A2DP audio, charging (2026-12-05); CPU frequency
scaling 960–1305.6 MHz (schedutil), GPU bus scaling (gpubw_mon), both cameras
with photos and the camera flash (torch and flash photo) (2026-12-05). Not
working or not tested yet: the cover with the Android cover app, wusb3801
(deferred), eMMC inline crypto (-19), memshare/sharedmem (hyp_assign -95),
qpnp LEDs (-10), earpiece and calls, video recording and autofocus, mobile
network.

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
| From `s22-4.9` | Android switch class; hall lid sensor (`SW_LID`); keypad scanning and debounce, input device name; GPIO keypad backlight; aw881xx speaker PA and AW8155 hearing-aid coil control (instead of aw8896); speaker PA (codec of the quinary MI2S link named in the device tree, in both msm8952 machine drivers) and HAC control in the msm8952 machine driver; SPI cover display (fbdev) adapted to the 4.19 mdss API, backlight follows the level, restored when the panel turns on; camera flash torch (FL_EN only); `dual_role_usb` class; wusb3801 Type-C controller |
| Battery | `ACC_IBAT_ROWS` 4 → 6 for the S22 battery profile |
| CPU frequency | the CPU clock driver failed to probe (no table for the S22's speed bin 2), so cpufreq never started: the base DTB adds the speed bin 2 plan (960–1305.6 MHz, the stock V30 frequencies, corners from the CPR map), and `clk-cpu-sdm_legacy` falls back to the speed bin 0 table when a bin has none |
| GPU | an OPP table of the QM215 GPU frequencies on `kgsl-busmon` in the base DTB, which 4.19 kgsl needs to start GPU bus scaling (it logged "Bus scaling not enabled") |
| Camera flash | `qcom,qm215-gpio-flash` nodes are always GPIO flashes: their device trees give `qcom,flash-type = <2>` (GPIO as 4.9 read it), which 4.19 mapped to I2C, so the flash probe failed with -22 |
| Camera PM QoS | `msm_pm_qos_remove_request()` in the camera_v2 driver did not clear `qos_add_request_done`, so the next camera open skipped adding the request and `pm_qos_update_request()` hit a removed one (kernel WARN "called for unknown object" on every reopen); the flag is now cleared when the request is removed |
| Device tree | S22 base DTB with the labels the overlay needs; stock V30 values: splash regions, ramoops at 0x91400000, no fstab in the DT, main panel DSI PHY regulator in LDO mode with panel vdd from L17 (2.8–3.3 V); overlay with the aw881xx PA, built with the tree dtc |
| Build | `build_cats22.sh` (portable, S22 device trees only), `mkboot_cats22.sh` (boot.img header v2 and dtbo.img, addresses above the arm64 kernel) |

## Licenses

| Part | License |
| --- | --- |
| Kernel, including the imported device tree, techpacks and the S22 drivers from `s22-4.9` | GPL-2.0 (`COPYING`, SPDX headers in the files) |
| Wi-Fi driver prima (`drivers/staging/prima`) | as stated in its files (Qualcomm Atheros ISC-style permission notice) |

CAT's V30 module-signing certificate is not in this repository: the
`s22-4.9` branch dropped it in f3edc8723 (it stays in the upstream history
that branch imports).

The Android side of the 64-bit build (`device/cat/s22a64`,
`vendor/cat/lineage-compat`, build host scripts, `docs/S22A64.md`) moved to
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go) on 2026-12-05 (it was `aosp/` here up to
306c7b10b). What it takes from stock V30 and from Mi-Thorium (keymaster and
gatekeeper HALs, Qualcomm/Xiaomi `vendor` blobs) is listed in its
`docs/S22A64.md`.

## Still taken from stock V30 (by this kernel)

| What | Where it comes from |
| --- | --- |
| Bootloader, TrustZone and its apps (incl. the `keymaster` partition), RPM, SBL, modem firmware (`modem`), DSP, `persist` | left on the phone unchanged; the kernel uses them (modem, DSP and Wi-Fi firmware are loaded from the phone's partitions) |
| Values in the S22 device tree (splash regions, ramoops, panel regulator, CPU frequency plan) | read from the stock V30 DT; no stock files |
