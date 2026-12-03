#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."
work="${KZ2_PATCHED_DIR:-${KZ2_OUT:-work}/ps3recomp-patched}"
binary="$(mktemp)"
trap 'rm -f -- "$binary"' EXIT
"${CC:-cc}" -std=c11 -I"$work/libs/input" tools/runtime/test_native_keyboard_defaults.c -o "$binary"
"$binary"
