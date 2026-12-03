#!/usr/bin/env bash
# Подключать из префикса. Проверка готовности запускается отдельно.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo 'Подключите activate.sh через source.' >&2
    exit 2
fi

_nlb_activate() {
    local root profile jobs sysroot
    root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P) || return 1
    if [[ -n "${NLB_ACTIVE_ROOT:-}" ]]; then
        [[ "$NLB_ACTIVE_ROOT" == "$root" && "${NLB_ENV:-}" == "$root" ]] || {
            echo 'Для другого префикса откройте чистую оболочку.' >&2
            return 2
        }
        return 0
    fi
    if [[ -n "${NLB_ENV:-}" && "$NLB_ENV" != "$root" ]]; then
        echo 'Уже активирована другая среда.' >&2
        return 2
    fi
    if [[ ! -f "$root/profile" || -L "$root/profile" ||
          ! -f "$root/dependencies.lock" || -L "$root/dependencies.lock" ||
          ! -f "$root/common.py" || -L "$root/common.py" ||
          ! -d "$root/debian/usr" ]]; then
        echo 'Префикс не подготовлен.' >&2
        return 2
    fi
    if [[ "${_NLB_PREPARING:-}" != 1 && ( ! -f "$root/ready.json" || -L "$root/ready.json" ) ]]; then
        echo 'Префикс не прошёл Setup.' >&2
        return 2
    fi
    profile=$(<"$root/profile")
    local PYTHON_HOME
    # Закреплённые значения поставляются вместе с этим префиксом.
    source "$root/dependencies.lock" || return 1
    jobs=$("$PYTHON_HOME/bin/python3" -B "$root/common.py" jobs) || return 2
    sysroot="$root/debian"
    local tool_path="$PYTHON_HOME/bin:$root/instead/bin:$sysroot/usr/bin"
    case "$profile" in
        developer)
            export JAVA_HOME="$root/jdk" MAVEN_HOME="$root/maven"
            tool_path="$JAVA_HOME/bin:$MAVEN_HOME/bin:$tool_path"
            ;;
        tester) ;;
        *) echo 'Неизвестный профиль префикса.' >&2; return 2 ;;
    esac
    export NLB_ENV="$root" NLB_CLOUD_ROOT="$root" NLB_ACTIVE_ROOT="$root"
    export NLB_CLOUD_PROFILE="$profile" NLB_JOBS="$jobs"
    export PATH="$tool_path:$PATH"
    export LD_LIBRARY_PATH="$root/mixer/lib:$root/sdl/lib:$sysroot/usr/lib/x86_64-linux-gnu"
    export CMAKE_PREFIX_PATH="$root/mixer:$root/sdl:$sysroot/usr"
    export PKG_CONFIG_PATH="$root/mixer/lib/pkgconfig:$root/sdl/lib/pkgconfig"
    export XDG_CONFIG_DIRS="$sysroot/etc/xdg:${XDG_CONFIG_DIRS:-/etc/xdg}"
    export XDG_DATA_DIRS="$sysroot/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
    export PYTHONDONTWRITEBYTECODE=1
}

if _nlb_activate; then
    unset -f _nlb_activate
else
    unset -f _nlb_activate
    return 2
fi
