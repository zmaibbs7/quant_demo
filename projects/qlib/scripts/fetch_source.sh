#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_dir="$project_dir/src/qlib"

release_url="$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://github.com/microsoft/qlib/releases/latest)"
tag="${release_url##*/}"
if [[ ! "$tag" =~ ^v?[0-9]+(\.[0-9]+)+([a-zA-Z0-9.+-]*)?$ ]]; then
  echo "无法识别的 Release 版本: $tag" >&2
  exit 1
fi
version="${tag#v}"

echo "正在下载 Qlib ${tag} ..."
rm -rf "$source_dir"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsSL "https://github.com/microsoft/qlib/archive/refs/tags/${tag}.zip" -o "$tmp/source.zip"
unzip -q "$tmp/source.zip" -d "$tmp/extracted"
root="$(find "$tmp/extracted" -mindepth 1 -maxdepth 1 -type d)"
if [ ! -f "$root/pyproject.toml" ] || [ ! -f "$root/qlib/__init__.py" ]; then
  echo '压缩包缺少 Qlib 源码必要文件' >&2
  exit 1
fi
mkdir -p "$source_dir"
mv "$root"/* "$source_dir"
printf '{\n  "tag": "%s",\n  "version": "%s",\n  "release_url": "%s"\n}\n' \
  "$tag" "$version" "$release_url" > "$source_dir/.qlib-release.json"

echo "已安装 Qlib ${tag} 源码到 ${source_dir}"
echo "请运行 make build 更新镜像。"
