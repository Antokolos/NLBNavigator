import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
repo = root / "repo-acceptance"
sys.path.insert(0,str(repo / "tests/differential"))
from save_load_process import run_command
dest = root / "out" / "reused-display-ci-fix"
dest.mkdir()
binary = Path("/workspace/nlb-developer-env-v1/instead/bin/sdl-instead")
pins = Path("/workspace/nlb-issue80.vcv8HaXm/pins")
script = repo / "tests/differential/check_instead_save_load.py"
command = [sys.executable, script, "--game", pins/"export", "--base-theme", pins/"instead/themes/default",
           "--instead-binary", binary, "--output", dest/"result"]
outcome = run_command(command, dest/"launch", repo, 1200, display=211)
(dest/"outcome.json").write_text(json.dumps(outcome,indent=2)+"\n")
print(outcome)
sys.exit(0 if outcome["exit"]==0 and outcome["clean"] and not outcome["leftover"] else 1)
