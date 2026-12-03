#!/usr/bin/env bash
set -euo pipefail
[[ -z "${NLB_ENV-}${NLB_ACTIVE_ROOT-}" ]]
printf 'Чистая оболочка, NLB_ENV отсутствует.\n'
source "$NLB_CLOUD_ROOT/activate.sh"
[[ "$NLB_ENV" == "$NLB_CLOUD_ROOT" && "$NLB_CLOUD_PROFILE" == tester ]]
keys=(NLB_REPO NLB_ENV NLB_ACTIVE_ROOT NLB_CLOUD_ROOT NLB_RUN_ROOT NLB_CLOUD_PROFILE NLB_JOBS PATH LD_LIBRARY_PATH CMAKE_PREFIX_PATH PKG_CONFIG_PATH)
declare -A previous
for key in "${keys[@]}"; do previous["$key"]="${!key-}"; done
source "$NLB_CLOUD_ROOT/activate.sh"
for key in "${keys[@]}"; do [[ "${previous[$key]}" == "${!key-}" ]]; done
printf 'Повторная активация идемпотентна для %s переменных.\n' "${#keys[@]}"
for key in NLB_ENV NLB_ACTIVE_ROOT NLB_CLOUD_PROFILE NLB_JOBS; do printf '%s=%s\n' "$key" "${!key-}"; done
for bin in gcc g++ cmake ninja ctest python3 pkg-config sdl-instead xauth xwininfo xdpyinfo xprop xdotool Xvfb openbox dbus-daemon dbus-run-session import java mvn; do
  p=$(type -P "$bin") || p=absent
  printf '%s=%s\n' "$bin" "$p"
done
for t in gcc g++ cmake ninja ctest; do "$t" --version | sed -n '1p'; done
printf 'INSTEAD '; sdl-instead -version
python3 -B -c 'import sys,PIL; print(sys.executable,sys.version.split()[0],PIL.__version__)'
for entry in sdl3 sdl3-mixer; do
    printf '%s ' "$entry"
    pkg-config --modversion "$entry"
done
for entry in sdl3-image sdl3-ttf; do
    printf '%s ' "$entry"
    PKG_CONFIG_PATH="$NLB_ENV/debian/usr/lib/x86_64-linux-gnu/pkgconfig" pkg-config --modversion "$entry"
done
for f in jdk maven debian/usr/bin/java debian/usr/bin/javac debian/usr/bin/mvn; do
  [[ ! -e "$NLB_ENV/$f" && ! -L "$NLB_ENV/$f" ]]
  printf '%s absent in prefix\n' "$f"
done
cmp "$NLB_ENV/ready.json" "$NLB_ENV/manifest.json"
printf 'ready.json и manifest.json совпадают.\n'
