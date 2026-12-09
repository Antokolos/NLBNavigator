#!/usr/bin/env bash
set -euo pipefail
e=evidence
for n in a b; do
  cmd=(bash audit-run.sh "final-$n")
  printf '%q ' "${cmd[@]}" > "$e/final-$n.command.txt"
  printf '\n' >> "$e/final-$n.command.txt"
  "${cmd[@]}" > "$e/final-$n.stdout" 2> "$e/final-$n.stderr"
  printf 'final-%s\t0\n' "$n" >> "$e/exit-codes.tsv"
  cp "$e/coverage-baseline.json" "final-$n/"
  python3 -B "$e/analysis/gaps.py" "final-$n"
done
diff -qr final-a final-b > "$e/final-comparison.stdout"
printf 'final-comparison\t0\n' >> "$e/exit-codes.tsv"
(cd final-a && sha256sum -- * > "../$e/reproducibility.outputs.sha256")
cp final-a/*.json final-a/gaps.md "$e/"
