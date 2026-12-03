/* SPDX-License-Identifier: MIT */
#include "pad_keybinds.h"
#include <assert.h>

int main(void)
{
    PadKeybinds defaults, edited, roundtrip;
    PadKbUi ui = {0};
    char serialized[16384], reply[64];

    pad_kb_defaults(&defaults);
    assert(pad_kb_format(&defaults, serialized, sizeof serialized) > 0);
    pad_kb_defaults(&roundtrip);
    assert(pad_kb_parse(&roundtrip, serialized, NULL, NULL) == 0);
    assert(memcmp(defaults.key, roundtrip.key, sizeof defaults.key) == 0);

    const int up = pad_kb_input_by_name("up", 2);
    const int cross = pad_kb_input_by_name("cross", 5);
    const int start = pad_kb_input_by_name("start", 5);
    assert(defaults.key[up][0] == 0x26);
    assert(defaults.key[cross][1] == 0x0d);
    assert(defaults.key[start][0] == 0x1b);

    edited = defaults;
    memset(edited.key, 0x41, sizeof edited.key);
    pad_kb_ui_command(&ui, &edited, "reset", reply, sizeof reply, 0);
    assert(memcmp(defaults.key, edited.key, sizeof defaults.key) == 0);
    puts("A fresh profile and Restore Defaults match every native key slot");
    return 0;
}
