#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
case "${1:-}" in
  ma) demo=02_ma_crossover ;;
  momentum) demo=03_momentum_factor ;;
  bollinger) demo=04_bollinger_reversion ;;
  *) echo '用法: ./src/demo/run_demo.sh ma|momentum|bollinger' >&2; exit 2 ;;
esac
exec "$project_dir/scripts/container.sh" python "src/demo/$demo/main.py"
