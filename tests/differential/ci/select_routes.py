#!/usr/bin/env python3
"""Выбор сюжетных маршрутов, достижений и парной матрицы D1–D5 для GitHub Actions.

  select_routes.py --all                      все маршруты (ручной запуск, расписание)
  select_routes.py --only id1,id2             только эти (ручной запуск с выбором маршрутов)
  select_routes.py --base <sha> --head <sha>  по изменённым файлам (push, pull request)

По изменённым файлам: изменился сам маршрут (JSON) — только он; изменился фрагмент общего
префикса (routes/fragments/*.json) — все маршруты с ним в цепочке prefix; изменились раннер, workflow, каталог,
ядро и SDL-фронтенд плеера (Source/NLBCore, NLBReader, NLBPresentation,
NLBSdl, NLBAudioSDL, thirdparty; CMakeLists.txt) или файлы CI — все маршруты; изменилась только документация — ни
одного (статическая проверка всё равно идёт). Если base неизвестен (новая ветка, сдвиг истории) — все.

Для pull request решает суммарный diff `base..head`, а не последний push: коммит из одних .md в PR
с функциональными изменениями НЕ отменяет проверки — иначе упавший или несостоявшийся runtime
можно было бы «прикрыть» документационным коммитом, получить COUNT=0 и зелёный Differential gate.
Полностью документационный PR (все изменения — .md) не запускает ничего: это и есть безопасный
случай оптимизации.

Проверка сохранения достижений (`check_wolfman_achievement.py`) нужна: при полном ручном и
плановом прогоне; при изменениях самого теста, его маршрута, плеера и раннера (то же, что «все
маршруты»), платформенного слоя (`Source/NLBPlatforms/`, выдача достижений), валидатора state-log
и фрагментов, от которых зависит маршрут теста. Документы её не включают.

Пишет в $GITHUB_OUTPUT (или в stdout): matrix={"include": [...]}, count=N,
achievements=true|false, save_load=true|false, build=true|false и reason.
У каждого маршрута — id, path и таймауты по числу шагов (снимки INSTEAD занимают ~6 с на шаг
на hosted runners).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/differential"))
from route_validation import expand_prefix  # noqa: E402
CATALOG = ROOT / "tests/differential/catalog.json"
ROUTES_DIR = "tests/differential/routes/"
# изменения, после которых нужно прогнать всё
ALL_PREFIXES = (
    ".github/workflows/nlb-sdl-test.yml",
    "CMakeLists.txt",
    "Source/NLBCore/",
    "Source/NLBReader/",
    "Source/NLBPresentation/",
    "Source/NLBSdl/",
    "Source/NLBAudioSDL/",
    "Source/thirdparty/",
    "tests/differential/ci/",
    "tests/differential/catalog.json",
    "tests/differential/run_route.py",
    "tests/differential/route_validation.py",
    "tests/differential/instead_trace.lua",
)

# Проверка сохранения достижений: сам тест и его маршрут меняются — проверка нужна; маршрут
# теста не входит в ALL_PREFIXES, поэтому изменение только теста не выбирает обычных маршрутов.
ACHIEVEMENT_TEST = "tests/differential/check_wolfman_achievement.py"
ACHIEVEMENT_ROUTE = "tests/differential/routes/wolfman-guard-low-wolfiness-escape.json"
# Плеер и раннер — через ALL_PREFIXES; дополнительно: платформенный слой (выдача достижений в
# PlatformBridge/PlatformServices) и валидатор state-log, которым проверяются прогоны теста.
ACHIEVEMENT_EXTRA_PREFIXES = (
    "Source/NLBPlatforms/",
    "tools/check_state_log.py",
)
SAVE_LOAD_INPUTS = {
    "tests/differential/check_wolfman_paired_save_load.py",
    "tests/differential/wolfman_save_load_cases.py",
    "tests/differential/save_load_semantics.py",
    "tests/differential/save_load_process.py",
    "tests/differential/instead_x11.py",
    "tools/cloud/dependencies.lock",
}
SAVE_LOAD_ROUTES = tuple(ROUTES_DIR + name + ".json" for name in (
    "wolfman-police-hospital-doctor", "wolfman-police-hospital-corpse",
    "wolfman-forest-wolfiness-one-rowan-ending34",
))


def load_routes():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    return catalog["routes"]


def expanded(path):
    """Маршрут с шагами общего префикса (routes/fragments)"""
    route = json.loads((ROOT / path).read_text(encoding="utf-8"))
    return expand_prefix(route, (ROOT / path).parent, path)[0]


def timeouts(path):
    route = expanded(path)
    steps = len(route.get("steps", []))
    # advance_until — до max_clicks щелчков за шаг: INSTEAD ждёт после каждого запись trace (и
    # затишье), nlb_sdl щёлкает без снимков экрана
    clicks = sum(int(step.get("action", {}).get("max_clicks", 0)) for step in route.get("steps", [])
                 if step.get("action", {}).get("type") == "advance_until")
    # INSTEAD: снимок экрана и trace на каждом шаге; nlb_sdl быстрее
    return {"instead_timeout": 120 + 8 * steps + 3 * clicks, "nlb_timeout": 90 + 5 * steps + clicks}


def changed_files(base, head):
    if not base or set(base) == {"0"}:
        return None
    result = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", base, head, "--"],
                            cwd=ROOT, capture_output=True)
    if result.returncode != 0:
        print("git diff не удался ({}): выбран полный набор".format(
            result.stderr.decode(errors="replace").strip()), file=sys.stderr)
        return None
    return [os.fsdecode(path) for path in result.stdout.split(b"\0") if path]


def is_doc(path):
    """Документ (.md): на маршруты не влияет"""
    return path.lower().endswith(".md")


def docs_only(files):
    """Изменились только документы (известный непустой список .md)"""
    return bool(files) and all(is_doc(f) for f in files)


def relevant(files):
    """Изменённые файлы без документов (.md)"""
    return [f for f in files if not is_doc(f)]


def touches_player_or_runner(path):
    """Путь требует прогона всех маршрутов (плеер, раннер, workflow, каталог, CI)"""
    return path.startswith(ALL_PREFIXES) or (path.startswith("Source/") and path.count("/") == 1)


def changed_fragments(files):
    """Имена изменённых файлов общих префиксов маршрутов"""
    return set(Path(f).stem for f in files
               if f.startswith(ROUTES_DIR + "fragments/") and f.endswith(".json"))


def needs_achievements(files):
    """Нужна ли проверка сохранения достижений (check_wolfman_achievement.py)"""
    for path in files:
        if touches_player_or_runner(path) or path in (ACHIEVEMENT_TEST, ACHIEVEMENT_ROUTE) \
                or path.startswith(ACHIEVEMENT_EXTRA_PREFIXES):
            return True
    chain = set(expanded(ACHIEVEMENT_ROUTE).get("prefix_chain") or [])
    return bool(changed_fragments(files) & chain)


def needs_save_load(files):
    if any(touches_player_or_runner(path) or path in SAVE_LOAD_INPUTS or path in SAVE_LOAD_ROUTES
           or path.startswith(ACHIEVEMENT_EXTRA_PREFIXES) for path in files):
        return True
    fragments = changed_fragments(files)
    return bool(fragments and any(fragments.intersection(expanded(route).get("prefix_chain") or ())
                                  for route in SAVE_LOAD_ROUTES))


def select(routes, files):
    """Выбранные маршруты, объяснение и флаги достижений и D1–D5."""
    if files is None:
        return routes, "полный набор: база сравнения неизвестна", True, True
    originals = files
    files = relevant(files)
    if not files:
        reason = "только документы (.md)" if docs_only(originals) else "изменений вне документов нет"
        return [], reason + ": runtime не нужен", False, False
    achievements = needs_achievements(files)
    save_load = needs_save_load(files)
    if any(touches_player_or_runner(f) for f in files):
        return routes, "все маршруты: изменились раннер, workflow, каталог или плеер", achievements, save_load
    changed = set(f for f in files if f.startswith(ROUTES_DIR) and f.endswith(".json"))
    fragments = changed_fragments(files)
    chosen = [r for r in routes if r["path"] in changed
              or (fragments and fragments & set(expanded(r["path"]).get("prefix_chain") or []))]
    reason = "изменённые маршруты: {}".format(", ".join(r["id"] for r in chosen) or "нет")
    return chosen, reason, achievements, save_load


def outputs(chosen, why, achievements, save_load):
    """Значения для $GITHUB_OUTPUT: матрица, счётчики и флаги заданий"""
    include = [dict(id=r["id"], path=r["path"], **timeouts(r["path"])) for r in chosen]
    count = len(include)
    return {
        "matrix": json.dumps({"include": include}, ensure_ascii=False),
        "count": str(count),
        "achievements": "true" if achievements else "false",
        "save_load": "true" if save_load else "false",
        "build": "true" if (count or achievements or save_load) else "false",
        "reason": "{} ({}){}{}".format(why, count, " · достижения" if achievements else "",
                                      " · D1–D5" if save_load else ""),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--only", default="")
    parser.add_argument("--base", default="")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args()

    routes = load_routes()
    if args.only.strip():
        wanted = [x.strip() for x in args.only.split(",") if x.strip()]
        unknown = [x for x in wanted if x not in {r["id"] for r in routes}]
        if unknown:
            sys.exit("Нет в catalog.json: " + ", ".join(unknown))
        chosen, why, achievements, save_load = (
            [r for r in routes if r["id"] in wanted], "выбраны вручную", True, True
        )
    elif args.all:
        chosen, why, achievements, save_load = routes, "все маршруты", True, True
    else:
        chosen, why, achievements, save_load = select(routes, changed_files(args.base, args.head))

    values = outputs(chosen, why, achievements, save_load)
    print(values["reason"], file=sys.stderr)
    lines = ["{}={}".format(key, value) for key, value in values.items()]
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            stream.write("\n".join(lines) + "\n")
    else:
        print("\n".join(lines))


if __name__ == "__main__":
    main()
