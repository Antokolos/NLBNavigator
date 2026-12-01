# Отчёт о локальной приёмке issue #80

Проверенный HEAD `a6128e52a4007340db7a436b0c31fc5e9de2a49e`, база `0ebc446998d627cdfa2d9efa76f88393cd136f2f`.
Физические нагрузочные и последовательные прогоны и каталог 22/22
выполнены на предке `9128ff704d1d03d51a951fd0b599d76f75004053`. Финальный diff после них ограничен
обнаружением устаревшего EWMH-свойства и его unit-тестом.
По 52 исходным журналам воспроизведены те же команды и вердикты
обнаружения Openbox на свежих дисплеях. [Сверка](extra/fresh-display-equivalence.json).
На финальном HEAD выполнены матрица D1–D5, повтор #69, CTest, Python,
Lua, отдельные контроли и проверка достижений.
Роль Разработчик. AGENTS.md и CLAUDE.md прочитаны полностью. Код плееров,
штатный CI, маршруты, каталог, закреплённые данные и Differential gate
сохранены. [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80).

Изменения затрагивают Linux/X11-раннер и Lua-адаптер, общую изоляцию через
наблюдатель #79, проверки D1/D5a, тесты и документацию. Клиентское окно
1920×1080+0+0 сохраняет исходное разрешение. PNG даёт те же декодированные
RGB на трёх сценах. Лимиты import 5/7 с сохранены. При обычном advance
каждый щелчок подтверждается свежей сценой. Отдельная отметка готовности
отрисовки не меняет семантический TSV. Проверка F9 без слота сохраняет
`game_delivery: unobserved`.

## Контроль и измерения

- 15/15 последовательных маршрутов и 15/15 в пяти нагрузочных тройках,
  каждый INSTEAD с кодом 0. Пять троек с двумя дополнительными
  генераторами CPU-нагрузки на двух ядрах. Последовательная серия
  выполнялась в одном потоке запуска, независимые регрессии и парный
  каталог делили ту же cgroup.
- Опыт после паузы INSTEAD на 262.580 мс
  дал десять отправок, десять нажатий SDL, десять подтверждённых сцен
  Lua и индекс 10 из 11. Все команды X11, проверка RGB и изолированный
  контрольный маршрут дали код 0. Управляемые xwininfo и import дали
  1/1, соответствующие Тайм-аут и код 124 записаны.
- Историческая причина тайм-аута xwininfo в CI 46390326571 остаётся
  неизвестной. В этих успешных сериях отсутствие естественного
  тайм-аута не заменяет диагностику исторического случая.

| Серия | Кадры | import p50/p95/max, с | Полный захват p50/p95/max, с | Размер PNG min/медиана/max, байт |
|---|---:|---|---|---|
| Последовательная | 550 | 0.408 / 0.786 / 1.071 | 0.874 / 1.614 / 2.278 | 1570204 / 2831018 / 3648920 |
| Нагрузочные тройки | 550 | 0.818 / 1.316 / 2.174 | 1.781 / 2.500 / 3.725 | 1570204 / 2831018 / 3648920 |

[Нагрузочные журналы](https://github.com/Antokolos/NLBNavigator/blob/90801916038ba7b4a99166818751ce0d481f0855/REVIEW_REPORT.md) ·
[Успешные контроли](https://github.com/Antokolos/NLBNavigator/blob/faea3edec08875889efa86302d99dc419a194080/REVIEW_REPORT.md) ·
[Управляемые отказы](https://github.com/Antokolos/NLBNavigator/blob/5d7a9cb201959031df8ad1f3ea337b33e2623ee4/REVIEW_REPORT.md) ·
[Сводные данные](extra/accepted-results.json).

## Регрессия

Сборка nlb_main, nlb_sdl и тестов свежая, входы Source и CMake идентичны
проверенной ревизии. [Проверка входов и SHA](extra/accepted-build-inputs.txt).
CTest 19/19. Python 194 исполнено успешно, 18 Windows пропущено, всего
212. Lua lifecycle 11/11. Validate_catalog, D1–D5 --check и diff --check
дали 0. Проверки #68, #69 и достижений прошли. Первый набор VN-порций
остановил внешний наблюдатель через 400,480 с, код −15, десять сценариев
успешны. Полный повтор с лимитом 900 с на весь набор дал 0 через
458.440 с. Первый набор достижений остановлен внешним
наблюдателем на reaward через 900,236 с, код −15. Полный повтор четырёх
сценариев в менее нагруженной очереди дал 0 через 699.948 с.
[Остановка проверки порций](https://github.com/Antokolos/NLBNavigator/blob/09127dbef12c84fafadd2029428119870b6d1a7d/REVIEW_REPORT.md) ·
[Остановка проверки достижений](https://github.com/Antokolos/NLBNavigator/blob/24027cbf65b322b5136e7189d1bdd96ec9dc6a5f/REVIEW_REPORT.md) ·
[Тайм-аут award под нагрузкой](https://github.com/Antokolos/NLBNavigator/blob/d2a8b786aa12eea12dba582649ab18f4aaa7fd47/REVIEW_REPORT.md).

На финальном HEAD #69 подтвердил три цикла и перенос одного save9.
Отдельный D5a и missing-slot отработали с ожидаемым отказом. Отрицательный
контроль старого PNG на финальном HEAD вернул 124 под общей нагрузкой
до снимка новым путём. RGB и три характерных кадра ранее сверены на
предке при той же реализации захвата.
[Исходный отказ #69](https://github.com/Antokolos/NLBNavigator/blob/8d6ff787004379642dd5fdc788706d3dc7c8c734/REVIEW_REPORT.md) ·
[Успешный повтор #69](https://github.com/Antokolos/NLBNavigator/blob/c4c1b495d5da3432625647890d04fa6bdb426e94/REVIEW_REPORT.md) ·
[Тайм-аут контрольного PNG](https://github.com/Antokolos/NLBNavigator/blob/ff95782b55f3327c80192c119a1ee8369df7dd18/REVIEW_REPORT.md).

D1–D5 — 17/17 фаз, 16 сравнений, код 0. В D5a ожидаемый отказ подтверждён
строгой проверкой слота, событий X11 и прогресса, получение игровым
кодом остаётся `unobserved`. [Доказательства D1–D5](https://github.com/Antokolos/NLBNavigator/blob/321db08e9ddd0aeb3c8dc5596157bf40cae09c9d/REVIEW_REPORT.md).

[Исходные пары каталога](https://github.com/Antokolos/NLBNavigator/blob/c00b9b1565edb30c9ea78c2d15c723e8f589537d/REVIEW_REPORT.md).
Каталог Wolfman — 22/22 пары, 762 контрольных точек,
551 сравнений текста, 53 сравнений
advance_until. Компаратор запускался после двух успешных раннеров.

| Маршрут | Контрольные точки | Коды INSTEAD / SDL / сравнение |
|---|---:|---|
| wolfman-opening | 7 | 0/0/0 |
| wolfman-eat-robber | 26 | 0/0/0 |
| wolfman-chase-robber | 27 | 0/0/0 |
| wolfman-forest-wolfiness-zero-right | 34 | 0/0/0 |
| wolfman-forest-wolfiness-zero-left | 33 | 0/0/0 |
| wolfman-forest-wolfiness-two-right | 34 | 0/0/0 |
| wolfman-forest-wolfiness-two-left | 32 | 0/0/0 |
| wolfman-forest-wolfiness-two-page18-bypass | 30 | 0/0/0 |
| wolfman-forest-wolfiness-two-page24-bypass | 32 | 0/0/0 |
| wolfman-forest-wolfiness-zero-page18-bypass | 31 | 0/0/0 |
| wolfman-forest-wolfiness-zero-page25-bypass | 32 | 0/0/0 |
| wolfman-guard-high-wolves-talk | 35 | 0/0/0 |
| wolfman-guard-high-wolves-attack | 33 | 0/0/0 |
| wolfman-guard-low-wolfiness-escape | 46 | 0/0/0 |
| wolfman-police-hospital-doctor | 40 | 0/0/0 |
| wolfman-police-hospital-corpse | 30 | 0/0/0 |
| wolfman-guard-high-wolves-talk-ending38 | 39 | 0/0/0 |
| wolfman-forest-wolfiness-three-ending37 | 40 | 0/0/0 |
| wolfman-forest-wolfiness-one-rowan-ending34 | 42 | 0/0/0 |
| wolfman-forest-wolfiness-one-kalina-ending34 | 42 | 0/0/0 |
| wolfman-forest-wolfiness-one-hawthorn-ending39 | 44 | 0/0/0 |
| wolfman-police-hospital-corpse-ending41 | 53 | 0/0/0 |

[Ранний кандидат, кадр до завершения отрисовки](https://github.com/Antokolos/NLBNavigator/blob/1902b06439e054fd4ffa512af124cffb09609fa3/REVIEW_REPORT.md) ·
[Ранний кандидат, стартовая клавиша](https://github.com/Antokolos/NLBNavigator/blob/608b7d45cf0ba9d6cdddf8d6ab8cc74fc013010e/REVIEW_REPORT.md) ·
[Контроль перед отделением готовности отрисовки](https://github.com/Antokolos/NLBNavigator/blob/f5b3e20f09afeebf003ee7303f0270e4e83b3cc1/REVIEW_REPORT.md).

Файлы .part-001 и далее объединяются побайтно по номеру. Первичные журналы
и контрольные суммы опубликованы отдельно согласно AGENTS.md. Полные
профили и лишние игровые ресурсы исключены. Windows GUI, UE и Godot вне
профиля этой приёмки.

Handoff. Issue #80. Рассматривать точный HEAD `a6128e52a4007340db7a436b0c31fc5e9de2a49e` поверх указанного
main, сверить штатный CI на этом SHA. Владелец определяет Ready, merge и
закрытие issue. [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80).
