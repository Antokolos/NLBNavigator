# Дифференциальное тестирование NLBNavigator ↔ INSTEAD — текущая контрольная точка

## Контрольная точка 2026-12-09 — концовка page42

Диагностическая пара в опубликованном Tester v2 на базе
`8986e01ac9791854fe1093d2dd6527400178897a` подтвердила восемь порций page42
(`c81126f6-4646-42b3-af03-aae3d6a9a0c2`) и один щелчок от последней порции
к отдельному экрану конца. После штатной типографической нормализации
текст обеих трасс совпал с текстом закреплённой книги.
[Первичная диагностика](https://github.com/Antokolos/NLBNavigator/blob/fe44c8bcd93fa3ca7a4205fb50e2a171090e16df/REVIEW_REPORT.md)

Маршрут `wolfman-guard-low-wolfiness-escape` сохраняет исходные 46 шагов
и добавляет восемь проверок порций и отдельный терминальный шаг. В обеих
реализациях проверяются текст, индекс и число порций, UUID, фон и шесть
игровых переменных. До последнего щелчка SDL показывает `screen=page`
при `finished=true`. После щелчка SDL показывает `screen=finished`, а
INSTEAD — `choices` с предложением попробовать ещё раз.

`award` и `reaward` сохраняют прежние 46 шагов до выдачи
`VILLAIN_PUNISHED`. Закреплённый файл префикса позволяет штатному
`report` сверять SHA-256 маршрута. Тест достижений проверяет точное
совпадение префикса с началом сюжетного маршрута. `readback` и
`clean` завершаются на прежнем 42-м шаге у page35b.

Каталог сохраняет 22 RU-маршрута. Заявленное покрытие — 54/54 UUID,
отдельные терминальные шаги заданы для шести уникальных концовок.
Переходы и состояния вне этих маршрутов, EN, паритет достижений и
другие книги остаются открытыми в [issue #28](https://github.com/Antokolos/NLBNavigator/issues/28).


## Участники и роли

| Роль | Зона ответственности |
|---|---|
| Разработчик | Ведущий специалист по всему коду NLBNavigator (`main` и `UE`): движок, раннер, CI и исправления дефектов; решения о поведении плеера |
| Тестировщик (Codex Cloud) | В рамках issue #28: тестовые сценарии, маршруты, тестовые скрипты, воспроизведение дефектов, отчёты и Draft PR только с тестовыми изменениями; проблемы в коде или раннере оформляет как issue для Разработчика |
| Ревьюер (ChatGPT) | Независимая проверка тестов, PR, CI, методики и доказательств; постановка уточняющих заданий Тестировщику; не подменяет недоступные проверки предположениями |
| Владелец | Приоритеты, разрешение расширения области изменений, Ready for review и merge |


Обновлено: 2026-11-24 (Asia/Omsk). Исторические записи ниже сохраняют результаты на дату события.

- Репозиторий: https://github.com/Antokolos/NLBNavigator
- Общая issue: https://github.com/Antokolos/NLBNavigator/issues/28
- Текущий `main`: `bb12c3dc6e01f2d5f4d54e2764a1137feb9862f6`. PR #65 добавил тест сохранения достижений, PR #66 включил его в Differential gate.
- [CI #234](https://github.com/Antokolos/NLBNavigator/actions/runs/45404482450) на этом `main` — SUCCESS, 28/28 заданий. Прошли 110 unit-тестов, 22 маршрута и четыре сценария сохранения достижений.
- [Draft PR #67](https://github.com/Antokolos/NLBNavigator/pull/67) добавляет ручной тест save/load. [CI #232](https://github.com/Antokolos/NLBNavigator/actions/runs/45398008465) прошёл на предыдущем HEAD `f22285b`. Запуск save/load выполняется отдельно под Xvfb в Codex Cloud.
- Issue #26 закрыта как completed после подтверждения same-session input и dissolve fix в PR #34.
- Каталог (`catalog.json`) содержит 7 книг, 22 маршрута и 5 общих фрагментов: 16 маршрутов основных ветвей и 6 концовочных (ending34 ×2, ending37, ending38, ending39, ending41 — добавлены 22.11.2026, commit `8f4be7f`). Полный набор из 22 прошёл в CI #214; до этого 16 маршрутов проходили в CI #176 и #181.
- `tools/nlb_pages.py` в `main` рекурсивно инвентаризирует страницы и модули Wolfman.

## Правила

- Не менять Source/** в рамках differential testing.
- Не редактировать исходные репозитории книг/INSTEAD; использовать pinned SHA и временный overlay.
- Runtime discrepancy оформлять отдельной issue с минимальным воспроизведением, обоими логами/traces и кадрами. Сначала исключить ошибку ввода, тайминг и неверное ожидание.
- Pixel diff между рендерерами advisory, не pixel-perfect gate.
- Каждый изменённый маршрут проверять парно в обоих движках до завершения этапа; допустим локальный Xvfb или GitHub Actions runtime. Для CI использовать route matrix и сохранять общий артефакт.
- Пагинация — часть функционального differential testing: сравнивать portion index/count, порядок и переходы, не маскировать расхождения лишними кликами.
- После каждого этапа обновлять issue #28: что сделано, ссылка на зелёный CI, покрытие и найденные issues.

## Pinned inputs

- NLB wolfman: 888b4b7a7a564693274f53341728ee9f3b4c2879
- INSTEAD export: 0db8d2c611faa596987baaf041763ef6c9282484
- INSTEAD base theme: 1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e
- wolfman и instead-am_i_a_monster_vn — две упаковки одной истории, подтверждено владельцем.

## Сохранение `VILLAIN_PUNISHED` — PR #65 и CI

**Codex Cloud.** Четыре сценария выполнены последовательно под одним Xvfb
с готовым `nlb_sdl`. Каждый процесс получил отдельный HOME/XDG. Для
`readback` и `reaward` в новый профиль перенесены только две строки
`VILLAIN_PUNISHED` из `award`. Во всех четырёх отчётах `ok=true`,
`errors=[]`, код завершения сценария — 0.

| Сценарий | Шагов | Итоговая контрольная точка | Строки `id` и `granted` для `VILLAIN_PUNISHED` | Вызовы площадки `VILLAIN_PUNISHED` |
|---|---:|---|---|---:|
| `award` | 46 | `page40-to-page42-villain-punished` | Обе строки записаны при выдаче | 1 |
| `readback` | 42 | `page33-to-page35b` | Обе строки сохранены при записи `RIGHT_CHOICE` до страницы 42 | 0 |
| `clean` | 42 | `page33-to-page35b` | Строк нет после записи `RIGHT_CHOICE` | 0 |
| `reaward` | 46 | `page40-to-page42-villain-punished` | Обе строки сохранены после повторного посещения страницы 42 | 0 |

`RIGHT_CHOICE` зарегистрировано площадкой ровно один раз в каждом прогоне.
На странице 42 подтверждены `wolfiness=0`, `hp=2` и `finished=true`.
Проверка относится к локальному хранилищу SDL-плеера. Команда для повторения
приведена в [README](README.md#сохранение-достижения-wolfman-между-запусками-sdl).

**GitHub Actions до интеграции.** [CI #223](https://github.com/Antokolos/NLBNavigator/actions/runs/45271135826)
(`f98a23bd`) и [CI #224](https://github.com/Antokolos/NLBNavigator/actions/runs/45342406329)
(`81b2b5fa`, последний HEAD PR #65) прошли только статическую проверку и unit-тесты: `COUNT 0`,
`Build nlb_sdl` пропущен, графические сценарии не запускались. [CI #225](https://github.com/Antokolos/NLBNavigator/actions/runs/45376482120)
(`main` после merge, `7ef55e23`) — то же.

**Интеграция в CI после слияния PR #66.** Проверка — job `achievement`; условия запуска и артефакты — в
[README](README.md#в-ci). Полные прогоны PR #66: [CI #226](https://github.com/Antokolos/NLBNavigator/actions/runs/45381541754)
(`45381541754`) выполнил все jobs, включая `achievement`, но gate упал из-за отсутствия checkout в
самом gate job — исправлено; [CI #227](https://github.com/Antokolos/NLBNavigator/actions/runs/45385073173)
(`45385073173`, `65a64df`) — 28 jobs SUCCESS; [CI #228](https://github.com/Antokolos/NLBNavigator/actions/runs/45388344550)
(`45388344550`, `8a10994`) — 28 jobs SUCCESS, артефакты `achievement-results` (`14919166160`) и
`nlb-sdl-test-logs` (`14918234195`). В `achievement/<сценарий>/` — `achievements.tsv` (копия
`wolfman.achievements`), `platform.log`, `state-log.jsonl`, `route-report.json`, кадры; в
`achievement-summary.json` — четыре сценария `ok`.

**COUNT=0 и проверка достижений.** `plan` ставит `achievements=true`, даже когда маршрутов нет: это
проверено unit-тестами `test_select_routes`/`test_gate` и локальным прогоном `select_routes` на
diff PR #65 (только тест: `count=0, achievements=true, build=true`). Внутри PR #66 живой прогон
такого вида невозможен: суммарный diff PR включает `ci/`, а он выбирает все маршруты; после merge
изменение одного теста достижений даст именно job `achievement` без маршрутов.

UUID модификации `ec437b19-13ab-4f4a-b851-185849a51249` в ожидаемых строках взят из книги на
pinned-коммите `888b4b7a7a564693274f53341728ee9f3b4c2879`: при смене `GAME_REF` его нужно
сверить и обновить вместе с пином.

## Закрыт обход Differential gate через docs-only (PR #66)

`select_routes.py --docs-only-since` давал `COUNT 0` и `achievements=false`, если последний push
в PR менял только `.md`. В PR с функциональными изменениями это позволяло «прикрыть» упавший или
несостоявшийся runtime документационным коммитом и получить зелёный Differential gate. Проверено
на diff PR #66: с флагом — 0 маршрутов, без флага — 22 маршрута и проверка достижений.

Флаг и ветка удалены: выбор для pull request — всегда по суммарному diff `base..head`. Полностью
документационный PR по-прежнему не запускает ничего (безопасная оптимизация), а документационный
коммит в функциональном PR проверки не отменяет — runtime выполняется заново. Регрессия закреплена
в `test_select_routes` (docs-only PR; функциональный PR + docs-коммит; предыдущий CI success,
failure, cancelled, missing; achievement-тест при `COUNT=0`; повторное включение флага в workflow
запрещено тестом) и в `test_gate` (пропуск route при выбранных маршрутах — провал).

В CI после исправления: CI #231 (`0db11d2`) — полный набор из 22 маршрутов и `achievement`;
следующий документационный коммит в этом же PR снова запускает полный набор, а не `COUNT=0`, —
именно это и было целью исправления.

## Сохранение и загрузка состояния Wolfman

Первая проверка в Codex Cloud выполнена от `7ef55e23c8cd282872580a757537712b9fed928b`
(merge PR #65). После синхронизации Draft PR #67 с `bb12c3d` полный тест SDL
повторён под Xvfb с кодом 0: baseline, roundtrip, save-only и restart прошли,
неудачная попытка загрузки из пустого слота подтвердила отрицательный контроль.
Локально также прошли 110 unit-тестов и валидация каталога из 22 маршрутов.
Этот save/load-тест пока запускается вручную. Workflow проверяет сохранение
достижений отдельным заданием `achievement`.

Использован префикс `wolfman-police-hospital-doctor`. Обе контрольные точки
находятся в корневой книге.

| Точка | UUID страницы | Порция (индекс / число) | Wolfiness / HP | Фон SDL / INSTEAD |
|---|---|---|---|---|
| A, страница 3 | `8c1fa8c6-8027-43c8-8d8b-0bf454d5e717` | `0/2` | `0/2` | `3.png` / `images/3.jpg` |
| B, страница 4 | `d937c5c1-766c-4581-a03e-736560b0cc8f` | `0/4` | `1/3` | `4.png` / `images/4.jpg` |

- SDL: baseline, запись A и загрузка из B в том же процессе, отдельная
  запись A с завершением процесса и запуск с копией только `slot1.sav`
  прошли. В обоих вариантах загрузки совпали состояние A и дальнейшие
  контрольные точки до B, включая текст, обе hospital choices и полную
  `ScreenModel`. В пустом профиле остался титул с `hp=0`; `menu:1`
  отклонена (плеер 2, раннер 1, общий тест с ожидаемым отказом 0).
- INSTEAD (первый этап проверки): baseline, загрузка быстрого слота 9 с нового процесса и пустой
  профиль прошли с кодом 0. В пробе внутри одного процесса `F8` сохранила A,
  `F9` восстановила A из B, после чего переход до B повторился.
  Семантическая сверка контрольных точек A, B и продолжения прошла.
  Штатный раннер этой пробы вернул 1 на `save-a`: команда `save` дала
  запись `scene` с пустым `rendered` при неизменных UUID, порции и
  переменных. Обработка таких записей и проверка свежей сцены после `load`
  описаны в [issue #69](https://github.com/Antokolos/NLBNavigator/issues/69).
- Отдельная проверка сохранения на второй порции страницы 3 выявила
  расхождение. INSTEAD восстановил `1/2` (код 0). SDL восстановил ту же
  страницу и переменные, но показал `0/2` (код проверки 1). Проверка
  остановилась на кадре сразу после загрузки. Восстановление позиции внутри
  страницы отслеживается в [issue #68](https://github.com/Antokolos/NLBNavigator/issues/68).

### #69: trace INSTEAD при сохранении и загрузке

До исправления: `save` (F8) даёт запись `scene` с пустым `rendered` при неизменных странице,
порции и переменных; загрузка (F9) перезапускает `main.lua`, и адаптер открывал трассу заново —
`seq` начинался с 1, прежние записи терялись, раннер не мог отличить старое состояние от нового.

Исправление: обе обёртки `instead_trace.lua` используют общее состояние и закрывают файл
после каждой записи. Стенд воспроизводит дублирование seq при замене только `iface.cmd` и
потерю диагностики при замене только `iface.fmt`. После исправления он проверяет также
повторную установку, составные хуки, смену сцены, продолжение старого TSV и новый файл.
Раннер сверяет подтверждение команды и свежую сцену, отслеживая префикс при каждом опросе.
Функциональная проверка переносит между процессами только `save9`.


### #68: позиция VN-порции в сохранении

Проверено на `562d69d` (probe-ветка `probe/issue-68-69`): сохранение на `1/2` страницы 3 и
загрузка после ухода на страницу 4 дают `0/2`; загрузка с титула нового процесса — тоже `0/2`.
В том же процессе без смены страницы порция оставалась `1/2` — дефект проявляется при
пересоздании страницы, потому что индекс порции не входил в файл сохранения.

Исправление: состояние экрана пишется в файл сохранения записями `ui` (`vn.portion`) —
`PlayerEngine::UiState`, `Session::ViewState`; `GameScreen` публикует порцию в `update()`, а после
`load()`/`tryAgain()` применяет восстановленную порцию уже после `pull()` (который сбрасывает её
на 0 при смене страницы) и ограничивает числом порций. Старые сохранения без `ui` открываются с
первой порции. Регрессия — `check_wolfman_save_portion.py` (первая, вторая, промежуточная и
последняя порции, перезапуск процесса, продолжение, старое сохранение).

Команда основного регрессионного теста для SDL приведена в
[README](README.md#сохранение-и-загрузка-в-больничной-ветке-wolfman).

### Парный набор D1–D5 после PR #78

На принятом HEAD PR #78 независимая приёмка подтвердила восстановление
текста, текущей порции, видимых вариантов и концовки в обоих движках.
315 семантических проверок сохранены в отдельном реестре из 17 пар фаз.
Быстрые слоты переносятся только между собственными процессами движка.
Отказ пустого слота учитывается отдельно от успешных парных сравнений.

Локальный Linux-набор и инструкция запуска описаны в
[README](README.md#постоянный-парный-набор-wolfman-d1d5). Интеграция в
Differential gate согласуется отдельно. Результат независимой приёмки и
первичные журналы закреплены на
[66c53be](https://github.com/Antokolos/NLBNavigator/tree/66c53be3a60571fc5068c0c7f230a8b95ee4dd0f).

## Шаг 1 — статическая route validation завершён

Добавлен validator, используемый как из run_route.py, так и из validate_catalog.py. Он проверяет:

- непустой список шагов и уникальные непустые step ID;
- visual_change_from ссылается только на непосредственно предыдущий шаг;
- select_choice следует за checkpoint экрана choices с текстами вариантов обоих движков;
- portion_index — неотрицательное целое число и строго возрастает;
- portion_count остаётся стабильным в пределах посещения страницы и index не выходит за его пределы;
- состояние пагинатора сбрасывается на checkpoint без portion_index и при смене page UUID;
- некорректные JSON-типы не обходят проверку.

Локальная проверка в WSL2:
- 12/12 unit tests прошли, включая отрицательный тест на старой police route без opening-choices;
- все 15 зарегистрированных маршрутов прошли run_route.py --check;
- validate_catalog.py подтвердил 7 книг, 6 парных INSTEAD exports, 1 unpaired book и 15 routes;
- git diff --check прошёл; Source/** не изменялся.

В CI #144 validate_catalog.py также применил семантический validator ко всем 15 маршрутам. Отдельный unittest suite в этом workflow пока не запускается.

## CI #144 — SUCCESS (исторический прогон)

https://github.com/Antokolos/NLBNavigator/actions/runs/42496423107

- Run 144, HEAD c8640c6e0ce34054efad0a0491488d3331ecbe70, push в ci/nlb-sdl-wolfman-state-trace.
- Все 53 рабочих шага завершились SUCCESS: сборка nlb_sdl, smoke test, подготовка pinned inputs, каталог/маршруты, runtime и comparisons, проверка INSTEAD export и загрузка артефакта.
- Артефакт nlb-sdl-test-logs: ID 13626431678, 81,618,544 bytes.
- Артефакт проверен: 26 runtime route reports (13 сценариев × 2 движка) и 13 comparison reports; везде ok=true, errors=[].
- В runtime CI исполнены opening, police, восемь forest/bypass и три guard routes. Два robber route JSON зарегистрированы и статически валидированы, но в run #144 отдельно не запускались.
- Catalog validator: 7 books, 6 paired INSTEAD exports, 1 unpaired book, 15 routes.
- Police route по-прежнему заканчивается на page2 UUID b12a01be-cd61-4dba-b427-1ce3afc06fc6; hospital page3 и выбор врача/трупа ещё не покрыты.
- Междвижковые screenshot metrics остаются advisory.

## Пагинация страницы 8 и issue #37

PR #43 перегенерировал эталонный INSTEAD export текущим NLB exporter; pinned export обновлён на 0db8d2c611faa596987baaf041763ef6c9282484. Это устранило старое расхождение 15/17, возникшее из-за устаревшего reference export.

CI #144 подтвердил на странице 8 (UUID b2f0838e-3068-4850-ad2f-4944075de38b):
- INSTEAD: portion_count=17, индексы 0–16;
- NLBNavigator: portion.count=17, индексы 0–16.
Результат повторяется на нескольких forest/guard маршрутах. Дополнительные клики не добавлялись для маскировки расхождения. Issue #37 закрыта после проверки артефакта CI #144.

## Покрытие и оставшиеся задачи

Покрыто runtime-маршрутами: opening; forest/bypass и guard ветви wolfiness 0/2; low-wolfiness путь до page42; police entry до page2.

PR #54 расширяет два независимых clean-state hospital routes после page5 до следующего экрана вариантов:
- police → page3 → «Съесть врача» → page4 → page5;
- police → page3 → «Съесть труп» → page14 → page5.
Для обоих сохранены checkpoints каждой порции и финальный choices screen. Расширение после page5 локально подтверждено Ревьюером и CI #188.

Остаётся:
- low-HP page41; 6 концовок и 10 возвратов из модулей (классификация по [tools/nlb_pages.py](../../tools/nlb_pages.py));
- инвентаризация и проверка сохранения остальных достижений, а также сравнение сохранённого состояния с INSTEAD;
- английский язык;
- save/load;
- автоматический coverage report по страницам и terminal endings;
- локальные WSL2 прогоны hospital routes;
- остальные парные книги.

## Заявленное покрытие Wolfman (pinned commit)

Отчёт построен по `expect.page_id` зарегистрированных маршрутов; это **заявленное покрытие**, не подтверждение runtime-посещения. Источник инвентаризации — [`tools/nlb_pages.py`](../../tools/nlb_pages.py). Книга: commit `888b4b7a7a564693274f53341728ee9f3b4c2879`; всего 61 запись, из них 7 контейнеров `module` исключены из знаменателя. Знаменатель — 54 страницы: `page` 36/38, `return` 8/10, `ending` 1/6; `ending?` — 0 страниц для Wolfman. Вне книги route `page_id` не обнаружены.

Это покрытие **декларативное**: оно считает страницы, до которых доходят зарегистрированные маршруты по `expect.page_id`, и не доказывает, что покрыты все ветви, состояния и концовки. Runtime-подтверждение есть только у фактически прогнанных маршрутов (CI и локальные прогоны); для остальных это план, а не проверенный результат.

Непокрытые страницы (9):

| Вид | Страница | UUID | Модуль |
|---|---|---|---|
| page | 31 — Вы взяли рябину | `b8eecad7-8e40-4397-87de-e794189f7bf5` | `b45ff8f3` — у дома злодея |
| page | 32 — Вы взяли калину | `7e4ded08-354b-4c76-b876-2e8ac335fdad` | `b45ff8f3` — у дома злодея |
| return | 29 | `e307ea1f-9d44-45f0-aa58-15607482293b` | `b45ff8f3 → 0848f12f` |
| return | 35a | `d6b53c8e-e4ae-492c-8489-89a67cf8d41e` | `b45ff8f3` — у дома злодея |
| ending | 34 — Драка, конец | `9a78cd0b-cc2b-4c46-bf73-e807ed71189c` | `b45ff8f3` — у дома злодея |
| ending | 37 | `61f37b28-518b-4025-8913-5c278ba14bdb` | `d5044b52` — финал |
| ending | 38 | `c195f996-3411-4120-a03d-1cbc25d871c7` | `d5044b52` — финал |
| ending | 39 | `8a8ee4b3-7744-4fe5-a3e0-6a5a5eb91f82` | `d5044b52` — финал |
| ending | 41 | `eaa4f345-6237-416d-9764-f6f503028864` | `d5044b52` — финал |

Ревьюер проверил `coverage_report.py` на локальной книге с pinned commit: 10 тестов скрипта и все 31 тест `tests/differential` прошли; `validate_catalog` завершился с кодом 0, `git diff --check` чист. Контрольные числа совпали; ошибок неизвестных `page_id` нет.

[CI #193](https://github.com/Antokolos/NLBNavigator/actions/runs/43758189771), HEAD `dd4fe0b35d98e5f5bc3f3e88a72ba69aa4b0ffcc` — SUCCESS. Лог `Select routes`: `изменённые маршруты: нет (0)`, поскольку PR меняет только coverage script, unit tests и документацию; runtime-маршруты не запускались. `Validate route definitions` и `Differential gate` прошли; сборка, matrix и report jobs пропущены.

## Очередность

1. [x] Статическая route validation, отрицательные unit tests и проверка зарегистрированных route definitions.
2. [x] Интеграция базового differential suite — PR #32 merged.
3. [x] Ускорение CI и изоляция тестовых окружений — PR #46 и #50; матрица маршрутов, общий build artifact и кэш зависимостей. PR #52 сделал `Differential gate` обязательной проверкой. После PR #66 задания выбираются по суммарному diff PR.
4. [x] **Продолжение hospital после page5 — PR #54 (Draft).** Временные probe-маршруты и постоянные маршруты готовы. Ревьюер локально выполнил парные прогоны обоих постоянных маршрутов в INSTEAD и NLBNavigator, затем сравнения. CI #188 на HEAD `dadfdb027d9aeb1ace7059d75c539c1921c149fa` завершился SUCCESS: doctor — 40 шагов, 35 текстовых проверок на движок; corpse — 30 шагов, 25 текстовых проверок на движок. Все шесть CI-отчётов `ok=true`, `errors=[]`; page UUID, экран, порции, переменные и финальные choices совпали. Финальные варианты «Съесть философа» / «Украсть еду с кухни» не выбирались. CI #188 по diff-based selection запускал только эти два изменённых маршрута; остальные 14 не запускались.
5. [ ] **Устойчивые runner actions — Разработчик.** Проверить/добавить `advance_until` для choices и last_portion, выбор `select_choice` по тексту, согласованность trace/state-log и миграцию маршрутов. Изменения `run_route.py` и runner-инфраструктуры не входят в зону Тестировщика; недостающие возможности оформить отдельной issue для Разработчика. Существующий сбор trace/state-log уже работает — требуется проверить именно синхронизацию и полноту семантики.
6. [x] **Coverage script — Тестировщик, PR #57.** Реализован `tests/differential/coverage_report.py` и 10 unit-тестов; локальная проверка Ревьюером на pinned Wolfman подтвердила 36/38 page, 8/10 return, 1/6 ending, 0 ending? и отсутствие неизвестных `page_id`. CI #193 на HEAD `dd4fe0b35d98e5f5bc3f3e88a72ba69aa4b0ffcc` — SUCCESS; `Validate route definitions` прошёл, `Differential gate` SUCCESS (`COUNT 0`).
7. [ ] **Завершить Wolfman — Тестировщик, с участием Разработчика при необходимости:** спланировать маршруты по девяти непокрытым страницам в модулях `b45ff8f3` (у дома злодея) и `d5044b52` (финал), начиная от ближайшего существующего `wolfman-guard-*`. Экраны «Съесть философа» / «Украсть еду с кухни» уже покрыты; продолжать hospital ради них не требуется. Условия `wolfiness`/`hp` и выборы сверить с `WOLFMAN_BRANCH_MAP.md` и книгой; количество порций на новых участках определить пробным маршрутом через Ревьюера. Затем проверить EN, save/load через действие `menu` и persisted achievements/read-back/parity.
8. [ ] **Остальные книги — Тестировщик:** цели по `docs/differential-testing-plan.md` §4.5; каждая книга отдельным PR.

## WSL2

- Ubuntu 24.04.5, user nlbdev, repo ~/work/NLBNavigator.
- nlb_sdl built; vcpkg ~/work/vcpkg.
- test-data — локальные pinned checkouts; не добавлять в Git.
- local git identity: Anton P. Kolosov <antokolos@gmail.com>.


## Интеграция с актуальным main — историческая заметка до merge PR #32

- Актуальный `main`: `620f2ee9ec98c08ecc8a240c47f5e079b071d3aa`.
- После CI #147 в `main` появились ещё два коммита: `deecac53888fb424a34b4b29deff407e4d026175` (platform hooks и изменения Unreal source) и `620f2ee9ec98c08ecc8a240c47f5e079b071d3aa` (документация закрытой платформенной части).
- Рабочая ветка интегрирована с этим актуальным `main` merge-коммитом; изменения PR сохранены, а изменения main в `Source/**`, `.gitignore` и `docs/consoles.md` включены в итоговое дерево.
- Изменения PR ограничены 35 файлами; `Source/**` в PR diff отсутствует. Изменения Source из main являются общей базовой историей.
- CI #147 успешен на предыдущем интеграционном HEAD, но не проверяет два более поздних коммита main. Требуется CI #148 на новом merge HEAD; до его успеха PR не переводить в Ready.

## CI #145 — SUCCESS на прежнем HEAD

[CI #145](https://github.com/Antokolos/NLBNavigator/actions/runs/42520125450)

- HEAD `29d3d9cbde282699d796e9184b2405eece8d1a95`; все 53 шага завершились SUCCESS.
- Сборка `nlb_sdl`, smoke-test, статическая проверка 15 маршрутов, runtime-прогоны INSTEAD/NLBNavigator, comparisons и проверка reference export завершились успешно.
- 13 сценариев выполнены в обоих движках; 13 comparisons успешны. Два robber routes остаются только статически проверенными.
- Артефакт `nlb-sdl-test-logs`: [ID 13635088105](https://github.com/Antokolos/NLBNavigator/actions/runs/42520125450/artifacts/13635088105), 81,618,567 bytes.
- Этот прогон предшествует интеграции актуального main; он не заменяет обязательный CI на merge-коммите.



## CI #148 — SUCCESS после merge PR #32

[CI #148](https://github.com/Antokolos/NLBNavigator/actions/runs/42669487250), HEAD `56d6ecabbaaa791c2e254fba747682f5b9cf6ab0`: все 53 шага успешны. 26 runtime reports (13 сценариев × 2 движка), 13 comparisons, 592 text checks, 768 checkpoint/state records; все отчёты `ok=true`, `errors=[]`. Этот прогон не включал новые hospital routes.


---

## Актуализация состояния на 2026-11-11 (после PR #46)

Этот раздел — актуальная контрольная точка; записи CI #144–#148 ниже сохранены как исторический журнал.

### Репозиторий и PR

- PR #32 **merged**; дальнейшее развитие differential suite ведётся в PR #44.
- PR #44: Draft, ветка `test/wolfman-hospital-page41`, исходный HEAD до обновления `88d0c037a19055de5094f9543d83d369c645f405`. На момент проверки ветка отставала от `main` на 5 коммитов; `main` = `2e1441a846ccb771ba43cba3bb217a395c960876` (merge PR #46).
- Не переводить PR #44 в Ready до локальной/CI-проверки hospital-маршрутов, проверки артефакта и обновления issue #28. Merge выполняет владелец.
- PR #46 merged. Он внедрил новую схему CI (validate → plan → build once → route matrix → report), кэш vcpkg, запуск изменённых маршрутов и выбор routes при ручном запуске. Изоляция HOME для NLBNavigator также уже включена; отдельный PR не нужен.
- При обновлении PR #44 workflow целиком брать из `main`; не возвращать старые hospital-specific jobs, PR trigger и unit tests — новая матрица берёт маршруты из `catalog.json`.

### CI после PR #46

- [CI #151](https://github.com/Antokolos/NLBNavigator/actions/runs/42810870917) — **SUCCESS**, событие `pull_request`, ветка PR #46 `ci/route-matrix`, HEAD `33a5fe14c5ca33178bb760c75986f44fedf69fe1`. Это прогон PR #46, не PR #44.
- [CI #152](https://github.com/Antokolos/NLBNavigator/actions/runs/42822208217) — **SUCCESS**, событие `push` на `main`, HEAD `2e1441a846ccb771ba43cba3bb217a395c960876` (merge PR #46). Успешны validate, plan, build, все 15 route jobs и report.
- Артефакт CI #152: `nlb-sdl-test-logs`, ID `13770101592` (93,032,473 bytes).
- В CI #152 впервые в этой новой матрице исполнены отдельными paired runtime jobs оба robber-маршрута: `wolfman-chase-robber` и `wolfman-eat-robber`. Для каждого успешны INSTEAD, NLBNavigator и comparison. Это **runtime-подтверждение**, а не только статическая валидация. Покрытие зафиксировано также в `WOLFMAN_BRANCH_MAP.md` и differential README.
- CI #151 и #152 не включали hospital-маршруты PR #44: они пока существуют только в ветке PR #44. Не использовать номера #151/#152 как CI PR #44. Следующий CI на обновлённой ветке PR #44 получит собственный номер.

### Hospital: runtime подтверждено CI #171 и локально

- Врач: 13 шагов; page4 — 4 порции, page5 — 6; итог `wolfiness=1,hp=3`.
- Труп: 11 шагов; page14 — 2 порции, page5 — 6; итог `wolfiness=0,hp=2`.
- CI #171 подтвердил оба маршрута в обоих движках и comparisons. INSTEAD trace на обоих page14 checkpoints сообщает background `images/3.jpg`; это runtime trace, визуальная сверка снимка не выполнялась.
- Локальные парные прогоны обоих маршрутов в обоих движках выполнены Ревьюером (Ubuntu 24.04, INSTEAD из пакета, `nlb_sdl` собран из `c94eeabc`). Все шесть отчётов имеют `ok=true`, `errors=[]`; порции и переменные совпадают с CI #171.

### CI PR #44 — сводка прогонов

| CI | HEAD PR | Результат | Что проверено |
|---|---|---|---|
| #161 | `b475cad8` | failure | Ошибка `validate` (`visual_change_from`); маршруты не запускались. |
| #162 | `22d3a8c4` | failure | Run ID `43076636172`, artifact `nlb-sdl-test-logs` ID `13883541996`. Упали четыре маршрута: два основных hospital и два диагностических (`wolfman-hospital-doctor-diagnostic`, `wolfman-hospital-corpse-diagnostic`); runtime-диагностика порций page4/page14/page5. |
| #170 | `dc54e590` (workflow запущен на merge-коммите `5b5b234b`) | failure | Run ID `43200939562`, artifact `nlb-sdl-test-logs` ID `13936431588`. Упали те же четыре маршрута; оба движка остановились на второй порции page4 (index 1/4) и page14 (index 1/2), поэтому ожидания page5 были преждевременными. Differential gate также красный. |
| #171 | `c94eeabc` | success | 16 постоянных маршрутов; диагностические маршруты удалены. 48 отчётов, все успешны. |
| #172 | `f927c5d7` | success | Только документационные изменения; Select routes — 0 маршрутов, Differential gate — success (`COUNT 0`). |
| #173 | `22f2ec56` | failure | Полный прогон: объект предыдущей головы недоступен после перезаписи головы ветки. Прогнаны все 16 маршрутов; `wolfman-eat-robber` завершился ошибкой в INSTEAD (кадр пустой или почти одноцветный), остальные route jobs успешны. |
| #174 | `9f227aa1` | success | Полный прогон: объект предыдущей головы недоступен после перезаписи головы ветки. Все 16 маршрутов прошли в обоих движках и comparisons. |
| #175 | `41e2d884` | success | Только документационные изменения; Select routes — 0 маршрутов, Differential gate — success (`COUNT 0`). |
| #176 | `55e1e8cb` | success | Все 16 маршрутов прошли в обоих движках и comparisons; все 21 jobs успешны. |
| #180 | `7c5093c7` | success | Только документы; Select routes — 0 маршрутов, Differential gate — SUCCESS (`COUNT 0`). |
| #181 | `a08ddb8a` | success | После интеграции `main` (`46686bb`): все 16 маршрутов прошли в обоих движках и comparisons; все 21 jobs успешны. Артефакт `nlb-sdl-test-logs`, ID `14130325711`. |


#### CI #180–#181 — документационный push и интеграция main

- [CI #180](https://github.com/Antokolos/NLBNavigator/actions/runs/43633751938), HEAD `7c5093c7a7f956fc8cf03b62aa027fbe17057f90` — только документационные изменения; Select routes выбрал 0 маршрутов, Differential gate завершился SUCCESS (`COUNT 0`).
- [CI #181](https://github.com/Antokolos/NLBNavigator/actions/runs/43633901044), HEAD `a08ddb8af6a40c06d551cf5b3325cf2844640f13` — после интеграции `main` `46686bb45356217451ccc23d38c832888840a808`; все 21 jobs успешны. Все 16 маршрутов прошли в INSTEAD, NLBNavigator и comparisons; 32 runtime reports и 16 comparison reports имеют `ok=true`, `errors=[]`. Артефакт `nlb-sdl-test-logs`, ID `14130325711`.
- По артефакту CI #181 (Тестировщик); независимо по логам job'ов (Ревьюер): все 21 job успешны; все 16 route jobs — INSTEAD success, NLBNavigator success, compare success; 456 шагов INSTEAD; 456 шагов и 352 текстовые проверки NLBNavigator.
- В каждом движке выполнено по 456 шагов; 352 текстовые проверки на движок, всего 704 — все прошли.
- Оба hospital-маршрута прошли: doctor — 13 шагов, corpse — 11. Page4 — 4 порции, page14 — 2, page5 — 6; после выбора врача состояние `wolfiness=1,hp=3`, после выбора трупа — `wolfiness=0,hp=2`. Оба движка согласуются по этим значениям.
- Артефакт CI #181: [nlb-sdl-test-logs, ID 14130325711](https://github.com/Antokolos/NLBNavigator/actions/runs/43633901044/artifacts/14130325711).

#### CI #170 — причина падения

Подтверждено по артефакту CI #170: в обоих движках врачебный маршрут остался на page4, portion index 1 из 4; маршрут трупа — на page14, portion index 1 из 2. Индексация с нуля: это вторая порция каждой страницы. Поэтому проверки page5 не прошли. Это преждевременные ожидания маршрутов, а не расхождение движков. Дополнительно падали `wolfman-hospital-doctor-diagnostic` и `wolfman-hospital-corpse-diagnostic`; Differential gate завершился failure.

#### CI #171 — полное подтверждение

[CI #171](https://github.com/Antokolos/NLBNavigator/actions/runs/43201105370), run ID `43201105370`, HEAD PR `c94eeabc0f569c15f3e3c5ac6653c46a40140ce9` — SUCCESS. Артефакт `nlb-sdl-test-logs`, ID `13936673929`.
Независимо по логам job'ов (Ревьюер): все 21 job успешны; все 16 route jobs — INSTEAD success, NLBNavigator success, compare success; 456 шагов INSTEAD; 456 шагов и 352 текстовые проверки NLBNavigator.

По артефакту CI #171, перепроверено Разработчиком.
- 48 отчётов: 16 INSTEAD route reports, 16 NLBNavigator route reports и 16 comparison reports; везде `ok=true`, `errors=[]`.
- INSTEAD — 456 шагов; NLBNavigator — 456 шагов.
- Текстовые проверки: 352 + 352 = 704, все `passed=true`.
- Врач — 13 шагов; page4 — 4 порции, page5 — 6; итог `wolfiness=1,hp=3`.
- Труп — 11 шагов; page14 — 2 порции, page5 — 6; итог `wolfiness=0,hp=2`.
- INSTEAD trace на обоих page14 checkpoints сообщает background `images/3.jpg`; визуальная сверка по снимку не выполнялась.
- В CI #171 исполнялись 16 маршрутов, поскольку два временных диагностических маршрута были удалены.

#### CI #172–#176 — последующие проверки

- [CI #172](https://github.com/Antokolos/NLBNavigator/actions/runs/43276547450): последний push состоял только из `.md`; Select routes не запускал маршруты (0), Differential gate завершился SUCCESS с `COUNT 0`.
- [CI #173](https://github.com/Antokolos/NLBNavigator/actions/runs/43276647266): выбраны все 16 маршрутов. У `wolfman-eat-robber` INSTEAD runtime сообщил `title: кадр пустой или почти одноцветный`; NLBNavigator для маршрута прошёл. Остальные маршруты успешны. Возможный единичный сбой запуска INSTEAD — гипотеза, не установленная причина.
- [CI #174](https://github.com/Antokolos/NLBNavigator/actions/runs/43276755456): все 16 маршрутов прошли в обоих движках и comparisons.
- [CI #175](https://github.com/Antokolos/NLBNavigator/actions/runs/43306310296): последний push состоял только из `.md`; Select routes — 0 маршрутов, Differential gate — SUCCESS (`COUNT 0`).
- [CI #176](https://github.com/Antokolos/NLBNavigator/actions/runs/43306389523), run ID `43306389523`, HEAD `55e1e8cbb6b9a0830c125a3366f8b89fce9d58fd` — SUCCESS. Все 21 jobs успешны; все 16 маршрутов прошли в INSTEAD, NLBNavigator и comparisons. Артефакт `nlb-sdl-test-logs`, ID `13985081657`.
- В Select routes CI #176 `PR_BEFORE` был задан (`41e2d8846f351a1b7d02f7771842d0323f34fc45`), но объект отсутствовал: `git diff` завершился `fatal: bad object`, поэтому сработал fallback и были прогнаны все маршруты. Это не был документационный прогон.
- Коммиты `f927c5d7`, `22f2ec56` и `41e2d884` больше не находятся в истории текущей ветки PR; это не утверждение об их удалении из репозитория.

Экран вариантов VN: щелчок мимо вариантов в NLBNavigator возвращает к тексту, в INSTEAD — нет. Подтверждено runtime (CI #162, снимки diagnostic-advance-31…33). Осознанное отличие, см. CLAUDE.md в main (PR #48); расхождением не считается.

### Следующие действия

1. [x] Обновить документацию PR #44 по CI #171, восстановить README из main и вернуть исторические рекомендации §4.2 с актуальным статусом.
2. [x] Выполнить документационный push и проверить CI #180: Select routes — 0 маршрутов; Differential gate — SUCCESS, COUNT 0. После интеграции main полный CI #181 также прошёл.
3. [x] Выполнить локальные парные прогоны двух hospital routes в обоих движках (выполнены Ревьюером); все шесть отчётов успешны.
4. [ ] Подготовить комментарий в issue #28, проверить его со вторым ревьюером и опубликовать.
5. [ ] После проверки комментария предложить владельцу перевести PR #44 в Ready for review. Merge выполняет владелец.

## Актуализация 2026-11-12 — CI #161–#176 и hospital coverage

- PR #44: ветка `test/wolfman-hospital-page41`; `main` интегрирован merge-коммитом `dc54e59031978d4d7b5c93fe066c2975a51a1803` от `0d05fd69547cccd4dd8d589f53f8a14713aa73a1`.
- CI #161, HEAD PR `b475cad8`: FAILURE на `validate` из-за `visual_change_from`; маршруты не запускались.
- CI #162, HEAD PR `22d3a8c4`: FAILURE; упали четыре маршрута — два основных hospital и два временных диагностических (`wolfman-hospital-doctor-diagnostic`, `wolfman-hospital-corpse-diagnostic`). Runtime-диагностика позволила установить количества порций page4/page14/page5.
- CI #170, HEAD PR `dc54e590` (workflow HEAD — merge-коммит `5b5b234b`): FAILURE; упали те же четыре маршрута, Differential gate также FAILURE. В обоих движках page4 оставался на portion index 1/4, page14 — index 1/2; нулевая индексация означает вторую порцию. Page5 checks были преждевременны.
- CI #171, HEAD PR `c94eeabc0f569c15f3e3c5ac6653c46a40140ce9`: SUCCESS. По артефакту CI #171, перепроверено Разработчиком. 48 отчётов (16 INSTEAD, 16 NLBNavigator, 16 comparisons), все `ok=true`, `errors=[]`; 456 шагов на каждый движок; 352 + 352 = 704 текстовые проверки. Артефакт `nlb-sdl-test-logs`, ID `13936673929`.
- Hospital doctor: 13 шагов; page4 — 4 порции; page5 — 6; итог `wolfiness=1,hp=3`. Hospital corpse: 11 шагов; page14 — 2 порции; page5 — 6; итог `wolfiness=0,hp=2`.
- INSTEAD trace на обоих page14 checkpoints сообщает фон `images/3.jpg`; снимки визуально не сверялись.
- Два диагностических маршрута удалены до CI #171, поэтому в нём исполнялись 16 постоянных маршрутов.
- Локальные парные прогоны doctor/corpse в обоих движках выполнены Ревьюером (Ubuntu 24.04, INSTEAD из пакета, `nlb_sdl` собран из `c94eeabc`). Все шесть отчётов имеют `ok=true`, `errors=[]`; порции и переменные соответствуют CI #171.
- Экран вариантов VN: щелчок мимо вариантов в NLBNavigator возвращает к тексту, в INSTEAD — нет. Подтверждено runtime (CI #162, снимки diagnostic-advance-31…33); осознанное отличие, см. CLAUDE.md в main (PR #48), не расхождение.

---

## Актуализация 2026-11-22 — разделение текста концовки и экрана конца

- CI #208 выявил семантическое смешение в поле `screen`: текстовые порции
  концовок INSTEAD оставались экраном `page`, тогда как NLBNavigator уже
  записывал `finished`. Из-за этого сравнение падало на последнем checkpoint,
  хотя оба движка корректно прошли текст концовки.
- PR #62 исправил state-log NLBNavigator: `screen` теперь описывает
  отображаемый экран, а отдельное поле `finished` отражает
  `model.finished`. Поэтому во время чтения текста концовки ожидаются
  `screen: "page"` и `finished: true`; на отдельном экране конца —
  `screen: "finished"` и `finished: true`.
- Текст концовок теперь сравнивается между движками, включая последнюю
  порцию. Экран конца проверяется отдельным шагом `advance_until` с
  `until: "end_screen"`; для INSTEAD ожидается `screen_kind: choices`.
- В шести маршрутах концовок добавлены отдельные checkpoints чтения и
  терминального экрана. Локальная runtime-проверка Ревьюером прошла для всех шести маршрутов в
  обоих движках и comparison: пять маршрутов проверены на HEAD `5aa048da`,
  `wolfman-forest-wolfiness-one-hawthorn-ending39` — повторно на HEAD
  `3b0f29b5378ca6d4398c977e0968c061913029cd`. Для hawthorn подтверждены все
  12 порций (последняя остаётся `screen: page`, `finished: true`) и отдельный
  переход на экран конца; INSTEAD, NLBNavigator и compare завершились с кодом 0,
  `ok=true`, `errors=[]`, текстовые проверки — 26/26 на каждый движок. Во всех
  шести шагах `end_screen` установлен `max_clicks: 20`.
- `expect_pages` обязателен и непуст у каждого `advance_until`; требование
  проверяется валидатором маршрутов, включая примеры. Секция coverage report
  о пропусках `expect_pages` остаётся дополнительной страховкой и должна
  быть пустой.
- Интеграция `main` в черновую ветку выполнена обычным merge без конфликтов:
  `b80254ff13d5cbf98fdb54c164c22467751e394d`. После проверки Ревьюером
  документального коммита `9a58d748` ветка `test/coverage-report` обновлена
  fast-forward до `9a58d748f65a80f1029f8c759e41d7d6af9d9309`; PR #57 остаётся Draft.

### CI #214 — SUCCESS после обновления PR #57

[CI #214](https://github.com/Antokolos/NLBNavigator/actions/runs/45060932721),
run ID `45060932721`, HEAD `9a58d748f65a80f1029f8c759e41d7d6af9d9309` — SUCCESS.

- `Select routes` выбрал полный набор из 22 маршрутов: `изменились раннер,
  workflow, каталог или плеер (22)`. Это ожидаемый полный прогон после
  интеграции изменений раннера и workflow, а не docs-only запуск.
- `Validate route definitions`, сборка `nlb_sdl`, smoke test, все 22 route jobs,
  `Report` и `Differential gate` завершились SUCCESS.
- Differential gate: `VALIDATE=success`, `PLAN=success`, `BUILD=success`,
  `ROUTE=success`, `REPORT=success`, `COUNT=22`.
- Все 22 маршрута прошли в INSTEAD, NLBNavigator и comparison.
- Все шесть маршрутов концовок содержат успешный `end_screen` checkpoint в
  comparison: два маршрута ending34 и по одному ending37, ending38, ending39
  и ending41 (см. route reports). Для
  NLBNavigator подтверждён терминальный `screen: finished`, `finished: true`;
  INSTEAD сообщает `screen_kind: choices`. На последней текстовой порции
  концовки сохраняется `screen: page` / `finished: true`.
- Артефакт `nlb-sdl-test-logs`, ID `14769992316`, содержит объединённые
  runtime и comparison отчёты. Отдельные route artifacts также загружены.

### Issue #80. Раздельная диагностика X11 и очереди INSTEAD

На базе `0ebc446998d627cdfa2d9efa76f88393cd136f2f` лабораторная нагрузка
воспроизвела тайм-аут `import` с кодом 124. Отдельная контролируемая пауза
INSTEAD воспроизвела десять нажатий SDL и девять сцен `click` в Lua.
Исторический CI 46390326571 передал `xwininfo -id X`. Тот же аргумент
воспроизвёл тайм-аут на отвечавшем Xvfb. Текущий раннер отклоняет
некорректный ID заранее. Источник `X` в историческом выводе xdotool
остаётся неизвестным. [Первичный журнал](https://github.com/Antokolos/NLBNavigator/blob/66e8a77cb2dfc4f6ba9f90b5c6f30553dc4878ae/runs/stdout.log). Артефакты сохраняют исходы успешных и неуспешных запусков.
[Контрольные измерения](https://github.com/Antokolos/NLBNavigator/blob/9d11c403e8f01d5c0adaa1a2fb5d5a2c019c25c1/REVIEW_REPORT.md) ·
[Первичные отказы](https://github.com/Antokolos/NLBNavigator/blob/aa29f05bc618beefec2a9c25634778f9f2a1a270/REVIEW_REPORT.md).


### Слияние PR #81 и контрольная точка #28

PR #81 слит в `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. Принятый
HEAD `1159bade80646125925e2239c3715ecf87a4b0e5` и merge-коммит имеют дерево
`a26e9dd4026e08bff52e9c96f87c48fb5ad651a7`. Штатный post-merge CI прошёл
28/28 заданий с первой попытки, включая 22 маршрута и достижения.
Последняя полная локальная D1–D5 на принятом HEAD — 17 фаз, 16 сравнений.
[Post-merge CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46769654676) ·
[Первичная матрица](https://github.com/Antokolos/NLBNavigator/blob/7f1d5cc89540cd747a2e957f6436fa45d3730593/REVIEW_REPORT.md).

### Интеграция D1–D5 для issue #28

Рабочая база — `d0a4b7cd843dc073f4944eca404cb9cf58390f24`.
[CI №285](https://github.com/Antokolos/NLBNavigator/actions/runs/47436877422)
подтверждает предыдущий workflow с 22 маршрутами и достижениями.
D1–D5 добавляется как отдельное обязательное задание выбранного прогона.
Правила выбора, лимиты и формат доказательств описаны в [README](README.md#ci-githubworkflowsnlb-sdl-testyml).
