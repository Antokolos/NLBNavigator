import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
repo = root / "repo-ready"
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import run_command

pins = Path("/workspace/nlb-issue80.vcv8HaXm/pins")
dest = root / "out" / "accepted" / "save-portion-retry"
dest.mkdir()
command = [sys.executable, repo / "tests/differential/check_wolfman_save_portion.py",
           "--player", root / "build/nlb_sdl", "--book", root / "pins/wolfman",
           "--theme", pins / "export/themes/default", "--base-theme", pins / "instead/themes/default",
           "--output", dest / "result"]
result = run_command(command, dest / "launch", repo, 900, display=199)
(dest / "outcome.json").write_text(json.dumps(result, indent=2) + "\n")
print(result)
sys.exit(0 if result["exit"] == 0 and result["clean"] and not result["leftover"] else 1)
