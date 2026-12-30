#!/usr/bin/env python3
"""Build a TB520FU three-way RAM boot image from an existing two-way menu.

Only local files are used. No boot partition access, signing or AVB footer
reuse. Supply an independently verified runtime and a standalone UEFI payload.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
from types import SimpleNamespace

import bootimg
import fdt
import make_boot
import manifest

TARGETS = {"android": 0, "linux": 1, "macos": 3}
RUNTIME_SIZE = 4 << 20
SHIM_SIZE = 304
FD_SIZE = 3 << 20
LIMIT = 96 << 20
BASE = [("Android", 1, 5, 0, 21), ("Linux", 1, 12, 2, 21), ("sheng-dtb", 5, 0, 0, 3)]
MAC = ("macOS", 1, 4, 0, 21)
SHIM = ("Attached Shim", 3, 4, 0, 2)
SAVED = [(0, "instructions"), (16, "image_size"), (32, "manifest_offset"),
         (40, "manifest_size"), (48, "shim_offset")]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_firmware(data):
    bootimg.assert_raw_arm64_image(data, "standalone BootShim")
    check(len(data) == SHIM_SIZE + FD_SIZE and
          struct.unpack_from("<QQ", data, 8) == (0xa7100000, len(data)),
          "wrong BootShim destination, size or embedded disk")
    check(data[SHIM_SIZE + 40:SHIM_SIZE + 44] == b"_FVH" and
          bootimg.u64(data, SHIM_SIZE + 32) == FD_SIZE, "invalid UEFI firmware volume")


def unpack(data, triple=False):
    info = bootimg.parse(data)
    check(info["version"] == 4 and info["page_size"] == 4096 and
          not info["ramdisk_size"] and not info["signature_size"] and len(data) <= LIMIT,
          "expected a v4 menu image with external Android DT and ramdisk")
    raw = info["kernel"]
    m = manifest.validate_lapis(raw)
    expected = BASE + ([MAC] if triple else []) + [SHIM]
    entries = m["entries"]
    check(len(entries) == len(expected), "unexpected number of menu entries")
    parts = []
    for e, layout in zip(entries, expected):
        check(tuple(e[k] for k in ("name", "type", "flags", "dtb_entry", "alignment")) == layout
              and not e["entry_offset"], "unexpected manifest entry " + layout[0])
        off = e["offset"]
        parts.append(raw[off:off + e["size"]])
    check(len(parts[-1]) == RUNTIME_SIZE, "incorrect runtime size")
    old = m["base_image"]
    check(old["image_size"] == m["shim_offset"] and len(parts[0]) >= 64 and
          not any(old[k] for _, k in SAVED[2:]), "nested or invalid base image")
    android = bytearray(parts[0])
    for offset, field in SAVED:
        struct.pack_into("<Q", android, offset, old[field])
    parts[0] = bytes(android)
    for index in (0, 1):
        bootimg.assert_raw_arm64_image(parts[index], entries[index]["name"])
    tree = fdt.Fdt.parse(parts[2])
    compatible = (tree.get("/", "compatible") or b"").split(b"\0")
    check(b"lenovo,tb520fu" in compatible and b"qcom,sm8650" in compatible,
          "Linux device tree does not match TB520FU")
    check(not any(tree.get("/chosen", prop) is not None for prop in
                  ("linux,initrd-start", "linux,initrd-end", "kshim,initrd-entry")),
          "unsupported external Linux initrd")
    if triple:
        check_firmware(parts[3])
    return info, m, parts


def verify(base, candidate, runtime, firmware, default, timeout):
    before, old, original = unpack(base)
    after, new, parts = unpack(candidate, triple=True)
    check(new["default_entry"] == TARGETS[default] and new["timeout_ms"] == timeout,
          "incorrect default or timer")
    check(original[:3] == parts[:3] and old["base_image"] == new["base_image"],
          "Android, Linux or Linux device tree changed")
    check(parts[3] == firmware and parts[4] == runtime, "payload or runtime changed")
    check(candidate == bootimg.build(before, after["kernel"]), "unexpected header or trailer")
    return {"sha256": sha(candidate), "size": len(candidate), "base_sha256": sha(base),
            "default": default, "timeout_ms": timeout, "manifest": new,
            "components": {e["name"]: sha(b) for e, b in zip(new["entries"], parts)}}


def build(base, runtime, firmware, packer, default="linux", timeout=10000):
    info, _, original = unpack(base)
    check(len(runtime) == RUNTIME_SIZE, "expect a 4 MiB runtime")
    check_firmware(firmware)
    check(default in TARGETS and 0 <= timeout <= 60000, "invalid default or timeout")
    with tempfile.TemporaryDirectory(prefix="lapis-triple-") as tmp:
        # Only constant relative filenames go into the INI.
        files = ("android", "linux", "dtb", "macos", "runtime")
        for name, data in zip(files, original[:3] + [firmware, runtime]):
            (Path(tmp) / name).write_bytes(data)
        args = SimpleNamespace(default_section="Image-%02d" % TARGETS[default],
                               runtime="runtime", timeout_ms=timeout)
        staged = dict(zip(files, files), packed="packed")
        make_boot.write_config(Path(tmp) / "pack.ini", args, staged)
        subprocess.run([str(Path(packer).resolve()), "pack.ini"], cwd=tmp,
                       check=True, stdout=subprocess.PIPE)
        candidate = bootimg.build(info, (Path(tmp) / "packed").read_bytes())
    return candidate, verify(base, candidate, runtime, firmware, default, timeout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base-boot", "runtime", "macos-image", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--packer", default=make_boot.DEFAULT_PACKER, type=Path)
    parser.add_argument("--default", choices=TARGETS, default="linux")
    parser.add_argument("--timeout-ms", type=int, default=10000)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("output must be a new local file")
    data, receipt = build(args.base_boot.read_bytes(), args.runtime.read_bytes(),
                          args.macos_image.read_bytes(), args.packer, args.default,
                          args.timeout_ms)
    with args.out.open("xb") as dst:
        dst.write(data)
    check(args.out.read_bytes() == data, "failed output readback")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
