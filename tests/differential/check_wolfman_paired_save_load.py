#!/usr/bin/env python3
"""Парная регрессия Wolfman D1–D5 на Linux под Xvfb."""
import argparse
import hashlib
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from save_load_process import Cancellation, run_command
from save_load_semantics import (ENGINES, INSTEAD, SDL, SDL_HOME_SLOT, SLOTS, compare_phase,
                                prove_sdl_slot, require, verify_phase)
from wolfman_save_load_cases import HERE, build_phases, write_routes

REPO = HERE.parents[1]
RUNNER = HERE / "run_route.py"
PINS = {"book": "888b4b7a7a564693274f53341728ee9f3b4c2879",
        "game": "0db8d2c611faa596987baaf041763ef6c9282484",
        "base_theme": "1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e"}
PASSED = ("passed", "expected_rejection")


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def canonical(path):
    path = Path(path).absolute()
    require(path.resolve(strict=True) == path, f"Неканонический путь: {path}")
    return path


def owned_file(root, relative):
    root = canonical(root)
    relative = Path(relative)
    require(not relative.is_absolute() and ".." not in relative.parts and bool(relative.parts),
            f"Недопустимый относительный путь: {relative}")
    current = root
    for part in relative.parts:
        current = current / part
        item = current.lstat()
        require(not stat.S_ISLNK(item.st_mode) and item.st_dev == root.stat().st_dev
                and not current.is_mount(), f"Перенаправленный путь: {current}")
    require(stat.S_ISREG(item.st_mode) and current.resolve(strict=True) == current, f"Не обычный файл: {current}")
    return current


def slot_info(output, engine):
    path = owned_file(output, SLOTS[engine])
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as source:
        require(stat.S_ISREG(os.fstat(source.fileno()).st_mode), f"Не обычный слот: {path}")
        data = source.read()
    require(bool(data), f"Пустой слот: {path}")
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}, data


def verify_transfer(source, copy):
    require(all(source[key] == copy[key] for key in ("bytes", "sha256")),
            f"Копия нативного слота отличается: {source} → {copy}")


def publish_summary(path, value):
    temporary = path.with_suffix(".json.tmp")
    with temporary.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    temporary.replace(path)


def run_plan(phases, summary_path, metadata, execute, cancellation=None):
    started = time.monotonic()
    summary = dict(metadata, phases={}, status="running", ok=False)
    publish_summary(summary_path, summary)
    outcomes = summary["phases"]
    for phase in phases:
        if cancellation is not None and cancellation.signal is not None:
            break
        unavailable = sorted(name for name in phase.dependencies() if outcomes[name]["status"] not in PASSED)
        result = ({"status": "blocked", "dependencies_failed": unavailable}
                  if unavailable else execute(phase, outcomes))
        outcomes[phase.name] = result
        print(f"{phase.name}: {result['status']}", flush=True)
        publish_summary(summary_path, summary)
    reason = cancellation.signal if cancellation is not None else None
    if reason is not None:
        summary.update(status="cancelled", cancel_signal=reason.name, exit_code=128 + reason)
    else:
        ok = len(outcomes) == len(phases) and all(result["status"] in PASSED for result in outcomes.values())
        summary.update(status="complete", ok=ok, exit_code=int(not ok))
    summary["seconds"] = round(time.monotonic() - started, 3)
    publish_summary(summary_path, summary)
    return summary


def strict_result(process, expected):
    require(not process.get("supervisor_error"), f"Ошибка наблюдателя: {process.get('supervisor_error')}")
    require(process["clean"] and not any(process[key] for key in ("timed_out", "cancelled", "leftover")),
            f"Процесс завершился с тайм-аутом, отменой или незавершёнными потомками: {process}")
    require(process["exit"] == expected, f"Код {process['exit']}, ожидался {expected}")


def verify_comparator(directory, phase, process):
    strict_result(process, 0)
    report = json.loads((directory / "comparison-report.json").read_text(encoding="utf-8"))
    ids = [step["id"] for step in phase.route["steps"]]
    advances = [step["id"] for step in phase.route["steps"] if step["action"]["type"] == "advance_until"]
    require(report["route"] == phase.route["id"] and report["ok"] is True and report["errors"] == []
            and [step["id"] for step in report["steps"]] == ids,
            "Неполный или неуспешный отчёт сравнения")
    text_steps = {step["id"]: step["expect"] for step in phase.route["steps"]
                  if step["expect"].get("text_contains") or step["expect"].get("instead_text_contains")}
    require([item["step_id"] for item in report["text_comparison"]] == list(text_steps),
            "Неполный список текстовых сравнений")
    for item in report["text_comparison"]:
        expect = text_steps[item["step_id"]]
        for field, side in (("text_contains", SDL), ("instead_text_contains", INSTEAD)):
            if expect.get(field):
                row = item[f"{side}_check"]
                require(isinstance(row, dict) and row["passed"] is True,
                        f"Не подтверждено текстовое сравнение {item['step_id']}/{side}")
    comparisons = report["advance_comparison"]
    require([item["step_id"] for item in comparisons] == advances
            and all(item["mismatch"] is None and item["instead"] is not None
                    and item["nlbnavigator"] is not None for item in comparisons),
            "Штатное сравнение не подтвердило advance_until")


def preserve_partial_trace(directory):
    trace = directory / "instead-game-overlay/.nlb-test-trace.tsv"
    if trace.is_file() and not (directory / "instead-state.tsv").is_file():
        source = owned_file(directory, trace.relative_to(directory))
        target = directory / "instead-state.incomplete.tsv"
        with source.open("rb") as raw, target.open("xb") as output:
            shutil.copyfileobj(raw, output)
        return str(target)
    return None


def disable_autosave(expected, instead_binary, arguments):
    appdata = canonical(arguments[arguments.index("-appdata") + 1])
    require(appdata == expected and sorted(p.name for p in appdata.iterdir()) == ["insteadrc"],
            f"Профиль D1 уже использован: {appdata}")
    config = owned_file(appdata, Path("insteadrc"))
    require(config.read_bytes() == b"fading = 0\n", f"Профиль D1 уже использован: {appdata}")
    with config.open("a", encoding="utf-8") as output:
        output.write("autosave = 0\n")
    os.execv(instead_binary, [instead_binary, *arguments])


def launcher(root, phase, args):
    if not phase.without_saves:
        return args.instead_binary
    path = root / "instead-without-autosave"
    command = [sys.executable, __file__, "--disable-autosave", root / INSTEAD / "instead-appdata",
               args.instead_binary]
    with path.open("x", encoding="utf-8") as file:
        file.write("#!/bin/sh\nexec " + shlex.join(map(str, command)) + ' "$@"\n')
    path.chmod(0o700)
    return path


def trace_xdotool(root, logs):
    real = shutil.which("xdotool")
    require(real is not None, "D5a: не найден xdotool")
    directory = root / "input-tools"
    directory.mkdir(mode=0o700)
    wrapper = directory / "xdotool"
    command = [sys.executable, __file__, "--record-x11", Path(real).resolve(), logs / "x11-input.jsonl"]
    with wrapper.open("x", encoding="utf-8") as file:
        file.write("#!/bin/sh\nexec " + shlex.join(map(str, command)) + ' "$@"\n')
    wrapper.chmod(0o700)
    return directory


def record_xdotool(binary, destination, arguments):
    result = subprocess.run([binary, *arguments], stdout=subprocess.PIPE)
    sys.stdout.buffer.write(result.stdout)
    sys.stdout.buffer.flush()
    receipt = {"argv": arguments, "display": os.environ["DISPLAY"], "exit": result.returncode,
               "stdout": result.stdout.decode("utf-8", errors="replace")}
    with Path(destination).open("a", encoding="utf-8") as log:
        log.write(json.dumps(receipt, ensure_ascii=False) + "\n")
    return result.returncode


class Matrix:
    def __init__(self, args, output, cancellation=None):
        self.args = args
        self.output = output
        self.cancellation = cancellation

    def cancelled(self):
        return self.cancellation is not None and self.cancellation.signal is not None

    def run_engine(self, phase, engine, root, outcomes, route, instead_binary):
        output = root / engine
        logs = root / "logs" / engine
        result = {"ok": False, "output": str(output)}
        try:
            source = None
            if phase.seed:
                # Источник доступен только после полного успеха пары и принадлежит
                # зафиксированному движку, фазе и каталогу этой попытки.
                predecessor = self.output / "phases" / phase.seed / engine
                before, _ = slot_info(predecessor, engine)
                recorded = outcomes[phase.seed]["engines"][engine]["slot"]
                require(recorded == before, "Слот писателя изменился перед передачей")
                source = before
                result["transfer"] = {"source_phase": phase.seed, "engine": engine, "source_before": source}
            args = self.args
            command = [sys.executable, RUNNER, "--runtime", engine, "--route", route, "--output", output]
            if engine == SDL:
                command += ["--player", args.player, "--book", args.book, "--theme", args.theme,
                            "--base-theme", args.base_theme, "--timeout", str(args.case_timeout)]
                if source:
                    command += ["--seed-home", f"{SDL_HOME_SLOT}={source['path']}"]
            else:
                command += ["--instead-binary", instead_binary, "--game", args.game,
                            "--base-theme", args.base_theme]
                if source:
                    command += ["--instead-seed-save", source["path"]]
            require(not output.exists() and not output.is_symlink(), f"Нужен новый output: {output}")
            display = 620 if engine == SDL else 640
            path_prefix = trace_xdotool(root, logs) if phase.empty_slot and engine == INSTEAD else None
            result["process"] = run_command(command, logs, REPO, args.case_timeout + 15, display=display,
                                            cancellation=self.cancellation, path_prefix=path_prefix)
            strict_result(result["process"], 1 if phase.empty_slot else 0)
            stderr = (logs / "stderr.log").read_text(encoding="utf-8")
            if phase.empty_slot and engine == SDL:
                validation = run_command(
                    [sys.executable, REPO / "tools/check_state_log.py", output / "state-log.jsonl",
                     "--commands", "6"], root / "logs/validate-missing-sdl", REPO, 15,
                    cancellation=self.cancellation)
                result["state_log_validation"] = validation
                strict_result(validation, 0)
            states, receipts = verify_phase(phase, engine, output, result["process"]["exit"], stderr,
                                            route=route, stdout=logs / "stdout.log",
                                            input_log=logs / "x11-input.jsonl")
            result.update(states=states, commands=receipts)
            writes = [value for value in receipts.values() if value["verb"] == "save"]
            if source or writes:
                info, data = slot_info(output, engine)
                if writes:
                    if engine == SDL:
                        prove_sdl_slot(data, writes[-1]["state"])
                    result["slot"] = info
                if source:
                    after, _ = slot_info(predecessor, engine)
                    verify_transfer(source, after)
                    result["transfer"]["source_after"] = after
                    result["transfer"]["destination_after"] = info
                    if writes:
                        result["transfer"]["destination_before_write_observed"] = False
                    else:
                        verify_transfer(source, info)
                        result["transfer"]["identical"] = True
                    if engine == INSTEAD:
                        previous = outcomes[phase.seed]["engines"][engine]["game_pid"]
                        game = json.loads((output / "route-report.json").read_text(encoding="utf-8"))["process"]
                        require(game["pid"] != previous, "INSTEAD: ожидался новый процесс при загрузке")
            if engine == INSTEAD:
                report = json.loads((output / "route-report.json").read_text(encoding="utf-8"))
                result["game_pid"] = report["process"]["pid"]
            result["ok"] = True
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError) as error:
            result["error"] = str(error)
            if engine == INSTEAD and output.is_dir():
                try:
                    result["incomplete_trace"] = preserve_partial_trace(output)
                except (OSError, ValueError) as trace_error:
                    result["incomplete_trace_error"] = str(trace_error)
        return result

    def run_phase(self, phase, outcomes):
        root = self.output / "phases" / phase.name
        root.mkdir(parents=True, mode=0o700)
        route = self.output / "specs" / f"{phase.name}.json"
        instead = launcher(root, phase, self.args)
        with ThreadPoolExecutor(max_workers=len(ENGINES)) as workers:
            futures = {engine: workers.submit(self.run_engine, phase, engine, root, outcomes, route, instead)
                       for engine in ENGINES}
            engines = {engine: future.result() for engine, future in futures.items()}
        result = {"status": "failed", "engines": engines, "comparator": None}
        if self.cancelled():
            result["status"] = "cancelled"
            return result
        if not all(engine["ok"] for engine in engines.values()):
            return result
        try:
            if not phase.empty_slot:
                result["comparator"] = run_command(
                    [sys.executable, RUNNER, "--runtime", "compare", "--route", route, "--output", root],
                    root / "logs/compare", REPO, self.args.case_timeout, cancellation=self.cancellation)
                verify_comparator(root, phase, result["comparator"])
            refs = {name: {key: value["states"] for key, value in outcomes[name]["engines"].items()}
                    for name in phase.dependencies()}
            states = {key: value["states"] for key, value in engines.items()}
            compare_phase(phase, states, refs)
            result["status"] = "expected_rejection" if phase.empty_slot else "passed"
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError) as error:
            result["error"] = str(error)
        if self.cancelled():
            result["status"] = "cancelled"
        return result


def prepare_output(path, protected):
    path = path.absolute()
    require(path.parent == canonical(path.parent), f"Неканонический родитель: {path}")
    require(not any(path.is_relative_to(root) for root in protected),
            f"Каталог результатов должен быть вне входных деревьев: {path}")
    path.mkdir(mode=0o700)
    return path


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    for option in ("player", "book", "game", "theme", "base-theme", "instead-binary", "output"):
        parser.add_argument("--" + option, type=Path)
    parser.add_argument("--case-timeout", type=int, default=420)
    args = parser.parse_args(argv)
    require(args.case_timeout > 0, "Тайм-аут должен быть положительным")
    require(args.output is not None, "Укажите новый --output")
    if not args.check:
        for option in ("player", "book", "game", "theme", "base_theme", "instead_binary"):
            require(getattr(args, option) is not None, "Укажите --" + option.replace("_", "-"))
            setattr(args, option, canonical(getattr(args, option)))
    return args


def main(argv=None):
    args = parse_args(argv)
    phases = build_phases()
    protected = [REPO]
    if not args.check:
        require(sys.platform.startswith("linux"), "Для GUI набора нужен Linux")
        require(args.book.name == "wolfman" and not (args.game / "saves").exists()
                and not (args.game / "saves").is_symlink(), "Недопустимые входы Wolfman или overlay saves")
        for name, expected in PINS.items():
            path = getattr(args, name)
            require(git(path, "rev-parse", "HEAD") == expected
                    and not git(path, "status", "--porcelain"), f"Неверный или изменённый игровой вход: {path}")
            protected.append(canonical(git(path, "rev-parse", "--show-toplevel")))
        require(args.theme == canonical(args.game / "themes/default"), "Неверная тема экспорта")
    output = prepare_output(args.output, protected)
    write_routes(phases, output / "specs")
    if args.check:
        print(f"Валидных фаз: {len(phases)}")
        return 0
    metadata = {"schema": 1, "navigator_commit": git(REPO, "rev-parse", "HEAD"), "pins": PINS}
    with Cancellation().watch() as cancellation:
        matrix = Matrix(args, output, cancellation)
        result = run_plan(phases, output / "save-load-summary.json", metadata, matrix.run_phase, cancellation)
    print(f"Длительность: {result['seconds']} с")
    return result["exit_code"]


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--disable-autosave"]:
            disable_autosave(Path(sys.argv[2]), sys.argv[3], sys.argv[4:])
        if sys.argv[1:2] == ["--record-x11"]:
            sys.exit(record_xdotool(sys.argv[2], sys.argv[3], sys.argv[4:]))
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        sys.exit(str(error))
