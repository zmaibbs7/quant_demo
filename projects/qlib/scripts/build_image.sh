#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ ! -e "$project_dir/src/qlib" ]; then
  "$project_dir/scripts/fetch_source.sh"
fi
docker build --platform linux/amd64 -t quant-demo-qlib:dev -f "$project_dir/docker/Dockerfile" "$project_dir"
