# LapisBoot

**English** | [简体中文](README.zh-CN.md) · [Changes](CHANGELOG.md) · [Licenses](LICENSES.md)

LapisBoot is an experimental boot menu for the Lenovo Yoga Tab Plus **TB520FU** (lapis, SM8650). This fork builds on [Lenovo-Yoga-Tab-Plus/kShimC4sheng](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/tree/9ef8a574af1c6a4ac2b531ef88669a954b1acccb). Its menu uses the volume buttons to move and the power button to select. Touch input is disabled in the lapis profile.

## 0.1.0-dev.1

The lapis menu has English and Simplified Chinese titles and a separate product version. The device information page retains the kShimC core version and credits. Profiles without a product name retain their original titles.

**Host validation only.** We built both the branded profile and a profile with the two product settings removed. Each AArch64 runtime was 4,194,304 bytes with zero undefined symbols. Twelve existing packing and device tree tests and four C locale tests passed. We have not tested this fork on a tablet. Android, Linux and macOS handoff through a single menu remains a development goal.

The runtime is one component of a boot image. Do not flash it, use an inherited sheng installation script, or use a different tablet's partition map. The repository contains no qualified TB520FU installation package. A temporary boot can still write to storage. Check the payload's behavior and the recovery path before testing.

## Build and test on Linux

Use a host C compiler, Python 3 with Kconfiglib, Git, CMake, Ninja, GNU Make, the AArch64 GNU cross compiler and binutils. Install the device tree compiler package with both `dtc` and `fdtget`. Review [the dependency pins](scripts/fetch_deps.sh) before fetching the sources.

```sh
bash scripts/fetch_deps.sh
KSHIM_DEVICE=lapis KSHIM_TOOLCHAIN_PREFIX=/usr/bin/aarch64-linux-gnu- \
  bash scripts/build_runtime.sh config/lapis_defconfig out/runtime
make test
```

The runtime lands in `out/runtime.bin`. The generated configuration is in `out/runtime/generated/include/config.h`. The two product settings live in [lapis_defconfig](config/lapis_defconfig). A missing C compiler skips the locale tests. Check the test summary.

## Credits

The fork retains kShimC, the armadaos-freedom integration, kShimC4sheng and their contributors' notices. See [provenance](docs/provenance.md), [component licenses](LICENSES.md) and the [GPLv3 license](LICENSE). The [original sheng guide](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/blob/9ef8a574af1c6a4ac2b531ef88669a954b1acccb/README.md) describes another device. Historical validation claims in inherited documents apply to the device and revision named there.
