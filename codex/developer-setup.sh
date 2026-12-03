set -euo pipefail
export NLB_REPO=/workspace/NLBNavigator
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=618c1f30d54d77b75d9b6710dbc0be0ac094e376
cd "$NLB_REPO"
[[ "$NLB_CLOUD_RECIPE_REF" =~ ^[a-f0-9]{40}$ ]]
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- tools/cloud tests/differential/save_load_process.py
test -z "$(git --no-optional-locks status --porcelain -- tools/cloud tests/differential/catalog.json tests/differential/save_load_process.py)"
exec bash tools/cloud/setup.sh --profile developer
