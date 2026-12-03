# Приёмка общего окружения Codex Cloud для NLB

Кандидат NLBNavigator `dd97e63ac3b40dfd155e4b201d416eaefeb3fbff`. Точный `main` на момент подготовки `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`, дерево `a26e9dd4026e08bff52e9c96f87c48fb5ad651a7`. `UE` `67f7de82bf8007c680908d98d0c8033517a52cde`. Maven выполнен на архиве точного NLB `c81a500a96c0389486ac9abe301297d44c676975`. Рабочий checkout NLB остался на `e102ba992780edc11c48452b5f893a16290c94ea`. [NLBNavigator #28](https://github.com/Antokolos/NLBNavigator/issues/28) · [Сверка SHA](logs/inputs-and-checkouts.log)

Прочитаны полные AGENTS.md и CLAUDE.md NLBNavigator и CLAUDE.md NLB. Полученные от Владельца документы сверены с вложенными SHA256. Оригинал Developer Setup revision 2 использован для сопоставления флагов, хешей и защиты путей. Проверка `bash -n` завершилась с кодом `0`. Исходный Setup сохранён как входной материал. [Команды и область diff](logs/static-final.log)

## Реализация

- Одна фиксация Linux-стека в `tools/cloud/dependencies.lock` и явный выбор профиля. Снимок Debian `20261123T000000Z` с проверкой подписи, локальные `apt-get --download-only` и `dpkg-deb -x`, подтверждение хешей SDL3, mixer, INSTEAD, Corretto и Maven до распаковки. Java-слой присутствует в Developer. Bootstrap принимается на базовом образе Debian trixie amd64 с проверенными GCC, Python и Pillow. [Манифест Developer](profiles/developer/manifest.json) · [Манифест Tester](profiles/tester/manifest.json)
- Ключ готовности учитывает профиль, входы рецепта, пины и базовый образ. `flock` сериализует подготовку под одним родителем. Канонический путь, владелец, права записи, точка монтирования и извлекаемые записи проверяются до записи. Готовность помечается атомарно после Doctor. Повторный Setup и Maintenance проверяют содержимое и создают диагностику вне префикса. [Результаты отказов](logs/negative-final) · [Developer cmp](logs/developer-verified/readonly.exit) · [Tester cmp](logs/tester-exact/readonly.exit)
- Сборка и smoke создаются за пределами установочного префикса. Smoke использует штатные runner/comparator и process supervisor из #79/#81. INSTEAD получает `--isolated-x11 --timeout 360`. SDL получает отдельные Xvfb, Openbox, D-Bus и dummy audio. Результаты компаратора учитываются после успешных независимых кодов двух движков. [Руководство](https://github.com/Antokolos/NLBNavigator/blob/dd97e63ac3b40dfd155e4b201d416eaefeb3fbff/docs/cloud/CODEX_ENVIRONMENT.md)
- Java-обвязка создаёт новый Git archive NLB, получает полные закреплённые книги и выделяет HOME, XDG, временные файлы, локальный репозиторий Maven, копию `cacerts` и `settings.xml`. Публичный CA платформы импортируется в копию `cacerts`, Maven Resolver использует Wagon. Изоляция дочерних JVM проходит через `JAVA_TOOL_OPTIONS` и проверяется по системным свойствам в XML Surefire. [Maven](logs/nlb-acceptance-02.command) · [HTTP 307 → 200](logs/jetbrains-transfer.log)

## Результаты локальной приёмки

Оба Setup стартовали в новых префиксах с пустыми локальными кешами. Обе проверки прошли на текущем базовом образе одной действующей сессии NLB-Developer. Версия образа `Debian 13.7 trixie amd64`, GCC `14.2.0`, CMake `3.31.6`, Ninja `1.12.1`, Python `3.12.14`, Pillow `13.0.0`. Лимит сборки — два задания по квоте cgroup. Богатые данные локальных прогонов разнесены по уникальным каталогам, указанным в первичных журналах.

| Проверка | Developer | Tester |
|---|---|---|
| Холодный Setup, `setup.sh --profile` | 0, 413.558 с · [журнал](logs/developer-verified/setup.log) | 0, 201.357 с · [журнал](logs/tester-exact/setup.log) |
| Maintenance, повторный Setup и неизменность префикса | 0/0/0 · [журнал](logs/developer-verified/maintenance.log) | 0/0/0 · [журнал](logs/tester-exact/maintenance.log) |
| CMake/Ninja, `nlb_main`, `nlb_sdl`, `nlb_save_portion_test` | 0, 65.543 с · [журнал](logs/developer-verified/build.log) | 0, 79.087 с · [журнал](logs/tester-exact/build.log) |
| CTest | 0, 19/19 · [журнал](logs/developer-verified/ctest.log) | 0, 19/19 · [журнал](logs/tester-exact/ctest.log) |
| Python unittest | 0, 196 прошли, 18 пропущены · [журнал](logs/developer-verified/python.log) | 0, 196 прошли, 18 пропущены · [журнал](logs/tester-exact/python.log) |
| Защиты инструментов среды | 0, 4/4 · [журнал](logs/developer-verified/guards.log) | 0, 4/4 · [журнал](logs/tester-exact/guards.log) |
| Lua lifecycle | 0, 11/11 · [журнал](logs/developer-verified/lua.log) | 0, 11/11 · [журнал](logs/tester-exact/lua.log) |
| Валидатор каталога | 0, 22 маршрута · [журнал](logs/developer-verified/catalog.log) | 0, 22 маршрута · [журнал](logs/tester-exact/catalog.log) |
| D1–D5 `--check` | 0, 17 фаз · [журнал](logs/developer-verified/matrix-check.log) | 0, 17 фаз · [журнал](logs/tester-exact/matrix-check.log) |
| `wolfman-opening`, NLBNavigator / INSTEAD / compare | 0/0/0, 7 шагов, 7 изображений с метриками · [журнал](logs/developer-verified/opening.log) | 0/0/0, 7 шагов, 7 изображений с метриками · [журнал](logs/tester-exact/opening.log) |
| `git diff --check origin/main...HEAD` | 0 · [журнал](logs/developer-verified/diff.log) | 0 · [журнал](logs/tester-exact/diff.log) |

Doctor подтвердил живой Openbox и EWMH, экран `1920×1080×24`, захват PNG с `verify()` и повторным открытием и `load()`, SDL3 `3.4.18`, SDL3_image `3.2.4`, SDL3_ttf `3.2.2`, SDL3_mixer `3.2.4` и `SDL_Init` с драйверами `x11` и `dummy`. CMake и `ldd` подтвердили эти четыре SDL-библиотеки с путями рабочего префикса. INSTEAD `3.5.2` связана с SDL2 и LuaJIT из локального Debian. В Developer проверены Corretto `21.0.13.1+2-LTS` и Apache Maven `3.9.9`. У всех проверенных процессов Doctor и smoke наблюдатель подтвердил выход и отсутствие оставшихся потомков. Проверочный соседний процесс пережил Maintenance. [Developer Setup](logs/developer-verified/setup.log) · [Tester Setup](logs/tester-exact/setup.log) · [Developer сравнение](runs/task.kTOQPNun/comparison-report.json) · [Tester сравнение](runs/task.NMHPUVTu/comparison-report.json)

Закреплённые Git SHA до и после smoke подтверждены проверками Git и ресурсов. Wolfman `888b4b7a7a564693274f53341728ee9f3b4c2879`, INSTEAD export `0db8d2c611faa596987baaf041763ef6c9282484`, тема `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e`. [Developer ready](profiles/developer/ready.json) · [Tester ready](profiles/tester/ready.json)

## NLB Maven

Штатный `package` в новом Maven-кеше завершился с кодом `0`. Получение книг и проверка изоляции Surefire также вернули `0`. JDK и Maven взяты из более раннего пустого префикса `developer-03` с теми же закреплёнными архивами. Maven-обвязка выполнена из точного итогового HEAD.

| Модуль | Тесты | Ошибки | Провалы | Пропуски | JAR |
|---|---:|---:|---:|---:|---|
| NLB (родительский POM) | 0 | 0 | 0 | 0 | — |
| NLBL | 315 | 0 | 0 | 0 | `NLBL-1.1.3-SNAPSHOT.jar` |
| NLBW | 21 | 0 | 0 | 0 | `NLBW-1.1.3-SNAPSHOT.jar` |
| NLBB | 0 | 0 | 0 | 0 | `NLBB-1.1.3-SNAPSHOT.jar` |

[Коды](runs/task.O4jhEYY7/exit-codes.tsv) · [Первичный Maven](runs/task.O4jhEYY7/maven.log) · [Surefire](runs/task.O4jhEYY7/surefire-isolation.log) · [Модули и SHA256 JAR](logs/nlb-module-summary-final.txt) · [Семь книг](runs/task.O4jhEYY7/books.tsv) · [Локальное разрешение asm-all](logs/jetbrains-maven.log)

## Неудачные попытки и контрольные отказы

- Первый запуск внешнего измерителя завершился кодом `127`: `/usr/bin/time` отсутствовал. Повтор использовал встроенный `time` Bash. [Отказ измерителя](logs/setup-developer-01.log) · [Первый холодный успех](logs/setup-developer-02.log)
- На промежуточном `693b495` компиляция прошла, `build.sh` завершился с кодом `1` после сравнения `CMakeCache.txt`. Переданные пути оказались верны, но значения в кеше без указанного типа стали `UNINITIALIZED`. Исправлено указанием `:PATH` для четырёх параметров. [Первая проверка сборки](logs/developer-final-01/build.log) · [Контроль CMake](logs/cache-path-type.log)
- Первый полный Maven `package` вернул `1`: NLBL исполнил 315 тестов и сообщил две ошибки `RemoteCredentialsTest.tearDown` при получении file lock. В отчётах Surefire были системные `user.home` и `java.io.tmpdir`. Контроль изоляции на этих отчётах вернул `1`. Следующий прогон получил новый Maven-кеш, изолированные JVM и новые checkout книг. [Первое выполнение](runs/task.0wrky2FX/maven.log) · [Первый отчёт по модулям](logs/nlb-module-summary-first.txt) · [Контроль Surefire](logs/surefire-baseline-negative.log)
- Подготовка промежуточного `769a932` остановлена на его собственной загрузке после смены кандидата. Setup зафиксировал `143`, фрагмент префикса сохранён. Попытка параллельного Setup в том же родителе штатно завершилась `2` на `flock`. Итоговый Developer повторён последовательно в новом префиксе. [Прерванный Setup](logs/developer-exact/setup.log) · [Блокировка](logs/developer-final/setup.log)
- Занятый частичный префикс и неправильный маркер дали `2`. Symlink, `..`, неверный и устаревший SHA, завышенный `NLB_JOBS`, недоступный `cmake` и отсутствующие данные дали `1`. Cross-activation дала `2` и сохранила активные PATH и префикс. Контрольный отказ `import` с кодом `17` дал Doctor `1`, сохранил `stderr` и EWMH. Завершение Openbox подтверждено `wait=0`. [Коды защит](logs/negative-final) · [Активация](logs/activation-control.log) · [Отказ захвата](logs/negative/doctor-import.log)

Инвентаризации каталогов старых окружений по типу, пути, размеру и mtime совпали. Рабочие деревья NLBNavigator и NLB чистые. Изменения ограничены `tools/cloud/`, `docs/cloud/CODEX_ENVIRONMENT.md`, ссылками README и `TESTING_PROGRESS.md`. [До](logs/legacy-before.sha256) · [После](logs/legacy-after.sha256) · [Состав diff](logs/static-final.log)

## Передача Владельцу

Подтверждён холодный bootstrap на проверенном базовом образе в доступном чате. Восстановление опубликованных снимков Codex, наличие checkout к моменту платформенного Setup и поведение в двух совершенно новых чатах предстоит проверить после решения Владельца. D1–D5 проверены командой `--check`, а реальная пара ограничена `wolfman-opening`. Полный каталог пар, Windows, UE/Godot и реальный звук находятся вне этой приёмки. Системные настройки и настройки действующих специализированных сред сохранены в исходном состоянии.

В доказательствах сохранены первичные текстовые файлы. В больших логах части с суффиксами `.part-001`, `.part-002` объединяются по возрастанию номера. Из публикации исключены системные привязки прокси, параметры URL при наличии, ANSI-оформление, полные XML Surefire с системными свойствами, ключи доверия, полные профили, бинарники и игровые данные. Сверяйте `SHA256SUMS.txt`.

[Developer Setup](codex/developer-setup.sh) · [Developer Start skill](codex/developer-start-skill.md) · [Tester Setup](codex/tester-setup.sh) · [Tester Start skill](codex/tester-start-skill.md) · [Откат](ROLLBACK.md) · [Handoff](HANDOFF.md)
