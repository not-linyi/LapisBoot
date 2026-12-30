#!/usr/bin/env python3
"""Splice a lapis_triple boot image into a stock boot_b.

packer/lapis_triple.py emits a complete Android boot image. The stock-signature
splice consumes the packed kernel inside it, so this wrapper extracts that
kernel, checks the five-entry layout, and calls splice-lapis-boot-b.py.

The stock image's embedded vbmeta and AVB footer remain byte-identical. The
kernel header and entry are changed inside the signed prefix; the resulting
image therefore does not pass strict AVB digest verification and is only for an
unlocked bootloader that accepts the stock chain key, as the original lapis
kShim does. Do not flash it to a locked device.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packer"))
import bootimg
import manifest

ENTRIES = ["Android", "Linux", "sheng-dtb", "macOS", "Attached Shim"]


def die(message):
    sys.exit("splice-lapis-triple: " + message)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stock-boot", required=True, type=Path)
    ap.add_argument("--triple-boot", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--shim-offset", type=lambda s: int(s, 0), default=0x21D1000)
    args = ap.parse_args()
    if args.out.exists():
        ap.error("output must not exist: %s" % args.out)
    try:
        image = bootimg.parse(args.triple_boot.read_bytes())
    except (OSError, bootimg.BootImageError) as exc:
        die(str(exc))
    if image["version"] != 4 or image["ramdisk_size"] or image["signature_size"]:
        die("expected a v4 three-system RAM boot image")
    packed = image["kernel"]
    try:
        info = manifest.validate_lapis(packed)
    except manifest.ManifestError as exc:
        die(str(exc))
    names = [entry["name"] for entry in info["entries"]]
    if names != ENTRIES:
        die("unexpected entries: %s" % ", ".join(names))
    if info["shim_offset"] != args.shim_offset:
        die("packed shim is at %#x, want %#x"
            % (info["shim_offset"], args.shim_offset))
    default = info["entries"][info["default_entry"]]["name"]
    with tempfile.TemporaryDirectory(prefix="lapis-triple-splice-") as tmp:
        packed_path = Path(tmp) / "packed-kernel.bin"
        packed_path.write_bytes(packed)
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts/splice-lapis-boot-b.py"),
             "--stock-boot", str(args.stock_boot), "--packed", str(packed_path),
             "--out", str(args.out), "--shim-offset", hex(args.shim_offset)],
            capture_output=True)
    sys.stdout.buffer.write(proc.stdout)
    sys.stderr.buffer.write(proc.stderr)
    if proc.returncode:
        raise SystemExit(proc.returncode)
    print("three-system default: %s (converted to a stock-signature boot_b)" % default)


if __name__ == "__main__":
    main()
