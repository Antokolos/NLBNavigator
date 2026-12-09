#!/usr/bin/env bash
set -euo pipefail
umask 077
work=$(cd -- "$(dirname -- "$0")" && pwd)
package="$work/evidence"
proof="$work/publication"
mkdir -m 700 "$proof"
url=https://github.com/Antokolos/NLBNavigator.git
repo=Antokolos/NLBNavigator
ref=refs/heads/evidence/issue-28-transition-state-audit-6320d47
main=6320d47c3ba55ffb7250af7ae80efd2c15a99871
refs=(refs/heads/main refs/heads/UE refs/pull/86/head refs/heads/test/issue-28-page42
      refs/heads/evidence/issue-28-page42-diagnostic-8986e01
      refs/heads/evidence/issue-28-page42-acceptance-2c78be0
      refs/heads/evidence/pr-84-tester-final-7c67fc5)
protected() { git ls-remote "$url" "${refs[@]}"; }
protected > "$proof/refs-before.txt"
grep -Fx "$main"$'\t'refs/heads/main "$proof/refs-before.txt"
grep -Fx 67f7de82bf8007c680908d98d0c8033517a52cde$'\t'refs/heads/UE "$proof/refs-before.txt"
grep -Fx 2c78be0d50a0a82a08e1ace6b4ffcc803b70d06d$'\t'refs/pull/86/head "$proof/refs-before.txt"
git ls-remote "$url" "$ref" > "$proof/target-before.txt"
test ! -s "$proof/target-before.txt"
cp "$proof/refs-before.txt" "$package/refs-publication-before.txt"
printf '%s\t%s\n' "$ref" absent > "$package/ref-absence-before.tsv"
hasher="$package/analysis/evidence-bytes.py"
required="$package/analysis/required.txt"
python3 -B "$hasher" prepare "$package"
git init --bare -q --template= "$proof/write.git"
git --git-dir="$proof/write.git" config --local core.autocrlf false
python3 -B "$hasher" index "$package" "$proof/write.git" "$proof/check-attr.log"
write_git=(git --git-dir="$proof/write.git" -c core.hooksPath=/dev/null
           -c user.name='NLBNavigator Tester' -c user.email='nlbnavigator-tester@users.noreply.github.com')
tree=$("${write_git[@]}" write-tree)
commit=$("${write_git[@]}" commit-tree "$tree" -m "Evidence for issue #28 P2 Wolfman transition and state audit")
printf '%s\n' "$commit" > "$proof/commit.txt"
printf '%s\n' "$tree" > "$proof/tree.txt"
python3 -B "$hasher" verify "$proof/write.git" "$commit" "$required" > "$proof/local-audit.json"
git ls-remote "$url" "$ref" > "$proof/target-last-before.txt"
test ! -s "$proof/target-last-before.txt"
GIT_TERMINAL_PROMPT=0 "${write_git[@]}" push --porcelain --no-follow-tags "$url" "$commit:$ref" > "$proof/push.log" 2>&1
git ls-remote --exit-code "$url" "$ref" > "$proof/remote-ref.txt"
grep -Fx "$commit"$'\t'"$ref" "$proof/remote-ref.txt"
git init --bare -q --template= "$proof/readback.git"
git --git-dir="$proof/readback.git" fetch --no-tags "$url" "$ref"
test "$(git --git-dir="$proof/readback.git" rev-parse FETCH_HEAD)" = "$commit"
python3 -B "$hasher" verify "$proof/readback.git" "$commit" "$required" > "$proof/remote-audit.json"
cmp "$proof/local-audit.json" "$proof/remote-audit.json"
protected > "$proof/refs-after.txt"
cmp "$proof/refs-before.txt" "$proof/refs-after.txt"
gh api "repos/$repo/git/ref/${ref#refs/}" --jq '{ref,sha:.object.sha}' > "$proof/api-ref.json"
gh api "repos/$repo/git/commits/$commit" --jq '{sha,tree:.tree.sha}' > "$proof/api-commit.json"
for f in REVIEW_REPORT.md HANDOFF.md SHA256SUMS.txt sources.json SPLIT_FILES.json; do
  gh api "repos/$repo/contents/$f?ref=$commit" --jq '{path,sha,download_url,size}' > "$proof/api-$f.json"
done
python3 -B - "$proof" "$commit" "$tree" <<'PY'
import json
import subprocess
import sys
from pathlib import Path
proof, commit, tree = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
r = json.loads((proof / "api-ref.json").read_bytes())
c = json.loads((proof / "api-commit.json").read_bytes())
assert r["sha"] == c["sha"] == commit and c["tree"] == tree
for api_file in sorted(proof.glob("api-*.*.json")):
    response = json.loads(api_file.read_bytes())
    blob = subprocess.check_output(["git", "--git-dir", str(proof / "readback.git"),
                                    "rev-parse", commit + ":" + response["path"]], text=True).strip()
    assert blob == response["sha"] and response["size"] > 0
local = json.loads((proof / "local-audit.json").read_bytes())
remote = json.loads((proof / "remote-audit.json").read_bytes())
result = {"branch": r["ref"], "commit": commit, "tree": tree, "local": local, "remote": remote,
          "git_hub_api_commit_verified": True, "git_hub_api_files": 5, "target_ref_created": True,
          "protected_refs_unchanged": True, "core.autocrlf": False}
(proof / "protocol.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(result, ensure_ascii=False))
PY
