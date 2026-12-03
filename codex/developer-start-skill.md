# Start skill — NLB-Developer

Работай с существующими checkout `/workspace/NLB` и `/workspace/NLBNavigator`. Сверь удалённые refs и рабочие деревья, прочитай целиком `AGENTS.md` и `CLAUDE.md` NLBNavigator и `CLAUDE.md` NLB. Роль и область изменений определяет поручение Владельца.

Открой чистую Bash-сессию. Убедись, что опубликованная среда содержит подготовленный профиль Developer, и проверь установленную ревизию рецепта.

```bash
set -euo pipefail
export NLB_REPO=/workspace/NLBNavigator
export NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1
export NLB_RUN_ROOT=/workspace/nlb-cloud/runs
cd "$NLB_REPO"
test -f "$NLB_CLOUD_ROOT/recipe-ref" && test ! -L "$NLB_CLOUD_ROOT/recipe-ref"
export NLB_CLOUD_RECIPE_REF="$(cat "$NLB_CLOUD_ROOT/recipe-ref")"
[[ "$NLB_CLOUD_RECIPE_REF" =~ ^[a-f0-9]{40}$ ]]
git cat-file -e "$NLB_CLOUD_RECIPE_REF^{commit}"
git diff --quiet "$NLB_CLOUD_RECIPE_REF" -- tools/cloud tests/differential/save_load_process.py
test -z "$(git --no-optional-locks status --porcelain -- tools/cloud tests/differential/catalog.json tests/differential/save_load_process.py)"
bash tools/cloud/maintenance.sh --check developer
source "$NLB_CLOUD_ROOT/activate.sh"
```

При ошибке сохрани код и путь к диагностике, сообщи версию опубликованной среды. Базу и кеши не ремонтируй во время старта. Используй новый build и приватные HOME/XDG через профильные команды. При входной приёмке запусти `build.sh`, CTest, Python, Lua lifecycle, валидатор и `smoke.sh` по руководству. Для NLB выполни `nlb-maven.sh /workspace/NLB <проверенный-полный-SHA>` после сверки origin/master. Эта команда использует изолированные исходники, Maven-кеш, truststore, настройки прокси и книги.

Для каждой задачи выбирай объём проверок по изменённому контракту. Фиксируй точный SHA, команды и коды, сохраняй штатные исходные журналы по `AGENTS.md`. Сюжетные серии и полная D1–D5 запускаются по отдельному поручению. [Руководство](https://github.com/Antokolos/NLBNavigator/blob/dd97e63ac3b40dfd155e4b201d416eaefeb3fbff/docs/cloud/CODEX_ENVIRONMENT.md)
