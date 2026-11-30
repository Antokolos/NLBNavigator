"""Собирает исходные доказательства из выделенных каталогов приёмки."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
out = Path(sys.argv[1])
assert out.resolve() == out and out.is_dir() and not any(out.iterdir())
initial = "--initial" in sys.argv
input_dirs = ("acceptance", "acceptance-retry", "static-acceptance", "verification", "legacy68", "legacy69",
              "legacy68-retry", "legacy69-retry", "lua-lifecycle", "catalog", "catalog-retry", "diagnose-missing")
if initial:
    input_dirs = tuple(name for name in input_dirs if not name.startswith("catalog"))
paths = [path for name in input_dirs for path in (root / name).rglob("*")]
paths += [root / name for name in ("REVIEW_REPORT.md", "metadata.json", "accept_existing.py",
                                  "lua-lifecycle.py", "collect_evidence.py",
                                  "diagnose_process.py", "diagnose_missing.py")]
paths += list((root / "build").glob("*/fixture/saves/*.sav"))
key_frames = {
    "baseline": {"05-hospital-page3.png", "07-eat-doctor.png"},
    "ending": {"load-ending.png", "second-page31-to-ending34-end-screen.png"},
    "choices-live": {"save-choices.png", "load-choices.png", "resave-choices.png"},
    "choices-restart-doctor": {"load-choices.png", "choose-eat-doctor.png"},
    "choices-restart-corpse": {"load-choices.png", "choose-eat-corpse.png"},
}
parts = []
for path in sorted(paths):
    if not path.is_file() or path.is_symlink() or path.resolve() != path:
        continue
    relative = path.relative_to(root)
    names = relative.parts
    if initial and names[0] == "verification" and path.name.startswith("catalog-run"):
        continue
    if any(name in ("profile", "instead-home", "diff", "__pycache__") for name in names):
        continue
    if "nlbnavigator-home" in names and not (path.name == "slot1.sav" and path.parent.name == "wolfman.saves"):
        continue
    if "instead-appdata" in names and path.name != "save9":
        if not (path.name == "insteadrc" and names[:3] == ("acceptance", "phases", "baseline")):
            continue
    if "instead-game-overlay" in names and "instead-appdata" not in names:
        if path.name != ".nlb-test-trace.tsv":
            continue
        if any((path.parent.parent / name).is_file() for name in ("instead-state.tsv", "instead-state.incomplete.tsv")):
            continue
    if path.suffix == ".png":
        if (names[0] not in ("acceptance", "acceptance-retry") or names[1] != "phases") or path.name not in key_frames.get(names[2], set()):
            continue
    elif path.name not in ("save9", "insteadrc", "instead-without-autosave") and path.suffix not in {
        ".log", ".json", ".jsonl", ".tsv", ".command", ".exit", ".sav", ".py", ".md", ".script", ".txt",
    }:
        continue
    if names[0] == "build":
        relative = Path("ctest-slots") / Path(*names[1:])
    target = out / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    data = path.read_bytes()
    if path.suffix not in (".json", ".jsonl", ".tsv", ".log", ".txt") or len(data) < 780_000:
        shutil.copyfile(path, target)
        continue
    position = 0
    chunks = []
    while position < len(data):
        end = min(position + 750_000, len(data))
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
        "# Исходные файлы по частям\n\nОбъедините части побайтово по порядку в PARTS.json. "
        "Для каждого восстановленного файла проверьте указанный SHA-256.\n")
files = sorted(path for path in out.rglob("*") if path.is_file())
(out / "SHA256SUMS.txt").write_text("".join(
    f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(out)}\n" for path in files))
print(f"Файлы: {len(files)}, разбитые источники: {len(parts)}")
