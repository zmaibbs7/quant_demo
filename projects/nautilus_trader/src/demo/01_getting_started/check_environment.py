"""确认阅读的源码与执行回测的 Python 包属于同一版本。"""

import platform
import tomllib
from pathlib import Path

import nautilus_trader
from nautilus_trader.backtest.engine import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig, LoggingConfig


def main() -> None:
    source = Path(__file__).resolve().parents[2] / "nautilus_trader"
    with (source / "pyproject.toml").open("rb") as manifest:
        expected = tomllib.load(manifest)["project"]["version"]

    # Python 从 wheel 加载预编译的 Cython 和 Rust 扩展，编辑器索引同版本源码。
    version = nautilus_trader.__version__
    if version != expected:
        raise RuntimeError(f"运行版本 {version} 与源码 {expected} 不一致，请重新构建开发容器")

    # 创建引擎时会初始化行情、风控和执行组件。这里只检查初始化，然后释放资源。
    config = BacktestEngineConfig(logging=LoggingConfig(log_level="WARNING"))
    engine = BacktestEngine(config=config)
    engine.dispose()
    print(f"Python {platform.python_version()} / {platform.machine()}")
    print(f"NautilusTrader {version}，导入位置 {nautilus_trader.__file__}")
    print(f"回测引擎初始化成功，源码目录 {source}")


if __name__ == "__main__":
    main()
