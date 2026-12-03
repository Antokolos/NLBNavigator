# Start skill — NLBNavigator (Tester)

Работай с существующим checkout `/workspace/NLBNavigator`. Сверь удалённые refs и рабочее дерево, прочитай целиком `AGENTS.md` и `CLAUDE.md`. Тестируй порученный SHA. Изменения исходников плеера, штатного раннера, CI и пинов относятся к отдельному поручению Владельца.

Открой чистую Bash-сессию. Убедись, что опубликован профиль Tester, и проверь установленную ревизию рецепта.

```bash
set -euo pipefail
export NLB_REPO=/workspace/NLBNavigator
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=618c1f30d54d77b75d9b6710dbc0be0ac094e376
cd "$NLB_REPO"
[[ "$NLB_CLOUD_RECIPE_REF" =~ ^[a-f0-9]{40}$ ]]
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- tools/cloud tests/differential/save_load_process.py
test -z "$(git --no-optional-locks status --porcelain -- tools/cloud tests/differential/catalog.json tests/differential/save_load_process.py)"
bash tools/cloud/maintenance.sh --check tester
source "$NLB_CLOUD_ROOT/activate.sh"
```

При ошибке сохрани код и путь к диагностике, сообщи версию опубликованной среды. Базу и кеши не ремонтируй во время старта. При входной приёмке собери свежий плеер из проверяемого SHA и выполни CTest, Python, Lua lifecycle, валидатор и один парный `wolfman-opening` по руководству. Для прогонов используй отдельные профили, код каждого движка и строгую семантику. Ожидаемый отказ D5a и сравнительные пиксельные метрики интерпретируй по документации раннера. Прикладывай текстовые первичные журналы по `AGENTS.md`. [Руководство](https://github.com/Antokolos/NLBNavigator/blob/618c1f30d54d77b75d9b6710dbc0be0ac094e376/docs/cloud/CODEX_ENVIRONMENT.md)
