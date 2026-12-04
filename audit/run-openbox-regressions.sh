#!/usr/bin/env bash
# Интеграционная проверка порядка запуска и восемь тестов готовности Openbox.
set -euo pipefail
scripts="$NLB_REPO/tools/cloud"
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$NLB_REPO" "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
export PYTHONPATH="$NLB_REPO/tests/differential"
exec python3 -B -m unittest -v \
    test_instead_x11.CaptureTests.test_player_waits_past_ewmh_until_openbox_startup_marker \
    test_instead_x11.OpenboxReadinessTests
