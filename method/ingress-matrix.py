from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]
repo = root / "repo"
sys.path.insert(0, str(repo / "tests/differential"))
from run_route import load_route
from save_load_process import run_command

original = repo / "tests/differential/routes/wolfman-forest-wolfiness-two-page18-bypass.json"
route = load_route(original)
assert not route.get("prefix")
end = next(i for i, step in enumerate(route["steps"], 1)
           if step["id"] == "zoo-escape-final-portion")
assert end == 13
route["steps"] = route["steps"][:end]
route_file = root / "work/ingress-route.json"
with route_file.open("x", encoding="utf-8") as out:
    json.dump(route, out, ensure_ascii=False, indent=2)

for index, mode in enumerate(("no-delay", "delayed-player")):
    directory = root / "runs" / "input-ingress" / mode
    directory.mkdir(parents=True, mode=0o700)
    command = [sys.executable, root / "work/observe-ingress.py", repo,
               directory / "observed.jsonl", mode,
               "--runtime", "instead", "--route", route_file,
               "--game", root / "pins/export",
               "--base-theme", root / "pins/instead/themes/default",
               "--instead-binary", root / "work/sdl-ingress.sh",
               "--output", directory / "result"]
    outcome = run_command(command, directory / "launch", repo, 210, display=185 + index * 3)
    (directory / "measure.json").write_text(json.dumps({"process": outcome, "mode": mode},
                                                      indent=2) + "\n")
    print(mode, outcome, flush=True)
