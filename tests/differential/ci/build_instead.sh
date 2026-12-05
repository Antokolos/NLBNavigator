#!/usr/bin/env bash
# Эталон D1–D5 в job Ubuntu. Префикс опубликованной среды Codex здесь не используется.
set -euo pipefail
umask 077
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd -P)
out=${1:?Укажите новый каталог сборки INSTEAD}
source "$repo/tools/cloud/dependencies.lock"
test "$INSTEAD_VERSION" = 3.5.2
[[ "$INSTEAD_REF" =~ ^[a-f0-9]{40}$ && "$INSTEAD_SHA512" =~ ^[a-f0-9]{128}$ ]]
mkdir -m 700 -- "$out"
archive="$out/instead.tar.gz"
curl -q --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --connect-timeout 20 --max-time 120 \
    "https://codeload.github.com/instead-hub/instead/tar.gz/$INSTEAD_REF" -o "$archive"
printf '%s  %s\n' "$INSTEAD_SHA512" "$archive" | sha512sum --check
mkdir -m 700 "$out/source"
tar -xzf "$archive" -C "$out/source" --strip-components=1
cmake -S "$out/source" -B "$out/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$out/install" -DWITH_GTK3=OFF -DWITH_LUAJIT=ON
cmake --build "$out/build" --parallel 2
cmake --install "$out/build"
test "$("$out/install/bin/sdl-instead" -version)" = "$INSTEAD_VERSION"
