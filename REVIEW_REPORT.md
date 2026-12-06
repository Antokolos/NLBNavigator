# Независимая окончательная приёмка PR #84

**Вердикт Тестировщика — PASS.** Проверяемый HEAD `7c67fc5cd3c2befbbde1be1018539bd39bed5849`, дерево `4185ae7749530a0794de25c347910ae540cceab0`. Даты команд в первичных журналах приведены в UTC. Дата приёмки по Омску — 7 декабря 2026 года. [Draft PR #84](https://github.com/Antokolos/NLBNavigator/pull/84)

Роль — Тестировщик. Полностью прочитаны `AGENTS.md`, `CLAUDE.md` на проверяемом SHA, руководство Cloud, дифференциальный README и handoff Developer. Оба файла регламента совпали с `main`. Предмет работы — независимые проверки точного SHA и публикация исходных доказательств. [AGENTS.md](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/AGENTS.md) · [CLAUDE.md](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/CLAUDE.md) · [Руководство Cloud](https://github.com/Antokolos/NLBNavigator/blob/7908b0f0385e53e65a0256e815a8d31eff2b3d07/docs/cloud/CODEX_ENVIRONMENT.md) · [Дифференциальный README](https://github.com/Antokolos/NLBNavigator/blob/7c67fc5cd3c2befbbde1be1018539bd39bed5849/tests/differential/README.md) · [Handoff Developer](https://github.com/Antokolos/NLBNavigator/blob/e2c22d854194f46b30ed40147326abb18dcfa60f/HANDOFF.md)

## Результаты

| Проверка | Результат | Доказательства |
|---|---|---|
| Опубликованный Tester v2 и канонические данные | PASS | [Префикс и пины](published-entry.log) · [Коды Start, Maintenance и Doctor](entry-exits.tsv) · [Ресурсы](resources.log) |
| Свежая сборка | PASS | [Сборка](build.log) · [Манифест](build-manifest.json) · [SHA-256](binary-SHA256.txt) |
| CTest | PASS · 19/19 | [Журнал](ctest.log) |
| Python | PASS · 242 успешных, 18 Windows-пропусков из 260 | [Журнал](python.log) |
| Lua | PASS · 11/11 | [Журнал](lua.log) · [Коды](lua-results/exit-codes.tsv) |
| Каталог и статическая D1–D5 | PASS · 22 маршрута, 17 фаз | [Каталог](catalog.log) · [D1–D5](d1-d5-static.log) · [Спецификации](d1-d5-specs) |
| Реальные изменения путей и git diff --check | PASS | [Шесть Git diff](selector.log) · [Проверка дерева](git-diff-check.log) · [Проверка диапазона PR](git-diff-pr-check.log) |
| actionlint | NOT RUN | [Наличие инструмента](actionlint.log) |
| Локальная функциональная D1–D5 | PASS | [Штатный запуск](matrix-runtime.log) · [Сводка фаз](matrix-package/save-load-summary.json) · [Сверка первичных данных](matrix-audit.json) |
| Переносимость матрицы | PASS | [pack](matrix-pack.log) · [verify](matrix-verify.log) · [report](matrix-transfer-report.log) · [выход report](local-report-output.txt) |
| Локальный каталог | PASS · 22/22 | [Журнал](catalog-runtime.log) · [Фактические исходы](catalog-runtime/summary.json) |
| Сверка CI №288, попытка 1 | PASS | [CI](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/attempts/1) · [API и первичные строки](ci288/api-verification.json) |

## Проверенный экземпляр

Опубликованная версия — `cecfgver_6b142e7e20488199b17762b68ca95ee2`, рецепт — `7908b0f0385e53e65a0256e815a8d31eff2b3d07`. Точный SHA получен в отдельном чистом checkout. Защищённые файлы сверены по содержимому. Подготовленный профиль, его манифест, ключ установки и три пина подтверждены штатными командами. Переустановка к приёмке не потребовалась. Для discovery использован новый приватный TMPDIR под каталогом запуска. Состояние файловой системы, RAM, CPU и inode зафиксировано до прогонов. [Данные платформы](platform.json) · [Checkout](checkout.log) · [Маркер установки](manifest.json) · [Refs до проверки](refs-before.txt)

## Локальная матрица и перенос

Штатный preflight подтвердил рабочие X11 и D-Bus, раздельные stdout и stderr, закрытые FD 8/9 и выход 37 при выходе наблюдателя 0. Основной прогон завершил 17 фаз в каноническом порядке. У движков 32 выхода 0 и два ожидаемых выхода 1 в D5a, у компаратора 16 выходов 0. Сверены 28 нативных слотов и 14 передач, включая наблюдаемость D5b только после перезаписи. В D5a сохранены раздельные stderr, семь записей SDL с единственным отказом `menu:1`, вывод валидатора и отправка F9 в проверенное окно. `game_delivery: unobserved`. Все наблюдатели подтвердили чистое завершение. [Манифест штатного пакета](matrix-package/evidence-manifest.json) · [Preflight](matrix-package/launch/xvfb-transport/monitor.json) · [D5a](matrix-package/phases/missing-slot/) · [Журнал версионирования Xvfb](matrix-package/launch/environment.log)

Затем пакет скопирован в новый каталог и проверен через штатный `report_results.py report` с тем же локальным контекстом. Этот отчёт проверяет переносимость матрицы с `count=0`, `achievements=false`, `save_load=true`. [Локальный контекст](local-context.txt) · [Локальный отчёт](local-report-summary.md)

Независимая сверка каталога подтвердила 762 контрольные точки в каждом движке, 66 выходов 0 и шесть ожидаемых терминальных экранов. У всех 22 внутренних наблюдателей INSTEAD завершение чистое. По составу и порядку локальный список совпадает с планом CI №288. [Сверка каталога](catalog-audit.json) · [Методика локального запуска](method/run-catalog.py)

## Hosted CI №288

Через GitHub API подтверждены дерево checkout `7ad57ecd499f26f34e1c13f994fdf58aa9c56d15`, 29/29 успешных заданий, соответствие плана и исходов 22 пар. По исходным журналам CI подтверждены `award`, `readback`, `clean`, `reaward` с выходом 0 и ожидаемой семантикой. Gate получил `SAVE_LOAD_VERIFIED=true`. ZIP матрицы и достижений из Cloud недоступны из-за HTTP 403 на хосте выдачи. GitHub API подтвердил digest ZIP матрицы. Предоставленная независимая сверка Ревьюера относится к байтам hosted-архива. CI изучен отдельно от локальных прогонов. [Сверка](ci288/api-verification.json) · [Ограничение доступа](ci288/archive-access.txt) · [Артефакт матрицы](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/artifacts/16007405592)

Для запаса места внутри свежего прогона сведены к жёстким ссылкам уже проверенные побайтно совпавшие кадры матрицы и завершённых пар каталога. Все 752 пути и их SHA-256 проверены после операции. [Сведения о хранилище](capture-storage.md)

Объёмные текстовые журналы разбиты на части по границам строк. Порядок сборки и SHA-256 указаны в индексе. Пакет D1–D5 содержит исходные файлы для штатной проверки. [Индекс частей](large-text-parts/index.json)

[Метаданные](metadata.json) · [Коды команд](command-exits.tsv) · [SHA256SUMS](SHA256SUMS.txt) · [Handoff](HANDOFF.md)
