# Handoff для независимого Tester · Draft PR #82

Прочитать полностью `AGENTS.md` и `CLAUDE.md`. Сверить точный дистанционный HEAD `63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b`, `main` `b3102cf5dc771f062e8eed727d6b18c9dd85c28d`. Старые данные `618c1f3` показывают исходный блокер и контролируемый эффект последующего старта. [Draft PR #82](https://github.com/Antokolos/NLBNavigator/pull/82) · [A/B Tester](https://github.com/Antokolos/NLBNavigator/blob/b6a1f2038652d8178a317986b3ad930c229d63f3/REVIEW_REPORT.md) · [Штатный CI точного HEAD](https://github.com/Antokolos/NLBNavigator/actions/runs/47305856936)

Работать именно в ранее отказавшем контейнере Tester. Рецепт среды сохранён. Можно использовать существующий проверенный префикс при штатном прохождении защит и `maintenance.sh --check tester`. Использовать свежий checkout точного HEAD и новый канонический `NLB_RUN_ROOT` вне checkout и префикса. `ready.json` и `manifest.json` править вручную не требуется. Все пользовательские профили должны быть тестовыми и уникальными.

Пример из чистого Bash после сверки абсолютных путей. `P` — существующий холодный префикс Tester, `O` — отдельный новый подготовленный корень прогонов. Запустить второй smoke после фиксации первого результата.

```bash
export NLB_REPO="$PWD" NLB_CLOUD_ROOT="$P" NLB_RUN_ROOT="$O"
export NLB_CLOUD_RECIPE_REF=63e01535f7e9bf8e8a8fe0c5ac7a67cad61d5c4b
bash tools/cloud/maintenance.sh --check tester
run=$(bash tools/cloud/maintenance.sh --new-run)
bash tools/cloud/build.sh "$run/build"
bash tools/cloud/smoke.sh "$run/build/nlb_sdl"
bash tools/cloud/smoke.sh "$run/build/nlb_sdl"
```

Для каждой пары отдельно зафиксировать `0/0/0`, семь шагов у обоих движков, `ok=true`, `errors=[]`, `clean=true`, `leftover=false`. Сохранить `openbox_ready` с путём маркера, затем `player_start`, `window_discovery` и `render_ready` на `title`. Любой отказ сохранить первично, сохраняя строгие проверки. Новый функциональный outcome публиковать в отдельной evidence-ветке по `AGENTS.md`. Ready, merge и публикация обновлённых сред остаются решениями Владельца. [Локальная приёмка Developer](REVIEW_REPORT.md)
