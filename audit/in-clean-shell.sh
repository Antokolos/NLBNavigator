#!/usr/bin/env bash
# Выполнить штатную команду в новой чистой оболочке с приватными профилями.
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
prefix=/workspace/scratch/pr82-tester-acceptance.mnkvHIO0/prefix-tester
checkout="$root/checkout"
run_root="$root/runs"
[[ $(realpath -e "$prefix") == "$prefix" && $(realpath -e "$checkout") == "$checkout" &&
   $(realpath -e "$run_root") == "$run_root" ]]
label=$1
shift
[[ $label =~ ^[0-9][0-9]-[a-z0-9-]+$ ]]
profile="$root/home/$label"
mkdir -m 700 -- "$profile" "$profile"/{home,config,cache,data,state,tmp,runtime,appdata,localappdata}
cd "$checkout"
exec env -i   LANG=C.UTF-8 LC_ALL=C.UTF-8   PATH=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin:/usr/local/bin:/usr/bin:/bin   HOME="$profile/home" USERPROFILE="$profile/home"   XDG_CONFIG_HOME="$profile/config" XDG_CACHE_HOME="$profile/cache"   XDG_DATA_HOME="$profile/data" XDG_STATE_HOME="$profile/state" XDG_RUNTIME_DIR="$profile/runtime"   TMPDIR="$profile/tmp" TMP="$profile/tmp" TEMP="$profile/tmp"   APPDATA="$profile/appdata" LOCALAPPDATA="$profile/localappdata"   NLB_REPO="$checkout" NLB_CLOUD_ROOT="$prefix" NLB_RUN_ROOT="$run_root"   NLB_CLOUD_RECIPE_REF=63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b   bash --noprofile --norc -c 'exec "$@"' nlb-tester "$@"
