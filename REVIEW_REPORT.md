# Issue #28 · P2‑02 · page16 → page23

**Вывод.** В обеих архивных трассах атрибутируется выбранное ребро возврата `return:3792ac23-4da9-4539-a393-95780a98771a:8c641e8f-9d6b-4d0d-8551-1092f4fe3808`. Ключ атрибуции — исходная page16, подпись «Направо», команда выбора и уникальная связь подписи с родительским UUID ссылки в закреплённой книжной структуре и RU-экспорте. Следующее ребро `enter:f293bb53-86f5-4600-ac29-3b60e8da760e` единственно в модели этого действия. Архивные журналы показывают результат всей цепочки. Фактическое выполнение автоматического входа как отдельное событие подтвердил бы журнал успешных переходов. [SDL](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/catalog-runtime/wolfman-forest-wolfiness-two-right/nlbnavigator/state-log.jsonl/part-003.txt#L27-L28) · [INSTEAD](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/catalog-runtime/wolfman-forest-wolfiness-two-right/instead/instead-state.tsv#L347-L356)

## Основание и выбранная пара

Роль — Тестировщик NLBNavigator v2. Полностью прочитаны `AGENTS.md`, `CLAUDE.md` и Handoff P2‑01. Удалённый `main` и чистый checkout совпали на `6320d47c3ba55ffb7250af7ae80efd2c15a99871`. Принятая матрица — `c3c6fc9aa996971fc3c9713d79fec053d70ed977`. Контекст приёмки P2‑01 — `b29f8e4e0203a7a79aa231240bda1127b7bc82c8`. Первичный парный архив PR84 — `300cc5a4b0598757420a156e2c964ee87f2ab18b`, фактический SDL HEAD — `7c67fc5cd3c2befbbde1be1018539bd39bed5849`. Выбранный маршрут, раннер, адаптер INSTEAD и `Source/**` совпадают с базой по Git. Хеши маршрута и раннера сверены с обоими архивными отчётами. [Правила](https://github.com/Antokolos/NLBNavigator/blob/6320d47c3ba55ffb7250af7ae80efd2c15a99871/AGENTS.md) · [CLAUDE.md](https://github.com/Antokolos/NLBNavigator/blob/6320d47c3ba55ffb7250af7ae80efd2c15a99871/CLAUDE.md) · [Handoff P2‑01](https://github.com/Antokolos/NLBNavigator/blob/b29f8e4e0203a7a79aa231240bda1127b7bc82c8/HANDOFF.md) · [Метаданные архива](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/metadata.json)

Закреплены книга `888b4b7a7a564693274f53341728ee9f3b4c2879`, RU-экспорт INSTEAD `0db8d2c611faa596987baaf041763ef6c9282484` и базовая тема `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e`. Закреплённая версия книги определяет структурные ID. Lua-экспорт показывает привязку того же выбора и автоматического входа к исполняемым функциям INSTEAD. [Книга](https://github.com/nlbproject/wolfman/tree/888b4b7a7a564693274f53341728ee9f3b4c2879) · [Экспорт](https://github.com/nlbproject/instead-am_i_a_monster_vn/blob/0db8d2c611faa596987baaf041763ef6c9282484/module_ru.lua) · [Тема](https://github.com/instead-hub/instead/tree/1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e)

Выбран архивный случай `pr84/wolfman-forest-wolfiness-two-right`, шаг `forest-page-16-right-to-page23`. Исходная page16 — `3792ac23-4da9-4539-a393-95780a98771a`. Конечная page23 — `e10b657b-d06c-4b34-be66-a7322266755c`. В восстановленном `page-pairs.json` это одна из восьми наблюдаемых пар с пустым `structural_candidate_edges`. Участок занимает одно действие выбора и содержит отличимые подписи в обоих движках. Он позволяет проверить атрибуцию возврата по команде и увидеть предел наблюдаемости автоматического входа. [Запись матрицы](https://github.com/Antokolos/NLBNavigator/blob/c3c6fc9aa996971fc3c9713d79fec053d70ed977/parts/page-pairs.json/part-002.txt#L2587-L2589) · [Определение шага](https://github.com/Antokolos/NLBNavigator/blob/6320d47c3ba55ffb7250af7ae80efd2c15a99871/tests/differential/routes/wolfman-forest-wolfiness-two-right.json#L843)

## Первичные записи

Во всех приведённых строках шесть отслеживаемых переменных постоянны. `wolfiness=2`, `hp=3`, `barExit=true`, `forestExit=false`, `wolvesTalk=false`, `guardDone=false`. Из этого следует совпадение снимков по данному набору переменных. Возможные промежуточные изменения за пределами снимков оцениваются отдельно по книге и коду. [Машиночитаемая сверка](observations.json)

### SDL

| index | UUID | Событие и состояние |
| ---: | --- | --- |
| 122 | page16 | `settle:2000`, экран `choices` |
| 123 | page16 | Последний снимок перед выбором, `shot:…26-forest-page-16-choices.png`. `model.choices` содержит доступные `0=Налево` и `1=Направо` |
| 124 | page23 | `clickchoice:1`, `ok=true`. Первый снимок конечной страницы с экраном `page`. Между 123 и 124 записей нет |
| 125 | page23 | `settle:2500`, контрольный снимок той же страницы |

Сопутствующий журнал SDL выводит «Ваш выбор: 2. Направо» и дальше page23, используя нумерацию интерфейса с единицы. По завершении `choose()` вызывается `settle(false)`. `state-log` снимается после команды, поэтому промежуточный контейнер `WolvesDlg` в этом интервале не появляется. Команда и доступная подпись идентифицируют возврат по правилу ниже. [SDL index 122–125](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/catalog-runtime/wolfman-forest-wolfiness-two-right/nlbnavigator/state-log.jsonl/part-003.txt#L26-L29) · [Playthrough](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/catalog-runtime/wolfman-forest-wolfiness-two-right/nlbnavigator/playthrough.log#L206-L224) · [Код выбора](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/Source/NLBReader/Private/nlb/domain/PlayerEngine.cpp#L181-L194) · [Формат state-log](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/docs/state-log.md#L12-L16)

### INSTEAD

| seq | UUID | Вид записи | Команда или событие |
| ---: | --- | --- | --- |
| 346 | page16 | `fmt` | `click`, форматирование двух вариантов |
| 347 | page16 | `scene` | Последняя исходная сцена. `<a:act 01>Налево</a>`, `<a:act 02>Направо</a>` |
| 348–353 | page16 | `fmt`, `event`, `inventory` | Два блока `way`, `way`, `inv`. Последняя исходная запись любого вида — `353` |
| 354 | page23 | `fmt` | `act`. Первая строка на конечной странице, уже с текстом «Вы повернули направо…» |
| 355 | page23 | `scene` | `act 02`. Первая конечная семантическая сцена, соответствует ссылке в `347` |
| 356 | page23 | `fmt` | `way`, конечная страница сохраняется |

`room_id` исходной сцены имеет суффикс `_choices`, при этом `page_id` остаётся page16 до seq 353. На seq 354 и 355 `page_id` и `room_id` уже соответствуют page23. `fmt act` фиксирует результат форматирования. `scene act 02` пишется после вызова исходного `iface.cmd` и сохраняет точную команду. Записи `way/inv` до выбора относятся к той же page16. Контейнер `WolvesDlg` отдельной строкой не представлен. [TSV seq 346–356](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/catalog-runtime/wolfman-forest-wolfiness-two-right/instead/instead-state.tsv#L347-L357) · [Сбор `fmt` и `scene`](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/tests/differential/instead_trace.lua#L219-L248)

## Цепочка по книге и правило атрибуции

| Шаг | Тип и ID | Источник → цель | Условие и основание |
| --- | --- | --- | --- |
| 1 | Возврат `use_mpl`, `return:3792ac23-4da9-4539-a393-95780a98771a:8c641e8f-9d6b-4d0d-8551-1092f4fe3808` | `3792ac23-4da9-4539-a393-95780a98771a` → `f293bb53-86f5-4600-ac29-3b60e8da760e` (`WolvesDlg`) | `use_mpl=true`. Команда выбирает «Направо», заимствованный UUID `8c641e8f-9d6b-4d0d-8551-1092f4fe3808`. У этой копии возврата нет guard. [use_mpl](https://github.com/nlbproject/wolfman/blob/888b4b7a7a564693274f53341728ee9f3b4c2879/pages/5ce20904-0ac9-422b-b8c6-ad6dbc89d981/module/pages/8bee9a84-d4f6-4ccd-857e-873bd07eb922/module/pages/3792ac23-4da9-4539-a393-95780a98771a/use_mpl) · [Родительский target](https://github.com/nlbproject/wolfman/blob/888b4b7a7a564693274f53341728ee9f3b4c2879/pages/5ce20904-0ac9-422b-b8c6-ad6dbc89d981/module/pages/8bee9a84-d4f6-4ccd-857e-873bd07eb922/links/8c641e8f-9d6b-4d0d-8551-1092f4fe3808/target) · [Lua Return](https://github.com/nlbproject/instead-am_i_a_monster_vn/blob/0db8d2c611faa596987baaf041763ef6c9282484/module_ru.lua#L2868-L2873) |
| 2 | Автоматический вход, `enter:f293bb53-86f5-4600-ac29-3b60e8da760e` | `f293bb53-86f5-4600-ac29-3b60e8da760e` → `e10b657b-d06c-4b34-be66-a7322266755c` | `autotrav=true`, `module/startpoint` указывает на page23, `modcnsid` отсутствует. Lua-функция `autos` вызывает `nlbwalk` под `if (true)`. [autotrav](https://github.com/nlbproject/wolfman/blob/888b4b7a7a564693274f53341728ee9f3b4c2879/pages/5ce20904-0ac9-422b-b8c6-ad6dbc89d981/module/pages/f293bb53-86f5-4600-ac29-3b60e8da760e/autotrav) · [startpoint](https://github.com/nlbproject/wolfman/blob/888b4b7a7a564693274f53341728ee9f3b4c2879/pages/5ce20904-0ac9-422b-b8c6-ad6dbc89d981/module/pages/f293bb53-86f5-4600-ac29-3b60e8da760e/module/startpoint) · [Lua autos](https://github.com/nlbproject/instead-am_i_a_monster_vn/blob/0db8d2c611faa596987baaf041763ef6c9282484/module_ru.lua#L3484-L3493) |

Практическое правило атрибуции шага 1. Взять UUID исходного экрана и сопоставить зарегистрированный выбор с единственной доступной подписью на этом экране. Для SDL нулевой индекс из `clickchoice:1` ссылается на `model.choices[1]` записи 123. Для INSTEAD номер из `act 02` ссылается на `<a:act 02>Направо</a>` записи 347. Затем разрешить подпись по `use_mpl` и родительскому `lnkorder`. У page16 есть ровно два синтетических возврата. «Налево» ведёт на page18 `67573c54-0976-4a54-a3c9-f70696f5feae`. «Направо» единственным образом задаёт возврат на `WolvesDlg`. В опубликованном Lua эти варианты также представлены раздельными функциями `act`. Правило атрибутирует выбранный возврат, хотя его промежуточная цель скрыта между снимками. Пустое `attributed` у пары в принятой матрице ожидаемо при сопоставлении только по непосредственной наблюдаемой цели. [Порядок ссылок](https://github.com/nlbproject/wolfman/blob/888b4b7a7a564693274f53341728ee9f3b4c2879/pages/5ce20904-0ac9-422b-b8c6-ad6dbc89d981/module/pages/8bee9a84-d4f6-4ccd-857e-873bd07eb922/lnkorder) · [Lua меню](https://github.com/nlbproject/instead-am_i_a_monster_vn/blob/0db8d2c611faa596987baaf041763ef6c9282484/module_ru.lua#L2841-L2873) · [Построение возврата в SDL](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/Source/NLBReader/Private/nlb/domain/PlayerEngine.cpp#L414-L435) · [Наблюдения](observations.json)

У page16 отсутствуют собственные ссылки и модификации. При `use_mpl=true` SDL создаёт возвраты с целями родительских ссылок. Для данной копии отдельного `constrid` нет, модульный guard родительской нативной ссылки `!forestExit` в копию возврата не наследуется. В экспорте пункт безусловно добавляется в меню. Из `WolvesDlg` при этом действии доступен один вход с флагом auto, без guard и с указанной начальной страницей. Нативные выходы контейнера требуют выбора и в этом интервале второго выбора нет. Таким образом, для закреплённой структуры и зарегистрированного действия существует одна двухшаговая цепочка. UUID контейнера, момент прохождения авто-ребра и его отдельный ID остаются структурным выводом. [Вход и возврат SDL](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/Source/NLBReader/Private/nlb/domain/PlayerEngine.cpp#L399-L436) · [Выполнение auto](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/Source/NLBReader/Private/nlb/domain/PlayerEngine.cpp#L730-L735) · [Lua Return и меню](https://github.com/nlbproject/instead-am_i_a_monster_vn/blob/0db8d2c611faa596987baaf041763ef6c9282484/module_ru.lua#L2841-L2873) · [Lua autos](https://github.com/nlbproject/instead-am_i_a_monster_vn/blob/0db8d2c611faa596987baaf041763ef6c9282484/module_ru.lua#L3484-L3493)

## Один критерий для Разработчика

**При выборе «Направо» на page16 в каждом движке зарегистрировать ровно одно событие успешного входа `enter:f293bb53-86f5-4600-ac29-3b60e8da760e` от `f293bb53-86f5-4600-ac29-3b60e8da760e` к `e10b657b-d06c-4b34-be66-a7322266755c`, привязанное к тому же действию выбора и записанное до снимка его результата.** Событие означает состоявшийся переход. Тест сверяет ID, источник, цель, причину и причинную связь с выбором, поэтому конечный снимок без события входа этот критерий сам по себе не удовлетворит. Пример минимальной записи в нормализованном диагностическом представлении SDL.

```json
{
  "event": "edge_followed",
  "input_ref": "sdl:index:124",
  "edge_id": "enter:f293bb53-86f5-4600-ac29-3b60e8da760e",
  "source_page": "f293bb53-86f5-4600-ac29-3b60e8da760e",
  "target_page": "e10b657b-d06c-4b34-be66-a7322266755c",
  "trigger": "auto"
}
```

В INSTEAD эквивалентный `input_ref` — идентификатор команды, чей опубликованный снимок имеет `seq=355`. Пример выше задаёт критерий проверки для будущего согласования. Он не является извлечённой строкой архива.

## Целостность и передача

Восстановлены две разрезанные записи: `page-pairs.json` из шести частей в принятой матрице и `state-log.jsonl` из трёх частей PR84 в порядке индексов архивов. Для каждой части сверены RAW SHA‑256 с манифестом и длина с `git cat-file -s`. Размеры трёх SDL-частей и TSV дополнительно совпали с GitHub API. У старого SDL-индекса целевой размер отдельно не записан. Подтверждённая сумма размеров частей составляет 791 113 байт, SHA‑256 восстановленного файла — `c48d049e684334bd1422a2732ce58b7ab0afa7a269c74fbccece68552c7ffa54`. Для INSTEAD TSV сверено 135 841 байт, SHA‑256 — `1d63e974529bc69143290ff9dcfb69e6eaa7ebc4a49dc881441f2ae6d42b04e9`. Все выдержки скопированы побайтно. [Индекс PR84](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/large-text-parts/index.json) · [Манифест PR84](https://github.com/Antokolos/NLBNavigator/blob/300cc5a4b0598757420a156e2c964ee87f2ab18b/SHA256SUMS.txt) · [Индекс матрицы](https://github.com/Antokolos/NLBNavigator/blob/c3c6fc9aa996971fc3c9713d79fec053d70ed977/SPLIT_FILES.json) · [Целостность](integrity.json) · [Размеры](source-sizes.tsv)

**Handoff.** Локальный пакет готов к независимому ревью P2‑02. В нём первичные выдержки и ссылки на исходные архивы. Отдельное согласование Владельцем позволяет передать этот пакет через новую evidence-ветку. [Handoff](HANDOFF.md)
