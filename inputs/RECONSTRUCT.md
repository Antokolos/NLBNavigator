# Issue #87 revised candidate reconstruction

Use a fresh isolated checkout. The main baseline is 6320d47c3ba55ffb7250af7ae80efd2c15a99871 (tree 44d24df0c2540c1bf69de041def9685b10673a08). The revision patch applies to the previous candidate 14a42ad61f56e48814b57d16439af1b91fb4977b (tree 12c196a90e8e92cc6ad73c9b5300744ff16f2acf). The original patch is available as an ordinary Git blob on published evidence commit 7ecb16a145eae925cc6c8d8cd3c3948d0ddd4348.

Set revision to the absolute path to the patch from this package. Run from a new working directory with Git, curl, sha256sum and a POSIX shell.

~~~bash
set -eu
revision=/absolute/path/to/issue-87-protocol-v1-revision.patch
curl -fsSL https://raw.githubusercontent.com/Antokolos/NLBNavigator/7ecb16a145eae925cc6c8d8cd3c3948d0ddd4348/issue-87-protocol-v1.patch -o original.patch
printf '%s  %s\n' '1d77bdee239dd95eeccca5ee0ae57a4d73087d5d3e786a6707deffcf7561c005' original.patch | sha256sum -c -
printf '%s  %s\n' '56aa781d8bda9851f323a03280660d5f83bc83ec83861b5d5b3a3a6511fffbfd' "$revision" | sha256sum -c -
git init --template= repo
git -C repo fetch --depth=1 --no-tags https://github.com/Antokolos/NLBNavigator.git 6320d47c3ba55ffb7250af7ae80efd2c15a99871
git -C repo -c core.autocrlf=false checkout --detach FETCH_HEAD
test "$(git -C repo rev-parse HEAD)" = 6320d47c3ba55ffb7250af7ae80efd2c15a99871
apply_patch_at() {
  env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_AUTHOR_DATE \
    GIT_COMMITTER_NAME='NLB Developer' GIT_COMMITTER_EMAIL='nlb-developer@users.noreply.github.com' \
    GIT_COMMITTER_DATE="$1" \
    git -C repo -c core.hooksPath=/dev/null -c core.autocrlf=false -c commit.gpgSign=false am "$2"
}
apply_patch_at '2026-12-11T05:16:52+06:00' "$(pwd)/original.patch"
test "$(git -C repo rev-parse HEAD)" = 14a42ad61f56e48814b57d16439af1b91fb4977b
test "$(git -C repo rev-parse 'HEAD^{tree}')" = 12c196a90e8e92cc6ad73c9b5300744ff16f2acf
apply_patch_at '2026-12-11T15:12:38+06:00' "$revision"
test "$(git -C repo rev-parse HEAD)" = cd961fac8d79d07561ff4c153ae52b9ccf69c536
test "$(git -C repo rev-parse 'HEAD^{tree}')" = 897583e07ffd2b662fe4faeccda12fbd18bd01a4
~~~

Both patches carry author NLB Developer <nlb-developer@users.noreply.github.com> and their original author dates. The procedure repeats the committer dates separately. I replayed both exact patches from the baseline and confirmed the final commit and tree. The independent review target is the revised candidate SHA.
