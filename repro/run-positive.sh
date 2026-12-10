#!/usr/bin/env bash
set -u
root=$(cd "$(dirname "$0")" && pwd -P)
cd "$root/repo" || exit 1
source /workspace/nlb-cloud/v1/activate.sh || exit 1
export TMPDIR="$root/tmp"
data="$NLB_ENV/test-data"
route=tests/differential/routes/wolfman-forest-wolfiness-two-right.json
bundle="${BUNDLE:-$root/evidence}"
mkdir -p "$bundle"
python3 - "$route" "$bundle/route.json" <<'PY'
import json,sys
from pathlib import Path
p=json.loads(Path(sys.argv[1]).read_text())
steps=p["steps"]
i=next(i for i,s in enumerate(steps) if s["id"]=="forest-page-16-right-to-page23")
p["steps"]=steps[:i+1]+[{"id":f"p2-redraw-{n}","action":{"type":"capture"},"screenshot":f"p2-redraw-{n}.png","expect":{"page_id":steps[i]["expect"]["page_id"]}} for n in (1,2)]
Path(sys.argv[2]).write_text(json.dumps(p,ensure_ascii=False,indent=2)+"\n")
PY
test -s "$bundle/route.json" || exit 1
engine=$1
out="$bundle/$engine"
test ! -e "$out" || exit 1
if [[ "$engine" == sdl ]]; then
    export NLB_TEST_SDL_AUTO_ENTRY_LOG="$bundle/$engine.events.jsonl"
    args=(--runtime nlbnavigator --player "$root/build/nlb_sdl" --book "$data/wolfman" --theme "$data/instead-am_i_a_monster_vn/themes/default")
else
    export NLB_TEST_INSTEAD_AUTO_ENTRY_LOG="$out/instead-game-overlay/.nlb-test-auto-entry.jsonl"
    args=(--runtime instead --game "$data/instead-am_i_a_monster_vn" --instead-binary "$NLB_ENV/instead/bin/sdl-instead")
fi
set -x
timeout 210 xvfb-run -a -s '-screen 0 1920x1080x24' -e "$bundle/$engine.xvfb.log" dbus-run-session -- python3 tests/differential/run_route.py "${args[@]}" --route "$bundle/route.json" --output "$out" --base-theme "$data/instead/themes/default" --timeout 190
result=$?
echo "exit=$result"
exit "$result"
