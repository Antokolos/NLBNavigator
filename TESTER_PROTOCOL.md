# Один диагностический цикл SDL в Tester

Исполнить в том самом контейнере, где штатный smoke дал `0/1/—`. Для всех попыток использовать чистый checkout `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b`, прежний проверяемый Tester-префикс и прежний `nlb_sdl` из сборки этого checkout. Ожидаемый SHA-256 бинарника по первичным данным Tester — `069d23eaea2b69c13fb5861f859bd3ba482187e4aecc34892d1c0481251e5e19`. Если guard или проверка происхождения отвергнет входы, сохранить ошибку до запуска SDL и передать Ревьюеру. [Исходный отчёт Tester](https://github.com/Antokolos/NLBNavigator/blob/ed5dfa56eec9903d00437821593ff6debbf438c1/REVIEW_REPORT.md)

## Подготовка

1. Сверить refs и целиком прочитать `AGENTS.md` и `CLAUDE.md`. Взять `diagnostic/` и `SHA256SUMS.txt` этой ветки по evidence SHA из отчёта Разработчика. В новом приватном каталоге `/workspace` поместить их в тот же относительный layout и выполнить `awk '$2 ~ /^\.\/diagnostic\//' SHA256SUMS.txt | sha256sum -c`. Все пять файлов в `diagnostic/` должны пройти проверку.
2. Задать `KIT` на этот каталог `diagnostic/`, `R` на исходный checkout, `P` на установленный Tester-префикс, `PLAYER` на прежний бинарник. Пути должны быть абсолютными, каноническими и принадлежать текущему пользователю. Создать отдельный приватный корень `O` вне этих деревьев и каталога сборки, например `O=$(mktemp -d /workspace/nlb-pr82-sdl-tester.XXXXXXXX)`. Сверить `sha256sum "$PLAYER"` с результатом прежнего smoke. Запускатель вызывает неизменённый activation guard и штатный `maintenance.sh --new-run`. Для каждого вызова он берёт копии из точного Git SHA и создаёт свежую пару профилей для наблюдателя и SDL.
3. Между попытками сохранять одинаковые параметры. Канонический `save_load_process.py` поднимает отдельный D-Bus и Xvfb `1920x1080x24 -noreset` с начальным номером дисплея 199. Используются тот же Openbox XML из префикса, `SDL_VIDEODRIVER=x11`, `SDL_AUDIODRIVER=dummy`, штатные переменные нагрузки, та же книга и тема, все pins и аргументы игры. Тайм-аут плеера 180 с, наблюдателя 195 с. Сокеты, display при занятости номера, HOME, XDG и output принадлежат конкретному запуску.

## Запуски

A сохраняет исходный `check-x11.py` побайтно. B меняет только эту копию относительно A, включая ожидание барьера и его телеметрию. В обоих применяется один и тот же диагностический diff раннера для сохранения частичного вывода и координат пассивного наблюдения. Сверять `trial.json` между попытками: `head`, `protected_before`, `pins`, хеш маршрута и копии раннера должны совпасть. Исходный путь в checkout, установленный префикс и build-manifest используются штатными проверками происхождения. [Diff варианта B](diagnostic/check-x11-startup.diff) · [Общая диагностическая правка](diagnostic/run-route-timeout.diff)

Выполнить один вызов для `A1`, дождаться результата, затем один для `B1`. При различии исходов выполнить `B2`, затем `A2`. Максимум четыре последовательных запуска, каждый один раз. Для вызова задать `ID` и `VARIANT` вручную, например `ID=A1 VARIANT=A`. [Запускатель](diagnostic/run-sdl-ab.sh)

```bash
(
  set -o noclobber
  umask 077
  cmd=(env -i LANG=C.UTF-8 LC_ALL=C.UTF-8
       PATH=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin:/usr/local/bin:/usr/bin:/bin
       bash --noprofile --norc "$KIT/run-sdl-ab.sh" "$VARIANT" "$R" "$P" "$PLAYER" "$O")
  printf '%q ' "${cmd[@]}" > "$O/$ID.command"
  printf '\n' >> "$O/$ID.command"
  if "${cmd[@]}" > "$O/$ID.log" 2>&1; then code=0; else code=$?; fi
  printf '%s\n' "$code" > "$O/$ID.exit"
)
cat "$O/$ID.log" "$O/$ID.exit"
```

Это SDL-этап штатного opening с его строгими ожиданиями. Успех — `exit=0`, все семь точных ID шагов, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. При `TimeoutExpired` runner сохраняет доступные байты в `nlbnavigator/runner.log` и передаёт прежнее исключение дальше. Внешний тайм-аут наблюдателя даёт `124` по правилам smoke. Итоги указывать только для SDL.

## Если нет state-log.jsonl

Во второй оболочке прочитать первую строку `$O/$ID.log` с каталогом конкретной попытки и взять этот путь в `ATTEMPT`. Если с момента `x11-session.json` прошло примерно 60 секунд, а `state-log.jsonl` всё ещё отсутствует, выполнить один пассивный снимок до 170 с. Он запишет `observation.json` в каталог попытки. Он сопоставляет дочерний PID по argv, читает доступные `/proc` поля, снимает root и WM EWMH, дерево X11, свойства окна и его `Map State`. `EACCES` фиксируется для конкретного файла. Сохранить stderr и код наблюдателя независимо от попытки SDL. [Наблюдатель](diagnostic/observe-sdl.py)

```bash
(
  set -o noclobber
  umask 077
  if env -i PATH="$P/debian/usr/bin:/usr/bin:/bin" \
       LD_LIBRARY_PATH="$P/debian/usr/lib/x86_64-linux-gnu" LANG=C.UTF-8 \
       /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3 -B \
       "$KIT/observe-sdl.py" "$ATTEMPT" > "$O/$ID.observe.log" 2>&1
  then code=0; else code=$?; fi
  printf '%s\n' "$code" > "$O/$ID.observe.exit"
)
```

Сохранить первичные текстовые результаты каждой попытки, включая `trial.json`, `provenance-after.json`, `exit-codes.tsv`, `logs/nlbnavigator/{command.json,process.json,stdout.log,stderr.log,supervisor.log,xvfb.log}`, `openbox.log`, `xprop.txt`, `openbox-startup.json` для B, `nlbnavigator/{x11-session.json,playthrough.log,runner.log,state-log.jsonl,route-report.json}` при наличии и `observation.json` при зависании. Проверить наличие PID, `WM_STATE`, `_NET_WM_STATE` и `IsUnMapped` либо `IsViewable`; пометить недоступные сведения. Копировать журналы без профилей и файлов Xauthority. Опубликовать отдельную evidence-ветку по `AGENTS.md`, добавить хеши файлов, фактические exit codes и проверить чтение через GitHub API.

## Интерпретация

- Если A1/A2 воспроизводят исходный тайм-аут, B1/B2 проходят, а параметры и входы подтверждены, результат поддерживает гипотезу дефицита готовности Openbox. Наличие неотображённого окна у живого SDL с живым WM усиливает гипотезу, но само по себе оставляет открытым этап создания renderer или `SDL_ShowWindow`.
- Если B зависает при подтверждённом startup-маркере или обе попытки завершаются одинаково, передать Ревьюеру полные данные без вывода об устранении дефекта. Два успеха означают, что серия не воспроизвела блокировку. Тайм-аут B с той же последней стадией показывает, что барьер недостаточен для этого исхода. При смешанных исходах считать наблюдение неопределённым.
- Следующий шаг при недостаточности барьера — точечные метки старта SDL по согласованию. При подтверждении гипотезы — согласованная правка хешируемого рецепта и новая штатная холодная установка. [Основания и точки наблюдения](REVIEW_REPORT.md)
