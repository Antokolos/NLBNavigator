#!/usr/bin/env bash
set -uo pipefail
out=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
actionlint=/workspace/work/wolfman-ci.aRYj3rLT/bin/actionlint
stage() {
    local name=$1 rc=0
    shift
    printf '%s\t' "$name" >>"$out/commands.tsv"
    printf '%q ' "$@" >>"$out/commands.tsv"
    printf '\n' >>"$out/commands.tsv"
    "$@" >"$out/$name.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$name" "$rc" >>"$out/exit-codes.tsv"
    printf '%s exit=%s\n' "$name" "$rc"
}
stage python python3 -B -m unittest discover -s tests/differential -p 'test_*.py'
stage static python3 -B tests/differential/check_wolfman_paired_save_load.py --check --output "$out/specs"
stage catalog python3 -B tests/differential/validate_catalog.py
stage actionlint "$actionlint" .github/workflows/nlb-sdl-test.yml
stage actionlint-version "$actionlint" --version
stage diff-check git diff --check HEAD
awk -F '\t' '$2 != "0" { error=1 } END { exit error }' "$out/exit-codes.tsv"
