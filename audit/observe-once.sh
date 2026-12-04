#!/usr/bin/env bash
# Вызывается из отдельной оболочки у 60-й секунды при отсутствии state-log.
set -euo pipefail
set -o noclobber
umask 077
ID=$1
[[ "$ID" =~ ^[AB][12]$ ]]
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
O="$root/runs"
P=/workspace/scratch/pr82-tester-acceptance.mnkvHIO0/prefix-tester
KIT="$root/diagnostic"
IFS= read -r line < "$O/$ID.log"
ATTEMPT=${line##*: }
[[ "$ATTEMPT" == "$O/task."* && "$(realpath -e "$ATTEMPT")" == "$ATTEMPT" &&
   ! -e "$O/$ID.exit" && ! -e "$ATTEMPT/nlbnavigator/state-log.jsonl" ]]
cmd=(env -i PATH="$P/debian/usr/bin:/usr/bin:/bin"
     LD_LIBRARY_PATH="$P/debian/usr/lib/x86_64-linux-gnu" LANG=C.UTF-8
     /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3 -B
     "$KIT/observe-sdl.py" "$ATTEMPT")
printf '%q ' "${cmd[@]}" > "$O/$ID.observe.command"
printf '\n' >> "$O/$ID.observe.command"
date -u +%FT%T.%NZ > "$O/$ID.observe.started"
if "${cmd[@]}" > "$O/$ID.observe.log" 2>&1; then code=0; else code=$?; fi
date -u +%FT%T.%NZ > "$O/$ID.observe.finished"
printf '%s\n' "$code" > "$O/$ID.observe.exit"
cat "$O/$ID.observe.log" "$O/$ID.observe.exit"
exit "$code"
