"""在本地编译的 Hikyuu 上检查 Python → C++ → Python 断点。"""
import os
import sys

import hikyuu as h

print("Hikyuu:", h.__file__)
print("Core:", sys.modules[h.MA.__module__].__file__)

closes = h.PRICELIST([10, 10, 10, 10.5, 10.5, 10, 10])
print(f"Python PID = {os.getpid()}", flush=True)
values = list(h.MA(closes, 2))  # Python 断点 1
print("MA2 =", values)  # Python 断点 2
assert values[-1] == 10
