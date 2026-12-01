#!/bin/sh
set -eu
base=$(cd -- "$(dirname -- "$0")" && pwd -P)
export LD_PRELOAD="$base/sdl-ingress.so"
exec /workspace/nlb-developer-env-v1/instead/bin/sdl-instead "$@"
