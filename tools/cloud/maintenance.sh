#!/usr/bin/env bash
set -euo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$scripts/dependencies.lock"
case "${1:-}" in
    --check)
        [[ $# == 2 ]] || exit 2
        exec bash "$scripts/setup.sh" --profile "$2" --check
        ;;
    --new-run)
        [[ $# == 1 ]] || exit 2
        root=${NLB_RUN_ROOT:-/workspace/nlb-cloud/runs}
        "$PYTHON_HOME/bin/python3" -B "$scripts/common.py" path "$root"
        "$PYTHON_HOME/bin/python3" -B "$scripts/common.py" separate "$root" \
            "${NLB_REPO:-/workspace/NLBNavigator}" "${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}"
        mktemp -d "$root/task.XXXXXXXX"
        ;;
    *) echo 'Использование: maintenance.sh --check developer|tester | --new-run' >&2; exit 2 ;;
esac
