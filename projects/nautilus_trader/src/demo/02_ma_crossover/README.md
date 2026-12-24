# 双均线金叉死叉

在容器中运行 `python src/demo/02_ma_crossover/main.py`。

策略将 NautilusTrader 的 10 日和 30 日 `SimpleMovingAverage` 注册到 `DEMO01.SIM` 日线。两条均线完成预热后，短均线上穿长均线时次日开盘买入 600 股，下穿时次日开盘卖出。首次可用的均线差用于建立交叉检测的基准。

`outputs/ma/chart.png` 同时展示两条 SMA 和模拟撮合的买卖点。

观察 `on_start` 如何注册两个指标，再看 `target_shares` 如何比较相邻两天的均线差。参阅[源码导览](../01_getting_started/README.md)。
