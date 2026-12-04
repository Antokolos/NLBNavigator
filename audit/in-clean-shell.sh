#!/usr/bin/env bash
# Для каждого шага — отдельная чистая оболочка и приватный профиль.
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
repo="$root/checkout"
prefix="$root/prefix"
run_root="$root/runs"
label=$1
shift
[[ "$label" =~ ^[0-9][0-9]-[a-z0-9-]+$ ]]
[[ $(realpath -e "$repo") == "$repo" && $(realpath -e "$run_root") == "$run_root" &&
   $(realpath -m "$prefix") == "$prefix" && ! -L "$prefix" ]]
profile="$root/profiles/$label"
mkdir -m 700 -- "$profile" "$profile"/{home,config,cache,data,state,tmp,runtime,appdata,localappdata}
network=()
for name in HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY http_proxy https_proxy all_proxy no_proxy SSL_CERT_FILE SSL_CERT_DIR CURL_CA_BUNDLE GIT_SSL_CAINFO; do
    if [[ -v "$name" ]]; then network+=("$name=${!name}"); fi
done
cd "$repo"
exec env -i "${network[@]}" LANG=C.UTF-8 LC_ALL=C.UTF-8     PATH=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin:/usr/local/bin:/usr/bin:/bin     HOME="$profile/home" USERPROFILE="$profile/home"     XDG_CONFIG_HOME="$profile/config" XDG_CACHE_HOME="$profile/cache" XDG_DATA_HOME="$profile/data"     XDG_STATE_HOME="$profile/state" XDG_RUNTIME_DIR="$profile/runtime"     TMPDIR="$profile/tmp" TMP="$profile/tmp" TEMP="$profile/tmp"     APPDATA="$profile/appdata" LOCALAPPDATA="$profile/localappdata"     NLB_REPO="$repo" NLB_CLOUD_ROOT="$prefix" NLB_RUN_ROOT="$run_root"     NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07     bash --noprofile --norc -c 'exec "$@"' nlb-tester "$@"
