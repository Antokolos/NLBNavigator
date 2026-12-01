from pathlib import Path
from shutil import which
import json
import sys

root = Path(__file__).resolve().parents[1]
repo = root / "repo"
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import run_command

bench = root / "runs" / "frame-probe-rgb"
bench.mkdir(mode=0o700)
source = root / "runs/quiet/wolfman-forest-wolfiness-zero-right/result/14-road-final-portion.png"
result = run_command([sys.executable, root / "work/frame-probe-rgb.py", bench, source], bench / "launch",
                     repo, 180, display=167)
(bench / "measure.json").write_text(json.dumps(result, indent=2) + "\n")
sys.exit(0 if result["exit"] == 0 and result["clean"] and not result["leftover"] else 1)
