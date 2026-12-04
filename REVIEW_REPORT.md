# PR #82 — барьер готовности Openbox

Роль Разработчика. `AGENTS.md` и `CLAUDE.md` прочитаны целиком. Исходный HEAD `618c1f30d54d77b75d9b6710dbc0be0ac094e376`, проверенный и опубликованный HEAD `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b`, база `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. [Draft PR #82](https://github.com/Antokolos/NLBNavigator/pull/82)

В отказавшем Tester A1/B1/B2/A2 дали `1/0/0/1`, а диагностический кандидат `--startup` прошёл строгий одиночный INSTEAD opening. Эти результаты подтверждают преждевременный запуск игры по одному EWMH. Точный механизм задержки `MapRequest` в очереди остаётся неподтверждённым. [A/B и проверка кандидата Tester](https://github.com/Antokolos/NLBNavigator/blob/b6a1f2038652d8178a317986b3ad930c229d63f3/REVIEW_REPORT.md)

## Контракт

- Linux создаёт новый `instead-home` с режимом `0700`. Перед `Popen` Openbox `lstat` проверяет отсутствие `.openbox-started`, включая висячий symlink. Openbox сам создаёт маркер командой `touch -- …` через `--startup`. `shlex.join` сохраняет пробелы и кавычки в одном аргументе. Проверил разбор строки непосредственно через `g_shell_parse_argv` и создание файла в профиле с пробелами, апострофами и кириллицей. Ждём совпадающий EWMH-маркер, обычный файл и живой процесс. `openbox_ready` пишет путь маркера в журнал. [Проверка GLib](logs/glib-quoting.log)
- Монотонный срок — 5 с. Каждый `xprop` получает минимум штатного тайм-аута и оставшегося срока. Внешняя команда при исчерпанном бюджете не запускается. Причины прекращения разделены на отсутствие EWMH, отсутствие startup-маркера, завершение процесса и позднее подтверждение. Проверен единственный штатный вызов в Linux-ветке INSTEAD. Стадии поиска окна, отрисовки и Windows работают по прежнему контракту.
- Diff затрагивает `instead_x11.py`, `run_route.py`, `test_instead_x11.py` и README дифференциальных тестов. В составе изменения нет правок CI, пинов или установочного рецепта. Защиты и Doctor приняли существующий Developer-префикс на новом SHA, хеши `ready.json` и `manifest.json` до и после совпали. [Контроль префикса](logs/prefix-identity.log) · [Doctor](logs/maintenance.log)

## Локальные результаты Developer

| Проверка | Фактический результат |
|---|---|
| Интеграционный тест прежней реализации | `1`, игра запущена после EWMH без startup-маркера. [Красный журнал](logs/regression-old.log) |
| Целевые регрессии на новом коде | `0`, 9/9, включая преждевременный запуск, stale/symlink, кавычки, выход WM и срок. [Зелёный журнал](logs/regression-new.log) |
| Python unittest | `0`, 223 всего, 205 прошли, 18 Windows-пропусков. [Журнал](logs/python.log) |
| validate_catalog | `0`, 22 маршрута. [Журнал](logs/catalog.log) |
| D1–D5 `--check` | `0`, 17 фаз. [Журнал](logs/matrix.log) |
| Выбор штатного CI | `0`, матрица 22, `achievements=true`, `build=true`. [Вывод селектора](logs/ci-select.log) |
| Новый build | `0`, цели `nlb_main`, `nlb_sdl`, `nlb_save_portion_test`. [Журнал](logs/build.log) |
| CTest, Lua, activation guards | `0/0/0`, 19/19, 11/11, 8/8. [CTest](logs/ctest.log) · [Lua](logs/lua.log) · [Защиты](logs/guards.log) |
| `git diff --check` | `0`. [Код](logs/diff.exit) |
| Один штатный парный opening | `0/0/0`, оба движка по 7/7, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. [Коды](runs/task.LestjGsG/exit-codes.tsv) · [Сравнение](runs/task.LestjGsG/comparison-report.json) |

Для воспроизведения красного результата в изолированной копии исходного HEAD достаточно перенести новый тестовый метод `CaptureTests.test_player_waits_past_ewmh_until_openbox_startup_marker` из `test_instead_x11.py` и выполнить из корня репозитория ту же целевую проверку. На новом HEAD метод выполняется без переноса.

```bash
PYTHONPATH=tests/differential python3 -m unittest -v \
  test_instead_x11.CaptureTests.test_player_waits_past_ewmh_until_openbox_startup_marker
```

Первичные X11-метки прогона сохранены. Маркер с EWMH подтвердился в `0,066889` с от начала раннера, игра запущена в `0,067251` с, видимое окно найдено в `0,582871` с. Для `title` есть `render_ack` с `seq=4`. Режим HOME `0700`, startup-маркер является обычным пустым файлом. Сохранились исходные отчёты и журналы обоих движков. [X11](runs/task.LestjGsG/instead/x11-diagnostics.jsonl) · [INSTEAD TSV](runs/task.LestjGsG/instead/instead-state.tsv) · [SDL JSONL](runs/task.LestjGsG/nlbnavigator/state-log.jsonl) · [Наблюдатель INSTEAD](runs/task.LestjGsG/instead/isolation/process.json)

Внешний инструмент первого целевого зелёного вызова сообщил `1`, хотя `regression-new.exit` и `unittest` зафиксировали `0`. Последующий полный независимый локальный запуск снова исполнил те же тесты и вернул `0`. Полные 22 runtime-маршрута локально, runtime D1–D5 и Maven не запускались. ANSI-оформление исключено из текстовых копий. Ветка содержит первичные журналы и коды вне пользовательских профилей и сборок.

## Штатный CI и передача

Штатный запуск на точном SHA завершился со статусом `success`, попытка 1, успешно 28/28 заданий. Все 22 ID каталога совпали с именами заданий, успешно 22/22. `Achievement persistence` — `success`. [Запуск GitHub Actions](https://github.com/Antokolos/NLBNavigator/actions/runs/47305856936) · [Итоговый статус](logs/ci-final-run.json) · [Все задания CI](logs/ci-final-jobs.json) · [Снимок при первой публикации](logs/ci-run.json)

Независимая приёмка остаётся у Tester в том же ранее отказавшем контейнере. Нужны свежая сборка на точном SHA и два штатных парных `wolfman-opening` в новых профилях. [Handoff](HANDOFF.md)
