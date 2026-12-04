#!/usr/bin/env bash
# Сохранить точную команду, вывод, время и фактический код без повторов.
set -euo pipefail
umask 077
set -o noclobber
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
label=$1
shift
[[ $label =~ ^[0-9][0-9]-[a-z0-9-]+$ ]]
printf '%q ' bash "$root/audit/in-clean-shell.sh" "$label" "$@" > "$root/logs/$label.command"
printf '\n' >> "$root/logs/$label.command"
rc=0
TIMEFORMAT='elapsed_seconds=%R'
{ time bash "$root/audit/in-clean-shell.sh" "$label" "$@" > "$root/logs/$label.log" 2>&1 || rc=$?; } 2> "$root/logs/$label.time"
printf '%s\n' "$rc" > "$root/logs/$label.exit"
printf '%s exit=%s\n' "$label" "$rc"
exit "$rc"
