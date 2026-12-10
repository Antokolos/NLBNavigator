"""Acceptance assertions. All input references come from this run's raw files."""
import json
from pathlib import Path
import sys
from urllib.parse import unquote

root = Path(sys.argv[1])
CONTAINER = "f293bb53-86f5-4600-ac29-3b60e8da760e"
PAGE23 = "e10b657b-d06c-4b34-be66-a7322266755c"
PAGE16 = "3792ac23-4da9-4539-a393-95780a98771a"
TARGET_ROOM = "v_" + PAGE23.replace("-", "_")
CHOICE_ROOM = "v_" + PAGE16.replace("-", "_") + "_choices"
SOURCE_ROOM = "v_" + CONTAINER.replace("-", "_")
EDGE_ID = "enter:" + CONTAINER
STATE = {"wolfiness": 2, "hp": 3, "barExit": True, "forestExit": False, "wolvesTalk": False, "guardDone": False}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def jsonl(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def tsv(path):
    header, *rows = path.read_text(encoding="utf-8").splitlines()
    names = header.removeprefix("# ").split("\t")
    data = [dict(zip(names, map(unquote, line.split("\t")), strict=True)) for line in rows]
    for row in data:
        row["seq"] = int(row["seq"])
    check(all(a["seq"] < b["seq"] for a, b in zip(data, data[1:])), "INSTEAD seq order")
    return data


def report(path):
    value = json.loads(path.read_bytes())
    check(value["ok"] is True and not value["errors"], f"route failed: {path}")
    return {x["step_id"]: x for x in value["state_records"]}


def verify_entry(events, trace, engine, *, nested=False):
    check(len(events) == 2 and [x["event"] for x in events] == ["edge_followed", "snapshot_begin"],
          "expected exactly one committed entry before its snapshot marker")
    edge, marker = events
    key = "index" if engine == "sdl" else "seq"
    ref = edge["input_ref"]
    check(marker["input_ref"] == ref and edge["edge_id"] == EDGE_ID and edge["source_page"] == CONTAINER
          and edge["target_page"] == PAGE23 and edge["trigger"] == "auto", "edge or marker mismatch")
    matches = [i for i, r in enumerate(trace) if f"{engine}:{key}:{r[key]}" == ref]
    check(len(matches) == 1 and matches[0] > 0, "missing or duplicate primary snapshot")
    i = matches[0]
    after = trace[i]
    if engine == "sdl":
        before = trace[i - 1]
        command = "click:400,347" if nested else "clickchoice:1"
        check(after["ok"] is True and after["command"] == command and after["pageId"] == PAGE23,
              "SDL command, success or target mismatch")
        check(before["pageId"] == PAGE16 and before["screen"] == "choices"
              and [c["text"] for c in before["model"]["choices"] if c["index"] == 1 and c["enabled"]] == ["Направо"],
              "SDL visibly enabled choice mismatch")
    else:
        j = max(k for k, r in enumerate(trace[:i]) if r["kind"] == "scene")
        before = trace[j]
        check(before["page_id"] == PAGE16 and before["room_id"] == CHOICE_ROOM
              and "<a:act 02>Направо</a>" in before["rendered"], "INSTEAD source choice scene mismatch")
        check(after["kind"] == "scene" and after["command"] == "act 02"
              and after["page_id"] == PAGE23 and after["room_id"] == TARGET_ROOM
              and after["location_id"] == TARGET_ROOM, "INSTEAD command, actual room or logical page mismatch")
        fmt = trace[i - 1]
        check(fmt["kind"] == "fmt" and fmt["command"] == "act"
              and fmt["room_id"] == TARGET_ROOM and fmt["page_id"] == PAGE23, "INSTEAD format anchor mismatch")
    return i, before, after


results = {}
for engine, suffix in (("sdl", "state-log.jsonl"), ("instead", "instead-state.tsv")):
    folder = root / ("positive-" + engine)
    primary = (jsonl if engine == "sdl" else tsv)(folder / suffix)
    events = jsonl(folder / "events.jsonl")
    i, before, after = verify_entry(events, primary, engine)
    checkpoints = report(folder / "route-report.json")
    selected = checkpoints["forest-page-16-right-to-page23"]
    key, page_key = ("index", "pageId") if engine == "sdl" else ("seq", "page_id")
    if engine == "sdl":
        check(selected[key] >= after[key] and selected[page_key] == PAGE23, "SDL post-choice route report mismatch")
        check(before["variables"] == after["variables"] == STATE, "SDL positive state changed unexpectedly")
        action_count = sum(a["pageId"] == PAGE16 and a["screen"] == "choices" and b["command"].startswith("clickchoice:")
                           for a, b in zip(primary, primary[1:]))
    else:
        check(selected[key] == after[key] and selected["room_id"] == TARGET_ROOM, "INSTEAD route report mismatch")
        for record in (before, after):
            check(all(record[k] == str(v).lower() for k, v in STATE.items()), "INSTEAD positive state mismatch")
        scenes = [r for r in primary if r["kind"] == "scene"]
        action_count = sum(a["page_id"] == PAGE16 and a["room_id"] == CHOICE_ROOM and b["command"].startswith("act ")
                           for a, b in zip(scenes, scenes[1:]))
    check(action_count == 1, f"{engine} did not select exactly once from page16")
    redraws = [checkpoints[f"p2-redraw-{n}"] for n in (1, 2)]
    check(all(r[page_key] == PAGE23 for r in redraws), "capture left page23")
    if engine == "sdl":
        check(all(r["ok"] and r["command"].endswith(f"p2-redraw-{n}.png") and r[key] > after[key]
                  for n, r in enumerate(redraws, 1)), "SDL redraw did not complete")
        check(redraws[0][key] < redraws[1][key], "SDL redraws need separate indices")
    else:
        check(all(r["room_id"] == TARGET_ROOM and r[key] == after[key] for r in redraws),
              "unexpected INSTEAD capture scene")
    failures = {}
    variants = {
        "missing": primary[:i] + primary[i + 1:],
        "wrong_command": primary[:i] + [dict(after, command="look")] + primary[i + 1:],
        "duplicate": primary[:i] + [after, after] + primary[i + 1:],
        "wrong_target": primary[:i] + [dict(after, **{page_key: PAGE16})] + primary[i + 1:],
    }
    for label, variant in variants.items():
        try:
            verify_entry(events, variant, engine)
        except ValueError as exc:
            failures[label] = str(exc)
        else:
            raise ValueError(f"{engine} accepted {label}")
    results[engine] = {"before": before[key], "input": after[key], "ref": events[0]["input_ref"],
                       "command": after["command"], "entry_events": 1, "primary_match_count": 1,
                       "redraw_capture_records": [r[key] for r in redraws], "negative_controls_rejected": failures}

folder = root / "sdl-nested"
rows = jsonl(folder / "state-log.jsonl")
nested, _, child = verify_entry(jsonl(folder / "events.jsonl"), rows, "sdl", nested=True)
parent = rows[nested + 1]
check(parent["index"] == child["index"] + 1 and parent["ok"] and parent["pageId"] == PAGE23
      and parent["command"] == "advance-until:page_change,1,400,347", "wrong enclosing advance-until")
results["nested"] = {"child": child["index"], "parent": parent["index"], "event_ref": "sdl:index:" + str(child["index"])}

folder = root / "sdl-cancel"
rows = jsonl(folder / "state-log.jsonl")
previous, last = rows[-2:]
check(last["ok"] and last["command"] == "clickchoice:1" and last["pageId"] == CONTAINER
      and last["variables"]["p2Attempt"] is True and previous["pageId"] == PAGE16
      and previous["variables"]["p2Attempt"] is False and not jsonl(folder / "events.jsonl"),
      "SDL target entry attempt or rollback missing")
results["sdl_cancel"] = {"before": previous["index"], "input": last["index"], "attempted": True,
                         "restored_page": last["pageId"], "entry_events": 0}

folder = root / "instead-cancel"
data = tsv(folder / "instead-state.tsv")
choices = [(i, r) for i, r in enumerate(data) if r["kind"] == "scene" and r["command"] == "act 02"]
i, last = choices[-1]
before = next(r for r in reversed(data[:i]) if r["kind"] == "scene")
session = (folder / "session.log").read_text()
attempt = "P2_CANCEL entry_callback actual=page23 return=false"
undo = "P2_CANCEL rollback actual=WolvesDlg"
check(before["room_id"] == CHOICE_ROOM and "<a:act 02>Направо</a>" in before["rendered"]
      and last["room_id"] == SOURCE_ROOM
      and session.count(attempt) == session.count(undo) == 1 and session.index(attempt) < session.index(undo)
      and not jsonl(folder / "events.jsonl"), "INSTEAD target callback or actual room rollback missing")
results["instead_cancel"] = {"before": before["seq"], "input": last["seq"], "attempted": True,
                             "restored_room": last["room_id"], "logical_page": last["page_id"],
                             "logical_location": last["location_id"], "entry_events": 0}

for engine, folder_name, filename, parser in (
    ("sdl", "disabled-sdl", "state-log.jsonl", jsonl),
    ("instead", "disabled-instead-retry", "instead-state.tsv", tsv),
):
    if "--controls-only" in sys.argv:
        continue
    folder = root / folder_name
    raw = parser(folder / filename)
    checkpoints = report(folder / "route-report.json")
    check(len(checkpoints) > 28 and "forest-page-16-right-to-page23" in checkpoints
          and not (folder / "events.jsonl").exists(), "diagnostics-off full route incomplete")
    results[folder_name] = {"primary_rows": len(raw), "route_steps": len(checkpoints), "event_file": False}

folder = root / "actual-instead-redraw"
if (folder / "route-report.json").is_file():
    events = jsonl(folder / "events.jsonl")
    primary = tsv(folder / "instead-state.tsv")
    _, _, origin = verify_entry(events, primary, "instead")
    looks = [r for r in primary if r["seq"] > origin["seq"] and r["kind"] == "scene" and r["command"] == "look"]
    check(len(looks) == 2 and all(r["page_id"] == PAGE23 and r["location_id"] == r["room_id"] == TARGET_ROOM
                                 for r in looks), "two explicit INSTEAD redraws on the actual room required")
    check(all("ACCEPT_REDRAW " + str(n) + " seq=" + str(r["seq"]) + " actual=page23"
              in (folder / "session.log").read_text() for n, r in enumerate(looks, 1)), "redraw markers missing")
    results["instead_active_redraw"] = {"input": origin["seq"], "redraws": [r["seq"] for r in looks],
                                      "additional_entry_events": 0}
else:
    raise ValueError("Missing explicit INSTEAD redraw evidence")

for name in ("sdl-diagnostic-write-failure", "sdl-nested-diagnostic-failure"):
    folder = root / name
    events = jsonl(folder / "events.jsonl")
    raw = jsonl(folder / "state-log.jsonl")
    check(len(events) == 1 and events[0]["event"] == "edge_followed"
          and events[0]["edge_id"] == EDGE_ID and events[0]["target_page"] == PAGE23,
          "post-open fault must retain the flushed entry as a partial record")
    fault_index = int(events[0]["input_ref"].rsplit(":", 1)[-1])
    check(raw[-1]["index"] == fault_index - 1 and raw[-1]["pageId"] == PAGE16
          and not any(r["index"] >= fault_index for r in raw),
          "fault must stop before the child snapshot and the enclosing snapshot")
    try:
        verify_entry(events, raw, "sdl", nested=name == "sdl-nested-diagnostic-failure")
    except ValueError as error:
        results[name] = {"partial_event_input": fault_index, "last_primary_index": raw[-1]["index"],
                         "rejected": str(error)}
    else:
        raise ValueError("accepted an actual incomplete stream from the injected write fault")
print(json.dumps(results, ensure_ascii=False, indent=2, sort_keys=True))
