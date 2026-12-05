#!/usr/bin/env bash
set -uo pipefail
umask 077
export NLB_REPO=/workspace/NLBNavigator NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export GITHUB_SHA=06eb0f51d735decebc2c5efb1ddfa35ed75ad283
export GITHUB_RUN_ID=$(date +%s) GITHUB_RUN_ATTEMPT=1
out=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd "$NLB_REPO" || exit 1
base=de4f65887f145f61fa8aef14e71bc5054b0818d0
printf 'checkout=%s\nlocal_run_id=%s\nrun_attempt=%s\n' "$GITHUB_SHA" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" >"$out/attempt.log"

stage() {
    local name=$1 result=0
    shift
    printf '%s\t' "$name" >>"$out/commands.tsv"
    printf '%q ' "$@" >>"$out/commands.tsv"
    printf '\n' >>"$out/commands.tsv"
    printf '[%s] %s\n' "$(date -u +%FT%TZ)" "$name"
    "$@" >"$out/$name.log" 2>&1 || result=$?
    printf '%s\t%s\n' "$name" "$result" >>"$out/exit-codes.tsv"
    printf '[%s] %s exit=%s\n' "$(date -u +%FT%TZ)" "$name" "$result"
    return "$result"
}

verify_tree() (
    test "$(git rev-parse HEAD)" = "$GITHUB_SHA" &&
    test -z "$(git --no-optional-locks status --porcelain --untracked-files=all)" &&
    git diff --exit-code "$NLB_CLOUD_RECIPE_REF" -- tools/cloud tests/differential/save_load_process.py         tests/differential/instead_x11.py &&
    git diff --exit-code "$base" -- Source tests/differential/check_wolfman_paired_save_load.py         tests/differential/save_load_semantics.py tests/differential/wolfman_save_load_cases.py         tests/differential/catalog.json &&
    installed_ref=$(<"$NLB_CLOUD_ROOT/recipe-ref") &&
    git cat-file -e "$installed_ref^{commit}" &&
    git diff --exit-code "$NLB_CLOUD_RECIPE_REF" "$installed_ref" -- tools/cloud \
        tests/differential/save_load_process.py tests/differential/instead_x11.py &&
    printf 'recipe-ref=%s, approved recipe tree=%s\n' "$installed_ref" "$NLB_CLOUD_RECIPE_REF"
)
stage tree verify_tree || exit "$?"
stage maintenance bash tools/cloud/maintenance.sh --check developer || exit "$?"
stage activation source "$NLB_CLOUD_ROOT/activate.sh" || exit "$?"
stage run-directory bash tools/cloud/maintenance.sh --new-run || exit "$?"
run=$(<"$out/run-directory.log")
printf '%s\n' "$run"
stage build bash tools/cloud/build.sh "$run/build" || exit "$?"
stage ctest ctest --test-dir "$run/build" --output-on-failure || :
stage python python3 -B -m unittest discover -s tests/differential -p 'test_*.py' || :
stage lua bash tools/cloud/check-lua.sh || :
stage catalog python3 -B tests/differential/validate_catalog.py || :
stage static python3 -B tests/differential/check_wolfman_paired_save_load.py --check --output "$run/static" || :
stage actionlint /workspace/work/wolfman-ci.aRYj3rLT/bin/actionlint .github/workflows/nlb-sdl-test.yml || :
stage diff-check git diff --check "$base" HEAD || :
awk -F '\t' '$2 != "0" { error=1 } END { exit error }' "$out/exit-codes.tsv" || exit "$?"
PLAYER_SHA256=$(python3 -B -c 'import json,sys; p=json.load(open(sys.argv[1])); assert p["head"] == sys.argv[2]; print(p["player_sha256"])'     "$run/build/build-manifest.json" "$GITHUB_SHA") || exit "$?"
export PLAYER_SHA256
mkdir -m 700 "$run/matrix"
stage matrix bash tests/differential/ci/run_save_load.sh "$run/matrix" "$run/build/nlb_sdl"     "$NLB_CLOUD_ROOT/instead/bin/sdl-instead" "$NLB_CLOUD_ROOT/test-data" || :
stage pack python3 -B tests/differential/ci/save_load_results.py pack     --source "$run/matrix/result" --launch "$run/matrix/launch" --package "$run/evidence"     --player "$run/build/nlb_sdl" --player-sha256 "$PLAYER_SHA256" || :
stage verify-package python3 -B tests/differential/ci/save_load_results.py verify     --package "$run/evidence" --player-sha256 "$PLAYER_SHA256" || :
if [[ -d "$run/evidence" ]]; then
    stage transfer cp -R -- "$run/evidence" "$run/downloaded" || exit "$?"
    stage report env GITHUB_OUTPUT="$out/report-output.txt" python3 -B tests/differential/ci/report_results.py report         --plan '{"include":[]}' --count 0 --achievements false --save-load true --player-sha256 "$PLAYER_SHA256"         --routes "$run/no-routes" --achievement "$run/no-achievement" --matrix "$run/downloaded"         --output "$run/report-artifacts" || :
    stage report-verdict grep -Fx 'save_load_verified=true' "$out/report-output.txt" || :
fi
stage final-tree verify_tree || :
awk -F '\t' '$2 != "0" { error=1 } END { exit error }' "$out/exit-codes.tsv"
