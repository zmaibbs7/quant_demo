"""两个 NautilusTrader SMA 指标驱动的金叉/死叉策略。"""

import json
from collections.abc import Iterator
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from nautilus_trader.backtest.engine import BacktestEngine
from nautilus_trader.backtest.models import FixedFeeModel
from nautilus_trader.config import BacktestEngineConfig, LoggingConfig
from nautilus_trader.indicators import SimpleMovingAverage
from nautilus_trader.model.currencies import USD
from nautilus_trader.model.data import Bar, BarType, QuoteTick
from nautilus_trader.model.enums import AccountType, OmsType, OrderSide
from nautilus_trader.model.events import OrderFilled
from nautilus_trader.model.identifiers import InstrumentId, Symbol, Venue
from nautilus_trader.model.instruments import Equity
from nautilus_trader.model.objects import Money, Price, Quantity
from nautilus_trader.trading.strategy import Strategy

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


class MovingAverageCross(Strategy):
    def __init__(self, bar_type: BarType):
        super().__init__()
        self.bar_type = bar_type
        self.instrument_id = bar_type.instrument_id
        self.target = 0
        self.daily = []
        self.fills = []
        self.overlays: dict[str, list[tuple[pd.Timestamp, float]]] = {}
        self.fast = SimpleMovingAverage(8)
        self.slow = SimpleMovingAverage(21)
        self.previous_spread = None

    def on_start(self) -> None:
        # 注册指标后，引擎会先更新指标，再把同一根日线交给 on_bar。
        self.register_indicator_for_bars(self.bar_type, self.fast)
        self.register_indicator_for_bars(self.bar_type, self.slow)
        self.subscribe_bars(self.bar_type)
        self.subscribe_quote_ticks(self.instrument_id)

    def on_bar(self, bar: Bar) -> None:
        # 收盘按最新价格估值。信号只更新目标股数，下一次开盘才下单。
        day = pd.Timestamp(bar.ts_event, unit="ns", tz="UTC").normalize()
        close = bar.close.as_double()
        cash = self.portfolio.account(VENUE).balance_total(USD).as_double()
        market_value = float(self.portfolio.net_position(self.instrument_id)) * close
        self.daily.append(
            {"date": day, "cash": cash, "market_value": market_value, "equity": cash + market_value}
        )
        self.target = self.target_shares(day)

    def on_quote_tick(self, tick: QuoteTick) -> None:
        # 本例每天只推送一次开盘报价。用实际净持仓计算差额，避免重复买入。
        change = self.target - int(self.portfolio.net_position(self.instrument_id))
        if change == 0:
            return
        order = self.order_factory.market(
            instrument_id=self.instrument_id,
            order_side=OrderSide.BUY if change > 0 else OrderSide.SELL,
            quantity=Quantity.from_int(abs(change)),
        )
        self.submit_order(order)

    def on_stop(self) -> None:
        # 结束订阅，期末持仓按最后一次收盘价估值。
        self.unsubscribe_quote_ticks(self.instrument_id)
        self.unsubscribe_bars(self.bar_type)

    def target_shares(self, day: pd.Timestamp) -> int:
        for label, indicator in (("8 日均线", self.fast), ("21 日均线", self.slow)):
            if indicator.initialized:
                self.overlays.setdefault(label, []).append((day, indicator.value))
        if not self.slow.initialized:
            return self.target

        # 比较相邻两天的均线差，第一次完成预热时只记录基准。
        spread = self.fast.value - self.slow.value
        previous = self.previous_spread
        self.previous_spread = spread
        if previous is not None and previous <= 0 < spread:
            return 600
        if previous is not None and previous >= 0 > spread:
            return 0
        return self.target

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
    frame: pd.DataFrame,
    fills: pd.DataFrame,
    overlays: dict[str, list[tuple[pd.Timestamp, float]]],
    title: str,
    path: Path,
) -> None:
    plt.switch_backend("Agg")
    plt.rcParams["font.sans-serif"] = ["WenQuanYi Zen Hei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(15, 4.5))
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
    for label, points in overlays.items():
        days, values = zip(*points)
        ax.plot(frame.index.get_indexer(days), values, label=label, linewidth=1)
    for side, marker, color in [("BUY", "^", "#bf392b"), ("SELL", "v", "#23845d")]:
        trades = fills[fills.side == side]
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
    ax.set_title("DEMO01.SIM")
    ax.set_ylabel("价格（美元）")
    ax.grid(axis="y", alpha=0.25)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(loc="best", fontsize=8)
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> None:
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
        symbol = Symbol("DEMO01")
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
        frame = synthetic_daily(0)
        bar_type = BarType.from_str(f"{instrument_id}-1-DAY-LAST-EXTERNAL")
        engine.add_data(list(market_data(bar_type, frame)))
        strategy = MovingAverageCross(bar_type)
        engine.add_strategy(strategy)
        # 引擎按时间顺序回放数据，触发行情回调、风控、撮合和成交回报。
        engine.run()

        output = PROJECT / "outputs" / "ma"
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
        plot_charts(frame, fills, strategy.overlays, "双均线金叉死叉", output / "chart.png")
        print(json.dumps(metrics, indent=2))
        print(f"结果目录：{output}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
