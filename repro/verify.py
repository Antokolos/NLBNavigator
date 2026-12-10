"""Validate the two primary streams and isolated controls for this P2-02 case."""
import argparse
import csv
import json
from pathlib import Path

SOURCE = "f293bb53-86f5-4600-ac29-3b60e8da760e"
TARGET = "e10b657b-d06c-4b34-be66-a7322266755c"
PAGE16 = "3792ac23-4da9-4539-a393-95780a98771a"
WOLVES_ROOM = "v_" + SOURCE.replace("-", "_")
TARGET_ROOM = "v_" + TARGET.replace("-", "_")
CHOICES16_ROOM = "v_" + PAGE16.replace("-", "_") + "_choices"


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def tsv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        header = stream.readline().removeprefix("# ").rstrip("\r\n").split("\t")
        return list(csv.DictReader(stream, fieldnames=header, delimiter="\t"))


def require(condition, description):
    if not condition:
        raise ValueError(description)


def verify_entry(events, trace, engine, nested=False):
    require(len(events) == 2 and events[0].get("event") == "edge_followed"
            and events[1].get("event") == "snapshot_begin", "expected one event followed by one marker")
    ref = events[0].get("input_ref")
    require(events[1].get("input_ref") == ref, "marker reference differs")
    require(events[0] == {"event": "edge_followed", "input_ref": ref, "edge_id": "enter:" + SOURCE,
                          "source_page": SOURCE, "target_page": TARGET, "trigger": "auto"}, "wrong edge")
    key = "index" if engine == "sdl" else "seq"
    matches = [(i, row) for i, row in enumerate(trace) if f"{engine}:{key}:{row[key]}" == ref]
    require(len(matches) == 1, "missing or duplicate primary snapshot")
    i, row = matches[0]
    require(i > 0, "choice needs a preceding state")
    previous = trace[i - 1]
    if engine == "sdl":
        require(row["pageId"] == TARGET and row["ok"], "SDL did not reach page23")
        require(previous["pageId"] == PAGE16 and previous["screen"] == "choices"
                and previous["model"]["choices"][1]["text"] == "Направо", "SDL source choice mismatch")
        if nested:
            require(row["command"] == "click:400,347"
                    and trace[i + 1]["command"] == "advance-until:page_change,1,400,347"
                    and trace[i + 1]["index"] == row["index"] + 1, "SDL child/parent attribution mismatch")
        else:
            require(row["command"] == "clickchoice:1", "SDL input mismatch")
    else:
        require(row["kind"] == "scene" and row["command"] == "act 02"
                and row["location_id"] == TARGET_ROOM and row["room_id"] == TARGET_ROOM, "wrong INSTEAD scene")
        require(previous["kind"] == "fmt" and previous["command"] == "act"
                and previous["room_id"] == TARGET_ROOM, "INSTEAD fmt anchor mismatch")
        sources = [r for r in trace[:i] if r["kind"] == "scene"]
        require(sources and sources[-1]["room_id"] == CHOICES16_ROOM
                and "<a:act 02>Направо</a>" in sources[-1]["rendered"], "INSTEAD source choice mismatch")
    return ref


def verify_controls(root):
    sdl = root / "positive-sdl"
    instead = root / "positive-instead"
    for engine, directory, trace, report in (
        ("sdl", sdl, jsonl(sdl / "state-log.jsonl"), sdl / "route-report.json"),
        ("instead", instead, tsv(instead / "instead-state.tsv"), instead / "route-report.json"),
    ):
        events = jsonl(directory / "events.jsonl")
        print(engine, verify_entry(events, trace, engine))
        # Prove that the cross-file check rejects a missing or mismatched snapshot.
        key = "index" if engine == "sdl" else "seq"
        number = events[0]["input_ref"].split(":")[-1]
        match = next(i for i, row in enumerate(trace) if str(row[key]) == number)
        for corrupt in (trace[:match] + trace[match+1:],
                        trace[:match] + [dict(trace[match], command="look")] + trace[match+1:]):
            try:
                verify_entry(events, corrupt, engine)
            except ValueError as error:
                print(engine, "rejected:", error)
            else:
                raise ValueError("corrupt snapshot accepted")
        result = json.loads(report.read_text(encoding="utf-8"))
        steps = result["steps"]
        last_ids = [step["id"] for step in steps[-2:]]
        require(last_ids == ["p2-redraw-1", "p2-redraw-2"], "redraw results missing")
        print(engine, "redraw evidence:", last_ids)

    nested = root / "sdl-nested"
    print("nested", verify_entry(jsonl(nested / "events.jsonl"),
                                 jsonl(nested / "state-log.jsonl"), "sdl", nested=True))
    cancelled = root / "sdl-cancel"
    rows = jsonl(cancelled / "state-log.jsonl")
    require(rows[-1]["command"] == "clickchoice:1" and rows[-1]["pageId"] == SOURCE
            and rows[-1]["variables"]["p2Attempt"] is True
            and rows[-2]["variables"]["p2Attempt"] is False
            and rows[-2]["pageId"] == PAGE16 and not jsonl(cancelled / "events.jsonl"),
            "SDL rollback or attempt missing")
    print("SDL cancellation: p2Attempt true, actual page WolvesDlg, zero events")
    cancelled = root / "instead-cancel"
    log = (cancelled / "session.log").read_text(encoding="utf-8")
    scenes = [row for row in tsv(cancelled / "instead-state.tsv")
              if row["kind"] == "scene" and row["command"] == "act 02"]
    require("P2_CANCEL entry_callback actual=page23 return=false" in log
            and "P2_CANCEL rollback actual=WolvesDlg" in log and scenes
            and scenes[-1]["room_id"] == WOLVES_ROOM and not jsonl(cancelled / "events.jsonl"),
            "INSTEAD rollback or attempt missing")
    print("INSTEAD cancellation: target callback returned false, actual room WolvesDlg, zero events")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--historical", choices=["sdl", "instead"])
    args = parser.parse_args()
    if args.historical:
        print("historical rows:", len((jsonl if args.historical == "sdl" else tsv)(args.root)),
              "automatic entry not observed")
    else:
        verify_controls(args.root)
