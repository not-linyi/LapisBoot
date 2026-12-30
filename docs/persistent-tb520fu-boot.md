# Persistent three-system boot on TB520FU

**English** | [简体中文](persistent-tb520fu-boot.zh-CN.md)

This note records the 2026-12-30 persistent installation on an unlocked TB520FU
(lapis, stock `boot_b` from ROW 18.5) and the boot-image rule that made it work.

## What failed

A 96 MiB `boot_b` image with an embedded vbmeta signed by a local development
key was written to the slot. Its own signature and digest were valid for that
key, but a normal reboot returned to fastboot and the bootloader reported
`slot-unbootable:b: yes`. The same triple payload had already reached Linux,
the macOS desktop and Android through temporary boots. A successful
`fastboot boot` does not prove that an image is accepted from the slot's AVB
chain.

## Stock-signature splice

The working method is the original lapis kShim layout: keep the stock boot
image's embedded vbmeta and AVB footer, and put the menu payloads after them.

For the tested image:

- the boot partition is 96 MiB;
- the kernel starts at file offset `0x1000`;
- the embedded vbmeta is at `0x21D0000`, size `0x9C0`;
- the AVB footer is the last 64 bytes;
- the packed kernel's shim is at kernel offset `0x21D1000`, so the spliced
  payload starts at file offset `0x21D2000`.

`scripts/splice-lapis-boot-b.py` copies the first 64 bytes of the packed
kernel's header to the kernel start, sets the boot-image `kernel_size`, and
writes the bytes from the shim onward after the vbmeta. Inside the original
signed prefix, only the boot header bytes 8-11 and the kernel header's first
64 bytes change. The vbmeta blob and AVB footer remain byte-identical. The
result therefore keeps the stock boot chain public key (the tested ROW 18.5
image has key SHA-1 prefix `8fcb864f`), while its signed prefix no longer
matches the old AVB digest.

`packer/lapis_triple.py` emits a complete Android boot image, not the packed
kernel expected by `--packed`. `scripts/splice-lapis-triple.py` extracts that
kernel, verifies the five entries and shim offset, and calls the existing splice
script:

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

The base two-way image is the source of the Android kernel, Linux payload and
Linux device tree for `lapis_triple.py`. The stock image must be the 96 MiB
`boot_b` image with the embedded vbmeta and footer described above. Do not use
one device's boot image on another device or firmware.

## AVB limits

The resulting image is **not** a strictly AVB-valid boot image. The signed
prefix has changed, so the image no longer matches the stock hash descriptor.
On this unlocked TB520FU the bootloader accepted the
stock-chain-key image, exactly as it accepted the original lapis kShim. A
locked device, or a bootloader that enforces the digest despite unlocking, will
not accept it. Do not flash it to a locked device and do not treat it as a
signed release.

Do not "fix" this by re-signing `vbmeta_b` or changing the top-level chain as
part of a normal menu update. The successful update changed only `boot_b`.

## Validation on the test device

On 2026-12-30 the spliced image was written to one unlocked TB520FU. Only
`boot_b` changed. After a normal restart:

- Linux came back from the menu, and `boot_b` still had the new hash;
- `lapis-slot status` reported slot B active, successful and not unbootable,
  with `State: consistent.`;
- primary and backup GPT, the other boot images, Android samples, the macOS
  ESP and the APFS Data checkpoint were unchanged.

The temporary boots had already verified the same triple payload's Android,
Linux and macOS routes. The first permanent check used the 0.2.0-dev.1 payload
with Linux as the default after 10 seconds. Version 0.2.0-dev.3 keeps the same
splice and enables PMIC SDAM persistence for the three-system profile; its
persistent image also booted Linux after a normal restart.

Keep a full backup of `boot_b` and the stock image, verify the partition
geometry and the stock vbmeta/footer locations, and read the whole partition
back after writing. The boot menu is not a substitute for a recovery path.
