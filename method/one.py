from pathlib import Path
import sys
from save_load_process import run_command
w = Path(__file__).resolve().parents[1]
p = Path("/workspace/nlb-issue80.vcv8HaXm/pins")
repo = w/"repo"
case = w/"out"/sys.argv[1]
route = sys.argv[2] if len(sys.argv)>2 else "wolfman-opening"
case.mkdir()
result=run_command([sys.executable, repo/"tests/differential/run_route.py",
    "--runtime","instead","--route",repo/"tests/differential/routes"/(route+".json"),
    "--game",p/"export","--base-theme",p/"instead/themes/default","--output",case/"result"],
    case/"launch",repo,250,display=132)
print(result)
sys.exit(result['exit'])
