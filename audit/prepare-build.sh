#!/usr/bin/env bash
# Последовательно проверить готовый новый префикс и выполнить свежую сборку.
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
test "$(cat "$root/logs/01-setup.exit")" = 0
record() { bash "$root/audit/run-logged.sh" "$@"; }
active="$root/audit/active.sh"
record 02-inventory-before python3 -B "$root/audit/inventory-prefix.py" before
mkdir -m 700 "$root/before-markers"
cp "$root/prefix/"{ready.json,manifest.json,profile,recipe-ref} "$root/before-markers/"
record 02-verify-prefix bash "$active" python3 -B "$root/audit/check-provenance.py"
record 03-maintenance bash tools/cloud/maintenance.sh --check tester
record 04-doctor bash tools/cloud/doctor.sh
record 05-guards python3 -B -m unittest discover -s tools/cloud/tests -p test_guards.py -v
record 06-sdl-regression bash "$active" env PYTHONPATH="$root/checkout/tests/differential"     python3 -B -m unittest -v test_infra_hardening.SdlTimeoutTest.test_partial_output_preserves_the_original_timeout
record 07-allocate bash tools/cloud/maintenance.sh --new-run
run=$(cat "$root/logs/07-allocate.log")
test "$(realpath -e "$run")" = "$run"
test "$(dirname "$run")" = "$root/runs"
test ! -e "$run/build" && test ! -L "$run/build"
printf '%s\n' "$run/build" > "$root/build.path"
record 08-build bash tools/cloud/build.sh "$run/build"
record 09-build-provenance bash "$active" python3 -B "$root/audit/check-provenance.py" "$run/build"
