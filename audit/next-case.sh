#!/usr/bin/env bash
set -euo pipefail
root=/workspace/pr82-tester-ab.ixO2WGZQ
tag=$1
mode=$2
case "$tag" in *[!a-zA-Z0-9-]*|'') exit 2;; esac
dest=$(mktemp -d "$root/$tag.XXXXXXXX")
mkdir -m700 "$dest"/{runs,logs}
if [[ "$mode" != control-old ]]; then
  cp "$root/probe-source/"{run-probe.sh,sdl-instead,sdl2-observe.c,sdl2-observe.so} "$dest/"
  chmod 700 "$dest/sdl-instead"
fi
printf 'Запуск %s %s в %s\n' "$tag" "$mode" "$dest"
exec python3 -B "$root/observe-case.py" "$dest" "$mode"
