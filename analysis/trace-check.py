"""Validate the positive kitchen click from the original engine journals."""
import hashlib
import json
import re
from pathlib import Path
import sys

repo, evidence, book, attempt = map(Path, sys.argv[1:])
sys.path.insert(0, str(repo / "tests/differential"))
from run_route import TRACE_VARIABLES, comparable_text, read_instead_trace, variable_text

runtime = evidence / attempt / "runtime"
source = "0f773e1b-130f-465d-a8e5-3cabc8bfc1d1"
kitchen = "338bd8d1-fc55-42c0-8e67-65f58628a5c0"
link = "fab7dbf7-e99d-44d0-80dc-a1ddc04088db"
label = "Украсть еду с кухни"
pages = {
    "page13-positive-choices": (source, "choices", False),
    "steal-food-from-kitchen": (kitchen, "page", False),
    "page10-after-kitchen": ("e40f707a-3934-43b4-b302-9ea6b4461531", "page", True),
    "forest-entry-wolfiness-one": ("05837065-8160-469f-8b29-e07d87549656", "page", True),
}
definition, = book.glob(f"pages/*/module/pages/{source}/links/{link}")
assert (definition / "target").read_text().strip() == kitchen
assert (definition / "text/ru").read_text().strip() == label

route_path = evidence / "wolfman-positive-kitchen-exit.json"
route = json.loads(route_path.read_bytes())
route_sha = hashlib.sha256(route_path.read_bytes()).hexdigest()

reports = {}
for engine in ("nlbnavigator", "instead"):
    r = json.loads((runtime / engine / "route-report.json").read_bytes())
    assert r["ok"] is True and r["errors"] == []
    assert [s["id"] for s in r["steps"]] == [s["id"] for s in route["steps"]]
    assert r["metadata"]["route_sha256"] == route_sha
    reports[engine] = {s["step_id"]: s for s in r["state_records"]}
comparison = json.loads((runtime / "comparison-report.json").read_bytes())
assert comparison["ok"] is True and comparison["errors"] == []
expected_comparisons = [s["id"] for s in route["steps"] if s["action"]["type"] == "advance_until"]
assert expected_comparisons == ["steal-food-final-portion", "page10-after-kitchen", "forest-entry-wolfiness-one"]
assert [s["step_id"] for s in comparison["advance_comparison"]] == expected_comparisons
assert all(not s["mismatch"] and len(s["instead"]) == len(s["nlbnavigator"]) == 1
           for s in comparison["advance_comparison"])

sdl_path = runtime / "nlbnavigator/state-log.jsonl"
instead_path = runtime / "instead/instead-state.tsv"
sdl_raw = {r["index"]: (n, r) for n, line in enumerate(sdl_path.read_bytes().splitlines(), 1)
           if (r := json.loads(line))}
instead_lines = {int(line.split(b"\t", 1)[0]): n
                 for n, line in enumerate(instead_path.read_bytes().splitlines(), 1)
                 if line.split(b"\t", 1)[0].isdigit()}
instead_raw = {r["seq"]: (instead_lines[r["seq"]], r) for r in read_instead_trace(instead_path)}
logs = {"nlbnavigator": (sdl_path, sdl_raw), "instead": (instead_path, instead_raw)}


def row(engine, number, page, screen, exited):
    path, data = logs[engine]
    line, record = data[number]
    sdl = engine == "nlbnavigator"
    assert (record.get("pageId") if sdl else record["page_id"]) == page, (page, record)
    assert (record["screen"] if sdl else record["screen_kind"]) == screen, (screen, record)
    assert record["ok"] if sdl else record["kind"] == "scene"
    actual = record["variables"] if sdl else {key: record[key] for key in TRACE_VARIABLES}
    want = dict(wolfiness=1, hp=2, barExit=exited, forestExit=False, wolvesTalk=False, guardDone=False)
    assert {key: variable_text(actual[key]) for key in TRACE_VARIABLES} == {
        key: variable_text(val) for key, val in want.items()
    }
    out = {"path": path.relative_to(evidence).as_posix(), "line": line, "page": page, "screen": screen,
           "index" if sdl else "seq": number, "command": record["command"], "variables": want}
    if screen == "choices":
        if sdl:
            labels = [{"slot": c["index"], "label": c["text"]} for c in record["model"]["choices"] if c["enabled"]]
        else:
            labels = [{"slot": int(i), "label": re.sub(r"<[^>]*>", "", rendered)}
                      for i, rendered in re.findall(r"<a:act\s+(\d+)>(.*?)</a>", record["rendered"], re.S)]
        assert [comparable_text(k["label"]) for k in labels] == [
            comparable_text("Съесть философа"), comparable_text(label)]
        out["labels"] = labels
    return out


checkpoints = {}
for step, values in pages.items():
    checkpoints[step] = {
        "nlbnavigator": row("nlbnavigator", reports["nlbnavigator"][step]["index"], *values),
        "instead": row("instead", reports["instead"][step]["seq"], *values),
    }

sdl_before_checkpoint = checkpoints["page13-positive-choices"]["nlbnavigator"]["index"]
sdl_after_checkpoint = checkpoints["steal-food-from-kitchen"]["nlbnavigator"]["index"]
sdl_click, = [n for n, (_, r) in sdl_raw.items()
              if sdl_before_checkpoint < n <= sdl_after_checkpoint and r["command"] == "clickchoice:text=" + label]
sdl_before = row("nlbnavigator", sdl_click - 1, source, "choices", False)
sdl_after = row("nlbnavigator", sdl_click, kitchen, "page", False)

instead_before_checkpoint = checkpoints["page13-positive-choices"]["instead"]["seq"]
instead_after_checkpoint = checkpoints["steal-food-from-kitchen"]["instead"]["seq"]
act_no = checkpoints["page13-positive-choices"]["instead"]["labels"][1]["slot"]
act = f"act {act_no:02d}"
instead_click, = [n for n, (_, r) in instead_raw.items()
                  if instead_before_checkpoint < n <= instead_after_checkpoint
                  and r["kind"] == "scene" and r["page_id"] == kitchen and r["command"] == act]
instead_prior = max(n for n, (_, r) in instead_raw.items() if n < instead_click and r["kind"] == "scene")
instead_before = row("instead", instead_prior, source, "choices", False)
instead_after = row("instead", instead_click, kitchen, "page", False)
assert instead_before["labels"][1]["slot"] == act_no

print(json.dumps({
    "edge_id": link, "edge_path": definition.relative_to(book).as_posix(),
    "label": label, "route_sha256": route_sha, "checkpoints": checkpoints,
    "choice": {"nlbnavigator": {"before": sdl_before, "after": sdl_after},
               "instead": {"before": instead_before, "after": instead_after}},
    "strict_semantic_comparisons": expected_comparisons,
}, ensure_ascii=False, indent=2))
