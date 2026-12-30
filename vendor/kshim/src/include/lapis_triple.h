/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include "manifest.h"

/* Only called for a fully validated manifest. Neither firmware can borrow
 * the other one's DTB. The standalone BootShim carries no embedded disk. */
static inline bool lapis_triple_valid(const MANIFEST_ENTRY *const *e, uint32_t count,
                                      const uint8_t *base)
{
    if (count != 5 || e[0]->flags != (MF_ENTRY_FLAG_EXECUTABLE | MF_ENTRY_FLAG_BASE_IMAGE) ||
        e[1]->type != MF_ENTRY_TYPE_LINUX ||
        e[1]->flags != (MF_ENTRY_FLAG_EXECUTABLE | MF_ENTRY_FLAG_HAS_DEVICE_TREE_BLOB) ||
        e[1]->device_tree_blob_entry != 2 || e[1]->entry_offset != 0 ||
        e[2]->type != MF_ENTRY_TYPE_DTB || e[2]->flags != 0 ||
        e[3]->type != MF_ENTRY_TYPE_LINUX || e[3]->flags != MF_ENTRY_FLAG_EXECUTABLE ||
        e[3]->entry_offset != 0 || e[3]->alignment != 21 ||
        e[3]->size != 0x300130 || e[4]->type != MF_ENTRY_TYPE_SHIM)
        return false;
    static const char *const names[] = {"Android", "Linux", "sheng-dtb", "macOS"};
    for (unsigned i = 0; i < 4; ++i)
        if (e[i]->name_len != strlen(names[i]) || memcmp(e[i]->name, names[i], e[i]->name_len))
            return false;
    const uint8_t *a = base + e[3]->offset;
    uint64_t destination, size;
    memcpy(&destination, a + 8, sizeof(destination));
    memcpy(&size, a + 16, sizeof(size));
    return destination == UINT64_C(0xa7100000) && size == e[3]->size &&
           memcmp(a + 56, "ARM\x64", 4) == 0;
}

/* GKI may carry the slot only in the bootconfig, which the menu never
 * dereferences. Do not invent a slot when it is absent or ambiguous. */
static inline const char *lapis_slot_label(const char *cmd)
{
    const char *slot = NULL;
    static const char prefix[] = "androidboot.slot_suffix=_";
    while (cmd && *cmd) {
        while (*cmd == ' ') ++cmd;
        size_t len = 0;
        while (cmd[len] && cmd[len] != ' ') ++len;
        if (len == sizeof(prefix) && !memcmp(cmd, prefix, sizeof(prefix) - 1)) {
            char letter = cmd[len - 1];
            if ((letter != 'a' && letter != 'b') || slot) return "-";
            slot = letter == 'a' ? "A" : "B";
        }
        cmd += len;
    }
    return slot ? slot : "-";
}
