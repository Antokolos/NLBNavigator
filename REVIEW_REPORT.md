# Повтор полной матрицы D1–D5 Draft PR #81

Проверенный HEAD `1159bade80646125925e2239c3715ecf87a4b0e5`, база `0ebc446998d627cdfa2d9efa76f88393cd136f2f`.
Роль Разработчик. AGENTS.md и CLAUDE.md прочитаны полностью.
17/17 фаз, 16 парных сравнений, код запуска 0.
В D5a закреплённый пустой слот подтверждён до открытия,
получение F9 игровой логикой имеет статус `game_delivery: unobserved`.
Наблюдатель подтвердил завершение процессов, потомков не осталось.
Время 916.871 с.

| Фаза | Статус | NLBNavigator | INSTEAD | Компаратор |
| --- | --- | ---: | ---: | ---: |
| baseline | успешно | 0 | 0 | 0 |
| corpse-baseline | успешно | 0 | 0 | 0 |
| ending | успешно | 0 | 0 | 0 |
| cycles | успешно | 0 | 0 | 0 |
| a0-write | успешно | 0 | 0 | 0 |
| a1-roundtrip | успешно | 0 | 0 | 0 |
| b2-roundtrip | успешно | 0 | 0 | 0 |
| b3-roundtrip | успешно | 0 | 0 | 0 |
| missing-slot | ожидаемый отказ | 1 | 1 | — |
| choices-live | успешно | 0 | 0 | 0 |
| a0-restart | успешно | 0 | 0 | 0 |
| resave | успешно | 0 | 0 | 0 |
| a1-restart | успешно | 0 | 0 | 0 |
| b2-restart | успешно | 0 | 0 | 0 |
| b3-restart | успешно | 0 | 0 | 0 |
| choices-restart-doctor | успешно | 0 | 0 | 0 |
| choices-restart-corpse | успешно | 0 | 0 | 0 |

- [Первичная итоговая матрица](runs/result/save-load-summary.json).
- [Код процесса и контроль потомков](runs/outcome.json).
- [Команда запуска](runs/launch/command.json).
- [Первичный журнал](runs/launch/stdout.log).
- [Фазы и исходные TSV/JSONL](runs/result/phases/).
- [Diff после предыдущей полной локальной приёмки](extra/ci81-static-fix.patch).
- [Ранний прерванный прогон](https://github.com/Antokolos/NLBNavigator/tree/evidence/pr-81-x11-matrix-cancelled-9128ff7).
- [Полный каталог и передача результатов ранних проверок](https://github.com/Antokolos/NLBNavigator/blob/d2ff5aac1432866d76664ad193bdd73d56f2526d/REVIEW_REPORT.md).

Файлы .part-001 и далее объединяются побайтно в порядке номера.
Handoff. Ревьюировать указанный SHA Draft PR #81 и точный штатный CI,
исходные evidence-ветки сохранять по AGENTS.md.
