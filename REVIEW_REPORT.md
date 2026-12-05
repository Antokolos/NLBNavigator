# Входная приёмка NLBNavigator-Tester v2

**Вердикт Тестировщика — PASS.** Проверка выполнена 5 декабря 2026 года в новом экземпляре опубликованной среды. Отсчёт локального времени ведётся по Омску, UTC+06:00. Точное время команд в [первичном журнале](command-exits.tsv) приведено в UTC.

Роль — Тестировщик NLBNavigator. Исходный HEAD и удалённый `main` — `d0a4b7cd843dc073f4944eca404cb9cf58390f24`. Утверждённый рецепт и `refs/pull/82/head` — `7908b0f0385e53e65a0256e815a8d31eff2b3d07`. Оба файла регламента прочитаны полностью по проверенному HEAD и совпали с удалённым `main`. Проверка охватывает опубликованную среду, один парный opening и публикацию доказательств в отдельной ветке. [AGENTS.md](https://github.com/Antokolos/NLBNavigator/blob/d0a4b7cd843dc073f4944eca404cb9cf58390f24/AGENTS.md) · [CLAUDE.md](https://github.com/Antokolos/NLBNavigator/blob/d0a4b7cd843dc073f4944eca404cb9cf58390f24/CLAUDE.md) · [Руководство](https://github.com/Antokolos/NLBNavigator/blob/7908b0f0385e53e65a0256e815a8d31eff2b3d07/docs/cloud/CODEX_ENVIRONMENT.md) · [PR #82](https://github.com/Antokolos/NLBNavigator/pull/82)

## Опубликованная среда

- Источник экземпляра и текущая опубликованная версия совпали. Полный идентификатор — `ad813ef924152b7fec706ac89c3fbe551f97d2b8a0e64bba7b53a685dde62c1e~cecfgver_6b142e7e20488199b17762b68ca95ee2`. [Состояние платформы](platform-status.json)
- При первом чтении оба канонических каталога `/workspace/nlb-cloud/v1` и `/workspace/nlb-cloud/runs` существовали. Установка и ремонт при приёмке не выполнялись. `ready.json` и `manifest.json` побайтно совпали с пересчитанным манифестом. `recipe-ref` и `profile` подтвердили утверждённую ревизию и `tester`. Хеши всех 18 `recipe_files` сверены с рабочими файлами и Git-объектами рецепта. У трёх игровых checkout сверены pins, чистота и состояние подмодулей. Ключ установки — `6b4695cc4b231fc9bb15078c01893d7e1c5a2313f5fdc5b22779e80bdeaaccc5`. [Первичная проверка](stage1.log) · [Манифест](manifest.json) · [Пересчитанный манифест](recomputed-manifest.json) · [Удалённые refs](refs-before.txt)
- Start skill со встроенной Maintenance, самостоятельная Maintenance и отдельный Doctor завершились с кодом `0`. Doctor подтвердил X11 с живым Openbox, SDL3 с X11 и dummy audio, PNG 1920×1080 и завершение потомков. Корни `jdk` и `maven` отсутствуют, а обнаруженная базовая Java резолвится из `/usr/bin/java` вне префикса. [Start skill](start-tester.log) · [Maintenance](maintenance.log) · [Doctor](doctor.log) · [Состояние процесса Doctor](doctor-details/doctor/x11/process.json)

## Входные проверки

| Проверка | Фактический результат | Журнал |
|---|---|---|
| Activation guards | 9/9, exit 0 | [unittest](activation-guards.log) |
| Свежая сборка | `nlb_main`, `nlb_sdl`, `nlb_save_portion_test`, exit 0 | [Сборка](build.log) · [Манифест сборки](build-manifest.json) · [ldd](nlb-sdl-ldd.txt) |
| CTest | 19/19, exit 0 | [CTest](ctest.log) |
| Python | 206 успешных, 18 пропусков только для Windows, exit 0 | [unittest](python.log) |
| Lua lifecycle | 11/11, exit 0 | [Коды по сценариям](lua-results/exit-codes.tsv) |
| Каталог | 22 валидных маршрута, exit 0 | [Валидатор](catalog.log) |
| Статическая D1–D5 | 17 фаз, exit 0 | [Валидатор](d1-d5-static.log) · [Спецификации](d1-d5-specs/) |
| `wolfman-opening` | 1 пара, `0/0/0` в порядке INSTEAD, NLBNavigator, compare | [Запуск](wolfman-opening.log) · [Первичные коды](wolfman-opening/exit-codes.tsv) |

### Парный opening

В каждом из трёх отчётов `ok=true`, `errors=[]`. У всех трёх наблюдателей и внутреннего наблюдателя INSTEAD `clean=true`, `leftover=false`, без отмены и тайм-аутов. Порядок контрольных точек совпадает с закреплённым маршрутом. [INSTEAD](wolfman-opening/instead/route-report.json) · [NLBNavigator](wolfman-opening/nlbnavigator/route-report.json) · [Сравнение](wolfman-opening/comparison-report.json) · [Исходные данные наблюдателей](wolfman-opening/logs/) · [Внутренний наблюдатель](wolfman-opening/instead/isolation/process.json)

| Шаг | Что сверено по первичным трассам |
|---|---|
| `title` | UUID титула и фоны двух движков |
| `opening` | UUID начальной сцены, первая видимая порция из 10 и текст |
| `opening-next-portion` | Вторая видимая порция из 10 и текст |
| `opening-choices` | Экран выбора, оба варианта в нужном порядке |
| `jump-over-fence` | Событие `act 02` в INSTEAD, UUID сцены 1.1, текст, `wolfiness=0`, `hp=3` |
| `robbery-final-portion` | Последняя порция из 5, `wolfiness=0`, `hp=3` |
| `robbery-choices` | Экран выбора и варианты «Съесть грабителя» и «Прогнать грабителя», `wolfiness=0`, `hp=3` |

Контрольные записи сверены с необработанным JSONL и TSV. У действий INSTEAD подтверждены свежие события ввода и подходящие записи сцены. В процессе анализа логов учтено, что при выводе диагностики тестом unittest может печатать `ok` на отдельной строке, а INSTEAD может фиксировать действие и сцену одной записью. Прогоны не повторялись. Пиксельные метрики сравнения носили справочный характер. D1–D5 запускалась с `--check` и подтверждает статическую валидацию фаз. [SDL JSONL](wolfman-opening/nlbnavigator/state-log.jsonl) · [INSTEAD TSV](wolfman-opening/instead/instead-state.tsv) · [Сводка сверки](acceptance-results.json)

### Происхождение и целостность

Стартовый путь `--player` и команда SDL указывают на бинарник из новой сборки. Манифест сборки фиксирует проверенный SHA, ключ установки и SHA-256 `nlb_sdl` `f5772e357fd4dc972e5d53847c1da0925122299d577d85c28c58f0950f73b434`. Сверены четыре SDL3-библиотеки из опубликованного префикса. Все три SHA-256 сборки совпали после прогона. Checkout остался чистым, `git diff --check` вернул `0`. [Хеши бинарников](binary-SHA256.txt) · [Проверка после сценария](binary-after.log) · [Проверка checkout](checkout-after.log)

Инвентарь префикса побайтно совпал до Start skill, после этапа 1 и после функциональных проверок. Учтены 16 806 записей, типы и права, UID/GID, mtime, хеши и размеры обычных файлов, цели символических ссылок. SHA-256 инвентаря — `b3e349753e9c7d444de10404e7551f2d67076fabed09802f9a60749351748ea9`. Для восстановления полного JSONL объедините `prefix-inventory/part-01.jsonl` … `part-19.jsonl` по номеру. [До](prefix-before.json) · [После этапа 1](prefix-after-stage1.json) · [После этапа 2](prefix-after.json) · [Сравнение](prefix-inventory-compare.log) · [Метод инвентаризации](prefix-inventory.py)

[Метаданные](metadata.json) · [SHA256SUMS](SHA256SUMS.txt) · [Handoff](HANDOFF.md)
