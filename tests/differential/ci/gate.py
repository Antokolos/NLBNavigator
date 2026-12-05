#!/usr/bin/env python3
"""Итог differential CI — обязательная проверка защиты main (ruleset «Main»).

Вход — результаты jobs (success/skipped/failure/cancelled) и флаги плана. Выход — сводка в
$GITHUB_STEP_SUMMARY и код 1, если проверка не пройдена.

Правила:
- `validate` и `plan` обязаны быть success; пустой `count` — ошибка плана, а не «ноль»;
- если runtime не выбран, после проверки явных флагов плана сборка пропускается;
- иначе `build` обязан быть success;
- если по плану нужна проверка достижений, `achievement` обязан быть success: `skipped` —
  провал, чтобы неожиданный пропуск обязательного job не давал ложный зелёный;
- если выбраны маршруты, `route` обязан быть success;
- при выборе D1–D5 обязательны успешное задание матрицы и проверенный пакет в `report`;
- `report` обязан быть success, когда что-то прогонялось: он собирает артефакты для разбора.

Скрипт намеренно без зависимостей и побочных эффектов, кроме stdout: его правила проверяются
unit-тестами `test_gate.py`.
"""
import os
import sys

SUCCESS = "success"
FLAGS = ("true", "false")


def verdict(validate, plan, build, route, report, achievement, count, achievements,
            save_load, save_load_planned, save_load_verified, build_planned):
    """Список причин провала; пустой список — проверка пройдена"""
    problems = []
    if validate != SUCCESS:
        problems.append("validate: {} (нужен success)".format(validate or "нет результата"))
    if plan != SUCCESS:
        problems.append("plan: {} (нужен success)".format(plan or "нет результата"))
    if problems:
        return problems

    if not count:
        return ["plan не передал count: неясно, выбраны ли маршруты"]
    if not count.isascii() or not count.isdecimal() or (count.startswith("0") and count != "0"):
        return ["plan передал некорректный count: {}".format(count)]
    for name, flag in (("achievements", achievements), ("save_load", save_load_planned),
                       ("build", build_planned)):
        if flag not in FLAGS:
            problems.append("plan передал некорректный {}: {}".format(name, flag or "пусто"))
    if problems:
        return problems

    routes_wanted = count != "0"
    achievements_wanted = achievements == "true"
    save_load_wanted = save_load_planned == "true"
    runtime_wanted = routes_wanted or achievements_wanted or save_load_wanted
    if (build_planned == "true") != runtime_wanted:
        problems.append("plan: флаг build расходится с выбранными проверками")
    if not runtime_wanted:
        return problems

    if build != SUCCESS:
        problems.append("build: {} (нужен success для runtime)".format(
            build or "нет результата"))
    if achievements_wanted and achievement != SUCCESS:
        problems.append("achievement: {} (проверка достижений обязательна, skipped — провал)".format(
            achievement or "нет результата"))
    if routes_wanted and route != SUCCESS:
        problems.append("route: {} (выбраны маршруты, нужен success)".format(route or "нет результата"))
    if save_load_wanted:
        if save_load != SUCCESS:
            problems.append("save_load: {} (D1–D5 обязательна)".format(save_load or "нет результата"))
        if save_load_verified != "true":
            problems.append("report: полный пакет D1–D5 не подтверждён")
    if report != SUCCESS:
        problems.append("report: {} (нужен success: артефакты для разбора)".format(report or "нет результата"))
    return problems


def summary(results):
    """Строки сводки для $GITHUB_STEP_SUMMARY"""
    lines = [
        "### Differential gate",
        "validate: {validate}, plan: {plan}, build: {build}, route: {route}, "
        "report: {report}, achievement: {achievement}, save_load: {save_load}".format(**results),
        "Маршруты: {}".format(results.get("reason") or "не выбраны"),
        "Проверка достижений: {}".format("нужна" if results.get("achievements") == "true" else "не нужна"),
        "Матрица D1–D5: {}".format(results["save_load_planned"] or "нет флага"),
    ]
    problems = verdict(
        results["validate"], results["plan"], results["build"], results["route"],
        results["report"], results["achievement"], results["count"], results["achievements"],
        results["save_load"], results["save_load_planned"], results["save_load_verified"], results["build_planned"],
    )
    if problems:
        lines.append("**Провал:**")
        lines.extend("- {}".format(problem) for problem in problems)
    else:
        lines.append("Проверка пройдена.")
    return lines, problems


def main():
    results = {
        "validate": os.environ.get("VALIDATE", ""),
        "plan": os.environ.get("PLAN", ""),
        "build": os.environ.get("BUILD", ""),
        "route": os.environ.get("ROUTE", ""),
        "report": os.environ.get("REPORT", ""),
        "achievement": os.environ.get("ACHIEVEMENT", ""),
        "save_load": os.environ.get("SAVE_LOAD", ""),
        "save_load_planned": os.environ.get("SAVE_LOAD_PLANNED", ""),
        "save_load_verified": os.environ.get("SAVE_LOAD_VERIFIED", ""),
        "build_planned": os.environ.get("BUILD_PLANNED", ""),
        "count": os.environ.get("COUNT", ""),
        "achievements": os.environ.get("ACHIEVEMENTS", ""),
        "reason": os.environ.get("REASON", ""),
    }
    lines, problems = summary(results)
    print("\n".join(lines))
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
