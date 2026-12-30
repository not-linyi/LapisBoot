# LapisBoot

[English](README.md) | **简体中文** · [变更记录](CHANGELOG.zh-CN.md) · [许可证](LICENSES.zh-CN.md)

LapisBoot 是为联想 Yoga Tab Plus **TB520FU**（lapis，SM8650）开发的实验性启动菜单，基于 [Lenovo-Yoga-Tab-Plus/kShimC4sheng](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/tree/9ef8a574af1c6a4ac2b531ef88669a954b1acccb)。使用音量键移动，电源键确认。lapis 配置关闭了触屏输入。

## 0.2.0-dev.2

[三系统配置](config/lapis_triple_defconfig)在同一页列出 Android、Linux 和 macOS。倒计时 10 秒后默认启动 Linux。三个入口均沿用当前槽位。语言和延迟设置只在本次启动有效，关闭了向 PMIC SDAM 保存上次选择的功能。

| 入口 | 引导路径 | 0.2.0-dev.1 在一台 TB520FU 上的实测 |
| --- | --- | --- |
| Android | 原 Android 内核 | 进入 Android，重启后回到 Linux |
| Linux | 独立 Linux 载荷和设备树，经 GRUB 引导 | 进入原有 Linux 系统 |
| macOS | 独立 UEFI 与单独的系统分区 | 内屏进入桌面，部分输入功能已试用，重启后回到 Linux |

以上结果来自**三次临时启动**。每次使用不同的默认入口，倒计时相同。随后，一个内嵌 vbmeta 由本机开发密钥签名的候选镜像写入 `boot_b` 后被拒绝：引导程序回到 fastboot，B 槽被标为不可启动。保留原厂 boot 镜像内嵌的 vbmeta 和 AVB footer，把同一份三系统载荷拼接进去后完成常驻启动：普通重启经菜单进入 Linux，新的 `boot_b` 保持不变。常驻验证使用的是 0.2.0-dev.1 三系统载荷。具体做法和 AVB 限制见[常驻启动说明](docs/persistent-tb520fu-boot.zh-CN.md)。

0.2.0-dev.2 **仅完成主机验证**。本版修正中英文槽位和设置说明。两种配置的 AArch64 运行时均为 4,194,304 字节，未解析符号为零。21 项主机测试通过，覆盖合成镜像打包、菜单选择、输入校验和语言切换。

[原双系统配置](config/lapis_defconfig)保留独立产品版本。未设置产品名时沿用上游标题。设备信息页保留 kShimC 核心版本和原始署名。

**当前没有可刷写发行包。** 运行时只是引导镜像的一个组件。仓库不提供系统镜像或本机专用安装包。请勿套用继承的 sheng 安装脚本或其他设备的分区表。临时启动也可能写盘。

## 在 Linux 上编译和测试

准备本机 C 编译器、装有 Kconfiglib 的 Python 3、Git、CMake、Ninja、GNU Make、AArch64 GNU 交叉编译器和 binutils。设备树工具包需提供 `dtc` 与 `fdtget`。下载前可查看[固定的依赖版本](scripts/fetch_deps.sh)。

```sh
bash scripts/fetch_deps.sh
KSHIM_DEVICE=lapis KSHIM_TOOLCHAIN_PREFIX=/usr/bin/aarch64-linux-gnu- \
  bash scripts/build_runtime.sh config/lapis_triple_defconfig out/runtime
make test
```

输出文件为 `out/runtime.bin`，可在 `out/runtime/generated/include/config.h` 核对实际配置。编译双系统版时选用 `config/lapis_defconfig`。再次编译会覆盖上一次的运行时文件。主机测试使用合成输入，需要本机 C 编译器，请检查有无跳过的测试。

## 致谢与许可

本项目保留 kShimC、armadaos-freedom、kShimC4sheng 及各位贡献者的原始署名。详见[来源记录](docs/provenance.zh-CN.md)、[组件许可](LICENSES.zh-CN.md)和 [GPLv3](LICENSE)。[上游 sheng 指南](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/blob/9ef8a574af1c6a4ac2b531ef88669a954b1acccb/README.zh-CN.md)描述的是另一款设备。继承文档中的真机结论仅适用于其注明的机型和版本。
