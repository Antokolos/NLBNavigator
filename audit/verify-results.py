from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
from PIL import Image

root = Path(__file__).resolve().parent
runs = root / "runs"
logs = root / "logs"
repo = root / "checkout"
prefix = root / "prefix-tester"
head = "618c1f30d54d77b75d9b6710dbc0be0ac094e376"
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))
def lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
def locate(label, pattern):
    text = (logs / f"{label}.log").read_text()
    path = Path(re.search(pattern, text, re.M)[1])
    assert path.is_relative_to(runs) and path.resolve() == path
    return path
def good_process(path, expected=0):
    status = read(path)
    assert status["exit"] == expected and status["clean"] is True and status["leftover"] is False, path
    assert not any(status.get(key) for key in ("timed_out", "cancelled", "supervisor_error")), path
    assert status["reaped"], path
    return dict(pid=status["pid"], reaped=status["reaped"], seconds=status["seconds"])
def git(path, *args):
    return subprocess.check_output(["git","--no-optional-locks","-C",str(path),*args],text=True).strip()

entries = lines(logs / "commands.jsonl")
full = {item["test"]:item for item in entries}
required = {"setup-cold", "setup-repeat", "maintenance", "activation", "guards", "negative-probes",
            "build", "ctest", "unit", "lua", "catalog", "matrix-check", "static",
            "inventory-after-setup", "inventory-after-repeat", "inventory-after-maintenance",
            "inventory-final", "inventory-after-retry", "tracked-final"}
assert required <= full.keys()
assert all(full[test]["exit_code"] == 0 for test in required)
negative = lines(logs / "negative-exit-codes.jsonl")
assert len(negative) == 9
assert all(item["exit_code"] == 1 and not item["marker_exists"]
           and not item["run_children"] and item["fixture_unchanged"] for item in negative)
assert "Ran 8 tests" in (logs/"guards.log").read_text()
assert "out of 19" in (logs/"ctest.log").read_text()
unit = (logs/"unit.log").read_text()
assert "Ran 214 tests" in unit and "OK (skipped=18)" in unit
assert "22 routes" in (logs/"catalog.log").read_text()
assert "17" in (logs/"matrix-check.log").read_text()
lua = locate("lua", r"^Lua lifecycle: (.*)$")
assert len((lua/"exit-codes.tsv").read_text().splitlines()) == 11
assert all(line.endswith("\t0") for line in (lua/"exit-codes.tsv").read_text().splitlines())
doctors = {}
for label in ("setup-cold","setup-repeat","maintenance"):
    directory = locate(label,r"^Диагностика: (.*)$")
    command = read(directory/"x11/command.json")
    config = (directory/"x11/session-bus.conf").read_text()
    assert command[0] == "dbus-run-session" and command[3] == "xvfb-run"
    address = re.search(r"<listen>(.*?)</listen>",config)[1]
    assert address.startswith("unix:abstract=")
    with Image.open(directory/"x11.png") as im:
        assert (im.format,im.size) == ("PNG",(1920,1080))
        im.verify()
    with Image.open(directory/"x11.png") as im:
        im.load()
    stdout = (directory/"x11/stdout.log").read_text()
    for phrase in ("Живой Openbox подтвердил EWMH","SDL_Init: x11 и dummy","Openbox wait=0"):
        assert phrase in stdout
    doctors[label] = dict(paths=str(directory.relative_to(root)), private_bus=address,
                          png_sha256=sha(directory/"x11.png"),
                          **good_process(directory/"x11/process.json"))
assert len({item["private_bus"] for item in doctors.values()}) == 3

route = read(repo/"tests/differential/routes/wolfman-opening.json")
ids = [step["id"] for step in route["steps"]]
assert len(ids) == 7
attempts = {}
for label in ("smoke", "smoke-retry"):
    opening = locate(label, r"^Парный smoke: (.*)$")
    exits = {name:int(value) for name,value in (line.split("\t") for line in
             (opening/"exit-codes.tsv").read_text().splitlines())}
    assert exits == {"instead":1,"nlbnavigator":0}
    assert full[label]["exit_code"] == 1
    assert not (opening/"comparison-report.json").exists()
    assert not (opening/"instead/route-report.json").exists()
    report = read(opening/"nlbnavigator/route-report.json")
    assert [step["id"] for step in report["steps"]] == ids
    assert report["ok"] is True and report["errors"] == []
    failure, = lines(opening/"instead/failure.jsonl")
    assert failure["phase"] == "window_discovery" and failure["step"] is None
    raw = lines(opening/"instead/x11-diagnostics.jsonl")
    assert any(row["kind"]=="ready" and row["phase"]=="openbox_ready" for row in raw)
    probes = [row for row in raw if row["kind"]=="command" and row["phase"]=="window_discovery"]
    assert probes and all(row["rc"] == 1 and not row["stdout"] for row in probes)
    player, = [row for row in raw if row["kind"]=="process_exit" and row["name"]=="player"]
    attempts[label] = dict(directory=str(opening.relative_to(root)), codes=exits, compare="not-run",
                           sdl_report=dict(steps=ids,ok=True,errors=[]), failure=failure,
                           probes=len(probes), instead_player_exit=player["rc"],
                           processes={**{name:good_process(opening/f"logs/{name}/process.json",code)
                                         for name,code in exits.items()},
                                      "instead-inner":good_process(opening/"instead/isolation/process.json",1)})
task = Path((logs/"allocate-run.log").read_text().strip())
build = read(task/"build/build-manifest.json")
assert build["head"] == head and sha(task/"build/nlb_sdl") == build["player_sha256"]
marker = read(prefix/"ready.json")
assert build["environment"] == marker["key"]
assert (prefix/"ready.json").read_bytes() == (prefix/"manifest.json").read_bytes()
pins = {}
for book in ("wolfman", "instead-am_i_a_monster_vn", "instead"):
    tree = prefix/"test-data"/book
    status = git(tree,"status","--porcelain")
    submodules = git(tree,"submodule","status","--recursive")
    pins[book] = dict(sha=git(tree,"rev-parse","HEAD"),status=status,submodules=submodules)
    assert pins[book]["sha"] == marker["pins"][book]["commit"]
    assert not status and not any(line.startswith(("-","+","U")) for line in submodules.splitlines())
assert git(repo,"rev-parse","HEAD")==head and not git(repo,"status","--porcelain")
inventory = [sha(root/f"inventory-{label}.jsonl") for label in ("after-setup","after-repeat","after-maintenance","final","after-retry")]
assert len(set(inventory)) == 1
result = dict(head=head, environment_key=marker["key"], pins=pins, doctors=doctors,
              player_sha256=build["player_sha256"], smoke_attempts=attempts,
              lua=str(lua.relative_to(root)), build=str((task/"build").relative_to(root)),
              inventory_sha256=inventory[0],
              exits={test:full[test]["exit_code"] for test in sorted(required)}, negative_count=len(negative),
              verified=True, tester_accepted=False)
print(json.dumps(result,ensure_ascii=False,indent=2))
