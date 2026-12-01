#!/usr/bin/env bash
# KZ2 host test for patch 7025 (issue #121): the decaying reserved-line bitmap, with and without KZ2_COH_DECAY_MS
# (tools/spu/test_coh_decay.c). Needs work/ps3recomp-patched (SPU_TREE=DIR); SKIP without it.
#   nix develop --command tools/sandbox.sh -- tools/spu/test_coh_decay.sh
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; O="$ROOT/work/spu"; mkdir -p "$O"
T="${SPU_TREE:-$ROOT/${KZ2_OUT:-work}/ps3recomp-patched}"
[[ -f "$T/runtime/spu/spu_channels.c" ]] || { echo "SKIP: no patched toolkit at $T"; exit 0; }
grep -q "KZ2_COH_DECAY_MS" "$T/runtime/spu/spu_coherency.c" || { echo "FAIL: patch 7025 not in $T"; exit 1; }
B="runtime/spu/spu_drain.c runtime/spu/spu_lockstep.c runtime/spu/spu_coherency.c runtime/spu/spu_workload.c runtime/spu/spurs_policy.c runtime/spu/spurs_job.c runtime/spu/spu_tsp_weak.c runtime/spu/spu_vm_pagemap.c runtime/spu/spurs_policy_blob_weak.c runtime/spu/spu_interp.c runtime/platform/win32_compat.c"
extra=""; [[ -f "$T/runtime/diag/kz3_wait_acct.c" ]] && extra="runtime/diag/kz3_wait_acct.c -I runtime/diag"
rm -f "$O/t_coh_decay"
(cd "$T" && gcc -std=gnu17 -O2 -w -pthread -DPS3RECOMP_LL_STRIPED=1 -I include -I runtime/spu -I runtime/ppu \
    -I runtime/platform -o "$O/t_coh_decay" "$ROOT/tools/spu/test_coh_decay.c" $B $extra -lm 2>&1 | grep -m8 error)
[[ -x "$O/t_coh_decay" ]] || { echo "FAIL: build"; exit 1; }
rc=0
out="$(timeout 300 env -u KZ2_COH_DECAY_MS -u KZ2_COH_DECAY_LOG "$O/t_coh_decay" off 2>/dev/null)" || rc=1
echo "$out" | tail -4
out="$(timeout 300 env -u KZ2_COH_DECAY_LOG KZ2_COH_DECAY_MS=100000 "$O/t_coh_decay" on 2>/dev/null)" || rc=1
echo "$out" | tail -8
[[ $rc == 0 ]] && echo PASS || echo FAIL
exit $rc
