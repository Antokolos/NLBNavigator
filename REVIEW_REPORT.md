# Issue #28 · исправление метрик P2

**Обе метрики исправлены и проверены локально.** Общий вывод P2 остаётся **PARTIAL** из-за 69 рёбер без однозначной атрибуции. Исправленный пакет ожидает независимого ревью. Роль — Тестировщик NLBNavigator. Прочитаны `AGENTS.md`, `CLAUDE.md` и предыдущий Handoff. Проверен `main` `6320d47c3ba55ffb7250af7ae80efd2c15a99871`, дерево `44d24df0c2540c1bf69de041def9685b10673a08`. Три исходных пина и опубликованный профиль Tester v2 сверены. Исходный evidence повторно проверен по сырым Git-объектам: 150 записей манифеста и 6 составных файлов совпали. Новых сюжетных запусков не было. [Исходный пакет](https://github.com/Antokolos/NLBNavigator/tree/9897355482e213f797e72bc54ea469f91e5fa15b) · [Пины](logs/pins.tsv) · [Проверка исходных байтов](logs/source-raw.stdout)

## Было, стало и первичное свидетельство

| Метрика | Было | Стало | Источник |
| --- | ---: | ---: | --- |
| Заявленные пары UUID | 99 | **70** | Развёрнутые шаги и группы `expect_pages` в `route-checkpoints.json` |
| Наблюдаемые пары UUID | 99 | **70** | `page-pairs.json`, поля `observed` и номера первичных строк |
| Пары с совпадающим состоянием в обоих движках | 70 | **70** | `page-pairs.json`, поле `paired` |
| Разность множеств заявленных и наблюдаемых пар | Не проверялась | **∅ в обе стороны** | [Машинная сводка](summary.json) |
| Пары без прямого структурного ребра | 8 | **8** | `page-pairs.json`, пустой `structural_candidate_edges` |
| Пары без обеих разновидностей свидетельств | 29 | **0** | [Перечень исключённых пар](metric-reconciliation.json) |
| Записи gap со статусом наблюдаемой проекции при нуле наблюдений | 29 | **0** | [Сверка gap](metric-reconciliation.json) |
| Доступность в модели SDL | Смешано в 30 | **30** | `available_choice_sdl_model` в матрице |
| Показ на открытом SDL `choices` | Отдельно не считался | **26** | `displayed_choice` с `engine=sdl` |
| Показ на открытом INSTEAD `choices` | Отдельно не считался | **26** | `displayed_choice` с `engine=instead` |
| Пересечение множеств рёбер на открытом экране | Отдельно не считалось | **26** | [Множества рёбер](choice-coverage.json) |

Заявленные пары берутся из непустых свидетельств развёрнутых маршрутов, наблюдаемые — из соседних снимков с разными UUID. Структурный обход использует чтение без вставки ключей. Независимая сверка подтвердила побайтовую неизменность исходных определений шагов и равенство всех 70 записей старого и нового реестров после исключения 29 пустых. `paired` требует один архивный случай и совпадение всех шести известных переменных до и после в SDL и INSTEAD. В gaps пометка наблюдаемой проекции теперь возникает только при непустом списке сырых ссылок. Первое наблюдение включено в `first_projection_witness`.

Доступность варианта и его показ получают собственные первые свидетельства для каждого состояния в архивном случае. Для показа требуется `screen=choices`. Свидетельство содержит движок, `index` SDL или `seq` INSTEAD, UUID, экран, подпись и ID ребра. [Первичные архивы](sources.json) · [Составные результаты](SPLIT_FILES.json)

### Четыре обычных возврата «Далее» с доступностью в модели SDL

| ID ребра | Первое свидетельство в SDL, экран `page` |
| --- | --- |
| `return:6e8c1c0f-abd8-4e5c-83a5-7e3e003c7f46` | `wolfman-guard-low-wolfiness-escape`, index 166 [журнал](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/catalog-runtime/wolfman-guard-low-wolfiness-escape/nlbnavigator/state-log.jsonl/part-003.txt#L47) |
| `return:86893ac1-6506-4fdd-bbfc-8008d6ad6b31` | `wolfman-forest-wolfiness-two-page18-bypass`, index 130 [журнал](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/catalog-runtime/wolfman-forest-wolfiness-two-page18-bypass/nlbnavigator/state-log.jsonl/part-003.txt#L34) |
| `return:d6b53c8e-e4ae-492c-8489-89a67cf8d41e` | `wolfman-guard-high-wolves-talk-ending38`, index 169 [журнал](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/catalog-runtime/wolfman-guard-high-wolves-talk-ending38/nlbnavigator/state-log.jsonl/part-003.txt#L73) |
| `return:e40f707a-3934-43b4-b302-9ea6b4461531` | `wolfman-eat-robber`, index 112 [журнал](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/catalog-runtime/wolfman-eat-robber/nlbnavigator/state-log.jsonl/part-003.txt#L16) |

### Контрольный пример кухни

В `wolfman-eat-robber` ребро `fab7dbf7-e99d-44d0-80dc-a1ddc04088db` при положительной волчности доступно в SDL на index 103 (`page`) и показано на index 106–108 (`choices`). В INSTEAD показ зафиксирован на seq 307. Затем SDL index 109 и INSTEAD seq 315 фиксируют ветку философа, с точной атрибуцией в INSTEAD. Исполнение положительной кухонной ссылки остаётся без свидетельства. Отдельная ссылка при нулевой волчности `cb8d4efa-0386-4ceb-8e54-9b551048d9af` исполнена в `wolfman-chase-robber`, SDL index 102→103 и INSTEAD seq 283→291. [SDL index 103–109](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/catalog-runtime/wolfman-eat-robber/nlbnavigator/state-log.jsonl/part-003.txt#L7-L13) · [INSTEAD seq 307–315](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/catalog-runtime/wolfman-eat-robber/instead/instead-state.tsv#L308-L316) · [Нулевая ветка в INSTEAD](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/catalog-runtime/wolfman-chase-robber/instead/instead-state.tsv#L284-L292) · [Извлечённые записи](metric-reconciliation.json)

## Контрольные числа и команды

Подтверждены **24 архивные пары**, **5 641 строка**, **91 структурное ребро**. Точное исполнение атрибутировано у 21 ребра в SDL, 22 в INSTEAD, 21 парно, 22 в объединении. У 69 рёбер атрибуция остаётся неизвестной. Скалярная модель содержит 322 узла и 82 ребра-кандидата, доказанно недостижимых рёбер 0. `sources.json`, `route-checkpoints.json`, `transitions.json` и `bounded-search.json` побайтово совпали с прежним пакетом. 

| Проверка | Фактический код |
| --- | ---: |
| Строгая сверка исходного пакета | 0 |
| 11 тестов анализатора, включая два регрессионных | 0 |
| Две генерации анализатора и два построения gaps | 0, 0, 0, 0 |
| Побайтовое сравнение 16 результатов | 0 |
| Изолированный отрицательный контроль с удалённым `target` | 1, ожидаемо |
| Проверка причины отказа `Native link ID/path drift` | 0 |
| Независимая сверка метрик и кухонной трассы | 0 |

Первая версия самостоятельной проверки требовала, чтобы координатный щелчок по философу в SDL давал точную атрибуцию, и завершилась с кодом 1. В итоговой проверке этот щелчок подтверждает пару UUID, а точное событие выбора берётся из `act 01` INSTEAD. Код анализатора и численные результаты между этими проверками не менялись. [Фактические коды](exit-codes.tsv) · [Команды и журналы](logs/) · [Тесты](logs/tests.stderr)

`SHA256SUMS.txt` покрывает все файлы корня и части. `SPLIT_FILES.json` содержит порядок частей, размеры и SHA-256 восстановленных файлов. `reproducibility.outputs.sha256` относится к несегментированным результатам. [Манифест](SHA256SUMS.txt) · [Индекс частей](SPLIT_FILES.json) · [Хеши воспроизведения](reproducibility.outputs.sha256)

Новая evidence-ветка ожидает отдельного согласования. Следующая контрольная точка — независимая приёмка исправлений. P2-01 выносится на отдельное согласование после неё. [Handoff](HANDOFF.md)
