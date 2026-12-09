#!/usr/bin/env bash
set -euo pipefail
umask 077
base=$(cd -- "$(dirname -- "$0")" && pwd)
export NLB_REPO="$base/checkout"
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export HOME="$base/private/home" XDG_CONFIG_HOME="$base/private/config" XDG_CACHE_HOME="$base/private/cache"
export XDG_DATA_HOME="$base/private/data" XDG_STATE_HOME="$base/private/state" TMPDIR="$base/private/tmp"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p -- "$HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$TMPDIR"
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
cd "$NLB_REPO"
out="$base/evidence"
log() {
 local name=$1 rc=0
 shift
 printf '%q ' "$@" > "$out/$name.command.txt"
 printf '\n' >> "$out/$name.command.txt"
 "$@" > "$out/$name.stdout" 2> "$out/$name.stderr" || rc=$?
 printf '%s\t%d\n' "$name" "$rc" | tee -a "$out/exit-codes.tsv"
 return "$rc"
}
inspect() {
 local path
 stat -c '%n %F %a' "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
 for path in ready.json manifest.json recipe-ref; do
   sha256sum "$NLB_CLOUD_ROOT/$path"
 done
 test "$(cat "$NLB_CLOUD_ROOT/recipe-ref")" = "$NLB_CLOUD_RECIPE_REF"
 test ! -e "$NLB_CLOUD_ROOT/jdk" && test ! -e "$NLB_CLOUD_ROOT/maven"
 for path in wolfman instead-am_i_a_monster_vn instead; do
   git -C "$NLB_CLOUD_ROOT/test-data/$path" rev-parse HEAD
   test -z "$(git -C "$NLB_CLOUD_ROOT/test-data/$path" --no-optional-locks status --porcelain --ignore-submodules=none)"
   git -C "$NLB_CLOUD_ROOT/test-data/$path" submodule status --recursive
 done
}
printf 'step\texit\n' > "$out/exit-codes.tsv"
log prefix-before inspect
log start bash --noprofile --norc /workspace/work/page42.pn8LWpsC/start-tester.sh
log maintenance bash tools/cloud/maintenance.sh --check tester
log doctor bash tools/cloud/doctor.sh
source "$NLB_CLOUD_ROOT/activate.sh"
book="$NLB_CLOUD_ROOT/test-data/wolfman"
log nlb-pages python3 -B tools/nlb_pages.py "$book" --json
log coverage-text python3 -B tests/differential/coverage_report.py "$book" --book-id wolfman
log coverage-json python3 -B tests/differential/coverage_report.py "$book" --book-id wolfman --json
log prefix-after inspect
cmp "$out/prefix-before.stdout" "$out/prefix-after.stdout"
cp "$out/nlb-pages.stdout" "$out/nlb-pages.json"
cp "$out/coverage-json.stdout" "$out/coverage-baseline.json"
cp "$out/coverage-text.stdout" "$out/coverage-baseline.md"
cp "$NLB_CLOUD_ROOT/"{ready.json,manifest.json,recipe-ref} "$out"
