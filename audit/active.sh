#!/usr/bin/env bash
# Проверенная активация только в текущей чистой оболочке.
set -euo pipefail
scripts="$NLB_REPO/tools/cloud"
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$NLB_REPO" "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
exec "$@"
