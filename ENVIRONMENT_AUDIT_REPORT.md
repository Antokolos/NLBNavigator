# ENVIRONMENT AUDIT REPORT · NLBNavigator

**Срез аудита — 2 декабря 2026 г. Роль — Тестировщик Codex Cloud, Antokolos/NLBNavigator, issue #28.** Инженерная история и методика Тестировщика собраны в [KNOWLEDGE_TRANSFER_REPORT.md](KNOWLEDGE_TRANSFER_REPORT.md). Срез проекта и порядок входа в работу приведены в [HANDOFF_DRAFT.md](HANDOFF_DRAFT.md).

**Главный результат.** Тёплый профиль работал. Исходный Setup из доступного черновика собрал зависимости в пустом префиксе за 115 секунд. Полученный layout расходится со стартовой инструкцией. Проверка её требований завершилась с кодом 1. Требуются проверка полного предлагаемого Setup и отдельная приёмка нового чата из опубликованной версии.

## 1. Источники и границы проверки

Данные получены из доступной истории, состояния тёплого экземпляра, холодной проверки и чтения метаданных Codex. Из черновика `NLBNavigator` прочитаны `install_script` и `start_skill`. Runtime сообщал `running` и актуальность наблюдения. Базовая версия черновика совпадала с последней опубликованной версией на данном экземпляре. Черновик и файлы снимка проверялись отдельно. Точное воспроизведение опубликованного экземпляра в новом чате остаётся проверкой приёмки.

Скрипты `/workspace/nlb-environment/install.sh` и `install_script` из черновика различаются. Локальный `install.sh` привязан к путям тёплого профиля, использует подвижные Debian mirrors и дополнительно собирает плеер, скачивает данные и генерирует smoke. Холодный рецепт использует подписанный снимок Debian, проверяет SHA-512 источников и подготавливает другой префикс. Для холодной проверки исходный `install_script` был выполнен с переопределённым префиксом в scratch.

Проверки и черновики выполнялись в выделенных каталогах. В репозитории и настройках Codex изменений не было. Длительные матрицы ради аудита не повторялись. Проверки учётных переменных ограничивались именами и наличием переменных. Результаты ниже получены в предыдущем аудите и его уточнении.

## 2. Фактическая конфигурация, зависимости и данные

| Область | Наблюдение |
|---|---|
| ОС и ресурсы | Debian GNU/Linux 13.7 trixie, amd64, Linux 6.18.64. CPU cgroup `400000/100000`, то есть 4 ядра по квоте. Память cgroup 32 GiB. GCC/G++ 14.2.0, CMake 3.31.6, Ninja 1.12.1, Python 3.12.14, Pillow 13.0.0 |
| Каталоги | Тёплый префикс `/workspace/nlb-environment`, его `root/usr` — Debian sysroot, `sdl` и `instead` — отдельные установки, `build` — исторический бинарник, `test-data` — три каталога Wolfman. `/workspace/scratch` — различные сборки, изолированные профили, маршруты и evidence. Исторический `build` нельзя атрибутировать новому HEAD только по пути |
| SDL | SDL3 3.4.18 и SDL3_mixer 3.2.4 в `/workspace/nlb-environment/sdl/lib`. SDL3_image 3.2.4 и SDL3_ttf 3.2.2 в `root/usr/lib/x86_64-linux-gnu`. В sysroot также лежит пакет Debian SDL3 3.2.10. Fresh CMake с холодным рецептом выбрал SDL 3.4.18 из `sdl`, mixer из отдельного `mixer` и image/ttf из `debian/usr` |
| INSTEAD и Lua | `/workspace/nlb-environment/instead/bin/sdl-instead` сообщил 3.5.2. `instead-src` на `85c0244fb04fb0359135bc45165b2d2d02d22d53`. `ldd` показывает динамический LuaJIT `libluajit-5.1.so.2` из sysroot, пакет `2.1.0+openresty20250117-2`, и библиотеки SDL2. Отдельных команд `lua` и `luajit` в активированном PATH нет |
| vcpkg | CI использует `5363acb796e576328288fae60c25304e227e9839`. В `/workspace/nlb-environment/vcpkg` 8 MiB Git-объектов, данный commit разрешается как объект. `HEAD` и refs не разрешились, бинарника `vcpkg` в префиксе и PATH нет. Локальная сборка пользуется CMake prefix и явной SDL, без CI toolchain |
| Графические утилиты и D-Bus | Xvfb 21.1.16, Openbox 3.6.1, xdotool 3.20160805.1 из подготовленного sysroot. `xprop`, `xwininfo`, `xauth`, ImageMagick `import`, `dbus-run-session` и `dbus-daemon` доступны из базового образа. Проба `xprop -root _NET_SUPPORTING_WM_CHECK` под новым Xvfb с собственным Openbox вернула ID окна, запрос имени — `Openbox`, выход 0. Проверены Linux pidfd, сигнал 0 и установка subreaper. Долгоживущий дисплей или D-Bus Setup не требуется |
| Активация | `source /workspace/nlb-environment/activate.sh` экспортирует `NLB_ENV=/workspace/nlb-environment`, добавляет в PATH `instead/bin`, `root/usr/bin` и `root/usr/games`, в `LD_LIBRARY_PATH` — `sdl/lib` и библиотеки sysroot, в `CMAKE_PREFIX_PATH` — `sdl` и `root/usr`. `PKG_CONFIG_PATH` не задаётся этой активацией. `pkg-config --modversion sdl3` вернул 1, CMake и загрузка библиотек успешны. `XDG_CONFIG_DIRS` и `XDG_DATA_DIRS` используют ресурсы sysroot. `PYTHONDONTWRITEBYTECODE=1` |
| Источник сохранённых настроек | Прочитаны `environment_status`, `install_script` и `start_skill` из доступного черновика. Базовая версия черновика совпадает с версией опубликованного экземпляра. Файловый снимок содержит больше, чем создаёт прочитанный Setup. Независимое восстановление опубликованных полей и файлов нового чата не проверено |

### Подтверждённые pins и получение книг

| Вход | HEAD | Gitlinks |
|---|---|---:|
| `test-data/wolfman` | `888b4b7a7a564693274f53341728ee9f3b4c2879` | 0 |
| `test-data/instead-am_i_a_monster_vn` | `0db8d2c611faa596987baaf041763ef6c9282484` | 0 |
| `test-data/instead` | `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e` | 0 |

Для трёх подготовленных деревьев `git status --porcelain` и `git submodule status --recursive` пусты, `git ls-files --stage` подтверждает отсутствие mode 160000 на этих pins. Семь внутренних модулей Wolfman входят в дерево книги. Для других книг с внешними модулями нужен рекурсивный checkout и проверка Gitlinks. `tests/differential/ci/fetch_test_data.sh` принимает `GAME_REF`, `REFERENCE_REF` и `BASE_THEME_REF`, делает shallow fetch нужного коммита и detached checkout. Для книги и экспорта исполняется `submodule update --init --recursive`, для базовой темы sparse checkout `themes/default`. Helper может очистить неверно закреплённый каталог под `test-data`. Использование в Codex предлагается только в новом, проверенном префиксе. Pins берутся из каталога и сохраняются.


**Системная база и пакеты.** UID 1000. Git, curl, dpkg, APT, flock, pkg-config, ImageMagick, X11 и SDL2 runtime присутствуют в базовом образе. В подготовленном Debian sysroot также находятся X11/GL, FreeType, zlib и SDL2 dev. CMake, Ninja, Xvfb, xdotool, Openbox и `sdl-instead` искались через активированный PATH. В прежнем аудите зафиксировано 1441 запись dpkg со статусом `installed` и 135 архивов `.deb` в тёплом кеше, включая транзитивные и ранее загруженные пакеты. Полная инвентаризация находится в `logs/base-packages.tsv` и `logs/prepared-packages.tsv` исходного аудита. При новом экземпляре эти сведения воспроизводятся через `dpkg-query -W` и `dpkg-deb --show`.

**Pins установки.** Debian snapshot `20261123T000000Z`, SDL 3.4.18 и Mixer 3.2.4, INSTEAD `85c0244fb04fb0359135bc45165b2d2d02d22d53`. SHA-512 приведены в `dependencies.lock` ниже. Изолированный APT учитывает доступные runtime и ABI базового образа. Исторический snapshot использует `check-valid-until=no` при сохранении подписей Debian, хешей индексов и TLS.

**Вспомогательные файлы.** В тёплом префиксе есть `activate.sh`, `install.sh`, `smoke.sh` и логи первоначальной сборки. Старый smoke использует ранее собранный плеер и параллельный запуск двух движков. Предлагаемый smoke принимает бинарник текущего HEAD и запускает движки последовательно, с изолированным X11.

## 3. Ранняя подготовка и полезные локальные материалы

| Историческое наблюдение | Вывод для специализированной среды |
|---|---|
| Первичная подготовка 23 ноября скачивала `.deb` через APT и распаковывала собственный sysroot. `more-apt.log` фиксирует дополнительный набор dev-пакетов, включая FreeType, X11/GL и транзитивные пакеты. Затем вручную собирались SDL, Mixer и INSTEAD. | Это подготовка образа без root. Оформить её единым рецептом и включить проверку базовых инструментов. Отдельных установок в последних функциональных задачах по первичным отчётам не потребовалось. Наличие Python/Pillow и D-Bus в базовом образе само по себе не доказывает, когда они были установлены. |
| Старые `install.log` и `install-repeat.log` фиксируют `Permission denied` у системного APT-кеша и конфигурационных файлов. | Постоянное решение уже доказано холодным прогоном. Свой APT config, свои lists/archives, режим `--download-only`, `dpkg-deb -x` и отсутствие системных hook по умолчанию. |
| Старые CMake-логи содержат предупреждения ALSA/OpenGL. `x11-loader.log` записал реальную ошибку `SDL_Init: x11 not available`. В подготовке использовались X11 runtime и точечный выбор путей, а ненужные для Linux-smoke SDL backends выключались. | Сохранять прошедшие флаги, проверять фактический драйвер SDL по Xvfb и сверять разрешённые библиотеки. Предупреждение об отключаемом аудиобэкенде отделять от реального сбоя запуска. |
| В save/load понадобились уникальные HOME/XDG/APPDATA/TMPDIR, раздельные дисплеи, приватный сеанс D-Bus и ожидание конкретных дочерних процессов. | Закрепить эти меры в стартовой документации и диагностике. Использовать штатную изоляцию раннера. Процессы и их сокеты не переходят в новый чат вместе со снимком. |

**Объём и кандидаты на исключение из нового снимка.** Тёплый префикс занимает 1,2 GiB. Сами данные занимают 596 MiB, распакованный sysroot 240 MiB, исходники исходных проектов и деревья сборки превышают 130 MiB. В префиксе также есть приблизительно 77 MiB APT-архивов и индексов, 8 MiB vcpkg и старые результаты smoke. Изолированный холодный префикс без книг занял 583 MiB. `du` по `/workspace/scratch` показал 32 GiB накопившихся материалов разных задач. Старые результаты, Python-кеш, исходники и объектные каталоги сторонних проектов, APT-архивы и vcpkg-копия нужны для разбора или повторной сборки в отдельных сценариях. Для типового профиля достаточно установленных библиотек, бинарников, инструментов готовности и закреплённых данных. Сокращение списка зависимостей APT требует повторной пустой сборки и проверки связей. В Wolfman есть OGG, поэтому аудиодекодеры нельзя объявлять лишними на основании smoke с dummy. Поддержку полноценного аудио следует проверять отдельно.

Файловое состояние тёплого префикса возникло при первоначальной подготовке. Последующие функциональные задачи использовали готовые зависимости. Точный источник установки Python/Pillow и D-Bus исторически не подтверждён. При переносе проверяются активация, библиотечные пути, ресурсы и выбранная версия среды. Живые процессы, сокеты, кэши сборки и авторизация GitHub требуют отдельных проверок. Инженерная история сбоев capture и очереди ввода описана в [отчёте о знаниях](KNOWLEDGE_TRANSFER_REPORT.md).

## 4. Воспроизводимость, пустой кеш и новый чат

| Уровень | Условия | Результат |
|---|---|---|
| Восстановленный экземпляр | Существующая среда с подготовленным префиксом. Проверка под собственным Xvfb, D-Bus, сборка старого локального checkout. | Работоспособно. `ldd`, графическая проба, сборка и 10/10 CTest локальной ревизии вернули 0. Это не тест текущего `main`. |
| Холодный bootstrap в этом экземпляре | Префикс отсутствовал. Новый HOME/XDG/TMPDIR. Исходный Setup из черновика, без старого префикса в `PATH`. APT, исходные архивы и сборочные файлы создавались с нуля. Использован имеющийся базовый образ. | Установка зависимостей 0, 115 с при `NLB_JOBS=3`. Повтор на полученном префиксе 0, 1 с с точностью замера. В холодном префиксе нет игровых данных, smoke и плеера. Хороший код `ready` сам по себе не подтверждает готовность старта. |
| Актуальный исходный код с холодными зависимостями | Отдельный исходный архив GitHub за `b3102cf…`. Явные флаги CMake, уникальный build в scratch, SDL X11. | Сборка и CTest прошли. 196 unit-тестов прошли, 18 пропущены на Linux. `validate_catalog.py` и `--check` прошли. Нативный SDL выбрал X11 и правильный префикс. |
| Новый чат на опубликованном снимке | Независимый экземпляр, выбранная версия опубликованной среды, отсутствие кешей предыдущего чата и подготовка штатным механизмом платформы. | Не запускался в рамках этого аудита. Доступные инструменты чтения привязаны к текущему чату. Исторические отчёты `nlb-publication-check` подтверждают три успешных отчёта по 7 шагам на `6c8723aeacc1c6ca9da17a158bab2306fd672943`, `cold-prefix` подтверждает воспроизводимость установки зависимостей с нуля при данной базе. Тест платформенного восстановления нужно выполнить отдельно по п. 9. |

Здесь игровые маршруты заново не запускались. Аудит проверял инструменты, сборку, графический драйвер и существующие отчёты. Успешный полный прогон D1–D5 за 1139,433 с относится к кандидату `72bfa94b8b89a551838ae418ae8531c0c3704afc`. Сохранённый тёплый бинарник нельзя использовать как подтверждение проверки другого HEAD.

### Наблюдения сети

Действующие настройки сообщили `restricted` и preset `package_managers`. В явном списке есть `github.com`, `codeload.github.com` и `snapshot.debian.org`. `raw.githubusercontent.com` доступен через preset. `git ls-remote` сначала дал HTTP 503 в раздельной проверке, затем объединённая проверка refs вернула 0. GET/HEAD для GitHub, Raw, codeload и Debian snapshot вернули HTTP 200, архивы и APT были реально скачаны с проверкой. GET к двум публичным endpoint `api.github.com` также вернул 200 в этой задаче. Исторический отказ POST GraphQL не повторяли. Публичное чтение и Git-транспорт не подтверждают авторизацию записи через API. Проверены только имена и наличие переменных учётных данных, значения не выводились.

## 5. Команды и exit codes

| Команда или проверка | Выход и происхождение |
|---|---|
| `git ls-remote origin` для `main`, `UE` и evidence | 0 при обновлении отчёта. Временный HTTP 503 был в предыдущем сетевом пробнике, повтор прошёл |
| GitHub API `GET /git/commits/<SHA>` и `GET /actions/runs/46769654676/attempts/1/jobs` | 0, одинаковое дерево, 28 `success`. Исторический POST `gh pr create` давал `Forbidden`, POST заново не запускался |
| `xprop -root _NET_SUPPORTING_WM_CHECK` и `xprop -id <id> _NET_WM_NAME` в своём Xvfb/Openbox | 0 при обновлении. Сохранён первичный текст с названием оконного менеджера. Без дисплея пробный `xprop -version` вернул 1. Эта команда не пригодна для проверки готовности |
| `git -C <data> rev-parse HEAD`, `git ls-files --stage`, `git submodule status --recursive` | 0 при обновлении. Три чистых дерева и явно проверенные pins |
| Воспроизведение прочитанного `install_script` через `NLB_CLOUD_ROOT=<пустой scratch> NLB_JOBS=3 timeout --signal=TERM --kill-after=10s 600s bash setup-observed.sh` | История предыдущего аудита в том же чате. Код 0 за 115 с, сразу повтор 0 за 1 с. Signed Debian snapshot `20261123T000000Z` и архивы по SHA-512 реально скачаны. Проверка старта вернула 1 из-за layout |
| `SDL_Init(SDL_INIT_VIDEO)` под Xvfb и текущая сборка `b3102cf…` с холодными зависимостями | История предыдущего аудита. SDL X11, CMake configure и сборка вернули 0. 19/19 CTest, 214 тестов Python, из них 196 прошли, 18 пропущены. Валидатор 22 маршрутов и `--check` 17 пар также вернули 0 |
| `bash -n` для всех предлагаемых скриптов и `doctor.sh --active` | 0 при обновлении. Добавлены проверка наличия `xprop` и вызов на реальном дисплее. Полный предлагаемый Setup и его smoke не запускались |

Длительные сценарии для обновления отчёта не повторялись. Новые процессы X11 запускались в отдельном профиле лишь для проверки инструментов.

Для сверки команд `AUDIT` означает scratch-каталог исходного аудита, `COLD` — его холодный префикс, `SRC` — извлечённые исходники проверенного `main`.

```bash
NLB_CLOUD_ROOT="$COLD" NLB_JOBS=3 timeout --signal=TERM --kill-after=10s 600s bash "$AUDIT/setup-observed.sh"
source "$COLD/activate.sh"
cmake -S "$SRC" -B "$AUDIT/cold-app-build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DNLB_BUILD_APPS=ON -DNLB_WITH_SDL3=ON -DNLB_BUILD_TESTS=ON
cmake --build "$AUDIT/cold-app-build" --target nlb_sdl nlb_save_portion_test --parallel 3
ctest --test-dir "$AUDIT/cold-app-build" --output-on-failure
(
  cd "$SRC"
  python3 -m unittest discover -s tests/differential -p 'test_*.py'
  python3 tests/differential/validate_catalog.py
  python3 tests/differential/check_wolfman_paired_save_load.py --check --output "$AUDIT/cold-plan"
)
```

Блок фиксирует команды проведённого опыта. Новые проверки используют отдельный ещё не занятый префикс и вывод. Профиль эксперимента был изолирован. В тёплом префиксе также выполнены `ldd` для плеера и INSTEAD, `pkg-config --modversion sdl3`, `timeout 20s xvfb-run -a -s '-screen 0 1920x1080x24 -noreset' …` для графической пробы и `timeout 10s dbus-run-session -- bash …`. Отрицательные проверки Maintenance вернули коды 2 для пересоздания занятого префикса и 1 для проверки отсутствующего префикса. Тёплая сборка из более старого checkout дала 10/10 CTest, а проверка актуального main с холодными зависимостями — 19/19.

## 6. Предложения по приоритету

### Обязательные исправления

1. **Согласовать Setup и Startup.** Один источник путей, одна активация и одинаковая готовность в обоих случаях. Предложенный префикс `/workspace/nlb-cloud/v1` отделён от старого рабочего каталога. Для тестового профиля Setup подготавливает три входа Wolfman из pins каталога и выполняет doctor перед созданием `ready.sha256`. При отсутствии готового окружения старт показывает диагноз и путь, вместо запуска CMake по старому build.
2. **Привязать плеер к тестируемому SHA.** Сборка `nlb_sdl` и CTest выполняется для фактически выбранного исходного HEAD в отдельном build. Долгоживущий префикс содержит инструменты, библиотеки и данные. Setup фиксирует CMake, APT и исходный version manifest. `pkg-config --modversion sdl3` в тёплом окружении вернул 1 при рабочем CMake, поэтому проверку CMake и загрузку SDL нужно считать основными. Для внешних потребителей добавляется точный путь к `sdl3.pc`.
3. **Утвердить контракт базового образа.** Явно записать Debian trixie amd64, C/C++ toolchain, Python с Pillow, xwininfo, xprop из x11-utils и ImageMagick, D-Bus и проверку pidfd/subreaper. Носители и версии из базового образа показаны отдельно. При смене образа совместимость переаттестуется.
4. **Проверить два варианта входа.** Сначала Setup из пустого кеша на новой базе, затем новый чат из опубликованного снимка. Оба результата и фактический SKU/версия образа фиксируются у Владельца. Успешный smoke требует двух exit code 0, семантического вердикта компаратора и свежих отчётов.

### Рекомендуемые улучшения

- Хранить текстовый Setup и диагностические сценарии под Git. Выбор точного набора данных делегировать существующему каталогу. Использовать CI fetch helper только из заведомо нового префикса. Его текущее удаление неверного дерева подходит для контролируемого нового кэша, запрещает использование в ранее существовавшем каталоге с пользовательскими данными.
- Разделить smoke на проверку готовности без игры и маршрут для двух движков. Использовать уже принятый `--isolated-x11` для INSTEAD, отдельный Xvfb для SDL и структурные exit codes. Рассчитать параллелизм сборки по ограничению cgroup. На данном профиле 3–4 задания достаточно. Во время графических прогонов избегать конкурирующих тяжёлых сборок.
- Делать выводы об API GitHub по конкретной операции. Для Draft PR условно обсудить разрешение `api.github.com` или привычное создание в интерфейсе GitHub от имени Владельца, если задача этого требует. Локальным тестам хватает существующей сети. Токены и правила авторизации хранятся в штатных настройках.
- Предусмотреть место для копии зависимостей и опциональных архивов, отличное от каталога результатов. Порядок передачи результатов описан в [отчёте о знаниях](KNOWLEDGE_TRANSFER_REPORT.md).

### Необязательные оптимизации

- Подготовить минимальный опубликованный снимок без прежних smoke, пользовательских временных файлов, сборок плеера, vcpkg-дубликата, APT-архивов и исходников сторонних средств. Делать это сборкой нового контролируемого префикса. Текущее состояние и evidence сохраняются до решения Владельца.
- Добавить ключ кеша для зависимости от рецепта, ABI базового образа и закреплённых входов. Для ближайшей версии хватает проверки SHA рецепта и конкретных pins. Глубокое кеширование компиляции плеера имеет смысл только после измерения экономии и контроля ключа `HEAD + toolchain + CMake options`.
- При необходимости добавить профиль «Разработчик CLI» без данных Wolfman и отдельный «Тестировщик Linux/X11». Профиль тестировщика по умолчанию должен быть полезен без дозагрузки. Профили Windows/UE/Android и другие книги остаются отдельными рабочими окружениями.

### Изменения, от которых следует отказаться

- Обновление SDL, INSTEAD, Debian snapshot, vcpkg и игровых pins без конкретной проверенной причины. Здесь рабочие версии воспроизведены.
- `sudo apt install`, отключение подписи или TLS, установки «latest», бессистемное расширение сетевого доступа и добавление токена в скрипты или переменные обзора.
- Подавление неуспешных строгих вердиктов раннера, снижение критериев CI, глобальные процессы X11/D-Bus и широкая рассылка сигналов. Исправления продуктового кода и раннера проходят отдельное ревью.
- Перенос содержимого снимка, гигабайтов данных или бинарников в Git. Логи evidence остаются в отдельных ветках по регламенту. Удаление старых готовых и диагностических деревьев в maintenance по умолчанию исключено.

## 7. Переменные и границы профиля

| Переменная | Фактическое или предлагаемое значение | Применение |
|---|---|---|
| `NLB_REPO` | Предлагаемый default `/workspace/NLBNavigator` | Канонический checkout. Фактический SHA проверяется при старте задания. |
| `NLB_CLOUD_ROOT` | Текущий Setup `/tmp/nlb-cloud-env-v1`. Предложение `/workspace/nlb-cloud/v1` | Выбор выделенного префикса установки. Меняется осознанно при публикации новой ревизии. |
| `NLB_ENV` | Тёплый default `/workspace/nlb-environment` после старой активации. В предложении равен `NLB_CLOUD_ROOT` | Общая ссылка на готовые данные и инструменты. Задаётся скриптом, отдельная настройка Codex не нужна. |
| `NLB_JOBS` | `4` по умолчанию, в холодном эксперименте `3` | CMake/Ninja. Рутина для производительности, не версия зависимости. |
| `NLB_RUN_ROOT` | `/workspace/scratch` | Только новый каталог для каждого процесса и попытки, проверка канонического пути. |
| `PATH` | В начале `$NLB_ENV/instead/bin` и `$NLB_ENV/debian/usr/bin` | Предложенный layout. Тёплая активация использует `root/usr/bin` и `root/usr/games`. |
| `LD_LIBRARY_PATH`, `CMAKE_PREFIX_PATH` | `$NLB_ENV/mixer`, `$NLB_ENV/sdl`, извлечённый sysroot. Подкаталоги `lib` для загрузчика. | Выбор нужного SDL 3.4.18 вместо также имеющегося Debian SDL. Настройки применяются только в активированном shell. |
| `PKG_CONFIG_PATH`, `PKG_CONFIG_SYSROOT_DIR`, `C_INCLUDE_PATH`, `CPLUS_INCLUDE_PATH`, `LIBRARY_PATH` | Подкаталоги локального префикса. `PKG_CONFIG_SYSROOT_DIR` и include/library overrides ограничены фазой сборки сторонних проектов. | Действие не распространяется глобально на CMake/компилятор в другом чате. |
| `XDG_CONFIG_DIRS`, `XDG_DATA_DIRS` | Извлечённые системные ресурсы перед штатными каталогами. | Это ресурсы для чтения, пользовательские XDG у каждого прогона собственные. |
| `HOME`, `USERPROFILE`, `XDG_*_HOME`, `XDG_RUNTIME_DIR`, `TMPDIR`, `TMP`, `TEMP`, `APPDATA`, `LOCALAPPDATA` | Новый каталог конкретной проверки | Не задавать во всей среде. В отчёт попадают пути и параметры прогона, не содержимое профиля. |
| `SDL_AUDIODRIVER`, `SDL_VIDEODRIVER` | `dummy`, `x11` для headless smoke | Только для игровых процессов проверки. |
| `PYTHONDONTWRITEBYTECODE` | `1` | Активированный shell, чтобы не засорять checkout. |
| `GAME_REF`, `REFERENCE_REF`, `BASE_THEME_REF` | Три SHA из каталога из п. 3 | Временные входы CI fetch helper. Избегать дублирования в настройках. |

Сетевые proxy и учётные данные поставляет платформа. Имена `GH_TOKEN`/`GITHUB_TOKEN` проверялись без чтения значений. В доступном черновике секреты и пользовательские runtime-переменные не заявлены. Установка новых секретов для описанного workflow не предлагается.

## 8. Настройки Владельца и план приёмки свежей сессии

Владелец после согласования открывает **Settings → Codex Cloud → Environments → NLBNavigator**, сохраняет идентификатор версии для отката и проверяет выставленный ref репозитория. В Setup script (`install_script`) вызывает `bash /workspace/NLBNavigator/tools/cloud/setup.sh` после задания путей, а в Startup (`start_skill`) переносит предложенный текст. Maintenance — `tools/cloud/maintenance.sh --check`, пересоздание — только в новом явном префиксе. В доступных полях отдельный автоматически исполняемый Maintenance не показан. Смена политики для записи PR через API рассматривается только при необходимости и с проверкой полномочий. Предлагаемый код и инструкции в разделе с полными текстами ниже.

Сохранённые поля Setup и Startup уже были прочитаны из доступного черновика. Для закрытия возможного расхождения нужны значения именно опубликованной версии, если они отличаются от черновика, либо результат новой задачи с этим снимком. Достаточно версии, статусов и обезличенных логов Setup/doctor.

1. Утвердить тексты с Ревьюером и Владельцем, закрепить согласованный ref с рецептами и предыдущую опубликованную версию для отката.
2. В одноразовом префиксе на свежем Codex Debian trixie amd64 выполнить весь предлагаемый Setup. Зафиксировать версию базы, пакетные версии, три pins, SHA источников, время и коды. Убедиться, что marker появился после doctor и `maintenance.sh --check` вернул 0. Попытка пересоздать занятый префикс должна давать отказ. Результаты предыдущего replay не заменяют эту проверку.
3. Владелец публикует согласованную версию и открывает отдельную новую задачу Codex именно с этим профилем. Сверить фактический и последний опубликованный идентификаторы конфигурации, Git refs, фактический `HEAD` и чистоту. Без переноса сборок, профилей и живых процессов из текущего чата.
4. В свежей задаче активация и doctor, затем чистая CMake/Ninja-сборка `nlb_sdl` и `nlb_save_portion_test`, `ctest --output-on-failure`, `unittest discover`, `validate_catalog.py` и `check_wolfman_paired_save_load.py --check`. Собирать и проверять фактические числа для выбранного HEAD. Никаких ручных установок в проверяемой новой задаче.
5. Контроль использования `xprop` и Openbox, частных дисплея и D-Bus, `wolfman-opening` по обоим движкам, компаратор после двух кодов 0, три актуальных отчёта и штатная семантика 7 шагов. D1–D5 или полный каталог выполнять только как отдельно согласованную часть приёмки. Первичные результаты согласованных функциональных прогонов публиковать по `AGENTS.md`.
6. Фиксировать отдельно успех холодного воспроизведения, работу публикации и результат новой задачи. При отказе сохранить первичные данные и оставить решение об откате Владельцу.

## 9. Полные предлагаемые Setup, Maintenance и связанные скрипты

Полные тексты для согласования. В обновлении добавлено требование x11-utils для xprop. Скрипт doctor проверяет команду на Xvfb. Присутствие Openbox на дисплее дополнительно проверено независимым коротким запуском. Предыдущая и предложенная конфигурации описаны в отчёте.

### Текст поля Setup script

```bash
#!/usr/bin/env bash
set -euo pipefail
export NLB_REPO=/workspace/NLBNavigator
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/scratch
mkdir -p "$NLB_RUN_ROOT"
bash "$NLB_REPO/tools/cloud/setup.sh"
```

Поле start_skill берётся из раздела start_skill.md. Maintenance остаётся скриптом репозитория для явного запуска.

### dependencies.lock

````bash
# Исходные версии и контрольные суммы воспроизведённого Setup.
DEBIAN_SNAPSHOT=20261123T000000Z
SDL_VERSION=3.4.18
SDL_SHA512=12fcb5592016b27922b08d1580d75f5f15c72e67cf04415e2bd824dc7563ac940c25bbe368b03d0a755f5832803049467e3d0ee6784ed3684792bc4d7741af50
MIXER_VERSION=3.2.4
MIXER_SHA512=f173ff0346c1645f665fc17c78021b0487fcb2742a6228663872afc0ff926c1f19e3e3c150f352020b7523bb5de924390980dd8978c4b223cde83a16048f0d2d
INSTEAD_VERSION=3.5.2
INSTEAD_REF=85c0244fb04fb0359135bc45165b2d2d02d22d53
INSTEAD_SHA512=37df701402b001be4ced2902bbfc8da59cf2f5705fc3f9cf5465e4101bc018ab108abcad2184df395bb396cfd1a98aa055754ba2b56e397c9ef1d10711ef92bc
````

### setup.sh

````bash
#!/usr/bin/env bash
set -euo pipefail
umask 077
case "${1:-}" in
  ''|--check) [[ $# -le 1 ]] || exit 2 ;;
  *) echo 'Использование: setup.sh [--check]' >&2; exit 2 ;;
esac

scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$scripts/dependencies.lock"
source /etc/os-release
[[ "${ID:-}:${VERSION_CODENAME:-}:$(dpkg --print-architecture)" == debian:trixie:amd64 ]] ||
  { echo 'Требуется Debian trixie amd64.' >&2; exit 2; }
prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
repo=${NLB_REPO:-/workspace/NLBNavigator}
jobs=${NLB_JOBS:-4}
[[ "$prefix" =~ ^/workspace/(nlb-cloud|scratch)/[a-zA-Z0-9_./-]+$ &&
   "$(realpath -m -- "$prefix")" == "$prefix" && "$jobs" =~ ^[1-9][0-9]*$ ]] ||
  { echo 'Нужен канонический NLB_CLOUD_ROOT и положительный NLB_JOBS.' >&2; exit 2; }
[[ "$(realpath -e -- "$repo")" == "$repo" && -s "$repo/tests/differential/catalog.json" ]] ||
  { echo 'Укажите канонический NLB_REPO.' >&2; exit 2; }
pin_text=$(python3 "$scripts/wolfman-pins.py" "$repo/tests/differential/catalog.json")

# Хешируем только входы рецепта, чтобы правка плеера не сбрасывала кэш инструментов.
recipe=$(
  cd "$scripts"
  sha256sum dependencies.lock setup.sh activate.sh doctor.sh wolfman-pins.py
  cd "$repo"
  sha256sum tests/differential/ci/fetch_test_data.sh
  printf '%s\n' "$pin_text"
)
fingerprint=$(printf '%s\n' "$recipe" | sha256sum | cut -d' ' -f1)
if [[ -f "$prefix/ready.sha256" && ! -L "$prefix/ready.sha256" &&
      "$(<"$prefix/ready.sha256")" == "$fingerprint" ]]; then
  NLB_CLOUD_ROOT="$prefix" NLB_REPO="$repo" bash "$scripts/doctor.sh"
  exit
fi
if [[ "${1:-}" == --check ]]; then
  echo 'Префикс отсутствует, не готов или относится к другой версии рецепта.' >&2
  exit 1
fi
[[ ! -v NLB_ACTIVE_ROOT ]] ||
  { echo 'Запустите Setup из shell без предварительной активации.' >&2; exit 2; }
mkdir -p -- "$(dirname -- "$prefix")"
mkdir -- "$prefix" ||
  { echo 'Префикс занят. Сохраните его для диагностики и укажите новый.' >&2; exit 2; }
exec 9>"$prefix/setup.lock"
flock 9
export NLB_CLOUD_ROOT="$prefix" NLB_REPO="$repo"
apt_root="$prefix/apt"
sysroot="$prefix/debian"
mkdir -p "$apt_root"/{archives,lists,empty} "$prefix"/{src,build} "$sysroot"

# APT проверяет подпись архива, хеши индексов и пакетов.
cat > "$apt_root/sources.list" <<APT_SOURCE
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg check-valid-until=no] https://snapshot.debian.org/archive/debian/${DEBIAN_SNAPSHOT}/ trixie main
APT_SOURCE
cat > "$apt_root/apt.conf" <<APT_CONF
Dir::Etc::main "/dev/null";
Dir::Etc::parts "$apt_root/empty";
Dir::Etc::sourcelist "$apt_root/sources.list";
Dir::Etc::sourceparts "$apt_root/empty";
Dir::State::lists "$apt_root/lists";
Dir::Cache "$apt_root";
Dir::Cache::archives "$apt_root/archives";
Debug::NoLocking "true";
APT::Update::Error-Mode "any";
Acquire::Languages "none";
Acquire::Retries "3";
APT_CONF
APT_CONFIG="$apt_root/apt.conf" apt-get update
APT_CONFIG="$apt_root/apt.conf" apt-get -y --download-only --no-install-recommends install \
  cmake ninja-build xvfb xauth xdotool openbox x11-utils \
  libsdl3-image-dev libsdl3-ttf-dev libfreetype-dev zlib1g-dev \
  libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxi-dev libxfixes-dev \
  libxinerama-dev libxss-dev libgl-dev libegl-dev \
  libsdl2-dev libsdl2-image-dev libsdl2-ttf-dev libsdl2-mixer-dev libluajit-5.1-dev
for deb in "$apt_root/archives/"*.deb; do
  dpkg-deb --show --showformat='${Package}\t${Version}\t${Architecture}\n' "$deb"
  dpkg-deb -x "$deb" "$sysroot"
done > "$prefix/debian-packages.tsv"

# Некоторые development-пакеты ссылаются на runtime базового образа.
for link in "$sysroot"/usr/lib/x86_64-linux-gnu/*.so; do
  [[ -L "$link" && ! -e "$link" ]] || continue
  target=$(readlink "$link")
  [[ "$target" != */* && -e "/usr/lib/x86_64-linux-gnu/$target" ]] || continue
  ln -sfn "/usr/lib/x86_64-linux-gnu/$target" "$(dirname "$link")/$target"
done

fetch_source() {
  local name=$1 url=$2 sha512=$3 archive="$prefix/src/$1.tar.gz"
  if [[ ! -f "$archive" ]]; then
    curl -fLsS --retry 3 --max-time 180 "$url" -o "$archive.part"
    printf '%s  %s\n' "$sha512" "$archive.part" | sha512sum -c -
    mv "$archive.part" "$archive"
  fi
  printf '%s  %s\n' "$sha512" "$archive" | sha512sum -c -
  mkdir -p "$prefix/src/$name"
  tar xzf "$archive" --strip-components=1 -C "$prefix/src/$name"
}

fetch_source sdl "https://codeload.github.com/libsdl-org/SDL/tar.gz/refs/tags/release-$SDL_VERSION" "$SDL_SHA512"
fetch_source mixer "https://codeload.github.com/libsdl-org/SDL_mixer/tar.gz/refs/tags/release-$MIXER_VERSION" "$MIXER_SHA512"
fetch_source instead "https://codeload.github.com/instead-hub/instead/tar.gz/$INSTEAD_REF" "$INSTEAD_SHA512"

source "$scripts/activate.sh"
# Системные заголовки и pc нужны на этапе сборки из исходников.
export C_INCLUDE_PATH="$sysroot/usr/include:$sysroot/usr/include/x86_64-linux-gnu"
export CPLUS_INCLUDE_PATH="$C_INCLUDE_PATH"
export LIBRARY_PATH="$sysroot/usr/lib/x86_64-linux-gnu"
export PKG_CONFIG_PATH="$sysroot/usr/lib/x86_64-linux-gnu/pkgconfig:$sysroot/usr/share/pkgconfig"
export PKG_CONFIG_SYSROOT_DIR="$sysroot"
build_dependency() {
  local name=$1
  shift
  cmake -S "$prefix/src/$name" -B "$prefix/build/$name" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix/$name" "$@"
  cmake --build "$prefix/build/$name" --parallel "$jobs"
  cmake --install "$prefix/build/$name"
}
build_dependency sdl -DSDL_X11=ON -DSDL_X11_XTEST=OFF -DSDL_WAYLAND=OFF \
  -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_ALSA=OFF -DSDL_IBUS=OFF \
  -DSDL_PULSEAUDIO=OFF -DSDL_SNDIO=OFF -DSDL_PIPEWIRE=OFF -DSDL_KMSDRM=OFF
build_dependency mixer -DSDLMIXER_VENDORED=OFF -DSDLMIXER_TESTS=OFF \
  -DSDLMIXER_EXAMPLES=OFF -DSDLMIXER_FLAC=OFF -DSDLMIXER_GME=OFF -DSDLMIXER_MOD=OFF \
  -DSDLMIXER_MP3=OFF -DSDLMIXER_MIDI=OFF -DSDLMIXER_OPUS=OFF \
  -DSDLMIXER_VORBIS_VORBISFILE=OFF -DSDLMIXER_WAVPACK=OFF
build_dependency instead -DWITH_GTK3=OFF -DSDL2_LIBRARY=/usr/lib/x86_64-linux-gnu/libSDL2-2.0.so.0

# Скрипт выборки CI вызывается только в новом префиксе с отсутствующими данными.
[[ ! -e "$prefix/test-data" && ! -L "$prefix/test-data" ]]
read -r GAME_REF REFERENCE_REF BASE_THEME_REF <<< "$pin_text"
export GAME_REF REFERENCE_REF BASE_THEME_REF
(cd "$prefix" && bash "$repo/tests/differential/ci/fetch_test_data.sh")

# Doctor использует обычное окружение активации в отдельном процессе.
env -u NLB_ACTIVE_ROOT -u PKG_CONFIG_SYSROOT_DIR -u C_INCLUDE_PATH -u CPLUS_INCLUDE_PATH \
    -u LIBRARY_PATH bash "$scripts/doctor.sh" --active
printf '%s\n' "$fingerprint" > "$prefix/ready.sha256.tmp"
mv -- "$prefix/ready.sha256.tmp" "$prefix/ready.sha256"
printf 'Готово. Активируйте через %s/activate.sh\n' "$scripts"
````

### activate.sh

````bash
#!/usr/bin/env bash
# Подключать через source в shell текущей задачи.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo 'Подключите activate.sh через source.' >&2
  exit 2
fi
nlb_prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
if [[ "$(realpath -e -- "$nlb_prefix")" != "$nlb_prefix" || ! -d "$nlb_prefix/debian/usr" ]]; then
  echo "Префикс недоступен: $nlb_prefix" >&2
  return 1
fi
if [[ -v NLB_ACTIVE_ROOT ]]; then
  [[ "$NLB_ACTIVE_ROOT" == "$nlb_prefix" ]]
  return
fi
export NLB_CLOUD_ROOT="$nlb_prefix" NLB_ENV="$nlb_prefix" NLB_ACTIVE_ROOT="$nlb_prefix"
export PATH="$NLB_ENV/instead/bin:$NLB_ENV/debian/usr/bin:$PATH"
export LD_LIBRARY_PATH="$NLB_ENV/mixer/lib:$NLB_ENV/sdl/lib:$NLB_ENV/debian/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CMAKE_PREFIX_PATH="$NLB_ENV/mixer:$NLB_ENV/sdl:$NLB_ENV/debian/usr${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}"
export PKG_CONFIG_PATH="$NLB_ENV/mixer/lib/pkgconfig:$NLB_ENV/sdl/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
export XDG_CONFIG_DIRS="$NLB_ENV/debian/etc/xdg:${XDG_CONFIG_DIRS:-/etc/xdg}"
export XDG_DATA_DIRS="$NLB_ENV/debian/usr/share:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
export PYTHONDONTWRITEBYTECODE=1
unset nlb_prefix
````

### maintenance.sh

````bash
#!/usr/bin/env bash
set -euo pipefail
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
case "${1:---check}" in
  --check)
    [[ $# -le 1 ]] || exit 2
    bash "$scripts/setup.sh" --check
    root=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
    test -s "$root/ready.sha256"
    printf 'SHA рецепта %s\n' "$(<"$root/ready.sha256")"
    du -sh -- "$root"
    ;;
  --recreate)
    [[ $# == 2 && ! -e "$2" && ! -L "$2" ]] || {
      echo 'Укажите новый префикс для --recreate.' >&2
      exit 2
    }
    NLB_CLOUD_ROOT="$2" bash "$scripts/setup.sh"
    ;;
  *) echo 'Использование: maintenance.sh [--check | --recreate NEW_PREFIX]' >&2; exit 2 ;;
esac
````

### doctor.sh

````bash
#!/usr/bin/env bash
set -euo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
repo=${NLB_REPO:-/workspace/NLBNavigator}
case "${1:-}" in
  '') source "$scripts/activate.sh" ;;
  --active) : "${NLB_ENV:?Выполните активацию}" ;;
  *) echo 'Использование: doctor.sh [--active]' >&2; exit 2 ;;
esac
source "$scripts/dependencies.lock"
fail() { printf 'ОШИБКА готовности: %s\n' "$*" >&2; exit 1; }
for tool in gcc g++ cmake ctest ninja python3 git pkg-config Xvfb xvfb-run xauth \
            xdotool openbox xwininfo xprop import sdl-instead dbus-run-session dbus-daemon timeout; do
  command -v "$tool" >/dev/null || fail "нет $tool"
done
for tool in cmake ninja sdl-instead; do
  real=$(realpath -e -- "$(command -v "$tool")")
  [[ "$real" == "$NLB_ENV/"* ]] || fail "$tool разрешился вне префикса"
done
[[ "$(sdl-instead -version)" == "$INSTEAD_VERSION" ]] || fail 'версия INSTEAD'
python3 - <<'PY'
import ctypes as c
import os
import signal
import sys
import PIL
from PIL import Image, ImageChops, ImageStat
assert hasattr(os, "P_PIDFD")
handle = os.pidfd_open(os.getpid())
try:
    signal.pidfd_send_signal(handle, 0)
finally:
    os.close(handle)
assert c.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) == 0
print(f"Python {sys.version.split()[0]}, Pillow {PIL.__version__}, Linux pidfd/subreaper OK")
PY

run_parent=${NLB_RUN_ROOT:-/workspace/scratch}
[[ "$run_parent" == /workspace/scratch || "$run_parent" == /workspace/scratch/* ]] ||
  fail 'NLB_RUN_ROOT должен находиться в /workspace/scratch'
[[ "$(realpath -e -- "$run_parent")" == "$run_parent" ]] || fail 'неканонический NLB_RUN_ROOT'
out=$(mktemp -d "$run_parent/nlb-doctor.XXXXXXXX")
for path in home config data cache state runtime tmp appdata localappdata; do
  mkdir -m 700 "$out/$path"
done
export HOME="$out/home" USERPROFILE="$out/home" XDG_CONFIG_HOME="$out/config" XDG_DATA_HOME="$out/data" \
       XDG_CACHE_HOME="$out/cache" XDG_STATE_HOME="$out/state" XDG_RUNTIME_DIR="$out/runtime" \
       APPDATA="$out/appdata" LOCALAPPDATA="$out/localappdata" TMPDIR="$out/tmp" TMP="$out/tmp" TEMP="$out/tmp"
# Системный package registry CMake проверяется при сборке плеера. Здесь проверяем реальный драйвер и библиотеки.
timeout 20s xvfb-run -a -s '-screen 0 1920x1080x24 -noreset' \
  bash -eu -c '
    xdotool version
    xwininfo -root -stats > "$1/xwininfo.txt"
    xprop -root _NET_SUPPORTING_WM_CHECK > "$1/xprop.txt"
    import -window root -resize 8x8 "$1/x11.png"
    SDL_VIDEODRIVER=x11 python3 - "$1/x11.png" "$2" "$3" <<'"'"'PY'"'"'
import ctypes as c
import sys
from PIL import Image
with Image.open(sys.argv[1]) as image:
    image.verify()
sdl = c.CDLL("libSDL3.so.0")
sdl.SDL_Init.argtypes = [c.c_uint32]
sdl.SDL_Init.restype = c.c_bool
sdl.SDL_GetError.restype = c.c_char_p
sdl.SDL_GetCurrentVideoDriver.restype = c.c_char_p
version = sdl.SDL_GetVersion()
observed = f"{version // 1000000}.{version // 1000 % 1000}.{version % 1000}"
assert observed == sys.argv[2], observed
assert sdl.SDL_Init(32), sdl.SDL_GetError()
assert sdl.SDL_GetCurrentVideoDriver() == b"x11"
sdl.SDL_Quit()
for name in ("libSDL3_image.so.0", "libSDL3_ttf.so.0", "libSDL3_mixer.so.0"):
    library = c.CDLL(name)
    if "mixer" in name:
        version = library.MIX_Version()
        observed = f"{version // 1000000}.{version // 1000 % 1000}.{version % 1000}"
        assert observed == sys.argv[3], observed
PY
  ' _ "$out" "$SDL_VERSION" "$MIXER_VERSION"
timeout 10s dbus-run-session -- bash -eu -c 'test -n "${DBUS_SESSION_BUS_ADDRESS-}"'

pin_text=$(python3 "$scripts/wolfman-pins.py" "$repo/tests/differential/catalog.json")
read -r book export_commit theme <<< "$pin_text"
names=(wolfman instead-am_i_a_monster_vn instead)
pins=("$book" "$export_commit" "$theme")
for i in "${!names[@]}"; do
  path="$NLB_ENV/test-data/${names[i]}"
  [[ "$(realpath -e -- "$path")" == "$path" &&
     "$(git --no-optional-locks -C "$path" rev-parse HEAD)" == "${pins[i]}" &&
     -z "$(git --no-optional-locks -C "$path" status --porcelain)" ]] ||
    fail "данные ${names[i]}"
  modules=$(git --no-optional-locks -C "$path" submodule status --recursive)
  if grep -qE '^[-+U]' <<< "$modules"; then fail "подмодули ${names[i]}"; fi
  printf '%s %s\n' "${names[i]}" "${pins[i]}"
done
test -s "$NLB_ENV/test-data/wolfman/images/title.png"
test -s "$NLB_ENV/test-data/instead-am_i_a_monster_vn/main.lua"
test -s "$NLB_ENV/test-data/instead/themes/default/theme.ini"
printf 'Диагностика готовности завершена. Результаты %s\n' "$out"
````

### wolfman-pins.py

````python
"""Печатает ровно три полных SHA Wolfman из каталога тестов."""
import json
import re
import sys
from pathlib import Path

catalog = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
book, = (book for book in catalog["books"] if book["id"] == "wolfman")
expected = (
    (book["nlb"], "nlbproject/wolfman"),
    (book["instead"], "nlbproject/instead-am_i_a_monster_vn"),
    (catalog["base_theme"], "instead-hub/instead"),
)
pins = []
for data, repository in expected:
    commit = data["reference_commit"]
    if data["repository"] != repository or not re.fullmatch(r"[a-f0-9]{40}", commit):
        sys.exit(f"Некорректный pin каталога: {repository}")
    pins.append(commit)
print(*pins)
````

### smoke.sh

````bash
#!/usr/bin/env bash
set -euo pipefail
umask 077
tools_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$tools_dir/activate.sh"
repo=${NLB_REPO:-/workspace/NLBNavigator}
player=${1:?Укажите путь к nlb_sdl текущего checkout}
[[ "$player" == "$(realpath -e -- "$player")" && -x "$player" ]]
parent=${NLB_RUN_ROOT:-/workspace/scratch}
[[ "$parent" == /workspace/scratch || "$parent" == /workspace/scratch/* ]]
[[ "$parent" == "$(realpath -e -- "$parent")" ]]
out=$(mktemp -d "$parent/nlb-opening.XXXXXXXX")
cd "$repo"
data="$NLB_ENV/test-data"
route=tests/differential/routes/wolfman-opening.json
runner=(python3 tests/differential/run_route.py --route "$route")
set +e
"${runner[@]}" --runtime instead --isolated-x11 --timeout 360 \
  --instead-binary "$NLB_ENV/instead/bin/sdl-instead" --game "$data/instead-am_i_a_monster_vn" \
  --base-theme "$data/instead/themes/default" --output "$out/instead" >"$out/instead.log" 2>&1
instead_status=$?
out_profile="$out/sdl-profile"
mkdir -m 700 "$out_profile"
for dir in home config data cache state runtime tmp appdata localappdata; do
  mkdir -m 700 "$out_profile/$dir"
done
HOME="$out_profile/home" USERPROFILE="$out_profile/home" XDG_CONFIG_HOME="$out_profile/config" \
XDG_DATA_HOME="$out_profile/data" XDG_CACHE_HOME="$out_profile/cache" XDG_STATE_HOME="$out_profile/state" \
XDG_RUNTIME_DIR="$out_profile/runtime" APPDATA="$out_profile/appdata" LOCALAPPDATA="$out_profile/localappdata" \
TMPDIR="$out_profile/tmp" TMP="$out_profile/tmp" TEMP="$out_profile/tmp" SDL_AUDIODRIVER=dummy \
SDL_VIDEODRIVER=x11 timeout --signal=TERM --kill-after=5s 195s \
  xvfb-run -a -s '-screen 0 1920x1080x24 -noreset' "${runner[@]}" --runtime nlbnavigator --timeout 180 \
  --player "$player" --book "$data/wolfman" --theme "$data/instead-am_i_a_monster_vn/themes/default" \
  --base-theme "$data/instead/themes/default" --output "$out/nlbnavigator" >"$out/nlbnavigator.log" 2>&1
sdl_status=$?
printf 'instead\t%s\nnlbnavigator\t%s\n' "$instead_status" "$sdl_status" >"$out/exit-codes.tsv"
printf 'Результаты %s\n' "$out"
if (( instead_status != 0 || sdl_status != 0 )); then exit 1; fi
"${runner[@]}" --runtime compare --output "$out" >"$out/compare.log" 2>&1
compare_status=$?
printf 'compare\t%s\n' "$compare_status" >>"$out/exit-codes.tsv"
if (( compare_status != 0 )); then exit "$compare_status"; fi
set -e
python3 - "$out" "$route" <<'PY'
import json
import sys
from pathlib import Path

root, route_path = map(Path, sys.argv[1:])
route = json.loads(route_path.read_text())
expected = [step["id"] for step in route["steps"]]
for path in ("instead/route-report.json", "nlbnavigator/route-report.json", "comparison-report.json"):
    report = json.loads((root / path).read_text())
    identity = report["route"] if path.startswith("comparison") else report["metadata"]["route_id"]
    assert identity == route["id"] and report["ok"] is True and report["errors"] == [], path
    assert [step["id"] for step in report["steps"]] == expected, path
    print(f"{path}: OK, {len(expected)} контрольных шагов")
PY
````

### start_skill.md

````markdown
# NLBNavigator · Codex Cloud Linux

Работайте в существующем `/workspace/NLBNavigator`. Прочитайте `AGENTS.md`
и `CLAUDE.md`, проверьте `git status`, фактический `HEAD` и необходимые
удалённые refs. Сборка и результаты лежат в новом каталоге под
`/workspace/scratch`. Для выбора ветки следуйте поручению Владельца.

```bash
cd /workspace/NLBNavigator
source tools/cloud/activate.sh
bash tools/cloud/maintenance.sh --check
run=$(mktemp -d "${NLB_RUN_ROOT:-/workspace/scratch}/nlb-task.XXXXXXXX")
cmake -S . -B "$run/build" -G Ninja -DNLB_BUILD_APPS=ON -DNLB_WITH_SDL3=ON -DNLB_BUILD_TESTS=ON
cmake --build "$run/build" --target nlb_sdl nlb_save_portion_test --parallel "${NLB_JOBS:-4}"
ctest --test-dir "$run/build" --output-on-failure
python3 -m unittest discover -s tests/differential -p 'test_*.py'
python3 tests/differential/validate_catalog.py
```

Для первого задания в опубликованной версии и для проверки графического
пути запустите `bash tools/cloud/smoke.sh "$run/build/nlb_sdl"`.
Прогоны D1–D5, отдельные сюжетные маршруты и публикация evidence
выполняются при соответствующей задаче. Сохраняйте первичные журналы,
фактические коды и SHA по `AGENTS.md`.

Если диагностика указывает на отсутствие подготовленного префикса,
зафиксируйте ошибку и идентификатор версии среды. Владелец проверяет
опубликованную версию или выполняет согласованный bootstrap в отдельном
пустом префиксе. Бинарник плеера собирается для проверяемого HEAD.
````
