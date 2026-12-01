"""Агрегация первичных отчётов без изменения их вердиктов."""
from collections import defaultdict
import json
from pathlib import Path
import statistics

root = Path(__file__).resolve().parents[1]
results = root / "out/accepted"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def command_ok(report):
    return (report["result"]["exit"] == 0 and report["result"]["clean"]
            and report["result"]["leftover"] is False and report["ok"] is True)


def summarize_mode(mode):
    lane = results / mode
    rows = load(lane / "summary.json")
    groups = defaultdict(list)
    geometry = set()
    for log in lane.glob("*/instead/x11-diagnostics.jsonl"):
        for line in log.read_text().splitlines():
            event = json.loads(line)
            if event["kind"] == "command" and event["argv"][3:4] == ["import"]:
                groups["import_seconds"].append(event["seconds"])
            if event["kind"] == "frame":
                groups["capture_seconds"].append(event["seconds"])
                groups["png_bytes"].append(event["bytes"])
            if event["kind"] == "ready" and event["phase"] == "window_geometry":
                geometry.add(tuple(event["bounds"]))
    stats = {}
    for key, values in groups.items():
        values.sort()
        stats[key] = dict(n=len(values), p50=statistics.median(values),
                          p95=values[(len(values) * 95 + 99) // 100 - 1],
                          min=values[0], max=values[-1])
    return {"total": len(rows), "passed": sum(map(command_ok, rows)), "metrics": stats,
            "geometry": sorted(geometry),
            "outcomes": [dict(route=r["route"], engine=r["runtime"], code=r["result"]["exit"],
                              ok=r["ok"], clean=r["result"]["clean"]) for r in rows]}


def catalog_report():
    lane = results / "catalog-parallel"
    rows = load(lane / "summary.json")
    by_route = defaultdict(dict)
    for row in rows:
        by_route[row["route"]][row["runtime"]] = row
    verified = []
    for route, engines in by_route.items():
        report_path = lane / route / "comparison-report.json"
        comparison = load(report_path) if report_path.is_file() else None
        verified.append({"route": route,
                         "codes": [engines[e]["result"]["exit"] if e in engines else None
                                   for e in ("instead", "nlbnavigator", "compare")],
                         "ok": set(engines) == {"instead", "nlbnavigator", "compare"}
                               and all(map(command_ok, engines.values())),
                         "checkpoints": len(comparison["steps"]) if comparison else None,
                         "text_pairs": len(comparison["text_comparison"]) if comparison else None,
                         "advance_pairs": len(comparison["advance_comparison"]) if comparison else None})
    return {"pairs": len(verified), "passed": sum(row["ok"] for row in verified),
            "checkpoints": sum(row["checkpoints"] or 0 for row in verified),
            "text_pairs": sum(row["text_pairs"] or 0 for row in verified),
            "advance_pairs": sum(row["advance_pairs"] or 0 for row in verified),
            "routes": verified}


report = {
    "head": (root / "logs/accepted-head").read_text().strip(),
    "pressure": summarize_mode("pressure"),
    "serial": summarize_mode("serial"),
    "catalog": catalog_report(),
    "D1-D5": load(root / "out/acceptance-d1/result/save-load-summary.json"),
    "final_head": "a6128e52a4007340db7a436b0c31fc5e9de2a49e",
    "fresh_display_equivalence": load(root / "logs/fresh-display-equivalence.json"),
    "reused_display": load(root / "out/reused-display/outcome.json"),
    "regression": {path.stem: load(path) for path in (results / "regression").glob("*.json")},
    "controls": load(root / "logs/accepted-controls.json"),
}
(root / "logs/accepted-results.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"pressure": report["pressure"]["passed"], "serial": report["serial"]["passed"],
                  "catalog": {k: v for k, v in report["catalog"].items() if k != "routes"},
                  "D1-D5": {k: report["D1-D5"][k] for k in ("ok", "exit_code", "seconds")}},
                 ensure_ascii=False, indent=2))
