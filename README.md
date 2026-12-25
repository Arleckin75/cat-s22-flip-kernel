# CAT S22 Flip kernel

**English** · [Русский](README.ru.md)

A community kernel for the CAT S22 Flip (Qualcomm QM215). The active `main`
branch runs the [64-bit Android 17 port](https://github.com/Arleckin75/cat-s22-flip-aosp-go)
on Linux 4.19.325. Android device configuration and compatibility patches
are maintained in that separate repository.

## Branches

| Branch | Base | Purpose |
| --- | --- | --- |
| `main` | `s22-4.19`, S22 drivers from `s22-4.9`, project fixes | Active arm64 development for A17 |

Earlier trees are kept as tags, not branches:

| Tag | Base | Contents |
| --- | --- | --- |
| [`s22-4.19`](https://github.com/Arleckin75/cat-s22-flip-kernel/tree/s22-4.19) | [ajimsjames/kernel_msm-4.19](https://github.com/ajimsjames/kernel_msm-4.19), `cats22-4.19` at `42b8d6e` | Preserved community import based on Mi-Thorium |
| [`s22-4.9`](https://github.com/Arleckin75/cat-s22-flip-kernel/tree/s22-4.9) | [axelwar716/cat-shit22-kernel](https://github.com/axelwar716/cat-shit22-kernel), `stock-stable-5` | 32-bit stock-compatible kernel for the older ROM |

These trees come from community sources, not an official CAT/Bullitt source
release. Imports retain their source history and license notices.

## Status

The kernel boots A17 with SELinux Enforcing. Phone checks have covered the
displays, keypad, lid sensor, Wi-Fi, audio, Bluetooth music playback, cameras,
CPU frequency scaling and charging. The A17 `.15.02` system also passed
A1 Bulgaria LTE, incoming/outgoing VoLTE and SMS tests with kernel #12.
Detailed results and build dates are in the
[Android test notes](https://github.com/Arleckin75/cat-s22-flip-aosp-go/blob/develop/docs/AOSP17.md).

Kernel #13 includes CHSC firmware glove-mode control. Android UI readback
confirmed acknowledged On/Off changes and On persistence across a reboot.
The production user kernel is installed on the owner's A17 phone, including
the `.16.03` system. Real glove sensitivity remains untested because no
gloves were available. See the [driver validation notes](docs/DEVELOPMENT.md#chsc-glove-mode-2026-12-16).

The touch controller is held in reset while the inner screen is blanked
(build #17, 2026-12-19). On the owner's phone touch works after the screen is
turned off and after the lid is closed; the current saving was not measured.

A tester reported the `78db000.usb` wakeup source held for the whole idle
period, with no cable attached, until a reboot. Kernel #15 asks runtime PM to
suspend the PHY again after a cable disconnect and drops the host role when a
WUSB3801 read fails. On the owner's phone it boots, charges and sleeps; the
tester's hang was not reproduced, so the fix for it is unconfirmed.

USB OTG still fails to enumerate a flash drive, and Widevine falls back to
L3. Both investigations are paused. Passing the legacy-device VINTF checks
does not imply Android 17 certification.

The latest battery correction restores the V30 Q2805 **2000 mAh** profile
and reported state of charge. The header DTB and the copy appended to the
kernel now contain the same calibration. Image checks passed; charge
reporting and battery life with the corrected profile still need phone
testing. This correction preserves the kernel executable.

## Build

Use Linux, Python 3, the usual kernel build dependencies, AOSP clang
`r547379`, and your own stock V30 `boot.img`. The stock image supplies battery
calibration and packaging inputs; keep it outside this repository.

```sh
export CLANG_DIR=/path/to/clang-r547379
export CAT_S22_STOCK_BOOT=/path/to/V30/boot.img
export CAT_S22_KERNEL_VARIANT=user
export AOSP=/path/to/aosp
bash build_cats22.sh
bash mkboot_cats22.sh "$CAT_S22_STOCK_BOOT" /path/to/output-images
```

`AOSP` must contain `system/tools/mkbootimg` and `system/libufdt`.
The default variant is `userdebug`; `user` disables debugfs. Use the same
variant for both commands. Their default output directories are
`../out-<branch>` and `../out-<branch>-user`; an explicit `OUT` overrides both.
User packaging refuses configurations with DEBUG_FS or FHANDLE enabled.

The build produces `Image.gz`, `Image.gz-dtb`, the S22 base DTB and overlay.
Packaging produces `boot.img` and `dtbo.img`; it does not flash the phone.
`prepare_cats22_battery.py` copies only the Q2805 battery subtree from your
V30 image and checks that the rest of the compiled DTB is unchanged.
No stock calibration table is committed here.

Run the battery and build-path tests without compiling a kernel:

```sh
python3 -m unittest discover -s tests -p 'test_cats22_*.py'
```

## Changes from s22-4.19

- Removed KernelSU and unsafe access/copy-check workarounds.
- Ported S22 keypad, lid, backlight, cover display and audio amplifier support
  from the 4.9 tree by [axelwar716](https://github.com/axelwar716/cat-shit22-kernel); imported the camera/audio techpacks and prima Wi-Fi.
- Added the QM215 CPU speed-bin plan, GPU bus scaling and S22 device trees.
- Fixed camera flash selection and camera PM QoS cleanup.
- Added A17 kernel compatibility work, including userfaultfd support and
  release configuration checks.
- Restored Type-C interrupts and host-role reporting; OTG device enumeration
  remains unresolved.
- Let the USB PHY suspend again after a cable disconnect, and drop the
  WUSB3801 host role when the controller cannot be read.
- Power the CHSC touch controller down while the inner screen is blanked.
- Removed the QSEE diagnostics and Widevine SMC32 experiment, which did not
  make L1 work; its test records stay in the development notes.
- Replaced Qualcomm's QRD-215 battery thermistor table, which reads high above
  about 30 C, with CAT's table from the stock V30 kernel (found by
  [axelwar716](https://github.com/axelwar716/cat-shit22-kernel)), and returned the
  charging warm limit from 60 C to the stock 45 C. The table is in `boot`, the
  limit in `dtbo`: flash both together. Readings above 30 C and charging are not
  verified yet.
- Added private V30 battery-profile extraction and shared build/pack output
  selection.

Import revisions, earlier experiments and test records are preserved in
[development notes](docs/DEVELOPMENT.md).

## Licenses and stock dependencies

The kernel, imported device trees, techpacks and S22 driver ports use GPL-2.0;
see [COPYING](COPYING) and individual file headers. Prima retains its
Qualcomm Atheros ISC-style license notices.

The phone still supplies its stock bootloader, TrustZone, RPM/SBL, modem,
DSP and persist partitions. Device-tree hardware values derive from V30;
the build reads battery calibration from the owner's V30 image. Stock images,
firmware and module-signing certificates are not included in this source tree.
Android's additional vendor dependencies are documented in the
[ROM repository](https://github.com/Arleckin75/cat-s22-flip-aosp-go/blob/develop/docs/S22A64.md).
