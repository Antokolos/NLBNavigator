#!/usr/bin/env bash
# Один запуск варианта A или B. Порядок серии выбирает Тестировщик.
set -euo pipefail
umask 077
head=63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b
[[ $# == 5 && ( $1 == A || $1 == B ) ]] || { echo 'A|B CHECKOUT PREFIX NLB_SDL RUN_ROOT' >&2; exit 2; }
variant=$1 repo=$2 prefix=$3 player=$4 run_root=$5
kit=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
for entry in "$repo" "$prefix" "$player" "$run_root" "$kit"; do
    [[ $entry =~ ^/workspace/[a-zA-Z0-9._/-]+$ && $(realpath -e -- "$entry") == "$entry" ]] || exit 2
done
scripts=$repo/tools/cloud
for entry in "$scripts/activation-guard.sh" "$scripts/dependencies.lock" "$scripts/common.py" "$scripts/maintenance.sh"; do
    [[ -f $entry && $(realpath -e -- "$entry") == "$entry" ]] || exit 2
done
[[ $(git --no-optional-locks -C "$repo" rev-parse HEAD) == "$head" &&
   -z $(git --no-optional-locks -C "$repo" status --porcelain --untracked-files=all) ]] || {
    echo 'Нужен точный чистый HEAD' >&2; exit 2;
}
export NLB_REPO="$repo" NLB_CLOUD_ROOT="$prefix" NLB_RUN_ROOT="$run_root" NLB_CLOUD_RECIPE_REF="$head"
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$repo" "$prefix" "$run_root"
common=(python3 -B "$scripts/common.py")
for entry in "$kit" "$player"; do "${common[@]}" path "$entry"; done
"${common[@]}" separate "$kit" "$repo" "$prefix" "$run_root" "$(dirname -- "$player")"
out=$(bash "$scripts/maintenance.sh" --new-run)
printf 'Попытка SDL %s: %s\n' "$variant" "$out"
mkdir -m 700 "$out"/{home,config,data,cache,state,runtime,tmp}
export HOME="$out/home" USERPROFILE="$out/home" XDG_CONFIG_HOME="$out/config" XDG_DATA_HOME="$out/data"
export XDG_CACHE_HOME="$out/cache" XDG_STATE_HOME="$out/state" XDG_RUNTIME_DIR="$out/runtime"
export APPDATA="$out/data" LOCALAPPDATA="$out/cache" TMPDIR="$out/tmp" TMP="$out/tmp" TEMP="$out/tmp"
export MAGICK_THREAD_LIMIT=2
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
exec python3 -B "$kit/run-sdl-ab.py" "$variant" "$repo" "$prefix" "$player" "$out"
