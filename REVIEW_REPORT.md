# PR №82 — окончательная холодная приёмка Tester

Независимая холодная приёмка пройдена. Обе заранее назначенные штатные пары завершились с `0/0/0`.

Проверенный HEAD `7908b0f0385e53e65a0256e815a8d31eff2b3d07`, `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`, `UE` `67f7de82bf8007c680908d98d0c8033517a52cde`. Роль — Тестировщик. `AGENTS.md` и `CLAUDE.md` прочитаны целиком и сверены с main. Использован заключительный Handoff Разработчика. API подтвердил открытый Draft, CI №284, попытку 1 и 28/28 успешных заданий. [Draft PR](https://github.com/Antokolos/NLBNavigator/pull/82) · [CI №284](https://github.com/Antokolos/NLBNavigator/actions/runs/47407431020) · [Исходный Handoff](references/DEVELOPER_HANDOFF.md) · [Refs](logs/refs-before.tsv)

## Команды и результаты

Использован ранее отказавший контейнер Tester. Новый точный checkout, холодный префикс, корень запусков и профили созданы в отдельном scratch. Начальное отсутствие нового префикса проверено до Setup. Для каждого вызова использована отдельная чистая оболочка, штатный доступ к HTTPS и проверка TLS. Рецепт скачал подписанный снимок Debian и закреплённые архивы. Системные пакеты отдельно не устанавливались. [Подготовка](logs/00-preflight.log) · [Чистая оболочка](audit/in-clean-shell.sh)

| Проверка | Exit | Время, с | Первичные данные |
| --- | ---: | ---: | --- |
| `bash tools/cloud/setup.sh --profile tester` | `0` | 120.637 | [Команда](logs/01-setup.command) · [Журнал](logs/01-setup.log) |
| Снимок нового префикса после Setup | `0` | 2.683 | [Команда](logs/02-inventory-before.command) · [Журнал](logs/02-inventory-before.log) |
| Проверка install key, recipe_files, pins и Java-слоя | `0` | 0.793 | [Команда](logs/02-verify-prefix.command) · [Журнал](logs/02-verify-prefix.log) |
| `bash tools/cloud/maintenance.sh --check tester` | `0` | 2.159 | [Команда](logs/03-maintenance.command) · [Журнал](logs/03-maintenance.log) |
| `bash tools/cloud/doctor.sh` | `0` | 1.683 | [Команда](logs/04-doctor.command) · [Журнал](logs/04-doctor.log) |
| Девять `tools/cloud/tests/test_guards.py` | `0` | 1.189 | [Команда](logs/05-guards.command) · [Журнал](logs/05-guards.log) |
| Регрессия частичного вывода SDL | `0` | 0.321 | [Команда](logs/06-sdl-regression.command) · [Журнал](logs/06-sdl-regression.log) |
| `bash tools/cloud/maintenance.sh --new-run` | `0` | 0.113 | [Команда](logs/07-allocate.command) · [Журнал](logs/07-allocate.log) |
| `bash tools/cloud/build.sh <build>` | `0` | 41.995 | [Команда](logs/08-build.command) · [Журнал](logs/08-build.log) |
| Независимая сверка `build-manifest.json` | `0` | 0.797 | [Команда](logs/09-build-provenance.command) · [Журнал](logs/09-build-provenance.log) |
| `bash tools/cloud/smoke.sh <nlb_sdl>`, пара №1 | `0` | 60.501 | [Команда](logs/10-smoke-first.command) · [Журнал](logs/10-smoke-first.log) |
| Сверка сохранённых результатов пары №1 | `0` | 0.049 | [Команда](logs/11-verify-first.command) · [Журнал](logs/11-verify-first.log) |
| `bash tools/cloud/smoke.sh <nlb_sdl>`, пара №2 | `0` | 60.681 | [Команда](logs/12-smoke-second.command) · [Журнал](logs/12-smoke-second.log) |
| Сверка сохранённых результатов пары №2 | `0` | 0.056 | [Команда](logs/13-verify-second.command) · [Журнал](logs/13-verify-second.log) |
| Сверка порядка двух прогонов и общего бинарника | `0` | 0.046 | [Команда](logs/14-two-pairs.command) · [Журнал](logs/14-two-pairs.log) |
| Сверка обоих префиксов, `git diff --check` | `0` | 8.889 | [Команда](logs/14-after.command) · [Журнал](logs/14-after.log) |

## Установка и происхождение сборки

Новый install key `6b4695cc4b231fc9bb15078c01893d7e1c5a2313f5fdc5b22779e80bdeaaccc5` пересчитан по фактическому ABI контейнера и манифесту. Все 18 записей `recipe_files` сверены с Git. Для `tests/differential/instead_x11.py` подтверждён SHA-256 `ed5fbb9805f4432e41a4ea1b917bddc55e6c394f44349a421483c9411c2f0a67`. Маркеры `manifest.json` и `ready.json` совпали побайтно. Java-слоя в новом Tester-префиксе нет. Системная Java вне префикса обнаружена по пути `/usr/bin/java`. [Манифест установки](after-markers/ready.json) · [Сверка рецепта](logs/02-verify-prefix.log)

Закреплены `wolfman` `888b4b7a7a564693274f53341728ee9f3b4c2879`, `instead-export` `0db8d2c611faa596987baaf041763ef6c9282484` и базовая тема `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e`. Проверены соответствующие checkout и подмодули. [Метаданные](metadata.json)

Свежая сборка включает `nlb_main`, `nlb_sdl` и `nlb_save_portion_test`. SHA-256 фактически запущенного `nlb_sdl` — `d5b096b3c465f5bcbccb4c3102d6108806d48d6671630a79fbd79c0a0716c914`. В build-manifest подтверждены точный HEAD, новый ключ и хеш этого бинарника. [Build manifest](build/build-manifest.json) · [Сверка сборки](logs/09-build-provenance.log) · [ldd](build/nlb-sdl-ldd.txt)

В запусках Doctor проверены реальные библиотеки SDL3, SDL_Init на X11 с dummy audio, PNG 1920×1080, готовность Openbox по EWMH и startup-маркеру, а также завершение потомков. [Doctor 1](runs/doctor.Q3HfPYyW/x11/process.json) · [Doctor 2](runs/doctor.fjYuqf6r/x11/process.json) · [Doctor 3](runs/doctor.nDWn3naS/x11/process.json)

Инвентаризации нового префикса до и после совпали, SHA-256 `4a8166e064516596a2ec9c0851a6480106f9468c983d93079e0afa9ed30938c4`. Инвентаризации прежнего префикса тоже совпали с исходным снимком, SHA-256 `72f4deb6162448d25df74e0edebbe74ee87f44903be9b64996e47fdbc8f0a115`. Сверка включает хеши файлов, режимы, владельца, цели ссылок, inode и mtime. Для восстановления полных JSONL соедините части в порядке `PARTS.json`. [Сверка](logs/14-after.log) · [Части инвентаря](inventory/PARTS.json)

## Две штатные пары

Первая попытка полностью зафиксирована перед запуском второй. Профили и каталоги вывода раздельные. Использованы штатные тайм-ауты и один проверенный бинарник.

| Пара | INSTEAD / SDL / comparator | Отчёты и первичные данные |
| --- | --- | --- |
| 1 | `0/0/0` | [Коды](runs/task.hWpvEGK3/exit-codes.tsv) · [INSTEAD](runs/task.hWpvEGK3/instead/route-report.json) · [TSV](runs/task.hWpvEGK3/instead/instead-state.tsv) · [SDL](runs/task.hWpvEGK3/nlbnavigator/route-report.json) · [SDL JSONL](runs/task.hWpvEGK3/nlbnavigator/state-log.jsonl) · [Компаратор](runs/task.hWpvEGK3/comparison-report.json) · [Сверка](logs/10-smoke-first.verification.json) |
| 2 | `0/0/0` | [Коды](runs/task.18DdYnvn/exit-codes.tsv) · [INSTEAD](runs/task.18DdYnvn/instead/route-report.json) · [TSV](runs/task.18DdYnvn/instead/instead-state.tsv) · [SDL](runs/task.18DdYnvn/nlbnavigator/route-report.json) · [SDL JSONL](runs/task.18DdYnvn/nlbnavigator/state-log.jsonl) · [Компаратор](runs/task.18DdYnvn/comparison-report.json) · [Сверка](logs/12-smoke-second.verification.json) |

| Пара | Openbox ready, с | Запуск INSTEAD, с | Окно видно, с | Title render_ack, с | SDL Openbox |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | 0.418457 | 0.418884 | 0.957219 | 2.975723, seq=4 | EWMH и startup-маркер. [INSTEAD X11](runs/task.hWpvEGK3/instead/x11-diagnostics.jsonl) · [SDL stdout](runs/task.hWpvEGK3/logs/nlbnavigator/stdout.log) |
| 2 | 0.344811 | 0.345133 | 0.863233 | 2.874824, seq=4 | EWMH и startup-маркер. [INSTEAD X11](runs/task.18DdYnvn/instead/x11-diagnostics.jsonl) · [SDL stdout](runs/task.18DdYnvn/logs/nlbnavigator/stdout.log) |

Во всех отчётах обеих пар подтверждены семь точных шагов от `title` до `robbery-choices`, `ok=true` и `errors=[]`. Все выполненные этапы подтвердили `clean=true` и `leftover=false`. Оба INSTEAD startup-маркера — новые обычные пустые файлы, как и startup-маркеры SDL. Оба набора HOME имеют режим `0700`. Тайм-аут SDL в этой серии не возник. Целевая регрессия отдельно проверила исходные байты с невалидным UTF-8, строку и отсутствие вывода.

Приёмка относится к окончательному рецепту в прежнем контейнере Tester. Первоначальный непостоянный тайм-аут SDL остаётся без установленной причины. Полный runtime-каталог, runtime D1–D5 и Maven вне объёма этого задания. Входная проверка совершенно нового чата с опубликованной средой проводится отдельно.

[Handoff](HANDOFF.md) · [Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt)
