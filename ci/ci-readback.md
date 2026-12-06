# Сверка первого CI по GitHub API

Head PR `06eb0f51d735decebc2c5efb1ddfa35ed75ad283`, merge SHA `4900b0b5f3a7533a6f32d793b427da1fe8f10cf8`, попытка 1.
[CI №287](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274).

Заданий 29, артефактов 26.
Все ожидаемые 22 маршрута, достижения, D1–D5, report и Differential gate имеют success.
Обязательные шаги обоих валидаторов и публикации артефактов подтверждены.
[wolfman-save-load-results](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/artifacts/15960382877) — 80154398 байт.
[achievement-results](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/artifacts/15961105689) — 14744919 байт.
[nlb-sdl-test-logs](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/artifacts/15961170237) — 257437578 байт.


## Сверка журналов GitHub Actions

- Журналы матрицы и Report независимо подтверждают D1–D5: 17 фаз, 16 passed, 1 expected_rejection, 34 прогона, 16 сравнений.
  Координатор завершился за 914,769 с. [D1–D5](save-load-job.log) · [Report](report-job.log)
- Четыре проверки достижений завершились с exit 0 — `award`, `readback`, `clean` и `reaward`.
  [Достижения](achievement-job.log)
- Differential gate получил `SAVE_LOAD_VERIFIED: true`. [Differential gate](gate-job.log)
- Дерево Git checkout CI и дерево HEAD PR совпали, SHA дерева
  `046e1e770217e98691998ca342a718d16ce931b8`. [Refs](refs-final.tsv)

GitHub сообщает SHA-256 матричного ZIP
`ecbc55c4796fb50d368a4f141c85b5ab0b4e6575a0707934b531d09f2860d395`. Исходный ZIP доступен по ссылке
GitHub Actions. Оба штатных валидатора приняли пакет. Побайтная сверка ZIP
из текущей Cloud-сессии осталась недоступна из-за HTTP 403 при переходе
к хранилищу артефактов. Код и итоги проверены через GitHub API, оригинальные
текстовые журналы четырёх заданий получены через GitHub-коннектор.
[Первичный ZIP](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/artifacts/15960382877)
· [Состояние загрузки](archive-readback.log)
