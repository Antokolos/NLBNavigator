#!/usr/bin/env bash
# Подтвердить неизменность обеих установок и рабочего дерева.
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
python3 -B "$root/audit/inventory-prefix.py" after
cmp "$root/inventory-new-before.jsonl" "$root/inventory-new-after.jsonl"
sha256sum "$root/inventory-new-before.jsonl" "$root/inventory-new-after.jsonl"
for file in ready.json manifest.json profile recipe-ref; do
    cmp "$root/before-markers/$file" "$root/prefix/$file"
    sha256sum "$root/prefix/$file"
done
python3 -B "$root/inventory-old.py" after-acceptance
cmp "$root/inventory-after-setup.jsonl" "$root/inventory-after-acceptance.jsonl"
cmp "$root/inventory-after-acceptance.jsonl" /workspace/pr82-sdl-ab-63e0153.QG01KoiT/inventory-after-setup.jsonl
printf 'Обе инвентаризации и метаданные совпали.\n'
git --no-optional-locks diff --check
git --no-optional-locks diff --check b3102cf5dc771f062e8eed727d6b18c9dd85c28d..HEAD
test "$(git rev-parse HEAD)" = 7908b0f0385e53e65a0256e815a8d31eff2b3d07
test -z "$(git --no-optional-locks status --porcelain --untracked-files=all)"
printf 'git diff --check exit=0. Checkout чистый.\n'
