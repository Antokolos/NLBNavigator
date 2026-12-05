# Wolfman D1–D5 в обязательном CI

Локальный вердикт **PASS** на `de4f65887f145f61fa8aef14e71bc5054b0818d0`. Проверяемая база `d0a4b7cd843dc073f4944eca404cb9cf58390f24`.
Роль Разработчик. `AGENTS.md` и `CLAUDE.md` прочитаны и сверены с актуальным main.
Область работы — интеграция CI и тесты её контракта. [Draft PR #84](https://github.com/Antokolos/NLBNavigator/pull/84)

## Локальная проверка

Developer v2 `cecfgver_6b141e040d3c819688da6c450ae4766d`, Debian 13.7, Python 3.12.14,
Pillow 13.0.0, INSTEAD 3.5.2. SHA-256 собранного плеера — `f5772e357fd4dc972e5d53847c1da0925122299d577d85c28c58f0950f73b434`.
Maintenance и активация штатные. Сборка свежая. [Манифест](build/build-manifest.json) · [Версии и линковка](matrix/launch/environment.log)

| Проверка | Код |
|---|---:|
| `tree` | 0 |
| `maintenance` | 0 |
| `activation` | 0 |
| `run-directory` | 0 |
| `build` | 0 |
| `ctest` | 0 |
| `python` | 0 |
| `lua` | 0 |
| `catalog` | 0 |
| `static` | 0 |
| `actionlint` | 0 |
| `diff-check` | 0 |
| `matrix` | 0 |
| `pack` | 0 |
| `verify-package` | 0 |
| `report` | 0 |
| `final-tree` | 0 |

CTest 19/19, Python 250 всего с 18 Windows-пропусками, Lua 11/11,
каталог 22 маршрута, статическая матрица 17 фаз. Один полный runtime-прогон
на этом SHA занял 892.609 с. Фаз — 17,
исходов движков — 34, сравнений — 16.
Коды и семантика подтверждены валидатором пакета и тем же валидатором из перенесённой копии в `report`.
В D5a SDL подтвердил точный отказ `menu:1`, INSTEAD подтвердил отправку F9 через X11.
Получение F9 игрой имеет статус `unobserved`. D5b сохраняет наблюдаемость только после перезаписи.
[Сводка матрицы](matrix/save-load-summary.json) · [D5a SDL JSONL](matrix/phases/missing-slot/nlbnavigator/state-log.jsonl) · [D5a INSTEAD TSV](matrix/phases/missing-slot/instead/instead-state.tsv) · [D5a ввод X11](matrix/phases/missing-slot/logs/instead/x11-input.jsonl) · [Сравнение ending](matrix/phases/ending/comparison-report.json) · [Проверка пакета](commands/verify-package.log)

## Первые отказы

У кандидата `d1ca08bdf1fe3cf7db77df289756f901508bb8a0` Python discovery вернул код 1 из-за прежнего
распаковывания результата селектора в тесте общих префиксов. Начатый runtime был
остановлен штатным SIGTERM с кодом 143. Оба наблюдателя подтвердили очистку.
Изменение теста префиксов входит в финальный кандидат. [Первый Python-журнал](first-attempt/commands/python.log)
· [Коды первой попытки](first-attempt/commands/exit-codes.tsv) · [Частичная матрица](first-attempt/matrix/save-load-summary.json)

На `1e0edc4dbbc295a3eecc603009b43ff8c7e6ff06` матрица прошла за 897.267 с.
Валидатор пакета и `report` вернули 1. Фаза `ending` использует собственный ID первого
чекпоинта, который координатор сохраняет под ключом `title`. Исправление повторяет это
сопоставление и включает регрессионный тест. Исправленный валидатор прочитал сохранённый
пакет на прежнем SHA. Новый функциональный прогон выполнен один раз на исправленном SHA.
[Первый отказ валидатора](validator-first-failure/commands/verify-package.log)
· [Журнал report](validator-first-failure/commands/report.log)
· [Чтение сохранённого пакета после исправления](validator-first-failure/fixed-validator.log)

## Штатный CI

Первая попытка CI №286 на head `de4f65887f145f61fa8aef14e71bc5054b0818d0` завершилась со статусом **FAILURE**. Merge checkout — `2a3dd3e48a6f27cddf0faf4894afd625b9c2744d`. Подробности отсутствующих или неуспешных заданий указаны в сверке. [GitHub Actions](https://github.com/Antokolos/NLBNavigator/actions/runs/47562555820) · [Сверка по API](ci-readback.md) · [Задания](ci-jobs.json) · [Артефакты](ci-artifacts.json).

Рабочие refs сверены до и после CI. [До публикации доказательств](refs-pre-evidence.tsv) · [После CI](refs-after-ci.tsv).

В CI единственный функциональный отказ матрицы — D5a `missing-slot`. Все 16 положительных фаз прошли. Координатор, report и gate вернули 1. Точная внутренняя причина пока не подтверждена. [Первичная диагностика CI](CI286_D5A.md).

## Прочтение доказательств

Манифест пакета связан с локальными `run_id` и `run_attempt`, фактическим checkout, пинами
и SHA-256 SDL. Значения локального контекста обозначают локальный запуск. Штатный CI
создаёт отдельный собственный контекст. Защищённые модули рецепта совпадают с
`7908b0f0385e53e65a0256e815a8d31eff2b3d07`. [Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt)
