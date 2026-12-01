set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
source /workspace/nlb-developer-env-v1/activate.sh
export MAGICK_THREAD_LIMIT=2 LP_NUM_THREADS=1 OMP_NUM_THREADS=1 SDL_AUDIODRIVER=dummy SDL_VIDEODRIVER=x11
export HOME="$root/home" TMPDIR="$root/tmp"
export XDG_CONFIG_HOME="$root/home/config" XDG_CACHE_HOME="$root/home/cache" XDG_DATA_HOME="$root/home/data"
for mode in "$@"; do
    printf '%q ' python3 work/suite.py "$mode" > "logs/accepted-$mode.command"
    code=0
    python3 work/suite.py "$mode" > "logs/accepted-$mode.log" 2>&1 || code=$?
    printf '%s\n' "$code" > "logs/accepted-$mode.exit"
    tail -3 "logs/accepted-$mode.log"
done
