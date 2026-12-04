# Draft PR №82 · профилактическое укрепление запуска Openbox и диагностики SDL

Роль — Разработчик. Полностью прочитал `AGENTS.md` и `CLAUDE.md` на исходном HEAD `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b` и сверил их с `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. Проверенный кандидат — `7908b0f0385e53e65a0256e815a8d31eff2b3d07`. В исходной A/B-серии Tester A1 и B1 прошли по семь шагов SDL. Тайм-аут не воспроизвёлся, его причина остаётся неизвестной. [Draft PR](https://github.com/Antokolos/NLBNavigator/pull/82) · [Серия A/B Tester](https://github.com/Antokolos/NLBNavigator/blob/68ebebb139e50852d8a1f2b3d40753944bc0fc99/REVIEW_REPORT.md)

## Объём изменения

- Doctor и SDL smoke ждут живой Openbox, подтверждённый EWMH и свежий `--startup`-маркер в приватном профиле. Использован существующий `instead_x11` и прежний общий бюджет 8 секунд. Конфигурация Openbox, Xvfb и запуск в приватном D-Bus остались прежними.
- `instead_x11.py` входит в защищённые входы, сравнение проверенного ref с HEAD и `recipe_files`. Регрессия отклоняет изменение модуля и в рабочем дереве, и в чистом HEAD, отличающемся от ref. При согласовании нового ref изменяются хеш модуля и ключ установки.
- При `TimeoutExpired` штатный runner сохраняет доступный stdout с уже объединённым stderr в `runner.log` и повторно выбрасывает исходное исключение. Регрессия проверяет байты, строки и случай без вывода. В рабочие скрипты перенесены барьер и сохранение вывода.
- Diff ограничен облачной обвязкой, документацией и обработкой исключения в раннере. `Source`, CI, игровые pins, параметры renderer и интервалы тайм-аутов совпали с исходным HEAD. [Коммит](https://github.com/Antokolos/NLBNavigator/commit/7908b0f0385e53e65a0256e815a8d31eff2b3d07)

## Локальная приёмка

| Проверка | Фактический результат |
|---|---|
| Преднамеренные красные целевые регрессии | `1/1` до изменения. Защита пропускала изменения модуля, runner терял частичный вывод. [Recipe](logs/guards-before.log) · [SDL](logs/timeout-before.log) |
| Целевые регрессии кандидата | `0`, обе прошли. [Журнал](logs/targeted.log) |
| Холодный Developer | Setup, Maintenance, Doctor `0/0/0`. [Setup](logs/developer/setup.log) · [Maintenance](logs/developer/maintenance.log) · [Doctor](logs/developer/doctor.log) |
| Холодный Tester в среде Разработчика | `Setup, Maintenance, Doctor 0/0/0`. [Setup](logs/tester/setup.log) · [Maintenance](logs/tester/maintenance.log) · [Doctor](logs/tester/doctor.log) |
| Защиты активации | `0`, 9/9. [Журнал](logs/developer/guards.log) |
| Полный Python unittest | `0`, 224 теста, 206 прошли, 18 Windows-пропусков. [Журнал](logs/developer/python.log) |
| Каталог и статические D1–D5 | `0/0`, 22 маршрута и 17 фаз. [Каталог](logs/developer/catalog.log) · [D1–D5](logs/developer/matrix.log) |
| Новая сборка, CTest, Lua | `0/0/0`, цели `nlb_main`, `nlb_sdl`, `nlb_save_portion_test`, затем 19/19 CTest и 11/11 Lua. [Сборка](logs/developer/build.log) · [CTest](logs/developer/ctest.log) · [Lua](logs/developer/lua.log) |
| Один штатный парный `wolfman-opening` в Developer | `0/0/0`, семь точных шагов в обоих движках и компараторе, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. [Коды](developer/runs/task.cS82oXv6/exit-codes.tsv) · [Сравнение](developer/runs/task.cS82oXv6/comparison-report.json) |
| Maven Developer | `fetch-books` = `0`, `maven-package` = `0`, `surefire-isolation` = `0`. 336 тестов (NLBL 315, NLBW 21), 0 неудач, 0 ошибок, 0 пропусков. NLB `c81a500a96c0389486ac9abe301297d44c676975`. [Команда](logs/developer/maven.command) · [Коды](developer/runs/task.cRffuhmk/exit-codes.tsv) · [Журнал Maven](developer/runs/task.cRffuhmk/maven.log) · [Изоляция Surefire](developer/runs/task.cRffuhmk/surefire-isolation.log) |
| Чистота рабочего дерева и `git diff --check` | `0/0`, рабочие деревья при проверке кандидата чистые |

В stdout SDL зафиксировано подтверждение EWMH и startup-маркера. Первичный SDL JSONL и INSTEAD TSV сохранены. Полный runtime-каталог локально в эту приёмку не входил. Один штатный smoke запущен один раз. [Stdout SDL](developer/runs/task.cS82oXv6/logs/nlbnavigator/stdout.log) · [Процессы SDL](developer/runs/task.cS82oXv6/logs/nlbnavigator/process.json) · [State JSONL](developer/runs/task.cS82oXv6/nlbnavigator/state-log.jsonl) · [INSTEAD TSV](developer/runs/task.cS82oXv6/instead/instead-state.tsv)

**Ключи установки** developer `b1e1b4d268e24b009a6b864c332bb4bb341a07f3b4f8cc429aa213aa2044ca6e`. [Манифест developer](developer/prefix/manifest.json) tester `4ac6b88e269b541b768a00e4ae3b48a6820590ce592386688c0ca7d1c0ef3e9d`. [Манифест tester](tester/prefix/manifest.json)

Контрольные суммы ready и manifest обоих новых префиксов совпали до и после. Сверка 15 прежних файлов метаданных дала 0. [Developer](logs/developer/prefix.log) · [Tester](logs/tester/prefix.log) · [Прежние метаданные](logs/developer/legacy.log)

При первой публикации фильтр затронул открытые имена пакета и установленного файла в четырёх копиях. Итоговые Setup-журналы и списки базовых пакетов восстановлены побайтно. Уточнение зафиксировано в метаданных.

Все команды, фактические коды и длительности сохранены. Для целевого unittest после правки и локального расчёта матрицы CI внешний интерфейс команды сообщил `1` при сохранённом коде самого вызова `0`. Полный локальный unittest исполнил целевые случаи как часть согласованного набора, завершившись `0`. [Целевой код](logs/targeted.exit) · [Матрица](logs/ci-plan.log) · [Код селектора](logs/ci-plan.exit)

На согласованном NLB ref получены все семь книг. Reactor собрал NLB, NLBL, NLBW и NLBB. Проверены наличие jar трёх модулей, разрешение `asm-all:9.5.3` и изоляция Surefire. Дайджест зависимости и имена артефактов записаны в метаданных. [Книги](developer/runs/task.cRffuhmk/books.tsv) · [Метаданные](metadata.json)

## Штатный CI и передача

Штатный CI №284 на точном HEAD завершился со статусом `success`, попытка 1. Успешно 28/28 заданий, совпали 22 из 22 ID маршрутов и прошли 22. `Achievement persistence` — `success`. [Штатный CI](https://github.com/Antokolos/NLBNavigator/actions/runs/47407431020) · [Статус](logs/ci-run.json) · [Задания](logs/ci-jobs.json)

Независимая приёмка выполняется Tester в ранее отказавшем контейнере. Требуются свежий холодный префикс на точном новом HEAD и две заранее назначенные штатные пары. Ready, merge и публикация сред остаются решениями Владельца. [Handoff](HANDOFF.md) · [Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt)
