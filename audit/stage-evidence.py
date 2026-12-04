"""Скопировать первичные результаты без профилей, бинарников и кешей."""
import json
from pathlib import Path
import shutil
import sys
import hashlib
import re
from datetime import datetime, timezone

root, target = (Path(value).resolve(strict=True) for value in sys.argv[1:])
assert target.parent == root
assert not list(target.iterdir())

def copy(source, relative):
    assert source.is_file() and not source.is_symlink()
    dest = target / relative
    assert dest.resolve().is_relative_to(target)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)

for folder in ("audit","logs"):
    for source in sorted((root/folder).iterdir()):
        if source.is_file():
            copy(source, source.relative_to(root))
copy(root/"inventory.py",Path("audit/inventory.py"))
for name in ("HANDOFF.md","DEVELOPER_REVIEW_REPORT.md"):
    copy(root/"references"/name,Path("references")/name)
build = Path((root/"build.path").read_text().strip())
for name in ("build-manifest.json","nlb-sdl-ldd.txt"):
    copy(build/name,Path("build")/name)
copy(root/"checkout/tests/differential/routes/wolfman-opening.json",Path("references/wolfman-opening.json"))

smokes={}
doctor=[]
for source in sorted((root/"runs").iterdir()):
    if source.name.startswith("doctor."):
        doctor.append(source)
for label in ("05-smoke-first","06-smoke-second"):
    log=(root/"logs"/f"{label}.log").read_text()
    match=re.search(r"^Парный smoke: (.+)$",log,re.M)
    if match:
        run=Path(match[1])
        assert run.parent == root/"runs" and run.resolve(strict=True)==run
        smokes[label]=run

allowed = {".log",".txt",".json",".jsonl",".tsv",".command",".exit",".script",".conf",".ready"}
blocked = {"instead-home","nlbnavigator-home","instead-appdata","instead-game-overlay","profile","state","artifacts","build","__pycache__"}
for run in (*doctor,*smokes.values()):
    for source in sorted(run.rglob("*")):
        inside = source.relative_to(run)
        if (source.is_file() and not source.is_symlink()
                and not set(inside.parts[:-1]) & blocked and source.suffix in allowed):
            assert source.stat().st_size < 750000,source
            copy(source,source.relative_to(root))
    marker = run/"instead/instead-home/.openbox-started"
    if marker.is_file() and not marker.is_symlink():
        copy(marker, run.relative_to(root)/"startup-marker/.openbox-started")
    shot=run/"instead/00-title.png"
    if shot.is_file():
        copy(shot,shot.relative_to(root))
    shot=run/"nlbnavigator/00-title.png"
    if shot.is_file():
        copy(shot,shot.relative_to(root))

inventory=target/"inventory"
inventory.mkdir()
manifest={"files":{},"description":"Объединять части в указанном порядке без добавления переводов строк."}
for name in ("after-setup","after-acceptance"):
    raw=root/f"inventory-{name}.jsonl"
    contents=raw.read_bytes()
    parts=[]
    chunk=bytearray()
    def write():
        path=inventory/f"{name}-{len(parts)+1:02d}.jsonl"
        path.write_bytes(chunk)
        parts.append(path.name)
        chunk.clear()
    for line in contents.splitlines(keepends=True):
        if len(chunk)+len(line)>650000:
            write()
        chunk.extend(line)
    if chunk:
        write()
    assert b"".join((inventory/part).read_bytes() for part in parts)==contents
    manifest["files"][name]={"parts":parts,"bytes":len(contents),"sha256":hashlib.sha256(contents).hexdigest(),
                             "records":contents.count(b"\n")}
(inventory/"PARTS.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")

logs=root/"logs"
load=lambda p: json.loads(p.read_text())
results={label:load(logs/f"{label}.verification.json") for label in smokes
         if (logs/f"{label}.verification.json").is_file()}
numbers={p.stem:int(p.read_text()) for p in sorted(logs.glob("*.exit"))}
versions={"Python":"3.12.14","Pillow":"13.0.0","INSTEAD":"3.5.2","cmake":"3.31.6","Ninja":"1.12.1",
          "Openbox":"3.6.1-12+b2","Xvfb":"2:21.1.16-1.3+deb13u4",
          "SDL3":"3.4.18","SDL3_image":"3.2.4","SDL3_ttf":"3.2.2","SDL3_mixer":"3.2.4"}
metadata={
    "recorded_at":datetime.now(timezone.utc).isoformat(),
    "head":"63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b",
    "main":"b3102cf5dc771f062e8eed727d6b18c9dd85c28d",
    "ue":"67f7de82bf8007c680908d98d0c8033517a52cde",
    "developer_handoff":"46f042b8bb76f35a66b297daf9cab9471caef848",
    "previous_ab":"b6a1f2038652d8178a317986b3ad930c229d63f3",
    "container":"тот же экземпляр Tester, что и в предыдущем A/B",
    "pr":load(logs/"pr-before.json"),
    "ci_run":load(logs/"ci-283.json"),
    "build":load(logs/"04-build-provenance.log"),
    "versions":versions, "inventory":manifest,
    "run_exit_codes":numbers,
    "smoke":results,
    "command_policy":{"clean_shell":True,"diagnostic_delay":False,"ld_preload":False,
                      "software_renderer_forced":False,"automatic_retries":False},
}
(target/"metadata.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n")
print(f"Скопировано {len(list(target.rglob('*')))} файлов и каталогов.")
