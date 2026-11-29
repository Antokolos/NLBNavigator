"""Локальная регрессия 22 штатных маршрутов под тремя отдельными Xvfb."""
import concurrent.futures
import json
import sys

from execute import ROOT, REPO, BOOK, GAME, THEME, PLAYER, INSTEAD, canonical, engine, stock_compare

for path in (ROOT, REPO, BOOK, GAME, THEME, PLAYER, INSTEAD):
    canonical(path)
assert not (GAME / "saves").exists()
entries = json.loads((REPO / "tests/differential/catalog.json").read_text())["routes"]
assert len(entries) == 22
sides = ("nlbnavigator", "instead")
sys.path.insert(0, str(REPO / "tests/differential"))
from run_route import load_route
weights = {item["id"]: len(load_route(REPO / item["path"])["steps"]) for item in entries}
lanes = [[], [], []]
totals = [0, 0, 0]
for item in sorted(entries, key=lambda entry: weights[entry["id"]], reverse=True):
    index = min(range(len(lanes)), key=totals.__getitem__)
    lanes[index].append(item)
    totals[index] += weights[item["id"]]
(ROOT / "logs/catalog-schedule.json").write_text(json.dumps(
    [{"steps": total, "routes": [item["id"] for item in lane]} for total, lane in zip(totals, lanes)],
    ensure_ascii=False, indent=2) + "\n")

def pair(item, display, previous=None):
    run_root = ROOT / ("catalog-runs" if previous is None else "catalog-retries")
    target = run_root / item["id"]
    target.mkdir(parents=True)
    route = REPO / item["path"]
    codes = {}
    for side in sides:
        # Если упал сам раннер, успешно завершившийся движок переиспользуется.
        if previous and previous["exit"][side] == 0 and any(previous["exit"][s] for s in sides):
            (target / side).symlink_to(ROOT / previous["path"] / side, target_is_directory=True)
            codes[side] = 0
        else:
            codes[side] = engine(route, target, side, display)
    codes["compare"] = stock_compare(route, target)
    result = {"path": str(target.relative_to(ROOT)), "exit": codes}
    (target / "codes.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result

def lane(num):
    return {item["id"]: pair(item, 620 + 20 * num) for item in lanes[num]}

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    original = dict(item for group in pool.map(lane, range(3)) for item in group.items())
results = {}
for item in entries:
    name = item["id"]
    first = original[name]
    tries = [first]
    if any(first["exit"].values()):
        tries.append(pair(item, 690, first))
    results[name] = {"attempts": tries, "ok": not any(tries[-1]["exit"].values())}
(ROOT / "logs/catalog-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
print(f"{sum(item['ok'] for item in results.values())}/{len(results)}", flush=True)
raise SystemExit(int(not all(item["ok"] for item in results.values())))
