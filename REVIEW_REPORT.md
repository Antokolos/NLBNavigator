# PR №82 · диагностика непостоянного тайм-аута SDL

Роль — Разработчик. Полностью прочитал `AGENTS.md` и `CLAUDE.md` на `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b` и сверил их с `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. PR открыт в Draft. На этом HEAD штатный CI №283 завершил все 28 заданий успешно, попытка 1. Объём текущей работы — диагностика и отдельная публикация. [Draft PR](https://github.com/Antokolos/NLBNavigator/pull/82) · [CI №283](https://github.com/Antokolos/NLBNavigator/actions/runs/47305856936)

## Что подтверждено

- В Tester первый штатный smoke дал `0/1/—`, второй `0/0/0`. INSTEAD прошёл оба. В первом SDL жил до внутреннего тайм-аута 180 с, при этом наблюдатель закончил через 180,695 с с `exit=1`, `timed_out=false`, `clean=true`, `leftover=false`. Журнал содержит начальную страницу. `state-log.jsonl` отсутствует. Доступ к `/proc/<SDL PID>/maps` вернул `EACCES`. По сообщению Ревьюера, хеш SDL совпадает с прежним бинарником на `618c1f3`. [Отчёт Tester](https://github.com/Antokolos/NLBNavigator/blob/ed5dfa56eec9903d00437821593ff6debbf438c1/REVIEW_REPORT.md) · [Исходный stderr](https://github.com/Antokolos/NLBNavigator/blob/ed5dfa56eec9903d00437821593ff6debbf438c1/runs/task.wvG60zuK/logs/nlbnavigator/stderr.log) · [Исходный процесс](https://github.com/Antokolos/NLBNavigator/blob/ed5dfa56eec9903d00437821593ff6debbf438c1/runs/task.wvG60zuK/logs/nlbnavigator/process.json)
- `smoke.py` запускает SDL в отдельной сессии через `check-x11.py`. Там прежний Openbox readiness завершается по одному EWMH. Принятый барьер INSTEAD действует в другом процессе. [Cloud smoke](https://github.com/Antokolos/NLBNavigator/blob/63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b/tools/cloud/smoke.py#L58-L64) · [Исходный check-x11](https://github.com/Antokolos/NLBNavigator/blob/63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b/tools/cloud/check-x11.py#L15-L48)
- `setLogFile` вызывается перед `SDL_CreateWindowAndRenderer`. Далее идут настройка blend/VSync, создание `GameScreen` и завершение `init()`. `runScript()` открывает входной сценарий перед `state-log`. Исходные логи ограничивают интервал, но не различают этапы внутри него. [Инициализация](https://github.com/Antokolos/NLBNavigator/blob/63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b/Source/NLBSdl/SdlPlayer.cpp#L133-L189) · [runScript](https://github.com/Antokolos/NLBNavigator/blob/63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b/Source/NLBSdl/SdlPlayer.cpp#L790-L801)
- Проверил исходники закреплённой **SDL 3.4.18**. В `SDL_CreateWindowAndRenderer` сначала создаётся скрытое окно, затем renderer, затем вызывается `SDL_ShowWindow`. В X11 `X11_ShowWindow` после `XMapRaised` при указанном в исходнике условии блокирующе ждёт `MapNotify` через `XIfEvent`. Преждевременный запуск по EWMH может привести к наблюдаемому симптому. Стек SDL и состояние игрового окна во время отказа Tester пока не получены. Возможны остановка внутри создания renderer и другие стадии до записи state-log. [Выдержки из закреплённых исходников](logs/sdl-3.4.18-source.log) · [SDL_render.c](https://github.com/libsdl-org/SDL/blob/release-3.4.18/src/render/SDL_render.c#L955-L985) · [SDL_x11window.c](https://github.com/libsdl-org/SDL/blob/release-3.4.18/src/video/x11/SDL_x11window.c#L1538-L1570)

## Диагностический кандидат

В B `check-x11.py` использует прежние `openbox_command`, `wait_openbox` и `run_command` из принятого `instead_x11.py`. Готовность требует одновременно корректного EWMH, обычного нового startup-файла в свежем приватном HOME и живого WM. Хелпер выполняет проверку отсутствия до запуска, экранирует путь для Openbox, ограничивает тайм-ауты `xprop` оставшимся монотонным временем и различает причины отказа. Бюджет облачной проверки составляет прежние 8 с. У B шаг опроса хелпера до 50 мс вместо 150 мс в A. При интерпретации учитывать эту разницу и сопоставить время подтверждения барьера с запуском SDL. [Diff B](diagnostic/check-x11-startup.diff)

Общий для A и B diff раннера записывает координаты пассивного наблюдения и сохраняет исходные байты объединённого вывода при `TimeoutExpired`. Затем передаёт то же исключение штатному обработчику. Снимок процесса и X11 запускается отдельно только при отсутствии JSONL в подозрительно долгой попытке. [Общий diff](diagnostic/run-route-timeout.diff) · [Пассивное наблюдение](diagnostic/observe-sdl.py) · [Протокол Tester](TESTER_PROTOCOL.md)

Вызов guard и `verify_prefix` происходит из чистого checkout. Диагностические копии берутся из точного HEAD, патчатся в новом scratch и хешируются. `trial.json` показывает оригинальные и фактические хеши, хеш бинарника, ключ префикса и игровые pins. В отчёте SDL сохраняется хеш фактически исполненного диагностического раннера. Дайджесты сборки, бинарника, ready и manifest сверены до и после. [Данные запуска](runs/task.4gzuGjUA/trial.json) · [Проверка после](runs/task.4gzuGjUA/provenance-after.json)

## Проверки Developer

| Проверка | Фактический результат |
|---|---|
| B, один SDL opening на прежней проверенной сборке Developer | `0`, 7/7 строгих шагов, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. Готовность WM через 115,423 мс от старта Openbox, запуск SDL ещё через 55,855 мс. HOME `0700`, новый обычный маркер 0 байт |
| Синтетический внутренний тайм-аут на исходном и диагностическом runner | Коды процесса `1/1`. Исходный `runner.log` отсутствует. Диагностический сохранил все 32 байта stdout и stderr, включая недопустимый байт UTF-8. Код проверочного скрипта `0` |
| Статические проверки | Код записанной последовательности `0`. Bash и Python синтаксис пройдены. У A SHA обёртки совпал с checkout. Обе копии используют идентичный диагностический runner. `git diff --check` и проверка чистоты checkout отдельно дали `0/0` |
| Отрицательная проверка изоляции | `1` при указании префикса как корня запуска. Guard отклонил пересечение до запуска SDL |
| Пассивный снимок на синтетическом X11-окне | `1 → 0`. В Developer файл `/proc/<runner>/task/<runner>/children` отсутствует (`ENOENT`). Добавлен ограниченный `ps --ppid` для этого случая. Повторный снимок подтвердил PID и `IsViewable`. При `EACCES` соответствующий доступ только регистрируется |

[Команда Developer](logs/developer-B.command) · [Вывод Developer](logs/developer-B.log) · [Событие барьера](runs/task.4gzuGjUA/openbox-startup.json) · [Отчёт SDL](runs/task.4gzuGjUA/nlbnavigator/route-report.json) · [Первичный JSONL SDL](runs/task.4gzuGjUA/nlbnavigator/state-log.jsonl) · [Процессы](runs/task.4gzuGjUA/logs/nlbnavigator/process.json) · [Синтетический тест](logs/timeout-check.log) · [Статика](logs/static.log) · [Отказ guard](logs/guard-overlap.log)

[Первый снимок синтетического окна](runs/task.Swj6PEn1/observation.json) · [Повторный снимок синтетического окна](runs/task.s0BYGfE4/observation.json) · [Синтетический процесс](logs/observer-fixture.py)

Бинарник Developer `8604dc2b…` отличается от Tester `069d23ea…`. Успех Developer проверяет работоспособность варианта B. Диагностическую серию A/B следует выполнить с бинарником и префиксом прежнего Tester. Пассивный снимок в живом отказе SDL остаётся частью этой серии. Полный парный smoke и расширенная регрессия в этой диагностике не выполнялись. Внешний инструмент сообщил `1` для составного статического вызова при сохранённом коде `0`, ожидаемом выводе и независимом коде `0` команды `git diff --check`.

## Следующее решение после A/B

При устойчивом различии `A1/B1/B2/A2` с тайм-аутом A и успехом B предложить включить барьер в рецепт. Для переиспользования из `tests/differential/instead_x11.py` включить модуль в набор защищённых файлов, сравнение проверенного ref с HEAD и `recipe_files`. Сейчас `check-x11.py` уже хешируется. Изменение в любом случае требует новых уникальных холодных префиксов. Старые метаданные должны продолжать описывать старый рецепт. Финальный diff и холодная приёмка требуют решения Владельца. [Проверка install key](https://github.com/Antokolos/NLBNavigator/blob/63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b/tools/cloud/common.py#L94-L121)

При повторном тайм-ауте B с новым маркером или неопределённой серии предложить диагностическую сборку в scratch. Для каждого этапа ниже нужны пары `begin/end` с монотонным временем и немедленной записью в stderr.

1. `SdlPlayer::init()`, `setLogFile()`, `SDL_CreateWindowAndRenderer()`.
2. В точной SDL 3.4.18 внутри комбинированного вызова — `SDL_CreateWindow`, `SDL_CreateRenderer` и `SDL_ShowWindow`. Если последняя метка внутри `X11_ShowWindow`, разделить `XMapRaised` и ожидание `XIfEvent(MapNotify)`. Это сохраняет штатные флаги и выбор renderer.
3. `SDL_SetRenderDrawBlendMode`, `SDL_SetRenderVSync`, конструктор `GameScreen` и возврат `init()`.
4. Вход в `runScript()`, открытие входного файла и файла state-log, первая запись state-log.

Такой второй шаг согласуется отдельно, поскольку меняет диагностический бинарник. В текущей серии прежний бинарник нужен для контролируемого сравнения. [Handoff](HANDOFF.md) · [Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt)
