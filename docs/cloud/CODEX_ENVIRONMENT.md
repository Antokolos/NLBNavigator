# Codex Cloud для NLB и NLBNavigator

Две специализированные среды используют один рецепт Linux. **NLBNavigator (Tester)** получает C++, SDL/INSTEAD, X11, тестовый Python и закреплённые данные. **NLB-Developer** дополнительно получает Corretto и Maven и подключает checkout NLB. `/workspace/nlb-cloud/v1` — локальный префикс каждой среды. Одинаковое имя пути не обозначает общий диск.

## Требования и состав

- Debian trixie amd64. APT читает подписанный снимок `20261123T000000Z` и локальный статус базового образа. `apt-get --download-only` и `dpkg-deb -x` работают в префиксе. Манифесты `base-packages.tsv` и `debian-packages.tsv` фиксируют обе части разрешения зависимостей.
- Обёртка опирается на базовый образ Codex с GCC/G++, Git, HTTPS, Debian keyring и проверенным Python `3.12.14` с Pillow `13.0.0`. Если закреплённого интерпретатора или Pillow по пути из `dependencies.lock` нет, Setup сообщает об ошибке. Системный Python может иметь другую версию и рассматривается отдельно.
- `dependencies.lock` фиксирует SDL3 `3.4.18`, mixer `3.2.4`, INSTEAD `3.5.2` и их SHA‑512. Image `3.2.4`, ttf `3.2.2`, SDL2 и LuaJIT приходят из Debian. INSTEAD собран из `85c0244fb04fb0359135bc45165b2d2d02d22d53`. Java-слой использует [Corretto 21.0.13.1.2](https://github.com/corretto/corretto-21/releases/tag/21.0.13.1.2) и Apache Maven `3.9.9`. Их хеши проверяются до извлечения.
- Рецепт использует Xvfb, Openbox, x11-utils, xauth, xdotool, ImageMagick и D-Bus. Doctor и SDL smoke подтверждают живой Openbox, EWMH и новый файл `--startup` в приватном профиле за общий срок до 8 секунд. Doctor проверяет четыре реальные SDL3-библиотеки, SDL_Init с `x11` и `dummy`, полный PNG 1920×1080 и reaping потомков. Dummy подтверждает только запуск этого аудиодрайвера.
- Активация предпочтёт локальные SDL3 и mixer в pkg-config. Свежая конфигурация CMake получает четыре явных `SDL3*_DIR`, после сборки проверяется результат `ldd`. CI сохраняет свой отдельный профиль vcpkg.
- `NLB_ENV` и `NLB_CLOUD_ROOT` определяются установленным `activate.sh`. Повторный `source` этого файла сохраняет PATH. При другом активном префиксе нужна новая оболочка. `NLB_JOBS` вычисляется по CPU affinity и квоте cgroup v2, допустимо положительное переопределение в пределах квоты. Сборочные include/lib/sysroot-переменные передаются только сборке зависимостей. Профили GUI, CMake и Maven принадлежат отдельным дочерним процессам.

## Утверждённая ревизия и поля Codex

После принятия PR Владелец выбирает **полный SHA проверенного кандидата** и сохраняет его в каждом из двух полей Install/Setup. Checkout `/workspace/NLBNavigator` должен присутствовать к моменту вызова. Если Codex делает checkout позднее или проверенного Git-объекта нет, Setup завершается ошибкой. В таком случае выполнить согласованный Setup в подготовке отдельного кандидата после checkout, не подставляя скрипт из случайной ветки.

Шаблон поля **Setup**. `APPROVED_FULL_SHA` заменяется полным проверенным SHA, `developer` соответствует NLB-Developer, `tester` — NLBNavigator (Tester).

```bash
set -euo pipefail
export NLB_REPO=/workspace/NLBNavigator
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=APPROVED_FULL_SHA
cd "$NLB_REPO"
[[ "$NLB_CLOUD_RECIPE_REF" =~ ^[a-f0-9]{40}$ ]]
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
recipe_paths=(tools/cloud tests/differential/save_load_process.py tests/differential/instead_x11.py)
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- "${recipe_paths[@]}"
test -z "$(git --no-optional-locks status --porcelain -- "${recipe_paths[@]}" tests/differential/catalog.json)"
exec bash tools/cloud/setup.sh --profile developer
```

Поля **Start skill** берутся из [профиля Developer](../../tools/cloud/profiles/developer.md) и [профиля Tester](../../tools/cloud/profiles/tester.md). Подставьте в них тот же `APPROVED_FULL_SHA`, что и в Setup. Maintenance вызывается явно из Start skill. Сверка допускает merge-коммит с теми же проверенными скриптами. При изменении рецепта или входов обвязки получение произвольной версии из сети не выполняется.

Сохраняются действующие ограниченные политики. Tester нужен подписанный snapshot и GitHub/codeload для нативных архивов и тестовых данных. Developer дополнительно нуждается в Corretto, Apache Archive, Maven Central и цепочке JetBrains, включая `cache-redirector.jetbrains.com`, `www.jetbrains.com`, `artifacts-caching-proxy.aws.intellij.net` и `d2cico3c979uwg.cloudfront.net`. Используйте CA платформы. Authenticated POST для GitHub проверяется отдельно от публичного GET. Политика входящего прокси и значения привязок остаются в Codex.

## Повторное использование и размещение

Ключ `ready.json` учитывает профиль, содержимое рецепта, проверенные модули наблюдения и X11, пины и ABI базового образа. `recipe_files` включает файлы `.sh`, `.py`, `.lock` и `.c` верхнего уровня `tools/cloud/` (в том числе `lua-run.c`), `tests/differential/save_load_process.py` и `tests/differential/instead_x11.py`. Оба модуля защищены проверками рабочего дерева и соответствия проверенному Git ref. Пины входят в ключ отдельным полем. Документация профилей и тесты обвязки сверяются с проверенным Git ref, их содержимое в ключ установки не входит.

Повторный Setup с совпавшим ключом запускает Doctor. `maintenance.sh --check developer` или `--check tester` выполняет ту же проверку без переустановки. Doctor, `build.sh`, `smoke.sh`, `check-lua.sh` и `nlb-maven.sh` до активации проверяют канонические корни, владельца и границы монтирования, манифест и маркер готовности, а также установленные копии `activate.sh`, `common.py` и `dependencies.lock`. Во время подготовки Setup и Doctor сверяют локальный манифест до создания атомарного `ready.json`. Doctor пишет диагностику под `NLB_RUN_ROOT`, вне установки. Отказ оставляет журнал и неполный префикс для диагностики.

Изменение каталога Wolfman в проверенной ревизии требует нового ключа. Изменение обычных исходников плеера требует свежей сборки, даже если ключ инструментов прежний. Для испытаний задайте `NLB_CLOUD_ROOT` и `NLB_RUN_ROOT` в новой собственной области под `/workspace`, с существующим проверенным родителем. Для несовпавшего маркера используйте новый префикс. `setup.sh` не пишет поверх занятого. Функциональный output, HOME/XDG и бинарники плеера хранятся вне опубликованного префикса.

Книга, экспорт и тема берутся из `catalog.json` проверенного Git ref. Данные получаются в новом каталоге с точными detached SHA. Проверяются подмодули, чистота и необходимые ресурсы. Эта обвязка не использует ветку удаления из штатного CI fetch-скрипта.

## Свежая сборка и локальная приёмка

После проверки профиля активируйте `$NLB_CLOUD_ROOT/activate.sh` из чистого Bash. Сборку и smoke запускайте последовательно. `build.sh` требует чистый checkout и новый build, пишет SHA, хеш плеера и ключ среды. `smoke.sh` использует штатный runner и проверяет происхождение бинарника и семь шагов каждого отчёта. Для INSTEAD используется `--isolated-x11 --timeout 360` без вложенного Xvfb. SDL проверяется на своём Xvfb с Openbox и dummy audio. При тайм-ауте SDL доступный вывод остаётся в `nlbnavigator/runner.log`, а прогон завершается ошибкой. Compare получает тот же `--route` и запускается после двух выходов `0`.

```bash
run=$(bash tools/cloud/maintenance.sh --new-run)
bash tools/cloud/build.sh "$run/build"
ctest --test-dir "$run/build" --output-on-failure
python3 -B -m unittest discover -s tests/differential -p 'test_*.py'
bash tools/cloud/check-lua.sh
python3 -B tests/differential/validate_catalog.py
python3 -B tests/differential/check_wolfman_paired_save_load.py \
  --check --output "$run/matrix-check"
bash tools/cloud/smoke.sh "$run/build/nlb_sdl"
git diff --check
```

Developer дополнительно выполняет:

```bash
bash tools/cloud/nlb-maven.sh /workspace/NLB APPROVED_NLB_SHA
```

До создания каталога запуска команда проверяет, что установочный префикс, `NLB_RUN_ROOT` и оба checkout находятся в четырёх непересекающихся каталогах. Затем она распаковывает точный Git archive NLB в новый каталог, получает тестовые книги с медиа по его `books.txt` и выделяет отдельные Maven local repo, truststore и профили. Копия cacerts получает CA `CODEX_PROXY_CERT`. Proxy settings генерируются без печати учётных данных. Принимается HTTP-прокси без встроенных credentials. Wagon разрешает зависимости штатного Maven `package`, включая `org.jetbrains.intellij.deps:asm-all:9.5.3`. Дочерние JVM Surefire получают изолированные каталоги `user.home`, `java.io.tmpdir` и Java Preferences через `JAVA_TOOL_OPTIONS`. После сборки эти пути сверяются по отчётам Surefire. Сохраняются журналы книги, Maven и коды. Перед публикацией очищайте внутренние сетевые сведения и исключайте truststore, settings и полные XML-отчёты с привязками.

Сравнивайте с ориентиром 19 CTest, 196 прошедших Python и 18 Windows-пропусков на принятой базе, 11 Lua, 22 маршрута в каталоге, 17 фаз в статическом D1–D5 и `0/0/0` для opening на каждом профиле. Числа Maven привязываются к реально проверенному SHA и тестовым данным. Полный прогон 22 пар или D1–D5 для новой инфраструктуры требуется по отдельному поручению.

## Публикация среды и откат

1. После локальной приёмки точного кандидата Тестировщик независимо повторяет холодную установку в своей среде. Сохраняются точные коды и журналы.
2. Владелец сохраняет прежние опубликованные версии и запускает два отдельных кандидата с одобренными полями Setup и Start skill. Проверка пустого префикса на прежнем базовом образе подтверждает локальный bootstrap. После публикации нужен отдельный совершенно новый чат для каждой среды, с проверкой refs, Doctor, свежей сборкой, CTest, статическими тестами и opening. Developer повторяет проверку Maven.
3. Если новая публикация мешает работе, сначала определите фактически возвращённую версию снимка и подтвердите её команду активации по журналу Setup и файлам готовности. Прежний рабочий Developer использовал `/workspace/nlb-developer-env-v1`. Прежний рабочий Tester по аудиту использовал `/workspace/nlb-environment`. `/tmp/nlb-cloud-env-v1` был значением по умолчанию старого сохранённого Setup Tester. Считайте эти пути отдельными установками и используйте только активацию подтверждённого снимка. Если снимок недоступен, сохраните оба набора данных и согласуйте новый чистый префикс.
4. Публикуйте локальную приёмку отдельно от PR, с кодами и исходными текстовыми журналами по [AGENTS.md](../../AGENTS.md). Отмечайте, какой экземпляр был новым, какие кеши были пусты и что именно проверялось.
