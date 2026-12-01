import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
repo = root / "repo-acceptance"
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import run_command

pins = Path("/workspace/nlb-issue80.vcv8HaXm/pins")
dest = root / "out/exact/target"
runner = repo / "tests/differential/run_route.py"
binary = Path("/workspace/nlb-developer-env-v1/instead/bin/sdl-instead")
base = ["--runtime", "instead", "--base-theme", pins / "instead/themes/default",
        "--game", pins / "export"]
results = {}
for mode in ("xwininfo", "import", "rgb", "pause", "isolation"):
    target = dest / mode
    target.mkdir()
    route = (root / "work/ingress-route.json" if mode == "pause"
             else repo / "tests/differential/routes/wolfman-opening.json")
    arguments = [*base, "--route", route, "--instead-binary",
                 root / "work/sdl-ingress.sh" if mode == "pause" else binary,
                 "--output", target / "result"]
    if mode == "isolation":
        command = list(map(str, [sys.executable, runner, "--isolated-x11", *arguments]))
        result = subprocess.run(command, cwd=repo, capture_output=True, timeout=110)
        (target / "stdout.log").write_bytes(result.stdout)
        (target / "stderr.log").write_bytes(result.stderr)
        outcome = {"exit": result.returncode, "argv": command,
                   "process": json.loads((target / "result/isolation/process.json").read_text())}
    else:
        command = [sys.executable, root / "work/exact-probe.py", mode, target / "probe", *arguments]
        outcome = run_command(command, target / "launch", repo, 160, display=210)
    results[mode] = outcome
    (target / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
    print(mode, outcome["exit"], flush=True)
(dest / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
sys.exit(0 if [r["exit"] for r in results.values()] == [1,1,0,0,0] else 1)
