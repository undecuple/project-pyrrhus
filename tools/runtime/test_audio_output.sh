#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
SDK="${KZ2_PATCHED_DIR:-${KZ2_OUT:-work}/ps3recomp-patched}"
OUT=work/runtime/test
mkdir -p "$OUT"
"${CC:-cc}" -std=c11 -O1 -Wall -Wextra -Werror -I"$SDK/libs/audio" -I"$SDK/libs/codec" \
    tools/runtime/test_audio_output.c -o "$OUT/test_audio_output"
"$OUT/test_audio_output"
echo "PASS WASAPI speaker layout selection PCM routing and AC3 order"
