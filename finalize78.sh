set -euo pipefail
w=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd /workspace/nlb-issue76.nHxaHSiy/repo
source /workspace/nlb-developer-env-v1/activate.sh
export HOME="$w/home" TMPDIR="$w/tmp" XDG_CONFIG_HOME="$w/home/config" XDG_CACHE_HOME="$w/home/cache" XDG_DATA_HOME="$w/home/data"

test "$(git rev-parse HEAD)" = "$(cat "$w/tested-sha")"
test "$(git rev-parse HEAD^)" = "$(cat "$w/baseline-sha")"
test "$(cat "$w/logs/graphical-suite.exit")" = 0
test "$(cat "$w/logs/ctest-red.exit")" = 8
GIT_OPTIONAL_LOCKS=0 git status --porcelain=v1 --untracked-files=all > "$w/logs/worktree-after.log"
test ! -s "$w/logs/worktree-after.log"
git diff --check origin/main...HEAD > "$w/logs/diff-check-final.log"
printf '0\n' > "$w/logs/diff-check-final.exit"
bash "$w/check-pins.sh" "$w/pins-after" > "$w/logs/pins-after.txt"
cmp "$w/logs/pins-before.txt" "$w/logs/pins-after.txt"
python3 "$w/verify-c7.py" > "$w/logs/verify-c7.json"
python3 "$w/verify78.py" > "$w/route-table.txt"

python3 - "$w" <<'PY'
from pathlib import Path
import hashlib
import json
import sys

w = Path(sys.argv[1])
head = (w / "tested-sha").read_text().strip()
prior = (w / "baseline-sha").read_text().strip()
red = (w / "red-evidence-sha").read_text().strip()
remote = "https://github.com/Antokolos/NLBNavigator"
stats = json.loads((w / "logs/totals.json").read_text())
comparisons = json.loads((w / "logs/verify-c7.json").read_text())
rows = (w / "route-table.txt").read_text().splitlines()[:-1]
first_try = all(row["attempts"]["results"] == [0, 0, 0]
                for row in json.loads((w / "logs/routes.json").read_text()))
first_try_note = ("Все 22 пары прошли с первого запуска." if first_try
                  else "Первые ошибки и повторы перечислены в таблице попыток.")
report = f"""# Повторная проверка Draft PR #78 после замечания Ревьюера

Кандидат `{head}`, предыдущий HEAD `{prior}`, база main
`aa5f15e7517b38295879eeb473e3bf04df7d1230`.
[Draft PR #78]({remote}/pull/78) · [Issue #76]({remote}/issues/76) ·
[Предыдущее принятое доказательство]({remote}/tree/aba90d38b69534fb02d746e899aab9ba2171282c).

## Контракт неудачной загрузки

До исправления `Session::load()` удалял ожидающее состояние экрана до чтения
слота. Второй вызов отклонялся, при этом состояние игры из первого слота
оставалось загруженным. Повторная запись до обновления экрана использовала
UI-записи движка. После `update(0)` экран уже не получал ожидающее состояние
и публиковал другое значение в следующую запись.

Исправление сохраняет ожидающее состояние при отказе. Состояние заменяется
успешной загрузкой и потребляется экраном по прежнему протоколу. Тест
`failed_load` отдельно проверяет случай, когда экран уже применил успешную
загрузку и отказ не должен создавать ожидающее состояние.

| Сценарий | Старый HEAD после `update(0)` | Кандидат после `update(0)` |
|---|---|---|
| Успешный слот `start 2/3` с choices → отсутствующий слот | На экране page, повторная запись содержит page | На экране choices, обе повторные записи содержат choices |
| Экран `next 0/2`, успех `start 1/3` → повреждённый слот | На экране `start 0/3`, повторная запись содержит 0 | На экране `start 1/3`, обе повторные записи содержат 1 |

Проверки используют разные идентификаторы страниц фикстуры `start` и `next`.
До и после обновления проверены записи `page`, `vn.portion`, `vn.screen`.
Сохранения — синтетические слоты CTest. Красный прогон выполнил те же два
сценария с неизменённым продуктовым кодом, 0/2 и код CTest **8**.
Зелёный прогон — 2/2 и код **0**. Полный CTest — **19/19**, код **0**.
[Красный отчёт]({remote}/blob/{red}/REVIEW_REPORT.md) ·
[Зелёный CTest](logs/ctest-green.log) · [Код](logs/ctest-green.exit) ·
[Записи зелёных слотов](logs/slots-green.json) · [Полный CTest](logs/ctest-head.log).

## Повторная регрессия

C++ собран с `-DNLB_BUILD_TESTS=ON`. Python: {stats['python_passed']} успешно,
{stats['python_skipped']} Windows-only пропущены, код 0. Lua: 11/11,
все коды 0. Валидатор каталога, сохранения SDL, VN-порции, достижения и
реальный save/load INSTEAD #69 завершились с кодом 0 как наборы.
При отсутствии слота ожидаемый отказ раннера имеет код 1, сам INSTEAD
завершился с кодом 0.

D1–D5: {stats['matrix']['full']}/{stats['matrix']['full']} в основной сверке и
{stats['matrix']['choices']}/{stats['matrix']['choices']} для choices.
Проверка исходных JSONL/TSV подтвердила состояние сразу после команд слота
и оба перехода из восстановленной панели. Строгий SDL-сценарий исходного
дефекта #76 повторён с той же спецификацией, код 0.
[Матрица D1–D5](matrix/full-semantic.json) ·
[Исходные проверки choices](matrix/choices-primary-proof.json) ·
[Проверка #69](results/c6-final/instead.log) · [Достижения](results/achievement/scenarios/achievement-summary.json) ·
[Python](logs/python.log) · [Каталог](logs/catalog.log).

Пар Wolfman — {stats['routes']}, контрольных точек — {stats['checkpoints']}.
Сравнений текста — {comparisons['text_pairs']}, проверок advance_until —
{comparisons['advance_pairs']}. {first_try_note}
[Фактические коды всех попыток](logs/routes.json).

| Маршрут | Точки | Коды SDL / INSTEAD / сравнение |
|---|---:|---|
{chr(10).join(rows)}

## Воспроизводимость

Каждый процесс использовал изолированные HOME/XDG/TMPDIR и новый каталог
результатов. Графика — Xvfb 1920×1080×24 с `-noreset`, отдельный Openbox,
SDL через X11, звук отключён. Закреплённые SHA и чистота данных проверены
до и после прогона. Ветки main, UE и прежние evidence-ветки сохранены.
Локальная проверка Windows GUI пропущена.
[SHA до](logs/pins-before.txt) · [SHA после](logs/pins-after.txt) ·
[Версии](logs/versions.log) · [Метаданные](metadata.json) ·
[Контрольные суммы](SHA256SUMS.txt).

Файлы с суффиксом .part-001, .part-002 и далее объединяются по номерам.
Handoff. Повторное независимое ревью Draft PR #78 на `{head}`.
Первичные доказательства хранятся в отдельной ветке по AGENTS.md.
Решение о Ready и слиянии принимает Владелец.
"""
(w / "REVIEW_REPORT.md").write_text(report)
metadata = {
    "repository": "Antokolos/NLBNavigator", "draft_pr": 78, "issue": 76,
    "tested_head": head, "previous_head": prior,
    "main": "aa5f15e7517b38295879eeb473e3bf04df7d1230",
    "previous_evidence": "aba90d38b69534fb02d746e899aab9ba2171282c", "red_evidence": red,
    "pins": dict(line.split() for line in (w / "logs/pins-after.txt").read_text().splitlines()),
    "tools": dict(os="Debian 13.7 trixie amd64", gcc="14.2.0", cmake="3.31.6", python="3.12.14",
                  instead="3.5.2", sdl="3.4.18", sdl_image="3.2.4", sdl_ttf="3.2.2", sdl_mixer="3.2.4",
                  lua="LuaJIT 2.1.0+openresty20250117-2", xvfb="1920x1080x24 -noreset", openbox="3.6.1"),
    "stats": stats,
    "sha256": {"nlb_sdl": hashlib.sha256((w / "build/nlb_sdl").read_bytes()).hexdigest(),
               "runner": hashlib.sha256(Path("/workspace/nlb-issue76.nHxaHSiy/repo/tests/differential/run_route.py").read_bytes()).hexdigest()},
    "exit_codes": {"red_ctest": 8, "green_ctest": 0, "all_ctest": 0,
                   "matrix": 0, "catalog": 0, "python": 0, "instead_missing_slot_expected": 1},
}
(w / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
PY
