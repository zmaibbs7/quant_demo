# Quant Demo

用于学习量化开源项目的独立开发工作区。

- [Qlib 源码学习环境](projects/qlib/README.md)：使用 Docker 和 VS Code Dev Containers 阅读 Qlib 源码并运行 Python demo。
- [NautilusTrader 源码学习环境](projects/nautilus_trader/README.md)：使用同样的容器工作区学习事件驱动回测，含双均线、横截面动量和布林带 demo。
- [Hikyuu 源码学习环境](projects/hikyuu/README.md)：在开发容器里阅读 Python 和 C++ 源码，联合调试均线计算。

进入对应项目目录执行 `make vscode` 可在 VS Code 中打开开发容器。源码缺失时会首次下载，已有源码不会自动更新。
