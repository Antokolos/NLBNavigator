#!/usr/bin/env bash
set -euo pipefail
umask 077
w=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cat "$w/runtime-path.txt")
test "$(realpath -e "$root")" = "$root" && [[ "$root" == /dev/shm/nlb-wolves-accept.* ]]
e="$w/evidence"
source "$w/log.sh"
cd "$root/repo"
test "$(git rev-parse HEAD)" = 1bb09eae84159944b37fc343814ee5ba89fe36a9
test -x "$root/build/nlb_sdl"
test -z "$(git --no-optional-locks status --porcelain --untracked-files=all)"
export NLB_REPO=/workspace/work/wolfman-p2.9VCp07Za/checkout
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export TMPDIR="$root/tmp" PYTHONDONTWRITEBYTECODE=1 MAGICK_THREAD_LIMIT=2
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
unset NLB_TEST_INSTEAD_AUTO_ENTRY_LOG NLB_TEST_SDL_AUTO_ENTRY_LOG BUNDLE
source /workspace/nlb-cloud/v1/activate.sh
data="$NLB_ENV/test-data"
cp "$root/developer/repro/"{run-positive.sh,run-controls.sh} "$root/"
cp "$root/developer/repro/"{make-fixtures.py,cancel.lua} "$root/fixtures/"
mkdir -p -m 700 "$root/profiles"
profile() {
 local p="$root/profiles/$1"
 mkdir -m 700 "$p" "$p/config" "$p/cache" "$p/data" "$p/state" "$p/runtime"
 export HOME="$p" XDG_CONFIG_HOME="$p/config" XDG_CACHE_HOME="$p/cache" XDG_DATA_HOME="$p/data"
 export XDG_STATE_HOME="$p/state" XDG_RUNTIME_DIR="$p/runtime"
}
positive() {
 local engine=$1
 profile "positive-$engine"
 if [[ $engine == instead ]]; then
  export BUNDLE="$root/instead-positive-inputs"
 fi
 run "positive-$engine" bash "$root/run-positive.sh" "$engine"
}
control() {
 profile "$1"
 run "$1" bash "$root/run-controls.sh" "$1"
}
disabled() {
 local engine=$1
 local out="$root/disabled-$engine"
 mkdir -m 700 "$out"
 profile "disabled-$engine"
 local flags=()
 if [[ $engine == sdl ]]; then
  flags=(--runtime nlbnavigator --player "$root/build/nlb_sdl" --book "$data/wolfman" --theme "$data/instead-am_i_a_monster_vn/themes/default")
 else
  flags=(--runtime instead --instead-binary "$NLB_ENV/instead/bin/sdl-instead" --game "$data/instead-am_i_a_monster_vn")
 fi
 run "disabled-$engine" env -u NLB_TEST_INSTEAD_AUTO_ENTRY_LOG -u NLB_TEST_SDL_AUTO_ENTRY_LOG \
     timeout 260 xvfb-run -a -s '-screen 0 1920x1080x24' -e "$out/xvfb.log" dbus-run-session -- \
     python3 -B tests/differential/run_route.py "${flags[@]}" \
     --route tests/differential/routes/wolfman-forest-wolfiness-two-right.json --output "$out" \
     --base-theme "$data/instead/themes/default" --timeout 240
}
wait_for_pair() {
 local left=$1 right=$2 l=0 r=0
 wait "$left" || l=$?
 wait "$right" || r=$?
 printf 'paired group: left=%s right=%s\n' "$l" "$r"
}
copy_text() {
 local from=$1 to=$2
 shift 2
 mkdir -p "$to"
 for name in "$@"; do
  if [[ -f "$from/$name" ]]; then
   cp -- "$from/$name" "$to/"
  fi
 done
}
collect() {
 local stage=$1
 case "$stage" in
  positive)
    copy_text "$root/evidence/sdl" "$e/positive-sdl" state-log.jsonl route-report.json route.script runner.log playthrough.log
    copy_text "$root/evidence" "$e/positive-sdl" route.json sdl.xvfb.log
    if [[ -f "$root/evidence/sdl.events.jsonl" ]]; then cp "$root/evidence/sdl.events.jsonl" "$e/positive-sdl/events.jsonl"; fi
    copy_text "$root/instead-positive-inputs/instead" "$e/positive-instead" instead-state.tsv instead-state.partial.tsv route-report.json progress.json failure.jsonl x11-diagnostics.jsonl session.log
    copy_text "$root/instead-positive-inputs" "$e/positive-instead" route.json instead.xvfb.log
    if [[ -f "$root/instead-positive-inputs/instead/instead-game-overlay/.nlb-test-auto-entry.jsonl" ]]; then
      cp "$root/instead-positive-inputs/instead/instead-game-overlay/.nlb-test-auto-entry.jsonl" "$e/positive-instead/events.jsonl"
    fi
    ;;
  controls)
    for engine in sdl-cancel sdl-nested; do
      copy_text "$root/$engine" "$e/$engine" state-log.jsonl route.script events.jsonl xvfb.log
    done
    copy_text "$root/instead-cancel/runtime" "$e/instead-cancel" instead-state.tsv instead-state.partial.tsv route-report.json progress.json failure.jsonl x11-diagnostics.jsonl session.log
    copy_text "$root/instead-cancel" "$e/instead-cancel" route.json xvfb.log
    if [[ -f "$root/instead-cancel/runtime/instead-game-overlay/.nlb-test-auto-entry.jsonl" ]]; then
      cp "$root/instead-cancel/runtime/instead-game-overlay/.nlb-test-auto-entry.jsonl" "$e/instead-cancel/events.jsonl"
    fi
    ;;
  disabled)
    copy_text "$root/disabled-sdl" "$e/disabled-sdl" state-log.jsonl route-report.json route.script runner.log xvfb.log
    copy_text "$root/disabled-instead" "$e/disabled-instead" instead-state.tsv instead-state.partial.tsv route-report.json progress.json failure.jsonl x11-diagnostics.jsonl session.log xvfb.log
    ;;
 esac
}
case "${1:?stage}" in
 prepare) ;;
 positive)
   positive sdl & left=$!
   positive instead & right=$!
   wait_for_pair "$left" "$right"
   collect positive
   ;;
 controls)
   run fixtures python3 -B "$root/fixtures/make-fixtures.py" "$data" "$root/fixtures"
   (control sdl-cancel || :; control sdl-nested) & left=$!
   control instead-cancel & right=$!
   wait_for_pair "$left" "$right"
   collect controls
   ;;
 disabled)
   disabled sdl & left=$!
   disabled instead & right=$!
   wait_for_pair "$left" "$right"
   collect disabled
   ;;
esac
