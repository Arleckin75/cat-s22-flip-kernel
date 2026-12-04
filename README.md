# CAT S22 Flip kernel

Kernel sources for the CAT S22 Flip (Qualcomm QM215) used by
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).
CAT/Bullitt never published the device kernel source; both branches start from
community GPL trees. Licensed GPL-2.0 (see `COPYING`).

| Branch | Base | Arch | Purpose |
|---|---|---|---|
| `s22-4.9` | [axelwar716/cat-shit22-kernel](https://github.com/axelwar716/cat-shit22-kernel) `stock-stable-5` (msm89x7-mainline msm-4.9), full history | arm (32-bit) | drop-in for the stock V30 kernel, loads the vendor modules; current Android 16 ROM |
| `s22-4.19` | [ajimsjames/kernel_msm-4.19](https://github.com/ajimsjames/kernel_msm-4.19) `cats22-4.19` at 42b8d6e, on a snapshot of Mi-Thorium kernel_msm-4.19 | arm64 | work toward Android 17 (64-bit kernel, BPF JIT) |

Status (2026-12-04): imported as published upstream, nothing built or tested
here yet.

## This branch

Upstream as of 2026-12-02. Missing for this device: lid (hall) driver,
aw881xx speaker amp (aw8896 is included, not our chip), aw8155 HAC amp,
wusb3801 Type-C, keypad backlight; vendor audio modules do not load on 4.19.
To remove before any release: KernelSU (CONFIG_KSU), /dev/fb* mode 0666, the
check_copy_size and do_open_execat changes, battery temperature rescaling,
and selinux=permissive buildvariant=eng in scripts_build/build_boot_img.sh.
