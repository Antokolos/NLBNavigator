# A/B-проверка готовности Openbox в отказавшем Tester

Используйте тот же контейнер, холодный префикс, пины и checkout `618c1f30d54d77b75d9b6710dbc0be0ac094e376`. Прочитайте `AGENTS.md` и `CLAUDE.md`. Скопируйте каталог `diagnostic/` из этой evidence-ветки в новый канонический scratch под `/workspace`. Ниже `D` указывает на скопированный `diagnostic`, `R` — точный чистый checkout, `P` — холодный префикс Tester, а `O` — отдельный новый приватный run-root под `/workspace`. Сверьте хеши скриптов с `SHA256SUMS.txt`. [Исходный отказ Tester](https://github.com/Antokolos/NLBNavigator/blob/2a82334a38bc2fbd6cc64430b162e3c7c5e2e6ec/REVIEW_REPORT.md)

1. Выполните **A → B**, по одному запуску на вариант. A сохраняет штатную последовательность после EWMH. В B есть ровно одно дополнительное ожидание `0,75` с между EWMH и `Popen` игры. Оба используют одну диагностическую копию по одному и тому же diff. Штатные `--isolated-x11`, Xvfb, Openbox, D-Bus, `--onlyvisible` и тайм-ауты сохраняются. Каждый запуск сам создаёт новый профиль, исходные каталоги используются только для чтения.

   ```bash
   unset NLB_DIAG_WM_OBSERVER LD_PRELOAD
   rc=0
   bash "$D/run-ab-case.sh" A "$R" "$P" "$O" >"$O/01-A.log" 2>&1 || rc=$?
   printf '%s\n' "$rc" >"$O/01-A.exit"
   rc=0
   bash "$D/run-ab-case.sh" B "$R" "$P" "$O" >"$O/02-B.log" 2>&1 || rc=$?
   printf '%s\n' "$rc" >"$O/02-B.exit"
   ```

   Выполняйте команды из чистой оболочки с актуальными параметрами среды Tester. В каждом каталоге сохраните `applied.diff`, `route.command`, `route.exit`, `route.log`, `game/x11-diagnostics.jsonl`, `openbox.log`, `session.log`, `process.json` и отчёт или `failure.jsonl`. Сравните времена событий `openbox_ready`, `diagnostic_delay_begin/end`, `player_start` и первый `window_discovery ready`. `render_ready` для `title`, `seq=0`, отражайте отдельной строкой.
2. Если отличается исход обнаружения окна или стадия отказа, выполните ровно одну обратную пару **B → A**. Используйте новые run-каталоги и журналы `03-B`, `04-A`. Совпадение направления в обеих парах поддерживает гипотезу раннего запуска. Если оба варианта успешны, исходный отказ в этой серии не воспроизведён. Если оба отказали на видимости, `0,75` с не устранили симптом. Проверьте реальное положение запроса относительно `main-loop-enter`.
3. Если обратная пара не подтвердила гипотезу или обе попытки остаются невидимыми, проведите отдельный A с лёгким наблюдателем Openbox. В A/B этот наблюдатель отсутствует. Компиляция выполняется в `D` с заголовками уже установленного sysroot.

   ```bash
   gcc -std=gnu11 -Wall -Wextra -Werror -shared -fPIC \
       -I"$P/debian/usr/include" "$D/observe-openbox.c" \
       -o "$D/observe-openbox.so" -ldl
   rc=0
   NLB_DIAG_WM_OBSERVER="$D/observe-openbox.so" \
       bash "$D/run-ab-case.sh" A "$R" "$P" "$O" >"$O/05-openbox.log" 2>&1 || rc=$?
   printf '%s\n' "$rc" >"$O/05-openbox.exit"
   ```

   Шим применяет `LD_PRELOAD` только к Openbox. В `game/openbox.log` сначала требуется `event-process-hook`. По XID игры сопоставьте `MapRequest-read-from-Xlib`, `XPending-before-dispatch`, `MapRequest-dispatch-enter/leave`, `XReparentWindow-client`, `XMapWindow-from-WM`, `xqueue-listen`, `main-loop-enter` и `XSync-discard`. Сверьте XID с пассивным X11 RECORD или `xwininfo`. Важно различить три случая — событие дошло до клиента по RECORD, оно прочитано из Xlib, оно попало в `event_process`. При входе в обработчик без `reparent/map` исследуйте ветки `window_manage` и фактическое состояние окна. При раннем чтении без dispatch и `XPending=0` проверьте гипотезу ожидания внутренней очереди. Отсутствие обоих диагностических логов при непроверенном `event-process-hook` ничего не устанавливает.

Это диагностические одиночные INSTEAD-прогоны. Приёмка согласованного изменения потребует двух **неинструментированных** парных `wolfman-opening` в ранее отказавшем Tester, каждый в новом профиле, с `0/0/0`, семью шагами, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. Публикуйте первичные журналы всех исходов в отдельных evidence-ветках по `AGENTS.md`. [Диагностический diff](diagnostic/diagnostic-delay.diff) · [Скрипт прогона](diagnostic/run-ab-case.sh) · [Наблюдатель Openbox](diagnostic/observe-openbox.c)
