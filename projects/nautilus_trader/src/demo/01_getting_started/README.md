# 从一次事件回放读懂框架

在容器终端运行 `python src/demo/01_getting_started/check_environment.py`，确认安装包和阅读源码的版本一致。

## 从哪里开始读

1. 在示例中对 `BacktestEngineConfig` 按 F12，查看 Python 配置项。也可以直接打开 [回测配置](../../nautilus_trader/nautilus_trader/backtest/config.py)。
2. 打开 [BacktestEngine](../../nautilus_trader/nautilus_trader/backtest/engine.pyx)，搜索 `def run(`，看引擎如何按时间回放行情。
3. 打开 [Strategy](../../nautilus_trader/nautilus_trader/trading/strategy.pyx)，搜索 `submit_order(`，跟踪策略如何发送订单。
4. 打开 [BollingerBands](../../nautilus_trader/nautilus_trader/indicators/volatility.pyx)，搜索 `cdef class BollingerBands`，看指标如何接收 Bar、更新窗口。
5. 打开 [Rust 回测引擎](../../nautilus_trader/crates/backtest/src/engine.rs)，对 `InstrumentId` 按 F12，跳到 model crate 的标的标识定义。

v1 的 Python 接口有不少类由 Cython 编译。上面的链接直接打开对应实现。Rust 的回测引擎可以用来对照理解事件调度。

## 用 F12 跟踪策略

在双均线示例的 `from ... import ...` 行把光标放到类名上，按 F12。按 macOS 的 Control + 减号可返回上一处。

- `BacktestEngineConfig` 是 Python 类，由 Pylance 定位到 `backtest/config.py`。
- `BacktestEngine`、`Bar`、`InstrumentId`、`Price` 和 `Strategy` 是 Cython 类。容器内的导航扩展会沿显式导入和包的重新导出查找同版本的 `.pyx` 实现或 `.pxd` 声明。
- Rust 中的 `#[cfg(feature = "python")]` 控制 Python 绑定是否参与分析。工作区为 rust-analyzer 开启全部 Cargo 特性。首次索引会下载依赖并构建过程宏，状态栏显示索引完成后再试跨模块跳转。
