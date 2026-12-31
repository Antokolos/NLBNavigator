"""Строгая сверка состояний и подтверждений save/load Wolfman."""
import json
import math
import re
from pathlib import Path, PurePosixPath

from run_route import (CHOICE_LINK, TRACE_VARIABLES, file_sha256, normalize_story_text, paragraphs_text,
                       read_instead_trace, read_state_log, semantic_state,
                       variable_text)
from run_route import INSTEAD_TRACE_COLUMNS as TRACE_COLUMNS
from wolfman_save_load_cases import (HERE, A, A0, A1, B, B0, B1, B2, B3, CHOICES, CORPSE, ENDING,
                                    NEXT, OPTIONS, PAGE5, READING, TITLE)

SDL, INSTEAD = "nlbnavigator", "instead"
ENGINES = (SDL, INSTEAD)
SDL_HOME_SLOT = ".nlbnavigator/wolfman.saves/slot1.sav"
SLOTS = {SDL: Path("nlbnavigator-home") / SDL_HOME_SLOT,
         INSTEAD: Path("instead-appdata/saves/instead-game-overlay/save9")}
MISSING = "load-missing"
EXPECTED_INSTEAD_ERRORS = {
    f"{MISSING}: отсутствует Lua state trace для контрольной точки",
    f"{MISSING}: нет свежей записи команды load для save9 — выполнение не подтверждено",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def raw_rows(output, engine):
    if engine == SDL:
        rows = read_state_log(output / "state-log.jsonl")
        require(bool(rows), "Пустой SDL state-log")
        for index, row in enumerate(rows):
            require(row["schema"] == 1 and row["index"] == index and type(row["ok"]) is bool
                    and isinstance(row["command"], str), f"SDL state-log: неверная запись {index}")
        return rows

    path = output / "instead-state.tsv"
    content = path.read_text(encoding="utf-8")
    header, _, _ = content.partition("\n")
    base_header = "# " + "\t".join(TRACE_COLUMNS)
    has_variables = header == base_header + "\tvariables"
    require(header == base_header or has_variables, "TSV: неверный заголовок")
    lines = content.splitlines()[1:]
    require(content.endswith("\n") and bool(lines), "Неполная TSV-трасса")
    end_screen_column = len(TRACE_COLUMNS) - 1
    columns = len(TRACE_COLUMNS) + int(has_variables)
    for line in lines:
        fields = line.split("\t")
        require(len(fields) == columns and fields[1] in ("fmt", "scene", "event", "inventory")
                and fields[11].isdigit() and fields[12].isdigit()
                and fields[13] in ("true", "false") and fields[end_screen_column] in ("true", "false"),
                "Повреждённая строка TSV")
    rows = read_instead_trace(path)
    # В новом overlay трасса пишет каждую запись и начинает с 1.
    # Общий раннер по-прежнему допускает произвольный строго возрастающий seq.
    require(len(rows) == len(lines) and all(row["seq"] == i for i, row in enumerate(rows, 1)),
            "TSV: повреждены строки или нарушена непрерывность seq")
    if has_variables:
        require(all(type(value) in (bool, int, float, str) and (type(value) is not float or math.isfinite(value))
                    for row in rows for value in row["variables"].values()),
                "TSV: некорректные значения variables")
    return rows


def clean_text(value):
    return normalize_story_text(value).rstrip("\n")


def projection(row, engine):
    if engine == SDL:
        model, portion = row["model"], row["portion"]
        raw_screen, finished = row["screen"], row["finished"]
        require(type(finished) is bool and model["finished"] is finished,
                "Несогласованный finished в SDL")
        require(raw_screen != "finished" or finished, "Экран конца без finished в SDL")
        terminal = raw_screen == "finished"
        page, background = row["pageId"], model["pageImage"]["file"]
        index, count, more = (portion[field] for field in ("index", "count", "more"))
        variables = {key: variable_text(row["variables"][key]) for key in TRACE_VARIABLES}
        model_choices = tuple((clean_text(choice["text"]), choice["enabled"]) for choice in model["choices"])
        visible = tuple(label for label, enabled in model_choices if enabled) if raw_screen == "choices" \
                  else clean_text(paragraphs_text(portion["visible"]))
    else:
        raw_screen, terminal = row["screen_kind"], row["end_screen"]
        require(not terminal or raw_screen == "choices", "Конец INSTEAD без терминального choices")
        finished, model_choices = None, None
        page, background = row["page_id"], row["background"].removeprefix("images/")
        index, count, more = (row[field] for field in ("portion_index", "portion_count", "more"))
        variables = {key: row[key] for key in TRACE_VARIABLES}
        visible = tuple(clean_text(label) for _, label in CHOICE_LINK.findall(row["rendered"])) \
                  if raw_screen == "choices" else clean_text(row["rendered"])
    require(raw_screen in ("page", "choices", "finished") and page and background
            and type(more) is bool and type(index) is int and type(count) is int
            and 0 <= index < max(1, count) and count >= 0
            and all(value in ("true", "false") for value in list(variables.values())[2:])
            and all(re.fullmatch(r"-?\d+", value) for value in list(variables.values())[:2]),
            f"Неполная или некорректная сцена {engine}")
    suffix = PurePosixPath(background).suffix.lower()
    if suffix in (".png", ".jpg", ".jpeg"):
        background = str(PurePosixPath(background).with_suffix(""))
    return dict(page=page, screen="end" if terminal else raw_screen, visible=visible,
                index=index, count=count, more=more, variables=variables, background=background,
                finished=finished, model_choices=model_choices)


def equal(left, right, label, *, paired=False):
    ignored = {"finished", "model_choices"} if paired else set()
    if paired and left["screen"] == right["screen"] == "end":
        ignored.add("visible")
    diff = {key: [left[key], right[key]] for key in left if key not in ignored and left[key] != right[key]}
    require(not diff, f"{label}: {diff}")


def matching_report(output, phase, engine, expected_ok):
    report = json.loads((output / "route-report.json").read_text(encoding="utf-8"))
    require(report["ok"] is expected_ok, f"{engine}: неверный вердикт отчёта")
    require(report["runtime"] == engine and report["metadata"]["route_id"] == phase.route["id"],
            f"{engine}: отчёт другого движка или маршрута")
    if expected_ok:
        require(report["errors"] == [], f"{engine}: ошибки строгого отчёта")
    if engine == INSTEAD:
        require(report["process"]["exit_code"] == 0 and report["process"]["pid"] > 0,
                "INSTEAD не завершился штатно")
    return report


def checkpoints(phase, engine, rows, report):
    identity = "index" if engine == SDL else "seq"
    raw = {row[identity]: row for row in rows}
    found = {}
    for record in report["state_records"]:
        name = record["step_id"]
        require(name not in found, f"Повторная контрольная точка {name}")
        primary = raw[record[identity]]
        require(all(record[key] == value for key, value in primary.items()),
                f"{name}: снимок отчёта расходится с первичной записью")
        found[name] = record
    require(list(found) == [step["id"] for step in phase.route["steps"]],
            f"{engine}: неполный список контрольных точек")
    return found


def instead_slot_events(rows, output):
    events = []
    autosave = output / SLOTS[INSTEAD].with_name("autosave")
    expected = str(output / SLOTS[INSTEAD])
    for row in rows:
        verb, _, path = row["command"].partition(" ")
        if row["kind"] not in ("scene", "event") or verb not in ("save", "load"):
            continue
        if verb == "save" and path == str(autosave):
            continue
        require(path == expected, f"Неожиданный слот INSTEAD: {verb} {path}")
        events.append((verb, row))
    return events


def slot_events(phase, output, engine, rows, checkpoints_by_id):
    expected = [verb for _, verb in phase.commands]
    if engine == SDL:
        keys = {"key:f5": "save", "key:f9": "load"}
        menus = {"Сохранить в слот 1": "save", "Загрузить слот 1": "load"}
        events = [(keys[first["command"]], second) for first, second in zip(rows, rows[1:])
                  if first["command"] in keys and second["command"] == "menu:1"]
        require(all(row["ok"] for row in rows), "Неуспешная команда в положительном SDL-прогоне")
        require(sum(row["command"] in keys for row in rows) == len(events)
                and sum(row["command"].startswith("menu:") for row in rows) == len(events),
                "SDL: обнаружена команда другого слота или неподтверждённый ввод")
        log = (output / "playthrough.log").read_text(encoding="utf-8")
        require(all(log.count(text) == expected.count(verb) for text, verb in menus.items()),
                "SDL: журнал прохождения не подтверждает команды слота 1")
    else:
        events = instead_slot_events(rows, output)
    require([verb for verb, _ in events] == expected, f"{engine}: не совпали команды слота")
    steps = list(checkpoints_by_id)
    receipts = {}
    for (name, verb), (_, row) in zip(phase.commands, events):
        current = checkpoints_by_id[name]
        step = steps.index(name)
        identity = "index" if engine == SDL else "seq"
        previous = checkpoints_by_id[steps[step - 1]]
        require(row[identity] > previous[identity], f"{name}: старая команда слота")
        if step + 1 < len(steps):
            # Save INSTEAD может взять текст непосредственно из предыдущей load-сцены.
            require(row[identity] <= checkpoints_by_id[steps[step + 1]][identity],
                    f"{name}: команда слота относится к более позднему шагу")
        if engine == SDL:
            require(row["index"] < current["index"], f"{name}: нет команды перед снимком")
            observed = projection(row, engine)
        elif verb == "load":
            require(current["kind"] == "scene" and current["seq"] >= row["seq"] and current["rendered"],
                    f"{name}: нет свежей сцены с текстом после load")
            observed = projection(current, engine)
        else:
            fresh = next((item for item in rows if item["kind"] == "scene" and item["seq"] >= row["seq"]), None)
            require(fresh is not None and semantic_state(fresh) is not None
                    and semantic_state(fresh) == semantic_state(previous) == semantic_state(current),
                    f"{name}: не подтверждена неизменная свежая сцена после save")
            observed = projection(fresh, engine)
            if not fresh["rendered"]:
                require(current["rendered"], f"{name}: отсутствует ранее видимый текст")
                observed["visible"] = projection(current, engine)["visible"]
        equal(observed, projection(current, engine), f"{engine}/{name}/сразу-после-команды")
        receipts[name] = {"verb": verb, identity: row[identity], "command": row["command"],
                          "state": observed}
    return receipts


def absolute(scene, point, engine):
    """Опорные значения из закреплённых маршрутов и независимой приёмки."""
    hospital = {
        "title": (TITLE, "page", 0, 0, False, "title", 0, 0),
        A0: (A, "page", 0, 2, True, "3", 0, 2),
        A1: (A, "page", 1, 2, False, "3", 0, 2),
        CHOICES: (A, "choices", 1, 2, False, "3", 0, 2),
        B0: (B, "page", 0, 4, True, "4", 1, 3),
        B1: (B, "page", 1, 4, True, "4", 1, 3),
        B2: (B, "page", 2, 4, True, "4", 1, 3),
        B3: (B, "page", 3, 4, False, "4", 1, 3),
        NEXT: (PAGE5, "page", 0, 6, True, "5", 1, 3),
        "eat-corpse": (CORPSE, "page", 0, 2, True, "3", 0, 2),
    }
    ending = point == READING or point.endswith("-end-screen")
    if ending:
        terminal = point != READING
        page, screen, index, count, more, background, wolfiness, hp = (
            ENDING, "end" if terminal else "page", 2 if terminal else 0, 3, not terminal, "34", 1, 4)
    else:
        page, screen, index, count, more, background, wolfiness, hp = hospital[point]
    flags = ("true", "true", "false", "false") if ending else ("false",) * 4
    variables = dict(zip(TRACE_VARIABLES, (str(wolfiness), str(hp), *flags)))
    expected = dict(page=page, screen=screen, index=index, count=count, more=more,
                    background=background, variables=variables)
    actual = {key: scene[key] for key in expected}
    require(actual == expected, f"{engine}/{point}: {actual}, ожидалось {expected}")
    require(engine != SDL or scene["finished"] is ending, f"{point}: неверный finished")
    if screen == "choices":
        require(scene["visible"] == OPTIONS, f"{point}: неверные видимые варианты")
    elif screen == "page" and point != "title":
        require(bool(scene["visible"]), f"{point}: пропал видимый текст")


def first_branch(phase, engine, rows, receipt):
    if phase.first_choice is None:
        return
    number = phase.first_choice
    if engine == SDL:
        actions = [row["command"] for row in rows if row["index"] > receipt["index"]
                   and not row["command"].startswith(("settle:", "shot:"))]
        require(actions == [f"clickchoice:{number}"], f"SDL: первое сюжетное действие {actions}")
    else:
        actions = [row["command"] for row in rows if row["seq"] > receipt["seq"] and row["kind"] == "scene"
                   and row["command"].startswith(("act ", "click ", "go ", "user_kbd", "user_click"))]
        require(len(actions) == 1 and re.fullmatch(fr"act 0*{number + 1}", actions[0]),
                f"INSTEAD: первое сюжетное действие {actions}")


def prove_missing_step(phase, output, rows, report, route, stdout, input_log):
    metadata = report["metadata"]
    require(json.loads(route.read_text(encoding="utf-8")) == phase.route
            and metadata["route_sha256"] == file_sha256(route)
            and metadata["runner_sha256"] == file_sha256(HERE / "run_route.py")
            and metadata["appdata"] == str(output / "instead-appdata"),
            "D5a: отчёт не относится к запущенному маршруту и профилю")
    steps = phase.route["steps"]
    names = [step["id"] for step in steps]
    receipts = report["steps"]
    require([step["id"] for step in receipts] == names
            and all(step["screenshot"] == str(output / source["screenshot"])
                    and (output / source["screenshot"]).stat().st_size > 0
                    for step, source in zip(receipts, steps)),
            "D5a: отчёт не подтверждает выполнение обоих шагов")
    records = report["state_records"]
    require(len(records) == 1 and records[0]["step_id"] == names[0]
            and receipts[0]["state_trace"] == records[0] and receipts[1]["state_trace"] is None,
            "D5a: неверные наблюдения в отчёте")
    primary = rows[records[0]["seq"] - 1]
    require(primary["kind"] == "scene" and all(records[0][key] == value for key, value in primary.items()),
            "D5a: контроль титула отсутствует в первичной трассе")
    progress = json.loads((output / "progress.json").read_text(encoding="utf-8"))
    require(progress["runtime"] == INSTEAD and progress["completed_steps"] == names
            and progress["total_steps"] == len(steps) and progress["state_records"] == records
            and progress["trace_errors"] == [
                f"{MISSING}: нет свежей записи команды load для save9 — выполнение не подтверждено"],
            "D5a: progress не подтверждает выполненный load-missing")
    events = [line for line in stdout.read_text(encoding="utf-8").splitlines()
              if line.startswith(("[INSTEAD] starting step ", "[INSTEAD] completed "))]
    require(len(events) == 4 and all(
        events[i].startswith(prefix) for i, prefix in enumerate((
            "[INSTEAD] starting step 1/2: title", "[INSTEAD] completed 1/2: title (",
            f"[INSTEAD] starting step 2/2: {MISSING}", f"[INSTEAD] completed 2/2: {MISSING} (")))
        and events[0].endswith(": title") and events[2].endswith(": " + MISSING),
        "D5a: stdout не подтверждает начало и завершение load-missing")

    actions = [json.loads(line) for line in input_log.read_text(encoding="utf-8").splitlines()]
    require(len(actions) >= 5 and all(item["exit"] == 0 for item in actions[-5:])
            and all(item["exit"] in (0, 1) for item in actions[:-5])
            and bool(actions[0]["display"]) and len({item["display"] for item in actions}) == 1,
            "D5a: отправка F9 через X11 не подтверждена")
    search, focus, focused, down, up = actions[-5:]
    expected_search = ["search", "--onlyvisible", "--pid", str(report["process"]["pid"])]
    require(all(item["argv"] == expected_search for item in actions[:-4])
            and len(focus["argv"]) == 3 and focus["argv"][:2] == ["windowfocus", "--sync"]
            and focus["argv"][2] in search["stdout"].splitlines()
            and focused["argv"] == ["getwindowfocus", "-f"]
            and focused["stdout"].strip() == focus["argv"][2]
            and down["argv"] == ["keydown", "--delay", "0", "F9"]
            and up["argv"] == ["keyup", "--delay", "0", "F9"],
            "D5a: неверное окно или последовательность отправки F9")
    return {"verb": "load-attempt", "step": MISSING, "x11": actions[-4:],
            "route_sha256": metadata["route_sha256"], "game_delivery": "unobserved"}


def reject_missing(phase, output, engine, rows, runner_stderr, *, route=None, stdout=None, input_log=None):
    slot = output / SLOTS[engine]
    require(not slot.exists() and not slot.is_symlink(), f"{engine}: пустой слот появился после отказа")
    evidence = {}
    if engine == SDL:
        shots = phase.route["steps"]
        expected = [
            ("", True), (f"settle:{shots[0]['settle_ms']}", True),
            (f"shot:{output / shots[0]['screenshot']}", True),
            ("key:f9", True), ("menu:1", False), (f"settle:{shots[1]['settle_ms']}", True),
            (f"shot:{output / shots[1]['screenshot']}", True),
        ]
        require([(row["command"], row["ok"]) for row in rows] == expected, "SDL: посторонний отказ")
        require(runner_stderr.strip() == f"[ERROR] nlb_sdl: {MISSING}: не выполнено: menu:1",
                "SDL: посторонняя ошибка раннера")
        require((output / "runner.log").read_text(encoding="utf-8").splitlines().count(
            "[НЕ ВЫПОЛНЕНО] menu:1") == 1, "SDL: нет точного отказа menu:1")
        candidates = rows
    else:
        report = matching_report(output, phase, engine, False)
        require(len(report["errors"]) == len(EXPECTED_INSTEAD_ERRORS)
                and set(report["errors"]) == EXPECTED_INSTEAD_ERRORS, "INSTEAD: посторонняя ошибка")
        require(runner_stderr.strip() == "[ERROR] Проверка INSTEAD не прошла: " + "; ".join(report["errors"]),
                "INSTEAD: посторонняя ошибка на stderr")
        require(not instead_slot_events(rows, output), "INSTEAD: загрузка отсутствующего слота")
        require(route is not None and stdout is not None and input_log is not None,
                "D5a: отсутствует доказательство исполнения маршрута")
        evidence[MISSING] = prove_missing_step(phase, output, rows, report, route, stdout, input_log)
        candidates = [row for row in rows if row["kind"] == "scene"]
    require(bool(candidates), f"{engine}: отказ без наблюдаемой сцены")
    start = projection(candidates[0], engine)
    absolute(start, "title", engine)
    for row in candidates:
        # Autosave INSTEAD на титуле может дать пустой rendered; его структурное состояние наблюдаемо.
        equal(projection(row, engine), start, f"{engine}: изменился титул после отказа")
    return {"title": start}, evidence


def prove_without_saves(output, engine, rows):
    if engine == INSTEAD:
        appdata = output / "instead-appdata"
        values = re.findall(r"(?m)^\s*autosave\s*=\s*(\S+)\s*$",
                            (appdata / "insteadrc").read_text(encoding="utf-8"))
        require(values == ["0"], "D1: нет действительного autosave = 0")
        root = output / "instead-appdata/saves"
        allowed = {Path("instead-game-overlay") / name for name in ("config.ini", "prefs")}
    else:
        root = output / SLOTS[SDL].parent
        allowed = set()
    saves = [str(path.relative_to(root)) for path in root.rglob("*")
             if path.is_symlink() or (not path.is_dir() and path.relative_to(root) not in allowed)]
    commands = [row["command"] for row in rows
                if row["command"].partition(" ")[0] in ("save", "load", "key:f5", "key:f9")]
    require(not saves and not commands, f"D1: появились записи сохранений: {saves}, {commands}")


def prove_sdl_slot(data, expected):
    lines = data.decode("utf-8").splitlines()
    require(bool(lines) and lines[0] == "NLBNAVIGATOR-SAVE\t1", "SDL: неверная версия слота")
    for name, value in (("page", expected["page"]), ("ui\tvn.portion", expected["index"]),
                        ("ui\tvn.screen", expected["screen"])):
        matches = [line for line in lines if line.startswith(name + "\t")]
        require(matches == [f"{name}\t{value}"], f"SDL: слот не содержит подтверждённое {name}")


def verify_phase(phase, engine, output, code, runner_stderr, **execution_evidence):
    expected = 1 if phase.empty_slot else 0
    require(code == expected, f"{engine}: раннер {code}, ожидался {expected}")
    rows = raw_rows(output, engine)
    if phase.empty_slot:
        return reject_missing(phase, output, engine, rows, runner_stderr, **execution_evidence)
    report = matching_report(output, phase, engine, True)
    records = checkpoints(phase, engine, rows, report)
    receipts = slot_events(phase, output, engine, rows, records)
    targets = {step for step, _, _ in phase.comparisons}
    states = {name: projection(row, engine) for name, row in records.items() if name in targets}
    states["title"] = projection(records[phase.route["steps"][0]["id"]], engine)
    absolute(states["title"], "title", engine)
    if phase.without_saves:
        prove_without_saves(output, engine, rows)
        for step, _, _ in phase.comparisons:
            absolute(states[step], step, engine)
    if phase.name == "corpse-baseline":
        absolute(states["eat-corpse"], "eat-corpse", engine)
    if phase.first_choice is not None:
        first_branch(phase, engine, rows, receipts["load-choices"])
    if phase.name == "ending":
        for step in (READING, "save-ending", "load-ending"):
            absolute(states[step], READING, engine)
        for step in states.keys() - {READING, "title", "save-ending", "load-ending"}:
            absolute(states[step], step, engine)
    return states, receipts


def compare_phase(phase, results, reference):
    for step, source, baseline in phase.comparisons:
        left, right = (results[engine][step] for engine in ENGINES)
        equal(left, right, f"{phase.name}/{step}/пара", paired=True)
        if source:
            for engine in ENGINES:
                original = results if source == phase.name else reference[source]
                equal(results[engine][step], original[engine][baseline],
                      f"{phase.name}/{step}/{engine}/baseline")
