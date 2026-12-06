# PR #84 — общие зависимости селектора CI

Роль — Разработчик. Правила AGENTS.md и CLAUDE.md прочитаны
на исходном HEAD `06eb0f51d735decebc2c5efb1ddfa35ed75ad283` и
сверены с main `d0a4b7cd843dc073f4944eca404cb9cf58390f24`.
Исправление `7c67fc5cd3c2befbbde1be1018539bd39bed5849`
затрагивает селектор, его тесты и дифференциальную документацию.
[Draft PR #84](https://github.com/Antokolos/NLBNavigator/pull/84) · [Патч](local/selector.patch)

## Аудит зависимостей

Обычный раннер импортирует `instead_x11.py` напрямую и вызывает
`tools/check_state_log.py` после каждого успешного запуска SDL. Ошибка
валидатора переводит обычный маршрут в FAIL. Оба пути входят в общую
группу, выбирающую 22 маршрута, достижения, D1–D5 и сборку.
[Импорт X11](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/tests/differential/run_route.py#L18)
· [Запуск валидатора](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/tests/differential/run_route.py#L850)

Обычные Linux-задания используют `run_route.py`, `route_validation.py`,
`instead_trace.lua`, каталог, сюжетные входы и их префиксы. Эти зависимости
уже учтены. `save_load_process.py` в обычном раннере относится к
`--isolated-x11`. Штатный сюжетный workflow использует внешний Xvfb и не
передаёт этот флаг. `win_gui.py` нужен для Windows. `PlatformFactory`
сохраняет прежний выбор достижений и матрицы. Обычные маршруты запускают
SDL без `--platform`, а Steam/EOS выключены в сборке CI.

## Локальные проверки

Python discovery — 260 тестов, 18 пропусков, exit 0. Статическая проверка
17 фаз, каталог 22 маршрутов, actionlint 1.7.7 и `git diff --check` —
exit 0. Первая попытка discovery завершилась ENOSPC на временных fixture.
Проверка прошла после переноса TMPDIR в отдельный каталог tmpfs.
[Журналы](local) · [Первый discovery](local/initial/python.log)
· [Команды](local/commands.tsv) · [Коды возврата](local/exit-codes.tsv)

Проверка реального Git diff подтвердила полный выбор при изменении, удалении
и переименовании X11-модуля в Markdown. Для docs-only все runtime-флаги
выключены. Изменение только семантики D1–D5 выбирает `count=0`,
`achievements=false`, `save_load=true`, `build=true`.
[Исходные выводы селектора](local/git-diffs/git-diffs.log)

Функциональная часть транспорта Xvfb принята Ревьюером на `06eb0f5…`.
Для нового SHA локально выполнены согласованные статические проверки.
Runtime на точном SHA проверяет первая штатная попытка CI №288.
[Приёмка транспорта](https://github.com/Antokolos/NLBNavigator/blob/9c9f9a253990c5cbb41e87e822984716e1e7545a/REVIEW_REPORT.md)
· [CI №288](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/attempts/1)

## Результат первой попытки CI №288

Статус **PASS**, успешных заданий 29/29. Фактический checkout `7ad57ecd499f26f34e1c13f994fdf58aa9c56d15`. [Попытка 1](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/attempts/1) · [Сверка](ci/ci-readback.md) · [Первичный пакет](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/artifacts/16007405592)
