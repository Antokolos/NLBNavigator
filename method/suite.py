from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
repo = root / "repo-ready"
sys.path.insert(0, str(repo / "tests/differential"))
from save_load_process import run_command

data = Path("/workspace/nlb-issue80.vcv8HaXm/pins")
wolf = root / "pins/wolfman"
export = data / "export"
base_theme = data / "instead/themes/default"
binary = Path("/workspace/nlb-developer-env-v1/instead/bin/sdl-instead")
player = root / "build/nlb_sdl"
runner = repo / "tests/differential/run_route.py"
routes = ("wolfman-forest-wolfiness-zero-right", "wolfman-guard-low-wolfiness-escape",
          "wolfman-forest-wolfiness-two-page18-bypass")


def cgroup():
    result = {}
    for name in ("cpu.max", "cpu.stat", "cpu.pressure", "memory.events", "io.pressure"):
        path = Path("/sys/fs/cgroup") / name
        if path.is_file():
            result[name] = path.read_text()
    return result


def collect(output):
    ledger = output / "x11-diagnostics.jsonl"
    if not ledger.is_file():
        return {}
    events = [json.loads(line) for line in ledger.read_text().splitlines()]
    seconds = {}
    for name, items in (
        ("import", [e for e in events if e["kind"] == "command" and e["argv"][3:4] == ["import"]]),
        ("capture", [e for e in events if e["kind"] == "frame"]),
    ):
        values = sorted(row["seconds"] for row in items)
        if values:
            seconds[name] = {"n": len(values), "p50": statistics.median(values),
                             "p95": values[(len(values) * 95 + 99) // 100 - 1],
                             "max": values[-1],
                             "bytes": sum(item.get("bytes", 0) for item in items),
                             "rcs": sorted({item.get("rc") for item in items}, key=str)}
    seconds["startup"] = {e["phase"]: e for e in events if e["kind"] == "ready"}
    if (output / "failure.jsonl").is_file():
        seconds["failure"] = [json.loads(line) for line in (output / "failure.jsonl").read_text().splitlines()]
    return seconds


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def launch(route, target, runtime, display=None):
    spec = repo / "tests/differential/routes" / f"{route}.json"
    output = target / runtime if runtime != "compare" else target
    command = [sys.executable, runner, "--runtime", runtime, "--route", spec, "--output", output]
    if runtime == "instead":
        command.extend(["--game", export, "--base-theme", base_theme, "--instead-binary", binary])
    if runtime == "nlbnavigator":
        command.extend(["--player", player, "--book", wolf, "--theme", export / "themes/default",
                        "--base-theme", base_theme, "--timeout", "300"])
    measured_before = cgroup()
    result = run_command(command, target / f"launch-{runtime}", repo, 330, display=display)
    raw = output / ("comparison-report.json" if runtime == "compare" else "route-report.json")
    verdict = json.loads(raw.read_text()).get("ok") if raw.is_file() else None
    report = {"runtime": runtime, "route": route, "result": result, "ok": verdict,
              "cpu_before": measured_before, "cpu_after": cgroup()}
    if runtime == "instead":
        report["metrics"] = collect(output)
    write(target / f"{runtime}-summary.json", report)
    print(runtime, route, result["exit"], verdict, round(result["seconds"], 2), target, flush=True)
    return report


def passed(report):
    result = report["result"]
    return result["exit"] == 0 and result["clean"] and not result["leftover"] and report["ok"] is True


mode = sys.argv[1]
if mode == "catalog" and (root / "logs" / "catalog-parallel-reserved").is_file():
    path = root / "logs" / "accepted-catalog-parallel.exit"
    while not path.is_file():
        time.sleep(3)
    code = int(path.read_text())
    print("Фактический прогон каталога записан в accepted-catalog-parallel.log, код", code)
    sys.exit(code)
dest = root / "out" / "accepted" / mode
dest.mkdir()
attempts = []
if mode == "serial":
    for round_number in range(1, 6):
        for route in routes:
            case = dest / f"{round_number}-{route}"
            case.mkdir()
            attempts.append(launch(route, case, "instead", 141))
elif mode == "pressure":
    for round_number in range(1, 6):
        burners = []
        try:
            for i in range(2):
                command = [sys.executable, "-c",
                           "import time; end=time.monotonic()+330\nwhile time.monotonic()<end: pass"]
                burners.append(subprocess.Popen(command, cwd=dest, stdout=subprocess.DEVNULL,
                                                 stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL))
            with ThreadPoolExecutor(max_workers=3) as pool:
                pending = []
                for i, route in enumerate(routes):
                    case = dest / f"{round_number}-{route}"
                    case.mkdir()
                    pending.append(pool.submit(launch, route, case, "instead", 151 + i * 3))
                attempts.extend(job.result() for job in pending)
        finally:
            for process in burners:
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=5)
            write(dest / f"burners-{round_number}.json",
                  [{"pid": process.pid, "exit": process.returncode} for process in burners])
elif mode in ("catalog", "catalog-parallel"):
    entries = json.loads((repo / "tests/differential/catalog.json").read_text())["routes"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for entry in entries:
            route = entry["id"]
            case = dest / route
            case.mkdir()
            instead_job = pool.submit(launch, route, case, "instead", 171)
            sdl_job = pool.submit(launch, route, case, "nlbnavigator", 174)
            left, right = instead_job.result(), sdl_job.result()
            attempts.extend((left, right))
            if passed(left) and passed(right):
                attempts.append(launch(route, case, "compare"))
            else:
                write(case / "comparison-skipped.json",
                      {"reason": "ненулевой код или строгий вердикт движка"})
else:
    raise RuntimeError(f"Неизвестная серия: {mode}")
write(dest / "summary.json", attempts)
sys.exit(0 if all(map(passed, attempts)) else 1)
