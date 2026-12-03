#!/usr/bin/env bash
set -euo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$scripts/dependencies.lock"
python="$PYTHON_HOME/bin/python3"
common=("$python" -B "$scripts/common.py")
prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
repo=${NLB_REPO:-/workspace/NLBNavigator}
root=${NLB_RUN_ROOT:-/workspace/nlb-cloud/runs}
fail() { printf 'Doctor: %s\n' "$*" >&2; exit 1; }
[[ $# == 0 ]] || fail 'Doctor вызывается без аргументов'
"${common[@]}" path "$prefix"
"${common[@]}" path "$root"
"${common[@]}" path "$repo"
"${common[@]}" separate "$root" "$prefix" "$repo"
for file in activate.sh dependencies.lock common.py; do
    [[ ! -L "$prefix/$file" ]] && cmp "$prefix/$file" "$scripts/$file" ||
        fail "установленная копия $file расходится с проверяемым рецептом"
done
[[ -f "$prefix/manifest.json" && ! -L "$prefix/manifest.json" ]] || fail 'нет обычного манифеста'
if [[ "${_NLB_PREPARING:-}" != 1 ]]; then
    [[ -f "$prefix/ready.json" && ! -L "$prefix/ready.json" ]] || fail 'нет маркера готовности'
    cmp "$prefix/ready.json" "$prefix/manifest.json" || fail 'маркер и манифест расходятся'
fi
source "$prefix/activate.sh"
out=$(mktemp -d "$root/doctor.XXXXXXXX")
printf 'Диагностика: %s\n' "$out"
export MAGICK_THREAD_LIMIT=2 PYTHONDONTWRITEBYTECODE=1 XDG_STATE_HOME="$out/state"
mkdir -m 700 "$XDG_STATE_HOME"
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
for tool in gcc g++ cmake ctest ninja python3 git pkg-config Xvfb xvfb-run xauth xdotool \
    openbox xwininfo xdpyinfo xprop import sdl-instead dbus-run-session dbus-daemon timeout; do
    path=$(type -P "$tool") || fail "нет $tool"
    printf '%s %s\n' "$tool" "$path"
done
for tool in cmake ninja Xvfb openbox xdotool sdl-instead; do
    [[ "$(realpath -e -- "$(type -P "$tool")")" == "$prefix/"* ]] || fail "неожиданный путь $tool"
done
[[ "$(type -P python3)" == "$python" ]] || fail 'не выбран закреплённый Python'
"$python" -B -c 'import sys, PIL; sys.exit((sys.version.split()[0], PIL.__version__) != tuple(sys.argv[1:]))' \
    "$PYTHON_VERSION" "$PILLOW_VERSION"
[[ "$(pkg-config --modversion sdl3)" == "$SDL_VERSION" ]] || fail 'pkg-config выбрал другую SDL3'
[[ "$(pkg-config --modversion sdl3-mixer)" == "$MIXER_VERSION" ]] || fail 'pkg-config выбрал другой mixer'
for tool in gcc g++ cmake ninja python3; do
    version=$("$tool" --version)
    printf '%s\n' "${version%%$'\n'*}"
done
printf 'Pillow %s\n' "$PILLOW_VERSION"
HOME="$out" sdl-instead -version >"$out/instead-version.txt"
[[ "$(<"$out/instead-version.txt")" == "$INSTEAD_VERSION" ]] || fail 'неверная версия INSTEAD'
ldd "$prefix/instead/bin/sdl-instead" >"$out/instead-ldd.txt"
printf 'INSTEAD %s\n' "$INSTEAD_VERSION"
if grep -Fq 'not found' "$out/instead-ldd.txt"; then fail 'не найдены библиотеки INSTEAD'; fi
for lib in libSDL2-2.0 libSDL2_image libSDL2_ttf libSDL2_mixer libluajit-5.1; do
    grep -F "$lib" "$out/instead-ldd.txt" |
        grep -F "=> $prefix/debian/usr/lib/x86_64-linux-gnu/" || fail "неверный путь $lib"
done
if [[ "$NLB_CLOUD_PROFILE" == developer ]]; then
    for tool in java javac; do
        env -u JAVA_TOOL_OPTIONS -u JDK_JAVA_OPTIONS -u _JAVA_OPTIONS \
            HOME="$out" "$JAVA_HOME/bin/$tool" -version >"$out/$tool.log" 2>&1
    done
    grep -F "Corretto-$CORRETTO_VERSION" "$out/java.log"
    grep -F 'javac 21.0.13.1' "$out/javac.log"
    env -u JAVA_TOOL_OPTIONS -u JDK_JAVA_OPTIONS -u _JAVA_OPTIONS -u MAVEN_OPTS \
        HOME="$out" "$MAVEN_HOME/bin/mvn" -v >"$out/maven.log" 2>&1
    grep -F "Apache Maven $MAVEN_VERSION" "$out/maven.log"
else
    [[ ! -e "$prefix/jdk" && ! -e "$prefix/maven" ]] || fail 'профиль Tester содержит Java-слой'
fi
"${common[@]}" verify-data "$prefix/test-data" "$prefix/manifest.json"
"$python" -B - "$repo" "$out" "$scripts/check-x11.py" <<'PY'
import sys
from pathlib import Path

repo, out, probe = map(Path, sys.argv[1:])
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import Cancellation, run_command

with Cancellation().watch() as cancellation:
    result = run_command([sys.executable, probe, out], out / "x11", repo, 30,
                         display=199, cancellation=cancellation)
for name in ("stdout.log", "stderr.log"):
    print((out / "x11" / name).read_text(), end="")
if (result["exit"] != 0 or not result["clean"] or result["leftover"] or result["cancelled"]
        or result["timed_out"] or result["supervisor_error"]):
    raise SystemExit(f"Doctor: отказ X11, исходные данные {out / 'x11' / 'process.json'}")
print(f"Doctor: exit=0, потомки завершились, результаты {out}")
PY
