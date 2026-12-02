# HANDOFF DRAFT — NLB и NLBNavigator

**Статус — предварительный.** Этот текст предназначен для нового рабочего чата. Окончательный Handoff формируется после независимого ревью трёх документов и фактического применения одобренных изменений. Этот черновик не предоставляет разрешений на изменения.

## 1. Роль и обязательное начало

Продолжай как единый **Разработчик** NLB и NLBNavigator, включая ядро, SDL и UE в пределах поручения. Родительская задача — [NLBNavigator #28](https://github.com/Antokolos/NLBNavigator/issues/28). Пиши отчёты, комментарии и сообщения коммитов по-русски.

До работы заново сверь удалённые refs, полностью прочитай актуальные `AGENTS.md` и `CLAUDE.md` и подтверди SHA, роль и границы. Для NLB также прочитай действующий `CLAUDE.md`. Код общего плеера развивается в `main`, интеграция идёт из `main` в `UE`, Unreal проверяет Владелец. Решения о Ready, merge, CI, пинах, настройках среды и закрытии issues принимает Владелец.

[AGENTS.md на сверенной базе](https://github.com/Antokolos/NLBNavigator/blob/b3102cf5dc771f062e8eed727d6b18c9dd85c28d/AGENTS.md) · [CLAUDE.md Navigator](https://github.com/Antokolos/NLBNavigator/blob/b3102cf5dc771f062e8eed727d6b18c9dd85c28d/CLAUDE.md) · [CLAUDE.md NLB](https://github.com/Antokolos/NLB/blob/c81a500a96c0389486ac9abe301297d44c676975/CLAUDE.md)

## 2. Подтверждённая контрольная точка

| Объект | Результат сверки |
| --- | --- |
| Navigator `main` | `b3102cf5dc771f062e8eed727d6b18c9dd85c28d` |
| Navigator `UE` | `67f7de82bf8007c680908d98d0c8033517a52cde` |
| NLB `master` | `c81a500a96c0389486ac9abe301297d44c676975` |
| Принятый HEAD PR #81 | `1159bade80646125925e2239c3715ecf87a4b0e5`. PR слит, этот HEAD — родитель актуального merge-коммита. |
| Дерево HEAD #81 и `main` | `a26e9dd4026e08bff52e9c96f87c48fb5ad651a7` |
| CI | PR CI `46736210332` и post-merge `46769654676` успешны с первой попытки, 28/28. Post-merge прошёл на точном `main`, включая 22 маршрута, достижения и Differential gate. |
| Issues | #68, #69 и #76 закрыты. #28 и #80 открыты. PR #72, #73, #78 и #79 слиты. |

[PR #81](https://github.com/Antokolos/NLBNavigator/pull/81) · [PR CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46736210332) · [Post-merge CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46769654676) · [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80)

Локальные `/workspace/NLB` и `/workspace/NLBNavigator` в проверенном экземпляре были чистыми, но содержали старые ветки `work`. Для новой задачи бери отдельное рабочее дерево от свежепроверенного удалённого ref. Дерево приёмки #81 и промежуточные worktree #80 содержат исторические сборки и результаты. Старый `/workspace/nlb-dev` и старые CMake cache оставь вне цепочки новой сборки.

## 3. Старт в новом рабочем чате

1. Выбери опубликованный NLB-Developer. При аудите видна конфигурация `cecfgver_6b082a4d0d4481979bf856c1b38f5e5f`, ревизия спецификации 4. При старте проверь, что выбрана нужная версия и что `/workspace/nlb-developer-env-v1/activate.sh` относится к принятому префиксу.
2. Проверь чистоту checkout, реальные команды и версии, включая Java, Maven, GCC, CMake, Ninja, Python/Pillow, `sdl-instead`, X11 и D-Bus. Разрешённые абсолютные канонические пути определи до запуска тестов. Подготовь отдельные build, HOME, XDG, временные профили и результаты с существующим безопасным родителем. Инструменты C++ сверяй по четырём `SDL3*_DIR` и `ldd`, поскольку вывод pkg-config для SDL3 отличается.
3. Используй закреплённый Python/Pillow для графического профиля. При лимите 2 CPU начинай со сборки `--parallel 2` и последовательных GUI-прогонов. Проверяй Linux subreaper и pidfd. Для INSTEAD явно задавай бинарник из активного префикса и штатный `--isolated-x11` с уникальным `--output`. Используй отдельный D-Bus, Xvfb 1920×1080×24 с `-noreset` и профиль без доступа к реальному HOME.
4. Проверь пины и чистоту. Получай их в новой области, поскольку CI-скрипт удаляет несовпавшие каталоги. Для других книг сверяй подмодули рекурсивно. При свежем старте проверь Doctor и согласованный парный `wolfman-opening`. Результат открытия — фактические `0/0/0` SDL/INSTEAD/компаратора с первичными журналами.
5. Для изменения ядра, сохранений или раннера выбирай проверки по `KNOWLEDGE_TRANSFER_REPORT.md`. Для настройки среды используй `ENVIRONMENT_AUDIT_REPORT.md`. Любая полная локальная регрессия привязана к проверяемому SHA. Штатный CI следует после локальных проверок.

| Пин | SHA |
| --- | --- |
| Wolfman | `888b4b7a7a564693274f53341728ee9f3b4c2879` |
| INSTEAD export | `0db8d2c611faa596987baaf041763ef6c9282484` |
| Базовая тема | `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e` |

[ENVIRONMENT_AUDIT_REPORT.md](ENVIRONMENT_AUDIT_REPORT.md) · [KNOWLEDGE_TRANSFER_REPORT.md](KNOWLEDGE_TRANSFER_REPORT.md) · [Команды штатных прогонов и D1–D5](https://github.com/Antokolos/NLBNavigator/blob/b3102cf5dc771f062e8eed727d6b18c9dd85c28d/tests/differential/README.md)

## 4. Контракты и ссылки на первичные доказательства

- В NLBNavigator сохранить независимые `vn.portion` и `vn.screen`, слот версии 1, legacy-совместимость, подтверждение записи без закрытия choices, прямой `Session::load → save` и сохранение pending при неудачной загрузке. [Результаты регрессии pending](https://github.com/Antokolos/NLBNavigator/tree/7842393f6eb8ca13b0da06cdd6d9ed8a5f878ea3) · [Независимая приёмка #78](https://github.com/Antokolos/NLBNavigator/tree/66c53be3a60571fc5068c0c7f230a8b95ee4dd0f)
- В INSTEAD подтверждать фактические команды `save9` и свежие семантические снимки. При F8 пустой `rendered` допустим со свежей полной неизменной сценой. Для F9 нужны правильный слот и соответствующая сцена. Учитывать область монотонности `seq`. [Финальная приёмка #73](https://github.com/Antokolos/NLBNavigator/tree/701320437ec20168b299a1047c25e4f3789f363e) · [TSV нового процесса](https://github.com/Antokolos/NLBNavigator/blob/154c25d93030034e01672b820687975f851a58b6/runs/result/restart-load/instead-state.tsv)
- Для D1–D5 сохранять строгие коды, изолированные профили, native saves и разные исходы положительных и отрицательных проверок. D5a — ожидаемый отказ и `game_delivery: unobserved`. [Первичная матрица #81, 17 фаз и 16 сравнений](https://github.com/Antokolos/NLBNavigator/blob/7f1d5cc89540cd747a2e957f6436fa45d3730593/runs/result/save-load-summary.json)
- Для X11 разделять готовность окна, доставку ввода, Lua и захват. Не увеличивать тайм-ауты без замеров. В историческом CI зафиксирован `xwininfo -id X`. Механизм тайм-аута воспроизведён, источник `X` остаётся неизвестным. [Исторический исходный журнал](https://github.com/Antokolos/NLBNavigator/blob/66e8a77cb2dfc4f6ba9f90b5c6f30553dc4878ae/runs/stdout.log) · [Контроль на отвечавшем Xvfb](https://github.com/Antokolos/NLBNavigator/blob/e50974ddd35ca8b61c0f34fcb5b741385209ad2d/REVIEW_REPORT.md) · [Сводная локальная приёмка](https://github.com/Antokolos/NLBNavigator/blob/d2ff5aac1432866d76664ad193bdd73d56f2526d/REVIEW_REPORT.md)
- Для Maven сохранить изолированные настройки CA/Wagon и новый локальный кеш при холодной проверке. `asm-all:9.5.3` доступен через закреплённый маршрут JetBrains с разрешённым редиректом. [Схема Maven](https://github.com/Antokolos/NLBNavigator/blob/83261cb3d84a0fadedf0343c20c8febe52861205/CLOUD_SETUP.md)

При согласованных функциональных прогонах соблюдай `AGENTS.md`. Сохраняй распакованные первичные JSONL/TSV, отчёты и коды, хеши и существенные тестовые слоты в отдельной evidence-ветке. Защищённые refs, исходные книги, полные пользовательские профили и старые доказательства сохраняй. Не используй рекурсивную очистку существующих каталогов, `git clean -fdx`, `git reset --hard` или force-push.

## 5. Дальнейший план и границы

- Переход в новый чат из опубликованного NLB-Developer подтверждает перенос готового снимка. Холодная установка требует отдельной среды без снимка и с подтверждённо пустыми кешами.
- Для холодной приёмки запросить у Владельца санитизированные Install/Setup и Start/Maintenance, их проверенный ref или SHA-256, базовый образ, пакетный манифест и журнал. После согласования тестировать отдельно холодный Setup, затем новый чат из опубликованного кандидата.
- #28 остаётся общей задачей покрытия, #80 остаётся открытым после слияния #81. Интеграция D1–D5 в CI, RU/EN, ACHMAX и работы в UE требуют конкретного назначения и согласования. Linux-результаты относятся к проверенному Linux-профилю.
- После независимого ревью предложений и фактического применения утверждённых изменений подготовить **окончательный Handoff** с новой конфигурацией, точными refs, версиями и результатами обеих приёмок. До этого пользоваться данным предварительным текстом и двумя отчётами.
