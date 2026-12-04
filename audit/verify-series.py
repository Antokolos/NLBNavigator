"""Проверить равенство входов и строгий исход каждого фактического запуска."""
from datetime import datetime
from pathlib import Path
import hashlib
import json
import stat
import subprocess

r=Path(__file__).resolve().parent
O=r/"runs"
R=Path("/workspace/pr82-final-63e0153.r5OEBwIW/checkout")
P=Path("/workspace/scratch/pr82-tester-acceptance.mnkvHIO0/prefix-tester")
player=Path("/workspace/pr82-final-63e0153.r5OEBwIW/runs/task.A8oFrgCq/build/nlb_sdl")
head="63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b"
key="90b19b4ed67563608c4e9c62eaa1ce63600c3076f08c7e8143fbb4cf0474b24a"
checksum="069d23eaea2b69c13fb5861f859bd3ba482187e4aecc34892d1c0481251e5e19"

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data,"sha256").hexdigest()

build=read(player.parent/"build-manifest.json")
assert build==dict(head=head,repo=str(R),environment=key,player_sha256=checksum)
assert sha(player)==checksum
route=R/"tests/differential/routes/wolfman-opening.json"
spec=read(route)
steps=[p["id"] for p in spec["steps"]]
assert spec["id"]=="wolfman-opening" and len(steps)==7
assert subprocess.check_output(["git","-C",R,"rev-parse","HEAD"],text=True).strip()==head
assert not subprocess.check_output(["git","--no-optional-locks","-C",R,"status","--porcelain","--untracked-files=all"],text=True)
assert sha(P/"ready.json")==sha(P/"manifest.json")
pins={n:row["commit"] for n,row in read(P/"ready.json")["pins"].items()}
assert pins=={"instead":"1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e",
              "instead-am_i_a_monster_vn":"0db8d2c611faa596987baaf041763ef6c9282484",
              "wolfman":"888b4b7a7a564693274f53341728ee9f3b4c2879"}
cases={}
baseline=None
previous_end=None
for label in ("A1","B1","B2","A2"):
    if not (O/f"{label}.exit").exists():
        continue
    code=int((O/f"{label}.exit").read_text())
    first=(O/f"{label}.log").read_text(encoding="utf-8",errors="replace").splitlines()[0]
    assert first.startswith(f"Попытка SDL {label[0]}: "), (label,first)
    run=Path(first.split(": ",1)[1])
    assert run.parent==O and run.resolve()==run and stat.S_IMODE(run.stat().st_mode)==0o700
    trial=read(run/"trial.json")
    assert trial["variant"]==label[0] and trial["head"]==head and trial["prefix_key"]==key
    assert trial["route_sha256"]==sha(route)
    assert trial["protected_before"]==read(run/"provenance-after.json")
    assert all(sha(Path(path))==digest for path,digest in trial["protected_before"].items())
    assert pins=={name:pin["commit"] for name,pin in trial["pins"].items()}
    assert [trial[k] for k in ("supervisor_s","player_s","display_start")]==[195,180,199]
    before=trial["original_files"]
    after=trial["diagnostic_files"]
    wm_key="tools/cloud/check-x11.py"
    runner_key="tests/differential/run_route.py"
    assert {file for file in before if before[file]!=after[file]}==(
        {runner_key} if label[0]=="A" else {runner_key,wm_key})
    assert all(sha(run/"diagnostic-copy"/name)==digest for name,digest in after.items())
    assert set(trial["diffs"])==({"run-route-timeout.diff"} if label[0]=="A" else {"run-route-timeout.diff","check-x11-startup.diff"})
    assert all(sha(r/"diagnostic"/name)==digest for name,digest in trial["diffs"].items())
    shared={k:trial[k] for k in ("head","prefix_key","protected_before","pins","route_sha256","original_files")}
    shared["runner_copy"]=after[runner_key]
    shared["command"]=[part.replace(str(run),"<RUN>") for part in trial["command"]]
    assert baseline in (None,shared)
    baseline=shared
    assert (run/"exit-codes.tsv").read_text().splitlines()==[f"nlbnavigator\t{code}"]
    proc=read(run/"logs/nlbnavigator/process.json")
    passed=False
    report={}
    if code==0:
        report=read(run/"nlbnavigator/route-report.json")
        assert [p["id"] for p in report["steps"]]==steps
        assert report["ok"] is True and report["errors"]==[]
        assert report["metadata"]["route_id"]==spec["id"]
        assert report["metadata"]["route_sha256"]==trial["route_sha256"]
        assert report["metadata"]["runner_sha256"]==after[runner_key]
        assert proc["exit"]==0 and proc["clean"] is True and proc["leftover"] is False
        assert proc["reaped"] and not any(proc.get(k) for k in ("timed_out","cancelled","supervisor_error"))
        assert (run/"nlbnavigator/state-log.jsonl").stat().st_size > 0
        passed=True
    started=(O/f"{label}.started").read_text().strip()
    finished=(O/f"{label}.finished").read_text().strip()
    assert previous_end is None or previous_end<started
    previous_end=finished
    s=read(run/"nlbnavigator/x11-session.json") if (run/"nlbnavigator/x11-session.json").exists() else None
    b=read(run/"openbox-startup.json") if (run/"openbox-startup.json").exists() else None
    if b:
        assert label[0]=="B" and b["started_ns"]<b["ready_ns"]
        assert s is None or b["ready_ns"]<s["launch_ns"]
        marker=Path(b["marker"])
        assert marker.is_relative_to(run) and marker.resolve(strict=True)==marker
        assert marker.is_file() and marker.stat().st_size==0
    if label[0]=="B" and passed:
        assert b
    observed=(O/f"{label}.observe.exit").exists()
    trace=read(run/"observation.json") if (run/"observation.json").exists() else None
    cases[label]=dict(relative_run=str(run.relative_to(r)),exit=code,strict=passed,started_utc=started,finished_utc=finished,
                      process=proc,steps=steps if passed else None,ok=report.get("ok"),errors=report.get("errors"),
                      observation_exit=int((O/f"{label}.observe.exit").read_text()) if observed else None,
                      observation_age_s=trace["age_s"] if trace else None,
                      state_log_at_end=(run/"nlbnavigator/state-log.jsonl").exists(),
                      x11_session=s,openbox_startup=b,check_x11_sha256=after[wm_key])
    print(f"{label} exit={code} strict={passed} clean={proc['clean']} leftover={proc['leftover']} duration={proc['seconds']} observed={observed}")
assert len(cases) in (2,4)
if len(cases)==2:
    assert cases["A1"]["exit"]==cases["B1"]["exit"] and cases["A1"]["strict"]==cases["B1"]["strict"]
assert len({case["relative_run"] for case in cases.values()}) == len(cases)
assert len({case["x11_session"]["xauthority"] for case in cases.values() if case["x11_session"]})==sum(case["x11_session"] is not None for case in cases.values())
summary=dict(tested_head=head,main="b3102cf5dc771f062e8eed727d6b18c9dd85c28d",
             ue="67f7de82bf8007c680908d98d0c8033517a52cde",
             protocol_evidence_sha="cb199d73f3fb86b1132bb8e30524db02d5222470",
             original_tester_evidence_sha="ed5dfa56eec9903d00437821593ff6debbf438c1",
             same_tester_container=True,github=read(r/"logs/github-before.json"),
             build_manifest=build,shared_inputs=baseline,cases=cases)
(r/"metadata.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
