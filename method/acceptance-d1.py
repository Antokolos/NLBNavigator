import json
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
repo=root/"repo-acceptance"
sys.path.insert(0,str(repo/"tests/differential"))
from save_load_process import run_command
pins=Path("/workspace/nlb-issue80.vcv8HaXm/pins")
dest=root/"out/acceptance-d1"
dest.mkdir()
options=[
 "--player",root/"build/nlb_sdl","--book",root/"pins/wolfman",
 "--theme",pins/"export/themes/default","--base-theme",pins/"instead/themes/default",
 "--instead-binary",Path("/workspace/nlb-developer-env-v1/instead/bin/sdl-instead"),
 "--game",pins/"export","--output",dest/"result",
]
command=[sys.executable,repo/"tests/differential/check_wolfman_paired_save_load.py",*options]
out=run_command(command,dest/"launch",repo,4500)
(dest/"outcome.json").write_text(json.dumps(out,indent=2)+"\n")
print(out)
sys.exit(0 if out["exit"]==0 and out["clean"] and not out["leftover"] else 1)
