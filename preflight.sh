#!/usr/bin/env bash
set -eu -o pipefail
umask 077
export NLB_REPO=/workspace/NLBNavigator NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export PYTHONDONTWRITEBYTECODE=1
cd "$NLB_REPO"
p=/workspace/work/reviewer-retry.wkXDvovR/package
py=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3
run() {
 local label=$1 rc=0
 shift
 "$@" >"$p/logs/$label.log" 2>&1 || rc=$?
 printf '%s\t%s\n' "$label" "$rc" >>"$p/exits.tsv"
 echo "$label $rc"
 if ((rc)); then tail -20 "$p/logs/$label.log"; fi
 return "$rc"
}
git ls-remote --refs origin > "$p/refs-before.tsv"
rc=0
git ls-remote --exit-code --refs origin refs/heads/evidence/reviewer-v1-entry-retry-6320d47 >"$p/logs/branch-absence.log" || rc=$?
echo -e "branch-absence\t$rc" >> "$p/exits.tsv"
test "$rc" = 2
test "$(git rev-parse HEAD)" = 6320d47c3ba55ffb7250af7ae80efd2c15a99871
test -z "$(git --no-optional-locks status --porcelain)"
test "$(awk '$2=="refs/heads/main" {print $1}' "$p/refs-before.tsv")" = "$(git rev-parse HEAD)"
run input-digests sha256sum AGENTS.md CLAUDE.md /workspace/attachments/*/*.md
run ready-check "$py" -B tools/cloud/common.py ready-prefix "$NLB_REPO" "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
run ready-sha sha256sum "$NLB_CLOUD_ROOT/ready.json"
test "$(cut -d' ' -f1 "$p/logs/ready-sha.log")" = d78869b2e64551882374873ef007497cd81524d08e5c2582396d73bed4850ab9
cmp "$NLB_CLOUD_ROOT/ready.json" "$NLB_CLOUD_ROOT/manifest.json"
test "$(<"$NLB_CLOUD_ROOT/profile")" = tester
test "$(<"$NLB_CLOUD_ROOT/recipe-ref")" = "$NLB_CLOUD_RECIPE_REF"
test "$("$py" -c 'import sys,json;print(json.load(open(sys.argv[1]))["key"])' "$NLB_CLOUD_ROOT/ready.json")" = 6b4695cc4b231fc9bb15078c01893d7e1c5a2313f5fdc5b22779e80bdeaaccc5
cp "$NLB_CLOUD_ROOT"/{ready.json,recipe-ref} "$p/"
run verify-data "$py" -B tools/cloud/common.py verify-data "$NLB_CLOUD_ROOT/test-data" "$NLB_CLOUD_ROOT/ready.json"
for dir in "$NLB_CLOUD_ROOT"/test-data/*; do printf '%s\t' "${dir##*/}"; git -C "$dir" rev-parse HEAD; done > "$p/logs/installed-pins.tsv"

