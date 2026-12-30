# LapisBoot

**English** | [简体中文](README.zh-CN.md) · [Changes](CHANGELOG.md) · [Licenses](LICENSES.md)

LapisBoot is an experimental boot menu for the Lenovo Yoga Tab Plus **TB520FU** (lapis, SM8650). This fork builds on [Lenovo-Yoga-Tab-Plus/kShimC4sheng](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/tree/9ef8a574af1c6a4ac2b531ef88669a954b1acccb). Its menu uses the volume buttons to move and the power button to select. Touch input is disabled in the lapis profile.

## 0.2.0-dev.2

The [three-system profile](config/lapis_triple_defconfig) shows Android, Linux and macOS on one screen. The default is Linux after 10 seconds. Each entry uses the current slot. Language and delay changes last for the current session. The profile disables saving the last selection to PMIC SDAM.

| Entry | Route | Observed with 0.2.0-dev.1 on one TB520FU |
| --- | --- | --- |
| Android | Original Android kernel | Reached Android, then returned to Linux |
| Linux | Separate Linux payload and device tree, then GRUB | Reached the existing Linux installation |
| macOS | Standalone UEFI and a separate system partition | Reached the desktop on the built-in screen, then returned to Linux. Input testing was partial. |

These were three **temporary boots**, each with a different default and the same countdown. A candidate whose embedded vbmeta was signed by a local development key was later rejected when written to `boot_b`: the bootloader returned to fastboot with slot B unbootable. Retaining the stock boot image's embedded vbmeta and AVB footer and splicing the same triple payload into it made the installation boot. A normal restart reached Linux through the menu and the new `boot_b` remained in place. The persistent test used the 0.2.0-dev.1 triple payload. See [persistent boot notes](docs/persistent-tb520fu-boot.md) for the method and its AVB limits.

Version 0.2.0-dev.2 has **host validation only**. It corrects the slot and settings text in English and Simplified Chinese. Both AArch64 builds completed at 4,194,304 bytes with no undefined symbols. All 21 host tests passed, including synthetic packing, route selection, input validation and language switching.

The [original lapis profile](config/lapis_defconfig) keeps its two-system menu and independent product version. Profiles without a product name retain the upstream titles. The device information screen retains the kShimC version and credits.

**No flashable release is available.** The runtime is only one component. The repository supplies no system images or tablet-specific installation package. Avoid inherited sheng installation scripts and partition maps from other devices. Even a temporary boot can write to storage.

## Build and test on Linux

Use a host C compiler, Python 3 with Kconfiglib, Git, CMake, Ninja, GNU Make, the AArch64 GNU cross compiler and binutils. Install the device tree compiler package with both `dtc` and `fdtget`. Review [the dependency pins](scripts/fetch_deps.sh) before fetching the sources.

```sh
bash scripts/fetch_deps.sh
KSHIM_DEVICE=lapis KSHIM_TOOLCHAIN_PREFIX=/usr/bin/aarch64-linux-gnu- \
  bash scripts/build_runtime.sh config/lapis_triple_defconfig out/runtime
make test
```

The output is `out/runtime.bin`. Inspect `out/runtime/generated/include/config.h` to confirm the active profile. For the two-system build, select `config/lapis_defconfig` instead. A new build replaces the previous runtime. Host tests use synthetic inputs and require a native C compiler. Check for skipped tests.

## Credits

The fork retains kShimC, the armadaos-freedom integration, kShimC4sheng and their contributors' notices. See [provenance](docs/provenance.md), [component licenses](LICENSES.md) and the [GPLv3 license](LICENSE). The [original sheng guide](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/blob/9ef8a574af1c6a4ac2b531ef88669a954b1acccb/README.md) describes another device. Historical validation claims in inherited documents apply to the device and revision named there.
