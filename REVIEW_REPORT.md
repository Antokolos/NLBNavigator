# Issue #80. Полный парный каталог Wolfman

Физические прогоны выполнены на HEAD `9128ff704d1d03d51a951fd0b599d76f75004053`. База
`0ebc446998d627cdfa2d9efa76f88393cd136f2f`. Роль Разработчик.
AGENTS.md и CLAUDE.md прочитаны полностью.

22/22 пары, все коды 0/0/0. Контрольных точек 762,
текстовых сравнений 551, сверок advance_until 53.
Оба раннера проверены до запуска компаратора. Пары выполнялись на
отдельных Xvfb и D-Bus, с закреплёнными данными и уникальными профилями.

После этой ревизии изменились только проверка устаревшего EWMH-свойства
и её unit-тест. Файл fresh-display-equivalence.json воспроизводит
по 52 первичным журналам неизменность команд и вердиктов старта на свежем
дисплее, включая все 22 прогона INSTEAD из каталога. Физические результаты
в этой ветке остаются привязаны к исходному HEAD, а не к более позднему SHA.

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

Файлы с суффиксами .part-001 и далее объединяются побайтно по номеру.
Handoff. Issue #80, финальный HEAD `a6128e52a4007340db7a436b0c31fc5e9de2a49e`. Доказательства
сохраняются по AGENTS.md. [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80)
