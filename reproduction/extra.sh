#!/usr/bin/env bash
set -euo pipefail
umask 077
w=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cat "$w/runtime-path.txt")
test "$(realpath -e "$root")" = "$root" && [[ "$root" == /dev/shm/nlb-wolves-accept.* ]]
e="$w/evidence"
cd "$root/repo"
source "$w/log.sh"
export NLB_REPO=/workspace/work/wolfman-p2.9VCp07Za/checkout
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
source /workspace/nlb-cloud/v1/activate.sh
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
unset NLB_TEST_INSTEAD_AUTO_ENTRY_LOG NLB_TEST_SDL_AUTO_ENTRY_LOG
export TMPDIR="$root/tmp" PYTHONDONTWRITEBYTECODE=1 MAGICK_THREAD_LIMIT=2
data="$NLB_ENV/test-data"
stage=$1
out="$root/$stage"
dest="$e/$stage"
mkdir -m 700 "$out" "$dest"
export HOME="$out/home" XDG_CONFIG_HOME="$out/home/config" XDG_CACHE_HOME="$out/home/cache"
export XDG_DATA_HOME="$out/home/data" XDG_STATE_HOME="$out/home/state" XDG_RUNTIME_DIR="$out/home/runtime"
mkdir -m 700 "$HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$XDG_RUNTIME_DIR"
case "$stage" in
 actual-instead-redraw)
  input="$out/game"
  run redraw-fixture python3 -B - "$data/instead-am_i_a_monster_vn" "$input" "$w/redraw.lua" <<'PY'
from pathlib import Path
import sys
source, target, control = map(Path, sys.argv[1:])
target.mkdir(mode=0o700)
for p in source.iterdir():
    if p.name not in {".git", "module_ru.lua"}:
        (target/p.name).symlink_to(p)
(target/"module_ru.lua").write_bytes((source/"module_ru.lua").read_bytes() + b"\n" + control.read_bytes())
PY
  export NLB_TEST_INSTEAD_AUTO_ENTRY_LOG="$out/runtime/instead-game-overlay/.nlb-test-auto-entry.jsonl"
  rc=0
  run "$stage" timeout 260 xvfb-run -a -s '-screen 0 1920x1080x24' -e "$out/xvfb.log" dbus-run-session -- \
    python3 -B tests/differential/run_route.py --runtime instead --game "$input" \
    --instead-binary "$NLB_ENV/instead/bin/sdl-instead" --route "$root/instead-positive-inputs/route.json" \
    --output "$out/runtime" --base-theme "$data/instead/themes/default" --timeout 240 || rc=$?
  for f in instead-state.tsv instead-state.partial.tsv route-report.json session.log failure.jsonl progress.json x11-diagnostics.jsonl; do
    if [[ -f "$out/runtime/$f" ]]; then cp -- "$out/runtime/$f" "$dest/"; fi
  done
  if [[ -f "$NLB_TEST_INSTEAD_AUTO_ENTRY_LOG" ]]; then cp "$NLB_TEST_INSTEAD_AUTO_ENTRY_LOG" "$dest/events.jsonl"; fi
  exit "$rc"
  ;;
 sdl-primary-write-failure)
  printf 'settle:1\n' > "$out/route.script"
  cp "$out/route.script" "$dest/"
  export NLB_TEST_SDL_AUTO_ENTRY_LOG="$out/new-events.jsonl"
  rc=0
  run "$stage" timeout 40 xvfb-run -a -s '-screen 0 1920x1080x24' -e "$out/xvfb.log" dbus-run-session -- \
    "$root/build/nlb_sdl" "$data/wolfman" explore vn --no-sound \
    --theme "$data/instead-am_i_a_monster_vn/themes/default" --base-theme "$data/instead/themes/default" \
    --lang ru --window 1920x1080 --script "$out/route.script" --state-log /dev/full || rc=$?
  cp "$out/new-events.jsonl" "$dest/events.jsonl"
  test "$rc" -eq 2
  run sdl-primary-write-error grep -F 'Не записан снимок --state-log' "$e/logs/$stage.stderr"
  ;;
 sdl-diagnostic-write-failure|sdl-nested-diagnostic-failure)
  run "$stage-shim-build" gcc -shared -fPIC -Wall -Wextra -o "$out/write-fault.so" "$w/write-fault.c"
  python3 -B - "$root/evidence/sdl/route.script" "$out/route.script" "$stage" <<'PY2'
from pathlib import Path
import sys
source, output = map(Path, sys.argv[1:3])
lines = source.read_text().splitlines()
last = max(i for i, line in enumerate(lines) if line == "clickchoice:1")
command = "advance-until:page_change,1,400,347" if sys.argv[3] == "sdl-nested-diagnostic-failure" else lines[last]
output.write_text("\n".join([s for s in lines[:last] if not s.startswith("shot:")] + [command]) + "\n")
PY2
  cp "$out/route.script" "$dest/"
  event="$out/events.jsonl"
  rc=0
  run "$stage" timeout 140 xvfb-run -a -s '-screen 0 1920x1080x24' -e "$out/xvfb.log" dbus-run-session -- \
    env "NLB_TEST_SDL_AUTO_ENTRY_LOG=$event" "NLB_ACCEPT_FAIL_PATH=$event" "LD_PRELOAD=$out/write-fault.so" \
    "$root/build/nlb_sdl" "$data/wolfman" explore vn --no-sound \
    --theme "$data/instead-am_i_a_monster_vn/themes/default" --base-theme "$data/instead/themes/default" \
    --lang ru --window 1920x1080 --script "$out/route.script" --state-log "$out/state-log.jsonl" \
    --state-vars wolfiness,hp || rc=$?
  cp "$out/"{events.jsonl,state-log.jsonl} "$dest/"
  test "$rc" -eq 2
  run "$stage-marker" grep -F 'ACCEPT_FAULT snapshot_begin write to open diagnostic fd returned ENOSPC' "$e/logs/$stage.stderr"
  run "$stage-error" grep -F 'Не записан snapshot_begin' "$e/logs/$stage.stderr"
  ;;
esac
