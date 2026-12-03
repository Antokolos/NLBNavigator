# Tester PR #82 · INSTEAD создаёт окно, которое остаётся IsUnMapped

**Черновик для Разработчика.** Воспроизведено дважды на точном
`618c1f30d54d77b75d9b6710dbc0be0ac094e376`, новый холодный профиль Tester в Debian trixie amd64.
Doctor и SDL-половина opening проходят.

## Воспроизведение

1. В чистой Bash-сессии указать отдельный checkout точного HEAD, свежий
   префикс, отдельный каталог запусков и `NLB_CLOUD_RECIPE_REF`.
2. Выполнить `bash tools/cloud/setup.sh --profile tester` и подготовить
   новую сборку через `build.sh`.
3. Выполнить `bash tools/cloud/smoke.sh <build>/nlb_sdl`. Повторный вызов
   штатно выделяет отдельный каталог.

Ожидалось видимое окно INSTEAD и строгие коды 0/0/0 у парного opening.
Фактически обе попытки дали 1/0, компаратор пропущен. Openbox подтвердил
EWMH, поиск `xdotool search --onlyvisible --pid <PID>` завершился на
`window_discovery` до первого шага. Диагностический read-only снимок
X11 показал корректный `_NET_WM_PID` и `Map State: IsUnMapped`.
При очистке игра собрана с `-9`. Первопричина отсутствия отображения окна
и связь с историческим issue #80 не установлены.

[Первый отказ](runs/task.Fyyo5cxp/instead/failure.jsonl) · [Первый X11-наблюдатель](runs/task.Fyyo5cxp/instead/x11-diagnostics.jsonl) ·
[Второй отказ](runs/task.8M4vLcmH/instead/failure.jsonl) · [Свойства окна](runs/window-properties.Unq1yeKZ/window-tree.log) ·
[Команды и коды](logs/commands.jsonl).
