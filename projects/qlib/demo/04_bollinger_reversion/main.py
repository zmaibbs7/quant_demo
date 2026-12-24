"""运行本目录对应的 Qlib 策略学习示例。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from strategy_lab import run_demo


if __name__ == "__main__":
    run_demo("bollinger")
