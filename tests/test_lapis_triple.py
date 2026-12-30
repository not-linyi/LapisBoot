"""Synthetic dual-to-triple boot packing. No device inputs or firmware needed."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers
sys.path.insert(0, helpers.sys_path)
import lapis_triple as triple

ROOT = Path(helpers.ROOT)
PACKER = ROOT / "build/packer/MultiBootKernelPatcher"
SRC = ROOT / "vendor/kshim/src"


class TripleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not PACKER.exists():
            subprocess.run(["make", "packer"], cwd=ROOT, check=True, capture_output=True)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        d = cls.d = Path(cls.tmp.name)
        (d / "stock.img").write_bytes(helpers.make_v4_boot(helpers.make_image()))
        (d / "linux").write_bytes(helpers.make_image(16384))
        cls.runtime = b"\x65" * triple.RUNTIME_SIZE
        (d / "runtime").write_bytes(b"\0" * triple.RUNTIME_SIZE)
        tree = triple.fdt.Fdt(triple.fdt.Node(""), b"\0" * 16)
        tree.set("/", "compatible", b"lenovo,tb520fu\0qcom,sm8650\0")
        (d / "test.dtb").write_bytes(tree.tobytes())
        subprocess.run([sys.executable, ROOT / "packer/make_boot.py",
                        "--stock-boot", d / "stock.img", "--linux-image", d / "linux",
                        "--dtb", d / "test.dtb", "--runtime", d / "runtime",
                        "--work", d / "work", "--out", d / "dual.img"],
                       capture_output=True, check=True)
        cls.base = (d / "dual.img").read_bytes()
        fw = bytearray(helpers.make_image(triple.SHIM_SIZE + triple.FD_SIZE, 0xa7100000))
        struct.pack_into("<Q4s", fw, triple.SHIM_SIZE + 32, triple.FD_SIZE, b"_FVH")
        cls.fw = bytes(fw)
        cls.checks = []
        for remember in (0, 1):
            check = d / ("check-boot-last-%d" % remember)
            subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Wextra",
                            "-Werror", "-DCONFIG_KSHIM_MENU_LAPIS_TRIPLE=1",
                            "-DCONFIG_KSHIM_MENU_LANGUAGE_SWITCH=1",
                            "-DCONFIG_KSHIM_BOOT_LAST=%d" % remember,
                            "-I", SRC / "include", SRC / "core/boot_settings.c",
                            SRC / "core/menu_locale.c", ROOT / "tests/lapis_triple_check.c",
                            "-o", check], check=True)
            cls.checks.append(check)

    def test_all_routes(self):
        for default, entry in triple.TARGETS.items():
            with self.subTest(default=default):
                img, result = triple.build(self.base, self.runtime, self.fw, PACKER, default, 9000)
                m = result["manifest"]
                self.assertEqual(m["default_entry"], entry)
                self.assertEqual(m["timeout_ms"], 9000)
                self.assertEqual(m["entries"][1]["dtb_entry"], 2)
                self.assertEqual(m["entries"][3]["flags"], 4)
                self.assertEqual(result["components"]["Android"], triple.sha(helpers.make_image()))
                self.assertEqual(result["components"]["Linux"], triple.sha((self.d / "linux").read_bytes()))
                (self.d / "triple.img").write_bytes(img)
                for check in self.checks:
                    subprocess.run([check, self.d / "triple.img"], check=True)

    def test_bad_uefi(self):
        for image in (self.fw[:-1], self.fw + bytes(4096), self.fw[:8] + bytes(8) + self.fw[16:],
                      self.fw.replace(b"_FVH", b"test")):
            with self.assertRaises(ValueError):
                triple.check_firmware(image)

    def test_bad_board(self):
        with self.assertRaisesRegex(ValueError, "TB520FU"):
            triple.unpack(self.base.replace(b"lenovo,tb520fu", b"lenovo,unknown"))

    def test_reject_tampering_and_repack(self):
        img, r = triple.build(self.base, self.runtime, self.fw, PACKER)
        with self.assertRaises(ValueError):
            triple.unpack(img)
        for e in r["manifest"]["entries"]:
            damaged = bytearray(img)
            damaged[4096 + e["offset"] + e["size"] - 1] ^= 1
            with self.assertRaises((ValueError, triple.fdt.FdtError)):
                triple.verify(self.base, bytes(damaged), self.runtime, self.fw, "linux", 10000)


if __name__ == "__main__":
    unittest.main()
