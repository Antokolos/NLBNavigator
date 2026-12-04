"""Сохранить первичные журналы приёмки без профилей и установочных деревьев."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import sys

root,target=map(Path,sys.argv[1:])
assert target.resolve()==target and target.parent==root and not list(target.iterdir())

def copy(source,relative):
    assert source.resolve()==source and source.is_file() and not source.is_symlink()
    dst=target/relative
    assert dst.resolve().is_relative_to(target)
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,dst)
    return dst

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

logs=root/"logs"
for directory in ("audit","logs","before-markers"):
    source=root/directory
    if source.is_dir():
        for file in sorted(source.iterdir()):
            if file.is_file():
                assert file.stat().st_size < 750000,file
                copy(file,file.relative_to(root))
copy(root/"inventory-old.py","audit/inventory-old.py")
copy(root/"references/DEVELOPER_HANDOFF.md","references/DEVELOPER_HANDOFF.md")
copy(root/"checkout/tests/differential/routes/wolfman-opening.json","references/wolfman-opening.json")
for name in ("ready.json","manifest.json","profile","recipe-ref","base-packages.tsv","debian-packages.tsv"):
    file=root/"prefix"/name
    if file.is_file():
        copy(file,Path("after-markers")/name)
build_location=root/"build.path"
if build_location.is_file():
    build=Path(build_location.read_text().strip())
    assert build.resolve()==build and build.is_relative_to(root/"runs")
    for filename in ("build-manifest.json","nlb-sdl-ldd.txt"):
        file=build/filename
        if file.is_file():
            copy(file,Path("build")/filename)

primary=[]
doctor=[]
cases={}
for child in sorted((root/"runs").glob("doctor.*")):
    doctor.append(child)
for label in ("10-smoke-first","12-smoke-second"):
    raw=logs/f"{label}.log"
    if not raw.is_file():
        continue
    match=re.search(r"^Парный smoke: (.+)$",raw.read_text(encoding="utf-8",errors="replace"),re.M)
    summary=logs/f"{label}.verification.json"
    if summary.is_file():
        cases[label]=read(summary)
    if match:
        path=Path(match[1])
        assert path.resolve()==path and path.parent==root/"runs"
        primary.append(path)
allowed={".log",".txt",".json",".jsonl",".tsv",".command",".exit",".script",".conf",".ready"}
blocked={"profile","instead-home","nlbnavigator-home","instead-appdata","instead-game-overlay","state","build","__pycache__"}
for run in [*doctor,*primary]:
    for source in sorted(run.rglob("*")):
        relative=source.relative_to(run)
        if (source.is_file() and not source.is_symlink()
                and not set(relative.parts[:-1]) & blocked and source.suffix in allowed):
            assert source.stat().st_size < 750000, source
            copy(source,source.relative_to(root))
    for marker,short in (("instead/instead-home/.openbox-started","instead"),
                         ("logs/nlbnavigator/profile/.openbox-started","sdl"),
                         ("x11/profile/.openbox-started","doctor")):
        file=run/marker
        if file.is_file() and not file.is_symlink():
            assert file.stat().st_size==0
            copy(file,run.relative_to(root)/"startup-markers"/f"{short}.marker")
    if run in primary:
        for file in (run/"instead/00-title.png",run/"nlbnavigator/00-title.png"):
            if file.is_file():
                copy(file,file.relative_to(root))

inventory=target/"inventory"
inventory.mkdir()
parts_index={}
for name in ("inventory-new-before","inventory-new-after","inventory-after-setup","inventory-after-acceptance"):
    input_path=root/f"{name}.jsonl"
    if not input_path.is_file():
        continue
    raw=input_path.read_bytes()
    chunk=bytearray()
    parts=[]
    def store():
        suffix=f"{name}-{len(parts)+1:02d}.jsonl"
        (inventory/suffix).write_bytes(chunk)
        parts.append(suffix)
        chunk.clear()
    for line in raw.splitlines(keepends=True):
        if len(chunk)+len(line)>650000:
            store()
        chunk.extend(line)
    if chunk:
        store()
    assert b"".join((inventory/part).read_bytes() for part in parts)==raw
    parts_index[name]=dict(parts=parts,sha256=sha(input_path),bytes=len(raw),records=raw.count(b"\n"))
(inventory/"PARTS.json").write_text(json.dumps(parts_index,ensure_ascii=False,indent=2)+"\n")

doctors=[]
for run in doctor:
    path=run/"x11/process.json"
    stdout=run/"x11/stdout.log"
    marker=run/"x11/profile/.openbox-started"
    status=read(path) if path.is_file() else {}
    confirmed=bool(status.get("exit")==0 and status.get("clean") is True and status.get("leftover") is False
                   and "Живой Openbox подтвердил EWMH и startup-маркер" in stdout.read_text()
                   and marker.is_file() and not marker.is_symlink() and marker.stat().st_size==0
                   and stat.S_IMODE(marker.parent.stat().st_mode)==0o700)
    doctors.append(dict(run=str(run.relative_to(root)),marker_and_cleanup=confirmed,status=status))
meta=dict(
    observed_at_utc=datetime.now(timezone.utc).isoformat(),
    tested_head="7908b0f0385e53e65a0256e815a8d31eff2b3d07",
    main="b3102cf5dc771f062e8eed727d6b18c9dd85c28d",
    ue="67f7de82bf8007c680908d98d0c8033517a52cde",
    developer_evidence="279b9672219849dd0127a557207de542412033b0",
    previous_tester_evidence="ed5dfa56eec9903d00437821593ff6debbf438c1",
    github=read(logs/"github-before.json"),
    same_tester_container=True, new_prefix_absent_before_setup=True,
    tools={"cmake":"3.31.6","Ninja":"1.12.1","Python":"3.12.14","Pillow":"13.0.0",
           "SDL3":"3.4.18","SDL3_image":"3.2.4","SDL3_ttf":"3.2.2","SDL3_mixer":"3.2.4","INSTEAD":"3.5.2"},
    run_exits={p.stem:int(p.read_text()) for p in sorted(logs.glob("*.exit"))},
    inventory=parts_index,doctors=doctors,smokes=cases)
for name in ("02-verify-prefix","09-build-provenance"):
    if (logs/f"{name}.exit").is_file() and (logs/f"{name}.exit").read_text().strip()=="0":
        meta[name]=read(logs/f"{name}.log")
(target/"metadata.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n")
print(len(list(target.rglob("*"))),"путей собрано.")
