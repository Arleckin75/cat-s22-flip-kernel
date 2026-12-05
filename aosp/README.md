# aosp/: Android side of the 64-bit S22 build

The Android device tree that uses this kernel: product `aosp_cat_s22a64`
(arm64 AOSP 16 with an own vendor from the Mi-Thorium msm8937 trees). Kept
here, next to the kernel it is made for, and not in the public ROM repository
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).

| Path | Goes to (in the Android tree) |
| --- | --- |
| `device/cat/s22a64/` | `device/cat/s22a64/` |
| `vendor/cat/lineage-compat/` | `vendor/cat/lineage-compat/` |
| `host-scripts/` | `~/scripts/` on the build host: the build script, the scripts that put the dependencies into the tree and fix them up, and their lists (`s22a64_drop_prebuilts.txt`, `s22a64_ignore.txt`) |
| `docs/S22A64.md`, `docs/S22A64.ru.md` | description, state, dependencies (English, Russian) |

Stock CAT files (`device/cat/s22a64/keymaster/*` except `Android.bp` and
`manifest.xml`) and the kernel images in `device/cat/s22a64/prebuilt/` are
never committed (see `.gitignore`).
