#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "$0")" && pwd)
p=$root/package
orig=/workspace/work/wolfman-p2.9VCp07Za
prefix=/workspace/nlb-cloud/v1
book=$prefix/test-data/wolfman
export_dir=$prefix/test-data/instead-am_i_a_monster_vn
source "$orig/checkout/tools/cloud/dependencies.lock"
py="$PYTHON_HOME/bin/python3"
mkdir "$root/private" "$p/logs"
export HOME="$root/private/home" XDG_CONFIG_HOME="$root/private/config"
export XDG_CACHE_HOME="$root/private/cache" XDG_DATA_HOME="$root/private/data"
export XDG_STATE_HOME="$root/private/state" TMPDIR="$root/private/tmp"
mkdir "$HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$TMPDIR"
printf 'step\texit\n' > "$p/exit-codes.tsv"
run() {
    local name=$1 code=0
    shift
    printf '%q ' "$@" > "$p/logs/$name.command.txt"
    printf '\n' >> "$p/logs/$name.command.txt"
    "$@" > "$p/logs/$name.stdout" 2> "$p/logs/$name.stderr" || code=$?
    printf '%s\t%s\n' "$name" "$code" >> "$p/exit-codes.tsv"
    return "$code"
}
run source-raw "$py" -B "$p/analysis/evidence-bytes.py" verify "$orig/publication/readback.git" \
    9897355482e213f797e72bc54ea469f91e5fa15b "$root/input/analysis/required.txt"
run tests "$py" -B -m unittest discover -s "$p/analysis" -v
cli=(--repo "$orig/checkout" --export "$export_dir" --pages "$root/input/nlb-pages.json" --baseline "$root/input/coverage-baseline.json")
for n in a b; do
    run "analyzer-$n" "$py" -B "$p/analysis/audit.py" "${cli[@]}" --book "$book" --out "$root/result-$n" \
        --archive p1-diagnostic=/workspace/work/page42.pn8LWpsC/publish-baseline/readback.git \
        --archive p1-acceptance=/workspace/work/page42.pn8LWpsC/publish-final/readback.git \
        --archive pr84=/workspace/work/nlb-pr84-final.PoSZdVce/readback.git
    cp "$root/input/coverage-baseline.json" "$root/result-$n"
    run "gaps-$n" "$py" -B "$p/analysis/gaps.py" "$root/result-$n"
done
run reproducibility diff -qr "$root/result-a" "$root/result-b"
(cd "$root/result-a" && sha256sum -- *) > "$p/reproducibility.outputs.sha256"
broken=$(mktemp -d "$root/negative-book.XXXXXXXX")
cp -a "$book/"{pages,objs,vars,startpoint} "$broken"
bad=$(find "$broken/pages" -type f -path '*/links/*/target' -printf '%P\n' | LC_ALL=C sort | sed -n '1p')
test -n "$bad"
printf '%s\n' "pages/$bad" > "$p/logs/negative-removed-file.txt"
rm -- "$broken/pages/$bad"
rc=0
run negative "$py" -B "$p/analysis/audit.py" "${cli[@]}" --inventory-only --book "$broken" \
    --out "$root/negative-output" || rc=$?
test "$rc" -eq 1
run negative-verify grep -Fx 'ValueError: Native link ID/path drift' "$p/logs/negative.stderr"
cp "$root/result-a/"* "$p/"
cp "$root/input/"{coverage-baseline.md,nlb-pages.json} "$p/"
