# NLBNavigator

NLBNavigator is a reader/player for NLB books (VN and STANDARD layouts). The repository also contains a differential test suite for comparing the NLBNavigator runtime with the INSTEAD reference implementation.

## Differential testing

Распределение ролей и ответственности участников приведено в [таблице ролей](tests/differential/TESTING_PROGRESS.md#участники-и-роли).


- [Test suite overview and execution instructions](tests/differential/README.md)
- [Persistent testing progress and CI handoff](tests/differential/TESTING_PROGRESS.md)
- [Wolfman branch and ending map](tests/differential/WOLFMAN_BRANCH_MAP.md)

Каталог маршрутов — [`tests/differential/catalog.json`](tests/differential/catalog.json): на
24.11.2026 в нём 7 книг, 22 маршрута и 5 общих фрагментов (16 маршрутов основных ветвей и 6
концовочных, добавлены 22.11.2026). Маршрут добавляется записью в каталог — workflow править не
нужно; какие маршруты запускать, решает `Select routes` (изменённые, а при правках плеера,
раннера или каталога — все).

Текущие результаты полного прогона и CI хранятся в
[TESTING_PROGRESS.md](tests/differential/TESTING_PROGRESS.md). Для Codex Cloud
см. [Linux-профиль среды](docs/cloud/CODEX_ENVIRONMENT.md).
