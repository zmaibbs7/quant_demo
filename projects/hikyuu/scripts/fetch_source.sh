#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tag=3.0.3
dest=src/hikyuu
if [[ -e "$dest" ]]; then
    if [[ -f "$dest/xmake.lua" && -f "$dest/docker/Dockerfile_dev" && -f "$dest/hikyuu/__init__.py" ]]; then
        echo "保留已有 $dest"
        exit 0
    fi
    echo "$dest 不完整，请先检查并备份本地文件。" >&2
    exit 1
fi
mkdir -p src
tmp=$(mktemp -d src/.fetch.XXXXXX)
trap 'rm -rf "$tmp"' EXIT
curl -fLsS --retry 2 "https://codeload.github.com/fasiondog/hikyuu/tar.gz/refs/tags/$tag" | tar -xz -C "$tmp"
test -f "$tmp/hikyuu-$tag/xmake.lua"
mv "$tmp/hikyuu-$tag" "$dest"
