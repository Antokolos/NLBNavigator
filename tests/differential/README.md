# Сравнительное тестирование INSTEAD и NLBNavigator

Для локального запуска в Codex Cloud см. [Linux-профили и входную проверку](../../docs/cloud/CODEX_ENVIRONMENT.md).

Распределение ролей и ответственности участников приведено в [таблице ролей](TESTING_PROGRESS.md#участники-и-роли).

Цель каталога — воспроизводимо проходить одну и ту же книгу в двух реализациях и
собирать доказательства расхождений. Единица сравнения — **история/книга**, а не
репозиторий или формат упаковки.

## Текущая модель покрытия

wolfman и instead-am_i_a_monster_vn — две упаковки одной истории Am I a Monster?. В каталоге (`catalog.json`, срез на 24.11.2026) 7 книг, 22 маршрута и 5 общих фрагментов: 16 маршрутов основных ветвей и 6 концовочных (добавлены 22.11.2026, commit `8f4be7f`). Полный набор из 22 маршрутов прошёл в CI #214 (HEAD `9a58d748`): INSTEAD, NLBNavigator и comparison — SUCCESS, все шесть концовочных маршрутов содержат checkpoint `end_screen`. Историческая справка: hospital-ветка PR #44 подтверждена CI #171, когда маршрутов было 16 (48 отчётов, 456 шагов; перепроверено Разработчиком). Подробные run/artifact IDs и детали — в `TESTING_PROGRESS.md`.

Hospital-ветка PR #44 подтверждена CI #171: врач — 13 шагов, труп — 11; page4 — 4 порции, page14 — 2, page5 — 6; итоговые состояния `wolfiness=1,hp=3` и `wolfiness=0,hp=2`. INSTEAD trace для page14 сообщает `images/3.jpg`; снимок визуально не сверялся. Локальные парные прогоны обоих маршрутов в обоих движках также выполнены Ревьюером; все шесть отчётов успешны. Подробные доказательства и ограничения — в `TESTING_PROGRESS.md`; граф ветвей — в `WOLFMAN_BRANCH_MAP.md`.
Перед продолжением длительной работы прочитайте `TESTING_PROGRESS.md` (текущая
контрольная точка, CI и процедура handoff), затем `WOLFMAN_BRANCH_MAP.md` (граф
сценария, статусы покрытия, игровые переменные и достижения). Обновляйте эти
файлы вместе с маршрутами после каждого существенного этапа.

catalog.json содержит семь тестовых книг, перечисленных в документации
NLBNavigator и в Antokolos/NLB/tools/player-reference/books.txt. Шесть книг
имеют соответствующий экспорт INSTEAD. bookU — отдельная небольшая тестовая
книга с авторским сценарием, но в каталоге парных экспортов INSTEAD отдельный
репозиторий для неё не указан. Её нельзя выдавать за одну из шести пар.

## Запуск

Для SDL-плеера:

~~~bash
python3 tests/differential/run_route.py \
  --runtime nlbnavigator \
  --route tests/differential/routes/wolfman-opening.json \
  --player build/nlb_sdl \
  --book test-data/wolfman \
  --theme test-data/instead-am_i_a_monster_vn/themes/default \
  --base-theme test-data/instead/themes/default \
  --output test-results/nlbnavigator
~~~

Для INSTEAD (запускать внутри Xvfb с установленными sdl-instead, openbox,
xdotool, xwininfo и ImageMagick):

~~~bash
python3 tests/differential/run_route.py \
  --runtime instead \
  --route tests/differential/routes/wolfman-opening.json \
  --game test-data/instead-am_i_a_monster_vn \
  --base-theme test-data/instead/themes/default \
  --output test-results/instead
~~~

Linux-раннер запускает INSTEAD, когда живой Openbox подтвердил EWMH и создал
маркер через `--startup` в новом приватном `instead-home`. Общий срок
готовности Openbox — пять секунд, а команды проверки используют оставшееся
время. При отказе в `x11-diagnostics.jsonl` и `failure.jsonl` остаётся фаза
`openbox_ready`. Успешный `openbox_ready` содержит путь маркера. Обнаружение
видимого окна игры и проверка `render_ready` идут отдельными фазами.

Перед запуском проверить согласованность каталога и pinned refs:

~~~bash
python3 tests/differential/validate_catalog.py
~~~

Команда проверяет не только pins и регистрацию, но и семантическую структуру
всех зарегистрированных route JSON через `route_validation.py`: step IDs,
`visual_change_from`, checkpoint choices и portion index/count. Локальные
положительные/отрицательные unit tests запускаются отдельно командой ниже.

Статическая проверка одного маршрута (без запуска INSTEAD или NLBNavigator):

~~~bash
python3 tests/differential/run_route.py \
  --route tests/differential/routes/wolfman-police-hospital-corpse.json \
  --check
~~~

Положительные и отрицательные тесты validator:

~~~bash
python3 -m unittest discover -s tests/differential -p 'test_route_validation.py' -v
~~~

После обоих запусков сформировать сопоставительный отчёт:

~~~bash
python3 tests/differential/run_route.py \
  --runtime compare \
  --route tests/differential/routes/wolfman-opening.json \
  --output test-results
~~~

Отчёт сохраняет результаты общих текстовых проверок и SHA-256 маршрута/runner, а также commit SHA книги, экспорта, обеих тем и NLBNavigator. Для INSTEAD дополнительно записывается версия установленного Debian-пакета.

Для двух движков требуется одинаковое разрешение из маршрута. Сравнение кадров
между разными рендерерами пока информационное: оно сохраняет карту различий и
метрики, но не проваливает тест по одному лишь высокому pixel diff. Внутри каждого
движка проверяется, что кадры непустые и ожидаемые переходы действительно меняют
изображение. Для NLBNavigator используются структурированные снимки --state-log и allowlist
--state-vars. Текст checkpoint берётся из записи, связанной с соответствующей
командой shot: (portion.visible или model.pageText/reactionText), а не
ищется по общему playthrough log. JSONL проверяется через
tools/check_state_log.py.
Правила сопоставления текста state-log и INSTEAD trace, включая типографские замены: [docs/state-log.md](../../docs/state-log.md).

INSTEAD test adapter перехватывает внешний iface.cmd после экспортных модулей
и записывает фактически возвращённый строковый результат VN-порции, команду и
аргументы, page/room identity, экран choices, paginator state, vn._bg и
отслеживаемые переменные. iface.fmt остаётся диагностическим источником для
STANDARD/компонентов, но не подменяет текст VN-порции. Игра запускается из
временного overlay с отдельным -appdata; исходный экспорт не модифицируется.

## Что уже покрывают маршруты

- `wolfman-opening.json`: начальные сцены и выбор «Перепрыгнуть через забор».
- `wolfman-police-hospital-doctor.json` и `wolfman-police-hospital-corpse.json`: независимые clean-state пути через police → hospital → выбор врача/трупа → page4/page14 → page5; оба маршрута и comparisons подтверждены CI #171 в обоих движках.
- `wolfman-eat-robber.json` и `wolfman-chase-robber.json`: ветви грабителя,
  зоопарка, бара и страницы 13, ведущие к page16/page17.
- Четыре `wolfman-forest-wolfiness-*` маршрута: выборы page16/page17,
  page18/page24/page25, page19 и исход встречи с путником на page20/page21;
  успешно прошли CI #120.
- Четыре `wolfman-forest-wolfiness-*-bypass.json` маршрута: правый поворот
  от page18/page24/page25 к page22 с `forestExit=true`; подтверждены CI #121.
- Три `wolfman-guard-*.json` маршрута: выход из леса к охраннику и условные ветви
  page27/page28/page1.8; подтверждены CI #126 в обоих движках и тремя успешными comparisons.
- Шесть концовочных маршрутов: `wolfman-forest-wolfiness-one-rowan-ending34`,
  `wolfman-forest-wolfiness-one-kalina-ending34`, `wolfman-forest-wolfiness-three-ending37`,
  `wolfman-guard-high-wolves-talk-ending38`, `wolfman-forest-wolfiness-one-hawthorn-ending39`
  и `wolfman-police-hospital-corpse-ending41`: дочитывание текста концовки по порциям и
  отдельный экран конца (`_try_again`, в state-log `screen: finished`); подтверждены CI #214.

CI #41695602249 (run 120) завершил все четыре расширенных forest routes в обоих
движках и четыре comparisons: route reports и comparison reports имеют
`ok=true`, `errors=[]`; state-log проверен на 139/151/136/139 строках.

PR #43 перегенерировал эталонный INSTEAD export текущим NLB exporter и закрепил
commit `0db8d2c611faa596987baaf041763ef6c9282484`. CI #144 подтвердил для page 8
(UUID `b2f0838e-3068-4850-ad2f-4944075de38b`) 17 порций в обоих движках:
INSTEAD trace и NLBNavigator state-log содержат индексы 0–16 и count=17.
Issue #37 закрыта после проверки артефакта CI #144.

CI #121 подтвердил page22 bypass-маршруты: все четыре INSTEAD/NLBNavigator route
reports и четыре comparison reports прошли; конечные UUID, фон и `forestExit=true`
совпали.

CI #126 подтвердил три guard routes: все шесть runtime route reports имеют
`ok=true`, `errors=[]`; все три comparisons также успешны. Конечные состояния
совпадают: page27 (`wolvesTalk=true`, `wolfiness=2`), page28 (`wolvesTalk=false`,
`wolfiness=2`) и page1.8 (`wolfiness=0`); page identity, image, visible text и
все шесть отслеживаемых переменных совпали. NLB state-log validators прошли на
163/151/141 записях. Страница 1.7 имеет 3 порции, страница 26 — 8 порций в обоих
движках. Артефакт CI #126: `nlb-sdl-test-logs`, ID `13363351670`.

## Hospital branch — runtime подтверждено CI #171

- Врач (`wolfman-police-hospital-doctor`): 13 шагов; page4 UUID `d937c5c1-766c-4581-a03e-736560b0cc8f` — 4 порции; page5 UUID `c28ae684-785a-4442-8756-8f5a7e9fb0c1` — 6 порций; итог `wolfiness=1,hp=3`.
- Труп (`wolfman-police-hospital-corpse`): 11 шагов; page14 UUID `a2b6a777-a95c-4518-8623-ec797a483c46` — 2 порции; page5 — 6 порций; итог `wolfiness=0,hp=2`.
- Оба движка прошли оба маршрута и comparisons. INSTEAD trace на обоих checkpoint page14 сообщает background `images/3.jpg`; визуальная сверка по снимку не выполнялась.
- Локальные парные прогоны двух маршрутов в обоих движках выполнены Ревьюером (Ubuntu 24.04, INSTEAD из пакета, `nlb_sdl` собран из `c94eeabc`); все шесть отчётов имеют `ok=true`, `errors=[]`, порции и переменные совпали с CI #171.
- Полные CI #171 run/artifact IDs и счётчики — в `TESTING_PROGRESS.md`.


CI #128 также подтвердил переход page1.8 → page1.9 и пагинацию page1.9 (3 порции). Вне runtime-покрытия пока остаются page30, выбор оружия и его результаты, альтернативный старт через больницу и шесть концовок. Достижения
`INFO_FOR_GUARD` и `GUARD_NOT_A_PROBLEM` зафиксированы как вызовы в INSTEAD
session logs, но сохранённое состояние достижений и parity с NLBNavigator не проверены.

Для INSTEAD trace считает только непустые сегменты пагинатора: пустые разделители
пропускаются самим paginator и не должны увеличивать число видимых порций.
В начальной сцене оба движка показывают 10 порций. Для каждого действия
key/click раннер проверяет свежую команду ввода и новое семантическое состояние.
State-log NLBNavigator проверяется через `tools/check_state_log.py`.

## CI (`.github/workflows/nlb-sdl-test.yml`)

- `validate` проверяет каталог, сюжетные маршруты, 17 спецификаций D1–D5 и Python unit-тесты.
- `plan` определяет выбранные сюжетные маршруты (`count`), проверку достижений и D1–D5.
  Для PR в `main` используется весь diff от базы PR до проверяемого HEAD, для push в
  `main` — diff от `github.event.before`. Перед селектором фильтра путей нет. Старый и
  новый пути переименования учитываются отдельно. При неизвестной базе выбирается полный
  набор. Полностью документационный PR проходит статическую проверку и gate без сборки и
  runtime. Коммит из одних `.md` в функциональном PR решение по полному diff не отменяет.
- `build` один раз собирает `nlb_sdl` с закреплённым vcpkg и отдаёт артефакт с SHA checkout
  и SHA-256 бинарника. Сборка нужна и при `COUNT=0`, если выбраны достижения или D1–D5.
- `route` выполняет выбранные пары и сравнения. Изменившийся сюжетный маршрут или его
  общий префикс выбирает затронутые маршруты. Изменения плеера, раннера, каталога или CI
  выбирают все 22. Общие зависимости раннера включают `instead_x11.py` для INSTEAD и
  `tools/check_state_log.py` для SDL. Изменение любого из этих файлов также включает
  достижения и D1–D5. После отказа одного движка второй запускается для диагностики.
- `achievement` выполняет четыре сценария сохранения достижений. Его выбирают изменения
  самого теста, его маршрута и префиксов, плеера, раннера, CI, платформенного слоя или
  валидатора state log. Ручной и плановый прогоны включают достижения.
- `save_load` выполняет полный набор D1–D5, если изменены его координатор, проверка
  семантики, реестр фаз, общие модули раннера, `tools/check_state_log.py`, плеер, CI,
  `tools/cloud/dependencies.lock` или один из сюжетных входов матрицы и их транзитивных
  префиксов. Ручной и плановый прогоны всегда включают D1–D5. Ручное поле `routes`
  выбирает только обычные маршруты. Переопределения игровых refs действуют на задания
  маршрутов и достижений. D1–D5 всегда использует собственные канонические пины.
- `report` сверяет полноту всех выбранных маршрутов, четыре сценария достижений, когда
  они выбраны, и полный пакет D1–D5, когда выбрана матрица. Скачанные результаты проходят
  сверку с планом, текущим запуском и checkout, а также по SHA-256. Общий артефакт
  `nlb-sdl-test-logs` содержит отдельные каталоги сюжетных маршрутов, `achievement/`
  и `save-load/`. Сохранившаяся диагностика публикуется даже при ошибке проверки.
- `Differential gate` всегда проверяет исходы статической проверки и плана, явные
  флаги и результаты выбранных заданий. Для D1–D5 нужны успешные `save_load` и `report`
  и явное подтверждение `save_load_verified=true`. Пропуск обязательного job, чужая
  попытка, недостающие файлы и повреждённый пакет приводят к ошибке. Новый коммит
  не отменяет текущий запуск (`cancel-in-progress: false`).

Новый сюжетный маршрут добавляется в `routes/` и `catalog.json`. Ненаблюдаемые
правилами `.gitignore` новые маршруты и unit-тесты добавляются явно через `git add -f`.

## Правила написания маршрутов

- На экране вариантов выбирать пункт семантически через `choose` или `select_choice`. Не использовать `advance` или `click` по пустой области в ожидании, что экран вариантов останется открытым: NLBNavigator возвращает к тексту, INSTEAD — нет. Это осознанное отличие, а не расхождение; см. `CLAUDE.md` в main (PR #48).

### `advance_until`: автоматическое листание до условия

Используй `advance_until`, когда нужно пройти одну или несколько страниц до экрана вариантов, конца страницы или смены страницы, не задавая вручную число щелчков для каждой порции. Поддерживаются `until: "choices"`, `"page_end"` и `"page_change"`; `max_clicks` ограничивает длину прохода. Раннер фиксирует последовательность после каждого щелчка в обоих движках, а сравнение проверяет её по каждому шагу пагинатора. Ручные `expect` относятся только к итоговой точке действия.

Пример полного действия с последовательностью страниц — [wolfman-police-hospital-doctor-advance.json](examples/wolfman-police-hospital-doctor-advance.json).

### `expect_pages`: обязательная фиксация пути

У **каждого** шага с действием `advance_until` обязательно задавай непустой `action.expect_pages`: список всех пройденных страниц в порядке посещения. Для каждой страницы можно указать `portion_count`. Не пропускай промежуточные страницы: без этого они выпадают из заявленного покрытия, а последовательность прохождения не закреплена ожиданиями. Повторяющиеся подряд порции одной страницы указываются одной записью.

Пример:

~~~json
{
  "action": {
    "type": "advance_until",
    "until": "choices",
    "max_clicks": 60,
    "x_ratio": 0.5,
    "y_ratio": 0.5,
    "expect_pages": [
      {"page_id": "d937c5c1-766c-4581-a03e-736560b0cc8f", "portion_count": 4},
      {"page_id": "c28ae684-785a-4442-8756-8f5a7e9fb0c1", "portion_count": 6}
    ]
  }
}
~~~

### `choose`: выбор варианта по тексту

Применяй `choose`, когда вариант можно однозначно определить по фрагменту его текста. Действие не зависит от номера варианта и координат; оно допустимо только после появления экрана вариантов. Фрагмент должен соответствовать ровно одному доступному варианту, иначе шаг завершится ошибкой.

~~~json
{"action": {"type": "choose", "text": "Съесть врача"}}
~~~

Рабочий пример: [wolfman-police-hospital-doctor-choose.json](examples/wolfman-police-hospital-doctor-choose.json).

### `prefix`: общий начальный фрагмент маршрута

Используй поле маршрута `prefix`, чтобы повторно применять общий стартовый участок в нескольких ветвях. Значение — имя JSON-фрагмента без расширения; шаги фрагмента подставляются перед собственными шагами маршрута. Для зарегистрированных маршрутов рабочие фрагменты хранятся в `tests/differential/routes/fragments/<имя>.json`. Путь разрешается относительно каталога самого маршрута; префиксы могут быть вложенными. ID шагов, имена screenshot и ссылки `visual_change_from` из фрагмента получают приставку имени фрагмента, чтобы не конфликтовать с шагами маршрута.

~~~json
{
  "id": "example-police-hospital-prefix",
  "prefix": "wolfman-police-start",
  "steps": [
    {"id": "police", "action": {"type": "choose", "text": "Попытаться прорваться"}}
  ]
}
~~~

После подстановки prefix итоговый список шагов должен быть непустым: собственные шаги маршрута могут дополнять фрагмент, но не должны оставаться пустыми вместе с ним.

Пример фрагмента для примеров маршрутов: [examples/fragments/wolfman-police-start.json](examples/fragments/wolfman-police-start.json); пример его использования: [wolfman-police-hospital-doctor-choose.json](examples/wolfman-police-hospital-doctor-choose.json). Для примеров фрагмент лежит в `examples/fragments/`, потому что путь разрешается относительно файла примера; это не каталог рабочих фрагментов зарегистрированных маршрутов.

## Правила воспроизводимости

- В каждом отчёте сохранять SHA книги, экспорта, темы и NLBNavigator.
- Клонировать книги с --recurse-submodules.
- Отдельные HOME/XDG-каталоги на каждый запуск — у обоих движков: у INSTEAD
  (`instead-home`, `instead-appdata`) и у NLBNavigator (`nlbnavigator-home` в каталоге
  `--output`). nlb_sdl хранит в `~/.nlbnavigator` сохранения, `settings.ini` и достижения, а
  язык из `settings.ini` важнее `--lang`; без изоляции прогоны влияли бы друг на друга.
- Не изменять исходные игровые репозитории: адаптеры и тестовые хуки живут здесь.
- Новые расхождения сначала сохранять как артефакты и отчёт; не добавлять
  безусловный pixel-perfect gate до согласования допустимых различий рендереров.

## Сохранение достижения Wolfman между запусками SDL

Отдельная проверка для Linux использует собранный `nlb_sdl` и закреплённые в CI
книгу, тему экспорта и базовую тему. Из корня репозитория запустите следующий сценарий.
Путь `--output` должен указывать на новый каталог.

```bash
xvfb-run -a -s '-screen 0 1920x1080x24' \
  python3 tests/differential/check_wolfman_achievement.py \
  --player ./build/nlb_sdl --book ./test-data/wolfman \
  --theme ./test-data/instead-am_i_a_monster_vn/themes/default \
  --base-theme ./test-data/instead/themes/default \
  --output /tmp/wolfman-achievement
```

1. `award` проходит штатный маршрут `wolfman-guard-low-wolfiness-escape`
   до страницы 42. Проверяются один вызов `VILLAIN_PUNISHED` через
   `--platform log:<file>` и две строки в `wolfman.achievements`:
   `id` с UUID модификации и `granted`.
2. `readback` запускает новый процесс в отдельном HOME/XDG с этими двумя
   строками из первого запуска. Маршрут заканчивается на странице 35b,
   где `RIGHT_CHOICE` вызывает новую запись хранилища. В обновлённом файле
   должны сохраниться обе строки `VILLAIN_PUNISHED`. State log подтверждает,
   что процесс ни разу не посетил страницу 42.
3. `clean` проходит тот же префикс с пустым HOME/XDG. Плеер также записывает
   `RIGHT_CHOICE`, а строки `VILLAIN_PUNISHED` отсутствуют.
4. `reaward` запускает новый процесс с двумя строками из `award` и повторяет
   полный маршрут до страницы 42. Обе строки остаются в хранилище.
   Журнал площадки должен содержать вызов `RIGHT_CHOICE` и ноль вызовов
   `VILLAIN_PUNISHED`.

В `--output` остаются отчёты штатного раннера, state logs, журналы площадки
и отдельные профили всех четырёх запусков, а также `achievement-summary.json` —
машинный итог по сценариям (пишется после каждого сценария, поэтому падение
тоже видно в файле). Сценарии выполняются последовательно под Xvfb и покрывают
локальное хранилище SDL-плеера. Результаты ручного прогона в Codex Cloud
приведены в [TESTING_PROGRESS.md](TESTING_PROGRESS.md).

### В CI

Проверка входит в workflow job `achievement` и в обязательный Differential gate: `plan` ставит
`achievements=true`, когда меняются сам тест, его маршрут, плеер, раннер, CI или платформенный
слой (`Source/NLBPlatforms/`, `tools/check_state_log.py`), а также при полном ручном и плановом
прогоне. Если обычных маршрутов не выбрано (`COUNT=0`), сборка всё равно выполняется — иначе
проверке нечего запускать; полностью документационный PR по-прежнему не запускает ничего.
Артефакты —
`achievement-results` и общий `nlb-sdl-test-logs` (каталог `achievement/`):
`achievement-summary.json`, TSV достижений, журналы площадки и плеера, state-log, route-report,
кадры.

### Зависимость от pinned Wolfman

Ожидаемые строки содержат UUID модификации `ec437b19-13ab-4f4a-b851-185849a51249` — он взят из
книги на pinned-коммите `888b4b7a7a564693274f53341728ee9f3b4c2879`. Если в `catalog.json` и
workflow меняется `GAME_REF`, UUID (и, возможно, номера страниц и шагов) нужно сверить и
обновить вместе с пином; иначе сценарий `award` упадёт на неожиданных записях хранилища.


## Проверка состояния после каждой команды

Имена переменных берутся из `expect.variables` всех шагов маршрута. Для SDL раннер добавляет их к `--state-vars`. Адаптер INSTEAD читает те же переменные экспорта с префиксом `_` и добавляет типизированный объект JSON в столбец `variables` того же снимка TSV. Имена в обоих журналах совпадают с именами переменных книги. Исторические шесть полей Wolfman доступны для старых маршрутов и записей.

Обязательное значение, которого нет в снимке контрольной точки, даёт `BLOCKED`, а наблюдаемое значение, которое отличается от ожидаемого, даёт `FAIL`. `false`, `0` и пустая строка проверяются как значения. В адаптере Lua `nil` и нескалярные значения означают, что скалярного наблюдения нет.
После прогона `tools/check_state_log.py` проверяет JSONL и точное число команд;
каждый checkpoint привязан к собственной записи после `shot:`, а текст берётся из
`portion.visible` либо из `model.pageText/reactionText`, но не из общего журнала
прохождения.

Адаптер INSTEAD перехватывает внешний `iface.cmd` после экспортных модулей и сохраняет
его фактический строковый результат. Служебные `inv`/таймеры не подменяют текст сцены.
Для каждого действия key/click раннер требует свежую команду ввода и новую сцену с
изменившимся состоянием пагинатора/текстом. Запуск идёт из временного overlay, а
профиль INSTEAD задаётся отдельным `-appdata` для каждого прогона.


## Ветки грабителя, бара и леса

Два отдельных JSON-маршрута запускаются с чистого состояния:

- `wolfman-eat-robber.json`: INSTEAD `act 01` / NLBNavigator `clickchoice:0`.
  Переход на 1.3 увеличивает `wolfiness` до 1. После общей страницы 1.4
  условие приводит на 1.5 и уменьшает `hp` с 3 до 2. Дальше маршрут выбирает\n  философа на положительном варианте страницы 13: страница 9 повышает\n  wolfiness/HP до 2/3, а лесное условие ведёт на страницу 16.
- `wolfman-chase-robber.json`: INSTEAD `act 02` / NLBNavigator `clickchoice:1`.
  Переход на 1.2 оставляет `wolfiness=0`. После общей страницы 1.4
  условие приводит на 1.6, `hp` остаётся 3. Дальше маршрут выбирает еду на\n  кухне на нулевом варианте страницы 13: страница 11 сохраняет значения 0/3,\n  а лесное условие ведёт на страницу 17.

Workflow выполняет каждую ветвь отдельно в обоих движках, сохраняет текстовые и
семантические проверки, state trace и скриншоты, затем формирует отдельное
сравнение для каждой ветви.

Для встроенных VN-ссылок вида `<a:act NN>` NLBNavigator использует
координатный ввод, а не `clickchoice:N`: последняя команда предназначена для
отдельного экрана вариантов и не находит hit-зону ссылки внутри текстовой полосы.
В маршруте такой шаг задаёт отдельное поле `action.nlbnavigator` с координатами
клика; успешный переход всё равно проверяется по UUID страницы, фрагменту текста
и игровым переменным. Обычные панели выбора по-прежнему используют
`select_choice.index` и `clickchoice:N`.

Меню игры (сохранить, загрузить, выход…) — действие `menu`. Меню у движков разные, поэтому ввод
задаётся для каждого отдельно:

```json
{"type": "menu",
 "nlbnavigator": ["F5", 1],
 "instead": [{"key": "F2"}, {"x_ratio": 0.5, "y_ratio": 0.4}]}
```

- `nlbnavigator` — клавиши (`Escape`, `F5`, `F9`, `space`, как в xdotool; в сценарии `nlb_sdl` —
  `key:esc`, `key:f5`, `key:f9`, `key:space`) и номера пунктов открытого меню (`menu:N`, 0 — первый
  пункт; в меню сохранения и загрузки 0 — «Назад», 1 — первый слот);
- `instead` — нажатия (`{"key": …}`, xdotool) и щелчки по координатам окна, по порядку.

Меню может не менять сцену (сохранение), поэтому после `menu` новой сцены и смены экрана не
требуется (как у `capture`); проверки шага (`expect`) — как обычно: после загрузки — страница и
переменные сохранённой игры. Действие `key` тоже понимает имена xdotool: `Escape`, `F5`, `F9`
превращаются в команды `nlb_sdl` (раньше незнакомая клавиша останавливала `nlb_sdl`: `std::stoi`).
Проверено в `nlb_sdl` («Слуга Ра»): `key:f5`, `menu:1`, семь ходов (энергия 100 -> 80, жизнь 100 ->
95), `key:f9`, `menu:1` — снова страница и переменные на момент сохранения.
Парная проба Wolfman использует клавиши быстрого слота INSTEAD.

### Сохранение и загрузка в больничной ветке Wolfman

Проверка для Linux повторно использует начало `wolfman-police-hospital-doctor`
на закреплённых данных. Из корня репозитория запустите её под Xvfb.
Каталог `--output` должен быть новым.

```bash
xvfb-run -a -s '-screen 0 1920x1080x24' \
  python3 tests/differential/check_wolfman_save_load.py \
  --player ./build/nlb_sdl --book ./test-data/wolfman \
  --theme ./test-data/instead-am_i_a_monster_vn/themes/default \
  --base-theme ./test-data/instead/themes/default \
  --output /tmp/wolfman-save-load
```

Точка A — первая порция страницы 3 (`wolfiness=0`, `hp=2`), с вариантами
«Съесть врача» и «Съесть труп» в модели. Точка B — первая порция страницы 4
после выбора врача (`wolfiness=1`, `hp=3`). Скрипт сверяет UUID, экран,
всю порцию, отслеживаемые переменные и `ScreenModel` с прохождением без
сохранений. Это включает текст, варианты, фон и строку инвентаря. Проверяются
загрузка из B в A в том же процессе и загрузка из первого слота после
завершения процесса. В новом HOME/XDG для второго запуска копируется только
`slot1.sav`. В чистом профиле ожидается отказ `menu:1` и состояние титула.
Итоговый код скрипта 0 включает успешный отрицательный контроль.

Плеер SDL хранит слоты 1–9 под `$HOME/.nlbnavigator/wolfman.saves`.
`key:f5` и `key:f9` открывают меню записи и чтения, `menu:1` выбирает
первый слот (`menu:0` — «Назад»). `key:esc` закрывает активное меню
или, вне экрана вариантов, открывает главное. Файл `slot1.sav` — текстовые
записи с заголовком `NLBNAVIGATOR-SAVE` и версией 1.

Позиция VN-порции входит в сохранение записями `ui` (`ui<TAB>vn.portion<TAB>N`): экран публикует
её в `Session` при обновлении, движок пишет в файл, а после загрузки `GameScreen` применяет её
после `pull()` и ограничивает числом порций. Старые сохранения без `ui` открываются с первой
порции страницы — формат обратно совместим.

В INSTEAD 3.5.2 F2 и F3 открывают меню записи и чтения слотов 1–5,
F8 и F9 записывают и читают быстрый слот 9. F5 обновляет показ сцены,
Escape переключает меню. Быстрое сохранение — сериализованный Lua-файл
`saves/instead-game-overlay/save9` в изолированном `-appdata` раннера.
Временные маршруты содержат соответствующие действия для обоих движков.

**Trace INSTEAD при сохранении и загрузке (#69).** Для F8/F9 раннер подтверждает
команду `save`/`load` из `iface.cmd` с именем файла `save9`. Пути могут содержать
разделители `/` и `\`. Диагностические записи `fmt`, автосохранения и команды
других слотов не подтверждают F8/F9. При сохранении пустой `rendered` допустим:
раннер берёт ранее отображённый текст после свежего снимка неизменного
состояния, сделанного при команде `save` или позже. Сравниваются UUID страницы,
тип экрана, индекс и число порций, наличие продолжения, фон, признак конца и
все переменные трассы. После F9 раннер ждёт свежую запись сцены с текстом,
начиная с подтверждённой команды `load` текущего шага. При каждом опросе раннер
проверяет неизменность уже прочитанного префикса и строгий рост `seq`.

Адаптер хранит один счётчик и назначение файла для обеих обёрток. Хук `save`
оставляет это состояние вне сериализации игровых данных STEAD. При повторной
инициализации он обновляет карту игровых объектов, повторно использует
актуальные хуки и оборачивает заменённые функции по отдельности. Открытие,
дозапись строки и закрытие происходят в одной операции трассировки. В новой
Lua VM счётчик стартует после последнего seq в существующем TSV. Независимый
новый TSV начинает с 1. Одновременная запись нескольких процессов в один
файл не входит в контракт.

Стенд жизненного цикла запускается через LuaJIT 2.1. Для каждого запуска
передайте новый каталог:

```bash
for case in unchanged cmd fmt both nested scene repeat inflight global-reset append new-file; do
    result=$(mktemp -d /tmp/nlb-instead-trace.XXXXXXXX)
    luajit tests/differential/check_instead_trace_lifecycle.lua \
      tests/differential/instead_trace.lua "$result" "$case" || exit
done
```

Для реального INSTEAD используйте `check_instead_save_load.py` под отдельным Xvfb
с теми же `--game`, `--base-theme` и `--instead-binary`, что в `run_route.py`,
и новым `--output`. Проверка выполняет три F9 из состояния B в A, перезапуск
с переносом только `save9` через `--instead-seed-save` и отрицательный контроль
F9 без слота. Сохраняются исходные TSV, отчёты, фактические коды раннера,
размер и SHA-256 файла, PID и результат ожидания завершения INSTEAD.

Результаты парных проб и ограничения описаны в [TESTING_PROGRESS.md](TESTING_PROGRESS.md#сохранение-и-загрузка-состояния-wolfman).
Восстановление второй порции SDL отслеживается в [#68](https://github.com/Antokolos/NLBNavigator/issues/68),
обработка трассы INSTEAD после сохранения — в [#69](https://github.com/Antokolos/NLBNavigator/issues/69).

Воспроизводимая случайность: `nlb_sdl --deterministic[=N]` (как у `nlb_main`: k-й rnd(n) даёт
(k mod n) + 1, SHUFFLE разворачивает список, N — начало счётчика) — для маршрутов книг с RND/SHUFFLE
(Frontier); пара в INSTEAD — `tools/instead-cli-compare/instead_rnd_append.lua` (`/rndstart N`).


CI #41597493394 (run 116) reached the page16 choice screen successfully in the new `wolfiness=2 / left` route, with both choice texts in the INSTEAD trace. Its final click missed the short “Налево” hit area at x=499; no `act 01` or new scene was recorded. All four route JSONs now use a revised INSTEAD x coordinate ratio of 0.23, centred on the visible links. This is a test-coordinate correction, not a game-code change. A new CI run is required for verification.


CI #41599355620 (run 118) confirms all four new direction routes pass in INSTEAD. The first NLB forest route exposed a test assumption: the page model already contains choices, but the separate VN choices panel is not yet displayed. A click is needed in NLBNavigator to open it; the next commit changes all four routes to click once in both runtimes and expect NLB `screen=choices` before using `clickchoice:N`. Thus the NLB direction branches remain pending fresh CI.


CI [#41837368137](https://github.com/Antokolos/NLBNavigator/actions/runs/41837368137) (run 123) reached the first guard route but failed because its test action stopped on page26's last INSTEAD text portion (7/8) instead of advancing to page27. The pinned page26 has seven NLB text blocks and eight INSTEAD portions; both high-wolfiness routes now use 8 INSTEAD clicks / 7 NLBNavigator clicks. The low-wolfiness route now fully advances page1.7 with 3/2 clicks. These are test-input corrections only; guard behavior remains unverified until the next complete CI. Artifact ID: `13332131136`.


CI [#41856596471](https://github.com/Antokolos/NLBNavigator/actions/runs/41856596471) (run 124) reached the expected page27 UUID in INSTEAD with matching image and state, but failed its text assertion: the expected phrase was later in the page, not in the first displayed portion. The route now checks «Вспомнив недавнюю встречу, вы воскликнули». The same first-visible-portion correction was made for page28 («Ты пропустишь меня?»). The INSTEAD session log records `INFO_FOR_GUARD` as set; persisted achievement state is not yet verified. All guard routes still await successful runs in both runtimes. Artifact ID: `13340908124`.


CI [#41880453967](https://github.com/Antokolos/NLBNavigator/actions/runs/41880453967) (run 125) confirmed the INSTEAD talk route through page27, but the NLB route stopped on the two guard pagination checkpoints. Runtime state-log—not static source block count—shows page1.7 has 3 NLB portions (the second source block is internally split) and page26 has 8. Both engines therefore now use 3 clicks for page1.7 and 8 for page26. This supersedes the prior 3/2 and 8/7 estimates. The INSTEAD talk route is confirmed; NLB talk, page28 attack, and low-wolfiness escape remain pending a fresh full CI. Artifact ID: `13354465374`.


Продолжение low-wolfiness маршрута подготовлено: после 4 дополнительных advances он проверяет последнюю из 5 порций page1.8, затем ещё одним advance — вход на page1.9. До прохождения следующего CI эти checkpoints и page1.9 не считаются runtime-подтверждёнными. Следующая стадия после этого — page30 и выбор боярышника.


CI #128 подтвердил последнюю из пяти порций page1.8 и вход на page1.9 в обоих движках. Page1.9 имеет три runtime-порции. В маршрут добавлены pending checkpoints для завершения page1.9, страницы 30, единственного выбора боярышника и страницы 33 с ожидаемым `hp=2`; проверка будет считаться покрытием только после CI #129.


## CI #133 — подтверждён вход на page40

[CI #42102312026](https://github.com/Antokolos/NLBNavigator/actions/runs/42102312026), run 133, HEAD `8ea5fb0ca247b2a8522e4d5232b96343ac072a45` — **SUCCESS, 51/51 steps**; artifact `nlb-sdl-test-logs`, ID `13454743940`.

Low-wolfiness route прошёл в обоих runtime: по 44 шага и 36 текстовых проверок, route reports `ok=true`, `errors=[]`; comparison также `ok=true`, `errors=[]`. NLB state-log validation прошёл на 175 записях. На page40 совпали UUID, ресурсы `40.png` / `images/40.jpg`, все шесть переменных и **8 runtime-порций**. Скриншоты показывают одну сцену; строка инвентаря есть только в NLBNavigator. Pixel metrics — advisory.

Следующий pending checkpoint: последняя порция page40 (8/8), затем page42 при `wolfiness=0,hp=2`; дополнительно проверим call `VILLAIN_PUNISHED` в INSTEAD session log. До успешного CI #134 концовка не считается runtime-проверенной.


## Latest verified coverage — CI #136

[CI #42193651367](https://github.com/Antokolos/NLBNavigator/actions/runs/42193651367) passed on commit `d33daadee54edcbc648be407207e7e9b24da556f`. The complete low-wolfiness route now reaches page42 in both engines: 46 checkpoints and 38 text checks per runtime, comparison `errors=[]`, and 187 validated NLBNavigator state-log records. The final state matches (`wolfiness=0,hp=2,barExit=true,forestExit=true,wolvesTalk=false,guardDone=true`); NLBNavigator correctly reports the terminal screen as `finished`, while INSTEAD trace reports the page scene as `page`.

The run also confirms that the bounded process-group cleanup introduced after CI #134's shutdown timeout works. INSTEAD's session log records the `VILLAIN_PUNISHED` achievement call; persistent achievement-state parity is not yet verified. Pixel differences remain advisory.

See [TESTING_PROGRESS.md](TESTING_PROGRESS.md) for the detailed CI history and [WOLFMAN_BRANCH_MAP.md](WOLFMAN_BRANCH_MAP.md) for the route/ending graph. Next coverage target: alternative police/hospital start and the page41 low-HP ending.


## CI #144 — статический validator и runtime regression suite

[CI #144](https://github.com/Antokolos/NLBNavigator/actions/runs/42496423107),
HEAD `c8640c6e0ce34054efad0a0491488d3331ecbe70`, завершился SUCCESS. Артефакт `nlb-sdl-test-logs` (ID
`13626431678`) содержит 26 runtime reports и 13 comparison reports; все
`ok=true`, `errors=[]`. В runtime исполнены 13 маршрутов (opening, police,
forest/bypass и guard); два robber routes зарегистрированы и статически
валидированы, но отдельно в этом прогоне не исполнялись.

`validate_catalog.py` проверил 15 зарегистрированных маршрутов через
`route_validation.py`. Локально также прошли 12 unit tests и все 15 команд
`run_route.py --check`. Issue #37 закрыта: страница 8 имеет 17 порций в обоих
движках (индексы 0–16), подтверждено trace/state-log в артефакте CI #144.


## CI #145 и интеграция main

[CI #145](https://github.com/Antokolos/NLBNavigator/actions/runs/42520125450) завершился SUCCESS: 53 шага, сборка и smoke-test SDL-плеера, проверка каталога, runtime в обоих движках, 13 comparisons и проверка INSTEAD export. Артефакт: [nlb-sdl-test-logs](https://github.com/Antokolos/NLBNavigator/actions/runs/42520125450/artifacts/13635088105).

После этого рабочая ветка обновлена merge-коммитом `bf45a65f429510c458280457442e63f2a24a2359`, включающим актуальный на тот момент `main` (`b609b74d2dbe2c48d5979127bce7455312ecdbd5`). CI #145 относится к прежнему HEAD; интеграционная проверка нового HEAD обязательна.


## CI #147 — integration run passed

[CI #147](https://github.com/Antokolos/NLBNavigator/actions/runs/42537254808) passed all 53 steps on `88bbcbcb380d57895b0899f52e36ada5f645d044`. The artifact contains 26 successful runtime reports (13 scenarios × 2 engines), 13 successful cross-runtime comparisons, 592 runtime text checks and 768 captured checkpoints; every report has `ok=true` and `errors=[]`.

Artifact: [`nlb-sdl-test-logs`](https://github.com/Antokolos/NLBNavigator/actions/runs/42537254808/artifacts/13642610939), ID `13642610939`.

After CI #147, `main` advanced to `620f2ee9ec98c08ecc8a240c47f5e079b071d3aa`. The differential branch has now integrated that main head. CI #148 is required to validate the newer Source tree; the CI #147 result remains valid for its recorded HEAD only.

## Семантика концовок и отдельного экрана конца

Поле `expect.screen` описывает **текущий отображаемый экран**, а не факт
завершения сценария. Поле `expect.finished` независимо проверяет
`model.finished` в NLBNavigator:

- Пока читатель просматривает порции текста концовки: `screen: "page"`,
  `finished: true`.
- После перехода на отдельный экран конца: `screen: "finished"`,
  `finished: true`; для парного INSTEAD trace ожидается
  `instead_screen_kind: "choices"`.

Чтобы проверить отдельный экран конца, используйте
`action.type: "advance_until"` с `until: "end_screen"`. Это условие
продвигает маршрут через оставшиеся порции текста до отдельного терминального
экрана; не следует обозначать первую порцию текста концовки как
`screen: "finished"`.

У **каждого** шага `advance_until` обязателен непустой массив
`action.expect_pages`. Он фиксирует ожидаемые page ID и количество порций,
через которые проходит действие. Требование проверяется статически
`route_validation.py` (в том числе при проверке маршрутов и примеров), а не
только описано в документации.

Пример шага перехода к экрану конца:

~~~json
{
  "id": "ending-to-end-screen",
  "action": {
    "type": "advance_until",
    "until": "end_screen",
    "max_clicks": 10,
    "x_ratio": 0.5,
    "y_ratio": 0.5,
    "expect_pages": [
      {
        "page_id": "9a78cd0b-cc2b-4c46-bf73-e807ed71189c",
        "portion_count": 3
      }
    ]
  },
  "expect": {
    "page_id": "9a78cd0b-cc2b-4c46-bf73-e807ed71189c",
    "screen": "finished",
    "finished": true,
    "instead_screen_kind": "choices"
  }
}
~~~

### Регрессия жизненного цикла VN-порции в C++

Тесты вызывают `Session`, `PlayerEngine` и `GameScreen` с небольшой
синтетической книгой и подменным рендерером. Дисплей, SDL и скачанные книги
для этих тестов не требуются. Укажите новый абсолютный каталог сборки вне
рабочего дерева. Каждый сценарий оставляет книгу и сохранения в своём
подкаталоге сборки.

```bash
build_dir=$(mktemp -d /tmp/nlb-portion.XXXXXXXX)
cmake -S . -B "$build_dir" -DNLB_BUILD_TESTS=ON -DNLB_BUILD_APPS=OFF
cmake --build "$build_dir" --target nlb_save_portion_test
ctest --test-dir "$build_dir" --output-on-failure -R '^save_portion\.'
```

### Постоянный парный набор Wolfman D1–D5

Набор для Linux запускает штатный `run_route.py` в обоих движках и
использует закреплённые версии книги, экспорта и базовой темы. Подготовьте
собранный `nlb_sdl`, INSTEAD 3.5.2, привычные зависимости для Xvfb и
Linux Python с `pidfd_open`/`pidfd_send_signal` и `dbus-run-session`. Передайте канонические
пути и новые каталоги результатов с существующим родителем вне checkout
и игровых данных. Каждый движок получает свой Xvfb, профиль и D-Bus-сессию
с отдельным абстрактным UNIX-сокетом.

```bash
python3 tests/differential/check_wolfman_paired_save_load.py \
  --check --output /tmp/wolfman-paired-check

python3 tests/differential/check_wolfman_paired_save_load.py \
  --player /path/to/build/nlb_sdl --instead-binary /path/to/sdl-instead \
  --book /path/to/test-data/wolfman \
  --game /path/to/test-data/instead-am_i_a_monster_vn \
  --theme /path/to/test-data/instead-am_i_a_monster_vn/themes/default \
  --base-theme /path/to/test-data/instead/themes/default \
  --output /tmp/wolfman-paired-run
```

Реестр связывает фазы через базовые состояния и нативные слоты.
Перенос возможен только после успешного семантического вердикта фазы
записи. В чистой фазе D1 проверяются действительное `autosave = 0` и
отсутствие записей сохранения. Отрицательный D5a принимает только
конкретный отказ пустого слота и неизменный титул. Любая другая ошибка,
тайм-аут или блокировка обязательной фазы дают ненулевой код набора.
Для SDL первичный журнал подтверждает отказ `menu:1`. Для INSTEAD
набор сверяет идентификатор и SHA-256 маршрута, профиль, отчёт, progress и
stdout шага `load-missing`. `x11-input.jsonl` фиксирует поиск окна по PID,
фокусировку и успешные `keydown` и `keyup` для F9. Это подтверждает
отправку через X11. Получение и обработка F9 самой игрой в отрицательном
сценарии недоступны наблюдению, что в отчёте обозначено как
`game_delivery: unobserved`. Отдельно проверяются отсутствие свежей
записи `load`, отсутствие слота и неизменность наблюдаемого титула.

Сверка выполняется по первичным SDL JSONL и INSTEAD TSV, включая проверку
команды слота, видимого экрана, порции, текста, фона и шести переменных.
В SDL отдельно проверяются `finished`, варианты модели и версия 1 слота
с `vn.screen` и `vn.portion`. Терминальный интерфейс сопоставляется по
правилам PR #62, пустой `rendered` при записи INSTEAD — по контракту
issue #69. Штатное сравнение запускается после двух успешных строгих
раннеров. Пиксельные метрики остаются advisory.
В новом изолированном overlay набор проверяет точный заголовок TSV,
полноту строк и непрерывный `seq` от 1. Штатное чтение трассы по
контракту issue #69 сохраняет требование строгого возрастания `seq`.

Соответствие семействам 315 проверок независимой приёмки
PR #78. Числа в средней колонке относятся к прежнему отчёту, проверки
нового набора могут объединять несколько утверждений в одну сверку.

| Приёмка | Старых проверок | Постоянные фазы и доказательства |
|---|---:|---|
| D1 | 32 | `baseline`, `corpse-baseline`. Абсолютные состояния, шесть переменных, порядок вариантов, парная сверка и чистый профиль без autosave. |
| D2 | 52 | `cycles`. Нативные команды и три возврата в A. Контрольные точки до и после каждого перехода совпадают с базовым прохождением и вторым движком. |
| D3 и D4 A0 | 26 | `a0-write`, `a0-restart`. Команды, состояние A, чтение в новом процессе, дальнейшие варианты и B. Размер и SHA-256 исходника и копии совпадают. |
| D4 A1 | 38 | `a1-roundtrip`, `a1-restart`. Последняя текстовая порция остаётся `page`, затем открываются `choices` и выполняется выбор врача. |
| D4 B2 | 38 | `b2-roundtrip`, `b2-restart`. Порция 2/4, затем 3/4 и страница 5. |
| D4 B3 | 29 | `b3-roundtrip`, `b3-restart`. Порция 3/4 с непосредственным переходом на страницу 5 после восстановления. |
| D5a | 6 | `missing-slot`. Точный отказ SDL. В INSTEAD подтверждённая отправка F9 через X11, ожидаемая диагностика шага и отсутствие свежей команды загрузки. У обоих движков титул неизменен и слот отсутствует. |
| D5b | 10 | `resave`. Происхождение исходника, чтение A, новая запись и состояние A. Хеш результата измеряется после записи. Хеш копии до перезаписи не наблюдается. |
| D5c | 59 | `choices-live`, `choices-restart-doctor`, `choices-restart-corpse`. Экран сразу после операций, порядок вариантов, одинаковые копии слота и две прямые сюжетные ветви в разных процессах. |
| D5d | 25 | `ending`. Запись чтения на 0/3, первый терминальный экран, загрузка текста и повторный выход на терминальный экран 2/3. |

`save-load-summary.json` атомарно обновляется после каждой фазы.
Сохраняются сгенерированный маршрут, отчёты обоих движков, stdout/stderr,
коды выхода, хеши слотов, команды и подтверждённые состояния. Если
полный TSV не собран, остаток первичной трассы из overlay сохраняется в
`instead-state.incomplete.tsv`. Linux-наблюдатель завершает и дожидается
только собственных потомков, включая отдельные сессии. Сводка сохраняет
тайм-аут и отдельно отмечает потомков, которые пережили ведущий процесс.
Отмена координатора через `SIGINT` или `SIGTERM` передаётся всем активным
наблюдателям. Координатор дожидается их выхода, сохраняет частичные
результаты активной фазы и завершает набор с кодом 130 или 143
соответственно. Unit-тесты проверяют обе отмены одновременно для двух
деревьев процессов и исключение после запуска игры.
Сборка, CTest, однодвижковые проверки и 22 сюжетных маршрута запускаются отдельно.

В CI матрица использует общий бинарник SDL, а INSTEAD 3.5.2 собирается
в отдельный префикс job из принятого исходника. Архив сверяется по SHA-512
из `tools/cloud/dependencies.lock`. Перед запуском проверяются пины и
рекурсивные подмодули, SHA-256 плеера, версия и линковка INSTEAD, Pillow,
pidfd, X11 и D-Bus. Координатор запускается один раз с установленным
лимитом фазы 420 с, внешним лимитом 40 минут и лимитом job 50 минут.

Обёртка `ci/xvfb-run-transport.sh` ставится как `xvfb-run` первой в `PATH` только для матрицы и её
предварительной проверки. Она сохраняет потоки через FD 8 и 9 перед вызовом
системного `xvfb-run` по абсолютному пути, восстанавливает их и закрывает
служебные FD перед запуском игры. Это сохраняет строгий stderr D5a при
пакетном `2>&1` в Ubuntu. В D5a каталог трассировки `xdotool` добавляется
перед этим `PATH`. Предварительная проверка использует тот же `run_command`,
проверяет живые X11 и D-Bus, точные байты обоих потоков, exit 37 и очистку
потомков. Любое расхождение останавливает запуск координатора.
`launch/environment.log` содержит путь, версию пакета и SHA-256 системного
скрипта и SHA-256 обёртки. Первичные файлы проверки в `launch/xvfb-transport/`
пакуются и при раннем отказе, а успешный пакет проверяется по ним повторно.

`ci/save_load_results.py` создаёт разрешённый перечень файлов по `build_phases()`.
Нативные слоты копируются в `phases/<фаза>/slots/<движок>/`, который доступен
для выгрузки без скрытых каталогов. Полные профили и игровой overlay
исключены из пакета. При незавершённом прогоне в пакет попадают имеющиеся
логи и частичная трасса. `save_load` и `report` проверяют пакет одним
валидатором, включая исходные логи, хеши, граф слотов, runner SHA и контракт
D5a. Манифест привязывает результаты к `run_id`, `run_attempt`, SHA checkout,
пинам и SHA-256 SDL. Для локальной проверки после утверждённого Start skill
можно использовать те же `ci/run_save_load.sh` и `ci/save_load_results.py`
с хешем из локального build-manifest и явными локальными `GITHUB_RUN_ID`
и `GITHUB_RUN_ATTEMPT`. Готовую матрицу и первичные журналы прикладывают
отдельно от рабочей ветки по AGENTS.md.

[Первичная приёмка и соответствие проверок](https://github.com/Antokolos/NLBNavigator/tree/66c53be3a60571fc5068c0c7f230a8b95ee4dd0f).

### Изоляция сюжетного прогона INSTEAD под Linux (#80)

Локальный запуск без общего X11-дисплея использует тот же наблюдатель, что
парная проверка сохранений. Добавьте к команде INSTEAD
`--isolated-x11 --timeout 360` и укажите новый каталог `--output`.
Наблюдатель запускает собственные Xvfb 1920×1080×24 с `-noreset` и D-Bus,
передаёт отмену, ждёт завершения дерева и сохраняет исходы в `isolation/`.
Этот режим требует Linux с subreaper/pidfd, `xvfb-run` и `dbus-run-session`.
При запуске снаружи отдельного Xvfb нужен дисплей без другого оконного
менеджера. Раннер использует `xprop` из `x11-utils`.

Как в SDL-прогоне, анимация смены сцены INSTEAD отключена в новом
тестовом профиле. Это убирает интервал, в котором Lua уже сообщила
о переходе, а обработчик INSTEAD ещё пропускает ввод. Игровые данные
и сохраняемое состояние остаются прежними.

Linux-раннер запускает Openbox с отдельным профилем. У SDL-окна INSTEAD
отключены декорации и рамка, клиентское разрешение сохраняется. Раннер
проверяет владение окном по PID, область захвата относительно root и
результат фокусировки. ImageMagick и Pillow используют PNG-уровень 1 без
потери пикселей. Пределы захвата остались 5 секунд для `import` и 7 секунд
для вызова из Python. После `advance` следующий щелчок ждёт сцены Lua
предыдущего. Обычная клавиша отпускается после сцены от нажатия
или при отказе, чтобы пара keydown/keyup не сливалась в очереди INSTEAD.
Тестовый Lua-адаптер отдельно публикует окончание VN-отрисовки.
Раннер перед вводом и кадром ждёт отметку для текущей сцены. Клики
и проверка семантического TSV работают независимо от этого сигнала.
Для `advance_until` сохранено существующее поведение.

При ошибке сверяйте фазу и шаг в `failure.jsonl`, команды, раздельный вывод
и длительности в `x11-diagnostics.jsonl`, последнюю сырую трассу
`instead-state.tsv`, отметки `instead-readiness.tsv` и промежуточный
`progress.json`. В `isolation/process.json`
указаны исходы наблюдателя и дочерних процессов. [Диагностика #80](https://github.com/Antokolos/NLBNavigator/issues/80).
