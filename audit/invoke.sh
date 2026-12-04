#!/usr/bin/env bash
# Команда запуска и фиксация exit по TESTER_PROTOCOL.md.
set -euo pipefail
set -o noclobber
umask 077
ID=$1 VARIANT=$2
[[ "$ID" =~ ^[AB][12]$ && ${ID:0:1} == "$VARIANT" ]]
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
KIT="$root/diagnostic"
O="$root/runs"
R=/workspace/pr82-final-63e0153.r5OEBwIW/checkout
P=/workspace/scratch/pr82-tester-acceptance.mnkvHIO0/prefix-tester
PLAYER=/workspace/pr82-final-63e0153.r5OEBwIW/runs/task.A8oFrgCq/build/nlb_sdl
cmd=(env -i LANG=C.UTF-8 LC_ALL=C.UTF-8
     PATH=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin:/usr/local/bin:/usr/bin:/bin
     bash --noprofile --norc "$KIT/run-sdl-ab.sh" "$VARIANT" "$R" "$P" "$PLAYER" "$O")
printf '%q ' "${cmd[@]}" > "$O/$ID.command"
printf '\n' >> "$O/$ID.command"
date -u +%FT%T.%NZ > "$O/$ID.started"
if "${cmd[@]}" > "$O/$ID.log" 2>&1; then code=0; else code=$?; fi
date -u +%FT%T.%NZ > "$O/$ID.finished"
printf '%s\n' "$code" > "$O/$ID.exit"
cat "$O/$ID.log" "$O/$ID.exit"
exit "$code"
