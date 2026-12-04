"""Сверка фактических выходов, порядка событий, отчётов и артефактов A/B."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parent
old = Path("/workspace/scratch/pr82-tester-acceptance.mnkvHIO0")
out = root/"runs"
diag = root/"diagnostic"
origin = old/"checkout"
expected_head = "618c1f30d54d77b75d9b6710dbc0be0ac094e376"
source = "3c546abf5f04d218bea0592dcb98123cbf66a171"
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))
def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()
def result_path(label):
    text=(out/f"{label}.log").read_text()
    path=Path(re.search(r"^Результаты: (.*)$",text,re.M)[1])
    assert path.resolve()==path and path.is_relative_to(out)
    return path
def event(rows,phase,kind,required=True):
    found = [row for row in rows if row["phase"]==phase and row["kind"]==kind]
    if required:
        assert len(found)==1,(phase,kind,found)
    return found[0] if found else None

route = read(origin/"tests/differential/routes/wolfman-opening.json")
step_ids=[step["id"] for step in route["steps"]]
assert len(step_ids)==7
pins=read(root/"logs/identity.json")["pins"]
cases={}
diffs=[]
for label in ("01-A","02-B","03-B","04-A","06-candidate"):
    run=result_path(label)
    game=run/"game"
    code=int((out/f"{label}.exit").read_text())
    assert int((run/"route.exit").read_text())==code
    proc=read(game/"isolation/process.json")
    assert proc["exit"]==code and proc["clean"] and proc["leftover"] is False and proc["reaped"]
    assert not any(proc.get(k) for k in ("timed_out","cancelled","supervisor_error"))
    rs=lines(game/"x11-diagnostics.jsonl")
    t0=event(rs,"openbox_ready","ready")["time_s"]
    wm=event(rs,"openbox_ready","started")
    a=event(rs,"openbox_ready","diagnostic_delay_begin",False)
    b=event(rs,"openbox_ready","diagnostic_delay_end",False)
    player=event(rs,"player_start","started")
    visible=event(rs,"window_discovery","ready",False)
    diff=run/"applied.diff"
    marker_info=None
    if label.endswith("-B"):
        assert a and b and t0 <= a["time_s"] < b["time_s"] <= player["time_s"]
        assert b["time_s"]-a["time_s"]>=.75 and a["seconds"]==.75
    else:
        assert a is None and b is None
    if label in {"01-A","04-A"}:
        assert code==1 and visible is None
    if label in {"02-B","03-B"}:
        assert code==0 and visible is not None
    if label=="06-candidate":
        assert diff.read_bytes()==(diag/"candidate-openbox-startup.diff").read_bytes()
        assert "--startup" in wm["argv"]
        marker=game/"instead-home/.openbox-started"
        assert marker.is_file() and marker.resolve().is_relative_to(game)
        decl=(run/"diagnostic-env.txt").read_text().splitlines()
        assert decl==["LD_PRELOAD unset","NLB_DIAG_OPENBOX_DELAY unset","NLB_DIAG_WM_OBSERVER unset"]
        marker_info=dict(name=marker.name, exists=True, size=marker.stat().st_size)
    else:
        diffs.append(diff)
        assert "--startup" not in wm["argv"] and not (run/"observer.txt").exists()
    failure=None
    report=None
    if code:
        failure=lines(game/"failure.jsonl")[-1]
        if label != "06-candidate":
            assert failure["phase"]=="window_discovery" and failure["step"] is None
    else:
        assert visible and not (game/"failure.jsonl").exists()
        raw=read(game/"route-report.json")
        assert raw["ok"] is True and raw["errors"]==[] and raw["metadata"]["route_id"]==route["id"]
        assert [row["id"] for row in raw["steps"]]==step_ids
        for name,key in (("instead","base_theme_commit"),("instead-am_i_a_monster_vn","instead_export_commit")):
            assert raw["metadata"][key] == pins[name]["commit"]
        report=dict(steps=step_ids,ok=True,errors=[])
    cases[label]={"path":str(run.relative_to(root)),"exit":code,"failure":failure,"report":report,
                  "openbox_ready":t0,"delay_begin":a["time_s"] if a else None,"delay_end":b["time_s"] if b else None,
                  "player_start":player["time_s"],"window_discovery":visible["time_s"] if visible else None,
                  "window_id":visible["window_id"] if visible else None,
                  "isolation":proc,"openbox_pid":wm["pid"],"player_pid":player["pid"],
                  "applied_diff_sha256":sha(diff),"startup_marker":marker_info}
assert len({sha(diff) for diff in diffs})==1 and all(diff.read_bytes()==(diag/"diagnostic-delay.diff").read_bytes() for diff in diffs)
assert int((out/"05-candidate.exit").read_text())==1
assert "scripts: unbound variable" in (out/"05-candidate.log").read_text()
assert "Результаты:" not in (out/"05-candidate.log").read_text()
assert sha(root/"inventory-after-setup.jsonl")==sha(old/"inventory-after-setup.jsonl")
assert not subprocess.check_output(["git","--no-optional-locks","-C",str(origin),"status","--porcelain"],text=True)
assert subprocess.check_output(["git","-C",str(origin),"rev-parse","HEAD"],text=True).strip()==expected_head
identity=read(root/"logs/identity.json")
assert all(sha(Path(p))==h for p,h in identity["binary_checksums"].items())
pkg=(old/"prefix-tester/debian-packages.tsv").read_text().splitlines()
versions={line.split("\t")[0]:line.split("\t")[1] for line in pkg if re.match(r"^(openbox|xvfb|xdotool)\t",line)}
result=dict(verified=True,case_order=["01-A","02-B","03-B","04-A","05-candidate","06-candidate"],
            old_container=True,main="b3102cf5dc771f062e8eed727d6b18c9dd85c28d",head=expected_head,
            protocol=source,cases=cases,identity=identity,
            observer_run=False,observer_reason="две пары однозначно воспроизвели A=window_discovery, B=успех",
            wrapper_first_failure=dict(exit=1,phase="до запуска маршрута",error="scripts: unbound variable"),
            versions=versions)
(root/"logs/analysis.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
for label,c in cases.items():
    print(label,c["exit"],c["openbox_ready"],c["delay_begin"],c["delay_end"],c["player_start"],c["window_discovery"],
          c["failure"]["phase"] if c["failure"] else c["report"]["ok"])
print("Сверены исходы, одинаковый diff пар, точный diff кандидата, префикс и checkout.")
