set -euo pipefail
w=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$w"
while [ ! -r logs/accepted-catalog-parallel.exit ]; do sleep 5; done
test "$(cat logs/accepted-catalog-parallel.exit)" = 0
head=a6128e52a4007340db7a436b0c31fc5e9de2a49e
base=0ebc446998d627cdfa2d9efa76f88393cd136f2f
test "$(git -C repo-acceptance rev-parse HEAD)" = "$head"
test -z "$(git -C repo-acceptance status --porcelain=v1 --untracked-files=all)"
test "$(git -C repo-acceptance ls-remote origin refs/heads/main | cut -f1)" = "$base"
git -C repo-acceptance diff --check "$base"...HEAD
for dir in pins/wolfman /workspace/nlb-issue80.vcv8HaXm/pins/{export,instead}; do
    test -z "$(git -C "$dir" status --porcelain=v1 --untracked-files=all)"
done
source /workspace/nlb-developer-env-v1/activate.sh
export HOME="$w/home" TMPDIR="$w/tmp" PYTHONDONTWRITEBYTECODE=1
python3 work/verify-fresh-display-equivalence.py
python3 work/summarize-acceptance.py
python3 - <<'PY'
from pathlib import Path
import json
root=Path.cwd()
r=json.loads((root/"logs/accepted-results.json").read_text())
c=r["catalog"]
assert c["pairs"]==c["passed"]==22 and all(x["codes"]==[0,0,0] for x in c["routes"])
assert r["fresh_display_equivalence"]["verified"]==52
routes="\n".join(f"| {x['route']} | {x['checkpoints']} | 0/0/0 |" for x in c['routes'])
(root/"work/report-catalog-pass.md").write_text(f"""# Issue #80. Полный парный каталог Wolfman

Физические прогоны выполнены на HEAD `{r['head']}`. База
`0ebc446998d627cdfa2d9efa76f88393cd136f2f`. Роль Разработчик.
AGENTS.md и CLAUDE.md прочитаны полностью.

22/22 пары, все коды 0/0/0. Контрольных точек {c['checkpoints']},
текстовых сравнений {c['text_pairs']}, сверок advance_until {c['advance_pairs']}.
Оба раннера проверены до запуска компаратора. Пары выполнялись на
отдельных Xvfb и D-Bus, с закреплёнными данными и уникальными профилями.

После этой ревизии изменились только проверка устаревшего EWMH-свойства
и её unit-тест. Файл fresh-display-equivalence.json воспроизводит
по 52 первичным журналам неизменность команд и вердиктов старта на свежем
дисплее, включая все 22 прогона INSTEAD из каталога. Физические результаты
в этой ветке остаются привязаны к исходному HEAD, а не к более позднему SHA.

| Маршрут | Контрольные точки | Коды INSTEAD / SDL / сравнение |
|---|---:|---|
{routes}

Файлы с суффиксами .part-001 и далее объединяются побайтно по номеру.
Handoff. Issue #80, финальный HEAD `{r['final_head']}`. Доказательства
сохраняются по AGENTS.md. [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80)
""")
PY
bash work/publish-evidence.sh catalog-pass 9128ff704d1d03d51a951fd0b599d76f75004053 out/accepted/catalog-parallel logs/accepted-catalog-parallel.command logs/accepted-catalog-parallel.log logs/accepted-catalog-parallel.exit logs/fresh-display-equivalence.json
python3 work/prepare-final-report.py
git -C repo-acceptance diff "$base"...HEAD > logs/final-diff.patch
bash work/publish-evidence.sh final-pass "$head" out/exact-controls-pass logs/accepted-results.json logs/fresh-display-equivalence.json logs/accepted-build-inputs.txt logs/accepted-versions.log logs/accepted-serial-metrics.json logs/accepted-pressure-metrics.json logs/final-diff.patch
python3 work/pr80-description.py "Штатный CI ожидает создания Draft PR." > work/PR_BODY.md
branch=fix/issue-80-instead-x11-stability
test "$(git -C repo-acceptance ls-remote origin refs/heads/main | cut -f1)" = "$base"
test -z "$(git -C repo-acceptance ls-remote origin "refs/heads/$branch")"
git -C repo-acceptance push origin "HEAD:refs/heads/$branch" 2>&1 | tee logs/final-functional-push.log
test "$(git -C repo-acceptance ls-remote origin "refs/heads/$branch" | cut -f1)" = "$head"
printf '%s\n' "$head" > logs/functional-head-published
