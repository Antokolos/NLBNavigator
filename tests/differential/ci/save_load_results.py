#!/usr/bin/env python3
"""Упаковка и независимая проверка переносимых доказательств Wolfman D1–D5."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from check_wolfman_paired_save_load import PINS, REPO, verify_comparator  # noqa: E402
from ci.check_xvfb_transport import EXIT as PREFLIGHT_EXIT, verify_transport  # noqa: E402
from save_load_semantics import (ENGINES, EXPECTED_INSTEAD_ERRORS, INSTEAD, MISSING, SDL,  # noqa: E402
                                SDL_HOME_SLOT, SLOTS, absolute, checkpoints, compare_phase, equal,
                                first_branch, instead_slot_events, matching_report, projection,
                                prove_sdl_slot, prove_without_saves, raw_rows, require, slot_events)
from wolfman_save_load_cases import READING, build_phases  # noqa: E402

MANIFEST = "evidence-manifest.json"
SUMMARY = "save-load-summary.json"
PROCESS_FILES = ("command.json", "process.json", "stdout.log", "stderr.log", "supervisor.log")
TRACE = {SDL: "state-log.jsonl", INSTEAD: "instead-state.tsv"}
LAUNCH_FILES = ("environment.log", "command.json", "exit-code.txt", "stdout.log", "stderr.log")
PROVISION_LOGS = ("provision.log", "data.log")
PREFLIGHT = Path("launch/xvfb-transport")
PREFLIGHT_FILES = (*PROCESS_FILES, "monitor.json", "xvfb.log")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unique_object(items):
    result = dict(items)
    require(len(result) == len(items), "Повторяющийся ключ JSON")
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def phase_dir(name):
    return Path("phases") / name


def slot_file(root, engine):
    name = "slot1.sav" if engine == SDL else "save9"
    return root / "slots" / engine / name


def writes_slot(phase):
    return any(verb == "save" for _, verb in phase.commands)


def required_files(phase):
    root = phase_dir(phase.name)
    yield Path("specs") / f"{phase.name}.json"
    for engine in ENGINES:
        yield from (root / "logs" / engine / name for name in (*PROCESS_FILES, "xvfb.log"))
        yield root / engine / TRACE[engine]
        if engine == INSTEAD or not phase.empty_slot:
            yield root / engine / "route-report.json"
        if engine == SDL:
            yield root / engine / "playthrough.log"
        if phase.seed or writes_slot(phase):
            yield slot_file(root, engine)
    if phase.without_saves:
        yield root / INSTEAD / "instead-appdata" / "insteadrc"
    if phase.empty_slot:
        yield root / SDL / "runner.log"
        yield root / INSTEAD / "progress.json"
        yield root / "logs" / INSTEAD / "x11-input.jsonl"
        yield from (root / "logs" / "validate-missing-sdl" / name for name in PROCESS_FILES)
        yield from (root / INSTEAD / step["screenshot"] for step in phase.route["steps"])
    else:
        yield root / "comparison-report.json"
        yield from (root / "logs" / "compare" / name for name in PROCESS_FILES)


def diagnostic_files(phase):
    root = phase_dir(phase.name)
    for name in ("failure.jsonl", "progress.json", "instead-readiness.tsv", "instead-state.partial.tsv",
                 "instead-state.incomplete.tsv", "x11-diagnostics.jsonl", "openbox.log", "session.log"):
        yield root / INSTEAD / name
    for name in ("runner.log", "route.script", "playthrough.log"):
        yield root / SDL / name
    # На случай отмены между записью первичной трассы и её штатным копированием.
    yield root / INSTEAD / "instead-state.raw-partial.tsv"


def regular_file(root, path):
    probe = root / path
    return probe.is_file() and probe.resolve() == probe and probe.stat().st_dev == root.stat().st_dev


def context(player_sha256):
    run_id = os.environ["GITHUB_RUN_ID"]
    run_attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    require(re.fullmatch(r"[1-9][0-9]*", run_id) and re.fullmatch(r"[1-9][0-9]*", run_attempt),
            "Неверные run_id или run_attempt")
    require(re.fullmatch(r"[a-f0-9]{64}", player_sha256), "Неверный SHA-256 плеера")
    checkout = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    if "GITHUB_SHA" in os.environ:
        require(checkout == os.environ["GITHUB_SHA"], "Checkout расходится с GITHUB_SHA")
    return dict(run_id=run_id, run_attempt=run_attempt, checkout_sha=checkout,
                pins=PINS, player_sha256=player_sha256)


def package(source, launch, root, player, expected):
    root.mkdir(mode=0o700)
    hashes = {}

    def collect(origin, path, destination):
        if origin.is_dir() and regular_file(origin, path):
            target = root / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origin / path, target)
            hashes[destination.as_posix()] = sha256(target)

    for name in (*LAUNCH_FILES, *PROVISION_LOGS):
        collect(launch, Path(name), Path("launch") / name)
    for name in PREFLIGHT_FILES:
        path = PREFLIGHT / name
        collect(launch, path.relative_to("launch"), path)
    collect(source, Path(SUMMARY), Path(SUMMARY))
    for phase in build_phases():
        base = phase_dir(phase.name)
        for path in set(required_files(phase)) | set(diagnostic_files(phase)) | {
            slot_file(base, engine) for engine in ENGINES
        }:
            original = path
            for engine in ENGINES:
                if path == slot_file(base, engine):
                    original = base / engine / SLOTS[engine]
            if path.name == "instead-state.raw-partial.tsv":
                original = base / INSTEAD / "instead-game-overlay/.nlb-test-trace.tsv"
                if regular_file(source, base / INSTEAD / TRACE[INSTEAD]):
                    continue
            collect(source, original, path)
        # Последний доступный кадр каждой стороны сохраняется для разбора отказов.
        for engine in ENGINES:
            for step in reversed(phase.route["steps"]):
                frame = base / engine / step["screenshot"]
                if regular_file(source, frame):
                    if frame.as_posix() not in hashes:
                        collect(source, frame, frame)
                    break
    write_json(root / MANIFEST, dict(schema=1, context=expected, matrix_root=str(source),
                                    player_path=str(player), files=hashes))


def verify_inventory(root, expected, phases):
    require(regular_file(root, Path(MANIFEST)), "Отсутствует манифест пакета D1–D5")
    manifest = read_json(root / MANIFEST)
    require(type(manifest["schema"]) is int and manifest["schema"] == 1
            and manifest["context"] == expected, "Пакет D1–D5 относится к другому запуску или сборке")
    required = {Path(SUMMARY), *(Path("launch") / name for name in LAUNCH_FILES),
                *(PREFLIGHT / name for name in PREFLIGHT_FILES)}
    allowed = {Path("launch") / name for name in PROVISION_LOGS}
    for phase in phases:
        required.update(required_files(phase))
        allowed.update(diagnostic_files(phase))
        allowed.update(phase_dir(phase.name) / engine / step["screenshot"]
                       for engine in ENGINES for step in phase.route["steps"])
    actual = set()
    for path in root.rglob("*"):
        require(not path.is_symlink(), f"Ссылка в пакете: {path}")
        if not path.is_dir():
            actual.add(path.relative_to(root))
    actual.remove(Path(MANIFEST))
    require(required <= actual, f"Отсутствуют обязательные файлы: {sorted(required - actual)}")
    require(actual <= required | allowed, f"Лишние файлы: {sorted(actual - required - allowed)}")
    hashes = manifest["files"]
    require(set(hashes) == {path.as_posix() for path in actual}, "Неполный список хешей")
    for path in actual:
        require(regular_file(root, path) and hashes[path.as_posix()] == sha256(root / path),
                f"Повреждён файл: {path}")
    return manifest


def absolute_path(text):
    path = Path(text)
    require(path.is_absolute() and ".." not in path.parts and str(path) == text,
            f"Ожидался исходный абсолютный путь: {text}")
    return path


def argument(argv, name, expected):
    require(argv.count(name) == 1 and argv[argv.index(name) + 1] == str(expected),
            f"Первичная команда не подтверждает {name}={expected}")


def verify_process(log, recorded, expected):
    raw = read_json(log / "process.json")
    require(type(raw["exit"]) is int and raw["exit"] == expected and raw["clean"] is True
            and all(raw[name] is False for name in ("timed_out", "cancelled", "leftover"))
            and raw["cancel_signal"] is None and raw["supervisor_error"] is None
            and type(raw["pid"]) is int and raw["pid"] > 0
            and recorded["monitor_exit"] == 0 and type(recorded["monitor_pid"]) is int
            and recorded["monitor_pid"] > 0
            and {key: value for key, value in recorded.items() if key not in ("monitor_exit", "monitor_pid")} == raw,
            f"Процесс не подтверждён: {log}")
    return raw


def verify_summary(summary, expected, phases):
    require(type(summary["schema"]) is int and summary["schema"] == 1
            and summary["status"] == "complete" and summary["ok"] is True
            and type(summary["exit_code"]) is int and summary["exit_code"] == 0
            and summary["navigator_commit"] == expected["checkout_sha"] and summary["pins"] == PINS,
            "Матрица не завершилась успешно на проверяемом SHA и пинах")
    require(len(phases) == 17 and sum(phase.empty_slot for phase in phases) == 1
            and list(summary["phases"]) == [phase.name for phase in phases], "Неполный набор фаз D1–D5")
    for phase in phases:
        row = summary["phases"][phase.name]
        status = "expected_rejection" if phase.empty_slot else "passed"
        require(row["status"] == status and (not phase.empty_slot or phase.name == "missing-slot")
                and set(row["engines"]) == set(ENGINES), f"Ошибочный исход {phase.name}")
    return summary["phases"]


def verify_specification(spec, phase):
    require(json.dumps(read_json(spec), sort_keys=True) == json.dumps(phase.route, sort_keys=True),
            f"Спецификация {phase.name} расходится с реестром")


def report_metadata(report, original, spec, engine, expected):
    metadata = report["metadata"]
    require(metadata["route_sha256"] == sha256(spec) and
            metadata["runner_sha256"] == sha256(HERE / "run_route.py"), "Чужой маршрут или раннер")
    pins = expected["pins"]
    values = (dict(navigator_commit=expected["checkout_sha"], book_commit=pins["book"], theme_commit=pins["game"])
              if engine == SDL else dict(instead_export_commit=pins["game"], appdata=str(original / "instead-appdata")))
    values["base_theme_commit"] = pins["base_theme"]
    require(all(metadata[key] == value for key, value in values.items()), "Чужой checkout, профиль или пин")


def verify_slot(phase, base, original_root, engine, receipt, state, previous):
    path = slot_file(base, engine)
    original = original_root / phase_dir(phase.name) / engine / SLOTS[engine]
    writing = writes_slot(phase)
    if not writing and phase.seed is None:
        require(not path.exists() and "slot" not in receipt and "transfer" not in receipt,
                f"{phase.name}/{engine}: непредусмотренный слот")
        return
    actual = {"path": str(original), "bytes": path.stat().st_size, "sha256": sha256(path)}
    require(actual["bytes"] > 0, f"{phase.name}/{engine}: пустой слот")
    if writing:
        require(receipt["slot"] == actual, f"{phase.name}/{engine}: слот писателя отличается")
        if engine == SDL:
            last_save = next(step for step, verb in reversed(phase.commands) if verb == "save")
            prove_sdl_slot(path.read_bytes(), state[last_save]["state"])
    else:
        require("slot" not in receipt, f"{phase.name}/{engine}: неожиданная запись слота")
    if phase.seed is None:
        require("transfer" not in receipt, f"{phase.name}/{engine}: неожиданная передача")
        return
    writer = previous[phase.seed]["engines"][engine]
    source = writer["slot"]
    expected_transfer = dict(source_phase=phase.seed, engine=engine, source_before=source,
                             source_after=source, destination_after=actual)
    if writing:
        # D5b подтверждает содержимое после перезаписи. Промежуточного хеша нет.
        expected_transfer["destination_before_write_observed"] = False
        require(receipt["transfer"]["destination_before_write_observed"] is False, "Неверная наблюдаемость D5b")
    else:
        expected_transfer["identical"] = True
        require(receipt["transfer"]["identical"] is True
                and all(source[key] == actual[key] for key in ("bytes", "sha256")), "Копия слота отличается")
    require(receipt["transfer"] == expected_transfer, f"{phase.name}/{engine}: нарушен граф передачи")
    if engine == INSTEAD:
        require(receipt["game_pid"] != writer["game_pid"], "INSTEAD: нет нового процесса при загрузке")


def verify_missing(phase, base, original, engine, rows, stderr, spec, expected, receipt):
    output = base / engine
    log = base / "logs" / engine
    title, missing = phase.route["steps"]
    if engine == SDL:
        wanted = [("", True), (f"settle:{title['settle_ms']}", True),
                  (f"shot:{original / title['screenshot']}", True),
                  ("key:f9", True), ("menu:1", False), (f"settle:{missing['settle_ms']}", True),
                  (f"shot:{original / missing['screenshot']}", True)]
        require([(row["command"], row["ok"]) for row in rows] == wanted
                and stderr == f"[ERROR] nlb_sdl: {MISSING}: не выполнено: menu:1"
                and (output / "runner.log").read_text(encoding="utf-8").splitlines().count(
                    "[НЕ ВЫПОЛНЕНО] menu:1") == 1, "D5a SDL: посторонний отказ")
        validation = base / "logs" / "validate-missing-sdl"
        verify_process(validation, receipt["state_log_validation"], 0)
        command = read_json(validation / "command.json")
        require(command[2:] == [str(original / TRACE[SDL]), "--commands", "6"]
                and command[1].endswith("/tools/check_state_log.py")
                and (validation / "stdout.log").read_text(encoding="utf-8").strip() == "ok: 7 записей"
                and not (validation / "stderr.log").read_bytes(), "D5a SDL: нет строгой проверки state log")
        candidates, commands = rows, {}
    else:
        report = matching_report(output, phase, engine, False)
        report_metadata(report, original, spec, engine, expected)
        require(len(report["errors"]) == len(EXPECTED_INSTEAD_ERRORS)
                and set(report["errors"]) == EXPECTED_INSTEAD_ERRORS
                and stderr == "[ERROR] Проверка INSTEAD не прошла: " + "; ".join(report["errors"])
                and not instead_slot_events(rows, original)
                and receipt["game_pid"] == report["process"]["pid"], "D5a INSTEAD: посторонний отказ")
        commands = verify_missing_input(phase, output, original, rows, report, log)
        candidates = [row for row in rows if row["kind"] == "scene"]
    require(candidates, f"D5a {engine}: нет наблюдаемого титула")
    start = projection(candidates[0], engine)
    absolute(start, "title", engine)
    for row in candidates:
        equal(projection(row, engine), start, f"D5a {engine}: титул изменился")
    return {"title": start}, commands


def verify_missing_input(phase, output, original, rows, report, log):
    names = [step["id"] for step in phase.route["steps"]]
    checks = report["steps"]
    records = report["state_records"]
    require([step["id"] for step in checks] == names
            and all(check["screenshot"] == str(original / step["screenshot"])
                    and (output / step["screenshot"]).stat().st_size > 0
                    for check, step in zip(checks, phase.route["steps"]))
            and len(records) == 1 and records[0]["step_id"] == names[0]
            and checks[0]["state_trace"] == records[0] and checks[1]["state_trace"] is None,
            "D5a INSTEAD: шаги и контроль титула не подтверждены")
    primary = next(row for row in rows if row["seq"] == records[0]["seq"])
    require(primary["kind"] == "scene" and all(records[0][key] == value for key, value in primary.items()),
            "D5a INSTEAD: контроль титула расходится с TSV")
    progress = read_json(output / "progress.json")
    require(progress["runtime"] == INSTEAD and progress["completed_steps"] == names
            and progress["total_steps"] == 2 and progress["state_records"] == records
            and progress["trace_errors"] == [
                f"{MISSING}: нет свежей записи команды load для save9 — выполнение не подтверждено"],
            "D5a INSTEAD: неверный progress")
    events = [row for row in (log / "stdout.log").read_text(encoding="utf-8").splitlines()
              if row.startswith(("[INSTEAD] starting step ", "[INSTEAD] completed "))]
    require(len(events) == 4 and events[0] == "[INSTEAD] starting step 1/2: title"
            and events[1].startswith("[INSTEAD] completed 1/2: title (")
            and events[2] == f"[INSTEAD] starting step 2/2: {MISSING}"
            and events[3].startswith(f"[INSTEAD] completed 2/2: {MISSING} ("),
            "D5a INSTEAD: stdout не подтверждает выполнение шагов")
    actions = [json.loads(line, object_pairs_hook=unique_object)
               for line in (log / "x11-input.jsonl").read_text(encoding="utf-8").splitlines()]
    require(len(actions) >= 5 and all(item["exit"] == 0 for item in actions[-5:])
            and all(item["exit"] in (0, 1) for item in actions[:-5])
            and bool(actions[0]["display"]) and len({item["display"] for item in actions}) == 1,
            "D5a INSTEAD: отправка через X11 не подтверждена")
    search, focus, focused, down, up = actions[-5:]
    expected_search = ["search", "--onlyvisible", "--pid", str(report["process"]["pid"])]
    require(all(item["argv"] == expected_search for item in actions[:-4])
            and len(focus["argv"]) == 3 and focus["argv"][:2] == ["windowfocus", "--sync"]
            and focus["argv"][2] in search["stdout"].splitlines()
            and focused["argv"] == ["getwindowfocus", "-f"] and focused["stdout"].strip() == focus["argv"][2]
            and down["argv"] == ["keydown", "--delay", "0", "F9"]
            and up["argv"] == ["keyup", "--delay", "0", "F9"], "D5a INSTEAD: неверные окно или ввод F9")
    return {MISSING: {"verb": "load-attempt", "step": MISSING, "game_delivery": "unobserved",
                      "route_sha256": report["metadata"]["route_sha256"], "x11": actions[-4:]}}


def phase_states(phase, points, engine):
    states = {step: projection(points[step], engine) for step, _, _ in phase.comparisons}
    states["title"] = projection(points[phase.route["steps"][0]["id"]], engine)
    return states


def verify_engine(phase, base, original_root, spec, engine, receipt, expected, player, instead):
    output = base / engine
    original = original_root / phase_dir(phase.name) / engine
    log = base / "logs" / engine
    verify_process(log, receipt["process"], int(phase.empty_slot))
    command = read_json(log / "command.json")
    argument(command, "--runtime", engine)
    argument(command, "--output", original)
    argument(command, "--route", original_root / "specs" / spec.name)
    if engine == SDL:
        argument(command, "--player", player)
    else:
        binary = original.parent / "instead-without-autosave" if phase.without_saves else instead
        argument(command, "--instead-binary", binary)
    if phase.seed:
        source = original_root / phase_dir(phase.seed) / engine / SLOTS[engine]
        if engine == SDL:
            argument(command, "--seed-home", f"{SDL_HOME_SLOT}={source}")
        else:
            argument(command, "--instead-seed-save", source)
    else:
        require("--seed-home" not in command and "--instead-seed-save" not in command, "Неожиданный засев")
    rows = raw_rows(output, engine)
    if engine == SDL:
        validation = subprocess.run([sys.executable, REPO / "tools/check_state_log.py", output / TRACE[SDL]],
                                    stdout=subprocess.PIPE, text=True)
        require(validation.returncode == 0, f"Повреждён SDL state log: {validation.stdout.strip()}")
    if phase.empty_slot:
        stderr = (log / "stderr.log").read_text(encoding="utf-8").strip()
        return verify_missing(phase, base, original, engine, rows, stderr, spec, expected, receipt)

    report = matching_report(output, phase, engine, True)
    report_metadata(report, original, spec, engine, expected)
    points = checkpoints(phase, engine, rows, report)
    require([step["id"] for step in report["steps"]] == list(points), "Неполный runtime-отчёт")
    if engine == INSTEAD:
        require(receipt["game_pid"] == report["process"]["pid"]
                and report["metadata"]["instead_binary"] == str(binary), "Отчёт относится к другому INSTEAD")
    else:
        require(report["state_log_validation"] == f"ok: {len(rows)} записей", "Неполный SDL state log")
    commands = slot_events(phase, original if engine == INSTEAD else output, engine, rows, points)
    states = phase_states(phase, points, engine)
    absolute(states["title"], "title", engine)
    if phase.without_saves:
        prove_without_saves(output, engine, rows)
        for step, _, _ in phase.comparisons:
            absolute(states[step], step, engine)
    if phase.name == "corpse-baseline":
        absolute(states["eat-corpse"], "eat-corpse", engine)
    if phase.first_choice is not None:
        first_branch(phase, engine, rows, commands["load-choices"])
    if phase.name == "ending":
        for name in states.keys() - {"title"}:
            point = READING if name in (READING, "save-ending", "load-ending") else name
            absolute(states[name], point, engine)
    return states, commands


def verify_package(root, expected):
    phases = build_phases()
    manifest = verify_inventory(root, expected, phases)
    preflight = root / PREFLIGHT
    monitor = read_json(preflight / "monitor.json")
    verify_process(preflight, monitor, PREFLIGHT_EXIT)
    verify_transport(preflight, monitor)
    original_root = absolute_path(manifest["matrix_root"])
    player = absolute_path(manifest["player_path"])
    require((root / "launch/exit-code.txt").read_text(encoding="utf-8").strip() == "0",
            "Координатор завершился с ошибкой")
    launch = read_json(root / "launch/command.json")
    argument(launch, "--output", original_root)
    argument(launch, "--player", player)
    instead = absolute_path(launch[launch.index("--instead-binary") + 1])
    require("INSTEAD 3.5.2" in (root / "launch/environment.log").read_text(encoding="utf-8").splitlines(),
            "Версия INSTEAD 3.5.2 не подтверждена")
    outcomes = verify_summary(read_json(root / SUMMARY), expected, phases)
    references = {}
    for phase in phases:
        try:
            base = root / phase_dir(phase.name)
            spec = root / "specs" / f"{phase.name}.json"
            verify_specification(spec, phase)
            outcome = outcomes[phase.name]
            states_by_engine = {}
            for engine in ENGINES:
                receipt = outcome["engines"][engine]
                require(receipt["ok"] is True, f"{engine}: отрицательный вердикт")
                states, commands = verify_engine(phase, base, original_root, spec, engine, receipt,
                                                 expected, player, instead)
                # JSON хранит кортежи семантической проекции как списки.
                require(receipt["states"] == json.loads(json.dumps(states))
                        and receipt["commands"] == json.loads(json.dumps(commands)), "Сводка расходится с журналами")
                verify_slot(phase, base, original_root, engine, receipt, commands, outcomes)
                states_by_engine[engine] = states
            compare_phase(phase, states_by_engine, references)
            references[phase.name] = states_by_engine
            if phase.empty_slot:
                require(outcome["comparator"] is None, "D5a: компаратор не предусмотрен")
            else:
                process = verify_process(base / "logs" / "compare", outcome["comparator"], 0)
                argv = read_json(base / "logs/compare/command.json")
                argument(argv, "--runtime", "compare")
                argument(argv, "--route", original_root / "specs" / spec.name)
                argument(argv, "--output", original_root / phase_dir(phase.name))
                verify_comparator(base, phase, process)
                comparison = read_json(base / "comparison-report.json")
                require(all(comparison["runtime_metadata"][engine] ==
                            read_json(base / engine / "route-report.json")["metadata"]
                            for engine in ENGINES), "Компаратор использовал чужие отчёты")
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError, StopIteration,
                subprocess.CalledProcessError) as error:
            raise ValueError(f"{phase.name}: {error}") from error
        print(f"{phase.name}: {outcome['status']}")
    print("D1–D5: 17 фаз, 16 passed, 1 expected_rejection, 34 прогона, 16 сравнений")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("pack", "verify"):
        command = subparsers.add_parser(action)
        command.add_argument("--package", type=Path, required=True)
        command.add_argument("--player-sha256", required=True)
        if action == "pack":
            for option in ("source", "launch", "player"):
                command.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    expected = context(args.player_sha256)
    if args.action == "pack":
        package(args.source.resolve(), args.launch.resolve(), args.package.absolute(), args.player.resolve(), expected)
    else:
        verify_package(args.package.resolve(), expected)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
