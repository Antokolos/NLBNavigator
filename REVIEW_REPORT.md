# Локальная приёмка парного Wolfman save/load

Тестировщик по issue #28. База `b1bab21377b859609890181eb18446c6d6dfb363`, проверенный коммит `87d05f4bfd48bb1262a353cea71f49b5dc13116a`.
Ветка `test/wolfman-paired-save-load`. Полностью прочитаны `AGENTS.md` и `CLAUDE.md`.
Изменения ограничены тестами и тестовой документацией. Пины сверены с каталогом.
[Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt).

## Матрица D1–D5

Матрица прошла, exit 0, 34 запусков раннеров, 16 положительных сравнений, 1196.473 с. [Команда](verification/matrix.command) · [Сводка](acceptance/save-load-summary.json) · [Лог](verification/matrix.log).

| Фаза | SDL / INSTEAD / сравнение | Вердикт |
|---|---|---|
| `baseline` | 0/0/0 | passed |
| `corpse-baseline` | 0/0/0 | passed |
| `ending` | 0/0/0 | passed |
| `cycles` | 0/0/0 | passed |
| `a0-write` | 0/0/0 | passed |
| `a1-roundtrip` | 0/0/0 | passed |
| `b2-roundtrip` | 0/0/0 | passed |
| `b3-roundtrip` | 0/0/0 | passed |
| `missing-slot` | 1/1/— | expected_rejection |
| `choices-live` | 0/0/0 | passed |
| `a0-restart` | 0/0/0 | passed |
| `resave` | 0/0/0 | passed |
| `a1-restart` | 0/0/0 | passed |
| `b2-restart` | 0/0/0 | passed |
| `b3-restart` | 0/0/0 | passed |
| `choices-restart-doctor` | 0/0/0 | passed |
| `choices-restart-corpse` | 0/0/0 | passed |

Для каждого положительного шага сверены подтверждения команд и фактическое состояние движков.
Пустой слот даёт ожидаемые коды 1/1 после проверки первичных записей.
Данные копий D3/D4/D5c и данные повторной записи приведены в той же сводке.
Для D5b измерен хеш результата после записи. Хеш входной копии до записи не наблюдался.

- [D1, insteadrc](acceptance/phases/baseline/instead/instead-appdata/insteadrc)
- [D5c, SDL JSONL](acceptance/phases/choices-live/nlbnavigator/state-log.jsonl)
- [D5c, INSTEAD TSV](acceptance/phases/choices-live/instead/instead-state.tsv)
- [Перезапуск и выбор второго варианта SDL](acceptance/phases/choices-restart-corpse/nlbnavigator/route-report.json)
- [Перезапуск и выбор второго варианта INSTEAD](acceptance/phases/choices-restart-corpse/instead/route-report.json)
- [Концовка, SDL](acceptance/phases/ending/nlbnavigator/route-report.json)
- [Концовка, INSTEAD](acceptance/phases/ending/instead/route-report.json)

## Сборка, CTest и однодвижковые проверки

| Проверка | Exit |
|---|---:|
| [Статический план 17 пар фаз](verification/static.log) | 0 |
| [Unit-тесты, включая изоляцию процессов](verification/unit.log) | 0 |
| [validate_catalog.py](verification/catalog-validation.log) | 0 |
| [git diff --check](verification/diff.log) | 0 |
| [CMake configure](verification/configure.log) | 0 |
| [Сборка SDL и тестов](verification/build.log) | 0 |
| [19 CTest](verification/ctest.log) | 0 |
| [Штатная #68](verification/legacy68.log) | 0 |
| [Штатная #69](verification/legacy69.log) | 0 |
| [11 сценариев Lua](verification/lua.log) | 0 |

Linux-наблюдатель проверен на реальных дочерних процессах с setsid и игнорированием SIGTERM.
Unit-тест проверяет случай выхода ведущего процесса раньше потомка, ожидание после SIGKILL
и сохранение соседнего процесса. Действующий Lua-стенд исполнен через C API установленной LuaJIT.

## Каталог Wolfman

Итог 22/22. Первичная полная попытка — exit 1. Диагностические повторы сохранены отдельно от исходных результатов.
[Все фактические коды](verification/catalog-verified.json) · [Первая попытка](verification/catalog-results.json).

| Маршрут | Первая попытка SDL / INSTEAD / сравнение | Повтор | Итог |
|---|---|---|---|
| `wolfman-police-hospital-corpse-ending41` | 0/0/0 | — | прошёл |
| `wolfman-police-hospital-doctor` | 0/0/0 | — | прошёл |
| `wolfman-guard-high-wolves-talk` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-left` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-two-left` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-page25-bypass` | 0/0/0 | — | прошёл |
| `wolfman-eat-robber` | 0/0/0 | — | прошёл |
| `wolfman-opening` | 0/0/0 | — | прошёл |
| `wolfman-guard-low-wolfiness-escape` | 0/1/— | 0/0/0 | прошёл |
| ↳ журналы | [stderr](catalog/wolfman-guard-low-wolfiness-escape/logs/nlbnavigator/stderr.log) · [stderr](catalog/wolfman-guard-low-wolfiness-escape/logs/instead/stderr.log) | — | — |
| ↳ журналы | [stderr](catalog-retry/wolfman-guard-low-wolfiness-escape/logs/instead/stderr.log) | — | — |
| `wolfman-forest-wolfiness-one-kalina-ending34` | 0/0/0 | — | прошёл |
| `wolfman-guard-high-wolves-talk-ending38` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-two-right` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-two-page24-bypass` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-page18-bypass` | 0/0/0 | — | прошёл |
| `wolfman-chase-robber` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-one-hawthorn-ending39` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-one-rowan-ending34` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-three-ending37` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-right` | 0/0/0 | — | прошёл |
| `wolfman-guard-high-wolves-attack` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-two-page18-bypass` | 0/0/0 | — | прошёл |
| `wolfman-police-hospital-corpse` | 0/0/0 | — | прошёл |

Post-merge CI базового main №46390326571 завершился Failure. По проверке Ревьюера
INSTEAD на `wolfman-forest-wolfiness-zero-right` не прошёл `xwininfo` с лимитом 3 секунды.
Существующие локальные сообщения X11 сохранены в stdout/stderr соответствующих попыток.
Диагностика общей нестабильности раннера остаётся отдельной задачей.
В первом прогоне тестового набора наблюдатель обнаружил отдельный потомок dbus-launch. Затем тестовый лаунчер получил собственную D-Bus-сессию, а проверка завершения потомков сохранилась.
[Журналы первого коммита](https://github.com/Antokolos/NLBNavigator/blob/4a0287778c04b319b536a97aaca2d6ab048fc468/REVIEW_REPORT.md).
При остановке раннего координатора каталога три его наблюдателя завершили свои деревья, записали clean=true и остались под PID 1 в состоянии zombie. Это следствие порядка ручной остановки старой попытки. [Состояния процессов](verification/prior-cancelled-processes.txt).
[Post-merge CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46390326571).

Файлы с суффиксом `.part-001.txt` и далее объединяются в порядке `PARTS.json`.

Handoff. Продолжай issue #28 на `87d05f4bfd48bb1262a353cea71f49b5dc13116a` как Тестировщик. Сверяй локальный набор с исходной приёмкой PR #78. При новых прогонах публикуй распакованные первичные данные в отдельной evidence-ветке по AGENTS.md. Интеграция в CI требует отдельного согласования.

## Публикация ветки

Ветка `test/wolfman-paired-save-load` опубликована, push exit 0.
Попытка создать Draft PR через `gh` завершилась с exit 1. В облачной среде `api.github.com` отсутствует в списке разрешённых хостов. [Журнал](verification/pr-create.log) · [Текст Draft PR](verification/pr-body.md).
[Функциональная ветка](https://github.com/Antokolos/NLBNavigator/tree/test/wolfman-paired-save-load) · [Проверка полного набора](verification/final-validation.log).
