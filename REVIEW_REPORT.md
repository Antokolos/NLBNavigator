# Проверка уточнений PR #82

Кандидат `618c1f30d54d77b75d9b6710dbc0be0ac094e376`. Проверенный ранее HEAD `dd97e63ac3b40dfd155e4b201d416eaefeb3fbff`, база `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. Работа выполнена в роли Разработчика в согласованном объёме облачной обвязки и документации. [Draft PR #82](https://github.com/Antokolos/NLBNavigator/pull/82) · [Предыдущая приёмка](https://github.com/Antokolos/NLBNavigator/blob/e036c64ede133b8a1805cf4b5a42ca4f9fabaaad/REVIEW_REPORT.md)

## Исправления

- Общая проверка перед `source` сверяет канонические пути, владельца и права записи, границу монтирования, манифест и `ready.json` с проверенным Git-рецептом. Установленные `activate.sh`, `common.py` и `dependencies.lock` сравниваются с копиями из checkout. Она применяется в четырёх обёртках и в Doctor. Setup использует тот же механизм на стадии подготовки, когда атомарный `ready.json` ещё не создан.
- Maven проверяет взаимную раздельность checkout NLB, checkout NLBNavigator, установочного префикса и корня результатов до создания `task.*`. После отрицательной проверки искусственный checkout сохранил прежний состав и mtime файлов, каталог результатов остался пустым.
- `lua-run.c` вошёл в `recipe_files`. Поля Setup и Start skill каждого профиля указывают один SHA. Документация отката различает прежнюю рабочую установку Tester `/workspace/nlb-environment` и значение старого Setup `/tmp/nlb-cloud-env-v1`.

## Фактические прогоны

Оба Setup выполнены в новых префиксах на существующем базовом образе Debian 13.7 trixie amd64. Для параллельной подготовки профилей задано по одному заданию сборки. Единственный функциональный smoke выполнен в Tester после завершения подготовки Developer.

| Проверка | Итог |
|---|---|
| Новый Setup Developer | 0, 286.670 с · [журнал](logs/developer/setup.log) |
| Новый Setup Tester | 0, 238.507 с · [журнал](logs/tester/setup.log) |
| Maintenance/Doctor Developer и Tester | 0/0 · [журнал](logs/tester/maintenance.log) |
| Проверки защит | 0, 8/8 · [журнал](logs/guards.log) |
| Целевые отрицательные проверки | 0, 9 дочерних отказов с кодом 1 · [журнал](logs/negative-probes.log) |
| Свежая CMake/Ninja-сборка Tester | 0, `nlb_main`, `nlb_sdl`, `nlb_save_portion_test` · [журнал](logs/tester/build.log) |
| CTest | 0, 19/19 · [журнал](logs/tester/ctest.log) |
| Python unittest | 0, 196 прошли, 18 Windows-пропусков · [журнал](logs/tester/python.log) |
| Lua lifecycle | 0, 11/11 · [журнал](logs/tester/lua.log) |
| Один парный `wolfman-opening` | 0/0/0, по 7 шагов на обоих движках · [журнал](logs/tester/opening.log) |
| Проверка путей Maven с реальным Developer и checkout NLB | 0 · [журнал](logs/maven-preflight.log) |
| `git diff --check` и проверка синтаксиса | 0 · [журнал](logs/static.log) |

Подставной `activate.sh` отклонён всеми четырьмя обёртками и Doctor. Ни в одном испытании подставная активация не создала контрольный файл. Symlink на префикс, symlink на маркер, неправильный маркер и вложенный Maven-корень отклонены с кодом `1`. [Исходные команды, коды, stderr и наличие контрольных файлов](logs/negative-exit-codes.jsonl)

Doctor подтвердил Openbox и EWMH, 1920×1080×24, декодируемый PNG, `x11` и dummy audio. Сверка инвентаризаций до и после Maintenance и дальнейших прогонов прошла на обоих префиксах. В парном `wolfman-opening` компаратор сопоставил семь контрольных точек, `ok=true`, `errors=[]`. Наблюдатели подтвердили завершение процессов и отсутствие оставшихся потомков. [Сравнение](runs/task.dGYxX8ON/comparison-report.json) · [SDL JSONL](runs/task.dGYxX8ON/nlbnavigator/state-log.jsonl) · [INSTEAD TSV](runs/task.dGYxX8ON/instead/instead-state.tsv) · [Коды](runs/task.dGYxX8ON/exit-codes.tsv)

Для Developer проверены Corretto `21.0.13.1+2-LTS`, Maven `3.9.9` и положительная проверка путей с checkout NLB. Полный Maven `package` оставлен для входной приёмки нового опубликованного снимка Developer. Контракт сборки Maven сохранён, включая Wagon, CA и изоляцию Surefire. Результат 336 тестов относится к предыдущей приёмке на `dd97e63`. [Версия Maven](logs/developer/maven-version.log) · [Предыдущий полный Maven](https://github.com/Antokolos/NLBNavigator/blob/e036c64ede133b8a1805cf4b5a42ca4f9fabaaad/runs/task.O4jhEYY7/maven.log)

Установочные префиксы проверки отдельны от действующей среды. Входная приёмка восстановленных новых снимков Codex остаётся отдельным этапом после решений Владельца. По поручению функциональная проверка ограничена одним парным opening, полный каталог и D1–D5 не повторялись. Первичные доказательства опубликованы текстом, без снимков профилей и бинарных сборок. ANSI-оформление исключено. Части логов `.part-001`, `.part-002` читаются в порядке номера.

[Developer Setup](codex/developer-setup.sh) · [Developer Start skill](codex/developer-start-skill.md) · [Tester Setup](codex/tester-setup.sh) · [Tester Start skill](codex/tester-start-skill.md) · [Откат](ROLLBACK.md) · [Handoff](HANDOFF.md)
