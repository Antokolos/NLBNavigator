#!/usr/bin/env bash
set -euo pipefail
umask 077
root=/workspace/pr82-openbox-ab.XZTknqex
r=$NLB_REPO
p=$NLB_CLOUD_ROOT
o="$root/runs"
export NLB_RUN_ROOT="$o"
unset NLB_DIAG_OPENBOX_DELAY NLB_DIAG_WM_OBSERVER LD_PRELOAD
cd "$r"
[[ "$(git --no-optional-locks rev-parse HEAD)" == "$NLB_CLOUD_RECIPE_REF" && -z "$(git --no-optional-locks status --porcelain)" ]]
scripts="$r/tools/cloud"
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$r" "$p" "$o"
python3 -B tools/cloud/common.py verify-data "$p/test-data" "$p/ready.json"
run=$(mktemp -d "$o/candidate.XXXXXXXX")
printf 'Результаты: %s\n' "$run"
git archive --format=tar --prefix=checkout/ --output="$run/runner.tar" "$NLB_CLOUD_RECIPE_REF" tests/differential tools/check_state_log.py
mkdir "$run/snapshot"
copy=$(python3 -B tools/cloud/common.py unpack "$run/runner.tar" "$run/snapshot")
patch --batch --forward -p1 -d "$copy" <"$root/diagnostic/candidate-openbox-startup.diff" >"$run/patch.log" 2>&1
for file in tests/differential/instead_x11.py tests/differential/run_route.py; do
    rc=0
    diff -u --label "a/$file" --label "b/$file" "$r/$file" "$copy/$file" >>"$run/applied.diff" || rc=$?
    [[ $rc -eq 1 ]]
done
# Единственные различия восстановленных исходников — два файла из предоставленного diff.
python3 -B - "$copy" "$r" <<'PY' >"$run/changed-files.txt"
from pathlib import Path
import sys
copy,source=map(Path,sys.argv[1:])
allowed={'tests/differential/instead_x11.py','tests/differential/run_route.py'}
changed={str(p.relative_to(copy)) for p in copy.rglob('*') if p.is_file()
         and p.read_bytes() != (source/p.relative_to(copy)).read_bytes()}
assert changed == allowed, changed
print(*sorted(changed),sep='\n')
PY
test -z "${LD_PRELOAD-}${NLB_DIAG_OPENBOX_DELAY-}${NLB_DIAG_WM_OBSERVER-}"
printf 'LD_PRELOAD unset\nNLB_DIAG_OPENBOX_DELAY unset\nNLB_DIAG_WM_OBSERVER unset\n' >"$run/diagnostic-env.txt"
argv=(python3 -B "$copy/tests/differential/run_route.py"
  --route "$r/tests/differential/routes/wolfman-opening.json"
  --runtime instead --isolated-x11 --timeout 360 --instead-binary "$p/instead/bin/sdl-instead"
  --game "$p/test-data/instead-am_i_a_monster_vn" --base-theme "$p/test-data/instead/themes/default" --output "$run/game")
printf '%q ' "${argv[@]}" >"$run/route.command"
printf '\n' >>"$run/route.command"
rc=0
"${argv[@]}" >"$run/route.log" 2>&1 || rc=$?
printf '%s\n' "$rc" >"$run/route.exit"
printf 'Кандидат exit=%s\n' "$rc"
exit "$rc"
