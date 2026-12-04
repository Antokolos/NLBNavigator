"""Проверить каждый наблюдаемый критерий, в том числе при отказе одного движка."""
import json
import hashlib
import os
from pathlib import Path
import re
import shlex
import stat
import sys

root = Path(__file__).resolve().parent.parent
label = sys.argv[1]
logs = root / "logs"
log = (logs / f"{label}.log").read_text()
exit_code = int((logs / f"{label}.exit").read_text())
summary = {"label":label, "smoke_exit":exit_code, "checks":{}, "errors":{}}
match = re.search(r"^Парный smoke: (.+)$", log, re.M)
if match:
    run = Path(match[1])
    assert run.resolve(strict=True) == run and run.parent == root/"runs"
    summary["run"] = str(run)

def load(path):
    return json.loads(path.read_text())

def check(name, function, *args):
    try:
        summary["checks"][name] = function(*args)
    except (AssertionError,OSError,ValueError,KeyError,TypeError) as error:
        summary["errors"][name] = f"{type(error).__name__}: {error}"

def must(condition,message):
    if not condition:
        raise AssertionError(message)

def select(events, phase, kind, step=None):
    chosen = [r for r in events if r["phase"] == phase and r["kind"] == kind and r.get("step") == step]
    must(len(chosen)==1, f"{phase}/{kind}/{step}: ожидалось одно событие, получено {len(chosen)}")
    return chosen[0]

def report(path, compare=False):
    data=load(path)
    name = data["route"] if compare else data["metadata"]["route_id"]
    must(name == route["id"], f"другой маршрут {name}")
    must([step["id"] for step in data["steps"]] == steps, "контрольные шаги не совпали")
    must(data["ok"] is True and data["errors"]==[],f"ok={data['ok']!r}, errors={data['errors']!r}")
    return dict(ok=True,errors=[],steps=steps)

def cleanup(path):
    process=load(path)
    must(process["clean"] is True and process["leftover"] is False, str(process))
    must(process["reaped"] and not process.get("supervisor_error"),str(process))
    return process

def x11():
    events = [json.loads(line) for line in (run/"instead/x11-diagnostics.jsonl").read_text().splitlines()]
    wm_started = select(events,"openbox_ready","started")
    ready = select(events,"openbox_ready","ready")
    player = select(events,"player_start","started")
    visible = select(events,"window_discovery","ready")
    rendered = select(events,"render_ready","render_ack","title")
    must(wm_started["time_s"] < ready["time_s"] < player["time_s"] < visible["time_s"] < rendered["time_s"], "нарушен порядок событий")
    must(visible["pid"]==player["pid"] and rendered["seq"]>0, "не совпал PID либо нет свежей отрисовки")
    must(not any("diagnostic_delay" in r["kind"] or "observer" in r["kind"] for r in events), "обнаружено диагностическое вмешательство")
    path = run/"instead/failure.jsonl"
    must(not path.exists(), path.read_text() if path.exists() else "")
    return dict(openbox_started=wm_started,openbox_ready=ready,player_start=player,window_discovery=visible,title_render_ack=rendered)

def marker_profile():
    ready=summary["checks"]["x11"]["openbox_ready"]
    wm_started=summary["checks"]["x11"]["openbox_started"]
    marker=Path(ready["startup_marker"])
    home=run/"instead/instead-home"
    must(marker == home/".openbox-started" and marker.resolve(strict=True)==marker and home.resolve(strict=True)==home,
         "маркер вне канонического приватного HOME")
    mode=home.lstat().st_mode
    must(stat.S_ISDIR(mode) and stat.S_IMODE(mode)==0o700, f"HOME mode={oct(mode)}")
    info=marker.lstat()
    must(stat.S_ISREG(info.st_mode) and info.st_size==0 and info.st_uid==os.getuid(), "маркер другого типа, размера или владельца")
    must("--startup" in wm_started["argv"] and shlex.split(wm_started["argv"][wm_started["argv"].index("--startup")+1]) == ["touch","--",str(marker)],
         "команда Openbox не создаёт подтверждённый маркер")
    return dict(home=str(home),home_mode="0700",marker=str(marker),marker_regular=True,marker_bytes=0,marker_mode=oct(stat.S_IMODE(info.st_mode)))

def sdl_openbox():
    logs = run/"logs/nlbnavigator"
    stdout = (logs/"stdout.log").read_text()
    must("Живой Openbox подтвердил EWMH и startup-маркер" in stdout, "нет подтверждения SDL Openbox")
    must("Openbox wait=0" in stdout, "нет штатного ожидания SDL Openbox")
    ewmh = (run/"xprop.txt").read_text()
    matches = re.findall(r"_NET_SUPPORTING_WM_CHECK.*?window id # (0x[0-9a-f]+)",ewmh)
    must(len(matches)==2 and matches[0]==matches[1] and '"Openbox"' in ewmh, "противоречивый EWMH")
    home = logs/"profile"
    marker = home/".openbox-started"
    info = marker.lstat()
    must(home.resolve()==home and stat.S_IMODE(home.lstat().st_mode)==0o700
         and marker.resolve()==marker and stat.S_ISREG(info.st_mode) and info.st_size==0,
         "SDL HOME либо startup-маркер не прошёл проверку")
    return {"home":str(home),"home_mode":"0700","marker":str(marker),"window":matches[0],"marker_bytes":0}

def record_raw_log():
    original = run/"nlbnavigator/runner.log"
    if not original.is_file():
        return {"exists":False}
    payload = original.read_bytes()
    item = {"exists":True, "bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}
    try:
        payload.decode("utf-8")
    except UnicodeDecodeError:
        readable = original.with_name("runner.log.readable.txt")
        with readable.open("x",encoding="utf-8") as file:
            file.write(payload.decode("utf-8","backslashreplace"))
        item["readable"] = readable.name
    return item

def distinct(label_first):
    previous=load(logs/f"{label_first}.verification.json")
    must(str(run) != previous.get("run"), "повторно использован старый корень")
    before=previous.get("checks",{}).get("profile",{})
    if "marker" in before:
        must(summary["checks"]["profile"]["marker"]!=before["marker"], "повторно использован старый маркер")
    old_sdl=previous.get("checks",{}).get("sdl_openbox",{})
    if "marker" in old_sdl and "sdl_openbox" in summary["checks"]:
        must(summary["checks"]["sdl_openbox"]["marker"]!=old_sdl["marker"], "старый SDL marker")
    return True

if not match:
    summary["errors"]["run"] = "smoke.sh не успел выделить каталог"
else:
    route=load(root/"checkout/tests/differential/routes/wolfman-opening.json")
    steps=[step["id"] for step in route["steps"]]
    assert len(steps)==7 and route["id"]=="wolfman-opening"
    tally=run/"exit-codes.tsv"
    raw=[line.split("\t") for line in tally.read_text().splitlines()] if tally.exists() else []
    summary["codes"]={key:int(value) for key,value in raw}
    check("smoke_exit",must,exit_code==0,f"smoke.sh exit={exit_code}")
    check("three_codes",must,raw==[["instead","0"],["nlbnavigator","0"],["compare","0"]],f"exit-codes.tsv={raw!r}")
    check("instead_report",report,run/"instead/route-report.json")
    check("nlbnavigator_report",report,run/"nlbnavigator/route-report.json")
    check("compare_report",report,run/"comparison-report.json",True)
    for key,path in (("instead",run/"logs/instead/process.json"),("nlbnavigator",run/"logs/nlbnavigator/process.json"),
                     ("compare",run/"logs/compare/process.json"),("instead_inner",run/"instead/isolation/process.json")):
        check(f"cleanup_{key}",cleanup,path)
    for key,path in (("instead_tsv",run/"instead/instead-state.tsv"),("nlbnavigator_jsonl",run/"nlbnavigator/state-log.jsonl")):
        check(key,lambda path: path.stat().st_size if path.stat().st_size>0 else must(False, f"пустой файл {path}"),path)
    check("x11",x11)
    check("profile",marker_profile)
    check("sdl_openbox",sdl_openbox)
    check("runner_log",record_raw_log)
    # Для второй попытки нужна отдельная, положительная проверка всех фактически запущенных наблюдателей.
    inner = run/"instead/isolation"
    outer = run/"logs"
    launched = {p.parent.name for p in outer.glob("*/command.json")}
    complete = set(summary["codes"]) == launched and launched >= {"instead","nlbnavigator"}
    expected = {f"cleanup_{name}" for name in launched} | {"cleanup_instead_inner"}
    summary["cleanup_confirmed"] = bool(complete and (inner/"command.json").is_file()
                                        and expected.issubset(summary["checks"]))
    if len(sys.argv)>2:
        check("distinct_run",distinct,sys.argv[2])
summary["checks_passed"]=not summary["errors"]
with (logs/f"{label}.verification.json").open("x",encoding="utf-8") as stream:
    json.dump(summary,stream,ensure_ascii=False,indent=2)
    stream.write("\n")
print(f"{label}: smoke={exit_code}, codes={summary.get('codes')}, очистка={summary.get('cleanup_confirmed')}, проверено={len(summary['checks'])}, ошибок={len(summary['errors'])}")
for key,error in summary["errors"].items():
    print(key,error)
for name,event in summary["checks"].get("x11",{}).items():
    print(name,event["time_s"],{k:event[k] for k in ("seq","startup_marker","window_id") if k in event})
sys.exit(0 if summary["checks_passed"] else 1)
