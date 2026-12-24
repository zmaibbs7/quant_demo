#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_dir="$project_dir/src/nautilus_trader"
release="$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/nautechsystems/nautilus_trader/releases/latest)"
tag="${release##*/}"
if [[ ! "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "无法识别正式版标签 $tag" >&2
  exit 1
fi

echo "正在下载 NautilusTrader $tag ..."
rm -rf "$source_dir"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsSL "https://github.com/nautechsystems/nautilus_trader/archive/refs/tags/$tag.zip" -o "$tmp/source.zip"
unzip -q "$tmp/source.zip" -d "$tmp"
root="$tmp/nautilus_trader-${tag#v}"
test -f "$root/nautilus_trader/__init__.py"
test -f "$root/Cargo.toml"
mkdir -p "$source_dir/.cargo"
mv "$root"/* "$source_dir/"
mv "$root/.cargo/config.toml" "$source_dir/.cargo/"
echo "已安装 $tag 源码。请在 VS Code 中执行 Dev Containers: Rebuild Container。"
