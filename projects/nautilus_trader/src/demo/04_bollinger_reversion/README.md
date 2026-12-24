# 布林带均值回归

在容器中运行 `python src/demo/04_bollinger_reversion/main.py`。

策略使用 NautilusTrader 的 `BollingerBands(20, 2.0)`，根据日线最高价、最低价和收盘价的平均值计算指标。预热完成后，收盘低于下轨时次日开盘买入 600 股，收盘回到中轨或更高时次日开盘退出。

`outputs/bollinger/chart.png` 展示上下轨、中轨和模拟撮合的买卖点。

在 `target_shares` 观察 `bands.initialized`、上下轨和中轨，跟踪目标持仓如何从 0 变为 600，再回到 0。参阅[源码导览](../01_getting_started/README.md)。
