#!/usr/bin/env bash
set -uo pipefail
root=/workspace/scratch/pr82-tester-acceptance.mnkvHIO0
record() { python3 "$root/record.py" "$@"; }
clean() {
  local label=$1; shift
  record "$label" bash --noprofile --norc "$root/tester-shell.sh" "$@"
}
active() {
  local label=$1; shift
  clean "$label" bash --noprofile --norc -c 'source "$NLB_CLOUD_ROOT/activate.sh"; exec "$@"' _ "$@"
}
failed=0
clean inventory-after-setup python3 -B "$root/prefix-inventory.py" after-setup || exit 1
clean setup-repeat bash tools/cloud/setup.sh --profile tester || failed=1
clean inventory-after-repeat python3 -B "$root/prefix-inventory.py" after-repeat || failed=1
clean maintenance bash tools/cloud/maintenance.sh --check tester || failed=1
clean inventory-after-maintenance python3 -B "$root/prefix-inventory.py" after-maintenance || failed=1
clean activation bash --noprofile --norc "$root/activation-check.sh" || failed=1
clean allocate-run bash tools/cloud/maintenance.sh --new-run || exit 1
task=$(cat "$root/logs/allocate-run.log")
[[ "$task" == "$root/runs/task."* && -d "$task" ]] || exit 1
if clean build bash tools/cloud/build.sh "$task/build"; then
  active ctest ctest --test-dir "$task/build" --output-on-failure || failed=1
else
  failed=1
fi
active unit python3 -B -m unittest discover -s tests/differential -p 'test_*.py' || failed=1
clean lua bash tools/cloud/check-lua.sh || failed=1
active catalog python3 -B tests/differential/validate_catalog.py || failed=1
active matrix-check python3 -B tests/differential/check_wolfman_paired_save_load.py --check --output "$task/matrix-check" || failed=1
if [[ -s "$task/build/build-manifest.json" ]]; then
  clean smoke bash tools/cloud/smoke.sh "$task/build/nlb_sdl" || failed=1
fi
clean inventory-final python3 -B "$root/prefix-inventory.py" final || failed=1
clean tracked-final bash -c 'git status --porcelain; test -z "$(git --no-optional-locks status --porcelain)"; git rev-parse HEAD; git diff --check b3102cf5dc771f062e8eed727d6b18c9dd85c28d..HEAD' || failed=1
exit "$failed"
