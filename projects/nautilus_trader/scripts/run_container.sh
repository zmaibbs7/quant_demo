#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ "$#" -ne 0 ]; then
  echo '用法: ./scripts/run_container.sh' >&2
  exit 2
fi
if ! command -v code >/dev/null 2>&1; then
  echo '未找到 VS Code 命令行工具 code，请先安装并启用该命令。' >&2
  exit 1
fi
if ! code --list-extensions | grep -Fxi 'ms-vscode-remote.remote-containers' >/dev/null; then
  echo '未找到 VS Code Dev Containers 扩展，请先安装 ms-vscode-remote.remote-containers。' >&2
  exit 1
fi
if [ ! -e "$project_dir/src/nautilus_trader" ]; then
  "$project_dir/scripts/fetch_source.sh"
fi
# VS Code Dev Containers 使用宿主机目录的十六进制路径来识别工作区。
workspace_hex="$(printf '%s' "$project_dir" | od -An -tx1 | tr -d ' \n')"
exec code --new-window --folder-uri "vscode-remote://dev-container+$workspace_hex/workspace"
