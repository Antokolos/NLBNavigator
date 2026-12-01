import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
matrix = json.loads((root / "out/d1-ci-fix/result/save-load-summary.json").read_text())
process = json.loads((root / "out/d1-ci-fix/outcome.json").read_text())
head = "1159bade80646125925e2239c3715ecf87a4b0e5"
assert matrix["navigator_commit"] == head and matrix["ok"] and matrix["status"] == "complete"
assert process["exit"] == 0 and process["clean"] and not process["leftover"]
rows = [
    "| Фаза | Статус | NLBNavigator | INSTEAD | Компаратор |",
    "| --- | --- | ---: | ---: | ---: |",
]
for name, outcome in matrix["phases"].items():
    engine = outcome["engines"]
    compare = outcome["comparator"]
    status = "успешно" if outcome["status"] == "passed" else "ожидаемый отказ"
    rows.append(f"| {name} | {status} | {engine['nlbnavigator']['process']['exit']} "
                f"| {engine['instead']['process']['exit']} | "
                f"{compare['exit'] if compare else '—'} |")
table = "\n".join(rows)
report = f"""# Повтор полной матрицы D1–D5 Draft PR #81

Проверенный HEAD `{head}`, база `0ebc446998d627cdfa2d9efa76f88393cd136f2f`.
Роль Разработчик. AGENTS.md и CLAUDE.md прочитаны полностью.
17/17 фаз, 16 парных сравнений, код запуска 0.
В D5a закреплённый пустой слот подтверждён до открытия,
получение F9 игровой логикой имеет статус `game_delivery: unobserved`.
Наблюдатель подтвердил завершение процессов, потомков не осталось.
Время {process['seconds']:.3f} с.

{table}

- [Первичная итоговая матрица](runs/result/save-load-summary.json).
- [Код процесса и контроль потомков](runs/outcome.json).
- [Команда запуска](runs/launch/command.json).
- [Первичный журнал](runs/launch/stdout.log).
- [Фазы и исходные TSV/JSONL](runs/result/phases/).
- [Diff после предыдущей полной локальной приёмки](extra/ci81-static-fix.patch).
- [Ранний прерванный прогон](https://github.com/Antokolos/NLBNavigator/tree/evidence/pr-81-x11-matrix-cancelled-9128ff7).
- [Полный каталог и передача результатов ранних проверок](https://github.com/Antokolos/NLBNavigator/blob/d2ff5aac1432866d76664ad193bdd73d56f2526d/REVIEW_REPORT.md).

Файлы .part-001 и далее объединяются побайтно в порядке номера.
Handoff. Ревьюировать указанный SHA Draft PR #81 и точный штатный CI,
исходные evidence-ветки сохранять по AGENTS.md.
"""
(root / "work/report-final-matrix.md").write_text(report)
