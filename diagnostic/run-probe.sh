#!/usr/bin/env bash
set -euo pipefail
umask 077
w=$(cd -- "$(dirname -- "$0")" && pwd -P)
[[ $# == 3 ]] || { echo 'Использование: run-probe.sh РЕЖИМ CHECKOUT ПРЕФИКС' >&2; exit 2; }
case "$1" in default | software-hint | software-flag | stack-default) ;; *) exit 2 ;; esac
cd -- "$2"
[[ "$PWD" == "$2" && "$(git rev-parse HEAD)" == 618c1f30d54d77b75d9b6710dbc0be0ac094e376 ]]
export NLB_REPO=$PWD NLB_CLOUD_RECIPE_REF=618c1f30d54d77b75d9b6710dbc0be0ac094e376
export NLB_CLOUD_ROOT=$3
export NLB_RUN_ROOT="$w/runs"
source tools/cloud/activation-guard.sh
scripts="$PWD/tools/cloud"
nlb_activate_verified ready-prefix "$NLB_REPO" "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
python3 -B tools/cloud/common.py verify-data "$NLB_CLOUD_ROOT/test-data" "$NLB_CLOUD_ROOT/ready.json"
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
export NLB_SDL_PROBE_LIBRARY="$w/sdl2-observe.so" NLB_SDL_PROBE_ENGINE="$NLB_CLOUD_ROOT/instead/bin/sdl-instead"
export NLB_SDL_PROBE_MODE=$1
run=$(mktemp -d "$NLB_RUN_ROOT/probe-$1.XXXXXXXX")
export NLB_SDL_PROBE_STACK_TRACE="$run/poll-stack.txt"
printf '%s\n' "$run" >"$w/logs/$1.path"
arguments=(python3 -B tests/differential/run_route.py --route tests/differential/routes/wolfman-opening.json
    --runtime instead --isolated-x11 --timeout 360 --instead-binary "$w/sdl-instead"
    --game "$NLB_CLOUD_ROOT/test-data/instead-am_i_a_monster_vn" --base-theme "$NLB_CLOUD_ROOT/test-data/instead/themes/default"
    --output "$run/game")
printf '%q ' "${arguments[@]}" >"$run/route.command"
printf '\n' >>"$run/route.command"
rc=0
"${arguments[@]}" >"$run/route.log" 2>&1 || rc=$?
printf '%s\n' "$rc" >"$run/route.exit"
printf '%s exit=%s %s\n' "$1" "$rc" "$run"
if (( rc != 0 )); then tail -n 16 "$run/route.log"; fi
exit "$rc"
