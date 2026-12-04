"""Проверить порядок фиксации результатов и общий бинарник двух вызовов."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parent.parent
logs=root/"logs"
labels=("10-smoke-first","12-smoke-second")
specs={p.stem for p in logs.glob("*.command") if "tools/cloud/smoke.sh" in p.read_text()}
assert specs==set(labels),specs
results=[json.loads((logs/f"{label}.verification.json").read_bytes()) for label in labels]
first_record=logs/"10-smoke-first.verification.json"
second_command=logs/"12-smoke-second.command"
assert first_record.stat().st_mtime_ns < second_command.stat().st_mtime_ns
assert results[0]["cleanup_confirmed"]
build=Path((root/"build.path").read_text().strip())
manifest=json.loads((build/"build-manifest.json").read_bytes())
player=str(build/"nlb_sdl")
with open(player,"rb") as stream:
    actual=hashlib.file_digest(stream,"sha256").hexdigest()
assert actual==manifest["player_sha256"]
runs=[Path(result["run"]) for result in results]
assert runs[0]!=runs[1]
for label,path in zip(labels,runs,strict=True):
    assert player in (logs/f"{label}.command").read_text()
    argv=json.loads((path/"logs/nlbnavigator/command.json").read_bytes())
    assert argv[argv.index("--player")+1]==player
print("Ровно два smoke; первая сверка записана до второй команды; новый профиль и общий бинарник подтверждены.")
print("SHA-256",actual)
