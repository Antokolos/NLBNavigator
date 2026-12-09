set -euo pipefail
cd "$NLB_REPO"
[[ "$NLB_CLOUD_RECIPE_REF" =~ ^[a-f0-9]{40}$ ]]
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
recipe_paths=(tools/cloud tests/differential/save_load_process.py tests/differential/instead_x11.py)
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- "${recipe_paths[@]}"
test -z "$(git --no-optional-locks status --porcelain -- "${recipe_paths[@]}" tests/differential/catalog.json)"
bash tools/cloud/maintenance.sh --check tester
source "$NLB_CLOUD_ROOT/activate.sh"
test "$NLB_CLOUD_PROFILE" = tester
printf 'NLB_ENV=%s NLB_CLOUD_PROFILE=%s NLB_JOBS=%s\n' "$NLB_ENV" "$NLB_CLOUD_PROFILE" "$NLB_JOBS"
