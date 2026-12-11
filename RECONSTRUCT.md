# Reconstruct the issue #87 candidate

Base commit 6320d47c3ba55ffb7250af7ae80efd2c15a99871, tree 44d24df0c2540c1bf69de041def9685b10673a08.
Candidate commit 14a42ad61f56e48814b57d16439af1b91fb4977b, tree 12c196a90e8e92cc6ad73c9b5300744ff16f2acf.
Use the original patch bytes. Author and committer were NLB Developer <nlb-developer@users.noreply.github.com>, dated 2026-12-11T05:16:52+06:00. The patch carries the author fields. Set committer identity and timestamp explicitly.

From a fresh working directory with Git and a POSIX shell (Git Bash or WSL on Windows), replace the patch path with an absolute path. Do not apply on a moving branch tip.

~~~bash
set -eu
patch=/absolute/path/to/issue-87-protocol-v1.patch
printf '%s  %s\n' '1d77bdee239dd95eeccca5ee0ae57a4d73087d5d3e786a6707deffcf7561c005' "$patch" | sha256sum -c -
git init --template= repo
git -C repo fetch --no-tags --depth=1 https://github.com/Antokolos/NLBNavigator.git 6320d47c3ba55ffb7250af7ae80efd2c15a99871
git -C repo -c core.autocrlf=false checkout --detach FETCH_HEAD
test "$(git -C repo rev-parse HEAD)" = 6320d47c3ba55ffb7250af7ae80efd2c15a99871
env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_AUTHOR_DATE \
  GIT_COMMITTER_NAME='NLB Developer' GIT_COMMITTER_EMAIL='nlb-developer@users.noreply.github.com' \
  GIT_COMMITTER_DATE='2026-12-11T05:16:52+06:00' \
  git -C repo -c core.hooksPath=/dev/null -c core.autocrlf=false \
    -c commit.gpgSign=false am "$patch"
test "$(git -C repo rev-parse HEAD)" = 14a42ad61f56e48814b57d16439af1b91fb4977b
test "$(git -C repo rev-parse 'HEAD^{tree}')" = 12c196a90e8e92cc6ad73c9b5300744ff16f2acf
test "$(git -C repo rev-parse 'HEAD^')" = 6320d47c3ba55ffb7250af7ae80efd2c15a99871
~~~

For the independent acceptance run use the platform commands in docs/team-protocol/ADOPTION.md and record the immutable candidate SHA above.
