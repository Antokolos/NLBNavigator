# Wolfman D1–D5. Повторная приёмка замечаний Ревьюера

Проверенный HEAD `72bfa94b8b89a551838ae418ae8531c0c3704afc`. База `b1bab21377b859609890181eb18446c6d6dfb363`. Предыдущий кандидат
`87d05f4bfd48bb1262a353cea71f49b5dc13116a`. Оба регламента `AGENTS.md` и `CLAUDE.md` прочитаны и сверены
между исходной веткой и `main`. Роль — Тестировщик Codex Cloud, область
изменений — парные тесты и их документация. [Предыдущие доказательства](https://github.com/Antokolos/NLBNavigator/tree/e487d1b0907c4104a08c6f350df259eaa5140bc0).

Матрица под Xvfb завершилась с кодом **0** за **1139.433 с**.
В таблице указаны коды строгого раннера / Linux-наблюдателя.
[Команда](verification/acceptance-command.sh) ·
[Журнал и коды](verification/acceptance-exit-codes.tsv) ·
[Машиночитаемая сводка](acceptance/save-load-summary.json).

| Фаза | Вердикт | NLBNavigator | INSTEAD | Компаратор |
|---|---|---|---|---|
| baseline | passed | 0 / 0 | 0 / 0 | 0 |
| corpse-baseline | passed | 0 / 0 | 0 / 0 | 0 |
| ending | passed | 0 / 0 | 0 / 0 | 0 |
| cycles | passed | 0 / 0 | 0 / 0 | 0 |
| a0-write | passed | 0 / 0 | 0 / 0 | 0 |
| a1-roundtrip | passed | 0 / 0 | 0 / 0 | 0 |
| b2-roundtrip | passed | 0 / 0 | 0 / 0 | 0 |
| b3-roundtrip | passed | 0 / 0 | 0 / 0 | 0 |
| missing-slot | expected_rejection | 1 / 0 | 1 / 0 | — |
| choices-live | passed | 0 / 0 | 0 / 0 | 0 |
| a0-restart | passed | 0 / 0 | 0 / 0 | 0 |
| resave | passed | 0 / 0 | 0 / 0 | 0 |
| a1-restart | passed | 0 / 0 | 0 / 0 | 0 |
| b2-restart | passed | 0 / 0 | 0 / 0 | 0 |
| b3-restart | passed | 0 / 0 | 0 / 0 | 0 |
| choices-restart-doctor | passed | 0 / 0 | 0 / 0 | 0 |
| choices-restart-corpse | passed | 0 / 0 | 0 / 0 | 0 |

В baseline A0 имеет UUID `8c1fa8c6-8027-43c8-8d8b-0bf454d5e717`, экран `page`, порцию 0/2, фон `3`, `wolfiness=0`, `hp=2`. B0 имеет UUID `d937c5c1-766c-4581-a03e-736560b0cc8f`, экран `page`, порцию 0/4, фон `4`, `wolfiness=1`, `hp=3`. Остальные четыре флага равны false. [SDL JSONL](acceptance/phases/baseline/nlbnavigator/state-log.jsonl) · [INSTEAD TSV](acceptance/phases/baseline/instead/instead-state.tsv).

## Отсутствующий слот

Для SDL есть отказ `menu:1` в первичном журнале и отдельная проверка JSONL.
Строгий SDL-раннер завершился до записи `route-report.json` для этой фазы.
[Журнал SDL](acceptance/phases/missing-slot/nlbnavigator/runner.log) ·
[JSONL](acceptance/phases/missing-slot/nlbnavigator/state-log.jsonl) ·
[Валидация](acceptance/phases/missing-slot/logs/validate-missing-sdl/process.json).

У INSTEAD PID 5845. `xdotool` нашёл окно `4194310` на `:640`. Фокусировка, `keydown --delay 0 F9` и `keyup --delay 0 F9` вернули 0. В `stdout` есть начало и завершение `load-missing`. Отчёт, progress, SHA-256 спецификации и профиль совпали. Титул совпал, свежая команда `load` и слот отсутствуют. Получение и обработка F9 самой игрой недоступны наблюдению. [Отправка X11](acceptance/phases/missing-slot/logs/instead/x11-input.jsonl) · [stdout](acceptance/phases/missing-slot/logs/instead/stdout.log) · [Отчёт INSTEAD](acceptance/phases/missing-slot/instead/route-report.json) · [TSV](acceptance/phases/missing-slot/instead/instead-state.tsv).

Диагностический прогон D5a перед коммитом сохранён отдельно.
[Первичный результат](probe-D5a/probe-result.json).

## Отмена и исключение

- `SIGINT` завершил координатор с кодом 130 через 1.217 с при пределе 8 с. Оба наблюдателя получили этот же сигнал, после их завершения `waitpid` у координатора вернул `ECHILD`. Оба отсоединённых потомка завершились с −9. Соседний процесс оставался жив, следующая фаза не запускалась. [Сводка](unit-artifacts/sigint-3b16hje8/summary.json) · [Проверка waitpid](unit-artifacts/sigint-3b16hje8/coordinator-reap.json) · [Время и PID](unit-artifacts/sigint-3b16hje8/assertions.json).
- `SIGTERM` завершил координатор с кодом 143 через 1.124 с при пределе 8 с. Оба наблюдателя получили этот же сигнал, после их завершения `waitpid` у координатора вернул `ECHILD`. Оба отсоединённых потомка завершились с −9. Соседний процесс оставался жив, следующая фаза не запускалась. [Сводка](unit-artifacts/sigterm-w8tyocqi/summary.json) · [Проверка waitpid](unit-artifacts/sigterm-w8tyocqi/coordinator-reap.json) · [Время и PID](unit-artifacts/sigterm-w8tyocqi/assertions.json).
- Исключение после настоящего `Popen` оставило `supervisor_error` и `clean: true`.
  Ведущий процесс и отсоединённый потомок собраны с кодами −15 и −9.
  Строгая проверка отвергла такой результат. [Первичный отчёт](unit-artifacts/wait-exception-ne0xzw_p/process.json).

В обеих отменах сохранены частичные SDL JSONL и INSTEAD TSV, журналы
наблюдателей и фактическая причина. Регрессионные фикстуры отвергают
`choices → page` сразу после записи, восстановление A1 как A0, старую
сцену при свежей записи load, неполный TSV и нарушение `seq`.
Строгость структуры TSV ограничена новым overlay.

## Остальные проверки

- unit-тесты · 0, 199 обнаружено, 181 выполнено, 18 пропущено на Linux. [Журнал](verification/unit.log).
- `--check` · 0, 17 валидных фаз. [Журнал](verification/check.log).
- `validate_catalog.py` · 0, 22 зарегистрированных маршрута. [Журнал](verification/validate.log).
- `git diff --check` · 0. [Команда](verification/diff-check.command.sh).
- CTest · 0, 19/19 прошло. [Журнал](verification/ctest.log).
- CMake configure и сборка `nlb_sdl` · 0 и 0. [Команды и коды](verification/build-exit-codes.tsv).

Отдельные 22 сюжетных маршрута на этом HEAD не повторялись.
Проверенная ранее регрессия и диагностический повтор остаются в предыдущих
доказательствах. Набор D1–D5 запускается отдельно от штатного CI. Post-merge
CI 46390326571 завершился с 26/28, со сбоем INSTEAD на
`wolfman-forest-wolfiness-zero-right` и отказом Differential gate.
Локальный сбой X11 на `wolfman-guard-low-wolfiness-escape` зафиксирован в
предыдущих доказательствах и прошёл при диагностическом повторе.
[CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46390326571).

Опубликованы исходные отчёты, журналы, нативные синтетические слоты и
выбранные кадры. Если файл разделён, порядок побайтового объединения задан
в `PARTS.json`. [Метаданные](metadata.json) · [SHA-256](SHA256SUMS.txt).

## Передача Draft PR

Рабочая ветка `test/wolfman-paired-save-load` опубликована на проверенном HEAD.
`gh pr create --draft` завершился с кодом 1, облачная политика вернула
`Forbidden` для `api.github.com/graphql`.
[Текст Draft PR](DRAFT_PR.md) · [Журнал GitHub CLI](verification/draft-pr.log) ·
[Сравнение с main](https://github.com/Antokolos/NLBNavigator/compare/main...test/wolfman-paired-save-load?expand=1).
