/* SPDX-License-Identifier: GPL-3.0-only */
/* Exercise the same manifest and selection helpers against the packed file. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "boot_settings.h"
#include "lapis_triple.h"
#include "menu_locale.h"

int main(int argc, char **argv)
{
    assert(argc == 2);
    FILE *fp = fopen(argv[1], "rb");
    assert(fp && !fseek(fp, 0, SEEK_END));
    long end = ftell(fp);
    assert(end >= 4160 && end <= (96 << 20));
    size_t size = (size_t)end - 4096;
    uint8_t *p = malloc(size);
    assert(p && !fseek(fp, 4096, SEEK_SET) && fread(p, 1, size, fp) == size);
    fclose(fp);
    uint64_t off;
    memcpy(&off, p + 32, 8);
    assert(off < size - sizeof(MANIFEST_HEADER));
    const MANIFEST_HEADER *h = (const void *)(p + off);
    assert(h->magic == MANIFEST_MAGIC && h->entry_count == 5);
    uint32_t initial = h->default_entry;
    const MANIFEST_ENTRY *e[5];
    off += sizeof(*h);
    for (unsigned i = 0; i < 5; ++i) {
        assert(off <= size - sizeof(*e[i]));
        e[i] = (const void *)(p + off);
        assert(e[i]->offset <= size && e[i]->size <= size - e[i]->offset);
        off = (off + sizeof(*e[i]) + e[i]->name_len + 3u) & ~UINT64_C(3);
        assert(off <= size);
    }
    assert(lapis_triple_valid(e, 5, p));
    assert(!lapis_triple_valid(e, 4, p));
    p[e[3]->offset + 8] ^= 1;
    assert(!lapis_triple_valid(e, 5, p));
    p[e[3]->offset + 8] ^= 1;
    e[3] = e[1];
    assert(!lapis_triple_valid(e, 5, p));
    free(p);

    struct boot_settings b;
    assert(!boot_settings_init(&b));
    const enum boot_default_target t[] = {BOOT_TARGET_ANDROID, BOOT_TARGET_INTERNAL, BOOT_TARGET_MACOS};
    const uint32_t index[] = {0, 1, 3};
    size_t sel = 9;
    assert(!boot_settings_resolve_default(&b, t, 3, initial == 3 ? 2 : initial, &sel));
    assert(sel < 3 && index[sel] == initial);
    for (size_t i = 0; i < 3; ++i) {
        b.default_target = t[i];
        assert(!boot_settings_resolve_default(&b, t, 3, 0, &sel) && sel == i);
    }
    enum boot_default_target dup[] = {BOOT_TARGET_MACOS, BOOT_TARGET_MACOS};
    assert(boot_settings_resolve_default(&b, dup, 2, 0, &sel) == BOOT_SETTINGS_NEEDS_SELECTION);
    assert(boot_settings_resolve_default(&b, t, 2, 0, &sel) == BOOT_SETTINGS_NEEDS_SELECTION);
    assert(!strcmp(lapis_slot_label("a androidboot.slot_suffix=_b  "), "B"));
    assert(!strcmp(lapis_slot_label("androidboot.slot_suffix=_a"), "A"));
    assert(!strcmp(lapis_slot_label(NULL), "-"));
    assert(!strcmp(lapis_slot_label("badandroidboot.slot_suffix=_b"), "-"));
    assert(!strcmp(lapis_slot_label("androidboot.slot_suffix=_b androidboot.slot_suffix=_a"), "-"));
    for (int i = 0; i < 2; ++i) {
        kshim_menu_set_language(i ? KSHIM_MENU_LANG_ZH_CN : KSHIM_MENU_LANG_EN);
        assert(!strcmp(kshim_menu_role_name(KSHIM_MENU_ROLE_INTERNAL, NULL), "Linux"));
        assert(!strcmp(kshim_menu_role_name(KSHIM_MENU_ROLE_MACOS, NULL), "macOS"));
        assert(strstr(kshim_menu_role_name(KSHIM_MENU_ROLE_ANDROID, NULL), "Android"));
#if defined(CONFIG_KSHIM_BOOT_LAST) && CONFIG_KSHIM_BOOT_LAST
        assert(strstr(kshim_menu_text(KSHIM_TEXT_SETTINGS_DESC),
                      i ? "永久保留" : "saved permanently"));
#else
        assert(strstr(kshim_menu_text(KSHIM_TEXT_SETTINGS_DESC),
                      i ? "本次启动" : "this boot"));
#endif
        assert(!strstr(kshim_menu_text(KSHIM_TEXT_TAGS_ANDROID), i ? "A 槽" : "Slot A"));
        assert(strstr(kshim_menu_text(KSHIM_TEXT_TAGS_ANDROID), i ? "无需切槽" : "No slot switch"));
    }
    return 0;
}
