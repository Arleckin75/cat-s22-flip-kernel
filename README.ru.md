# Ядро CAT S22 Flip

[English](README.md) | **Русский**

Исходники ядра для CAT S22 Flip (Qualcomm QM215), которое используется в
[cat-s22-flip-aosp-go](https://github.com/Arleckin75/cat-s22-flip-aosp-go).
CAT/Bullitt так и не опубликовали исходники ядра телефона; обе ветки начинаются
с деревьев сообщества под GPL. Лицензия GPL-2.0 (см. `COPYING`). Этот файл —
перевод [README.md](README.md); если они расходятся, верен английский.

| Ветка | Основа | Архитектура | Назначение |
|---|---|---|---|
| `s22-4.9` | [axelwar716/cat-shit22-kernel](https://github.com/axelwar716/cat-shit22-kernel) `stock-stable-5` (msm89x7-mainline msm-4.9), с полной историей | arm (32 бита) | замена стокового ядра V30, загружает модули vendor; текущая прошивка Android 16 |
| `s22-4.19` | [ajimsjames/kernel_msm-4.19](https://github.com/ajimsjames/kernel_msm-4.19) `cats22-4.19` на 42b8d6e, поверх снимка Mi-Thorium kernel_msm-4.19 | arm64 | импорт как есть |
| `main` (основная) | `s22-4.19` + драйверы S22 из `s22-4.9` + наши исправления, и `aosp/` (Android-часть 64-битной сборки) | arm64 | работа к Android 17 (64-битное ядро, BPF JIT) |

Состояние (2026-12-05): `main` загружает arm64 AOSP 16 (продукт
`aosp_cat_s22a64`, см. `aosp/`) до экрана блокировки при SELinux permissive;
остальные ветки импортированы в опубликованном виде.

## Эта ветка (`main`)

Собирается скриптом `build_cats22.sh` (AOSP clang r547379): `Image.gz`,
базовый DTB S22 `qm215-cats22-base.dtb` и оверлей `qm215-cats22-overlay.dtbo`;
`mkboot_cats22.sh` упаковывает boot.img (заголовок v2, секция DTB) и dtbo.img.

Проверено на телефоне: загрузка, adb, eMMC, клавиатура, сенсор, датчик крышки,
основной экран и подсветка, внешний экран и подсветка (тестовая картинка на fb2
при закрытой крышке), ramoops (recovery, 2026-12-04); полная загрузка Android
до экрана блокировки, `/data` с FBE на стоковом keymaster, Wi-Fi (pronto,
встроен в ядро: подключается к сети 2,4 ГГц WPA2) (2026-12-05). Не работает
или ещё не проверено: внешний экран с приложением Android, вспышка камеры
(probe -22), wusb3801 (отложен), аппаратное шифрование eMMC (-19),
memshare/sharedmem (hyp_assign -95), светодиоды qpnp (-10), звук, Bluetooth,
камера, зарядка, мобильная сеть.

Сборки ядра, которые куда-либо выкладываются, помечаются тегом на коммите, из
которого собраны, с хешами образов в сообщении тега:
`s22a64-kernel-2026-12-05` (4.19.325-cip136-st20cats22flip-g180d96ffc63a,
загружает Android на телефоне).

## Изменения поверх `s22-4.19`

Каждое изменение — отдельный коммит; у импортов источник и коммит указаны в
сообщении коммита.

| Область | Изменение |
| --- | --- |
| Чистка | убран KernelSU; отменены небезопасные обходы (check_copy_size, do_open_execat, пересчёт температуры батареи, `/dev/fb*` 0666); PSI оставлен включённым; без VT, консоли на framebuffer и гаджета ACM |
| Импорты | дерево устройств `kernel_devicetree_msm-4.19` (ajimsjames, f308016e) в `arch/arm64/boot/dts/vendor-legacy`; аудио-techpack (Mi-Thorium, 625b3e5d); techpack камер (Mi-Thorium, a7241366 и 1f56a74e); драйвер Wi-Fi prima (Mi-Thorium, 7fbe512f) в `drivers/staging/prima`; подкаталоги DTS Xiaomi убраны |
| Из `s22-4.9` | класс Android switch; датчик крышки (`SW_LID`); опрос и антидребезг клавиатуры, имя устройства ввода; GPIO-подсветка клавиатуры; усилитель динамика aw881xx и управление катушкой для слуховых аппаратов AW8155 (вместо aw8896); управление усилителем и HAC в machine-драйвере msm8952; SPI-экран крышки (fbdev) под API mdss 4.19, подсветка по уровню, восстанавливается при включении панели; фонарик вспышки (только FL_EN); класс `dual_role_usb`; контроллер Type-C wusb3801 |
| Батарея | `ACC_IBAT_ROWS` 4 → 6 для профиля батареи S22 |
| Дерево устройств | базовый DTB S22 с метками для оверлея; значения стокового V30: области заставки, ramoops по 0x91400000, без fstab в DT, регулятор DSI PHY основной панели в режиме LDO, питание панели от L17 (2,8–3,3 В); оверлей с усилителем aw881xx, собирается dtc из дерева |
| Сборка | `build_cats22.sh` (переносимый, только деревья S22), `mkboot_cats22.sh` (boot.img с заголовком v2 и dtbo.img, адреса выше ядра arm64) |
| Android-часть | `aosp/`: дерево устройства `device/cat/s22a64`, `vendor/cat/lineage-compat`, скрипты сервера сборки, `aosp/docs/S22A64.ru.md` (см. `aosp/README.md`) |

## Лицензии

| Часть | Лицензия |
| --- | --- |
| Ядро, включая импортированное дерево устройств, techpack и драйверы S22 из `s22-4.9` | GPL-2.0 (`COPYING`, заголовки SPDX в файлах) |
| Драйвер Wi-Fi prima (`drivers/staging/prima`) | как указано в его файлах (разрешение в стиле ISC от Qualcomm Atheros) |
| Файлы `aosp/`, написанные для этого проекта | Apache-2.0 (заголовки SPDX) |
| `aosp/device/cat/s22a64/device.mk`, `vendor/cat/lineage-compat/mkdir*` | Apache-2.0, адаптированы из LineageOS / Mi-Thorium (заголовки сохранены) |

Сертификата подписи модулей CAT V30 в репозитории нет: ветка `s22-4.9`
удалила его в f3edc8723 (он остаётся в истории upstream, которую эта ветка
импортирует). 64-битная сборка зависит от закрытых частей, перечисленных
ниже; ни одной из них в репозитории нет.

## Что пока ещё берётся из стокового V30 (для 64-битной сборки)

| Что | Откуда |
| --- | --- |
| HAL keymaster 4.0 и gatekeeper, 32 бита: `android.hardware.keymaster@4.0-service-qti`, `android.hardware.gatekeeper@1.0-service-qti` (+ их `.rc`), `android.hardware.gatekeeper@1.0-impl-qti.so`, `gatekeeper.msm8937.so`, `libqtikeymaster4.so`, `libkeymasterdeviceutils.so`, `libkeymasterutils.so`, `libqcbor.so`, `libQSEEComAPI.so` | копируются из собственного `vendor` V30 сборщика при сборке (`aosp/host-scripts/s22a64_install_stock_km.sh`), никогда не коммитятся; HAL Mi-Thorium не работают с доверенной ОС S22 |
| Загрузчик, TrustZone и её приложения (включая раздел `keymaster`), RPM, SBL, прошивка модема (`modem`), DSP, `persist` | остаются на телефоне без изменений; 64-битная сборка их не заменяет |
| Значения в дереве устройств S22 (области заставки, ramoops, регулятор панели) | взяты из стокового DT V30; стоковых файлов нет |

Не из стока, но тоже закрытые: блобы `vendor` Qualcomm/Xiaomi из Mi-Thorium
(`vendor/xiaomi/mithorium-common*`) и микрокод Adreno 308
(`vendor/xiaomi/Mi8937`); кладутся в дерево Android только на сервере сборки.
