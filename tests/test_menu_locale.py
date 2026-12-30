# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the firmware's C locale table on the host, without LVGL or a device."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SRC = Path(__file__).resolve().parents[1] / "vendor/kshim/src"
CC = os.environ.get("CC", "cc")
HARNESS = r"""
#include <assert.h>
#include <string.h>
#include "menu_locale.h"
#include "menu_text.h"

static void expect(kshim_menu_language_t lang, const char *heading,
                   const char *menu, const char *label)
{
    assert(kshim_menu_set_language(lang) == 0);
    assert(kshim_menu_get_language() == lang);
    assert(strcmp(kshim_menu_text(KSHIM_TEXT_TITLE), heading) == 0);
    assert(strcmp(kshim_menu_text(KSHIM_TEXT_MENU_TITLE), menu) == 0);
    assert(strcmp(kshim_menu_text(KSHIM_TEXT_LANGUAGE_STATE), label) == 0);
    char countdown[64];
    assert(kshim_menu_format_countdown(countdown, sizeof(countdown), 5, "Linux") > 0);
    assert(strcmp(countdown, strcmp(label, "English") == 0
        ? "Booting Linux in 5 s" : "5 秒后启动Linux") == 0);
#if CONFIG_KSHIM_MENU_LANGUAGE_SWITCH
    assert(strcmp(KSHIM_MENU_TEXT_TITLE("fallback"), heading) == 0);
#endif
    assert(kshim_menu_set_language((kshim_menu_language_t)77) == -1);
    assert(kshim_menu_get_language() == lang);
    assert(strcmp(kshim_menu_text(KSHIM_TEXT_TITLE), heading) == 0);
    assert(strcmp(kshim_menu_text(KSHIM_TEXT_COUNT), "") == 0);
}

int main(void)
{
#if !CONFIG_KSHIM_MENU_LANGUAGE_SWITCH
    expect(KSHIM_MENU_LANG_ZH_CN, "KShimC Launcher", "KShim boot menu", "English");
#elif TEST_BRAND
    expect(KSHIM_MENU_LANG_EN, "LapisBoot Launcher", "LapisBoot boot menu", "English");
    expect(KSHIM_MENU_LANG_ZH_CN, "LapisBoot 启动器", "LapisBoot 启动器", "简体中文");
    expect(KSHIM_MENU_LANG_EN, "LapisBoot Launcher", "LapisBoot boot menu", "English");
#else
    expect(KSHIM_MENU_LANG_ZH_CN, "KShimC 启动器", "KShimC 启动器", "简体中文");
    expect(KSHIM_MENU_LANG_EN, "KShimC Launcher", "KShim boot menu", "English");
#endif
    return 0;
}
"""


@unittest.skipUnless(shutil.which(CC), "requires a host C compiler")
class MenuLocaleTest(unittest.TestCase):
    def exercise(self, product, switch=True):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "locale_test"
            opts = [f"-DCONFIG_KSHIM_MENU_LANGUAGE_SWITCH={int(switch)}",
                    f"-DTEST_BRAND={int(bool(product))}"]
            if product is not None:
                opts.append(f'-DCONFIG_KSHIM_MENU_PRODUCT="{product}"')
            subprocess.run([CC, "-std=c11", "-Wall", "-Wextra", "-Werror",
                            *opts, "-I", SRC / "include", SRC / "core/menu_locale.c",
                            "-x", "c", "-", "-o", exe], input=HARNESS.encode(),
                           cwd=d, check=True)
            subprocess.run([exe], cwd=d, check=True)

    def test_lapis_title_roundtrip(self):
        self.exercise("LapisBoot")

    def test_original_titles_without_product(self):
        self.exercise(None)

    def test_original_titles_empty_product(self):
        self.exercise("")

    def test_no_runtime_switch_keeps_legacy_titles(self):
        self.exercise("LapisBoot", False)

    def test_storage_mode_descriptions(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "settings_text_test"
            for remember in (0, 1):
                with self.subTest(remember=remember):
                    subprocess.run([CC, "-std=c11", "-Wall", "-Wextra", "-Werror",
                                    "-DCONFIG_KSHIM_MENU_LANGUAGE_SWITCH=1",
                                    "-DCONFIG_KSHIM_MENU_CHINESE=1",
                                    f"-DCONFIG_KSHIM_BOOT_LAST={remember}",
                                    "-I", SRC / "include", SRC / "core/menu_locale.c",
                                    SRC.parent / "tests/menu_locale_test.c", "-o", exe],
                                   cwd=d, check=True)
                    subprocess.run([exe], cwd=d, check=True)
