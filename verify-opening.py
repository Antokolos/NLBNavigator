"""Независимая сверка семи наблюдений с первичными TSV/JSONL и закреплённым маршрутом."""
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

def read(path):
    return json.loads(path.read_bytes())

root, route_file = map(Path, sys.argv[1:])
route = read(route_file)
instead = read(root / "instead/route-report.json")
sdl = read(root / "nlbnavigator/route-report.json")
comparison = read(root / "comparison-report.json")
records = [json.loads(line) for line in (root / "nlbnavigator/state-log.jsonl").read_bytes().splitlines()]
with (root / "instead/instead-state.tsv").open(encoding="utf-8", newline="") as stream:
    columns = stream.readline().removeprefix("# ").rstrip("\n").split("\t")
    traces = [{k:unquote(v) for k,v in row.items()} for row in csv.DictReader(stream, fieldnames=columns, delimiter="\t")]
steps = route["steps"]
ids = [s["id"] for s in steps]
assert len(steps) == 7
for report in (instead, sdl, comparison):
    assert report["ok"] is True and report["errors"] == []
    assert [s["id"] for s in report["steps"]] == ids
assert [s["step_id"] for s in comparison["text_comparison"]] == [s["id"] for s in steps if "text_contains" in s["expect"]]
for check in comparison["text_comparison"]:
    for engine in ("instead","nlbnavigator"):
        item = check[engine+"_check"]
        assert item["passed"] and item["expected_fragment"] in item["normalized_text"]
print("step\tpage\tscreen\tportion_index/count\thp\twolfiness\tchoices")
for step, left, right in zip(steps, instead["state_records"], sdl["state_records"], strict=True):
    assert left["step_id"] == right["step_id"] == step["id"]
    a, = [r for r in traces if r["seq"] == str(left["seq"]) and r["kind"] == "scene" and r["command"] == left["command"]]
    b, = [r for r in records if r["index"] == right["index"] and r["command"].endswith("/"+step["screenshot"])]
    expected = step["expect"]
    assert a["page_id"] == b["pageId"] == expected["page_id"]
    assert a["screen_kind"] == b["screen"] == expected.get("screen","page")
    assert a["background"].endswith(expected["instead_background_suffix"])
    for name in ("index","count"):
        value = b["portion"][name]
        assert int(a["portion_"+name]) == value == expected.get("portion_"+name,value)
    for k in ("hp","wolfiness","barExit","forestExit","wolvesTalk","guardDone"):
        value = b["variables"][k]
        assert json.loads(a[k]) == value == expected.get("variables",{}).get(k,value)
    choices = []
    if a["screen_kind"] == "choices":
        choices = re.findall(r"<a:act [0-9]+>(.*?)</a>", a["rendered"])
        assert choices == [choice["text"] for choice in b["model"]["choices"] if choice["enabled"]] == expected["choices_contains"]
    print(step["id"], b["pageId"], b["screen"], f'{b["portion"]["index"]}/{b["portion"]["count"]}', b["variables"]["hp"], b["variables"]["wolfiness"], " | ".join(choices), sep="\t")
