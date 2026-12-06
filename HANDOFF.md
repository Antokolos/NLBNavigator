# Handoff — PR #84, транспорт Xvfb

Draft PR #84 на `06eb0f51d735decebc2c5efb1ddfa35ed75ad283`, main `d0a4b7cd843dc073f4944eca404cb9cf58390f24`.
Локальная приёмка Developer v2 — PASS. 17 фаз, 16 passed, один
expected_rejection, 34 исхода и 16 сравнений. Перенесённый пакет подтверждён
локальным Report. [Локальные первичные данные](matrix)

Первая штатная попытка CI №287 — PASS, checkout `4900b0b5f3a7533a6f32d793b427da1fe8f10cf8`.
Передать результат Ревьюеру для независимой сверки. Решения о Ready и merge принимает Владелец.
[Попытка 1](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/attempts/1) · [Сверка CI](ci/ci-readback.md)

Для независимой проверки Ревьюеру нужно скачать оригинальный ZIP Actions, сверить
SHA-256 с GitHub digest и проверить launch/xvfb-transport и первичные stderr
D5a обоих движков. Подтвердить exit 37 и очистку в preflight, exit 1 и
раздельные потоки в D5a, вспомогательную проверку SDL и X11 для INSTEAD.
Сверить четыре сценария достижений и вердикты Report и Differential gate.
[Оригинальный ZIP](https://github.com/Antokolos/NLBNavigator/actions/runs/47584561274/artifacts/15960382877)
· [Метаданные и digest](ci/ci-artifacts.json)

Перед продолжением перечитать AGENTS.md и CLAUDE.md и сверить refs.
Первичные журналы публиковать в отдельной evidence-ветке. Строгий D5a
использует раздельные stdout и stderr, вспомогательную проверку SDL и
подтверждённую отправку F9 с `game_delivery: unobserved`.
Исторический CI №286 сохраняется как первая попытка с отказом.
[Диагностика CI №286](https://github.com/Antokolos/NLBNavigator/blob/05765ec23c1cdd47dd850de0e28b9b1c84b399a5/REVIEW_REPORT.md)
