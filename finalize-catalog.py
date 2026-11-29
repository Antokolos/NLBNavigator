"""Добавляет к опубликованной матрице все локальные коды каталога."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
results = json.loads((root / "logs/catalog-results.json").read_text())
assert len(results) == 22
passed = sum(case["ok"] for case in results.values())
repeated = sum(len(case["attempts"]) > 1 for case in results.values())
code = int((root / "logs/catalog-local.exit").read_text())
assert code == int(passed != len(results))
lines = [
    f"Локально под Xvfb прошли {passed}/22 маршрутов, код {code}. "
    f"Маршрутов с повторным прогоном — {repeated}. Для повтора после ошибки "
    "раннера успешный исходный прогон второго движка переиспользован при "
    "парном сравнении. Итоговое сравнение учитывает три фактических кода.",
    "",
    "[Все попытки и коды выхода](logs/catalog-results.json) · [Журнал очередей](logs/catalog-local.log).",
    "",
    "Интеграционный CI на том же SHA — самостоятельная проверка, 28/28 в первой попытке. "
    "[CI №46204821011](https://github.com/Antokolos/NLBNavigator/actions/runs/46204821011).",
    "",
    "| Маршрут | Первый SDL / INSTEAD / сравнение | Повтор SDL / INSTEAD / сравнение | Итог |",
    "|---|---|---|---|",
]
for name, case in results.items():
    codes = ["/".join(str(attempt["exit"][key]) for key in ("nlbnavigator", "instead", "compare"))
             for attempt in case["attempts"]]
    result = "прошёл" if case["ok"] else "ошибка"
    lines.append(f"| `{name}` | {codes[0]} | {', '.join(codes[1:]) or '—'} | {result} |")
report = root / "REVIEW_REPORT.md"
text = report.read_text()
head, heading, suffix = text.partition("## Полный каталог\n")
_, next_heading, tail = suffix.partition("## Передача\n")
assert heading and next_heading
report.write_text(head + heading + "\n" + "\n".join(lines) + "\n\n" + next_heading + tail)
print(f"{passed}/22, повторы={repeated}, код={code}")
