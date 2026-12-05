# Входная приёмка профиля Developer

**PASS**  
5 декабря 2026 года, Asia/Omsk.

Codex Cloud вернул одинаковые значения `source_config_version_id` и `latest_published_config_version_id` при приёмке и перед публикацией доказательств. Идентификатор версии — `cecfgver_6b141e040d3c819688da6c450ae4766d`. Полное значение API — `71692382e9bafac010ac63f1c331f7c5c4d4b6f1338d83335fdabb250ad260b4~cecfgver_6b141e040d3c819688da6c450ae4766d`. Подготовленный профиль `developer` находился в `/workspace/nlb-cloud/v1`. [Статус экземпляра](cloud-status.json).

Фактически наблюдаемая ОС базового образа — Debian 13.7 (trixie), amd64, с glibc 2.41 и ядром 6.18.64. Исполнитель видел 3 логических CPU. Квота cgroup составляла 2 CPU и 8 ГиБ памяти, сборка использовала 2 задачи. Файловая система рабочей области — overlay, объём при приёмке — 7,9 ГиБ. Ссылка или digest образа в реестре недоступны. [Параметры и отпечатки](commands/base.log).

API статуса и диагностики не показывают фактические поля **Install script** и **Start skill** опубликованной версии. В репозитории доступны шаблоны. История диагностики вернула `history_status=not_found` с пустым списком, поэтому журнал автоматического Setup недоступен и холодная установка не подтверждена. [Шаблон Install](https://github.com/Antokolos/NLBNavigator/blob/d0a4b7cd843dc073f4944eca404cb9cf58390f24/docs/cloud/CODEX_ENVIRONMENT.md) · [Шаблон Start skill](https://github.com/Antokolos/NLBNavigator/blob/d0a4b7cd843dc073f4944eca404cb9cf58390f24/tools/cloud/profiles/developer.md).

Прочитаны `AGENTS.md` и `CLAUDE.md` NLBNavigator и `CLAUDE.md` NLB с проверяемых checkout. Первичная работа в роли Разработчика охватывала проверку среды, сборки и указанные тесты. Ревьюер принял предварительный PASS и поручил опубликовать собранные доказательства. Перед публикацией регламент повторно сверён с текущим `main`, который указывает на проверенный коммит. Из копии для публичной ветки исключены идентификаторы экземпляра и исходной конфигурации. Первичные журналы испытаний сохранены без изменения.

| Объект | Фактическое значение |
| --- | --- |
| NLBNavigator HEAD и живой `origin/main` | `d0a4b7cd843dc073f4944eca404cb9cf58390f24` |
| NLBNavigator дерево | `e719d944261df2e6239867ed1a339dd3ddf94b6e` |
| `origin/UE` | `67f7de82bf8007c680908d98d0c8033517a52cde` |
| NLB HEAD и живой `origin/master` | `c81a500a96c0389486ac9abe301297d44c676975` |
| Согласованный recipe ref | `7908b0f0385e53e65a0256e815a8d31eff2b3d07` |
| Установленный recipe ref | `d0a4b7cd843dc073f4944eca404cb9cf58390f24` |
| Install key | `c96f458e52cc444a054afe0878d347533b00cfd0b66112cca649bcf0d2d02541` |
| SHA256 `nlb_sdl` | `f5772e357fd4dc972e5d53847c1da0925122299d577d85c28c58f0950f73b434` |

Утверждённый `7908b0f…` является вторым родителем merge-коммита `d0a4b7c…` из PR #82. Оба recipe ref разрешились в одно Git-дерево. Рецепт `setup.sh` записывает полученный `NLB_CLOUD_RECIPE_REF` в `recipe-ref`. Причину, по которой для установки было передано значение merge-коммита, установить не удалось. [PR #82](https://github.com/Antokolos/NLBNavigator/pull/82) · [Запись recipe-ref](https://github.com/Antokolos/NLBNavigator/blob/d0a4b7cd843dc073f4944eca404cb9cf58390f24/tools/cloud/setup.sh#L69-L75).

Проверены три закреплённых коммита игровых данных, все 18 записей `recipe_files` и хеши пяти архивов зависимостей. `ready.json` совпал с `manifest.json`. Канонические пути checkout, префикса и запусков прошли штатные проверки. Версии и результаты сверки доступны в [metadata.json](metadata.json), [markers.log](commands/markers.log), [dependency-archives.log](commands/dependency-archives.log) и [recipe.log](commands/recipe.log).

## NLBNavigator

| Проверка | Код | Результат |
| --- | --- | --- |
| Maintenance, активация, отдельный Doctor | 0 / 0 / 0 | Openbox EWMH и startup-маркер, инициализация SDL X11 и dummy audio, PNG 1920×1080, завершение потомков |
| Guards | 0 | 9 из 9 |
| Сборка | 0 | `nlb_main`, `nlb_sdl`, `nlb_save_portion_test` |
| CTest | 0 | 19 из 19 |
| Python differential | 0 | 224 всего, 206 прошли, 18 пропусков Windows |
| Lua lifecycle | 0 | 11 из 11 |
| Каталог и статическая матрица D1–D5 | 0 / 0 | 22 маршрута, 17 фаз |
| Парный `wolfman-opening` | 0 | INSTEAD / SDL / compare — 0 / 0 / 0 |
| `git diff --check` | 0 | Проверены оба checkout |

Smoke прошёл шаги `title`, `opening`, `opening-next-portion`, `opening-choices`, `jump-over-fence`, `robbery-final-portion`, `robbery-choices`. У двух прогонов и сравнения `ok=true`, `errors=[]`. У всех четырёх проверенных процессов, включая внутренний наблюдатель INSTEAD, `clean=true`, `leftover=false`. Журнал INSTEAD подтвердил порядок startup-маркер → `player_start` → `window_discovery` → `title render_ack seq=4`. У SDL и Doctor подтверждены EWMH и startup-маркер. Команда SDL указывает на бинарник с SHA256 из свежего build-manifest. [Сверка smoke](commands/verify-smoke.log), [отчёт сравнения](smoke/comparison-report.json), [INSTEAD TSV](smoke/instead/instead-state.tsv), [SDL JSONL](smoke/nlbnavigator/state-log.jsonl).

Дополнительный запрос версий `pkg-config` через стандартный путь поиска вернул сообщения об отсутствующих `sdl3-image.pc` и `sdl3-ttf.pc`. Запрос непосредственно к Debian sysroot подтвердил 3.2.4 и 3.2.2. Штатные Doctor и сборка подтвердили загрузку библиотек из этого sysroot. [Первичный вывод](commands/versions.log), [сверка sysroot](commands/sysroot-pkg-config.log).

Объём runtime-проверки — один парный `wolfman-opening`. Причина исторического непостоянного тайм-аута SDL остаётся неизвестной.

## Java NLB

Maven `package` завершился `BUILD SUCCESS`. Все четыре модуля Reactor (`NLB`, `NLBL`, `NLBW`, `NLBB`) имеют статус `SUCCESS`. `fetch-books`, `maven-package` и `surefire-isolation` вернули `0/0/0`. По 79 XML-отчётам Surefire сверены отдельные `user.home`, `java.io.tmpdir` и каталоги Preferences. NLBL — 315 тестов, NLBW — 21. Итого 336, ошибок, падений и пропусков — 0. [Maven](maven/maven.log), [коды](maven/exit-codes.tsv), [изоляция](maven/surefire-isolation.log), [подсчёт](commands/verify-maven.log).

## Финальная сверка

Инвентаризация всех 17 466 записей префикса до и после совпала, включая SHA256 обычных файлов, цели symlink и метаданные. Итоговый SHA256 обоих списков `47a71b54c2bde429f8a56f1188bf0346c9932720b644f5a57454abb2ec382601`. Оба checkout чистые, HEAD и удалённые refs совпали с входной сверкой. [Инвентарь и хеши](environment/inventory-and-copy.log), [удалённые refs и checkout](commands/final-refs.log).

Точные команды и коды находятся в [commands.tsv](commands.tsv) и [exit-codes.tsv](exit-codes.tsv). Первичные текстовые журналы smoke, Doctor, Lua и Maven разложены по каталогам. Контрольные суммы комплекта приведены в [SHA256SUMS.txt](SHA256SUMS.txt).

Снимок рабочих refs перед публикацией включает локальные `HEAD` и `work` обоих checkout, удалённые `main`, `UE`, `master` и head PR #82. Удалённая ветка `infra/codex-cloud-profiles` отсутствовала. [Снимок refs перед публикацией](environment/publication-refs-before.tsv).
