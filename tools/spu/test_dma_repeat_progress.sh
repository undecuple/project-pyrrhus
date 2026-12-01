#!/usr/bin/env bash
# KZ2 host test for patch 7024 (issue #118): the DMA repeat watchdog with and without KZ2_DMA_REPEAT_PROGRESS
# (tools/spu/test_dma_repeat_progress.c). Needs work/ps3recomp-patched (SPU_TREE=DIR); SKIP without it.
#   nix develop --command tools/sandbox.sh -- tools/spu/test_dma_repeat_progress.sh
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; O="$ROOT/work/spu"; mkdir -p "$O"
T="${SPU_TREE:-$ROOT/${KZ2_OUT:-work}/ps3recomp-patched}"
[[ -f "$T/runtime/spu/spu_channels.c" ]] || { echo "SKIP: no patched toolkit at $T"; exit 0; }
grep -q "KZ2_DMA_REPEAT_PROGRESS" "$T/runtime/spu/spu_dma.h" || { echo "FAIL: patch 7024 not in $T"; exit 1; }
B="runtime/spu/spu_drain.c runtime/spu/spu_lockstep.c runtime/spu/spu_coherency.c runtime/spu/spu_workload.c runtime/spu/spurs_policy.c runtime/spu/spurs_job.c runtime/spu/spu_tsp_weak.c runtime/spu/spu_vm_pagemap.c runtime/spu/spurs_policy_blob_weak.c runtime/spu/spu_interp.c runtime/platform/win32_compat.c"
extra=""; [[ -f "$T/runtime/diag/kz3_wait_acct.c" ]] && extra="runtime/diag/kz3_wait_acct.c -I runtime/diag"
rm -f "$O/t_dma_repeat_progress"
(cd "$T" && gcc -std=gnu17 -O1 -UNDEBUG -w -pthread -I include -I runtime/spu -I runtime/ppu -I runtime/platform \
    -o "$O/t_dma_repeat_progress" "$ROOT/tools/spu/test_dma_repeat_progress.c" $B $extra -lm 2>&1 | grep -m8 error)
[[ -x "$O/t_dma_repeat_progress" ]] || { echo "FAIL: build"; exit 1; }
rc=0
for mode in off on; do
  sw=(); [[ $mode == on ]] && sw=(KZ2_DMA_REPEAT_PROGRESS=1)
  out="$(timeout 120 env -u KZ2_DMA_REPEAT_PROGRESS -u KZ2_DMA_REPEAT_PROGRESS_MS -u SPU_DMA_REPEAT_LIMIT \
         -u SPU_DMA_REPEAT_SECS -u SPU_DMA_REPEAT_BACKOFF_MS -u SPU_DMA_REPEAT_LOG "${sw[@]}" \
         "$O/t_dma_repeat_progress" "$mode" 2>"$O/t_dma_repeat_progress.$mode.err")"
  r=$?; echo "$out" | tail -6
  halts="$(grep -c 'identical transfers' "$O/t_dma_repeat_progress.$mode.err")"
  [[ "$halts" == 1 ]] || { echo "FAIL ($mode): $halts halts reported, want 1"; r=1; }
  [[ $r == 0 ]] || rc=1
done
[[ $rc == 0 ]] && echo PASS || echo FAIL
exit $rc
