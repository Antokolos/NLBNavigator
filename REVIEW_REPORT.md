# Входная приёмка NLBNavigator Tester — BLOCKED

Тестировщик Codex Cloud проверил коммит `d0a4b7cd843dc073f4944eca404cb9cf58390f24` в новом чате на экземпляре опубликованной среды. При публикации повторно прочитаны `AGENTS.md` и `CLAUDE.md` на проверенном SHA и сверены с актуальным `main`. Поручение на публикацию охватывает уже собранные доказательства. [Проверенный коммит](https://github.com/Antokolos/NLBNavigator/commit/d0a4b7cd843dc073f4944eca404cb9cf58390f24) · [PR #82](https://github.com/Antokolos/NLBNavigator/pull/82)

## Опубликованный экземпляр

В наблюдении при входной приёмке и при повторном чтении перед публикацией Codex вернул один идентификатор экземпляра. `source_config_version_id` совпал с `latest_published_config_version_id`, суффикс версии — `cecfgver_6b1424226d14819983ef213aaa084745`. API сообщил `observations_current=true` и `observed_phase=running`. Эти поля подтверждают версию конфигурации и состояние исполнителя. [Поля ответа API](logs/platform-status.json)

Пути `/workspace/nlb-cloud`, `/workspace/nlb-cloud/v1` и `/workspace/nlb-cloud/runs` отсутствовали на входе, на итоговой сверке приёмки и перед публикацией. Start прошёл проверки файлов рецепта и остановился на `maintenance --check tester`. [Первичный инвентарь](logs/inventory-before.log) · [Наблюдение перед публикацией](logs/pre-publish-observation.log)

| Команда | Код | Наблюдение |
| --- | ---: | --- |
| Чистый Bash со Start skill и `maintenance.sh --check tester` | 2 | Готовый префикс отсутствует. [Журнал](logs/start.log) · [Тело запуска](logs/start.function) · [Код](logs/start.exit) |
| `bash --noprofile --norc tools/cloud/doctor.sh` | 1 | Проверка пути остановилась до запуска Doctor. [Журнал](logs/doctor.log) · [Код](logs/doctor.exit) |
| `bash --noprofile --norc tools/cloud/maintenance.sh --new-run` | 1 | Штатный каталог прогона выделить невозможно. [Журнал](logs/new-run.log) · [Код](logs/new-run.exit) |

`HEAD` совпадал с удалённым `main`, рабочее дерево было чистым. Расчётный манифест по принятому ref `7908b0f0385e53e65a0256e815a8d31eff2b3d07` содержит 18 контрольных сумм и три закреплённых SHA. Сверить ключ и состав действующей установки невозможно без установленного префикса. [Расчётный манифест](logs/recipe-expected.log) · [Пины](logs/pins.log) · [Refs до публикации](logs/origin-pre-publish.log)

## Ранее найденный Setup в scratch

Файл обнаружен в `/workspace/scratch/nlb-setup.Sh7SP3DK/setup.log`. Соседний незавершённый префикс содержит маркеры `tester` и `recipe-ref=d0a4b7cd843dc073f4944eca404cb9cf58390f24`. Его промежуточный манифест совпадает с расчётным, файла `ready.json` нет. Штатный путь опубликованного профиля расположен вне этого каталога. [Происхождение журнала](logs/prior-scratch-setup-provenance.json)

Заголовки HTTP в журнале датированы 5 декабря 2026 года с 20:42:37 по 20:42:44 по Омску (14:42:37–14:42:44 UTC). Время изменения файла — 14:42:44 UTC. Прокси вернул HTTP `403`, после чего записано `SETUP FAILED stage=apt exit=100`. Запрашивался `https://snapshot.debian.org/archive/debian/20261123T000000Z/dists/trixie/InRelease`. Скрипт на этом этапе вызывает `APT_CONFIG="$apt_root/apt.conf" apt-get update`. Подкоманда восстановлена по исходнику, локальному источнику APT и тексту журнала. Точная команда запуска Setup и его инициатор в доступных данных отсутствуют. Из пяти полей журнала удалены внутренние IP и порт прокси. Остальной текст сохранён. [Первичный журнал с редакцией](logs/prior-scratch-setup.log) · [Подкоманда в рецепте](https://github.com/Antokolos/NLBNavigator/blob/d0a4b7cd843dc073f4944eca404cb9cf58390f24/tools/cloud/setup.sh#L78-L102)

Журнал **автоматической подготовки именно опубликованного экземпляра** получить не удалось. API истории диагностических снимков вернул `history_status=not_found` и пустой список при приёмке и при повторной проверке. Доказательство связи файла в `scratch` с автоматическим Setup отсутствует. Входящая в первоначальную приёмку отдельная проверка URL через `curl -L` впоследствии получила HTTP `200` после одного редиректа. [Индекс диагностики Codex](logs/platform-diagnostics-index.json)

## Выполненные отдельно проверки

В том же checkout выполнена свежая консольная сборка с `NLB_WITH_SDL3=OFF`, CMake 3.31.10 и Unix Makefiles. Каталоги HOME/XDG и сборки были выделены отдельно. Все команды в таблице завершились кодом `0`.

| Проверка | Результат и первичные данные |
| --- | --- |
| Сборка | Цели `nlb_main` и `nlb_save_portion_test`. [Конфигурация](logs/core-configure.log) · [Начало журнала сборки](logs/core-build.001.log) · [SHA256 бинарников](logs/core-sha256.log) |
| CTest | 19 из 19 прошли. [Журнал](logs/core-ctest.log) · [Команды и вывод тестов](logs/core-ctest-last-test.log) |
| Защитные проверки | 9 из 9 прошли. [Журнал](logs/guards.log) |
| Python differential | 224 теста, 206 прошли, 18 Windows-пропусков. [Журнал](logs/differential-python.log) |
| Валидация каталога | 22 маршрута с валидными пинами. [Журнал](logs/catalog.log) |
| Статическая D1–D5 | 17 валидных фаз. [Журнал](logs/matrix.log) |
| Git diff | `git diff --check` прошёл. [Код](logs/git-diff.exit) |

Для восстановления исходного журнала сборки соедините части `logs/core-build.001.log`–`logs/core-build.009.log` по возрастанию номера без разделителей. Списки частей, версии инструментов, полный SHA и параметры среды сохранены в метаданных. [Метаданные](metadata.json) · [SHA256SUMS](SHA256SUMS.txt)

Штатная сборка `nlb_sdl`, проверка Lua и парный `wolfman-opening` заблокированы до выполнения. Системная Java принадлежит пакету `openjdk-21-jre-headless`. Рецепт устанавливает Corretto и Maven только при выборе Developer. Состав готового Tester, включая отсутствие дополнительного Java-слоя, остался непроверенным. [Передача Ревьюеру](HANDOFF.md)
