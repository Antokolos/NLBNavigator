# PR #82 · A/B-локализация окна INSTEAD в Tester

**Штатный отказ воспроизводится.** Проба `-software` исключила GLX/Mesa из live
maps, но окно всё равно осталось `IsUnMapped` внутри `SDL_CreateWindow`.
X11 сервер получил `MapWindow` от игры и доставил `MapRequest` клиенту Openbox.
В журнале до очистки отсутствуют отображение этого окна Openbox и `MapNotify`
для игрового окна. Блокер локализован до завершения mapping и до выбора renderer.

Роль Тестировщик, точный `618c1f30d54d77b75d9b6710dbc0be0ac094e376`, main
`b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. Регламенты AGENTS.md и CLAUDE.md
и `TESTER_AB.md` прочитаны полностью. Использован прежний отказавший контейнер,
тот же холодный префикс и исходный `nlb_sdl`. SHA-256 плеера
`069d23eaea2b69c13fb5861f859bd3ba482187e4aecc34892d1c0481251e5e19` совпал с прошлой приёмкой.
Ключ префикса и все записи его инвентаря совпали с предыдущим холодным Setup.
[Draft PR #82](https://github.com/Antokolos/NLBNavigator/pull/82) ·
[Протокол](references/TESTER_AB.md) ·
[Первая приёмка](https://github.com/Antokolos/NLBNavigator/blob/cdee6fe38d32ce79fcc17a4553ace0d0dfff7991/REVIEW_REPORT.md) ·
[Идентичность префикса](logs/current-prefix-inventory.log).

## Исходы

| Проверка | Exit | Последняя стадия | Наблюдение |
|---|---:|---|---|
| A0 · штатный smoke | 1 | window_discovery | INSTEAD 1, SDL 0 и семь шагов, компаратор пропущен · [коды](a0/runs/task.6sAkvR05/exit-codes.tsv) |
| A · default | 1 | window_discovery | 0x6, Visual 0x1f2, IsUnMapped · [лог](a-default.DFWKlBSz/runs/probe-default.OGUdI6yN/game/session.log) |
| B · software-flag | 1 | window_discovery | 0x4, Visual 0x22, IsUnMapped · [лог](b-flag.sr77kEID/runs/probe-software-flag.UOktJZN3/game/session.log) |
| software-hint | 1 | window_discovery | 0x6, Visual 0x1f2, IsUnMapped · [лог](h-hint.kg6SosYf/runs/probe-software-hint.NWMEf6p5/game/session.log) |
| stack-default | 1 | render_ready | 0x6, Visual 0x1f2, IsViewable · [лог](stack.oM3w28h7/runs/probe-stack-default.IX7OCtwN/game/session.log) |
| C · старый профиль | 1 | window_discovery | Visual 0x1f2, IsUnMapped · [лог](control.UAm4F12w/runs/control/game/session.log) |
| default + X11 RECORD | 1 | window_discovery | 0x6, Visual 0x1f2, IsUnMapped · [лог](wire-default.9ecUVcJ6/runs/probe-default.ZNJydSW1/game/session.log) |

Сначала выполнен A0 без preload или SDL/GL-настроек. Затем пробы A, B и hint
в отдельных чистых оболочках, новых каталогах `runs` и `logs` и частных
HOME/XDG/TMPDIR. Предоставленные три файла сверены по SHA-256. A и B совпали
по exit, стадии и отсутствию возврата `SDL_CreateWindow`, поэтому B → A не
потребовался. `software-hint` передал hint, однако до создания renderer дело
не дошло. Отчёт SDL A0 содержал `ok=true`, `errors=[]`.
[SDL A0](a0/runs/task.6sAkvR05/nlbnavigator/route-report.json) · [Отказ A0](a0/runs/task.6sAkvR05/instead/failure.jsonl) ·
[Команды и длительности проб](logs/attempts.jsonl) · [Параметры и результаты](metadata.json).

| Live-снимок | SDL2 | GLX/Mesa из `/proc/<PID>/maps` |
|---|---|---|
| A | 2.32.4 | libGLX, libGLX_mesa, libgallium |
| B · software-flag | 2.32.4 | Эти библиотеки в снимках отсутствуют |
| software-hint | 2.32.4 | libGLX, libGLX_mesa, libgallium |
| C · старый профиль | 2.32.4 | libGLX, libGLX_mesa, libgallium |

В A, B и hint сохранены полные `maps` ещё до возврата из `SDL_CreateWindow`.
Visual в B изменился с `0x1f2` на `0x22`. Видимость и стадия отказа совпали.
Контроль C активировал `/workspace/nlb-environment/activate.sh` и использовал
его INSTEAD с байтовым идентификатором в журнале. Checkout, раннер, тайм-аут,
книга и тема оставлены теми же. C также остановился на обнаружении окна.
[Maps A](a-default.DFWKlBSz/logs/maps-14-create-pending.txt) · [Maps B](b-flag.sr77kEID/logs/maps-14-create-pending.txt) · [Maps hint](h-hint.kg6SosYf/logs/maps-14-create-pending.txt) ·
[Maps C](control.UAm4F12w/logs/maps-13-started.txt) · [Команда C](control.UAm4F12w/runs/control/route.command).

## Mapping и стек

Дополнительный X11 RECORD в своём Xvfb ограничен запросами и событиями оконного
протокола. Доказано для окна игры `0xa00006` и клиента INSTEAD
`0xa00000`.

1. Сервер зарегистрировал `MapWindow` opcode 8.
2. Сервер зарегистрировал доставку `MapRequest` type 20 клиенту `0x200000`.
   Это Openbox, подтверждённый EWMH через его окно `0x20011f` и имя Openbox.
3. В захвате для окна игры отсутствуют завершающий `MapWindow` от клиента
   Openbox и `MapNotify` type 19. Повторные снимки `xwininfo` показывают
   `IsUnMapped`. Серверная доставка MapRequest ещё не устанавливает, что
   Openbox обработал его в своём цикле событий. После доставки запросов
   видны последующие запросы Openbox на создание собственных окон.

[Пакеты X11](wire-default.9ecUVcJ6/logs/x11-wire.log) · [EWMH, PID и видимость](wire-default.9ecUVcJ6/logs/observer.jsonl).
Первая компоновка диагностического наблюдателя дала `1` из-за отсутствия
неверсионированного `libX11.so`. Следующая использовала имевшийся `libX11.so.6`
и прошла с `0`. Пакеты не устанавливались.
[Ошибка линкера](wire-default.4ruHdsB9/logs/record-compile.log) · [Команда повтора](wire-default.9ecUVcJ6/logs/record-compile.command).

`stack-default` зарегистрировал `poll → xcb_wait_for_event → XIfEvent → SDL_CreateWindow`.
В этой инструментированной попытке CreateWindow вернулся. Пассивный
X11-наблюдатель увидел `ReparentNotify` игрового окна `0x600006` под рамку
Openbox `0x200173` и `MapNotify` этой рамки. Окно игры стало `IsViewable`.
Пассивный журнал root не устанавливает доставку `MapNotify` самой игре.
Создался OpenGL renderer и зарегистрирован возврат `SDL_RenderPresent`. Затем строгий раннер
остановился на `render_ready` для `title`, `seq=0`. Этот прогон имеет exit 1 и
другой симптом. Он показывает чувствительность наблюдаемой стадии к
инструментации, но исходную причину поведения Openbox не устанавливает.
[Срез стека](logs/stack-xifevent-excerpt.txt) · [Стек, первая часть](stack.oM3w28h7/runs/probe-stack-default.IX7OCtwN/poll-stack.txt.part-001.txt) ·
[Порядок объединения](PARTS.json) · [Пассивные X11-события](stack.oM3w28h7/logs/x11-passive-events.log) ·
[Отказ render_ready](stack.oM3w28h7/runs/probe-stack-default.IX7OCtwN/game/failure.jsonl).

## Передача

В зафиксированном отказе `-software` не устранил блокировку. Причина того,
почему доставленный MapRequest не завершился отображением окна, остаётся
за Разработчиком. Сверены clean/reaping штатных наблюдателей. Код, раннер,
CI, pins и настройки использованы в исходном виде. Отсутствующий отчёт
INSTEAD/компаратора относится к остановке до первого шага соответствующих
прогонов. Одиночный результат диагностики не равен функциональной приёмке.
Первичные файлы и ошибки сохранены, в метаданные публикации не включён
локальный boot ID, захват окружения ограничен указанными SDL/GL полями.
[Контрольные суммы](SHA256SUMS.txt).

> Handoff. Тестировщик, Draft PR #82 `618c1f30d54d77b75d9b6710dbc0be0ac094e376`.
> Передай Разработчику A0, карты A/B, control C, X11 RECORD и stack-default.
> Обсуди с Ревьюером обработку MapRequest Openbox и отдельный отказ render_ready.
> При согласованном кандидате критерий — два неинструментированных opening
> 0/0/0 и семь успешных шагов. Для новых прогонов сохраняй первичные данные
> в отдельных evidence-ветках по AGENTS.md. Ready, merge и публикация среды
> остаются решением Владельца.
