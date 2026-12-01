"""Сводка необработанных X11-команд, трасс и выходов."""
from collections import defaultdict
import json
from pathlib import Path
import statistics

root = Path(__file__).resolve().parents[1]


def percentile(values, p):
    rank = (p * len(values) + 99) // 100
    return round(sorted(values)[max(0, rank - 1)], 2)


def stats(values):
    return {"n": len(values), "p50_ms": round(statistics.median(values), 2),
            "p95_ms": percentile(values, 95), "max_ms": round(max(values), 2)}


def cpu(raw):
    return {field: int(value) for field, value in
            (line.split() for line in raw.get("cpu.stat", "").splitlines())}


def run_summary(measure):
    directory = measure.parent
    result = json.loads(measure.read_text())
    events = [json.loads(line) for line in (directory / "observed.jsonl").read_text().splitlines()]
    operations = defaultdict(list)
    failed = defaultdict(list)
    for e in events:
        if e["kind"] in ("command_exit", "command_timeout"):
            argv = e["argv"]
            start = argv[3:] if argv[0] == "timeout" else argv
            key = start[0] + (" " + start[1] if start[0] == "xdotool" else "")
            operations[key].append(e["elapsed_ns"] / 1e6)
            if e.get("rc") != 0:
                failed[key].append({k: e[k] for k in ("kind", "rc", "combined", "output", "argv", "elapsed_ns") if k in e})
        elif e["kind"] == "frame_end":
            operations["полный кадр"].append(e["elapsed_ns"] / 1e6)
    before, after = (cpu(result.get(k, {})) for k in ("cpu_before", "cpu_after"))
    data = directory / "result"
    progress_path = data / "progress.json"
    progress = json.loads(progress_path.read_text()) if progress_path.is_file() else {}
    report_path = data / "route-report.json"
    report = json.loads(report_path.read_text()) if report_path.is_file() else {}
    frames = [e for e in events if e["kind"] == "frame_start"]
    result.setdefault("route", "wolfman-forest-wolfiness-two-page18-bypass")
    result.update({
        "lane": directory.parent.name,
        "renderer_steps": len(progress.get("completed_steps", [])),
        "steps": progress.get("total_steps"),
        "png_present": sum(e.get("present", False) for e in events if e["kind"] == "frame_end"),
        "last_step": next(iter(progress.get("completed_steps", [])[-1:]), None),
        "first_frame_bounds": frames[0]["window"][2:] if frames else None,
        "exception": next((e for e in reversed(events) if e["kind"] == "exception"), None),
        "errors": report.get("errors", progress.get("trace_errors", [])),
        "verdict": report.get("ok"),
        "operations": {key: stats(values) for key, values in operations.items()},
        "helper_nonzero_or_timeout": dict(failed),
        "cpu_delta": {k: after[k] - v for k, v in before.items() if k in after},
    })
    return result


cases = [run_summary(path) for path in sorted(root.glob("runs/*/*/measure.json"))]
print(json.dumps(cases, ensure_ascii=False, indent=2))
