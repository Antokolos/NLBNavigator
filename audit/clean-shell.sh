#!/usr/bin/env bash
set -euo pipefail
old=/workspace/scratch/pr82-tester-acceptance.mnkvHIO0
scratch=$1
shift
unset NLB_ENV NLB_ACTIVE_ROOT NLB_CLOUD_PROFILE NLB_JOBS _NLB_PREPARING NLB_INSTEAD_REAL NLB_SDL2_OBSERVE NLB_PROBE_MODE
unset CMAKE_PREFIX_PATH PKG_CONFIG_PATH PKG_CONFIG_SYSROOT_DIR C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT SDL_VIDEODRIVER SDL_AUDIODRIVER SDL_RENDER_DRIVER SDL_VIDEO_X11_WMCLASS
unset LIBGL_ALWAYS_SOFTWARE LIBGL_ALWAYS_INDIRECT MESA_LOADER_DRIVER_OVERRIDE GALLIUM_DRIVER DRI_PRIME
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID XDG_CONFIG_DIRS XDG_DATA_DIRS
export PATH=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin:/usr/local/bin:/usr/bin:/bin
p="$scratch/shell-profile"
mkdir -m700 "$p" "$p"/{home,config,cache,data,state,tmp,runtime,appdata,localappdata}
export HOME="$p/home" USERPROFILE="$p/home" XDG_CONFIG_HOME="$p/config" XDG_CACHE_HOME="$p/cache" XDG_DATA_HOME="$p/data" XDG_STATE_HOME="$p/state" XDG_RUNTIME_DIR="$p/runtime" TMPDIR="$p/tmp" TMP="$p/tmp" TEMP="$p/tmp" APPDATA="$p/appdata" LOCALAPPDATA="$p/localappdata"
export NLB_REPO="$old/checkout" NLB_CLOUD_ROOT="$old/prefix-tester" NLB_RUN_ROOT="$scratch/runs" NLB_CLOUD_RECIPE_REF=618c1f30d54d77b75d9b6710dbc0be0ac094e376
exec "$@"
