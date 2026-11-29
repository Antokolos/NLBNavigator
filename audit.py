"""Семантическая приёмка по снимкам раннера и первичным строкам JSONL и TSV."""
import json
import re
import sys
from pathlib import Path, PurePosixPath

from execute import ROOT, REPO, NLBSLOT, ISLOT

sys.path.insert(0, str(REPO / "tests/differential"))
from run_route import (CHOICE_LINK, TRACE_VARIABLES, normalize_story_text, paragraphs_text,
                       read_instead_trace, trace_sequence_valid, variable_text)

SDL, INSTEAD = "nlbnavigator", "instead"
ENGINES = (SDL, INSTEAD)
TITLE = "f7cb8bed-47a9-4ce2-b713-c9b53571c93f"
A = "8c1fa8c6-8027-43c8-8d8b-0bf454d5e717"
B = "d937c5c1-766c-4581-a03e-736560b0cc8f"
CORPSE = "a2b6a777-a95c-4518-8623-ec797a483c46"
PAGE5 = "c28ae684-785a-4442-8756-8f5a7e9fb0c1"
OPTIONS = ["Съесть врача", "Съесть труп"]
plan = json.loads((ROOT / "specs/plan.json").read_text())
checks = []
attempts = {}
paths = {}
command_evidence = {}
for name, spec in plan.items():
    for side in ENGINES:
        roots = [ROOT / attempt / name / side for attempt in ("runs", "retry", "retry-serial")]
        existing = [base for base in roots if (base / "command.exit").is_file()]
        attempts[(name, side)] = [
            {"path": str(base.relative_to(ROOT)), "exit": int((base / "command.exit").read_text())}
            for base in existing
        ]
        paths[(name, side)] = next((base for base in reversed(existing)
                                    if int((base / "command.exit").read_text()) == spec["exit"]),
                                   existing[-1] if existing else roots[0])

def note(label, outcome, detail=None):
    checks.append({"check": label, "ok": bool(outcome), "detail": detail})

def read(path):
    return json.loads(path.read_text()) if path.is_file() else {}

def report(case, side):
    return read(paths[case, side] / "route-report.json")

def raw(case, side):
    path = paths[case, side]
    if side == SDL:
        log = path / "state-log.jsonl"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.is_file() else []
    log = path / "instead-state.tsv"
    return read_instead_trace(log) if log.is_file() else []

def text(value):
    return normalize_story_text(value).rstrip("\r\n")

def projection(row, side):
    if side == SDL:
        model, portion = row["model"], row["portion"]
        screen = "end" if row["screen"] == "finished" else row["screen"]
        page, resource = row["pageId"], model["pageImage"]["file"]
        index, count, more = (portion[field] for field in ("index", "count", "more"))
        variables = {key: variable_text(row["variables"][key]) for key in TRACE_VARIABLES}
        visible = [text(choice["text"]) for choice in model["choices"] if choice["enabled"]] \
                  if screen == "choices" else text(paragraphs_text(portion["visible"]))
    else:
        screen = "end" if row["end_screen"] else row["screen_kind"]
        page, resource = row["page_id"], row["background"].removeprefix("images/")
        index, count, more = (row[field] for field in ("portion_index", "portion_count", "more"))
        variables = {key: row[key] for key in TRACE_VARIABLES}
        visible = [text(choice) for _number, choice in CHOICE_LINK.findall(row["rendered"])] \
                  if screen == "choices" else text(row["rendered"])
    path = PurePosixPath(resource)
    if path.suffix.lower() in (".png", ".jpg", ".jpeg"):
        resource = str(path.with_suffix(""))
    return dict(page=page, screen=screen, index=index, count=count, more=more,
                variables=variables, background=resource, visible=visible)

def scenes(case, side):
    return {row["step_id"]: projection(row, side) for row in report(case, side).get("state_records", [])}

def compare(label, left, right, *, terminal=False):
    if left is None or right is None:
        note(label, False, {"left": left, "right": right})
        return
    eligible = [key for key in left if key != "visible" or not terminal]
    diff = {key: [left[key], right[key]] for key in eligible if left[key] != right[key]}
    note(label, not diff, diff or left)

def paired(case, correspondences, reference="baseline"):
    for step, ref_step in correspondences:
        by = {side: scenes(case, side).get(step) for side in ENGINES}
        compare(f"{case}/{step}/paired", by[SDL], by[INSTEAD])
        if ref_step:
            for side in ENGINES:
                ref = scenes(reference, side).get(ref_step)
                compare(f"{case}/{step}/{side}/baseline", by[side], ref)

def exact(case, side):
    rows = raw(case, side)
    expected = plan[case]["expected"]
    if side == SDL:
        menu = {"key:f5": "save", "key:f9": "load"}
        events = [{"verb": menu[older["command"]], "i": index, "row": newer}
                  for index, (older, newer) in enumerate(zip(rows, rows[1:]), start=1)
                  if older["command"] in menu and newer["command"] == "menu:1"
                  and older["ok"] and newer["ok"]]
        log = paths[case, side] / "playthrough.log"
        trace_ok = bool(rows) and log.is_file()
        if trace_ok:
            s = log.read_text()
            trace_ok = all(s.count(marker) == expected.count(verb) for verb, marker in (
                ("save", "Сохранить в слот 1"), ("load", "Загрузить слот 1")))
    else:
        events = [{"verb": row["command"].split()[0], "i": index, "row": row}
                  for index, row in enumerate(rows) if row["kind"] != "fmt"
                  and re.match(r"^(save|load) .*[/\\]save9$", row["command"])]
        trace_ok = bool(rows) and trace_sequence_valid(rows) and report(case, side).get("process", {}).get("exit_code") == 0
    note(f"{case}/{side}/slot-commands", trace_ok and [evt["verb"] for evt in events] == expected,
         {"expected": expected, "observed": [evt["verb"] for evt in events]})
    command_evidence[(case, side)] = events
    return events

for case in plan:
    for side in ENGINES:
        path = paths[case, side]
        used = next((x for x in attempts[case, side] if x["path"] == str(path.relative_to(ROOT))), {})
        expected_code = plan[case]["exit"]
        note(f"{case}/{side}/strict-runner", used.get("exit") == expected_code and
             (expected_code != 0 or report(case, side).get("ok") is True),
             {"expected": expected_code, "attempts": attempts[case, side]})
        exact(case, side)
        if plan[case]["seed"] and plan[case]["expected"] == ["load"]:
            proof = read(path / "slot-transfer.json")
            note(f"{case}/{side}/native-transfer", proof.get("identical") is True, proof)

targets = ("hospital-page3", "hospital-page3-last", "hospital-choices", "eat-doctor",
           "doctor-page4-portion-1", "doctor-page4-portion-2", "doctor-page4-portion-3", "page5-after-doctor")
paired("baseline", [(step, None) for step in targets])
for case, point, expected_page, index, count, more, wolf, hp in (
    ("baseline", targets[0], A, 0, 2, True, "0", "2"),
    ("baseline", targets[1], A, 1, 2, False, "0", "2"),
    ("baseline", targets[3], B, 0, 4, True, "1", "3"),
    ("baseline", targets[5], B, 2, 4, True, "1", "3"),
    ("baseline", targets[6], B, 3, 4, False, "1", "3"),
    ("baseline", targets[7], PAGE5, 0, 6, True, "1", "3"),
    ("corpse-baseline", "eat-corpse", CORPSE, 0, 2, True, "0", "2"),
):
    for side in ENGINES:
        row = scenes(case, side).get(point, {})
        expected = (expected_page, "page", index, count, more,
                    dict(zip(TRACE_VARIABLES, (wolf, hp, "false", "false", "false", "false"))))
        actual = tuple(row.get(key) for key in ("page", "screen", "index", "count", "more", "variables"))
        note(f"{case}/{point}/{side}/expected", actual == expected and row.get("visible") and row.get("background"), row)

for side, slot, directory in ((SDL, Path("nlbnavigator-home") / NLBSLOT, "nlbnavigator-home/.nlbnavigator/wolfman.saves"),
                              (INSTEAD, ISLOT, "instead-appdata/saves")):
    path = paths["baseline", side]
    files = sorted(str(p.relative_to(path)) for p in (path / directory).rglob("*")
                   if p.is_file() and p.name not in ("config.ini", "prefs"))
    seen = [row["command"] for row in raw("baseline", side)
            if row["command"].split(" ", 1)[0] in ("save", "load", "key:f5", "key:f9")]
    note(f"baseline/{side}/without-slot-or-autosave", bool(raw("baseline", side)) and not files and not seen
         and not (path / slot).exists(), {"events": seen, "files": files})

tail = list(targets[1:4])
pairs = [("save-a", targets[0])] + [("baseline-" + step, step) for step in tail]
for i in range(1, 4):
    pairs += [(f"load-a-{i}", targets[0]), *[(f"cycle-{i}-{step}", step) for step in tail]]
paired("cycles", pairs)
paired("a0-write", [("save-a", targets[0])])
paired("a0-restart", [("load-a", targets[0]), *[("replay-" + step, step) for step in tail]])
for name, point, route_tail in (("a1", targets[1], targets[2:4]), ("b2", targets[5], targets[6:8]),
                                ("b3", targets[6], targets[7:8])):
    common = [("load-a", point), *[("replay-" + key, key) for key in route_tail]]
    paired(name + "-roundtrip", [("save-a", point),
                                *[("before-load-" + key, key) for key in route_tail], *common])
    paired(name + "-restart", common)
for name, original in (("a0-restart", "a0-write"), ("a1-restart", "a1-roundtrip"),
                       ("b2-restart", "b2-roundtrip"), ("b3-restart", "b3-roundtrip"),
                       ("choices-restart-doctor", "choices-live"), ("choices-restart-corpse", "choices-live")):
    pids = [report(case, INSTEAD).get("process", {}).get("pid") for case in (original, name)]
    note(f"{name}/instead/new-process", all(pids) and len(set(pids)) == 2, pids)

for side, slot in ((SDL, Path("nlbnavigator-home") / NLBSLOT), (INSTEAD, ISLOT)):
    rows = raw("missing-slot", side)
    target = paths["missing-slot", side]
    if side == SDL:
        failure = [row["command"] for row in rows if not row["ok"]] == ["menu:1"]
        story = bool(rows) and all(row["pageId"] == TITLE and row["variables"]["hp"] == 0
                                   and row["portion"] == rows[0]["portion"] for row in rows)
    else:
        failure = any("нет свежей записи команды load" in m for m in report("missing-slot", side).get("errors", []))
        scene_rows = [row for row in rows if row["kind"] == "scene"]
        story = bool(scene_rows) and all(row["page_id"] == TITLE and row["hp"] == "0"
                                         and row["portion_index"] == 0 for row in scene_rows)
    note(f"missing-slot/{side}/same-title", failure and story and not (target / slot).exists(),
         {"expected_denial": failure, "title_unchanged": story, "rows": len(rows)})
paired("resave", [("load-a", targets[0]), ("resave-a", targets[0])])

paired("choices-live", [(step, targets[2]) for step in ("save-choices", "load-choices", "resave-choices")] +
       [("leave-for-doctor", targets[3])])
for ending in ("doctor", "corpse"):
    case = "choices-restart-" + ending
    paired(case, [("load-choices", targets[2])])
    paired(case, [("choose-" + ending, targets[3] if ending == "doctor" else "eat-corpse")],
           reference="baseline" if ending == "doctor" else "corpse-baseline")
    for side in ENGINES:
        rows = raw(case, side)
        events = command_evidence[case, side]
        if side == SDL:
            acts = [r["command"] for r in rows[events[0]["i"] + 1:] if
                    r["command"].startswith(("click", "advance-until"))] if events else []
            observed = acts == ["clickchoice:" + ("0" if ending == "doctor" else "1")]
        else:
            acts = [r["command"] for r in rows[events[0]["i"] + 1:] if r["kind"] == "scene"
                    and r["command"].startswith(("act ", "go ", "user_kbd", "user_click"))] if events else []
            observed = bool(acts and re.match(r"^act 0*" + ("1" if ending == "doctor" else "2") + r"(?:$|\s)", acts[0]))
        note(f"{case}/{side}/first-plot-action", observed, acts)

for side in ENGINES:
    key = "choices-live", side
    rows = raw(*key)
    reference = scenes("baseline", side).get(targets[2])
    for event in command_evidence[key]:
        observed = projection(event["row"], side)
        if side == INSTEAD and event["verb"] == "save" and not event["row"]["rendered"]:
            before = next((r for r in reversed(rows[:event["i"]]) if r["kind"] == "scene" and r["rendered"]), None)
            context = projection(before, side) if before is not None else {}
            if context and all(context[k] == observed[k] for k in observed if k != "visible"):
                observed["visible"] = context["visible"]
        if side == INSTEAD and event["verb"] == "load" and not event["row"]["rendered"]:
            fresh = next((r for r in rows[event["i"] + 1:] if r["kind"] == "scene" and r["rendered"]), None)
            if fresh:
                observed = projection(fresh, side)
        compare(f"choices-live/{side}/{event['i']}/immediate-{event['verb']}", observed, reference)
        note(f"choices-live/{side}/{event['i']}/ordered-options", observed.get("visible") == OPTIONS, observed)
native = paths["choices-live", SDL] / "nlbnavigator-home" / NLBSLOT
native_ui = [line for line in native.read_text().splitlines() if line.startswith("ui\tvn.")] if native.is_file() else []
note("choices-live/SDL/native-ui", set(native_ui) >= {"ui\tvn.screen\tchoices", "ui\tvn.portion\t1"}, native_ui)

ending_case = "ending"
reading = "page31-to-ending34"
paired(ending_case, [(reading, None), ("save-ending", None), ("load-ending", None)])
for side in ENGINES:
    states = scenes(ending_case, side)
    for checkpoint in ("save-ending", "load-ending"):
        compare(f"ending/{side}/{checkpoint}/reading", states.get(checkpoint), states.get(reading))
    compare(f"ending/{side}/repeat-finish", states.get("first-finish"), states.get("second-finish"))
    checkpoints = {r["step_id"]: r for r in report(ending_case, side).get("state_records", [])}
    for checkpoint, is_end in ((reading, False), ("save-ending", False), ("load-ending", False),
                               ("first-finish", True), ("second-finish", True)):
        row = checkpoints.get(checkpoint, {})
        if side == SDL:
            ok = row.get("finished") is True and row.get("screen") == ("finished" if is_end else "page")
        else:
            ok = row.get("end_screen") is is_end and row.get("screen_kind") == ("choices" if is_end else "page")
        note(f"ending/{side}/{checkpoint}/screen-and-finished", ok, states.get(checkpoint))
for checkpoint in ("first-finish", "second-finish"):
    compare(f"ending/{checkpoint}/paired", scenes(ending_case, SDL).get(checkpoint),
            scenes(ending_case, INSTEAD).get(checkpoint), terminal=True)

output = Path(sys.argv[1])
assert output.parent == ROOT / "logs" and not output.exists()
data = {"checks": checks, "commands": [
    {"case": case, "engine": side, "events": events} for (case, side), events in command_evidence.items()
]}
output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
for check in checks:
    if not check["ok"]:
        print("FAIL", check["check"], json.dumps(check["detail"], ensure_ascii=False))
print(f"checks={len(checks)} passed={sum(x['ok'] for x in checks)}")
raise SystemExit(int(not all(check["ok"] for check in checks)))
