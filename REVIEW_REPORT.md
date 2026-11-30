# Первая попытка D1–D5

Тестировщик по issue #28. Проверен `810ae8bb9a82c1fb75dd190b477e375efd5cf9d5` на базе
`b1bab21377b859609890181eb18446c6d6dfb363`. Первые результаты
публикуются до завершения диагностики и полной регрессии каталога.

Матрица вернула 1, завершено 26 запусков и 7 сравнений,
1226.036 с. В шести фазах INSTEAD ведущий процесс завершился
раньше одного из потомков. Тестовый наблюдатель зафиксировал PID,
завершил потомка и подтвердил очистку. Поскольку фаза отмечена отказом,
слоты из неё не переносятся. Сохранены коды, stdout/stderr, трассы и
process.json. Это отдельное наблюдение от ошибки `xwininfo` в
[post-merge CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46390326571).

| Фаза | Статус |
|---|---|
| baseline | passed |
| corpse-baseline | passed |
| ending | passed |
| cycles | passed |
| a0-write | failed |
| a1-roundtrip | passed |
| b2-roundtrip | passed |
| b3-roundtrip | passed |
| missing-slot | failed |
| choices-live | failed |
| a0-restart | blocked |
| resave | blocked |
| a1-restart | failed |
| b2-restart | failed |
| b3-restart | failed |
| choices-restart-doctor | blocked |
| choices-restart-corpse | blocked |

[Сводка первичной матрицы](acceptance/save-load-summary.json) ·
[Лог раннера a0-write](acceptance/phases/a0-write/logs/instead/stdout.log) ·
[Дерево процессов a0-write](acceptance/phases/a0-write/logs/instead/process.json) ·
[Unit-тесты](verification/unit.log) · [19 CTest](verification/ctest.log) ·
[Значения pinned refs](metadata.json) · [SHA256SUMS](SHA256SUMS.txt).

Следующий этап — определить оставшийся процесс и выполнить проверяемую
диагностику. Публикация исходной попытки сохраняет точный SHA и не заменяет
полную приёмку. Отдельные evidence-ветки хранятся по AGENTS.md.
