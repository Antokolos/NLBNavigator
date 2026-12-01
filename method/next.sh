set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
source /workspace/nlb-developer-env-v1/activate.sh
export MAGICK_THREAD_LIMIT=2
while [ ! -f logs/quiet.exit ]; do
    sleep 3
done
for lane in pressure injected; do
    code=0
    python3 work/matrix.py "$lane" > "logs/$lane.log" 2>&1 || code=$?
    printf '%s\n' "$code" > "logs/$lane.exit"
    cat "logs/$lane.log"
done
