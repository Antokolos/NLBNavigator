"""Создаёт временные маршруты приёмки из закреплённых больничных маршрутов."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
repo = root / "checkout"
sys.path.insert(0, str(repo / "tests/differential"))
from check_instead_save_load import continuation
from check_wolfman_save_portion import load, renamed, save, write_route
from run_route import load_route

routes = repo / "tests/differential/routes"
target = root / "specs"
target.mkdir()
doctor = load_route(routes / "wolfman-police-hospital-doctor.json")
hospital = doctor["steps"]
positions = {step["id"]: i for i, step in enumerate(hospital)}
title = hospital[0]
a = positions["hospital-page3"]
b = positions["eat-doctor"]
c = positions["page5-after-doctor"]
choices = positions["hospital-choices"]
corpse_route = load_route(routes / "wolfman-police-hospital-corpse.json")
corpse = next(step for step in corpse_route["steps"] if step["id"] == "eat-corpse")

def expected(step, *, position=True):
    result = dict(step["expect"])
    result["variables"] = {**dict.fromkeys(("barExit", "forestExit", "wolvesTalk", "guardDone"), False),
                           **result.get("variables", {})}
    if not position:
        result = {name: value for name, value in result.items()
                  if name not in ("portion_index", "instead_portion_index")}
    return result

hints = {}
def plan(name, steps, *, seed=None, source=doctor, commands=(), expected_exit=0):
    # load_route уже развернул префикс всех исходных маршрутов.
    source = {key: value for key, value in source.items() if key != "prefix"}
    path = write_route(target, name, source, steps)
    hints[name] = dict(route=path.name, seed=seed, expected=list(commands),
                       exit=expected_exit)

a_expect = expected(hospital[a])
plan("baseline", hospital[:c + 1])
cycles = hospital[:a + 1] + [save(expect=expected(hospital[a], position=False))]
cycles += continuation(hospital[a + 1:b + 1], "baseline")
for i in range(1, 4):
    cycles += [load(f"load-a-{i}", expect=a_expect)]
    cycles += continuation(hospital[a + 1:b + 1], f"cycle-{i}")
plan("cycles", cycles, commands=("save", "load", "load", "load"))
plan("a0-write", hospital[:a + 1] + [save(expect=expected(hospital[a], position=False))], commands=("save",))
plan("a0-restart", [title, load(expect=a_expect), *continuation(hospital[a+1:b+1], "replay")],
     seed="a0-write", commands=("load",))

for name, point in (("a1", "hospital-page3-last"), ("b2", "doctor-page4-portion-2"),
                    ("b3", "doctor-page4-portion-3")):
    index = positions[point]
    tail = hospital[index + 1:(b if name == "a1" else c) + 1]
    replay = continuation(tail, "replay")
    plan(name + "-roundtrip", hospital[:index + 1] +
         [save(expect=expected(hospital[index], position=False))] + continuation(tail, "before-load") +
         [load(expect=expected(hospital[index]))] + replay, commands=("save", "load"))
    plan(name + "-restart", [title, load(expect=expected(hospital[index])), *replay],
         seed=name + "-roundtrip", commands=("load",))

plan("missing-slot", [title, load("load-missing")], expected_exit=1)
plan("resave", [title, load(expect=a_expect),
                save("resave-a", expect=expected(hospital[a], position=False))],
     seed="a0-write", commands=("load", "save"))

panel = hospital[choices]
panel_expect = expected(panel)
panel_expect.update(portion_index=1, instead_portion_index=1, portion_count=2, instead_portion_count=2)
panel_save = {key: value for key, value in panel_expect.items()
              if key not in ("portion_index", "instead_portion_index")}
plan("choices-live", hospital[:choices+1] +
     [save("save-choices", expect=panel_save), renamed(hospital[b], "leave-for-doctor"),
      load("load-choices", expect=panel_expect), save("resave-choices", expect=panel_save)],
     commands=("save", "load", "save"))
for label, next_step in (("doctor", hospital[b]), ("corpse", corpse)):
    plan("choices-restart-" + label, [title, load("load-choices", expect=panel_expect),
                                      renamed(next_step, "choose-" + label)],
         seed="choices-live", commands=("load",))
plan("corpse-baseline", hospital[:choices + 1] + [corpse])

ending = load_route(routes / "wolfman-forest-wolfiness-one-rowan-ending34.json")
reading, terminal = ending["steps"][-2:]
during = dict(reading["expect"], instead_screen_kind="page", portion_index=0,
              instead_portion_index=0, portion_count=3, instead_portion_count=3)
during_save = {key: value for key, value in during.items()
               if key not in ("portion_index", "instead_portion_index")}
plan("ending", ending["steps"][:-1] +
     [save("save-ending", expect=during_save), renamed(terminal, "first-finish"),
      load("load-ending", expect=during), renamed(terminal, "second-finish")],
     source=ending, commands=("save", "load"))
(target / "plan.json").write_text(json.dumps(hints, ensure_ascii=False, indent=2) + "\n")
