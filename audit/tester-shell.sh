#!/usr/bin/env bash
set -euo pipefail
root=/workspace/scratch/pr82-tester-acceptance.mnkvHIO0
unset NLB_ENV NLB_ACTIVE_ROOT NLB_CLOUD_ROOT NLB_REPO NLB_RUN_ROOT NLB_CLOUD_RECIPE_REF NLB_JOBS _NLB_PREPARING
unset CMAKE_PREFIX_PATH PKG_CONFIG_PATH PKG_CONFIG_SYSROOT_DIR C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH LD_LIBRARY_PATH DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS
export PATH=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin:/usr/local/bin:/usr/bin:/bin
p="$root/base-profile"
export HOME="$p/home" USERPROFILE="$p/home" XDG_CONFIG_HOME="$p/config" XDG_CACHE_HOME="$p/cache" XDG_DATA_HOME="$p/data" XDG_STATE_HOME="$p/state" XDG_RUNTIME_DIR="$p/runtime" TMPDIR="$p/tmp" TMP="$p/tmp" TEMP="$p/tmp" APPDATA="$p/appdata" LOCALAPPDATA="$p/localappdata"
export NLB_REPO="$root/checkout" NLB_CLOUD_ROOT="$root/prefix-tester" NLB_RUN_ROOT="$root/runs" NLB_CLOUD_RECIPE_REF=618c1f30d54d77b75d9b6710dbc0be0ac094e376
cd "$NLB_REPO"
exec "$@"
