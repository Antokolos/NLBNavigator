"""Фазы парной регрессии Wolfman поверх штатных сюжетных маршрутов."""
import copy
import json
from dataclasses import dataclass
from graphlib import TopologicalSorter
from pathlib import Path

from run_route import load_route

HERE = Path(__file__).resolve().parent
A0 = "hospital-page3"
A1 = "hospital-page3-last"
CHOICES = "hospital-choices"
B0 = "eat-doctor"
B1 = "doctor-page4-portion-1"
B2 = "doctor-page4-portion-2"
B3 = "doctor-page4-portion-3"
NEXT = "page5-after-doctor"
READING = "page31-to-ending34"
OPTIONS = ("Съесть врача", "Съесть труп")
TITLE = "f7cb8bed-47a9-4ce2-b713-c9b53571c93f"
A = "8c1fa8c6-8027-43c8-8d8b-0bf454d5e717"
B = "d937c5c1-766c-4581-a03e-736560b0cc8f"
CORPSE = "a2b6a777-a95c-4518-8623-ec797a483c46"
PAGE5 = "c28ae684-785a-4442-8756-8f5a7e9fb0c1"
ENDING = "9a78cd0b-cc2b-4c46-bf73-e807ed71189c"


@dataclass(frozen=True)
class Phase:
    name: str
    route: dict
    comparisons: tuple = ()
    commands: tuple = ()
    seed: str | None = None
    without_saves: bool = False
    empty_slot: bool = False
    first_choice: int | None = None

    def dependencies(self):
        values = {phase for _, phase, _ in self.comparisons if phase and phase != self.name}
        if self.seed:
            values.add(self.seed)
        return values


def ordered_phases(phases):
    by_name = {phase.name: phase for phase in phases}
    if len(by_name) != len(phases):
        raise ValueError("Повторяется ID фазы")
    graph = {}
    for phase in phases:
        deps = phase.dependencies()
        if unknown := deps - by_name.keys():
            raise ValueError(f"{phase.name}: неизвестные зависимости {sorted(unknown)}")
        if phase.seed and not any(verb == "save" for _, verb in by_name[phase.seed].commands):
            raise ValueError(f"{phase.name}: источник слота не записывает сохранение")
        graph[phase.name] = sorted(deps)
    names = tuple(TopologicalSorter(graph).static_order())
    for phase in phases:
        ids = {step["id"] for step in phase.route["steps"]}
        expected = [(step, verb) for step, verb in phase.commands]
        actual = [(step["id"], step["action"]["nlbnavigator"], step["action"]["instead"])
                  for step in phase.route["steps"] if step["action"]["type"] == "menu"]
        if phase.empty_slot:
            expected = [("load-missing", "load")]
        planned = [(step, action["nlbnavigator"], action["instead"])
                   for step, verb in expected for action in (menu(step, verb)["action"],)]
        if actual != planned or (phase.empty_slot and (phase.seed or phase.commands)):
            raise ValueError(f"{phase.name}: действия меню не совпадают с декларацией фазы")
        for step, baseline, checkpoint in phase.comparisons:
            if step not in ids or (baseline and checkpoint not in
                                   {item["id"] for item in by_name[baseline].route["steps"]}):
                raise ValueError(f"{phase.name}: неизвестная контрольная точка {step}/{checkpoint}")
    return [by_name[name] for name in names]


def menu(name, verb, expect=None):
    keys = {"save": ("f5", "F8"), "load": ("f9", "F9")}
    left, right = keys[verb]
    return {"id": name, "screenshot": f"{name}.png",
            "settle_ms": 1200 if verb == "save" else 2500,
            "action": {"type": "menu", "nlbnavigator": [left, 1], "instead": [{"key": right}]},
            "expect": copy.deepcopy(expect or {})}


def replay(steps, prefix, previous):
    result = []
    for step in steps:
        new = copy.deepcopy(step)
        new["id"] = prefix + step["id"]
        new["screenshot"] = new["id"] + ".png"
        if "visual_change_from" in new:
            new["visual_change_from"] = previous
        result.append(new)
        previous = new["id"]
    return result


def scene_expect(step, advancing=True):
    expected = copy.deepcopy(step["expect"])
    if not advancing:
        for field in ("portion_index", "instead_portion_index"):
            expected.pop(field, None)
    return expected


def build_phases():
    routes = HERE / "routes"
    hospital = load_route(routes / "wolfman-police-hospital-doctor.json")
    corpse = load_route(routes / "wolfman-police-hospital-corpse.json")
    ending = load_route(routes / "wolfman-forest-wolfiness-one-rowan-ending34.json")
    steps = hospital["steps"]
    position = {step["id"]: index for index, step in enumerate(steps)}
    title = steps[0]
    a, b, end = (position[name] for name in (A0, B0, NEXT))
    through_a = steps[:a + 1]
    to_b = steps[a + 1:b + 1]
    corpse_choice = next(step for step in corpse["steps"] if step["id"] == "eat-corpse")
    panel = copy.deepcopy(steps[position[CHOICES]])
    panel["expect"].update(portion_count=2, instead_portion_count=2,
                           portion_index=1, instead_portion_index=1)

    phases = []

    def add(name, phase_steps, checks=(), *, commands=(), source=hospital, **options):
        route = {key: value for key, value in source.items() if key not in ("prefix", "prefix_chain")}
        route = dict(route, id=f"wolfman-paired-save-load-{name}", steps=phase_steps)
        phases.append(Phase(name, copy.deepcopy(route), tuple(checks), tuple(commands), **options))

    def baseline(*items):
        return [(step, "baseline", reference) for step, reference in items]

    def paired(*items):
        return [(step, None, None) for step in items]

    def again(segment, prefix):
        return baseline(*[(prefix + step["id"], step["id"]) for step in segment])

    expect_a = steps[a]["expect"]
    add("baseline", steps[:end + 1],
        paired(A0, A1, CHOICES, B0, B1, B2, B3, NEXT), without_saves=True)
    add("corpse-baseline", steps[:position[CHOICES] + 1] + [corpse_choice],
        paired("eat-corpse"))

    cycles = through_a + [menu("save-a", "save", scene_expect(steps[a], False))]
    cycles += replay(to_b, "before-", "save-a")
    checks = baseline(("save-a", A0)) + again(to_b, "before-")
    commands = [("save-a", "save")]
    for index in range(1, 4):
        load = f"load-a-{index}"
        prefix = f"cycle-{index}-"
        cycles += [menu(load, "load", expect_a)] + replay(to_b, prefix, load)
        checks += baseline((load, A0)) + again(to_b, prefix)
        commands.append((load, "load"))
    add("cycles", cycles, checks, commands=commands)
    add("a0-write", through_a + [menu("save-a", "save", scene_expect(steps[a], False))],
        baseline(("save-a", A0)), commands=(("save-a", "save"),))
    add("a0-restart", [title, menu("load-a", "load", expect_a)] + replay(to_b, "replay-", "load-a"),
        baseline(("load-a", A0)) + again(to_b, "replay-"), commands=(("load-a", "load"),),
        seed="a0-write")

    for name, point in (("a1", A1), ("b2", B2), ("b3", B3)):
        index = position[point]
        segment = steps[index + 1:(b if point == A1 else end) + 1]
        save = menu("save-a", "save", scene_expect(steps[index], False))
        load = menu("load-a", "load", steps[index]["expect"])
        before = replay(segment, "before-load-", save["id"])
        after = replay(segment, "replay-", load["id"])
        checks = baseline(("load-a", point)) + again(segment, "replay-")
        add(f"{name}-roundtrip", steps[:index + 1] + [save] + before + [load] + after,
            baseline(("save-a", point)) + again(segment, "before-load-") + checks,
            commands=(("save-a", "save"), ("load-a", "load")))
        add(f"{name}-restart", [title, load] + after, checks, commands=(("load-a", "load"),),
            seed=f"{name}-roundtrip")

    add("missing-slot", [title, menu("load-missing", "load")],
        baseline(("title", "title")), empty_slot=True)
    add("resave", [title, menu("load-a", "load", expect_a),
                   menu("resave-a", "save", scene_expect(steps[a], False))],
        baseline(("load-a", A0), ("resave-a", A0)), commands=(("load-a", "load"), ("resave-a", "save")),
        seed="a0-write")

    save_panel = scene_expect(panel, False)
    load_panel = menu("load-choices", "load", panel["expect"])
    leave = replay([steps[b]], "leave-", "save-choices")
    add("choices-live", steps[:position[CHOICES] + 1] +
        [menu("save-choices", "save", save_panel)] + leave +
        [load_panel, menu("resave-choices", "save", save_panel)],
        baseline(("save-choices", CHOICES), (leave[0]["id"], B0),
                 ("load-choices", CHOICES), ("resave-choices", CHOICES)),
        commands=(("save-choices", "save"), ("load-choices", "load"), ("resave-choices", "save")))
    for index, name, selected, reference in ((0, "doctor", steps[b], "baseline"),
                                              (1, "corpse", corpse_choice, "corpse-baseline")):
        choice = replay([selected], "choose-", "load-choices")[0]
        add(f"choices-restart-{name}", [title, load_panel, choice],
            baseline(("load-choices", CHOICES)) + [(choice["id"], reference, selected["id"])],
            commands=(("load-choices", "load"),), seed="choices-live", first_choice=index)

    reading, terminal = ending["steps"][-2:]
    during = dict(reading["expect"], instead_screen_kind="page", portion_index=0,
                  instead_portion_index=0, portion_count=3, instead_portion_count=3)
    during_save = scene_expect({"expect": during}, False)
    first = replay([terminal], "first-", "save-ending")[0]
    second = replay([terminal], "second-", "load-ending")[0]
    add("ending", ending["steps"][:-1] +
        [menu("save-ending", "save", during_save), first, menu("load-ending", "load", during), second],
        paired(READING, first["id"]) + [
            ("save-ending", "ending", READING), ("load-ending", "ending", READING),
            (second["id"], "ending", first["id"])],
        commands=(("save-ending", "save"), ("load-ending", "load")), source=ending)
    return ordered_phases(phases)


def write_routes(phases, directory):
    directory.mkdir()
    for phase in phases:
        path = directory / f"{phase.name}.json"
        path.write_text(json.dumps(phase.route, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        load_route(path)
