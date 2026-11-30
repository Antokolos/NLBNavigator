"""Сводка приёмки по кодам, первичным данным и фактической регрессии."""
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

partial = "--partial" in sys.argv
root = Path(__file__).resolve().parent
repo = root.parent / "final-checkout"
env = Path("/workspace/nlb-environment")
logs = root / "verification"
def git(path, *args):
    return subprocess.check_output(["git", "-C", path, *args], text=True).strip()

base = "b1bab21377b859609890181eb18446c6d6dfb363"
head = git(repo, "rev-parse", "HEAD")
assert not git(repo, "status", "--porcelain")
assert set(git(repo, "diff", "--name-only", base, head).splitlines()) == {
    "tests/differential/" + name for name in (
        "README.md", "TESTING_PROGRESS.md", "check_wolfman_paired_save_load.py", "save_load_process.py",
        "save_load_semantics.py", "test_paired_save_load.py", "wolfman_save_load_cases.py")}
data = env / "test-data"
pins = {}
for name, sha in (("wolfman", "888b4b7a7a564693274f53341728ee9f3b4c2879"),
                  ("instead-am_i_a_monster_vn", "0db8d2c611faa596987baaf041763ef6c9282484"),
                  ("instead", "1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e")):
    path = data / name
    assert path.resolve() == path and git(path, "rev-parse", "HEAD") == sha
    assert not git(path, "status", "--porcelain")
    pins[name] = sha

def code(name):
    return int((logs / (name + ".exit")).read_text())

def read(path):
    return json.loads(path.read_text())

def process(item):
    return "—" if item is None else str(item["exit"])

matrix = read(root / "acceptance/save-load-summary.json")
assert matrix["navigator_commit"] == head
assert matrix["status"] == "complete"
runs = sum("process" in engine for phase in matrix["phases"].values() for engine in phase.get("engines", {}).values())
comparisons = sum(phase.get("comparator") is not None for phase in matrix["phases"].values())
catalog = {} if partial else read(logs / "catalog-results.json")
assert partial or len(catalog) == 22
regressions = {}
for name, original in catalog.items():
    retry = root / "catalog-retry" / name / "verdict.json"
    attempts = [original, *([read(retry)] if retry.is_file() else [])]
    regressions[name] = {"attempts": attempts, "ok": attempts[-1]["ok"]}
if not partial:
    (logs / "catalog-verified.json").write_text(json.dumps(regressions, ensure_ascii=False, indent=2) + "\n")
passed = sum(row["ok"] for row in regressions.values())

files = (root / "build/nlb_sdl", root / "build/nlb_save_portion_test",
         env / "instead/bin/sdl-instead", repo / "tests/differential/run_route.py")
metadata = {"tested_head": head, "base": base, "pins": pins,
            "tester": "Codex Cloud, Тестировщик issue #28",
            "environment": {"distribution": platform.freedesktop_os_release()["PRETTY_NAME"],
                            "linux": platform.release(), "arch": platform.machine(),
                            "python": platform.python_version(), "instead": "3.5.2", "sdl3": "3.4.18",
                            "luajit": "2.1.1737090214", "Xvfb": "1920x1080x24 -noreset"},
            "sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files},
            "matrix_seconds": matrix["seconds"], "matrix_runner_invocations": runs,
            "matrix_comparator_invocations": comparisons}
(root / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
status_matrix = "прошла" if matrix["ok"] else "завершилась с ошибкой"
lines = [
    "# Локальная приёмка парного Wolfman save/load",
    "",
    f"Тестировщик по issue #28. База `{base}`, проверенный коммит `{head}`.",
    "Ветка `test/wolfman-paired-save-load`. Полностью прочитаны `AGENTS.md` и `CLAUDE.md`.",
    "Изменения ограничены тестами и тестовой документацией. Пины сверены с каталогом.",
    "[Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt).",
    "",
    "## Матрица D1–D5",
    "",
    f"Матрица {status_matrix}, exit {code('matrix')}, {runs} запусков раннеров, {comparisons} положительных "
    f"сравнений, {matrix['seconds']} с. [Команда](verification/matrix.command) · "
    "[Сводка](acceptance/save-load-summary.json) · [Лог](verification/matrix.log).",
    "",
    "| Фаза | SDL / INSTEAD / сравнение | Вердикт |",
    "|---|---|---|",
]
for name, row in matrix["phases"].items():
    engines = row.get("engines", {})
    codes = "/".join((process(engines.get("nlbnavigator", {}).get("process")),
                      process(engines.get("instead", {}).get("process")), process(row.get("comparator"))))
    lines.append(f"| `{name}` | {codes} | {row['status']} |")
lines += [
    "",
    "Для каждого положительного шага сверены подтверждения команд и фактическое состояние движков.",
    "Пустой слот даёт ожидаемые коды 1/1 после проверки первичных записей.",
    "Данные копий D3/D4/D5c и данные повторной записи приведены в той же сводке.",
    "Для D5b измерен хеш результата после записи. Хеш входной копии до записи не наблюдался.",
    "",
    "- [D1, insteadrc](acceptance/phases/baseline/instead/instead-appdata/insteadrc)",
    "- [D5c, SDL JSONL](acceptance/phases/choices-live/nlbnavigator/state-log.jsonl)",
    "- [D5c, INSTEAD TSV](acceptance/phases/choices-live/instead/instead-state.tsv)",
    "- [Перезапуск и выбор второго варианта SDL](acceptance/phases/choices-restart-corpse/nlbnavigator/route-report.json)",
    "- [Перезапуск и выбор второго варианта INSTEAD](acceptance/phases/choices-restart-corpse/instead/route-report.json)",
    "- [Концовка, SDL](acceptance/phases/ending/nlbnavigator/route-report.json)",
    "- [Концовка, INSTEAD](acceptance/phases/ending/instead/route-report.json)",
    "",
    "## Сборка, CTest и однодвижковые проверки",
    "",
    "| Проверка | Exit |",
    "|---|---:|",
]
for name, descr in (
        ("static", "Статический план 17 пар фаз"), ("unit", "Unit-тесты, включая изоляцию процессов"),
        ("catalog-validation", "validate_catalog.py"), ("diff", "git diff --check"),
        ("configure", "CMake configure"), ("build", "Сборка SDL и тестов"), ("ctest", "19 CTest"),
        ("legacy68", "Штатная #68"), ("legacy69", "Штатная #69"), ("lua", "11 сценариев Lua")):
    lines.append(f"| [{descr}](verification/{name}.log) | {code(name)} |")
for name in ("legacy68-retry", "legacy69-retry"):
    if (logs / f"{name}.exit").is_file():
        lines.append(f"| [Диагностический повтор {name}](verification/{name}.log) | {code(name)} |")
lines += [
    "",
    "Linux-наблюдатель проверен на реальных дочерних процессах с setsid и игнорированием SIGTERM.",
    "Unit-тест проверяет случай выхода ведущего процесса раньше потомка, ожидание после SIGKILL",
    "и сохранение соседнего процесса. Действующий Lua-стенд исполнен через C API установленной LuaJIT.",
    "",
    "## Каталог Wolfman",
    "",
    ("Независимый прогон 22 сюжетных маршрутов ещё выполняется. Ниже опубликованы результаты матрицы."
     if partial else
     f"Итог {passed}/22. Первичная полная попытка — exit {code('catalog-run')}. "
     "Диагностические повторы сохранены отдельно от исходных результатов."),
    ("" if partial else
     "[Все фактические коды](verification/catalog-verified.json) · [Первая попытка](verification/catalog-results.json)."),
    "",
    "| Маршрут | Первая попытка SDL / INSTEAD / сравнение | Повтор | Итог |",
    "|---|---|---|---|",
]
def triple(attempt):
    return "/".join((process(attempt["engines"]["nlbnavigator"]), process(attempt["engines"]["instead"]),
                     process(attempt["comparator"])))

for name, result in regressions.items():
    first, *rest = result["attempts"]
    lines.append(f"| `{name}` | {triple(first)} | {', '.join(map(triple, rest)) or '—'} | "
                 f"{'прошёл' if result['ok'] else 'ошибка'} |")
    if rest:
        for attempt in (first, *rest):
            folder = attempt["path"]
            errors = [str(Path(folder) / "logs" / side / "stderr.log") for side in ("nlbnavigator", "instead")
                      if (root / folder / "logs" / side / "stderr.log").is_file()]
            if errors:
                lines.append("| ↳ журналы | " + " · ".join(f"[stderr]({path})" for path in errors) + " | — | — |")
lines += [
    "",
    "Post-merge CI базового main №46390326571 завершился Failure. По проверке Ревьюера",
    "INSTEAD на `wolfman-forest-wolfiness-zero-right` не прошёл `xwininfo` с лимитом 3 секунды.",
    "Существующие локальные сообщения X11 сохранены в stdout/stderr соответствующих попыток.",
    "Диагностика общей нестабильности раннера остаётся отдельной задачей.",
    "В первом прогоне тестового набора наблюдатель обнаружил отдельный потомок dbus-launch. "
    "Затем тестовый лаунчер получил собственную D-Bus-сессию, а проверка завершения потомков сохранилась.",
    "[Журналы первого коммита](https://github.com/Antokolos/NLBNavigator/blob/4a0287778c04b319b536a97aaca2d6ab048fc468/REVIEW_REPORT.md).",
    "При остановке раннего координатора каталога три его наблюдателя завершили "
    "свои деревья, записали clean=true и остались под PID 1 в состоянии zombie. "
    "Это следствие порядка ручной остановки старой попытки. "
    "[Состояния процессов](verification/prior-cancelled-processes.txt).",
    "[Post-merge CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46390326571).",
    "",
    "Файлы с суффиксом `.part-001.txt` и далее объединяются в порядке `PARTS.json`.",
    "",
    f"Handoff. Продолжай issue #28 на `{head}` как Тестировщик. "
    "Сверяй локальный набор с исходной приёмкой PR #78. При новых прогонах публикуй распакованные "
    "первичные данные в отдельной evidence-ветке по AGENTS.md. Интеграция в CI требует отдельного согласования.",
]
(root / "REVIEW_REPORT.md").write_text("\n".join(lines) + "\n")
print(f"Матрица {status_matrix}, {runs} / {comparisons}, {matrix['seconds']} с. Каталог {passed}/22.")
