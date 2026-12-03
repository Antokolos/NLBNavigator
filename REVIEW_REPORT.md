# Независимая приёмка Tester · NLBNavigator PR #82

**Вердикт — функциональная приёмка профиля Tester заблокирована.** Холодная установка, Doctor,
защиты, свежая сборка и статические проверки прошли. Два штатных парных `wolfman-opening`
остановились на обнаружении окна INSTEAD до первого сюжетного шага.
Проверен `618c1f30d54d77b75d9b6710dbc0be0ac094e376` от базы `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`, роль Тестировщик.
`AGENTS.md`, `CLAUDE.md` и руководство прочитаны полностью на точном HEAD. Использован
чистый отдельный detached checkout и независимый холодный префикс в действующем Codex.
Draft PR и CI сверены по GitHub. В CI три успешных задания и четыре ожидаемых пропуска.
[Draft PR](https://github.com/Antokolos/NLBNavigator/pull/82) · [CI](https://github.com/Antokolos/NLBNavigator/actions/runs/47173808762) · [Метаданные](metadata.json).

| Проверка | Exit code | Секунды | Наблюдение |
|---|---:|---:|---|
| Холодный Setup | 0 | 121.690 | Префикс отсутствовал. Зависимости и книги получены заново. [Журнал](logs/setup-cold.log) |
| Повторный Setup | 0 | 1.488 | Проверен тот же ready, Doctor прошёл. [Журнал](logs/setup-repeat.log) |
| Maintenance | 0 | 1.476 | Doctor, префикс совпал с исходным. [Журнал](logs/maintenance.log) |
| Активация | 0 | 0.142 | Чистый Bash, повторный source сохранил 11 переменных. [Журнал](logs/activation.log) |
| Unit защит | 0 | 1.291 | 8 тестов. [Журнал](logs/guards.log) |
| 9 отрицательных вызовов | 0 | 1.121 | 9 дочерних кодов 1, sentinel не появился, инвентари фикстур совпали. [Журнал](logs/negative-probes.log) |
| Новая сборка | 0 | 46.088 | nlb_main, nlb_sdl и nlb_save_portion_test. [Журнал](logs/build.log) |
| CTest | 0 | 0.246 | 19/19. [Журнал](logs/ctest.log) |
| Python unittest | 0 | 9.874 | 196 прошли, 18 пропущены на Linux. [Журнал](logs/unit.log) |
| Lua lifecycle | 0 | 0.396 | 11/11. [Журнал](logs/lua.log) |
| Каталог | 0 | 0.101 | 22 маршрута. [Журнал](logs/catalog.log) |
| D1–D5 check-only | 0 | 0.195 | 17 фаз. [Журнал](logs/matrix-check.log) |
| Синтаксис и diff | 0 | 0.142 | bash -n, Python compile(), git diff --check. [Журнал](logs/static.log) |
| Штатный smoke, первый | 1 | 42.121 | INSTEAD 1, SDL 0, compare не запущен. [Журнал](logs/smoke.log) |
| Штатный smoke, повтор | 1 | 42.830 | INSTEAD 1, SDL 0, compare не запущен. [Журнал](logs/smoke-retry.log) |
| Отдельная диагностика INSTEAD со strace | 1 | 18.320 | Тот же отказ поиска окна. [Журнал](logs/instead-start-diagnostic.log) |
| Диагностика X11, дерево | 1 | 17.057 | Найдено окно игры в дереве X11. [Журнал](logs/instead-window-diagnostic.log) |
| Диагностика X11, свойства | 1 | 17.362 | Найдено окно с PID игры, Map State IsUnMapped. [Журнал](logs/instead-window-properties.log) |
| Инвентарь после диагностик | 0 | 2.415 | Совпал с состоянием после первого Setup. [Журнал](logs/inventory-after-diagnostics.log) |
| Исходный checkout | 0 | 0.022 | Точный detached HEAD, чистое дерево. [Журнал](logs/tracked-final.log) |

[Точные команды и коды](logs/commands.jsonl) · [Независимая сверка](logs/verify-results.log).

## Инициализация, источники и безопасность

Запуск из чистого Bash, без активации старого профиля. Новый префикс отсутствовал
перед Setup, checkout, префикс и прогоны имели раздельные канонические пути.
Квота cgroup составляла 4 CPU при `nproc=5`, лимит 32 GiB, Setup выбрал четыре задачи.
В рамках restricted policy успешно скачаны подписанный Debian snapshot, архивы Codeload
со сверкой SHA-512 и данные GitHub. Дополнительные разрешения не понадобились.

Базовый образ предоставил GCC, Git, Xauth, xprop, D-Bus, Python и Pillow.
В чистой оболочке `java` указывала на `/usr/bin/java` базового образа,
`mvn` отсутствовал. В локальном Tester отсутствуют `jdk`, `maven` и
дополнительные `java`, `javac`, `mvn` в sysroot. CMake, Ninja, Xvfb, Openbox,
xdotool, SDL и INSTEAD подключены из нового префикса. Проверены версии: SDL3 3.4.18, SDL3_image 3.2.4, SDL3_ttf 3.2.2, SDL3_mixer 3.2.4, INSTEAD 3.5.2, Python 3.12.14, Pillow 13.0.0, CMake 3.31.6, Ninja 1.12.1.
[Базовый образ](logs/base-environment.log) · [Активация](logs/activation.log) ·
[Пакеты Setup](profile-metadata/debian-packages.tsv).

Готовность отмечена успешным Doctor. `ready.json` совпал с `manifest.json`.
Ключ `90b19b4ed67563608c4e9c62eaa1ce63600c3076f08c7e8143fbb4cf0474b24a`. Инвентаризация самого префикса сравнила
пути, inode, режимы, UID/GID, mtime, цели ссылок и SHA-256 каждого регулярного файла.
Atime исключён. Во всех снимках после первого и повторного Setup, Maintenance,
проверок, повтора smoke и диагностик хеш инвентаря совпал с
`72f4deb6162448d25df74e0edebbe74ee87f44903be9b64996e47fdbc8f0a115`.
[Ready](profile-metadata/ready.json) · [Baseline](logs/inventory-after-setup.log) ·
[После повторного Setup](logs/inventory-after-repeat.log) · [После Maintenance](logs/inventory-after-maintenance.log) ·
[После диагностик](logs/inventory-after-diagnostics.log).

Doctor обнаружил живой Openbox по EWMH, запустил `SDL_Init` с x11 и dummy и
сохранил PNG 1920×1080. PNG каждого Doctor был независимо прочитан через Pillow
`verify()` и `load()`. Для трёх Doctor сверены разные абстрактные D-Bus-сокеты,
команда `dbus-run-session`, `Openbox wait=0` и `clean=true` с reaping.
[Doctor stdout](runs/doctor.3WvnljY7/x11/stdout.log) · [Команда](runs/doctor.3WvnljY7/x11/command.json) ·
[Процессы](runs/doctor.3WvnljY7/x11/process.json) · [PNG](runs/doctor.3WvnljY7/x11.png).

Девять отказов выполнены в искусственных префиксах. Четыре обёртки и Doctor
отклонили подставную активацию. Другие четыре отказа покрыли symlink на префикс,
symlink на ready.json, неправильный ready.json и пересекающийся Maven-каталог.
Во всех случаях выход `1`, подставной код не запущен и каталоги не изменились.
[Отрицательные вызовы](logs/negative-exit-codes.jsonl) · [Unit защит](logs/guards.log).

Новую сборку `build.sh` связал с HEAD, ключом профиля и SHA-256 плеера
`069d23eaea2b69c13fb5861f859bd3ba482187e4aecc34892d1c0481251e5e19`. CMake и ldd подтвердили четыре пути SDL3
из холодного префикса. Игровые деревья остались чистыми. Их фактические pins
проверены независимыми Git-командами и совпали с ready.
[Манифест сборки](build-metadata/build-manifest.json) · [ldd](build-metadata/nlb-sdl-ldd.txt) ·
[Проверка pins](logs/verify-results.log) · [Коды 11 Lua](runs/task.ysxFPjFH/exit-codes.tsv).

## Воспроизводимый блокер opening

В первой попытке и повторе Xvfb был готов, Openbox подтвердил EWMH. INSTEAD
создавался как процесс, но `xdotool search --onlyvisible --pid` не вернул окно.
Обе попытки завершены на `window_discovery` с кодом `1` и без первого шага.
SDL в обеих попытках дал `0` и отчёт с семью шагами, `ok=true`, `errors=[]`.
Штатный компаратор был пропущен по условию двух кодов 0. Отчётов INSTEAD и
компаратора для этих попыток нет. Внешние и внутренний наблюдатели подтвердили
`clean=true` и `leftover=false`. Принудительный выход игры после
`SIGTERM` и `SIGKILL` зафиксирован как `-9`. Это относится к очистке после отказа.
[Первая попытка](runs/task.Fyyo5cxp/exit-codes.tsv) · [Первый отказ](runs/task.Fyyo5cxp/instead/failure.jsonl) ·
[Первый SDL state log](runs/task.Fyyo5cxp/nlbnavigator/state-log.jsonl) · [Первый отчёт SDL](runs/task.Fyyo5cxp/nlbnavigator/route-report.json).
[Повтор](runs/task.8M4vLcmH/exit-codes.tsv) · [Отказ повтора](runs/task.8M4vLcmH/instead/failure.jsonl) ·
[Диагностика повтора](runs/task.8M4vLcmH/instead/x11-diagnostics.jsonl) · [Отчёт SDL повтора](runs/task.8M4vLcmH/nlbnavigator/route-report.json).

Отдельная инструментированная диагностика на том же префиксе увидела окно
«Am I a Monster?» `0x400006`, класс `NLB-Instead-Route`, размер 1920×1080
и `_NET_WM_PID=11751`, совпавший с PID запущенного процесса.
Во всех 29 измерениях `Map State: IsUnMapped`.
Это объясняет, почему необходимый поиск видимого окна возвращал пустой результат.
Причина отсутствия отображения окна остаётся предметом расследования.
[Дерево и свойства](runs/window-properties.Unq1yeKZ/window-tree.log) · [Сводка](logs/window-findings.json) ·
[Первая диагностика strace](runs/diagnostic.IUDUOvgg/instead/x11-diagnostics.jsonl) · [Черновик для Разработчика](ISSUE_DRAFT.md).

## Границы и передача

Холодная установка в существующем контейнере не заменяет входную проверку
совершенно нового чата с опубликованной средой. Полные 22 runtime-маршрута,
полная матрица D1–D5 и Maven package оставлены за рамками. Настройки Codex,
исходники, CI и pins использованы в режиме чтения.

> Handoff для Тестировщика. Работай по AGENTS.md и CLAUDE.md. Независимая приёмка
> `618c1f30d54d77b75d9b6710dbc0be0ac094e376` в Draft PR #82 заблокирована воспроизводимым запуском INSTEAD:
> окно создаётся с правильным PID, но остаётся IsUnMapped. Сохрани эту ветку
> evidence и передай Разработчику черновик, оба исходных smoke и свойства окна.
> После согласованного исправления повтори строгий парный opening, затем нужна
> отдельная входная проверка нового чата с опубликованной версией.
> Первичные текстовые результаты новых прогонов публикуй отдельно по AGENTS.md.
> Ready, merge и публикация среды — решения Владельца.
