#!/usr/bin/env bash
# Восстанавливаем потоки игры после пакетного xvfb-run с 2>&1.
set -euo pipefail

real=${NLB_CI_XVFB_RUN:?Не задан путь к системному xvfb-run}
if [[ $real != /* || ! -f $real || ! -x $real || $real -ef $0 ]]; then
    printf '%s\n' 'xvfb-run: неверный путь к системному скрипту' >&2
    exit 2
fi

options=()
while (($#)); do
    case $1 in
        -a)
            options+=("$1")
            shift
            ;;
        -n|-e|-s)
            (($# >= 2)) || { printf 'xvfb-run: отсутствует значение для %s\n' "$1" >&2; exit 2; }
            options+=("$1" "$2")
            shift 2
            ;;
        --)
            shift
            break
            ;;
        -*)
            printf 'xvfb-run: неизвестный параметр %s\n' "$1" >&2
            exit 2
            ;;
        *) break ;;
    esac
done
(($#)) || { printf '%s\n' 'xvfb-run: отсутствует команда' >&2; exit 2; }

exec 8>&1 9>&2
exec "$real" "${options[@]}" -- /bin/sh -c '
    exec 1>&8 2>&9 8>&- 9>&-
    exec "$@"
' xvfb-child "$@"
