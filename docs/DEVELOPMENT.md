# Kernel development notes

Historical notes collected through December 16, 2026. Dated results below
refer to the tested image of that date; see [README](../README.md) for current
status and build instructions. Older untested/current statements are retained
as part of that record.

## Touch power-down and experiment removal (2026-12-19)

The CHSC driver holds the controller in reset while fb0 is blanked and restores
glove mode afterwards (build #17). The owner checked touch after screen off and
lid close; current draw was not measured. The QSEE diagnostics and Widevine
SMC32 experiment described below are no longer in the source (they remain in
history at `4276c7594`). `CONFIG_MSM_IDLE_STATS` stays enabled.

## CHSC glove mode (2026-12-16)

The I2C device exposes root-writable `glove_mode`. The driver serializes
mailbox changes, masks the touch IRQ during the exchange, sends command 3
with ioctl 0x10 and tag 0xe9, and checks the little-endian 16-bit checksum,
response command and acknowledgement. Short I2C writes and failed responses
return an error; the reported mode changes only after success. No Android
pressure-value workaround or raw I2C access is used.

The Android repository owns the setting, persistent property, init bridge
and SELinux labels. Production user kernel #13 built successfully and was
installed with clean A17 `.15.03`; later super-only `.16.01`–`.16.03` updates
kept that kernel. UI readback confirmed On/Off and On after a reboot.
DEBUG_FS and FHANDLE remain disabled. These checks do not establish actual
sensitivity with gloves or exhaustive touch regression coverage; no gloves
were available. No kernel changes are needed for the later Clock exemption.


# CAT S22 Flip kernel

**English** | [Русский](README.ru.md)

Kernel sources for the CAT S22 Flip (Qualcomm QM215) used by
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).
CAT/Bullitt never published the device kernel source; the work starts from two
community GPL trees. Licensed GPL-2.0 (see `COPYING`).

`main` is the only branch; `s22-4.9` and `s22-4.19` are tags.

| Branch or tag | Base | Arch | Purpose |
|---|---|---|---|
| `s22-4.9` | [axelwar716/cat-shit22-kernel](https://github.com/axelwar716/cat-shit22-kernel) `stock-stable-5` (msm89x7-mainline msm-4.9), full history | arm (32-bit) | drop-in for the stock V30 kernel, loads the vendor modules |
| `s22-4.19` | [ajimsjames/kernel_msm-4.19](https://github.com/ajimsjames/kernel_msm-4.19) `cats22-4.19` at 42b8d6e, on a snapshot of Mi-Thorium kernel_msm-4.19 | arm64 | upstream import, kept as is |
| `main` (default) | `s22-4.19` + the S22 drivers from `s22-4.9` + our fixes | arm64 | work toward Android 17 (64-bit kernel, BPF JIT) |

Status (2026-12-12): the `main` kernel boots arm64 AOSP 17 (product
`aosp_cat_s22a64`) with SELinux enforcing; Android policy is maintained in
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).
Widevine L1 is not working: application loading receives SCM busy and the
plugin falls back to L3. This is separate from the corrected Android ION
access rule. The other branches are imported as published.

### Battery profile correction (2026-12-15, awaiting phone test)

The `.08` image selected the generic QM215 `mlp356477_2800mah` profile,
which declares 4200mAh, and enabled linear voltage SOC. The owner's V30
boot contains Q2805 calibration for 2000mAh; its S22 overlay uses
`qcom,use-reported-soc`. Device history confirms large percentage jumps.
The charge counter is calculated from SOC and capacity, so it is not an
independent measurement of consumption.

The S22 overlay now restores reported SOC. `build_cats22.sh` requires
`CAT_S22_STOCK_BOOT=/path/to/your/V30/boot.img`; `prepare_cats22_battery.py`
reads its QM215 Q2805 profile and replaces only the built base DTB's
battery-data subtree. Calibration is kept in private build output, outside
git. The helper validates the profile and table dimensions and checks every
other DT property, memory reservation and boot CPU after compilation.
`mkboot_cats22.sh` applies the same check using its existing V30 boot input.
No charging-controller limits or kernel executable code change.

Both DTB locations must agree: the v2 boot header and the DTB appended to
Image.gz use the same calibrated Q2805 2000mAh tree. CAT LK uses the header
for installed v2 images and the appended copy for `fastboot boot`.
`build_cats22.sh` now also writes `Image.gz-dtb`; `mkboot_cats22.sh` packs
the calibrated tree in both locations. The gzip executable is preserved
byte for byte; the combined container hash changes with its DTB.
The helper rejects a different non-battery tree or malformed kernel suffix.
Build and pack share `cats22_build_paths.sh`: export the same
`CAT_S22_KERNEL_VARIANT` for both commands. The default `userdebug` output is
`../out-<branch>`; `user` uses `../out-<branch>-user`. An explicit `OUT` is
honored by both. Before packing, the configuration must exist; `user` also
requires DEBUG_FS and FHANDLE disabled. No fallback to another output occurs.
For example, export `CAT_S22_KERNEL_VARIANT=user` before running both scripts,
or provide that assignment to each invocation.
Output/variant tests mock make and image tools; they compile or pack nothing:
`python3 -m unittest discover -s tests -p test_cats22_build_paths.py`.
Run the synthetic checks without a build: `python3 -m unittest discover -s tests -p test_cats22_battery.py`.

Offline comparison and candidate checks are recorded separately. Phone boot,
stable percentages across charging transitions and actual sleep consumption
must still be tested; no battery-life improvement is claimed yet.

### WUSB3801 / Qualcomm USB host follow-up (2026-12-14)

The production user kernel builds with unchanged configuration and base DTB.
The original probe left its IRQ disabled through IRQ_NOAUTOEN; enabling it on
both successful exits restored interrupts and Type-C role reporting on `.05`.
A physical flash-drive retest still failed: IRQ 4 to 14 and host/source role
reports, but no USB device enumeration. The existing microSD is separate.
The owner confirms a Lenovo USB-C hub worked on this CAT under V30 without
external power; restoring that behavior is the target.

The next fix publishes WUSB3801 EXTCON_USB_HOST from real attach/detach state.
The overlay keeps pm8916_chg as the VBUS provider and selects WUSB3801 as the
separate host-ID provider. USB PHY registration preserves EPROBE_DEFER for that
provider, and msm_otg reads initial host state from the correct provider.
No speculative power GPIO or regulator mapping is added. Real overlay
application and compilation pass. The owner-approved `.06` boot + dtbo + super
installation preserves data; actual boot and standard smoke pass with Enforcing
and RUNNING_UNLOCKED. PC device/sink mode works and the IRQ fires. Android's
separate CAT-only role capability guard is in the ROM repository. The physical
Lenovo hub / flash-drive retest still failed: the host root hub starts, but no
external drive enumerates. Coupled-role reporting remained correct.

The standard Android bugreport exposes a runtime PM warning: usb1's parent
msm_hsusb_host is not active. The real V30 EHCI probe sets runtime PM active;
the imported 4.19 file never did. A minimal follow-up sets it active before
publishing the OTG host bus and restores suspended state on registration
failure. The user kernel builds with unchanged configuration, base DTB and
overlay. A boot-only diagnostic uses the exact installed `.06` template;
byte-identical template roundtrip and full VINTF pass. With new explicit owner
approval, this boot-only diagnostic was installed on the `.06` system. Actual
uname-v matches kernel #12 (December 14, 04:18:38 UTC); boot and standard smoke
pass with Enforcing and RUNNING_UNLOCKED. The physical retest still failed:
the drive does not open, num_connects stays zero and no external USB disk is
reported (the installed microSD is separate). At the owner's request, OTG work
is paused and the current .06 system plus kernel #12 are retained. Captured
logs and the new kernel bugreport are preserved; further report analysis is
deferred. The dummy VBUS regulator warning is recorded, not treated as a
measured voltage.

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


### Widevine SMC32 experiment (tested 2026-12-12)

The owner-approved arm64 boot enables `qseecom.widevine_smc32=1`. The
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
kernel retains arm64 Image magic. The phone test passed boot/smoke but did not fix L1: APP_START still returns
-EBUSY and DRM falls back to L3. That experiment used boot `567fe61d…`; the later VINTF image is below.

### Production `user` kernel

`CAT_S22_KERNEL_VARIANT=user bash build_cats22.sh` disables `DEBUG_FS`
after the diagnostic defconfig and resolves its dependencies with
`olddefconfig`. Dependent TrustZone/debugfs diagnostics are disabled too;
the Android user matrix requires debugfs to be disabled. The default remains
`userdebug`. The default user output is `../out-<branch>-user`; explicit `OUT`
can reuse an existing build directory. Compilation and full VINTF passed
using the configuration extracted from the signed boot image. Signed boot
and recovery have identical kernels and unchanged DTBs. Fresh complete V30
restoration followed by clean signed A17 user boot and standard smoke passed:
Enforcing, shell UID 2000, no debugfs. Telephony is untested without a SIM.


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
`s22-4.9` tag does not have it: it was dropped in f3edc8723 (it stays in the upstream history
that tag includes).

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

## Widevine SMC32 phone test (2026-12-12)

With explicit owner approval, only boot image `567fe61d…` was flashed;
the animation/performance super `5a944491…` and userdata were preserved.
The phone booted, user 0 was RUNNING_UNLOCKED, SELinux Enforcing, and the
standard smoke test passed (no SIM; telephony skipped). Readback matched
the complete candidate boot hash and the opt-in flag was present.

**L1 is still not working.** MediaDrm reports L3. Both original V30 ARM32
and installed ARM64 QSEE loader probes return -1/errno 22; the kernel logs
actual SMC32 APP_START, raw SCM -12 and mapped -EBUSY, matching the prior
SMC64 failure. This experiment did not fix the load failure.

A private process-local ioctl trace captured only the Widevine firmware
load buffers. The V30 and donor buffers are identical (406,693 bytes,
SHA256 `8258f901ce3691c4f6757c990e158b8cc1843efb3be21ac1bfed0d16e5b8c923`),
with the same MDT length and ELF64 app architecture. This rules out a
32/64 userspace difference in those captured bytes; it does not prove
kernel cache coherency or firmware access to the mapped physical memory.
No provision/license operation was requested by the probes. The initial
ARM32 tracing helper recursed into itself and crashed its own process;
a corrected explicit-libc symbol lookup captured the buffer successfully.
The ROM processes stayed up, but the diagnostic crash remains in logs.

The 4.9 comparison tree is a community reference, not CAT-published source.
Its APP_START argument layout matches the existing path. The current kernel
uses dma-buf cache handling instead of the old ION cache ioctl; its role
in this failure is unproven. No follow-up kernel/config change was made.
The Widevine test used `567fe61d…`; current VINTF validation is below.

## Strict kernel VINTF (2026-12-12, tested)

Both inherited CONFIG_FHANDLE=y assignments are disabled to meet the AOSP
Android-12 / 4.19 kernel requirements; EXPORTFS stays enabled. The config
extracted from the actual kernel differs only at FHANDLE. Existing
userfaultfd and MREMAP_DONTUNMAP backports remain functional on the phone.
The Android repository restores licensed AOSP device-FCM-4 / kernel-FCM-6
legacy support and preserves the accepted GC profile explicitly.

Boot `f4bdc83026a69a9b416a1824d6f846905a554af3a2abe435dce5fbcff5927ca5`
was flashed with matching super `b70fe978…`, preserving ramdisk/DTB/cmdline
and userdata. Full checkvintf with actual installed XML/APEX metadata and
/proc/config.gz returns 0/COMPATIBLE; the old FHANDLE=y config returns 65.
Boot hash readback, Enforcing, RUNNING_UNLOCKED, smoke and native GC feature
checks pass. No CTS/VTS certification claim. Widevine L1 remains unresolved.
See the Android repository's docs/AOSP17.md for implementation and limits.
