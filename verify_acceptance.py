"""Подтверждает происхождение отчётов и коды для публикации."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
results = root / "verification"
matrix = json.loads((root / "acceptance/save-load-summary.json").read_text())
head = matrix["navigator_commit"]
pins = matrix["pins"]
assert matrix["ok"] and matrix["status"] == "complete"
assert len(matrix["phases"]) == 17
codes = []
comparisons = 0
for name, case in matrix["phases"].items():
    expected = 1 if name == "missing-slot" else 0
    assert case["status"] == ("expected_rejection" if expected else "passed")
    for side, result in case["engines"].items():
        pro = result["process"]
        assert pro["exit"] == expected and pro["clean"]
        assert not any(pro[key] for key in ("timed_out", "cancelled", "leftover"))
        codes.append(pro["exit"])
        transfer = result.get("transfer")
        if transfer and transfer.get("identical"):
            for file in ("source_before", "source_after", "destination_after"):
                evidence = transfer[file]
                value = Path(evidence["path"]).read_bytes()
                assert len(value) == evidence["bytes"]
                assert hashlib.sha256(value).hexdigest() == evidence["sha256"]
            assert transfer["source_before"]["sha256"] == transfer["destination_after"]["sha256"]
    if expected:
        assert case["comparator"] is None
    else:
        assert case["comparator"]["exit"] == 0
        comparisons += 1
assert len(codes) == 34 and codes.count(1) == 2 and comparisons == 16
summary = json.loads((results / "catalog-verified.json").read_text())
count = 0
for name, route in summary.items():
    assert route["ok"], name
    last = root / route["attempts"][-1]["path"]
    left = json.loads((last / "instead/route-report.json").read_text())
    right = json.loads((last / "nlbnavigator/route-report.json").read_text())
    comparison = json.loads((last / "comparison-report.json").read_text())
    assert left["ok"] and right["ok"] and comparison["ok"]
    assert left["metadata"]["route_id"] == right["metadata"]["route_id"] == comparison["route"] == name
    assert right["metadata"]["navigator_commit"] == head
    assert right["metadata"]["book_commit"] == pins["book"]
    assert left["metadata"]["instead_export_commit"] == right["metadata"]["theme_commit"] == pins["game"]
    assert left["metadata"]["base_theme_commit"] == right["metadata"]["base_theme_commit"] == pins["base_theme"]
    assert len(left["steps"]) == len(right["steps"]) == len(comparison["steps"])
    count += len(comparison["steps"])
assert len(summary) == 22 and count == 762
print(f"{head}: 34 запуска матрицы, 16 сравнений, 22 сюжетные пары, {count} контрольные точки")
