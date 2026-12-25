# 02 · MA5 与 MA20 的交叉

在容器的 `/workspace` 中运行 `python src/demo/02_ma_crossover/main.py`。也可选 VS Code 的 **Hikyuu: 双均线 K 线图**。

示例自带 100 根合成日线，使用 Hikyuu 计算均线，使用上游 requirements.txt 已包含的 Bokeh 绘图。前一根短均线不高于长均线，当前严格高于时标记金叉。死叉采用相反条件。

在宿主机浏览器打开项目的 `outputs/ma_crossover.html`，无须启动服务。红色向上三角为金叉，绿色向下三角为死叉。悬停查看当日价格和均线，滚轮缩放，点击图例隐藏对应图层。默认样本产生 3 次金叉和 2 次死叉，只展示信号。

从其他目录运行时，结果写入当前目录下的 `outputs`。
