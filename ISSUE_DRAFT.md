# NLBNavigator — непостоянный тайм-аут SDL в штатном wolfman-opening профиля Tester

Связано с issue #28 и приёмкой Draft PR №82. Проверено на `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b` в ранее отказавшем экземпляре Tester с исходным холодным префиксом. INSTEAD прошёл семь шагов в обеих попытках с новым маркером Openbox. Симптом относится к запуску `nlb_sdl`; его причина остаётся открытой. [Параметры среды и SHA](metadata.json)

## Воспроизведение

В прежнем контейнере из чистой оболочки с новыми HOME/XDG/TMPDIR задать `NLB_REPO` на канонический отдельный checkout указанного HEAD, `NLB_CLOUD_RECIPE_REF` на его полный SHA, `NLB_CLOUD_ROOT` на исходный готовый префикс и `NLB_RUN_ROOT` на отдельный пустой каталог. Выполнить штатные команды.

```bash
bash tools/cloud/maintenance.sh --check tester
run=$(bash tools/cloud/maintenance.sh --new-run)
bash tools/cloud/build.sh "$run/build"
bash tools/cloud/smoke.sh "$run/build/nlb_sdl"
```

Ожидается `0/0/0`, семь шагов у обоих движков и компаратора. Два последовательных запуска выполнены с отдельными приватными профилями.

- Первый запуск дал `0/1/—`. Openbox в SDL-сессии подтвердил EWMH, после чего штатный вызов `nlb_sdl … --script … --state-log …` исчерпал 180 секунд. В `playthrough.log` есть начальная страница. `state-log.jsonl` и отчёт SDL не появились. Наблюдатель подтвердил очистку. Сравнение по правилам smoke не выполнялось. [Команда](runs/task.wvG60zuK/logs/nlbnavigator/command.json) · [stderr](runs/task.wvG60zuK/logs/nlbnavigator/stderr.log) · [stdout](runs/task.wvG60zuK/logs/nlbnavigator/stdout.log) · [Начальная страница](runs/task.wvG60zuK/nlbnavigator/playthrough.log) · [Процессы](runs/task.wvG60zuK/logs/nlbnavigator/process.json)
- Второй запуск с теми же сборкой, префиксом и штатной командой дал `0/0/0`. Получены все три отчёта и первичный SDL JSONL. [Коды](runs/task.wyXVVakh/exit-codes.tsv) · [Отчёт SDL](runs/task.wyXVVakh/nlbnavigator/route-report.json) · [SDL JSONL](runs/task.wyXVVakh/nlbnavigator/state-log.jsonl)

В первом запуске пассивно зафиксирован живой `nlb_sdl` до тайм-аута. Чтение `/proc/<PID>/maps` вернуло `EACCES`. Симптом наблюдался в одной из двух попыток. Последняя наблюдаемая стадия плеера — вывод начальной страницы в `playthrough.log`. Для локализации потребуется установить, где плеер останавливается до первой записи состояния. [Снимок /proc](logs/05-smoke-first-proc.log)
