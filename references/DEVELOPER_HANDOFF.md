# Handoff · независимая холодная приёмка Draft PR №82

Работайте в ранее отказавшем контейнере Tester на точном HEAD `7908b0f0385e53e65a0256e815a8d31eff2b3d07`, база `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. Сверьте refs и полностью прочитайте `AGENTS.md` и `CLAUDE.md`. Статус Ready, merge и публикацию сред определяет Владелец. [Draft PR](https://github.com/Antokolos/NLBNavigator/pull/82) · [CI №284](https://github.com/Antokolos/NLBNavigator/actions/runs/47407431020) · [Исходная серия Tester](https://github.com/Antokolos/NLBNavigator/blob/68ebebb139e50852d8a1f2b3d40753944bc0fc99/REVIEW_REPORT.md) · [Результаты разработчика](REVIEW_REPORT.md)

У Developer оба профиля проверяются штатным рецептом. Независимая проверка Tester использует новую холодную установку, свежий build и ровно две заранее определённые штатные пары `wolfman-opening`, №1 и №2. Причина прежнего непостоянного тайм-аута SDL остаётся неизвестной. Здесь проверяется профилактический барьер и новый install key.

Из чистой оболочки задайте `NLB_REPO` на чистый отдельный checkout точного SHA. Создайте собственный приватный корень под `/workspace`, вне checkout и старых префиксов. Для входной проверки используйте применимые правила из `docs/cloud/CODEX_ENVIRONMENT.md`.

```bash
set -euo pipefail
umask 077
scratch=$(mktemp -d /workspace/nlb-pr82-tester-final.XXXXXXXX)
export NLB_CLOUD_ROOT="$scratch/prefix" NLB_RUN_ROOT="$scratch/runs"
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
cd "$NLB_REPO"
test "$(git rev-parse HEAD)" = "$NLB_CLOUD_RECIPE_REF"
test -z "$(git status --porcelain)"
bash tools/cloud/setup.sh --profile tester
bash tools/cloud/maintenance.sh --check tester
bash tools/cloud/doctor.sh
source "$NLB_CLOUD_ROOT/activate.sh"
run=$(bash tools/cloud/maintenance.sh --new-run)
bash tools/cloud/build.sh "$run/build"
export PLAYER="$run/build/nlb_sdl"
printf '%s\n' "$PLAYER"
```

Выполните обе заранее назначенные пары, каждую в собственной чистой оболочке с теми же `NLB_*` и `PLAYER`. Штатный smoke создаёт новый приватный каталог на каждый вызов. Сохраните первичные результаты пары №1 перед запуском пары №2. Если первая попытка завершилась отказом, сохраните его и зафиксируйте очистку процессов. При неопределённой очистке остановитесь и передайте блокер Ревьюеру.

```bash
# Выполнить один раз для пары №1, затем один раз для пары №2.
bash tools/cloud/smoke.sh "$PLAYER"
```

Для каждой пары нужны `0/0/0`, семь точных шагов, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. В stdout SDL и Doctor сверить готовность по EWMH и startup-маркеру. Если повторится тайм-аут SDL, сохранить `runner.log` при наличии частичного вывода, код и стадию отказа. Зафиксируйте полный HEAD, рецепт, сборку, версии, пины, обе команды, exit codes, исходные JSONL/TSV, журналы и отчёты, опубликуйте отдельную evidence-ветку по `AGENTS.md` и проверьте чтение через GitHub API.
