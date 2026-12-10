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

Status (2026-12-10): the `main` kernel boots arm64 AOSP 17 (product
`aosp_cat_s22a64`) with SELinux enforcing; Android policy is maintained in
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).
Widevine L1 is not working: application loading receives SCM busy and the
plugin falls back to L3. This is separate from the corrected Android ION
access rule. The other branches are imported as published.

### QSEE diagnostics (tested on the phone)

The QSEE instrumentation adds `qseecom.scm_diag=1`, disabled by default.
It logs application-load sizes, scatterlist metadata and SCM results without
buffer contents or physical addresses. Once per boot it queries INFO call
availability for full SMC32/SMC64 IDs; older firmware may not report Trusted
OS availability reliably. It does not change the load ABI or retries, and
does not issue an alternate APP_START. Incremental compilation and boot
packaging passed. Packaging preserves the installed AOSP 17 ramdisk, DTB
and header fields, adding only the diagnostic kernel and command-line flag.
The owner-approved boot passed the standard smoke test with enforcing,
`RUNNING_UNLOCKED`, and a matching read-back hash. The Widevine buffer has
one segment, equal DMA/physical addresses and no address above 4 GiB. INFO
reports both SMC32 and SMC64 APP_START/LOOKUP IDs available; this does not
prove that either application-load path works. APP_START still receives raw
SCM busy (-12, mapped to -EBUSY), and Widevine falls back to L3. This is
instrumentation, not an L1 fix. An additional Wi-Fi check initially caught
Android disconnecting for a country-code update to BG; connectivity returned
after a scan/wake, and three checks over ten seconds passed. Network settings
were preserved; recovery while asleep was not established.


### TrustZone log build (tested on the phone)

The diagnostic boot enables `DEBUG_FS` and `MSM_TZ_LOG`, including
Kconfig-selected block/Bluetooth debugfs and Qualcomm idle statistics. It
retains QSEE instrumentation and does not change application-load ABI,
SELinux policy, ramdisk or DTB. Compilation, packaging and phone read-back
hash checks passed. The owner-approved boot passed the standard smoke test,
real Messaging launch and connected Wi-Fi checks with enforcing and
`RUNNING_UNLOCKED`. The TZ driver probes successfully and its diagnostic
header is readable. An early ADB stream ended with code 255 and left a reader;
that exact process was identified and stopped. A second boot without flashing
then reproduced the Widevine failure with no competing readers. Bounded
QSEE/TZ log reads returned no data, so these captures did not reveal the cause.
Widevine still falls back to L3. Secure captures stay private. Manual camera,
cover, audio and offline-charger checks were not repeated on this build.

A read-only comparison confirmed that all 15 installed `widevine`/`cmnlib64`
firmware files match V30. The current userspace Widevine/OEMCrypto/QSEE API
binaries are arm64 Mi-Thorium components; the V30 DRM service and QSEE API
are 32-bit. A recursive filesystem-name search found no separate
`liboemcrypto.so` in the V30 vendor, system or product images (archive
contents were not searched). Factory Widevine L1 was never verified, so L1
support is not an established baseline and is not promised by this work.


### Pending Widevine SMC32 experiment

A separate, unflashed arm64 boot enables `qseecom.widevine_smc32=1`. The
parameter is disabled by default and selects SMC32 only for APP_START of the
exact application name `widevine`. Other applications and commands retain
the negotiated transport; no global SCM version changes or second-ABI retry
are introduced. The explicit SCM API rejects more than four register
arguments or values above 32 bits instead of truncating them. Both QSEE
bus-scaling retry paths retain their lock/retry behavior.

Twenty-one host scenarios using the actual function bodies with mocked
hardware passed, covering default transport, name isolation, bounds and
retries. Kernel compilation and boot packaging passed; the config, ramdisk
and DTB are unchanged, with the new boot parameter added. The decompressed
kernel retains arm64 Image magic. This is not a confirmed L1 fix and has not
been tested on the phone. The existing TZ-log boot remains installed.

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
