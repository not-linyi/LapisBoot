# LapisBoot

[English](README.md) | **简体中文** · [变更记录](CHANGELOG.zh-CN.md) · [许可证](LICENSES.zh-CN.md)

LapisBoot 是为联想 Yoga Tab Plus **TB520FU**（lapis，SM8650）开发的实验性启动菜单，基于 [Lenovo-Yoga-Tab-Plus/kShimC4sheng](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/tree/9ef8a574af1c6a4ac2b531ef88669a954b1acccb)。使用音量键移动，电源键确认。lapis 配置关闭了触屏输入。

## 0.1.0-dev.1

菜单标题支持简体中文和英文切换，产品版本独立显示。设备信息页保留 kShimC 核心版本和原始署名。未设置产品名时沿用原有标题。

**目前只完成主机验证。** 已交叉编译带产品名和移除两项产品设置的两个配置。两份 AArch64 运行时大小均为 4,194,304 字节，未解析符号均为零。原有 12 项打包和设备树测试及新增的 4 项 C 语言切换测试通过。此分支尚未在平板上验证，单层菜单引导 Android、Linux 和 macOS 仍在开发中。

运行时只是引导镜像的一部分，禁止直接刷入。请勿套用仓库里继承的 sheng 安装脚本或其他平板的分区表。当前没有通过验证的 TB520FU 安装包。临时启动的系统也可能写盘，实机测试前需要核对载荷行为与恢复路径。

## 在 Linux 上编译和测试

准备本机 C 编译器、装有 Kconfiglib 的 Python 3、Git、CMake、Ninja、GNU Make、AArch64 GNU 交叉编译器和 binutils。设备树工具包需提供 `dtc` 与 `fdtget`。下载前可查看[固定的依赖版本](scripts/fetch_deps.sh)。

```sh
bash scripts/fetch_deps.sh
KSHIM_DEVICE=lapis KSHIM_TOOLCHAIN_PREFIX=/usr/bin/aarch64-linux-gnu- \
  bash scripts/build_runtime.sh config/lapis_defconfig out/runtime
make test
```

输出文件为 `out/runtime.bin`，生成的配置位于 `out/runtime/generated/include/config.h`。产品名和产品版本在 [lapis_defconfig](config/lapis_defconfig) 中设置。缺少本机 C 编译器时语言测试会跳过，请检查测试汇总。

## 致谢与许可

本项目保留 kShimC、armadaos-freedom、kShimC4sheng 及各位贡献者的原始署名。详见[来源记录](docs/provenance.zh-CN.md)、[组件许可](LICENSES.zh-CN.md)和 [GPLv3](LICENSE)。[上游 sheng 指南](https://github.com/Lenovo-Yoga-Tab-Plus/kShimC4sheng/blob/9ef8a574af1c6a4ac2b531ef88669a954b1acccb/README.zh-CN.md)描述的是另一款设备。继承文档中的真机结论仅适用于其注明的机型和版本。
