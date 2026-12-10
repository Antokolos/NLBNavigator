#!/usr/bin/env bash
set -euo pipefail
umask 077
w=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd "$w"
d=a98b9af9f98368cae5fa5dc82d0bb772b005d0de
base=6320d47c3ba55ffb7250af7ae80efd2c15a99871
expected=1bb09eae84159944b37fc343814ee5ba89fe36a9
tree=9e4f903b4a4490a9a6ec48f62a92cdf1837ca217
legacy=/workspace/work/wolfman-p2.9VCp07Za/checkout
e="$w/evidence"
mkdir "$e/logs"
cat > required-dev.txt <<'LIST'
SHA256SUMS.txt
RECONSTRUCT.md
REVIEW_REPORT.md
HANDOFF.md
metadata.json
wolves-entry.patch
repro/verify.py
repro/run-positive.sh
repro/run-controls.sh
repro/make-fixtures.py
repro/cancel.lua
LIST
source "$w/log.sh"
printf 'step\texit\n' > "$e/exit-codes.tsv"
run developer-raw python3 -B /workspace/work/page42.pn8LWpsC/evidence-bytes.py verify "$w/developer.git" "$d" "$w/required-dev.txt"
run remote-refs git ls-remote --refs https://github.com/Antokolos/NLBNavigator.git refs/heads/main refs/heads/UE refs/heads/evidence/issue-28-wolves-entry-1bb09ea
grep -Fx "$base"$'\t'refs/heads/main "$e/logs/remote-refs.stdout"
grep -Fx "$d"$'\t'refs/heads/evidence/issue-28-wolves-entry-1bb09ea "$e/logs/remote-refs.stdout"
root=$(mktemp -d /dev/shm/nlb-wolves-accept.XXXXXXXX)
test "$(realpath -e "$root")" = "$root"
test "$(stat -f -c %T "$root")" = tmpfs
test "$(stat -c '%a' "$root")" = 700
printf '%s\n' "$root" > "$w/runtime-path.txt"
mkdir -m 700 "$root"/{tmp,home,developer,fixtures}
run clone git clone -q --shared --no-checkout "$legacy" "$root/repo"
run checkout git -C "$root/repo" -c core.autocrlf=false switch -q --detach "$base"
git --git-dir=developer.git archive "$d" RECONSTRUCT.md HANDOFF.md REVIEW_REPORT.md metadata.json wolves-entry.patch repro | tar -x -C "$root/developer"
patch="$root/developer/wolves-entry.patch"
printf '%s  %s\n' 6118240a0e67d61c8923c9795e9b1b9c88cc504e03e9f77847252845be8c8c61 "$patch" > "$e/patch.sha256"
run patch-sha sha256sum -c "$e/patch.sha256"
run replay env GIT_COMMITTER_DATE=2026-12-11T00:28:18+06:00 git -C "$root/repo" -c core.hooksPath=/dev/null -c core.autocrlf=false -c commit.gpgSign=false -c user.name='NLB Developer' -c user.email='nlb-developer@users.noreply.github.com' am "$patch"
run exact-revision git -C "$root/repo" rev-parse HEAD HEAD^ HEAD^{tree}
diff -u <(printf '%s\n' "$expected" "$base" "$tree") "$e/logs/exact-revision.stdout"
run checkout-start git --no-optional-locks -C "$root/repo" status --porcelain --untracked-files=all
test ! -s "$e/logs/checkout-start.stdout"
run changed-paths git -C "$root/repo" diff --name-status "$base" "$expected"
cp "$root/developer/"{RECONSTRUCT.md,metadata.json} "$e/"
export NLB_REPO="$legacy" NLB_CLOUD_ROOT=/workspace/nlb-cloud/v1 NLB_RUN_ROOT=/workspace/nlb-cloud/runs
export NLB_CLOUD_RECIPE_REF=7908b0f0385e53e65a0256e815a8d31eff2b3d07
export HOME="$root/home" TMPDIR="$root/tmp" PYTHONDONTWRITEBYTECODE=1 MAGICK_THREAD_LIMIT=2
export XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache" XDG_DATA_HOME="$HOME/data" XDG_STATE_HOME="$HOME/state"
mkdir -m 700 "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME"
unset DISPLAY XAUTHORITY DBUS_SESSION_BUS_ADDRESS DBUS_SESSION_BUS_PID
source "$legacy/tools/cloud/dependencies.lock"
run ready "$PYTHON_HOME/bin/python3" -B "$legacy/tools/cloud/common.py" ready-prefix "$legacy" "$NLB_CLOUD_ROOT" "$NLB_RUN_ROOT"
run pins "$PYTHON_HOME/bin/python3" -B "$legacy/tools/cloud/common.py" verify-data "$NLB_CLOUD_ROOT/test-data" "$NLB_CLOUD_ROOT/ready.json"
cp "$NLB_CLOUD_ROOT/"{ready.json,recipe-ref} "$e/"
source "$NLB_CLOUD_ROOT/activate.sh"
test "$NLB_CLOUD_PROFILE" = tester
run versions bash -c 'python3 --version && cmake --version && ninja --version && sdl-instead -version'
syscm="$NLB_CLOUD_ROOT/debian/usr/lib/x86_64-linux-gnu/cmake"
run configure cmake -S "$root/repo" -B "$root/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF -DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF \
  -DNLB_BUILD_APPS=ON -DNLB_WITH_SDL3=ON -DNLB_BUILD_TESTS=ON \
  -DSDL3_DIR:PATH="$NLB_CLOUD_ROOT/sdl/lib/cmake/SDL3" -DSDL3_image_DIR:PATH="$syscm/SDL3_image" \
  -DSDL3_ttf_DIR:PATH="$syscm/SDL3_ttf" -DSDL3_mixer_DIR:PATH="$NLB_CLOUD_ROOT/mixer/lib/cmake/SDL3_mixer"
run build cmake --build "$root/build" --target nlb_sdl --parallel "$NLB_JOBS"
run ldd ldd "$root/build/nlb_sdl"
grep -F "$NLB_CLOUD_ROOT/sdl/lib/" "$e/logs/ldd.stdout"
! grep -F 'not found' "$e/logs/ldd.stdout"
run player-sha sha256sum "$root/build/nlb_sdl"
run checkout-post-build git --no-optional-locks -C "$root/repo" status --porcelain --untracked-files=all
test ! -s "$e/logs/checkout-post-build.stdout"
