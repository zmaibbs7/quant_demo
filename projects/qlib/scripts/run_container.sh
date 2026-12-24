#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ "$#" -eq 0 ]; then
  set -- bash
fi
exec docker run --rm -it --platform linux/amd64 \
  --mount "type=bind,source=$project_dir,target=/workspace/qlib" \
  --workdir /workspace/qlib quant-demo-qlib:dev bash -c 'bash scripts/setup_source.sh && exec "$@"' -- "$@"
