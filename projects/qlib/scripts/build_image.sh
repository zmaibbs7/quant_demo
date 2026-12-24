#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ ! -f "$project_dir/src/qlib/pyproject.toml" ] || [ ! -f "$project_dir/src/qlib/.qlib-release.json" ]; then
  echo 'Qlib 源码未初始化，请先在项目目录运行 make fetch' >&2
  exit 1
fi
docker build --platform linux/amd64 -t quant-demo-qlib:dev -f "$project_dir/docker/Dockerfile" "$project_dir"
