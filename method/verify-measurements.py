from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
from statistics import median

from PIL import Image

root = Path(__file__).resolve().parents[1]


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


cases = json.loads((root / "logs/final-summary.json").read_text())
assert len(cases) == 12
assert all(case["process"]["clean"] and not case["process"]["leftover"] for case in cases)
for stage, verdicts in {
    "quiet": [0, 0, 0], "pressure": [1, 1, 1],
    "injected": [1, 1], "xvfb-stall": [1, 1], "input-ingress": [0, 1],
}.items():
    observed = [case for case in cases if case["lane"] == stage]
    assert sorted(case["process"]["exit"] for case in observed) == verdicts
    if stage == "pressure":
        assert all(case["helper_nonzero_or_timeout"]["import"][0]["rc"] == 124
                   and not case["helper_nonzero_or_timeout"]["import"][0]["combined"]
                   and case["png_present"] == 0 for case in observed)
    if stage == "quiet":
        assert all(case["verdict"] and case["png_present"] == case["steps"] for case in observed)

ingress = []
for mode in ("no-delay", "delayed-player"):
    run = root / "runs/input-ingress" / mode
    direct = read_lines(run / "intervention.jsonl")
    frame_events = read_lines(run / "observed.jsonl")
    previous = next(obj for obj in frame_events
                    if obj.get("name") == "11-wolfiness-positive-outcome.png")
    after = next(obj["t_ns"] for obj in frame_events
                 if obj["kind"] == "frame_end" and obj["token"] == previous["token"])
    next_frame = next(obj["t_ns"] for obj in frame_events
                      if obj.get("name") == "12-zoo-escape-final-portion.png")
    received = []
    for line in (run / "result/session.log").read_text().splitlines():
        record = re.match(r"SDL_INGRESS (\d+) (\S+) type=(\d+) .*", line)
        if record and after <= int(record[1]) < next_frame and int(record[3]) == 1025:
            received.append({"t_ns": int(record[1]), "origin": record[2]})
    card = json.loads((run / "result/route-report.json").read_text())
    checkpoint = next(e for e in card["state_records"] if e["step_id"] == "zoo-escape-final-portion")
    trace_clicks = [e["seq"] for e in checkpoint["input_events"] if e["kind"] == "scene"]
    sent = [e["rc"] for e in direct if e["kind"] == "click"]
    assert sent == [0] * 10
    assert len(received) == 10
    expected = 10 if mode == "no-delay" else 9
    assert len(trace_clicks) == checkpoint["portion_index"] == expected
    assert sum(src["origin"] == "PeepEvents(GET_MOUSE_DOWN)" for src in received) == 10 - expected
    pause = None
    if mode == "delayed-player":
        paused = next(e["t_ns"] for e in direct if e["kind"] == "paused")
        resumed = next(e["t_ns"] for e in direct if e["kind"] == "resumed")
        pause = (resumed - paused) / 1_000_000
    ingress.append({"mode": mode, "sent_exit_codes": sent, "sdl_button_down": received,
                    "scene_click_seqs": trace_clicks, "portion_index": checkpoint["portion_index"],
                    "portion_count": checkpoint["portion_count"], "page": checkpoint["page_id"],
                    "pause_ms": pause, "ok": card["ok"], "errors": card["errors"]})
(root / "logs/ingress-summary.json").write_text(json.dumps(ingress, ensure_ascii=False, indent=2) + "\n")

probe = root / "runs/frame-probe-rgb"
record = json.loads((probe / "measure.json").read_text())
assert record["exit"] == 0 and record["clean"] and not record["leftover"]
commands = defaultdict(list)
for e in read_lines(probe / "phases.jsonl"):
    if e.get("operation") == "pillow":
        commands[f"Pillow({e['level']})"].append(1000 * e["seconds"])
    elif e.get("argv", [None])[0] == "import":
        key = Path(e["argv"][-1]).stem.split("-", 1)[-1]
        commands[key].append(1000 * e["seconds"])
assert all(len(commands[key]) == 5 for key in ("standard", "fast", "rgb-fast", "raw"))
assert all(len(commands[key]) == 15 for key in ("Pillow(6)", "Pillow(1)"))
result = {key: {"n": len(values), "p50_ms": round(median(values), 2),
                "max_ms": round(max(values), 2)} for key, values in commands.items()}
fixture = root / "runs/quiet/wolfman-forest-wolfiness-zero-right/result/14-road-final-portion.png"
result["rgb_sha256"] = json.loads((probe / "launch/stdout.log").read_text())["decoded_rgb_sha256"]
with Image.open(fixture) as frame:
    assert result["rgb_sha256"] == [hashlib.sha256(frame.convert("RGB").tobytes()).hexdigest()]
result["process_exit"] = record["exit"]
(root / "logs/benchmark-summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"capture": result, "ingress": [
    {k: obj[k] for k in ("mode", "portion_index", "pause_ms", "ok")} for obj in ingress
]}, ensure_ascii=False, indent=2))
