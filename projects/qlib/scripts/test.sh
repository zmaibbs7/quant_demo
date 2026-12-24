#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
docker run --rm --platform linux/amd64 \
  --mount "type=bind,source=$project_dir,target=/workspace/qlib" \
  --workdir /workspace/qlib quant-demo-qlib:dev \
  bash -c 'bash scripts/setup_source.sh && python demo/01_getting_started/check_environment.py && python -m unittest discover -s demo/tests -v'
