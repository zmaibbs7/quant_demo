"""比较六个标的的 20 日动量，每五个交易日持有得分最高的三个。"""

import json
from collections import deque
from collections.abc import Iterator
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from nautilus_trader.backtest.engine import BacktestEngine
from nautilus_trader.backtest.models import FixedFeeModel
from nautilus_trader.config import BacktestEngineConfig, LoggingConfig
from nautilus_trader.model.currencies import USD
from nautilus_trader.model.data import Bar, BarType, QuoteTick
from nautilus_trader.model.enums import AccountType, OmsType, OrderSide
from nautilus_trader.model.events import OrderFilled
from nautilus_trader.model.identifiers import InstrumentId, Symbol, Venue
from nautilus_trader.model.instruments import Equity
from nautilus_trader.model.objects import Money, Price, Quantity
from nautilus_trader.trading.strategy import Strategy

LOOKBACK = 20
REBALANCE_EVERY = 5
TOP_K = 3

PROJECT = Path(__file__).resolve().parents[3]
VENUE = Venue("SIM")
STARTING_CASH = 100_000
FILL_COLUMNS = ["timestamp", "instrument", "side", "quantity", "price", "fee"]


def synthetic_daily(seed: int) -> pd.DataFrame:
    """固定随机种子、按美分取整的虚拟工作日 OHLCV。"""
    rng = np.random.default_rng(2024 + seed)
    days = pd.bdate_range("2021-01-04", periods=300, tz="UTC")
    t = np.arange(len(days))
    cycle = 0.09 * np.sin(t / (8 + seed) + seed)
    noise = np.cumsum(rng.normal(0, 0.009, len(t)))
    close = np.round((65 + seed * 4) * np.exp(cycle + noise), 2)
    open_price = np.round(np.r_[close[0], close[:-1]] * rng.normal(1, 0.005, len(t)), 2)
    return pd.DataFrame(
        {
            "open": open_price,
            "high": np.round(np.maximum(open_price, close) * 1.01, 2),
            "low": np.round(np.minimum(open_price, close) * 0.99, 2),
            "close": close,
            "volume": 100_000,
        },
        index=days,
    )


def market_data(bar_type: BarType, frame: pd.DataFrame) -> Iterator[QuoteTick | Bar]:
    """用开盘 QuoteTick 撮合，日线 Bar 仅用于收盘信号与估值。"""
    for row in frame.itertuples():
        day = row.Index
        open_time = (day + pd.Timedelta(hours=14, minutes=30)).value
        close_time = (day + pd.Timedelta(hours=21)).value
        open_price = Price(row.open, 2)
        size = Quantity.from_int(int(row.volume))
        # 用相同的买卖价模拟零点差开盘。收盘 Bar 在当天稍后才发给策略。
        yield QuoteTick(bar_type.instrument_id, open_price, open_price, size, size, open_time, open_time)
        yield Bar(
            bar_type,
            open_price,
            Price(row.high, 2),
            Price(row.low, 2),
            Price(row.close, 2),
            size,
            close_time,
            close_time,
        )


class MomentumTopK(Strategy):
    """收齐收盘 Bar 后生成目标持仓，下一交易日开盘调整。"""

    def __init__(self, bar_types: dict[InstrumentId, BarType], trade_size: int):
        super().__init__()
        self.bar_types = bar_types
        self.trade_size = trade_size
        self.target: set[InstrumentId] = set()
        self.opens: set[InstrumentId] = set()
        self.closes: dict[InstrumentId, float] = {}
        self.daily = []
        self.fills = []
        self.history = {instrument_id: deque(maxlen=LOOKBACK + 1) for instrument_id in bar_types}
        self.sessions = 0

    def on_start(self) -> None:
        # 同时订阅六个标的。引擎逐条推送行情，策略负责等待截面完整。
        for instrument_id, bar_type in self.bar_types.items():
            self.subscribe_quote_ticks(instrument_id)
            self.subscribe_bars(bar_type)

    def on_stop(self) -> None:
        for instrument_id, bar_type in self.bar_types.items():
            self.unsubscribe_quote_ticks(instrument_id)
            self.unsubscribe_bars(bar_type)

    def on_quote_tick(self, tick: QuoteTick) -> None:
        self.opens.add(tick.instrument_id)
        if len(self.opens) != len(self.bar_types):
            return
        self.opens.clear()

        # 等所有标的更新开盘报价，再依次卖出、买入。
        changes = {}
        for instrument_id in self.bar_types:
            wanted = self.trade_size if instrument_id in self.target else 0
            changes[instrument_id] = wanted - int(self.portfolio.net_position(instrument_id))
        for instrument_id, change in sorted(changes.items(), key=lambda item: item[1]):
            if change:
                order = self.order_factory.market(
                    instrument_id=instrument_id,
                    order_side=OrderSide.BUY if change > 0 else OrderSide.SELL,
                    quantity=Quantity.from_int(abs(change)),
                )
                self.submit_order(order)

    def on_bar(self, bar: Bar) -> None:
        # 本例每个标的每天恰好一根日线，收齐后再计算当天排名。
        self.closes[bar.bar_type.instrument_id] = bar.close.as_double()
        if len(self.closes) != len(self.bar_types):
            return

        day = pd.Timestamp(bar.ts_event, unit="ns", tz="UTC").normalize()
        cash = self.portfolio.account(VENUE).balance_total(USD).as_double()
        market_value = sum(
            float(self.portfolio.net_position(instrument_id)) * close
            for instrument_id, close in self.closes.items()
        )
        self.daily.append(
            {"date": day, "cash": cash, "market_value": market_value, "equity": cash + market_value}
        )
        self.target = self.select(day, self.closes)
        self.closes.clear()

    def select(self, day, closes):
        # 计算 20 日涨幅需要今天和 20 个交易日前的收盘价，共 21 个观测。
        self.sessions += 1
        for instrument_id, close in closes.items():
            self.history[instrument_id].append(close)
        if self.sessions <= LOOKBACK or (self.sessions - LOOKBACK - 1) % REBALANCE_EVERY:
            return self.target

        scores = {
            instrument_id: prices[-1] / prices[0] - 1 for instrument_id, prices in self.history.items()
        }
        # 同分按代码排序。仅调整进出前三名的标的，各持有固定股数。
        ranking = sorted(scores, key=lambda instrument_id: (-scores[instrument_id], str(instrument_id)))
        return set(ranking[:TOP_K])

    def on_order_filled(self, event: OrderFilled) -> None:
        # 提交订单后由模拟交易所撮合，图上的买卖点取自实际成交回报。
        self.fills.append(
            {
                "timestamp": pd.Timestamp(event.ts_event, unit="ns", tz="UTC"),
                "instrument": str(event.instrument_id),
                "side": "BUY" if event.order_side == OrderSide.BUY else "SELL",
                "quantity": event.last_qty.as_double(),
                "price": event.last_px.as_double(),
                "fee": event.commission.as_double(),
            }
        )


def plot_charts(
    frames: dict[InstrumentId, pd.DataFrame],
    fills: pd.DataFrame,
    title: str,
    path: Path,
) -> None:
    plt.switch_backend("Agg")
    plt.rcParams["font.sans-serif"] = ["WenQuanYi Zen Hei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    rows, cols = 3, 2
    fig, axes = plt.subplots(rows, cols, figsize=(15, 4.5 * rows), sharex=True, squeeze=False)
    for ax, (instrument_id, frame) in zip(axes.flat, frames.items()):
        x = np.arange(len(frame))
        colors = np.where(frame.close >= frame.open, "#bf392b", "#23845d")
        ax.vlines(x, frame.low, frame.high, color=colors, linewidth=0.75)
        ax.bar(
            x,
            (frame.close - frame.open).abs(),
            bottom=np.minimum(frame.open, frame.close),
            width=0.65,
            color=colors,
        )
        instrument_fills = fills[fills.instrument == str(instrument_id)]
        for side, marker, color in [("BUY", "^", "#bf392b"), ("SELL", "v", "#23845d")]:
            trades = instrument_fills[instrument_fills.side == side]
            if not trades.empty:
                locations = frame.index.get_indexer(trades.timestamp.dt.normalize())
                ax.scatter(
                    locations,
                    trades.price,
                    color=color,
                    marker=marker,
                    edgecolor="#1f2937",
                    s=42,
                    zorder=4,
                    label="买入" if side == "BUY" else "卖出",
                )
        ticks = x[::40]
        ax.set_xticks(ticks, frame.index[ticks].strftime("%Y-%m-%d"), rotation=30, ha="right")
        ax.set_title(str(instrument_id))
        ax.set_ylabel("价格（美元）")
        ax.grid(axis="y", alpha=0.25)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(loc="best", fontsize=8)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> None:
    symbols = [f"DEMO{i:02d}" for i in range(1, 7)]
    engine = BacktestEngine(
        config=BacktestEngineConfig(logging=LoggingConfig(log_level="WARNING")),
    )
    try:
        # SIM 模拟交易所使用现金账户，每个标的合并为一个净持仓。
        # 关闭日线撮合，让市价单只使用开盘报价，每笔订单收取 1 美元佣金。
        engine.add_venue(
            venue=VENUE,
            oms_type=OmsType.NETTING,
            account_type=AccountType.CASH,
            starting_balances=[Money(STARTING_CASH, USD)],
            fee_model=FixedFeeModel(commission=Money(1, USD)),
            bar_execution=False,
        )
        frames = {}
        bar_types = {}
        data = []
        for seed, ticker in enumerate(symbols):
            symbol = Symbol(ticker)
            instrument_id = InstrumentId(symbol, VENUE)
            instrument = Equity(
                instrument_id=instrument_id,
                raw_symbol=symbol,
                currency=USD,
                price_precision=2,
                price_increment=Price.from_str("0.01"),
                lot_size=Quantity.from_int(1),
                ts_event=0,
                ts_init=0,
            )
            engine.add_instrument(instrument)
            frame = synthetic_daily(seed)
            bar_type = BarType.from_str(f"{instrument_id}-1-DAY-LAST-EXTERNAL")
            frames[instrument_id] = frame
            bar_types[instrument_id] = bar_type
            data.extend(market_data(bar_type, frame))

        engine.add_data(data)
        strategy = MomentumTopK(bar_types, trade_size=250)
        engine.add_strategy(strategy)
        # 引擎按时间顺序回放数据，触发行情回调、风控、撮合和成交回报。
        engine.run()

        output = PROJECT / "outputs" / "momentum"
        output.mkdir(parents=True, exist_ok=True)
        daily = pd.DataFrame(strategy.daily).set_index("date")
        fills = pd.DataFrame(strategy.fills, columns=FILL_COLUMNS)
        # 从历史净值高点计算回撤，初始资金也纳入高点。
        peak = daily.equity.cummax().clip(lower=STARTING_CASH)
        metrics = {
            "starting_cash": STARTING_CASH,
            "ending_equity": float(daily.equity.iloc[-1]),
            "total_return": float(daily.equity.iloc[-1] / STARTING_CASH - 1),
            "max_drawdown": float((daily.equity / peak - 1).min()),
            "fills": len(fills),
            "total_fees": float(fills.fee.sum()),
        }
        daily.round(2).to_csv(output / "daily_report.csv")
        fills.to_csv(output / "fills.csv", index=False)
        (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
        plot_charts(frames, fills, "横截面动量 · 20 日涨幅前三名", output / "chart.png")
        print(json.dumps(metrics, indent=2))
        print(f"结果目录：{output}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
