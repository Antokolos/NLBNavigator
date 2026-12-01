set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
source /workspace/nlb-developer-env-v1/activate.sh
export HOME="$root/work/home" TMPDIR="$root/work/tmp" XDG_CONFIG_HOME="$root/work/config" XDG_CACHE_HOME="$root/work/cache" XDG_DATA_HOME="$root/work/data"
export MAGICK_THREAD_LIMIT=2 NLB_PAIRED_TEST_ARTIFACTS="$root/runs/unit-artifacts"
mkdir -m 700 "$HOME" "$TMPDIR" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME"
while [ ! -f logs/injected.exit ]; do
    sleep 3
done
log_command() {
    local name=$1 code=0
    shift
    printf '%q ' "$@" > "$root/logs/$name.command"
    printf '\n' >> "$root/logs/$name.command"
    "$@" > "$root/logs/$name.log" 2>&1 || code=$?
    printf '%s\n' "$code" > "$root/logs/$name.exit"
}
log_command frame-probe python3 work/extras.py
cd repo
log_command validate-catalog python3 tests/differential/validate_catalog.py
log_command python python3 -m unittest discover -s tests/differential -p 'test_*.py'
log_command diff-check git diff --check
