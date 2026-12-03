#!/usr/bin/env bash
set -euo pipefail
source "$NLB_CLOUD_ROOT/activate.sh"
dest=$1
command=(
  python3 -B tests/differential/run_route.py --runtime instead --isolated-x11 --timeout 60
  --route tests/differential/routes/wolfman-opening.json
  --instead-binary "$NLB_CLOUD_ROOT/instead/bin/sdl-instead"
  --game "$NLB_CLOUD_ROOT/test-data/instead-am_i_a_monster_vn"
  --base-theme "$NLB_CLOUD_ROOT/test-data/instead/themes/default" --output "$dest/instead"
)
exec strace -ff -tt -s 160 -o "$dest/trace" -e trace=execve,openat,connect,futex,ppoll,poll,nanosleep,clock_nanosleep,wait4 "${command[@]}"
