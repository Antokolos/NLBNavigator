#!/usr/bin/env bash
set -euo pipefail
r=/workspace/pr82-openbox-ab.XZTknqex
prior=/workspace/pr82-tester-ab.ixO2WGZQ
old=/workspace/scratch/pr82-tester-acceptance.mnkvHIO0
id=$1; variant=$2
[[ "$id" =~ ^[0-9]{2}-[A-Za-z-]+$ ]]
o="$r/runs"
test -d "$o"
mkdir -m700 "$r/private-$id"
command=(env -u BASH_ENV -u NLB_DIAG_WM_OBSERVER -u LD_PRELOAD -u NLB_DIAG_OPENBOX_DELAY)
if [[ $# == 3 ]]; then command+=("NLB_DIAG_WM_OBSERVER=$3"); fi
command+=(bash --noprofile --norc "$prior/clean-shell.sh" "$r/private-$id" bash "$r/diagnostic/run-ab-case.sh"
          "$variant" "$old/checkout" "$old/prefix-tester" "$o")
printf '%q ' "${command[@]}" >"$o/$id.command"
printf '\n' >>"$o/$id.command"
rc=0
"${command[@]}" >"$o/$id.log" 2>&1 || rc=$?
printf '%s\n' "$rc" >"$o/$id.exit"
printf '%s exit=%s\n' "$id" "$rc"
cat "$o/$id.log"
exit "$rc"
