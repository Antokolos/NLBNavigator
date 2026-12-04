#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$scripts/dependencies.lock"
python="$PYTHON_HOME/bin/python3"
common=("$python" -B "$scripts/common.py")
stage=параметры
trap 'rc=$?; printf "SETUP FAILED stage=%s exit=%s\n" "$stage" "$rc" >&2; exit "$rc"' ERR
fail() { printf 'SETUP FAILED stage=%s: %s\n' "$stage" "$*" >&2; exit 2; }

profile=
check=0
while (( $# )); do
    case $1 in
        --profile) [[ $# -ge 2 ]] || fail 'не указан профиль'; profile=$2; shift ;;
        --check) check=1 ;;
        *) fail 'использование: setup.sh --profile developer|tester [--check]' ;;
    esac
    shift
done
[[ "$profile" == developer || "$profile" == tester ]] || fail 'требуется явный профиль'
source /etc/os-release
[[ "${ID:-}:${VERSION_CODENAME:-}:$(dpkg --print-architecture)" == debian:trixie:amd64 ]] ||
    fail 'требуется Debian trixie amd64'
[[ -x "$python" && "$(id -u)" != 0 ]] || fail 'нужны закреплённый Python и обычный пользователь'
"$python" -B -c 'import sys, PIL; sys.exit((sys.version.split()[0], PIL.__version__) != tuple(sys.argv[1:]))' \
    "$PYTHON_VERSION" "$PILLOW_VERSION"
repo=${NLB_REPO:-/workspace/NLBNavigator}
prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
run_root=${NLB_RUN_ROOT:-/workspace/nlb-cloud/runs}
ref=${NLB_CLOUD_RECIPE_REF:?Укажите полный проверенный SHA рецепта}
[[ "${_NLB_PREPARING:-}" != 1 ]] || fail 'служебная активация недопустима для Setup'

stage=рецепт
"${common[@]}" path "$repo"
"${common[@]}" separate "$repo" "$prefix" "$run_root"
expected=$("${common[@]}" recipe "$repo" "$ref" "$profile")
export NLB_REPO="$repo" NLB_CLOUD_ROOT="$prefix" NLB_RUN_ROOT="$run_root"
if [[ -e "$prefix" || -L "$prefix" ]]; then
    "${common[@]}" path "$prefix"
    [[ -f "$prefix/ready.json" && ! -L "$prefix/ready.json" &&
       "$(<"$prefix/ready.json")" == "$expected" ]] ||
        fail 'префикс занят, неполон или не соответствует рецепту/профилю; используйте новый'
    "${common[@]}" path "$run_root"
    stage=диагностика
    bash "$scripts/doctor.sh"
    printf 'Проверен существующий профиль %s в %s\n' "$profile" "$prefix"
    exit 0
fi
(( ! check )) || fail 'готовый префикс отсутствует'
[[ -z "${NLB_ENV:-}" && -z "${NLB_ACTIVE_ROOT:-}" ]] ||
    fail 'запустите установку из чистой оболочки'
jobs=$("${common[@]}" jobs)

stage=каталоги
# Для полей Codex создаём только заранее определённый родитель.
if [[ "$prefix" == /workspace/nlb-cloud/v1 && ! -e /workspace/nlb-cloud && ! -L /workspace/nlb-cloud ]]; then
    "${common[@]}" absent /workspace/nlb-cloud
    mkdir -m 700 -- /workspace/nlb-cloud || "${common[@]}" path /workspace/nlb-cloud
fi
"${common[@]}" absent "$prefix"
exec 9<"$(dirname -- "$prefix")"
flock -n 9 || fail 'подготовка в этом каталоге уже идёт'
"${common[@]}" absent "$prefix"
if [[ ! -e "$run_root" && ! -L "$run_root" ]]; then
    "${common[@]}" absent "$run_root"
    mkdir -m 700 -- "$run_root"
fi
"${common[@]}" path "$run_root"
mkdir -m 700 -- "$prefix"
printf '%s\n' "$expected" > "$prefix/manifest.json"
printf '%s\n' "$profile" > "$prefix/profile"
printf '%s\n' "$ref" > "$prefix/recipe-ref"
install -m 600 -- "$scripts/"{activate.sh,dependencies.lock,common.py} "$prefix/"
printf 'NLB Cloud: профиль %s, %s задач сборки, рецепт %s\n' "$profile" "$jobs" "$ref"

stage=apt
apt_root="$prefix/apt"
sysroot="$prefix/debian"
mkdir -p -- "$apt_root"/{archives,lists,empty,log} "$prefix"/{src,build} "$sysroot"
printf 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg check-valid-until=no] https://snapshot.debian.org/archive/debian/%s/ trixie main\n' \
    "$DEBIAN_SNAPSHOT" >"$apt_root/sources.list"
cat > "$apt_root/apt.conf" <<EOF
Dir::Etc::main "/dev/null";
Dir::Etc::parts "$apt_root/empty";
Dir::Etc::sourcelist "$apt_root/sources.list";
Dir::Etc::sourceparts "$apt_root/empty";
Dir::State::status "/var/lib/dpkg/status";
Dir::State::lists "$apt_root/lists";
Dir::State::extended_states "$apt_root/extended_states";
Dir::Cache "$apt_root";
Dir::Cache::archives "$apt_root/archives";
Dir::Log "$apt_root/log";
Debug::NoLocking "true";
APT::Update::Error-Mode "any";
Acquire::Languages "none";
Acquire::Retries "3";
EOF
dpkg-query -W -f='${binary:Package}\t${Version}\t${Architecture}\n' >"$prefix/base-packages.tsv"
APT_CONFIG="$apt_root/apt.conf" apt-get update
APT_CONFIG="$apt_root/apt.conf" apt-get -y --download-only --no-install-recommends install \
    cmake ninja-build xvfb xauth xdotool openbox x11-utils imagemagick dbus \
    libsdl3-image-dev libsdl3-ttf-dev libfreetype-dev zlib1g-dev \
    libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxi-dev libxfixes-dev \
    libxinerama-dev libxss-dev libgl-dev libegl-dev \
    libsdl2-dev libsdl2-image-dev libsdl2-ttf-dev libsdl2-mixer-dev libluajit-5.1-dev
shopt -s nullglob
debs=("$apt_root"/archives/*.deb)
"${common[@]}" debs "$sysroot" "${debs[@]}" >"$prefix/debian-packages.tsv"

# Восстанавливаем только отсутствующие runtime-цели линков development-пакетов.
for link in "$sysroot"/usr/lib/x86_64-linux-gnu/*.so; do
    [[ -L "$link" && ! -e "$link" ]] || continue
    target=$(readlink -- "$link")
    [[ "$target" =~ ^[A-Za-z0-9_+.-]+\.so\.[A-Za-z0-9_.-]+$ &&
       -f "/usr/lib/x86_64-linux-gnu/$target" ]] || continue
    dest="$(dirname -- "$link")/$target"
    "${common[@]}" absent "$dest"
    ln -sT -- "/usr/lib/x86_64-linux-gnu/$target" "$dest"
done

fetch_archive() {
    local name=$1 url=$2 checksum=$3 algorithm=$4 target=$5 part top extract
    part=$(mktemp -d "$prefix/src/$name.XXXXXXXX")
    curl -q -fLsS --proto '=https' --proto-redir '=https' --max-redirs 8 --retry 3 \
        --connect-timeout 20 --max-time 600 --output "$part/archive.tar.gz" "$url"
    printf '%s  %s\n' "$checksum" "$part/archive.tar.gz" | "$algorithm" -c -
    extract=$(mktemp -d "$prefix/src/unpack.XXXXXXXX")
    top=$("${common[@]}" unpack "$part/archive.tar.gz" "$extract")
    "${common[@]}" absent "$target"
    mv -T --update=none-fail -- "$top" "$target"
}

stage=архивы
fetch_archive sdl "https://codeload.github.com/libsdl-org/SDL/tar.gz/refs/tags/release-$SDL_VERSION" \
    "$SDL_SHA512" sha512sum "$prefix/src/sdl"
fetch_archive mixer "https://codeload.github.com/libsdl-org/SDL_mixer/tar.gz/refs/tags/release-$MIXER_VERSION" \
    "$MIXER_SHA512" sha512sum "$prefix/src/mixer"
fetch_archive instead "https://codeload.github.com/instead-hub/instead/tar.gz/$INSTEAD_REF" \
    "$INSTEAD_SHA512" sha512sum "$prefix/src/instead"
if [[ "$profile" == developer ]]; then
    stage=java
    fetch_archive jdk "$CORRETTO_URL" "$CORRETTO_SHA256" sha256sum "$prefix/jdk"
    fetch_archive maven "$MAVEN_URL" "$MAVEN_SHA512" sha512sum "$prefix/maven"
fi

stage=нативные-зависимости
export _NLB_PREPARING=1
source "$scripts/activation-guard.sh"
nlb_activate_verified staged-prefix "$repo" "$prefix" "$run_root"
(
    build_profile=$(mktemp -d "$run_root/setup-build.XXXXXXXX")
    mkdir -m 700 -- "$build_profile"/{home,config,cache,data,state,tmp}
    export HOME="$build_profile/home" XDG_CONFIG_HOME="$build_profile/config"
    export XDG_CACHE_HOME="$build_profile/cache" XDG_DATA_HOME="$build_profile/data"
    export XDG_STATE_HOME="$build_profile/state" TMPDIR="$build_profile/tmp"
    export C_INCLUDE_PATH="$sysroot/usr/include:$sysroot/usr/include/x86_64-linux-gnu"
    export CPLUS_INCLUDE_PATH="$C_INCLUDE_PATH"
    export LIBRARY_PATH="$sysroot/usr/lib/x86_64-linux-gnu"
    export PKG_CONFIG_PATH="$sysroot/usr/lib/x86_64-linux-gnu/pkgconfig:$sysroot/usr/share/pkgconfig"
    export PKG_CONFIG_SYSROOT_DIR="$sysroot"
    build_dependency() {
        local name=$1
        shift
        cmake -S "$prefix/src/$name" -B "$prefix/build/$name" -G Ninja \
            -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF \
            -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix/$name" "$@"
        cmake --build "$prefix/build/$name" --parallel "$jobs"
        cmake --install "$prefix/build/$name"
    }
    build_dependency sdl -DSDL_X11=ON -DSDL_X11_XTEST=OFF -DSDL_WAYLAND=OFF \
        -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_ALSA=OFF -DSDL_IBUS=OFF \
        -DSDL_PULSEAUDIO=OFF -DSDL_SNDIO=OFF -DSDL_PIPEWIRE=OFF -DSDL_KMSDRM=OFF
    build_dependency mixer -DSDL3_DIR="$prefix/sdl/lib/cmake/SDL3" \
        -DSDLMIXER_VENDORED=OFF -DSDLMIXER_TESTS=OFF -DSDLMIXER_EXAMPLES=OFF \
        -DSDLMIXER_FLAC=OFF -DSDLMIXER_GME=OFF -DSDLMIXER_MOD=OFF -DSDLMIXER_MP3=OFF \
        -DSDLMIXER_MIDI=OFF -DSDLMIXER_OPUS=OFF -DSDLMIXER_VORBIS_VORBISFILE=OFF -DSDLMIXER_WAVPACK=OFF
    build_dependency instead -DWITH_GTK3=OFF -DSDL2_LIBRARY=/usr/lib/x86_64-linux-gnu/libSDL2-2.0.so.0
)

stage=закреплённые-данные
"${common[@]}" fetch-data "$prefix/test-data" "$prefix/manifest.json"
stage=диагностика
bash "$scripts/doctor.sh"
stage=маркер
temp=$(mktemp "$prefix/ready.XXXXXXXX")
printf '%s\n' "$expected" >"$temp"
mv -T --update=none-fail -- "$temp" "$prefix/ready.json"
printf 'Готов %s: source %q\n' "$profile" "$prefix/activate.sh"
