# 01 · 第一次调用 Hikyuu

在容器的 `/workspace` 中运行 `python src/demo/01_getting_started/main.py`。也可选 VS Code 的 **1. Python: MA**。

先查看输出的 Python 包和 C++ 扩展路径，再核对七个收盘价的两日均线。第一个值为 NaN，最后一个值为 10。把周期改成 3 时，记得同步修改期望值。

联合调试时先停在 `values =` 行，在第二个调试配置中选择刚打印的 PID，在 IMa.cpp 的 `IMa::_calculate` 函数中设断点，继续执行并查看返回值。
