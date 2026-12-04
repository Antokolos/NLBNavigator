#!/usr/bin/env bash
# Сборка проверенного checkout в новом каталоге, отдельно от Setup.
set -euo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
repo=${NLB_REPO:-/workspace/NLBNavigator}
prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
run_root=${NLB_RUN_ROOT:-/workspace/nlb-cloud/runs}
[[ $# == 1 ]] || { echo 'Укажите отсутствующий каталог сборки в рабочей области.' >&2; exit 2; }
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$repo" "$prefix" "$run_root"
jobs=$(python3 -B "$scripts/common.py" jobs)
build=$1
python3 -B "$scripts/common.py" absent "$build"
python3 -B "$scripts/common.py" separate "$repo" "$prefix" "$build"
head=$(git --no-optional-locks -C "$repo" rev-parse HEAD)
[[ -z "$(git --no-optional-locks -C "$repo" status --porcelain)" ]] || {
    echo 'Для приёмочной сборки нужен чистый checkout.' >&2; exit 2;
}
mkdir -m 700 -- "$build"
mkdir -m 700 -- "$build/build-home"
# CMake и компилятор используют профиль этого прогона.
export HOME="$build/build-home"
export XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache"
export XDG_STATE_HOME="$HOME/state" XDG_DATA_HOME="$HOME/data" TMPDIR="$HOME/tmp"
mkdir -m 700 -- "$HOME"/{config,cache,state,data,tmp}
syscm="$prefix/debian/usr/lib/x86_64-linux-gnu/cmake"
cmake -S "$repo" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF \
    -DNLB_BUILD_APPS=ON -DNLB_WITH_SDL3=ON -DNLB_BUILD_TESTS=ON \
    -DSDL3_DIR:PATH="$prefix/sdl/lib/cmake/SDL3" \
    -DSDL3_image_DIR:PATH="$syscm/SDL3_image" -DSDL3_ttf_DIR:PATH="$syscm/SDL3_ttf" \
    -DSDL3_mixer_DIR:PATH="$prefix/mixer/lib/cmake/SDL3_mixer"
cmake --build "$build" --target nlb_main nlb_sdl nlb_save_portion_test --parallel "$jobs"
[[ "$(git --no-optional-locks -C "$repo" rev-parse HEAD)" == "$head" &&
   -z "$(git --no-optional-locks -C "$repo" status --porcelain)" ]]
ldd "$build/nlb_sdl" | tee "$build/nlb-sdl-ldd.txt"
python3 -B - "$scripts" "$repo" "$head" "$prefix" "$build" <<'PY'
import json
from pathlib import Path
import sys

scripts, repo, head, prefix, build = sys.argv[1:]
sys.path.insert(0, scripts)
from common import digest

prefix, build = Path(prefix), Path(build)
cache = (build / "CMakeCache.txt").read_text().splitlines()
syscm = prefix / "debian/usr/lib/x86_64-linux-gnu/cmake"
package_dirs = {
    "SDL3": prefix / "sdl/lib/cmake/SDL3",
    "SDL3_image": syscm / "SDL3_image",
    "SDL3_ttf": syscm / "SDL3_ttf",
    "SDL3_mixer": prefix / "mixer/lib/cmake/SDL3_mixer",
}
resolved = (build / "nlb-sdl-ldd.txt").read_text()
for name, directory in package_dirs.items():
    if f"{name}_DIR:PATH={directory}" not in cache:
        raise SystemExit(f"CMake выбрал другой каталог {name}")
    libdir = {"SDL3": prefix / "sdl/lib", "SDL3_mixer": prefix / "mixer/lib"}.get(name, syscm.parent)
    lib = f"lib{name}.so.0"
    if f"{lib} => {libdir / lib} " not in resolved or "not found" in resolved:
        raise SystemExit(f"Линковка {name} не подтверждена")
    print(f"{name}: {directory}; {libdir / lib}")
ready = json.loads((prefix / "ready.json").read_text())
with (build / "build-manifest.json").open("x", encoding="utf-8") as stream:
    json.dump({"head": head, "repo": repo, "environment": ready["key"],
               "player_sha256": digest(build / "nlb_sdl")}, stream, indent=2)
    stream.write("\n")
PY
