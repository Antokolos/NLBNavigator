# Приёмка page42 в Wolfman

**Локальный вердикт — PASS.** Тестировщик NLBNavigator, issue #28. Проверен точный HEAD `2c78be0d50a0a82a08e1ace6b4ffcc803b70d06d` от `main=8986e01ac9791854fe1093d2dd6527400178897a` в опубликованном Tester v2 `cecfgver_6b142e7e20488199b17762b68ca95ee2`. Полностью прочитаны AGENTS.md и CLAUDE.md на базе. Корень evidence-пакета — корень дерева Git. [Issue #28](https://github.com/Antokolos/NLBNavigator/issues/28) · [AGENTS.md](https://github.com/Antokolos/NLBNavigator/blob/8986e01ac9791854fe1093d2dd6527400178897a/AGENTS.md) · [CLAUDE.md](https://github.com/Antokolos/NLBNavigator/blob/8986e01ac9791854fe1093d2dd6527400178897a/CLAUDE.md)

## Что изменено

Сюжетный маршрут сохранил все 46 исходных шагов и их ID. Добавлены восемь проверок текста page42 и один терминальный шаг. Первый новый шаг повторно фиксирует первую порцию, сохраняя исходную контрольную точку выдачи достижения. После восьмой порции разрешён один щелчок до отдельного экрана конца. Ожидания основаны на закреплённой книге и независимой диагностической паре в обоих движках. [Диагностика на исходной базе](https://github.com/Antokolos/NLBNavigator/blob/fe44c8bcd93fa3ca7a4205fb50e2a171090e16df/REVIEW_REPORT.md) · [Положительный маршрут](positive-route.json) · [Изменённые файлы](files.stdout)

Прежние 46 шагов сохранены побайтно в отдельном тестовом префиксе. Файл даёт штатному CI стабильный маршрут для проверки SHA-256 `award` и `reaward`. Тест достижений проверяет точное совпадение файла с началом сюжета и уникальность якорей. `readback` и `clean` завершаются на исходном 42-м шаге. Изменения ограничены тестовым маршрутом, тестовым префиксом, помощником, его тестами и контрольной точкой в TESTING_PROGRESS.md. [Команда выбора CI](ci-selector.stdout)

## Фактические проверки

| Проверка | Результат | Доказательства |
|---|---|---|
| Свежая сборка и CTest | Три цели собраны, CTest 19/19, exit 0 | [Манифест](build-manifest.json) · [CTest](ctest.stdout) |
| Каталог и маршрутные проверки | 22/22, все exit 0 | [Каталог](validate-catalog.stdout) · [Штатные --check](route-check/) |
| Python | 246 успешных, 18 Windows-пропусков, exit 0 | [Вывод unittest](python.stderr) |
| Отрицательный контроль | Статический разбор exit 0, SDL exit 1 по ожидаемому `hp=1` вместо наблюдаемого `hp=2` на `page42-portion-1`, без тайм-аута | [Исход](negative-verdict.json) · [stderr](negative/supervision/logs/nlbnavigator/stderr.log) · [Отчёт раннера](negative/route-report.json) |
| Положительная пара | INSTEAD / NLBNavigator / compare — 0/0/0, `ok=true`, `errors=[]` | [Сравнение](positive/comparison-report.json) · [Порции](page42-observed.json) · [Первичные трассы и кадры](positive/) |
| Достижения | `award` / `readback` / `clean` / `reaward` — 0/0/0/0, проверены штатным `verify_achievement` | [Вывод помощника](achievements/supervision/logs/achievement/stdout.log) · [TSV и platform.log](achievements/) · [Сверка](achievement-verdict.json) |
| Заявленное покрытие | 54/54 UUID, 22 RU-маршрута, 771 раскрытый шаг, 54 перехода `advance_until`, 6/6 уникальных терминальных UUID | [Coverage JSON](coverage.json) · [Coverage Markdown](coverage.md) · [Сводка определений](coverage-audit.json) |

В обоих движках измерены индексы 0–7, проверены совпадающий текст после типографики, фоны `42.png` и `images/42.jpg`, шесть переменных и тот же UUID. На восьмой порции SDL остаётся на `page` при `finished=true`. После щелчка SDL показывает `finished`, а INSTEAD — `choices` с кнопкой «Попробовать ещё раз». Сравнительные пиксельные показатели справочные. [SDL-кадр конца](positive/nlbnavigator/page42-end-screen.png) · [Кадр INSTEAD](positive/instead/page42-end-screen.png)

Локальная функциональная проверка охватывает page42, адресный отрицательный контроль и четыре SDL-сценария достижений. Полный каталог и D1–D5 не запускались локально. Заявленное покрытие относится к UUID из определений. EN, другие книги и междвижковый паритет достижений входят в оставшийся объём issue #28. [Коды завершения](exit-codes.tsv)

Файлы из временного tmpfs скопированы в evidence до выхода процесса. У крупных журналов порядок частей, размер и SHA-256 исходного файла указаны в `SPLIT_FILES.json`. Проверяются состав Git tree, байты всех blobs и восстановление разделённых файлов. [Контрольные суммы](SHA256SUMS.txt) · [Метаданные](metadata.json) · [Handoff](HANDOFF.md)
