set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
head=$(bash work/validate-final-ci-fix.sh | tee logs/ci81-final-preflight.log | tail -n 1)
test "$head" = "1159bade80646125925e2239c3715ecf87a4b0e5"
base=0ebc446998d627cdfa2d9efa76f88393cd136f2f
published=a6128e52a4007340db7a436b0c31fc5e9de2a49e
branch=fix/issue-80-instead-x11-stability
protected() {
    git -C repo-acceptance ls-remote origin refs/heads/main refs/heads/UE refs/pull/79/head \
        refs/heads/evidence/issue-80-x11-diagnostic-pass-0ebc446 \
        refs/heads/evidence/issue-80-x11-diagnostic-fail-0ebc446
}
protected > logs/ci81-final-protected.before
test "$(awk '$2=="refs/heads/main" {print $1}' logs/ci81-final-protected.before)" = "$base"
test "$(git -C repo-acceptance ls-remote origin "refs/heads/$branch" | cut -f1)" = "$published"
python3 work/render-final-matrix.py
bash work/publish-pr81-evidence.sh final-matrix "$head" out/d1-ci-fix logs/ci81-static-fix.patch logs/d1-ci-fix.exit
test "$(git -C repo-acceptance ls-remote origin "refs/heads/$branch" | cut -f1)" = "$published"
test "$(git -C repo-acceptance ls-remote origin refs/heads/main | cut -f1)" = "$base"
git -C repo-acceptance push origin "$head:refs/heads/$branch" 2>&1 | tee logs/ci81-final-push.log
test "$(git -C repo-acceptance ls-remote origin "refs/heads/$branch" | cut -f1)" = "$head"
protected > logs/ci81-final-protected.after
cmp logs/ci81-final-protected.before logs/ci81-final-protected.after
printf '%s\n' "$head" > logs/ci81-final-head-published
