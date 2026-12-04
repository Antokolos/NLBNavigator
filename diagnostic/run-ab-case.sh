#!/usr/bin/env bash
# Один INSTEAD-прогон из диагностической копии. Следующий вариант выбирает Тестировщик.
set -euo pipefail
umask 077
[[ $# == 4 ]] || { echo 'Использование: run-ab-case.sh A|B CHECKOUT PREFIX RUN_ROOT' >&2; exit 2; }
mode=$1
case $mode in
    A) export NLB_DIAG_OPENBOX_DELAY=0 ;;
    B) export NLB_DIAG_OPENBOX_DELAY=0.75 ;;
    *) exit 2 ;;
esac
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
export NLB_REPO=$2 NLB_CLOUD_ROOT=$3 NLB_RUN_ROOT=$4
export NLB_CLOUD_RECIPE_REF=618c1f30d54d77b75d9b6710dbc0be0ac094e376
cd -- "$NLB_REPO"
[[ "$PWD" == "$NLB_REPO" && "$(git rev-parse HEAD)" == "$NLB_CLOUD_RECIPE_REF" ]]
[[ -z "$(git --no-optional-locks status --porcelain)" ]]
scripts="$NLB_REPO/tools/cloud"
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$NLB_REPO" "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
python3 -B "$scripts/common.py" verify-data "$NLB_CLOUD_ROOT/test-data" "$NLB_CLOUD_ROOT/ready.json"

run=$(mktemp -d "$NLB_RUN_ROOT/openbox-$mode.XXXXXXXX")
printf 'Результаты: %s\n' "$run"
printf '%s\n' "$NLB_DIAG_OPENBOX_DELAY" >"$run/delay.txt"
git archive --format=tar --prefix=checkout/ --output="$run/runner.tar" "$NLB_CLOUD_RECIPE_REF" \
    tests/differential tools/check_state_log.py
mkdir "$run/snapshot"
copy=$(python3 -B "$scripts/common.py" unpack "$run/runner.tar" "$run/snapshot")
patch --batch --forward -p1 -d "$copy" <"$here/diagnostic-delay.diff" >"$run/patch.log" 2>&1
if diff -u --label a/tests/differential/run_route.py --label b/tests/differential/run_route.py \
    "$NLB_REPO/tests/differential/run_route.py" "$copy/tests/differential/run_route.py" >"$run/applied.diff"; then
    echo 'Диагностическое изменение отсутствует' >&2; exit 1
else
    rc=$?
    [[ "$rc" == 1 ]]
fi
if [[ -n "${NLB_DIAG_WM_OBSERVER:-}" ]]; then
    python3 -B "$scripts/common.py" path "$NLB_DIAG_WM_OBSERVER"
    [[ -f "$NLB_DIAG_WM_OBSERVER" ]]
    export NLB_DIAG_REAL_OPENBOX="$NLB_CLOUD_ROOT/debian/usr/bin/openbox"
    mkdir "$run/shim"
    install -m 700 "$here/openbox-observer.sh" "$run/shim/openbox"
    export PATH="$run/shim:$PATH"
    printf '%s\n' 'Openbox с наблюдателем' >"$run/observer.txt"
fi
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
command=(python3 -B "$copy/tests/differential/run_route.py"
    --route "$NLB_REPO/tests/differential/routes/wolfman-opening.json"
    --runtime instead --isolated-x11 --timeout 360
    --instead-binary "$NLB_CLOUD_ROOT/instead/bin/sdl-instead"
    --game "$NLB_CLOUD_ROOT/test-data/instead-am_i_a_monster_vn"
    --base-theme "$NLB_CLOUD_ROOT/test-data/instead/themes/default" --output "$run/game")
printf '%q ' "${command[@]}" >"$run/route.command"
printf '\n' >>"$run/route.command"
rc=0
"${command[@]}" >"$run/route.log" 2>&1 || rc=$?
printf '%s\n' "$rc" >"$run/route.exit"
printf 'INSTEAD %s, exit=%s\n' "$mode" "$rc"
exit "$rc"
