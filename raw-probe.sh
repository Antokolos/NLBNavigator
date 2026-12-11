#!/usr/bin/env bash
set -eu
run=$1
scratch=$(cat "$run/scratch")
pub="$scratch/published.git"
fixtures="$scratch/raw-negative-corrected.git"
assets="$run/evidence/raw"
audit="$run/evidence/raw-verify.py"
exact=aad58c59009af4dd3b7c06e07e2aa29945c5c024
previous=7ecb16a145eae925cc6c8d8cd3c3948d0ddd4348
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
export GIT_AUTHOR_NAME='Fixture' GIT_AUTHOR_EMAIL='fixture@example.invalid'
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
mkdir "$assets"
git init --bare --template= "$fixtures"
printf '%s\n' "$pub/objects" > "$fixtures/objects/info/alternates"
f() { git --git-dir="$fixtures" "$@"; }

# Require the independently supplied exact target before inspecting the evidence.
guard() {
    expected=$1
    actual=$(f rev-parse "$2^{commit}") || return 4
    if [ "$actual" != "$expected" ]; then
        printf 'Target mismatch: expected=%s observed=%s\n' "$expected" "$actual" >&2
        return 3
    fi
    python3 "$audit" verify "$fixtures" "$actual" "$run/revised.required"
}
record() {
    name=$1
    expected_status=$2
    shift 2
    status=0
    "$@" > "$assets/$name.stdout" 2> "$assets/$name.stderr" || status=$?
    printf 'expected=%d actual=%d\n' "$expected_status" "$status" > "$assets/$name.exit"
    test "$status" -eq "$expected_status"
}
f read-tree "$exact"
record exact 0 guard "$exact" "$exact"
record substituted-target 3 guard "$exact" "$previous"

f cat-file blob "$exact:REVIEW_REPORT.md" > "$scratch/altered-report.txt"
printf '\n' >> "$scratch/altered-report.txt"
altered=$(f hash-object -w --no-filters "$scratch/altered-report.txt")
f update-index --cacheinfo "100644,$altered,REVIEW_REPORT.md"
tree=$(f write-tree)
changed=$(f commit-tree "$tree" -m 'Disposable byte alteration')
record altered-bytes 1 guard "$changed" "$changed"

f read-tree "$exact"
printf '0 %040d\tREVIEW_REPORT.md\n' 0 | f update-index --index-info
tree=$(f write-tree)
missing=$(f commit-tree "$tree" -m 'Disposable missing artifact')
record missing-blob 1 guard "$missing" "$missing"

f cat-file blob "$exact:SHA256SUMS.txt" | sed '/  REVIEW_REPORT\.md$/d' > "$scratch/short-manifest.txt"
short=$(f hash-object -w --no-filters "$scratch/short-manifest.txt")
f update-index --cacheinfo "100644,$short,SHA256SUMS.txt"
tree=$(f write-tree)
incomplete=$(f commit-tree "$tree" -m 'Disposable missing required artifact with shortened manifest')
record missing-required-blob 1 guard "$incomplete" "$incomplete"

printf 'exact=%s\nsubstitute=%s\naltered=%s\nmissing=%s\nincomplete=%s\n' \
  "$exact" "$previous" "$changed" "$missing" "$incomplete" > "$assets/fixture-shas.txt"
grep -q 'Не совпали SHA-256.*REVIEW_REPORT.md' "$assets/altered-bytes.stderr"
grep -q 'Состав отличается.*REVIEW_REPORT.md' "$assets/missing-blob.stderr"
grep -q 'Недостающие обязательные доказательства.*REVIEW_REPORT.md' "$assets/missing-required-blob.stderr"
grep -q 'Target mismatch' "$assets/substituted-target.stderr"
