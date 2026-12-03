#!/usr/bin/env bash
set -euo pipefail
while IFS= read -r -d '' path; do bash -n "$path"; printf '%s OK\n' "$path"; done < <(find tools/cloud -type f -name '*.sh' -print0 | sort -z)
python3 -B - <<'PY'
from pathlib import Path
paths = sorted(Path("tools/cloud").rglob("*.py"))
paths += sorted(Path("tests/differential").rglob("*.py"))
for path in paths:
    compile(path.read_bytes(), str(path), "exec")
    print(f"{path} OK")
PY
git diff --check b3102cf5dc771f062e8eed727d6b18c9dd85c28d..HEAD
git diff --check
git status --porcelain
printf 'bash -n, Python compile, оба git diff --check: OK\n'
