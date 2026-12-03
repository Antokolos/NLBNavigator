import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

root = Path(__file__).resolve().parent
stage = Path(sys.argv[1]).resolve()
assert stage.is_relative_to(root) and not any(stage.iterdir())
logs = root/"logs"
versions = logs/"activation.log"
facts = json.loads((logs/"verify-results.log").read_text())
assert facts["verified"] and not facts["tester_accepted"]
setup = root/"prefix-tester"
sources = [(path, path.relative_to(root)) for path in sorted(logs.glob("*")) if path.is_file()]
for name in ("record.py","tester-shell.sh","guard-observer.py","activation-check.sh","prefix-inventory.py",
             "run-acceptance.sh","static-checks.sh","verify-results.py","diagnose-instead.sh",
             "diagnose-window-tree.sh","collect.py"):
    sources.append((root/name,Path("audit")/name))
for name in ("ready.json","manifest.json","profile","recipe-ref","base-packages.tsv","debian-packages.tsv"):
    sources.append((setup/name,Path("profile-metadata")/name))
build = root/facts["build"]
for name in ("build-manifest.json","nlb-sdl-ldd.txt"):
    sources.append((build/name,Path("build-metadata")/name))
sources.append((root/"checkout/tests/differential/routes/wolfman-opening.json",Path("wolfman-opening.json")))


opening_runs = [root/item["directory"] for item in facts["smoke_attempts"].values()]
diagnostics = [Path((logs/name).read_text().strip()) for name in
               ("diagnostic-path.txt","window-diagnostic-path.txt","property-diagnostic-path.txt")]
for directory in diagnostics:
    assert directory.is_relative_to(root/"runs") and directory.resolve() == directory
    helper = directory/"bin/xdotool"
    if helper.is_file():
        sources.append((helper,Path("audit")/(directory.name+"-xdotool")))
trace_root = diagnostics[0]
runtime_rows = [json.loads(line) for line in (trace_root/"instead/x11-diagnostics.jsonl").read_text().splitlines()]
player, = [row for row in runtime_rows if row["kind"]=="started" and row["phase"]=="player_start"]
trace = trace_root/f"trace.{player['pid']}"
sources.append((trace,trace.relative_to(root)))

excluded = {"profile","instead-home","instead-appdata","instead-game-overlay","nlbnavigator-home",
            "build-home","state","__pycache__","diff"}
suffixes = {".json",".jsonl",".txt",".tsv",".log",".conf",".script"}
branches = [*opening_runs, *diagnostics, root/facts["lua"], *(root/item["paths"] for item in facts["doctors"].values())]
for tree in branches:
    for path in sorted(tree.rglob("*")):
        relative = path.relative_to(tree)
        if excluded.intersection(relative.parts) or (path.suffix not in suffixes and path.name != "x11.png"):
            continue
        if not path.is_symlink() and path.is_file() and path.resolve() == path:
            sources.append((path,path.relative_to(root)))
parts = []
for source, relative in sources:
    assert source.resolve() == source and source.is_file() and source.is_relative_to(root)
    dest=stage/relative
    dest.parent.mkdir(parents=True,exist_ok=True)
    data=source.read_bytes()
    if len(data)<=750_000 or source.suffix==".png":
        assert not dest.exists()
        shutil.copyfile(source,dest)
        continue
    cursor=0
    chunks=[]
    while cursor<len(data):
        end=min(cursor+700_000,len(data))
        if end<len(data):
            end=data.rfind(b"\n",cursor,end)+1
        assert end>cursor, source
        chunk=dest.with_name(f"{dest.name}.part-{len(chunks)+1:03d}.txt")
        chunk.write_bytes(data[cursor:end])
        chunks.append(str(chunk.relative_to(stage)))
        cursor=end
    assert b"".join((stage/name).read_bytes() for name in chunks)==data
    parts.append(dict(original=str(relative),parts=chunks,sha256=hashlib.sha256(data).hexdigest()))
if parts:
    (stage/"PARTS.json").write_text(json.dumps(parts,ensure_ascii=False,indent=2)+"\n")
    (stage/"PARTS.md").write_text("# Части исходных файлов\n\nСклейте части побайтово по порядку в PARTS.json и проверьте SHA-256.\n")

