#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

interactive=false
if [ "${1:-}" = "--interactive" ]; then
  interactive=true
  shift
fi
if [ "$#" -eq 0 ]; then
  echo '用法: ./scripts/container.sh [--interactive] <命令> [参数...]' >&2
  exit 2
fi

run_args=(--rm --platform linux/amd64)
if $interactive; then
  run_args+=(-it)
fi
exec docker run "${run_args[@]}" \
  --mount "type=bind,source=$project_dir/src,target=/workspace/src" \
  --mount "type=bind,source=$project_dir/.vscode,target=/workspace/.vscode" \
  --mount "type=bind,source=$project_dir/data,target=/workspace/data" \
  --mount "type=bind,source=$project_dir/outputs,target=/workspace/outputs" \
  --mount "type=bind,source=$project_dir/notes,target=/workspace/notes" \
  --workdir /workspace quant-demo-qlib:dev \
  bash -c 'bash /opt/qlib-tools/setup_source.sh && exec "$@"' -- "$@"
