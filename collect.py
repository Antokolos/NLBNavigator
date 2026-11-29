"""Собирает первичные доказательства, сохраняя только нужные части тестовых профилей."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
out = Path(sys.argv[1])
assert out.is_dir() and out.resolve() == out and not any(out.iterdir())
full = "--catalog" in sys.argv[2:]
paths = []
for top in ("logs", "specs", "specs-initial", "runs", "retry", "retry-serial", "comparisons"):
    paths.extend((root / top).rglob("*"))
if full:
    for top in ("catalog-runs", "catalog-retries"):
        paths.extend((root / top).rglob("*"))
paths.extend(root.glob("*.py"))
paths.extend(root / name for name in ("REVIEW_REPORT.md", "metadata.json"))
paths.extend((root / "build").glob("*/fixture/saves/*.sav"))

key_frames = {
    "baseline": {"05-hospital-page3.png", "07-eat-doctor.png", "06-hospital-choices.png"},
    "ending": {"load-ending.png", "second-finish.png"},
    "choices-live": {"save-choices.png", "load-choices.png", "resave-choices.png"},
    "choices-restart-doctor": {"load-choices.png", "choose-doctor.png"},
    "choices-restart-corpse": {"load-choices.png", "choose-corpse.png"},
}
parts = []
for path in sorted(paths):
    if not path.is_file() or path.is_symlink() or path.resolve() != path:
        continue
    relative = path.relative_to(root)
    names = relative.parts
    if not full and names[0] == "logs" and path.name.startswith(("catalog-local", "catalog-schedule")):
        continue
    if any(name.endswith("-profile") or name in ("instead-home", "diff", "__pycache__") for name in names):
        continue
    if "instead-game-overlay" in names and "instead-appdata" not in names:
        if path.name != ".nlb-test-trace.tsv":
            continue
        if (path.parent.parent / "instead-state.tsv").is_file():
            continue
    if "instead-appdata" in names and path.name != "save9":
        if not (path.name == "insteadrc" and names[1] == "baseline"):
            continue
    if "nlbnavigator-home" in names and not (path.name == "slot1.sav" and path.parent.name == "wolfman.saves"):
        continue
    if path.suffix == ".png":
        if names[0] not in ("runs", "retry", "retry-serial") or path.name not in key_frames.get(names[1], set()):
            continue
    elif path.name not in ("save9", "insteadrc") and path.suffix not in {
        ".log", ".json", ".jsonl", ".tsv", ".command", ".exit", ".sav", ".py", ".md", ".script", ".txt",
    }:
        continue
    if names[0] == "build":
        relative = Path("ctest-slots") / Path(*names[1:])
    target = out / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    data = path.read_bytes()
    if path.suffix not in (".json", ".jsonl", ".tsv", ".log", ".txt") or len(data) < 780000:
        shutil.copyfile(path, target)
        continue
    position = 0
    chunks = []
    while position < len(data):
        end = min(position + 750000, len(data))
        if end < len(data):
            end = data.rfind(b"\n", position, end) + 1
            assert end > position, path
        part = target.with_name(f"{target.name}.part-{len(chunks)+1:03d}.txt")
        part.write_bytes(data[position:end])
        chunks.append(str(part.relative_to(out)))
        position = end
    assert data == b"".join((out / name).read_bytes() for name in chunks)
    parts.append(dict(original=str(relative), parts=chunks, sha256=hashlib.sha256(data).hexdigest()))
if parts:
    (out / "PARTS.json").write_text(json.dumps(parts, ensure_ascii=False, indent=2) + "\n")
    (out / "PARTS.md").write_text(
        "# Порядок объединения\n\nОбъединяйте части построчно, в порядке массива parts из PARTS.json. "
        "Сверьте SHA-256 восстановленного файла с исходной суммой в каждой записи.\n")
files = sorted(path for path in out.rglob("*") if path.is_file())
(out / "SHA256SUMS.txt").write_text("".join(
    f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(out)}\n" for path in files))
print(f"Файлы: {len(files)}, разбитые исходники: {len(parts)}")
