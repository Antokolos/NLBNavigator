# ENVIRONMENT AUDIT REPORT

## Результат аудита

Опубликованный NLB-Developer пригоден как основа для переноса работы в новый чат. В доступном экземпляре подтверждены версии и пути инструментов, загруженные библиотеки обоих движков, изолированный X11 и доступность ранее заблокированного Maven-артефакта. **Холодная установка с пустого контейнера остаётся непроверенной.** Новый чат из опубликованного снимка проверяет перенос работы и готовых зависимостей.

Это отчёт Разработчика для независимого Ревьюера. Он объединяет результаты технического аудита и повторные сверки по поручению Ревьюера. Инженерные контракты, история исправлений и план документации вынесены в [KNOWLEDGE_TRANSFER_REPORT.md](KNOWLEDGE_TRANSFER_REPORT.md). Порядок старта и точные refs приведены в [HANDOFF_DRAFT.md](HANDOFF_DRAFT.md). Проверки выполнялись в режиме чтения или в отдельных временных каталогах. Конфигурация Codex, пакеты, исходники, refs, CI и пины не менялись.

## 1. Экземпляр, каталоги и источники сведений

| Область | Наблюдение |
| --- | --- |
| Базовая система | Debian 13.7 trixie, `amd64`, Linux `6.18.64`. `/workspace` расположен на overlay. Квота cgroup — 2 CPU и 8 GiB. `nproc` сообщал 3. Начальный предел параллелизма сборки — 2; обычные GUI-прогоны последовательны. |
| Видимая конфигурация Codex | Экземпляр `running`, сеть `connected`, ограниченный режим `enforced`. Версия экземпляра совпала с последней опубликованной `cecfgver_6b082a4d0d4481979bf856c1b38f5e5f`, ревизия спецификации 4. Виден пресет `package_managers` и список дополнительных хостов. |
| Активный префикс | `/workspace/nlb-developer-env-v1`. Обычные файлы `activate.sh`, `ready`, `versions.5dCHQzZx` и `setup.lock`. Маркер и манифест датированы 26 ноября. Debian snapshot `20261123T000000Z`, `trixie main`, `check-valid-until=no` для фиксированного снимка. |
| Рабочие копии | `/workspace/NLB` и `/workspace/NLBNavigator` — чистые старые ветки `work`. Проверенное дерево PR #81 — `/workspace/nlb-issue80-fix.9UtAagsi/repo-acceptance`. Свежая задача должна использовать отдельный checkout от сверенного удалённого SHA. |
| Сборка и данные | Принятый CMake build — `/workspace/nlb-issue80-fix.9UtAagsi/build`. Его cache хранит ссылку на прежнее рабочее дерево. Входы `Source`, `CMakeLists.txt` и `tests/presentation` совпали с точным HEAD PR #81, `ctest -N` перечислил 19 тестов. Для переноса пользоваться новым build-каталогом. Текущие тестовые данные приведены в разделе 4. |
| Ограничение источников | Оригинальные тексты Install/Setup и Start/Maintenance, полный журнал установки и точный перечень входов холодной установки недоступны. История сетевых диагностических записей провайдера пуста. `ready` и `versions.*` подтверждают результат прежней установки. Они не удостоверяют заголовок `NLB-Developer setup revision 2`. Ревизия спецификации Codex относится к конфигурации платформы. |

## 2. Фактические инструменты

В таблице `$NLB_ENV=/workspace/nlb-developer-env-v1`.

| Компонент | Версия и путь |
| --- | --- |
| Java, javac, Maven | Corretto `21.0.13.1+2-LTS`, javac `21.0.13.1`, Maven `3.9.9`. `$NLB_ENV/jdk/bin/{java,javac}` и `$NLB_ENV/maven/bin/mvn`. |
| Компилятор и сборка | GCC/G++ `14.2.0` из `/usr/bin`. CMake/CTest `3.31.6` и Ninja `1.12.1` из `$NLB_ENV/debian/usr/bin`. GNU Make `4.4.1`, pkgconf `1.8.1`. |
| Python и Pillow | Рабочий профиль Codex `3.12.14` / `13.0.0` из `/opt/codex/runtimes/codex-primary-runtime/dependencies/python`. Чистая оболочка со стандартным PATH выбрала Debian `3.13.5` / `11.1.0`. Оба профиля декодировали PNG и поддержали pidfd. Метаданные Pillow указывают `pip`; происхождение установки в конкретной сессии неизвестно. |
| NLBNavigator SDL | CMake cache и `ldd` принятого `nlb_sdl` согласуются. SDL3 `3.4.18` из `$NLB_ENV/sdl`, mixer `3.2.4` из `$NLB_ENV/mixer`, image `3.2.4` и ttf `3.2.2` из Debian sysroot. |
| pkg-config | `sdl3` возвращает Debian `3.2.10`, `sdl3-image` и `sdl3-ttf` находятся по строчным именам. `sdl3-mixer` возвращает `1`, хотя его .pc и CMake-пакет присутствуют в отдельном префиксе. Для вывода о плеере сверять CMake и реально загруженные библиотеки. |
| vcpkg | Локально команда отсутствует, `VCPKG_ROOT`, `VCPKG_BINARY_SOURCES`, `VCPKG_DEFAULT_TRIPLET` и `CMAKE_TOOLCHAIN_FILE` не заданы. CI отдельно закрепляет vcpkg `5363acb796e576328288fae60c25304e227e9839`, triplet `x64-linux`, `sdl3`, `sdl3-image[png,jpeg]`, `sdl3-ttf`, `sdl3-mixer` и файловый бинарный кеш. |
| INSTEAD, SDL2 и Lua | `$NLB_ENV/instead/bin/sdl-instead`, `3.5.2`, исходный commit по манифесту `85c0244fb04fb0359135bc45165b2d2d02d22d53`. Загружаются SDL2, SDL2_image, SDL2_ttf, SDL2_mixer и LuaJIT 5.1 из sysroot. Отдельного CLI `lua`/`luajit` нет. Lua lifecycle ранее проверяли небольшим C-адаптером с теми же заголовками и библиотекой. |
| X11 | Xvfb, `xvfb-run`, Openbox `3.6.1` и xdotool `3.20160805.1` из sysroot. `xauth`, `xwininfo`, `xprop`, `xdpyinfo`, ImageMagick `7.1.1-43` и D-Bus `1.16.2` из `/usr/bin`. `dpkg-query` вернул `1` для групп утилит, распакованных только в sysroot. |
| Наблюдатель | `PR_SET/GET_CHILD_SUBREAPER`, `pidfd_open` и проверочный сигнал `0` собственному процессу дали `0`. Изолированный Xvfb 1920×1080×24, Openbox, D-Bus, `import` и полное декодирование кадра Pillow дали `0` в предыдущем аудите. Это smoke графической инфраструктуры, а не функциональное сравнение движков. |

[Профиль vcpkg в workflow](https://github.com/Antokolos/NLBNavigator/blob/b3102cf5dc771f062e8eed727d6b18c9dd85c28d/.github/workflows/nlb-sdl-test.yml) · [Первичные версии приёмки #80](https://github.com/Antokolos/NLBNavigator/blob/d2ff5aac1432866d76664ad193bdd73d56f2526d/extra/accepted-versions.log)

Кеш APT содержал 129 файлов .deb. Установочные архивы JDK и Maven совпали с локальными контрольными файлами:

- Corretto SHA-256 `2aaa2a9a43143b20ff0b28c8d0da27407b97dc40b160d9a2f60a26965815e948`.
- Maven SHA-512 `a555254d6b53d267965a3404ecb14e53c3827c09c3b94b5678835887ab404556bfaf78dcfe03ba76fa2508649dca8531c74bca4d5846513522404d48e8c4ac8b`.

Локальное совпадение подтверждает согласованность копий. Для холодной установки нужен одобренный манифест источников и хешей. Распакованные исходники INSTEAD, SDL и mixer не содержат Git-метаданных.

### Активация и профиль запуска

| Переменные | Значение и границы |
| --- | --- |
| `NLB_ENV`, `NLB_CLOUD_ROOT`, `JAVA_HOME`, `MAVEN_HOME` | Активный префикс, его `jdk` и `maven`. `NLB_JOBS=4` задан в текущем скрипте; назначение в исходном Setup предстоит сверить. `PYTHONDONTWRITEBYTECODE=1`. |
| `PATH` | Сначала `jdk/bin`, `maven/bin`, `instead/bin`, `debian/usr/bin`; затем унаследованный путь. Для графической приёмки фиксировать фактически выбранный интерпретатор Python. |
| `LD_LIBRARY_PATH` / `CMAKE_PREFIX_PATH` | Сначала `mixer` и `sdl`, затем соответствующие каталоги Debian. Активация также добавляет `C_INCLUDE_PATH`, `CPLUS_INCLUDE_PATH`, `LIBRARY_PATH`, `XDG_CONFIG_DIRS` и `XDG_DATA_DIRS`. |
| `PKG_CONFIG_PATH` и `PKG_CONFIG_SYSROOT_DIR` | Направлены на Debian sysroot. Текущее расхождение следует решить явным выбором CMake-пакетов. При необходимости отдельного pkg-config профиля сначала проверить все его потребители. |
| GUI | `HOME`, `TMPDIR`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME` и `XDG_RUNTIME_DIR` из уникального run-каталога. Собственные `DISPLAY`, `XAUTHORITY` и D-Bus. `MAGICK_THREAD_LIMIT=2`, `OMP_NUM_THREADS=1`, `LP_NUM_THREADS=1`, `SDL_AUDIODRIVER=dummy`, `SDL_VIDEODRIVER=x11`. |
| Java/Maven | `NLB_TEST_BOOKS` указывает на отдельно проверенные книги. `CODEX_PROXY_CERT`, HTTP(S)-прокси и `NO_PROXY` присутствуют, их значения не печатались. Настройки JVM и Maven выдаются на один запуск. |

### Пример конфигурации CMake для Разработчика

Команды предназначены для будущего согласованного запуска. Передать канонический путь проверенного checkout в `repo`, уникальный каталог из профиля запуска в `run` и активировать префикс.

```bash
syscm="$NLB_ENV/debian/usr/lib/x86_64-linux-gnu/cmake"
cmake -S "$repo" -B "$run/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DNLB_BUILD_APPS=ON -DNLB_WITH_SDL3=ON -DNLB_BUILD_TESTS=ON \
  -DSDL3_DIR="$NLB_ENV/sdl/lib/cmake/SDL3" \
  -DSDL3_image_DIR="$syscm/SDL3_image" -DSDL3_ttf_DIR="$syscm/SDL3_ttf" \
  -DSDL3_mixer_DIR="$NLB_ENV/mixer/lib/cmake/SDL3_mixer"
cmake --build "$run/build" --parallel 2
ctest --test-dir "$run/build" --output-on-failure
ldd "$run/build/nlb_sdl"
```

## 3. Сеть, Maven и воспроизводимость

Действующая конфигурация ограничена пресетом `package_managers` и дополнительными `api.github.com`, `archive.apache.org`, `artifacts-caching-proxy.aws.intellij.net`, `cache-redirector.jetbrains.com`, `codeload.github.com`, `corretto.aws`, `d2cico3c979uwg.cloudfront.net`, `github.com`, `raw.githubusercontent.com`, `repo.maven.apache.org`, `snapshot.debian.org` и `www.jetbrains.com`. Сохранять заданный способ доверия CA и действующие маршруты. Подписанные параметры редиректов и значения прокси в отчёт не включаются.

В предыдущем аудите POM и JAR `org.jetbrains.intellij.deps:asm-all:9.5.3` были реально записаны в новые файлы через `cache-redirector.jetbrains.com/intellij-dependencies` → `307` → `artifacts-caching-proxy.aws.intellij.net` → `200`. Оба `curl=0`. JAR — 373 568 байт, ZIP-сигнатура, SHA-256 `ee2763fcf9979a20790cb353a8cf7ad6a5dbacbc35a367ef68796734fa1b963f`. Альтернативный URL JetBrains releases для этого POM дал итоговый 404 и `curl=22`. Central, Apache Archive, Corretto, Debian snapshot и GitHub API дали итоговый 200 и `curl=0`.

Первичный прежний Maven завершился `1` после успешных 315 тестов NLBL и 21 теста NLBW. Блокером NLBB оказался этот артефакт при историческом 403. Позднейшая успешная сборка с 336 тестами подтверждена в переданном контексте. Полный первичный журнал успешной сборки недоступен. Сетевой контроль двух файлов не заменяет разрешение полного дерева Maven.

Схема Maven для принятого облачного профиля: отдельный каталог запуска и `HOME`, копия `$JAVA_HOME/lib/security/cacerts` в нём, импорт CA платформы из `CODEX_PROXY_CERT` в эту копию, локальный `settings.xml` с разобранным и проверенным прокси, отдельный `maven.repo.local`. Код создания настроек должен отклонять неподдерживаемый формат входа, сохранять ошибки локально и исключать печать привязок. Для холодного теста запускать штатное:

```bash
mvn -s "$run/settings.xml" -B -ntp -C -U \
  -Dmaven.resolver.transport=wagon -Dmaven.repo.local="$run/m2" package
```

[Проверенная схема CA и Wagon](https://github.com/Antokolos/NLBNavigator/blob/83261cb3d84a0fadedf0343c20c8febe52861205/CLOUD_SETUP.md) · [Репозитории Maven в NLBB](https://github.com/Antokolos/NLB/blob/c81a500a96c0389486ac9abe301297d44c676975/NLBB/pom.xml)

## 4. Пины и безопасное получение

| Вход | SHA | Проверенный локальный каталог |
| --- | --- | --- |
| Wolfman | `888b4b7a7a564693274f53341728ee9f3b4c2879` | `/workspace/nlb-issue80-fix.9UtAagsi/pins/wolfman` |
| INSTEAD export | `0db8d2c611faa596987baaf041763ef6c9282484` | `/workspace/nlb-issue80.vcv8HaXm/pins/export` |
| INSTEAD base theme | `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e` | `/workspace/nlb-issue80.vcv8HaXm/pins/instead`, использовать `themes/default` |

Три каталога чистые. `git ls-tree -r HEAD` показал 0 gitlinks в каждом из этих деревьев. Для других книг внешние главы могут быть Git-подмодулями. Navigator читает `GAME_REF`, `REFERENCE_REF` и `BASE_THEME_REF`, делает detached checkout по пину, инициализирует подмодули книги и экспорта рекурсивно, а тему получает sparse checkout. Сверять полные SHA, gitlinks и подмодули, Lua, изображения и `theme.ini`. Для NLB брать список из `tools/player-reference/books.txt`, включая нужные медиа. Скрипты подготовки обеих групп данных умеют удалять несовпавший целевой каталог. Запускать их только в новой изолированной области с проверенными путями, без symlink и неожиданных монтирований.

[Получение данных Navigator](https://github.com/Antokolos/NLBNavigator/blob/b3102cf5dc771f062e8eed727d6b18c9dd85c28d/tests/differential/ci/fetch_test_data.sh) · [Список книг NLB](https://github.com/Antokolos/NLB/blob/c81a500a96c0389486ac9abe301297d44c676975/tools/player-reference/books.txt)

## 5. Приоритеты и действия Владельца

| Приоритет | Предложение |
| --- | --- |
| Обязательное | Версионировать установщик и `env.lock` с образом, snapshot, источниками, пакетами и хешами. Связать опубликованный снимок с SHA и санитизированным Setup-журналом. Явно выбрать рабочий Python/Pillow для графики, четыре `SDL3*_DIR` и проверить `ldd`. Перенести схему Maven/CA/Wagon в воспроизводимую обвязку. |
| Рекомендуемое | Профили `developer` и `tester`, единая диагностика, явный `--instead-binary`, отдельный каталог запусков и собственный D-Bus. Версионировать исходник Lua-адаптера. Фиксировать команды, этапы, версии и коды без дампа окружения. |
| Необязательное | Проектировать новый снимок без прежнего `nlb-dev` (~5,6 GiB) и, после проверки пересборки, без части staging, архивов и build-кеша (~552 MiB в префиксе объёмом ~1,2 GiB). Исторические CMake cache всё ещё ссылаются на старые пути. Любая очистка действующей среды требует отдельного решения. |
| Сохранить | Корретто, Maven, SDL и Debian snapshot на принятых версиях, пины книг, проверку TLS и подписей, ограниченную сеть, раздельные профили. Не заменять облачную цепочку отдельным локальным Temurin bootstrap. Закрепления меняются только по объективной причине и после согласования. |

**A. Холодная установка.** Владелец готовит отдельного кандидата через **Settings → Codex Cloud → Environments**, оставляя опубликованную рабочую среду доступной. Подключает оба репозитория, подтверждает базовый образ без импорта готового снимка, префикса, Maven-кеша и старых сборок. В Install script ставит утверждённый вызов установщика по Git SHA/SHA-256. В Start skill помещает `maintenance.sh --check` и инструкцию создания нового run-каталога. Для Legacy те же обязанности отражаются в Setup/Maintenance. Ключи, CA и защищённые привязки задаются через настройки платформы.

Критерии A:

1. Подтверждены пустые исходные каталоги, SHA установщика, лог стадий и код `0`. Манифест включает измеренные версии и хеши. Инсталлятор публикует финальный `ready` после всех обязательных проверок. При отказе есть код, этап и отдельный журнал.
2. Maven `package` с тестами на проверяемом SHA NLB использует новый локальный кеш и закреплённые книги. Коды, тесты, ошибки и пропуски по модулям задокументированы. Исторические 336 — ориентир для прежнего кода.
3. Для Navigator свежая сборка `nlb_main`, `nlb_sdl` и CTest. Сверены CMake cache, ELF-зависимости и CTest. Выполнены Python с Pillow, Lua lifecycle, валидатор и `--check` D1–D5.
4. Парный `wolfman-opening` даёт `0/0/0`. Для полной приёмки кандидата отдельно согласовать D1–D5, достижения и 22 пары. Зафиксировать настоящие коды процессов, завершение потомков и неизменность источников и пинов.

**B. Новый чат из опубликованного кандидата.** После A опубликовать кандидата, выбрать его в совершенно новом чате, проверить актуальную версию конфигурации, свежий checkout и профиль. Doctor, версии, пины и парный `wolfman-opening` должны пройти. Записать время готовности, объём снимка и наличие подготовленного кеша отдельно от A. После ревью Владелец принимает решение о переключении.

[Управляемый Codex Cloud](https://learn.chatgpt.com/docs/environments/cloud-environments) · [Поля Legacy](https://learn.chatgpt.com/docs/environments/cloud-environment)

**Что запросить у Владельца.** Санитизированные Install/Setup и Start/Maintenance, исходный Git ref или SHA-256, базовый образ, перечень внешних архивов и пакетов с хешами, журнал подготовки и подтверждение способа запуска без snapshot/cache. Для привязок достаточно имён и назначения. Исходный установщик не следует восстанавливать по догадкам из распакованного префикса.

## 6. Диагностические команды и коды

| Команда / наблюдение | Результат |
| --- | --- |
| `cat /etc/os-release`, `dpkg --print-architecture`, `findmnt -T /workspace`, cgroup | `0`. Подтверждены Debian, архитектура, mount и реальные лимиты. |
| `git ls-remote`, `git status --porcelain`, `git rev-parse`, GitHub API refs/tree/CI | `0`. Проверены SHA и отсутствие локальных исходных правок; точное состояние в Handoff. |
| `source …/activate.sh`, `command -v`, `java -version`, `javac -version`, `mvn -version` и `sdl-instead -version` | `0` для перечисленных инструментов. `lua`, `luajit` и необязательный `shellcheck` в PATH отсутствуют. |
| `pkg-config --modversion sdl3/sdl3-image/sdl3-ttf/sdl3-mixer`; чтение CMake cache и `ldd` | `0/0/0/1` для pkg-config. Реальные SDL3/mixer подтверждены по загрузке. |
| `sha256sum` Corretto, `sha512sum` Maven | `0`, совпали с локальными контрольными файлами. |
| `curl -q --fail --location` к ресурсам раздела 3 | `0` для принятых маршрутов, `22` для альтернативного JetBrains POM при HTTP 404. |
| `dbus-run-session … -- xvfb-run -a -s '-screen 0 1920x1080x24 -noreset' …`, `xprop`, `xdpyinfo`, `xdotool`, `xwininfo`, `import`, Pillow `verify()` и `load()` | `0`, подтверждены размеры, частная сессия и `wait=0` для Openbox. |
| `PR_GET/SET_CHILD_SUBREAPER`, `pidfd_open`, `pidfd_send_signal(fd, 0)` | `0` в собственном процессе. |
| `env -i … bash doctor.sh` и тесты черновиков | Чистая оболочка `0` на Debian Python/Pillow; текущие черновики `bash -n`, `--verify-only`, `--check` — `0`. Новый профиль в тестовой области — `0`, подставленный symlink — ожидаемый `2`. Установочная ветка отложена. |

## 7. Черновики Setup, Maintenance и Doctor

Эти тексты предназначены для согласования. Setup принимает отдельное утверждённое тело установки из Git с известным SHA-256. Контракт времени записи `ready` относится к этому телу. Doctor проверяет готовность средств, включая декодирование PNG и механизмы Linux. Точный профиль Python, версии Java/Maven/INSTEAD, свежую линковку и реальный X11 сверяют при приёмке по разделам 2 и 5.

### `setup.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail
umask 077
dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
prefix=/workspace/nlb-developer-env-v1
die() { printf 'Setup: %s\n' "$*" >&2; exit 2; }

case "${1:---verify-only}" in
  --verify-only)
    [[ $# -le 1 ]] || die "лишние аргументы"
    exec bash "$dir/doctor.sh"
    ;;
  --install-from)
    [[ $# == 3 && "$2" == /workspace/* && "$3" =~ ^[a-f0-9]{64}$ ]] ||
        die "нужны абсолютный путь установщика и утверждённый SHA-256"
    installer=$2
    [[ -f "$installer" && ! -L "$installer" && "$(realpath -e "$installer")" == "$installer" ]] ||
        die "установщик должен быть обычным файлом по каноническому пути"
    [[ "$(findmnt -no ID -T "$installer")" == "$(findmnt -no ID -T /workspace)" ]] ||
        die "неожиданное монтирование"
    [[ "$(sha256sum -- "$installer" | cut -d ' ' -f 1)" == "$3" ]] ||
        die "SHA-256 установщика не совпал"
    exec 9</workspace
    flock -n 9 || die "уже идёт подготовка рабочей области"
    [[ ! -e "$prefix" && ! -L "$prefix" ]] || die "префикс уже существует"
    stage=install
    trap 'rc=$?; printf "SETUP FAILED stage=%s exit=%s\n" "$stage" "$rc" >&2; exit "$rc"' ERR
    printf 'NLB Cloud setup: начало холодной установки\n'
    bash --noprofile --norc "$installer"
    stage=doctor
    bash "$dir/doctor.sh"
    printf 'NLB Cloud setup: готово\n'
    ;;
  *) die "использование: setup.sh [--verify-only | --install-from PATH SHA256]" ;;
esac
```

### `maintenance.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail
umask 077
dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
pool=/workspace/nlb-runs
die() { printf 'Maintenance: %s\n' "$*" >&2; exit 2; }

[[ $# -le 1 ]] || die "лишние аргументы"
case "${1:---check}" in
  --check) exec bash "$dir/doctor.sh" ;;
  --new-run)
    [[ "$(realpath -e /workspace)" == /workspace ]] || die "неожиданный /workspace"
    if [[ ! -e "$pool" && ! -L "$pool" ]]; then
      mkdir -m 700 -- "$pool" || [[ -d "$pool" ]]
    fi
    [[ -d "$pool" && ! -L "$pool" && "$(realpath -e "$pool")" == "$pool" &&
       "$(stat -c '%u:%a' "$pool")" == "$(id -u):700" &&
       "$(findmnt -no ID -T "$pool")" == "$(findmnt -no ID -T /workspace)" ]] ||
        die "пул запусков не прошёл проверку пути и владельца"
    run=$(mktemp -d "$pool/run.XXXXXXXX")
    mkdir -m 700 -- "$run"/{home,config,cache,data,state,runtime,tmp,build,results}
    {
      printf 'source %q\n' /workspace/nlb-developer-env-v1/activate.sh
      printf 'unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID\n'
      printf 'export HOME=%q TMPDIR=%q NLB_RUN_ROOT=%q\n' "$run/home" "$run/tmp" "$run"
      printf 'export XDG_CONFIG_HOME=%q XDG_CACHE_HOME=%q XDG_DATA_HOME=%q\n' \
        "$run/config" "$run/cache" "$run/data"
      printf 'export XDG_STATE_HOME=%q XDG_RUNTIME_DIR=%q\n' "$run/state" "$run/runtime"
      printf 'export MAGICK_THREAD_LIMIT=2 OMP_NUM_THREADS=1 LP_NUM_THREADS=1\n'
      printf 'export SDL_AUDIODRIVER=dummy SDL_VIDEODRIVER=x11\n'
    } > "$run/session.env"
    printf '%s\n' "$run"
    ;;
  *) die "использование: maintenance.sh [--check | --new-run]" ;;
esac
```

### `doctor.sh`

```bash
#!/usr/bin/env bash
set -euo pipefail
prefix=/workspace/nlb-developer-env-v1
die() { printf 'Doctor: %s\n' "$*" >&2; exit 2; }
[[ $# == 0 && "$(dpkg --print-architecture)" == amd64 ]] || die "ожидался amd64"
[[ "$(realpath -e "$prefix")" == "$prefix" ]] || die "не найден канонический префикс"
for f in ready activate.sh; do
  [[ -f "$prefix/$f" && ! -L "$prefix/$f" ]] || die "проверьте $f"
done
source "$prefix/activate.sh"
[[ "$NLB_ENV" == "$prefix" && "$JAVA_HOME" == "$prefix/jdk" ]] || die "ошибка активации"
for tool in java javac mvn c++ cmake ctest ninja pkg-config python3 sdl-instead \
            Xvfb xvfb-run xauth xdotool xwininfo xprop xdpyinfo import openbox \
            dbus-run-session dbus-daemon; do
  path=$(type -P "$tool") || die "отсутствует $tool"
  printf '%s %s\n' "$tool" "$path"
done
[[ "$(type -P java)" == "$prefix/jdk/bin/java" &&
   "$(type -P mvn)" == "$prefix/maven/bin/mvn" &&
   "$(type -P sdl-instead)" == "$prefix/instead/bin/sdl-instead" ]] ||
    die "подменён инструмент префикса"
syscm="$prefix/debian/usr/lib/x86_64-linux-gnu/cmake"
for entry in "$prefix/sdl/lib/cmake/SDL3/SDL3ConfigVersion.cmake:3.4.18" \
    "$syscm/SDL3_image/SDL3_imageConfigVersion.cmake:3.2.4" \
    "$syscm/SDL3_ttf/SDL3_ttfConfigVersion.cmake:3.2.2" \
    "$prefix/mixer/lib/cmake/SDL3_mixer/SDL3_mixerConfigVersion.cmake:3.2.4"; do
  grep -Fq "set(PACKAGE_VERSION \"${entry##*:}\")" "${entry%:*}" || die "расхождение SDL: $entry"
done
python3 -B - <<'PY'
import ctypes, io, os, signal, sys
from PIL import Image

libc = ctypes.CDLL(None, use_errno=True)
if libc.prctl(36, 1, 0, 0, 0) != 0:
    raise OSError(ctypes.get_errno(), "PR_SET_CHILD_SUBREAPER")
if not hasattr(os, "P_PIDFD"):
    raise SystemExit("нет P_PIDFD")
fd = os.pidfd_open(os.getpid())
try:
    signal.pidfd_send_signal(fd, 0)
finally:
    os.close(fd)
buf = io.BytesIO()
Image.new("RGB", (2, 2)).save(buf, "PNG")
buf.seek(0)
with Image.open(buf) as image:
    image.load()
    assert image.size == (2, 2)
print("Python", sys.version.split()[0], "Pillow", Image.__version__, "PNG/subreaper/pidfd OK")
PY
```
