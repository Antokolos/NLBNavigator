set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
source /workspace/nlb-developer-env-v1/activate.sh
export HOME="$root/home" TMPDIR="$root/tmp" MAGICK_THREAD_LIMIT=2 OMP_NUM_THREADS=1 LP_NUM_THREADS=1
export XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache" XDG_DATA_HOME="$HOME/data"
run_checked() {
    local name=$1 code=0
    shift
    printf '%q ' "$@" > "logs/release-$name.command"
    "$@" > "logs/release-$name.log" 2>&1 || code=$?
    printf '%s\n' "$code" > "logs/release-$name.exit"
    tail -5 "logs/release-$name.log"
}
while [ ! -r logs/release-pressure.exit ]; do sleep 5; done
# libstdc++ и библиотеки SDL уже собраны в свежем каталоге. Все SHA игровых
# ресурсов и рабочие деревья фиксируем повторно после проверок.
run_checked static python3 work/regression.py static
if [ ! -e logs/final-pressure.exit ]; then
    printf '%s\n' 143 > logs/final-pressure.exit
fi
while [ ! -r logs/final-probes.exit ]; do sleep 3; done
run_checked regression python3 work/regression.py regression
