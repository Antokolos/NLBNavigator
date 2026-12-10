"""Копирование сырых доказательств из частной области одного запуска."""
import shutil
import sys
from pathlib import Path

kind, source, monitor, destination = sys.argv[1:]
source, monitor, destination = map(Path, (source, monitor, destination))
private = {"profile", "instead-appdata", "instead-game-overlay", "instead-home", "nlbnavigator-home",
           "config", "cache", "data", "runtime", "tmp", "diff"}
allowed = {".json", ".jsonl", ".log", ".tsv", ".txt", ".script"}
wanted = set()
if source.is_dir():
    for path in source.glob("page42-*.png"):
        wanted.add(path)
    for engine in ("instead", "nlbnavigator"):
        for path in (source / engine).glob("*.png"):
            if path.name.startswith(("page40-to-page42-", "page42-")):
                wanted.add(path)
    if kind == "achievement":
        for name in ("award", "readback", "clean", "reaward"):
            directory = source / name
            shots = sorted(directory.glob("*.png"), key=lambda item: item.stat().st_mtime_ns)
            if shots:
                wanted.add(shots[-1])
for root, dest in ((source, destination), (monitor, destination / "supervision")):
    if not root.is_dir():
        continue
    for item in sorted(root.rglob("*")):
        relative = item.relative_to(root)
        if any(part in private or part.startswith(".") for part in relative.parts):
            continue
        if item.is_symlink() or not item.is_file() or item.resolve(strict=True) != item:
            continue
        if item.suffix not in allowed and item not in wanted:
            continue
        target = dest / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        assert not target.exists(), target
        shutil.copyfile(item, target)
