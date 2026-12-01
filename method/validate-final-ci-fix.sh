set -euo pipefail
project=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$project"
final=1159bade80646125925e2239c3715ecf87a4b0e5
previous=a6128e52a4007340db7a436b0c31fc5e9de2a49e
base=0ebc446998d627cdfa2d9efa76f88393cd136f2f
test "$(git -C repo-acceptance rev-parse HEAD)" = "$final"
test -z "$(git -C repo-acceptance status --porcelain=v1)"
test "$(git -C repo-acceptance rev-parse HEAD^)" = "$previous"
git -C repo-acceptance diff --exit-code "$previous" "$final" -- . ':(exclude)tests/differential/test_instead_x11.py'
git -C repo-acceptance diff --check "$base...$final"
for kind in ci81-static-fix d1-ci-fix reused-display-ci-fix; do
    test "$(cat "logs/$kind.exit")" = 0
done
jq -e '.exit==0 and .clean and .leftover==false and .monitor_exit==0' out/d1-ci-fix/outcome.json
jq -e --arg commit "$final" '
  .navigator_commit==$commit and .ok and .status=="complete" and (.phases|length)==17
  and all(.phases|to_entries[];
    if .key=="missing-slot" then
      .value.status=="expected_rejection" and .value.engines.instead.process.exit==1
      and .value.engines.nlbnavigator.process.exit==1 and .value.comparator==null
    else
      .value.status=="passed" and .value.comparator.exit==0
      and all(.value.engines[];.ok and .process.exit==0)
    end)
  and all(.phases[]; all(.engines[];.process.clean and (.process.leftover|not)))
' out/d1-ci-fix/result/save-load-summary.json
jq -e '.status=="completed" and .conclusion=="failure"' logs/ci81-run.json
test "$(rg -c "ModuleNotFoundError: No module named 'PIL'" out/first-ci-log/stdout.log)" = 8
test "$(jq -r .exit out/ctest-ci-fix/process.json)" = 0
test "$(jq -r .exit out/lua-ci-fix/summary.json)" = 0
check_pin() {
    test "$(git -C "$1" rev-parse HEAD)" = "$2"
    test -z "$(git -C "$1" status --porcelain=v1)"
}
check_pin pins/wolfman 888b4b7a7a564693274f53341728ee9f3b4c2879
check_pin /workspace/nlb-issue80.vcv8HaXm/pins/export 0db8d2c611faa596987baaf041763ef6c9282484
check_pin /workspace/nlb-issue80.vcv8HaXm/pins/instead 1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e
printf '%s\n' "$final"
