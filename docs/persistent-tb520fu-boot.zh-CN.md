# TB520FU 三系统常驻启动

[English](persistent-tb520fu-boot.md) | **简体中文**

本文记录 2026-12-30 在一台已解锁的 TB520FU（lapis，ROW 18.5 原厂 `boot_b`）
上完成三系统常驻安装的经验，以及真正生效的引导镜像规则。

## 失败的那次

一份 96 MiB 的 `boot_b` 镜像，其内嵌 vbmeta 由本机开发密钥签名，已经写入
槽位。它用自己的密钥验签和摘要都通过，但普通重启后设备回到 fastboot，
引导程序报告 `slot-unbootable:b: yes`。同一份三系统载荷此前已经通过临时
启动分别进入 Linux、macOS 桌面和 Android。**`fastboot boot` 成功并不能证明
镜像会被槽位的 AVB 信任链接受。**

## 保留原厂签名的拼接法

可行的做法与最初的 lapis kShim 一致：保留原厂 boot 镜像内嵌的 vbmeta 和
AVB footer，只把菜单载荷放到它们之后。

对已验证的镜像：

- boot 分区为 96 MiB；
- kernel 从文件偏移 `0x1000` 开始；
- 内嵌 vbmeta 位于 `0x21D0000`，大小 `0x9C0`；
- AVB footer 占最后 64 字节；
- packed kernel 的 shim 位于 kernel 偏移 `0x21D1000`，所以拼接后的载荷从
  文件偏移 `0x21D2000` 开始。

`scripts/splice-lapis-boot-b.py` 把 packed kernel 前 64 字节复制到 kernel 起点，
写入 boot 镜像的 `kernel_size`，再把从 shim 开始的字节放到 vbmeta 之后。
在原来的签名前缀内，只有 boot 头偏移 8–11 和 kernel 头前 64 字节发生变化；
vbmeta 和 AVB footer 保持逐字节不变。因此结果保留了原厂 boot 链公钥
（本机 ROW 18.5 镜像的公钥 SHA-1 前缀为 `8fcb864f`），同时它的签名前缀已经
不再匹配旧 AVB 摘要。

`packer/lapis_triple.py` 输出的是完整的 Android boot 镜像，不是
`splice-lapis-boot-b.py --packed` 所接收的 packed kernel。
`scripts/splice-lapis-triple.py` 负责取出其中的 packed kernel，核对五个入口和
shim 偏移，再调用现有的拼接脚本：

```sh
python3 packer/lapis_triple.py \
  --base-boot <two-way-lapis-menu.img> \
  --runtime out/runtime.bin \
  --macos-image <bootshim-plus-standalone-firmware.img> \
  --out out/lapis-triple.img

python3 -B scripts/splice-lapis-triple.py \
  --stock-boot <stock-ROW-18.5-boot_b.img> \
  --triple-boot out/lapis-triple.img \
  --out out/boot_b-triple.img
```

`lapis_triple.py` 的 `--base-boot` 是一份已有的 lapis 双系统菜单镜像，用于提供
Android 内核、Linux 载荷和 Linux 设备树。`--stock-boot` 必须是带有上述内嵌
vbmeta 和 footer 的 96 MiB 原厂 `boot_b` 镜像。不要把某台设备或某个固件的
boot 镜像用到别的设备或固件上。

## AVB 边界

拼接后的镜像**不是**严格通过 AVB 校验的启动镜像。签名前缀已被修改，
镜像不再匹配原厂摘要描述符。在这台已解锁的
TB520FU 上，引导程序接受了保留原厂链公钥的镜像，与它对原始 lapis kShim 的
行为一致。锁定设备，或解锁后仍强制检查摘要的引导程序，不会接受它。不要把
它刷入锁定设备，也不要把它当作已签名发行包。

普通的菜单更新不要通过重签 `vbmeta_b` 或改顶层信任链来"修复"这件事。这次
成功的更新只改了 `boot_b`。

## 测试设备上的验证

2026-12-30，拼接镜像写入一台已解锁的 TB520FU，只改变 `boot_b`。普通重启后：

- Linux 经菜单启动，`boot_b` 仍是新镜像的哈希；
- `lapis-slot status` 显示 B 槽 active、successful、unbootable 为 0，且
  `State: consistent.`；
- 主备 GPT、其余启动镜像、Android 样本、macOS ESP 和 APFS Data 检查点均
  没有变化。

临时启动此前已经用同一份三系统载荷验证了 Android、Linux 和 macOS 三条
路径。第一次常驻验证使用的是 0.2.0-dev.1 载荷，倒计时 10 秒，默认 Linux。
0.2.0-dev.3 保留同一拼接方式，并为三系统配置启用 PMIC SDAM 持久化；
它的常驻镜像在普通重启后也进入了 Linux。

保留 `boot_b` 和原厂镜像的完整备份，核对分区几何以及原厂 vbmeta/footer 的
位置，并在写入后回读整个分区。启动菜单不能替代恢复路径。
