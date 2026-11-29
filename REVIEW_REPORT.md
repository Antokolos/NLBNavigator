# Повторная проверка Draft PR #78 после замечания Ревьюера

Кандидат `5bcaf50b81357adc3163beccb62944c3576f1b96`, предыдущий HEAD `3d312618b77f3ec62f97e9bdc7b56ed585ce2254`, база main
`aa5f15e7517b38295879eeb473e3bf04df7d1230`.
[Draft PR #78](https://github.com/Antokolos/NLBNavigator/pull/78) · [Issue #76](https://github.com/Antokolos/NLBNavigator/issues/76) ·
[Предыдущее принятое доказательство](https://github.com/Antokolos/NLBNavigator/tree/aba90d38b69534fb02d746e899aab9ba2171282c).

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
[Красный отчёт](https://github.com/Antokolos/NLBNavigator/blob/d9b06c657910b8c5e3f0566d09c11bd90b0d5ecd/REVIEW_REPORT.md) ·
[Зелёный CTest](logs/ctest-green.log) · [Код](logs/ctest-green.exit) ·
[Записи зелёных слотов](logs/slots-green.json) · [Полный CTest](logs/ctest-head.log).

## Повторная регрессия

C++ собран с `-DNLB_BUILD_TESTS=ON`. Python: 158 успешно,
18 Windows-only пропущены, код 0. Lua: 11/11,
все коды 0. Валидатор каталога, сохранения SDL, VN-порции, достижения и
реальный save/load INSTEAD #69 завершились с кодом 0 как наборы.
При отсутствии слота ожидаемый отказ раннера имеет код 1, сам INSTEAD
завершился с кодом 0.

D1–D5: 154/154 в основной сверке и
27/27 для choices.
Проверка исходных JSONL/TSV подтвердила состояние сразу после команд слота
и оба перехода из восстановленной панели. Строгий SDL-сценарий исходного
дефекта #76 повторён с той же спецификацией, код 0.
[Матрица D1–D5](matrix/full-semantic.json) ·
[Исходные проверки choices](matrix/choices-primary-proof.json) ·
[Проверка #69](results/c6-final/instead.log) · [Достижения](results/achievement/scenarios/achievement-summary.json) ·
[Python](logs/python.log) · [Каталог](logs/catalog.log).

Пар Wolfman — 22, контрольных точек — 762.
Сравнений текста — 551, проверок advance_until —
53. Все 22 пары прошли с первого запуска.
[Фактические коды всех попыток](logs/routes.json).

| Маршрут | Точки | Коды SDL / INSTEAD / сравнение |
|---|---:|---|
| [wolfman-opening](results/wolfman-opening/comparison-report.json) | 7 | 0/0/0 |
| [wolfman-eat-robber](results/wolfman-eat-robber/comparison-report.json) | 26 | 0/0/0 |
| [wolfman-chase-robber](results/wolfman-chase-robber/comparison-report.json) | 27 | 0/0/0 |
| [wolfman-forest-wolfiness-zero-right](results/wolfman-forest-wolfiness-zero-right/comparison-report.json) | 34 | 0/0/0 |
| [wolfman-forest-wolfiness-zero-left](results/wolfman-forest-wolfiness-zero-left/comparison-report.json) | 33 | 0/0/0 |
| [wolfman-forest-wolfiness-two-right](results/wolfman-forest-wolfiness-two-right/comparison-report.json) | 34 | 0/0/0 |
| [wolfman-forest-wolfiness-two-left](results/wolfman-forest-wolfiness-two-left/comparison-report.json) | 32 | 0/0/0 |
| [wolfman-forest-wolfiness-two-page18-bypass](results/wolfman-forest-wolfiness-two-page18-bypass/comparison-report.json) | 30 | 0/0/0 |
| [wolfman-forest-wolfiness-two-page24-bypass](results/wolfman-forest-wolfiness-two-page24-bypass/comparison-report.json) | 32 | 0/0/0 |
| [wolfman-forest-wolfiness-zero-page18-bypass](results/wolfman-forest-wolfiness-zero-page18-bypass/comparison-report.json) | 31 | 0/0/0 |
| [wolfman-forest-wolfiness-zero-page25-bypass](results/wolfman-forest-wolfiness-zero-page25-bypass/comparison-report.json) | 32 | 0/0/0 |
| [wolfman-guard-high-wolves-talk](results/wolfman-guard-high-wolves-talk/comparison-report.json) | 35 | 0/0/0 |
| [wolfman-guard-high-wolves-attack](results/wolfman-guard-high-wolves-attack/comparison-report.json) | 33 | 0/0/0 |
| [wolfman-guard-low-wolfiness-escape](results/wolfman-guard-low-wolfiness-escape/comparison-report.json) | 46 | 0/0/0 |
| [wolfman-police-hospital-doctor](results/wolfman-police-hospital-doctor/comparison-report.json) | 40 | 0/0/0 |
| [wolfman-police-hospital-corpse](results/wolfman-police-hospital-corpse/comparison-report.json) | 30 | 0/0/0 |
| [wolfman-guard-high-wolves-talk-ending38](results/wolfman-guard-high-wolves-talk-ending38/comparison-report.json) | 39 | 0/0/0 |
| [wolfman-forest-wolfiness-three-ending37](results/wolfman-forest-wolfiness-three-ending37/comparison-report.json) | 40 | 0/0/0 |
| [wolfman-forest-wolfiness-one-rowan-ending34](results/wolfman-forest-wolfiness-one-rowan-ending34/comparison-report.json) | 42 | 0/0/0 |
| [wolfman-forest-wolfiness-one-kalina-ending34](results/wolfman-forest-wolfiness-one-kalina-ending34/comparison-report.json) | 42 | 0/0/0 |
| [wolfman-forest-wolfiness-one-hawthorn-ending39](results/wolfman-forest-wolfiness-one-hawthorn-ending39/comparison-report.json) | 44 | 0/0/0 |
| [wolfman-police-hospital-corpse-ending41](results/wolfman-police-hospital-corpse-ending41/comparison-report.json) | 53 | 0/0/0 |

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
Handoff. Повторное независимое ревью Draft PR #78 на `5bcaf50b81357adc3163beccb62944c3576f1b96`.
Первичные доказательства хранятся в отдельной ветке по AGENTS.md.
Решение о Ready и слиянии принимает Владелец.
