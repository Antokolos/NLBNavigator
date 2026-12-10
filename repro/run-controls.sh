#!/usr/bin/env bash
set -eu
root=$(cd "$(dirname "$0")" && pwd -P)
cd "$root/repo"
source /workspace/nlb-cloud/v1/activate.sh
export TMPDIR="$root/tmp"
data="$NLB_ENV/test-data"
case "$1" in
    sdl-cancel|sdl-nested)
        out="$root/$1"
        mkdir "$out"
        book="$data/wolfman"
        choice='advance-until:page_change,1,400,347'
        if [[ "$1" == sdl-cancel ]]; then
            book="$root/fixtures/wolfman-cancel"
            choice='clickchoice:1'
        fi
        python3 - "$root/evidence/sdl/route.script" "$out/route.script" "$choice" <<'PY'
from pathlib import Path
import sys
prior, new = map(Path, sys.argv[1:3])
lines = prior.read_text().splitlines()
last = max(i for i,line in enumerate(lines) if line == "clickchoice:1")
new.write_text("set:p2Attempt=false\n" + "\n".join(
    [line for line in lines[:last] if not line.startswith("shot:")] + [sys.argv[3]]) + "\n")
PY
        mkdir "$out/home"
        export HOME="$out/home" XDG_CONFIG_HOME="$out/home/config" XDG_CACHE_HOME="$out/home/cache" XDG_DATA_HOME="$out/home/data"
        export NLB_TEST_SDL_AUTO_ENTRY_LOG="$out/events.jsonl" SDL_AUDIODRIVER=dummy
        command=("$root/build/nlb_sdl" "$book" explore vn --no-sound --theme "$data/instead-am_i_a_monster_vn/themes/default" --base-theme "$data/instead/themes/default" --lang ru --window 1920x1080 --script "$out/route.script" --state-log "$out/state-log.jsonl" --state-vars p2Attempt,wolfiness)
        ;;
    instead-cancel)
        out="$root/$1"
        mkdir "$out"
        python3 - "$root/evidence/route.json" "$out/route.json" <<'PY'
from pathlib import Path
import json, sys
p = json.loads(Path(sys.argv[1]).read_text())
p["steps"] = p["steps"][:-2]
p["steps"][-1].pop("expect")
p["steps"][-1].pop("visual_change_from")
Path(sys.argv[2]).write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n")
PY
        export NLB_TEST_INSTEAD_AUTO_ENTRY_LOG="$out/runtime/instead-game-overlay/.nlb-test-auto-entry.jsonl"
        command=(python3 tests/differential/run_route.py --runtime instead --game "$root/fixtures/instead-cancel" --instead-binary "$NLB_ENV/instead/bin/sdl-instead" --route "$out/route.json" --output "$out/runtime" --base-theme "$data/instead/themes/default" --timeout 190)
        ;;
esac
set -x
set +e
timeout 210 xvfb-run -a -s '-screen 0 1920x1080x24' -e "$out/xvfb.log" dbus-run-session -- "${command[@]}"
result=$?
echo "exit=$result"
exit "$result"
