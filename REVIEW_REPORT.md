# Issue #80. Контрольные прогоны и измерения X11/INSTEAD

Разработчик. Проверенный `origin/main` — `0ebc446998d627cdfa2d9efa76f88393cd136f2f`. Полностью прочитаны AGENTS.md и CLAUDE.md на этом SHA. PR #79 с HEAD `72bfa94b8b89a551838ae418ae8531c0c3704afc` уже слит. Этап охватывает диагностику и план исправления. [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80) · [PR #79](https://github.com/Antokolos/NLBNavigator/pull/79).

## Штатный вердикт последовательной серии

Три полных маршрута INSTEAD запускались по одному в отдельных Xvfb 1920×1080×24 с `-noreset` и частной D-Bus-сессией из #79. Раннер и Lua-адаптер взяты с указанного main. Внешний модуль измерял команды, кадры и моменты чтения TSV. Параллельные тестовые генераторы нагрузки в этой серии отсутствовали. Действовали квота эквивалентная двум ядрам, MAGICK_THREAD_LIMIT=2, OMP_NUM_THREADS=1, LP_NUM_THREADS=1. Среда Codex Cloud Debian 13.7, INSTEAD 3.5.2, ImageMagick 7.1.1-43, Pillow 13.0.0.

| Маршрут | Шаги | Кадры | Код | Секунды | Максимум import |
|---|---:|---:|---:|---:|---:|
| wolfman-forest-wolfiness-zero-right | 34/34 | 34 | 0 | 174,458 | 2,087 с |
| wolfman-guard-low-wolfiness-escape | 46/46 | 46 | 0 | 238,145 | 2,184 с |
| wolfman-forest-wolfiness-two-page18-bypass | 30/30 | 30 | 0 | 151,073 | 2,004 с |

Были исполнены 110 захватов. `xwininfo` завершился за 2,29–4,34 мс после обнаружения кандидата. Во всех трёх случаях наблюдатель подтвердил выход своего дерева без оставшихся потомков. Профили и auth-файлы остаются в изолированных рабочих каталогах.
[Все метрики и фактические коды](statistics/runs.json) · [Журнал команд одного полного маршрута](runs/quiet/wolfman-forest-wolfiness-zero-right/observed.jsonl) · [Сырой TSV](runs/quiet/wolfman-forest-wolfiness-zero-right/result/instead-state.tsv) · [Версии](environment/versions.log).

## Проверка захвата и событий

На неподвижном root 1920×1080 использовали RGB реального кадра Wolfman из последовательной серии. Из пяти измерений медиана обычного import — 898,53 мс, PNG с compression-level=1 — 168,65 мс, PNG24 с уровнем 1 — 151,31 мс, raw RGB — 51,66 мс. Для Pillow, по 15 измерений, сохранение с уровнем 6 заняло 367,17 мс по медиане, с уровнем 1 — 103,57 мс. Все декодированные RGB совпали с исходным кадром по SHA256. Опыт проверяет стоимость пути захвата на одном кадре. Нагрузочный прогон полного каталога с новым кодированием потребуется в реализации.
[Тайминги](statistics/capture.json) · [Первичные команды и коды](runs/frame-probe-rgb/phases.jsonl) · [RGB-отпечаток](runs/frame-probe-rgb/launch/stdout.log).

В контрольном опыте с замером на границе SDL использована неизменная последовательность первых 13 шагов маршрута two-page18-bypass. На zoo-escape-final-portion было 10 успешных команд X11, 10 событий SDL MOUSEBUTTONDOWN и 10 сцен click в Lua, готовая порция 10 из 11, код 0. Дополнительное логирование включалось только в этот процесс INSTEAD и только в обоих вариантах данного опыта. [Доказательство получения SDL](runs/input-ingress/no-delay/result/session.log) · [Вердикт](runs/input-ingress/no-delay/result/route-report.json) · [Сверка событий](statistics/ingress.json).

Локальный каталог валиден, код 0, 22 маршрута. Python — 199 всего, 181 прошёл, 18 пропущены, код 0. `git diff --check` — 0. Функциональные прогоны этого этапа выполнялись в INSTEAD.
[Валидатор](logs/validate-catalog.log) · [Python](logs/python.log) · [Проверка SHA](environment/pins-status.log).

При наличии частей `.part-001`, `.part-002` объединять их побайтно в порядке номера. Handoff — issue #80, база `0ebc446998d627cdfa2d9efa76f88393cd136f2f`. Доказательства диагностических отказов хранятся в отдельной ветке `evidence/issue-80-x11-diagnostic-fail-0ebc446`. Согласование изменений раннера, таймаутов и CI требуется до реализации.
