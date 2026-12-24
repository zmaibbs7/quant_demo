#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
case "${1:-}" in
  ma) demo=02_ma_crossover ;;
  momentum) demo=03_momentum_factor ;;
  bollinger) demo=04_bollinger_reversion ;;
  *) echo '用法: ./scripts/run_demo.sh ma|momentum|bollinger' >&2; exit 2 ;;
esac
docker run --rm --platform linux/amd64 \
  --mount "type=bind,source=$project_dir,target=/workspace/qlib" \
  --workdir /workspace/qlib quant-demo-qlib:dev \
  bash -c 'bash scripts/setup_source.sh && python "demo/$1/main.py"' -- "$demo"
