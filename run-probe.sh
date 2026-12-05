#!/usr/bin/env bash
set -euo pipefail
umask 077
task=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
export NLB_REPO=/workspace/NLBNavigator NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
cd "$NLB_REPO"
paths=(tools/cloud tests/differential/save_load_process.py tests/differential/instead_x11.py)
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- "${paths[@]}"
test -z "$(git --no-optional-locks status --porcelain -- "${paths[@]}" tests/differential/catalog.json)"
bash tools/cloud/maintenance.sh --check developer > "$task/maintenance.log" 2>&1
source "$NLB_CLOUD_ROOT/activate.sh"
python3 -B "$task/transport_probe.py"
