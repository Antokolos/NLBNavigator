"""Run one stock differential command with the existing lifecycle supervisor."""
import json
from pathlib import Path
import sys

repo, route, pair, monitor, player, prefix = map(Path, sys.argv[1:7])
engine = sys.argv[7]
root = repo.parent
assert all(p.resolve(strict=True) == p for p in (repo, route, pair, monitor, player, prefix))
assert all(p.is_relative_to(root) for p in (pair, monitor, player))
assert route.is_relative_to(repo)

sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import Cancellation, run_command

runner = repo / "tests/differential/run_route.py"
data = prefix / "test-data"
game = data / "instead-am_i_a_monster_vn"
theme = data / "instead/themes/default"
out = pair if engine == "compare" else pair / engine
args = [sys.executable, "-B", runner, "--runtime", engine, "--route", route, "--output", out]
display, seconds = None, 240
if engine == "nlbnavigator":
    args = [sys.executable, "-B", repo / "tools/cloud/check-x11.py", monitor, *args,
            "--timeout", "450", "--player", player, "--book", data / "wolfman",
            "--theme", game / "themes/default", "--base-theme", theme]
    display, seconds = 199, 480
elif engine == "instead":
    args.extend(["--isolated-x11", "--timeout", "600", "--instead-binary", prefix / "instead/bin/sdl-instead",
                 "--game", game, "--base-theme", theme])
    seconds = 625
else:
    assert engine == "compare"
with Cancellation().watch() as cancellation:
    result = run_command(args, monitor / "logs" / engine, repo, seconds, display=display, cancellation=cancellation)
summary = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
(monitor / f"{engine}-result.json").write_text(summary)
print(summary, end="")
if (not result["clean"] or result["leftover"] or result["cancelled"] or result["timed_out"]
        or result["supervisor_error"] or result["exit"] is None or result["exit"] < 0):
    sys.exit(70)
sys.exit(result["exit"])
