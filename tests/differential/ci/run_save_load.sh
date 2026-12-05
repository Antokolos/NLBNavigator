#!/usr/bin/env bash
# Один запуск принятого координатора с первичными результатами и фактическим exit code.
set -euo pipefail
umask 077
[[ $# == 4 ]] || { echo 'run_save_load.sh RUN_ROOT PLAYER INSTEAD TEST_DATA' >&2; exit 2; }
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd -P)
root=$(realpath -e -- "$1")
launch="$root/launch"
mkdir -p -- "$launch"
player=$(realpath -e -- "$2")
instead=$(realpath -e -- "$3")
data=$(realpath -e -- "$4")
py=${PYTHON:-python3}
: "${PLAYER_SHA256:?Укажите SHA-256 из манифеста сборки}"
book="$data/wolfman"
game="$data/instead-am_i_a_monster_vn"
base="$data/instead/themes/default"
export MAGICK_THREAD_LIMIT=2

{
    wrapper="$repo/tests/differential/ci/xvfb-run-transport.sh"
    system_xvfb_run=$(type -P xvfb-run)
    system_xvfb_run=$(realpath -e -- "$system_xvfb_run")
    if [[ ! -f "$system_xvfb_run" || ! -x "$system_xvfb_run" ]] || cmp -s -- "$wrapper" "$system_xvfb_run"; then
        printf 'Неверный системный xvfb-run: %s\n' "$system_xvfb_run" >&2
        exit 2
    fi
    printf 'Системный xvfb-run: %s\n' "$system_xvfb_run"
    sha256sum -- "$system_xvfb_run"
    if [[ "$system_xvfb_run" == "${NLB_CLOUD_ROOT:-}/debian/usr/bin/xvfb-run" ]]; then
        xvfb_version=$(awk '$1 == "xvfb" {print $2}' "$NLB_CLOUD_ROOT/debian-packages.tsv")
    else
        owner=$(dpkg-query -S -- "$system_xvfb_run")
        [[ "$owner" == "xvfb: $system_xvfb_run" ]]
        xvfb_version=$(dpkg-query -W -f='${Version}' xvfb)
    fi
    test -n "$xvfb_version"
    printf 'Пакет xvfb: %s\n' "$xvfb_version"
    wrapper_dir=$(mktemp -d -- "$root/xvfb-tools.XXXXXXXX")
    install -m 700 -- "$wrapper" "$wrapper_dir/xvfb-run"
    printf 'Обёртка xvfb-run: %s\n' "$wrapper_dir/xvfb-run"
    sha256sum -- "$wrapper_dir/xvfb-run"
    export NLB_CI_XVFB_RUN="$system_xvfb_run"
    export PATH="$wrapper_dir:$PATH"

    test -x "$player" && test -x "$instead"
    printf '%s  %s\n' "$PLAYER_SHA256" "$player" | sha256sum --check
    uname -srmo
    "$py" -B - "$repo/tests/differential" "$book" "$game" "$base" <<'PY'
import os
from pathlib import Path
import signal
import subprocess
import sys

from PIL import Image, __version__ as pillow_version
sys.path.insert(0, sys.argv[1])
from check_wolfman_paired_save_load import PINS

print(f"Python {sys.version.split()[0]}, Pillow {pillow_version}")
Image.new("RGB", (1, 1))
fd = os.pidfd_open(os.getpid())
try:
    signal.pidfd_send_signal(fd, 0)
    assert hasattr(os, "P_PIDFD")
finally:
    os.close(fd)
for key, path in zip(("book", "game", "base_theme"), map(Path, sys.argv[2:])):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", "-C", str(path), *args], text=True)

    checkout = git("rev-parse", "--show-toplevel").strip()
    path = Path(checkout)
    commit = git("rev-parse", "HEAD").strip()
    if commit != PINS[key] or git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"):
        raise SystemExit(f"{key}: неверный SHA или изменённые игровые данные")
    modules = git("submodule", "status", "--recursive").splitlines()
    if any(not row.startswith(" ") for row in modules):
        raise SystemExit(f"{key}: неверные рекурсивные подмодули")
    git("submodule", "foreach", "--recursive",
        'test -z "$(git --no-optional-locks status --porcelain --untracked-files=all --ignore-submodules=none)"')
    print(f"{key}: {commit}")
    for row in modules:
        print(row)
PY
    printf 'INSTEAD %s\n' "$("$instead" -version)"
    test "$("$instead" -version)" = 3.5.2
    for binary in "$player" "$instead"; do
        linked=$(ldd "$binary")
        printf '%s\n' "$linked"
        [[ "$linked" != *"not found"* ]]
        if [[ "$binary" == "$instead" ]]; then
            for library in libSDL2-2.0 libSDL2_image libSDL2_mixer libSDL2_ttf libluajit; do
                [[ "$linked" == *"$library"* ]]
            done
        fi
    done
    for tool in dbus-run-session dbus-send xvfb-run Xvfb xauth xdotool xprop import openbox; do
        command -v "$tool"
    done
    openbox --version
    import -version
    "$py" -B "$repo/tests/differential/ci/check_xvfb_transport.py" "$launch/xvfb-transport"
} >"$launch/environment.log" 2>&1

command=("$py" -B "$repo/tests/differential/check_wolfman_paired_save_load.py"
    --player "$player" --instead-binary "$instead" --book "$book" --game "$game"
    --theme "$game/themes/default" --base-theme "$base" --output "$root/result"
    --case-timeout 420)
"$py" -B - "$launch/command.json" "${command[@]}" <<'PY'
import json
from pathlib import Path
import sys

with Path(sys.argv[1]).open("x", encoding="utf-8") as output:
    json.dump(sys.argv[2:], output, ensure_ascii=False, indent=2)
    output.write("\n")
PY
rc=0
timeout --signal=TERM --kill-after=30s 40m "${command[@]}" >"$launch/stdout.log" 2>"$launch/stderr.log" || rc=$?
printf '%s\n' "$rc" >"$launch/exit-code.txt"
cat "$launch/stdout.log" "$launch/stderr.log"
exit "$rc"
