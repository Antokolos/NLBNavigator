# Первичный журнал статического задания GitHub Actions

[CI 46732469762, попытка 1](https://github.com/Antokolos/NLBNavigator/actions/runs/46732469762)
проверял HEAD `a6128e52a4007340db7a436b0c31fc5e9de2a49e`.
Независимый запрос через коннектор GitHub после завершения прогона вернул
полный журнал задания `Validate route definitions`. Восемь тестов
закончились сообщением `ModuleNotFoundError: No module named 'PIL'` в
общем `CaptureTests.setUp()`. Код задания 1.

- [Первичный журнал GitHub Actions](runs/stdout.log).
- [ID задания и код завершения](runs/process.json).
- [Локальное воспроизведение на том же HEAD](https://github.com/Antokolos/NLBNavigator/blob/77eb083551f5359dadfbd2079fabf78473cfe6bb/runs/stderr.log).
- [Локальный результат после исправления тестов](https://github.com/Antokolos/NLBNavigator/blob/76a10ba8df26001fabbd531b117e9b803f50e6b7/REVIEW_REPORT.md).
