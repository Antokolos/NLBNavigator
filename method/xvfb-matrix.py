"""Заранее заданные серии с отдельными профилями и штатным строгим вердиктом."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
repo = root / "repo"
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import run_command

routes = ("wolfman-forest-wolfiness-zero-right", "wolfman-guard-low-wolfiness-escape",
          "wolfman-forest-wolfiness-two-page18-bypass")
series = {
    "quiet": [(route, "normal") for route in routes],
    "pressure": [(route, "normal") for route in routes],
    "xvfb-stall": [(routes[0], "window-stop"), (routes[1], "capture-stop")],
}
lane = sys.argv[1]
base = root / "runs" / lane
base.mkdir(mode=0o700)


def cgroup():
    result = {}
    for filename in ("cpu.max", "cpu.stat", "cpu.pressure", "memory.current",
                     "memory.events", "io.pressure"):
        path = Path("/sys/fs/cgroup") / filename
        if path.is_file():
            result[filename] = path.read_text()
    return result


def run(index, route, mode):
    directory = base / route
    directory.mkdir(mode=0o700)
    command = [sys.executable, root / "work/observe-xvfb.py", repo,
               directory / "observed.jsonl", mode,
               "--runtime", "instead", "--route",
               repo / "tests/differential/routes" / (route + ".json"),
               "--game", root / "pins/export",
               "--base-theme", root / "pins/instead/themes/default",
               "--instead-binary", "/workspace/nlb-developer-env-v1/instead/bin/sdl-instead",
               "--output", directory / "result"]
    cpu_before = cgroup()
    outcome = run_command(command, directory / "launch", repo, 330, display=140 + index * 3)
    (directory / "measure.json").write_text(json.dumps({
        "mode": mode, "route": route, "process": outcome, "cpu_before": cpu_before,
        "cpu_after": cgroup(),
    }, indent=2, ensure_ascii=False) + "\n")
    print(lane, route, json.dumps(outcome, ensure_ascii=False), flush=True)
    return outcome


burners = []
try:
    if lane == "pressure":
        worker = "import time; end=time.monotonic()+330\nwhile time.monotonic()<end: pass"
        for _ in range(2):
            burners.append(subprocess.Popen([sys.executable, "-c", worker],
                             cwd=base, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        with ThreadPoolExecutor(max_workers=3) as pool:
            tasks = [pool.submit(run, index, *case) for index, case in enumerate(series[lane])]
            outcomes = [task.result() for task in tasks]
    else:
        outcomes = [run(index, *case) for index, case in enumerate(series[lane])]
finally:
    for burner in burners:
        if burner.poll() is None:
            burner.terminate()
        burner.wait(timeout=5)
    (base / "workers.json").write_text(json.dumps([
        {"pid": p.pid, "exit": p.returncode} for p in burners]) + "\n")
sys.exit(0 if all(result["exit"] == 0 and result["clean"] and
                  not result["leftover"] for result in outcomes) else 1)
