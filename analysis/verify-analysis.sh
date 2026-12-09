#!/usr/bin/env bash
set -euo pipefail
umask 077
w=$(cd -- "$(dirname -- "$0")" && pwd)
e="$w/evidence"
p=/workspace/nlb-cloud/v1
cd "$w/checkout"
source tools/cloud/dependencies.lock
py="$PYTHON_HOME/bin/python3"
run() {
  local name=$1 rc=0
  shift
  printf '%q ' "$@" > "$e/$name.command.txt"
  printf '\n' >> "$e/$name.command.txt"
  "$@" > "$e/$name.stdout" 2> "$e/$name.stderr" || rc=$?
  printf '%s\t%s\n' "$name" "$rc" >> "$e/exit-codes.tsv"
  return "$rc"
}
run analyzer-tests "$py" -B -m unittest discover -s "$e/analysis" -v
run analyzer-a bash "$w/audit-run.sh" "$w/result-a"
run analyzer-b bash "$w/audit-run.sh" "$w/result-b"
cp "$e/coverage-baseline.json" "$w/result-a/"
cp "$e/coverage-baseline.json" "$w/result-b/"
run gaps-a "$py" -B "$e/analysis/gaps.py" "$w/result-a"
run gaps-b "$py" -B "$e/analysis/gaps.py" "$w/result-b"
run reproducibility diff -qr "$w/result-a" "$w/result-b"
(cd "$w/result-a" && sha256sum -- * > "$e/reproducibility.outputs.sha256")
broken=$(mktemp -d "$w/negative-book.XXXXXXXX")
cp -a "$p/test-data/wolfman/"{pages,objs,vars,startpoint} "$broken"
badpath=$(find "$broken/pages" -type f -path '*/links/*/target' -printf '%P\n' | LC_ALL=C sort | sed -n '1p')
test -n "$badpath"
printf '%s\t%s\n' 'removed native link target only on isolated copy' "$badpath" > "$e/negative-control.input.tsv"
rm -- "$broken/pages/$badpath"
rc=0
run negative-control "$py" -B "$e/analysis/audit.py" --inventory-only --repo "$w/checkout" --book "$broken" \
    --export "$p/test-data/instead-am_i_a_monster_vn" --pages "$e/nlb-pages.json" \
    --baseline "$e/coverage-baseline.json" --out "$w/negative-output" || rc=$?
test "$rc" -eq 1
grep -F 'ValueError: Native link ID/path drift' "$e/negative-control.stderr" > "$e/negative-control.expected.txt"
printf 'negative-control-verdict\t0\n' >> "$e/exit-codes.tsv"
cp "$w/result-a/"*.json "$w/result-a/gaps.md" "$e/"
run git-evidence-input-delta git diff --name-status 7c67fc5cd3c2befbbde1be1018539bd39bed5849 HEAD -- Source tools/cloud tests/differential .github/workflows
run base-p1-engine-delta git diff --name-status 8986e01ac9791854fe1093d2dd6527400178897a HEAD -- Source tools/cloud .github/workflows
run checkout-after git --no-optional-locks status --porcelain --untracked-files=all
test ! -s "$e/checkout-after.stdout"
run ci294 gh api repos/Antokolos/NLBNavigator/actions/runs/48301396488/jobs --paginate --jq '[.jobs[]|{name,conclusion}]'
run ci290 gh api repos/Antokolos/NLBNavigator/actions/runs/47829263010/jobs --paginate --jq '[.jobs[]|{name,conclusion}]'
for runid in 48301396488 47829263010; do
    run "ci-$runid" gh api "repos/Antokolos/NLBNavigator/actions/runs/$runid" --jq '{id,run_number,run_attempt,head_sha,status,conclusion,html_url}'
done
(cd "$p" && sha256sum ready.json manifest.json recipe-ref) > "$e/final-prefix.sha256"
(cd "$e" && sha256sum -c final-prefix.sha256) > "$e/final-prefix.readback.txt"
