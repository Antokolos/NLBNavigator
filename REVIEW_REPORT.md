# PR №82 — окончательная независимая проверка в Tester

## Вердикт

Локальная функциональная приёмка **заблокирована**. Из двух обязательных пар полностью прошла вторая. Первую остановил тайм-аут `nlb_sdl`. INSTEAD подтвердил исправленную последовательность Openbox в 2 из 2 прогонов.

Проверенный HEAD `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b`, `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`, `UE` `67f7de82bf8007c680908d98d0c8033517a52cde`. Роль — Тестировщик. В точном checkout полностью прочитаны `AGENTS.md` и `CLAUDE.md` и сверены с main. Отдельно прочитан Handoff Разработчика. GitHub API подтвердил открытый Draft и CI №283 на этом HEAD. CI завершился с первой попытки, 28/28 jobs. [Draft PR №82](https://github.com/Antokolos/NLBNavigator/pull/82) · [CI №283](https://github.com/Antokolos/NLBNavigator/actions/runs/47305856936) · [Handoff](references/HANDOFF.md) · [Refs](logs/refs-before.tsv)

## Среда, сборка и команды

Использован прежний контейнер Tester и холодный префикс из исходной приёмки. Сборка выполнена в отдельном новом каталоге из нового чистого checkout. Каждый smoke запущен из отдельной чистой Bash-оболочки с приватными HOME/XDG/TMPDIR и собственным новым корнем вывода. Первый результат проверен и записан до вызова второго. В обоих применён штатный `smoke.sh` без искусственной задержки, диагностического `LD_PRELOAD`, принудительного программного рендерера и автоматических повторов. [Параметры среды](metadata.json) · [Изоляция оболочки](audit/in-clean-shell.sh) · [Проверка checkout](logs/checkout.log)

| Команда | Exit | Время, с | Первичные данные |
| --- | ---: | ---: | --- |
| `bash tools/cloud/maintenance.sh --check tester` | `0` | 1.497 | [Команда](logs/01-maintenance.command) · [Журнал](logs/01-maintenance.log) |
| `bash tools/cloud/maintenance.sh --new-run` | `0` | 0.113 | [Команда](logs/02-new-build-run.command) · [Журнал](logs/02-new-build-run.log) |
| `bash tools/cloud/build.sh <новый каталог>/build` | `0` | 41.737 | [Команда](logs/03-build.command) · [Журнал](logs/03-build.log) |
| Сверка build-manifest, плеера, ключа и pins | `0` | 0.079 | [Команда](logs/04-build-provenance.command) · [Журнал](logs/04-build-provenance.log) |
| `bash tools/cloud/smoke.sh <build>/nlb_sdl`, запуск 1 | `1` | 205.370 | [Команда](logs/05-smoke-first.command) · [Журнал](logs/05-smoke-first.log) |
| `bash tools/cloud/smoke.sh <build>/nlb_sdl`, запуск 2 | `0` | 60.811 | [Команда](logs/06-smoke-second.command) · [Журнал](logs/06-smoke-second.log) |
| Девять целевых тестов Openbox | `0` | 0.542 | [Команда](logs/07-openbox-tests.command) · [Журнал](logs/07-openbox-tests.log) |
| `git diff --check` и чистота checkout | `0` | 0.085 | [Команда](logs/08-static.command) · [Журнал](logs/08-static.log) |

Собраны `nlb_main`, `nlb_sdl` и `nlb_save_portion_test`. Ключ среды `90b19b4ed67563608c4e9c62eaa1ce63600c3076f08c7e8143fbb4cf0474b24a` совпадает с `ready.json`. SHA-256 `nlb_sdl` `069d23eaea2b69c13fb5861f859bd3ba482187e4aecc34892d1c0481251e5e19` подтверждён независимым чтением бинарника. [Манифест](build/build-manifest.json) · [Сверка](logs/04-build-provenance.log) · [Реальные пути библиотек](build/nlb-sdl-ldd.txt)

Инвентаризации до и после совпали побайтно, включая хеши файлов и метаданные кроме `atime`. Обе содержат 16806 записей и имеют SHA-256 `72f4deb6162448d25df74e0edebbe74ee87f44903be9b64996e47fdbc8f0a115`. У `ready.json` и `manifest.json` одинаковый SHA-256 `0585ae02079e10bddacff2fd4d1bfb26bb809079cf57d79a8663a4de276f6fd7`. Проверены `wolfman` `888b4b7a7a564693274f53341728ee9f3b4c2879`, `instead-export` `0db8d2c611faa596987baaf041763ef6c9282484` и базовая тема `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e`. [До](logs/prefix-before.log) · [После](logs/prefix-after.log) · [Порядок частей](inventory/PARTS.json)

## Результаты двух штатных smoke

| Запуск | INSTEAD / NLBNavigator / comparator | Отчёты и первичные состояния |
| --- | --- | --- |
| 1 | `0/1/—` | [Коды](runs/task.wvG60zuK/exit-codes.tsv) · [Отчёт INSTEAD](runs/task.wvG60zuK/instead/route-report.json) · [TSV](runs/task.wvG60zuK/instead/instead-state.tsv) · [stderr SDL](runs/task.wvG60zuK/logs/nlbnavigator/stderr.log) · [Сверка](logs/05-smoke-first.verification.json) |
| 2 | `0/0/0` | [Коды](runs/task.wyXVVakh/exit-codes.tsv) · [Отчёт INSTEAD](runs/task.wyXVVakh/instead/route-report.json) · [TSV](runs/task.wyXVVakh/instead/instead-state.tsv) · [Отчёт SDL](runs/task.wyXVVakh/nlbnavigator/route-report.json) · [JSONL SDL](runs/task.wyXVVakh/nlbnavigator/state-log.jsonl) · [Компаратор](runs/task.wyXVVakh/comparison-report.json) · [stderr SDL](runs/task.wyXVVakh/logs/nlbnavigator/stderr.log) · [Сверка](logs/06-smoke-second.verification.json) |

| Запуск | Openbox ready, с | Старт INSTEAD, с | Окно видно, с | `title render_ack`, с | Маркер и HOME |
| --- | ---: | ---: | ---: | --- | --- |
| 1 | 0.409139 | 0.409452 | 0.926772 | 2.940296, seq=4 | `0700`, обычный файл `0o600`, 0 байт. [X11 JSONL](runs/task.wvG60zuK/instead/x11-diagnostics.jsonl) · [Маркер](runs/task.wvG60zuK/startup-marker/.openbox-started) |
| 2 | 0.404658 | 0.405058 | 0.926522 | 2.935995, seq=4 | `0700`, обычный файл `0o600`, 0 байт. [X11 JSONL](runs/task.wyXVVakh/instead/x11-diagnostics.jsonl) · [Маркер](runs/task.wyXVVakh/startup-marker/.openbox-started) |

Время X11 указано относительно старта внутреннего раннера. Путь каждого настоящего маркера содержится в `openbox_ready.startup_marker`. При наличии успешного отчёта проверены семь точных идентификаторов шагов и `ok=true`, `errors=[]`. Наблюдатели обоих прогонов подтвердили `clean=true` и `leftover=false` для всех выполненных этапов. HOME обоих движков в обоих прогонах имел режим `0700`. [Режимы HOME](logs/home-mode.log)

Код `—` означает, что этап компаратора не запускался. Его отсутствие в неуспешной паре соответствует штатному `smoke.sh`.

Симптом SDL зарегистрирован по штатному тайм-ауту и отсутствию `state-log.jsonl`. Пассивное чтение `/proc` во время первой пары подтвердило живой процесс без журнала состояния. Доступ к его `maps` вернул `EACCES`. Причина блокировки SDL и связь с изменением Openbox остаются неустановленными. [Черновик issue для Разработчика](ISSUE_DRAFT.md) · [Пассивное наблюдение](logs/05-smoke-first-proc.log)

Первая проверка моей обёртки выявила отсутствие `/usr/bin/time`, код `1` до запуска Maintenance. Для длительностей использован встроенный Bash `time`. Все фактические функциональные запуски сохранены. [Журнал preflight](logs/wrapper-timer-preflight.log)

Объём этой проверки — две пары `wolfman-opening` и девять целевых регрессий Openbox. Полный runtime-каталог, Maven и runtime D1–D5 остались за пределами задания. Вывод относится к прежнему контейнеру и прежнему префиксу. Для нового чата с опубликованной средой нужна отдельная входная проверка.

## Handoff

Продолжить как Тестировщик PR №82. Сверить refs и прочитать целиком AGENTS.md и CLAUDE.md. Передать первичные журналы Ревьюеру. Для окончательной парной приёмки требуются два штатных прогона на точном HEAD в ранее отказавшем Tester с `0/0/0`, семью шагами и подтверждённым завершением. Публиковать первичные результаты отдельной evidence-веткой и проверять её через GitHub API. Вопросы Ready, merge и изменения настроек относятся к Владельцу.

[metadata.json](metadata.json) · [SHA256SUMS.txt](SHA256SUMS.txt)
