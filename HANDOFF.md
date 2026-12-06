# Handoff — PR #84, уточнение селектора CI

Draft PR #84 на `7c67fc5cd3c2befbbde1be1018539bd39bed5849`,
main `d0a4b7cd843dc073f4944eca404cb9cf58390f24`. Первая штатная попытка CI №288 —
**PASS**, 29/29. Checkout `7ad57ecd499f26f34e1c13f994fdf58aa9c56d15`.

Селектор учитывает `instead_x11.py` и `tools/check_state_log.py` как
общие зависимости. Проверены изменение, удаление, переименование в Markdown,
docs-only и matrix-only. Локально прошли Python discovery, 17 статических фаз,
каталог, actionlint и git diff --check. Локальный runtime был принят
Ревьюером на `06eb0f5…`. [Проверка селектора](REVIEW_REPORT.md)

Для независимой проверки Тестировщику нужно сверить исходные артефакты именно этого SHA. Проверьте план на 22 маршрута, четыре сценария достижений, 17 фаз D1–D5 и оба вердикта пакета. В D5a сверьте раздельные потоки и строгий exit 1.
[Попытка 1](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/attempts/1) · [Сверка CI](ci/ci-readback.md)
· [Первичный пакет матрицы](https://github.com/Antokolos/NLBNavigator/actions/runs/47693502957/artifacts/16007405592)

Перед продолжением перечитайте AGENTS.md и CLAUDE.md, сверьте refs.
Первичные журналы публикуйте в отдельной evidence-ветке.
CI №286 и №287 сохраняются как исходные попытки. Ready и merge остаются
решениями Владельца. [Draft PR #84](https://github.com/Antokolos/NLBNavigator/pull/84)
