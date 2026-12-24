# 横截面动量

在容器中运行 `python src/demo/03_momentum_factor/main.py`。

策略先收齐六个标的当天的收盘价，再计算每个标的相对 20 个交易日前的涨幅。每五个交易日重新排名，下一交易日开盘先卖出跌出前三的标的，再买入新进入前三的标的。每个入选标的目标仓位为 250 股，同分时按标的代码排序。

`outputs/momentum/chart.png` 为每个标的绘制一张带成交标记的 K 线子图。

观察 `on_bar` 中的收盘价字典和 `select` 中的滚动窗口，最后跟踪 `on_quote_tick` 的卖出和买入顺序。参阅[源码导览](../01_getting_started/README.md)。
