#!/usr/bin/env bash
# Один парный wolfman-opening через штатный раннер.
set -euo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
repo=${NLB_REPO:-/workspace/NLBNavigator}
run_root=${NLB_RUN_ROOT:-/workspace/nlb-cloud/runs}
[[ $# == 1 ]] || { echo 'Укажите полный путь к nlb_sdl из build.sh.' >&2; exit 2; }
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$repo" "$prefix" "$run_root"
out=$(bash "$scripts/maintenance.sh" --new-run)
printf 'Парный smoke: %s\n' "$out"
export MAGICK_THREAD_LIMIT=2 XDG_STATE_HOME="$out/state"
mkdir -m 700 "$XDG_STATE_HOME"
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
exec python3 -B "$scripts/smoke.py" "$repo" "$1" "$out"
