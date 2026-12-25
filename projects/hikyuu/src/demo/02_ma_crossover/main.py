"""用 Hikyuu 算双均线，用官方依赖 Bokeh 输出离线 K 线图。"""
from datetime import date, timedelta
from math import sin
from pathlib import Path

import hikyuu as h
from bokeh.io import save
from bokeh.models import ColumnDataSource, CrosshairTool, HoverTool, Title
from bokeh.plotting import figure
from bokeh.resources import INLINE

# 生成可复现的模拟行情。日期只跳过周末，不代表真实交易日历。
stock = h.Stock("SIM", "000001", "模拟股票")
day = date(2024, 1, 1)
bars = []
previous = 100
while len(bars) < 100:
    day += timedelta(days=1)
    if day.weekday() >= 5:
        continue
    i = len(bars)
    o = round(previous + 0.55 * sin(i * 1.8), 2)
    c = round(100 + 0.09 * i + 5 * sin(i / 5) + 1.35 * sin(i * 1.2), 2)
    high, low = max(o, c) + 0.7, min(o, c) - 0.7
    bars.append(h.KRecord(h.Datetime(day.strftime("%Y-%m-%d")), o, high, low, c, 0, 0))
    previous = c
stock.set_krecord_list(bars, "DAY")
k = stock.get_kdata(h.Query(0))
fast, slow = h.MA(k.close, 5), h.MA(k.close, 20)

# 两根均线都预热完后才比较相邻两天。
gold, death = [], []
for i in range(20, len(k)):
    if fast[i - 1] <= slow[i - 1] and fast[i] > slow[i]:
        gold.append(i)
    if fast[i - 1] >= slow[i - 1] and fast[i] < slow[i]:
        death.append(i)

dates = [r.datetime.datetime().strftime("%Y-%m-%d") for r in k]
colors = ["#d54945" if r.close >= r.open else "#008975" for r in k]
data = ColumnDataSource(dict(x=list(range(len(k))), day=dates, color=colors,
                             o=list(k.open), c=list(k.close), hi=list(k.high),
                             lo=list(k.low), fast=list(fast), slow=list(slow)))
chart = figure(height=560, sizing_mode="stretch_width", tools="pan,wheel_zoom,reset,save",
               active_scroll="wheel_zoom", toolbar_location="above", outline_line_color=None)
chart.segment("x", "lo", "x", "hi", source=data, color="color")
candles = chart.vbar("x", 0.68, "c", "o", source=data, color="color")
chart.line("x", "fast", source=data, color="#255cce", line_width=2, legend_label="MA5")
chart.line("x", "slow", source=data, color="#dc8b13", line_width=2, legend_label="MA20")
chart.scatter(gold, [k[i].low - 0.9 for i in gold], marker="triangle", size=13,
              color="#d54945", legend_label=f"金叉  {len(gold)}")
chart.scatter(death, [k[i].high + 0.9 for i in death], marker="inverted_triangle", size=13,
              color="#008975", legend_label=f"死叉  {len(death)}")
chart.legend.orientation = "horizontal"
chart.legend.click_policy = "hide"
chart.add_layout(chart.legend[0], "above")
chart.add_layout(Title(text=f"SIM 000001    /    模拟日线    {dates[0]} — {dates[-1]}    ·    交叉标记仅表示信号",
                       text_color="#52647a", text_font_size="13px", text_font_style="normal"), "above")
chart.add_layout(Title(text="双均线交叉", text_color="#172e49", text_font_size="24px"), "above")
chart.min_border = 35
chart.grid.grid_line_color = "#ebeff5"
chart.xaxis.ticker = list(range(0, len(k), 10))
chart.xaxis.major_label_overrides = {i: day[5:] for i, day in enumerate(dates)}
chart.add_tools(CrosshairTool(line_alpha=0.25), HoverTool(
    renderers=[candles], mode="vline",
    tooltips=[("日期", "@day"), ("开盘 / 收盘", "@o{0.00} / @c{0.00}"),
              ("最高 / 最低", "@hi{0.00} / @lo{0.00}"),
              ("MA5 / MA20", "@fast{0.00} / @slow{0.00}")]))
output = Path("outputs/ma_crossover.html").resolve()
output.parent.mkdir(exist_ok=True)
save(chart, filename=str(output), resources=INLINE, title="Hikyuu · 双均线交叉")
print(f"金叉 {len(gold)} 次，死叉 {len(death)} 次，图表已生成在 {output}")
