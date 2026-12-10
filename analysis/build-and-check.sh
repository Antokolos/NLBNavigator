#!/usr/bin/env bash
set -euo pipefail
umask 077
w=$(cd -- "$(dirname -- "$0")" && pwd -P)
export NLB_REPO="$w/checkout"
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export PYTHONDONTWRITEBYTECODE=1 MAGICK_THREAD_LIMIT=2
export HOME="$w/private/home" XDG_CONFIG_HOME="$w/private/config" XDG_CACHE_HOME="$w/private/cache"
export XDG_DATA_HOME="$w/private/data" XDG_STATE_HOME="$w/private/state" TMPDIR="$w/private/tmp"
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$TMPDIR"
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
e="$w/evidence"
cd "$NLB_REPO"
source tools/cloud/dependencies.lock
py="$PYTHON_HOME/bin/python3"
base=6320d47c3ba55ffb7250af7ae80efd2c15a99871
route="$NLB_REPO/tests/differential/routes/wolfman-positive-kitchen-exit.json"
run() {
 local name=$1 code=0
 shift
 printf '%q ' "$@" > "$e/$name.command.txt"
 printf '\n' >> "$e/$name.command.txt"
 "$@" > "$e/$name.stdout" 2> "$e/$name.stderr" || code=$?
 printf '%s\t%s\n' "$name" "$code" | tee -a "$e/exit-codes.tsv"
 return "$code"
}
printf 'command\texit\n' > "$e/exit-codes.tsv"
run refs-before git ls-remote --refs origin refs/heads/main refs/heads/UE refs/heads/evidence/issue-28-transition-state-audit-fix-6320d47
grep -Fx "$base"$'\t'refs/heads/main "$e/refs-before.stdout"
grep -Fx c3c6fc9aa996971fc3c9713d79fec053d70ed977$'\t'refs/heads/evidence/issue-28-transition-state-audit-fix-6320d47 "$e/refs-before.stdout"
run pins "$py" -B tools/cloud/common.py verify-data "$NLB_CLOUD_ROOT/test-data" "$NLB_CLOUD_ROOT/ready.json"
run ready "$py" -B tools/cloud/common.py ready-prefix "$NLB_REPO" "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
cp "$NLB_CLOUD_ROOT/"{ready.json,manifest.json,recipe-ref,profile} "$e/"
source "$NLB_CLOUD_ROOT/activate.sh"
test "$NLB_CLOUD_PROFILE" = tester
run versions bash -c 'python3 --version; cmake --version; ninja --version; sdl-instead -version'
run catalog "$py" -B tests/differential/validate_catalog.py
run route-check "$py" -B tests/differential/run_route.py --route "$route" --check
run commit-state git rev-parse HEAD HEAD^ HEAD^{tree} HEAD:AGENTS.md HEAD:CLAUDE.md
test "$(git rev-parse HEAD^)" = "$base"
run git-diff git diff --check "$base"..HEAD
run git-scope git diff --name-status "$base"..HEAD
run clean-before git --no-optional-locks status --porcelain --untracked-files=all
test ! -s "$e/clean-before.stdout"
cp "$route" "$e/wolfman-positive-kitchen-exit.json"
git format-patch --binary --stdout -1 HEAD > "$e/route.patch"
run build bash tools/cloud/build.sh "$w/build-accepted"
cp "$w/build-accepted/"{build-manifest.json,nlb-sdl-ldd.txt} "$e/"
test "$(sha256sum "$w/build-accepted/nlb_sdl" | cut -d ' ' -f1)" = "$("$py" -c 'import json,sys; print(json.load(open(sys.argv[1]))["player_sha256"])' "$e/build-manifest.json")"
