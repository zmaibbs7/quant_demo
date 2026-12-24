# NautilusTrader 源码学习工作区

从双均线策略开始，跟踪一根日线怎样触发信号、下单和成交，再通过横截面动量学习多标的调仓。

## 打开工作区

在宿主机安装 Docker、VS Code 和 Dev Containers 扩展，确保可以使用 `code`、`curl` 和 `unzip`。进入 `projects/nautilus_trader`，运行一次 `make vscode` 即可打开开发容器。

首次打开时脚本下载 [最新正式版源码 ZIP](https://github.com/nautechsystems/nautilus_trader/releases/latest)。已有源码时直接复用。容器只挂载 `src/`、`data/`、`outputs/`、`notes/` 和 `.vscode/`。

## 运行和调试

在 VS Code 容器终端的 `/workspace` 中直接运行任一文件。

```bash
python src/demo/01_getting_started/check_environment.py
python src/demo/02_ma_crossover/main.py
python src/demo/03_momentum_factor/main.py
python src/demo/04_bollinger_reversion/main.py
```

每个策略都能在自己的目录中运行 `python main.py`。也可以在运行和调试面板选择对应的 NautilusTrader 配置，给 `on_bar`、`submit_order` 调用处和 `on_order_filled` 加断点，按 F5 观察事件顺序。

| 示例 | 重点 |
| --- | --- |
| [环境检查与源码导览](src/demo/01_getting_started/README.md) | 核对版本，定位 Python、Cython 和 Rust 实现 |
| [双均线](src/demo/02_ma_crossover/README.md) | 注册指标，等待预热，识别交叉 |
| [横截面动量](src/demo/03_momentum_factor/README.md) | 收齐六个标的的日线，按 20 日涨幅选股 |
| [布林带](src/demo/04_bollinger_reversion/README.md) | 观察价格和轨道，决定进出场 |

三个示例使用固定种子生成 300 个工作日的模拟行情。初始资金为 100,000 美元，每笔订单佣金 1 美元。收盘生成目标持仓，下一交易日开盘按零点差报价撮合。期末按收盘价估值。

在 `outputs/ma/`、`outputs/momentum/`、`outputs/bollinger/` 查看带成交标记的 K 线图 `chart.png`、每日净值 `daily_report.csv`、成交明细 `fills.csv` 和统计指标 `metrics.json`。

## 阅读和更新源码

本次验证使用 v1.231.0。Python 从同版本 wheel 加载编译扩展，Pylance 从 `src/nautilus_trader/` 索引源码。Rust 首次打开需要联网下载 Cargo 依赖并建立索引。等待 rust-analyzer 就绪后按 F12 跳转。Cython 的核心类可通过上方源码导览直接打开。

宿主机的 `make build` 可单独构建镜像。**执行 `make fetch` 会先删除整个 `src/nautilus_trader/`，包括本地修改，再下载最新正式版。** 更新后在 VS Code 执行 **Dev Containers: Rebuild Container**，使运行包和 Rust 工具链与源码匹配。
