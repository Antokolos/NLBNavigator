# Независимая функциональная приёмка Draft PR #78

Роль — Тестировщик по issue #28. Исправление issue #76 проверено на
`5bcaf50b81357adc3163beccb62944c3576f1b96` от базы
`aa5f15e7517b38295879eeb473e3bf04df7d1230`. Прочитаны целиком
`AGENTS.md` и `CLAUDE.md`, версии обоих файлов на этих refs совпали.
Собственные сборка и прогоны выполнены в отдельном чистом checkout.
У каждого игрового процесса новый изолированный профиль. Версии,
зафиксированные игры и SHA-256 бинарей указаны в [metadata.json](metadata.json).
[Draft PR #78](https://github.com/Antokolos/NLBNavigator/pull/78) ·
[Issue #76](https://github.com/Antokolos/NLBNavigator/issues/76).

## Результат

**Функциональная приёмка #76 пройдена.** Семантическая сверка
315/315, код 0. Все 16 положительных пар дали 0 в обоих строгих
раннерах и штатном компараторе. Пустой слот дал ожидаемые 1/1 с
подтверждённым отсутствием восстановления. Дополнительно побайтово сверены
12 перенесённых нативных слотов, код 0.
[Коды раннеров](logs/semantic-verdict.json) ·
[Коды парных сравнений](logs/compare-all.log) ·
[Сверка файлов](logs/native-slot-audit.log).

## Матрица D1–D5

| Сценарий | NLBNavigator | INSTEAD |
|---|---|---|
| D1. Контроль без сохранений | Раннер 0, файлов слотов и команд сохранения/загрузки нет. | Раннер 0 в профиле с `autosave = 0`. Событий записи и чтения и файла autosave нет. |
| D2. Три возврата в A из B | Раннер 0. F5, затем три F9 со слотом 1. | Раннер 0. F8, затем три F9, команды подтверждены для `save9`. |
| D3. Перезапуск | Запись и чтение 0. Только `slot1.sav` в новом профиле. | Запись и чтение 0. Только `save9` в новом профиле, PID записи и чтения различаются. |
| D4. VN-порции | Первая и последняя page3, промежуточная и последняя page4, в той же сессии и после перезапуска. | Те же сценарии. Восстановление и продолжение совпали с baseline обоих движков. |
| D5a. Пустой слот | Раннер 1, отказ `menu:1`. Титул и состояние сюжета сохранились. | Раннер 1, свежего `load …/save9` нет, титул сохранился, процесс завершился с 0. |
| D5b. Повторная запись | Раннер 0, F9 → F5, сохранилась A. | Раннер 0, `load → save` для `save9`, сохранилась A. |
| D5c. Экран вариантов | Раннеры 0, экран остаётся открытым после подтверждения записи, возвращается после загрузки из B и после перезапуска. Оба выбора проверены отдельно первым сюжетным действием. | Раннеры 0, те же экран и порядок вариантов на всех контрольных точках. Оба выбора проверены отдельно после перезапуска. |
| D5d. Текст концовки | Раннер 0. Восстановлена `page` с `finished=true`. Оба дочитывания дали `screen=finished`. | Раннер 0. Восстановлена `page` с `end_screen=false`. Оба дочитывания дали `choices` с `end_screen=true`. |

### Больничная ветка и слоты

A — UUID `8c1fa8c6-8027-43c8-8d8b-0bf454d5e717`, `page`, `0/2`,
`more=true`, `wolfiness=0`, `hp=2`, фон 3.
B — UUID `d937c5c1-766c-4581-a03e-736560b0cc8f`, `page`, `0/4`,
`more=true`, `wolfiness=1`, `hp=3`, фон 4.
В обеих точках `barExit`, `forestExit`, `wolvesTalk` и `guardDone`
равны `false`. D2 повторно восстанавливает A и затем достигает B на том
же пути. В D4 последовательность после page4 `3/4` переходит за одно
действие на `c28ae684-785a-4442-8756-8f5a7e9fb0c1`, `0/6`.
[Контроль SDL](runs/baseline/nlbnavigator/state-log.jsonl) ·
[Контроль INSTEAD](runs/baseline/instead/instead-state.tsv) ·
[Циклы SDL](runs/cycles/nlbnavigator/state-log.jsonl) ·
[Циклы INSTEAD](runs/cycles/instead/instead-state.tsv).

Копии D3 сверены побайтово через размер и SHA-256.

| Слот | Байты | SHA-256 исходника и копии |
|---|---:|---|
| NLBNavigator `slot1.sav` | 13 941 | `1982d1032f1bf23e2f58bac490d9ed1774b6d470f44e41a12d8c93f4629da197` |
| INSTEAD `save9` | 62 384 | `8e04ada76f5d2f6c48dc0c7eaaca42ad662dbc5348ce238870398f83bed35477` |

[Сверка SDL](runs/a0-restart/nlbnavigator/slot-transfer.json) ·
[Сверка INSTEAD](runs/a0-restart/instead/slot-transfer.json) ·
[Порция B3 после перезапуска](comparisons/b3-restart/comparison-report.json).

### Issue #76 — видимый экран choices

Больничный `choices` — A, `1/2`, `more=false`, фон 3, `wolfiness=0`,
`hp=2`, остальные четыре переменные `false`. В порядке появления
«Съесть врача», затем «Съесть труп».

| Действие | Строка JSONL NLBNavigator, `index` | Запись TSV INSTEAD, `seq` | Фактический результат |
|---|---:|---:|---|
| Подтверждение записи из choices | 42 | 122 | `choices` остаётся открытым. |
| Первый выбор врача, переход в B | 45 | 124 | page4, `0/4`, `wolfiness=1`, `hp=3`. |
| Подтверждение загрузки из B | 49 | 131 | `choices` восстановлен вместе с обоими вариантами. |
| Повторная запись | 53 | 139 | `choices` остаётся открытым. |
| Новый процесс, вариант «Съесть врача» | 4 → 7 | 5 → 13 | От загрузки сразу к первому варианту, page4 `0/4`. |
| Другой новый процесс, вариант «Съесть труп» | 4 → 7 | 5 → 13 | От загрузки сразу ко второму варианту, `a2b6a777-a95c-4518-8623-ec797a483c46`, `0/2`, `wolfiness=0`, `hp=2`. |

В нативном слоте SDL есть `ui<TAB>vn.screen<TAB>choices` и
`ui<TAB>vn.portion<TAB>1`. Новые процессы прочли идентичные копии
своих нативных слотов. При записи INSTEAD пустой `rendered` допустим:
сперва подтверждается свежая команда точного слота и равенство полей
сцены, затем допускается текст последней видимой записи этой сцены.
Между F9 и выбором варианта сюжетных действий больше нет. Закрытие
choices через Back или щелчок мимо не используется в маршрутах.

[JSONL SDL](runs/choices-live/nlbnavigator/state-log.jsonl) ·
[TSV INSTEAD](runs/choices-live/instead/instead-state.tsv) ·
[Копия слота SDL](runs/choices-restart-corpse/nlbnavigator/slot-transfer.json) ·
[Копия слота INSTEAD](runs/choices-restart-corpse/instead/slot-transfer.json) ·
[Кадр choices после перезапуска SDL](runs/choices-restart-corpse/nlbnavigator/load-choices.png) ·
[Кадр choices после перезапуска INSTEAD](runs/choices-restart-corpse/instead/load-choices.png).

### Концовка

Оба движка восстанавливают UUID `9a78cd0b-cc2b-4c46-bf73-e807ed71189c`
на `0/3` с `more=true`, `wolfiness=1`, `hp=4`,
`barExit=true`, `forestExit=true`, `wolvesTalk=false`, `guardDone=false`.
После дочитывания оба дают отдельный конечный экран на `2/3` с
`more=false`. Отдельный финальный интерфейс сравнивается по странице,
порции, признаку конца, фону и переменным. Текст последней порции
сравнивается на экране чтения. [Отчёт SDL](runs/ending/nlbnavigator/route-report.json) ·
[Отчёт INSTEAD](runs/ending/instead/route-report.json).

## CTest и остальные проверки

- Сборка `nlb_sdl` и `nlb_save_portion_test` в новом каталоге с
  `-DNLB_BUILD_TESTS=ON`, код 0. [Команда](logs/build.command).
- Все 19 CTest, код 0. `choices_failed_pending` сохраняет `choices`
  до и после `update(0)`; `portion_failed_pending` сохраняет позицию
  `start 1/3` после некорректного слота; `failed_load` проверяет отказ
  после применения предыдущей успешной загрузки. Это прямые вызовы
  `Session::load()`. [Журнал CTest](logs/ctest.log) ·
  [Синтетические слоты](ctest-slots).
- Python unittest — 176 тестов, 18 Windows-only пропущены, код 0.
  `validate_catalog.py` — 22 зарегистрированных маршрута, код 0.
  `git diff --check` — 0. [Python](logs/unit.log) ·
  [Валидатор](logs/catalog.log).
- Первая генерация временного маршрута A1 остановилась со статической
  ошибкой `visual_change_from` при вставке шага сохранения. Маршрут
  перегенерирован в отдельном каталоге. Игровой процесс в первой попытке
  не запускался. [Первичная спецификация](specs-initial/a1-roundtrip.json) ·
  [Результат валидации](logs/prepare-initial.log).

Сверка сравнивает UUID, экран, `more`, порцию и число порций, фон,
текст, порядок и доступность вариантов и шесть переменных. Согласованные
правила — NFC, переводы строк, PNG/JPEG и терминальный интерфейс.
Пиксельный diff advisory. Положительное решение основано на кодах строгих
раннеров и отдельно проверенной семантике. [Семантический вердикт](logs/semantic-verdict.json).

## Полный каталог

Локально под Xvfb прошли 22/22 маршрутов, код 0. Маршрутов с повторным прогоном — 1. Для повтора после ошибки раннера успешный исходный прогон второго движка переиспользован при парном сравнении. Итоговое сравнение учитывает три фактических кода.

[Все попытки и коды выхода](logs/catalog-results.json) · [Журнал очередей](logs/catalog-local.log).

По исходным отчётам сверены 762 контрольных точки,
551 текстовая проверка и 53 сравнения
`advance_until`. Зафиксирован единственный повтор — `wolfman-forest-wolfiness-two-page18-bypass`.
В первой попытке INSTEAD на `zoo-escape-final-portion` показал порцию
9 вместо 10, строгий раннер дал 1 при штатном сравнении 0. Повтор
в новом Xvfb и новом профиле с теми же шагами вернул 0, а
`zoo-escape-final-portion` совпал с ожиданием.
[Первый отчёт INSTEAD](catalog-runs/wolfman-forest-wolfiness-two-page18-bypass/instead/route-report.json) ·
[Повтор INSTEAD](catalog-retries/wolfman-forest-wolfiness-two-page18-bypass/instead/route-report.json) ·
[Сверка количества точек и происхождения отчётов](logs/catalog-verified.json) ·
[Проверка закреплённых данных после каталога](logs/pins-after-catalog.txt).

Интеграционный CI на том же SHA — самостоятельная проверка, 28/28 в первой попытке. [CI №46204821011](https://github.com/Antokolos/NLBNavigator/actions/runs/46204821011).

| Маршрут | Первый SDL / INSTEAD / сравнение | Повтор SDL / INSTEAD / сравнение | Итог |
|---|---|---|---|
| `wolfman-opening` | 0/0/0 | — | прошёл |
| `wolfman-eat-robber` | 0/0/0 | — | прошёл |
| `wolfman-chase-robber` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-right` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-left` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-two-right` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-two-left` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-two-page18-bypass` | 0/1/0 | 0/0/0 | прошёл |
| `wolfman-forest-wolfiness-two-page24-bypass` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-page18-bypass` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-zero-page25-bypass` | 0/0/0 | — | прошёл |
| `wolfman-guard-high-wolves-talk` | 0/0/0 | — | прошёл |
| `wolfman-guard-high-wolves-attack` | 0/0/0 | — | прошёл |
| `wolfman-guard-low-wolfiness-escape` | 0/0/0 | — | прошёл |
| `wolfman-police-hospital-doctor` | 0/0/0 | — | прошёл |
| `wolfman-police-hospital-corpse` | 0/0/0 | — | прошёл |
| `wolfman-guard-high-wolves-talk-ending38` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-three-ending37` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-one-rowan-ending34` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-one-kalina-ending34` | 0/0/0 | — | прошёл |
| `wolfman-forest-wolfiness-one-hawthorn-ending39` | 0/0/0 | — | прошёл |
| `wolfman-police-hospital-corpse-ending41` | 0/0/0 | — | прошёл |

## Передача

Распакованные журналы, временные сценарии, необходимые кадры и слоты
опубликованы в отдельной evidence-ветке. Для разбитых файлов порядок
объединения задан в `PARTS.json`. [Контрольные суммы](SHA256SUMS.txt).

Handoff. Роль Тестировщика, PR #78, кандидат
`5bcaf50b81357adc3163beccb62944c3576f1b96`, база
`aa5f15e7517b38295879eeb473e3bf04df7d1230`. При ревью прочитай первичные
записи D5c и результаты трёх прямых CTest. Публикуй первичные доказательства
отдельной веткой по AGENTS.md с проверенными ссылками на SHA.
Решения о Ready, merge и закрытии issue принимает Владелец.
