#!/usr/bin/env bash
# Наблюдение ограничено дочерним Openbox и штатным журналом openbox.log.
set -euo pipefail
exec env LD_PRELOAD="$NLB_DIAG_WM_OBSERVER" "$NLB_DIAG_REAL_OPENBOX" "$@"
