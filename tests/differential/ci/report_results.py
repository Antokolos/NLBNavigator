#!/usr/bin/env python3
"""Проверка и агрегация обязательных артефактов differential CI."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

from save_load_results import (ENGINES, HERE, INSTEAD, SDL, TRACE, context, read_json,
                               regular_file, require, sha256, verify_package, write_json)
from check_wolfman_achievement import AWARD, PROBE_STEP, ROUTE  # noqa: E402
from select_routes import expanded, load_routes  # noqa: E402

STAMP = "ci-artifact.json"
CASES = ("award", "readback", "clean", "reaward")
CHECK_ERRORS = (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError, AttributeError)


def files_with_hashes(root):
    files = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), f"Ссылка в артефакте: {path}")
        if path.is_dir():
            continue
        relative = path.relative_to(root)
        require(regular_file(root, relative), f"Некорректный файл: {path}")
        if relative != Path(STAMP):
            files[relative.as_posix()] = sha256(path)
    return files


def stamp(root, name, expected):
    root.mkdir(parents=True, exist_ok=True)
    # Ручные overrides разрешены для обычных маршрутов и достижений.
    provenance = {key: value for key, value in expected.items() if key != "pins"}
    write_json(root / STAMP, dict(schema=1, name=name, context=provenance, files=files_with_hashes(root)))


def verify_stamp(root, name, expected):
    data = read_json(root / STAMP)
    provenance = {key: value for key, value in expected.items() if key != "pins"}
    require(data == dict(schema=1, name=name, context=provenance, files=files_with_hashes(root)),
            f"{name}: неполный, повреждённый или чужой артефакт")


def expected_routes(plan, count):
    catalog = {route["id"]: route["path"] for route in load_routes()}
    selected = plan["include"]
    require(count == str(len(selected)), "Число маршрутов расходится с матрицей плана")
    result = {}
    for route in selected:
        name, path = route["id"], route["path"]
        require(name in catalog and path == catalog[name] and name not in result,
                f"Некорректный маршрут в плане: {name}")
        result[name] = path
    return result


def runtime_report(output, engine, route, steps, checkout, route_file):
    report = read_json(output / "route-report.json")
    meta = report["metadata"]
    require(report["ok"] is True and report["errors"] == [] and report["runtime"] == engine
            and meta["route_id"] == route and meta["route_sha256"] == sha256(route_file)
            and meta["runner_sha256"] == sha256(HERE / "run_route.py")
            and [step["id"] for step in report["steps"]] == steps
            and [row["step_id"] for row in report["state_records"]] == steps
            and (engine != SDL or meta["navigator_commit"] == checkout),
            f"{output}: неполный, неуспешный или чужой отчёт")
    trace = output / TRACE[engine]
    require(trace.stat().st_size > 0, f"Пустая первичная трасса: {trace}")
    return meta


def verify_route(root, route_path, checkout):
    route = expanded(route_path)
    steps = [step["id"] for step in route["steps"]]
    reports = {engine: runtime_report(root / engine, engine, route["id"], steps, checkout,
                                      HERE.parents[1] / route_path) for engine in ENGINES}
    comparison = read_json(root / "comparison-report.json")
    require(comparison["route"] == route["id"] and comparison["ok"] is True and comparison["errors"] == []
            and comparison["runtime_metadata"] == reports
            and [entry["id"] for entry in comparison["steps"]] == steps,
            f"{route['id']}: неполное или несогласованное сравнение")


def verify_achievement(root, checkout):
    summary = read_json(root / "achievement-summary.json")
    require(summary["schema"] == 1 and summary["award"] == AWARD
            and [row["name"] for row in summary["cases"]] == list(CASES)
            and all(row["ok"] is True for row in summary["cases"]), "Неполный набор сценариев достижений")
    route = expanded(ROUTE.relative_to(HERE.parents[1]).as_posix())
    steps = [step["id"] for step in route["steps"]]
    shorter = steps[:steps.index(PROBE_STEP) + 1]
    probe = root / "readback-route.json"
    require(read_json(probe) == dict(route, steps=route["steps"][:len(shorter)]),
            "Неполная или чужая спецификация достижения")
    for case in CASES:
        folder = root / case
        (root / f"{case}.log").stat()
        require(all((folder / name).stat().st_size > 0 for name in ("achievements.tsv", "platform.log")),
                f"{case}: нет журнала достижений")
        full = case in ("award", "reaward")
        runtime_report(folder, SDL, route["id"], steps if full else shorter, checkout, ROUTE if full else probe)


def collect(download, destination, check):
    require(download.is_dir() and download.resolve() == download, f"Артефакт отсутствует: {download}")
    # Копируем диагностику до содержательной проверки. Ссылки никогда не разыменовываются.
    require(not any(path.is_symlink() for path in download.rglob("*")), "Ссылка в скачанном артефакте")
    shutil.copytree(download, destination)
    check(destination)


def aggregate(args, expected):
    root = args.output.absolute()
    root.mkdir(parents=True, exist_ok=False)
    problems = []
    lines = ["| Проверка | Результат |", "|---|---|"]

    def check(name, function):
        try:
            function()
        except CHECK_ERRORS as error:
            detail = " ".join(str(error).split())
            lines.append(f"| {name} | **Ошибка** |")
            problems.append(f"{name} — {detail}")
        else:
            lines.append(f"| {name} | ok |")

    plan = {}
    try:
        plan = expected_routes(json.loads(args.plan), args.count)
    except CHECK_ERRORS as error:
        problems.append(str(error))
    for name, route in plan.items():
        def check_route(folder):
            verify_stamp(folder, name, expected)
            verify_route(folder, route, expected["checkout_sha"])

        check(name, lambda: collect(args.routes.absolute() / f"route-{name}" / name, root / name, check_route))

    if args.achievements == "true":
        def check_achievement(folder):
            verify_stamp(folder, "achievement", expected)
            verify_achievement(folder, expected["checkout_sha"])

        check("Достижения", lambda: collect(args.achievement.absolute() / "achievement", root / "achievement",
                                           check_achievement))

    matrix_ok = False
    if args.save_load == "true":
        before = len(problems)
        check("Wolfman D1–D5", lambda: collect(args.matrix.absolute(), root / "save-load",
                                             lambda folder: verify_package(folder, expected)))
        matrix_ok = len(problems) == before
        summary = root / "save-load/save-load-summary.json"
        if summary.is_file():
            try:
                lines.extend(["", "| Фаза D1–D5 | Исход координатора |", "|---|---|"])
                for name, row in read_json(summary)["phases"].items():
                    lines.append(f"| {name} | {row['status']} |")
            except CHECK_ERRORS as error:
                problems.append(f"D1–D5: повреждена сводка: {error}")

    lines.extend(["", *(f"- {problem}" for problem in problems)])
    text = "\n".join(lines) + "\n"
    (root / "report-summary.md").write_text(text, encoding="utf-8")
    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary_path, "a", encoding="utf-8") as stream:
            stream.write(text)
    print(text)
    require(not problems, "Обязательные артефакты не подтверждены")
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a", encoding="utf-8") as stream:
            stream.write(f"save_load_verified={'true' if matrix_ok else 'false'}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    stamp_parser = subparsers.add_parser("stamp")
    stamp_parser.add_argument("--root", type=Path, required=True)
    stamp_parser.add_argument("--name", required=True)
    report = subparsers.add_parser("report")
    for option in ("output", "routes", "achievement", "matrix"):
        report.add_argument("--" + option, type=Path, required=True)
    for option in ("plan", "count"):
        report.add_argument("--" + option, required=True)
    for option in ("achievements", "save-load"):
        report.add_argument("--" + option, choices=("true", "false"), required=True)
    for command in (stamp_parser, report):
        command.add_argument("--player-sha256", required=True)
    args = parser.parse_args()
    expected = context(args.player_sha256)
    if args.action == "stamp":
        stamp(args.root.absolute(), args.name, expected)
    else:
        aggregate(args, expected)


if __name__ == "__main__":
    try:
        main()
    except CHECK_ERRORS as error:
        sys.exit(str(error))
