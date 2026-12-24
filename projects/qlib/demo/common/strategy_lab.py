"""三个示例共用的数据准备、Qlib 回测和成交统计。"""

from collections import defaultdict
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
from qlib.contrib.strategy.signal_strategy import BaseSignalStrategy, TopkDropoutStrategy
from qlib.constant import REG_US
from qlib.data import D

WORKSPACE = Path(__file__).resolve().parents[2]
SYMBOLS = [f"DEMO{i:02d}" for i in range(1, 7)]
STARTING_CASH = 100_000.0


def prepare_data(folder: Path) -> tuple[Path, pd.DatetimeIndex]:
    """生成可重复的虚拟行情，再调用 Qlib 官方脚本转换为数据格式。"""
    csv_dir = folder / "csv"
    data_dir = folder / "qlib_data"
    csv_dir.mkdir()
    dates = pd.bdate_range("2021-01-04", periods=420)
    for index, symbol in enumerate(SYMBOLS):
        rng = np.random.default_rng(2024 + index)
        t = np.arange(len(dates))
        # 趋势和周期用于产生可观察的交易信号，不代表真实市场或预测能力。
        log_close = np.log(30 + index * 8) + (0.0003 + index * 0.00004) * t
        log_close = log_close + 0.04 * np.sin(t / (12 + index) + index) + np.cumsum(rng.normal(0, 0.015, len(t)))
        close = np.exp(log_close)
        open_price = np.r_[close[0], close[:-1]] * np.exp(rng.normal(0, 0.002, len(t)))
        frame = pd.DataFrame({"date": dates, "symbol": symbol, "open": open_price, "close": close,
                              "high": np.maximum(open_price, close) * 1.005,
                              "low": np.minimum(open_price, close) * 0.995,
                              "volume": 1_000_000.0, "factor": 1.0,
                              "change": np.r_[0.0, close[1:] / close[:-1] - 1]})
        frame.to_csv(csv_dir / f"{symbol.lower()}.csv", index=False)
    subprocess.run([sys.executable, str(WORKSPACE / "src/qlib/scripts/dump_bin.py"), "dump_all",
                    "--data_path", str(csv_dir), "--qlib_dir", str(data_dir), "--max_workers", "1",
                    "--include_fields", "open,close,high,low,volume,factor,change"], check=True)
    return data_dir, dates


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
    """读取前一交易日信号，仅在空仓买入或持仓卖出时下单。"""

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


class MomentumStrategy(FillRecorder, TopkDropoutStrategy):
    """使用 Qlib 内置 TopK-Drop 策略并记录实际成交。"""


def crossover_state(short: pd.Series, long: pd.Series) -> pd.Series:
    """短均线高于长均线时持有，均线未形成时不交易。"""
    return (short > long).astype(float).where(short.notna() & long.notna())


def bollinger_state(close: pd.Series, mean: pd.Series, std: pd.Series) -> pd.Series:
    """收盘价跌破下轨建仓，回到中轨或更高时清仓。"""
    state = pd.Series(np.nan, index=close.index, dtype=float)
    state.loc[close < mean - 2 * std] = 1.0
    state.loc[close >= mean] = 0.0
    return state.ffill().fillna(0.0).where(mean.notna() & std.notna())


def realized_sales(fills: list[dict]) -> list[dict]:
    """按每只股票的移动平均成本分摊买入手续费，统计已卖出部分。"""
    holdings = defaultdict(lambda: {"quantity": 0.0, "cost": 0.0})
    closed = []
    for fill in fills:
        position = holdings[fill["instrument"]]
        quantity = fill["quantity"]
        if fill["side"] == "买入":
            position["quantity"] += quantity
            position["cost"] += fill["value"] + fill["fee"]
        else:
            if quantity > position["quantity"] + 1e-6:
                raise ValueError("卖出成交数量超过已记录的持仓")
            cost_basis = position["cost"] * quantity / position["quantity"]
            pnl = fill["value"] - fill["fee"] - cost_basis
            closed.append({"date": fill["date"], "instrument": fill["instrument"], "quantity": quantity,
                           "cost_basis": cost_basis, "net_proceeds": fill["value"] - fill["fee"],
                           "pnl": pnl, "return": pnl / cost_basis})
            position["quantity"] -= quantity
            position["cost"] -= cost_basis
    return closed


def summarize(report: pd.DataFrame, fills: list[dict]) -> tuple[dict, list[dict]]:
    """收益与回撤基于 Qlib 账户净值；胜率和盈亏比基于已实现卖出。"""
    closed = realized_sales(fills)
    pnls = [sale["pnl"] for sale in closed]
    wins = [p for p in pnls if p > 1e-8]
    losses = [p for p in pnls if p < -1e-8]
    values = report["account"].astype(float)
    peak = values.cummax().clip(lower=STARTING_CASH)
    metrics = {"初始资金": STARTING_CASH, "期末账户净值": float(values.iloc[-1]),
               "总收益率": float(values.iloc[-1] / STARTING_CASH - 1),
               "最大回撤": float((values / peak - 1).min()),
               "成交笔数": len(fills), "已实现卖出笔数": len(closed),
               "盈利笔数": len(wins), "亏损笔数": len(losses),
               "持平笔数": len(closed) - len(wins) - len(losses),
               "胜率": len(wins) / len(closed) if closed else None,
               "盈亏比": (sum(wins) / len(wins)) / abs(sum(losses) / len(losses)) if wins and losses else None,
               "已实现净盈亏": sum(pnls), "手续费合计": sum(f["fee"] for f in fills),
               "期末持仓市值": float(report["value"].iloc[-1])}
    return metrics, closed


def run_demo(kind: str) -> None:
    """准备数据、计算因子、运行 Qlib 回测并保存可检查的结果。"""
    with tempfile.TemporaryDirectory(prefix="qlib-strategy-demo-") as temporary:
        data_dir, dates = prepare_data(Path(temporary))
        qlib.init(provider_uri=str(data_dir), region=REG_US, expression_cache=None, dataset_cache=None)
        if kind == "momentum":
            factors = D.features(SYMBOLS, ["$close / Ref($close, 20) - 1"], freq="day")
            signal = factors.iloc[:, 0].dropna()
            strategy = MomentumStrategy(signal=signal, topk=3, n_drop=1, risk_degree=0.95)
        else:
            symbol = SYMBOLS[0]
            if kind == "ma":
                frame = D.features([symbol], ["$close", "Mean($close, 5)", "Mean($close, 20)"], freq="day")
                frame.columns = ["close", "short", "long"]
                state = crossover_state(frame["short"], frame["long"])
            elif kind == "bollinger":
                frame = D.features([symbol], ["$close", "Mean($close, 20)", "Std($close, 20)"], freq="day")
                frame.columns = ["close", "mean", "std"]
                state = bollinger_state(frame["close"], frame["mean"], frame["std"])
            else:
                raise ValueError(f"未知策略: {kind}")
            signal = pd.DataFrame({"state": state, "close": frame["close"]}).dropna()
            strategy = SingleAssetStrategy(symbol=symbol, signal=signal)
        # 无成交日 Qlib 会对空订单指标求均值；仅屏蔽这条重复警告。
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Mean of empty slice", category=RuntimeWarning, module=r"qlib\.utils\.index_data")
            report, _ = backtest_daily(start_time=dates[60], end_time=dates[-2], strategy=strategy,
                                       account=STARTING_CASH, benchmark=SYMBOLS[0],
                                       exchange_kwargs={"codes": SYMBOLS, "deal_price": "open", "trade_unit": 1,
                                                        "limit_threshold": None, "open_cost": 0.0005,
                                                        "close_cost": 0.0015, "min_cost": 0})
        metrics, closed = summarize(report, strategy.fills)
        output_dir = WORKSPACE / "outputs" / kind
        output_dir.mkdir(parents=True, exist_ok=True)
        report.to_csv(output_dir / "daily_report.csv")
        pd.DataFrame(strategy.fills, columns=["date", "instrument", "side", "quantity", "price", "value", "fee"]).to_csv(output_dir / "fills.csv", index=False)
        pd.DataFrame(closed, columns=["date", "instrument", "quantity", "cost_basis", "net_proceeds", "pnl", "return"]).to_csv(output_dir / "realized_sales.csv", index=False)
        (output_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("\n模拟数据回测结果（仅供学习）：")
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
        print(f"结果目录：{output_dir}")
