/* SPDX-License-Identifier: MIT */
#pragma once

#include "kz2_gameplay.h"

// Called before the guest starts, and only on builds with the 1.29 hooks.
void kz2_mouse_settings_install();
bool kz2_mouse_settings_enabled();
void kz2_mouse_settings_snapshot(kz2_gameplay_cfg* cfg);
