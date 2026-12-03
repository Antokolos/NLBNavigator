#!/usr/bin/env bash
set -euo pipefail
export NLB_REPO=/workspace/NLBNavigator
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=dd97e63ac3b40dfd155e4b201d416eaefeb3fbff
cd "$NLB_REPO"
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- tools/cloud tests/differential/save_load_process.py
test -z "$(git --no-optional-locks status --porcelain -- tools/cloud tests/differential/catalog.json tests/differential/save_load_process.py)"
exec bash tools/cloud/setup.sh --profile developer
