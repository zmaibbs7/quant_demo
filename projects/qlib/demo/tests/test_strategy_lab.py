"""验证信号时序与基于成交的盈亏统计。"""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from strategy_lab import SingleAssetStrategy, bollinger_state, crossover_state, realized_sales, summarize


class StrategyTests(unittest.TestCase):
    def test_crossover_warmup_and_position(self):
        short = pd.Series([float("nan"), 2.0, 1.0, 3.0])
        long = pd.Series([float("nan"), 1.0, 2.0, 2.0])
        state = crossover_state(short, long)
        self.assertTrue(pd.isna(state.iloc[0]))
        self.assertEqual(state.iloc[1:].tolist(), [1.0, 0.0, 1.0])

    def test_bollinger_entry_hold_and_exit(self):
        close = pd.Series([10.0, 7.0, 9.0, 10.0])
        mean = pd.Series([10.0] * 4)
        std = pd.Series([1.0] * 4)
        self.assertEqual(bollinger_state(close, mean, std).tolist(), [0.0, 1.0, 1.0, 0.0])

    def test_signal_uses_previous_trading_day(self):
        strategy = MagicMock()
        strategy.trade_calendar.get_trade_step.return_value = 1
        strategy.trade_calendar.get_step_time.side_effect = [(1, 2), (0, 1)]
        strategy.signal.get_signal.return_value = None
        with patch("strategy_lab.TradeDecisionWO"):
            SingleAssetStrategy.generate_trade_decision(strategy)
        self.assertEqual(strategy.trade_calendar.get_step_time.call_args_list, [call(1), call(1, shift=1)])
        strategy.signal.get_signal.assert_called_once_with(start_time=0, end_time=1)

    def test_average_cost_fees_and_partial_sale(self):
        fills = [
            {"date": "1", "instrument": "A", "side": "买入", "quantity": 10, "value": 100, "fee": 1},
            {"date": "2", "instrument": "A", "side": "买入", "quantity": 10, "value": 120, "fee": 1},
            {"date": "3", "instrument": "A", "side": "卖出", "quantity": 10, "value": 140, "fee": 1},
            {"date": "4", "instrument": "A", "side": "卖出", "quantity": 10, "value": 90, "fee": 1},
        ]
        sales = realized_sales(fills)
        self.assertAlmostEqual(sales[0]["pnl"], 28.0)
        self.assertAlmostEqual(sales[1]["pnl"], -22.0)
        report = pd.DataFrame({"account": [100_000.0, 100_006.0], "value": [0.0, 0.0]})
        metrics, _ = summarize(report, fills)
        self.assertEqual(metrics["胜率"], 0.5)
        self.assertAlmostEqual(metrics["盈亏比"], 28 / 22)
        self.assertAlmostEqual(metrics["已实现净盈亏"], 6)

    def test_no_closed_trades_has_undefined_win_rate_and_ratio(self):
        report = pd.DataFrame({"account": [100_000.0], "value": [0.0]})
        metrics, _ = summarize(report, [])
        self.assertIsNone(metrics["胜率"])
        self.assertIsNone(metrics["盈亏比"])


if __name__ == "__main__":
    unittest.main()
