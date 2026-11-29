"""Сверяет коды и опубликованные отчёты полного локального каталога."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
summary = root / "logs/catalog-results.json"
result = json.loads(summary.read_text())
metadata = json.loads((root / "metadata.json").read_text())
expected_head = metadata["navigator_commit"]
pins = metadata["pins"]
assert len(result) == 22
steps = 0
text_checks = 0
advance_checks = 0
verified = []
for name, case in result.items():
    if not case["ok"]:
        continue
    run = root / case["attempts"][-1]["path"]
    assert not any(case["attempts"][-1]["exit"].values())
    left = json.loads((run / "instead/route-report.json").read_text())
    right = json.loads((run / "nlbnavigator/route-report.json").read_text())
    compared = json.loads((run / "comparison-report.json").read_text())
    assert all(report["ok"] for report in (left, right, compared))
    assert left["metadata"]["route_id"] == right["metadata"]["route_id"] == compared["route"] == name
    assert left["metadata"]["route_sha256"] == right["metadata"]["route_sha256"]
    assert right["metadata"]["navigator_commit"] == expected_head
    assert right["metadata"]["book_commit"] == pins["wolfman"]
    assert left["metadata"]["instead_export_commit"] == right["metadata"]["theme_commit"] == pins["instead_export"]
    assert left["metadata"]["base_theme_commit"] == right["metadata"]["base_theme_commit"] == pins["instead_base_theme"]
    assert len(compared["steps"]) == len(left["steps"]) == len(right["steps"])
    steps += len(compared["steps"])
    text_checks += len(compared["text_comparison"])
    advance_checks += len(compared["advance_comparison"])
    verified.append(name)
output = {"head": expected_head, "routes": len(result), "verified": verified,
          "checkpoints": steps, "text_checks": text_checks, "advance_until_checks": advance_checks}
(root / "logs/catalog-verified.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(output, ensure_ascii=False, indent=2))
raise SystemExit(int(len(verified) != len(result)))
