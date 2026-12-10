#!/usr/bin/env bash
set -euo pipefail
umask 077
w=$(cd -- "$(dirname -- "$0")" && pwd -P)
export NLB_REPO="$w/checkout"
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export PYTHONDONTWRITEBYTECODE=1 MAGICK_THREAD_LIMIT=2
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
source "$NLB_CLOUD_ROOT/activate.sh"
test "$NLB_CLOUD_PROFILE" = tester
cd "$NLB_REPO"
source tools/cloud/dependencies.lock
py="$PYTHON_HOME/bin/python3"
route="$NLB_REPO/tests/differential/routes/wolfman-positive-kitchen-exit.json"
player="$w/build-accepted/nlb_sdl"
e="$w/evidence"
attempt=$1
[[ "$attempt" =~ ^attempt-[1-9][0-9]*$ ]]
scratch="$w/$attempt"
dest="$e/$attempt"
mkdir -m 700 "$scratch" "$dest"
mkdir -m 700 "$scratch/"{pair,monitor}
head=$(git rev-parse HEAD)
git --no-optional-locks status --porcelain --untracked-files=all > "$dest/checkout.stdout"
test ! -s "$dest/checkout.stdout"
"$py" -B - "$e/build-manifest.json" "$head" "$player" <<'PY'
import hashlib, json, sys
from pathlib import Path
manifest = json.loads(Path(sys.argv[1]).read_bytes())
assert manifest["head"] == sys.argv[2]
assert manifest["player_sha256"] == hashlib.sha256(Path(sys.argv[3]).read_bytes()).hexdigest()
PY
run() {
 local name=$1 code=0
 shift
 printf '%q ' "$@" > "$dest/$name.command.txt"
 printf '\n' >> "$dest/$name.command.txt"
 "$@" > "$dest/$name.stdout" 2> "$dest/$name.stderr" || code=$?
 printf '%s\t%s\n' "$attempt/$name" "$code" | tee -a "$e/exit-codes.tsv"
 return "$code"
}
in_rc=0
sdl_rc=0
compare_rc=0
run instead "$py" -B "$w/run-pair.py" "$NLB_REPO" "$route" "$scratch/pair" \
    "$scratch/monitor" "$player" "$NLB_CLOUD_ROOT" instead || in_rc=$?
run nlbnavigator "$py" -B "$w/run-pair.py" "$NLB_REPO" "$route" "$scratch/pair" \
    "$scratch/monitor" "$player" "$NLB_CLOUD_ROOT" nlbnavigator || sdl_rc=$?
if ((in_rc == 0 && sdl_rc == 0)); then
    run compare "$py" -B "$w/run-pair.py" "$NLB_REPO" "$route" "$scratch/pair" \
        "$scratch/monitor" "$player" "$NLB_CLOUD_ROOT" compare || compare_rc=$?
else
    printf '%s\t%s\n' "$attempt/compare" skipped | tee -a "$e/exit-codes.tsv"
fi
"$py" -B /workspace/work/page42.pn8LWpsC/collect-runtime.py kitchen "$scratch/pair" "$scratch/monitor" "$dest/runtime"
for engine in instead nlbnavigator; do
    for shot in 21-page13-positive-choices 22-steal-food-from-kitchen 24-page10-after-kitchen 25-forest-entry-wolfiness-one; do
        file="$scratch/pair/$engine/$shot.png"
        if [[ -f "$file" ]]; then cp -- "$file" "$dest/runtime/$engine/"; fi
    done
done
run pins-after "$py" -B tools/cloud/common.py verify-data "$NLB_CLOUD_ROOT/test-data" "$NLB_CLOUD_ROOT/ready.json"
cmp "$NLB_CLOUD_ROOT/ready.json" "$e/ready.json"
test "$(git rev-parse HEAD)" = "$head"
if ((in_rc || sdl_rc || compare_rc)); then exit 1; fi
