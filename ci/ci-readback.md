# Сверка первого CI по GitHub API

Head PR `7c67fc5cd3c2befbbde1be1018539bd39bed5849`, merge SHA `7ad57ecd499f26f34e1c13f994fdf58aa9c56d15`, попытка 1.
[CI №288](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957).

Заданий 29, артефактов 26.
Все ожидаемые 22 маршрута, достижения, D1–D5, report и Differential gate имеют success.
Обязательные шаги обоих валидаторов и публикации артефактов подтверждены.
[wolfman-save-load-results](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/artifacts/16007405592) — 80155517 байт.
[achievement-results](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/artifacts/16006343620) — 14744902 байт.
[nlb-sdl-test-logs](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/artifacts/16006333974) — 257439341 байт.

Для каждого из 22 маршрутов сверены статусы INSTEAD, SDL, компаратора, выгрузки и финального вердикта. [Вердикты маршрутов](route-verdicts.tsv)

Журнал gate подтверждает `COUNT=22`, `ACHIEVEMENTS=true`, `BUILD_PLANNED=true` и `SAVE_LOAD_PLANNED=true`.

## Первичные доказательства

Журналы матрицы и Report подтверждают 17 фаз, 16 passed, один expected_rejection, 34 исхода движков и 16 сравнений. [Матрица](save-load-job.log) · [Report](report-job.log)

Differential gate получил `SAVE_LOAD_VERIFIED: true`. [Журнал](gate-job.log)

Достижения `award`, `readback`, `clean` и `reaward` вернули exit 0. [Журнал](achievement-job.log)

Дерево Git checkout CI сверено с деревом HEAD PR. [Деревья](tree-readback.txt)

[Сверка исходного ZIP GitHub Actions](archive-readback.log)

GitHub сообщает digest `sha256:34fba8b6d1edd1922667bdfa1e237e2cc47091f9a84176818be98e8cfc6a9c8c`. [Исходный пакет матрицы](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/artifacts/16007405592)
