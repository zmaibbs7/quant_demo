"""布林带均值回归：Qlib 滚动均值/标准差表达式 + 状态信号 + 回测。"""

import json
import math
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import qlib
from qlib.backtest.decision import Order, TradeDecisionWO
from qlib.contrib.evaluate import backtest_daily
from qlib.contrib.strategy.signal_strategy import BaseSignalStrategy
from qlib.constant import REG_US
from qlib.data import D

PROJECT = Path(__file__).resolve().parents[3]
SYMBOLS = [f"DEMO{i:02d}" for i in range(1, 7)]
STARTING_CASH = 100_000.0


def prepare_data(folder: Path) -> tuple[Path, pd.DatetimeIndex, dict[str, pd.DataFrame]]:
    """生成固定种子的虚拟日线，再用 Qlib 的 dump_bin.py 转成 Qlib 数据格式。"""
    csv_dir = folder / "csv"
    data_dir = folder / "qlib_data"
    csv_dir.mkdir()
    dates = pd.bdate_range("2021-01-04", periods=420)
    frames = {}
    for index, symbol in enumerate(SYMBOLS):
        rng = np.random.default_rng(2024 + index)
        t = np.arange(len(dates))
        log_close = np.log(30 + index * 8) + (0.0003 + index * 0.00004) * t
        log_close += 0.04 * np.sin(t / (12 + index) + index) + np.cumsum(rng.normal(0, 0.015, len(t)))
        close = np.exp(log_close)
        open_price = np.r_[close[0], close[:-1]] * np.exp(rng.normal(0, 0.002, len(t)))
        frame = pd.DataFrame({"date": dates, "symbol": symbol, "open": open_price, "close": close,
                              "high": np.maximum(open_price, close) * 1.005,
                              "low": np.minimum(open_price, close) * 0.995,
                              "volume": 1_000_000.0, "factor": 1.0,
                              "change": np.r_[0.0, close[1:] / close[:-1] - 1]})
        frame.to_csv(csv_dir / f"{symbol.lower()}.csv", index=False)
        frames[symbol] = frame
    subprocess.run([sys.executable, str(PROJECT / "src/qlib/scripts/dump_bin.py"), "dump_all",
                    "--data_path", str(csv_dir), "--qlib_dir", str(data_dir), "--max_workers", "1",
                    "--include_fields", "open,close,high,low,volume,factor,change"], check=True)
    # 回测使用 future=True 读取交易日历；合成数据没有额外未来交易日，复制当前日历即可。
    (data_dir / "calendars" / "day_future.txt").write_text((data_dir / "calendars" / "day.txt").read_text())
    return data_dir, dates, frames


class FillRecorder:
    """从 Qlib 执行器收到的实际成交结果记录交易，未成交委托不计入。"""

    def __init__(self, **kwargs):
        self.fills = []
        super().__init__(**kwargs)

    def post_exe_step(self, execute_result):
        for order, value, cost, price in execute_result or []:
            if order.deal_amount > 0:
                self.fills.append({"date": str(order.start_time.date()), "instrument": order.stock_id,
                                   "side": "买入" if order.direction == Order.BUY else "卖出",
                                   "quantity": float(order.deal_amount), "price": float(price),
                                   "value": float(value), "fee": float(cost)})


class SingleAssetStrategy(FillRecorder, BaseSignalStrategy):
    """读取前一交易日信号，空仓且看多时买入，持仓且看空时卖出。"""

    def __init__(self, symbol, **kwargs):
        self.symbol = symbol
        super().__init__(**kwargs)

    def generate_trade_decision(self, execute_result=None):
        step = self.trade_calendar.get_trade_step()
        start, end = self.trade_calendar.get_step_time(step)
        previous_start, previous_end = self.trade_calendar.get_step_time(step, shift=1)
        signal = self.signal.get_signal(start_time=previous_start, end_time=previous_end)
        if signal is None or self.symbol not in signal.index:
            return TradeDecisionWO([], self)
        row = signal.loc[self.symbol]
        if pd.isna(row["state"]) or pd.isna(row["close"]) or row["close"] <= 0:
            return TradeDecisionWO([], self)
        held = self.symbol in self.trade_position.get_stock_list()
        orders = []
        if row["state"] > 0 and not held:
            # 用前一日收盘价估算数量，预留现金应对跳空和手续费。
            amount = math.floor(self.trade_position.get_cash() * 0.90 / row["close"])
            if amount > 0:
                orders.append(Order(self.symbol, amount, Order.BUY, start, end))
        elif row["state"] <= 0 and held:
            amount = self.trade_position.get_stock_amount(self.symbol)
            orders.append(Order(self.symbol, amount, Order.SELL, start, end))
        return TradeDecisionWO(orders, self)


def bollinger_state(close: pd.Series, mean: pd.Series, std: pd.Series) -> pd.Series:
    """收盘价跌破下轨建仓，回到中轨或更高时清仓，其余时间维持前一状态。"""
    state = pd.Series(np.nan, index=close.index, dtype=float)
    state.loc[close < mean - 2 * std] = 1.0
    state.loc[close >= mean] = 0.0
    return state.ffill().fillna(0.0).where(mean.notna() & std.notna())


def draw_candles(ax, frame: pd.DataFrame) -> np.ndarray:
    """在当前坐标轴画 K 线（红涨绿跌）。"""
    x = np.arange(len(frame))
    opens, closes = frame["open"].to_numpy(), frame["close"].to_numpy()
    highs, lows = frame["high"].to_numpy(), frame["low"].to_numpy()
    colors = np.where(closes >= opens, "#d62728", "#2ca02c")
    ax.vlines(x, lows, highs, color=colors, linewidth=0.7)
    ax.bar(x, np.abs(closes - opens), bottom=np.minimum(opens, closes), width=0.6,
           color=colors, edgecolor=colors, linewidth=0.4)
    return x


def mark_fills(ax, dates: pd.DatetimeIndex, fills: list[dict]) -> None:
    """用三角标记实际成交点：红色向上为买入，绿色向下为卖出。"""
    for side, marker, color in [("买入", "^", "#d62728"), ("卖出", "v", "#2ca02c")]:
        points = [(dates.get_loc(pd.Timestamp(f["date"])), f["price"]) for f in fills if f["side"] == side]
        if points:
            xs, ys = zip(*points)
            ax.scatter(xs, ys, marker=marker, s=110, color=color, edgecolors="black", zorder=5, label=side)


def plot_chart(frame: pd.DataFrame, dates: pd.DatetimeIndex, fills: list[dict], path: Path,
               title: str, overlays: list[tuple[str, np.ndarray, str]]) -> None:
    """画 K 线图、指标线并用三角标记实际成交点，直观检查信号与成交是否一致。"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = ["WenQuanYi Zen Hei", "DejaVu Sans"]
    plt.rcParams["font.weight"] = 500
    plt.rcParams["axes.titleweight"] = 500
    plt.rcParams["axes.labelweight"] = 500
    plt.rcParams["figure.titleweight"] = 500
    plt.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(18, 9))
    x = draw_candles(ax, frame)
    for label, values, style in overlays:
        ax.plot(x, values, style, label=label, linewidth=1.2)
    mark_fills(ax, dates, fills)
    ax.set_xlim(55, len(frame) + 1)
    ticks = x[55::20]
    ax.set_xticks(ticks)
    ax.set_xticklabels([dates[i].strftime("%Y-%m-%d") for i in ticks], rotation=45, ha="right")
    ax.set_title(title)
    ax.set_ylabel("价格")
    ax.grid(alpha=0.25)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="qlib-bollinger-demo-") as temporary:
        data_dir, dates, frames = prepare_data(Path(temporary))
        qlib.init(provider_uri=str(data_dir), region=REG_US, expression_cache=None, dataset_cache=None)
        symbol = SYMBOLS[0]
        frame = D.features([symbol], ["$close", "Mean($close, 20)", "Std($close, 20)"], freq="day")
        frame.columns = ["close", "mean", "std"]
        state = bollinger_state(frame["close"], frame["mean"], frame["std"])
        signal = pd.DataFrame({"state": state, "close": frame["close"]}).dropna()
        strategy = SingleAssetStrategy(symbol=symbol, signal=signal)
        # 无成交日 Qlib 会对空订单指标求均值；仅屏蔽这条重复警告。
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Mean of empty slice", category=RuntimeWarning,
                                    module=r"qlib\.utils\.index_data")
            report, _ = backtest_daily(start_time=dates[60], end_time=dates[-2], strategy=strategy,
                                       account=STARTING_CASH, benchmark=symbol,
                                       exchange_kwargs={"codes": SYMBOLS, "deal_price": "open", "trade_unit": 1,
                                                        "limit_threshold": None, "open_cost": 0.0005,
                                                        "close_cost": 0.0015, "min_cost": 0})
        values = report["account"].astype(float)
        peak = values.cummax().clip(lower=STARTING_CASH)
        metrics = {"初始资金": STARTING_CASH, "期末账户净值": float(values.iloc[-1]),
                   "总收益率": float(values.iloc[-1] / STARTING_CASH - 1),
                   "最大回撤": float((values / peak - 1).min()),
                   "成交笔数": len(strategy.fills),
                   "手续费合计": sum(f["fee"] for f in strategy.fills),
                   "期末持仓市值": float(report["value"].iloc[-1])}
        output_dir = PROJECT / "outputs" / "bollinger"
        output_dir.mkdir(parents=True, exist_ok=True)
        report.to_csv(output_dir / "daily_report.csv")
        pd.DataFrame(strategy.fills, columns=["date", "instrument", "side", "quantity", "price", "value", "fee"]).to_csv(
            output_dir / "fills.csv", index=False)
        (output_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        plot_chart(frames[symbol], dates, strategy.fills, output_dir / "chart.png",
                   f"{symbol} 布林带均值回归：K 线与实际成交点",
                   [("中轨 Mean(20)", frame["mean"].to_numpy(), "-"),
                    ("上轨 +2σ", (frame["mean"] + 2 * frame["std"]).to_numpy(), "--"),
                    ("下轨 -2σ", (frame["mean"] - 2 * frame["std"]).to_numpy(), "--")])
        print("\n模拟数据回测结果（仅供学习）：")
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
        print(f"结果目录：{output_dir}（K 线图见 chart.png）")


if __name__ == "__main__":
    main()
