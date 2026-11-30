"""Наблюдает имя потомка, оставшегося после выхода xvfb-run."""
import sys
from pathlib import Path
from diagnose_process import run_command

root = Path(__file__).resolve().parent
game = Path("/workspace/nlb-environment/test-data")
repo = root / "checkout"
output = root / "diagnose-missing"
runner = repo / "tests/differential/run_route.py"
route = root / "acceptance/specs/missing-slot.json"
result = run_command([sys.executable, runner, "--runtime", "instead", "--route", route,
                      "--output", output / "instead", "--game", game / "instead-am_i_a_monster_vn",
                      "--base-theme", game / "instead/themes/default",
                      "--instead-binary", "/workspace/nlb-environment/instead/bin/sdl-instead"],
                     output / "logs", repo, 80, display=804)
print(result)
