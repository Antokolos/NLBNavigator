set -euo pipefail
export NLB_REPO=/workspace/NLBNavigator
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
cd "$NLB_REPO"
[[ "$NLB_CLOUD_RECIPE_REF" =~ ^[a-f0-9]{40}$ ]]
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
recipe_paths=(tools/cloud tests/differential/save_load_process.py tests/differential/instead_x11.py)
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- "${recipe_paths[@]}"
test -z "$(git --no-optional-locks status --porcelain -- "${recipe_paths[@]}" tests/differential/catalog.json)"
bash tools/cloud/maintenance.sh --check tester
source "$NLB_CLOUD_ROOT/activate.sh"
