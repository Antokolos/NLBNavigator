set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
name=$1
tested=$2
source=$3
shift 3
repo=https://github.com/Antokolos/NLBNavigator.git
branch="evidence/issue-80-x11-$name-${tested:0:7}"
git -C repo-final ls-remote origin refs/heads/main refs/heads/UE refs/pull/79/head refs/heads/fix/issue-80-instead-x11-stability > "logs/$name-protected.before"
python3 work/evidence.py "$name" "$tested" "$source" "$@"
dir="$root/evidence-$name"
(
    cd "$dir"
    sha256sum -c SHA256SUMS.txt > "$root/logs/$name-checksums.log"
    test -z "$(find . -type l -print -quit)"
    if rg -l -e 'Authorization: (Bearer|Basic)' -e 'github_pat_[[:alnum:]_]+' -e 'gh[pousr]_[[:alnum:]]{30,}' -e 'BEGIN [A-Z ]*PRIVATE KEY' . > "$root/logs/$name-secret-scan.log"; then
        exit 1
    fi
    git init -q
    git add --all
    git -c user.name='OpenAI Codex' -c user.email=codex@users.noreply.github.com -c commit.gpgsign=false \
        commit -qm "Опубликовать доказательства X11 для issue #80 ($name)"
    sha=$(git rev-parse HEAD)
    rc=0
    git ls-remote --exit-code "$repo" "refs/heads/$branch" > "$root/logs/$name-existing.txt" 2>&1 || rc=$?
    test "$rc" = 2
    git push "$repo" "HEAD:refs/heads/$branch" 2>&1 | tee "$root/logs/$name-push.log"
    test "$(git ls-remote "$repo" "refs/heads/$branch" | cut -f1)" = "$sha"
    printf '%s\n' "$sha" > "$root/logs/$name-evidence-sha"
    printf '%s\n' "$branch" > "$root/logs/$name-evidence-ref"
    for path in REVIEW_REPORT.md metadata.json SHA256SUMS.txt; do
        curl -fsS --max-time 20 "https://api.github.com/repos/Antokolos/NLBNavigator/contents/$path?ref=$sha" |
            jq -er .content | base64 -d | cmp "$path" -
    done
)
git -C repo-final ls-remote origin refs/heads/main refs/heads/UE refs/pull/79/head refs/heads/fix/issue-80-instead-x11-stability > "logs/$name-protected.after"
cmp "logs/$name-protected.before" "logs/$name-protected.after"
cat "logs/$name-evidence-ref" "logs/$name-evidence-sha"
