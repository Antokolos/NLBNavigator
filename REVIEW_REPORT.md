# PR №82 — проверка готовности Openbox в профиле Tester

## Вердикт

В прежнем отказавшем контейнере задержка после EWMH изменила результат в обеих последовательностях. A дважды остановился на `window_discovery` с кодом `1`. B с задержкой `0,75` с дважды завершил строгий одиночный INSTEAD `wolfman-opening` с кодом `0`. Кандидат с маркером `openbox --startup` прошёл такой же строгий маршрут с кодом `0` в одном отдельном запуске. Это результат диагностического запуска. Окончательная приёмка относится к будущему опубликованному HEAD согласованного изменения. [Draft PR №82](https://github.com/Antokolos/NLBNavigator/pull/82) · [Протокол](references/TESTER_AB.md) · [Предыдущий отказ](https://github.com/Antokolos/NLBNavigator/blob/2a82334a38bc2fbd6cc64430b162e3c7c5e2e6ec/REVIEW_REPORT.md)

## Входные данные и команды

- HEAD `618c1f30d54d77b75d9b6710dbc0be0ac094e376`, main `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`, UE `67f7de82bf8007c680908d98d0c8033517a52cde`. Исходный checkout чистый. GitHub API подтвердил, что PR открыт в Draft. [Refs](logs/refs-before-push.tsv) · [PR через API](logs/pr-before-push.json)
- Использован первоначальный холодный префикс Tester. Сверены бинарники INSTEAD и NLBNavigator, три игровых pin и файлы готовности. Сравнение полной инвентаризации префикса с исходным снимком завершилось с кодом `0`. Обе инвентаризации дали SHA-256 `72f4deb6162448d25df74e0edebbe74ee87f44903be9b64996e47fdbc8f0a115`. [Идентификация среды и pins](logs/identity.json) · [Инвентаризация](logs/current-prefix-inventory.log)
- Шесть диагностических файлов и `TESTER_AB.md` прошли `sha256sum -c`, код `0`. Первый фильтр имён завершился с кодом `1` из-за префикса `./` в исходном manifest. Ошибка возникла до загрузки файлов. [Ошибочный фильтр](logs/diagnostic-manifest-first.log) · [Проверка файлов](logs/diagnostic-manifest.checked) · [Проверка протокола](logs/protocol-sha256.checked)
- Для каждой попытки использованы чистая оболочка и новый приватный профиль. Каталог `O` создан до перенаправления вывода. A и B применяют побайтно одинаковый диагностический diff. Между вариантами изменена только задержка после EWMH. Сохранились штатные isolated X11, Xvfb, Openbox, частная D-Bus-сессия, критерий `--onlyvisible` и исходные тайм-ауты. [Обёртка](audit/run-case.sh) · [Скрипт протокола](diagnostic/run-ab-case.sh) · [Diff A/B](diagnostic/diagnostic-delay.diff)

Фактическая команда каждого строгого запуска содержит `run_route.py --route <wolfman-opening.json> --runtime instead --isolated-x11 --timeout 360 --instead-binary <sdl-instead> --game <instead-export> --base-theme <theme> --output <game>`. Команды с абсолютными аргументами сохранены вместе с exit codes. [A1](runs/openbox-A.jPQtzxmz/route.command) · [B1](runs/openbox-B.agclfAtJ/route.command) · [B2](runs/openbox-B.8irU4GVG/route.command) · [A2](runs/openbox-A.SZCvxGGr/route.command) · [Кандидат](runs/candidate.qMIEMXBu/route.command)

## A → B и B → A

Времена указаны в секундах с начала X11-раннера. `Popen` соответствует событию `player_start/started`.

| Попытка | EWMH ready | Задержка begin → end | Popen | Окно видно | Exit | Исход |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| A1, штатная последовательность | 0,073675 | — | 0,074154 | — | 1 | `window_discovery` в 16,230213 с. [Отказ](runs/openbox-A.jPQtzxmz/game/failure.jsonl) · [X11](runs/openbox-A.jPQtzxmz/game/x11-diagnostics.jsonl) |
| B1, 0,75 с | 0,065922 | 0,065964 → 0,816080 | 0,816807 | 1,336830 | 0 | 7 шагов. [Отчёт](runs/openbox-B.agclfAtJ/game/route-report.json) · [X11](runs/openbox-B.agclfAtJ/game/x11-diagnostics.jsonl) |
| B2, 0,75 с | 0,073707 | 0,073746 → 0,823876 | 0,824603 | 1,343253 | 0 | 7 шагов. [Отчёт](runs/openbox-B.8irU4GVG/game/route-report.json) · [X11](runs/openbox-B.8irU4GVG/game/x11-diagnostics.jsonl) |
| A2, штатная последовательность | 0,066537 | — | 0,067195 | — | 1 | `window_discovery` в 16,416839 с. [Отказ](runs/openbox-A.SZCvxGGr/game/failure.jsonl) · [X11](runs/openbox-A.SZCvxGGr/game/x11-diagnostics.jsonl) |

У обоих A отказ произошёл до первого контрольного шага, `step=null`. В обоих B найдено видимое окно, XID `4194310` на отдельных X-серверах. Первый `render_ack` шага `title` пришёл с `seq=4` через 3,348281 с в B1 и 3,354469 с в B2. Отказ `render_ready` на `title`, `seq=0`, в этой серии не наблюдался. У обоих успешных отчётов `ok=true` и `errors=[]`. Все четыре запуска завершились с `clean=true` и `leftover=false`. [Сводные данные](metadata.json) · [TSV B1](runs/openbox-B.agclfAtJ/game/instead-state.tsv) · [TSV B2](runs/openbox-B.8irU4GVG/game/instead-state.tsv)

Две последовательности подтверждают зависимость отказа от времени запуска игры после EWMH в этом контейнере. Условие перехода к наблюдателю Openbox не возникло. Эта серия измеряет готовность, старт и обнаружение окна. Диспетчеризация `MapRequest` и доставка `MapNotify` остаются за пределами измерений.

## Минимальный кандидат

В отдельной scratch-копии применён точный diff Разработчика. Он добавляет ожидание и окна EWMH, и маркера `.openbox-started` из `openbox --startup`. SHA-256 применённого diff `65d11b3568a66c7c1baf3be9d1d9fcafde9e9f5f584cc9c3cde7a3139f488108`. Переменные искусственной задержки и наблюдателя сняты вместе с `LD_PRELOAD`. [Применённый diff](runs/candidate.qMIEMXBu/applied.diff) · [Параметры процесса](runs/candidate.qMIEMXBu/diagnostic-env.txt) · [Маркер](runs/candidate.qMIEMXBu/startup-marker/.openbox-started)

Первый вызов моей обёртки остановился до запуска маршрута с кодом `1`: проверке активации требовалась переменная `scripts`. После её задания запуск выполнен в новом приватном профиле. Строгий маршрут вернул `0`. Готовность Openbox зафиксирована в 0,402943 с, запуск игры в 0,403369 с, видимое окно в 0,922011 с. Шаг `title` получил `render_ack` с `seq=4` в 2,931948 с. Пройдены семь шагов от `title` до `robbery-choices`, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. [Первая попытка](runs/05-candidate.log) · [Повтор](runs/06-candidate.log) · [Отчёт](runs/candidate.qMIEMXBu/game/route-report.json) · [X11](runs/candidate.qMIEMXBu/game/x11-diagnostics.jsonl) · [TSV](runs/candidate.qMIEMXBu/game/instead-state.tsv) · [Завершение](runs/candidate.qMIEMXBu/game/isolation/process.json) · [Кадр title](runs/candidate.qMIEMXBu/game/00-title.png) · [Конечный кадр](runs/candidate.qMIEMXBu/game/06-robbery-choices.png)

## Передача

После согласования исправления Владельцем и публикации Разработчиком повторить два штатных парных `wolfman-opening` на точном новом HEAD. Для каждого нужны раздельные выходы обоих движков и компаратора `0/0/0`, два отчёта по семь шагов с `ok=true` и `errors=[]`, подтверждённое завершение процессов и отдельная запись о `window_discovery` и `render_ready` на `title`. Первичные журналы опубликовать в новой evidence-ветке по AGENTS.md. [Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt)
