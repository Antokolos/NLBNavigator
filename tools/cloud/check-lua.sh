#!/usr/bin/env bash
set -euo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
repo=${NLB_REPO:-/workspace/NLBNavigator}
prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
run_root=${NLB_RUN_ROOT:-/workspace/nlb-cloud/runs}
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$repo" "$prefix" "$run_root"
out=$(bash "$scripts/maintenance.sh" --new-run)
printf 'Lua lifecycle: %s\n' "$out"
lib="$NLB_ENV/debian/usr/lib/x86_64-linux-gnu"
gcc -o "$out/lua-run" "$scripts/lua-run.c" -I"$NLB_ENV/debian/usr/include/luajit-2.1" \
    -L"$lib" -Wl,-rpath,"$lib" -lluajit-5.1
for name in unchanged cmd fmt both nested scene repeat inflight global-reset append new-file; do
    mkdir -m 700 "$out/$name"
    rc=0
    "$out/lua-run" "$repo/tests/differential/check_instead_trace_lifecycle.lua" \
        "$repo/tests/differential/instead_trace.lua" "$out/$name" "$name" >"$out/$name/result.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$name" "$rc" | tee -a "$out/exit-codes.tsv"
    if (( rc )); then cat "$out/$name/result.log"; exit "$rc"; fi
done
