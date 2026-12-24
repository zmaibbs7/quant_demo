# 双均线金叉死叉

在容器中运行 `python src/demo/02_ma_crossover/main.py`。

策略将 NautilusTrader 的 8 日和 21 日 `SimpleMovingAverage` 注册到 `DEMO01.SIM` 日线。两条均线完成预热后，短均线上穿长均线时次日开盘买入 600 股，下穿时次日开盘卖出。首次可用的均线差用于建立交叉检测的基准。

`outputs/ma/chart.html` 使用 NautilusTrader 的 `create_bars_with_fills` 生成交互式 K 线和实际成交标记，并叠加两条 SMA。在浏览器中打开 HTML 可以缩放和查看价格。

观察 `on_start` 如何注册两个指标，再看 `target_shares` 如何比较相邻两天的均线差。参阅[源码导览](../01_getting_started/README.md)。
