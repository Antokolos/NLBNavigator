#!/usr/bin/env bash
set -eu -o pipefail
umask 077
export NLB_REPO=/workspace/NLBNavigator NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export PYTHONDONTWRITEBYTECODE=1
cd "$NLB_REPO"
p=/workspace/work/reviewer-retry.wkXDvovR/package
py=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3
run() {
 local label=$1 rc=0
 shift
 "$@" >"$p/logs/$label.log" 2>&1 || rc=$?
 printf '%s\t%s\n' "$label" "$rc" >>"$p/exits.tsv"
 echo "$label $rc"
 if ((rc)); then tail -20 "$p/logs/$label.log"; fi
 return "$rc"
}

run start bash "$p/start.sh"
run maintenance bash tools/cloud/maintenance.sh --check tester
run doctor bash tools/cloud/doctor.sh
source "$NLB_CLOUD_ROOT/activate.sh"
run new-run bash tools/cloud/maintenance.sh --new-run
b=$(cat "$p/logs/new-run.log")
test ! -e "$b/build"
run build bash tools/cloud/build.sh "$b/build"
cp "$b/build/build-manifest.json" "$b/build/nlb-sdl-ldd.txt" "$p/"
mkdir -m 700 "$b/test-home"
export HOME="$b/test-home"
export XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache" XDG_DATA_HOME="$HOME/data" XDG_STATE_HOME="$HOME/state" TMPDIR="$HOME/tmp"
mkdir -m 700 "$HOME"/{config,cache,data,state,tmp}
run ctest ctest --test-dir "$b/build" --output-on-failure
run python python3 -B -m unittest discover -s tests/differential -p 'test_*.py'
run lua bash tools/cloud/check-lua.sh
run catalog python3 -B tests/differential/validate_catalog.py
run static-d1-d5 python3 -B tests/differential/check_wolfman_paired_save_load.py --check --output "$b/matrix-check"
run smoke bash tools/cloud/smoke.sh "$b/build/nlb_sdl"
run final-status git --no-optional-locks status --porcelain --untracked-files=all
test ! -s "$p/logs/final-status.log"
run diff git diff --check
