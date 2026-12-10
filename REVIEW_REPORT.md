# Issue #28 · Локальная диагностика P2‑02

База — 6320d47c3ba55ffb7250af7ae80efd2c15a99871. Кандидат — 1bb09eae84159944b37fc343814ee5ba89fe36a9. Изменения ограничены наблюдателем автоматического Traverse в NLBReader, буферами скриптовых команд SDL и тестовым адаптером INSTEAD. Регламент AGENTS.md и CLAUDE.md прочитан на базе. Коммит сохранён локально. Рабочие refs исходных checkout-ов и удалённый main сверены.

## Воспроизведение

1. Изолировать checkout на базе, применить wolves-entry.patch и сверить дерево 9e4f903b4a4490a9a6ec48f62a92cdf1837ca217. Для воспроизведения точного SHA использовать приведённые имя, email и дату коммитера.
2. Подключить установленный префикс Developer. Использовать Wolfman 888b4b7a7a564693274f53341728ee9f3b4c2879, INSTEAD RU 0db8d2c611faa596987baaf041763ef6c9282484 и базовую тему 1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e. INSTEAD 3.5.2 собран из 85c0244fb04fb0359135bc45165b2d2d02d22d53.
3. Положить вспомогательные сценарии рядом с repo и build, как в командах ниже. Каждый запуск использует свежий каталог результатов. У INSTEAD отдельный JSONL находится в тестовом overlay, где штатная песочница Lua разрешает запись. Для переноса его копируют побайтно как events.jsonl.
4. Проверить первичные журналы обоих движков с verify.py. Аргументы команд и фактические статусы приведены в logs/. Снимки PNG, игровые данные, профили и кэши в архив не входят.

~~~sh
export GIT_COMMITTER_DATE='2026-12-11T00:28:18+06:00'
git -c user.name='NLB Developer' -c user.email='nlb-developer@users.noreply.github.com' \
  am /path/to/wolves-entry.patch
git rev-parse HEAD HEAD^{tree}

source /workspace/nlb-cloud/v1/activate.sh
# cwd is the isolated repo, with build and working directories beside it.
mkdir -p ../tmp ../home
export TMPDIR="$(realpath ../tmp)" HOME="$(realpath ../home)"
cmake -S . -B ../build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DNLB_BUILD_TESTS=ON -DNLB_BUILD_APPS=ON
cmake --build ../build --target nlb_sdl -j "$NLB_JOBS"

# Copy repro/run-*.sh to the parent directory of repo, and copy
# repro/make-fixtures.py and repro/cancel.lua to its fixtures directory.
bash ../run-positive.sh sdl
bash ../run-positive.sh instead
python3 ../fixtures/make-fixtures.py "$NLB_ENV/test-data" ../fixtures
bash ../run-controls.sh sdl-cancel
bash ../run-controls.sh sdl-nested
bash ../run-controls.sh instead-cancel
# To check the evidence packet directly:
python3 /path/to/extracted/repro/verify.py /path/to/extracted
~~~

## Локальный результат

| Проверка | Первичные данные | Результат |
|---|---|---|
| SDL, один выбор и два снимка | positive-sdl/{state-log.jsonl,events.jsonl,route-report.json} | exit 0, событие на clickchoice:1 с index=124, два дополнительных снимка на page23 |
| INSTEAD, один выбор и два снимка | positive-instead/{instead-state.tsv,events.jsonl,route-report.json} | exit 0, событие на scene act 02 с seq=355, два дополнительных снимка на page23 |
| SDL, вложенный клик | sdl-nested/{state-log.jsonl,events.jsonl,route.script} | exit 0, событие на click:400,347 с index=98, внешний advance-until имеет index=99 |
| SDL, отмена | sdl-cancel/{state-log.jsonl,events.jsonl,route.script} | exit 0, целевой обработчик выставил p2Attempt=true и вернул false, затем снимок clickchoice:1 показывает WolvesDlg, 0 событий |
| INSTEAD, отмена | instead-cancel/{instead-state.tsv,events.jsonl,session.log} | exit 0, проверены вход в целевой enter и откат фактической комнаты, 0 событий. Исполнительные байты адаптера в первом и финальном кандидатах одинаковы |
| Читаемость архива | logs/historical.txt | exit 0, прочитаны 151 запись SDL и 431 строка INSTEAD из принятого архива |
| Проверка связанного снимка | logs/verify.log | exit 0, экземпляры с отсутствующим или неверным снимком отклонены для обоих движков |
| Восстановление патча | logs/patch-replay.txt | git am exit 0, восстановлены точные SHA коммита и дерева |
| Проверка записи SDL | logs/sdl-unwritable.log | ожидаемый exit 2 для несуществующего каталога JSONL, основной журнал не открыт |

## Выявленные ограничения

Первая попытка checkout упёрлась в заполненный файловый раздел. Изолированный checkout и запуск выполнены в /dev/shm без удаления существующих пользовательских данных. Первый маршрут с двумя дополнительными снимками был отклонён валидатором из-за повторённых проверок номера порции. В исправленном контроле для повторных снимков проверяется идентичность страницы. Первая попытка INSTEAD с диагностическим файлом вне overlay закономерно получила Access denied и завершилась с кодом 1. Журналы этих попыток сохранены в logs/. Запуск с файлом внутри overlay прошёл.

Охват ограничен одной ветвью Wolfman. Перенаправление в активном walk.lua и восстановление контекста при исключениях проверены по коду. Отдельные исполнения с перенаправлением, асинхронным autos за пределами команды, ошибкой сброса уже открытого журнала и искусственным исключением во вложенной команде не выполнялись. Полный CI и независимая проверка Тестировщиком на этом этапе не выполнялись.
