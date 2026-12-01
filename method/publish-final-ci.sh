set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
head=1159bade80646125925e2239c3715ecf87a4b0e5
test "$(cat logs/ci81-final-watch.exit)" = 0
test "$(cat logs/ci81-final-id)" = 46736210332
jq -e --arg head "$head" '
   .head_sha==$head and .id==46736210332 and .run_attempt==1 and
   .event=="pull_request" and .status=="completed" and .conclusion=="success"
' logs/ci81-final-run.json
jq -e '.total_count==28 and all(.jobs[];.conclusion=="success")
  and any(.jobs[];.name=="Differential gate" and .conclusion=="success")' logs/ci81-final-jobs.json
cat > work/report-final-ci.md <<'EOF'
# Штатный CI Draft PR #81

[GitHub Actions 46736210332](https://github.com/Antokolos/NLBNavigator/actions/runs/46736210332),
попытка 1, событие pull_request. Точный HEAD
`1159bade80646125925e2239c3715ecf87a4b0e5`, база
`0ebc446998d627cdfa2d9efa76f88393cd136f2f`. Прогон завершился
`success`, 28/28 заданий успешны, включая 22 маршрута Wolfman,
Achievement persistence и Differential gate.

Проверена временная merge-ревизия GitHub
`83120be64ad695928b204c64358030d969fa07dd`. У неё заявленные база и
HEAD, а дерево `a26e9dd4026e08bff52e9c96f87c48fb5ad651a7` совпадает с
проверенным рабочим HEAD.

Статическое задание выполнило 193 успешных теста, пропустило 21 и
проверило 22 маршрута каталога. Локально с Pillow прошли 196 тестов,
18 пропущены.

- [Исходный ответ API о прогоне](extra/ci81-final-run.json).
- [Первичные результаты всех заданий](extra/ci81-final-jobs.json).
- [Журнал статического задания](runs/validate/stdout.log).
- [Merge-ревизия и дерево](extra/ci81-final-merge-commit.json).
- [Наблюдение до завершения](extra/ci81-final-watch.log).
- [Первичный журнал предыдущего отказа без Pillow](https://github.com/Antokolos/NLBNavigator/blob/2ddd501a3009a7974197f6b9f80d614fc787402a/runs/stdout.log).
- [Полная локальная матрица D1–D5](https://github.com/Antokolos/NLBNavigator/blob/7f1d5cc89540cd747a2e957f6436fa45d3730593/REVIEW_REPORT.md).

Handoff. Сверить точный SHA Draft PR #81, результат штатного CI и
отдельные evidence-ветки по AGENTS.md. Решения о Ready, merge и закрытии
issue #80 принимает Владелец.
EOF
bash work/publish-pr81-evidence.sh final-ci "$head" out/final-ci logs/ci81-final-run.json logs/ci81-final-jobs.json logs/ci81-final-watch.log logs/ci81-final-watch.exit logs/ci81-final-merge-commit.json
