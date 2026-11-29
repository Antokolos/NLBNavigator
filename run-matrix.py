"""Запускает спецификации по независимым очередям с новым профилем на каждый движок."""
import hashlib
import json
import sys
from pathlib import Path

from execute import ROOT, REPO, PLAYER, INSTEAD, BOOK, GAME, THEME, NLBSLOT, ISLOT, canonical, engine

for path in (ROOT, REPO, PLAYER, INSTEAD, BOOK, GAME, THEME, ROOT / "specs"):
    canonical(path)
assert not (GAME / "saves").exists()

plan = json.loads((ROOT / "specs/plan.json").read_text())
runtime, output_name, display, *names = sys.argv[1:]
assert runtime in ("nlbnavigator", "instead") and output_name in ("runs", "retry")
output = ROOT / output_name
output.mkdir(exist_ok=True)
slot = Path("nlbnavigator-home") / NLBSLOT if runtime == "nlbnavigator" else ISLOT
exit_codes = {}

def slot_info(path):
    data = canonical(path).read_bytes()
    if not data:
        raise RuntimeError(f"Пустой слот {path}")
    return {"file": str(path.relative_to(ROOT)), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

for name in names:
    item = plan[name]
    target = output / name
    seed = None
    original = None
    if item["seed"]:
        possible = [ROOT / location / item["seed"] / runtime / slot for location in ("retry", "runs")]
        seed = next((path for path in possible
                     if path.is_file() and (path.parents[len(slot.parts)-1] / "command.exit").read_text().strip() == "0"), None)
        if seed is None:
            print(f"{name} {runtime}: исходный слот успешного прогона недоступен", flush=True)
            exit_codes[name] = {"blocked": True}
            continue
        original = slot_info(seed)
    binary = ROOT / "instead-no-autosave.py" if name == "baseline" else INSTEAD
    exit_codes[name] = engine(ROOT / "specs" / item["route"], target, runtime, int(display), seed, binary)
    if seed and item["expected"] == ["load"] and (target / runtime / slot).is_file():
        copied = slot_info(target / runtime / slot)
        (target / runtime / "slot-transfer.json").write_text(
            json.dumps({"original": original, "copy": copied, "identical": all(
                original[key] == copied[key] for key in ("bytes", "sha256"))}, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(exit_codes, ensure_ascii=False, indent=2), flush=True)
raise SystemExit(int(any(exit_codes[name] != plan[name]["exit"] for name in names)))
