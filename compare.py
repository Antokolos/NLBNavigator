"""Запускает штатный компаратор только для пары успешных строгих раннеров."""
import json
import sys

from execute import ROOT, stock_compare

plan = json.loads((ROOT / "specs/plan.json").read_text())
target = ROOT / "comparisons"
target.mkdir(exist_ok=True)
names = sys.argv[1:] or [name for name, item in plan.items() if item["exit"] == 0]
codes = {}
for name in names:
    out = target / name
    if (out / "compare.exit").is_file():
        codes[name] = int((out / "compare.exit").read_text())
        continue
    from_run = {}
    for runtime in ("nlbnavigator", "instead"):
        candidates = [ROOT / run / name / runtime for run in ("retry-serial", "retry", "runs")]
        from_run[runtime] = next((p for p in candidates
                                  if (p / "command.exit").is_file() and
                                  (p / "command.exit").read_text().strip() == "0"), None)
    if not all(from_run.values()):
        codes[name] = None
        continue
    out.mkdir()
    for runtime, source in from_run.items():
        (out / runtime).symlink_to(source, target_is_directory=True)
    codes[name] = stock_compare(ROOT / "specs" / plan[name]["route"], out)
print(json.dumps(codes, ensure_ascii=False, indent=2), flush=True)
raise SystemExit(int(any(code != 0 for code in codes.values())))
