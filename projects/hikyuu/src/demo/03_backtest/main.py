"""用七根合成日线演示收盘发信号、下一交易日开盘成交。"""
import hikyuu as h

dates = [20240102, 20240103, 20240104, 20240105, 20240108, 20240109, 20240110]
opens = [10, 10, 10, 10, 10.4, 10.5, 10.1]
closes = [10, 10, 10, 10.5, 10.5, 10, 10]
stock = h.Stock("SIM", "000001", "模拟股票")
bars = []
for day, o, c in zip(dates, opens, closes):
    bars.append(h.KRecord(h.Datetime(day * 10000), o, max(o, c) + 0.1,
                          min(o, c) - 0.1, c, 1000, 10000))
stock.set_krecord_list(bars, "DAY")

# 前一日相等也算交叉，当前日必须严格穿过另一条均线。
fast = h.MA(h.CLOSE(), 2)
slow = h.MA(h.CLOSE(), 3)
buy = (h.REF(fast, 1) <= h.REF(slow, 1)) & (fast > slow)
sell = (h.REF(fast, 1) >= h.REF(slow, 1)) & (fast < slow)
account = h.crtTM(h.Datetime(202401010000), 10000, h.TC_Zero())
system = h.SYS_Simple(tm=account, sg=h.SG_Bool(buy, sell), mm=h.MM_FixedCount(100))
system.set_param("buy_delay", True)
system.set_param("sell_delay", True)
system.run(stock.get_kdata(h.Query(0)))

print("买入信号", system.sg.get_buy_signal())
print("卖出信号", system.sg.get_sell_signal())
for trade in account.get_trade_list():
    if trade.business in (h.BUSINESS.BUY, h.BUSINESS.SELL):
        print(trade.datetime, trade.business, trade.number, trade.real_price, trade.cash)
print("期末现金", account.current_cash)
assert account.current_cash == 9970
