# PR №82 — контролируемая серия SDL A/B в Tester

## Результат

A1 и B1 прошли строгий SDL-этап `wolfman-opening`. Исходный тайм-аут из парной приёмки в этой серии не воспроизвёлся. Эффект барьера на непостоянный отказ остаётся неустановленным. Обратная пара предусмотрена при разных исходах, поэтому серия завершена после двух попыток. [Предыдущая приёмка](https://github.com/Antokolos/NLBNavigator/blob/ed5dfa56eec9903d00437821593ff6debbf438c1/REVIEW_REPORT.md) · [Протокол Разработчика](https://github.com/Antokolos/NLBNavigator/blob/cb199d73f3fb86b1132bb8e30524db02d5222470/TESTER_PROTOCOL.md)

В роли Тестировщика полностью прочитал `AGENTS.md` и `CLAUDE.md` на HEAD `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b` и побайтно сверил с `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. `UE` подтвердился на `67f7de82bf8007c680908d98d0c8033517a52cde`. PR открыт в Draft. CI №283 завершился с первой попытки, 28/28. [Refs](logs/refs-before.tsv) · [PR и CI через API](logs/github-before.json) · [CI №283](https://github.com/Antokolos/NLBNavigator/actions/runs/47305856936)

## Проверенные входы

- Тот же ранее отказавший контейнер, исходный префикс Tester и прежняя сборка. SHA-256 `nlb_sdl` — `069d23eaea2b69c13fb5861f859bd3ba482187e4aecc34892d1c0481251e5e19`. Ключ среды — `90b19b4ed67563608c4e9c62eaa1ce63600c3076f08c7e8143fbb4cf0474b24a`. Инвентаризация префикса побайтно совпала с обеими инвентаризациями предыдущей приёмки, код сверки `0`. [Сборка](references/build-manifest.json) · [Инвентарь](logs/prefix-verification.log)
- Фильтр исходного манифеста выбрал ровно пять диагностических файлов. `sha256sum -c` подтвердил все пять файлов и отдельно `TESTER_PROTOCOL.md`. [Список пяти файлов](logs/diagnostic.sha256) · [Сверка файлов](logs/diagnostic-check.log) · [Сверка протокола](logs/protocol-check.log)
- Оба запуска прошли штатный guard и сверку pins. Совпали HEAD, ключ, `protected_before`, pins, SHA маршрута, SHA копии `run_route.py` и аргументы при нормализации уникального каталога. `protected_before` и `provenance-after.json` совпали для каждой попытки. В A копия `check-x11.py` побайтно совпадает с HEAD. В B она содержит согласованный барьер готовности. [A1 trial](runs/task.fJniv2yl/trial.json) · [B1 trial](runs/task.6saE0rvD/trial.json) · [A1 после](runs/task.fJniv2yl/provenance-after.json) · [B1 после](runs/task.6saE0rvD/provenance-after.json) · [Сверка](logs/series-verification.log)

## Первичные результаты

| Попытка | Exit SDL | Отчёт | Очистка | Время наблюдателя |
| --- | ---: | --- | --- | ---: |
| A1, штатный запуск по EWMH | `0` | 7 шагов, `ok=true`, `errors=[]` | `clean=true`, `leftover=false` | 24,494 с |
| B1, EWMH и startup-маркер | `0` | 7 шагов, `ok=true`, `errors=[]` | `clean=true`, `leftover=false` | 24,910 с |

В каждом отчёте сверены семь точных ID от `title` до `robbery-choices`. В B1 подтверждение готовности Openbox записано через 401,691 мс после старта оконного менеджера, за 105,131 мс до отметки запуска плеера. Оба запуска использовали отдельные профили, частные D-Bus/Xvfb и штатные тайм-ауты 180/195 с. [B1 Openbox](runs/task.6saE0rvD/openbox-startup.json) · [B1 X11-сессия](runs/task.6saE0rvD/nlbnavigator/x11-session.json)

- A1. [Команда](runs/A1.command) · [Exit](runs/A1.exit) · [Отчёт](runs/task.fJniv2yl/nlbnavigator/route-report.json) · [State JSONL](runs/task.fJniv2yl/nlbnavigator/state-log.jsonl) · [Runner log](runs/task.fJniv2yl/nlbnavigator/runner.log) · [Процессы](runs/task.fJniv2yl/logs/nlbnavigator/process.json)
- B1. [Команда](runs/B1.command) · [Exit](runs/B1.exit) · [Отчёт](runs/task.6saE0rvD/nlbnavigator/route-report.json) · [State JSONL](runs/task.6saE0rvD/nlbnavigator/state-log.jsonl) · [Runner log](runs/task.6saE0rvD/nlbnavigator/runner.log) · [Процессы](runs/task.6saE0rvD/logs/nlbnavigator/process.json)

Обе попытки естественно завершились раньше 60-й секунды. Условия для снимка наблюдателя не возникло. Каждый `runner.log` сохранён побайтно, содержит 1777 байт и декодируется как UTF-8. Частичных логов от тайм-аута здесь нет. Этот результат относится только к диагностическому SDL-этапу. [Метаданные и хеши](metadata.json) · [Контрольные суммы](SHA256SUMS.txt) · [Handoff](HANDOFF.md)
