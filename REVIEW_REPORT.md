# PR #84 — локальная приёмка обёртки Xvfb

Роль — Разработчик. Прочитаны AGENTS.md и CLAUDE.md на исходной
ревизии de4f65887f145f61fa8aef14e71bc5054b0818d0. Кандидат
`06eb0f51d735decebc2c5efb1ddfa35ed75ad283` прошёл приёмку в опубликованной Developer v2
`cecfgver_6b141e040d3c819688da6c450ae4766d`.
[PR #84](https://github.com/Antokolos/NLBNavigator/pull/84)
· [Кандидат](https://github.com/Antokolos/NLBNavigator/commit/06eb0f51d735decebc2c5efb1ddfa35ed75ad283)

## Проверки

Установленный recipe-ref `d0a4b7cd843dc073f4944eca404cb9cf58390f24`
совпадает с утверждённым `7908b0f0385e53e65a0256e815a8d31eff2b3d07`
по защищённым путям. Первый подготовительный скрипт сравнил SHA
на буквальное равенство и остановился до любых проверок. Уточнённый
скрипт проверил деревья, штатно активировал среду и выполнил единственный
полный функциональный прогон. [Первый precheck](first-precheck)
· [Команды](local-checks/commands.tsv) · [Коды](local-checks/exit-codes.tsv)

Свежая сборка, CTest, Python discovery, Lua lifecycle, каталог 22
маршрутов, статическая проверка 17 фаз, actionlint и git diff --check
завершились с кодом 0. SHA-256 SDL — `f5772e357fd4dc972e5d53847c1da0925122299d577d85c28c58f0950f73b434`.
[Манифест сборки](build-manifest.json) · [Журналы проверок](local-checks)

Preflight подтвердил X11 и частный D-Bus в дочерней команде, точные
байты stdout и stderr, exit 37, clean=true, leftover=false. На точном
извлечённом пакете Ubuntu 2:21.1.12-1ubuntu1.9 обёртка прошла ту же
проверку, а исходный xvfb-run ожидаемо отклонён за объединение потоков.
[Рабочий preflight](matrix/launch/xvfb-transport) · [Окружение](matrix/launch/environment.log)
· [Ubuntu с обёрткой](ubuntu-preflight) · [Ubuntu без обёртки](stock-preflight)

D1–D5 — 17 фаз за 888.3 с, 16 passed, 1
expected_rejection, 34 исхода движков, 16 сравнений. Все 34 дерева
процессов очищены. D5a сохранил точные диагностики в stderr и exit 1,
SDL подтвердил state log. Трасса xdotool подтвердила отправку F9 в
нужное окно INSTEAD, `game_delivery: unobserved`.
[Сводка матрицы](matrix/save-load-summary.json) · [Логи D5a](matrix/phases/missing-slot/logs)
· [Трасса X11](matrix/phases/missing-slot/logs/instead/x11-input.jsonl)

Пакет проверен на месте и после переноса отдельным вызовом Report.
Итог `save_load_verified=true`. Локальная проверка Report включала
матрицу. Обычные 22 маршрута и четыре сценария достижений проверяет
первая штатная попытка CI на новом SHA.
[Локальный Report](report-summary.md) · [Валидатор](local-checks/verify-package.log)
· [Манифест пакета](matrix/evidence-manifest.json)

Исторические логи CI №286 сохранены в отдельной ветке диагностики.
[Первичная диагностика CI №286](https://github.com/Antokolos/NLBNavigator/blob/05765ec23c1cdd47dd850de0e28b9b1c84b399a5/REVIEW_REPORT.md)

## Первая штатная попытка CI №287

Результат GitHub Actions — success, итог сверки — PASS. Checkout CI — `4900b0b5f3a7533a6f32d793b427da1fe8f10cf8`. [Попытка 1](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/attempts/1) · [Метаданные и журналы CI](ci/ci-readback.md) · [Оригинальный ZIP](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/artifacts/15960382877)

Доступ к исходному ZIP из текущей среды описан в архивной сверке. [Архивная сверка](ci/archive-readback.log)
