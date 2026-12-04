#!/usr/bin/env bash
set -euo pipefail
output=$1
prefix="$NLB_CLOUD_ROOT"
old=/workspace/nlb-environment
source "$old/activate.sh"
[[ "$NLB_ENV" == "$old" ]]
engine="$old/instead/bin/sdl-instead"
cd "$NLB_REPO"
insteads=(python3 -B tests/differential/run_route.py --route tests/differential/routes/wolfman-opening.json
    --runtime instead --isolated-x11 --timeout 360 --instead-binary "$engine"
    --game "$prefix/test-data/instead-am_i_a_monster_vn" --base-theme "$prefix/test-data/instead/themes/default"
    --output "$output/game")
sha256sum "$engine" >"$output/engine.sha256"
ldd "$engine" > "$output/ldd.log"
printf '%q ' "${insteads[@]}" > "$output/route.command"
printf '\n' >>"$output/route.command"
rc=0
"${insteads[@]}" > "$output/route.log" 2>&1 || rc=$?
printf '%s\n' "$rc" > "$output/route.exit"
printf 'control-old exit=%s %s\n' "$rc" "$output"
exit "$rc"
