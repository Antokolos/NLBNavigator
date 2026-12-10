# Issue #28 · P2-01 · положительный выбор кухни

**Вердикт — PASS локально.** Штатные SDL, INSTEAD и сравнение завершились с кодами `0/0/0`. Валидатор каталога принял 23 маршрута. Новый парный RU-маршрут содержит 26 шагов. Проверки выполнены на чистых профилях с новой сборкой SDL.

База `6320d47c3ba55ffb7250af7ae80efd2c15a99871`. Тестовый коммит `2155e97bff46943c4daf082894417619d48d90a0`. SHA-256 бинарника SDL `f5772e357fd4dc972e5d53847c1da0925122299d577d85c28c58f0950f73b434`. Рецепт, пины, SHA маршрута и конфигурация опубликованного Tester v2 приведены в метаданных. [Метаданные](metadata.json) · [Сборка](build-manifest.json) · [Принятый аудит](https://github.com/Antokolos/NLBNavigator/blob/c3c6fc9aa996971fc3c9713d79fec053d70ed977/REVIEW_REPORT.md)

## Четыре контрольные точки

| Точка | UUID | Экран | wolfiness / hp / barExit | SDL | INSTEAD |
| --- | --- | --- | --- | --- | --- |
| Положительная page13 | `0f773e1b-130f-465d-a8e5-3cabc8bfc1d1` | `choices` | `1 / 2 / false` | [index 108](parts/attempt-1/runtime/nlbnavigator/state-log.jsonl/part-003.txt#L12) | [seq 307](attempt-1/runtime/instead/instead-state.tsv#L308) |
| Page11 сразу после выбора | `338bd8d1-fc55-42c0-8e67-65f58628a5c0` | `page` | `1 / 2 / false` | [index 111](parts/attempt-1/runtime/nlbnavigator/state-log.jsonl/part-003.txt#L15) | [seq 315](attempt-1/runtime/instead/instead-state.tsv#L316) |
| Page10 | `e40f707a-3934-43b4-b302-9ea6b4461531` | `page` | `1 / 2 / true` | [index 119](parts/attempt-1/runtime/nlbnavigator/state-log.jsonl/part-003.txt#L23) | [seq 327](attempt-1/runtime/instead/instead-state.tsv#L328) |
| Первая лесная страница | `05837065-8160-469f-8b29-e07d87549656` | `page` | `1 / 2 / true` | [index 123](parts/attempt-1/runtime/nlbnavigator/state-log.jsonl/part-003.txt#L27) | [seq 335](attempt-1/runtime/instead/instead-state.tsv#L336) |

В каждой точке `forestExit=false`, `wolvesTalk=false`, `guardDone=false` в обеих трассах. На page13 из открытого экрана доступны «Съесть философа» и «Украсть еду с кухни».

## Атрибуция выполненной ссылки

Закреплённый раздел книги связывает исходную page13 с page11 ссылкой `fab7dbf7-e99d-44d0-80dc-a1ddc04088db` с полной подписью «Украсть еду с кухни». [Определение в книге](https://github.com/nlbproject/wolfman/tree/888b4b7a7a564693274f53341728ee9f3b4c2879/pages/34e50ebc-ea2b-4714-81a1-ae8fca22c399/module/pages/0f773e1b-130f-465d-a8e5-3cabc8bfc1d1/links/fab7dbf7-e99d-44d0-80dc-a1ddc04088db)

| Движок | До команды на page13 | Фактическая команда | Сразу после команды на page11 |
| --- | --- | --- | --- |
| SDL | [index 108](parts/attempt-1/runtime/nlbnavigator/state-log.jsonl/part-003.txt#L12) · «Украсть еду с кухни» · `1/2/false` | `clickchoice:text=Украсть еду с кухни` | [index 109](parts/attempt-1/runtime/nlbnavigator/state-log.jsonl/part-003.txt#L13) · `1/2/false` |
| INSTEAD | [seq 307](attempt-1/runtime/instead/instead-state.tsv#L308) · «Украсть еду с кухни» · `1/2/false` | `act 02` | [seq 315](attempt-1/runtime/instead/instead-state.tsv#L316) · `1/2/false` |

В таблице выбора порядок значений — `wolfiness/hp/barExit`. Полные UUID, значения шести переменных, пути первичных трасс и номера записей включены в машиночитаемое свидетельство. [Свидетельство выбора](choice-witness.json)

## Выполнение и проверка

Первые 22 шага повторяют путь `wolfman-eat-robber`; на последнем из них добавлены проверки состояния. Четыре следующих шага выполняют выбор, показывают последнюю порцию page11, достигают page10 и завершаются на первой лесной странице. Три `advance_until` имеют явные `expect_pages`. Сравнение проверило все три последовательности по UUID, экрану, порции, переменным и тексту. Отдельно проверена атрибуция команды по первичным журналам.

Сохранены сырые журналы, отчёты движков, сравнение, фактические команды и коды. Целые файлы выше лимита восстанавливаются по индексу частей. [Коды](exit-codes.tsv) · [Сравнение](attempt-1/runtime/comparison-report.json) · [Индекс частей](SPLIT_FILES.json) · [Манифест](SHA256SUMS.txt)

При первом добавлении файла сработало общее правило `.gitignore`. Черновой коммит содержал только запись каталога. После явного добавления файла выполнены проверка обоих путей, новая сборка и первая игровая пара на итоговом SHA. [Подготовка](preparation-note.txt)

Предлагаемая evidence-ветка `evidence/issue-28-positive-kitchen-exit-2155e97`. Публикация ждёт отдельного согласования Владельцем. [Handoff](HANDOFF.md)
